#!/usr/bin/env bash
# Copy our own story-goal files from the repo into the game's Data/Mods/<Module>/Story/.
#
# The repo has been detached build input since 2026-12-27; Data/Public is not a live
# mount. The only proven loose story channel is Data/Mods/.../RawFiles/Goals/
# (docs/spawn-chains.md). The channel is dormant; this tool remains for a deliberate revival.
#
#   tools/deploy_story.sh --dry-run    show what would be copied (default)
#   tools/deploy_story.sh --copy       copy them
#   tools/deploy_story.sh --remove     delete the copies in Data/Mods/
#
# Only files whose name starts with PREFIX are ever touched, so vanilla goals in
# Data/Mods/ are never overwritten or deleted. BG3_DATA overrides the game Data dir.
set -euo pipefail

PREFIX="MARTIN_"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA="${BG3_DATA:-/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data}"
DST="$DATA/Mods"

mode=dry
case "${1:-}" in
  "") ;;
  --dry-run) mode=dry ;;
  --copy)  mode=copy ;;
  --remove) mode=remove ;;
  *) echo "usage: $0 [--dry-run|--copy|--remove]" >&2; exit 2 ;;
esac

shopt -s globstar nullglob
if [ "$mode" = copy ] && [ -d "$DST" ]; then
  if ! touch "$DST/.deploy_story_wtest" 2>/dev/null; then
    echo "error: $DST is not writable. Fix its permissions/mount, then re-run." >&2
    exit 1
  fi
  rm -f "$DST/.deploy_story_wtest"
fi

count=0
for f in "$REPO"/*/Story/RawFiles/Goals/"$PREFIX"*.txt; do
  rel="${f#"$REPO"/}"          # <Module>/Story/RawFiles/Goals/<name>.txt
  target="$DST/$rel"
  count=$((count + 1))
  case "$mode" in
    dry)
      echo "would copy: $rel -> $target"
      [ -f "$target" ] && echo "            (overwrites existing copy)"
      ;;
    copy)
      mkdir -p "$(dirname "$target")"
      cp "$f" "$target"        # bytes verbatim: goal files are CRLF
      echo "deployed: $target"
      ;;
    remove)
      if [ -f "$target" ]; then rm "$target"; echo "removed: $target"; fi
      ;;
  esac
done

echo "$mode: $count file(s) matching $PREFIX*.txt in the repo (target: $DST)"
