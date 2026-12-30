# Landmines — full list with details

Moved verbatim from AGENTS.md on 2026-12-30 (PR #72) under the split-topics rule now in
AGENTS.md ("when a topic grows past a few one-liners, split it into its own docs/ file").
AGENTS.md keeps a one-line index
of every landmine; this file is the on-demand detail. Deeper history: docs/GOTCHAS.md.

---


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

