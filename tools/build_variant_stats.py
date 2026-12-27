#!/usr/bin/env python3
"""Build per-variant stats override trees from the curation manifest (plan Phase 3).

v2 (2026-12-26): stats in a mod pak must live under the mod's OWN module
folder — layer-pathed trees (Public/Gustav/..., Public/Shared/...) inside a mod
pak are ignored by the game (v4.0/v4.0.1 Extended loaded fine but applied no
stats overrides: XP curve stayed vanilla). Every working mod in the profile
ships stats only under its own Folder; redefining vanilla entries from the own
module folder is the proven route (UtutsCoreLibrary, EncountersOverhaul and
enemies_full_rework all ship vanilla-named Armor.txt/Passive.txt/Spell_*.txt
under their own module; d20initiative overrides the vanilla key InitiativeDie
from its own Data.txt). See GOTCHAS §11.

Reads mods/chaos-reinforcements/variant-manifest.txt (produced by
tools/variant_review.py collect) and materializes, per variant, a pak-ready
tree under <out>/Public/<Module>/Stats/Generated/... (Module = Folder from
meta.lsx ModuleInfo), which pack_mod.sh merges into its staging area.

  python3 tools/build_variant_stats.py extended [--out DIR]
  python3 tools/build_variant_stats.py core     [--out DIR]
  python3 tools/build_variant_stats.py dev      [--out DIR]  (local experiments pak)
  python3 tools/build_variant_stats.py extended --allow-unlisted [--out DIR]
                                      (explicit review evidence only; invalid,
                                      uncurated, or stale manifest state still fails)

Default out: build/variant-stats/<variant>/ (gitignored).

Emission rules (owner rulings 2026-12-26; fail-closed gate 2026-12-27):
- Source files are the on-disk layer stats files (<Layer>/Stats/**/*.txt),
  grouped by their path minus the layer component, so e.g. Shared/.../Armor.txt
  and Gustav/.../Armor.txt merge into ONE target Stats/Generated/Data/Armor.txt.
- Within a target file, blocks are deduplicated by (kind, name) across layers:
  the highest-precedence layer wins (LAYER_ORDER below). SharedDev > Shared is
  confirmed in-game (MaxXPLevel 50 vs 5; SavageAttacker's complete SharedDev
  version is the live one); GustavDev > Gustav follows the module dependency
  chain (GustavX depends on GustavDev, GustavDev on Gustav). Cross-family order
  is unexercised — zero changed collisions exist between the families.
- A block's variant decision is the WINNING layer's manifest line. Winners
  with no manifest line are compared against their own layer's vanilla:
    identical            -> omitted silently (vanilla applies, same as local)
    differs/absent       -> STRICT ERROR by default; run incremental + curate +
                            collect --strict. --allow-unlisted restores the old
                            Extended/Dev default only for explicit review evidence.
    absent from vanilla  -> entries present in baseline ffdc1a0 remain LEGACY,
                            excluded from BOTH (owner ruling, 11 entries).
- Non-winner providers whose payload differs from the winner and that are
  changed vs their own vanilla (or carry an allowed decision) are reported as
  MASKED: they are not live locally either, so the pak correctly omits them.
- TreasureTable files: tables are ATOMIC (a redefinition replaces the whole
  table). Winners are whole tables, verbatim, deduplicated by table name across
  layers with the same precedence. Subtable-level manifest lines are IGNORED
  (subtable names repeat up to 699x per file — ambiguous). Classification/review
  share this atomic splitter; review diffs label winners and masked providers.
- XPData variant files (XPData-67/-80/-FAST.txt) are SKIPPED: repo-only test
  curves swapped via setXPMode.sh hardlinks (owner ruling 2026-12-26). The active
  curve is XPData.txt's current content, merged across layers with the same
  precedence (Shared provides Level1-5, SharedDev Level6+ and the winning
  MaxXPLevel).
- skip decisions are honored everywhere (excluded from all variants).
- dev decisions ship only in the dev variant, whose allowed set is
  {extended, dev, both} — i.e. the dev pak carries everything Extended
  carries plus the dev-flagged experiment blocks (same mod UUID).

Legacy parked layer dirs (<Layer>2) are still read when the canonical one is
absent, but tools/local-datamode.sh is obsolete after the 2026-12-27 relocation:
layer dirs are build input, not a live game mount. The generator needs the live
repo's .git (baseline legacy check via `git show ffdc1a0:<rel>`) — do not run it
from a git archive copy.

Known limitations: entry deletions cannot be expressed as pak overrides;
subtable-granular curation is intentionally not honored (tables are atomic). The
legacy line-set payload comparison can count comment-only edits as changes and
hide order/duplicate-only edits; review diffs compare ordered active lines and
label both cases without changing emission. Treasure-table overrides from a pak
are not yet proven in-game (no shipped mod does it) — V5 validates. Engine
behavior is confirmed in-game, not here.
"""
import argparse
import pathlib
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import classify_game_changes as C

REPO = C.REPO
MANIFEST = REPO / "mods/chaos-reinforcements/variant-manifest.txt"
META = REPO / "mods/chaos-reinforcements/Mods/ChaosReinforcements/meta.lsx"
ALLOWED = {
    "core": {"core", "both"},
    "extended": {"extended", "both"},
    # dev pak = Extended + dev-flagged blocks (local experiments, same mod UUID)
    "dev": {"extended", "dev", "both"},
}
# Variants that ship unlisted content only when --allow-unlisted is explicit
# (review evidence); the dev pak carries Extended plus dev-flagged blocks.
SHIPS_UNLISTED = {"extended", "dev"}
# Ascending precedence; later layers win (kind, name) conflicts.
# SharedDev > Shared: confirmed in-game. GustavDev > Gustav: module dependency
# chain. Cross-family order is unexercised (no changed collisions exist).
LAYER_ORDER = ["Shared", "SharedDev", "Gustav", "GustavDev"]
# Local test curves swapped via setXPMode.sh hardlinks; the game reads only
# XPData.txt. Owner ruling 2026-12-26: exclude the variants from paks.
SKIP_BASENAMES = {"XPData-67.txt", "XPData-80.txt", "XPData-FAST.txt"}
TRE_RE = re.compile(r'^new treasuretable "([^"]+)"')


def read_verbatim(path):
    with open(path, "r", newline="", errors="ignore") as f:
        return f.read()


def write_verbatim(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        f.write(text)


def emit_text(lines):
    """Join verbatim lines, guaranteeing line termination.

    Preamble lines are collected from throughout the source file (comments and
    blanks in key-only files) and re-emitted at the top, so a source line that
    lacks a trailing newline (only possible for a file's final line) would
    otherwise glue onto the next emitted line — this dropped XPData's Level1
    key into a comment during v2 testing."""
    ending = "\r\n" if any(l.endswith("\r\n") for l in lines) else "\n"
    return "".join(l if l.endswith(("\n", "\r")) else l + ending for l in lines)


def module_folder():
    t = META.read_text()
    mi = t.split('<node id="ModuleInfo">', 1)[1]
    return re.search(r'attribute id="Folder" type="\w+" value="([^"]+)"', mi).group(1)


def src_path(rel):
    """Canonical repo rel -> on-disk path, tolerating parked (<Layer>2) dirs."""
    parts = pathlib.Path(rel).parts
    base = REPO / parts[0]
    if not base.is_dir() and (REPO / (parts[0] + "2")).is_dir():
        base = REPO / (parts[0] + "2")
    return base / pathlib.Path(*parts[1:])


def vanilla_path(rel):
    parts = pathlib.Path(rel).parts
    pak, van_layer = C.VAN_MAP[parts[0]]
    return C.VAN / pak / "Public" / van_layer / pathlib.Path(*parts[1:])


def load_decisions(path=None):
    """Load only a complete, curated, unambiguous build manifest."""
    manifest = pathlib.Path(path) if path is not None else MANIFEST
    decisions = {}
    errors = []
    valid = {"both", "core", "extended", "dev", "skip"}
    for lineno, line in enumerate(manifest.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split(" :: ")
        if len(parts) != 3:
            errors.append(f"{manifest}:{lineno}: expected 3 fields, got {len(parts)}; "
                          "malformed or :: uncurated rows are not buildable")
            continue
        try:
            kind, name = parts[1].split(" ", 1)
        except ValueError:
            errors.append(f"{manifest}:{lineno}: invalid kind/name field {parts[1]!r}")
            continue
        if not parts[0] or not kind or not name:
            errors.append(f"{manifest}:{lineno}: empty file/kind/name in {line!r}")
            continue
        variant = parts[2]
        if variant not in valid:
            errors.append(f"{manifest}:{lineno}: invalid variant {variant!r}")
            continue
        key = (parts[0], kind, name)
        if key in decisions:
            errors.append(f"{manifest}:{lineno}: duplicate manifest identity {key}")
            continue
        decisions[key] = variant
    if errors:
        detail = "\n  ".join(errors[:50])
        if len(errors) > 50:
            detail += f"\n  ... {len(errors) - 50} more error(s)"
        raise SystemExit(f"error: invalid curation manifest ({len(errors)} error(s)):\n  {detail}")
    return decisions


def split_blocks(text):
    """Verbatim flat splitter, same boundaries as C.parse_blocks.

    Returns (preamble_lines, blocks); each block is
    {kind, name, lines (verbatim), payload (set of stripped body lines)}.
    Key lines only become blocks while no entry block is open (same rule as
    the classifier); in key-only files (Data.txt, XPData.txt) every key is its
    own block and comments/blank lines collect in the preamble.
    """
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
    """Verbatim atomic treasure tables; shared with classification/review."""
    return C.split_treasure_tables(text)


def is_treasure(rel):
    return pathlib.Path(rel).name == "TreasureTable.txt"


def split_rel(rel, text):
    return split_tables(text) if is_treasure(rel) else split_blocks(text)


_van_cache = {}
_base_cache = {}


def vanilla_map(rel):
    """(kind, name) -> payload for the winner's own-layer vanilla file."""
    if rel not in _van_cache:
        vp = vanilla_path(rel)
        if vp.exists():
            _pre, blocks = split_rel(rel, read_verbatim(vp))
            _van_cache[rel] = {(b["kind"], b["name"]): b["payload"] for b in blocks}
        else:
            _van_cache[rel] = {}
    return _van_cache[rel]


def baseline_map(rel):
    """(kind, name) -> payload at baseline ffdc1a0; {} if the path is absent."""
    if rel not in _base_cache:
        text = C.baseline_text(rel)
        if text is None:
            _base_cache[rel] = {}
        else:
            _pre, blocks = split_rel(rel, text)
            _base_cache[rel] = {(b["kind"], b["name"]): b["payload"] for b in blocks}
    return _base_cache[rel]


def build(variant, out_root, allow_unlisted=False):
    if not (REPO / ".git").exists():
        sys.exit("error: generator v2 needs the live repo (.git) for the baseline "
                 "legacy check — run it from the repo, not a git archive copy")
    allowed = ALLOWED[variant]
    module = module_folder()
    decisions = load_decisions()
    consumed = set()
    report = Counter()
    warnings = []
    legacy = []      # (rel, kind, name, disposition)
    unlisted = []    # (rel, kind, name, disposition)

    def require_listed(rel, kind, name, why):
        if not allow_unlisted:
            raise SystemExit(
                f"error: unlisted {kind} {rel} :: {name} ({why}); run "
                "tools/variant_review.py incremental, curate the new row, then "
                "collect --strict (or use --allow-unlisted for review evidence only)")

    # on-disk layer stats files, grouped by target path (rel minus layer)
    groups = defaultdict(list)   # rest -> [(layer, rel)] ascending precedence
    for layer in LAYER_ORDER:
        base = REPO / layer
        if not base.is_dir():
            base = REPO / (layer + "2")
        if not base.is_dir():
            continue
        for f in sorted((base / "Stats").rglob("*.txt")):
            rel = f"{layer}/{f.relative_to(base)}"
            if pathlib.Path(rel).name in SKIP_BASENAMES:
                for key in [k for k in decisions if k[0] == rel]:
                    consumed.add(key)
                    report["xp_variant_lines_ignored"] += 1
                continue
            rest = str(pathlib.Path(*pathlib.Path(rel).parts[1:]))
            groups[rest].append((layer, rel))

    for rest, sources in sorted(groups.items()):
        treasure = rest.endswith("TreasureTable.txt")
        parsed = []  # (layer, rel, preamble, blocks) ascending precedence
        for layer, rel in sources:
            p = src_path(rel)
            if not p.exists():
                continue
            pre, blocks = split_rel(rel, read_verbatim(p))
            parsed.append((layer, rel, pre, blocks))
        if not parsed:
            warnings.append(f"{rest}: no source files on disk")
            continue

        # preamble: highest-precedence non-empty one; warn on differences
        pre_texts = { "".join(pre).strip() for _l, _r, pre, _b in parsed }
        pre_texts.discard("")
        chosen = []
        for _l, _r, pre, _b in parsed:
            if "".join(pre).strip():
                chosen = pre
        if len(pre_texts) > 1:
            warnings.append(f"{rest}: differing preambles across layers; emitted the "
                            f"highest-precedence one ({parsed[-1][0]})")

        # winner resolution by (kind, name) across layers
        winners = {}
        providers = defaultdict(list)
        for layer, rel, _pre, blocks in parsed:
            for b in blocks:
                key = (b["kind"], b["name"])
                winners[key] = (layer, rel, b)
                providers[key].append((layer, rel, b))

        out_lines = list(chosen)
        emitted = 0
        for key, (layer, rel, b) in winners.items():
            kind, name = key
            dec = decisions.get((rel, kind, name))
            if dec is not None:
                consumed.add((rel, kind, name))
                if dec in allowed:
                    out_lines.extend(b["lines"])
                    emitted += 1
                    report[f"emitted_listed:{dec}"] += 1
                else:
                    report[f"excluded:{dec}"] += 1
            else:
                vb = vanilla_map(rel).get(key)
                if vb is not None and vb == b["payload"]:
                    report["unlisted_unchanged_omitted"] += 1
                elif vb is not None:
                    require_listed(rel, kind, name, "differs from vanilla")
                    unlisted.append((rel, kind, name, "differs from vanilla"))
                    if variant in SHIPS_UNLISTED:
                        out_lines.extend(b["lines"])
                        emitted += 1
                        report["unlisted_changed_extended"] += 1
                    else:
                        report["unlisted_changed_excluded_core"] += 1
                elif kind == "treasuretable":
                    # Default: strict error. With explicit review opt-out only,
                    # an unlisted absent table ships Extended/Dev to keep T_ refs intact.
                    require_listed(rel, kind, name, "absent from vanilla (table)")
                    unlisted.append((rel, kind, name, "absent from vanilla (table)"))
                    if variant in SHIPS_UNLISTED:
                        out_lines.extend(b["lines"])
                        emitted += 1
                        report["unlisted_table_extended"] += 1
                    else:
                        report["unlisted_table_excluded_core"] += 1
                else:
                    bb = baseline_map(rel).get(key)
                    if bb is not None:
                        legacy.append((rel, kind, name,
                                       "LEGACY: in baseline ffdc1a0, dropped from current "
                                       "vanilla -> excluded from BOTH (owner ruling)"))
                        report["legacy_excluded"] += 1
                    else:
                        require_listed(rel, kind, name, "absent from vanilla and baseline (addition)")
                        unlisted.append((rel, kind, name, "absent from vanilla and baseline (addition)"))
                        if variant in SHIPS_UNLISTED:
                            out_lines.extend(b["lines"])
                            emitted += 1
                            report["unlisted_addition_extended"] += 1
                        else:
                            report["unlisted_addition_excluded_core"] += 1
            # masking report for non-winner providers
            for player, prel, pb in providers[key]:
                if prel == rel:
                    continue
                consumed.add((prel, kind, name))
                pdec = decisions.get((prel, kind, name))
                pvb = vanilla_map(prel).get(key)
                pchanged = (pvb is None) or (pvb != pb["payload"])
                if pb["payload"] != b["payload"] and (pchanged or pdec in allowed):
                    warnings.append(
                        f"MASKED: {prel} {kind} '{name}' (decision={pdec}, "
                        f"changed-vs-own-vanilla={pchanged}) is overridden locally by "
                        f"{rel} (layer precedence) — not emitted")

        # subtable manifest lines: consumed + counted, not honored (atomic tables)
        if treasure:
            for _layer, rel, _pre, _blocks in parsed:
                for (r, k, n), _d in decisions.items():
                    if r == rel and k == "subtable":
                        consumed.add((r, k, n))
                        report["subtable_lines_ignored"] += 1

        if emitted:
            write_verbatim(out_root / "Public" / module / rest, emit_text(out_lines))
            report["files_written"] += 1
        else:
            report["files_empty"] += 1

    stale = [key for key in decisions if key not in consumed]
    for key in stale:
        warnings.append(f"manifest line has no matching repo block (stale): {key}")
        report["stale_manifest_lines"] += 1
    if stale:
        raise SystemExit(f"error: {len(stale)} stale manifest decision(s); "
                         f"first: {stale[0]}; run collect --strict and check")
    return module, report, warnings, legacy, unlisted


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("variant", choices=["core", "extended", "dev"])
    ap.add_argument("--out", default=None,
                    help="output root (default: build/variant-stats/<variant>)")
    ap.add_argument("--allow-unlisted", action="store_true",
                    help="permit missing decisions for review evidence only; "
                         "invalid/uncurated/stale manifest state still fails")
    args = ap.parse_args()
    out_root = (pathlib.Path(args.out) if args.out
                else REPO / "build" / "variant-stats" / args.variant)
    module, report, warnings, legacy, unlisted = build(
        args.variant, out_root, allow_unlisted=args.allow_unlisted)
    print(f"variant={args.variant} module={module} out={out_root}")
    for k, v in sorted(report.items()):
        print(f"  {k}: {v}")
    if legacy:
        print(f"LEGACY / special-disposition blocks ({len(legacy)}):")
        for rel, kind, name, why in legacy:
            print(f"  - {rel} :: {kind} '{name}' — {why}")
    if unlisted:
        print(f"unlisted winners shipped in Extended only / excluded from Core ({len(unlisted)}):")
        for rel, kind, name, why in unlisted[:40]:
            print(f"  - {rel} :: {kind} '{name}' — {why}")
        if len(unlisted) > 40:
            print(f"  ... {len(unlisted) - 40} more (full list: build/variant-stats/{args.variant}-unlisted.txt)")
        rep = REPO / "build" / "variant-stats" / f"{args.variant}-unlisted.txt"
        rep.parent.mkdir(parents=True, exist_ok=True)
        rep.write_text("\n".join(f"{rel} :: {kind} '{name}' — {why}"
                                 for rel, kind, name, why in unlisted) + "\n")
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
