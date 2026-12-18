#!/usr/bin/env python3
"""Rebuild tools/item_name_index.json — what each root template PRINTS in-game.

Why: an item's DisplayName/Description are NOT in the stats files.  They live on the
ROOT TEMPLATE as loca handles, so a stats entry that borrows another item's template
prints that item's name (and shows its icon).  This tool reads the game's own
RootTemplates + the shipped English loca and writes, for every root template our stats
files reference:

    "<RootTemplate GUID>": {"name","stats","icon","dn","desc"}

where `stats` is the template's own back-pointer (which vanilla stats entry the
template belongs to — vanilla "Maul +2" template => `WPN_Maul_2`) and `dn`/`desc` are
the resolved English strings.  `tools/check_item_rarity.py` uses it to catch names that
lie about the "+N".

Extraction follows tools/README.md recipe 1 (+ the loca, which lives in
Localization/English.pak at Localization/English/English.loca).  Everything lands in
/tmp/opencode/rt (lost on reboot, re-run this script to rebuild).

Usage: python3 tools/gen_item_name_index.py [--keep-tmp]
"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMP = Path("/tmp/opencode/rt")
# the repo is a bind mount of the game's Data/Public (layout since 2026-12-18), so the
# vanilla paks are NOT next to it any more: use the documented install path
# (tools/README.md recipe 1) instead of ROOT.parent
GAME = Path("/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data")
DIVINE = ROOT / "tools" / "divine.sh"
REFS_IN = ["Stats/Generated/Data/Weapon.txt", "Stats/Generated/Data/Armor.txt"]
LAYERS = ["Shared", "SharedDev", "Gustav", "GustavDev"]
# live load order, later file wins (docs/overview.md §3)
RT_FILES = [("Shared.pak", "Public/Shared/RootTemplates/_merged.lsf", "Shared"),
            ("Shared.pak", "Public/SharedDev/RootTemplates/_merged.lsf", "shareddev"),
            ("Gustav.pak", "Public/Gustav/RootTemplates/_merged.lsf", "gustav"),
            ("Gustav.pak", "Public/GustavDev/RootTemplates/_merged.lsf", "gustavdev"),
            ("Gustav.pak", "Public/Honour/RootTemplates/_merged.lsf", "honour"),
            ("GustavX.pak", "Public/GustavX/RootTemplates/_merged.lsf", "gustavx")]
LOCA = ("Localization/English.pak", "Localization/English/English.loca", "English")
# our own staged templates + loca master (mods/chaos-reinforcements): the checker has to
# see the names gen_item_templates.py invented, or it would call them stale template ids.
OURS_TPL = sorted((ROOT / "mods/chaos-reinforcements/Public/ChaosReinforcements"
                   / "RootTemplates").glob("Chaos*.lsx"))
OURS_LOCA = (ROOT / "mods/chaos-reinforcements/Localization/English"
             / "ChaosReinforcements.xml")

RE_ATTR = re.compile(r'<attribute id="([^"]+)" type="[^"]*" (?:value|handle)="([^"]*)"')


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"divine failed: {' '.join(args)}\n{r.stdout}{r.stderr}")
    return r.stdout


def ensure_lsx(pak, packaged, out):
    lsx = TMP / f"{out}.lsx"
    if lsx.exists():
        return lsx
    TMP.mkdir(parents=True, exist_ok=True)
    lsf = TMP / f"{out}.lsf"
    run([str(DIVINE), "-g", "bg3", "-a", "extract-single-file",
         "-s", str(GAME / pak), "-f", packaged, "-d", str(lsf)])
    run([str(DIVINE), "-g", "bg3", "-a", "convert-resource", "-i", "lsf", "-o", "lsx",
         "-s", str(lsf), "-d", str(lsx)])
    lsf.unlink()
    return lsx


def ensure_loca_xml():
    xml = TMP / "English.xml"
    if xml.exists():
        return xml
    TMP.mkdir(parents=True, exist_ok=True)
    loca = TMP / "English.loca"
    if not loca.exists():
        run([str(DIVINE), "-g", "bg3", "-a", "extract-single-file",
             "-s", str(GAME / LOCA[0]), "-f", LOCA[1], "-d", str(loca)])
    run([str(DIVINE), "-g", "bg3", "-a", "convert-loca", "-s", str(loca), "-d", str(xml)])
    return xml


def _nodes(text):
    out = {}
    for seg in re.split(r'<node id="GameObjects">', text)[1:]:
            # only the template's OWN attributes: everything before its first nested
            # node — a nested <node id="Object"> carries its own MapKey entries that
            # would otherwise be mistaken for the template id.
            own = re.split(r"<children>|<node ", seg, maxsplit=1)[0]
            attrs = dict(RE_ATTR.findall(own))
            guid = attrs.get("MapKey", "").lower()
            if not re.fullmatch(r"[0-9a-f-]{36}", guid):
                continue
            out[guid] = {"name": attrs.get("Name", ""), "stats": attrs.get("Stats", ""),
                         "icon": attrs.get("Icon", ""), "dn": attrs.get("DisplayName", ""),
                         "desc": attrs.get("Description", "")}
    return out


def templates():
    out = {}
    for pak, packaged, name in RT_FILES:
        text = ensure_lsx(pak, packaged, name).read_text(encoding="utf-8", errors="replace")
        out.update(_nodes(text))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all-templates", action="store_true",
                    help="index every template, not only the ones our stats files reference")
    args = ap.parse_args()

    want = set()
    for layer in LAYERS:
        for rel in REFS_IN:
            p = ROOT / layer / rel
            if p.exists():
                want |= {g.lower() for g in re.findall(
                    r'data "RootTemplate" "([0-9a-f-]{36})"',
                    p.read_text(encoding="utf-8", errors="replace"))}

    tpls = templates()
    loca = {}
    for src in [ensure_loca_xml()] + ([OURS_LOCA] if OURS_LOCA.exists() else []):
        for m in re.finditer(r'<content contentuid="(h[0-9a-fg]+)" version="\d+">(.*?)</content>',
                             src.read_text(encoding="utf-8", errors="replace"), re.S):
            loca[m.group(1)] = html.unescape(m.group(2))

    for lsx in OURS_TPL:                      # ours win: they are the newest word
        for guid, t in _nodes(lsx.read_text(encoding="utf-8", errors="replace")).items():
            tpls[guid] = t

    keep = tpls if args.all_templates else {g: t for g, t in tpls.items() if g in want}
    index = {g: {"name": t["name"], "stats": t["stats"], "icon": t["icon"],
                 "dn": loca.get(t["dn"], ""), "desc": loca.get(t["desc"], ""),
                 "dn_handle": t["dn"], "desc_handle": t["desc"]}
             for g, t in keep.items()}
    out = ROOT / "tools" / "item_name_index.json"
    out.write_text(json.dumps(index, indent=1, sort_keys=True), encoding="utf-8")
    print(f"templates indexed: {len(tpls)}, written: {len(index)} -> {out}")
    missing = want - set(index)
    if missing:
        print(f"WARNING {len(missing)} referenced GUIDs not found in any RootTemplates file "
              f"(stale template ids?)", file=sys.stderr)
        for g in sorted(missing)[:10]:
            print("   ", g, file=sys.stderr)
    unresolved = [g for g, v in index.items() if not v["dn"]]
    print(f"names resolved: {len(index) - len(unresolved)}/{len(index)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
