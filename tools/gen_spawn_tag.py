#!/usr/bin/env python3
"""Mint the CHAOS_Spawn ownership tag (OBS036 Option A design, owner-approved).

Background: OBS036 proved runtime Osi.SetTag works for ENGINE-KNOWN tag names but
refuses invented ones, and that the TagComponent syncs asynchronously. Vanilla mints
engine-known tags via Public/<Layer>/Tags/<uuid>.lsf resources (see
docs/tag-minting-research.md). This tool implements Option A:

1. Writes the Tags resource
   mods/chaos-reinforcements/Public/ChaosReinforcements/Tags/<uuid>.lsx
   (Name="CHAOS_Spawn", frozen UUID, loca handles, Categories Code) — packed as .lsf
   by tools/pack_mod.sh (which must convert */Tags/*.lsx; see the pack_mod.sh patch).
2. Adds the tag UUID to every GameObjects node of the actor template masters
   (RootTemplates/ChaosTeams.lsx + RootTemplates/ChaosDressed.lsx) IN PLACE,
   idempotently, without re-running the generators (tools/gen_teams.py re-rolls
   spell kits by design — never run it casually). The generators themselves are
   patched to emit the same node on future regens (they import from this file).
3. Insures the two loca entries (DisplayName/DisplayDescription) in the
   Localization/English/ChaosReinforcements.xml master, hand-written section
   above the BEGIN GENERATED marker (the generated block is owned by
   tools/gen_teams.py write_loca_names).

The tag UUID is FROZEN (save compatibility): UUIDv5, URL namespace, name
https://github.com/MartinUnity/games-bg3-mod/tags/CHAOS_Spawn/v1 — the same UUID
the OBS034/035/036 probe candidate used. Do not regenerate it.

Conventions:
- The tag_node_lines/tag_block_lines/tag_child_lines helpers return UNTERMINATED
  lines; every caller adds its own line ending (the patcher appends the block's
  eol; the generators rely on their own join). This keeps gen_teams.py's
  "\r\n".join(tpl_lines) from double-terminating (review finding, 2026-12-30).
- Line-ending note: the template masters are CRLF (some generated files mix
  endings); all reads/writes here are byte-exact (read_bytes/write_bytes) so
  existing endings are preserved and inserted lines use the block opener's own
  ending. Validation always happens BEFORE any bytes are written.

Usage: python3 tools/gen_spawn_tag.py [--check]
  (default) apply all three steps idempotently and validate the results.
  --check   report only; exit 0 if everything is already minted, 1 if not.
"""
from __future__ import annotations

import pathlib
import re
import sys
import uuid
import xml.etree.ElementTree as ET

REPO = pathlib.Path(__file__).resolve().parent.parent
WS = REPO / "mods" / "chaos-reinforcements"
PUB = WS / "Public" / "ChaosReinforcements"

# FROZEN tag identity. UUIDv5(URL, "https://github.com/MartinUnity/games-bg3-mod/
# tags/CHAOS_Spawn/v1") — generated once for the OBS034 probe candidate and reused
# here so the probe evidence and the minted tag refer to the same identity.
CHAOS_SPAWN_TAG_UUID = "7dbec34c-6623-5560-9064-d31f69aeb3e3"
CHAOS_SPAWN_TAG_NAME = "CHAOS_Spawn"
TAG_UUID_NAMESPACE_NOTE = (
    "uuid5(URL, https://github.com/MartinUnity/games-bg3-mod/tags/CHAOS_Spawn/v1)"
)

TAGS_DIR = PUB / "Tags"
TAGS_LSX = TAGS_DIR / f"{CHAOS_SPAWN_TAG_UUID}.lsx"
TEMPLATE_MASTERS = [
    PUB / "RootTemplates" / "ChaosTeams.lsx",
    PUB / "RootTemplates" / "ChaosDressed.lsx",
]
LOCA_XML = WS / "Localization" / "English" / "ChaosReinforcements.xml"
# The hand-written section ends at the first generated-block marker. Note the
# marker line in the shipped .xml has NO leading tab (gen_teams.py's LOCA_BEGIN
# constant carries one and its own fallback path handles the mismatch) — so we
# match on the comment text, not the exact line.
LOCA_BEGIN_TEXT = "<!-- BEGIN GENERATED team names"

# Loca handles: mirrors tools/gen_teams.py loca_handle (same frozen LOCA_NS and
# algorithm) so the tag entries live in the same handle space as the team names.
LOCA_NS = uuid.uuid5(uuid.NAMESPACE_URL, "chaos-reinforcements/CHAOST-loca")


def loca_handle(key: str) -> str:
    """Stable contentuid in loca spelling: 'h' + uuid hex with 'g' for '-'."""
    return "h" + str(uuid.uuid5(LOCA_NS, key)).replace("-", "g")


TAG_LOCA = {
    "DisplayName": (
        loca_handle("tag:CHAOS_Spawn:DisplayName"),
        "Chaos Spawn",
    ),
    "DisplayDescription": (
        loca_handle("tag:CHAOS_Spawn:DisplayDescription"),
        "Marks an actor spawned by the Chaos Reinforcements mod "
        "(wild groups, reinforcement waves, nemesis).",
    ),
}

TAG_DESCRIPTION = (
    "Marks an actor spawned by the Chaos Reinforcements mod; minted so runtime "
    "Osi.SetTag/IsTagged accept the name (OBS036: unknown names are refused)."
)


def tags_resource_lsx() -> str:
    """The Tags resource master, mirroring the vanilla GUARD/AVATAR format
    (attribute order as divine emits it; CRLF like our other .lsx masters)."""
    dn_handle, _ = TAG_LOCA["DisplayName"]
    dd_handle, _ = TAG_LOCA["DisplayDescription"]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<save>",
        '\t<version major="4" minor="0" revision="9" build="0" />',
        '\t<region id="Tags">',
        '\t\t<node id="Tags">',
        f'\t\t\t<attribute id="Description" type="LSString" value="{TAG_DESCRIPTION}" />',
        f'\t\t\t<attribute id="DisplayDescription" type="TranslatedString" handle="{dd_handle}" version="1" />',
        f'\t\t\t<attribute id="DisplayName" type="TranslatedString" handle="{dn_handle}" version="1" />',
        '\t\t\t<attribute id="Icon" type="FixedString" value="" />',
        f'\t\t\t<attribute id="Name" type="FixedString" value="{CHAOS_SPAWN_TAG_NAME}" />',
        f'\t\t\t<attribute id="UUID" type="guid" value="{CHAOS_SPAWN_TAG_UUID}" />',
        "\t\t\t<children>",
        '\t\t\t\t<node id="Categories">',
        "\t\t\t\t\t<children>",
        '\t\t\t\t\t\t<node id="Category">',
        '\t\t\t\t\t\t\t<attribute id="Name" type="LSString" value="Code" />',
        "\t\t\t\t\t\t</node>",
        "\t\t\t\t\t</children>",
        "\t\t\t\t</node>",
        "\t\t\t</children>",
        "\t\t</node>",
        "\t</region>",
        "</save>",
    ]
    return "\r\n".join(lines) + "\r\n"


def tag_child_lines(indent: str) -> list[str]:
    """Just the <node id="Tag"> child (for merging into an existing Tags node).
    Lines are returned UNTERMINATED: every caller adds its own line ending
    (the patcher appends the block eol; generators rely on their join)."""
    return [
        f"{indent}<node id=\"Tag\">",
        f"{indent}\t<attribute id=\"Object\" type=\"guid\" value=\"{CHAOS_SPAWN_TAG_UUID}\" />",
        f"{indent}</node>",
    ]


def tag_node_lines(indent: str) -> list[str]:
    """The <node id="Tags">…</node> block, unterminated lines (for inserting into
    an existing GameObjects <children> wrapper). `indent` is the Tags node's own."""
    return [
        f"{indent}<node id=\"Tags\">",
        f"{indent}\t<children>",
        *tag_child_lines(indent + "\t\t"),
        f"{indent}\t</children>",
        f"{indent}</node>",
    ]


def tag_block_lines(indent: str) -> list[str]:
    """The full <children><node id="Tags">…</node></children> block, unterminated
    lines (for attribute-only templates). `indent` is the wrapper's own indent."""
    return [
        f"{indent}<children>",
        *tag_node_lines(indent + "\t"),
        f"{indent}</children>",
    ]


def _leading_ws(line: str) -> str:
    return re.match(r"^\s*", line).group(0)


NODE_OPEN_RE = re.compile(r"^(\s*)<node id=\"([^\"]+)\">")
TAGS_OPEN_RE = re.compile(r"^\s*<node id=\"Tags\">\s*$")
CHILDREN_RE = re.compile(r"^\s*<children>\s*$")
NODE_CLOSE_RE = re.compile(r"^\s*</node>\s*$")


def _gameobject_blocks(lines: list[str]):
    """Yield (start, end, indent, eol) line-index spans of each GameObjects node.
    end is the index of the node's closing </node> line (inclusive span end).
    Self-closing <node id="X"/> lines match neither open nor close and are
    correctly ignored by the depth count."""
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        m = NODE_OPEN_RE.match(raw.rstrip("\r\n"))
        if m and m.group(2) == "GameObjects":
            indent = m.group(1)
            eol = "\r\n" if raw.endswith("\r\n") else "\n"
            depth = 1
            j = i + 1
            while j < n and depth > 0:
                stripped = lines[j].rstrip("\r\n")
                if NODE_OPEN_RE.match(stripped):
                    depth += 1
                elif NODE_CLOSE_RE.match(stripped):
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if depth != 0:
                raise SystemExit(f"unbalanced GameObjects node at line {i + 1}")
            yield i, j, indent, eol
            i = j + 1
        else:
            i += 1


def _insert_into_existing_children(block: list[str], eol: str) -> list[str]:
    """Insert the Tags node as the first child of the GameObjects node's OWN
    <children> wrapper (the first <children> line after the opener)."""
    out = []
    for k, line in enumerate(block):
        out.append(line)
        if k > 0 and CHILDREN_RE.match(line.rstrip("\r\n")):
            wrapper_indent = _leading_ws(line)
            out.extend(l + eol for l in tag_node_lines(wrapper_indent + "\t"))
            out.extend(block[k + 1:])
            return out
    raise SystemExit("children wrapper not found where expected; refusing to guess")


def _merge_into_existing_tags(block: list[str], eol: str) -> list[str]:
    """Insert our Tag child as the first child of the FIRST existing Tags node's
    children (first match only — a second Tags node must never be double-tagged)."""
    out = []
    i = 0
    while i < len(block):
        line = block[i]
        out.append(line)
        if TAGS_OPEN_RE.match(line.rstrip("\r\n")):
            if i + 1 >= len(block) or not CHILDREN_RE.match(block[i + 1].rstrip("\r\n")):
                raise SystemExit("Tags node without a <children> wrapper; refusing to guess")
            out.append(block[i + 1])
            tags_indent = _leading_ws(line)
            out.extend(l + eol for l in tag_child_lines(tags_indent + "\t\t"))
            out.extend(block[i + 2:])  # first match only; rest passes through
            return out
        i += 1
    raise SystemExit("Tags opener announced but not found; refusing to guess")


def patch_template_text(text: str, tag_uuid: str = CHAOS_SPAWN_TAG_UUID) -> tuple[str, dict]:
    """Insert the CHAOS_Spawn Tags node into every GameObjects node that lacks it.
    Idempotent; preserves each line's existing ending; merges into an existing
    Tags node or children wrapper instead of creating a duplicate wrapper.
    Returns (new_text, stats)."""
    lines = text.splitlines(keepends=True)
    stats = {"templates": 0, "inserted": 0, "merged": 0, "wrapped": 0, "already": 0}
    out: list[str] = []
    cursor = 0
    for start, end, indent, eol in _gameobject_blocks(lines):
        out.extend(lines[cursor:start])
        block = lines[start:end + 1]
        stats["templates"] += 1
        block_text = "".join(block)
        if tag_uuid in block_text:
            stats["already"] += 1
            out.extend(block)
        elif any(TAGS_OPEN_RE.match(l.rstrip("\r\n")) for l in block):
            out.extend(_merge_into_existing_tags(block, eol))
            stats["merged"] += 1
        elif any(CHILDREN_RE.match(l.rstrip("\r\n")) for l in block[1:]):
            out.extend(_insert_into_existing_children(block, eol))
            stats["wrapped"] += 1
        else:
            out.extend(block[:-1])  # everything but the closing </node>
            out.extend(l + eol for l in tag_block_lines(indent + "\t"))
            out.append(block[-1])   # the closing </node>
            stats["inserted"] += 1
        cursor = end + 1
    out.extend(lines[cursor:])
    return "".join(out), stats


def _validate_patched(text: str, path_label: str) -> dict:
    """Parse the patched text and assert every GameObjects node carries the tag
    EXACTLY once (occurrence count == template count catches double-tagging)."""
    root = ET.fromstring(text)
    gameobjects = root.findall(".//node[@id='GameObjects']")
    occurrences = text.count(f'value="{CHAOS_SPAWN_TAG_UUID}"')
    tagged = sum(
        1
        for node in gameobjects
        if node.find("./children/node[@id='Tags']/children/node[@id='Tag']"
                     f"/attribute[@id='Object'][@value='{CHAOS_SPAWN_TAG_UUID}']") is not None
    )
    if tagged != len(gameobjects) or occurrences != len(gameobjects):
        raise SystemExit(
            f"{path_label}: tagged {tagged}/{len(gameobjects)} templates, "
            f"{occurrences} UUID occurrences — expected exactly one per template"
        )
    return {"parsed_templates": len(gameobjects), "tagged_templates": tagged,
            "uuid_occurrences": occurrences}


def patch_template_file(path: pathlib.Path, check: bool = False) -> dict:
    # read_bytes().decode() — NOT read_text(): universal-newline mode would
    # translate CRLF to LF and silently reformat these masters on write.
    text = path.read_bytes().decode("utf-8")
    new_text, stats = patch_template_text(text)
    rel = str(path.relative_to(REPO)) if path.is_relative_to(REPO) else str(path)
    stats["file"] = rel
    # validate BEFORE any bytes are written (review finding: a failed check must
    # never leave partial bytes in the master)
    stats.update(_validate_patched(new_text, rel))
    if not check and new_text != text:
        path.write_bytes(new_text.encode("utf-8"))
    return stats


def ensure_loca_entries(check: bool = False, path: pathlib.Path | None = None) -> dict:
    path = path or LOCA_XML
    text = path.read_bytes().decode("utf-8")  # byte-exact: keep line endings
    eol = "\r\n" if "\r\n" in text else "\n"
    missing = []
    for attr, (handle, value) in TAG_LOCA.items():
        if f'contentuid="{handle}"' not in text:
            esc = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            missing.append(f'\t<content contentuid="{handle}" version="1">{esc}</content>')
    rel = str(path.relative_to(REPO)) if path.is_relative_to(REPO) else str(path)
    if not missing:
        return {"file": rel, "added": 0, "already": len(TAG_LOCA)}
    if check:
        return {"file": rel, "added": len(missing), "already": 0}
    begin = text.find(LOCA_BEGIN_TEXT)
    if begin < 0:
        raise SystemExit(f"{path}: no generated-block marker; refusing to guess placement")
    # insert as hand-written entries directly above the generated block marker
    line_start = text.rfind("\n", 0, begin) + 1
    insertion = eol.join(missing) + eol
    new_text = text[:line_start] + insertion + text[line_start:]
    ET.fromstring(new_text)  # validate BEFORE writing
    path.write_bytes(new_text.encode("utf-8"))
    return {"file": rel, "added": len(missing), "already": 0}


def write_tags_resource(check: bool = False, path: pathlib.Path | None = None) -> dict:
    path = path or TAGS_LSX
    content = tags_resource_lsx()
    exists = path.exists() and path.read_bytes().decode("utf-8") == content
    rel = str(path.relative_to(REPO)) if path.is_relative_to(REPO) else str(path)
    ET.fromstring(content)  # fail fast on malformed XML, before any write
    if not check and not exists:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    return {
        "file": rel,
        "written": 0 if exists else 1,
        "already": 1 if exists else 0,
    }


def main() -> int:
    check = "--check" in sys.argv[1:]
    results = [write_tags_resource(check=check)]
    for master in TEMPLATE_MASTERS:
        results.append(patch_template_file(master, check=check))
    results.append(ensure_loca_entries(check=check))
    dirty = False
    for r in results:
        print(r)
        if r.get("written") or r.get("added") or r.get("inserted") or r.get("merged") or r.get("wrapped"):
            dirty = True
    if check:
        print("CHECK: " + ("CHANGES NEEDED" if dirty else "already fully minted"))
        return 1 if dirty else 0
    print("minted CHAOS_Spawn tag:", CHAOS_SPAWN_TAG_UUID, f"({TAG_UUID_NAMESPACE_NOTE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
