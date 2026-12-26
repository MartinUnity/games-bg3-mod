#!/usr/bin/env bash
# Install Chaos Reinforcements on Linux (Steam Proton):
# copy the variant pak sitting next to this script into the BG3 Mods folder.
#
# Usage: bash install.sh [core|extended]
#   No argument: installs the pak next to this script (exactly one must be
#   present). If BOTH variant paks are present, pass core or extended.
# Installs under the pak's own name and removes the OTHER variant's pak from
# Mods if present (both variants share one mod UUID - never install both).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CORE_PAK="$HERE/ChaosReinforcements.pak"
EXT_PAK="$HERE/ChaosReinforcements-Extended.pak"

variant="${1:-}"
case "$variant" in
  ""|core|extended) ;;
  *) echo "usage: bash install.sh [core|extended]" >&2; exit 2 ;;
esac

if [[ -z "$variant" ]]; then
    have_core=0; have_ext=0
    [[ -f "$CORE_PAK" ]] && have_core=1
    [[ -f "$EXT_PAK" ]] && have_ext=1
    if [[ $have_core -eq 1 && $have_ext -eq 1 ]]; then
        echo "Both variant paks are next to this script - pass 'core' or 'extended':" >&2
        echo "  bash install.sh core      # ChaosReinforcements.pak" >&2
        echo "  bash install.sh extended  # ChaosReinforcements-Extended.pak" >&2
        exit 2
    fi
    if [[ $have_ext -eq 1 ]]; then variant=extended
    elif [[ $have_core -eq 1 ]]; then variant=core
    else
        echo "Could not find ChaosReinforcements.pak or ChaosReinforcements-Extended.pak next to $HERE." >&2
        exit 1
    fi
fi

if [[ "$variant" == extended ]]; then
    PAK="$EXT_PAK"; OTHER="ChaosReinforcements.pak"
else
    PAK="$CORE_PAK"; OTHER="ChaosReinforcements-Extended.pak"
fi
PAK_NAME="$(basename "$PAK")"

if [[ ! -f "$PAK" ]]; then
    echo "Could not find \"$PAK\"." >&2
    exit 1
fi

# Locate the Steam installation holding steamapps/compatdata/1086940 (BG3).
STEAM_ROOT="${STEAM_ROOT:-}"
if [[ -z "$STEAM_ROOT" ]]; then
    for candidate in \
        "${XDG_DATA_HOME:-$HOME/.local/share}/Steam" \
        "$HOME/.steam/steam" \
        "$HOME/.steam/root"
    do
        if [[ -d "$candidate/steamapps/compatdata/1086940" ]]; then
            STEAM_ROOT="$candidate"
            break
        fi
    done
fi

if [[ -z "$STEAM_ROOT" || ! -d "$STEAM_ROOT/steamapps/compatdata/1086940" ]]; then
    echo "Could not find the BG3 Proton prefix (steamapps/compatdata/1086940)." >&2
    echo "Set STEAM_ROOT to your Steam installation folder and re-run, or copy" >&2
    echo "$PAK_NAME into the game's Mods folder manually (see README.md)." >&2
    exit 1
fi

MODS="$STEAM_ROOT/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods"

mkdir -p "$MODS"
# Both variants share one mod UUID - never have both installed at once.
if [[ -f "$MODS/$OTHER" ]]; then
    rm -f "$MODS/$OTHER"
    echo "Removed the other variant from Mods: $OTHER (same mod UUID - one at a time)."
fi
cp -f "$PAK" "$MODS/$PAK_NAME"

echo
echo "$PAK_NAME ($variant) copied to:"
echo "  $MODS"
echo
echo "Start BG3 and enable \"Chaos Reinforcements\" in the Mods menu."
echo "Fully restart BG3 after installing or updating."
echo "Only one variant at a time - re-run the other variant's installer to swap."
