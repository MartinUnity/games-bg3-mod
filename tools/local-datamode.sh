#!/usr/bin/env bash
# local-datamode.sh — toggle the loose Data/Public layers for pak-only testing.
#
# The game only loads loose data from the VERBATIM layer paths (Gustav,
# GustavDev, Shared, SharedDev — file-identity loading, see AGENTS.md). Parking
# them under a suffixed name leaves a pak-only environment: vanilla paks +
# whatever is in the profile Mods/ folder. The repo's other dirs (docs/, tools/,
# mods/, ...) are never loaded by the game either way.
#
#   tools/local-datamode.sh status     # show per-layer state
#   tools/local-datamode.sh disable    # park layers as <name>2  -> pak-only mode
#   tools/local-datamode.sh enable     # restore <name>2 -> <name> -> local data active
#
# ⚠️ Quit BG3 before switching. While disabled, git status shows the layer
# files as deleted — do NOT commit in that state; run `enable` to restore.
# Never overwrites: refuses if both <name> and <name>2 exist.
#
# Env overrides (for testing): DATAMODE_ROOT (default: repo root),
# DATAMODE_SUFFIX (default: 2).
set -euo pipefail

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
