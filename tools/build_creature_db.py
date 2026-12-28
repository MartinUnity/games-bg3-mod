#!/usr/bin/env python3
"""Build Server/CreatureDB.lua: every generic, spawnable creature root template in the game,
tagged with creature type (Aberration..Undead) and base HP, for the ChaosReinforcements chaos engine.

Sources (all local, offline):
1. Root-template tables: _merged.lsf from Shared/SharedDev/Gustav/GustavDev/Honour/GustavX paks,
   converted to lsx XML via tools/divine.sh (extract-single-file + convert-resource -i lsf -o lsx)
   into /tmp/opencode/rt/*.lsx. Node attrs used: Name, MapKey (own guid), Stats, Type=="character".
2. Vanilla stats (repo-local bg3-vanilla-data/, fresh stats-only unpack; BG3_VANILLA overrides): stats entry -> `using` chain -> `_Type` parent + Vitality.
3. In-game root-template dump (profile Script Extender/Chaos_root_templates.txt): the ground truth
   for what GetAllRootTemplates actually contains (guid -> name). A DB entry must appear there,
   otherwise CreateAtObject cannot instantiate it.

Filters: only Type=="character", resolvable type, non-story/novelty names (S_*, bosses, named
NPCs, summons, wildshapes, civilians, hallucinations...).

Output: mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/CreatureDB.lua
Usage:  python3 tools/build_creature_db.py
"""
import os
import re
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RT = pathlib.Path("/tmp/opencode/rt")
LSX_FILES = ["merged.lsx", "shareddev.lsx", "gustav.lsx", "gustavdev.lsx", "honour.lsx", "gustavx.lsx"]
VANILLA = pathlib.Path(os.environ.get("BG3_VANILLA", str(ROOT / "bg3-vanilla-data")))
DUMP = pathlib.Path("/home/martin/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/"
                    "users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/"
                    "Chaos_root_templates.txt")
OUT = ROOT / "mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/CreatureDB.lua"

TYPESET = {"Aberration", "Beast", "Celestial", "Construct", "Dragon", "Elemental", "Fey",
           "Fiend", "Giant", "Humanoid", "Monstrosity", "Ooze", "Plant", "Undead"}

# name patterns that mark story/unique/novelty creatures we never want as generic chaos mobs
BAD_NAME = re.compile(
    r"(^S_|_S_|^UNI_|^SCL_|^TUT_|^ACT\d|^MO_|^DEN_|^LOW_|^UPP_|^CMP_|^WLD_|^GLO_|^QRY_|^DRD_|^MS_"
    r"|^QUEST_|^Footstep_|Elder_Brain|NetherBrain|Doppelganger|Shapechanger"
    r"|Boss|Raphael|Vlaakith|Gortash|Orin|Yugot|Endbringer|Absolute|Cazador|Kasster|Thaniel"
    r"|Companion|Summon|Wildshape|Portrait|Civilian|PlayerWildshape|Hallucination|Duplicity"
    r"|CreateUndead|Conjure"   # spell-products (summon lifecycle; the CreateUndead mummy
    r"|Mannequin|_Act\d|DrinkingBuddy|Cub\b|Dad\b|Pregnant|Tutorial|Children|Baby|Hunt|Dialog|Double"
    r"|Gazer_.*Mylac|Gazemaster|Woe_|Mephit_Grease_Young|Crippled"
    r"|^\[WIP\]|(^|_)CINE_|(^|_)CIN($|_)|(^|_)WIP_|TOBEDELETED"
    # newly exposed by the 2026-11-02 indentation fix (templates previously renamed by
    # child-node attrs were invisible): proxies, cinematics, critters, crowd/teaser
    # shells, act-3 story gnomes, and full dragons (adult red = hp 400 at native lvl 1
    # - passes every level gate; owner: no dragons off story)
    r"|^COL_|HitboxProxy|Crowd|Teaser|Combat_Test|Explosive|Tressym|FROG"
    r"|Dragon($|_)|^WYR_|(^|_)(Cat|Crab|Rabbit|Squirrel|Chicken)($|_)"
    r"|_TEMP($|_)|(^|_)(Brewer|Surgeon)($|_)"   # story NPC shells (Brewer_Jef_TEMP etc)
    r"|(^|_)(OX|Cow|Goat|Sheep|Pig|Chicken|Horse|Donkey|Camel|Mule)($|_)"   # livestock (OX_A spawned as a "warband")
    r"|^BHAAL_|HouseOfHope|Redcap_Pirate|Sharran_|DarkJusticiar|SteelWatcher|"
    r"DeathKnight|ApostleOfMyrkul|Dog_Ghost|FallenWizard|AnimateDead|WYR_Wyrmsway"
    r"|Ketheric|^MOO_|baptismTrigger|Form_Player|FindFamiliar|ConjureElemental|"
    r"DarkUrge|Slayer_A|Oathbreaker|^Brewer\b|Adamantine|Grym)", re.I)

# stats entries may also betray bossiness
BAD_STATS = re.compile(r"(Boss|Commander|General|Prince|Pope)", re.I)

# player-race humanoids (owner list: Human, Elf, Drow, Half-Elf, Half-Orc, Halfling,
# Dwarf, Gnome, Tiefling, Githyanki, Dragonborn) - only these may roll as neutral
# "travelers" in the wild; template names carry the race as the first segment
PLAYER_RACE = re.compile(
    r"^(BASE_)?(Humans|Elves|Dwarves|Duergar|DeepGnome|Halflings|Gnomes|Tieflings|"
    r"HalfElves|HalfOrcs|Githyanki|Dragonborn)_")

# passives that betray story-scripted NPCs (death scripts, location buffs, plot bonds);
# the template names above catch most, this catches the rest data-driven
BAD_PASSIVE = re.compile(
    r"EternalDebtors|BlushingMermaid|HouseOfGrief|Houndmaster|VisionOfShar|"
    r"ConsumeTheFaithful|NecroticAttacks_DeathKnight|SelfDestruct_SteelWatcher", re.I)

# hand-maintained owner blocklist (tools/db_blocklist.txt): exact template names,
# one per line, # comments - survives regeneration (unlike editing CreatureDB.lua)
BLOCKLIST_FILE = pathlib.Path(__file__).parent / "db_blocklist.txt"

def load_blocklist():
    if not BLOCKLIST_FILE.exists():
        return set()
    out = set()
    for line in BLOCKLIST_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.add(line.lower())
    return out



# hand-maintained owner threat table (tools/db_threat.txt): '<TemplateName> <multiplier>'
# per line, # comments - survives regeneration (unlike editing CreatureDB.lua).
# P1 #3 (owner design 2026-12-28): SEPARATE factors - one band-INDEPENDENT number per
# monster; the <lvl5/<lvl8 overlays stay budget-side (Common.lua levelBudgetFactor).
THREAT_FILE = pathlib.Path(__file__).parent / "db_threat.txt"

def load_threat():
    """name.lower() -> multiplier (> 0). Missing file / malformed lines fail open."""
    if not THREAT_FILE.exists():
        return {}
    out = {}
    for lineno, line in enumerate(THREAT_FILE.read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 2:
            print(f"db_threat.txt:{lineno}: expected '<name> <multiplier>', got {line!r} - skipped")
            continue
        name, raw = parts
        try:
            val = float(raw)
        except ValueError:
            print(f"db_threat.txt:{lineno}: bad multiplier {raw!r} - skipped")
            continue
        if val <= 0:
            print(f"db_threat.txt:{lineno}: multiplier must be > 0, got {raw!r} - skipped")
            continue
        out[name.lower()] = val
    return out


def threat_extra(name, threat):
    """CreatureDB.lua field fragment for one template ('' = fail-open 1.0, no field)."""
    val = threat.get(name.lower())
    if val is None or val == 1.0:
        return ""
    return f", threat = {val:g}"


def unmatched_threat(threat, names):
    """Threat rows matching no DB creature (typo / filtered / blocklisted) - NO effect."""
    known = {n.lower() for n in names}
    return sorted(n for n in threat if n not in known)


# Layer priority for stats merging (owner-approved 2026-12-28, regen review;
# see build/regen-review/regen-diff.md). Base game layers first — their
# definitions win field conflicts — then dev layers, the GustavX-era base
# module, and finally difficulty/photo layers. Larian override entries use
# SELF-`using` ("X using X" = inherit the same-named entry from a lower
# layer); the merge falls through those instead of reading them as infinite
# self-loops (the bug that dropped 31 entries when the fresh unpack gained
# the Honour/GustavX layers). (pak, layer) pairs in priority order; unknown
# layers sort last by path.
LAYER_PRIORITY = [
    ("Shared", "Shared"),
    ("Gustav", "Gustav"),
    ("Shared", "SharedDev"),
    ("Gustav", "GustavDev"),
    ("GustavX", "GustavX"),
    ("Gustav", "Honour"),
    ("GustavX", "HonourX"),
    ("GustavX", "PhotoMode"),
]


def layer_rank(f):
    """Priority index of a stats file (lower = processed first = wins)."""
    try:
        rel = f.relative_to(VANILLA)
        key = (rel.parts[0], rel.parts[2]) if len(rel.parts) > 2 else None
    except ValueError:
        key = None
    for i, pair in enumerate(LAYER_PRIORITY):
        if key == pair:
            return i
    return len(LAYER_PRIORITY)


STATS_FIELDS = ("Vitality", "Strength", "Dexterity", "Constitution", "Wisdom", "Charisma",
                "Armor", "Passives", "Level", "Proficiency Group", "UnarmedAttackAbility")


def _parse_stats_file(f):
    """One Character*.txt -> {entry name: {field: value, resist: {type: val}}}."""
    out = {}
    entry_re = re.compile(r'^new entry "([^"]+)"')
    using_re = re.compile(r'^using "([^"]+)"')
    fields = {f: re.compile(r'^data "%s" "([^"]*)"' % f) for f in STATS_FIELDS}
    resist_re = re.compile(r'^data "(\w+)Resistance" "(\w+)"')
    cur = None
    for line in f.read_text(errors="replace").splitlines():
        m = entry_re.match(line)
        if m:
            cur = m.group(1)
            out.setdefault(cur, {})
            continue
        m = resist_re.match(line)
        if m and cur is not None:
            out[cur].setdefault("resist", {})[m.group(1)] = m.group(2)
            continue
        if cur is None:
            continue
        if line.startswith("new "):
            cur = None
            continue
        m = using_re.match(line)
        if m and "using" not in out[cur]:
            out[cur]["using"] = m.group(1)
            continue
        for name, rx in fields.items():
            if name not in out[cur]:
                m = rx.match(line)
                if m:
                    out[cur][name] = m.group(1)
                    break
    return out


def load_stats():
    """Merge every layer's Character*.txt with explicit layer priority.

    Fields: first definition in priority order wins (base layers beat upper
    overrides; upper-layer-only fields still merge in). `using`: the first
    NON-SELF using in priority order wins — a self-using override
    ("X using X") falls through to the same-named entry in a lower layer
    (Larian's layer-inheritance idiom). Entries whose every definition
    self-uses keep the self-reference, so resolve_type still refuses them.
    """
    files = sorted(VANILLA.rglob("Stats/Generated/Data/Character*.txt"),
                   key=lambda f: (layer_rank(f), str(f)))
    per_file = [_parse_stats_file(f) for f in files]
    names, seen = [], set()
    for d in per_file:
        for n in d:
            if n not in seen:
                seen.add(n)
                names.append(n)
    entries = {}
    for n in names:
        merged, using = {}, None
        for d in per_file:
            if n not in d:
                continue
            for k, v in d[n].items():
                if k == "using":
                    if v != n and using is None:
                        using = v          # first non-self using wins
                elif k == "resist":
                    slot = merged.setdefault("resist", {})
                    for t, val in v.items():
                        slot.setdefault(t, val)
                else:
                    merged.setdefault(k, v)
        if using is None:
            for d in per_file:            # every definition self-uses (or none)
                if n in d and d[n].get("using") == n:
                    using = n
                    break
        if using is not None:
            merged["using"] = using
        entries[n] = merged
    return entries


def resolve_type(stats, entries, depth=0):
    e = entries.get(stats)
    if e is None or depth > 10:
        return None, None
    parent = e.get("using")
    if parent is None or parent == "_Base":
        return None, e.get("Vitality")
    t = parent.lstrip("_")
    if t.endswith("s"):  # vanilla uses plural parents, e.g. _Giants -> Giant
        t = t[:-1]
    if t in TYPESET:
        return t, e.get("Vitality")
    t2, hp2 = resolve_type(parent, entries, depth + 1)
    return t2, (e.get("Vitality") or hp2)


def resolve_field(stats, entries, field, depth=0):
    """Walk the `using` chain; the closest entry defining the field wins."""
    e = entries.get(stats)
    if e is None or depth > 10:
        return None
    v = e.get(field)
    if v is not None:
        return v
    parent = e.get("using")
    if parent is None or parent == "_Base":
        return None
    return resolve_field(parent, entries, field, depth + 1)


def immune_types(stats, entries):
    """effective damage immunities, inherited through the `using` chain
    (a child may override a parent's Immune back to Normal)."""
    acc, st, depth = {}, stats, 0
    while st and depth <= 10:
        e = entries.get(st)
        if e is None:
            break
        acc.update(e.get("resist", {}))
        st = e.get("using")
        if st == "_Base":
            break
        depth += 1
    return {t for t, v in acc.items() if v == "Immune"}


def load_dump_keys():
    keys, names = set(), {}
    if not DUMP.is_file():
        print(f"WARN: no in-game dump at {DUMP}; skipping instantiation check")
        return keys, names
    for line in DUMP.read_text(errors="replace").splitlines():
        parts = line.split("\t")
        if parts:
            keys.add(parts[0].strip())
            if len(parts) > 1:
                names[parts[0].strip()] = parts[1].strip()
    return keys, names


def scan_templates():
    """name -> (guid, statsname, levelOverride); attributes are alphabetical, so per node
    LevelOverride? -> MapKey (own guid) -> Name -> Stats -> Type; each MapKey opens a record.
    INDENTATION FIX (2026-11-02): template nodes carry CHILD nodes (visual body parts,
    footstep info...) whose own Name attributes (e.g. "Hand_r", "Hand_Right" inside
    the ettercap/hook-horror templates) used to bleed into the parent record and
    rename it - the DB shipped "Hand_r_<guid>" for BASE_Monstrosity_Ettercap.
    Only accept attributes at the SAME indent depth as the opening MapKey."""
    out = {}
    name_re = re.compile(r'<attribute id="Name" type="LSString" value="([^"]+)"')
    mapkey_re = re.compile(r'<attribute id="MapKey" type="FixedString" value="([^"]+)"')
    stats_re = re.compile(r'<attribute id="Stats" type="FixedString" value="([^"]*)"')
    type_re = re.compile(r'<attribute id="Type" type="FixedString" value="([^"]+)"')
    # root-template LevelOverride: the REAL native level of most monsters. The stats
    # block rarely carries `Level` (only 2 entries in the whole DB), which is why the
    # lvl gate missed the lvl-10 Orthon that reached a lvl-5 fight 2026-11-01.
    lvl_re = re.compile(r'<attribute id="LevelOverride" type="int32" value="(-?\d+)"')
    # ART attrs (v3.32, invisible Phase Spider 2026-11-01): body art is inherited via
    # ParentTemplateId UNLESS the node overrides it with an explicit EMPTY string.
    # BASE_Quadruped_Beast_Spider_Phase does exactly that (VisualTemplate="") -> spawned
    # invisible with a placeholder portrait (owner saw it 3x). Humanoid templates survive
    # an empty VisualTemplate only if they carry their own CharacterVisualResourceID
    # (race body art), so the drop rule is: VisualTemplate="" AND no own CVRID.
    # CVRID sorts BEFORE MapKey (pending buffer), VisualTemplate AFTER it.
    cvr_re = re.compile(r'<attribute id="CharacterVisualResourceID" type="FixedString" value="([^"]*)"')
    vis_re = re.compile(r'<attribute id="VisualTemplate" type="FixedString" value="([^"]*)"')

    def flush(cur):
        if cur.get("name") and cur.get("guid") and cur.get("type") == "character":
            vis_empty = cur.get("vis") == ""
            has_cvr = cur.get("cvr") not in (None, "", "00000000-0000-0000-0000-000000000000")
            out[cur["name"]] = (cur["guid"], cur.get("stats", ""), cur.get("lvl"),
                                vis_empty, has_cvr)

    for fn in LSX_FILES:
        p = RT / fn
        if not p.is_file():
            print(f"WARN: missing {p}")
            continue
        cur = {}
        cur_depth = None
        pending_lvl = None   # LevelOverride sorts BEFORE MapKey (attrs are alphabetical)
        pending_cvr = None   # CharacterVisualResourceID likewise (v3.32 art filter)
        for line in p.read_text(errors="replace").splitlines():
            indent = len(line) - len(line.lstrip("\t"))
            m = mapkey_re.search(line)
            if m:
                flush(cur)
                cur = {"guid": m.group(1), "lvl": pending_lvl, "cvr": pending_cvr}
                pending_lvl = None
                pending_cvr = None
                cur_depth = indent
                continue
            if cur_depth is None or indent != cur_depth:
                continue   # child-node attribute - never part of this template
            m = lvl_re.search(line)
            if m:
                pending_lvl = int(m.group(1))
                continue
            m = cvr_re.search(line)
            if m:
                pending_cvr = m.group(1)
                continue
            m = vis_re.search(line)
            if m and cur.get("guid"):
                cur["vis"] = m.group(1)
                continue
            m = name_re.search(line)
            if m and cur.get("guid"):
                cur["name"] = m.group(1)
                continue
            m = stats_re.search(line)
            if m and cur.get("guid"):
                cur["stats"] = m.group(1)
                continue
            m = type_re.search(line)
            if m and cur.get("guid"):
                cur["type"] = m.group(1)
        flush(cur)
    return out


def main():
    stats = load_stats()
    dump_keys, dump_names = load_dump_keys()
    templates = scan_templates()
    blocklist = load_blocklist()
    if blocklist:
        print(f"owner blocklist: {len(blocklist)} names")
    threat = load_threat()
    if threat:
        print(f"owner threat table: {len(threat)} entries")
    print(f"stats entries: {len(stats)}; root templates (character): {len(templates)}; dump keys: {len(dump_keys)}")

    rows = {}
    artless = []
    for name, (guid, statsname, tpl_lvl, vis_empty, has_cvr) in templates.items():
        if vis_empty and not has_cvr:
            artless.append(name)   # explicit empty VisualTemplate override, no race art
            continue
        if name.lower() in blocklist:
            continue
        if BAD_NAME.search(name) or BAD_STATS.search(statsname):
            continue
        if statsname not in stats:
            continue
        t, hp = resolve_type(statsname, stats)
        if not t or hp is None:
            continue
        try:
            hp = int(hp)
        except ValueError:
            continue
        # must be instantiable per the live dump
        if dump_keys and guid not in dump_keys:
            continue
        ac = resolve_field(statsname, stats, "Armor")
        strength = resolve_field(statsname, stats, "Strength")
        dex = resolve_field(statsname, stats, "Dexterity")
        con = resolve_field(statsname, stats, "Constitution")
        wis = resolve_field(statsname, stats, "Wisdom")
        cha = resolve_field(statsname, stats, "Charisma")
        passives = resolve_field(statsname, stats, "Passives") or ""
        if BAD_PASSIVE.search(passives):
            continue
        # owner rule: 3+ damage immunities = puzzle/special-fight mob (Grym), skip;
        # 1-2 are ordinary resistances - kept but recorded for the report/gates
        immunes = immune_types(statsname, stats)
        if len(immunes) >= 3:
            continue
        ea = "ExtraAttack" in passives
        level = resolve_field(statsname, stats, "Level")
        prof = resolve_field(statsname, stats, "Proficiency Group") or ""
        unarmed = resolve_field(statsname, stats, "UnarmedAttackAbility") or ""
        cost = max(1, round(hp / 10))
        try:
            level = int(level) if level else 1
        except ValueError:
            level = 1
        if tpl_lvl and tpl_lvl > level:
            level = tpl_lvl   # template LevelOverride (Orthon_A lvl 10 lives ONLY here)
        pr = bool(PLAYER_RACE.match(name))
        rows[name] = (guid, t, hp, cost, statsname, level, len(immunes),
                      ac, strength, dex, con, wis, cha, ea, prof, unarmed != "", pr)

    if artless:
        print(f"artless (empty VisualTemplate override, no own CVRID - invisible bodies): "
              f"{len(artless)}")
        print("  " + ", ".join(sorted(artless)))
    print(f"generic spawnable creatures: {len(rows)}")
    unmatched = unmatched_threat(threat, rows)
    if unmatched:
        print(f"WARNING: {len(unmatched)} db_threat.txt entries match no DB creature "
              f"(typo, filtered or blocklisted) - they have NO effect: {', '.join(unmatched)}")
    bytype = {}
    for name, (guid, t, hp, cost, sn, level, imm, ac, strength, dex, con, wis, cha, ea, prof, unarmed, pr) in rows.items():
        bytype.setdefault(t, []).append((name, guid, hp, cost, sn, level, imm, ac, strength, dex, con, wis, cha, ea, prof, unarmed, pr))
    for t in sorted(bytype):
        print(f"  {t}: {len(bytype[t])}")

    def num(v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return None

    def pretty(statsname):
        """Human-readable fallback display name (for mobs whose race resource has no
        name): CamelCase + underscores -> spaced words. 'HookHorror'->'Hook Horror'."""
        s = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", statsname)
        s = s.replace("_", " ")
        return re.sub(r"\s+", " ", s).strip()

    lines = ["-- Auto-generated by tools/build_creature_db.py - do not edit by hand.",
             "-- ChaosReinforcements creature DB: generic spawnable root templates,",
             "-- grouped by creature type. {id, hp, cost = hp/10, ac (Armor), str, dex, con,",
             "-- ea = ExtraAttack passive, prof = Proficiency Group, unarmed = UnarmedAttackAbility,",
             "-- threat = budget-cost multiplier from tools/db_threat.txt (P1 #3; omitted = 1.0),",
             "-- lvl = native level: stats Level OR root-template LevelOverride (v3.30 -",
             "--     the real one for most monsters; gated at pick time vs player level),",
             "-- nm = pretty stats name, the fallback display name for blank-named mobs",
             "-- (neither template nor stats carries DisplayName; the race resource usually",
             "-- does, but some (ettercap, hook horror, hobgoblin) render BLANK - Flavor.lua",
             "-- checks DisplayName at spawn and applies nm via SetStoryDisplayName).",
             "-- - NATIVE stat blocks; SetLevel does not rescale them. prof/unarmed drive",
             "-- equipment choice (innate attackers have no prof group at all).",
             "CHAOS_DB = {"]
    for t in sorted(bytype):
        lines.append(f"  {t} = {{")
        for name, guid, hp, cost, sn, level, imm, ac, strength, dex, con, wis, cha, ea, prof, unarmed, pr in sorted(bytype[t]):
            extra = f", nm = \"{pretty(sn)}\"" if pretty(sn) else ""
            extra += f", lvl = {level}" if level > 1 else ""
            extra += f", imm = {imm}" if imm > 0 else ""
            extra += f", ac = {num(ac)}" if num(ac) is not None else ""
            extra += f", str = {num(strength)}" if num(strength) is not None else ""
            extra += f", dex = {num(dex)}" if num(dex) is not None else ""
            extra += f", con = {num(con)}" if num(con) is not None else ""
            extra += f", wis = {num(wis)}" if num(wis) is not None else ""
            extra += f", cha = {num(cha)}" if num(cha) is not None else ""
            extra += ", ea = true" if ea else ""
            if unarmed:
                extra += ", unarmed = true"
            if pr:
                extra += ", pr = true"
            if prof and prof != "None":
                extra += f', prof = "{prof}"'
            extra += threat_extra(name, threat)
            lines.append(f'    {{ id = "{name}_{guid}", hp = {hp}, cost = {cost}{extra} }},')
        lines.append("  },")
    lines.append("}")
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    sys.exit(main())
