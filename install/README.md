# Chaos Reinforcements — installer (v4.6, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v4.5 paks with v4.6 paks. The
recurring nemesis party remains local-Dev-only.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, and balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …). 50 packed files.
- **Core** (`ChaosReinforcements.pak`): the chaos engine and all mod content
  (Lua, root templates, Tags, loca, the mod's own stats) **without** the
  extended-flagged direct game changes — 42 packed files. All Lua, templates and
  the ownership Tag are byte-identical to Extended; only the curated stats subset
  differs.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v4.6:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download `ChaosReinforcements-v4.6.zip` from the
[GitHub v4.6 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.6).
Extract it. Keep the install scripts, README, SHA256SUMS and both paks in the
same folder. The install scripts only copy files from that folder; they do not
download anything. Verify both paks with `sha256sum -c SHA256SUMS.txt`.

## Install — Windows

1. Run `install.bat core` or `install.bat extended` (with both paks present, the
   variant argument is required), or copy the chosen pak manually to:
   `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\`.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

The installer removes the other variant's pak from Mods if present (same mod
UUID — one at a time).

## Install — Linux (Steam Proton)

1. Run `bash install.sh core` or `bash install.sh extended`, or copy the chosen
   pak manually to:
   `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods/`.
   `install.sh` finds the Steam folder automatically; for a non-standard location,
   set `STEAM_ROOT` first.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

Do not edit `modsettings.lsx`; BG3 maintains it when you enable mods.

## Uninstall

Disable the mod in **Mods** or delete the pak, then restart BG3.

## What changed since v4.5

- **Spawn ownership tag channel.** A content-minted `CHAOS_Spawn` tag now rides
  on every class-build and dressed template from creation and is set at runtime
  on pool-mode spawns; both mechanisms were proven persistent across
  save/reload. `!chaos_log` gained a tag column. Spawn identity tooling added: a
  read-only server identity probe, a file-based spawn registry log, and the
  discriminating tag probe v2 (`!chaos_tagprobe2`, including a zero-write
  `readonly` mode that works on reloaded actors).
- **Read-only visual/parent-chain auditor** with an expanded CharacterVisualBank
  index (offline tooling; no game behavior change).
- **Fixes:** invalid stat `Boosts` read in the spawn log; leader names kept ahead
  of the delayed namefix; cambion clothing lookup routed by template entry;
  three neutral humanoid race aliases mapped; native level labels on spawned
  mobs.
- **Invisible-spawn blocklist.** 11 pool entries whose body visual
  (CharacterVisualResourceID) resolves in no shipped Visuals resource were
  removed (CreatureDB 484 → 473) — they instantiated as invisible entities
  (live-proven on the male cambion). Female cambions (Mizora-based, clothed)
  remain; reviving the male cambion and the other blocklisted entries is parked
  as a P3 backlog item.
- **Clothing investigation closed.** Verdicts recorded in the repo docs: body
  art is baked into the template's visual resource, equipment slots and LOOK log
  lines are not proof of dressed/naked, and bare-body pool entries are dressed
  by minted child templates with live-verified donor bodies. Leftover clothing
  items (neutral HalfElf_High eye test, visual-index curation, native-template
  clothing controls) are parked as P3.

The v4.4/v4.5 level gates, low-level budget overlays, humanoid HP immunity
guard and **nemesis dev-only** gate are unchanged.

## Verification scope and beta notes

- **Offline gates:** 30/30 Lua logic sims plus Lua lint (24 files, 0 errors);
  123 pytest tests + 1 skipped + 26 subtests; 2,144 variant decisions CHECK OK;
  UCL lift content-identity OK with 34/34 refs; boost-overlap gate OK (178
  CHAOST entries, 891 boost tokens vs 34 UCL tables); pack-entry gate PASS;
  strict content audits 0 findings on **both** extracted paks; staged treasure
  0/0 on both; workspace treasure 0 errors (364 known warnings); observation
  links 0 problems.
- **Pak verification:** both paks extracted and audited; Core 42 files /
  Extended 50 files (the 8 extended-flagged stats files); all Lua, templates and
  the Tags resource identical between variants (the 4 bytewise-differing .lsf
  are repack artifacts — lsx round-trips identical); all 11 blocklisted entries
  absent from both. The Extended candidate is content-identical to the
  live-verified install-6 pak (SHA256 `654427d0…`).
- **Production evidence:** Extended is the production-tested variant (install-6
  live pass: forced-Fiend spawns rolled only visible, clothed female cambions;
  zero invisible males). Core shares all Lua/templates/Tags with Extended but
  its curated stats subset differs and it has **not** had a fresh v4.6 live
  pass — report Core-specific issues with the pak SHA256 and full log.
- **HP calibration is still open (P1).** `ucl_hp_scale.txt` remains at 1.0;
  humanoids may still be too healthy at levels 3–4. Please report unfair fights
  with the log and save rather than assuming the balance work is finished.
- **Clothing is closed; leftovers are parked (P3).** Include variant, installed
  pak SHA256, full `ChaosReinforcements.log`, live `modsettings.lsx`, and
  save/party/location/race/sex/pack/template details with any appearance report.
- **Nemesis remains dev-only.** The town/safe-place spawn investigation is still
  prioritized. One earlier beta mob also survived Despawn All; please report any
  recurrence with its log and GUID.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
