#!/usr/bin/env python3
"""
Per-round reinforcement model with ceiling + cross-fight cooldown.

Owner request 2026-12-18 (obs 017 follow-up): add an upper max (ceiling) per
difficulty, ramp up to it based on party size, and add a cooldown in ROUNDS
between waves (scales inversely with party size).

MODEL (per-round rolls):
  State persists across fights:
    pressure  -- ramps per round survived without a wave, capped at CEILING
    cooldown  -- rounds of combat to skip before next roll (ticks down only
                 during combat; spans multiple fights for small parties)

  Each round in combat:
    if cooldown > 0:  cooldown -= 1; continue
    chance = min(CEILING[diff], BASE + pressure)
    if rand(1,100) <= chance:
      wave lands THIS round
      cooldown = COOLDOWN_BUDGET / party   (or (COOLDOWN_MIN + rand(COOLDOWN_RAND)) / party)
      pressure = 0
    else:
      pressure += RAMP * (party / PARTY_BASE) * diff_mul
      pressure = min(CEILING, pressure)

  Ceiling per difficulty (owner suggestions):
    A: 20/30/40   B: 15/30/45   C: 10/20/30   (baseline/tactician/honour)

  Cooldown budget: ~30 rounds / party_size
    1 person = 30 rounds (~10 fights of 3 rounds each)
    8 people = ~4 rounds (~1 fight)

Usage:
  python3 tools/sim_per_round.py                        # default sweep
  python3 tools/sim_per_round.py --party 8 --diff honour
  python3 tools/sim_per_round.py --ceiling 10,20,30     # option C
  python3 tools/sim_per_round.py --cooldown 30          # flat 30/party
  python3 tools/sim_per_round.py --cooldown "20+rand20" # randomized
"""

import argparse
import random
import sys
from collections import Counter

DEFAULTS = {
    "BASE": 2.0,                  # starting chance each round (before pressure)
    "RAMP": 1.5,                  # pressure gain per round survived (before multipliers)
    "PARTY_BASE": 4,
    "DIFF_MUL": {"baseline": 1.0, "tactician": 1.5, "honour": 2.0},
    "CEILING": {"baseline": 20.0, "tactician": 30.0, "honour": 40.0},  # option A
    "COOLDOWN_BUDGET": 30.0,      # total cooldown rounds / party_size
    "COOLDOWN_MIN": 20.0,         # for randomized: (MIN + rand(RAND)) / party
    "COOLDOWN_RAND": 20.0,
    "COOLDOWN_RANDOMIZED": False,
    "MAX_WAVES_PER_FIGHT": 2,     # cap waves in a single fight
    "PRESSURE_RESETS_PER_FIGHT": True,  # if True, pressure starts at 0 each fight
    "PRESSURE_DECAY": 0.0,        # if not resetting, pressure *= (1-DECAY) between fights
    "MIN_ROUND": 1,               # no rolls before this round (grace period)
    "RAMP_CURVE": "linear",       # "linear" or "quadratic" (steeper late ramp)
    # fight length distribution: (round, cumulative_weight)
    "FIGHT_LEN": [(1, 5), (2, 35), (3, 60), (4, 75), (5, 85), (6, 91), (7, 95), (8, 98), (10, 100)],
}


def sample_fight_length(rng, cfg):
    r = rng.randint(1, 100)
    for rnd, cum in cfg["FIGHT_LEN"]:
        if r <= cum:
            return rnd
    return 10


def simulate(party, diff, fights, cfg, seed=None):
    rng = random.Random(seed) if seed is not None else random
    diff_mul = cfg["DIFF_MUL"][diff]
    ceiling = cfg["CEILING"][diff]
    party_factor = party / cfg["PARTY_BASE"]

    pressure = 0.0
    cooldown = 0
    waves_total = 0
    fights_with_wave = 0
    arrival_rounds = Counter()
    waves_per_fight = Counter()
    cooldowns_used = []
    fights_skipped_by_cooldown = 0
    rounds_skipped_by_cooldown = 0
    pressure_samples = []  # pressure at each round roll (for analysis)

    for _ in range(fights):
        flen = sample_fight_length(rng, cfg)
        waves_this_fight = 0
        fight_had_wave = False

        # pressure reset/decay between fights
        if cfg["PRESSURE_RESETS_PER_FIGHT"]:
            pressure = 0.0
        elif cfg["PRESSURE_DECAY"] > 0:
            pressure *= (1.0 - cfg["PRESSURE_DECAY"])

        for rnd in range(1, flen + 1):
            if cooldown > 0:
                cooldown -= 1
                rounds_skipped_by_cooldown += 1
                continue

            if rnd < cfg["MIN_ROUND"]:
                continue  # grace period: no rolls

            chance = min(ceiling, cfg["BASE"] + pressure)
            pressure_samples.append(chance)

            if rng.randint(1, 100) <= chance:
                # wave lands this round
                waves_this_fight += 1
                waves_total += 1
                fight_had_wave = True
                arrival_rounds[rnd] += 1

                # set cooldown
                if cfg["COOLDOWN_RANDOMIZED"]:
                    budget = cfg["COOLDOWN_MIN"] + rng.uniform(0, cfg["COOLDOWN_RAND"])
                else:
                    budget = cfg["COOLDOWN_BUDGET"]
                cd = max(1, int(round(budget / party)))
                cooldown = cd
                cooldowns_used.append(cd)
                pressure = 0.0

                if waves_this_fight >= cfg["MAX_WAVES_PER_FIGHT"]:
                    break
            else:
                # ramp pressure for next round
                rounds_in = rnd - cfg["MIN_ROUND"] + 1
                if cfg["RAMP_CURVE"] == "quadratic":
                    gain = cfg["RAMP"] * (rounds_in ** 2) * party_factor * diff_mul
                else:
                    gain = cfg["RAMP"] * party_factor * diff_mul
                pressure = min(ceiling, pressure + gain)

        if fight_had_wave:
            fights_with_wave += 1
        waves_per_fight[waves_this_fight] += 1

    avg_cd = sum(cooldowns_used) / len(cooldowns_used) if cooldowns_used else 0
    avg_pressure = sum(pressure_samples) / len(pressure_samples) if pressure_samples else 0

    return {
        "party": party, "diff": diff, "fights": fights,
        "waves_total": waves_total,
        "fights_with_wave": fights_with_wave,
        "pct_fights_with_wave": 100.0 * fights_with_wave / fights,
        "waves_per_fight": dict(sorted(waves_per_fight.items())),
        "arrival_rounds": dict(sorted(arrival_rounds.items())),
        "avg_cooldown": avg_cd,
        "avg_pressure_at_roll": avg_pressure,
        "rounds_skipped_by_cooldown": rounds_skipped_by_cooldown,
        "ceiling": ceiling,
    }


def print_result(r):
    print(f"\n=== party {r['party']:>2}, {r['diff']:<10} ceiling={r['ceiling']:.0f}% ({r['fights']} fights) ===")
    print(f"  fights with wave:  {r['pct_fights_with_wave']:5.1f}%")
    print(f"  total waves:       {r['waves_total']}")
    print(f"  waves/fight dist:  " + "  ".join(f"{k}:{v}" for k, v in r["waves_per_fight"].items()))
    print(f"  avg cooldown:      {r['avg_cooldown']:.1f} rounds")
    print(f"  avg chance at roll: {r['avg_pressure_at_roll']:.1f}%")
    if r["arrival_rounds"]:
        total = sum(r["arrival_rounds"].values())
        dist = "  ".join(f"R{k}:{100*v/total:.0f}%" for k, v in sorted(r["arrival_rounds"].items()))
        print(f"  arrival rounds:    {dist}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--party", type=int, default=None)
    ap.add_argument("--diff", default="honour", choices=["baseline", "tactician", "honour"])
    ap.add_argument("--fights", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--ceiling", default=None, help="baseline,tactician,honour (e.g. 10,20,30)")
    ap.add_argument("--cooldown", default=None, help="budget (e.g. 30) or '20+rand20'")
    ap.add_argument("--base", type=float, default=None)
    ap.add_argument("--ramp", type=float, default=None)
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    args = ap.parse_args()

    cfg = dict(DEFAULTS)
    cfg["DIFF_MUL"] = dict(DEFAULTS["DIFF_MUL"])
    cfg["CEILING"] = dict(DEFAULTS["CEILING"])

    if args.ceiling:
        parts = [float(x) for x in args.ceiling.split(",")]
        cfg["CEILING"] = {"baseline": parts[0], "tactician": parts[1], "honour": parts[2]}
    if args.cooldown:
        if "rand" in args.cooldown:
            cfg["COOLDOWN_RANDOMIZED"] = True
            # parse "20+rand20"
            import re
            m = re.match(r"(\d+)\+rand(\d+)", args.cooldown)
            if m:
                cfg["COOLDOWN_MIN"] = float(m.group(1))
                cfg["COOLDOWN_RAND"] = float(m.group(2))
        else:
            cfg["COOLDOWN_BUDGET"] = float(args.cooldown)
    if args.base is not None:
        cfg["BASE"] = args.base
    if args.ramp is not None:
        cfg["RAMP"] = args.ramp

    for kv in args.set:
        k, _, v = kv.partition("=")
        if k in cfg:
            try:
                cfg[k] = float(v) if "." in v else int(v)
            except ValueError:
                cfg[k] = v
        else:
            print(f"unknown key: {k}", file=sys.stderr); sys.exit(1)

    parties = [args.party] if args.party else [1, 2, 3, 4, 5, 6, 8, 10]
    results = []
    for p in parties:
        r = simulate(p, args.diff, args.fights, cfg, seed=args.seed)
        results.append(r)
        print_result(r)

    print("\n=== summary ===")
    print(f"{'party':>6} {'diff':>10} {'ceil':>5} {'fights%':>8} {'waves':>6} {'avgCD':>6} {'avgChk':>7}")
    for r in results:
        print(f"{r['party']:>6} {r['diff']:>10} {r['ceiling']:>4.0f}% "
              f"{r['pct_fights_with_wave']:>7.1f}% {r['waves_total']:>6} "
              f"{r['avg_cooldown']:>5.1f} {r['avg_pressure_at_roll']:>6.1f}%")

    # arrival round distribution summary
    print("\n=== arrival round distribution ===")
    for r in results:
        if r["arrival_rounds"]:
            total = sum(r["arrival_rounds"].values())
            dist = " ".join(f"R{k}:{100*v/total:.0f}%" for k, v in sorted(r["arrival_rounds"].items()))
            print(f"  party {r['party']:>2}: {dist}")


if __name__ == "__main__":
    main()
