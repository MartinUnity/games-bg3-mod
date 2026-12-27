#!/usr/bin/env python3
"""Audit the stats that are about to be packed into a BG3 mod.

The audit compares *entry names globally* with the current vanilla stats
reference, rather than assuming that an override lives in the same file.  It
therefore works for the invented-name files used by the post-relocation
workflow as well as for vanilla-named files.

Dispositions (counted once per unique ``(kind, name)`` definition):

``addition``
    No current-vanilla block with the same kind and name exists.
``override``
    A vanilla block exists and the active payload differs.  For ``new entry``
    blocks, every active ``type``/``using``/``data`` field in the vanilla
    reference must also be present in the override.  Omitting a field is not
    treated as inheriting it: the in-game probe showed that omitted fields can
    reset and remove actions.  An explicit ``data "Field" ""`` is present and
    is therefore an intentional clear, not a missing field.
``identical``
    The active payload matches the vanilla reference.  Comments, blank lines,
    and formatting of recognized statements do not make a copy an override.

Vanilla sometimes defines the same name in more than one module.  Differing
duplicates remain findings except for the exact two-layer `SharedDev > Shared`
case within the `Shared` pak, where in-game probes established the reference
(GOTCHAS §11–12).  Every other differing duplicate uses the conservative
candidate with the most active fields (then lexical source path) and stays
ambiguous.
Duplicate definitions in the staged input are reported too; the lexically last
source is used for the summary counts.

Only ``new entry`` blocks get the field-completeness check.  Equipment packs
and treasure tables have different grammars and are counted/compared as whole
blocks; their existing specialized validators remain authoritative.  Unknown
block kinds and unsupported pre-block content produce findings instead of
being silently ignored.  The known ``treasure itemtypes`` directive is compared
as a directive block.  Malformed staged statements are findings (including in
identical copies) and do not count as present fields.

Usage:
  python3 tools/audit_content.py /path/to/staged/Public
  python3 tools/audit_content.py /path/to/staged/Public --strict
  python3 tools/audit_content.py /path/to/staged/Public --md build/content-audit/extended.md
  python3 tools/audit_content.py /path/to/staged/Public --readme README.md

``BG3_VANILLA`` or ``--vanilla`` selects the vanilla stats extract (default:
repo-local ``bg3-vanilla-data/``).  Findings are warnings by default;
``--strict`` exits 1 before a caller packs the mod.  Operational errors (bad
paths or no vanilla reference) exit 2 in either mode, including warning-only
builds; set ``BG3_VANILLA``/``--vanilla`` to a current extract before packing.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

# Reuse the established block/key grammar rather than maintaining a second
# notion of what constitutes a stats block.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import classify_game_changes as C  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DEFAULT_VANILLA = REPO / "bg3-vanilla-data"
BEGIN_MARKER = "<!-- CONTENT-AUDIT:BEGIN -->"
END_MARKER = "<!-- CONTENT-AUDIT:END -->"

_DATA_RE = re.compile(r'^data\s+"([^"]*)"\s+"([^"]*)"\s*$')
_DATA_KEY_RE = re.compile(r'^data\s+"([^"]*)"')
_TYPE_RE = re.compile(r'^type\s+"([^"]*)"\s*$')
_USING_RE = re.compile(r'^using\s+"([^"]*)"\s*$')
_GENERIC_NEW_RE = re.compile(r"^new\s+([A-Za-z][A-Za-z0-9_-]*)\b")


def _strip_inline_comment(value: str) -> str:
    """Remove // comments outside quoted strings, preserving quoted // text.

    The stats regexes treat backslash as an ordinary character, so quote
    tracking deliberately does the same (including a backslash before the
    closing quote).  This keeps comment stripping and field parsing aligned.
    """
    quoted = False
    for index, char in enumerate(value):
        if char == '"':
            quoted = not quoted
        elif (
            not quoted
            and char == "/"
            and index + 1 < len(value)
            and value[index + 1] == "/"
        ):
            return value[:index].rstrip()
    return value


@dataclass
class Block:
    kind: str
    name: str
    source: str
    line: int
    statements: list[tuple]

    @property
    def payload(self) -> Counter:
        # Counter preserves repeated data keys while ignoring statement order.
        return Counter(self.statements)

    def fields(self, include_raw: bool = False) -> Counter:
        """Active field identities and their occurrence counts.

        Staged input uses the default: only well-formed data statements count
        as present.  Vanilla references include data-raw so a malformed vanilla
        line still makes its field identity visible to the comparison.
        """
        result = Counter()
        for statement in self.statements:
            if statement[0] == "data" or (include_raw and statement[0] == "data-raw"):
                result[("data", statement[1])] += 1
            elif statement[0] in ("type", "using"):
                result[(statement[0],)] += 1
        return result

    @property
    def stats_type(self) -> str | None:
        values = [s[1] for s in self.statements if s[0] == "type"]
        return values[-1] if values else None


@dataclass(frozen=True)
class Finding:
    code: str
    message: str
    source: str
    line: int


@dataclass
class Report:
    stats_root: Path
    vanilla_root: Path
    label: str
    blocks: list[Block]
    findings: list[Finding]
    counts: dict[str, Counter]
    dispositions: Counter
    duplicate_inputs: int
    ambiguous_vanilla: int

    @property
    def total(self) -> int:
        return sum(self.dispositions.values())

    @property
    def strict_failed(self) -> bool:
        return bool(self.findings)

    def category_rows(self) -> list[tuple[str, Counter]]:
        return sorted(self.counts.items(), key=lambda item: item[0].lower())

    def group_rows(self) -> list[tuple[str, Counter]]:
        """Compact, explicitly mapped groups for the player-facing README."""
        groups = [
            ("Items (Weapon + Armor)", {"Weapon", "Armor"}),
            ("Spells / abilities (SpellData)", {"SpellData"}),
            ("Passives (PassiveData)", {"PassiveData"}),
            ("Statuses / boosts (StatusData)", {"StatusData"}),
            ("Characters (Character)", {"Character"}),
        ]
        rows = []
        used = set()
        for label, types in groups:
            total = Counter()
            for category, counts in self.counts.items():
                if category in types:
                    total.update(counts)
                    used.add(category)
            rows.append((label, total))
        other = Counter()
        for category, counts in self.counts.items():
            if category not in used:
                other.update(counts)
        rows.append(("Other stats / keys / tables", other))
        return rows


class AuditError(Exception):
    """An operational error that prevents a meaningful audit."""


def _statement(line: str) -> tuple:
    """Canonicalize recognized stats statements; retain unknown text verbatim."""
    value = _strip_inline_comment(line.strip())
    match = _DATA_RE.match(value)
    if match:
        return ("data", match.group(1), match.group(2))
    match = _DATA_KEY_RE.match(value)
    if match:
        # Keep malformed/unclosed vanilla lines comparable without dropping
        # their field identity from the completeness check.
        return ("data-raw", match.group(1), value)
    match = _TYPE_RE.match(value)
    if match:
        return ("type", match.group(1))
    match = _USING_RE.match(value)
    if match:
        return ("using", match.group(1))
    return ("raw", value)


def treasure_payload(lines) -> Counter:
    """Active statement Counter for one atomic table, excluding its header."""
    statements = []
    for raw in lines:
        line = _strip_inline_comment(raw.strip())
        if not line or C.TREASURETABLE_RE.match(line):
            continue
        statements.append(_statement(line))
    return Counter(statements)


def _new_block(kind: str, name: str, source: str, line: int) -> Block:
    return Block(kind, name, source, line, [])


def parse_stats_file(
    path: Path, root: Path, issues: list[Finding] | None = None
) -> list[Block]:
    """Parse supported active blocks and report unsupported content.

    Treasure tables are split only at ``new treasuretable`` headers: subtable
    lines belong to their containing table and must not become independent
    definitions.  Other files use the same flat block boundaries as the
    existing classifier/generator.  Unknown ``new`` kinds and unsupported
    pre-block directives are reported through ``issues`` rather than silently
    disappearing from the audit.  The known ``treasure itemtypes`` directive
    is represented as a ``directive`` block so it is compared too.
    """
    path = path.resolve()
    root = root.resolve()
    source = str(path.relative_to(root))
    try:
        text = path.read_text(errors="ignore")
    except OSError as exc:
        raise AuditError(f"cannot read {path}: {exc}") from exc
    blocks: list[Block] = []
    current: Block | None = None
    treasure_file = path.name == "TreasureTable.txt"
    issue_reported = False
    directive_seen = False

    def report(code: str, message: str, line: int) -> None:
        nonlocal issue_reported
        if issues is not None and not issue_reported:
            issues.append(Finding(code, message, source, line))
            issue_reported = True

    for line_number, raw in enumerate(text.splitlines(), 1):
        line = _strip_inline_comment(raw.strip())
        if not line:
            continue
        match = C.BLOCK_RE.match(line)
        if match:
            kind, name = match.group(1), match.group(2)
            if treasure_file and kind != "treasuretable":
                if current is not None:
                    current.statements.append(_statement(line))
                else:
                    report(
                        "unsupported-directive",
                        f"subtable/other block outside a treasure table: {line}",
                        line_number,
                    )
                continue
            current = _new_block(kind, name, source, line_number)
            blocks.append(current)
            continue
        generic = _GENERIC_NEW_RE.match(line)
        if generic:
            report(
                "unsupported-block",
                f"unsupported stats block kind {generic.group(1)!r}; "
                "add a parser for this grammar before relying on the audit: " + line,
                line_number,
            )
            # Do not attribute the unknown block's body to the previous block.
            current = None
            continue
        key = C.KEY_RE.match(line)
        if key and current is None:
            blocks.append(
                Block(
                    "key",
                    key.group(1),
                    source,
                    line_number,
                    [("key", key.group(1), key.group(2))],
                )
            )
            continue
        if current is not None:
            current.statements.append(_statement(line))
            continue
        if line.startswith("treasure itemtypes") and not directive_seen:
            blocks.append(
                Block(
                    "directive",
                    "treasure itemtypes",
                    source,
                    line_number,
                    [("raw", line)],
                )
            )
            directive_seen = True
            continue
        report(
            "unsupported-directive",
            "unsupported pre-block/directive content; add a parser for this "
            "grammar before relying on the audit: " + line,
            line_number,
        )
    return blocks


def _is_stats_path(path: Path) -> bool:
    parts = path.parts
    return any(
        parts[index] == "Stats" and parts[index + 1] == "Generated"
        for index in range(len(parts) - 1)
    )


def stats_files(root: Path) -> list[Path]:
    if not root.is_dir():
        raise AuditError(f"stats root is not a directory: {root}")
    return sorted(path for path in root.rglob("*.txt") if _is_stats_path(path))


def parse_tree(root: Path, issues: list[Finding] | None = None) -> list[Block]:
    blocks: list[Block] = []
    for path in stats_files(root):
        blocks.extend(parse_stats_file(path, root, issues))
    return blocks


def _payload_key(block: Block) -> tuple:
    """Hashable payload identity (Counter itself is intentionally unhashable)."""
    return tuple(sorted(block.payload.items()))


def _reference(candidates: Sequence[Block]) -> Block:
    """Choose a conservative reference without claiming engine load order."""
    return max(
        candidates,
        key=lambda block: (
            sum(block.fields(include_raw=True).values()),
            len(block.statements),
            block.source,
        ),
    )


def _vanilla_pak_layer(source: str) -> tuple[str, str] | None:
    """Return (pak, layer) from a <Pak>/Public/<Layer>/... source path."""
    parts = Path(source).parts
    for index, part in enumerate(parts):
        if part == "Public" and index > 0 and index + 1 < len(parts):
            return parts[index - 1], parts[index + 1]
    return None


def _proven_shared_dev_reference(candidates: Sequence[Block]) -> Block | None:
    """Resolve only the in-game-proven two-layer Shared-pak duplicate.

    GOTCHAS §11–12 records SharedDev > Shared in the base-game pass.  Restrict
    the exception to exactly one candidate from each layer in the Shared pak;
    cross-pak, cross-family, and more complex duplicates remain ambiguous.
    """
    if len(candidates) != 2:
        return None
    locations = [_vanilla_pak_layer(candidate.source) for candidate in candidates]
    if any(location is None for location in locations):
        return None
    paks = {location[0] for location in locations if location is not None}
    layers = {location[1] for location in locations if location is not None}
    if paks != {"Shared"} or layers != {"Shared", "SharedDev"}:
        return None
    return next(
        candidate
        for candidate, location in zip(candidates, locations)
        if location is not None and location[1] == "SharedDev"
    )


def _category(block: Block, reference: Block | None) -> str:
    if block.kind == "entry":
        return block.stats_type or (reference.stats_type if reference else None) or "Unknown"
    return {
        "key": "Global key",
        "equipment": "Equipment pack",
        "treasuretable": "Treasure table",
        "treasurecategory": "Treasure category",
        "subtable": "Subtable",
        "directive": "Directive",
    }.get(block.kind, block.kind)


def _field_name(field: tuple) -> str:
    return field[1] if field[0] == "data" else field[0]


def _malformed_statements(block: Block) -> list[tuple]:
    return [
        statement
        for statement in block.statements
        if statement[0] == "data-raw"
        or (
            statement[0] == "raw"
            and re.match(r"^(data|type|using)\b", statement[1])
        )
    ]


def audit(stats_root: Path, vanilla_root: Path, label: str = "staged stats") -> Report:
    stats_root = stats_root.resolve()
    vanilla_root = vanilla_root.resolve()
    if not stats_root.is_dir():
        raise AuditError(f"stats root is not a directory: {stats_root}")
    if not vanilla_root.is_dir():
        raise AuditError(
            f"vanilla stats root is not a directory: {vanilla_root}; "
            "set BG3_VANILLA/--vanilla to the current stats extract"
        )
    mod_issues: list[Finding] = []
    mod_blocks = parse_tree(stats_root, mod_issues)
    vanilla_blocks = parse_tree(vanilla_root)
    if not vanilla_blocks:
        raise AuditError(
            f"no vanilla stats blocks found under {vanilla_root}; "
            "set BG3_VANILLA/--vanilla to the current stats extract"
        )

    vanilla_index: dict[tuple[str, str], list[Block]] = defaultdict(list)
    for block in vanilla_blocks:
        vanilla_index[(block.kind, block.name)].append(block)

    # Group staged definitions so the README counts unique content, not a
    # duplicate block that happens to occur in two files.
    mod_index: dict[tuple[str, str], list[Block]] = defaultdict(list)
    for block in mod_blocks:
        mod_index[(block.kind, block.name)].append(block)

    findings: list[Finding] = list(mod_issues)
    for block in mod_blocks:
        malformed = _malformed_statements(block)
        if malformed:
            findings.append(
                Finding(
                    "malformed-statement",
                    f"{block.kind} {block.name!r} has malformed active statement(s): "
                    + "; ".join(statement[-1] for statement in malformed)
                    + ". Use data \"Field\" \"Value\" (or an explicit empty value).",
                    block.source,
                    block.line,
                )
            )
    counts: dict[str, Counter] = defaultdict(Counter)
    dispositions: Counter = Counter()
    duplicate_inputs = 0
    ambiguous_vanilla = 0

    for key in sorted(mod_index):
        providers = sorted(mod_index[key], key=lambda block: (block.source, block.line))
        block = providers[-1]
        if len(providers) > 1:
            duplicate_inputs += 1
            differing = len({_payload_key(provider) for provider in providers}) > 1
            findings.append(
                Finding(
                    "duplicate-input",
                    f"{key[0]} {key[1]!r} has {len(providers)} staged definitions"
                    + (" with different payloads" if differing else " (identical payloads)")
                    + "; lexically last source used for counts: "
                    + ", ".join(f"{p.source}:{p.line}" for p in providers),
                    block.source,
                    block.line,
                )
            )

        candidates = vanilla_index.get(key, [])
        proven_reference = _proven_shared_dev_reference(candidates)
        reference = (proven_reference or _reference(candidates)) if candidates else None
        if reference is None:
            disposition = "addition"
        else:
            differing_vanilla = len({_payload_key(candidate) for candidate in candidates}) > 1
            if differing_vanilla and proven_reference is None:
                ambiguous_vanilla += 1
                findings.append(
                    Finding(
                        "ambiguous-vanilla",
                        f"{key[0]} {key[1]!r} has differing current-vanilla definitions; "
                        "completeness reference is the candidate with the most fields: "
                        + ", ".join(f"{c.source}:{c.line}" for c in candidates),
                        block.source,
                        block.line,
                    )
                )
            disposition = "identical" if block.payload == reference.payload else "override"

        category = _category(block, reference)
        counts[category][disposition] += 1
        dispositions[disposition] += 1

        if disposition != "override" or block.kind != "entry" or reference is None:
            continue
        missing = []
        reference_fields = reference.fields(include_raw=True)
        actual_fields = block.fields()
        for field, required_count in reference_fields.items():
            actual_count = actual_fields.get(field, 0)
            if actual_count < required_count:
                missing.extend([field] * (required_count - actual_count))
        if missing:
            # RootTemplate first: it is the most visible probe-A failure, then
            # retain vanilla order for the remaining fields.
            missing.sort(key=lambda field: (field != ("data", "RootTemplate"),))
            names = ", ".join(_field_name(field) for field in missing)
            findings.append(
                Finding(
                    "incomplete-override",
                    f"{key[0]} {key[1]!r} ({category}) omits current-vanilla field(s): {names}. "
                    "Copy the complete current-vanilla block and change only intended values; "
                    "use an explicit empty value to clear a field.",
                    block.source,
                    block.line,
                )
            )

    findings.sort(key=lambda finding: (finding.source, finding.line, finding.code, finding.message))
    return Report(
        stats_root=stats_root,
        vanilla_root=vanilla_root,
        label=label,
        blocks=mod_blocks,
        findings=findings,
        counts=dict(counts),
        dispositions=dispositions,
        duplicate_inputs=duplicate_inputs,
        ambiguous_vanilla=ambiguous_vanilla,
    )


def _count_row(label: str, counts: Counter, detailed: bool = True) -> str:
    new = counts.get("addition", 0)
    override = counts.get("override", 0)
    identical = counts.get("identical", 0)
    total = new + override + identical
    if detailed:
        return f"| {label} | {new} | {override} | {identical} | {total} |"
    return f"| {label} | {new} | {override} | {identical} |"


def _portable_path(path: Path) -> str:
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def render_markdown(report: Report) -> str:
    lines = [
        f"# Content audit — {report.label}",
        "",
        f"- Audit input: **{report.label}** (the staged stats tree passed to the tool)",
        f"- Vanilla reference: `{_portable_path(report.vanilla_root)}`",
        f"- Unique definitions: **{report.total}** "
        f"({report.dispositions.get('addition', 0)} new, "
        f"{report.dispositions.get('override', 0)} overridden, "
        f"{report.dispositions.get('identical', 0)} identical copies)",
        f"- Findings: **{len(report.findings)}** "
        f"({report.duplicate_inputs} duplicate input names; "
        f"{report.ambiguous_vanilla} ambiguous vanilla names)",
        "",
        "Counts are unique `(block kind, name)` definitions in the staged input. "
        "`New` means absent from current vanilla; `Overridden` means the active payload differs; "
        "`Identical copies` means the active payload matches. Comments and blank lines are ignored.",
        "",
        "## By stats type",
        "",
        "| Stats type | New | Overridden | Identical copies | Total |",
        "|---|---:|---:|---:|---:|",
    ]
    lines.extend(_count_row(label, counts) for label, counts in report.category_rows())
    lines.extend(
        [
            _count_row("**Total**", report.dispositions),
            "",
            "## Findings",
            "",
        ]
    )
    if not report.findings:
        lines.append("No incomplete overrides or duplicate/ambiguous definitions found.")
    else:
        for finding in report.findings:
            lines.append(
                f"- `{finding.code}` — `{finding.source}:{finding.line}`: {finding.message}"
            )
    lines.append("")
    return "\n".join(lines)


def render_readme(report: Report) -> str:
    lines = [
        "## Content overview",
        "",
        f"Quick counts for the **{report.label}** pak, generated by `tools/audit_content.py` "
        "from the staged stats and the current vanilla reference:",
        "",
        "| Content | New | Overridden | Identical copies |",
        "|---|---:|---:|---:|",
    ]
    lines.extend(_count_row(label, counts, detailed=False) for label, counts in report.group_rows())
    lines.extend(
        [
            _count_row("**Total**", report.dispositions, detailed=False),
            "",
            "`New` = absent from current vanilla; `Overridden` = same entry name with a different "
            "active payload; `Identical copies` = copied unchanged. Use `--md <report.md>` for the "
            "per-type table and full findings. These are pak-vs-vanilla classifications, not "
            "authorship/attribution. Regenerate after content changes; the pre-pack audit also "
            "checks override completeness.",
            "",
        ]
    )
    return "\n".join(lines)


def update_readme(path: Path, report: Report) -> None:
    text = path.read_text()
    begin = text.find(BEGIN_MARKER)
    end = text.find(END_MARKER)
    if begin < 0 or end < 0 or end < begin:
        raise AuditError(f"{path} lacks {BEGIN_MARKER} / {END_MARKER} markers")
    replacement = render_readme(report).rstrip() + "\n"
    updated = text[: begin + len(BEGIN_MARKER)] + "\n" + replacement + text[end:]
    path.write_text(updated)


def print_summary(report: Report, warning_limit: int) -> None:
    print(f"content audit: {report.label}")
    print(f"  stats:  {report.stats_root}")
    print(f"  vanilla: {report.vanilla_root}")
    print(
        "  unique definitions: "
        f"{report.total} (new {report.dispositions.get('addition', 0)}, "
        f"overridden {report.dispositions.get('override', 0)}, "
        f"identical {report.dispositions.get('identical', 0)})"
    )
    for label, counts in report.category_rows():
        print(
            f"  {label}: new {counts.get('addition', 0)}, "
            f"overridden {counts.get('override', 0)}, "
            f"identical {counts.get('identical', 0)}"
        )
    print(
        f"  findings: {len(report.findings)} "
        f"(duplicate inputs {report.duplicate_inputs}, ambiguous vanilla {report.ambiguous_vanilla})"
    )
    for finding in report.findings[:warning_limit]:
        print(f"  [{finding.code}] {finding.source}:{finding.line}: {finding.message}")
    if len(report.findings) > warning_limit:
        print(f"  ... {len(report.findings) - warning_limit} more finding(s); use --md for the full report")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("Usage:", 1)[0])
    parser.add_argument("stats_root", type=Path, help="staged Public/ or other stats tree to audit")
    parser.add_argument(
        "--vanilla",
        type=Path,
        default=Path(os.environ.get("BG3_VANILLA", str(DEFAULT_VANILLA))),
        help="current vanilla stats extract (default: BG3_VANILLA or repo bg3-vanilla-data/)",
    )
    parser.add_argument("--label", default="staged stats", help="name used in reports")
    parser.add_argument("--strict", action="store_true", help="exit 1 when findings are present")
    parser.add_argument("--md", type=Path, help="write the full Markdown report here")
    parser.add_argument("--readme", type=Path, help="replace the marked content-overview section here")
    parser.add_argument("--warnings-limit", type=int, default=40, help="findings printed to stdout")
    args = parser.parse_args(argv)
    try:
        report = audit(args.stats_root, args.vanilla, args.label)
        print_summary(report, max(0, args.warnings_limit))
        if args.md:
            args.md.parent.mkdir(parents=True, exist_ok=True)
            args.md.write_text(render_markdown(report))
            print(f"  markdown: {args.md}")
        if args.readme:
            update_readme(args.readme, report)
            print(f"  readme:   {args.readme}")
    except (AuditError, OSError) as exc:
        print(f"content audit error: {exc}", file=sys.stderr)
        return 2
    if args.strict and report.strict_failed:
        print("content audit: STRICT FAIL — pak must not be built from this input", file=sys.stderr)
        return 1
    if report.findings:
        print("content audit: warnings only (use --strict to enforce)")
    else:
        print("content audit: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
