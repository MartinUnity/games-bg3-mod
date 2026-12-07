#!/usr/bin/env python3
"""Give our ladder/epic items their OWN root templates, so their names tell the truth.

Why: an item's printed name is the ROOT TEMPLATE's DisplayName (loca handle), never
part of the stats entry (GOTCHAS §4).  Vanilla ships only "+1" and "+2" item templates,
so a rung that grants +3/+4 AC or a +3 enchantment has nothing honest to borrow: it
keeps printing "+2".  `check_item_rarity.py --only name-vs-stats` lists them as warnings.

This tool mints one root template per such stats entry (clone of the donor node it
already uses, so model/icon/physics/children stay identical), re-keyed to a deterministic
MapKey, with `Stats` pointing back at OUR entry and a `DisplayName` handle from our own
.loca — the v3.56 pattern that made creature names survive save/load.  Then it repoints
`data "RootTemplate"` in the stats file at the new id.

Outputs (all in git, all consumed by tools/pack_mod.sh -> ChaosReinforcements.pak):
  mods/chaos-reinforcements/Public/ChaosReinforcements/RootTemplates/ChaosItems.lsx
  mods/chaos-reinforcements/Localization/English/ChaosReinforcements.xml   (its own block)
and edits the stats files in place (CRLF preserved).

Names: `tools/item_name_table.json` maps stats entry -> the name to print.  Anything
missing gets a derived "<family display name> +<real bonus>".  The namespace constants
below are FROZEN: changing one re-mints every template id and orphans existing saves
(the v3.55 lesson).

Usage: python3 tools/gen_item_templates.py [--dry-run] [--only NAME,..]
"""
import json
import pathlib
import re
import sys
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_item_rarity as cir                    # noqa: E402
import gen_item_name_index as gin                  # noqa: E402

ROOT = cir.ROOT
MOD = ROOT / "mods" / "chaos-reinforcements"
OUT_TPL = MOD / "Public" / "ChaosReinforcements" / "RootTemplates" / "ChaosItems.lsx"
OUT_LOCA = MOD / "Localization" / "English" / "ChaosReinforcements.xml"
NAME_TABLE = ROOT / "tools" / "item_name_table.json"

TEMPLATE_NS = uuid.uuid5(uuid.NAMESPACE_URL, "chaos-reinforcements/items")
LOCA_NS = uuid.uuid5(uuid.NAMESPACE_URL, "chaos-reinforcements/items-loca")
LOCA_BEGIN = "\t<!-- BEGIN GENERATED item names (tools/gen_item_templates.py) -->"
LOCA_END = "\t<!-- END GENERATED item names -->"
CRLF = "\r\n"


def item_mapkey(entry):
    return str(uuid.uuid5(TEMPLATE_NS, entry))


def loca_handle(text):
    return "h" + str(uuid.uuid5(LOCA_NS, text)).replace("-", "g")


def set_attr(node, attr, value):
    """Replace one attribute line inside a cloned node (adds it before Name if absent)."""
    pat = re.compile(rf'<attribute id="{attr}"[^>]*/>')
    line = f'<attribute id="{attr}" type="FixedString" value="{value}" />'
    if pat.search(node):
        return pat.sub(line, node, count=1)
    return node.replace('<attribute id="Name"', line + CRLF + "\t\t\t\t\t\t"
                        '<attribute id="Name"', 1)


def set_handle(node, attr, handle):
    line = (f'<attribute id="{attr}" type="TranslatedString" handle="{handle}" '
            f'version="1" />')
    pat = re.compile(rf'<attribute id="{attr}" type="TranslatedString"[^>]*/>')
    if pat.search(node):
        return pat.sub(line, node, count=1)
    return node.replace('<attribute id="Icon"', line + CRLF + "\t\t\t\t\t\t"
                        '<attribute id="Icon"', 1)


def donor_node(guid):
    """The verbatim `<node id="GameObjects">…</node>` of a vanilla template."""
    needle = f'<attribute id="MapKey" type="FixedString" value="{guid}" />'
    for pak, packaged, out in gin.RT_FILES:
        text = gin.ensure_lsx(pak, packaged, out).read_text(encoding="utf-8",
                                                             errors="replace")
        i = text.find(needle)
        if i < 0:
            continue
        start = text.rfind('<node id="GameObjects">', 0, i)
        if start < 0:
            continue
        depth = 0
        for m in re.finditer(r"<node\b[^>]*?(/?)>|</node>", text[start:]):
            if m.group(0) == "</node>":
                depth -= 1
            elif not m.group(1):
                depth += 1
            if depth == 0:
                return text[start:start + m.end()]   # m indexes the slice, not text
    return None


def targets(entries, registry, name_index, vanilla_of):
    """Custom entries whose printed name lies and that no vanilla template can fix."""
    tpl_for = cir.honest_vanilla_templates(name_index, set().union(*vanilla_of.values() or [set()]))
    out = []
    for e in entries:
        if e["name"] in vanilla_of.get(e["file"], set()):
            continue                          # vanilla's own item, not ours to rename
        guid = (e["kv"].get("RootTemplate") or "").lower()
        t = name_index.get(guid)
        if t is None or e["name"] in cir.ACK:
            continue
        printed = cir.printed_claim(t["dn"])
        bonus = cir.real_bonus(e, registry)
        if printed is None or bonus is None or printed == bonus:
            continue
        family, _ = cir.family_of(e["name"])
        if tpl_for.get((family, bonus)) not in (None, guid):
            continue                          # --fix-templates handles that one
        out.append((e, t, guid, printed, bonus))
    return out


def main(argv):
    dry = "--dry-run" in argv
    only = set()
    for a in argv:
        if a.startswith("--only="):
            only = set(a.split("=", 1)[1].split(","))
    table = json.loads(NAME_TABLE.read_text(encoding="utf-8")) if NAME_TABLE.exists() else {}

    entries, registry, base = [], {}, {}
    for layer in cir.LAYERS:
        for rel in cir.ITEM_FILES:
            p = ROOT / layer / rel
            if p.exists():
                for e in cir.parse(p):
                    entries.append(e)
                    registry[e["name"]] = e
    for e in entries:
        base.setdefault(e["file"], cir.baseline_names(e["file"], cir.VANILLA_BASELINE))
    vanilla = set().union(*[v for v in base.values() if v] or [set()])
    name_index = json.loads((ROOT / "tools" / "item_name_index.json").read_text(encoding="utf-8"))

    todo = [t for t in targets(entries, registry, name_index, base) if not only or t[0]["name"] in only]
    if not todo:
        print("nothing to do: no item prints a name it cannot honestly earn")
        return 0

    nodes, loca, edits = [], {}, []
    for e, t, guid, printed, bonus in sorted(todo, key=lambda x: x[0]["name"]):
        entry = e["name"]
        donor = donor_node(guid)
        if donor is None:
            print(f"ERROR {entry}: donor template {guid} not found in the vanilla dumps")
            return 1
        family_dn = re.sub(r"\s*\+\d+\s*$", "", t["dn"]).strip()
        name = table.get(entry) or (f"{family_dn} +{bonus}" if bonus > 0 else family_dn)
        key, handle = item_mapkey(entry), loca_handle(name)
        node = set_attr(donor, "MapKey", key)
        node = set_attr(node, "Name", f"CHAOI_{entry}")
        node = set_attr(node, "Stats", entry)
        node = set_handle(node, "DisplayName", handle)
        nodes.append(node)
        loca[handle] = name
        edits.append((e, key, name, printed, bonus))

    print(f"{'DRY ' if dry else ''}{len(todo)} items get their own root template:")
    for e, key, name, printed, bonus in edits:
        print(f"  {e['name']:28} prints +{printed} -> '{name}' (grants +{bonus})  {key[:8]}…")
    if dry:
        return 0

    OUT_TPL.parent.mkdir(parents=True, exist_ok=True)
    OUT_TPL.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>' + CRLF +
        "<save>" + CRLF +
        '\t<version major="4" minor="0" revision="9" build="0" />' + CRLF +
        '\t<region id="Templates">' + CRLF +
        '\t\t<node id="Templates">' + CRLF +
        "\t\t\t<children>" + CRLF +
        CRLF.join(nodes) + CRLF +
        "\t\t\t</children>" + CRLF +
        "\t\t</node>" + CRLF + "\t</region>" + CRLF + "</save>" + CRLF, encoding="utf-8")

    text = OUT_LOCA.read_text(encoding="utf-8")
    block = "\n".join([LOCA_BEGIN] +
                      [f'\t<content contentuid="{h}" version="1">'
                       f'{loca[h].replace("&", "&amp;").replace("<", "&lt;")}</content>'
                       for h in sorted(loca)] + [LOCA_END])
    b = text.find(LOCA_BEGIN)
    if b >= 0:
        en = text.find(LOCA_END, b)
        if en < 0:
            raise SystemExit(f"{OUT_LOCA}: item-name block has BEGIN but no END marker")
        text = text[:b] + block + text[en + len(LOCA_END):]
    else:
        close = text.rfind("</contentList>")
        text = text[:close].rstrip("\n") + "\n" + block + "\n" + text[close:]
    OUT_LOCA.write_text(text, encoding="utf-8")

    for e, key, name, printed, bonus in edits:
        line = e["kvline"].get("RootTemplate")
        if not line:
            print(f"ERROR {e['name']}: no data \"RootTemplate\" line to repoint")
            return 1
        raw = e["file"].read_text(encoding="utf-8", newline="")
        rows = raw.splitlines(keepends=True)
        rows[line - 1] = f'data "RootTemplate" "{key}"' + ("\r\n" if "\r\n" in raw else "\n")
        e["file"].write_text("".join(rows), encoding="utf-8", newline="")
    print(f"wrote {len(nodes)} templates -> {OUT_TPL.relative_to(ROOT)}")
    print(f"wrote {len(loca)} loca names  -> {OUT_LOCA.relative_to(ROOT)}")
    print("repointed data \"RootTemplate\" in the stats files")
    print("next: python3 tools/gen_item_name_index.py && python3 tools/check_item_rarity.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
