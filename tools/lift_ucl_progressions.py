#!/usr/bin/env python3
"""Lift the UCL progression tables CHAOST references into our own pak.

Phase 1 of the UCL dependency lift (owner-approved 2026-12-29): clone every
progression table referenced by CHAOS_Teams.txt that lives in UCL's
Progressions.lsx into

  mods/chaos-reinforcements/Public/ChaosReinforcements/Progressions/Progressions.lsx

with NEW TableUUIDs / node UUIDs (frozen uuid5 namespace below — DO NOT
CHANGE, or every ref breaks), optionally scaling the flat IncreaseMaxHP(n)
grants per level via tools/ucl_hp_scale.txt (all 1.0 = byte-identical grants
= zero behavior change). All other node attributes (Name, Level,
PassivesAdded, PassivesRemoved, Selectors, ProgressionType) are copied
VERBATIM — at phase 1 the clones still reference UCL's passives/spell-lists
by name/UUID (phase 2 lifts those; see variant-review/ucl-closure-map.txt).

--apply also rewrites the UUID values in gen_teams.py's UCL dict (in place,
comments preserved) AND substitutes old->new UUIDs on the Progressions lines
of the committed CHAOS_Teams.txt (mechanical, so the diff is exactly the
repoint — NOT a gen_teams.py regen, which re-rolls spell kits by design;
CHAOS_SEED=<int> makes those reproducible for tests). tools/ucl_lift_map.json
records old->new for reference/rollback. Tables not found in UCL's lsx
(vanilla-sourced, e.g. the monk tables) are left untouched and reported.
Progressions ship as plain .lsx (UCL proves the route — unlike RootTemplates
they do NOT need binary .lsf), and pack_mod.sh stages the whole Public tree,
so no pack-script changes are needed.  The basename is ENGINE-FIXED:
bg3.exe's resource list contains `Progressions/Progressions.lsx`; an invented
name such as ChaosProgressions.lsx was present in the pak while its tables were
not applied (live 2026-12-29 packtest: L4 fighter stayed at Vitality 19/19).
The fixed-name rename was verified in obs 027-2 (fresh baseline L4 fighter:
61/61 HP plus progression passives); production strip/calibration is separate.

Usage:
  python3 tools/lift_ucl_progressions.py            # dry-run: mapping + checks
  python3 tools/lift_ucl_progressions.py --apply    # write lsx + map + repoint
  python3 tools/lift_ucl_progressions.py --check    # verify an applied lift
"""
import argparse
import json
import pathlib
import re
import sys
import uuid
import xml.etree.ElementTree as ET

REPO = pathlib.Path(__file__).resolve().parent.parent
UCL_LSX = pathlib.Path("/tmp/ucl_extract/Public/UtutsCoreLibrary/Progressions/Progressions.lsx")
OUT_LSX = (REPO / "mods/chaos-reinforcements/Public/ChaosReinforcements/"
           "Progressions/Progressions.lsx")
MAP_JSON = REPO / "tools/ucl_lift_map.json"
SCALE_FILE = REPO / "tools/ucl_hp_scale.txt"
GEN_TEAMS = REPO / "tools/gen_teams.py"
TEAMS_TXT = (REPO / "mods/chaos-reinforcements/Public/ChaosReinforcements/"
             "Stats/Generated/Data/CHAOS_Teams.txt")

# FROZEN uuid5 namespace for lifted progression UUIDs — do not change.
PROG_NS = uuid.UUID("c5055672-e30a-454d-8734-6142e3ddf41c")
UUIDRE = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
HP_RE = re.compile(r"IncreaseMaxHP\((\d+)\)")

ATTR_ORDER = ["Boosts", "Level", "Name", "PassivesAdded", "PassivesRemoved",
              "ProgressionType", "Selectors", "TableUUID", "UUID"]
ATTR_TYPE = {"Boosts": "LSString", "Level": "uint8", "Name": "LSString",
             "PassivesAdded": "LSString", "PassivesRemoved": "LSString",
             "ProgressionType": "uint8", "Selectors": "LSString",
             "TableUUID": "guid", "UUID": "guid"}


def load_scale():
    """level -> factor (default 1.0). Hand-maintained tools/ucl_hp_scale.txt."""
    scale = {}
    if SCALE_FILE.exists():
        for line in SCALE_FILE.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            lvl, _, fac = line.partition(" ")
            scale[int(lvl)] = float(fac)
    return scale


def scale_boosts(boosts, level, scale):
    """Scale flat IncreaseMaxHP(n) tokens by factor[level]; factor 1.0 keeps
    the token string byte-identical. Other tokens untouched."""
    f = scale.get(level, 1.0)
    if f == 1.0 or not boosts:
        return boosts

    def sub(m):
        n = int(m.group(1))
        return f"IncreaseMaxHP({int(n * f + 0.5)})"

    return HP_RE.sub(sub, boosts)


def load_applied_map():
    """Return the previously applied key -> old/new UUID record, if any.

    The map is the bridge between the two states of gen_teams.py: before the
    first apply its UCL dict contains source UUIDs; afterwards it contains our
    clone UUIDs.  Always clone from the source side, never from the clone side.
    """
    if not MAP_JSON.exists():
        return {}
    data = json.loads(MAP_JSON.read_text())
    tables = data.get("tables", {})
    if not isinstance(tables, dict):
        raise ValueError(f"{MAP_JSON}: 'tables' must be an object")
    return tables


def gen_teams_dict():
    """key -> current UUID from gen_teams.py's UCL = {...} block (same regex
    the closure-map tool uses).  Current means source before the first apply,
    clone afterwards."""
    src = GEN_TEAMS.read_text()
    m = re.search(r"UCL = \{(.*?)\n\}", src, re.S)
    return dict(re.findall(r'"([^"]+)":\s*"([0-9a-f-]{36})"', m.group(1)))


def used_keys():
    """Return used gen_teams keys mapped to their *source* UCL UUIDs.

    On a repeat run the current dict and CHAOS_Teams.txt contain new clone
    UUIDs.  Reverse the recorded old->new map so build() still reads UCL's
    original nodes; this is what makes --apply idempotent and lets a later HP
    scale change regenerate the clones instead of emitting an empty bank.
    """
    d = gen_teams_dict()
    teams = TEAMS_TXT.read_text()
    used_uuids = set()
    for line in teams.splitlines():
        if "Progressions" in line:
            used_uuids.update(re.findall(UUIDRE, line))
    previous = load_applied_map()
    by_new = {m.get("new_uuid"): m for m in previous.values()
              if isinstance(m, dict) and m.get("new_uuid")}
    used = {}
    for key, current in d.items():
        prior = previous.get(key)
        source = current
        if isinstance(prior, dict) and current in {prior.get("old_uuid"), prior.get("new_uuid")}:
            source = prior["old_uuid"]
        elif current in by_new:
            source = by_new[current]["old_uuid"]
        if current in used_uuids or source in used_uuids:
            used[key] = source
    return used, d


def parse_ucl_nodes():
    """TableUUID -> list of attribute dicts, straight from UCL's lsx."""
    tree = ET.parse(UCL_LSX)
    by_table = {}
    for n in tree.getroot().iter("node"):
        if n.get("id") != "Progression":
            continue
        attrs = {a.get("id"): a.get("value") for a in n.findall("attribute")}
        by_table.setdefault(attrs.get("TableUUID"), []).append(attrs)
    return by_table


def emit_lsx(tables):
    """tables: list of (name, new_table_uuid, [node attr dicts]) -> lsx text
    (CRLF, same wrapper/indentation as UCL's file and our RootTemplates)."""
    L = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<save>',
         '    <version major="4" minor="5" revision="0" build="0"/>',
         '    <region id="Progressions">',
         '        <node id="root">',
         '            <children>']
    for name, tuuid, nodes in tables:
        L.append(f'                /// lifted from UCL table "{name}" '
                 f'(tools/lift_ucl_progressions.py; HP scale tools/ucl_hp_scale.txt)')
        for a in nodes:
            L.append('                <node id="Progression">')
            for k in ATTR_ORDER:
                if k in a and a[k] is not None:
                    L.append(f'                    <attribute id="{k}" '
                             f'type="{ATTR_TYPE[k]}" value="{a[k]}"/>')
            L.append('                </node>')
    L += ['            </children>',
          '        </node>',
          '    </region>',
          '</save>']
    return "\r\n".join(L) + "\r\n"


def build(scale):
    """Returns (tables, mapping, skipped) — pure, no writes."""
    used, full_dict = used_keys()
    by_table = parse_ucl_nodes()
    tables, mapping, skipped = [], {}, {}
    for key, old in sorted(used.items()):
        nodes = by_table.get(old)
        if not nodes:
            skipped[key] = {"old_uuid": old,
                            "reason": "not in UCL Progressions.lsx (vanilla/external) - left untouched"}
            continue
        name = nodes[0].get("Name", key)
        new_t = str(uuid.uuid5(PROG_NS, "progression-table:" + name))
        cloned = []
        for a in nodes:
            lvl = int(a.get("Level", "1"))
            c = dict(a)
            c["TableUUID"] = new_t
            c["UUID"] = str(uuid.uuid5(PROG_NS, f"progression-node:{name}:{lvl}"))
            if c.get("Boosts"):
                c["Boosts"] = scale_boosts(c["Boosts"], lvl, scale)
            cloned.append(c)
        tables.append((name, new_t, cloned))
        mapping[key] = {"name": name, "old_uuid": old, "new_uuid": new_t,
                        "nodes": len(cloned), "cloned": True}
    return tables, mapping, skipped, full_dict


def content_identity(tables, by_table, mapping, scale):
    """Verify clones match originals on every non-UUID attribute (Boosts
    compared after scaling — identical when all factors are 1.0)."""
    problems = []
    for key, m in mapping.items():
        orig = by_table.get(m["old_uuid"], [])
        name, new_t, cloned = next(t for t in tables if t[1] == m["new_uuid"])
        if len(orig) != len(cloned):
            problems.append(f"{key}: node count {len(orig)} -> {len(cloned)}")
            continue
        for o, c in zip(sorted(orig, key=lambda a: int(a.get("Level", 0))),
                        sorted(cloned, key=lambda a: int(a.get("Level", 0)))):
            for k in ATTR_ORDER:
                if k in ("TableUUID", "UUID"):
                    continue
                ov = o.get(k)
                cv = c.get(k)
                if k == "Boosts" and ov:
                    cv = scale_boosts(ov, int(o.get("Level", 1)), scale)
                    if c.get("Boosts") != cv:
                        problems.append(f"{key} L{o.get('Level')}: Boosts mismatch")
                    continue
                if ov != cv:
                    problems.append(f"{key} L{o.get('Level')}: {k} {ov!r} -> {cv!r}")
    return problems


def repoint_gen_teams(mapping):
    """Rewrite gen_teams.py UCL-dict UUID values old->new (idempotent).
    newline="" I/O preserves the file's existing line endings."""
    with open(GEN_TEAMS, newline="") as f:
        src = f.read()
    n = 0
    for key, m in mapping.items():
        old_line = f'"{key}": "{m["old_uuid"]}"'
        new_line = f'"{key}": "{m["new_uuid"]}"'
        if new_line in src:
            continue                      # already repointed
        if old_line not in src:
            sys.exit(f"gen_teams.py: expected line not found for key {key!r} — aborting")
        src = src.replace(old_line, new_line, 1)
        n += 1
    if n:
        with open(GEN_TEAMS, "w", newline="") as f:
            f.write(src)
    return n


def repoint_teams_txt(mapping):
    """Substitute old->new UUIDs on the Progressions lines of the committed
    CHAOS_Teams.txt only (mechanical — a gen_teams.py regen would re-roll
    spell kits by design). Idempotent; newline="" preserves CRLF.
    A Progressions line carries SEVERAL UUIDs — replace ALL of them.
    Returns UUID replacements made."""
    with open(TEAMS_TXT, newline="") as f:
        text = f.read()
    out, changed = [], 0
    for line in text.splitlines(keepends=True):
        if "Progressions" in line:
            for m in mapping.values():
                if m["old_uuid"] in line:
                    line = line.replace(m["old_uuid"], m["new_uuid"])
                    changed += 1
        out.append(line)
    if changed:
        with open(TEAMS_TXT, "w", newline="") as f:
            f.write("".join(out))
    return changed


def verify_refs(mapping, skipped):
    """Every UUID referenced by CHAOS_Teams.txt Progressions lines must resolve
    into our cloned tables (or be a known external/skipped UUID); no old
    cloned UUID may remain. Returns a list of problems."""
    with open(TEAMS_TXT, newline="") as f:
        text = f.read()
    refs = set()
    for line in text.splitlines():
        if "Progressions" in line:
            refs.update(re.findall(UUIDRE, line))
    with open(OUT_LSX, encoding="utf-8") as f:
        lsx = f.read()
    table_uuids = set(re.findall(r'id="TableUUID" type="guid" value="(' + UUIDRE + r')"', lsx))
    old = {m["old_uuid"] for m in mapping.values()}
    external = {s["old_uuid"] for s in skipped.values()}
    problems = []
    leftover = refs & old
    if leftover:
        problems.append(f"{len(leftover)} old UCL UUIDs still referenced: {sorted(leftover)}")
    dangling = refs - table_uuids - external
    if dangling:
        problems.append(f"{len(dangling)} refs resolve into neither clones nor known externals: {sorted(dangling)}")
    return problems, len(refs), len(table_uuids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    if not UCL_LSX.exists():
        sys.exit(f"UCL extract missing: {UCL_LSX}\nre-extract with:\n"
                 "  tools/divine.sh -g bg3 -a extract-package -s \"<profile>/Mods/"
                 "UtutsCoreLibrary.pak\" -d /tmp/ucl_extract -x \"Public/*\"")
    scale = load_scale()
    tables, mapping, skipped, full_dict = build(scale)
    by_table = parse_ucl_nodes()

    print(f"scale factors: {dict(sorted(scale.items())) or 'all default 1.0'}")
    print(f"used keys: {len(mapping) + len(skipped)}; cloned: {len(mapping)}; "
          f"skipped: {len(skipped)}; nodes: {sum(m['nodes'] for m in mapping.values())}")
    for key, m in sorted(mapping.items()):
        print(f"  {key:<22} {m['name']:<28} {m['old_uuid']} -> {m['new_uuid']} ({m['nodes']} nodes)")
    for key, s in sorted(skipped.items()):
        print(f"  SKIP {key:<22} {s['old_uuid']}  {s['reason']}")

    problems = content_identity(tables, by_table, mapping, scale)
    if load_applied_map() and not mapping:
        problems.append("an applied lift map exists but no clone tables resolved; "
                        "check the source UUIDs and ucl_lift_map.json before applying")
    if problems:
        print(f"\nCONTENT-IDENTITY PROBLEMS ({len(problems)}):")
        for p in problems[:20]:
            print("  ", p)
    else:
        print("\ncontent-identity: OK (all non-UUID attributes match originals"
              + ("; Boosts identical at factor 1.0" if all(f == 1.0 for f in scale.values()) or not scale else "; Boosts match scaled originals") + ")")

    if args.check:
        if not OUT_LSX.exists():
            sys.exit("--check: no applied lift found (Progressions.lsx missing)")
        # re-parse the emitted file and compare against a fresh build
        tree = ET.parse(OUT_LSX)
        emitted = {}
        for n in tree.getroot().iter("node"):
            if n.get("id") != "Progression":
                continue
            a = {x.get("id"): x.get("value") for x in n.findall("attribute")}
            emitted.setdefault(a.get("TableUUID"), []).append(a)
        bad = 0
        def canonical(nodes):
            # Attribute order in the source LSX is not semantic, and dict
            # insertion order must not make an identical node look changed.
            return sorted(tuple(sorted(a.items())) for a in nodes)
        for name, new_t, nodes in tables:
            got = emitted.get(new_t, [])
            want = [{k: v for k, v in a.items()} for a in nodes]
            if canonical(got) != canonical(want):
                bad += 1
                print(f"  EMITTED MISMATCH: {name} ({len(got)} vs {len(want)} nodes)")
        print(f"--check: emitted file vs fresh build: {'OK' if not bad else str(bad) + ' mismatches'}")
        ref_problems, nrefs, ntables = verify_refs(mapping, skipped)
        print(f"--check: refs {nrefs} / clone tables {ntables} — " +
              ("OK" if not ref_problems else "PROBLEMS:"))
        for p in ref_problems:
            print("  ", p)
        sys.exit(1 if bad or problems or ref_problems else 0)

    if not args.apply:
        print("\ndry-run — nothing written. Re-run with --apply to write "
              "Progressions.lsx + ucl_lift_map.json and repoint gen_teams.py.")
        sys.exit(1 if problems else 0)

    if problems:
        sys.exit("refusing to apply with content-identity problems")

    OUT_LSX.parent.mkdir(parents=True, exist_ok=True)
    OUT_LSX.write_text(emit_lsx(tables), encoding="utf-8", newline="")
    MAP_JSON.write_text(json.dumps({
        "namespace": str(PROG_NS),
        "scale_file": "tools/ucl_hp_scale.txt",
        "source": "UCL Progressions.lsx (profile Mods/UtutsCoreLibrary.pak)",
        "tables": mapping, "skipped": skipped}, indent=1) + "\n")
    print(f"wrote {OUT_LSX} ({OUT_LSX.stat().st_size} bytes)")
    print(f"wrote {MAP_JSON}")

    # repoint gen_teams.py's UCL dict values + the committed CHAOS_Teams.txt
    # Progressions lines (both idempotent; the teams file is substituted
    # mechanically, NOT regenerated — gen_teams.py re-rolls kits by design)
    n = repoint_gen_teams(mapping)
    c = repoint_teams_txt(mapping)
    print(f"repointed {n} UUIDs in {GEN_TEAMS.name} (UCL dict values), "
          f"{c} UUID substitutions in CHAOS_Teams.txt Progressions lines")
    ref_problems, nrefs, ntables = verify_refs(mapping, skipped)
    print(f"ref check: {nrefs} distinct refs in CHAOS_Teams.txt, "
          f"{ntables} clone TableUUIDs — " +
          ("OK" if not ref_problems else "PROBLEMS:"))
    for p in ref_problems:
        print("  ", p)
    print("next: python3 tools/map_ucl_closure.py  (closure re-run vs our clones);")
    print("      future gen_teams.py regens emit the new UUIDs (and re-roll kits"
          " by design — CHAOS_SEED=<int> for reproducible rolls)")
    if ref_problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
