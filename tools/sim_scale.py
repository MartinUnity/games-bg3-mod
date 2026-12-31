#!/usr/bin/env python3
"""OBS042 non-humanoid scaling — offline math sim + shipped-data drift check.

Parses the KNOBS from Common.lua (SCALE_*) and the generated statuses from
CHAOS_Boosts.txt, then:
  1. verifies the shipped data matches the design invariants (ladder completeness,
     band coverage for every host 1..50, weight sum, EA floor vs the GATES ea ban,
     cost factors sane), and
  2. prints the expected scaling table (points, stat gains, attack bonus, HP vs the
     player d8/CON14 curve HP(L) = 10 + 7*(L-1) — formula validated in
     docs/honour-hp-guardrails.md §2) for owner tuning.

Run: python3 tools/sim_scale.py   (exit 1 on any FAIL)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMON = ROOT / "mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/Common.lua"
BOOSTS = ROOT / "mods/chaos-reinforcements/Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Boosts.txt"

failures = []


def check(ok, label):
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


def main():
    lua = COMMON.read_text(encoding="utf-8")
    stats_txt = BOOSTS.read_text(encoding="utf-8")

    def const(name):
        m = re.search(rf"^{name}\s*=\s*(\d+)", lua, re.M)
        return int(m.group(1)) if m else None

    points_max = const("SCALE_POINTS_MAX")
    ea_min = const("SCALE_EA_MIN_HOST")
    m = re.search(r"SCALE_PRIO_W\s*=\s*\{([^}]*)\}", lua)
    weights = [float(x) for x in m.group(1).replace(" ", "").split(",") if x] if m else []
    hp_rows = [(int(h), s) for h, s in
               re.findall(r"\{\s*(\d+),\s*\"(CHAOS_SCALE_HP_\d)\"\s*\}", lua)]
    m = re.search(r"SCALE_COST_BANDS\s*=\s*\{(.*?)\n\}", lua, re.S)
    cost_rows = [(int(h), float(f)) for h, f in
                 re.findall(r"\{\s*(\d+),\s*([\d.]+)\s*\}", m.group(1))] if m else []
    check(len(hp_rows) >= 1, f"SCALE_HP_BANDS parsed ({len(hp_rows)} rows) — non-vacuous")
    check(len(cost_rows) >= 1, f"SCALE_COST_BANDS parsed ({len(cost_rows)} rows) — non-vacuous")

    check(points_max is not None and 0 < points_max <= 31, f"SCALE_POINTS_MAX sane ({points_max})")
    check(ea_min is not None and ea_min >= 5,
          f"SCALE_EA_MIN_HOST >= 5, aligned with the GATES native-ea ban ({ea_min})")

    def fconst(name):
        m = re.search(rf"^{name}\s*=\s*([\d.]+)", lua, re.M)
        return float(m.group(1)) if m else None

    ea_base = fconst("SCALE_EA_CHANCE_BASE")
    ea_step = fconst("SCALE_EA_CHANCE_STEP")
    check(ea_base is not None and 0 < ea_base <= 1,
          f"SCALE_EA_CHANCE_BASE in (0,1] ({ea_base})")
    check(ea_step is not None and ea_step > 0, f"SCALE_EA_CHANCE_STEP > 0 ({ea_step})")
    if None not in (ea_base, ea_step, ea_min):
        check(ea_base + ea_step * (10 - ea_min) >= 1.0,
              f"EA chance guaranteed by host 10 (reaches {ea_base + ea_step * (10 - ea_min):.2f})")
    check('p == "str" or p == "dex"' in lua,
          "EA caster exclusion (str/dex primary only) present in applyLevelScale")
    check(len(weights) == 3 and abs(sum(weights) - 1.0) < 1e-9,
          f"SCALE_PRIO_W sums to 1.0 ({weights})")

    # --- shipped statuses -----------------------------------------------------
    entries = dict(re.findall(r'new entry "(CHAOS_SCALE_[A-Z_0-9]+)".*?data "Boosts" "([^"]*)"',
                              stats_txt, re.S))
    tiers = [1, 2, 4, 8, 16]
    tokens = {"STR": "Strength", "DEX": "Dexterity", "CON": "Constitution",
              "INT": "Intelligence", "WIS": "Wisdom", "CHA": "Charisma"}
    missing = [f"CHAOS_SCALE_{c}_{t}" for c in tokens for t in tiers
               if f"CHAOS_SCALE_{c}_{t}" not in entries]
    check(not missing, f"all {len(tokens) * len(tiers)} ladder statuses shipped"
          + (f" — MISSING: {missing[:5]}" if missing else ""))
    bad_tok = [n for n, b in entries.items()
               if n.startswith("CHAOS_SCALE_") and "_HP_" not in n
               and not re.fullmatch(r"Ability\((Strength|Dexterity|Constitution|Intelligence|Wisdom|Charisma),\d+\)", b)]
    check(not bad_tok, f"ladder boosts are plain Ability(Token,N) ({len(bad_tok)} bad)")
    check(sum(tiers) >= (points_max or 0) and 1 in tiers,
          f"binary tiers cover 0..{points_max} (tiers {tiers})")

    def band_for(host, rows):
        for floor, val in sorted(rows, reverse=True):
            if host >= floor:
                return val
        return None

    missing_hp = [s for _, s in hp_rows if s not in entries]
    check(not missing_hp, f"all {len(hp_rows)} HP band statuses shipped"
          + (f" — MISSING: {missing_hp}" if missing_hp else ""))
    uncovered = [h for h in range(1, 51)
                 if h >= 5 and band_for(h, hp_rows) is None]
    check(not uncovered, f"every host 5..50 maps to an HP band (uncovered: {uncovered[:5]})")
    check(all(band_for(h, hp_rows) is None for h in (1, 2, 3, 4)),
          "host 1-4 intentionally has no HP band")

    cost_bad = [h for h in range(1, 51)
                if (band_for(h, cost_rows) or 1) < 1]
    check(not cost_bad, "cost factors >= 1 for all hosts")
    floors = sorted(h for h, _ in cost_rows)
    check(all(band_for(a, cost_rows) <= band_for(b, cost_rows)
              for a, b in zip(floors, floors[1:])),
          "cost factors non-decreasing with host")

    # --- expected-value table --------------------------------------------------
    def hp_expect(boosts, base_hp):
        pct = sum(int(p) for p in re.findall(r"IncreaseMaxHP\((\d+)%\)", boosts))
        dice = 0.0
        for a, b in re.findall(r"IncreaseMaxHP\((\d+)d(\d+)\)", boosts):
            dice += int(a) * (int(b) + 1) / 2
        return base_hp * (1 + pct / 100) + dice

    ARCH = [  # name, base hp, str, dex, con, wis, cha
        ("Boar", 11, 13, 11, 12, 9, 5),
        ("DisplacerBeast", 85, 18, 15, 16, 12, 8),
        ("MindFlayer(caster)", 71, 11, 12, 12, 17, 17),
    ]

    def prio(s, d, c, w, ch):
        off = {"str": s, "dex": d, "wis": w, "cha": ch}
        order = sorted(off, key=lambda k: -off[k])
        return order[0], "con", order[1]

    print("\nhost | pts | costX | EA% | playerHP(d8) | " +
          " | ".join(f"{n}:HP / atk+" for n, *_ in ARCH))
    for host in (1, 3, 5, 9, 12, 15, 20, 25, 30, 40, 50):
        pts = max(0, min(points_max, host - 2))
        cost = band_for(host, cost_rows) or 1
        php = 10 + 7 * (host - 1)
        cells = []
        for name, hp, s, d, c, w, ch in ARCH:
            p, sec, ter = prio(s, d, c, w, ch)
            gain = {"str": 0, "dex": 0, "con": 0, "wis": 0, "cha": 0}
            gain[p] += pts * weights[0]
            gain[sec] += pts * weights[1]
            gain[ter] += pts * weights[2]
            stat = {"str": s, "dex": d, "con": c, "wis": w, "cha": ch}
            best = max(("str", "dex", "wis", "cha"), key=lambda k: stat[k] + gain[k])
            score = round(stat[best] + gain[best])
            atk = 2 + (score - 10) // 2  # +2 proficiency (OBS042 screenshot) + ability mod
            band = band_for(host, hp_rows)
            ehp = hp_expect(entries[band], hp) if band else hp
            cells.append(f"{name}:{ehp:.0f} / +{atk}")
        ea_ch = 0.0
        if None not in (ea_base, ea_step, ea_min) and host >= ea_min:
            ea_ch = min(1.0, ea_base + ea_step * (host - ea_min))
        print(f"{host:4} | {pts:3} | {cost:5} | {ea_ch*100:3.0f}% | {php:12} | " + " | ".join(cells))

    print("\n" + ("ALL CHECKS PASS" if not failures else f"{len(failures)} FAILURES"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
