#!/usr/bin/env bash
# Diagnostic tool: how does BG3 load loose stats files from Data/Public?
#
#   tools/probe-loose-loading.sh prep     backup XPData.txt + move ChaosReinforcements paks out of the load order
#   tools/probe-loose-loading.sh a        PROBE A: real XPData.txt moved away (renaming test) + invented-name
#                     ZZZ_PROBE.txt with key "Level1","7777"
#   tools/probe-loose-loading.sh b        PROBE B: XPData.txt present at the vanilla path but key-less
#   tools/probe-loose-loading.sh c        PROBE C: key-less XPData.txt + invented-name ZZZ_PROBE.txt (Level1=7777)
#   tools/probe-loose-loading.sh restore  undo everything (git status returns to clean)
#
# THE GAME MUST BE CLOSED while running these. Run in order: prep -> a -> (launch, observe)
# -> b -> (launch, observe) -> restore. Do not commit while probing.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"   # tools/ -> Data/Public
PROBE="$REPO/build/probe"
BACKUP="$PROBE/backup"
MODS="/home/martin/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods"
XPDIR="$REPO/Shared/Stats/Generated/Data"
XP="$XPDIR/XPData.txt"
PROBE_FILE="$XPDIR/ZZZ_PROBE.txt"

cmd="${1:-}"
case "$cmd" in
prep)
  [ -d "$REPO/Shared" ] || { echo "error: Shared/ missing - run tools/local-datamode.sh enable first" >&2; exit 1; }
  [ -f "$XP" ] || { echo "error: $XP missing" >&2; exit 1; }
  mkdir -p "$BACKUP" "$PROBE/paks"
  cp -p "$XP" "$BACKUP/XPData.txt.real"
  echo "backed up: $XP -> $BACKUP/XPData.txt.real"
  n=0
  for p in "$MODS"/ChaosReinforcements*.pak; do
    [ -e "$p" ] || continue
    mv "$p" "$PROBE/paks/"
    echo "moved aside: $(basename "$p")"
    n=$((n+1))
  done
  echo "prep done ($n pak(s) aside). Game must be CLOSED from here on."
  ;;
a)
  [ -f "$BACKUP/XPData.txt.real" ] || { echo "error: run prep first" >&2; exit 1; }
  if [ -f "$XP" ]; then mv "$XP" "$BACKUP/XPData.txt.away"; echo "real XPData.txt moved away (renaming test)"; fi
  printf 'key "Level1","7777"\r\n' > "$PROBE_FILE"
  echo "PROBE A ready: invented-name ZZZ_PROBE.txt sets Level1=7777; real XPData.txt is away."
  echo "Launch BG3 -> new game -> level-1 character -> XP needed for level 2:"
  echo "  7777 -> invented file names DO load from Data/Public (Armor_changes.txt idea works)"
  echo "  300  -> invented names do NOT load; pak default applied (renaming restores defaults)"
  ;;
b)
  [ -f "$BACKUP/XPData.txt.real" ] || { echo "error: run prep first" >&2; exit 1; }
  rm -f "$PROBE_FILE"
  printf '// PROBE B - intentionally key-less\r\n' > "$XP"
  echo "PROBE B ready: XPData.txt exists at the vanilla path but contains no keys."
  echo "Launch BG3 -> new game -> level-1 character -> XP needed for level 2:"
  echo "  300            -> per-entry merge (pak supplies keys) => deleting unchanged entries is SAFE"
  echo "  0/broken/weird -> per-file shadow (pak file shadowed) => do NOT delete; re-sync instead"
  ;;
c)
  # Confirmation probe: key-less XPData.txt at the vanilla path (as in B) PLUS an
  # invented-name file with a distinctive key. The XPData-* variant files also
  # define Level1=25/26, so this distinguishes "invented names load" (7777 or 25)
  # from "they don't load" (broken / no Level1 key anywhere).
  [ -f "$BACKUP/XPData.txt.real" ] || { echo "error: run prep first" >&2; exit 1; }
  printf '// PROBE C - intentionally key-less\r\n' > "$XP"
  printf 'key "Level1","7777"\r\n' > "$PROBE_FILE"
  echo "PROBE C ready: key-less XPData.txt at vanilla path + ZZZ_PROBE.txt (Level1=7777)."
  echo "Launch BG3 -> new game -> level-1 character -> XP needed for level 2:"
  echo "  7777 -> invented-name loose files DO load (and ZZZ wins among them)"
  echo "  25   -> invented names load, but a variant file won the read order"
  echo "  broken/0 -> invented names do NOT load; probe B's 25 came from elsewhere"
  ;;
restore)
  rm -f "$PROBE_FILE"
  if [ -f "$BACKUP/XPData.txt.real" ]; then
    cp -p "$BACKUP/XPData.txt.real" "$XP"
    echo "XPData.txt restored from backup"
  fi
  for p in "$PROBE/paks"/*.pak; do
    [ -e "$p" ] || continue
    mv "$p" "$MODS/"
    echo "pak restored: $(basename "$p")"
  done
  echo "done. Verify: git status should be clean. Re-enable Chaos Reinforcements in-game (Enable all)."
  ;;
*)
  echo "usage: $0 prep|a|b|c|restore" >&2
  exit 2
  ;;
esac
