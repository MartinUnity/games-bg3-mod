# Chaos Reinforcements — installer (v4.3, Core & Extended)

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
[GitHub release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.3):

- `ChaosReinforcements-Core-v4.3.zip`
- `ChaosReinforcements-Extended-v4.3.zip`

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

## Beta notes (v4.3)

- **Re-curated Extended content:** old full-file import drift is excluded by the
  variant manifest, and strict offline content audits pass with zero findings for
  both release variants. This is offline validation, not full in-game coverage.
- **Validation still deferred:** full V5 Core/Extended in-game validation waits for
  beta feedback. Core mobs may lack custom gear because those entries are
  Extended-only. Vendor coverage is also incomplete: Arron's mechanism and necklace
  route have positive in-game witnesses, but the approved low-percent
  Danthelon/LOW routes, other vendor wrappers, and live rates remain unverified.
- **HP guardrails; no new clamp:** the existing humanoid honour-HP, encounter-level,
  and party-level wave-budget guardrails remain. Diagnostics now read numeric
  current/max HP, but v4.3 does **not** add an HP clamp. Boosted-mob before/after
  measurements, negative-status/removal/save-reload behavior, and a cap formula are
  still future work. Please report unfair fights or deathballs with the log and save.
- **Mephit summoning:** the old full-file Character override is no longer shipped.
  The owner verified level-4 Mephit summoning without a crash on the local
  investigation build; this does not prove the historical crash's cause. Please
  report any recurrence on the release variant.
- **Leggings report still open:** some humanoids/half-elves were reported without
  leggings. The dress-layer files ship, but that is not a confirmed fix. Please
  include the variant, installed pak SHA256, full `ChaosReinforcements.log`, live
  `modsettings.lsx`, and save/party/location/race/sex/pack/template details.
- **Despawn All:** the **Chaos: Despawn All** settings-panel button (or
  `!chaos_despawn` in the Script Extender console) removes mod-spawned wild packs,
  reinforcement leftovers, the nemesis party, corpses, and dropped gear. Verified
  in-game by the owner in multiple saves.
- Local test items are excluded from both variants.

Use a disposable save: SE mods mark saves as modded and disable achievements.
The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
