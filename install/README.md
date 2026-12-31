# Chaos Reinforcements — installer (v4.9, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v4.8.1 paks with v4.9 paks. The
recurring nemesis party is **enabled on Extended** (behind the shared location
gate and the in-game tier knob, which has an **Off** position); Core stays
nemesis-free.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …), **and the nemesis party**. 52 packed files.
- **Core** (`ChaosReinforcements.pak`): the chaos engine and all mod content
  (Lua, root templates, Tags, loca, the mod's own stats) **without** the
  extended-flagged direct game changes — 44 packed files. All Lua, templates and
  the ownership Tag are byte-identical to Extended; only the curated stats subset
  differs. The nemesis Lua ships in Core too but its variant gate refuses every
  spawn route there.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v4.9:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v4.9 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.9):
`ChaosReinforcements-Core-v4.9.zip` or `ChaosReinforcements-Extended-v4.9.zip`.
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

## What changed since v4.8.1

v4.9 is a **loot-band redesign** (D1–D5), root-caused from a beta report: at host
level 6 a humanoid team dropped 14x wyvern poison + 12x lightning arrows, mostly
off **level-1** mobs. The support-slot pool band followed the *group* tier, not
the member's level, so every member of a tier-2/3 group drew from the top pool
regardless of its own level. All pools are now owner-curated
(`tools/db_loot.csv`, 308 rows reviewed) and generated into `Server/LootPools.lua`:

- **Member-level clamp (D2):** a mob's loot band ceiling is now
  `min(group band, member band)` with member band = lvl 1–3 → 1, 4–8 → 2, 9+ → 3.
  A level-1 mob can no longer roll top-band poison/arrows no matter the group.
- **Cumulative bands, uniform over union (D1):** a band-N draw picks uniformly
  from the union of pools 1..N (deduped — each distinct item equally likely), so
  higher-band mobs also roll lower-band items instead of only the top pool. This
  now also covers the **consumables/potion pools**: mobs keep their baseline
  healing potion and get one chance-gated extra roll from the cumulative
  consumables union — expect more healing potions on mobs, which makes fights
  noticeably harder.
- **Casters get 0–1 scrolls (D3)** of appropriate level (replaces the 0–4
  binomial count), at the tier probability (30/60/80/100%); the scroll cast-cap
  table is generated and cross-checked against the spell registry (41/41 levels
  resolved, fail-closed on missing data).
- **Pool curation (D4):** band 1 melee is now Basic poison (was serpent venom);
  band 2 = serpent fang + drow poison; malice and crawler mucus moved up;
  **lightning arrows are band 3 only** (out of band 1); healing potions are in
  the consumables pools; the Chromatic Orb scroll now uses the correct template
  GUID; Chain Lightning / Disintegrate / Sunbeam scrolls removed (above the
  curated ceiling).
- **Best-of-4 pack filling (D5):** `pickFromPool` now picks the most expensive
  of 4 random fitting candidates, so level-1/2 units become filler instead of
  the default fill for every pack.

Everything else (nemesis, wild ambushes, tuning knobs, location gate) is
unchanged from v4.8.1 — see the
[v4.8.1](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.8.1) and
[v4.8](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.8) release
notes.

## Verification scope and beta notes

- **Offline gates:** 32/32 Lua logic sims pass — incl. the rewritten
  `sim_loot_bands.py` (50,027 checks: member-band clamps, deduped-union draws,
  potion rolls) and `sim_scroll_levels.py` (18,053 checks, 16 registry-verified
  scroll levels + 25 wiki-sourced), `sim_pack_pick.py` (793 checks + pack-name
  gate 31/31) — plus Lua lint (26 files, 0 errors); 147 pytest tests + 1 skipped
  + 26 subtests; boost-overlap gate OK; pack-entry gate PASS; variant gate CHECK
  OK; workspace treasure 0 errors (364 known warnings); strict content audits
  0 findings on **both** extracted paks; staged treasure 0/0 on both.
- **Pak verification:** both paks extracted and audited; Core 44 files /
  Extended 52 files; all Lua byte-identical to the release branch apart from the
  variant stamp. The delta vs the v4.8.1 paks is exactly 9 entries per variant:
  `meta.lsx` (Version64 4.8.1.0 → 4.9.0.0, two lines), `BootstrapServer.lua`
  (requires the new `LootPools.lua`), `Common.lua` (best-of-4), `Equip.lua`
  (band clamp + union draws), new `Server/LootPools.lua` (generated pools), and
  the 4 `.lsf` repack artifacts (lsx round-trips old == new == cross-variant,
  proven). Unchanged files (e.g. `CreatureDB.lua`, `Progressions.lsx`) are
  byte-identical to v4.8.1. Cross-variant delta: only the variant stamp, the 4
  `.lsf` and the 8 extended-flagged stats files. Candidates: Core
  `ChaosReinforcements.pak` 868,388 bytes SHA256 `25e9ac34…`; Extended
  `ChaosReinforcements-Extended.pak` 902,778 bytes SHA256 `1a529f13…` (full
  hashes in SHA256SUMS.txt).
- **Production evidence:** v4.8.1's changes were exercised in the beta round
  that produced the loot report above. **The v4.9 loot changes have NO live pass
  yet** — that is what this beta round is for.
- **Beta requests:** (1) Loot bands — report any **level 1–3** mob carrying
  top-band loot (wyvern/purple worm poison, malice, lightning/smokepowder
  arrows): that would mean the member-level clamp failed. Include log + save +
  the mob's level. (2) Potions — mobs can now roll a second healing potion;
  report fights that feel unfair because of potion spam (or confirm the
  increased difficulty feels right). (3) Nemesis — the **Off** position on
  **Chaos Tune: Nemesis Tier** still applies; keep reporting if the team is a
  problem. (4) Location gate — report any nemesis/wild spawn inside a town, the
  grove, camp or another safe haven with the log line (`gate: location - …`)
  and your level/region. (5) The HP calibration P1 is still open
  (`ucl_hp_scale.txt` at 1.0; humanoids may still be too healthy at levels 3–4)
  — report unfair fights with log + save.
- **Clothing is closed; leftovers are parked (P3).** Include variant, installed
  pak SHA256, full `ChaosReinforcements.log`, live `modsettings.lsx`, and
  save/party/location/race/sex/pack/template details with any appearance report.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
