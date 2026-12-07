#!/usr/bin/env python3
"""Overview matrix of every weapon/armour in the game: what each one IS and what it CARRIES.

Answers the design question "does every class find something for its own ability at each
enchantment band, or only the specialised toys?"  Rows are item FAMILIES (WPN_Maul,
ARM_ChainMail_Body, ...) with one cell per ladder rung, so a whole ladder is readable at a
glance.  Class proficiencies and ability priorities come from
docs/wiki-dumps/class_weapons_and_armors.md (BG3 wiki dump).

What a rung carries (parsed from the resolved boost chain, so `using` inheritance counts):
  +N      real bonus: WeaponEnchantment for weapons, ArmorClass delta over the mundane piece
  stat    Ability(<abil>, n)
  dice    WeaponDamage(<n>d<x>, <type>)
  other   Skill/RollBonus/Advantage/Resistance/AC/ProficiencyBonus/CriticalHit/UnlockSpell
  pass    PassivesOnEquip / PassivesMainHand / PassivesOffHand

Usage:
  python3 tools/item_coverage.py                 # weapons + armour matrices
  python3 tools/item_coverage.py --classes       # per-class coverage + gap list
  python3 tools/item_coverage.py --csv out.csv    # every rung, every column (for spreadsheets)
  python3 tools/item_coverage.py --md docs/item-coverage.md
"""
import argparse
import collections
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_item_rarity as cir                     # noqa: E402

ROOT = cir.ROOT
WIKI = ROOT / "docs/wiki-dumps/class_weapons_and_armors.md"

# wiki phrase -> the token the stats files use in data "Proficiency Group"
TOKEN = {
    "simple weapons": "SimpleWeapons", "martial weapons": "MartialWeapons",
    "light armour": "LightArmor", "medium armour": "MediumArmor",
    "heavy armour": "HeavyArmor", "shields": "Shields",
}
ABILITY_WORDS = ("str", "dex", "con", "wis", "int", "cha")
ABILITY_FULL = {"str": "Strength", "dex": "Dexterity", "con": "Constitution",
                "wis": "Wisdom", "int": "Intelligence", "cha": "Charisma"}
# The wiki dump spells a couple of categories the wiki way ("Quarterstaves"), while the
# stats files use "Quarterstaffs": class tokens are matched against the real proficiency
# universe and corrected by near-match.
WIKI_TOKEN_FIX = {"Quarterstaves": "Quarterstaffs"}
# proficiencies every class effectively has (robes, boots, cloaks: no gate in stats)
UNIVERSAL = ["Universal"]
# boost names worth a column, in display order
OTHER = ("Skill", "RollBonus", "Advantage", "Resistance", "AC", "ProficiencyBonus",
         "CriticalHit", "SpellSaveDC", "UnlockSpell")


def load():
    entries, registry = [], {}
    for layer in cir.LAYERS:
        for rel in cir.ITEM_FILES:
            p = ROOT / layer / rel
            if p.exists():
                for e in cir.parse(p):
                    entries.append(e)
                    registry[e["name"]] = e
    vanilla = {}
    for e in entries:
        vanilla.setdefault(e["file"], cir.baseline_names(e["file"], cir.VANILLA_BASELINE))
    is_vanilla = lambda e: e["name"] in (vanilla.get(e["file"]) or set())
    return entries, registry, is_vanilla


def classes(universe=None):
    """{class: {abilities: [(word, 'primary'|...), ...], tokens: set()}} from the wiki dump.

    `universe` = the proficiency tokens the stats files actually use; unknown wiki
    spellings are corrected to their nearest real token (and reported on stderr).
    """
    out, current = {}, None
    if not WIKI.exists():
        return out
    for raw in WIKI.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("# "):
            current = line[2:].strip()
            out[current] = {"abilities": [], "tokens": set()}
            continue
        if not current:
            continue
        m = re.match(r"(Primary|Secondary|Tertiary) ability:\s*(\w+)", line, re.I)
        if m:
            out[current]["abilities"].append((m.group(2).lower(), m.group(1).lower()))
            continue
        if re.match(r"Equipment Proficienc", line, re.I):
            continue
        for phrase, token in TOKEN.items():
            if phrase in line.lower():
                out[current]["tokens"].add(token)
        # named categories: "Clubs Clubs, Daggers Daggers, ..." -> capitalised tokens
        for tok in re.findall(r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\s", line):
            cand = tok.replace(" ", "")
            if cand not in ("Light", "Medium", "Heavy", "Simple", "Martial", "Equipment",
                            "Prof", "Icon", "Png", "Armour", "Weapons"):
                out[current]["tokens"].add(cand + "s" if not cand.endswith("s") else cand)

    if universe:                                 # correct wiki spellings to real tokens
        import difflib
        seen = set()
        for c in out.values():
            fixed = set()
            for tok in c["tokens"]:
                tok = WIKI_TOKEN_FIX.get(tok, tok)
                if tok in universe:
                    fixed.add(tok)
                    continue
                near = difflib.get_close_matches(tok, sorted(universe), n=1, cutoff=0.78)
                if near:
                    seen.add(f"{tok} -> {near[0]}")
                    fixed.add(near[0])
                else:
                    seen.add(f"{tok} -> no such proficiency, dropped")
            c["tokens"] = fixed
        for note in sorted(seen):
            print(f"note: wiki proficiency token {note}", file=sys.stderr)
    return out


def rung(entry, registry):
    """Everything we care about for one stats entry."""
    chain = ";".join(cir.resolved_chain(entry, registry, "Boosts")
                     + cir.resolved_chain(entry, registry, "DefaultBoosts")
                     + cir.resolved_chain(entry, registry, "BoostsOnEquipMainHand")
                     + cir.resolved_chain(entry, registry, "BoostsOnEquipOffHand"))
    abilities = {}
    for ab, n in re.findall(r"Ability\((\w+),\s*(\d+)\)", chain):
        abilities[ab.lower()[:3]] = max(abilities.get(ab.lower()[:3], 0), int(n))
    dice = re.findall(r"WeaponDamage\((\d+)d(\d+)(?:,\s*([A-Za-z]+))?\)", chain)
    other = {name: len(re.findall(rf"\b{name}\(", chain)) for name in OTHER}
    passes = ";".join(cir.resolved_chain(entry, registry, "PassivesOnEquip")
                      + cir.resolved_chain(entry, registry, "PassivesMainHand")
                      + cir.resolved_chain(entry, registry, "PassivesOffHand"))
    groups = [g for g in (cir.resolved(entry, registry, "Proficiency Group")[0] or "").split(";") if g]
    return {
        "bonus": cir.real_bonus(entry, registry),
        "abilities": abilities,
        "dice": [f"{a}d{b}" + (f" {c[0]}" if c else "") for a, b, c in dice],
        "other": other,
        "passes": [p for p in re.split(r"[;,]", passes) if p.strip()],
        "groups": groups,
        "wgroup": cir.resolved(entry, registry, "Weapon Group")[0] or "",
        "atype": cir.resolved(entry, registry, "ArmorType")[0] or "",
    }


def families(entries, registry, is_vanilla):
    """{family: {"kind","groups",..,"rungs":[(bonus, entry, info, ours)]}} — ladder per family."""
    fams = collections.OrderedDict()
    for e in entries:
        fam, _ = cir.family_of(e["name"])
        base = registry.get(fam)
        if base is None:
            continue                       # not a ladder root we understand
        info = rung(e, registry)
        f = fams.setdefault(fam, {
            "kind": "weapon" if e["file"].name.startswith("Weapon") else "armor",
            "groups": [], "wgroup": info["wgroup"], "atype": info["atype"],
            "base": base, "rungs": [], "label": e["file"].name,
        })
        # a magic-item copy may omit Proficiency Group while the ladder root has it (or
        # the other way round), so the family's token set is the union over all of them.
        for g in info["groups"]:
            if g not in f["groups"]:
                f["groups"].append(g)
        if e["name"] != fam:
            f["rungs"].append((info["bonus"], e["name"], info, not is_vanilla(e)))
    for d in fams.values():
        d["rungs"].sort(key=lambda r: (r[0] is None, r[0] or 0, r[1]))

    # Shields and robes/footwear carry no `Proficiency Group` in stats (shield
    # proficiency lives on the EquipmentType table), which would drop them out of the
    # class join entirely: give them the token every class line in the wiki uses.
    for fam, d in fams.items():
        if d["groups"]:
            continue
        if fam.startswith("ARM_Shield"):
            d["groups"] = ["Shields"]
        elif fam.startswith(("ARM_Robe_", "FOR_", "ARM_Cloak", "ARM_Hood", "ARM_Cap")):
            d["groups"] = list(UNIVERSAL)
    return fams


def cell(info, ours):
    bits = []
    if info["dice"]:
        bits.append("+".join(info["dice"]))
    if info["abilities"]:
        bits.append("/".join(f"{a}+{n}" for a, n in sorted(info["abilities"].items())))
    special = [f"{k}{'' if v == 1 else 'x'+str(v)}" for k, v in info["other"].items() if v]
    if info["passes"]:
        special.append(f"passive:{info['passes'][0]}")
    if special:
        bits.append(",".join(special))
    return ("*" if ours else "") + ("; ".join(bits) if bits else "-")


def matrix(fams, kind):
    rows = [(f, fam) for f, fam in fams.items() if fam["kind"] == kind]
    rows.sort(key=lambda x: (x[1]["groups"][0] if x[1]["groups"] else "~", x[0]))
    width = max(len(x[0]) for x in rows) + 1
    out = []
    for fam, d in rows:
        tag = ";".join(d["groups"][:2]) if d["groups"] else (d["atype"] or "-")
        line = [f"{fam:<{width}} {tag:<22}"]
        for bonus, name, info, ours in d["rungs"]:
            line.append(f"  +{bonus if bonus is not None else '?'} [{name}] {cell(info, ours)}")
        if not d["rungs"]:
            line.append("  (no enchanted rungs)")
        out.append("".join(line[:1]) + "".join(line[1:]))
    return out


def class_coverage(fams, registry, classes_):
    """Per class: which of its ability scores the shop actually offers, by band
    (w = weapons, a = armour incl. robes/shields/boots)."""
    usable = {}
    for cls, c in classes_.items():
        toks = c["tokens"] | set(UNIVERSAL)
        usable[cls] = [f for f, d in fams.items() if any(t in toks for t in d["groups"])]
    report = []
    for cls, c in sorted(classes_.items()):
        lines = [f"{cls}  ({', '.join(f'{a}:{r}' for a, r in c['abilities'])})  "
                 f"usable families: {len(usable[cls])}"]
        for ab, role in c["abilities"]:
            hits = collections.Counter()
            for fam in usable[cls]:
                kind = "w" if fams[fam]["kind"] == "weapon" else "a"
                for bonus, name, info, ours in fams[fam]["rungs"]:
                    if ab in info["abilities"]:
                        hits[(bonus if bonus is not None else 0, ours, kind)] += 1
            bands = sorted({b for b, *_ in hits})
            line = "   ".join(
                f"+{b}: " + " ".join(f"{k}{'s' if o else 'v'}={hits[(b, o, k)]}"
                                     for o in (True, False) for k in ("w", "a")
                                     if hits[(b, o, k)]) for b in bands)
            lines.append(f"    {role:9} {ab}: {line or 'NOTHING'}")
        report.append("\n".join(lines))
    return "\n\n".join(report)


def gaps(fams, classes_):
    """Where a class finds nothing for a listed ability at +1..+3, split by weapon and
    armour, plus the ladders it could already wear/wield that might carry one."""
    lines = []
    for cls, c in sorted(classes_.items()):
        toks = c["tokens"] | set(UNIVERSAL)
        usable = [f for f, d in fams.items() if any(t in toks for t in d["groups"])]
        for ab, role in c["abilities"]:
            if ab == "con":
                continue                        # Con is the intentional generic filler
            for kind, label in (("weapon", "WEAPON"), ("armor", "ARMOUR")):
                pool = [f for f in usable if fams[f]["kind"] == kind]
                have = {f for f in pool for _, _, info, _ in fams[f]["rungs"]
                        if ab in info["abilities"] and (info["bonus"] or 0) <= 3}
                if have:
                    continue
                cand = sorted(f for f in pool
                              if any(b and b <= 3 for b, _, _, _ in fams[f]["rungs"]))
                ours = [f for f in cand if any(o for _, _, _, o in fams[f]["rungs"])]
                vanilla_only = [f for f in cand if f not in ours]
                lines.append(
                    f"{cls:9} {role:9} {ab} {label}: nothing at +1..+3.\n"
                    f"            extend our ladder: {', '.join(ours) or '(none)'}\n"
                    f"            vanilla +1/+2 only, no ladder of ours: "
                    f"{', '.join(vanilla_only) or '(none)'}")
    return "\n".join(lines) if lines else "no gaps at +1..+3"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--classes", action="store_true", help="per-class ability coverage")
    ap.add_argument("--weapons", action="store_true", help="weapon matrix only")
    ap.add_argument("--armor", action="store_true", help="armour matrix only")
    ap.add_argument("--csv", metavar="PATH", help="write every rung as a row")
    ap.add_argument("--md", metavar="PATH", help="write the matrices as a markdown doc")
    ap.add_argument("--all", action="store_true",
                    help="also list families with no enchanted rung (vanilla-only noise)")
    args = ap.parse_args()

    entries, registry, is_vanilla = load()
    fams = families(entries, registry, is_vanilla)
    cls = classes({t for d in fams.values() for t in d["groups"]})
    if not args.all:
        fams = {f: d for f, d in fams.items() if d["rungs"]}
    kinds = [k for k, flag in (("weapon", args.weapons), ("armor", args.armor)) if flag] or \
            (["weapon", "armor"] if not args.classes else [])

    text = []
    for kind in kinds:
        title = "WEAPONS" if kind == "weapon" else "ARMOUR"
        text.append(f"== {title} ==  (* = our own item, others are vanilla)\n" +
                    "\n".join(matrix(fams, kind)))
    if args.classes:
        text.append("== CLASS COVERAGE ==  (items boosting each ability, by band)\n" +
                    class_coverage(fams, registry, cls))
        text.append("== GAPS / CANDIDATES ==  (Con is the deliberate generic filler)\n" +
                    gaps(fams, cls))

    out = "\n\n".join(t for t in text if t)
    if args.md:
        Path(args.md).write_text("# Item coverage (tools/item_coverage.py)\n\n```\n" + out +
                                 "\n```\n", encoding="utf-8")
        print(f"wrote {args.md}")
    else:
        print(out)

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["family", "entry", "ours", "kind", "bonus", "proficiency_groups",
                        "weapon_group", "armor_type", "abilities", "dice", "special",
                        "passives"])
            for fam, d in fams.items():
                for bonus, name, info, ours in d["rungs"]:
                    w.writerow([fam, name, int(ours), d["kind"], bonus,
                                ";".join(info["groups"]), info["wgroup"], info["atype"],
                                " ".join(f"{a}{n}" for a, n in sorted(info["abilities"].items())),
                                " ".join(info["dice"]),
                                " ".join(f"{k}{v}" for k, v in info["other"].items() if v),
                                ";".join(info["passes"])])
        print(f"wrote {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
