#!/usr/bin/env python3
"""Gate: every `add equipment entry "X"` in our Stats/Generated/Equipment.txt must resolve.

Obs #009 taught the pack-level rule (a `new equipment` block only registers from a file named
Stats/Generated/Equipment.txt). One level down there is the same silent-failure class: a pack
entry naming a stats entry that does not exist - or that has no RootTemplate to attach - makes
the whole give a no-op while the log still says nothing (an Osiris CALL returns nil for an
unknown set exactly as on success, GOTCHAS 2). This script is the offline witness: it extracts
vanilla stats single files (Shared/Gustav/SharedDev/GustavDev layers, cached under
/tmp/opencode) and checks every entry our packs reference.

Rules enforced (exit 1 on any failure):
  - entry X exists as `new entry "X"` in some vanilla Data/*.txt layer (load order: later layer
    wins, but for existence any layer is enough),
  - X has a `data "RootTemplate"`, own or inherited through its `using` chain (depth <= 8),
  - no duplicate `new equipment` block names in our Equipment.txt.

Note: this checks the STATS side only. Whether a garment's art composes on a given creature body
is an in-game question (see !chaos_packtest in docs/console-commands.md) - this gate only proves
the entry is real and attachable.

Usage: python3 tools/check_pack_entries.py
"""
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.environ.get(
    "BG3_DATA",
    "/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data",
)  # game install Data; the detached repo is no longer beneath it
DIVINE = os.path.join(REPO, "tools", "divine.sh")
OUR_PACKS = os.path.join(REPO, "mods", "chaos-reinforcements", "Public", "ChaosReinforcements",
                         "Stats", "Generated", "Equipment.txt")
CACHE = "/tmp/opencode"

# layer -> (pak, in-pak prefix). Same set gen_item_name_index.py / sim_pack_pick.py use.
LAYERS = [("Shared", "Shared.pak", "Public/Shared"),
          ("SharedDev", "Shared.pak", "Public/SharedDev"),
          ("Gustav", "Gustav.pak", "Public/Gustav"),
          ("GustavDev", "Gustav.pak", "Public/GustavDev")]
STAT_FILES = ["Armor.txt", "Weapon.txt", "Data.txt", "Object.txt", "ObjectData.txt"]


def extract(layer, pak, prefix, name):
    """One vanilla stats file, cached; returns text or None."""
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, f"STATS_{layer}_{name}")
    if os.path.exists(out):
        return open(out, encoding="utf-8", errors="replace").read()
    pakpath = os.path.join(GAME, pak)
    if not os.path.exists(pakpath):
        return None
    r = subprocess.run([DIVINE, "-g", "bg3", "-a", "extract-single-file",
                        "-s", pakpath, "-f", f"{prefix}/Stats/Generated/Data/{name}",
                        "-d", out], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        return None
    return open(out, encoding="utf-8", errors="replace").read()


def main():
    if not os.path.exists(OUR_PACKS):
        print("FAIL: our Equipment.txt missing:", OUR_PACKS)
        return 1
    ours = open(OUR_PACKS, encoding="utf-8", errors="replace").read()

    packs = re.findall(r'^new equipment "([^"]+)"', ours, re.M)
    dupes = {n for n in packs if packs.count(n) > 1}
    if dupes:
        print("FAIL: duplicate pack names in Equipment.txt:", ", ".join(sorted(dupes)))
        return 1
    entries = re.findall(r'^add equipment entry "([^"]+)"', ours, re.M)
    if not packs:
        print("FAIL: no `new equipment` blocks found in", OUR_PACKS)
        return 1

    # vanilla stats entries: name -> (using, has-own-RootTemplate, layer)
    entries_vanilla = {}
    missing_files = []
    for layer, pak, prefix in LAYERS:
        for name in STAT_FILES:
            txt = extract(layer, pak, prefix, name)
            if txt is None:
                missing_files.append(f"{layer}/{name}")
                continue
            for block in re.split(r'\n(?=new entry ")', txt):
                m = re.match(r'new entry "([^"]+)"', block)
                if not m:
                    continue
                u = re.search(r'^using "([^"]+)"', block, re.M)
                rt = re.search(r'^data "RootTemplate" "([^"]+)"', block, re.M)
                entries_vanilla[m.group(1)] = (u.group(1) if u else "", bool(rt), layer)
    if missing_files:
        print("note: could not extract (skipped):", ", ".join(missing_files))

    def has_root(name, depth=0, seen=()):
        e = entries_vanilla.get(name)
        if e is None or depth > 8 or name in seen:
            return False
        _, own_rt, _ = e
        return own_rt or has_root(e[0], depth + 1, seen + (name,))

    failures = []
    for e in sorted(set(entries)):
        if e not in entries_vanilla:
            failures.append(f"entry {e!r}: no vanilla stats entry with that name in any layer")
        elif not has_root(e):
            failures.append(f"entry {e!r}: exists but no RootTemplate on it or its using-chain")
    for f in failures:
        print("FAIL:", f)
    print(f"our Equipment.txt: {len(packs)} packs, {len(set(entries))} distinct entries; "
          f"vanilla stats entries visible: {len(entries_vanilla)}")
    if failures:
        return 1
    print("PASS: every pack entry resolves to a vanilla stats entry with a RootTemplate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
