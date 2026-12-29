#!/usr/bin/env python3
"""Deterministic mob HP range report for ChaosReinforcements (owner ask 2026-12-27).

Prints health-pool ranges for lvl 1-12 in two categories -- HUMANOIDS (CHAOST
class-team templates) and MONSTERS (native CreatureDB pool) -- plus a vanilla
PLAYER reference band, the current spawn-level gates, and (v4.4) humanoid
HEALTHBOOST-cut scenario tables.

v4.1 guardrail B is modeled: humanoids SKIP CHAOS_HONOUR_BOOST (live humanoid
stack = base + HEALTHBOOST, leaders add CHAOS_VIT_3); monsters keep the full
honour stack. The gate mirror (first_host_level) reflects passesGate as of
v4.4: native lvl>=5 needs host>=5, and untagged entries are held to the lvl-3
ceiling GATES[min(host,3)] while host<5.

Run from the repo root:  python3 tools/mob_hp_ranges.py [--variant core|extended|all]
                                                [--md REPORT.md] [--level N]

Model (matches the owner's documented stack, HANDOVER 2026-11-30 v3.75 entry):
    HP = base * (1 + sum of IncreaseMaxHP %) + sum of IncreaseMaxHP dice
Percentages are treated as ADDITIVE on the base and dice are added after the
percentage (owner's "~30% + 3d20" model). If the engine instead multiplies
percent sources or applies % after flat dice, results shift by a few percent --
see docs/honour-hp-guardrails.md for the caveats.

Dice roll once per character at status application and persist in the save
(GOTCHAS section 4), so min/avg/max here are per-mob stable ranges, not per-hit.

Data sources (all repo-local, read-only):
  - CHAOST base HP .... mods/chaos-reinforcements/Public/ChaosReinforcements/
                         Stats/Generated/Data/CHAOS_Teams.txt (Vitality +
                         Progressions per entry) + tools/ucl_progressions_digest.json
                         (flat per-level IncreaseMaxHP grants of the referenced
                         tables — regenerated from our LIFTED
                         Public/ChaosReinforcements/Progressions/Progressions.lsx
                         by tools/lift_ucl_progressions.py's pipeline; originally
                         UCL's tables, see tools/ucl_lift_map.json)
  - Monster base HP ... mods/.../ScriptExtender/Lua/Server/CreatureDB.lua (hp/lvl tags)
  - HEALTHBOOST_HARDCORE
      vanilla ......... bg3-vanilla-data/Shared/.../Status_BOOST.txt
      repo override ... GustavDev/Stats/Generated/Data/Status_BOOST.txt (active entry)
      which variant ... variant-review/v3-flags.txt (flag on the HEALTHBOOST_HARDCORE line)
  - CHAOS_HONOUR_BOOST
      CHAOS_VIT tiers . mods/.../Stats/Generated/Data/CHAOS_Boosts.txt
  - Level gates ....... Common.lua constants (LEVEL_JITTER / OVERLEVEL_TOLERANCE /
                         SOFT_CAP_LEVEL / TEAM_MIN_LEVEL), parsed from source
  - Player reference .. hardcoded below; provenance: Shared.pak
                         Public/Shared/ClassDescriptions/ClassDescriptions.lsx
                         (BaseHp/HpPerLevel per class), extracted with:
                         dotnet tools/divine-cli/Divine.dll -a extract-package -g bg3 \
                           -s "<Data>/Shared.pak" -d OUT -x "*ClassDescriptions*"
                         Player HP model: BaseHp + CONmod + (L-1)*(HpPerLevel + CONmod)
                         (verified against owner report: lvl3 Gale(wizard) 20 HP,
                         Shadowheart(cleric) 24 HP at CON 14).
"""
import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------- player curve
# class -> (BaseHp, HpPerLevel) from vanilla ClassDescriptions.lsx (see header)
PLAYER_CLASSES = {
    "Wizard/Sorcerer (d6)": (6, 4),
    "Bard/Cleric/Druid/Monk/Rogue/Warlock (d8)": (8, 5),
    "Fighter/Paladin/Ranger (d10)": (10, 6),
    "Barbarian (d12)": (12, 7),
}
CON_STEPS = (10, 14, 16)          # CON scores sampled for the reference band

# v4.4 ships "no HEALTHBOOST for humanoids" (owner pick 2026-12-28). Obs 027-9 proved
# RemoveStatus alone is undone by difficulty reapplication; obs 027-10b proved the shipped
# CHAOS_HUMANOID_HP_GUARD StatusImmunity status clears/prevents the whole instance instead
# (percentage AND rolled dice, plus its attack/DC boosts). Live humanoid stack is therefore
# pure base (+ CHAOS_VIT_3 for leaders). 0.0 = full removal. Production readback is still
# required after the next pak install; the runtime probe is not a packed-build witness.
SHIPPED_HUMANOID_HB_SCALE = 0.0


def conmod(con):
    return (con - 10) // 2


def player_hp(base_hp, hp_per_level, con, level):
    m = conmod(con)
    return base_hp + m + (level - 1) * (hp_per_level + m)


# ---------------------------------------------------------------- boost parsing
def parse_increase_max_hp(boosts_string):
    """Parse a Boosts string -> (pct_fraction, dice) where dice = list of (n, d).

    Supports the vanilla-proven forms (GOTCHAS section 4): flat % (30%),
    flat dice (2d20, -2d8) and flat ints (9). A flat int is treated as n d1.
    """
    pct = 0.0
    dice = []
    for tok in boosts_string.split(";"):
        tok = tok.strip()
        m = re.fullmatch(r"IncreaseMaxHP\(([^)]*)\)", tok)
        if not m:
            continue
        arg = m.group(1).strip()
        pm = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)%", arg)
        if pm:
            pct += float(pm.group(1)) / 100.0
            continue
        dm = re.fullmatch(r"([+-]?)(\d+)d(\d+)", arg)
        if dm:
            n = int(dm.group(2)) * (-1 if dm.group(1) == "-" else 1)
            dice.append((n, int(dm.group(3))))
            continue
        fm = re.fullmatch(r"([+-]?\d+)", arg)
        if fm:
            dice.append((int(fm.group(1)), 1))
    return pct, dice


def dice_min(dice):
    return sum(n if n > 0 else n * d for n, d in dice)


def dice_max(dice):
    return sum(n * d if n > 0 else n for n, d in dice)


def dice_avg(dice):
    return sum(n * (d + 1) / 2.0 for n, d in dice)


def stack(base, pct, dice):
    """HP range after applying pct (additive on base) + dice (added after)."""
    return (base * (1 + pct) + dice_min(dice),
            base * (1 + pct) + dice_avg(dice),
            base * (1 + pct) + dice_max(dice))


def fmt(triple):
    lo, avg, hi = triple
    return f"{lo:6.1f}/{avg:6.1f}/{hi:6.1f}"


def progressive(base_triple, steps):
    """Apply modifier steps cumulatively on the BASE (additive model):

    step k column = base*(1 + sum(pct_1..k)) + sum(dice_1..k), evaluated at the
    base range's min/avg/max. Matches the owner's documented "~30% + 3d20" stack.
    """
    out = []
    cpct, cdice = 0.0, []
    for pct, dice in steps:
        cpct += pct
        cdice = cdice + dice
        out.append((stack(base_triple[0], cpct, cdice)[0],
                    stack(base_triple[1], cpct, cdice)[1],
                    stack(base_triple[2], cpct, cdice)[2]))
    return out


# ---------------------------------------------------------------- stats files
def read_entry_block(text, entry_name, allow_commented=False):
    """Return the lines of the ACTIVE `new entry "NAME"` block (uncommented)."""
    lines = text.splitlines()
    blocks = []
    cur = None
    for ln in lines:
        s = ln.strip()
        if s.startswith("new entry"):
            if cur:
                blocks.append(cur)
            name = re.match(r'new entry "([^"]+)"', s)
            cur = {"name": name.group(1) if name else None, "lines": [], "commented": s.startswith("//")}
            continue
        if cur is not None:
            cur["lines"].append(ln)
    if cur:
        blocks.append(cur)
    for b in blocks:
        if b["name"] == entry_name and (allow_commented or not b["commented"]):
            return b["lines"]
    return None


def get_boosts_from_block(lines):
    """First UNCOMMENTED data "Boosts" line in a block."""
    for ln in lines:
        s = ln.strip()
        if s.startswith("//"):
            continue
        m = re.match(r'data "Boosts" "([^"]*)"', s)
        if m:
            return m.group(1)
    return None


def load_status_boosts(root):
    """-> dict with vanilla/override HEALTHBOOST_HARDCORE boosts + variant flag."""
    out = {}
    vanilla = root / "bg3-vanilla-data/Shared/Public/Shared/Stats/Generated/Data/Status_BOOST.txt"
    if vanilla.is_file():
        lines = read_entry_block(vanilla.read_text(encoding="utf-8", errors="replace"),
                                 "HEALTHBOOST_HARDCORE")
        if lines:
            out["vanilla"] = get_boosts_from_block(lines)
    override = root / "GustavDev/Stats/Generated/Data/Status_BOOST.txt"
    if override.is_file():
        lines = read_entry_block(override.read_text(encoding="utf-8", errors="replace"),
                                 "HEALTHBOOST_HARDCORE")
        if lines:
            out["override"] = get_boosts_from_block(lines)
    flags = root / "variant-review/v3-flags.txt"
    if flags.is_file():
        for ln in flags.read_text(encoding="utf-8", errors="replace").splitlines():
            if "entry HEALTHBOOST_HARDCORE" in ln and "flag=" in ln:
                out["flag"] = ln.rsplit("flag=", 1)[1].strip()
    return out


FLAG_VARIANTS = {
    "core": {"core"},
    "extended": {"extended", "dev"},
    "dev": {"dev"},
    "both": {"core", "extended", "dev"},
    "skip": set(),
}


def load_chaos_boosts(root):
    """-> dict name -> boosts string, for CHAOS_HONOUR_BOOST and CHAOS_VIT_*."""
    p = root / ("mods/chaos-reinforcements/Public/ChaosReinforcements/"
                "Stats/Generated/Data/CHAOS_Boosts.txt")
    text = p.read_text(encoding="utf-8", errors="replace")
    out = {}
    for name in ("CHAOS_HONOUR_BOOST", "CHAOS_VIT_1", "CHAOS_VIT_2", "CHAOS_VIT_3"):
        lines = read_entry_block(text, name)
        if lines:
            out[name] = get_boosts_from_block(lines)
    return out


# ---------------------------------------------------------------- CHAOST bases
def load_chaost_bases(root):
    """Parse CHAOS_Teams.txt -> {(build, level): (vitality, [prog uuids])}."""
    p = root / ("mods/chaos-reinforcements/Public/ChaosReinforcements/"
                "Stats/Generated/Data/CHAOS_Teams.txt")
    text = p.read_text(encoding="utf-8", errors="replace")
    entries = {}
    for m in re.finditer(r'new entry "(CHAOST_(\w+)_L(\d+))"(.*?)(?=\r?\nnew entry |\Z)',
                         text, re.S):
        full, build, lvl, body = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        vit = re.search(r'data "Vitality" "(\d+)"', body)
        prog = re.search(r'data "Progressions" "([^"]+)"', body)
        if vit and prog:
            entries[(build, lvl)] = (int(vit.group(1)),
                                     [u for u in prog.group(1).split(";") if u])
    return entries


def load_ucl_grants(root):
    """digest uuid -> {level: flat IncreaseMaxHP sum}."""
    p = root / "tools/ucl_progressions_digest.json"
    digest = json.loads(p.read_text(encoding="utf-8"))
    grants = {}
    for uuid, v in digest.items():
        per = {}
        for lvl, e in v.get("levels", {}).items():
            tot = 0
            for b in e.get("boosts", []):
                mm = re.fullmatch(r"IncreaseMaxHP\((\d+)\)", b.strip())
                if mm:
                    tot += int(mm.group(1))
            if tot:
                per[int(lvl)] = tot
        grants[uuid] = per
    return grants


def chaost_base(vitality, progs, grants, level):
    total = vitality
    for u in progs:
        for l, g in grants.get(u, {}).items():
            if l <= level:
                total += g
    return total


# ---------------------------------------------------------------- monster pool
HEAVY_TYPES = {"Dragon", "Giant", "Celestial"}


def load_gates_table(root):
    """Parse the GATES hp/ac/stat caps + HEAVY_LEVEL from Common.lua."""
    p = root / ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                "ScriptExtender/Lua/Server/Common.lua")
    text = p.read_text(encoding="utf-8", errors="replace")
    gates = {}
    m = re.search(r"GATES = \{(.*?)\n\}", text, re.S)
    if m:
        for gm in re.finditer(r"\[(\d+)\] = \{ stat = (\d+), ac = (\d+), hp = (\d+) \}", m.group(1)):
            gates[int(gm.group(1))] = {"stat": int(gm.group(2)),
                                       "ac": int(gm.group(3)),
                                       "hp": int(gm.group(4))}
    hl = re.search(r"^HEAVY_LEVEL = (\d+)", text, re.M)
    heavy_level = int(hl.group(1)) if hl else 5
    return gates, heavy_level


def load_monsters(root):
    """Parse CreatureDB.lua -> list of dicts (id, nm, hp, lvl, ea, type, ac, str, dex)."""
    p = root / ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                "ScriptExtender/Lua/Server/CreatureDB.lua")
    text = p.read_text(encoding="utf-8", errors="replace")
    out = []
    ctype = None
    for ln in text.splitlines():
        tm = re.match(r"\s*(\w+) = \{", ln)
        if tm and tm.group(1) not in ("CHAOS_DB",):
            ctype = tm.group(1)
        m = re.search(r'\{ id = "([^"]+)", hp = (\d+), cost = \d+(.*?)\}', ln)
        if not m:
            continue
        rest = m.group(3)

        def num(key):
            mm = re.search(rf"{key} = (\d+)", rest)
            return int(mm.group(1)) if mm else None

        lvl = num("lvl")
        nm = re.search(r'nm = "([^"]*)"', rest)
        out.append({
            "id": m.group(1),
            "hp": int(m.group(2)),
            "lvl": lvl,
            "nm": nm.group(1) if nm else "?",
            "ea": bool(re.search(r"ea = true", rest)),
            "type": ctype,
            "ac": num("ac"),
            "str": num("str"),
            "dex": num("dex"),
        })
    return out


def gate_cap(host, lvl):
    """Mirror of Common.lua levelGateCap (v4.1): no lvl>=5 while the host is < 5."""
    if host is not None and host < 5 and lvl is not None and lvl > 4:
        return 4
    return lvl


def first_host_level(e, gates, heavy_level, jitter):
    """Smallest host level whose pick gates (passesGate/gatedPool) allow this entry.

    Mirrors Common.lua passesGate as of v4.4: native lvl <= host+jitter; native
    lvl>=5 needs host>=5 (v4.1); at host levels with a GATES row also hp/ac/stat
    caps and an ExtraAttack ban; UNTAGGED entries (no lvl tag) are held to the
    lvl-3 ceiling GATES[min(host,3)] while host<5 (v4.4); heavy types need
    HEAVY_LEVEL. Untagged entries have no parsed native level, so the level gates
    never stop them -- only the ceiling and the post-spawn real-level backstop do.
    """
    for h in range(1, 13):
        if e["lvl"] is not None and e["lvl"] > h + jitter:
            continue
        if e["lvl"] is not None and e["lvl"] >= 5 and h < 5:
            continue
        if e["type"] in HEAVY_TYPES and h < heavy_level:
            continue
        g = gates.get(h)
        if e["lvl"] is None and h < 5:
            g = gates.get(min(h, 3))   # v4.4: untagged held to the lvl-3 ceiling
        if g:
            if e["hp"] > g["hp"]:
                continue
            if e["ac"] is not None and e["ac"] > g["ac"]:
                continue
            if max(e["str"] or 0, e["dex"] or 0) > g["stat"]:
                continue
            if e["ea"]:
                continue
        return h
    return None


# ---------------------------------------------------------------- level gates
def load_gate_constants(root):
    p = root / ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                "ScriptExtender/Lua/Server/Common.lua")
    text = p.read_text(encoding="utf-8", errors="replace")
    consts = {}
    for name in ("SOFT_CAP_LEVEL", "LEVEL_JITTER", "OVERLEVEL_TOLERANCE", "TEAM_MIN_LEVEL"):
        m = re.search(rf"^{name} = (\d+)", text, re.M)
        if m:
            consts[name] = int(m.group(1))
    m = re.search(r"^TEAM_MIN_LEVEL = (\d+)", text, re.M)
    # TEAM_MIN_LEVEL lives in Chaos.lua
    p2 = root / ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                 "ScriptExtender/Lua/Server/Chaos.lua")
    t2 = p2.read_text(encoding="utf-8", errors="replace")
    m2 = re.search(r"^local TEAM_MIN_LEVEL = (\d+)", t2, re.M)
    if m2:
        consts["TEAM_MIN_LEVEL"] = int(m2.group(1))
    return consts


# ---------------------------------------------------------------- report
def tri_minmax(vals):
    return min(vals), sum(vals) / len(vals), max(vals)


def build_report(root, variants, max_level=12, only_level=None):
    status = load_status_boosts(root)
    chaos = load_chaos_boosts(root)
    entries = load_chaost_bases(root)
    grants = load_ucl_grants(root)
    monsters = load_monsters(root)
    gates = load_gate_constants(root)
    gates_table, heavy_level = load_gates_table(root)
    jitter = gates.get("LEVEL_JITTER", 2)

    # resolve which HEALTHBOOST boosts each variant gets
    flag = status.get("flag", "extended")
    flag_variants = FLAG_VARIANTS.get(flag, {"extended", "dev"})
    hb = {}
    for v in variants:
        if v in flag_variants and status.get("override"):
            hb[v] = ("override", status["override"])
        else:
            hb[v] = ("vanilla", status.get("vanilla", ""))

    honour_pct, honour_dice = parse_increase_max_hp(chaos.get("CHAOS_HONOUR_BOOST", ""))
    vit3_pct, vit3_dice = parse_increase_max_hp(chaos.get("CHAOS_VIT_3", ""))

    L = []
    w = L.append
    w("# Mob HP ranges (deterministic report)")
    w("")
    w(f"Generated by tools/mob_hp_ranges.py from repo-local data. Model: "
      f"HP = base x (1 + sum%) + dice; percentages additive, dice after % "
      f"(owner's documented stack). Dice roll once per mob at application.")
    w("")
    w(f"HEALTHBOOST_HARDCORE flag in variant-review/v3-flags.txt: `{flag}` "
      f"-> override applies to variants {sorted(flag_variants) or 'none'}.")
    for v in variants:
        src, boosts = hb[v]
        w(f"- variant **{v}**: HEALTHBOOST_HARDCORE = {src} `{boosts}`")
    w(f"- CHAOS_HONOUR_BOOST (honour only): `{chaos.get('CHAOS_HONOUR_BOOST')}`")
    w(f"- CHAOS_VIT_3 (leader max tier): `{chaos.get('CHAOS_VIT_3')}`")
    w("")

    levels = [only_level] if only_level else range(1, max_level + 1)

    # ---- player reference
    w("## Player reference (vanilla class curve, fixed HP, no difficulty boosts)")
    w("")
    w("| lvl | " + " | ".join(f"{n} @CON14" for n in PLAYER_CLASSES) + " | band (CON 10-16) |")
    w("|" + "---|" * (len(PLAYER_CLASSES) + 2))
    for lvl in levels:
        row = [str(lvl)]
        band = []
        for name, (bh, hl) in PLAYER_CLASSES.items():
            row.append(str(player_hp(bh, hl, 14, lvl)))
            for con in CON_STEPS:
                band.append(player_hp(bh, hl, con, lvl))
        row.append(f"{min(band)}-{max(band)}")
        w("| " + " | ".join(row) + " |")
    w("")

    # ---- humanoids (CHAOST)
    w("## Humanoids (CHAOST class teams)")
    w("")
    w("v4.1 guardrail B: humanoids SKIP CHAOS_HONOUR_BOOST. v4.4 obs 027-10"
      " CHAOS_HUMANOID_HP_GUARD uses StatusImmunity to clear/prevent the whole"
      f" HEALTHBOOST_HARDCORE instance (scale {SHIPPED_HUMANOID_HB_SCALE:.2f}, percentage"
      " AND dice; obs 027-9 disproved RemoveStatus-only). Live humanoid stack = base"
      " (+ CHAOS_VIT_3 for leaders); the +HEALTHBOOST column applies the shipped scale"
      " and therefore equals base. Monsters below keep both boosts. Packed-production"
      " readback remains a separate acceptance gate.")
    w("")
    for v in variants:
        src, boosts = hb[v]
        hb_pct, hb_dice = parse_increase_max_hp(boosts)
        live_pct = hb_pct * SHIPPED_HUMANOID_HB_SCALE
        live_dice = hb_dice if SHIPPED_HUMANOID_HB_SCALE > 0 else []
        w(f"### Variant {v} (HEALTHBOOST: {src}) -- live stack, min/avg/max")
        w("")
        w(f"| lvl | builds | base | +HEALTHBOOST x{SHIPPED_HUMANOID_HB_SCALE:.2f} (shipped) | +leader VIT3 (base+VIT3) |")
        w("|---|---|---|---|---|")
        for lvl in levels:
            bases = []
            for (build, l), (vit, progs) in entries.items():
                if l == lvl:
                    bases.append(chaost_base(vit, progs, grants, lvl))
            if not bases:
                continue
            b = tri_minmax(bases)
            st1, st2 = progressive(b, [(live_pct, live_dice),
                                        (vit3_pct, vit3_dice)])
            w(f"| {lvl} | {len(bases)} | {fmt(b)} | {fmt(st1)} | {fmt(st2)} |")
        w("")

    # ---- humanoid HEALTHBOOST cut scenarios (v4.4 exploration, owner pick)
    w("## Humanoid HEALTHBOOST cut scenarios (v4.4 exploration)")
    w("")
    w("Owner pick 2026-12-28: a humanoid-specific HEALTHBOOST cut. Model: humanoids")
    w("receive `scale` x the HEALTHBOOST percentage (dice unscaled -- a Lua-side trim")
    w("status can only offset % cleanly). Live stack otherwise unchanged (no honour")
    w("boost for humanoids since v4.1; leaders add VIT3 on top, not shown here).")
    w("Cells are min/avg/max across the level's CHAOST builds.")
    w(f"NOTE: v4.4 ships scale {SHIPPED_HUMANOID_HB_SCALE:.2f} via RemoveStatus (whole")
    w("instance incl. dice), so live humanoids sit at pure base -- the live tables")
    w("above are the authority; these cells model a %-only trim for comparison.")
    w("")
    SCALES = (1.0, 0.75, 0.5, 0.25, 0.0)
    for v in variants:
        src, boosts = hb[v]
        hb_pct, hb_dice = parse_increase_max_hp(boosts)
        w(f"### Variant {v} (HEALTHBOOST {src}: `{boosts}`)")
        w("")
        w("| lvl | player band | " + " | ".join(f"scale {s:.2f}" for s in SCALES) + " |")
        w("|" + "---|" * (len(SCALES) + 2))
        for lvl in levels:
            bases = [chaost_base(vit, progs, grants, lvl)
                     for (build, l), (vit, progs) in entries.items() if l == lvl]
            if not bases:
                continue
            b = tri_minmax(bases)
            band = [player_hp(bh, hl, con, lvl)
                    for (bh, hl) in PLAYER_CLASSES.values() for con in CON_STEPS]
            cells = []
            for s in SCALES:
                lo = b[0] * (1 + hb_pct * s) + dice_min(hb_dice)
                av = b[1] * (1 + hb_pct * s) + dice_avg(hb_dice)
                hi = b[2] * (1 + hb_pct * s) + dice_max(hb_dice)
                cells.append(f"{lo:5.0f}/{av:5.0f}/{hi:5.0f}")
            w(f"| {lvl} | {min(band)}-{max(band)} | " + " | ".join(cells) + " |")
        w("")

    # ---- monsters (native pool)
    w("## Monsters (native CreatureDB pool, by native level tag)")
    w("")
    w("Native mobs display their native level. 'first host lvl' mirrors the live pick "
      "gates (Common.lua passesGate/gatedPool, as of v4.4): native lvl <= host+"
      f"{jitter}, native lvl>=5 needs host>=5 (v4.1), GATES hp/ac/stat caps and the "
      f"ExtraAttack ban at host levels {sorted(gates_table)}, untagged entries held to "
      f"the lvl-3 ceiling GATES[min(host,3)] while host<5 (v4.4), heavy types "
      f"(Dragon/Giant/Celestial) need host >= {heavy_level}. "
      "Untagged entries have no parsed native level, so the level gates never stop "
      "them -- only the ceiling and the post-spawn real-level backstop do.")
    w("")
    for v in variants:
        src, boosts = hb[v]
        hb_pct, hb_dice = parse_increase_max_hp(boosts)
        w(f"### Variant {v} (HEALTHBOOST: {src}) -- honour mode, progressive min/avg/max")
        w("")
        w("| native lvl | count | ea | base | +HEALTHBOOST | +HONOUR_BOOST | +leader VIT3 | first host lvl |")
        w("|---|---|---|---|---|---|---|---|")
        by_lvl = {}
        for e in monsters:
            by_lvl.setdefault(e["lvl"], []).append(e)
        for lvl in levels:
            grp = by_lvl.get(lvl)
            if not grp:
                continue
            hps = [e["hp"] for e in grp]
            b = tri_minmax(hps)
            st1, st2, st3 = progressive(b, [(hb_pct, hb_dice),
                                             (honour_pct, honour_dice),
                                             (vit3_pct, vit3_dice)])
            firsts = [first_host_level(e, gates_table, heavy_level, jitter) for e in grp]
            firsts = [f for f in firsts if f is not None]
            first = min(firsts) if firsts else "-"
            ea = sum(1 for e in grp if e["ea"])
            w(f"| {lvl} | {len(grp)} | {ea} | {fmt(b)} | {fmt(st1)} | {fmt(st2)} | {fmt(st3)} | {first} |")
        untagged = by_lvl.get(None)
        if untagged and not only_level:
            b = tri_minmax([e["hp"] for e in untagged])
            firsts = [first_host_level(e, gates_table, heavy_level, jitter) for e in untagged]
            firsts = [f for f in firsts if f is not None]
            first = min(firsts) if firsts else "-"
            ea = sum(1 for e in untagged if e["ea"])
            w(f"| untagged | {len(untagged)} | {ea} | {fmt(b)} | - | - | - | {first} |")
        w("")

    # ---- worst case per host level (the guardrail decision table)
    if not only_level:
        w("## Worst case per host (player) level -- extended variant")
        w("")
        w("For each host level: the beefiest native pool mob the live pick gates allow "
          "(first_host_level <= host) with its honour-stacked maximum (monsters keep the "
          "honour boost), the highest CHAOST team level teamLevelFor can roll and its "
          "LIVE maximum (v4.4: humanoids get no HEALTHBOOST_HARDCORE - pure base; "
          "leaders add VIT3), and the player HP band for comparison.")
        w("")
        w("| host | player band | worst native (base) | native honour max | worst ea native honour max | max team lvl | team max (base, v4.4) | leader max (base+VIT3) |")
        w("|---|---|---|---|---|---|---|---|")
        ext_pct, ext_dice = parse_increase_max_hp(hb.get("extended", ("", ""))[1])
        team_min = gates.get("TEAM_MIN_LEVEL", 3)
        for host in range(1, max_level + 1):
            band = [player_hp(bh, hl, con, host)
                    for (bh, hl) in PLAYER_CLASSES.values() for con in CON_STEPS]
            allowed = [e for e in monsters
                       if (lambda f: f is not None and f <= host)(
                           first_host_level(e, gates_table, heavy_level, jitter))]
            if allowed:
                worst = max(allowed, key=lambda e: e["hp"])
                wnative = f"{worst['nm']} ({worst['hp']})"
                native_max = stack(worst["hp"], ext_pct + honour_pct,
                                   ext_dice + honour_dice)[2]
            else:
                wnative, native_max = "-", 0
            ea_allowed = [e for e in allowed if e["ea"]]
            ea_max = (max(stack(e["hp"], ext_pct + honour_pct, ext_dice + honour_dice)[2]
                          for e in ea_allowed) if ea_allowed else 0)
            if host < team_min:
                w(f"| {host} | {min(band)}-{max(band)} | {wnative} | {native_max:.0f} "
                  f"| {ea_max:.0f} | - (team mode needs host>={team_min}) | - | - |")
                continue
            if host <= gates.get("SOFT_CAP_LEVEL", 2):
                team_max = host
            else:
                team_max = min(12, host + jitter)
            team_max = gate_cap(host, team_max)   # v4.1: no lvl>=5 vs host<5
            team_bases = [chaost_base(vit, progs, grants, team_max)
                          for (build, l), (vit, progs) in entries.items() if l == team_max]
            if team_bases:
                tbase = max(team_bases)
                # v4.4 shipped: humanoids get no HEALTHBOOST_HARDCORE (whole instance
                # removed) -> pure base; leaders add VIT3
                live_ext_pct = ext_pct * SHIPPED_HUMANOID_HB_SCALE
                live_ext_dice = ext_dice if SHIPPED_HUMANOID_HB_SCALE > 0 else []
                team_hmax = stack(tbase, live_ext_pct, live_ext_dice)[2]
                leader_lvl = min(12, host + jitter + gates.get("OVERLEVEL_TOLERANCE", 1))
                leader_lvl = gate_cap(host, leader_lvl)
                leader_bases = [chaost_base(vit, progs, grants, leader_lvl)
                                for (build, l), (vit, progs) in entries.items() if l == leader_lvl]
                lbase = max(leader_bases) if leader_bases else tbase
                leader_hmax = stack(lbase, live_ext_pct + vit3_pct,
                                    live_ext_dice + vit3_dice)[2]
                w(f"| {host} | {min(band)}-{max(band)} | {wnative} | {native_max:.0f} "
                  f"| {ea_max:.0f} | {team_max} | {team_hmax:.0f} | {leader_hmax:.0f} |")
            else:
                w(f"| {host} | {min(band)}-{max(band)} | {wnative} | {native_max:.0f} "
                  f"| {ea_max:.0f} | {team_max} | - | - |")
        w("")

    # ---- gates
    if not only_level:
        j = gates.get("LEVEL_JITTER", 2)
        t = gates.get("OVERLEVEL_TOLERANCE", 1)
        soft = gates.get("SOFT_CAP_LEVEL", 2)
        w("## Current spawn-level gates vs host (player) level")
        w("")
        w(f"Constants parsed from Common.lua/Chaos.lua: LEVEL_JITTER={j}, "
          f"OVERLEVEL_TOLERANCE={t}, SOFT_CAP_LEVEL={soft}, "
          f"TEAM_MIN_LEVEL={gates.get('TEAM_MIN_LEVEL', '?')}.")
        w("")
        w("| host lvl | max CHAOST team lvl (teamLevelFor) | max leader lvl | max native pick lvl | mob<=host gate would allow |")
        w("|---|---|---|---|---|")
        for host in range(1, max_level + 1):
            if host <= soft:
                team_max = host          # base + min(0, rand(-1,0))
            else:
                team_max = min(12, host + j)
            leader_max = min(12, host + j + t)
            native_max = host + j
            # v4.1 levelGateCap mirror: no lvl>=5 while host<5 (team, leader, native pick)
            team_max = gate_cap(host, team_max)
            leader_max = gate_cap(host, leader_max)
            native_max = gate_cap(host, native_max)
            w(f"| {host} | {team_max} | {leader_max} | {native_max} | {host} |")
        w("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--variant", choices=["core", "extended", "all"], default="all")
    ap.add_argument("--level", type=int, default=None, help="only report this level")
    ap.add_argument("--max-level", type=int, default=12)
    ap.add_argument("--md", default=None, help="also write the report to this file")
    args = ap.parse_args()

    here = Path(__file__).resolve()
    root = here.parent.parent
    if not (root / "mods").is_dir():
        root = Path.cwd()
    variants = ["core", "extended"] if args.variant == "all" else [args.variant]
    report = build_report(root, variants, args.max_level, args.level)
    print(report)
    if args.md:
        Path(args.md).write_text(report + "\n", encoding="utf-8")
        print(f"\nwritten: {args.md}", file=sys.stderr)


if __name__ == "__main__":
    main()
