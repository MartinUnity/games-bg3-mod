# Chaos Reinforcements — installer (v5.0, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v4.9 paks with v5.0 paks. The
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
- **UtutsCoreLibrary** remains required in v5.0:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v5.0 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.0):
`ChaosReinforcements-Core-v5.0.zip` or `ChaosReinforcements-Extended-v5.0.zip`.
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

## What changed since v4.9

v5.0 is the **non-humanoid scaling release** (OBS042), root-caused from a beta
report: beasts and other non-humanoids spawned at native stats and became
irrelevant as the party leveled (a host-9 party faced the same 11-HP boar a
host-2 party did), while humanoids already scaled via class-build teams. A live
probe session (OBS042) confirmed the levers first — `Ability(Stat,N)` statuses
move live monster ability scores and stack additively across statuses; monster
attack rolls decompose as **d20 + Proficiency (+2) + ability modifier**; 
`Ability(Constitution)` does **not** move baked monster HP; `Osi.AddPassive`
grants ExtraAttack at runtime and the mob really attacks twice. The engine is
built on exactly those confirmed levers:

- **Universal stat-anchored scaling** (`applyLevelScale`, hooked at all three
  spawn sites — reinforcement waves, wild packs, nemesis): every non-humanoid
  spawn gets stat points = `clamp(host-2, 0, 20)`, distributed per point
  60% primary / 30% secondary / 10% tertiary (rolled per mob, so packs vary).
  Priority is auto-derived (highest of str/dex/wis/cha → primary — casters
  emerge naturally via wis/cha; con → secondary) with an optional owner override
  column (`scale_prio` in the curation CSV, e.g. `str>con>dex`). Humanoids skip
  (they already scale via teams). Host 1–2 stays untouched.
- **Binary `Ability()` status ladders** (30 generated statuses, +1/+2/+4/+8/+16
  per stat) compose any point total — stacking across statuses was
  probe-confirmed. Boosted strength moves both attack rolls and damage (probe
  combat log: `18 (1d20) + 2 (Proficiency) + 4 (Strength) = 24` vs AC 16).
- **HP bands** via `IncreaseMaxHP` (% + dice) at host floors 5 / 9 / 15 / 25 /
  40 (host 1–4 intentionally unscaled) — monster HP is baked, so `Ability(Con)`
  cannot scale it.
- **ExtraAttack via `Osi.AddPassive`** — no new templates needed. Groundrules:
  **casters never get it** (only str/dex-primary mobs are eligible), and
  physical mobs roll a per-mob chance: **50% at host 5, +10% per level,
  guaranteed from host 10+**. Native ExtraAttack is never touched.
- **Budget coupling**: non-humanoid picks cost ×1.25 / ×1.5 / ×2.0 / ×2.5 / ×3.0
  by host band at spend time, so waves field fewer-but-stronger mobs as you
  level (pick-fitting stays uncoupled → bounded overshoot of at most one mob
  per wave). Humanoid waves are unaffected.
- **Blocklist applied:** the two raven templates (`Beast_Raven`,
  `BASE_Bipedal_Beast_Raven`) and `FOR_PhaseSpider_Spawn` are out of the
  creature DB (owner curation marks; DB regen verified to differ by exactly
  those 3 entries).
- **Probe gate:** all probe console commands sit behind a single code-only
  global `PROBES_ENABLED` in `Server/Common.lua`. **This release ships with it
  `false`.** For probe sessions, flip that one line to `true` and repack — it is
  deliberately not console- or in-game-overridable. Read-only inspectors
  (`!chaos_kit`, `!chaos_log`, …) are not gated.

Everything else (nemesis, wild ambushes, loot bands D1–D5, tuning knobs,
location gate) is unchanged from v4.9 — see the
[v4.9](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.9) release
notes.

## Verification scope and beta notes

- **Offline gates:** full sim suite green (`GATE_SUITE_DONE fail=0` — 33 sims
  incl. the new `sim_scale.py`, which parses the shipped knobs + statuses and
  fails on drift, and the coupling-updated `sim_wild_budget.py` with a new
  humanoid-unaffected check) plus Lua lint (27 files, 0 errors); 168 pytest
  tests + 1 skipped + 26 subtests; boost-overlap gate OK; pack-entry gate PASS;
  variant gate OK; workspace treasure 0 errors (364 known warnings = accepted
  baseline); strict content audits **0 findings on both** extracted paks;
  staged treasure 0/0 on both.
- **Pak verification:** both paks extracted and audited; Core 45 files /
  Extended 53 files. The delta vs the v4.9 paks is exactly 17 entries per
  variant: `meta.lsx` (Version64 4.9.0.0 → 5.0.0.0, two lines), `Common.lua`
  (scaling engine + probe gate), `Chaos.lua` / `Wild.lua` / `Nemesis.lua`
  (spawn hooks + budget coupling), `BootstrapServer.lua` (probe require), the
  five gated probe files, new `Server/ScaleProbe.lua`, `CreatureDB.lua`
  (exactly 3 blocklisted entries removed), `CHAOS_Boosts.txt` (scaling ladders +
  probe statuses), and the 4 `.lsf` repack artifacts (lsx round-trips
  old == new, proven). Unchanged files (e.g. `Progressions.lsx`) are
  byte-identical to v4.9. Cross-variant delta: only the variant stamp, the 4
  `.lsf` and the 8 extended-flagged stats files. Candidates: Core
  `ChaosReinforcements.pak` 878,143 bytes SHA256 `3d1c2686…`; Extended
  `ChaosReinforcements-Extended.pak` 912,659 bytes SHA256 `6b1cd461…` (full
  hashes in SHA256SUMS.txt).
- **Production evidence — read this honestly:** the individual levers were
  **live-probe-verified** (OBS042 probe session on a neutral boar: ability
  boosts move live stats and stack, `IncreaseMaxHP` works, `AddPassive`
  ExtraAttack double-attacks, attack-roll decomposition captured in combat-log
  screenshots). **The integrated v5.0 scaling engine itself has NO live pass
  yet** — that is what this beta round is for. Expect the tuning knobs
  (`SCALE_*` in `Common.lua`) to need adjustment from real fights.
- **Beta requests:** (1) Scaling — watch the `scale:` line per non-humanoid
  spawn in `ChaosReinforcements.log` (points, stat tiers, HP band, EA outcome).
  Report any **beast** logging `scale skipped (humanoid)` (race-read misfire),
  any **caster** getting ExtraAttack (should log `caster-skip`), or any EA
  grant below host 5. (2) Calibration — report fights that feel too easy or
  too hard at your level with the `scale:` lines + wave logs; that is knob
  evidence, not a bug. (3) Blocklist — confirm no ravens / phase spider spawns
  appear. (4) Carried over from v4.9 (still open): loot-band clamp violations
  on level 1–3 mobs, potion spam, nemesis difficulty, location-gate leaks into
  safe havens, and the humanoid HP calibration P1 — report with log + save.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
