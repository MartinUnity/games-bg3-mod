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
          TreasureTable diffs are atomic per-table ordered-active-line sections,
          with preamble, winner/masked, set-hidden, and global-vanilla context.
collect:  read the edited flags file and write the build manifest
          (mods/chaos-reinforcements/variant-manifest.txt). Uncurated blocks
          are marked `:: uncurated` in the manifest and counted on stdout.
          --strict also checks repo/flag/manifest freshness and exits 1 on any
          uncurated, missing, stale, invalid, or duplicate state.
incremental:
          append only newly required flag rows as `flag=both,1`, preserving all
          existing flag bytes and leaving the manifest untouched. Regenerates
          review diffs. Existing rows are never rewritten or deleted.
check:    read-only flags/manifest/repo freshness gate used before variant
          builds. --allow-unlisted permits missing rows only for explicit
          review evidence; invalid/uncurated/stale state still fails.

Artifacts live in variant-review/ (repo-local, see GOTCHAS §9): v3-flags.txt is
tracked (curation syncs via git); v3-review/ diffs are gitignored + regenerable.

Flag values (last field of each flags line):
  both,1    UNCURATED, tentatively both   <- delete ",1" when you curate
  both      curated: ship in Core AND Extended AND Dev (all three)
  core      curated: Core only
  extended  curated: Extended AND Dev (not Core)
  dev       curated: Dev only (local experiments)
  skip      curated: ship in none of the variants
  ?         legacy: category default (additions->both, edits/drift->extended), uncurated

Usage:
  python3 tools/variant_review.py generate
  python3 tools/variant_review.py diffs [FILE ...]
  python3 tools/variant_review.py incremental
  python3 tools/variant_review.py check [--allow-unlisted]
  python3 tools/variant_review.py collect [--strict]

Example:
  python3 tools/variant_review.py diffs GustavDev/Stats/Generated/Data/Passive.txt
"""
import difflib
import pathlib
import re
import sys
from collections import Counter, defaultdict

import audit_content as A
import build_variant_stats as B
import classify_game_changes as C

REVIEW_DIR = C.REPO / "variant-review" / "v3-review"
FLAGS = C.REPO / "variant-review" / "v3-flags.txt"
MANIFEST = C.REPO / "mods/chaos-reinforcements/variant-manifest.txt"
VAN_ROOT = C.VAN
_VANILLA_INDEX_CACHE = {}

# legacy '?' resolution + header info only; new lines all start flag=both,1
DEFAULTS = {
    "owner-addition": "both",
    "owner-edit-own": "both",
    "owner-edit-vanilla": "extended",
    "vanilla-drift": "extended",
    # Review-state labels, not authorship claims: these need an explicit decision
    # because the generator's legacy line-set comparison cannot represent them.
    "review-set-hidden": "extended",
    "review-vanilla-absent": "extended",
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


def read_flag_rows():
    """Return (rows, errors) without changing any files.

    Row tuples are (file, kind, name, category, variant, uncurated, lineno).
    Duplicate legacy subtable rows stay visible but are not build identities;
    every other duplicate is an error rather than a silent last-row win.
    """
    rows = []
    errors = []
    seen = set()
    for lineno, line in enumerate(FLAGS.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        match = FLAG_RE.match(line)
        if not match:
            errors.append(f"{FLAGS}:{lineno}: unparsable flags line: {line!r}")
            continue
        parsed = parse_flag(match.group("flag"), match.group("cat"))
        if parsed is None:
            errors.append(f"{FLAGS}:{lineno}: invalid flag {match.group('flag')!r}: {line!r}")
            continue
        variant, uncurated = parsed
        row = (match.group("file"), match.group("kind"), match.group("name"),
               match.group("cat"), variant, uncurated, lineno)
        identity = row[:3]
        if identity in seen and row[1] != "subtable":
            errors.append(f"{FLAGS}:{lineno}: duplicate flag identity {identity}")
        seen.add(identity)
        rows.append(row)
    return rows, errors


def render_manifest(rows):
    """Render the exact manifest bytes expected from parsed flag rows."""
    out_lines = ["# Variant manifest - generated by tools/variant_review.py collect",
                 f"# edit decisions in {FLAGS}, then re-run collect",
                 "# format: <repo-file> :: <kind> <name> :: <variant>[ :: uncurated]"]
    for file, kind, name, _cat, variant, uncurated, _lineno in rows:
        suffix = " :: uncurated" if uncurated else ""
        out_lines.append(f"{file} :: {kind} {name} :: {variant}{suffix}")
    return "\n".join(out_lines) + "\n"


def generator_note(rel):
    """Review-scope warning shown in the diff header and command summary."""
    # Keep this set in sync with build_variant_stats.SKIP_BASENAMES.
    if rel.name in {"XPData-67.txt", "XPData-80.txt", "XPData-FAST.txt"}:
        return "SKIPPED by generator (XPData variant; do not spend review time here)"
    if rel.name == "TreasureTable.txt":
        return ("whole tables only; per-table ordered active-line diffs; "
                "subtable-level flag lines are ignored by generator")
    return "entry/key review"


def global_vanilla_index():
    """Global treasuretable name -> current-vanilla blocks, cached per root."""
    root = pathlib.Path(VAN_ROOT).resolve()
    if root not in _VANILLA_INDEX_CACHE:
        index = defaultdict(list)
        for block in A.parse_tree(root):
            if block.kind == "treasuretable":
                index[block.name].append(block)
        _VANILLA_INDEX_CACHE[root] = index
    return _VANILLA_INDEX_CACHE[root]


def global_vanilla_info(table):
    """Global audit disposition/context for one atomic repo table."""
    candidates = global_vanilla_index().get(table["name"], [])
    if not candidates:
        return {
            "disposition": "addition",
            "ambiguous": False,
            "reference": None,
            "sources": [],
        }
    # Reuse the audit's conservative reference choice and payload identity.
    reference = A._reference(candidates)
    payload = A.treasure_payload(table["lines"])
    return {
        "disposition": "identical" if payload == reference.payload else "override",
        "ambiguous": len({A._payload_key(candidate) for candidate in candidates}) > 1,
        "reference": reference,
        "sources": [candidate.source for candidate in candidates],
    }


def treasure_group(rel):
    """Target path shared by layers, matching build_variant_stats grouping."""
    return str(pathlib.Path(*rel.parts[1:]))


def treasure_winner_map():
    """(target path, table name) -> winning repo path, using layer precedence."""
    files = [rel for rel in repo_files() if rel.name == "TreasureTable.txt"]
    files.sort(key=lambda rel: B.LAYER_ORDER.index(rel.parts[0]))
    winners = {}
    for rel in files:
        path = C.src_path(rel)
        if not path.exists():
            continue
        _preamble, tables = C.split_treasure_tables(path.read_text(errors="ignore"))
        for table in tables:
            winners[(treasure_group(rel), table["name"])] = rel
    return winners


def treasure_diff(rel, repo_txt, van_txt, categories, winners):
    """Preamble and per-table diffs using ordered active lines."""
    repo_preamble, repo_tables = C.split_treasure_tables(repo_txt)
    van_preamble, van_tables = C.split_treasure_tables(van_txt)
    vanilla_by_name = {table["name"]: table for table in van_tables}
    sections = []
    repo_pre = [line.rstrip("\r\n") for line in repo_preamble]
    van_pre = [line.rstrip("\r\n") for line in van_preamble]
    if repo_pre != van_pre:
        lines = [
            "# Preamble",
            "# generator: highest-precedence non-empty preamble is emitted; no table flag controls it",
        ]
        if C.active_lines(repo_preamble) == C.active_lines(van_preamble):
            lines.append("# note: comment/format-only; ordered active lines are identical")
        diff = difflib.unified_diff(
            van_pre, repo_pre,
            fromfile=f"vanilla/{rel} :: preamble",
            tofile=f"repo/{rel} :: preamble",
            lineterm="")
        sections.append("\n".join(lines + list(diff)))
    for table in repo_tables:
        name = table["name"]
        vanilla = vanilla_by_name.get(name)
        if vanilla is not None:
            set_equal = table["payload"] == vanilla["payload"]
            active_equal = C.active_lines(table["lines"]) == C.active_lines(vanilla["lines"])
            if set_equal and active_equal:
                continue
        else:
            set_equal = active_equal = False
        lines = [
            f"# Table: {name}",
            f"# category: {categories.get(name, 'unchanged')}",
        ]
        winner = winners.get((treasure_group(rel), name))
        if winner is not None and winner != rel:
            lines.append(f"# masked: winning provider is {winner}; this copy is not emitted")
        elif winner is not None:
            lines.append(f"# winner: {rel}; put any flag decision on this row")
        global_info = global_vanilla_info(table)
        if global_info["disposition"] == "addition":
            lines.append("# global-vanilla: absent (new globally)")
        else:
            reference_source = global_info["reference"].source
            if global_info["ambiguous"]:
                lines.append(
                    f"# global-vanilla: AMBIGUOUS; {global_info['disposition']} vs selected "
                    f"reference {reference_source}; definitions: {', '.join(global_info['sources'])}"
                )
            elif global_info["disposition"] == "identical":
                lines.append(
                    f"# global-vanilla: identical copy of {reference_source}; "
                    "review fallback + staged refs before skip"
                )
            else:
                lines.append(f"# global-vanilla: override of {reference_source}")
        if vanilla is None:
            lines.append("# vanilla: absent; full repo table shown as an addition")
        if vanilla is not None and not set_equal and active_equal:
            lines.append("# note: comment/format-only; ordered active lines are identical")
        if vanilla is not None and set_equal and not active_equal:
            lines.append("# note: generator line-set comparison hides this ordered/duplicate difference")
        diff = difflib.unified_diff(
            [line.rstrip("\r\n") for line in (vanilla["lines"] if vanilla else [])],
            [line.rstrip("\r\n") for line in table["lines"]],
            fromfile=f"vanilla/{rel} :: {name}",
            tofile=f"repo/{rel} :: {name}",
            lineterm="")
        sections.append("\n".join(lines + list(diff)))
    return "\n\n".join(sections)


def review_file(rel):
    """Return (safe name, diff text, classified blocks, generator note) for rel."""
    van_path = vanilla_path(rel)
    repo_txt = C.src_path(rel).read_text(errors="ignore")
    van_txt = van_path.read_text(errors="ignore") if van_path.exists() else ""
    is_treasure = rel.name == "TreasureTable.txt"
    repo_b = C.parse_file_blocks(rel, repo_txt)
    base_txt = C.baseline_text(str(rel))
    base_b = C.parse_file_blocks(rel, base_txt) if base_txt else {}
    van_b = C.parse_file_blocks(rel, van_txt) if van_path.exists() else {}
    if is_treasure:
        winners = treasure_winner_map()
        _preamble, repo_tables = C.split_treasure_tables(repo_txt)
        _van_preamble, van_tables = C.split_treasure_tables(van_txt)
        repo_active = {table["name"]: C.active_lines(table["lines"]) for table in repo_tables}
        van_active = {table["name"]: C.active_lines(table["lines"]) for table in van_tables}

    blocks = []
    cats = Counter()
    for name, (kind, payload) in repo_b.items():
        b = base_b.get(name)
        v = van_b.get(name)
        cat, _ = C.classify(payload, b[1] if b else None, v[1] if v else None)
        if is_treasure and winners.get((treasure_group(rel), name)) not in (None, rel):
            cat = "review-masked"
        elif is_treasure and v is not None and payload == v[1] \
                and repo_active.get(name) != van_active.get(name):
            cat = "review-set-hidden"
        elif is_treasure and v is None and cat not in LISTED:
            cat = "review-vanilla-absent"
        blocks.append((kind, name, cat))
        cats[cat] += 1
    safe = str(rel).replace("/", "__")
    if is_treasure:
        categories = {name: cat for _kind, name, cat in blocks}
        diff_text = treasure_diff(rel, repo_txt, van_txt, categories, winners)
    else:
        diff_text = "\n".join(difflib.unified_diff(
            van_txt.splitlines(), repo_txt.splitlines(),
            fromfile=f"vanilla/{rel}", tofile=f"repo/{rel}", lineterm=""))
    note = generator_note(rel)
    header = [f"# Review diff: {rel}",
              f"# categories: {dict(cats)}",
              f"# generator: {note}",
              f"# flag decisions in {FLAGS} (search entry names below)",
              "#"]
    if is_treasure:
        header.insert(3, "# global-vanilla uses the whole extract (including Honour), not load-order proof")
    text = "\n".join(header) + "\n" + diff_text + "\n"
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


def scan_repo_identities(write_diffs=False):
    """Return (all identities, required listed identities, current categories).

    Required rows match generate's LISTED categories, except XP-variant files,
    which the build always skips. All current identities are retained for stale
    detection, including masked and unchanged blocks.
    """
    all_ids = set()
    required = {}
    categories = {}
    for rel in repo_files():
        if write_diffs:
            blocks, _note = write_review_file(rel)
        else:
            _safe, _text, blocks, _note = review_file(rel)
        for kind, name, cat in blocks:
            identity = (str(rel), kind, name)
            all_ids.add(identity)
            categories[identity] = cat
            if cat in LISTED and rel.name not in B.SKIP_BASENAMES:
                required[identity] = cat
    return all_ids, required, categories


def check(allow_unlisted=False):
    """Read-only freshness gate; return a list of errors (empty means PASS)."""
    rows, errors = read_flag_rows()
    flag_ids = {row[:3] for row in rows}
    for row in rows:
        if row[5]:
            errors.append(f"{FLAGS}:{row[6]}: uncurated flag row {row[:3]}")

    all_ids, required, categories = scan_repo_identities()
    missing = sorted(set(required) - flag_ids)
    stale = sorted(identity for identity in flag_ids - all_ids
                   if identity[1] != "subtable")
    flag_categories = {row[:3]: row[3] for row in rows}
    category_changes = sorted(
        (identity, categories[identity], flag_categories[identity])
        for identity in flag_ids & all_ids
        if categories[identity] != flag_categories[identity]
    )
    if not allow_unlisted:
        errors.extend(f"missing required flag row {identity}; run incremental"
                      for identity in missing)
    errors.extend(f"stale flag row {identity}; no current repo block"
                  for identity in stale)

    manifest_fresh = False
    if not MANIFEST.exists():
        errors.append(f"missing manifest {MANIFEST}; run collect")
    else:
        expected_decisions = {row[:3]: row[4] for row in rows}
        try:
            actual_decisions = B.load_decisions(MANIFEST)
        except SystemExit as exc:
            errors.append(str(exc))
        else:
            # Compare decision maps, not generated header bytes: the header
            # embeds an absolute flags path, which legitimately differs in a
            # clean review clone. The generator reads this same on-disk map.
            manifest_fresh = actual_decisions == expected_decisions
            if not manifest_fresh:
                errors.append(f"stale manifest {MANIFEST}; decision map differs from flags; run collect")

    for identity, current, recorded in category_changes[:20]:
        print(f"NOTE category changed for {identity}: recorded {recorded!r}, current {current!r}")
    if len(category_changes) > 20:
        print(f"NOTE ... {len(category_changes) - 20} more category change(s)")
    for error in errors[:50]:
        print(f"ERROR {error}")
    if len(errors) > 50:
        print(f"ERROR ... {len(errors) - 50} more error(s)")
    print(f"check: {len(rows)} flag rows; missing required {len(missing)}; "
          f"stale {len(stale)}; category changes {len(category_changes)}; "
          f"manifest fresh={manifest_fresh}; allow_unlisted={allow_unlisted}")
    if errors:
        print(f"CHECK FAILED: {len(errors)} error(s)")
        return errors
    if allow_unlisted and missing:
        print(f"ALLOW-UNLISTED: {len(missing)} missing row(s) permitted for review evidence only")
    print("CHECK OK: flags, manifest, and repo state satisfy the requested gate")
    return []


def incremental():
    """Append only missing required rows; never rewrite existing flag bytes."""
    if not FLAGS.exists():
        sys.exit(f"no flags file yet - run generate first: {FLAGS}")
    rows, errors = read_flag_rows()
    if errors:
        for error in errors:
            print(f"ERROR {error}")
        sys.exit("incremental refused: fix invalid/duplicate flag rows first; no files changed")

    all_ids, required, categories = scan_repo_identities(write_diffs=True)
    flag_ids = {row[:3] for row in rows}
    stale = sorted(identity for identity in flag_ids - all_ids
                   if identity[1] != "subtable")
    if stale:
        for identity in stale[:50]:
            print(f"ERROR stale flag row {identity}; no current repo block")
        sys.exit("incremental refused: resolve stale rows manually; "
                 "review diffs regenerated, but flags and manifest were not changed")

    missing = sorted(set(required) - flag_ids)
    flag_categories = {row[:3]: row[3] for row in rows}
    category_changes = [
        (identity, categories[identity], flag_categories[identity])
        for identity in flag_ids & all_ids
        if categories[identity] != flag_categories[identity]
    ]
    for identity, current, recorded in category_changes[:20]:
        print(f"NOTE category changed for {identity}: recorded {recorded!r}, current {current!r}; "
              "existing decision preserved")

    if missing:
        raw = FLAGS.read_bytes()
        newline = "\r\n" if raw.count(b"\r\n") else "\n"
        if raw and not raw.endswith((b"\n", b"\r")):
            raw += newline.encode("ascii")
        addition = "".join(
            f"{file} :: {kind} {name} :: {required[(file, kind, name)]} :: flag=both,1{newline}"
            for file, kind, name in missing
        )
        FLAGS.write_bytes(raw + addition.encode("utf-8"))
    for identity in missing[:20]:
        print(f"NEW {identity} :: {required[identity]} :: flag=both,1")
    if len(missing) > 20:
        print(f"NEW ... {len(missing) - 20} more row(s)")
    print(f"incremental: appended {len(missing)} row(s); "
          f"existing {len(rows)} row(s) preserved; manifest not read or modified")
    print("next: curate new rows, then run collect --strict and check")
    return missing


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
            if cat in LISTED and rel.name not in B.SKIP_BASENAMES:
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
    rows, errors = read_flag_rows()
    if strict and errors:
        for error in errors:
            print(f"ERROR {error}")
        sys.exit("collect refused: invalid/duplicate flags; manifest was not written")
    for error in errors:
        print(f"WARNING {error}")
    curated = Counter(row[4] for row in rows if not row[5])
    uncurated = Counter(row[3] for row in rows if row[5])
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(render_manifest(rows))
    total_uncurated = sum(uncurated.values())
    print(f"manifest: {MANIFEST} ({len(rows)} blocks)")
    print(f"curated: {dict(curated)} (total {sum(curated.values())})")
    print(f"UNCURATED: {dict(uncurated)} (total {total_uncurated})")
    if strict:
        errors = check()
        if errors or total_uncurated:
            print(f"STRICT: {total_uncurated} uncurated block(s) and "
                  f"{len(errors)} gate error(s) - not release-ready")
            sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("generate", "diffs", "incremental", "check", "collect"):
        sys.exit(__doc__)
    if sys.argv[1] == "generate":
        generate()
    elif sys.argv[1] == "diffs":
        regenerate_diffs(sys.argv[2:])
    elif sys.argv[1] == "incremental":
        incremental()
    elif sys.argv[1] == "check":
        unknown = set(sys.argv[2:]) - {"--allow-unlisted"}
        if unknown:
            sys.exit(f"unknown check arguments: {sorted(unknown)}")
        errors = check(allow_unlisted="--allow-unlisted" in sys.argv[2:])
        if errors:
            sys.exit(1)
    else:
        collect(strict="--strict" in sys.argv[2:])
