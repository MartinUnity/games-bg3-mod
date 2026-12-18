#!/usr/bin/env python3
"""
Monte Carlo simulation for chaos-reinforcements trigger odds.

Owner request 2026-12-18 (obs 017): reinforcements feel "on clock around round 3".
Current system: flat 60% opening roll on honour (miss stack dead: base==cap),
wave always lands round 2, escalation anchor floors at round 3 for party 9+.
Net: ~86% of fights lasting 5+ rounds see at least one wave.

REDESIGN MODEL (v3):
  - Fight length is SAMPLED per fight (most BG3 fights end by round 3-4).
    A wave scheduled for round N only arrives if the fight lasts that long.
  - pressure persists across fights, resets on trigger.
  - Low BASE, pressure gain scaled by (party/PARTY_BASE) * diff_mul.
  - Arrival round drawn from party-size window (wider, later for small parties).
  - Escalation only for genuinely long fights (8+ rounds), single low-% roll.

  each combat:
    fight_rounds = sample_fight_length()
    chance = BASE + pressure
    if rand(1,100) <= chance:
      arrival = rand(window_min, window_max)
      if arrival <= fight_rounds:  record opening wave at `arrival`
      pressure = 0
      if opening landed and rand(1,100) <= rand(0, SECOND_WAVE_MAX): second wave
    else:
      pressure += rand(STACK_MIN, STACK_MAX) * (party/PARTY_BASE) * diff_mul
      pressure = min(pressure, PRESSURE_CAP)

    if fight_rounds >= ESC_MIN_ROUND and rand(1,100) <= ESC_PCT:
      record escalation wave

Fight length distribution (approximate BG3 combat):
  round 1:  5%   (rare one-round stomp)
  round 2:  30%
  round 3:  25%
  round 4:  15%
  round 5:  10%
  round 6:  6%
  round 7:  4%
  round 8+: 5%

Usage:
  python3 tools/sim_reinforce_odds.py
  python3 tools/sim_reinforce_odds.py --party 8 --diff honour
  python3 tools/sim_reinforce_odds.py --set BASE=2 --set PRESSURE_CAP=25
  python3 tools/sim_reinforce_odds.py --csv /tmp/odds.csv
"""

import argparse
import random
import sys
from collections import Counter

DEFAULTS = {
    "BASE": 2.0,
    "STACK_MIN": 1.5,
    "STACK_MAX": 4.0,
    "PRESSURE_CAP": 25.0,
    "PARTY_BASE": 4,
    "DIFF_MUL": {"baseline": 1.0, "tactician": 1.5, "honour": 2.0},
    # arrival round windows: (min, max) -- wider and later than v2
    "WINDOW_TINY": (6, 12),    # party 1-2: very late
    "WINDOW_SMALL": (4, 8),    # party 3-4
    "WINDOW_MED": (3, 6),      # party 5-6
    "WINDOW_LARGE": (3, 5),    # party 7+: earlier but NOT round 2, spread R3-R5
    "SECOND_WAVE_MAX": 10,
    "ESC_ENABLE": True,
    "ESC_MIN_ROUND": 8,       # only genuinely long fights
    "ESC_PCT": 20,
    # fight length distribution: (round, cumulative_weight)
    "FIGHT_LEN": [(1, 5), (2, 35), (3, 60), (4, 75), (5, 85), (6, 91), (7, 95), (8, 98), (10, 100)],
    # weighted arrival: if W_WEIGHTED, draw from triangular distribution
    # peaking at W_PEAK[party_tier] within the window, instead of uniform
    "W_WEIGHTED": False,
    "W_PEAK_TINY": 6,       # party 1-2 peak round
    "W_PEAK_SMALL": 5,      # party 3-4
    "W_PEAK_MED": 4,        # party 5-6
    "W_PEAK_LARGE": 3,      # party 7+
}


def sample_fight_length(rng, cfg):
    r = rng.randint(1, 100)
    for rnd, cum in cfg["FIGHT_LEN"]:
        if r <= cum:
            return rnd
    return 10


def window_for_party(party, cfg):
    if party <= 2:
        return cfg["WINDOW_TINY"]
    if party <= 4:
        return cfg["WINDOW_SMALL"]
    if party <= 6:
        return cfg["WINDOW_MED"]
    return cfg["WINDOW_LARGE"]


def peak_for_party(party, cfg):
    if party <= 2:
        return cfg["W_PEAK_TINY"]
    if party <= 4:
        return cfg["W_PEAK_SMALL"]
    if party <= 6:
        return cfg["W_PEAK_MED"]
    return cfg["W_PEAK_LARGE"]


def draw_arrival(rng, party, cfg):
    """Draw an arrival round. Uniform within window, or triangular peaking at
    the party-tier peak round when W_WEIGHTED is set."""
    wmin, wmax = window_for_party(party, cfg)
    if not cfg["W_WEIGHTED"]:
        return rng.randint(wmin, wmax)
    peak = max(wmin, min(wmax, peak_for_party(party, cfg)))
    # triangular distribution on [wmin, wmax] with mode at peak
    # sample via inverse CDF using two uniform draws
    u = rng.random()
    span_lo = peak - wmin
    span_hi = wmax - peak
    total = span_lo + span_hi
    if total == 0:
        return wmin
    fc = span_lo / total  # CDF at peak
    if u < fc:
        # left side: linear from wmin to peak
        return int(round(wmin + (peak - wmin) * (u / fc) ** 0.5)) if fc > 0 else wmin
    else:
        # right side: linear from peak to wmax
        return int(round(peak + (wmax - peak) * (1 - ((1 - u) / (1 - fc)) ** 0.5))) if fc < 1 else wmax


def simulate(party, diff, fights, cfg, seed=None):
    rng = random.Random(seed) if seed is not None else random
    diff_mul = cfg["DIFF_MUL"][diff]
    party_factor = party / cfg["PARTY_BASE"]

    pressure = 0.0
    opening_scheduled = 0   # roll won, wave scheduled
    opening_landed = 0      # wave actually arrived (fight lasted long enough)
    opening_rounds = Counter()
    second_waves = 0
    esc_hits = 0
    fights_any = 0
    fights_clean = 0
    trigger_gaps = []
    since_trigger = 0
    fights_reaching = Counter()  # how many fights reached each round

    for _ in range(fights):
        since_trigger += 1
        flen = sample_fight_length(rng, cfg)
        for r in range(1, flen + 1):
            fights_reaching[r] += 1
        got_any = False

        chance = cfg["BASE"] + pressure
        if rng.randint(1, 100) <= chance:
            opening_scheduled += 1
            trigger_gaps.append(since_trigger)
            since_trigger = 0
            arrival = draw_arrival(rng, party, cfg)
            if arrival <= flen:
                opening_landed += 1
                opening_rounds[arrival] += 1
                got_any = True
                sw = rng.randint(0, cfg["SECOND_WAVE_MAX"])
                if rng.randint(1, 100) <= sw:
                    second_waves += 1
            pressure = 0.0
        else:
            gain = rng.uniform(cfg["STACK_MIN"], cfg["STACK_MAX"]) * party_factor * diff_mul
            pressure = min(cfg["PRESSURE_CAP"], pressure + gain)

        if cfg["ESC_ENABLE"] and flen >= cfg["ESC_MIN_ROUND"]:
            if rng.randint(1, 100) <= cfg["ESC_PCT"]:
                esc_hits += 1
                got_any = True

        if got_any:
            fights_any += 1
        else:
            fights_clean += 1

    avg_gap = sum(trigger_gaps) / len(trigger_gaps) if trigger_gaps else float("inf")
    return {
        "party": party, "diff": diff, "fights": fights,
        "opening_scheduled": opening_scheduled,
        "opening_landed": opening_landed,
        "pct_scheduled": 100.0 * opening_scheduled / fights,
        "pct_landed": 100.0 * opening_landed / fights,
        "pct_any": 100.0 * fights_any / fights,
        "pct_clean": 100.0 * fights_clean / fights,
        "second_waves": second_waves,
        "esc_hits": esc_hits,
        "pct_esc": 100.0 * esc_hits / fights,
        "opening_rounds": dict(sorted(opening_rounds.items())),
        "avg_gap": avg_gap,
        "max_gap": max(trigger_gaps) if trigger_gaps else 0,
        "fights_reaching": dict(sorted(fights_reaching.items())),
    }


def print_result(r):
    print(f"\n=== party {r['party']:>2}, {r['diff']:<10} ({r['fights']} fights) ===")
    print(f"  wave scheduled: {r['pct_scheduled']:5.1f}%  (avg 1 in {r['avg_gap']:.1f}, max gap {r['max_gap']})")
    print(f"  wave landed:    {r['pct_landed']:5.1f}%  (fight ended before arrival = no-show)")
    print(f"  escalation:     {r['pct_esc']:5.1f}%")
    print(f"  second waves:   {r['second_waves']}")
    print(f"  ANY reinforce:  {r['pct_any']:5.1f}%")
    print(f"  clean fights:   {r['pct_clean']:5.1f}%")
    if r["opening_rounds"]:
        total = sum(r["opening_rounds"].values())
        dist = "  ".join(f"R{k}:{100*v/total:.0f}%" for k, v in sorted(r["opening_rounds"].items()))
        print(f"  arrival rounds:  {dist}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--party", type=int, default=None)
    ap.add_argument("--diff", default="honour", choices=["baseline", "tactician", "honour"])
    ap.add_argument("--fights", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--csv", default=None)
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    args = ap.parse_args()

    cfg = dict(DEFAULTS)
    cfg["DIFF_MUL"] = dict(DEFAULTS["DIFF_MUL"])
    for kv in args.set:
        k, _, v = kv.partition("=")
        if k in cfg:
            v = v.strip()
            if v.startswith("(") and v.endswith(")"):
                cfg[k] = tuple(int(x) for x in v[1:-1].split(","))
            elif k == "DIFF_MUL":
                cfg[k] = {dk: float(dv) for dk, dv in
                          (p.split(":") for p in v.split(","))}
            else:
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

    if args.csv:
        import csv
        with open(args.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["party","diff","pct_scheduled","pct_landed","pct_esc",
                        "pct_any","pct_clean","second_waves","avg_gap","max_gap"])
            for r in results:
                w.writerow([r["party"],r["diff"],f"{r['pct_scheduled']:.1f}",
                            f"{r['pct_landed']:.1f}",f"{r['pct_esc']:.1f}",
                            f"{r['pct_any']:.1f}",f"{r['pct_clean']:.1f}",
                            r["second_waves"],f"{r['avg_gap']:.1f}",r["max_gap"]])
        print(f"\nCSV -> {args.csv}")

    print("\n=== summary ===")
    print(f"{'party':>6} {'diff':>10} {'sched%':>7} {'land%':>6} {'esc%':>5} {'any%':>6} {'clean%':>7} {'1inN':>6} {'maxGap':>7}")
    for r in results:
        print(f"{r['party']:>6} {r['diff']:>10} {r['pct_scheduled']:>6.1f}% "
              f"{r['pct_landed']:>5.1f}% {r['pct_esc']:>4.1f}% {r['pct_any']:>5.1f}% "
              f"{r['pct_clean']:>6.1f}% {r['avg_gap']:>5.1f} {r['max_gap']:>7}")


if __name__ == "__main__":
    main()
