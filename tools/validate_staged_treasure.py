#!/usr/bin/env python3
"""Validate treasure references in an actual variant-staged Public tree.

Unlike validate_treasure.py, repo source definitions do NOT count unless they are
also present in the staged tree or current vanilla. This catches custom items or
tables removed by curation while a staged table still references them.

Usage:
  python3 tools/validate_staged_treasure.py STAGED_PUBLIC [--vanilla PATH] [--quiet]

Exit 0 = no variant-only dangling T_/I_ references; 1 = errors; 2 = operational
error (missing roots or no staged stats files). Only the same (table, ref) pair
already dangling in vanilla is a warning; new tables or new refs are errors. Scope
is staged TreasureTable.txt
T_/I_ object refs; bare categories, equipment, and root templates are not evaluated.
"""
import argparse
import sys
from pathlib import Path

import validate_treasure as V

ROOT = Path(__file__).resolve().parent.parent


def stats_files(root):
    """All txt files below a Stats/Generated directory."""
    paths = []
    for path in root.rglob("*.txt"):
        parts = path.parts
        if any(parts[index:index + 2] == ("Stats", "Generated")
               for index in range(len(parts) - 1)):
            paths.append(path)
    return sorted(paths)


def vanilla_files(root):
    """Current vanilla stats files, matching validate_treasure.py's scope."""
    paths = []
    for top in ("Gustav", "Shared"):
        for layer in V.LAYERS:
            base = root / top / "Public" / layer
            paths.append(base / V.TABLE_GLOB)
            paths.extend((base / "Stats" / "Generated" / "Data").glob("*.txt"))
            paths.extend((base / "Stats" / "Generated" / "Data").glob("*/*.txt"))
    return sorted({path for path in paths if path.exists()})


def collect(paths):
    entries, tables, refs = {}, {}, {}
    V.parse_files(paths, entries, tables, refs)
    return entries, tables, refs


def treasure_ref_occurrences(paths):
    """(file, line, parent table, ref) for every object category occurrence."""
    occurrences = []
    for path in paths:
        if path.name != "TreasureTable.txt":
            continue
        table = None
        with path.open(encoding="utf-8", errors="replace") as handle:
            for lineno, raw in enumerate(handle, 1):
                line = raw.strip()
                match = V.RE_TABLE.match(line)
                if match:
                    table = match.group(1)
                    continue
                match = V.RE_OBJECT.match(line)
                if match and table is not None:
                    occurrences.append((str(path), lineno, table, match.group(1)))
    return occurrences


def names(store):
    return {name for values in store.values() for name, _lineno in values}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staged_public", help="variant-staged Public/ root")
    parser.add_argument("--vanilla", default=str(ROOT / "bg3-vanilla-data"))
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    staged_root = Path(args.staged_public)
    vanilla_root = Path(args.vanilla)
    if not staged_root.is_dir():
        print(f"error: staged Public root absent: {staged_root}", file=sys.stderr)
        return 2
    if not vanilla_root.is_dir():
        print(f"error: vanilla root absent: {vanilla_root}", file=sys.stderr)
        return 2
    staged_paths = stats_files(staged_root)
    if not staged_paths:
        print(f"error: no staged stats files under {staged_root}", file=sys.stderr)
        return 2
    vanilla_paths = vanilla_files(vanilla_root)
    staged_entries, staged_tables, _staged_refs = collect(staged_paths)
    vanilla_entries, vanilla_tables, _vanilla_refs = collect(vanilla_paths)
    available_entries = names(staged_entries) | names(vanilla_entries)
    available_tables = names(staged_tables) | names(vanilla_tables)
    staged_occurrences = treasure_ref_occurrences(staged_paths)
    vanilla_occurrences = treasure_ref_occurrences(vanilla_paths)
    vanilla_ref_pairs = {(table, ref) for _path, _line, table, ref in vanilla_occurrences}

    errors, warnings = [], []
    ref_count = 0
    for fpath, lineno, table, ref in staged_occurrences:
        if not ref.startswith(("T_", "I_")):
            continue
        ref_count += 1
        available = available_tables if ref.startswith("T_") else available_entries
        if ref[2:] in available:
            continue
        message = f"{fpath}:{lineno}: table {table!r} has undefined {ref} in staged variant + vanilla"
        if (table, ref) in vanilla_ref_pairs:
            warnings.append(message + " (same table/ref already dangling in vanilla)")
        else:
            errors.append(message + " (variant-only)")

    if not args.quiet:
        for warning in warnings:
            print(f"WARN  {warning}")
    for error in errors:
        print(f"ERROR {error}", file=sys.stderr)
    print(f"[staged] {len(staged_paths)} files, {sum(len(v) for v in staged_entries.values())} "
          f"entries, {sum(len(v) for v in staged_tables.values())} tables, {ref_count} T_/I_ refs")
    print(f"[vanilla] {len(vanilla_paths)} files, {sum(len(v) for v in vanilla_entries.values())} "
          f"entries, {sum(len(v) for v in vanilla_tables.values())} tables")
    print(f"result: {len(errors)} error(s), {len(warnings)} already-vanilla warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
