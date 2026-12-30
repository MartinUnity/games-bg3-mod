# Chaos Reinforcements — installer (v4.7, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v4.6 paks with v4.7 paks. The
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
- **UtutsCoreLibrary** remains required in v4.7:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v4.7 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.7):
`ChaosReinforcements-Core-v4.7.zip` or `ChaosReinforcements-Extended-v4.7.zip`.
Each zip contains that variant's pak plus the install scripts, this README and a
SHA256SUMS.txt. Extract it, keep everything in the same folder, and verify the pak
with `sha256sum -c SHA256SUMS.txt`. The install scripts only copy files from that
folder; they do not download anything.

## Install — Windows

1. Run `install.bat` (or `install.bat core` / `install.bat extended` if both paks
   are present), or copy the chosen pak manually to:
   `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\`.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

The installer removes the other variant's pak from Mods if present (same mod
UUID — one at a time).

## Install — Linux (Steam Proton)

1. Run `bash install.sh` (or `bash install.sh core` / `bash install.sh extended`
   if both paks are present), or copy the chosen pak manually to:
   `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods/`.
   `install.sh` finds the Steam folder automatically; for a non-standard location,
   set `STEAM_ROOT` first.
2. Start BG3 → **Mods** → enable **Chaos Reinforcements**.
3. Fully restart BG3 after installing or updating.

Do not edit `modsettings.lsx`; BG3 maintains it when you enable mods.

## Uninstall

Disable the mod in **Mods** or delete the pak, then restart BG3.

## What changed since v4.6

- **Low/mid-level budget bands raised ~33% (beta feedback).** v4.4 had added two
  multiplicative −25% budget overlays (host below lvl5 ×0.5625, host 5–7 ×0.75) on
  top of the wave budget; combined with the v4.5 threat re-curation (dangerous
  non-humanoids now cost more budget, so they spawn less) the game became too easy.
  v4.7 removes the below-lvl8 overlay and keeps a single −25% below lvl5:
  **host <5 ×0.75, host 5+ ×1.0** — exactly +33% budget on both previously limited
  bands, for reinforcement waves *and* wild ambushes (same factor). Host lvl 8+
  is unchanged (it was never limited). The lvl5 power-spike guardrail, the
  no-lvl≥5-mobs-below-lvl5 gate, the humanoid HP immunity guard and the
  **nemesis dev-only** gate are unchanged; wave size is still hard-capped by
  `maxSpawns` (8/10/12 by difficulty).

## Verification scope and beta notes

- **Offline gates:** 30/30 Lua logic sims plus Lua lint (24 files, 0 errors);
  123 pytest tests + 1 skipped + 26 subtests; variant gate CHECK OK on both
  builds; boost-overlap gate OK (178 CHAOST entries, 891 boost tokens vs 34 UCL
  tables); pack-entry gate PASS; strict content audits 0 findings on **both**
  extracted paks; staged treasure 0/0 on both; workspace treasure 0 errors
  (364 known warnings); observation links 0 problems. The lifted UCL
  `Progressions.lsx` and `CreatureDB.lua` are byte-identical to the v4.6 paks,
  whose 34/34 UCL refs and 11-entry invisible-spawn blocklist were verified.
- **Pak verification:** both paks extracted and audited; Core 42 files /
  Extended 50 files (the 8 extended-flagged stats files); all Lua, templates and
  the Tags resource identical between variants apart from the variant stamp
  (the 4 bytewise-differing .lsf are repack artifacts — lsx round-trips
  identical). The delta vs the v4.6 paks is exactly: `meta.lsx` (two Version64
  lines, 4.6.0.0 → 4.7.0.0), the three budget Lua files (`Common.lua`,
  `Chaos.lua`, `Wild.lua`), and those 4 repack-artifact .lsf. Candidates:
  Core `ChaosReinforcements.pak` 854,069 bytes SHA256 `05fd0145…`;
  Extended `ChaosReinforcements-Extended.pak` 888,650 bytes SHA256 `26c1227b…`.
- **Production evidence: no v4.7 live pass yet.** The change is Lua-only
  (one budget factor + comments); Extended was the production-tested variant at
  v4.6 (install-6 live pass). Please report wave sizes at host lvl <5 and 5–7
  with the full log and installed pak SHA256 — low/mid levels should now feel
  roughly a third heavier, lvl 8+ is deliberately unchanged. If 8+ still feels
  too easy, say so explicitly: a `budgetMul` bump is the parked follow-up.
  Core shares all Lua/templates/Tags with Extended but its curated stats subset
  differs and it has **not** had a fresh live pass — report Core-specific
  issues with the pak SHA256 and full log.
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
