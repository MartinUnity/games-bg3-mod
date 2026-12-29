#!/usr/bin/env python3
"""Audit CHAOST kit boosts against UCL progression grants (stacking overlap check).

The v3.72 lesson: kit `ActionResource(SpellSlot,...)` boosts ADD to the max granted
by the UCL class progressions our templates reference, so both layers together
doubled every caster's slots. This tool generalises that check to every boost
category: for each CHAOST entry it diffs the entry's DefaultBoosts against the
union of Boosts/PassivesAdded granted by the UCL progression tables the entry
references (via `data "Progressions"`), and fails if a STACKABLE token appears
on both sides (UnlockSpell/UnlockPassive/Tag/Proficiency etc. are idempotent
and ignored; deliberate residuals are allowlisted).

Progression data source: committed digest tools/ucl_progressions_digest.json
(table -> levels -> boosts/passives), regenerated from our LIFTED
Public/ChaosReinforcements/Progressions/ChaosProgressions.lsx after the
2026-12-29 UCL lift (tools/lift_ucl_progressions.py; originally UCL's tables —
see tools/ucl_lift_map.json). Rebuild with --refresh <path-to-lsx> after
changing the lifted tables or the HP scale, e.g.:
  tools/audit_boost_overlap.py --refresh mods/chaos-reinforcements/Public/ChaosReinforcements/Progressions/ChaosProgressions.lsx

Exit 1 on any overlap (or if the digest is missing and no --refresh given).
"""
import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEAMS = REPO / "mods/chaos-reinforcements/Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Teams.txt"
DIGEST = Path(__file__).resolve().parent / "ucl_progressions_digest.json"

# Boost categories that ADD numerically when granted twice -> overlap is a bug.
STACKABLE = {
    "ActionResource", "ActionResourceOverride", "Ability", "IncreaseMaxHP",
    "AC", "Resistance", "DamageReduction", "MovementSpeed", "CriticalRoll",
    "ProficiencyBonus", "ExpertiseBonus", "Savant",
}
# Idempotent by nature (a set membership / one-shot unlock) -> duplicates harmless.
IDEMPOTENT = {
    "UnlockSpell", "UnlockPassive", "Tag", "Proficiency", "Attribute",
    "WeaponAttackRollAbilityOverride", "ResistanceIgnored",
}
# Known deliberate kit-side grants that sit on top of UCL (gen_teams EXTRA_SLOTS:
# UCL stops sorc/bard at 4th and druid/wizard at 5th; kits top the curve back up).
DELIBERATE = {
    "ActionResource(SpellSlot,1,5)",   # sorcerer/bard 5th slot (UCL caps at 4th)
    "ActionResource(SpellSlot,1,6)",   # 6th slot at L11/12 (UCL caps below)
}


def token_cat(tok):
    return re.sub(r"\(.*", "", tok.strip())


def parse_teams():
    """CHAOST entry name -> (set of progression TableUUIDs, list of boost tokens)."""
    txt = TEAMS.read_text(newline="")
    out = {}
    for chunk in re.split(r"\r?\nnew entry ", txt):
        m = re.search(r'"(CHAOST_\w+)"', chunk)
        if not m:
            continue
        prog = re.search(r'data "Progressions" "([^"]*)"', chunk)
        boosts = re.search(r'data "DefaultBoosts" "([^"]*)"', chunk)
        out[m.group(1)] = (
            set(prog.group(1).split(";")) if prog else set(),
            [t.strip() for t in boosts.group(1).split(";") if t.strip()] if boosts else [],
        )
    return out


def build_digest(lsx_path):
    """UCL Progressions.lsx -> {table_uuid: {"name":..., "levels": {level: {"boosts":[...], "passives":[...]}}}}"""
    lsx = Path(lsx_path).read_text(newline="")
    digest = {}
    for node in re.split(r'<node id="Progression">', lsx)[1:]:
        def attr(aid):
            m = re.search(r'<attribute id="%s"[^>]*value="([^"]*)"' % aid, node)
            return m.group(1) if m else ""
        table, uuid = attr("TableUUID"), attr("UUID")
        if not table or not uuid:
            continue
        d = digest.setdefault(table, {"name": attr("Name"), "levels": {}})
        boosts = [t.strip() for t in attr("Boosts").split(";") if t.strip()]
        passives = [t.strip() for t in attr("PassivesAdded").split(";") if t.strip()]
        lvl = d["levels"].setdefault(int(attr("Level") or 0), {"boosts": [], "passives": []})
        lvl["boosts"].extend(boosts)
        lvl["passives"].extend(passives)
    return digest


def audit(teams, digest):
    problems = []
    for name, (tables, boosts) in sorted(teams.items()):
        ucl_boosts, ucl_passives = set(), set()
        for t in tables:
            for lvl in digest.get(t, {}).get("levels", {}).values():
                ucl_boosts.update(lvl["boosts"])
                ucl_passives.update(lvl["passives"])
        for tok in boosts:
            if tok in DELIBERATE:
                continue
            cat = token_cat(tok)
            if cat not in STACKABLE:
                continue
            if tok in ucl_boosts:
                problems.append(f"{name}: boost `{tok}` also granted by referenced UCL table(s)")
            else:
                same_cat = [u for u in ucl_boosts if token_cat(u) == cat]
                if same_cat:
                    problems.append(
                        f"{name}: boost `{tok}` stacks with UCL grant(s) {sorted(same_cat)}")
        # UnlockPassive name already added by a referenced progression table
        for tok in boosts:
            m = re.match(r"UnlockPassive\((\w+)\)", tok)
            if m and m.group(1) in ucl_passives:
                problems.append(
                    f"{name}: passive `{m.group(1)}` unlocked by kit AND added by referenced UCL table(s)")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", metavar="LSX", help="rebuild the UCL digest from an extracted Progressions.lsx")
    args = ap.parse_args()

    if args.refresh:
        digest = build_digest(args.refresh)
        DIGEST.write_text(json.dumps(digest, indent=1, sort_keys=True) + "\n")
        tables = len(digest)
        print(f"digest rebuilt: {tables} tables -> {DIGEST}")
        return 0

    if not DIGEST.exists():
        print(f"missing {DIGEST}; rebuild with --refresh <extracted Progressions.lsx>", file=sys.stderr)
        return 1
    digest = json.loads(DIGEST.read_text())
    teams = parse_teams()
    if not teams:
        print(f"no CHAOST entries found in {TEAMS}", file=sys.stderr)
        return 1
    problems = audit(teams, digest)
    n_boosts = sum(len(b) for _, b in teams.values())
    print(f"audited {len(teams)} CHAOST entries ({n_boosts} boost tokens) "
          f"against {len(digest)} UCL progression tables")
    for p in problems:
        print("  OVERLAP", p)
    if problems:
        print(f"FAIL: {len(problems)} stacking overlap(s)")
        return 1
    print("OK: no stacking overlaps (idempotent unlocks ignored, deliberate residuals allowlisted)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
