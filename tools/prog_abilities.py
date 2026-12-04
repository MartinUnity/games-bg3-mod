"""Audit the ability-score curve of every generated team build (gen_teams.py BUILDS).

Question it answers (owner report 2026-11-30): a lvl-7 hunter had 18 DEX and a lvl-8 one 22 —
i.e. +4 in one level instead of +2. Sources are the chained progression tables: our own
`asi_*` table grants Ability(X,2,20) at L4 and L8, and some class/feat tables grant their own
Ability(...) boost at the SAME level, so a build can double-dip.

Usage: python3 tools/prog_abilities.py <Progressions.lsx> [--verbose]
Reads BUILDS/UCL straight from tools/gen_teams.py (module import, main() is guarded).
"""
import re
import sys
import pathlib
import xml.etree.ElementTree as ET
from collections import defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gen_teams  # noqa: E402

ABILITY_RE = re.compile(r"Ability\((\w+),(-?\d+)(?:,(-?\d+))?\)")
FULL = {"STR": "Strength", "DEX": "Dexterity", "CON": "Constitution",
        "INT": "Intelligence", "WIS": "Wisdom", "CHA": "Charisma"}
SHORT = {v: k for k, v in FULL.items()}


def load_boosts(path):
    """table uuid -> level -> [(stat, amount, cap)]"""
    tree = ET.parse(path)
    out = defaultdict(lambda: defaultdict(list))
    for node in tree.iter("node"):
        if node.get("id") != "Progression":
            continue
        attrs = {a.get("id"): a.get("value") for a in node.findall("attribute")}
        uuid, boosts = attrs.get("TableUUID"), attrs.get("Boosts") or ""
        if not uuid or "Ability(" not in boosts:
            continue
        for stat, amt, cap in ABILITY_RE.findall(boosts):
            out[uuid][int(attrs.get("Level", "0"))].append(
                (stat, int(amt), int(cap) if cap else None))
    return out


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    boosts = load_boosts(argv[0])
    verbose = "--verbose" in argv

    print("%-22s %-6s %s" % ("build", "level", "ability gains (source)"))
    print("-" * 78)
    double = []
    for name, spec in gen_teams.BUILDS.items():
        chain = spec.get("prog") or []
        base = spec.get("stats") or {}
        per_level = defaultdict(list)     # level -> [(stat, amount, source)]
        for table in chain:
            uuid = gen_teams.UCL.get(table)
            if not uuid:
                print("!! %s: unknown table name %s" % (name, table))
                continue
            for lvl, entries in (boosts.get(uuid) or {}).items():
                for stat, amt, cap in entries:
                    per_level[lvl].append((stat, amt, table))
        if not per_level:
            continue
        for lvl in sorted(per_level):
            gains = per_level[lvl]
            by_stat = defaultdict(int)
            for stat, amt, _ in gains:
                by_stat[stat] += amt
            desc = ", ".join("%s+%d" % (SHORT.get(s, s), a) for s, a in sorted(by_stat.items()))
            srcs = ", ".join("%s(%s+%d)" % (t, SHORT.get(s, s), a) for s, a, t in gains)
            flag = ""
            for stat, total in by_stat.items():
                if total > 2:
                    flag = "   <== DOUBLE (+%d in one level)" % total
                    double.append((name, lvl, SHORT.get(stat, stat), total, srcs))
            print("%-22s L%-5d %-28s %s%s" % (name, lvl, desc, srcs if verbose else "", flag))

    print("\n== builds with a >+2 jump in a single level ==")
    if not double:
        print("none")
    for name, lvl, stat, total, srcs in double:
        print("  %-22s L%-3d %s +%d   [%s]" % (name, lvl, stat, total, srcs))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
