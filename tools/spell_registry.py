#!/usr/bin/env python3
"""
spell_registry.py - the single source of truth for every spell we may assign:
game stats id -> (display name, BG3 spell level, classes that can learn it).

Why: owner playtests caught wrong-class / wrong-level spells on mobs
(a cleric with Call Lightning; a Goon's-Library warlock casting lvl-6
Sunbeam/Disintegrate). gen_teams.py calls validate() BEFORE generating any
templates - unknown ids, level mismatches and wrong-class assignments are
HARD errors, so the mistake can never reach the pak.

Levels are the real BG3 stat-entry values (data "Level", following `using`
chains) from the full vanilla pak census (Shared/Gustav/GustavX paks, all
layers incl. Honour, 2026-11-03). Class sets follow the class lists **as BG3
ships them** (bg3.wiki class spell-list pages, dumped to docs/wiki-spell-lists/)
- these deviate from the 5e PHB (e.g. BG3 druids get Thunderwave + Blight).
Where BG3 bends further we note it (e.g. warlock Chromatic Orb via the Kindly
invocation).

Usage:
  python3 tools/spell_registry.py            # print the table
  python3 tools/spell_registry.py --check    # validate tools/gen_teams.py
Levels refresh: re-dump pak Spell_*.txt and diff data "Level" (see HANDOVER).
"""
import pathlib
import re
import sys

# id -> (display name, BG3 spell level, classes)
# classes: 5e class names; "eldritch_knight"/"arcane_trickster" = 1/3 casters
# drawing from the wizard list. EVERY id + level below cross-checked against the
# vanilla pak census (using-chain resolved), 2026-11-03.
REGISTRY = {
    # ---- cantrips (level 0) ----
    "Projectile_AcidSplash":         ("Acid Splash", 0, {"arcane_trickster", "eldritch_knight", "sorcerer", "wizard"}),
    "Projectile_EldritchBlast":      ("Eldritch Blast", 0, {"warlock"}),
    "Projectile_FireBolt":           ("Fire Bolt", 0, {"arcane_trickster", "eldritch_knight", "sorcerer", "wizard"}),
    "Projectile_PoisonSpray":        ("Poison Spray", 0, {"arcane_trickster", "druid", "eldritch_knight", "sorcerer", "warlock", "wizard"}),
    "Shout_ProduceFlame":            ("Produce Flame", 0, {"cleric", "druid"}),  # BG3 ships it lvl 0
    "Target_Guidance":               ("Guidance", 0, {"cleric", "druid"}),
    "Target_MinorIllusion":          ("Minor Illusion", 0, {"arcane_trickster", "bard", "eldritch_knight", "sorcerer", "warlock", "wizard"}),
    "Target_SacredFlame":            ("Sacred Flame", 0, {"cleric"}),
    "Target_ThornWhip":              ("Thorn Whip", 0, {"druid"}),
    "Target_TollTheDead":            ("Toll the Dead", 0, {"arcane_trickster", "cleric", "eldritch_knight", "warlock", "wizard"}),
    "Target_ViciousMockery":         ("Vicious Mockery", 0, {"bard"}),

    # ---- 1st level ----
    "Projectile_ChromaticOrb_Acid":  ("Chromatic Orb", 1, {"eldritch_knight", "sorcerer", "warlock", "wizard"}),  # warlock: Kindly invocation (not on class lists)
    "Projectile_GuidingBolt":        ("Guiding Bolt", 1, {"cleric"}),
    "Projectile_IceKnife":           ("Ice Knife", 1, {"druid", "sorcerer", "wizard"}),
    "Projectile_MagicMissile":       ("Magic Missile", 1, {"wizard", "sorcerer", "eldritch_knight"}),
    "Shout_ArmsOfHadar":            ("Arms of Hadar", 1, {"warlock"}),
    "Shout_ArmorOfAgathys":         ("Armor of Agathys", 1, {"warlock"}),
    "Target_Bane":                   ("Bane", 1, {"cleric", "bard"}),
    "Target_Bless":                  ("Bless", 1, {"cleric", "paladin"}),
    "Target_Command_Halt_NPC":       ("Command", 1, {"cleric", "paladin"}),  # AI-friendly entry
    "Target_CureWounds":             ("Cure Wounds", 1, {"bard", "cleric", "druid", "paladin", "ranger"}),
    "Target_Goodberry":              ("Goodberry", 1, {"druid", "ranger"}),
    "Target_HealingWord":            ("Healing Word", 1, {"cleric", "druid", "bard"}),
    "Target_Hex":                    ("Hex", 1, {"warlock"}),
    "Target_HuntersMark":            ("Hunter's Mark", 1, {"ranger"}),
    "Target_MageArmor":              ("Mage Armor", 1, {"wizard", "sorcerer", "eldritch_knight"}),
    "Target_ShieldOfFaith":          ("Shield of Faith", 1, {"cleric", "paladin"}),
    "Target_Smite_Divine":           ("Divine Smite", 1, {"paladin"}),  # class FEATURE (not on the wiki spell list)
    "Target_Smite_Searing":          ("Searing Smite", 1, {"paladin"}),
    "Target_Smite_Thunderous":       ("Thunderous Smite", 1, {"paladin"}),
    "Zone_Thunderwave":              ("Thunderwave", 1, {"sorcerer", "wizard", "bard", "eldritch_knight", "druid"}),  # druid: BG3 list, not PHB (bg3.wiki druid page + owner's in-game druid)

    # ---- 2nd level ----
    # v3.70 WILD SHAPE (class feature, owner verdict: rolled druids never shifted - the mod
    # granted zero WildShape spells). The *_NPC_Moon forms are the AI-wired NPC variants
    # (AI_ONLY AI_HELPER_WILDSHAPE_MELEE, IsEnemySpell, bonus-action cost for Circle of the
    # Moon); the player-facing Shout_WildShape container has no AI wiring and is not used.
    "Shout_WildShape_Bear_NPC_Moon":      ("Wild Shape: Polar Bear", 2, {"druid"}),
    "Shout_WildShape_Spider_NPC_Moon":    ("Wild Shape: Spider", 2, {"druid"}),
    "Shout_WildShape_Wolf_Dire_NPC_Moon": ("Wild Shape: Dire Wolf", 2, {"druid"}),
    # v3.71 Moon L6 forms ("Druid Wild Shape Combat 6" vanilla list): bonus-action combat
    # variants, same AI_HELPER wiring via the `using` chain. NB the Panther id has a
    # lowercase 's' in "Wildshape" - vanilla's own inconsistency, kept verbatim.
    "Shout_Wildshape_Combat_Panther":     ("Wild Shape: Panther", 2, {"druid"}),   # from lvl 6
    "Shout_WildShape_Combat_Owlbear":     ("Wild Shape: Owlbear", 2, {"druid"}),   # from lvl 6
    "Projectile_ScorchingRay":       ("Scorching Ray", 2, {"eldritch_knight", "sorcerer", "wizard"}),
    "Shout_MirrorImage":             ("Mirror Image", 2, {"arcane_trickster", "sorcerer", "warlock", "wizard"}),
    "Shout_PassWithoutTrace":        ("Pass without Trace", 2, {"druid", "ranger"}),
    "Target_Barkskin":               ("Barkskin", 2, {"druid", "ranger"}),
    "Target_Blindness":              ("Blindness/Deafness", 2, {"bard", "cleric", "sorcerer", "wizard"}),
    "Target_Darkness":               ("Darkness", 2, {"eldritch_knight", "sorcerer", "warlock", "wizard"}),
    "Target_FlamingSphere":          ("Flaming Sphere", 2, {"druid", "wizard"}),
    "Target_HeatMetal":              ("Heat Metal", 2, {"bard", "druid"}),
    "Target_HoldPerson":             ("Hold Person", 2, {"arcane_trickster", "bard", "cleric", "druid", "sorcerer", "warlock", "wizard"}),
    "Target_MistyStep":              ("Misty Step", 2, {"wizard", "sorcerer", "warlock"}),
    "Target_Moonbeam":               ("Moonbeam", 2, {"druid"}),
    "Target_Shatter":                ("Shatter", 2, {"bard", "eldritch_knight", "sorcerer", "warlock", "wizard"}),
    "Target_SpiritualWeapon":        ("Spiritual Weapon", 2, {"cleric"}),
    "Target_SpikeGrowth":            ("Spike Growth", 2, {"druid", "ranger"}),
    "Target_WardingBond":            ("Warding Bond", 2, {"cleric"}),
    "Target_Web":                    ("Web", 2, {"sorcerer", "wizard"}),
    "Shout_Aid":                     ("Aid", 2, {"cleric", "paladin"}),

    # ---- 3rd level ----
    "Shout_HealingWord_Mass":        ("Mass Healing Word", 3, {"cleric"}),  # NOT BG3 druid (bg3.wiki druid list)
    "Shout_SpiritGuardians":         ("Spirit Guardians", 3, {"cleric"}),
    "Target_CallLightning":          ("Call Lightning", 3, {"druid"}),  # DRUID ONLY - never a cleric spell
    "Target_Fly":                    ("Fly", 3, set()),  # NOT on any BG3 class list (scrolls/items only) - keep out of kits

    # ---- 4th level ----
    "Target_Blight":                 ("Blight", 4, {"druid", "sorcerer", "warlock", "wizard"}),  # druid: BG3 list (bg3.wiki)
    "Target_ConjureElementals_Minor_Container": ("Conjure Minor Elemental", 4, {"druid", "wizard"}),  # v3.46 said 'absent' - wrong: id is Elementals_Minor_Container (search missed it)
    "Target_ConjureWoodlandBeings":  ("Conjure Woodland Beings", 4, {"druid"}),
    "Target_FreedomOfMovement":      ("Freedom of Movement", 4, {"bard", "cleric", "druid"}),
    "Target_IceStorm":               ("Ice Storm", 4, {"druid", "sorcerer", "wizard"}),
    "Wall_WallOfFire":               ("Wall of Fire", 4, {"druid", "sorcerer", "wizard"}),  # druid: BG3 list (bg3.wiki)

    # ---- 5th level ----
    "Target_ConjureElemental_Elemental_Fire_NPC": ("Conjure Elemental", 5, {"druid", "wizard"}),
    "Target_CureWounds_Mass":        ("Mass Cure Wounds", 5, {"bard", "cleric", "druid"}),
    "Target_FlameStrike":            ("Flame Strike", 5, {"cleric"}),
    "Target_InsectPlague":           ("Insect Plague", 5, {"cleric", "druid", "sorcerer"}),

    # ---- 6th level (need char lvl 11 = 6th slots) ----
    "Target_Heal":                   ("Heal", 6, {"cleric", "druid"}),
    "Zone_Sunbeam":                  ("Sunbeam", 6, {"druid", "sorcerer", "wizard"}),           # owner: warlock cast it - Goon's Library, not us
    "Projectile_Disintegrate":       ("Disintegrate", 6, {"wizard", "sorcerer"}),

    # ---- banned ids (exist in vanilla but must never be assigned) ----
    "Target_MAG_SpiritualWeapon":    ("Spiritual Weapon (magic-item variant)", 6, set()),
    # ^ Once-per-rest item version at lvl 6; use plain Target_SpiritualWeapon (lvl 2).
}

# gen_teams.py build key -> class (hexblade is a warlock build etc.)
BUILD_CLASS = {
    "cleric": "cleric",
    "druid": "druid", "druid_healer": "druid", "druid_shifter": "druid",
    "druid_caster": "druid",
    "wizard": "wizard", "sorcerer": "sorcerer",
    "warlock": "warlock", "hexblade": "warlock",
    "paladin": "paladin", "ranger": "ranger", "bard": "bard",
    "eldritch_knight": "eldritch_knight", "arcane_trickster": "arcane_trickster",
}

# cross-check exceptions (parse_wiki_spells --check):
# classes a spell is granted OUTSIDE the class spell lists (invocations etc.)
WIKI_EXCEPTIONS = {
    "Projectile_ChromaticOrb_Acid": {"warlock": "The Kindly invocation"},
}
# stats ids that model class FEATURES, not list spells (absent from wiki tables by design)
FEATURE_IDS = {"Target_Smite_Divine",
                # Wild Shape is a class FEATURE, absent from the wiki spell tables by design
                "Shout_WildShape_Bear_NPC_Moon",
                "Shout_WildShape_Spider_NPC_Moon",
                "Shout_WildShape_Wolf_Dire_NPC_Moon",
                "Shout_Wildshape_Combat_Panther",
                "Shout_WildShape_Combat_Owlbear"}


def _module_literal(path, name, consts=None):
    """Evaluate a module-level `NAME = {...}` from a python file; Name nodes
    listed in consts (pre-evaluated module dicts like FULL_SLOTS) resolve to them."""
    import ast
    consts = consts or {}

    def ev(node):
        if isinstance(node, ast.Name):
            if node.id in consts:
                return consts[node.id]
            raise ValueError(f"unknown name {node.id}")
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Dict):
            return {_evk(k): ev(v) for k, v in zip(node.keys, node.values)}
        if isinstance(node, ast.Tuple):
            return tuple(ev(e) for e in node.elts)
        if isinstance(node, ast.List):
            return [ev(e) for e in node.elts]
        if isinstance(node, ast.Set):
            return {ev(e) for e in node.elts}
        raise ValueError(f"malformed node {type(node).__name__}")

    def _evk(k):
        v = ev(k)
        return frozenset(v) if isinstance(v, set) else v

    tree = ast.parse(path.read_text())
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == name):
            return ev(node.value)
    raise KeyError(f"{name} not found in {path}")


def _module_keys(path, name):
    """Dict keys of a module-level `NAME = {...}` (values may be dict()/lambda)."""
    import ast
    tree = ast.parse(path.read_text())
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == name and isinstance(node.value, ast.Dict)):
            return [ast.literal_eval(k) for k in node.value.keys]
    raise KeyError(f"{name} not found in {path}")


def validate(gen_teams_path):
    """Hard-error if anything gen_teams.py would bake is unknown / wrong level /
    wrong class. Returns list of warnings."""
    p = pathlib.Path(gen_teams_path)
    errs, warns = [], []

    builds = _module_keys(p, "BUILDS")
    consts = {nm: _module_literal(p, nm)
              for nm in ("FULL_SLOTS", "HALF_SLOTS", "WARLOCK_SLOTS")}
    cats = _module_literal(p, "SPELL_CATS")
    cantrips = _module_literal(p, "CANTRIPS")
    roll_kits = _module_literal(p, "ROLL_KITS", consts)
    static = _module_literal(p, "SPELLS", consts)

    # kit keys must be real build names (catches the v3.44 "ranged" vs "ranger" typo)
    for src, table in (("SPELLS", static), ("ROLL_KITS", roll_kits)):
        for build in table:
            if build not in builds:
                errs.append(f"{src}[{build}]: not a BUILDS key (kit would never apply)")

    def spell(sid, where, want_class):
        ent = REGISTRY.get(sid)
        if ent is None:
            errs.append(f"{where}: {sid} not in spell_registry (add it with name/level/classes)")
            return None
        name, lvl, classes = ent
        if not classes:
            errs.append(f"{where}: {sid} ({name}) is BANNED in the registry "
                        f"(item/variant id - pick the real spell id)")
        if want_class and want_class not in classes:
            errs.append(f"{where}: {sid} ({name}) not castable by {want_class} "
                        f"(registry allows: {'/'.join(sorted(classes)) or 'nobody'})")
        return name, lvl, classes

    # ROLLED kits: priority-group tables, (sid, spell_level, pri)
    for catkey, groups in cats.items():
        cls = BUILD_CLASS.get(catkey, catkey)
        for gname, table in groups:
            for sid, lvl, _pri in table:
                ent = spell(sid, f"SPELL_CATS[{catkey}/{gname}]", cls)
                if ent and ent[1] != lvl:
                    errs.append(f"SPELL_CATS[{catkey}/{gname}]: {sid} declared spell "
                                f"level {lvl}, BG3 level is {ent[1]}")
    for catkey, table in cantrips.items():
        cls = BUILD_CLASS.get(catkey, catkey)
        for sid, _pri in table:
            ent = spell(sid, f"CANTRIPS[{catkey}]", cls)
            if ent and ent[1] != 0:
                errs.append(f"CANTRIPS[{catkey}]: {sid} is not a cantrip (BG3 level {ent[1]})")

    # STATIC kits: (min char level, sid)
    for build, (_ab, _curve, kit) in static.items():
        cls = BUILD_CLASS.get(build)
        for _need, sid in kit:
            spell(sid, f"SPELLS[{build}]", cls)

    # v3.70 form kits (Wild Shape etc.): build -> [(min char level, sid)], same gates
    form_kits = _module_literal(p, "FORM_KITS") if "FORM_KITS" in p.read_text() else {}
    for build, kit in form_kits.items():
        if build not in builds:
            errs.append(f"FORM_KITS[{build}]: not a BUILDS key (kit would never apply)")
            continue
        cls = BUILD_CLASS.get(build)
        for _need, sid in kit:
            spell(sid, f"FORM_KITS[{build}]", cls)

    if errs:
        raise SystemExit("spell_registry validation FAILED:\n  " + "\n  ".join(errs))
    return warns


def main():
    args = sys.argv[1:]
    here = pathlib.Path(__file__).resolve().parent
    if "--check" in args:
        validate(here / "gen_teams.py")
        print(f"spell_registry: OK ({len(REGISTRY)} spells; gen_teams.py kits all valid)")
        return
    rows = sorted(REGISTRY.items(), key=lambda kv: (kv[1][1], kv[1][0].lower()))
    print(f"{'Spell':32} {'GameID':45} {'Lvl':>3}  Classes")
    print("-" * 105)
    for sid, (name, lvl, classes) in rows:
        cs = "/".join(sorted(classes)) if classes else "BANNED"
        print(f"{name:32} {sid:45} {lvl:>3}  {cs}")


if __name__ == "__main__":
    main()
