# Chaos Reinforcements — installer (v5.2, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v5.1 paks with v5.2 paks. The
recurring nemesis party is **enabled on Extended** (behind the shared location
gate and the in-game tier knob, which has an **Off** position); Core stays
nemesis-free.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …), **and the nemesis party**. 53 packed files.
- **Core** (`ChaosReinforcements.pak`): the chaos engine and all mod content
  (Lua, root templates, Tags, loca, the mod's own stats) **without** the
  extended-flagged direct game changes — 45 packed files. All Lua, templates and
  the ownership Tag are byte-identical to Extended; only the curated stats subset
  differs. The nemesis Lua ships in Core too but its variant gate refuses every
  spawn route there.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v5.2:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v5.2 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.2):
`ChaosReinforcements-Core-v5.2.zip` or `ChaosReinforcements-Extended-v5.2.zip`.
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

## What changed since v5.1

v5.2 is the **obs043 cycle-2 clothing release** — the second and final batch of
the systemic clothing fix. v5.1 dressed 89 humanoid pool roots; this release
dresses the last 13 parked roots, completing the humanoid pool:

- **11 female hill-dwarf roots** (`Dwarves_Female_Hill_*`, all sharing the naked
  `7c874905` base body) now spawn role-mapped dressed variants, owner-confirmed
  from the cycle-2 eye test: **melee → DEFENDER** (full Flaming Fist armor:
  helmet, chainmail, red tabard), **ranger → RANGERB** (red leather ranger
  armor), **caster → CASTERB** (long red robe). Each root keeps its own vanilla
  stats (Dwarf_Melee / Dwarf_Ranger / Dwarf_Caster).
- **BASE_Dragonborn** (the "Dragonborn Melee" pool entry) → **CHAINMAIL-M**
  (ornate gold chainmail + tabard body).
- **BASE_Kobolds** (the "Kobold" pool entry) → **MELEE** (the vanilla
  Kobolds_Melee gear look — spiked shoulder guard + wraps; all three kobold
  donors are vanilla's own direct children of BASE_Kobolds).
- **Counts:** live `CHAOS_DRESSED` mappings **102 → 115**, `!chaos_look` filters
  **112 → 125**, dressed root templates **158 → 179**. Portraits render on all
  of them (these root chains carry real icons — `Icon_Dwarf_Female` /
  `Icon_Dragonborn_Male` / `Icon_Kobold` — so no shadowed-face follow-up was
  needed this cycle).
- **Version64** 5.1.0.0 → 5.2.0.0 (meta.lsx, both attributes).
- Still excluded by owner decision: Meazel (level-5 story root) and the
  Sahuagin/Kuotoa fish folk (their Head-only slots are intended anatomy).

Everything else (the v5.1 systemic clothing batch, the v5.0 non-humanoid scaling
engine, nemesis, wild ambushes, loot bands D1–D5, tuning knobs, location gate,
probe gate with `PROBES_ENABLED = false`) is unchanged — see the
[v5.1](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.1) and
[v5.0](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.0) release
notes.

## Verification scope and beta notes

- **Offline gates:** full sim suite green (`GATE_SUITE_DONE fail=0` — 33 sims)
  plus Lua lint (27 files, 0 errors); 170 pytest tests + 1 skipped + 26
  subtests; boost-overlap gate OK; pack-entry gate PASS; variant gate OK;
  workspace treasure 0 errors (364 known warnings = accepted baseline);
  link-log check 0 problems; visual-chain audit structural=0 (3 intended
  needs-probe review rows); strict content audits **0 findings on both**
  extracted paks; staged treasure 0/0 on both.
- **Pak verification:** both paks extracted and audited; Core 45 files /
  Extended 53 files (unchanged from v5.1). The delta vs the v5.1 paks is
  exactly 7 entries per variant: `meta.lsx` (Version64 5.1.0.0 → 5.2.0.0, two
  lines), `LookTemplates.lua` (102→115 mappings, 112→125 filters, 158→179
  variant labels, portrait icons unchanged at 9), `ChaosDressed.lsx` +
  `ChaosDressed.lsf` (158→179 root templates), and the 3 usual `.lsf` repack
  artifacts (`ChaosItems`/`ChaosTeams`/`Tags` — lsx round-trips old == new,
  proven pure repack). The packed `ChaosDressed.lsf` binary was round-tripped
  and matches its shipped `.lsx` on every key attribute (MapKey/Name/Icon/
  GeneratePortrait/CVRID/ParentTemplateId/Stats). Unchanged files
  (`CreatureDB.lua`, `Progressions.lsx`, `Common.lua`, …) are byte-identical to
  v5.1. Cross-variant delta: only the variant stamp, the 4 `.lsf` (round-trip
  content identical between variants) and the 8 extended-flagged stats files.
  Candidates: Core `ChaosReinforcements.pak` 930,821 bytes SHA256 `ec33f3cb…`;
  Extended `ChaosReinforcements-Extended.pak` 965,339 bytes SHA256 `ceba5c08…`
  (full hashes in SHA256SUMS.txt).
- **Production evidence — read this honestly:** the cycle-2 promotion was
  **live-verified in-game by the owner** on a dev-variant pak built from the
  same source (log: `pool dressed - 115 entries` at load; every `!chaos_look`
  filter logs its live winner; real pool spawns wear the role-mapped winners;
  portraits render; stats unchanged). **The release candidate bytes themselves
  have not been loaded yet** — installing this pak and loading a save is the
  remaining live pass; report anything that looks off.
- **Beta requests:** (1) Clothing — report any humanoid pool spawn that still
  appears naked or mis-dressed (race + name + the `ChaosReinforcements.log`
  lines around the spawn); with v5.2 the dressed humanoid pool is complete
  except the owner-excluded Meazel and fish folk. (2) Portraits — report any
  dressed spawn showing the shadowed-face placeholder. (3) Carried over from
  v5.0/v5.1 (still open): scaling calibration (`scale:` lines per non-humanoid
  spawn), loot-band clamp violations on level 1–3 mobs, potion spam, nemesis
  difficulty, location-gate leaks into safe havens, and the humanoid HP
  calibration P1 — report with log + save.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
