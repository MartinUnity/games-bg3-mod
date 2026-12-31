#!/usr/bin/env python3
"""Generate the OBS042 non-humanoid scaling status ladder into CHAOS_Boosts.txt.

Manages a marked block (BEGIN/END GENERATED SCALE LADDER) in
mods/chaos-reinforcements/Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Boosts.txt
— the PROVEN stats file for our statuses (stats categories are file-name keyed;
do not move these to a new filename without an audit check).

Levers live-confirmed by the OBS042 probe (docs/GOTCHAS.md §20):
- Ability(Stat,N) statuses move LIVE monster ability scores, and same-stat boosts
  from different statuses STACK additively -> a binary ladder (+1/+2/+4/+8/+16 per
  stat) composes any point total from few statuses.
- Ability(Con) does NOT move baked monster HP -> HP bands use IncreaseMaxHP
  (% + dice, both vanilla-proven).
Knobs are mirrored in Common.lua (SCALE_* constants) — keep in sync; the sim
tools/sim_scale.py parses BOTH files and fails on drift.

Usage: python3 tools/gen_scale_statuses.py [--check]
  default  : (re)write the marked block (idempotent), preserving CRLF.
  --check  : verify the block is up to date; exit 1 if stale.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "mods/chaos-reinforcements/Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Boosts.txt"
BEGIN = "// ===== BEGIN GENERATED SCALE LADDER - tools/gen_scale_statuses.py (do not edit by hand)"
END = "// ===== END GENERATED SCALE LADDER"

STATS = [("STR", "Strength"), ("DEX", "Dexterity"), ("CON", "Constitution"),
         ("INT", "Intelligence"), ("WIS", "Wisdom"), ("CHA", "Charisma")]
TIERS = [1, 2, 4, 8, 16]
# host floor -> (status, boosts, band label). host 1-4 intentionally has NO HP status
# (native stats + GATES are already appropriate there). Mirrors Common.lua SCALE_HP_BANDS.
HP_BANDS = [
    (5,  "CHAOS_SCALE_HP_2", "IncreaseMaxHP(75%);IncreaseMaxHP(1d20)",  "host 5-8"),
    (9,  "CHAOS_SCALE_HP_3", "IncreaseMaxHP(150%);IncreaseMaxHP(2d20)", "host 9-14"),
    (15, "CHAOS_SCALE_HP_4", "IncreaseMaxHP(250%);IncreaseMaxHP(3d20)", "host 15-24"),
    (25, "CHAOS_SCALE_HP_5", "IncreaseMaxHP(400%);IncreaseMaxHP(4d20)", "host 25-39"),
    (40, "CHAOS_SCALE_HP_6", "IncreaseMaxHP(600%);IncreaseMaxHP(6d20)", "host 40+"),
]
FLAGS = "DisableOverhead;DisableCombatlog;DisablePortraitIndicator"


def status_lines(name, boosts, comment=None):
    lines = []
    if comment:
        lines.append("// " + comment)
    lines += [
        f'new entry "{name}"',
        'type "StatusData"',
        'using "DIFFICULTY"',
        f'data "StackId" "{name}"',
        'data "StatusType" "BOOST"',
        f'data "Boosts" "{boosts}"',
        f'data "StatusPropertyFlags" "{FLAGS}"',
        "",
    ]
    return lines


def build_block():
    lines = [
        BEGIN,
        "// Binary Ability() ladder: a point total is applied as the tiers of its bit",
        "// decomposition (stacking across statuses live-confirmed, OBS042 / GOTCHAS sec.20).",
    ]
    for code, full in STATS:
        for t in TIERS:
            lines += status_lines(f"CHAOS_SCALE_{code}_{t}", f"Ability({full},{t})")
    lines.append("// HP bands (host floors mirror Common.lua SCALE_HP_BANDS; host 1-4: none).")
    for floor, name, boosts, label in HP_BANDS:
        lines += status_lines(name, boosts, f"{label} (floor {floor})")
    lines.append(END)
    return lines


def render(text):
    """Return the file text with the marked block inserted/replaced. CRLF-safe."""
    nl = "\r\n" if "\r\n" in text else "\n"
    block = nl.join(build_block()) + nl
    b = text.find(BEGIN)
    e = text.find(END, b + len(BEGIN)) if b >= 0 else -1
    if b >= 0 and e >= 0:
        rem = text[e + len(END):]
        if rem.startswith(nl):
            rem = rem[len(nl):]
        return text[:b] + block + rem
    if not text.endswith(nl):
        text += nl
    if not text.endswith(nl + nl):
        text += nl
    return text + block


def main():
    check = "--check" in sys.argv
    raw = TARGET.read_bytes()
    text = raw.decode("utf-8")
    new = render(text)
    n_ladder = len(STATS) * len(TIERS)
    if check:
        if new != text:
            print(f"STALE: {TARGET.name} scale ladder block is out of date "
                  f"(run tools/gen_scale_statuses.py)")
            return 1
        print(f"OK: scale ladder block up to date ({n_ladder} ladder + {len(HP_BANDS)} HP statuses)")
        return 0
    if new == text:
        print(f"unchanged ({n_ladder} ladder + {len(HP_BANDS)} HP statuses)")
        return 0
    TARGET.write_bytes(new.encode("utf-8"))
    print(f"wrote {TARGET.name}: {n_ladder} ladder + {len(HP_BANDS)} HP band statuses "
          f"({'CRLF' if b'\r\n' in new.encode() else 'LF'} preserved)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
