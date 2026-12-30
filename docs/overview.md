# Gustav Mod — Repository Overview

_Created 2026-10-03. Working notes on what this repo is, what it contains, and how it
relates to the live game install._

> **Current model (2026-12-27):** this repo is detached build input at
> `/home/martin/src/games/games-bg3-mod`; the installed pak is the only in-game truth.
> Sections 1–6 retain the old layout and loading findings for context — read their banners
> before using them. Current build/variant workflow: `AGENTS.md` + `dual-release-plan.md` §8.

## 1. What this is

A personal BG3 data/mod build repo. The four layer directories contain **stat table
overrides and additions as generator input**; the Script Extender mod, templates and loca
live in `mods/chaos-reinforcements/`. Content is authored as text/Larian resources and
reaches the game only through the variant generator and a packed, installed `.pak`.

- Repo root: `/home/martin/src/games/games-bg3-mod` (moved out of `Data/Public` 2026-12-27)
- Game install: `…/Baldurs Gate 3/` (Proton/Steam Linux; unchanged by the repo move)
- First commit: `e9688a8` 2023-10-10 (only `.gitignore` + README)
- **Decompile baseline: `ffdc1a0` "Initial #2" 2023-10-10** — every user change
  since the original decompile can be recovered with
  `git diff ffdc1a0 HEAD -- <table>` (≈ +51,870 / −353 lines across the repo).
- 70 commits total, latest `41098ea` "Prep" (2026-10-03).

## 2. Branches

| Branch            | Notes |
|-------------------|-------|
| `main`            | Full build (all 4 dirs). Currently == `prepare`. |
| `prepare`         | (current) `main` + README Proton-path cleanup. |
| `honor-mode`      | Reduced: no `GustavDev/`, drops `SharedDev/Status_BOOST`, `XPData-80`, `TreasureTable`, `setXPMode.sh` (≈ −46k lines). |
| `honor-mode-solo` | == `main`/`prepare` (merged via PR #1, `624ce62`). |

## 3. Directory layout

Four "build" folders, each `Stats/Generated/Data/*.txt` (+ one `TreasureTable.txt`):

| Table | Gustav | GustavDev | Shared | SharedDev |
|---|---|---|---|---|
| Armor | 151 | 355 | 513 | — |
| Weapon | — | — | 301 | — |
| Passive | 167 | 608 | 471 | 465 |
| Character | — | — | 398 | 329 |
| Spell_Shout | — | — | 353 | 334 |
| Spell_Target | — | — | 684 | 1064 |
| Status_BOOST | — | 1236 | — | 845 |
| XPData{,-67,-80,-FAST} | — | — | ✓ | ✓ |
| Data.txt (global balance keys) | — | — | ✓ | — |
| TreasureTable | 517 tbls | 532 tbls | 465 tbls | 64 tbls |
| HealthBoosts.StatusData | — | ✓ (2.3 KB) | — | — |
| setXPMode.sh | — | — | ✓ | ✓ |

`Gustav` = campaign build (older, Oct–Dec 2023). `GustavDev` = the newer
campaign build (added 2024-07-31, `df09703`), superset-style. `Shared` =
global changes. `SharedDev` = newer/expanded global changes (added
2024-08, plus `Status_BOOST`/`TreasureTable` later).

## 4. File formats (Larian editor text export, CRLF line endings)

- **Stat tables** (Armor/Weapon/Passive/Character/Spell_*/Status_BOOST):
  ```
  new entry "WPN_Longsword_10"
  type "Weapon"
  using "WPN_Longsword"          ← inheritance / base reference
  data "Key" "Value"             ← field overrides
  ```
  Empty stub entries like `_TWN_a`, `_CRA_a` (name+type only) are export
  artifacts — harmless.
- **TreasureTable.txt**: `new treasuretable "Name"` / `new subtable "lvl ranges"` /
  `object category "I_…ItemUUID",count,per-rarity flags…`
- **XPData*.txt**: flat `key "LevelN","xp"` + `key "MaxXPLevel","N"`, heavily
  commented with the XP math. `setXPMode.sh` swaps which variant is active
  (FAST / -67 / -80 / default; default `MaxXPLevel` 50 in FAST variant).
- **Data.txt**: global gameplay constants (throw distance, haste multiplier,
  disease radius, …).
- **HealthBoosts.StatusData**: small status-data blob for the health-boost mechanic
  (once targeted by the dead `HealthBoostLocal` SE mod — deleted 2026-11-02, see §6;
  this file is stats-side only, the live HP knob is `HEALTHBOOST_HARDCORE` in
  `Status_BOOST.txt`, currently DISABLED).

## 5. Content catalog (what the user actually added/changed)

Derived from `git diff ffdc1a0 HEAD` (added entries) + inspection.

### Shared/ (global, present since the 2023-10-10 baseline)
- **Armor +161 entries**: stat-specific generic loot gear and visual variants —
  `FOR_Boots/Shoes/Random_Ring_{Cha,Con,Dex,Int,Str,Wis}`, `ARM_Zeth_*_Cloak`,
  `ARM_Vanity_Body_Refugee_Gray_*`, plus `ARM_*_Body_NN` / `ARM_Shield_NN`
  cosmetic variations. (No *new* magic sets here — those live in GustavDev.)
- **Weapon +75**: `WPN_*_NN` visual variants + stat-specific
  (`WPN_Greatclub_{Con,Dex,Int,Str,Wis}`, `WPN_Longsword_Tanking_150`).
- **Passive +46**: tiered enchantment passives — `ARM_{Stealthy,ExceptionalPlate,
  SuperiorPadding,SuperiorPlate,Ambusher,Balance,BodyAid,Elegant}_{1,10,11}`
  (+`_root`), `MAG_Generic_Leeching_{low,middle,high}(_fire)`,
  `MAG_Reflect_Armor_{low,middle,high}`, `MAG_Monky_Passive_*`, `HP_Buff_low`,
  `CompanionsBond_Extra`, `GOB_PainPriest_Scourge_Passive_Fire_*`.
- **Character, Data, XPData, TreasureTable, Spell_Target (+1:
  `Target_Sting_Imp_Summon`), Spell_Shout**: 0 new entries — value-only edits
  to existing entries (balance tuning, XP curve, loot re-roll; treasure tables
  were reworked "lvl+random based" on 2025-04-17, `74e8a8d`).
- A design note `INFO.md.txt` (CON-scaling table per level/armor tier) lived in
  `Shared/Stats/Generated/Data/` and was **deleted** in `cdbf76a` (2026-10-03).

### Gustav/ (campaign build, late 2023)
- Armor: 0 new entries (tuning only).
- Passive: 167 (whole file is post-baseline) — campaign enchantment passives.
- TreasureTable: 517 tables (whole file post-baseline).

### GustavDev/ (campaign build #2, 2024-07-31 `df09703`; all files are new)
- **Armor 355**: vanilla re-decompile + story/custom items —
  `TWN_BondedByLove_{Husbands,Wifes}Ring`, `TWN_TollCollector_ArmorPart_*` (6-pc
  set), `TWN_ShieldOfWatcher`, `TWN_RegretfulHunter_SoulAmulet`,
  `TWN_NecklaceOfCharming`, `TWN_Tollhouse_TradersRing`,
  `TWN_BootsOfApparentDeath`, `TWN_AasimarSurvivor_HazmatSuit`,
  `MAG_TWN_Surgeon_ParalyzingCritical_Amulet`, `MOO_Ketheric_Armor`.
- **Passive 608**: incl. 18× `TWN_*`, `Dos2_Join_{Drum,Flute,Lute,Lyre,
  Violin,Whistle}` (bardic-instrument join passives).
- **Status_BOOST 1236** (new file): incl. 65× `TWN_*` statuses.
- **TreasureTable 532**, **HealthBoosts.StatusData**.

### SharedDev/ (global build #2, 2024-08)
- Character/Spell_Target existed at baseline (value edits only).
- **New since baseline**: Passive 465 (whole file), Spell_Shout 334,
  Status_BOOST 845 (whole file), TreasureTable 64 tables, XPData variants.

> Caveat: files added *after* the baseline count every entry as "added"; only
> the Shared/* + Gustav/Armor tables above distinguish true additions from
> the original decompile.

## 6. How it loaded before relocation (historical; confirmed 2026-10-03)

> **Superseded 2026-12-27:** no loose `Data/Public` exists now. Repo layers are generator
> input; the installed pak is the only in-game truth. The section below records the old
> channel and its probes, not a workflow to follow today.

Before the move, **`Data/Public/` (this repo) was live as-is**. The engine auto-picked up
data under it as a direct game extension — no pak, mod registration, build step or copy.
Overrides used the vanilla file path plus entry name. Everything was hand-edited text;
the native lslib Divine CLI (`tools/divine.sh` + `tools/pack_mod.sh`, proven 2026-10-31)
is now the packing route for the detached repo.

### 6.1 What the old loader keyed on: **file identity** (historical; in-game confirmed 2026-10-31)

> The negative control below was already superseded by the 2026-12-26 probes (GOTCHAS §12):
> invented-name loose stats files did load. Both results are pre-relocation history now;
> current pak-channel rules are in GOTCHAS §11.

- ✅ **Positive control (this is the HP change the owner remembers; DISABLED since 2026-10-31
  for chaos-engine calibration — every `data "Boosts"` line is now commented out at
  `Status_BOOST.txt:11622-11630`, but it DID work in-game while live, which is the point here):**
  the Honour HP boost was
  `GustavDev/Stats/Generated/Data/Status_BOOST.txt:11620-11630` — a `new entry "HEALTHBOOST_HARDCORE"`
  (vanilla entry name, `using "DIFFICULTY"`) appended at the end of a file vanilla already defines,
  with `data "Boosts" "IncreaseMaxHP(1d6+6);IncreaseMaxHP(Level*2d12)"`, i.e. level-scaled extra HP
  per mob. It is reached because `Shared/Stats/Generated/Data/Character.txt` maps `STATUS_HARD` to
  `HEALTHBOOST_HARDCORE`. The earlier drafts of that entry at lines 11518-11618 are commented out —
  only the 11620 block is live.
- ⚠️ **Negative control (owner-reported, consistent since 2025):** inventing **new stat file names**
  under `Data/Public/<Layer>/Stats/Generated/Data/` never took effect, while edits inside an existing
  vanilla file always did. Consistent with the stats loader working from a fixed list of file names
  rather than scanning directories — i.e. **path + file name is the unit of loading**, and only
  entry-name overrides inside a recognised file are applied.
- Corollary: to change anything, append to the vanilla file that already defines it, in the layer of
  the active base module (`GustavDev`, per `modsettings.lsx`). New file names are only safe inside a
  mod `.pak`, where new files (including new root-template files) are legitimately added. Story work
  was unblocked a different way (2026-10-31): the live story mount is `Data/Mods/<Module>/Story/…`
  and invented `MARTIN_*.txt` goal names compile+fire **there** (`docs/spawn-chains.md` STATUS UPDATE).
- Same shape as the two null story experiments: our goal text was a new file name *and* a new mount
  at the same time (`docs/spawn-chains.md` §3.1.2).

**Gustav / GustavX / Shared / SharedDev / GustavDev** as they appear in
`modsettings.lsx` are **Larian-internal content modules** (the ~7 GB game-data
set in this same text format), not user mods — ignore them when identifying
"the mod." The genuine third-party paks (AppData/Mods) are:
`5eSpells`, `UtutsCoreLibrary`, `EncountersOverhaul`,
`EncountersOverhaul5eSpells`, `Teleport_To_You`.
(Extras present but not relied on: ManyMoreMonsters, d20initiative,
enemies_full_rework, extra_encounters_plus, extra_enemies_honour,
configurablepartylimit, noinspirationreroll, flarecommonerclass, Goon's
Library, all-in-one-collector, Automated Summons SE, dynamicsidebar, impui,
musicperformworkaround, ModFixer.)

**Story / goal changes.** Corrected 2026-10-30 (the earlier version of this paragraph was
wrong): the story tree under `Data/Mods/{Gustav,GustavDev,GustavX,Shared,SharedDev}/Story/RawFiles/`
is **unmodified vanilla** — 944 loose goal `.txt` files (Gustav 251, GustavDev 552, Shared 120,
SharedDev 15, GustavX 6) plus a `story_header.div` and an empty `story_definitions.div` per
module, every file carrying the install mtime 2025-09-06. The "level cap, 3 short rests,
companion & pet changes" are implemented in **stats**, not in story goals.

Our own story-goal masters (the E1–E8b probes) lived at `docs/goals/MARTIN_*.txt` until
2026-12-26; the channel is dormant and the files were removed from HEAD (git history keeps
them — see `docs/spawn-chains.md`). Loose goal text IS
loaded at runtime — but ONLY from that `Data/Mods` mount (E8/E8b positive 2026-10-31); the
`Data/Public/<Module>/Story/` mount never fires (E1/E7 nulls — the old repo location
`SharedDev/Story/RawFiles/Goals/` is a dead-channel artifact). See `docs/spawn-chains.md`
STATUS UPDATE + §3.1.2. The vanilla corpus also
carries a helper library worth reading before writing new goals — `Shared/Story/RawFiles/Goals/__PROC.txt`
(457 `PROC_`/`QRY_` rules), `_Greevers_Little_Helpers.txt` (`QRY_OnlyOnce`), `_Attitude.txt`
(`PROC_MakeNPCHostile`) — but cross-module visibility of those names is unverified, so our own
files declare everything they use.

### Other on-disk notes
- `Data/Armor.txt` (old loose experiment) was **removed before this cleanup** — verified
  absent 2026-12-27. The editor-only `Data/Projects/HPChaos_0e6a9a3c-…/` trace remains;
  it is inert at runtime and optional to remove.
- ~~`Mods/HealthBoostLocal/`~~ / ~~`Mods/HPChaos/`~~: dead ScriptExtender Lua mods
  (never registered/never worked — post-mortem in `docs/lua-modding.md` §3). Their loose
  `Data/Mods/` copies were **deleted 2026-11-02** (owner OK; no modsettings.lsx refs).
  Nothing to disregard any more.
- Saves: several `__HonourMode` + `Zirini`/`Zhari`/`Zhavi` quicksaves; last
  gold log 2026-08-22/23; game pak updated 2026-09-29 (Patch 8 HotFix 10).

## 7. Status / open items

- The **repo is the authoritative build input** for our stat changes; the **installed pak
  is the in-game truth**. `HealthBoostLocal` and `HPChaos` are non-functional (and their
  loose `Data/Mods/` copies were deleted 2026-11-02).
- Resolved: the stale loose `Data/Armor.txt` is gone. Still optional: remove the inert
  `Data/Projects/HPChaos_*` editor trace; decide whether the `honor-mode` branch /
  old `modsettings.lsx` copies are still wanted or can be archived.


## 8. Where things live (current, post-relocation 2026-12-27)

Moved verbatim from AGENTS.md on 2026-12-30 (branch docs/agents-trim). Sections 1-7
above predate the relocation; this is the current build-input map.

Where things live (all layer paths below are build input, not live mounts; an edit takes
effect only after collect → build → install → reload, and must use the correct entry and
stats-category names — GOTCHAS §11):
- Items/spells/passives/balance: `<Layer>/Stats/Generated/Data/*.txt`
  (items: `Armor.txt`, `Weapon.txt`; spells: `Spell_*.txt`; plus `Passive.txt`,
  `Status_BOOST.txt`, `Character.txt`; global balance in `Shared/.../Data.txt`,
  XP curves in `XPData*.txt`)
- Loot: `<Layer>/Stats/Generated/TreasureTable.txt`
- Story/goal channel: **DORMANT** — no `MARTIN_*.txt` goal files in the repo since
  2026-12-26 (the E1–E8b probe masters are in git history; story + engine facts in
  `docs/spawn-chains.md`). If ever revived, the live mount is
  `Data/Mods/<Module>/Story/RawFiles/Goals/` (own file names work there — E8)
- Lua / Script Extender (the product route: randomised spawn pools need Lua logic):
  mod workspace `mods/chaos-reinforcements/`, packed with `tools/pack_mod.sh`;
  fundamentals in `docs/lua-modding.md`, upstream API vendored at
  `docs/vendor/bg3se-Lua-API.md` — **grep the vendored API before using any
  `Ext.*`/`Osi.*` name.**
- Difficulty hook (dormant): `Shared/.../Data/Character.txt` `_Base` → `DifficultyStatuses`
  → the `HEALTHBOOST_HARDCORE` override at `GustavDev/Stats/Generated/Data/Status_BOOST.txt`
  is **DISABLED** (Boosts commented out for calibration — grep before trusting line numbers);
  superseded by Lua-side spawn difficulty. Story gate: `DB_HonorMode_Enabled(1)`.

