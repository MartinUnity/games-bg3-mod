#!/usr/bin/env python3
"""Scan the mod's spawn donor templates for binary Treasures/TradeTreasures nodes.

Background (docs/drop-chains.md section 14): vanilla character root templates can
carry ``Treasures`` / ``TradeTreasures`` child nodes whose ``TreasureItem``
``Object`` attributes name treasure tables. The engine rolls those tables into the
character (inventory at creation, corpse on death — the ``Die()`` query carries a
``_GenerateTreasure`` flag), so a ``CreateAtObject`` spawn inherits that loot even
though no story goal wires it. drop-chains.md section 1 previously described
corpse wiring as story-binary only; this tool makes the template-side channel
visible for every template we spawn.

What it scans:
  * every ``Name_UUID`` template reference in ``mods/chaos-reinforcements/**/*.lua``
    (CreatureDB ids, equip pools, probe commands),
  * every template MapKey shipped in ``mods/chaos-reinforcements/Public/.../RootTemplates/*.lsx``
    plus their ``ParentTemplateId`` donors,
  * looked up against converted vanilla root-template dumps (``<Layer>.lsx``),
  * cross-checked against ``variant-manifest.txt`` so a donor table we also
    override (decision extended/both/dev) is flagged — that is the combination
    where OUR content reaches mobs through this channel.

Root-template input, either:
  * ``--lsx-dir DIR`` (repeatable): directories of pre-converted ``<Layer>.lsx``
    dumps (e.g. build/visual-index-expansion/current), or
  * no ``--lsx-dir``: extract ``*RootTemplates*`` from the live game paks
    (``--game-data``, default the standard Steam path) with tools/divine.sh into a
    temp dir and convert each ``_merged.lsf`` to ``<Layer>.lsx``.

Usage:
  python3 tools/scan_donor_treasures.py                 # live paks, report to stdout
  python3 tools/scan_donor_treasures.py --md docs/donor-treasures.md
  python3 tools/scan_donor_treasures.py --lsx-dir build/visual-index-expansion/current
  python3 tools/scan_donor_treasures.py --strict        # exit 1 if any donor rolls loot

Exit codes: 0 clean/report written, 1 with --strict when donors carry non-Empty
treasure tables, 2 on input errors. Read-only: never writes outside --md and the
temp extraction dir.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LUA_DIR = REPO / "mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua"
MOD_TEMPLATES = REPO / "mods/chaos-reinforcements/Public/ChaosReinforcements/RootTemplates"
MANIFEST = REPO / "mods/chaos-reinforcements/variant-manifest.txt"
DIVINE = REPO / "tools/divine.sh"
DEFAULT_GAME_DATA = Path(
    "/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data")
DOTNET_ENV = {"DOTNET_CLI_HOME": "/tmp/opencode/dotnet-home",
              "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"}
PAK_LAYERS = ["Gustav", "Shared", "GustavX"]  # paks carrying Public/*/RootTemplates/_merged.lsf

RE_NAME_UUID = re.compile(
    r'"([A-Za-z0-9_]+)_([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"')
RE_NODE_OPEN = re.compile(r'^\s*<node id="([^"]*)">\s*$')  # id may be empty (<>...</node> pairs)
RE_CHILDREN_OPEN = re.compile(r'^\s*<children>\s*$')
RE_NODE_CLOSE = re.compile(r'^\s*</node>\s*$')
RE_CHILDREN_CLOSE = re.compile(r'^\s*</children>\s*$')
RE_ATTR = re.compile(r'^\s*<attribute id="([^"]+)" type="[^"]+" value="([^"]*)"')
RE_MAPKEY_ATTR = re.compile(r'^\s*<attribute id="MapKey" type="FixedString" value="([^"]+)"', re.M)
RE_PARENT_ATTR = re.compile(r'^\s*<attribute id="ParentTemplateId" type="FixedString" value="([^"]+)"', re.M)


def parse_root_templates(path):
    """Parse one converted root-template lsx into {mapkey: template-info}.

    Indent-agnostic: tracks the open-node stack, so both Divine convert-resource
    output and older repo dumps parse identically. TreasureItem Object values are
    collected under the enclosing Treasures/TradeTreasures node of each template.
    """
    templates = {}
    stack = []          # open element ids ('node id' values and 'children')
    cur = None          # current top-level template dict
    section = None      # 'treasures' | 'trade' while inside such a node
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = RE_NODE_OPEN.match(line)
            if m:
                node = m.group(1)
                # top-level template: GameObjects directly under Templates>children
                if node == "GameObjects" and stack[-2:] == ["Templates", "children"]:
                    cur = {"name": None, "mapkey": None, "type": None, "parent": None,
                           "stats": None, "treasures": [], "trade": []}
                    section = None
                elif cur is not None and node in ("Treasures", "TradeTreasures") and \
                        stack == ["Templates", "children", "GameObjects", "children"]:
                    # only a direct child of the template itself counts
                    section = "treasures" if node == "Treasures" else "trade"
                stack.append(node)
                continue
            if RE_CHILDREN_OPEN.match(line):
                stack.append("children")
                continue
            if RE_NODE_CLOSE.match(line) or RE_CHILDREN_CLOSE.match(line):
                if stack:
                    closed = stack.pop()
                    if cur is not None and closed in ("Treasures", "TradeTreasures"):
                        section = None
                    if cur is not None and closed == "GameObjects" and \
                            stack[-2:] == ["Templates", "children"]:
                        if cur["mapkey"]:
                            templates[cur["mapkey"]] = cur
                        cur = None
                        section = None
                continue
            if cur is None:
                continue
            m = RE_ATTR.match(line)
            if not m:
                continue
            attr, value = m.group(1), m.group(2)
            direct = stack == ["Templates", "children", "GameObjects"]
            if direct:
                if attr == "Name":
                    cur["name"] = value
                elif attr == "MapKey":
                    cur["mapkey"] = value
                elif attr == "Type":
                    cur["type"] = value
                elif attr == "ParentTemplateId":
                    cur["parent"] = value
                elif attr == "Stats":
                    cur["stats"] = value
            elif attr == "Object" and section and len(stack) >= 3 and \
                    stack[-1] == "TreasureItem" and \
                    stack[-3] == ("Treasures" if section == "treasures" else "TradeTreasures"):
                cur[section].append(value)
    return templates


def collect_spawn_refs(lua_dir=LUA_DIR, templates_dir=MOD_TEMPLATES):
    """UUIDs of every template the mod can spawn or inherit from, with sources."""
    refs = {}  # uuid -> set of source labels

    def add(uuid, source):
        refs.setdefault(uuid, set()).add(source)

    for lua in sorted(Path(lua_dir).rglob("*.lua")):
        text = lua.read_text(encoding="utf-8", errors="replace")
        for m in RE_NAME_UUID.finditer(text):
            add(m.group(2), "lua:" + lua.name)
    for lsx in sorted(Path(templates_dir).glob("*.lsx")):
        text = lsx.read_text(encoding="utf-8", errors="replace")
        for m in RE_MAPKEY_ATTR.finditer(text):
            add(m.group(1), "mod-template:" + lsx.name)
        for m in RE_PARENT_ATTR.finditer(text):
            add(m.group(1), "mod-parent:" + lsx.name)
    return refs


def load_manifest_table_decisions(path=MANIFEST):
    """{table name: decision} for treasuretable rows in the variant manifest."""
    decisions = {}
    if not path.exists():
        return decisions
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split(" :: ")
        if len(parts) != 3:
            continue
        kind_name, decision = parts[1], parts[2].strip()
        if kind_name.startswith("treasuretable "):
            decisions[kind_name[len("treasuretable "):].strip()] = decision
    return decisions


def extract_live_dumps(game_data, workdir, divine=DIVINE):
    """Extract + convert RootTemplates from the live paks into <Layer>.lsx files."""
    env = dict(os.environ)
    env.update(DOTNET_ENV)
    for layer in PAK_LAYERS:
        pak = game_data / f"{layer}.pak"
        if not pak.exists():
            continue
        subprocess.run([str(divine), "-g", "bg3", "-a", "extract-package",
                        "-s", str(pak), "-d", str(workdir), "-x", "*RootTemplates*"],
                       check=True, env=env, capture_output=True, text=True)
    out = []
    for lsf in sorted(workdir.rglob("_merged.lsf")):
        rel = lsf.relative_to(workdir)
        layer_name = rel.parts[1] if len(rel.parts) > 1 else "Unknown"
        dest = workdir / f"{layer_name}.lsx"
        subprocess.run([str(divine), "-g", "bg3", "-a", "convert-resource",
                        "-s", str(lsf.resolve()), "-d", str(dest.resolve())],
                       check=True, env=env, capture_output=True, text=True)
        out.append(dest)
    return out


def build_report(templates, refs, decisions):
    """Join spawn refs against templates; return (rows, overridden_tables)."""
    rows = []
    for uuid, sources in sorted(refs.items()):
        t = templates.get(uuid)
        if not t or t["type"] != "character":
            continue
        treasures = [v for v in t["treasures"] if v and v != "Empty"]
        trade = [v for v in t["trade"] if v and v != "Empty"]
        if not treasures and not trade:
            continue
        rows.append({
            "uuid": uuid,
            "name": t["name"] or "?",
            "sources": sorted(sources),
            "treasures": treasures,
            "trade": trade,
            "overridden": sorted({v for v in treasures + trade
                                  if decisions.get(v) in ("extended", "both", "dev")}),
        })
    return rows


def render_markdown(rows, decisions, template_count, ref_count):
    lines = [
        "# Donor template Treasures/TradeTreasures scan",
        "",
        "Generated by `tools/scan_donor_treasures.py` — regenerate, do not hand-edit.",
        "Character root templates can carry binary `Treasures`/`TradeTreasures` nodes",
        "(`TreasureItem` `Object` = treasure table name) that the engine rolls into the",
        "character at creation and/or on death, so `CreateAtObject` spawns inherit that",
        "loot with no story-goal wiring. See docs/drop-chains.md section 14.",
        "",
        f"Templates parsed: {template_count}; spawn refs checked: {ref_count};",
        f"character donors with non-Empty treasure tables: {len(rows)}.",
        "",
        "| Donor template | UUID | Rolled by | Treasures | TradeTreasures | We override |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append("| {name} | `{uuid}` | {src} | {tr} | {td} | {ov} |".format(
            name=r["name"], uuid=r["uuid"],
            src=", ".join(s.replace("lua:", "").replace("mod-template:", "tpl:")
                          .replace("mod-parent:", "parent:") for s in r["sources"]),
            tr=", ".join(f"`{v}`" for v in r["treasures"]) or "—",
            td=", ".join(f"`{v}`" for v in r["trade"]) or "—",
            ov=", ".join(f"`{v}`" for v in r["overridden"]) or "—"))
    overridden = sorted({v for r in rows for v in r["overridden"]})
    lines += [
        "",
        f"Donor tables we also override via the manifest: "
        f"{', '.join('`' + v + '`' for v in overridden) if overridden else 'none'}.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None, refs=None, decisions=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lsx-dir", type=Path, action="append", default=[],
                        help="directory of pre-converted <Layer>.lsx root-template dumps "
                             "(repeatable); default: extract from the live game paks")
    parser.add_argument("--game-data", type=Path, default=DEFAULT_GAME_DATA,
                        help="game Data dir for live extraction (default: standard Steam path)")
    parser.add_argument("--md", type=Path, default=None,
                        help="write the markdown report to this path")
    parser.add_argument("--strict", action="store_true",
                        help="exit 1 when any spawn donor carries non-Empty treasure tables")
    args = parser.parse_args(argv)

    if refs is None:
        refs = collect_spawn_refs()
    if decisions is None:
        decisions = load_manifest_table_decisions()

    if args.lsx_dir:
        dumps = []
        for d in args.lsx_dir:
            dumps.extend(sorted(d.glob("*.lsx")))
        if not dumps:
            print("error: no .lsx dumps found in --lsx-dir paths", file=sys.stderr)
            return 2
    else:
        if not args.game_data.exists():
            print(f"error: game Data dir not found: {args.game_data}", file=sys.stderr)
            return 2
        tmp = tempfile.TemporaryDirectory(prefix="donor-treasures-")
        try:
            dumps = extract_live_dumps(args.game_data, Path(tmp.name))
        except subprocess.CalledProcessError as e:
            print(f"error: divine failed: {e.stderr or e}", file=sys.stderr)
            return 2
        if not dumps:
            print("error: no RootTemplates found in the game paks", file=sys.stderr)
            return 2
        templates = {}
        for d in dumps:
            templates.update(parse_root_templates(d))
        rows = build_report(templates, refs, decisions)
        report = render_markdown(rows, decisions, len(templates), len(refs))
        print(report)
        if args.md:
            args.md.write_text(report, encoding="utf-8")
            print(f"wrote {args.md}")
        tmp.cleanup()
        return 1 if (args.strict and rows) else 0

    templates = {}
    for d in dumps:
        templates.update(parse_root_templates(d))
    rows = build_report(templates, refs, decisions)
    report = render_markdown(rows, decisions, len(templates), len(refs))
    print(report)
    if args.md:
        args.md.write_text(report, encoding="utf-8")
        print(f"wrote {args.md}")
    return 1 if (args.strict and rows) else 0


if __name__ == "__main__":
    sys.exit(main())
