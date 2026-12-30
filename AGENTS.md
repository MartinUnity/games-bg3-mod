# AGENTS.md

## Use git as snapshot

Check git log for reference; basically commit work as snapshots for potential restore at point-in-time.
The per-version chaos-engine changelog lives in commit messages — they are full entries:
`git log --oneline --grep='^v'`, search e.g. `--grep=v4.0`.
Workflow cadence (owner rule 2026-12-27): work happens as **local commits on a
feature branch** (`feat-*`/`fix-*`/`docs-*`); **push + PR + merge to main only
when a task/feature closes out and the owner says so**. Main stays the release line.

## Where new findings go (keep this file lean)

AGENTS.md is injected into every session, so it holds only rules, pointers, and landmines —
never version narrative, never feature internals. Budget: ~10KB.

- New durable API/engine finding → append to `docs/GOTCHAS.md` (promote here only a
  one-liner if a session could trip over it without looking).
- State of play / what's open now → `docs/HANDOVER.md` (newest entry on top; when an
  entry is fully superseded, cut it — git log is the archive).
- "Could look into" → `docs/backlog.md`.
- Raw per-run playtest notes (log excerpts, what happened, repro) → `docs/disposable-text/`
  (`observations_*.md` + a copy of the session's `ChaosReinforcements.log` — the live log is
  overwritten every session, so copy it out before quitting); promote confirmed findings to
  GOTCHAS/HANDOVER. **Everything there is named `NNN-<slug>` (observation number FIRST:
  `010-naked-vampire.log`, `009-equipment-pack-channel-investigation.md`) so the directory sorts
  by observation; `observations_playing.md` points at the logs via `logfile:` lines.
  `docs/disposable-text/link-log.py NNN [log]` does the copy and the `logfile:` line for you
  (`--check` reports broken links / unlinked logs; it never overwrites an earlier capture).**
  The folder is **local-only (gitignored 2026-12-26)**: captures never reach the repo, only
  `link-log.py` stays tracked; older captures remain in git history.
- Version story ("we tried X, then Y") → the commit message you're already writing.

## What this repo is

A detached BG3 mod build repo (moved out of the game's `Data/Public/` on 2026-12-27;
see `docs/relocation-plan.md`). The four layer dirs — `Gustav/`, `GustavDev/`, `Shared/`,
`SharedDev/` — are **pure build input**; only the packed variant installed in the profile
`Mods/` affects the game. Stats changes flow through flags → manifest → variant generator →
pak. Lua/templates/loca come from `mods/chaos-reinforcements/`. All play is pak-based, so
saves are flagged modded and achievements are off (owner-accepted).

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

## Landmines (details + more in `docs/GOTCHAS.md`)

- ⚠️ Repo layer `.txt` files are **build input only** since 2026-12-27: they no longer load
  loosely or shadow paks. Deleting a block removes it from generator input, but pak overrides
  cannot express entry deletions — curate deliberately (GOTCHAS §11). The 2026-12-26 loose-
  loading probes are **pre-relocation history** (GOTCHAS §12), not a current workflow.
- ⚠️ Story mount (only if the dormant channel is revived): `Data/Public/<Module>/Story/`
  never fires; the proven loose story channel is `Data/Mods/.../Story/RawFiles/Goals/`.
- ⚠️ Pak RootTemplates load as binary **`.lsf` ONLY** (lsx-only = silently ZERO
  templates); `pack_mod.sh` auto-converts staged `.lsx`.
- ⚠️ Goal files (only if the dormant story channel is revived): a whole-file grammar error
  **refuses new-game creation**; a wrong name in ONE rule can drop just that rule
  silently. Validate with `tools/check_goal.py` + `tools/compile_goals.py`.
- ⚠️ Server Lua: **`os` is nil**; `Ext.Print` nil on server; RNG = `math.random` only.
- ⚠️ Osiris **DB reads inside the `SessionLoaded` handler are refused** ("restricted context"), and
  engine-adjacent facts like `DB_HonorMode_Enabled` only exist after vanilla reacts to
  `LevelLoaded` — fact probes belong on `LevelGameplayStarted`/roll points (GOTCHAS §3, v3.103).
- ⚠️ SE v33 logging needs `"LogRuntime": true` in `bin/ScriptExtenderSettings.json`
  (`LogEnabled`/`bg3-print.log` obsolete); logs live in the Larian profile
  (`Script Extender Logs/…`, mod log `Script Extender/ChaosReinforcements.log`).
- ⚠️ A mod/user variable stores a **string as a FixedString**: anything past ~254 chars is
  refused ("Tried to create FixedString of length N - this will crash!"). Ledgers are stored as a
  TABLE (array of entry strings; JSON-serialized, reads back as table/proxy — `listFromStored`).
  Never assign long strings; never test an SE value with `== nil` (see GOTCHAS 2).
- ⚠️⚠️ **Never compare an SE object with `nil`** (`x == nil`, `x ~= nil`): SE's metatable `__eq`
  faults with "attempt to call a nil value" and kills the caller. That single comparison faked
  "savegame persistence is broken" v3.53→v3.64 (the ledgers died on the nil test, never on the
  variable). Use `type(x)` / truthiness. `Osi.*` callables are **userdata**, not `function`s.
  Persistence = probed backend (mod var, else user vars `ChaosUL_*` on the host character, v3.65).
- ⚠️ SE databases are keyed by **arity** (`DB_Is_InCombat:Get(nil, nil)`); Osiris
  CALLs return nil even on success (only explicit `false` = refusal).
- ⚠️ `pcall` can't survive native faults: `Osi.SetLevel` hard-crashed bg3.exe — and it
  only set the level NUMBER anyway. Difficulty = pick-time gating.
- ⚠️ Spawns are `_Temporary` actors (`CreateAtObject` arg 3, not offsets): deleting one is
  CLEAN, while `RequestDeleteTemporary` does NOT remove a non-temporary actor.
- ⚠️ `pcall` also hides **nil out-params**: `GetPosition` on a dead/reaped actor returns
  `true, nil` (no error) → check the values / `Osi.IsDead` first (v3.48 crash).
- ⚠️ Names live on the root template's `DisplayName` (loca handle), never in stats;
  `SetStoryDisplayName` writes a SESSION-LOCAL entry → a reload shows "Unknown"/class
  name. Durable names must ship in the pak's `.loca` (v3.56) or be re-applied from a
  ledger (v3.57).
- ⚠️ Stats gotchas: real level = root-template **LevelOverride** (not `data "Level"`);
  ability tokens must be spelled out (`Strength`, NOT `STR` — abbreviations silently
  dropped); `Progressions` refs UCL **TableUUIDs** exactly; LevelOverride+Progressions
  grant real levels on top of the cumulative Vitality curve → set Vitality = level-1 pool.
- ⚠️ Pak overrides (Greataxe probe 2026-12-27, obs #019): **invented filenames work**, but
  redefinition blocks must be **complete current-vanilla entries**. A minimal block reset
  omitted fields and removed weapon actions; complete blocks in invented and original files
  matched exactly (GOTCHAS §11).
- ⚠️ Stats **categories are file-name keyed**: `new equipment` packs load ONLY from
  `Stats/Generated/Equipment.txt`, loot only from `Stats/Generated/TreasureTable.txt`; inside a
  new-named file under `Stats/Generated/Data/` they are dead text (that channel parses `new entry`
  only) and every consumer silently no-ops — obs #009, GOTCHAS §5. `pack_mod.sh` refuses it.
  ⚠️ SE has no read API for them at all on this build (`GetStats("Equipment*")` → empty + "Unknown
  stats entry type"; `Ext.Stats.Get` nil even for vanilla `EQP_Robe`) — the pak listing is the only
  witness (v3.95, GOTCHAS §5). Monster garments are slot-sensitive (`VanityBody` ≠ `Breast`), and
  vanilla dresses mobs by CVRID, not pack.
- ⚠️ Visuals: body art is BAKED into `CharacterVisualResourceID` — BG3 never attaches body gear to
  NPC bodies (hand props only; revised v3.80: legs/boots DO compose, but only from an **equipment
  pack** — and the give call cannot report a missing pack; obs #011: they compose **only if the
  template's effective CVRID is a real family body** — the generic `BASE_Bipedal` one composes
  nothing, so a naked spawn is a CVRID question, not a pack one); a donor CVRID must come from the
  **a COMPLETE NPC body resource** — `VisualTemplate=""` + the CVRID of a vanilla template that is
  actually clothed in the shipped game (v3.98: `13f69fca-…` from `Vampire_Spawn_Human_Male` works;
  `Vampire_Spawn_A`'s own `bafff507-…` gives a floating head in every shape);
  explicit `VisualTemplate=""` +
  no own CVRID = invisible mob, and a monster body whose effective CVRID is the shared
  `c0807a07-…` (`BASE_Humans_Male`'s) composes NOTHING from a pack — the fix is a minted child
  template carrying a *clothed NPC's* CVRID + `VisualTemplate=""` (obs #010/#011, GOTCHAS §5,
  `tools/gen_look_templates.py`); parent/donor ids must be root-template **MapKeys**
  (runtime instance GUIDs → invisible). Bare-body pool entries are dressed by a minted child template
  (`tools/gen_look_templates.py` → `RootTemplates/ChaosDressed.lsf` + `CHAOS_DRESSED`;
  `Chaos.lua dressPool()` swaps the id in `CHAOS_DB` at load — stats/AC untouched), eye-tested with
  `!chaos_look` (bare vs dressed).
- ⚠️ Saved spawns come back but `groups` does not → the wild cap must be rebuilt by ADOPTION on
  load (`ChaosGroups` ledger, v3.59) or every load stacks another 3 packs; the idle reaper (5 min
  without a fight) then frees the slot and deletes their gear.
- ⚠️ A `WaitFor` timer armed in the `SessionLoaded` handler dies in the level transition (game
  clock) → load work hangs off Osiris `LevelGameplayStarted` (arity 2) + `WaitForRealtime`, run-once.
- ⚠️ Behaviour: making camp fires NO `LevelLoaded` — only `TeleportedToCamp`/
  `TeleportedFromCamp`; loading a save into a fight re-fires `CombatStarted` (~12s after
  SessionLoaded); spawn positions are unsettled briefly after creation (settle guard).
- ⚠️ Spell ids/class/level pass TWO gates: `tools/spell_registry.py` +
  `tools/parse_wiki_spells.py --check` — BG3 deviates from the 5e PHB.
- ⚠️ Proton: `WINEDLLOVERRIDES="DWrite.dll=n,b"` required to launch; black-screen hangs
  = alt-tab swapchain thrash → use **Borderless window**; live load order is
  `PlayerProfiles/Public/modsettings.lsx` (base module **GustavX**), not the stale 2024 file.
- A loaded mod flags the save as modded (achievements off — user doesn't care).
- ⚠️ Vanilla stats reference: fresh stats-only unpack at repo-local `bg3-vanilla-data/`
  (gitignored; 2026-12-26, via divine `-x "Public/*/Stats/*"`; hotfix paks carry no
  stats → base paks are current; layout `<Pak>/Public/<Layer>/`, shared by
  `classify_game_changes.py` + `validate_treasure.py --vanilla`). The old 16G full
  unpack at `~/Documents/mods/bg3-new/bg3-vanilla-data` (Oct 3, pre-patch) is KEPT as
  historical reference; git baseline `ffdc1a0` is incomplete — never classify against
  it. Vanilla .paks in `Data/` (NOT `Data/Paks`); `tools/divine.sh` needs absolute paths.
- ⚠️ Agent sandbox: only selected host paths are bind-mounted (this repo rw,
  `~/.local/share/Steam` rw, most of `~` ro) — `~/Documents` and `/tmp` are
  sandbox-local tmpfs. Writes outside the repo NEVER reach the host and can vanish
  between sessions (`~` vs full path makes no difference). Durable artifacts stay
  repo-local (GOTCHAS §9).

## Chaos engine — current state

SE Lua mod `mods/chaos-reinforcements/` (pak, Script Extender v33): combat
reinforcements + wild ambushes + CHAOST team composer; current version **v4.0**
(class-build roster: 178 entries × 11 donors = **1958 templates — `!chaos_root` expects
1958**; rolled spell kits + registry gates). Engine internals live in the code
(`Server/{Common,Rounds,CreatureDB,Equip,Chaos}.lua`, loaded in that order) — not documented here.
⚠️ Anything round-gated (wave arrival round, long-fight escalation) runs off `Rounds.lua`'s
combat clock. The engine's `CombatRoundStarted(CombatGuid, Round)` (arity 2) **does fire**
(owner log 2026-12-06: `!chaos_rounds` → `round 1 (osiris, …)`) — the `TurnStarted`
estimate is insurance only; the raw engine value is printed (`[osiris raw N]`) to settle
0- vs 1-based numbering.
⚠️ The in-game options UI is vanilla stats, not code: a toggled passive (`Passive_CHAOS_Config`)
→ status `CHAOS_CONFIG_MENU` whose `UnlockSpell` boosts *are* the option buttons
(`Stats/Generated/Data/CHAOS_Config.txt`). A new option = a shout + one `UnlockSpell` there —
never `Osi.AddSpell` (that path is what the panel replaces; GOTCHAS §4).
⚠️ Live number tuning (`Server/Tune.lua`) hooks the ONE profile read point `diffProfile()`; knobs are
factors on the current difficulty. Two couplings: a raised `reinforce` is dead unless `chanceCap`
moves with it, and the ladder percentages only bend by re-publishing `P.escW1`/`P.escWN`
(GOTCHAS §4).
Console commands: `docs/console-commands.md` — its §1 at-a-glance table is the authority
(one row per live command; grep that table rather than enumerating them here).
Per-version history: `git log --grep=v3`. Open items: `docs/HANDOVER.md`.

## Validate after touching things

- Content audit: `tools/pack_mod.sh` now audits the staged stats before packing
  (warnings by default; `--audit-strict` / `AUDIT_STRICT=1` blocks the pak).
  Standalone: `python3 tools/audit_content.py <staged-Public> [--strict] [--md REPORT]`;
  fixtures: `python3 tools/test_audit_content.py -v`. Rules + README regeneration:
  `docs/content-audit.md`.
- Treasure tables: `python3 tools/validate_treasure.py` (exit 1 on duplicate entry
  names or dangling `I_`/`T_` refs; `--strict` escalates warnings); after variant
  staging also run `python3 tools/validate_staged_treasure.py <staged-Public>`
  (catches variant-only dangling refs from skipped custom content; manual gate today)
- Story goals: channel **dormant** — no goal files to validate (removed 2026-12-26).
  Tooling remains for a revival: `tools/check_goal.py` / `tools/compile_goals.py`
  (grammar + per-rule compile gates; both report "no goal files" today),
  `tools/deploy_story.sh` (--dry-run/--copy/--remove; globs layer `Story/` dirs, finds
  nothing), `tools/e8b_inject.py` (E8b probe; expects `docs/goals/MARTIN_SpawnProbe.txt`,
  recoverable from git history). Details: `docs/spawn-chains.md`.
- Team templates / spells: `tools/gen_teams.py` hard-validates against
  `tools/spell_registry.py`; run `tools/parse_wiki_spells.py --check` after registry edits;
  boost-overlap gate: `tools/audit_boost_overlap.py` (kit vs UCL progression stacking; refresh
  digest after updating UtutsCoreLibrary); offline Lua syntax check via python+lupa (venv
  `/tmp/opencode/luachk` — recreate with `python3 -m venv` + `pip install lupa` if gone):
  `python3 tools/lint_lua.py` parses every Server lua (parse only — the sims cover logic).
  Lua logic harnesses that run the real Server/*.lua in that venv: `tools/sim_rounds.py`
  (round clock + escalation math), `tools/sim_join_toast.py` (toast wording),
  `tools/sim_native_level_names.py` (display-only post-spawn level suffix; real Common/Flavor,
  retry/leader/save-restore checks; optional pre-fix Common.lua + Flavor.lua paths),
  `tools/sim_panel_toggle.py` (settings-panel state machine: grant / migrate / persist / re-open),
  `tools/sim_tune.py` (live tuning knobs: step / wrap / default-clears / tier isolation / settings
  round-trip, + every knob shout must be in stats, unlocked by the panel and have its loca handles),
  `tools/sim_pack_pick.py` (equipment-pack pick + every pack name must be defined in a stats file),
  `tools/sim_gear_command.py` (read-only `!chaos_gear` slot/template witness + read-API-only gate;
  optional pre-fix Equip.lua path as first arg),
  `tools/sim_reach_gate.py` (v3.113 wild-spawn reachability gate: accept/reject/fail-open +
  pre-fix discrimination; accepts an optional pre-fix Wild.lua path as 2nd arg)
  and `python3 tools/check_pack_entries.py` (every `add equipment entry` in our
  `Stats/Generated/Equipment.txt` must exist in vanilla stats with a RootTemplate on its `using`
  chain — the obs #009 failure class one level down: a pack entry that resolves to nothing).
- Visual/parent-chain audit (read-only, reports only): `python3 tools/visual_chain_audit.py --check`
  (default expanded index `build/visual-index-expansion/current`, 50-review baseline);
  fixtures `python3 tools/test_visual_chain_audit.py -v` and
  `python3 tools/test_expand_visual_index.py -v` (opt-in real smoke:
  `BG3_VISUAL_AUDIT_REAL=1`). Rebuild the index only with owner-approved
  extraction/conversion via `tools/expand_visual_index.py` (exact commands in its
  docstring). Evidence: `tools/visual_evidence.txt` (root vs cvrid scope; unused records
  warn). Rules + baseline: `docs/visual-chain-audit.md`.
- Dress layer (bare-body pool entries, v3.96): `python3 tools/gen_look_templates.py` regenerates
  `RootTemplates/ChaosDressed.lsx` + `Server/LookTemplates.lua` from its curated `DRESSED` table
  (parent = the pool template; curated CVRID + optional spawn-time `Equipment`; known-bad donor
  CVRIDs and empty pack names are refused; the uuid5 namespace is frozen). An entry with no `pool`
  key is **probe-only**: `!chaos_look` can spawn it, but it never joins `CHAOS_DRESSED` or a live
  spawn table. Fixtures: `python3 -W error::ResourceWarning tools/test_gen_look_templates.py -v`.
  Then rebuild and confirm the pak lists `ChaosDressed.lsf`.
- Item tier/rarity wiring (`WPN_*`/`ARM_*` tier families): `python3 tools/check_item_rarity.py`
  — the in-game colour band is `data "Rarity"` in stats (never the root template), but the printed
  NAME/ICON are the root template's loca handles: `python3 tools/gen_item_name_index.py` rebuilds
  `tools/item_name_index.json` (extracts RootTemplates + English loca itself) for the
  `name-vs-stats` check; `--fix NAME,..` rewrites Rarity, `--fix-templates [NAME,..]` repoints
  RootTemplate. Where vanilla has no honest name (`+3`/epic), `tools/gen_item_templates.py`
  mints our own root template + `.loca` name (`tools/item_name_table.json`; its uuid5
  namespaces are FROZEN). Rules + exceptions: GOTCHAS §4. ⚠️ After that tool writes, rebuild
  (`tools/pack_mod.sh mods/chaos-reinforcements`, no `--install`) and confirm the pak lists
  `ChaosItems.lsf` — a staged template `.lsx` that will not convert loads as ZERO templates
  (GOTCHAS §5).
- Pak: `tools/pack_mod.sh` (+ `tools/divine.sh`; unpack verb
  `divine -a extract-package -g bg3`; absolute paths).
  **To build + install an intended variant, use `./tools/pak-switch.sh core|extended|dev`**:
  it rebuilds from the workspace and swaps the profile `Mods/` pak (same UUID, one variant at
  a time). This does not touch the running process; the next load/reload picks it up, and it is
  reversible by re-running after a revert. `pack_mod.sh --install` without `--variant` is the
  legacy workspace-only route — check the intended variant before installing. If a change must
  NOT be installed yet, the owner says so in the HANDOVER entry for that version.**
- Variants (dual release + local dev pak; current allocation rules: `docs/dual-release-plan.md` §8):
  `tools/pack_mod.sh mods/chaos-reinforcements --variant core|extended|dev`;
  `tools/pak-switch.sh core|extended|dev` rebuilds + swaps the installed pak
  (same mod UUID — only ONE variant loadable at a time; reload game between
  switches). Flag curation: `variant-review/v3-flags.txt`
  (`both|core|extended|dev|skip`; actual: core = Core-only, extended = Extended+Dev,
  dev = Dev-only, both = all three; Dev is local-only, never released) → `python3 tools/variant_review.py
  collect --strict` → manifest `mods/chaos-reinforcements/variant-manifest.txt`
  feeds `tools/build_variant_stats.py`. Review diffs: `python3 tools/variant_review.py
  diffs [FILE ...]` regenerates per-file diffs without touching flags/manifest; manual
  attribution batches: `docs/attribution-workflow.md`.
  **Re-run `collect --strict` after every flag edit**:
  the pack script does not enforce it yet. Do not park layer dirs; `local-datamode.sh` and
  `probe-loose-loading.sh` are obsolete. Classification/generation retain only a legacy
  `<layer>2` read fallback for old worktrees. Lua is byte-identical across variants —
  per-variant Lua gates read `CHAOS_VARIANT` from `Shared/ChaosVariant.lua` (workspace
  default `dev`, nil fails open; `pack_mod.sh --variant` stamps the staged copy only) —
  nemesis is dev-only since v4.4 (dual-release-plan §8).
- Gear coverage (what each family/ladder carries, per class ability):
  `python3 tools/item_coverage.py [--classes|--csv F|--md docs/item-coverage.md]` — reads the
  wiki dump `docs/wiki-dumps/class_weapons_and_armors.md` for class proficiencies + ability
  priorities; regenerate the snapshot `docs/item-coverage.md` when item ladders change.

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

- `GOTCHAS.md` — durable API/engine findings & landmines (append new ones here).
- `release-cycle.md` — the full ship-a-version procedure (branches → gates → bump →
  builds → verification → zips → PR/tag/GitHub release → profile install).
- `overview.md` — repo-wide orientation: layers, what has been changed, how
  overrides load. Start here.
- `HANDOVER.md` — dated state-of-play, newest on top (rotate old entries out — git keeps them).
- `backlog.md` — parking lot for "could look into" items. Move items to HANDOVER
  next-moves when they graduate.
- `drop-chains.md` — drop-side loot wiring: editable pool contents vs binary
  encounter→table wiring, `subtable "x,y"` semantics, probability math. Most current
  treasure doc. `item-chains.md` — vendor-side chain + Boosts grammar (its §5/§6 were
  superseded by drop-chains §5/§6 — trust drop-chains there).
- `encounters.md` — cookbook of every route to add mobs/encounter pressure on this
  install (SE Lua spawns = product route, story goals, `.lsf` pre-placement, loot
  re-wiring, custom stats/templates — and what is ruled out). Read before designing
  encounter features.
- `console-commands.md` — every in-game `!chaos*` command: what it does, gates skipped
  vs respected, sample output, raw-Lua escape hatch, wishlist. Update when adding or
  removing a RegisterConsoleCommand.
- `lua-modding.md` — SE fundamentals on this box; `spells-categories.md` — rolled
  spell-kit design; `wiki-dumps/` — class-spell ground truth; `vendor/bg3se-Lua-API.md`
  — vendored upstream API.
- `spawn-chains.md` — more mobs on existing encounters via the Osiris goal channel:
  primitives, spawn-position solving, ranked recipes, experiment E1 (§12 = how tested).
  **Headline verdicts in §1/§3 predate the 2026-10-31 E8/E8b resolution** — read §3.1.2
  and that banner first.
- `larian_treasuretables_description.md` — official Larian treasure-table format
  reference (columns, DropCount, rarity weights).

Update these docs when you change how items/loot are wired; they are the
project's memory.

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
