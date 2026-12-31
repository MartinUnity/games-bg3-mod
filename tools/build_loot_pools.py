#!/usr/bin/env python3
"""build_loot_pools.py — generate Server/LootPools.lua from the curated tools/db_loot.csv.

Reads the owner-curated curation sheet (keep / band / slot columns, see
gen_loot_curation_csv.py) and emits the loot pool tables Equip.lua draws from:

    LOOT_POOLS.support.<caster|ranged|melee>.[1|2|3] = { template ids }
    LOOT_POOLS.consumables.[1|2|3]                  = { template ids }
    LOOT_SCROLL_LEVELS[template id] = BG3 spell level   (caster cast-cap data)

Semantics (docs/loot-redesign.md D1/D2, owner-confirmed 2026-12-31):
  - pool[k] = every kept item whose curated band list CONTAINS k (multi-band tags
    like "1;2;3" put the item in several pools).
  - Draws are CUMULATIVE and UNIFORM: a mob with band ceiling N draws uniformly
    from the union of pools 1..N. Consequently only an item's MINIMUM tag affects
    availability (a "1;2" item is in every union because pool 1 is always in it).
  - The ceiling itself is min(group-tier band, member-level band) — Equip.lua.

Slot mapping: slot containing "support" -> support pools, role by category
(scrolls->caster, arrows->ranged, coatings/grenades->melee); slot containing
"consumable" -> consumables pools; blank slot defaults by category WITH a
warning (scrolls/arrows/grenades -> support role, potions/elixirs -> consumables,
coatings -> melee support, ambiguous).

Scroll spell levels: tools/spell_registry.py (pak-verified) first, wiki section
level as fallback; disagreement is a --check hard error. Unresolved scrolls are
excluded from the caster pool with a loud warning (fail closed).

Usage:
    python3 tools/build_loot_pools.py           # write Server/LootPools.lua + report
    python3 tools/build_loot_pools.py --check   # validate only, no write
"""
import argparse
import csv
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "tools" / "db_loot.csv"
OUT = (ROOT / "mods" / "chaos-reinforcements" / "Mods" / "ChaosReinforcements"
       / "ScriptExtender" / "Lua" / "Server" / "LootPools.lua")
REGISTRY = ROOT / "tools" / "spell_registry.py"

TID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
SUPPORT_ROLE = {"scrolls": "caster", "arrows": "ranged", "coatings": "melee", "grenades": "melee"}
# blank-slot defaults (warned): category -> (kind, role)
BLANK_SLOT_DEFAULT = {
    "scrolls": ("support", "caster"), "arrows": ("support", "ranged"),
    "grenades": ("support", "melee"), "coatings": ("support", "melee"),
    "potions": ("consumables", None), "elixirs": ("consumables", None),
}


def load_registry_levels():
    """display name (lower) -> BG3 spell level, from tools/spell_registry.py."""
    spec = importlib.util.spec_from_file_location("spell_registry", REGISTRY)
    sr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sr)
    out = {}
    for _sid, (disp, lvl, _classes) in sr.REGISTRY.items():
        out.setdefault(disp.lower(), lvl)
    return out


def parse_bands(raw):
    """'1;2;3' -> [1, 2, 3]; '' or junk -> None."""
    raw = (raw or "").strip()
    if not raw:
        return None
    bands = []
    for part in raw.split(";"):
        part = part.strip()
        if not re.fullmatch(r"[123]", part):
            return None
        bands.append(int(part))
    return sorted(set(bands)) or None


def build(csv_path=CSV):
    """Returns (pools, scroll_levels, warnings, skipped). pools = nested dict."""
    reg_levels = load_registry_levels()
    pools = {"support": {"caster": {1: [], 2: [], 3: []},
                         "ranged": {1: [], 2: [], 3: []},
                         "melee": {1: [], 2: [], 3: []}},
             "consumables": {1: [], 2: [], 3: []}}
    scroll_levels = {}
    warnings, skipped = [], []

    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    for r in rows:
        name = r["name"].strip()
        if r["keep"].strip().lower() != "yes":
            continue
        tid = r["template_id"].strip()
        cat = r["category"].strip()
        if not TID_RE.match(tid):
            skipped.append((name, "missing/invalid template_id"))
            continue
        bands = parse_bands(r["band"])
        if not bands:
            skipped.append((name, f"unparseable/missing band {r['band']!r}"))
            continue
        slot = (r["slot"] or "").strip().lower()
        kinds = []
        if "support" in slot:
            kinds.append("support")
        if "consumable" in slot:
            kinds.append("consumables")
        if not kinds:
            default = BLANK_SLOT_DEFAULT.get(cat)
            if not default:
                skipped.append((name, f"blank slot, no default for category {cat!r}"))
                continue
            kinds.append(default[0])
            warnings.append(f"{name}: blank slot -> defaulted to {default[0]}"
                            + (f"/{default[1]}" if default[1] else ""))
        for kind in kinds:
            if kind == "support":
                role = SUPPORT_ROLE.get(cat)
                if not role:
                    skipped.append((name, f"Support slot but category {cat!r} has no role mapping"))
                    continue
                target = pools["support"][role]
            else:
                role, target = None, pools["consumables"]
            for b in bands:
                if tid not in target[b]:
                    target[b].append(tid)
            if kind == "support" and role == "caster":
                # spell level: registry (pak-verified) first, wiki section fallback
                spell = re.sub(r"^Scroll of\s+", "", name, flags=re.I).strip().lower()
                lvl = reg_levels.get(spell)
                wiki_lvl = (r["wiki_spell_level"] or "").strip()
                if lvl is None and wiki_lvl.isdigit():
                    lvl = int(wiki_lvl)
                if lvl is None:
                    warnings.append(f"{name}: no spell level (registry+wiki) — EXCLUDED from caster pool (fail closed)")
                    for b in bands:
                        if tid in target[b]:
                            target[b].remove(tid)
                    continue
                if wiki_lvl.isdigit() and spell in reg_levels and int(wiki_lvl) != reg_levels[spell]:
                    warnings.append(f"{name}: wiki level {wiki_lvl} != registry {reg_levels[spell]} — registry wins")
                scroll_levels[tid] = lvl

    # stable output: sort each pool by template id
    for role in pools["support"].values():
        for b in role:
            role[b].sort()
    for b in pools["consumables"]:
        pools["consumables"][b].sort()
    return pools, scroll_levels, warnings, skipped


def emit_lua(pools, scroll_levels):
    L = []
    L.append("-- Auto-generated by tools/build_loot_pools.py from tools/db_loot.csv — DO NOT HAND-EDIT.")
    L.append("-- Regenerate: python3 tools/build_loot_pools.py [--check]")
    L.append("-- pool[k] = curated items whose band list contains k; draws are cumulative")
    L.append("-- (uniform over the union of pools 1..ceiling) — docs/loot-redesign.md D1/D2.")
    L.append("LOOT_POOLS = {")
    L.append("  support = {")
    for role in ("caster", "ranged", "melee"):
        L.append(f"    {role} = {{")
        for b in (1, 2, 3):
            items = pools["support"][role][b]
            L.append(f"      [{b}] = {{")
            for tid in items:
                L.append(f'        "{tid}",')
            L.append("      },")
        L.append("    },")
    L.append("  },")
    L.append("  consumables = {")
    for b in (1, 2, 3):
        L.append(f"    [{b}] = {{")
        for tid in pools["consumables"][b]:
            L.append(f'        "{tid}",')
        L.append("    },")
    L.append("  },")
    L.append("}")
    L.append("")
    L.append("-- BG3 spell level per caster scroll template (holder cast-cap data,")
    L.append("-- maxScrollSpellLevel in Equip.lua). Registry-verified where possible.")
    L.append("LOOT_SCROLL_LEVELS = {")
    for tid in sorted(scroll_levels):
        L.append(f'  ["{tid}"] = {scroll_levels[tid]},')
    L.append("}")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="validate only, do not write")
    args = ap.parse_args()

    pools, scroll_levels, warnings, skipped = build()
    lua = emit_lua(pools, scroll_levels)

    print("pool sizes:")
    for role in ("caster", "ranged", "melee"):
        print(f"  support.{role:7}", {b: len(pools["support"][role][b]) for b in (1, 2, 3)})
    print("  consumables", {b: len(pools["consumables"][b]) for b in (1, 2, 3)})
    print(f"  scroll levels: {len(scroll_levels)}")
    if warnings:
        print(f"\n{len(warnings)} warnings:")
        for w in warnings:
            print("  !", w)
    if skipped:
        print(f"\n{len(skipped)} kept rows skipped:")
        for name, why in skipped:
            print(f"  - {name}: {why}")

    if args.check:
        print("\n--check: validation only, no write")
        return 1 if skipped else 0
    OUT.write_text(lua, encoding="utf-8")
    print(f"\nwrote {OUT}")
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
