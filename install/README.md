# Chaos Reinforcements — QA installer (v3.127)

Script Extender Lua mod only. Direct `Data/Public` overrides in `Gustav*`,
`Shared*`, and related layers are **not** included.

## Get the files

1. Download `ChaosReinforcements-QA-v3.127.zip` from the
   [GitHub release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v3.127-qa).
2. Extract the zip. Keep `install.bat` and `ChaosReinforcements.pak` in the same folder.

`install.bat` only copies files from that folder; it does not download them.

## Requirements

- Baldur's Gate 3.
- Official Norbyte **BG3 Script Extender v33**.

## Install

1. After extracting the zip, run `install.bat`, or copy `ChaosReinforcements.pak` to:
   `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\`.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

Do not edit `modsettings.lsx`; BG3 maintains it when you enable mods.

## Uninstall

Disable the mod in **Mods** or delete the pak, then restart BG3.

Use a disposable save: SE mods mark saves as modded and disable achievements.
The mod log is normally at `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`.
