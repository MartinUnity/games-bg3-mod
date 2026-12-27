#!/usr/bin/env bash
# Swap the installed Chaos Reinforcements variant: core | extended | dev.
#
# All three paks share one mod UUID, so exactly ONE can be enabled at a time.
# This tool builds the requested variant fresh from the workspace (so it always
# reflects the current flags/manifest), then replaces the pak in the profile
# Mods dir. The game picks it up on the next load/reload; if BG3 reset the mod
# list, restore the exact known-good modsettings/module set rather than blindly
# using Enable all (inactive paks may be present).
#
#   tools/pak-switch.sh core|extended|dev
#
# dev = local experiments pak (Extended + dev-flagged blocks, never released).
# Built paks land in build/paks/ (gitignored). Set MODS_DIR to override the
# profile Mods dir (used by tests).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# NB: keep the apostrophe path out of ${VAR:-default} — bash parses quotes inside
# the ${} word even within double quotes (unmatched ' = syntax error).
DEFAULT_MODS="/home/martin/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods"
MODS_DIR="${MODS_DIR:-$DEFAULT_MODS}"
OUT="$REPO/build/paks"

variant="${1:-}"
case "$variant" in
  core)     pak="ChaosReinforcements.pak" ;;
  extended) pak="ChaosReinforcements-Extended.pak" ;;
  dev)      pak="ChaosReinforcements-Dev.pak" ;;
  *) echo "usage: $0 core|extended|dev" >&2; exit 2 ;;
esac

mkdir -p "$OUT" "$MODS_DIR"
mkdir -p /tmp/opencode

echo "building $variant ..."
if ! "$REPO/tools/pack_mod.sh" mods/chaos-reinforcements --variant "$variant" --out "$OUT" \
     > "$OUT/build-$variant.log" 2>&1; then
  echo "error: build failed — see $OUT/build-$variant.log" >&2
  tail -20 "$OUT/build-$variant.log" >&2
  exit 1
fi
[ -f "$OUT/$pak" ] || { echo "error: expected $OUT/$pak missing" >&2; exit 1; }

# exactly one variant in Mods at a time (same UUID)
rm -f "$MODS_DIR/ChaosReinforcements.pak" \
      "$MODS_DIR/ChaosReinforcements-Extended.pak" \
      "$MODS_DIR/ChaosReinforcements-Dev.pak"
cp "$OUT/$pak" "$MODS_DIR/$pak"

echo "installed: $MODS_DIR/$pak ($(stat -c%s "$MODS_DIR/$pak") bytes)"
echo "next: reload the game; if the mod list was reset, restore your known-good modsettings/module set (do not blindly Enable all; inactive paks may be present)."
