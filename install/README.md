# Chaos Reinforcements — installer (v4.4, Core & Extended)

Two variants of the same mod — **pick one** (they share one mod UUID, so never
install both at the same time):

- **Core** (`ChaosReinforcements.pak`): the chaos engine only — combat
  reinforcements, wild ambushes, class-build rosters. Vanilla progression,
  spells, loot and balance are untouched. **The recurring nemesis party is
  dev-only in v4.4** (it spawned in towns/safe places; the spawn-location fix
  is prioritized for the next version).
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
[GitHub release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.4):

- `ChaosReinforcements-Core-v4.4.zip`
- `ChaosReinforcements-Extended-v4.4.zip`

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

## Beta notes (v4.4)

- **Level-gate holes closed:** untagged creature-pool entries (no native level
  tag) are now held to a low-level stat ceiling while the party is below
  level 5, the nemesis roster can no longer pick class rungs above the level
  cap, and every spawn path re-reads the spawned mob's real level and removes
  over-level spawns. Level 5+ mobs (the Extra Attack power spike) should no
  longer appear against a sub-5 party. Please report any recurrence with the
  log line and the mob name.
- **Nemesis party is dev-only in v4.4:** it spawned in towns and safe places;
  until the spawn-location fix lands it only exists in the local Dev build.
  This is a hotfix, not the fix — the investigation is prioritized.
- **Smaller waves at low levels:** reinforcement budgets get −25% while the
  host is below level 5 and a further −25% below level 8 (multiplicative), on
  top of the existing party-total-levels scaling.
- **Humanoids get no HEALTHBOOST_HARDCORE in v4.4** (monsters keep it): the
  difficulty HP boost is stripped at spawn for humanoid mobs. Their health is
  now the base pool only — still above player health at low levels; reworking
  the underlying class-grant HP curve and re-introducing random boosts is
  prioritized for the next version. Note: removing an engine-applied difficulty
  status is newly exercised behavior — if a humanoid's health looks wrong
  (too high after the strip, or boosted again after a save/reload), please
  report it with the log.
- **Leggings report still open (from v4.3):** some humanoids/half-elves were
  reported without leggings. The dress-layer files ship, but that is not a
  confirmed fix. Please include the variant, installed pak SHA256, full
  `ChaosReinforcements.log`, live `modsettings.lsx`, and
  save/party/location/race/sex/pack/template details.
- **Despawn All:** the **Chaos: Despawn All** settings-panel button (or
  `!chaos_despawn` in the Script Extender console) removes mod-spawned wild
  packs, reinforcement leftovers, nemesis party members (Dev builds), corpses,
  and dropped gear. One beta-reported mob survived it; that incident is
  written off as a one-off — please report any recurrence with the log.
- Local test items are excluded from both variants; the local Dev variant is
  not released.

Use a disposable save: SE mods mark saves as modded and disable achievements.
The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
