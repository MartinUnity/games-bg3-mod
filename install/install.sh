#!/usr/bin/env bash
# Install Chaos Reinforcements on Linux (Steam Proton):
# copy ChaosReinforcements.pak into the BG3 Mods folder.
set -euo pipefail

PAK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/ChaosReinforcements.pak"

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
    echo "ChaosReinforcements.pak into the game's Mods folder manually (see README.md)." >&2
    exit 1
fi

MODS="$STEAM_ROOT/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods"

mkdir -p "$MODS"
cp -f "$PAK" "$MODS/ChaosReinforcements.pak"

echo
echo "ChaosReinforcements.pak copied to:"
echo "  $MODS"
echo
echo "Start BG3 and enable \"Chaos Reinforcements\" in the Mods menu."
echo "Fully restart BG3 after installing or updating."
