#!/usr/bin/env bash
# OBSOLETE since the 2026-12-27 relocation: loose Data/Public deployment is gone by
# design, and loose Data/Mods is not a supported loading route. Use tools/pack_mod.sh
# or tools/pak-switch.sh. The legacy implementation below is retained for git history
# and is intentionally unreachable.
set -euo pipefail

echo "error: deploy_lua_mod.sh is obsolete; use tools/pack_mod.sh or tools/pak-switch.sh" >&2
exit 2

# Legacy loose-deploy implementation — do not re-enable without reviving that channel.

WORKSPACE="${1:-mods/chaos-reinforcements}"
case "$WORKSPACE" in /*) ;; *) WORKSPACE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/$WORKSPACE" ;; esac
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # legacy: repo root
DATA="${BG3_DATA:-/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data}"  # legacy body; unreachable

mode=dry
case "${2:-}" in
  "") ;;
  --dry-run) mode=dry ;;
  --copy)  mode=copy ;;
  --remove) mode=remove ;;
  *) echo "usage: $0 [workspace] [--dry-run|--copy|--remove]" >&2; exit 2 ;;
esac

[ -d "$WORKSPACE" ] || { echo "error: no workspace at $WORKSPACE" >&2; exit 1; }

# Folder name comes from the manifest folder, so it cannot drift from meta.lsx.
folder="$(find "$WORKSPACE/Mods" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | head -1)"
[ -n "$folder" ] || { echo "error: $WORKSPACE/Mods/<Folder> missing" >&2; exit 1; }
[ -f "$WORKSPACE/Mods/$folder/meta.lsx" ] || echo "warning: no meta.lsx for $folder - the game will not list this mod" >&2

if [ "$mode" = copy ] && [ ! -w "$DATA/Mods" ]; then
  echo "error: $DATA/Mods is not writable. Remount rw, then re-run." >&2
  exit 1
fi

copy_tree() { # src dst
  local src="$1" dst="$2" rel
  ( cd "$src" && find . -type f -print ) | while read -r rel; do
    case "$mode" in
      dry)   echo "would copy: $src/${rel#./} -> $dst/${rel#./}" ;;
      copy)  mkdir -p "$dst/$(dirname "$rel")"; cp "$src/$rel" "$dst/$rel"; echo "deployed: $dst/${rel#./}" ;;
      remove) if [ -f "$dst/$rel" ]; then rm "$dst/$rel"; echo "removed: $dst/${rel#./}"; fi ;;
    esac
  done
}

echo "mod folder: $folder   mode: $mode"
[ -d "$WORKSPACE/Mods/$folder" ]   && copy_tree "$WORKSPACE/Mods/$folder" "$DATA/Mods/$folder"
[ -d "$WORKSPACE/Public/$folder" ] && copy_tree "$WORKSPACE/Public/$folder" "$DATA/Public/$folder"

if [ "$mode" != remove ]; then
  cat <<EOF

Next step (load order). The game only loads mods it is told about. Two options:
  a) in-game: Mods screen -> enable '$folder'  (only lists .pak mods; see docs/lua-modding.md sec.4)
  b) by hand: add this UUID to ModOrder and Mods in
     steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/
       Larian Studios/Baldur's Gate 3/modsettings.lsx
     <node id="Module"><attribute id="UUID" value="$(grep -oE 'UUID" type="FixedString" value="[0-9a-f-]+"' "$WORKSPACE/Mods/$folder/meta.lsx" 2>/dev/null | grep -oE '[0-9a-f-]{36}' || echo '<from meta.lsx>')" type="FixedString" /></node>
Then check bin/bg3-print.log (needs LogEnabled=true in bin/ScriptExtenderSettings.json).
EOF
fi
