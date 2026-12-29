#!/usr/bin/env python3
"""Map the UtutsCoreLibrary (UCL) dependency closure of the chaos mod (plan V1).

For every UCL progression table referenced by the pak's CHAOST_* stats, parse UCL's
Progressions.lsx and collect everything those tables reference (passives, statuses,
spells via Boosts/PassivesAdded, spell-list UUIDs via Selectors), then classify each
reference by where it is defined: UCL-custom (the D1-B lift payload), vanilla
(available without UCL), repo-layers (ours; called Data/Public in old reports), or UNKNOWN.

Repo layer dirs and our own mods/ workspace count as definition sources, so
after the phase-1 lift (tools/lift_ucl_progressions.py) the map keeps working:
used table UUIDs resolve into OUR ChaosProgressions.lsx, and names/UUIDs we
have lifted into our workspace classify as "ours" (checked first) — the
phase-2 acceptance criterion is zero UCL/UNKNOWN classifications.

Prerequisites (offline, local):
  1. UCL extracted:  tools/divine.sh -g bg3 -a extract-package \
       -s "<profile>/Mods/UtutsCoreLibrary.pak" -d /tmp/ucl_extract -x "Public/*"
  2. Fresh vanilla stats reference (see AGENTS.md landmine):
       bg3-vanilla-data/ (repo-local, gitignored)

Usage:  python3 tools/map_ucl_closure.py
Output: variant-review/ucl-closure-map.txt (+ summary to stdout)
"""
import re
import pathlib
import xml.etree.ElementTree as ET
from collections import Counter

REPO = pathlib.Path(__file__).resolve().parent.parent
UCL = pathlib.Path("/tmp/ucl_extract")
VAN = REPO / "bg3-vanilla-data"
OURS = REPO / "mods/chaos-reinforcements/Public"
OUR_LSX = OURS / "ChaosReinforcements/Progressions/ChaosProgressions.lsx"
OUT = REPO / "variant-review" / "ucl-closure-map.txt"
UUIDRE = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
ENTRY_FNS = {"UnlockSpell", "AddSpell", "ApplyStatus"}


def used_ucl_tables():
    """UCL table UUIDs referenced by the pak's CHAOST_* Progressions lines."""
    src = (REPO / "tools/gen_teams.py").read_text()
    m = re.search(r"UCL = \{(.*?)\n\}", src, re.S)
    ucl = dict(re.findall(r'"([^"]+)":\s*"([0-9a-f-]{36})"', m.group(1)))
    teams = (REPO / "mods/chaos-reinforcements/Public/ChaosReinforcements/"
             "Stats/Generated/Data/CHAOS_Teams.txt").read_text()
    used = set()
    for line in teams.splitlines():
        if "Progressions" in line:
            used.update(re.findall(UUIDRE, line))
    return used & set(ucl.values()), {v: k for k, v in ucl.items()}


def collect_references(used):
    """All entry names + UUIDs referenced by the used tables' progression nodes.
    Parses BOTH UCL's Progressions.lsx and our lifted ChaosProgressions.lsx
    (post-repoint the used UUIDs live in ours; pre-repoint in UCL's)."""
    by_table = {}
    for lsx in (UCL / "Public/UtutsCoreLibrary/Progressions/Progressions.lsx", OUR_LSX):
        if not lsx.exists():
            continue
        tree = ET.parse(lsx)
        for n in tree.getroot().iter("node"):
            if n.get("id") != "Progression":
                continue
            attrs = {a.get("id"): a.get("value") for a in n.findall("attribute")}
            by_table.setdefault(attrs.get("TableUUID"), []).append(attrs)
    ref_names, ref_uuids = set(), set()
    for t in used:
        for a in by_table.get(t, []):
            toks = set()
            if a.get("Boosts"):
                toks.update(b.strip() for b in a["Boosts"].split(";") if b.strip())
            if a.get("PassivesAdded"):
                toks.update(p.strip() for p in a["PassivesAdded"].split(";") if p.strip())
            for tok in toks:
                for fn, arg in re.findall(r"([A-Za-z]+)\(([^,;)]+)", tok):
                    if fn in ENTRY_FNS:
                        ref_names.add(arg.strip())
                if re.fullmatch(r"[A-Za-z0-9_]+", tok):
                    ref_names.add(tok)
            if a.get("Selectors"):
                ref_uuids.update(re.findall(UUIDRE, a["Selectors"]))
    return ref_names, ref_uuids, sum(len(by_table.get(t, [])) for t in used)


def names_under(root):
    out = set()
    for p in root.rglob("*.txt"):
        out.update(re.findall(r'new entry "([^"]+)"', p.read_text(errors="ignore")))
    return out


def uuids_under(root):
    out = set()
    for p in root.rglob("*"):
        if p.is_file() and p.suffix in (".txt", ".lsx", ".xml"):
            out.update(re.findall(UUIDRE, p.read_text(errors="ignore")))
    return out


def our_uuid_defs():
    """UUIDs DEFINED in our workspace (resource identifier attributes in our
    .lsx files) — NOT mere mentions: our lifted Progressions.lsx still
    references UCL's spell-list UUIDs inside Selectors values, and those must
    keep classifying as UCL until phase 2 lifts the spell lists themselves."""
    out = set()
    for p in OURS.rglob("*.lsx"):
        t = p.read_text(errors="ignore")
        out.update(re.findall(r'id="(?:UUID|TableUUID|MapKey)" type="guid" value="(' + UUIDRE + r')"', t))
    return out


def main():
    used, inv = used_ucl_tables()
    ref_names, ref_uuids, node_count = collect_references(used)

    ucl_names = names_under(UCL / "Public")
    van_names = names_under(VAN)
    our_names = names_under(OURS)          # our mods workspace stats (.txt)
    dp_names = set()
    for layer in ["Gustav", "GustavDev", "Shared", "SharedDev"]:
        dp_names |= names_under(REPO / layer)
    ucl_uuids = uuids_under(UCL)
    van_uuids = uuids_under(VAN)
    our_uuids = our_uuid_defs()            # definitions only, not mentions

    def cname(n):
        if n in our_names:
            return "ours"
        if n in ucl_names:
            return "UCL"
        if n in van_names:
            return "vanilla"
        if n in dp_names:
            return "repo-layers"
        return "UNKNOWN"

    def cuuid(u):
        if u in our_uuids:
            return "ours"
        if u in ucl_uuids:
            return "UCL"
        if u in van_uuids:
            return "vanilla"
        return "UNKNOWN"

    cn = Counter(cname(n) for n in ref_names)
    cu = Counter(cuuid(u) for u in ref_uuids)
    print(f"used tables: {len(used)}; progression nodes in them: {node_count}")
    print(f"referenced entry names: {len(ref_names)} -> {dict(cn)}")
    print(f"referenced UUIDs (spell lists etc.): {len(ref_uuids)} -> {dict(cu)}")
    print("UNKNOWN names:", sorted(n for n in ref_names if cname(n) == "UNKNOWN"))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        f.write("UCL closure map (plan V1) - tools/map_ucl_closure.py\n")
        f.write(f"used tables: {len(used)}; nodes: {node_count}; "
                f"names: {dict(cn)}; uuids: {dict(cu)}\n\n")
        for n in sorted(ref_names):
            f.write(f"name {cname(n):12s} {n}\n")
        for u in sorted(ref_uuids):
            f.write(f"uuid {cuuid(u):12s} {u}\n")
        f.write("\ntable names:\n")
        for t in sorted(used, key=lambda x: inv.get(x, x)):
            f.write(f"  {inv.get(t, t)} {t}\n")
    print("written:", OUT)


if __name__ == "__main__":
    main()
