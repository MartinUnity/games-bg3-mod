# Chaos Reinforcements — installer (v4.8, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v4.7 paks with v4.8 paks. The
recurring nemesis party is now **enabled on Extended** (behind the shared location
gate and the new in-game tier knob); Core stays nemesis-free.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …), **and the nemesis party**. 50 packed files.
- **Core** (`ChaosReinforcements.pak`): the chaos engine and all mod content
  (Lua, root templates, Tags, loca, the mod's own stats) **without** the
  extended-flagged direct game changes — 42 packed files. All Lua, templates and
  the ownership Tag are byte-identical to Extended; only the curated stats subset
  differs. The nemesis Lua ships in Core too but its variant gate refuses every
  spawn route there.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v4.8:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v4.8 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.8):
`ChaosReinforcements-Core-v4.8.zip` or `ChaosReinforcements-Extended-v4.8.zip`.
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

## What changed since v4.7

- **Caster scrolls capped by the holder's max spell-slot level** (PR #74, beta
  Sunbeam report): `min(6, ceil(mlvl/2))` in the scroll support slot — a lvl-5
  caster never carries a scroll above spell level 3. Low-mlvl casters in high-tier
  groups still carry lower-band scrolls.
- **The nemesis ambush is a real ambush** (PR #75, owner playtest PASS): waiting
  parties spawn hidden (AMBUSHING + INVISIBLE, off the minimap, cannot join unrelated
  fights) instead of standing visible; a passive **Perception check vs DC 15** at
  ~20 m reveals them on success (first two chars failing is normal), launch at 12 m
  drops the statuses. Live-proven from SE Lua: `RequestPassiveRoll` + `RollResult`.
- **Nemesis difficulty tiers, in-game** (new panel shout **Chaos Tune: Nemesis
  Tier**, or `!chaos_tune nemesis`): **Easy** (team levels −2, 0–1 encounters per
  level with a pity counter — a level without a nemesis forces the next one — and
  no hidden ambush, they only crash into fights), **Normal** (the default; the
  owner-playtested sweet spot), **Hard** (team levels +2, otherwise Normal). The
  tier is read at the next spawn, persists per difficulty, and `!chaos_nemesis
  trigger` dumps it.
- **Shared location gate** (P1 stopgap): the wild groups' location rules are now
  ONE pipeline (`ChaosLocationGate`) used by wild groups **and** both nemesis
  channels — `^WLD_` level allowlist, live region/crime-region safe havens (Druid
  grove, camp, cinematics, vistas, the grove-entrance courtyard, the Myconid
  colony), level-name safe patterns, tutorial. No more nemesis (or wild) spawns in
  towns or safe havens; new havens are added to one pattern list in Common.lua.
- **Nemesis enabled on Extended** (was dev-only since the v4.4 town-spawn hotfix).
  Core stays nemesis-free. The finer safe-zone investigation remains open (P1).

## Verification scope and beta notes

- **Offline gates:** 32/32 Lua logic sims (incl. the new `sim_location_gate.py`,
  25 checks, and nemesis tier/pity/location coverage, 873 checks) plus Lua lint
  (24 files, 0 errors); 123 pytest tests + 1 skipped + 26 subtests; spell registry
  + wiki cross-check OK; variant gate CHECK OK on both builds; boost-overlap gate
  OK (178 CHAOST entries vs 34 UCL tables); pack-entry gate PASS; strict content
  audits 0 findings on **both** extracted paks; staged treasure 0/0 on both;
  workspace treasure 0 errors (364 known warnings).
- **Pak verification:** both paks extracted and audited; Core 42 files /
  Extended 50 files (the 8 extended-flagged stats files); all Lua byte-identical
  to the release branch apart from the variant stamp; the delta vs the v4.7 paks
  is exactly 14 intended files per variant: `meta.lsx` (Version64 4.7.0.0 →
  4.8.0.0), `Equip.lua` (scroll cap), `Nemesis.lua` (ambush state + tiers +
  location gate + extended gate), `Tune.lua` (tier knob), `Common.lua` (shared
  location gate), `Wild.lua` (heartbeat on the shared gate), `CHAOS_Spells.txt` +
  `CHAOS_Config.txt` (new tier shout), the loca `.xml` + `.loca` (new shout
  name/description), and the 4 `.lsf` repack artifacts (lsx round-trips
  old == new, proven). Cross-variant delta: only the variant stamp, the 4 `.lsf`
  and the 8 extended-flagged stats files. Candidates: Core
  `ChaosReinforcements.pak` 862,138 bytes SHA256 `e2193cc6…`; Extended
  `ChaosReinforcements-Extended.pak` 896,654 bytes SHA256 `07eef6ab…`.
- **Production evidence:** the ambush state is owner-playtest-proven (dev pak,
  INSTALL-9: untargetable until a Perception success, DC 15 accepted). The scroll
  cap is installed by the owner (INSTALL-8) with in-game confirmation deferred to
  ongoing play. **The tier knob, the shared location gate and nemesis-on-Extended
  have NO live pass yet** — that is what this beta round is for.
- **Beta requests:** (1) nemesis tier feedback — is Normal still the sweet spot
  for you, and do Easy/Hard land where you expect? (2) location gate — report any
  nemesis/wild spawn inside a town, the grove, camp or another safe haven with the
  log line (`gate: location - …`) and your level/region; (3) scroll cap — report
  any over-level scroll with the `support:` log lines; (4) the HP calibration P1
  is still open (`ucl_hp_scale.txt` at 1.0; humanoids may still be too healthy at
  levels 3–4) — report unfair fights with log + save.
- **Clothing is closed; leftovers are parked (P3).** Include variant, installed
  pak SHA256, full `ChaosReinforcements.log`, live `modsettings.lsx`, and
  save/party/location/race/sex/pack/template details with any appearance report.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
