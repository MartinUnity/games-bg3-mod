# Chaos Reinforcements — installer (v5.3, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v5.2 paks with v5.3 paks. The
recurring nemesis party is **enabled on Extended** (behind the shared location
gate and the in-game tier knob, which has an **Off** position); Core stays
nemesis-free.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …), **and the nemesis party**. 56 packed files.
- **Core** (`ChaosReinforcements.pak`): the chaos engine and all mod content
  (Lua, root templates, Tags, loca, the mod's own stats) **without** the
  extended-flagged direct game changes — 48 packed files. All Lua, templates and
  the ownership Tag are byte-identical to Extended; only the curated stats subset
  differs. The nemesis Lua ships in Core too but its variant gate refuses every
  spawn route there.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v5.3:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v5.3 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.3):
`ChaosReinforcements-Core-v5.3.zip` or `ChaosReinforcements-Extended-v5.3.zip`.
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

## What changed since v5.2

v5.3 is the **XP-tier knob release** (beta-tester request): in-game control of
how much kill XP the mobs the chaos engine spawns grant.

- **New panel shout "Chaos Tune: XP Tier"** (config panel, next to the nemesis
  tier shout) cycling **Full → Quarter → None**, plus console
  `!chaos_tune xp [index]` / `!chaos_tune_next xp`. The knob position persists
  per difficulty like the other tuning knobs, and the shout's **name shows the
  current setting** (e.g. "Chaos Tune: XP Tier (current: Quarter)"), same
  pattern as the nemesis tier title.
- **Full** (default): 100% — unchanged behavior.
- **Quarter**: **25% of each mob's own current kill-XP rate, rounded down.**
  Implemented with per-category reward tables, so a wild Combatant-native mob,
  a Pack-native critter and a team/nemesis mob each pay exactly a quarter of
  what they paid before (very low rates round down to 0, e.g. a level-1 boar
  3 → 0).
- **None**: 0% — battles and loot only, no kill XP at all, for purists.
- **Coverage:** everything the engine spawns — wild ambushes, reinforcement
  waves, team fights and the nemesis party. Quest/exploration XP is never
  affected, and vanilla campaign mobs keep their native rates.
- **Behavior notes:** mobs already alive when the tier changes keep the rate
  they spawned with (the reward is snapshotted at spawn). Console diagnostic
  spawns (`!chaos_packtest` / `!chaos_look` / `!chaos_leak` / `!chaos_persist`)
  keep native rates.
- **Version64** 5.2.0.0 → 5.3.0.0 (meta.lsx, both attributes).
- Probe commands stay in the pak but **gated off** (`PROBES_ENABLED = false` in
  the released bytes) — no live probe surface.

Everything else (the v5.2 clothing batch, the v5.0 non-humanoid scaling engine,
nemesis, wild ambushes, loot bands D1–D5, tuning knobs, location gate) is
unchanged — see the [v5.2](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.2),
[v5.1](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.1) and
[v5.0](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.0) release
notes.

## Verification scope and beta notes

- **Offline gates:** full sim suite green (35 sims, incl. the new
  `tools/sim_xptier.py` with 33 checks covering the tier swap mechanics and the
  per-category Quarter mapping) plus Lua lint (29 files, 0 errors); 170 pytest
  tests + 1 skipped + 26 subtests; boost-overlap gate OK; pack-entry gate PASS;
  variant gate OK; workspace treasure 0 errors (364 known warnings = accepted
  baseline); spell-registry gates pass; link-log check 0 problems; strict
  content audits **0 findings on both** extracted paks; staged treasure 0/0 on
  both.
- **Pak verification:** both paks extracted and audited; Core 48 files /
  Extended 56 files (v5.2 was 45/53; +3 each = `XPTier.lua`, `XPProbe.lua`
  (gated off), `Levelmaps/ExperienceRewards.lsx`). The delta vs the v5.2 paks is
  exactly the intended file set: the XP-tier Lua (`XPTier.lua` new, `Tune.lua`,
  `Chaos.lua`, `Wild.lua`, `Common.lua`, `BootstrapServer.lua`,
  `CreatureDB.lua` (new `stat` field on all 470 entries), `Channels.lua`,
  `Client/TuneTextClient.lua`), the shout wiring (`CHAOS_Spells.txt`,
  `CHAOS_Config.txt`, loca xml + .loca with the two new handles), the new
  `Levelmaps/ExperienceRewards.lsx` (5 reward nodes), `meta.lsx` (Version64
  5.2.0.0 → 5.3.0.0, exactly two lines), and the 4 usual `.lsf` repack
  artifacts (lsx round-trips old == new, proven pure repack). Cross-variant
  delta: only the variant stamp, the 4 `.lsf` and the 8 extended-flagged stats
  files. Candidates: Core `ChaosReinforcements.pak` 954,778 bytes SHA256
  `92bf3120…`; Extended `ChaosReinforcements-Extended.pak` 988,975 bytes SHA256
  `14eff083…` (full hashes in SHA256SUMS.txt).
- **Production evidence — read this honestly:** the XP-tier feature was
  **live-verified in-game by the owner on a feature-candidate pak** built from
  the same source (log obs044 round 4): the shout cycled Full/Quarter/None with
  all 178 team-stat swaps landing (0 failed), and a forced reinforcement wave
  (Displacer Beast L1, Shadow Mastiff L6, Worg L2) spawned at Quarter with all
  swap windows restoring cleanly; the owner confirmed the 25% award in-game.
  **Caveats, stated plainly:** the **None (0%) tier has not been combat-tested**
  (shout-cycled only), the verification was a **single combat against one
  spawned wave**, and the **nemesis and wild-ambush channels were not
  combat-tested** at a non-Full tier. The release bytes additionally differ
  from the verified candidate by `PROBES_ENABLED = false`, the Version64 bump
  and the shout-title feature (sim-verified, not yet loaded in-game). Please
  report anything that looks off.
- **Beta requests:** (1) **XP tier (new)** — try the Quarter and None tiers in
  real fights across wild ambushes, reinforcements, team fights and the nemesis
  party; report any spawned mob that still pays full XP at Quarter/None (with
  the `ChaosReinforcements.log` lines around the spawn), and any case where the
  tier feels wrong for pacing. (2) Carried over from v5.0–v5.2 (still open):
  scaling calibration (`scale:` lines per non-humanoid spawn), loot-band clamp
  violations on level 1–3 mobs, potion spam, nemesis difficulty, location-gate
  leaks into safe havens, and the humanoid HP calibration P1 — report with log
  + save. (3) Clothing/portraits: the dressed humanoid pool is complete except
  the owner-excluded Meazel and fish folk; report any naked/mis-dressed spawn or
  shadowed-face portrait.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
