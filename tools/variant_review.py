#!/usr/bin/env python3
"""Core/Extended/Dev variant review workflow (plan D2/D3).

generate: per repo stats file, write a unified diff (current vanilla -> repo)
          to the review dir, plus a central flags template with one line per
          changed block. Every line starts UNCURATED as `flag=both,1`
          (owner default 2026-12-26: everything starts in both paks).
          Refuses to overwrite a flags file that already has curated lines.
diffs:    regenerate only the per-file review diffs from current layer files and
          current vanilla, optionally restricted to exact rel paths, unique
          basenames, or generated diff names. Does NOT read or modify flags or
          the manifest; existing curated decisions therefore remain untouched.
collect:  read the edited flags file and write the build manifest
          (mods/chaos-reinforcements/variant-manifest.txt). Uncurated blocks
          are marked `:: uncurated` in the manifest and counted on stdout.
          --strict exits 1 while any block is still uncurated (pre-release gate).

Artifacts live in variant-review/ (repo-local, see GOTCHAS §9): v3-flags.txt is
tracked (curation syncs via git); v3-review/ diffs are gitignored + regenerable.

Flag values (last field of each flags line):
  both,1    UNCURATED, tentatively both   <- delete ",1" when you curate
  both      curated: ship in Core AND Extended
  core      curated: Core only
  extended  curated: Extended only
  dev       curated: Dev pak only (local experiments; dev pak = Extended + dev)
  skip      curated: ship in neither (current vanilla wins)
  ?         legacy: category default (additions->both, edits/drift->extended), uncurated

Usage:
  python3 tools/variant_review.py generate
  python3 tools/variant_review.py diffs [FILE ...]
  python3 tools/variant_review.py collect [--strict]

Example:
  python3 tools/variant_review.py diffs GustavDev/Stats/Generated/Data/Passive.txt
"""
import difflib
import pathlib
import re
import sys
from collections import Counter

import classify_game_changes as C

REVIEW_DIR = C.REPO / "variant-review" / "v3-review"
FLAGS = C.REPO / "variant-review" / "v3-flags.txt"
MANIFEST = C.REPO / "mods/chaos-reinforcements/variant-manifest.txt"

# legacy '?' resolution + header info only; new lines all start flag=both,1
DEFAULTS = {
    "owner-addition": "both",
    "owner-edit-own": "both",
    "owner-edit-vanilla": "extended",
    "vanilla-drift": "extended",
}
LISTED = set(DEFAULTS)  # categories that get a flags line
VALID = {"both", "core", "extended", "dev", "skip", "?"}
FLAG_RE = re.compile(r"^(?P<file>.+?) :: (?P<kind>\w+) (?P<name>.+?) :: "
                     r"(?P<cat>[\w-]+) :: (?:default=(?P<def>\w+) :: )?"
                     r"flag=(?P<flag>\S+)\s*$")


def repo_files():
    """Canonical rel paths (as Paths) of layer stats files, parked-dir tolerant."""
    return [pathlib.Path(r) for r in C.repo_stats_files()]


def vanilla_path(rel):
    layer = rel.parts[0]
    rest = pathlib.Path(*rel.parts[1:])
    pak, van_layer = C.VAN_MAP[layer]
    return C.VAN / pak / "Public" / van_layer / rest


def parse_flag(raw, cat):
    """-> (variant, uncurated) or None if invalid."""
    parts = raw.split(",")
    val = parts[0]
    uncurated = len(parts) > 1
    if val == "?":
        return DEFAULTS.get(cat, "both"), True
    if val in VALID - {"?"}:
        return val, uncurated
    return None


def generator_note(rel):
    """Review-scope warning shown in the diff header and command summary."""
    # Keep this set in sync with build_variant_stats.SKIP_BASENAMES.
    if rel.name in {"XPData-67.txt", "XPData-80.txt", "XPData-FAST.txt"}:
        return "SKIPPED by generator (XPData variant; do not spend review time here)"
    if rel.name == "TreasureTable.txt":
        return "whole tables only; subtable-level flag lines are ignored by generator"
    return "entry/key review"


def review_file(rel):
    """Return (safe name, diff text, classified blocks, generator note) for rel."""
    van_path = vanilla_path(rel)
    repo_txt = C.src_path(rel).read_text(errors="ignore")
    van_txt = van_path.read_text(errors="ignore") if van_path.exists() else ""
    repo_b = C.parse_blocks(repo_txt)
    base_txt = C.baseline_text(str(rel))
    base_b = C.parse_blocks(base_txt) if base_txt else {}
    van_b = C.parse_blocks(van_txt) if van_path.exists() else {}

    blocks = []
    cats = Counter()
    for name, (kind, payload) in repo_b.items():
        b = base_b.get(name)
        v = van_b.get(name)
        cat, _ = C.classify(payload, b[1] if b else None, v[1] if v else None)
        blocks.append((kind, name, cat))
        cats[cat] += 1
    safe = str(rel).replace("/", "__")
    diff = difflib.unified_diff(
        van_txt.splitlines(), repo_txt.splitlines(),
        fromfile=f"vanilla/{rel}", tofile=f"repo/{rel}", lineterm="")
    note = generator_note(rel)
    header = [f"# Review diff: {rel}",
              f"# categories: {dict(cats)}",
              f"# generator: {note}",
              f"# flag decisions in {FLAGS} (search entry names below)",
              "#"]
    text = "\n".join(header) + "\n" + "\n".join(diff) + "\n"
    return safe, text, blocks, note


def write_review_file(rel):
    """Write one generated diff; never reads or writes flags/manifest."""
    safe, text, blocks, note = review_file(rel)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    (REVIEW_DIR / f"{safe}.diff").write_text(text)
    return blocks, note


def select_repo_files(selectors):
    """Resolve exact rel paths, unique basenames, or generated diff names."""
    files = repo_files()
    if not selectors:
        return files
    selected = []
    for raw in selectors:
        selector = raw.strip()
        if selector.startswith("./"):
            selector = selector[2:]
        exact = [path for path in files if str(path) == selector]
        matches = exact or [
            path for path in files
            if selector in {
                path.name,
                str(path).replace("/", "__"),
                str(path).replace("/", "__") + ".diff",
            }
        ]
        if not matches:
            sys.exit(f"no repo stats file matches {raw!r}; use a canonical rel path "
                     "such as GustavDev/Stats/Generated/Data/Passive.txt")
        if len(matches) > 1:
            sys.exit(f"ambiguous review selector {raw!r}: "
                     + ", ".join(str(path) for path in matches))
        if matches[0] not in selected:
            selected.append(matches[0])
    return selected


def regenerate_diffs(selectors=None):
    """Regenerate review diffs only; curated flags and manifest stay untouched."""
    files = select_repo_files(selectors or [])
    notes = Counter()
    for rel in files:
        _blocks, note = write_review_file(rel)
        notes[note] += 1
    print(f"regenerated {len(files)} per-file diff(s) in {REVIEW_DIR}")
    print("flags and manifest were not read or modified")
    for note, count in sorted(notes.items()):
        print(f"  {count} file(s): {note}")
    return files


def generate():
    if FLAGS.exists():
        curated = 0
        for line in FLAGS.read_text().splitlines():
            m = FLAG_RE.match(line)
            if m and "," not in m.group("flag") and m.group("flag") != "?":
                curated += 1
        if curated:
            sys.exit(f"refusing to overwrite {FLAGS}: {curated} curated lines present.\n"
                     "Move it aside manually if you really want to regenerate.")
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    flag_lines = [
        "# Variant flags - every line starts UNCURATED: flag=both,1",
        "# Curate a line by removing ',1' and/or setting the value:",
        "#   both | core | extended | dev | skip   (plain value = curated)",
        "# '?' = legacy: category default (additions->both, edits/drift->extended), uncurated.",
        "# Progress: python3 tools/variant_review.py collect [--strict]",
        "# generate refuses to overwrite a flags file that has curated lines.",
        "#",
    ]
    n_files = n_blocks = 0
    for rel in repo_files():
        blocks, _note = write_review_file(rel)
        for kind, name, cat in blocks:
            if cat in LISTED:
                n_blocks += 1
                flag_lines.append(f"{rel} :: {kind} {name} :: {cat} :: flag=both,1")
        n_files += 1
    flag_lines.append("")
    FLAGS.write_text("\n".join(flag_lines))
    print(f"generated {n_files} per-file diffs in {REVIEW_DIR}")
    print(f"flags template: {FLAGS} ({n_blocks} blocks, all flag=both,1 uncurated)")


def collect(strict=False):
    if not FLAGS.exists():
        sys.exit(f"no flags file yet - run generate first: {FLAGS}")
    curated = Counter()
    uncurated = Counter()
    out_lines = ["# Variant manifest - generated by tools/variant_review.py collect",
                 f"# edit decisions in {FLAGS}, then re-run collect",
                 "# format: <repo-file> :: <kind> <name> :: <variant>[ :: uncurated]"]
    n = 0
    for line in FLAGS.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        m = FLAG_RE.match(line)
        if not m:
            print(f"WARNING unparsable flags line: {line!r}")
            continue
        parsed = parse_flag(m.group("flag"), m.group("cat"))
        if parsed is None:
            print(f"WARNING invalid flag {m.group('flag')!r} (valid: {sorted(VALID)}): {line!r}")
            continue
        variant, is_uncurated = parsed
        if is_uncurated:
            uncurated[m.group("cat")] += 1
        else:
            curated[variant] += 1
        suffix = " :: uncurated" if is_uncurated else ""
        out_lines.append(f"{m.group('file')} :: {m.group('kind')} {m.group('name')} "
                         f":: {variant}{suffix}")
        n += 1
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text("\n".join(out_lines) + "\n")
    total_uncurated = sum(uncurated.values())
    print(f"manifest: {MANIFEST} ({n} blocks)")
    print(f"curated: {dict(curated)} (total {sum(curated.values())})")
    print(f"UNCURATED: {dict(uncurated)} (total {total_uncurated})")
    if strict and total_uncurated:
        print(f"STRICT: {total_uncurated} blocks still uncurated - not release-ready")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("generate", "diffs", "collect"):
        sys.exit(__doc__)
    if sys.argv[1] == "generate":
        generate()
    elif sys.argv[1] == "diffs":
        regenerate_diffs(sys.argv[2:])
    else:
        collect(strict="--strict" in sys.argv[2:])
