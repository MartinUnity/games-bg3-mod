# AGENTS.md

## Use git as snapshot

Check git log for reference; basically commit work as snapshots for potential restore at point-in-time.
The per-version chaos-engine changelog lives in commit messages — they are full entries:
`git log --oneline --grep='^v'`, search e.g. `--grep=v4.0`.
Workflow cadence (owner rule 2026-12-27): work happens as **local commits on a
feature branch** (`feat-*`/`fix-*`/`docs-*`); **push + PR + merge to main only
when a task/feature closes out and the owner says so**. Main stays the release line.

## Where new findings go (keep this file lean)

AGENTS.md is injected into every session: keep it **lean and on-point** — only rules,
pointers, landmine one-liners; never version narrative, never feature internals. No hard
size budget: when a topic grows past a few one-liners, **split it into its own `docs/`
file and leave a pointer here** (detail then loads on-demand — list at the bottom).

- New durable API/engine finding → append to `docs/GOTCHAS.md` (a one-liner here only if
  a session could trip over it without looking).
- State of play → `docs/HANDOVER.md` (newest on top; cut superseded entries — git log is
  the archive). "Could look into" → `docs/backlog.md`.
- Raw playtest notes → `docs/disposable-text/` (**local-only, gitignored**: captures never
  reach the repo). Name everything `NNN-<slug>` (observation number FIRST);
  `observations_playing.md` links logs via `logfile:` lines; `link-log.py NNN [log]` does
  the copy + link (`--check` validates). Copy the session's `ChaosReinforcements.log` out
  before quitting — the live log is overwritten every session. Promote confirmed findings
  to GOTCHAS/HANDOVER.
- Version story ("we tried X, then Y") → the commit message you're already writing.

## What this repo is

A detached BG3 mod build repo (moved out of the game's `Data/Public/` on 2026-12-27). The
four layer dirs — `Gustav/`, `GustavDev/`, `Shared/`, `SharedDev/` — are **pure build
input**; only the packed variant in the profile `Mods/` affects the game. Stats flow
flags → manifest → variant generator → pak; Lua/templates/loca come from
`mods/chaos-reinforcements/`. All play is pak-based (saves flagged modded, achievements
off — owner-accepted). Orientation + where-things-live inventory (stats/loot/story/Lua
paths, dormant channels): **`docs/overview.md`** (esp. §8, current post-relocation map) —
read it before editing any layer file; edits take effect only after collect → build →
install → reload.

## Landmines — one-line index

Full details: **`docs/landmines.md`**; deeper history: `docs/GOTCHAS.md`. Read the detail
file before acting on any of these.

- ⚠️ Layer `.txt` = build input only since 2026-12-27 (no loose loading; pak overrides
  can't express entry deletions).
- ⚠️ Story mount (dormant): `Data/Public/.../Story/` never fires; proven channel is
  `Data/Mods/.../Story/RawFiles/Goals/`.
- ⚠️ Pak RootTemplates load as binary **`.lsf` ONLY** (lsx-only = silently ZERO templates).
- ⚠️ Goal files (if revived): grammar error **refuses new-game creation**; one wrong name
  can drop one rule silently — validate with `check_goal.py` / `compile_goals.py`.
- ⚠️ Server Lua: **`os` nil**, `Ext.Print` nil on server, RNG = `math.random` only.
- ⚠️ Osiris DB reads inside `SessionLoaded` are **refused**; engine facts (e.g.
  `DB_HonorMode_Enabled`) exist only after vanilla reacts to `LevelLoaded`.
- ⚠️ SE v33 logging needs `"LogRuntime": true` in `ScriptExtenderSettings.json`; logs in
  the Larian profile (mod log `Script Extender/ChaosReinforcements.log`).
- ⚠️ Mod/user var strings are **FixedString** (~254 chars max, longer refused); ledgers =
  TABLE of entry strings.
- ⚠️⚠️ **Never `== nil` an SE object** — metatable `__eq` faults and kills the caller
  (faked "persistence broken" v3.53→v3.64). Use `type(x)`/truthiness; `Osi.*` = userdata.
- ⚠️ SE databases keyed by **arity**; Osiris CALLs return nil even on success (only
  explicit `false` = refusal).
- ⚠️ `pcall` can't survive native faults (`Osi.SetLevel` hard-crashed bg3.exe) and hides
  nil out-params (`GetPosition` dead actor → `true, nil`) — check values first.
- ⚠️ Spawns are `_Temporary` (`CreateAtObject` arg 3): deleting is CLEAN;
  `RequestDeleteTemporary` does NOT remove non-temporary actors.
- ⚠️ Names live on root-template `DisplayName` (loca handle); `SetStoryDisplayName` is
  SESSION-LOCAL — durable names ship in the pak `.loca` or re-apply from a ledger.
- ⚠️ Stats: real level = root-template **LevelOverride**; spell out ability tokens
  (`Strength`, NOT `STR`); `Progressions` refs UCL **TableUUIDs**; Vitality = level-1 pool.
- ⚠️ Pak override blocks must be **complete current-vanilla entries** (minimal blocks
  silently drop fields/actions — obs #019).
- ⚠️ Stats categories are **file-name keyed** (`new equipment` only from `Equipment.txt`,
  loot only from `TreasureTable.txt`); SE has no read API — the pak listing is the witness.
- ⚠️ Act 2 Shadow Curse is five reapplying statuses; use `CHAOS_SCL_CURSE_GUARD`, never
  plain `RemoveStatus` (details: `docs/GOTCHAS.md` §26).
- ⚠️ Spawn donors can carry binary `Treasures`/`TradeTreasures` nodes — mobs roll extra
  vanilla loot tables nobody wired (49 donors today; scan: `tools/scan_donor_treasures.py`,
  details: drop-chains.md §14, list: docs/donor-treasures.md).
- ⚠️ Loot pools are CURATED DATA: `tools/db_loot.csv` (keep/band/slot columns) →
  `tools/build_loot_pools.py` → generated `Server/LootPools.lua`. Never hand-edit pool
  tables in Equip.lua; re-run the generator after CSV edits. Band semantics + draw rules:
  docs/loot-redesign.md (D1-D5).
- ⚠️ Visuals: body art BAKED into `CharacterVisualResourceID` (naked spawn = CVRID
  question, not a pack one); `VisualTemplate=""` + no own CVRID = invisible mob;
  parent/donor ids = root-template **MapKeys**. Dress layer: `tools/gen_look_templates.py`.
- ⚠️ Saved spawns return but `groups` doesn't → rebuild the wild cap by ADOPTION on load
  (`ChaosGroups` ledger) or loads stack packs; idle reaper frees slots after 5 min.
- ⚠️ `WaitFor` armed in `SessionLoaded` dies in the level transition → use
  `LevelGameplayStarted` (arity 2) + `WaitForRealtime`, run-once.
- ⚠️ Camp fires NO `LevelLoaded`; loading into a fight re-fires `CombatStarted` (~12s);
  spawn positions unsettled briefly after creation (settle guard).
- ⚠️ Spells pass TWO gates (`spell_registry.py` + `parse_wiki_spells.py --check`) — BG3
  deviates from the 5e PHB.
- ⚠️ Spawn location rules = shared `ChaosLocationGate` (Common.lua) — wild + nemesis use the
  same pipeline; add safe havens to the Common.lua pattern lists, never per-channel. Nemesis
  difficulty = in-game knob `Chaos Tune: Nemesis Tier` (Easy/Normal/Hard; Normal = sweet spot).
- ⚠️ `pack_mod.sh` rebuilds on EVERY invocation and divine paks are NOT byte-stable — run it once per candidate, hash immediately, never re-run for log inspection; verify the INSTALLED file (GOTCHAS §21).
- ⚠️ Proton: `WINEDLLOVERRIDES="DWrite.dll=n,b"` to launch; black screen → **Borderless
  window**; live load order = `PlayerProfiles/Public/modsettings.lsx` (base module GustavX).
- Loaded mod = modded save (achievements off — owner-accepted).
- ⚠️ Vanilla stats ref = repo-local `bg3-vanilla-data/` (gitignored); never classify
  against git baseline `ffdc1a0`; vanilla .paks in `Data/`; `divine.sh` needs absolute paths.
- ⚠️ Sandbox: only this repo + `~/.local/share/Steam` writable; `/tmp` and `~/Documents`
  are sandbox-local tmpfs — writes outside the repo NEVER reach the host. PID-isolated:
  `pgrep` cannot see a running game (ask the owner).

## Chaos engine — current state

SE Lua mod `mods/chaos-reinforcements/` (pak, SE v33): combat reinforcements + wild
ambushes + CHAOST team composer. Version = `meta.lsx` Version64 / latest git tag;
history `git log --grep='^v'`. Internals live in the code (`Server/{Common,Rounds,
CreatureDB,TeamTemplates,LootPools,Equip,Chaos}.lua`, loaded in that order; LootPools.lua
is GENERATED from `tools/db_loot.csv` by `tools/build_loot_pools.py`) — full state +
findings: **`docs/chaos-engine.md`**. Console commands: `docs/console-commands.md` (§1 table is the
authority — grep it, don't enumerate here). Open items: `docs/HANDOVER.md`.

- ⚠️ Round-gated logic runs off `Rounds.lua`'s combat clock; `CombatRoundStarted`
  (arity 2) **does fire** — `TurnStarted` is insurance only.
- ⚠️ Options UI = vanilla stats, not code (passive → status → `UnlockSpell` boosts in
  `CHAOS_Config.txt`); a new option = shout + one `UnlockSpell` — never `Osi.AddSpell`.
  Removing a shout = spell entry + UnlockSpell + loca handles + the Tune.lua `spell` field
  (GOTCHAS §18). v4.8.1: the 5 wave tune shouts are gone; knobs are console-only.
- ⚠️ Live tuning (`Server/Tune.lua`) hooks the ONE read point `diffProfile()`; raised
  `reinforce` is dead unless `chanceCap` moves with it (GOTCHAS §4). Knob positions persist
  by INDEX in the tune file — only append new positions, never reorder (GOTCHAS §18).
- ⚠️ Non-humanoid scaling (OBS042, branch feat-scale-probe, not yet released): `applyLevelScale` (Common.lua) hooked at the 3 spawn sites; knobs `SCALE_*` in Common.lua; status ladders generated by `tools/gen_scale_statuses.py` into CHAOS_Boosts.txt (marked block — keep ASCII+CRLF); sim `tools/sim_scale.py`; humanoids skip via `mobIsHumanoid`; findings in GOTCHAS §20. Probe commands (!chaos_scaleprobe/despawnprobe/identityprobe/tagprobe*) are gated by the code-only `PROBES_ENABLED` global in Common.lua — OFF in released paks, flip + repack to enable.

## Validate after touching things

Everyday gates; **full inventory: `docs/validation-gates.md`**; release-time list:
`docs/release-cycle.md` §2.

- Content audit runs inside `tools/pack_mod.sh` (`--audit-strict` blocks); standalone:
  `python3 tools/audit_content.py <staged-Public> [--strict]`.
- Lua: `python3 tools/lint_lua.py` + sims `tools/sim_*.py` — both need the lupa venv
  `/tmp/opencode/luachk` (**ephemeral** — recreate: `python3 -m venv /tmp/opencode/luachk
  && /tmp/opencode/luachk/bin/pip install lupa`). Suite runner pattern: release-cycle §2.
- `python3 -m pytest tools/ -q` (system python; baseline 123 passed / 1 skipped / 26 subtests).
- Treasure: `python3 tools/validate_treasure.py` (+ `validate_staged_treasure.py
  <staged-Public>` after variant staging).
- ⚠️ Variants: ONE pak loadable at a time (same UUID); re-run
  `python3 tools/variant_review.py collect --strict` after **every** flag edit (pack script
  doesn't enforce it); per-variant Lua gates read `CHAOS_VARIANT` (nemesis dev-only).
  Pak commands: `docs/validation-gates.md`.
- Profile installs need **fresh owner approval with BG3 closed** — see Release cycle.

## Release cycle

- **Full procedure: `docs/release-cycle.md`** (v4.7 pattern, 2026-12-30) — branch layout,
  offline gates, Version64 bump encoding, both-variant builds, extraction/diff
  verification, install/ + zip assembly, commit order, publish commands, profile install.
  Read it before cutting any release; don't re-derive the steps from git history.
- Invariants that override the doc: push + PR + merge only on owner say-so; installs
  into the profile need fresh owner approval **with BG3 closed** (sandbox PID isolation
  means pgrep can't see the game — ask the owner); install the **released candidate
  bytes**, not a fresh rebuild; `install/README.md` doubles as the GitHub release body.

## docs/ — reference material

On-demand detail; AGENTS.md only points. Update these when you change how items/loot are
wired — they are the project's memory.

- `landmines.md` — full landmine list with details (index above is the summary).
- `validation-gates.md` — full validation inventory (audits, sims, visual/dress/item
  tooling, pak + variant commands/rules).
- `chaos-engine.md` — engine state + internals findings.
- `release-cycle.md` — full ship-a-version procedure.
- `GOTCHAS.md` — durable API/engine findings & landmine history (append here).
- `overview.md` — orientation + current where-things-live map (§8).
- `HANDOVER.md` — state-of-play, newest on top. `backlog.md` — parking lot.
- `console-commands.md` — every `!chaos*` command (§1 table is the authority).
- `lua-modding.md` — SE fundamentals; `vendor/bg3se-Lua-API.md` — vendored API (**grep
  before using any `Ext.*`/`Osi.*` name**); `spells-categories.md`; `wiki-dumps/`.
- `drop-chains.md` — drop-side loot (most current treasure doc; §14 = donor-template
  Treasures channel); `donor-treasures.md` — generated list of spawn donors rolling
  template treasure tables (regenerate: `tools/scan_donor_treasures.py`); `item-chains.md` —
  vendor-side (trust drop-chains §5/§6); `larian_treasuretables_description.md` — format ref.
- `loot-redesign.md` — agreed support-slot/consumable band redesign spec (2026-12-30 beta
  report: lvl1 mobs rolling wyvern poison); implementation pending, read before touching
  `Equip.lua` pools.
- `encounters.md` — every route to add mobs/encounter pressure; read before designing.
- `spawn-chains.md` — Osiris goal channel (dormant); §1/§3 verdicts predate E8/E8b — read
  §3.1.2 first.
- `dual-release-plan.md` §8 — variant allocation; `attribution-workflow.md`;
  `content-audit.md` / `visual-chain-audit.md` — audit rules.

## Subagents

No project rule — delegate or keep it in the main thread by your own judgment.
The native `subagent` tool is wired up here. **Configs depend on the harness** — ask
`list_configs`, never assume a name: Vibe has `delegate` only, OpenChamber adds
`explore` / `general`. `delegate` = small 35B worker on a separate GPU; blind to this
session, so briefs must be self-contained, and **grep-check its findings before
acting** (leads good, conclusions not always: its "undocumented command" sat in a file
`BootstrapServer.lua` never requires — dead code). Up/down at random intervals: on a
503 / "worker offline" error, do the task yourself rather than retrying.

Delegate when working inline would burn a lot of context — multi-file research
(it reads, you get a digest), long/noisy command output, drafting a large
self-contained chunk whose spec can be stated fully, or a fresh-eyes review of a
plan/diff. Skip it when the task is smaller than the brief it needs, needs tight
back-and-forth, or can't be stated self-contained. Briefs: objective, exact paths,
definition of done, report format. Reports: short (~400 words max, file path + a
few lines if the output is a file, never raw transcripts or full file dumps).
