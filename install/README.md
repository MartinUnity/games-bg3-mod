# Chaos Reinforcements — installer (v5.4, Core + Extended)

**This beta release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v5.3 paks with v5.4 paks. The
recurring nemesis party is **enabled on Extended** (behind the shared location/crime
gates and the in-game tier knob, which has an **Off** position); Core stays
nemesis-free.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …), **and the nemesis party**. 56 packed files.
- **Core** (`ChaosReinforcements.pak`): the chaos engine and all mod content
  (Lua, root templates, Tags, loca, the mod's own stats) **without** the
  extended-flagged direct game changes — 48 packed files. Apart from the variant
  stamp and binary repack artifacts, Lua/template/Tag content is identical to
  Extended; only the curated stats subset differs. The nemesis Lua ships in Core
  too, but its variant gate refuses every spawn route there.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v5.4:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v5.4 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.4):
`ChaosReinforcements-Core-v5.4.zip` or `ChaosReinforcements-Extended-v5.4.zip`.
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

## What changed since v5.3

v5.4 is the **Act 2 / crime-region beta-fix release**. It accumulates the owner-
approved playtest scope; it is not a claim that every accumulated item has completed
live validation.

- **Automatic crime-region and spawn-position gates.** Wild and nemesis automatic
  spawns refuse a confirmed host crime region. Reinforcement waves check the host
  and discovered enemy anchors. Requested and bounded final positions are also
  checked against live crime-trigger geometry, with fail-closed handling for
  missing/uncertain automatic-path data and cleanup that does not delete corpses.
  Documented console force/test routes have their own explicit bypass or sanity
  behavior; they are not proof of automatic-path safety.
- **Act 2 is intentionally enabled for this beta.** The level allowlist is now an
  approved `^WLD_` + `^SCL_` policy, replacing the old temporary discovery marker.
  This is **not** the broader “spawn everywhere unless safe” policy: unlisted levels
  remain refused. Act 2 is one root level (`SCL_Main_A`), so sub-areas depend on the
  live region/crime/geometry gates.
- **Act 2 Shadow Curse guard on our spawns.** Engine-created reinforcement, wild and
  nemesis actors in `SCL_` levels receive a hidden guard with immunity to the five
  damaging `SCL_SHADOW_CURSE` statuses (base + `_1`…`_4`). It does not use plain
  `RemoveStatus` or a runtime invented tag, and it does not alter `SCL_AREA`, travel,
  Moonshield or the separate UNDEAD status. It is applied at spawn, not as a
  retroactive sweep of every vanilla/pre-existing actor.
- **Nemesis XP pacing and exploration forms.** XP gates now use the effective
  per-level requirement from `Ext.Stats.GetStatsManager().ExtraData.LevelN` rather
  than the cumulative `NextLevelExperience`/`TotalExperience` value. On Normal/Hard,
  the out-of-combat roll is **80% visible exploration / 20% hidden ambush** after the
  shared gates; both use the same out-of-combat slot on engagement, while crash keeps
  its separate slot. Easy remains crash-only and Off disables the party.
- **Selective visual work and diagnostics.** The release includes the accumulated
  selective donor/CVRID changes, append-only H3/H4/H5 look probes, three exact-root
  HARPER promotions, direct exact-root `!chaos_packtest none <template-id>` inspection,
  and read-only `!chaos_camp` / `!chaos_crimeprobe [x y z]` witnesses. Code-only probes
  remain gated off with `PROBES_ENABLED = false`; the documented diagnostic console
  commands are not all behind that gate.
- **Version64:** 5.3.0.0 → 5.4.0.0 in both ModuleInfo and PublishVersion.
- **Not included:** the beta MaxHP-fluctuation investigation, its `!chaos_hpspawn`
  probe, and any HP calibration/dice changes are deliberately excluded. That work is
  preserved on the separate `feat/hp-fluctuation-investigation` branch; the HP root
  cause is still unproven.

## Verification scope and beta notes

- **Fresh offline gates on the release base:** 40 sim harnesses / 0 failures plus Lua
  lint (29 files, 0 errors); 181 pytest tests passed / 1 skipped / 26 subtests;
  boost-overlap gate OK (178 entries / 891 tokens); pack-entry gate PASS; variant
  check OK (2,144 rows, missing 0, stale 0, two pre-existing category notes);
  workspace treasure 0 errors / 364 accepted baseline warnings; observation-link
  check 0 problems.
- **Pak verification:** the packer ran once per variant with `--audit-strict`; both
  candidates and the preserved v5.3 paks were extracted. Core remains 48 files and
  Extended 56, with no added/removed entries. The v5.3 → v5.4 delta is exactly the
  intended 13 files per variant (five Lua files, `meta.lsx`, `CHAOS_Boosts.txt`, two
  changed root-template LSX files, and four LSF artifacts). Old/new changed text files
  match their respective git/workspace sources; `meta.lsx` changes exactly two
  Version64 lines. Cross-variant delta is only the stamp, four LSF files and eight
  Extended-only stats files. LSF round-trips semantically match their source LSX;
  unchanged `ChaosItems`/Tags round-trip byte-identically. Strict extracted content
  audits report **0 findings on both**, staged treasure **0/0 on both**, and extracted
  Lua parses **29/29 on both**. A consolidated read-only verifier passes **126/126
  candidate assertions**. Independent review also caught an SE-object `== nil` guard
  in the read-only crime-area dump; the final bytes use `type(area) == "nil"` instead.
  The regression fails pre-fix (**32/33**, intended failure) and passes post-fix
  (**33/33**); automatic spawn paths were not changed by that review fix.
- **Candidates:** Core `ChaosReinforcements.pak` **987,291 bytes**, SHA256
  `bbfe17164c4cf6250cd4bdbabe554a3e38710c6b7408e1132f77ec277c9af90f`;
  Extended `ChaosReinforcements-Extended.pak` **1,021,672 bytes**, SHA256
  `c3d3dbefe8f70687ec0022f06c5059a8f50de216fff8310a8a2da798792079ec`.
  The corresponding full hash is in each zip's SHA256SUMS.txt.
- **Production evidence — read this honestly:** **no v5.4 Core/Extended release-
  candidate live pass has run yet.** Feature-candidate packs supplied partial live
  evidence: Last Light Inn and goblin-camp host crime blocks plus an outdoor
  reinforcement allow path; one automatic hidden-ambush placement pass; effective-XP
  readback at `14632/16000` and a four-member ambush; partial wild/nemesis Shadow
  Curse guard readbacks with `curse present none`; and three exact-root direct-root
  clothing/mechanics passes. These are not full-matrix or natural-production proofs.
- **Open beta test items:** (1) full crime/candidate-geometry and enemy-anchor
  coverage, including moving combatants, trigger-less levels, save/reload and the
  camp/load `TeleportedToCamp` latch. Unsupported/uncertain geometry can fail closed
  and make an area silent; a blocked reinforcement attempt may also consume cooldown.
  (2) The complete Shadow Curse matrix: reinforcement route, pre-existing stacks and
  manual reapplication, non-SCL controls, WLD↔SCL transitions, first tick and
  save/reload persistence. (3) Automatic nemesis 80/20 distribution, shared-slot
  spending on actual aggro, `EnterCombatFailed`, real level-7+ pacing and level-50
  behavior. (4) Natural-roll/production-`EquipMob` clothing coverage, inherited
  portrait/body mismatches, and the other **100 halfling-melee roots still on
  REFUGEE**. (5) Earlier scaling/loot/potion/HP-calibration reports are not declared
  fixed by this release. Please report issues with the exact pak SHA256, log and a
  disposable save; for HP fluctuations also include target GUID/root/race, difficulty,
  XP tier and host level.
- Local test items and the local Dev variant are not released. Use a disposable save:
  SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
