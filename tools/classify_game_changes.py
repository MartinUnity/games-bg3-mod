#!/usr/bin/env python3
"""Classify every stats-block difference between the repo layers and vanilla (plan V3).

Triangulates three sources per stats file to separate OWNER changes from Larian
drift (repo files were decompiled at various times, so a plain repo-vs-current-
vanilla diff mixes both):

  repo HEAD  - the layer files as they are now
  baseline   - git ref ffdc1a0 (2023-10-10 import; isolate owner edits via git diff)
  vanilla    - fresh stats-only unpack (repo-local bg3-vanilla-data/, see AGENTS.md)

Block parsing covers `new entry|treasuretable|subtable|treasurecategory|equipment`
blocks plus top-level `key "Name","Value"` lines (Data.txt/XPData global balance).
TreasureTable.txt is parsed as atomic whole tables; subtable roll names are not
identities. Payload comparison retains the generator's legacy line-set view;
review diffs additionally compare ordered active lines to expose hidden edits.

Categories per block:
  owner-edit-vanilla   payload differs from vanilla (with or without baseline)
                       -> DIRECT GAME CHANGE candidate (D2: Extended-only)
  owner-addition       not in baseline, not in vanilla -> custom content (both variants)
  vanilla-post-baseline in vanilla, absent at baseline, identical payload
                       (Larian addition after the 2023 import, carried by repo)
  owner-edit-own       in baseline, differs, not in current vanilla (own earlier addition)
  unchanged            payload identical across all three
  vanilla-drift        repo == baseline but vanilla differs (Larian changed it later)
  vanilla-new          in vanilla, absent from repo and baseline (Larian addition)
  repo-removed         in baseline, absent from repo file
  flags                name collisions / baseline impurity (review manually)

Usage:  python3 tools/classify_game_changes.py [--detail]
Output: variant-review/v3-classification.txt (+ summary to stdout)
"""
import re
import subprocess
import pathlib
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parent.parent
VAN = REPO / "bg3-vanilla-data"
OUT = REPO / "variant-review" / "v3-classification.txt"
BASELINE = "ffdc1a0"
LAYERS = ["Shared", "SharedDev", "Gustav", "GustavDev"]
# repo layer -> (pak dir under VAN, vanilla layer dir under Public/)
VAN_MAP = {
    "Shared": ("Shared", "Shared"),
    "SharedDev": ("Shared", "SharedDev"),
    "Gustav": ("Gustav", "Gustav"),
    "GustavDev": ("Gustav", "GustavDev"),
}
BLOCK_RE = re.compile(r'^new (entry|treasuretable|subtable|treasurecategory|equipment) "([^"]+)"')
TREASURETABLE_RE = re.compile(r'^new treasuretable "([^"]+)"')
KEY_RE = re.compile(r'^key "([^"]+)",\s*"([^"]*)"')


def layer_dir(layer):
    """Canonical layer dir; legacy <layer>2 fallback for pre-relocation worktrees."""
    base = REPO / layer
    if not base.is_dir() and (REPO / (layer + "2")).is_dir():
        base = REPO / (layer + "2")
    return base


def repo_stats_files():
    """Canonical rel paths (str) of all layer stats .txt files."""
    rels = []
    for layer in LAYERS:
        base = layer_dir(layer)
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*.txt")):
            if "Stats/Generated" in str(p):
                rels.append(f"{layer}/{p.relative_to(base)}")
    return sorted(rels)


def src_path(rel):
    """Canonical rel (str or Path) -> on-disk path, tolerating parked dirs."""
    parts = pathlib.Path(rel).parts
    return layer_dir(parts[0]) / pathlib.Path(*parts[1:])


def parse_blocks(text):
    """name -> (kind, frozenset of normalized payload lines)."""
    blocks = {}
    cur, cur_kind, cur_lines = None, None, []
    for raw in text.splitlines():
        line = raw.strip().rstrip("\r")
        m = BLOCK_RE.match(line)
        if m:
            if cur is not None:
                blocks[cur] = (cur_kind, frozenset(cur_lines))
            cur, cur_kind, cur_lines = m.group(2), m.group(1), []
            continue
        k = KEY_RE.match(line)
        if k and cur is None:
            blocks[k.group(1)] = ("key", frozenset({line}))
            continue
        if cur is not None and line:
            cur_lines.append(line)
    if cur is not None:
        blocks[cur] = (cur_kind, frozenset(cur_lines))
    return blocks


def split_treasure_tables(text):
    """Split treasure files into atomic tables with verbatim ordered lines.

    A table runs from its `new treasuretable` header to the next header. Subtable
    names are roll specifications, not unique identities, so they must remain
    inside their parent table. Payload is the generator's legacy line-set view;
    use active_lines() when order and duplicate counts matter.
    """
    preamble, tables, cur = [], [], None
    for raw in text.splitlines(keepends=True):
        line = raw.strip()
        match = TREASURETABLE_RE.match(line)
        if match:
            cur = {
                "kind": "treasuretable",
                "name": match.group(1),
                "lines": [raw],
                "payload": {line},
            }
            tables.append(cur)
            continue
        if cur is not None:
            cur["lines"].append(raw)
            if line:
                cur["payload"].add(line)
        else:
            preamble.append(raw)
    return preamble, tables


def parse_file_blocks(rel, text):
    """Return name -> (kind, payload), keeping treasure tables atomic."""
    if pathlib.Path(rel).name != "TreasureTable.txt":
        return parse_blocks(text)
    _preamble, tables = split_treasure_tables(text)
    return {
        table["name"]: ("treasuretable", frozenset(table["payload"]))
        for table in tables
    }


def active_lines(lines):
    """Normalized active lines in order, preserving duplicates and dropping comments."""
    result = []
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        line = re.sub(r"\s*//.*$", "", line).strip()
        if line:
            result.append(line)
    return result


def baseline_text(relpath):
    r = subprocess.run(["git", "show", f"{BASELINE}:{relpath}"], cwd=REPO,
                       capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def classify(repo_b, base_b, van_b):
    """One block's category + changed-line detail."""
    in_base, in_van = base_b is not None, van_b is not None
    if not in_base and not in_van:
        return "owner-addition", None
    if not in_base and in_van:
        if repo_b == van_b:
            # absent at the 2023 baseline but identical to current vanilla:
            # Larian added it after the import and the repo decompile carries it
            return "vanilla-post-baseline", None
        only_repo = sorted(repo_b - van_b)
        only_van = sorted(van_b - repo_b)
        return "owner-edit-vanilla", (only_repo, only_van)
    if in_base and repo_b == base_b:
        if in_van and repo_b != van_b:
            # repo pins the baseline payload while current vanilla moved on:
            # Larian drift OR an owner edit that predates the baseline import
            # (e.g. MaxShortRestPoints 3, Prayer of Healing L1) - owner reviews
            only_repo = sorted(repo_b - van_b)
            only_van = sorted(van_b - repo_b)
            return "vanilla-drift", (only_repo, only_van)
        return "unchanged", None
    # repo differs from baseline
    if in_van and repo_b == van_b:
        return "flag:repo-matches-vanilla-not-baseline", None
    if in_van:
        only_repo = sorted(repo_b - van_b)
        only_van = sorted(van_b - repo_b)
        return "owner-edit-vanilla", (only_repo, only_van)
    return "owner-edit-own", None


def main():
    detail_lines = []
    totals = Counter()
    per_file = defaultdict(Counter)
    owner_edits = []
    drift_edits = []
    file_log = {}

    repo_files = repo_stats_files()
    for rel in repo_files:
        relp = pathlib.Path(rel)
        layer = relp.parts[0]
        rest = pathlib.Path(*relp.parts[1:])
        pak, van_layer = VAN_MAP[layer]
        van_path = VAN / pak / "Public" / van_layer / rest
        repo_b = parse_file_blocks(rel, src_path(rel).read_text(errors="ignore"))
        base_txt = baseline_text(rel)
        base_b = parse_file_blocks(rel, base_txt) if base_txt else {}
        van_b = parse_file_blocks(rel, van_path.read_text(errors="ignore")) if van_path.exists() else {}

        for name, (kind, payload) in repo_b.items():
            b = base_b.get(name)
            v = van_b.get(name)
            cat, diff = classify(payload, b[1] if b else None, v[1] if v else None)
            totals[cat] += 1
            per_file[rel][cat] += 1
            if cat == "owner-edit-vanilla":
                owner_edits.append((rel, kind, name, diff))
            if cat == "vanilla-drift" and diff:
                drift_edits.append((rel, kind, name, diff))
            if cat.startswith("flag:"):
                detail_lines.append(f"FLAG {cat} {rel} :: {kind} {name}")
        for name in set(van_b) - set(repo_b) - set(base_b):
            totals["vanilla-new"] += 1
            per_file[str(rel)]["vanilla-new"] += 1
        for name in set(base_b) - set(repo_b):
            totals["repo-removed"] += 1
            per_file[str(rel)]["repo-removed"] += 1
        if not van_path.exists():
            detail_lines.append(f"NOTE no vanilla counterpart file: {rel}")
        lg = subprocess.run(["git", "log", "--oneline", "-8", "--", str(rel)],
                            cwd=REPO, capture_output=True, text=True)
        file_log[str(rel)] = lg.stdout.strip()

    print("=== totals ===")
    for cat, n in totals.most_common():
        print(f"  {cat:38s} {n}")
    print(f"\nrepo files scanned: {len(repo_files)}")
    print(f"owner-edit-vanilla entries (D2 Extended-only candidates): {len(owner_edits)}")
    print("\n=== owner edits by file (top 15) ===")
    by_file = Counter(f for f, _, _, _ in owner_edits)
    for f, n in by_file.most_common(15):
        print(f"  {n:4d}  {f}")

    with OUT.open("w") as out:
        out.write("V3 classification inventory (tools/classify_game_changes.py)\n")
        out.write(f"baseline={BASELINE} vanilla={VAN}\n\n")
        out.write("=== totals ===\n")
        for cat, n in totals.most_common():
            out.write(f"{cat:38s} {n}\n")
        out.write("\n=== per-file ===\n")
        for f in sorted(per_file):
            out.write(f"{f}: {dict(per_file[f])}\n")
        out.write("\n=== owner-edit-vanilla detail (D2 Extended-only candidates) ===\n")
        for f, kind, name, diff in owner_edits:
            out.write(f"\n--- {f} :: {kind} {name}\n")
            if diff:
                only_repo, only_van = diff
                for line in only_repo:
                    out.write(f"  repo-only: {line}\n")
                for line in only_van:
                    out.write(f"  vanilla-only: {line}\n")
        out.write("\n=== vanilla-drift detail (repo pins old payload; Larian drift OR\n")
        out.write("    pre-baseline owner edit - owner reviews these) ===\n")
        for f, kind, name, diff in drift_edits:
            out.write(f"\n--- {f} :: {kind} {name}\n")
            only_repo, only_van = diff
            for line in only_repo:
                out.write(f"  repo-only: {line}\n")
            for line in only_van:
                out.write(f"  vanilla-only: {line}\n")
        out.write("\n=== per-file git history (attribution context) ===\n")
        for f in sorted(file_log):
            out.write(f"\n--- {f}\n{file_log[f]}\n")
        out.write("\n=== flags / notes ===\n")
        for line in detail_lines:
            out.write(line + "\n")
    print(f"\nwritten: {OUT}")


if __name__ == "__main__":
    main()
