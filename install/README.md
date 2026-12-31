# Chaos Reinforcements — installer (v5.1, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v5.0 paks with v5.1 paks. The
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
- **UtutsCoreLibrary** remains required in v5.1:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v5.1 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.1):
`ChaosReinforcements-Core-v5.1.zip` or `ChaosReinforcements-Extended-v5.1.zip`.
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

## What changed since v5.0

v5.1 is the **systemic clothing release** (OBS043), root-caused from beta
screenshots: many humanoid pool spawns wore no clothes at all — their root
templates point at bare/base bodies, and nothing in the spawn path ever dressed
them. The fix promotes **89 pool roots to live-dressed variants**: each one now
spawns as a minted `CHAOSDRESSED_*` root template that chains to a clothed
donor body (owner-confirmed winners from the round-3 screenshot review), so the
clothing is baked into the template instead of depending on spawn-time
equipment rolls. Concretely:

- **`CHAOS_DRESSED` mappings 13 → 102** (the 13 previous + 89 new): Githyanki
  male/female, halfling male/female (all 11 roots each), half-elf male + drow
  subrace, dwarf male, human female, tiefling male/female, and the elf /
  half-orc / gnome / goblin commoners — role-matched winners (melee → defender
  bodies, rangers → ranger bodies, casters → civilian robes, guild → guild
  liveries, etc.).
- **`!chaos_look` filters 23 → 112** — every promoted root is inspectable in
  game with its variant ladder (BARE control = the unmodified vanilla root,
  plus the dressed winner variants).
- **Dressed root templates 40 → 158** in `ChaosDressed` (packed as binary
  `.lsf`, which is the only form the game loads).
- **Portrait follow-up fix:** the 7 promoted `BASE_*` commoner winners
  (elves, githyanki, gnomes, goblins, half-elves, half-orcs, tieflings) rendered
  the default shadowed-face portrait. Root cause: minted children inherit the
  parent-chain `Icon`, and the `BASE_Bipedal_Civil → BASE_Bipedal` chain carries
  `Icon='Portrait_Unknown'`. Fixed with explicit paired `Icon` +
  `GeneratePortrait` attributes on those 7 winner variants (keys taken from
  vanilla roots that carry real portraits). BARE controls intentionally still
  show vanilla's placeholder — they are the unmodified vanilla roots.
- **Version64** 5.0.0.0 → 5.1.0.0 (meta.lsx, both attributes).

Everything else (the v5.0 non-humanoid scaling engine, nemesis, wild ambushes,
loot bands D1–D5, tuning knobs, location gate, probe gate with
`PROBES_ENABLED = false`) is unchanged from v5.0 — see the
[v5.0](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.0) release
notes.

## Verification scope and beta notes

- **Offline gates:** full sim suite green (`GATE_SUITE_DONE fail=0` — 33 sims)
  plus Lua lint (27 files, 0 errors); 169 pytest tests + 1 skipped + 26
  subtests; boost-overlap gate OK; pack-entry gate PASS; variant gate OK;
  workspace treasure 0 errors (364 known warnings = accepted baseline);
  link-log check 0 problems; visual-chain audit structural=0 (3 intended
  needs-probe review rows); strict content audits **0 findings on both**
  extracted paks; staged treasure 0/0 on both.
- **Pak verification:** both paks extracted and audited; Core 45 files /
  Extended 53 files (unchanged from v5.0). The delta vs the v5.0 paks is
  exactly 7 entries per variant: `meta.lsx` (Version64 5.0.0.0 → 5.1.0.0, two
  lines), `LookTemplates.lua` (13→102 mappings, 23→112 filters, 40→158 variant
  labels, 2→9 portrait icons), `ChaosDressed.lsx` + `ChaosDressed.lsf`
  (40→158 root templates, 7 new Icon/GeneratePortrait pairs), and the 3 usual
  `.lsf` repack artifacts (`ChaosItems`/`ChaosTeams`/`Tags` — lsx round-trips
  old == new, proven pure repack). The packed `ChaosDressed.lsf` binary was
  round-tripped and matches its shipped `.lsx` on every key attribute
  (MapKey/Name/Icon/GeneratePortrait/CVRID/ParentTemplateId). Unchanged files
  (`CreatureDB.lua`, `Progressions.lsx`, …) are byte-identical to v5.0.
  Cross-variant delta: only the variant stamp, the 4 `.lsf` (round-trip
  content identical between variants) and the 8 extended-flagged stats files.
  Candidates: Core `ChaosReinforcements.pak` 921,541 bytes SHA256 `c244d566…`;
  Extended `ChaosReinforcements-Extended.pak` 956,186 bytes SHA256 `3a3c19e3…`
  (full hashes in SHA256SUMS.txt).
- **Production evidence — read this honestly:** the clothing promotion and the
  portrait fix were **live-verified in-game by the owner** on a dev-variant pak
  built from the same source (every promoted root wears its confirmed winner
  body; every race's spawn set has portrait-bearing actors; BARE controls show
  vanilla's placeholder, which is intended). **The release candidate bytes
  themselves have not been loaded yet** — installing this pak and loading a save
  is the remaining live pass; report anything that looks off.
- **Beta requests:** (1) Clothing — report any humanoid pool spawn that still
  appears naked or mis-dressed (race + name + the `ChaosReinforcements.log`
  lines around the spawn). (2) Portraits — report any dressed commoner still
  showing the shadowed-face placeholder. (3) Carried over from v5.0 (still
  open): scaling calibration (`scale:` lines per non-humanoid spawn), loot-band
  clamp violations on level 1–3 mobs, potion spam, nemesis difficulty,
  location-gate leaks into safe havens, and the humanoid HP calibration P1 —
  report with log + save.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
