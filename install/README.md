# Chaos Reinforcements — installer (v4.2, Core & Extended)

Two variants of the same mod — **pick one** (they share one mod UUID, so never
install both at the same time):

- **Core** (`ChaosReinforcements.pak`): the chaos engine only — combat
  reinforcements, wild ambushes, the recurring nemesis party, class-build
  rosters. Vanilla progression, spells, loot and balance are untouched.
- **Extended** (`ChaosReinforcements-Extended.pak`): Core + all direct game
  changes — custom gear, reworked loot/treasure tables, and balance edits
  (level cap 50, tuned XP curves, 3 short rests, increased carry weight,
  Prayer of Healing as a level-1 spell, …).

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**. Installation guide covering
  both Windows and Linux:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>
- **UtutsCoreLibrary** (required — the mod's class progressions reference its
  tables; without it spawned mobs lose their class features):
  <https://www.nexusmods.com/baldursgate3/mods/11061>. Install it and let the
  mod manager order it before Chaos Reinforcements (the dependency is declared
  in the mod's meta).

## Get the files

Download the zip for your variant from the
[GitHub release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.2):

- `ChaosReinforcements-Core-v4.2.zip`
- `ChaosReinforcements-Extended-v4.2.zip`

Extract the zip. Keep the install scripts and the pak in the same folder.
The install scripts only copy files from that folder; they do not download
anything. `SHA256SUMS.txt` lets you verify the pak (`sha256sum -c SHA256SUMS.txt`).

## Install — Windows

1. Run `install.bat` — it installs the pak sitting next to it. If both variant
   paks are present, pass the variant: `install.bat core` or
   `install.bat extended`. Or copy the pak manually to:
   `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\`.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

The installer removes the *other* variant's pak from Mods if present (same mod
UUID — one at a time). To swap variants, run the other variant's installer.

## Install — Linux (Steam Proton)

1. Run `bash install.sh` — it installs the pak sitting next to it. If both
   variant paks are present, pass the variant: `bash install.sh core` or
   `bash install.sh extended`. Or copy the pak manually to:
   `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods/`.
   `install.sh` finds the Steam folder automatically; if yours is in a
   non-standard location, set `STEAM_ROOT` to it first.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

Do not edit `modsettings.lsx`; BG3 maintains it when you enable mods.

## Uninstall

Disable the mod in **Mods** or delete the pak, then restart BG3.

## Beta notes (v4.2)

- **New since v4.0.2 — HP guardrails:** humanoid NPCs no longer stack the mod's
  honour HP boost on top of everything else (they stay in the player HP band, plus
  difficulty/leader boosts), no level-5+ encounters appear before the party can
  handle them (level 5 grants the extra-attack feat), and wave sizes scale with
  the party's total level. Newly shipped — your in-game reports are the
  verification; please tell us if a fight still feels unfair.
- **New since v4.0.2 — Despawn All:** a **Chaos: Despawn All** button on the
  settings panel (or `!chaos_despawn` in the Script Extender console) removes
  everything the mod spawned — wild packs, reinforcement leftovers, the nemesis
  party (fully reset), our corpses and dropped gear — so a playtest continues
  without reloading the save. Verified in-game by the owner in multiple saves.
- Extended's stats ship under the mod's own module folder (the own-module-folder
  fix from the previous release). Loot-table overrides from a pak are the
  least-proven part: please report odd or missing loot.
- Core mobs may lack the custom gear (those entries are Extended-only).
- Local test items are excluded from both variants.

Use a disposable save: SE mods mark saves as modded and disable achievements.
The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
