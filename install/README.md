# Chaos Reinforcements — installer (v4.8.1, Core + Extended)

**This release publishes both variants.** Core and Extended share one mod UUID —
install exactly one at a time, and do not mix v4.8 paks with v4.8.1 paks. The
recurring nemesis party is **enabled on Extended** (behind the shared location
gate and the in-game tier knob, which now has an **Off** position); Core stays
nemesis-free.

- **Extended** (`ChaosReinforcements-Extended.pak`): the chaos engine plus direct
  game changes — combat reinforcements, wild ambushes, class-build rosters,
  custom gear, reworked loot/treasure tables, balance edits (level cap 50,
  tuned XP curves, 3 short rests, increased carry weight, Prayer of Healing as a
  level-1 spell, …), **and the nemesis party**. 51 packed files.
- **Core** (`ChaosReinforcements.pak`): the chaos engine and all mod content
  (Lua, root templates, Tags, loca, the mod's own stats) **without** the
  extended-flagged direct game changes — 43 packed files. All Lua, templates and
  the ownership Tag are byte-identical to Extended; only the curated stats subset
  differs. The nemesis Lua ships in Core too but its variant gate refuses every
  spawn route there.

## Requirements

- Baldur's Gate 3 (Windows, or Linux via Steam Proton).
- Official Norbyte **BG3 Script Extender v33**:
  <https://wiki.bg3.community/Tutorials/Mod-Use/How-to-install-Script-Extender>.
- **UtutsCoreLibrary** remains required in v4.8.1:
  <https://www.nexusmods.com/baldursgate3/mods/11061>. The 34 referenced
  progression tables are carried in our own pak, but the remaining
  UCL-custom passives/spell lists have not all been lifted (phase 2 is open).
  Install UCL and let the mod manager order it before Chaos Reinforcements; the
  dependency is declared in the mod's meta.

## Get the files

Download the zip for your variant from the
[GitHub v4.8.1 release](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.8.1):
`ChaosReinforcements-Core-v4.8.1.zip` or `ChaosReinforcements-Extended-v4.8.1.zip`.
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

## What changed since v4.8

v4.8 introduced the scroll cap, real nemesis ambushes, the tier knob, the shared
location gate and nemesis-on-Extended (see the
[v4.8 release notes](https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.8)).
v4.8.1 is a small follow-up requested after v4.8 shipped:

- **Nemesis can be switched OFF in-game** (new 4th position on the
  **Chaos Tune: Nemesis Tier** shout / `!chaos_tune nemesis 4`): Easy → Normal →
  Hard → **Off** → wraps. Off makes the team fully inert — no ambushes, no crash
  spawns, no console force spawns, no budget or pity accrual while off — so a
  playthrough can continue without them and bug reports can keep coming on the
  newest release. A waiting (unengaged) ambush is cancelled on the next heartbeat
  without spending budget; a party already fighting finishes the fight. Re-enabling
  on the same level restores the old budget; at a new level it rolls fresh.
- **The five wave tuning shouts were removed from the settings panel** (Wave
  Chance / Arrival Round / Escalation Waves / Ladder Odds / Wave Size — they
  cluttered the panel). The knobs themselves are unchanged and stay fully
  drivable from the SE console: `!chaos_tune <chance|round|ladder|odds|size>`
  (list, step, or set exactly; `!chaos_tune reset` reverts). The panel keeps
  **Chaos Tune: Nemesis Tier** and **Chaos Tune: Revert To Defaults**.
- **The Nemesis Tier shout's name shows the current setting**, e.g.
  "Chaos Tune: Nemesis Tier (current: Normal)" — a runtime localization override
  (re-applied on every load and after every change; not persisted).

## Verification scope and beta notes

- **Offline gates:** 32/32 Lua logic sims (nemesis 887 checks incl. the new Off
  section; `sim_tune.py` 0 failures incl. the new 4-position knob + shout-removal
  wiring checks) plus Lua lint (25 files, 0 errors); 123 pytest tests + 1 skipped
  + 26 subtests; spell registry + wiki cross-check OK; variant gate CHECK OK on
  both builds; boost-overlap gate OK; pack-entry gate PASS; strict content audits
  0 findings on **both** extracted paks; staged treasure 0/0 on both; workspace
  treasure 0 errors (364 known warnings).
- **Pak verification:** both paks extracted and audited; Core 43 files /
  Extended 51 files; all Lua byte-identical to the release branch apart from the
  variant stamp; the delta vs the v4.8 paks is exactly 14 intended files per
  variant: `meta.lsx` (Version64 4.8.0.0 → 4.8.1.0), `Tune.lua` (Off position,
  shout removal, title push), `Nemesis.lua` (Off tier), `Channels.lua` +
  `BootstrapClient.lua` + new `Client/TuneTextClient.lua` (title text net
  channel), `CHAOS_Spells.txt` + `CHAOS_Config.txt` (5 shouts removed), the loca
  `.xml` + `.loca` (10 entries removed, nemesis description updated), and the 4
  `.lsf` repack artifacts (lsx round-trips old == new == cross-variant, proven).
  Cross-variant delta: only the variant stamp, the 4 `.lsf` and the 8
  extended-flagged stats files. Candidates: Core `ChaosReinforcements.pak`
  865,232 bytes SHA256 `15a119f1…`; Extended `ChaosReinforcements-Extended.pak`
  899,622 bytes SHA256 `4d32f6c3…` (full hashes in SHA256SUMS.txt).
- **Production evidence:** everything from v4.8 carries over unchanged (ambush
  state owner-playtest-proven; scroll cap installed). **The v4.8.1 changes have
  NO live pass yet** — that is what this beta round is for. In particular the
  shout-title text is a runtime loca override whose client-tooltip visibility is
  unverified: both the server and the client log their write attempts
  (`ChaosReinforcements.log` / `ChaosReinforcements_client.log`, lines
  `tune: nemesis title loca write …` / `tune title loca write (client) …`).
- **Beta requests:** (1) nemesis — use the **Off** position if the team is a
  problem and keep reporting; tell us if Off fully stops encounters (it should:
  no spawns at all) and whether re-enabling behaves sanely. (2) Tier feedback —
  is Normal still the sweet spot, do Easy/Hard land where you expect? (3) Does
  the shout name show "(current: …)" in your spellbook/tooltips? If not, send
  the two log lines above. (4) Location gate — report any nemesis/wild spawn
  inside a town, the grove, camp or another safe haven with the log line
  (`gate: location - …`) and your level/region. (5) The HP calibration P1 is
  still open (`ucl_hp_scale.txt` at 1.0; humanoids may still be too healthy at
  levels 3–4) — report unfair fights with log + save.
- **Clothing is closed; leftovers are parked (P3).** Include variant, installed
  pak SHA256, full `ChaosReinforcements.log`, live `modsettings.lsx`, and
  save/party/location/race/sex/pack/template details with any appearance report.
- Local test items and the local Dev variant are not released. Use a disposable
  save: SE mods mark saves as modded and disable achievements.

The mod log is normally at:

- Windows: `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ChaosReinforcements.log`
- Linux: `~/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log`
