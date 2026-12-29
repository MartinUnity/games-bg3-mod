# Chaos Reinforcements — installer (v4.5, Extended beta)

**This release publishes Extended only.** Core remains at v4.4 and is not part of
the v4.5 release. The recurring nemesis party remains local-Dev-only.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, and balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …).
- **Core** (`ChaosReinforcements.pak`): not included in this release. Do not
  combine a v4.4 Core pak with this v4.5 Extended pak; the variants share one mod
  UUID and only one may be installed at a time.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v4.5:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are now carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download `ChaosReinforcements-Extended-v4.5.zip` from the
[GitHub v4.5 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.5).
Extract it. Keep the install scripts, README, SHA256SUMS and pak in the same
folder. The install scripts only copy files from that folder; they do not
download anything. Verify the pak with `sha256sum -c SHA256SUMS.txt`.

## Install — Windows

1. Run `install.bat` (or `install.bat extended`), or copy
   `ChaosReinforcements-Extended.pak` manually to:
   `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\`.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

The installer removes the other variant's pak from Mods if present (same mod
UUID — one at a time).

## Install — Linux (Steam Proton)

1. Run `bash install.sh` (or `bash install.sh extended`), or copy the pak manually to:
   `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods/`.
   `install.sh` finds the Steam folder automatically; for a non-standard location,
   set `STEAM_ROOT` first.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

Do not edit `modsettings.lsx`; BG3 maintains it when you enable mods.

## Uninstall

Disable the mod in **Mods** or delete the pak, then restart BG3.

## What changed since v4.4

- **The humanoid hardcore-HP fix now uses immunity, not status removal.** v4.4's
  `RemoveStatus` strip was disproved in live testing: the difficulty route applied
  a fresh `HEALTHBOOST_HARDCORE` instance after removal. v4.5 packs
  `CHAOS_HUMANOID_HP_GUARD`, whose `StatusImmunity(HEALTHBOOST_HARDCORE)` prevents
  that reapplication on **our humanoids only**. It is applied on every production
  spawn path, with bounded readbacks and a load-time sweep; there is no removal
  loop. Vanilla monsters and players do not receive the guard.
- **The progression loader filename is fixed.** The lifted tables now load from
  the engine-fixed `Progressions/Progressions.lsx`; the invented
  `ChaosProgressions.lsx` name was silently not loaded. A live level-4 fighter
  subsequently read 61/61 HP with its expected progression features, and the
  production level-11 wave had its class kits.
- **Non-humanoid budgeting is now curated and shared with wild ambushes.**
  Per-monster threat costs, owner-reviewed first-host overrides/blocklist entries
  (CreatureDB 528 → 484), and wild spending through the wave-budget pipeline are
  included. These are initial beta values, not finished balance; type-mixing and
  further curation continue after this release.
- **More live humanoid subrace strings are mapped** for race/type/donor handling.
  This is not a completed clothing fix: the fresh neutral `HalfElf_High` route and
  the reported missing leggings still need visual verification.

The v4.4 level gates, low-level budget overlays and **nemesis dev-only** gate are
unchanged.

## Verification scope and beta notes

- **Extended production evidence:** a fresh Honour reinforcement wave spawned 11
  humanoids; all 11 logged and independently read guard active/applied `1/1` and
  hardcore `0/0`. After an owner-approved save/reload, the same 11 GUIDs returned
  with identical HP and the same status results. Fighter/sorcerer handles, HP and
  boost entities remained stable through +10 seconds. Our Fiend and a vanilla
  Myconid kept hardcore `1` with guard `0`; the host read `0/0` before and after
  loading.
- **Offline gates:** 24/24 Lua logic sims; 53 pytest tests + 9 subtests; 20 Lua
  files with zero syntax errors; 2,144 fresh variant decisions; UCL lift
  content-identity and 34/34 refs; 71 wiki spell-registry entries; boost-overlap,
  pack-entry and strict workspace content audits pass; source treasure reports
  0 errors and the 364 known warnings; observation links report 0 problems.
- **Core is not included or production-tested in v4.5.** Extended is the variant
  with the production evidence above.
- **This fixes the failed hardcore-strip mechanism, not the underlying HP curve.**
  Low-level class-grant HP calibration is still open and `ucl_hp_scale.txt` remains
  at 1.0. Humanoids may still be too healthy at levels 3–4; please report unfair
  fights with the log and save rather than assuming the balance work is finished.
- **Clothing remains open.** The neutral `HalfElf_High` production route has not
  had its visual eye test. Include variant, installed pak SHA256, full
  `ChaosReinforcements.log`, live `modsettings.lsx`, and
  save/party/location/race/sex/pack/template details with any clothing report.
- **Nemesis remains dev-only.** The town/safe-place spawn investigation is still
  prioritized. One earlier beta mob also survived Despawn All; please report any
  recurrence with its log and GUID.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
