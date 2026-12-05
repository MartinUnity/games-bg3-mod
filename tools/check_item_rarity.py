#!/usr/bin/env python3
"""Audit item Rarity against the item's declared power tier (weapons + armor).

The colour you see in-game (green/blue/purple) comes from the stats field
    data "Rarity" "Uncommon|Rare|VeryRare|..."
NOT from the root template.  So a "+1" weapon that renders blue is a Rarity
typo, not a wrong template.  This tool catches those, and the neighbouring
mistakes of the same kind.

Checks
  enchant          WeaponEnchantment(n)/ArmorEnchantment(n) must match the
                   BG3 ladder: 1=Uncommon, 2=Rare, 3+=VeryRare.  This is the
                   "+1 must be green" rule, taken from vanilla's own
                   WPN_*_1 / WPN_*_2 entries.                          (error)
  missing-rarity   custom entry that is magical (enchantment /
                   WeaponProperty(Magical)) but declares no Rarity  -> renders
                   grey/Common.                                        (error)
  ladder-inverted  within a tier family (NAME_<variant><tier>), rarity may not
                   go DOWN as the tier index goes up.                   (error)
  ladder-shape     the family's rarity sequence must match the convention used
                   by the other families of the same length
                   (modal sequence, e.g. Uncommon,Uncommon,Rare,VeryRare).
                   Skipped when every member has the same power score
                   (those are cosmetic variant groups, not ladders).    (warn)
  value-ladder     ValueScale should not fall as the tier index rises
                   (cheap cross-check that the tier wiring is coherent). (note)
  template-band    --templates: within one weapon family, tiers 0/1 should use
                   the family's "+1" root template and tiers 2+ the "+2" one.
                   Only about looks and the printed name; never about colour. (note)

Baseline: "custom" = the entry is absent from the same file at git ref
--baseline (default VANILLA_BASELINE below = the 2023-10-10 import).  Vanilla
entries are still checked when they are *overridden* with a changed Rarity.

Usage:
  python3 tools/check_item_rarity.py                 # report
  python3 tools/check_item_rarity.py --verbose        # show groups + shape table
  python3 tools/check_item_rarity.py --fix [NAME,..]  # rewrite the Rarity lines
  python3 tools/check_item_rarity.py --templates      # add the template-band note
Exit code 1 if any error is found, 0 otherwise (warnings alone -> 0).
"""
import argparse
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYERS = ["Shared", "SharedDev", "Gustav", "GustavDev"]
ITEM_FILES = ["Stats/Generated/Data/Weapon.txt", "Stats/Generated/Data/Armor.txt"]

# 2023-10-10 vanilla import, see docs/overview.md §5 ("Derived from
# git diff ffdc1a0 HEAD (added entries)").  Entries present here are vanilla.
VANILLA_BASELINE = "ffdc1a0"

RE_ENTRY = re.compile(r'^\s*new entry "([^"]+)"')
RE_KV = re.compile(r'^\s*(data|using|type)\s+"([^"]*)"(?:\s+"([^"]*)")?')

# BG3 rarity ladder, weakest -> strongest.  "Magic" is a vanilla alias of the
# Uncommon band.
RARITY_ORDER = ["Common", "Uncommon", "Rare", "VeryRare", "Legendary"]
RARITY_RANK = {r: i for i, r in enumerate(RARITY_ORDER)}
RARITY_RANK["Magic"] = RARITY_RANK["Uncommon"]
RARITY_RANK[""] = None

# The "+N" -> colour law.  Vanilla uses exactly this for its plain
# WPN_Mace_1 (Uncommon) / WPN_Mace_2 (Rare) items.
ENCHANT_RARITY = {0: "Common", 1: "Uncommon", 2: "Rare", 3: "VeryRare",
                  4: "VeryRare", 5: "VeryRare"}

# Intentional exceptions, name -> why.  Add here when a deliberate upgrade is
# confirmed, so the audit stays zero-noise.
ACK = {
    "ARM_Shield_11": ("family's AC ladder jumps early (ArmorClass 2,3,3,4 over a +1 "
                      "shield): this rung IS a +2 shield, so Rare is right; the "
                      "4/5-rung shape rule is AC-blind"),
    "ARM_RingMail_Body_20": ("legacy gear kept for old saves (file comment: 'will cause a "
                             "crash if not in the game') - shipped rarity left untouched"),
}

# tier suffix of an entry name: NAME_<digits> -> (variant, tier).  Trailing
# "50" means the epic rung (WPN_Longbow_150 -> variant 1, tier 50).
RE_TIERED = re.compile(r"^(.*)_(\d{2,})$")


def split_tier(suffix):
    if suffix.endswith("50") and len(suffix) > 2:
        tier, head = 50, suffix[:-2]
    else:
        tier, head = int(suffix[-1]), suffix[:-1]
    return head, tier


def parse(path):
    """Parse one stats Data file into entry dicts (line numbers included)."""
    entries, cur = [], None
    for lineno, line in enumerate(path.read_text(encoding="utf-8",
                                                 errors="replace").splitlines(), 1):
        m = RE_ENTRY.match(line)
        if m:
            cur = {"name": m.group(1), "file": path, "line": lineno,
                   "kv": {}, "kvline": {}, "order": []}
            entries.append(cur)
            continue
        if cur is None:
            continue
        m = RE_KV.match(line)
        if not m:
            continue
        kind, key, val = m.group(1), m.group(2), m.group(3)
        if kind == "using":
            cur["kv"].setdefault("using", val)
        elif kind == "type":
            cur["kv"].setdefault("type", val)
        else:
            if key not in cur["kv"]:
                cur["kv"][key] = val
                cur["kvline"][key] = lineno
                cur["order"].append(key)
    return entries


def resolved(entry, registry, key):
    """Value of `key`, walking the `using` chain (child wins)."""
    seen, node = set(), entry
    while node is not None and node["name"] not in seen:
        seen.add(node["name"])
        val = node["kv"].get(key)
        if val is not None and val != "":
            return val, node
        node = registry.get(node["kv"].get("using") or "")
    return None, None


def resolved_chain(entry, registry, key):
    """All values of `key` along the inheritance chain, child first."""
    out, seen, node = [], set(), entry
    while node is not None and node["name"] not in seen:
        seen.add(node["name"])
        val = node["kv"].get(key)
        if val:
            out.append(val)
        node = registry.get(node["kv"].get("using") or "")
    return out


def enchant_level(entry, registry):
    boosts = ";".join(resolved_chain(entry, registry, "DefaultBoosts")
                      + resolved_chain(entry, registry, "Boosts"))
    levels = [int(n) for n in re.findall(r"(?:Weapon|Armor)Enchantment\((\d+)\)", boosts)]
    magical = "WeaponProperty(Magical)" in boosts or "ArmorProperty(Magical)" in boosts
    return (max(levels) if levels else None), magical


def power_score(entry, registry):
    """Rough strength proxy used to tell ladders from cosmetic variant groups."""
    boosts = ";".join(resolved_chain(entry, registry, "DefaultBoosts")
                      + resolved_chain(entry, registry, "Boosts"))
    num = lambda pat: sum(int(n) for n in re.findall(pat, boosts))
    score = 4 * num(r"\bAC\(\s*(\d+)") + num(r"\bArmorClass\(\s*(\d+)")
    # armor families raise `data "ArmorClass"` one point per rung: the delta over
    # the inherited base armour is that rung's AC bonus (14 -> 15,16,17,18 ...)
    own_ac, _ = resolved(entry, registry, "ArmorClass")
    parent = registry.get(entry["kv"].get("using") or "")
    parent_ac, _ = resolved(parent, registry, "ArmorClass") if parent else (None, None)
    try:
        score += 4 * (int(own_ac) - int(parent_ac))
    except (TypeError, ValueError):
        pass
    score += 2 * num(r"Ability\([^,()]+,\s*(\d+)")
    score += num(r"Skill\([^,()]+,\s*(\d+)")
    score += num(r"RollBonus\([^)]*?,\s*(\d+)")
    score += 11 * len(re.findall(r"Enchantment\((\d+)\)", boosts))
    score += 2 * len(re.findall(r"Resistance\(", boosts))
    score += len(re.findall(r"AddPassive\(", boosts))
    # extra weapon damage dice, by expected value
    for spec in re.findall(r"WeaponDamage\(([^)]*)\)", boosts):
        m = re.match(r"\s*(\d+)d(\d+)(?:\+(\d+))?", spec)
        if m:
            n, face, flat = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
            score += n * (face + 1) / 2 + flat
    scale = entry["kv"].get("ValueScale")
    return score, (float(scale) if scale not in (None, "") else None)


def baseline_names(path, ref):
    """Entry names of `path` at git `ref`.  None = baseline unreadable,
    set() = file did not exist at that ref (i.e. the whole file is ours)."""
    rel = str(path.relative_to(ROOT))
    try:
        probe = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{ref}:{rel}"],
                               capture_output=True, text=True)
        if probe.returncode != 0:
            return set()
        out = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{rel}"],
                             capture_output=True, text=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return {m.group(1) for m in (RE_ENTRY.match(l) for l in out.splitlines()) if m}


def fmt_rank(r):
    return str(RARITY_RANK.get(r, "?"))


class Finding:
    def __init__(self, level, code, entry, msg, expected=None, note=""):
        self.level, self.code, self.entry = level, code, entry
        self.msg, self.expected, self.note = msg, expected, note

    def __str__(self):
        rel = self.entry["file"].relative_to(ROOT)
        return (f"{self.level.upper():7} {self.code:15} {self.entry['name']:34} "
                f"{rel}:{self.entry['line']}  {self.msg}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", default=VANILLA_BASELINE,
                    help=f"git ref holding pristine vanilla files (default {VANILLA_BASELINE})")
    ap.add_argument("--all", action="store_true", help="also audit vanilla entries")
    ap.add_argument("--only", metavar="CODE", action="append", default=[],
                    help="restrict to these checks (repeatable)")
    ap.add_argument("--templates", action="store_true", help="run the template-band note")
    ap.add_argument("--verbose", action="store_true", help="print groups and the shape table")
    ap.add_argument("--fix", nargs="?", const="", default=None, metavar="NAME[,NAME]",
                    help="rewrite data \"Rarity\" for findings (optionally only these entries)")
    args = ap.parse_args()

    only = set(args.only)
    want = lambda code: not only or code in only

    entries, registry = [], {}
    for layer in LAYERS:
        for rel in ITEM_FILES:
            path = ROOT / layer / rel
            if not path.exists():
                continue
            for e in parse(path):
                entries.append(e)
                registry[e["name"]] = e          # later layer wins

    base = {}
    for e in entries:
        base.setdefault(e["file"], baseline_names(e["file"], args.baseline))
    if any(v is None for v in base.values()):
        print(f"note: baseline '{args.baseline}' unreadable -> treating every entry as custom "
              f"(git missing or ref renamed?)", file=sys.stderr)

    def is_custom(e):
        names = base.get(e["file"])
        return names is None or e["name"] not in names

    kind_of = lambda e: "weapon" if e["file"].name.startswith("Weapon") else "armor"
    in_scope = lambda e: args.all or is_custom(e)
    scope = [e for e in entries if in_scope(e)]
    findings = []

    # ---- check 1/2: the "+N" law ------------------------------------------
    for e in scope:
        lvl, magical = enchant_level(e, registry)
        declared, src = resolved(e, registry, "Rarity")
        if e["name"] in ACK:
            continue
        if lvl is not None and want("enchant"):
            exp = ENCHANT_RARITY.get(lvl, "VeryRare")
            if declared is None:
                findings.append(Finding("error", "enchant", e,
                    f"enchantment {lvl} but no Rarity declared -> renders Common", exp))
            elif declared != exp:
                own = src is e
                findings.append(Finding("error", "enchant", e,
                    f"+{lvl} item declares Rarity \"{declared}\" but must be \"{exp}\""
                    + ("" if own else f" (inherited from {src['name']})"), exp))
        elif magical and declared is None and want("missing-rarity"):
            findings.append(Finding("error", "missing-rarity", e,
                                    "magical item with no Rarity declared", None))

    # ---- group into tier families ----------------------------------------
    groups = defaultdict(list)
    for e in entries:
        m = RE_TIERED.match(e["name"])
        if not m:
            continue
        variant, tier = split_tier(m.group(2))
        groups[((e["file"], kind_of(e)), m.group(1), variant)].append((tier, e))
    for members in groups.values():
        members.sort(key=lambda t: t[0])

    # modal ladder shape per (kind, length), measured over all families
    shapes = defaultdict(Counter)
    for (fkey, _b, _v), members in groups.items():
        kind = fkey[1]
        if len(members) < 2:
            continue
        seq = tuple(resolved(e, registry, "Rarity")[0] for _, e in members)
        if any(r not in RARITY_RANK or RARITY_RANK[r] is None for r in seq):
            continue
        shapes[(kind, len(members))][seq] += 1

    if args.verbose:
        print("ladder shapes measured over all families:")
        for key in sorted(shapes):
            print(f"  {key[0]:6} x{key[1]}: " + "  ".join(
                f"{','.join(s)} [{n}]" for s, n in shapes[key].most_common()))

    # ---- check 3: ladders -------------------------------------------------
    for (fkey, base_name, variant), members in groups.items():
        if len(members) < 2:
            continue
        kind = fkey[1]
        labels = [f"{e['name']}" for _, e in members]
        rar = [resolved(e, registry, "Rarity")[0] for _, e in members]
        if any(r not in RARITY_RANK or RARITY_RANK[r] is None for r in rar):
            continue
        scores = [power_score(e, registry)[0] for _, e in members]

        # (a) inverted ladder  (diagnostic only: which rung to trust is decided
        #     by the shape check below, so no expected value here)
        if want("ladder-inverted"):
            for i in range(1, len(members)):
                if RARITY_RANK[rar[i]] < RARITY_RANK[rar[i - 1]]:
                    if not any(in_scope(e) for _, e in members):
                        continue
                    findings.append(Finding("error", "ladder-inverted", members[i][1],
                        f"{base_name} tier {members[i][0]} \"{rar[i]}\" sits below tier "
                        f"{members[i-1][0]} \"{rar[i-1]}\" (one of the two is mis-tiered)",
                        None))

        # (b) shape vs the convention used by sibling families
        if want("ladder-shape"):
            modal, n = (shapes[(kind, len(members))].most_common(1) or [(None, 0)])[0]
            total = sum(shapes[(kind, len(members))].values())
            enough = modal and n >= 3 and n / total >= 0.5
            flat = len(set(round(s, 3) for s in scores)) == 1
            if enough and tuple(rar) != modal and not flat:
                for i, (_, e) in enumerate(members):
                    if e["name"] in ACK or not in_scope(e):
                        continue
                    if rar[i] != modal[i]:
                        findings.append(Finding("warn", "ladder-shape", e,
                            f"{base_name}_{variant}{members[i][0]} is \"{rar[i]}\" but the "
                            f"{len(members)}-rung convention is "
                            f"{'/'.join(modal)}", modal[i]))

        # (c) ValueScale coherence (note)
        if want("value-ladder"):
            scales = [power_score(e, registry)[1] for _, e in members]
            if all(s is not None for s in scales):
                for i in range(1, len(members)):
                    if scales[i] < scales[i - 1] and in_scope(members[i][1]):
                        findings.append(Finding("note", "value-ladder", members[i][1],
                            f"ValueScale {scales[i]:g} < tier {members[i-1][0]} "
                            f"{scales[i-1]:g} (tier wiring?)", None))

    # ---- check 4: root-template bands (looks/name only) -------------------
    if args.templates and want("template-band"):
        fams = defaultdict(dict)
        for e in entries:
            m = re.match(r"(WPN_.+?)_(\d+)$", e["name"])
            if not m:
                continue
            tmpl, _ = resolved(e, registry, "RootTemplate")
            if tmpl:
                fams[m.group(1)][m.group(2)] = (tmpl, e)
        for fam, by_suffix in fams.items():
            if not any(s in by_suffix for s in ("1", "2")):
                continue
            band1 = by_suffix.get("1", by_suffix.get("10", (None, None)))[0]
            band2 = by_suffix.get("2", by_suffix.get("12", (None, None)))[0]
            for suffix, (tmpl, e) in sorted(by_suffix.items()):
                tier = split_tier(suffix)[1] if len(suffix) >= 2 else int(suffix)
                if len(suffix) < 2 or not in_scope(e):
                    continue
                want_band = band2 if tier >= 2 else band1
                if want_band and tmpl != want_band:
                    findings.append(Finding("note", "template-band", e,
                        f"tier {tier} uses root template {tmpl[:8]} where this family's "
                        f"tier-{tier} peers use {want_band[:8]} (name/look only)", None))

    # ---- report -----------------------------------------------------------
    findings.sort(key=lambda f: (["error", "warn", "note"].index(f.level),
                                 str(f.entry["file"]), f.entry["line"]))
    for f in findings:
        print(f)
        if f.note:
            print(f"        {f.note}")
    counts = Counter(f.code for f in findings)
    errors = sum(1 for f in findings if f.level == "error")
    print(f"\n{len(scope)} in-scope entries, "
          f"{sum(1 for f in findings if f.level=='error')} error / "
          f"{sum(1 for f in findings if f.level=='warn')} warn / "
          f"{sum(1 for f in findings if f.level=='note')} note   "
          + "  ".join(f"{c}={n}" for c, n in sorted(counts.items())))

    # ---- fix --------------------------------------------------------------
    if args.fix is None:
        return 1 if errors else 0
    wanted = set(args.fix.split(",")) if args.fix else None
    by_name = {}
    for f in findings:
        if f.expected and RARITY_RANK.get(f.expected) is not None:
            by_name.setdefault(f.entry["name"], f)
    if wanted:
        by_name = {k: v for k, v in by_name.items() if k in wanted}
    if not by_name:
        print("nothing to fix (no fixable finding matched)")
        return 0
    # group per file, patch from the last line up so line numbers stay valid
    per_file = defaultdict(list)
    for f in by_name.values():
        per_file[f.entry["file"]].append(f)
    for path, fs in per_file.items():
        lines = path.read_text(encoding="utf-8", newline="").splitlines(True)
        for f in sorted(fs, key=lambda f: -f.entry["line"]):
            start = f.entry["line"] - 1
            end = len(lines)
            for j in range(start + 1, len(lines)):
                if RE_ENTRY.match(lines[j]):
                    end = j
                    break
            new_line = f'data "Rarity" "{f.expected}"'
            crlf = "\r\n" if lines[start].endswith("\r\n") else "\n"
            patched = False
            for j in range(start + 1, end):
                if re.match(r'^\s*data "Rarity"', lines[j]):
                    indent = re.match(r"^(\s*)", lines[j]).group(1)
                    lines[j] = f"{indent}{new_line}{crlf}"
                    patched = True
                    break
            if not patched:
                lines.insert(start + 2, f"{new_line}{crlf}")
            print(f"FIXED  {f.entry['name']:34} {f.expected}")
        path.write_text("".join(lines), encoding="utf-8", newline="")
    print(f"\nrewrote {len(by_name)} Rarity field(s); rerun without --fix to confirm")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
