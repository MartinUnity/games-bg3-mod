#!/usr/bin/env python3
"""Build per-variant stats override trees from the curation manifest (plan Phase 3 / V4).

Reads mods/chaos-reinforcements/variant-manifest.txt (produced by
tools/variant_review.py collect) and materializes, per variant, a pak-ready
tree containing only the stats content that variant ships:

  python3 tools/build_variant_stats.py extended [--out DIR]
  python3 tools/build_variant_stats.py core     [--out DIR]

Default out: build/variant-stats/<variant>/ (gitignored). Files mirror the
repo's Data/Public relative paths under <out>/Public/<rel>, so pack_mod.sh can
merge the tree into its staging area (cp -r <out>/. <stage>/).

Emission rules (owner ruling 2026-12-26, curation v1):
- entry/key blocks: emitted iff the manifest decision allows the variant
  (core: core|both; extended: extended|both). Blocks with no manifest line are
  never emitted; ones that differ from current vanilla are reported and
  EXCLUDED from both variants (legacy entries the repo still carries but
  current vanilla dropped - owner ruling: they stay out of both paks).
- TreasureTable files: tables are ATOMIC (redefining a table replaces it
  whole). A table is emitted verbatim (header + all subtable/object lines)
  iff its header decision allows the variant, OR it differs from current
  vanilla (changed or added) and has no explicit skip - unlisted changed
  tables ship in Extended only (owner ruling 2026-12-26). Subtable-level
  manifest lines are IGNORED for emission: subtable names repeat up to 699x
  per file, so those lines are ambiguous (reported, not honored).
- skip decisions are honored everywhere (excluded from both variants).

Known limitations (2026-12-26): entry deletions (repo-removed) cannot be
expressed as pak overrides; subtable-granular curation is not honored (needs
the table-level workflow fix - backlog). Engine behavior of pak-carried
Public/<Layer>/ override files is validated in-game (V5), not here.
"""
import argparse
import pathlib
import re
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import classify_game_changes as C

REPO = C.REPO
MANIFEST = REPO / "mods/chaos-reinforcements/variant-manifest.txt"
ALLOWED = {"core": {"core", "both"}, "extended": {"extended", "both"}}
TRE_RE = re.compile(r'^new treasuretable "([^"]+)"')


def read_verbatim(path):
    with open(path, "r", newline="", errors="ignore") as f:
        return f.read()


def write_verbatim(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        f.write(text)


def load_decisions():
    decisions = {}
    for line in MANIFEST.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split(" :: ")
        if len(parts) < 3:
            continue
        kind, name = parts[1].split(" ", 1)
        decisions[(parts[0], kind, name)] = parts[2]
    return decisions


def vanilla_path(rel):
    parts = pathlib.Path(rel).parts
    pak, van_layer = C.VAN_MAP[parts[0]]
    return C.VAN / pak / "Public" / van_layer / pathlib.Path(*parts[1:])


def split_blocks(text):
    """Verbatim flat splitter with the same boundaries as C.parse_blocks."""
    preamble, blocks, cur = [], [], None
    for raw in text.splitlines(keepends=True):
        line = raw.strip()
        m = C.BLOCK_RE.match(line)
        if m:
            cur = {"kind": m.group(1), "name": m.group(2), "lines": [raw], "payload": set()}
            blocks.append(cur)
            continue
        k = C.KEY_RE.match(line)
        if k and cur is None:
            blocks.append({"kind": "key", "name": k.group(1), "lines": [raw], "payload": {line}})
            continue
        if cur is not None:
            cur["lines"].append(raw)
            if line:
                cur["payload"].add(line)
        else:
            preamble.append(raw)
    return preamble, blocks


def split_tables(text):
    """Verbatim treasure-file splitter: a table runs from its `new treasuretable`
    header to the next header (all subtable/object lines included)."""
    preamble, tables, cur = [], [], None
    for raw in text.splitlines(keepends=True):
        line = raw.strip()
        m = TRE_RE.match(line)
        if m:
            cur = {"name": m.group(1), "lines": [raw], "payload": {line}}
            tables.append(cur)
            continue
        if cur is not None:
            cur["lines"].append(raw)
            if line:
                cur["payload"].add(line)
        else:
            preamble.append(raw)
    return preamble, tables


def build(variant, out_root):
    allowed = ALLOWED[variant]
    decisions = load_decisions()
    consumed = set()
    report = Counter()
    warnings = []
    rels = sorted({r for (r, _k, _n) in decisions})
    for rel in rels:
        text = read_verbatim(REPO / rel)
        vpath = vanilla_path(rel)
        van_text = read_verbatim(vpath) if vpath.exists() else ""
        emitted = 0

        if "TreasureTable" in rel:
            preamble, tables = split_tables(text)
            _vp, van_list = split_tables(van_text)
            van_tables = {t["name"]: t["payload"] for t in van_list}
            out_lines = list(preamble)
            for t in tables:
                key = (rel, "treasuretable", t["name"])
                dec = decisions.get(key)
                if dec is not None:
                    consumed.add(key)
                    if dec in allowed:
                        out_lines.extend(t["lines"])
                        emitted += 1
                    else:
                        report[f"skipped:{dec}"] += 1
                    continue
                van_payload = van_tables.get(t["name"])
                if van_payload is not None and van_payload == t["payload"]:
                    report["tables_unchanged_omitted"] += 1
                    continue  # identical to vanilla, no manifest line -> omit
                # differs from vanilla (changed or added) without a manifest line
                if variant == "extended":
                    out_lines.extend(t["lines"])
                    emitted += 1
                    report["unlisted_tables_extended"] += 1
                else:
                    report["unlisted_tables_excluded_core"] += 1
            # subtable-level manifest lines: ambiguous names, not honored
            for (r, k, n), dec in decisions.items():
                if r == rel and k == "subtable":
                    consumed.add((r, k, n))
                    report["subtable_lines_ignored"] += 1
                    if dec not in ("extended", "both"):
                        warnings.append(
                            f"{rel}: subtable '{n}' decision `{dec}` NOT honored "
                            "(ambiguous names; tables are emitted whole)")
        else:
            preamble, blocks = split_blocks(text)
            repo_b = C.parse_blocks(text)
            van_b = C.parse_blocks(van_text) if van_text else {}
            out_lines = list(preamble)
            for b in blocks:
                key = (rel, b["kind"], b["name"])
                dec = decisions.get(key)
                if dec is None:
                    continue
                consumed.add(key)
                if dec in allowed:
                    out_lines.extend(b["lines"])
                    emitted += 1
                else:
                    report[f"skipped:{dec}"] += 1
            # safety net: repo blocks with no manifest line
            for name, (kind, payload) in repo_b.items():
                if (rel, kind, name) in decisions:
                    continue
                vb = van_b.get(name)
                if vb is not None and vb[1] == payload:
                    report["unchanged_omitted"] += 1
                    continue
                report["unlisted_excluded"] += 1
                why = ("absent from current vanilla (legacy)" if vb is None
                       else "differs from vanilla")
                warnings.append(
                    f"{rel}: {kind} '{name}' has no manifest line and {why} "
                    "-> EXCLUDED from both variants")
        if emitted:
            write_verbatim(out_root / "Public" / rel, "".join(out_lines))
            report["files_written"] += 1
            report["blocks_emitted"] += emitted
        else:
            report["files_empty"] += 1

    for key in decisions:
        if key not in consumed:
            warnings.append(f"manifest line has no matching repo block (stale): {key}")
            report["stale_manifest_lines"] += 1
    return report, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("variant", choices=["core", "extended"])
    ap.add_argument("--out", default=None,
                    help="output root (default: build/variant-stats/<variant>)")
    args = ap.parse_args()
    out_root = (pathlib.Path(args.out) if args.out
                else REPO / "build" / "variant-stats" / args.variant)
    report, warnings = build(args.variant, out_root)
    print(f"variant={args.variant} out={out_root}")
    for k, v in sorted(report.items()):
        print(f"  {k}: {v}")
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
