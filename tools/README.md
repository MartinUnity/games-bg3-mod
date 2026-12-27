# Toolchain & regeneration recipes

Everything the mod pipeline needs, and how to rebuild the pieces that live in
`/tmp` (lost on reboot). Commands below are **tested**, not from memory.
All `divine.sh` paths must be absolute.

The repo is detached build input (no live `Data/Public`). Tools that read the game default
`BG3_DATA` to this install's absolute `.../Baldurs Gate 3/Data`. The creature/pool stat
readers that document `BG3_VANILLA` default it to repo-local `bg3-vanilla-data/`. These are
**per-tool overrides, not global settings**: the classifier/generator and UCL mapper always
use repo-local `bg3-vanilla-data/`; `validate_treasure.py` has its own `--vanilla` flag;
`role_catalog.py` needs the live Progressions extracts in recipes 2 + 3. See each tool's
docstring. `local-datamode.sh`, `probe-loose-loading.sh` and `deploy_lua_mod.sh` are obsolete
and intentionally refuse to run; use the pak build/switch tools instead.

The pre-pack content audit (`tools/audit_content.py`) detects additions versus
overrides globally against current vanilla, checks override block completeness,
and generates the README quick counts. `pack_mod.sh` runs it automatically;
see `docs/content-audit.md` for strict mode, staging, and fixture commands.

## What lives where

| Piece | Location | Survives reboot? |
|---|---|---|
| Divine CLI (lslib, net8.0 build) | `tools/divine-cli/` (repo, in git) | ✅ |
| Mod workspace + Lua | `mods/chaos-reinforcements/` (repo) | ✅ |
| Generated DB / teams | `mods/.../Server/CreatureDB.lua`, `CHAOS_Teams.txt`, `ChaosTeams.lsx` (repo) | ✅ |
| Root-template extracts | `/tmp/opencode/rt/*.lsx` (~93 MB) | ❌ — recipe 1 |
| Live Progressions extracts | `/tmp/opencode/prog/` | ❌ — recipe 2 |
| Third-party mod extracts | `/tmp/opencode/mine*` | ❌ — recipe 3 |
| Lua syntax-check venv | `/tmp/opencode/luachk/` | ❌ — recipe 4 |
| Historical external unpack (2023; partial on this host, not a tool default) | `/home/martin/Documents/mods/bg3-new/bg3-vanilla-data` | ❌ if wiped — reference only |
| Vanilla stats reference (fresh, stats-only; default `BG3_VANILLA`) | `bg3-vanilla-data/` (repo-local, gitignored) | ✅ regenerable — recipe 5 |

`tools/divine.sh` resolves the CLI relative to itself; the old hard-coded
`/tmp/opencode/pak/...` path is gone. Divine CLI flags: `-g bg3 -a <action> -s <src> -d <dst> -f <file-in-pak> -i/-o <fmt> -x <glob>`.

Gotchas (all hit and verified):
- `extract-single-file` needs `-d` as a **full file path**, not a directory.
- `convert-resource` takes `-i lsf -o lsx` and no name flag — output keeps the
  source filename, so name the intermediate file what you want the output named.
- No `xml` support in `convert-resource` (loca uses `-a convert-loca`).

## Recipe 1 — root-template extracts (`/tmp/opencode/rt`)

Needed by `build_creature_db.py` (CreatureDB regen). Sources — all six
`_merged.lsf` live in just three paks:

| lsx name (expected by build_creature_db.py) | pak | packaged path |
|---|---|---|
| `merged.lsx` | Shared.pak | `Public/Shared/RootTemplates/_merged.lsf` |
| `shareddev.lsx` | Shared.pak | `Public/SharedDev/RootTemplates/_merged.lsf` |
| `gustav.lsx` | Gustav.pak | `Public/Gustav/RootTemplates/_merged.lsf` |
| `gustavdev.lsx` | Gustav.pak | `Public/GustavDev/RootTemplates/_merged.lsf` |
| `honour.lsx` | Gustav.pak | `Public/Honour/RootTemplates/_merged.lsf` |
| `gustavx.lsx` | GustavX.pak | `Public/GustavX/RootTemplates/_merged.lsf` |

```bash
GAME="/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data"
mkdir -p /tmp/opencode/rt
extract() {  # $1 pak, $2 packaged path, $3 out name
  ./tools/divine.sh -g bg3 -a extract-single-file -s "$GAME/$1" -f "$2" -d "/tmp/opencode/rt/$3.lsf"
  ./tools/divine.sh -g bg3 -a convert-resource -i lsf -o lsx \
      -s "/tmp/opencode/rt/$3.lsf" -d "/tmp/opencode/rt/$3.lsx"
  rm "/tmp/opencode/rt/$3.lsf"
}
extract Shared.pak  Public/Shared/RootTemplates/_merged.lsf  merged
extract Shared.pak  Public/SharedDev/RootTemplates/_merged.lsf shareddev
extract Gustav.pak  Public/Gustav/RootTemplates/_merged.lsf  gustav
extract Gustav.pak  Public/GustavDev/RootTemplates/_merged.lsf gustavdev
extract Gustav.pak  Public/Honour/RootTemplates/_merged.lsf  honour
extract GustavX.pak Public/GustavX/RootTemplates/_merged.lsf gustavx
```

Then regenerate the DB: `python3 tools/build_creature_db.py`
(uses the blocklist `tools/db_blocklist.txt`; user review workflow:
`tools/CreatureDB.review.lua` — user deletes lines, diff folds into the blocklist, rebuild).

### Recipe 1b — what each template PRINTS (`tools/item_name_index.json`)

Item names/descriptions are NOT in the stats files: they are loca handles on the root
template. `python3 tools/gen_item_name_index.py` extracts the same `_merged.lsf` set as
above (it names the Shared one `Shared.lsx`, not `merged.lsx`) plus the shipped loca, and
writes `{guid: {name, stats, icon, dn, desc, *_handle}}` for every template our
Weapon/Armor stats reference — `stats` is the template's back-pointer to the vanilla entry
it belongs to. Feeds the `name-vs-stats` check in `tools/check_item_rarity.py`.
Manual loca steps, if needed:

```bash
./tools/divine.sh -g bg3 -a extract-single-file -s "$GAME/Localization/English.pak" \
  -f Localization/English/English.loca -d /tmp/opencode/rt/English.loca
./tools/divine.sh -g bg3 -a convert-loca -s /tmp/opencode/rt/English.loca \
  -d /tmp/opencode/rt/English.xml          # 232k strings
```

### Recipe 1c — our own item templates (`ChaosItems.lsx`)

`python3 tools/gen_item_templates.py` finds the custom items whose printed name they
cannot earn and no vanilla template can fix (`check_item_rarity.py`'s warnings), clones
each donor node from the recipe-1 dumps into
`mods/chaos-reinforcements/Public/ChaosReinforcements/RootTemplates/ChaosItems.lsx`
with a deterministic `CHAOI_*` MapKey + our own `DisplayName` handle, writes the names
into their own block of `Localization/English/ChaosReinforcements.xml`, and repoints
`data "RootTemplate"`. Names: `tools/item_name_table.json` (anything absent is derived).
`--dry-run` lists what would change. Then `./tools/pack_mod.sh mods/chaos-reinforcements`
converts the staged `.lsx` to `.lsf` and packs it; `gen_item_name_index.py` reads both so
the checker can verify the new names offline.

## Recipe 2 — live Progressions extracts (`/tmp/opencode/prog`)

Needed by `role_catalog.py` (it refuses to write a catalog when these extracts are
missing); `team_composer.py` carries the verified GUID vocabulary itself. The live
tables beat the 2023 vanilla unpack — installed rework mods reference
post-patch GUIDs.

```bash
GAME="/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data"
mkdir -p /tmp/opencode/prog
./tools/divine.sh -g bg3 -a extract-package -s "$GAME/Shared.pak" -d /tmp/opencode/prog -x "*Progressions.lsx"
./tools/divine.sh -g bg3 -a extract-package -s "$GAME/Gustav.pak" -d /tmp/opencode/prog -x "*Progressions.lsx"
```

## Recipe 3 — third-party mod extracts (`/tmp/opencode/mine*`)

Reference material only (API patterns, UCL progression tables, EO template
shape). Extract from installed paks in the profile Mods folder:

```bash
MODS="/home/martin/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods"
./tools/divine.sh -g bg3 -a extract-package -s "$MODS/UtutsCoreLibrary.pak" -d /tmp/opencode/mine3
# (mine2 = EncountersOverhaul, mine3 = UtutsCoreLibrary/ManyMoreMonsters/Goon's Squad Combat)
```

`gen_teams.py` hard-codes the verified UCL table GUIDs, so team generation does
NOT need this — only the paper-review tools do.

## Recipe 4 — Lua syntax-check venv (`/tmp/opencode/luachk`)

```bash
python3 -m venv /tmp/opencode/luachk
/tmp/opencode/luachk/bin/pip install lupa
# usage:
/tmp/opencode/luachk/bin/python -c "import lupa; rt=lupa.LuaRuntime(); \
  print('compile OK' if rt.eval('load')(open('FILE.lua').read()) else 'SYNTAX ERROR')"
```

## Recipe 5 — vanilla stats reference (repo-local baseline)

`bg3-vanilla-data/` is the current stats-only reference used by the classifier/generator and
the default `BG3_VANILLA` for the creature/pool tools. Layout is `<Pak>/Public/<Layer>/`.
It is gitignored: preserve it when moving the repo, or regenerate after a fresh clone:

```bash
GAME="/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data"
DEST="$PWD/bg3-vanilla-data"
for pak in Shared Gustav GustavX; do
  ./tools/divine.sh -g bg3 -a extract-package -s "$GAME/$pak.pak" \
    -d "$DEST/$pak" -x "Public/*/Stats/*"
done
```

Base paks carry the current stats; hotfix paks carry none. The old external 2023 unpack is
only historical reference and predates later patch nodes — prefer this fresh reference or
live extracts.

## Pack & install

```bash
# build only (no install)
./tools/pack_mod.sh mods/chaos-reinforcements --variant extended --out build/paks

# build + install exactly one variant (core|extended|dev)
./tools/pak-switch.sh extended
```

`pack_mod.sh` stages into a space-free temp dir (Divine silently makes an EMPTY pak when
the source path contains spaces), creates `/tmp/opencode` when needed, and verifies the pak
entry count. `pak-switch.sh` removes the other same-UUID variants before installing. After a
swap, reload and verify the fresh `Script Extender/ChaosReinforcements.log` witness; a visible
pak in the Mods menu is not proof that it loaded.
