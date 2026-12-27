#!/usr/bin/env bash
# OBSOLETE since the 2026-12-27 relocation. The repo's layer dirs are detached build
# input, not loose game data; parking them no longer changes what BG3 loads and can
# only disrupt builds/git status. Use tools/pak-switch.sh for variant tests. The legacy
# implementation below is retained for git history and is intentionally unreachable.
set -euo pipefail

echo "error: local-datamode.sh is obsolete; repo layers are build input, not live game data" >&2
exit 2

# Legacy layer-parking implementation — do not re-enable after the relocation.

ROOT="${DATAMODE_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
SUFFIX="${DATAMODE_SUFFIX:-2}"
LAYERS=(Gustav GustavDev Shared SharedDev)

mode="${1:-status}"
case "$mode" in
  status|enable|disable) ;;
  *) echo "usage: $0 [status|enable|disable]" >&2; exit 2 ;;
esac

state() {
  local l
  for l in "${LAYERS[@]}"; do
    if [[ -d "$ROOT/$l" && -d "$ROOT/$l$SUFFIX" ]]; then
      echo "  $l: CONFLICT (both $l and $l$SUFFIX exist)"
    elif [[ -d "$ROOT/$l" ]]; then
      echo "  $l: active (canonical path)"
    elif [[ -d "$ROOT/$l$SUFFIX" ]]; then
      echo "  $l: parked as $l$SUFFIX"
    else
      echo "  $l: MISSING (neither $l nor $l$SUFFIX)"
    fi
  done
}

case "$mode" in
  status)
    echo "local-datamode status (root: $ROOT, suffix: $SUFFIX):"
    state
    ;;
  disable)
    echo "Disabling local Data/Public (pak-only mode). Quit BG3 first if it is running."
    for l in "${LAYERS[@]}"; do
      if [[ -d "$ROOT/$l" && -d "$ROOT/$l$SUFFIX" ]]; then
        echo "error: both $l and $l$SUFFIX exist — resolve manually, refusing to overwrite" >&2
        exit 1
      fi
      if [[ -d "$ROOT/$l" ]]; then
        mv "$ROOT/$l" "$ROOT/$l$SUFFIX" && echo "  parked: $l -> $l$SUFFIX"
      fi
    done
    echo "Local data DISABLED (pak-only). Ensure exactly one variant pak is in the profile Mods/ folder."
    echo "Do NOT commit while disabled — run '$0 enable' to restore the canonical paths."
    ;;
  enable)
    for l in "${LAYERS[@]}"; do
      if [[ -d "$ROOT/$l" && -d "$ROOT/$l$SUFFIX" ]]; then
        echo "error: both $l and $l$SUFFIX exist — resolve manually, refusing to overwrite" >&2
        exit 1
      fi
      if [[ -d "$ROOT/$l$SUFFIX" ]]; then
        mv "$ROOT/$l$SUFFIX" "$ROOT/$l" && echo "  restored: $l$SUFFIX -> $l"
      fi
    done
    echo "Local data ENABLED (canonical layer paths restored)."
    ;;
esac
echo "--- status ---"
state
