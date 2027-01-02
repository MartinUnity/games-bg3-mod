# GOTCHAS.md — API findings & landmines (read on demand)

Durable engine/API findings from live in-game testing. Facts only — the "we tried X,
then Y" narrative lives in git (`git log --oneline --grep=v3.4`, or per-version
commit messages, which are full changelog entries). Append new findings HERE; only
promote to AGENTS.md if a session could trip over it without looking.

## 1. Loading & mounts

- **Current stats route (post-relocation 2026-12-27):** repo layer files are build input;
  only the installed pak loads. Inside a pak, stats belong under the mod's own module folder.
  **Both vanilla and invented filenames are proven for overrides** (Greataxe probe, §11);
  redefinition blocks must be complete. Equipment/treasure categories remain file-name-keyed.
  The old loose `Data/Public` file-identity model — including its invented-name correction —
  is historical (§12), not a current loading route.
- Story live channel = the **`Data/Mods/<Module>/Story/RawFiles/Goals/`** mount
  (E8b ✅ 2026-10-31: vanilla-named file with appended rules spawned a wolf). The
  `Data/Public/<Module>/Story/` mount **never fires** (E1/E7 nulls). Invented
  `MARTIN_*.txt` names DO compile+fire in the Data/Mods mount (E8). Our probe masters
  lived in `docs/goals/` until 2026-12-26 (channel dormant; files in git history).
  `Data/Mods` is writable (ro bind fixed).
- Goal-file errors are not silent uniformly: a **whole-file grammar error refuses
  new-game creation** ("likely due to mods"); a **wrong name in one rule can drop
  just that rule silently** (our imp rule died, wolf rule fired — instance-vs-root
  templates, `docs/spawn-chains.md` §3.1.2).
- Vanilla goal text lives at `Data/Mods/{Gustav,GustavDev,GustavX,Shared,SharedDev}/Story/RawFiles/Goals/`
  — 944 files, all stock vanilla. Vanilla's helper library `Shared/.../Goals/__PROC.txt`
  declares 457 `PROC_`/`QRY_` rules — worth reading, but **cross-module visibility is
  unverified**, so our files declare everything they use.
- Loose mod folders under `Data/Mods/` without `meta.lsx` are ignored entirely
  (dead HealthBoostLocal/HPChaos used `Mod.json`, weren't in load order, invented APIs).
  Live load order = `PlayerProfiles/Public/modsettings.lsx` (base module **GustavX**,
  mods enabled) — NOT the stale 2024 root-level file.
- **Pak RootTemplates load as binary `.lsf` ONLY** — lsx-only = silently ZERO
  templates. Working paks ship .lsf; vanilla uses `_merged.lsf`. `tools/pack_mod.sh`
  auto-converts staged `RootTemplates/*.lsx` via `divine -a convert-resource -i lsx -o lsf`
  (absolute paths; roundtrip-verified).
- Display names live in **loca** (invisible offline) — the pak carries
  `Localization/English/ChaosReinforcements.loca` (xml source in the mod workspace;
  recipe in `docs/lua-modding.md`). Name regexes can't filter story mobs — filter by
  **template-name patterns** instead (`^QUEST_`, `CINE_`, `^Footstep_`, `Elder_Brain`, bosses…).

## 2. Script Extender / server Lua

- SE v33 loads and runs; `bin/DWrite.dll` = official Oct-12 v33 updater (old kept
  `.bak-2024`); `WINEDLLOVERRIDES="DWrite.dll=n,b"` is still required (launch options
  have it). SE itself stages under AppData `BG3ScriptExtender/`, not `bin/`.
- v33 logging needs **`"LogRuntime": true`** in `bin/ScriptExtenderSettings.json`
  (`LogEnabled`/`bg3-print.log` are obsolete/fake — the historical failure mode was
  years of invisible errors). Per-session logs land in the Larian profile at
  `Script Extender Logs/Extender Runtime*.log` (under AppData `Larian Studios/Baldur's
  Gate 3/`; the old drive_c prefix-home path is stale). The mod file-logs to profile
  `Script Extender/ChaosReinforcements.log` (+ probe/dump files) via `Ext.IO.SaveFile`.
- **`os` IS NIL in server Lua** (v3.26 incident: an `os.date` in log() threw at
  bootstrap for 3 versions — zero spawns, zero game-log lines; only the Extender
  Runtime log showed it). `Ext.Print` is nil on the server (client-only).
- RNG: `math.random` only — `Ext.RandomInteger` doesn't exist, `math.randomseed` throws.
- **SE databases are keyed by ARITY**: `DB_Is_InCombat` has 2 columns → `Get(nil, nil)`
  (e.g. via `table.unpack({}, 1, ncols)`); `Get(nil)` throws
  `No database named 'DB_Is_InCombat(1)' exists`.
- ⚠️ **A `WaitFor` timer armed inside the `SessionLoaded` handler is LOST in the level
  transition.** `Ext.Timer.WaitFor` runs on the *game* clock (paused/throttled while loading). Owner
  session 2026-11-30, three minutes in: no `vars:` report, no `gear: swept`, no adopt line at all —
  while the Osiris-driven wild monitor ticked normally every 81 s, and the same code HAD produced
  those lines under v3.60 (12 s after SessionLoaded = right after the level finished loading). Load
  work must hang off Osiris `LevelGameplayStarted` (arity **2**: `level_name, is_editor_mode`; the
  registration EncountersOverhaul and Goon's Library use) and a `SessionLoaded + n` **realtime**
  timer, with a run-once flag so whichever fires first wins (`RunLoadWork` in `Common.lua`,
  `adoptOnce` in `Wild.lua`, v3.63). Never trust a single timer for "after the level is up".
- **Osiris CALLs return nil even on success** — only an explicit `false` is a refusal
  (our "REFUSED" equip logs were an artifact of `not ret` checks).
- **`pcall` cannot survive native faults**: an `Osi.SetLevel` crash
  (OsirisWrappers::CallWrapper fault → bg3.exe hard crash) took the game down (v3.3 lesson).
- `Osi.SetLevel` only sets the level NUMBER — it does NOT rescale fixed monster stat
  blocks. Difficulty must be controlled at PICK time (gate on template native GetLevel +
  CreatureDB `{ac, str, dex, con, ea}` stats).
- Newer SE `Ext.Template.GetAllRootTemplates()` returns a host
  `Map<FixedString, GameObjectTemplate>`, not a Lua table — `pairs()` iterates it, but
  match on value `.Name` as well as key (map keys are GUIDs).
- ⚠️ **Raw console Lua (no `!`) is NOT the server VM**: mod globals (`CHAOS_TEAMS`…),
  `Ext.Template.GetRootTemplate("Name_MapKey")` (map keys are bare GUIDs) and Osi spawns
  of mod templates all come back nil there; only `Osi.*` proxies through. Server-side
  probes must be registered commands (Server/ files) (obs #007 dig, v3.79
  `!chaos_packtest`). Also: **an installed pak can lag the repo** — the Dec-3 install
  predates v3.55 uuid5 MapKeys, so repo template ids don't exist in the live game until
  repack+install (compare via `divine extract-single-file` on the installed pak).
- ⚠️ **`Probe.lua` is NOT bootstrapped** (reference-only per BootstrapServer.lua) — commands
  registered there are INERT ("Console command does not exist", v3.79 lesson). New console
  commands belong in a REQUIRED file (Chaos.lua etc.).
- Lua gotcha hit: an early-return of `0` is truthy — `ipairs(0)` throws; return `nil`
  for empty picked lists.
- Offline compile-checks: python+lupa, venv `/tmp/opencode/luachk` — runs under LuaJIT,
  so nested `...` in closures is a syntax error (pass varargs explicitly). A ready-made
  harness for the wild monitor lives at `tools/sim_wild_monitor.py` (stubs Ext/Osi,
  loads the real `Wild.lua`); `/tmp` is wiped between sessions — recreate the venv first.
- **`pcall` does NOT protect you from nil out-params.** `Osi.GetPosition` on a dead or
  reaped actor returns **no error and a nil X** (`pcall` → `true, nil, nil, nil`), so a
  bare `if okM then` lets nil reach the arithmetic (v3.48 crash: `Wild.lua:647
  attempt to perform arithmetic on a nil value (local 'mx')`, 2026-11-29 log). Guard the
  VALUES (`tonumber(mx)`) whenever a query reports a position/level for a guid that can
  die or be deleted, or gate on `Osi.IsDead(guid)` first.

- ⚠️ **`cond and f()` keeps only f's FIRST return value.** `local a, b, c = ok and str:match(...)`
  silently left b/c nil (v3.59 group-centre parsing: every adopted pack lost its y/z); assign the
  call to locals first, or use an `if` block.
- ⚠️ **Never let a ledger failure be silent.** A `pcall` around a load-time report swallowed a
  `#nil` and produced *no log line at all*, which looked exactly like "the ledger is empty" for
  three versions (v3.53-v3.59; owner's logs simply had no `vars:` line). The variable layer now
  goes through one `modVars()` helper that logs whenever the state CHANGES (`vars:
  GetModVariables -> ok (table …)` / `-> nil (ModuleUUID = …)` / `-> THREW: …`), and the load-time
  report is nil-safe and prints `vars: OK|UNAVAILABLE | gear N | leader names N | probes N |
  groups N`. Absence of a `vars:` line now means the running pak predates v3.60 - i.e. the game
  was started before the install (paks load at game start, not at save load).
- ⚠️ **A mod/user variable stores a STRING as a FixedString — max ~254 chars.** Writing a longer
  string is refused with `Tried to create FixedString of length 2145 - this will crash!` (owner
  console 2026-11-30, during a spawn: the gear-ledger blob). Store a **TABLE** instead — an array
  of entry strings — which SE JSON-serializes and hands back as a Lua table or proxy
  (`listFromStored` in `Common.lua` decodes both, plus legacy joined strings). Ledger caps stay
  (entry count + estimated bytes). Always log the ledger sizes on load (`vars: …`) so an empty
  ledger is visible instead of inferred.
- (History, corrected: the v3.53–v3.58 claim "a table stores nothing, reads back nil" was the
  `== nil` proxy bug wearing a different hat — the reads crashed or the `type() == "table"`
  guards rejected the proxy. Tables work. The one-primitive rule above is real but applies to
  STRINGS, not containers.)
- ⚠️ **Mod variables are not guaranteed to work here, and the failure is pre-log.** Owner's
  2026-11-30 log: `vars: UNAVAILABLE | gear 0 | …` plus
  `vars = [string "…/Server/Common.lua"]:453: attempt to call a nil value` — line 453 of our file
  is a comparison, not a call, and the `vars: GetModVariables ->` state line never appeared, so the
  throw happens before any of our diagnostics run. Two other SE mods on this install (Goon's
  Library, EncountersOverhaul) call `Ext.Vars.GetModVariables(ModuleUUID)` the same way and work,
  and `RegisterModVariable` is the same pattern — cause unresolved. **Do not build persistence on
  one API**: v3.61 probes with a write/read round trip and falls back to a USER variable on the
  host character (`Ext.Vars.RegisterUserVariable("ChaosLedgerStore", {Server, Client, Persistent})`
  → `Ext.Entity.Get(Osi.GetHostCharacter()).Vars.ChaosLedgerStore` holding a table keyed by ledger
  name), logging `vars: backend = modvar|host-entity|<nothing>`. Registrations must be logged
  per name — one wrapping `pcall` around four `RegisterModVariable` calls hides which failed.
- ⚠️⚠️ **NEVER compare an SE object with `nil` (`==` / `~= nil`).** SE gives its Lua objects
  (the `Vars` proxy, entities, `Osi.DB_*`) a metatable whose `__eq` is a C closure that faults:
  `if vars == nil then` — the most innocent line in the file — raises
  `attempt to call a nil value` and aborts the whole caller. Owner traceback 2026-11-30 named it
  (`Common.lua:474`, frame list `in metamethod '__eq' … in upvalue 'modVars'`). This one comparison
  is what made savegame persistence look broken from v3.53 to v3.64: the ledgers "never persisted"
  because every read/write died on the nil test before touching the variable. Use `type(x) == "nil"`
  / `type(x) == "string"` or plain truthiness for anything that came out of Ext/Osi.
  Diagnostics worth keeping: `Ext.Mod.IsModLoaded(uuid)` returns **true** for us even while
  `GetModVariables` prints `Module '<uuid>' is not loaded!` to the console — that console line is
  noise from the module-load phase, not a verdict, and the mod-var store works fine in-game.
- ⚠️ `Osi.*` callables and `Ext.Entity.Get` are **userdata**, not `function`s — a
  `type(f) == "function"` gate rejects perfectly good Osiris functions (`GetHostCharacter=userdata`
  in the api dump). Test `type(f) ~= "nil"` and `pcall` the call. `Osi.GetHostCharacter` is still
  nil before the level exists; `factGuids("DB_Players", 1)[1]` is the runtime-safe anchor.
- ⚠️ A user variable holding a **table** reads back as an SE proxy, not a Lua table (so it cannot be
  mutated in place). Store one plain STRING per variable — `ChaosUL_Gear/_Names/_Probes/_Groups`
  (`hostRead`/`hostWrite` in `Common.lua`).
- ⚠️ Lua trap met while testing that fallback: `__newindex` on a variable proxy fires only for a
  key that is **absent**; after the first successful write, assigning the same key again bypasses
  the metamethod entirely (plain rawset). Not a problem for us (`Persistent` writes still hit the
  real proxy), but it makes "does writing throw?" tests lie unless the key is cleared first.

- **Lua 5.4 for-loop control variables are const** (both SE v33 and lupa): `for tok in
  gmatch() do tok = ... end` errors "attempt to assign to const variable" — assign to a
  fresh local instead (caught by the offline syntax check, not by reading the code).
- **`~/.dotnet` is mounted read-only** (privacy-hardening bind mounts): dotnet ≥ 8.0.428
  crashes at startup writing first-use sentinels (`toolpath.sentinel: Read-only file
  system`). Run every dotnet build/run with `DOTNET_CLI_HOME=/tmp/opencode/dotnet-home`.
- ⚠️ **`Ext.Level.BeginPathfindingImmediate` does NOT pathfind — `Ext.Level.FindPath` does**
  (v3.112, source: Norbyte/bg3se `BG3Extender/Lua/Libs/Level.inl`; probed live 2026-12-18
  via `!chaos_pathprobe`). `Begin*` only allocates the `AiPath` and sets source/target;
  the search is `FindPath(path)`, which runs the engine's `AiGrid::FindPathImmediate` and
  **returns `path->GoalFound`** (boolean — a reachability witness). Call shape: param 1
  must be an **entity handle** (`Ext.Entity.Get(guid)` — a GUID string is refused:
  "Param 1: expected a C++ value, got string"), param 2 a **vec3 table** `{x, y, z}`
  (three separate numbers are refused: "Param 2: expected a table, got number").
  Immediate paths are **auto-released on the next engine tick** (unused ones log
  "BeginPathfindingImmediate() was called on path … but no pathfinding was performed"),
  so begin + find + release must happen in ONE Lua execution. `AiPath` exposes
  `GoalFound`, `SearchComplete`, `DestinationReached`, `ErrorCause`, `Nodes` (waypoints);
  `Begin*` returns nil when the level has no AiGrid. `Ext.Level` itself IS present on
  the server VM (`type(Ext.Level) = table`).
  **Live-proven 2026-12-18** (owner runs of `!chaos_pathprobe`): positive control 30m east
  with open ground → `FindPath=true, GoalFound=true, waypoints=5`; negative control 300m up
  → `FindPath=false`. An earlier positive-control failure at the sigil was the TARGET being
  inside rock, not a witness bug — pick positive controls on known-open ground. Field
  honesty: `ErrorCause=3` appears on BOTH success and failure and `DestinationReached=true`
  on a failed search — **gate on `GoalFound` (the `FindPath` return) only**. Shipped as the
  v3.113 `findGroupSpot` pocket guard (GOTCHAS 3), gated by `tools/sim_reach_gate.py`.

## 3. Osiris / spawn & combat behaviour

- **Reading the game difficulty from Lua (v3.103 rewrite, obs #013)** — three facts, the first
  two of which silently killed the v3.74 probe in EVERY captured session (all said
  `difficulty baseline`, so honour playtests ran baseline numbers: second-wave band 0-10
  instead of 0-30, wave chance 30 instead of 60…):
  1. **Osiris DB reads inside the `SessionLoaded` handler are refused** —
     "Attempted to read Osiris database in restricted context" (known since Probe.lua v2).
     Any fact probe must run later: from an Osiris listener, a `WaitForRealtime` off
     `LevelGameplayStarted`, or lazily at a roll point.
  2. **`DB_HonorMode_Enabled` is NOT engine-written.** The vanilla goal
     `SharedDev/Story/RawFiles/Goals/GLO_HonorMode.txt` writes `DB_HonorMode_Enabled(1)` from
     rules that fire on `LevelLoaded(_LevelName)` / `RulesetModifierChangedBool(HONOUR_STATS_…)`,
     ~10 s after SessionLoaded. Reading it earlier = empty, and a *negative* read is only
     meaningful once the level is actually up.
  3. **`HEALTHBOOST_HARDCORE` never sits on a player.** `Character.txt _Hero` (the base of
     every player character) REPLACES `_Base`'s `DifficultyStatuses` with
     `STATUS_EASY:PLAYER_BONUSES_EASYMODE` — the hard status lands on **mobs** only. Probe it
     off a mob: `factGuids("DB_Is_InCombat", 2)` minus `DB_Players`, `HasActiveStatus`.
     (`DB_Is_InCombat` IS populated while the `CombatStarted` "after" listener runs — that is
     exactly when `Rounds.lua` prints its participant count.)
  Working shape (`difficultyTier()`/`ProbeDifficulty()` in `Server/Common.lua`): positive tiers
  are sticky for the session (difficulty is fixed per savegame), a `baseline` read stays
  *provisional* and is re-tried (throttled 15 s), everything is reset on `SessionLoaded`
  without probing, and each probe keeps its raw evidence string → printed by `!chaos_status`
  and `!chaos_diff`, which can also force a tier for A/B testing. Harness:
  `tools/sim_difficulty_probe.py`.
- `CreateAtObject(TemplateId, Anchor, Temporary, PlaySpawn, SpawnFinishEvent,
  MatchOrientation, out)`; `CreateAt(TemplateId, X, Y, Z, ...)` — absolute coords, not
  dx/dy. `GetPosition(out X,Y,Z)`. Minimap axes are **x/z**, y = height
  (`Ext.Level.GetHeightsAt(x,z)`).
- Level-placed **instance** ids (`S_FirstFight_Imp_*`) do NOT resolve as
  `CHARACTERROOT_` literals — spawn only from **global root templates** (`Name_GUID`),
  as enumerated by the live template dump.
- `GetHostCharacter` = the network host's PLAYER — spawning "on" it drops mobs on the party.
- **A FACTION IS NOT AN IDENTITY MARKER (v3.104, obs #014).** The reinforcement engine used to
  cancel a rolled wave when an enemy's faction equalled `WILD_EVIL_FACTION`
  (`"Evil NPC_64321d50-d516-b1b2-cfac-2eb773de1ff6"`), believing that faction marked our wild
  packs. It is **vanilla's generic evil-NPC faction** — vanilla goals assign it
  (`SetFaction(_Druid, (FACTION)Evil_NPC_64321d50-…)` at
  `Gustav/Story/RawFiles/Goals/Act1_DEN_DruidAttack.txt:2072`) and whole shipped encounters are
  baked into it: the owner's Underdark fight (Duergar squad + drow Absolute Guard) had it on
  **every mob**, so the guard fired on enemy #1 and both the opening wave and the escalation wave
  were cancelled as "fight vs our own patrol". The faction is still fine as the faction we
  *spawn into* (hostility comes from it) — it just identifies nothing about who created the actor.
  Ownership channel proven to work: our registry (`markSpawned`, rebuilt on load from the
  savegame-persistent `SpawnNames` ledger). **The previously claimed `CHAOS_Spawn` tag channel
  is DISPROVEN live by OBS034 (2026-12-30): the real `TagComponent` had no such tag. Do not
  rely on it; see the latest tag finding at the end of this file.** `isOurs` returns the channel
  so a cancel can name its evidence. Harness: `tools/sim_ownership.py` (offline stub evidence only).
- **A combat roster is not a mob list.** `DB_Is_InCombat` + the `EnteredCombat` roster also carry
  items, decoders and surfaces: the obs #014 fight started over picked-up stolen goods, so
  potions, torches, bombs, mushroom piles, a toxic wall and decoder "fireflies" showed up as
  enemies (19 participants, ~9 mobs) and each got a `CHAOS_HONOUR_BOOST`. Filter with the vanilla
  query `Osi.IsCharacter(guid)` (`IsCharacter(_Object, _Result)`, used e.g. by
  `SharedDev/.../GLO_DifficultyModes.txt`); if SE refuses the call, say so ONCE and keep the
  actor — dropping a real mob is worse than keeping a torch.
- **Every spawn we make is a TEMPORARY actor**: `CreateAtObject`'s 3rd arg is
  `_Temporary` and both engines pass `1` (v3.49 fixed the reinforcement engine, which fed
  `rand(1,3)` dx/dy into the `_Temporary`/`PlaySpawn` slots from the old "args are
  offsets" belief). "Temporary" actors are saved with the game (in-game 2026-10-31: a wild
  pack survived a save/load as an untracked orphan) but the ENGINE may reap them on its own
  schedule.
- **"Gear piles with no bodies" = TEMPLATE MAPKEY CHURN, not actor lifetime** (root cause,
  v3.55). `gen_teams.py` used `uuid.uuid4()` for every template MapKey, so each regeneration
  re-minted all 1958 ids (`CHAOST_ranger_L8_human_m` had `268bac29…` at v3.47b and
  `b59be96d…` at v3.54). `CreateAtObject` resolves a template by `Name_GUID`, so a save made
  with an older pak referenced ids that no longer existed: the actor could not be restored
  and was dropped on load, while its gear — real `TemplateAddTo` item entities — stayed
  behind in the pack's exact formation. That is the owner's three neat piles (weeks-old save,
  several repacks in between). Proof of the mechanism: with the SAME pak that spawned them,
  three live humanoid packs survived a full quit + restart + load, intact (owner, 2026-11-30)
  — temporary actors DO persist across saves, which also vindicates the old 2026-10-31
  "orphan pack survived save/load" note. Fixed by `uuid.uuid5(TEMPLATE_NS, name)` —
  regeneration is now byte-identical, so template ids are permanent. **Never go back to
  uuid4, and never change `TEMPLATE_NS`**: either would orphan every spawn in every existing
  save again.
  Safety net kept from v3.53 (owner's choice): `Common.lua RememberGear` records each gear
  item guid + owner in the savegame-persistent mod variable `ChaosLeakedGear`
  (`Ext.Vars.RegisterModVariable`, both bootstraps — mod vars, not the deprecated
  `PersistentVars`); `SweepLeakedGear` runs 5 s after `SessionLoaded` and `RequestDelete`s
  recorded items whose **owner is gone** and that sit in **no inventory** — i.e. it cleans up
  gear orphaned by removed/renamed templates. Never guesses: an errored owner query, a
  surviving actor or anything inside a container is kept.
- **Deleting a TEMPORARY actor is CLEAN — its gear goes with it.** Owner-verified in-game
  2026-11-29 (`!chaos_leak`): `RequestDeleteTemporary` on a `_Temporary = 1` spawn removed it
  and left nothing on the floor. The SAME call on a `_Temporary = 0` actor did **not** remove
  it (owner: "they did not despawn"; the gear was then looted from its ordinary corpse) — so
  `_Temporary = 0` is **not** an alternative cleanup route: wild TTL expiry and the over-level
  ladder both rely on `RequestDeleteTemporary` actually working. Deleting a corpse is clean
  too (loot goes with it).
  Vanilla context: `ScatterStoryItems((GUIDSTRING)_InventoryHolder)` deliberately dumps a
  holder's items to the floor, `RequestDelete((ITEM)_Item)` deletes one item, and
  `IsInInventory` / `GetInventoryOwner` are what tell "inside a container" from "loose in the
  world". A corpse answers `IsDead == 1` while `GetPosition` still works — never aggro, move
  or TTL-delete a dead member (its body is the loot).
- Spawn position is UNSETTLED briefly after `CreateAtObject`/`AppearAtPosition`:
  `GetPosition` keeps reading the host-adjacent create spot (the AppearAtPosition
  fallback spot is ~937m away). A 2s monitor phase-locked to a 90s heartbeat
  (90%2==0, both start at SessionLoaded) always ticked right after a spawn → false
  "player within 12m" aggro on distant mobs → never-engaged loop (v3.34 fix:
  `WILD_SETTLE_MS` 5s settle stamp + member-position sanity within 25m of group center).
- Making a spawn hostile BEFORE checking its level drags despawn-candidates into
  combat, so the deferred delete is refused forever — gate level FIRST, then
  SetFaction/hostility. Over-level despawn uses a retry ladder (3/10/30/90s, STUCK log).
- LOADING a save into an ongoing fight re-fires `CombatStarted` ~12s after
  SessionLoaded (live log: toggle-restore +04s, wave +16s) — SessionLoaded sets a
  20s load-quiet window that skips rolls (v3.28).
- Making camp fires NO Osiris `LevelLoaded`/`LevelUnloaded` (party teleports to the
  campsite inside the same level). Only signal: `TeleportedToCamp`/`TeleportedFromCamp`
  events (arity 1). WAKE re-fires the camp event pair for EVERY character (party,
  summons, dogs) — the camp guard is a 30s quiet window refreshed by ANY camp event
  (v3.22/v3.35; ✅ in-game). ⚠️ v3.48 (obs #002): the event latch ALONE is not enough —
  after wake the host latch is released and the 30s window lapses while the party still
  idles at camp → wild warbands spawned at the campfire. Fix: also probe the host's
  LIVE `GetRegion` + `CharacterGetCrimeRegion` every heartbeat/monitor tick and gate on
  the safe patterns (camp crime region matches `CAMP`; transitions logged per heartbeat
  so the exact strings land in the log).
- ⚠️ v3.48.1: Osiris `TeleportedToCamp`/`TeleportedFromCamp` event params stringify as
  `TemplateName_GUID`, but `Osi.GetHostCharacter()` returns the BARE guid — never key
  per-character state on raw `tostring` of both (normalize to the trailing GUID).
  Related: a save made AT CAMP loads with the level gate OPEN and the camp events only
  arrive ~3 min after SessionLoaded (first heartbeat rolls before they do) — wild rolls
  need a post-load grace window (`WILD_LOAD_QUIET_MS`). Also observed:
  `CharacterGetCrimeRegion` can return EMPTY (no transitions logged) — don't rely on it
  as the sole safe-area signal.
- Faction pair (verbatim, proven): Evil `4be9261a-e481-8d9d-3528-f36956a19b17` /
  Hero `a1542c81-6895-929e-4522-10ce218bb360`; hostility = `SetHostileAndEnterCombat`.
- **CHAOST donors carry factions → a death can cost reputation (obs #018-3,
  2026-12-18).** The race_gender DONORS include faction-bearing Guard
  templates (Duergar Guard, Asmodeus Guard, Githyanki Guard, HalfOrc Guard),
  and the CHAOS_DB Humanoid pool (365 entries) shares those exact templates —
  so a dead CHAOST body costing -20 faction reputation is a
  template/faction + context effect, NOT a nemesis spawn-path effect (dozens
  of earlier wild/reinforcement humanoid kills showed no floating text;
  silent accumulation across fights is possible). Runtime Osiris
  faction/reputation read/restore API still unmapped —
  `!chaos_nemesis reptest [probe]` probes the candidates (all pcall-guarded);
  the template route (mint a faction-less root) is the fallback, but faction
  also drives AI hostility (SetFaction/hostility above).
- **GetFaction works but can be STALE; SetFaction is the runtime route
  (obs #018-4, 2026-12-18).** `Osi.GetFaction(guid)` returns "Name guid"
  (host = `Hero Player1_…`); every CreateAtObject spawn WITHOUT SetFaction
  reads `Neutral NPC_cfb709b3-220f-9682-bcfb-6f0d8837462e` — regardless of
  template (Duergar Guard, CHAOST monk, wolf alike). No reputation
  getter/component exists among the usual candidates
  (GetFactionReputation/GetReputation absent; no Reputation entity
  component); `entity.Faction` exists with fields SummonOwner, field_0,
  field_18, field_8 (values dumped by `!chaos_nemesis reptest`). The mod
  already assigns factions at runtime: `Osi.SetFaction(mob, EVIL)` with
  EVIL = `Evil_4be9261a-e481-8d9d-3528-f36956a19b17`, HERO =
  `Hero_a1542c81-6895-929e-4522-10ce218bb360` (Common.lua) — faction
  control needs NO new templates; GetFaction right after SetFaction returns
  the stale template default (Wild.lua note) — re-read after a delay.
  obs #018-5 VERIFIED: SetFaction(EVIL) applies after ~2 s (immediate reads
  stale) and BOTH read paths agree then — GetFaction and entity.Faction
  field_18/field_8 (both hold the faction GUID; field_0 = entity handle,
  [DEAD] tag only while unsettled). reptest logs Osi.IsDead every round.
  Owner confirmed obs #018-5: all three bodies died with NO floating rep
  text on EVIL or neutral kills — faction does not drive the visible rep
  outcome in the wild (the 018-3 -20 was context-linked); dead bodies stay
  readable via GetFaction/entity.Faction and field_0's [DEAD] tag is NOT
  actor death (corpses persist; IsDead is the authority).
- **Overhead speech is a STATUS, not a bark (obs #018-6, lifted from MMM).**
  MMM's `ApplyStatus_SpeakOverhead` just does `Osi.ApplyStatus(char, status,
  -1, 1, "")`; the status is a BOOST StatusData with `data "Icon"` (overhead
  text will NOT display without an icon — MMM: "icon needed for overhead
  text to display, I don't make the rules"), `FormatColor`, and
  StatusPropertyFlags including `ForceOverhead`; the visible text is the
  status's `DisplayName` loca handle. Our equivalent: `CHAOS_SPEAK_TEMPLATE`
  + `CHAOS_FLEELINE_1..6` in CHAOS_Boosts.txt, texts hand-written in
  ChaosReinforcements.xml (namespace `chaos-reinforcements/FLEELINES`;
  pack_mod.sh converts XML→loca via divine `convert-loca` at build time).
  MMM also re-issues `CharacterMoveToPosition(...,"Sprint",...)` TWICE
  (+2 s, +4.5 s) and despawns ~9 s after death — a single order + short
  window despawned our members ON THE SPOT (obs #018-6); we now mirror the
  double-sprint timeline. Position reads taken AT move-order time do NOT
  reflect the movement yet (obs #018-7: identical coords at sprint#1 and
  #2 while the mob visibly ran) — read position later (e.g. at despawn)
  to prove movement in the log.
- NPC AI item use (progressive verdicts): healing potions ✅ (2026-11-01); elemental
  arrows + self-buff/offensive potions + thrown damage/debuff flasks ✅ (2026-11-11);
  **scrolls ✅ (2026-12-03, obs #005)** — NPC AI casts `LOOT_SCROLL_*` from inventory
  WITHOUT knowing the spell (a CHAOST goblin druid fireballed the party; scrolls are
  class-agnostic consumables — gate high-damage scrolls by band, not by class).
  Not yet observed: poison application, NPC-initiated javelin throws
  (a barbarian grabbed an environment rock instead — the vanilla throw trigger exists,
  our javelin kit did not fire).
- ⚠️ **A `_Temporary` actor survives a save/load — but something purges it later, and its gear
  stays.** Owner evidence (double-checked): (a) three saved packs came back as the same mobs,
  same spots, same weapons/HP/skills/talents (only tooltips read "Unknown", no fresh wild spawn
  had fired); (b) KILLED spawns keep ordinary corpses for 1-2 **long rests**, like vanilla
  bodies. So the save does hold these actors. What still loses them, and leaves their equipment
  in formation on the ground, is most likely the long-rest/corpse cleanup cycle reaping
  `_Temporary` actors whose owned items stay behind (the v3.53 leak premise). That single
  mechanism explains the recent packs AND the original week-old piles; the MapKey churn of
  ≤ v3.55 was real but is no longer needed to explain them.
  Test it in one minute, no quit needed: `!chaos_persist spawn` → `!chaos_persist` (ALIVE) →
  **long rest** → `!chaos_persist` again. ALIVE → GONE means a rest purges temporary actors;
  `DEAD (corpse)` means the actor died and only corpse cleanup removed it. Fixes then depend on
  intent: spawn standing wild groups with `Temporary = 0` (they persist like real NPCs, but lose
  the clean-delete route - `RequestDeleteTemporary` is ignored for them), re-spawn packs from a
  ledger after a rest, or keep the ledger sweep as the cleanup.
- **Persistent world state must be ADOPTED, not just restored** (v3.59). Saved wild packs do come
  back, but the mod's in-memory `groups` list does not — so the `WILD_MAX_GROUPS` cap reset every
  session and each load could add three more packs (owner spotted the stacking). Pattern now used:
  one ledger line per group (`id|tier|faction|centre|members` in `ChaosGroups`), rewritten on every
  spawn/aggro/re-track/expiry/wipe; on load (`SessionLoaded` + 5 s) `adoptPersistedGroups` verifies
  each member with `Ext.Entity.Get`, rebuilds `groups` (so the cap sees them), leaves corpses out
  (they are loot), drops stale lines and restarts an idle budget. An **idle reaper** in `monitor()`
  then deletes a whole group — members AND their recorded gear via `ReapOwnedGear` — after
  `WILD_IDLE_MS` (5 min) with no fight, pausing while any member or any party member is in combat;
  an aggro resets the clock. Tunables live at the top of `Wild.lua`.
- Vanilla mid-combat reinforcement pattern: `PROC_Appear` +
  `PROC_GLO_NarrativeCombat_JoinCombat` (`Gustav/.../TUT_Helm.txt:896-1010`).
- Leader flavor: `OpenMessageBox` popups break immersion AND halt combat — use vanilla
  voice barks `Osi.StartVoiceBark(barkResource, source)` (bark texts live in loca;
  pick by NAME theme). Rename: `Entity:Replicate()` expects the component OBJECT, not
  its name string.
- Save files (LSOF + one zstd frame) carry no `DB_` fact strings, and there is no
  precompiled story cache — story state is unreadable offline. Game logs
  (`bin/gold.*.log`) show no story-compile output either.

- **lslib 1.20.4 StoryHeader/Goal compilers vs BG3 story text** (gate shipped 2026-11-30,
  `tools/compile_goals.py`): the header parser rejects BG3's `enum_type {N, id, parent,
  K = V, ...}` (unknown to the grammar) and alias CHAINS (`alias_type {CHARACTERROOT, 20,
  19}` where 19 = ROOT is itself an alias → E03, type never registers → cascading
  "Type does not exist"/"no type information"/"variable not bound" errors). Both are
  handled by data-only rewrites in the STAGED header copy (enum_type → alias_type;
  chains resolved to ultimate intrinsics). Upstream master has neither fix as of
  2026-11-30. Databases the ENGINE writes (DB_HonorMode_Enabled etc.) trip E25
  "read but never written" when compiling only our goals — whitelisted via the staged
  `story_orphanqueries_ignore_local.txt` (`Name Arity` lines), lslib's own mechanism.

- **Combat round events FIRE** (v3.83, PROVEN in the owner's playtest log 2026-12-06;
  `Rounds.lua`): every `story_header.div` declares `event CombatRoundStarted((GUIDSTRING)
  _CombatGuid, (INTEGER)_Round)` and `event TurnStarted((GUIDSTRING)_Object)`; `RegisterListener`
  arity for events = the declared parameter count (`CombatStarted` → 1, `EnteredCombat` → 2,
  so `CombatRoundStarted` → 2, `TurnStarted` → 1). Observed live in round 1 of a real fight:
  `rounds: 1 open combat(s) - round 1 (osiris, 11 turns, 6 participants)`. Three facts came
  out of reading that line:
  * `CombatRoundStarted`'s `_CombatGuid` is the SAME key as `CombatStarted`'s — the fight
    produced ONE clock entry, not two, so round events can drive combat-keyed policy;
  * `TurnStarted` fires **per character per round** (11 events during one engine round of a
    8-player + pet vs 3-spiders fight) — turn counts are NOT a round counter; the per-character
    estimate is coarse insurance and the engine event is the authority;
  * `DB_Is_InCombat` at `CombatStarted` still UNDER-COUNTS (6 rows for a ~12-actor fight —
    same lag the wave code works around), so participant snapshots are re-read on every round
    step, not once.
  Never trust the raw round's base (0- vs 1-based is unknowable from the header): normalize the
  first value seen per combat to round 1 and print the raw value (`[osiris raw N]`).
  And a round NUMBER is not a duration: a round belongs to the whole fight, so with 8-9
  characters + pets each engine round costs the players far more real minutes than with 4,
  while the counter still advances by 1. Any round-gated grace period therefore has to be
  party-aware (v3.83.3: `escalateRoundFor` shaves a round per character past 4) — a flat
  "round 10" is three times the wall-clock patience for a big table.
- **The announcement channel can carry structured payloads** (v3.83):
  `Channels.Announce:Broadcast({ text = ..., ms = ... })` reaches the client handler as a
  Lua table (vendor doc "Net Channels" uses `Broadcast({ Settings = ... })`), which is how
  a toast's stay length varies per message (combat toasts 3 s, load-time summaries 10 s).
  Strings still work — keep the client handler accepting both shapes.
- **The Underdark shares WLD_Main_A with the surface** (v3.107, obs #016): entering the
  Myconid Colony / Ebonlake Grotto fires NO LevelLoaded — `Osi.GetRegion` keeps reading
  `WLD_Main_A` and the wild level gate stays OPEN. Area carve-outs there must key on the
  **crime region**, not the level. ⚠️ A crime-region trigger with an EMPTY `TriggerRegion`
  attribute makes the engine fall back to naming the region **`<LevelName>_<trigger MapKey>`**
  (the colony's `S_UND_MyconidCircle_CrimeRegion` reads `WLD_Main_A_d8a5e451-…`) — grep the
  level's `Triggers/_merged.lsf` for the trigger name to map a GUID region string back to a
  place. Named regions (DEN/GOB/UND) come from triggers whose `TriggerRegion` is set.
  Outside ANY crime-region trigger the query returns **nil** (not the level name) — seen at
  the colony edge (obs #016 owner walk-out: `crime-region -> (nil)`), which is why safe
  patterns simply stop matching there and wild rolls resume; a "safe everywhere except X"
  pattern is impossible, carve-outs are always trigger-shaped.

- ⚠️ **v3.111: spawn placement validates WALKABLE, not REACHABLE** (owner report
  2026-12-18: a wild pack half-spawned inside a sealed mountain pocket behind the
  Underdark sigil, map ~(-52, -140) — 2nd time in 100+ packs). Both layers we rely on —
  `Osi.FindValidPosition` (group spot, `findGroupSpot` in Wild.lua) and `AppearAtPosition`
  with `PreventTeleportOnFailure=0` (per-member fallback) — only guarantee walkable
  ground; an isolated navmesh island (a sealed pocket) passes both. Per-member jitter
  plus each mob's INDEPENDENT fallback solve (body sizes differ) explains half-in/
  half-out splits. A true fix needs a reachability check: the vendored API lists
  `Ext.Level.BeginPathfinding(I mmediate)` + raycasts/sweeps, but `Ext.Level` has never
  been called by this mod and the doc does not mark it server/client — probe live with
  `!chaos_pathprobe` BEFORE building any gate on it. **Gate shipped v3.113**: after a
  candidate passes `FindValidPosition` + drift + clash checks, one synchronous
  host→candidate pathfind (`spotReachable` in Wild.lua) must return `GoalFound=true`,
  else the angle is retried (up to WILD_SPOT_TRIES) with a `wild: spot rejected - no path
  from host (pocket guard)` log line. FAIL-OPEN on any API trouble (no Ext.Level, no
  AiGrid, throw, unresolvable host handle) with a one-time `gate inactive` warning, so a
  silent disable cannot fake "working". Center-only for now: the half-in/half-out split
  came from per-member `AppearAtPosition` fallback solves; v3.125 adds exact-point and
  per-member validation plus a diagnostic post-spawn witness (below). Gate: `tools/sim_reach_gate.py`.

- ⚠️ **v3.125: a reachable ambush centre does not make each `AppearAtPosition`
  fallback safe** (obs #018-22). A forced raw-bearing fallback left four members
  about 950 m from the host and only three rows in the player combat DB. The
  nemesis spawn path now calls `WildValidateSpot` for the exact centre and every
  member jitter: FindValidPosition correction must stay within the 5 m drift
  allowance, and a definitive no-path result rejects the point. Automatic invalid
  centres skip; forced console tests use the host as a safe fallback. A delayed
  `placement check` logs actual drift after 2 s as a witness, but does **not**
  repair or delete an actor. API trouble remains fail-open, with the existing
  one-time reachability warning. Harnesses: `tools/sim_reach_gate.py` and
  `tools/sim_nemesis.py` scenario 45.
- ⚠️ **Raw `DB_Is_InCombat` column 1 can be `TemplateName_GUID`**, not just a
  bare runtime GUID (018-22: `S_Player_Astarion_<guid>`,
  `CHAOST_ranger_..._<guid>`). This is not by itself proof of a bad actor id:
  existing discovery logs show `GetLevel`/`GetRace`/`GetFaction` returning valid
  data for those identifiers. Normalize to the trailing GUID only for key
  comparisons against bare `GetHostCharacter` ids (the `Wild.lua` `charKey`
  pattern); do not blindly change the shared `rowGuid` semantics.
- ⚠️ **Osiris combat-call argument shapes** (`story_header.div:961/971`, vanilla
  examples in `docs/spawn-chains.md` §6): `EnterCombat(_Source,_Target)` takes
  two GUIDs; `SetCombatGroupAndEnterCombat(_Target,_GroupID,_Enemy)` takes a
  **STRING group ID**, not a combat GUID. The nemesis probes already use these
  shapes; a silent no-join still needs live `EnterCombatFailed`/settled-readback
  evidence, not a signature rewrite.
- ⚠️ **Combat joins settle asynchronously** (018-24): after explicit
  `SetCanJoinCombat(1)` + `EnterCombat(member,host)`, immediate reads can still
  be `IsInCombat=0` / `CombatGetGuidFor=nil`; several seconds later all five
  distant nemesis members had the same combat GUID and the raw DB had six rows
  (host + five). No `EnterCombatFailed` events fired. Re-read after several
  seconds and use the raw DB, not the immediate flags; v3.126's automatic aggro
  issues the explicit join only for members outside combat.
- ⚠️ **Automatic nemesis join is live-verified** (018-25): without `probe
  join`/`probe group`, five members outside combat received `canJoin`/`enter`
  calls and two already-fighting members skipped them. The settled probe had
  host + all seven members in one combat GUID and **8 raw DB rows**, with no
  `EnterCombatFailed` events. This proves combat DB membership, not physical
  engagement; distant positions still need a full-fight/pathing observation.


- ⚠️ **In-combat despawn of `_Temporary` actors is PROVEN** (obs #020, 2026-12-27,
  `!chaos_despawnprobe`, shipped as the v4.2 despawn-all switch PR #54):
  `Osi.RequestDeleteTemporary` on an IN-COMBAT temporary actor deletes it instantly and
  **ends the combat the same second** when the last enemy is removed; the same call on a
  corpse reaps body + loot. `Osi.RemoveFromCombat` does NOT exist on this build (nil).
  ⚠️ `Osi.IsDestroyed` **throws** on a living actor (returns 1 only after deletion) —
  read liveness with `Osi.IsDead` (the `reapGroup`/`isDeadGuid` precedent), never
  `IsDestroyed`. Osiris CALLs return nil even on success — only an explicit `false`
  means refusal; `Osi.SetOnStage(guid, 0)` is the proven fallback despawn primitive
  (nemesis TTL sweeper).

## 4. Stats / progressions / spells

- **Stat overrides merge FIELD-WISE: an omitted `data` field is inherited, not cleared**
  (v3.74). Commenting out `data "Boosts" "..."` in an override does NOT remove the vanilla
  boost — the vanilla `HEALTHBOOST_HARDCORE` (`Shared/.../Status_BOOST.txt`: `Boosts
  "IncreaseMaxHP(30%);RollBonus(Attack,2);SpellSaveDC(2)"`, applied to every non-player
  via `_Base` `DifficultyStatuses "STATUS_HARD: …"` on Tactician AND Honour) kept applying
  despite our GustavDev override having all Boosts lines commented. To actually set/clear a
  field, assign it explicitly (`data "Boosts" ""` clears; pattern used by vanilla at
  Status_BOOST.txt:2249). The GustavDev HEALTHBOOST_HARDCORE shell (entry kept) stays so the
  status is still APPLIED on hard — but only on **non-players** (`_Hero` replaces the field),
  which is why the Lua difficulty probe reads it off mobs, not off the host: GOTCHAS §3.
- **Boost syntax trust levels (v3.75, from full vanilla pak greps):** flat dice
  (`IncreaseMaxHP(-2d8)`), flat `%` (`IncreaseMaxHP(30%)`), `RollBonus` dice (`1d4`) and
  ranges (`SavingThrow,0-2`), flat `SpellSaveDC(2)` are all vanilla-proven. `Level*` dice
  math and `SpellSaveDC` dice/ranges appear NOWHERE in vanilla — do not use them.
  `DifficultyStatuses` keys are only `STATUS_EASY/MEDIUM/NORMAL/HARD` — **no HONOUR key**,
  so the stats layer cannot split Tactician vs Honour (honour extras go through Lua
  `ApplyStatus`, e.g. CHAOS_HONOUR_BOOST). Dice/range boosts roll once per character at
  application and the rolled status instance is saved with the character → per-mob random
  that is stable across saves.
- **Difficulty statuses can REAPPLY after a successful RemoveStatus — never loop removal**
  (obs 027-9/027-10, 2026-12-29). On a production Honour CHAOST fighter, explicit null-GUID
  `RemoveStatus(..., "HEALTHBOOST_HARDCORE", "00000000-0000-0000-0000-000000000000")` immediately
  read count/active/applied `0/0/0`; +500 ms later the difficulty route had created a **new**
  `StatusHandle`, `SyncEntity` and boost entities and rerolled MaxHP 104 → 112. The new instance
  then remained stable at +10 s. Therefore `pcall` success, an `ok` log, or one immediate
  `HasActiveStatus=0` is not proof of a durable strip; compare handle/count/boost readbacks over
  time. The proven fix for OUR humanoids is a permanent hidden `CHAOS_HUMANOID_HP_GUARD` status
  with `Boosts "StatusImmunity(HEALTHBOOST_HARDCORE)"`: live obs 027-10b cleared the existing
  instance without any RemoveStatus call and kept hardcore absent through +10 s (MaxHP 112 → 99,
  hardcore HP/attack/DC boost entities gone). `HasAppliedStatus` can be `1` while
  `HasActiveStatus` is still `0` during settling; dedupe on applied and verify active later.
  Vanilla monsters/players must not receive this guard. Installed-pak production obs 027-12
  then confirmed 11/11 fresh Honour CHAOST humanoids at guard active/applied `1/1` and hardcore
  `0/0`; fighter/sorcerer entity readbacks kept the same guard handle, zero hardcore instances,
  stable HP and identical boost entities through +500 ms and +10 s. Controls held: our Fiend and
  a vanilla Myconid kept hardcore `1` with guard `0`, while the host read `0/0`. This proves the
  fresh-spawn route. Owner-approved obs 027-13 then proved save/reload persistence: all 11 same
  GUIDs returned with identical HP and guard `1/1` / hardcore `0/0`, stable post-load handles
  and boosts through +10 s; post-load host read `0/0` and the vanilla Myconid `1/0`. The load
  sweep sent zero applies because the persisted guards deduplicated, so production repair of a
  *missing* guard during load remains a separate untested path.
  Difficulty detection must not depend solely on the guarded status: live queries proved
  `Osi.GetRulesetModifierString("CHARACTER_STATS_DIFFICULTY_7d788f28-1df5-474b-b106-4f8d0b6de928")`
  → `STATUS_HARD`, `Osi.CheckRulesetModifierString(..., "STATUS_HARD")` → `1`, and
  `Osi.CheckRulesetModifierBool("HONOUR_STATS_ef0506df-da9f-40e2-903a-1349523c1ae4", 1)` → `1`.
  Use these as authoritative evidence when available, with the old DB/mob probe only as fallback.
  Runtime `Ext.Stats.Create(..., "StatusData", "DIFFICULTY")` works after ModuleLoad only with
  `stat:Sync()`, but this SE build refuses to WRITE `StatusPropertyFlags` through `Ext.Stats`;
  inherit DIFFICULTY's hidden flags in the packed entry/probe instead of assigning that property.

- **Progression tables grant ability score boosts themselves — and they stack with ours.**
  UCL/vanilla `Progressions.lsx` entries carry `Boosts="Ability(Dexterity,2,20)"` at specific
  levels (e.g. `UCL_Generic_Dex_Asi` at L4 and L8, `UCL_Generic_Sharpshooter` **also** at L8,
  `UCL_Generic_GWMBonusDamage` at L6 and L8). Our own `asi_*` table adds its own L4/L8 boost,
  so a build whose chain already boosts that stat at L8 jumps **+4 in one level**
  (owner-observed 2026-11-30: lvl-7 hunter 18 DEX -> lvl-8 22; a 2h fighter reaches 24 STR).
  Audit with `tools/prog_abilities.py <Progressions.lsx>` (it reads BUILDS/UCL from
  `tools/gen_teams.py`); unpack the source first:
  `Divine -a extract-package -g bg3 -s <UtutsCoreLibrary.pak> -d DIR -x "*Progressions*"`.
  Affected builds as of v3.47b: `ranger` (sharpshooter + asi_dex), `fighter_brute`
  (prog_twohander + asi_str), `fighter_dual` (feat_dualwielder + asi_dex).
  **v3.54 resolution** — no UCL/vanilla table grants Sharpshooter, GreatWeaponMaster or
  DualWielder passives WITHOUT an `Ability(...)` boost (checked all 5 Progressions.lsx:
  UCL + Shared + SharedDev + Gustav + GustavDev), so the feats are granted directly instead:
  `DefaultBoosts` gets `UnlockPassive(<passive>)` from the level the table used to grant them
  (`feat_at`/`feat_passives` in `gen_teams.py` BUILDS). `ranger`/`fighter_dual` dropped their
  feat table and keep our `asi_*` (16 -> 18@4 -> 20@8); `fighter_brute` dropped our `asi_str`
  and kept `UCL_Fighter_TwoHander`, because that table carries the **Fighter's own extra ASIs
  at L6 *and* L8** (a vanilla class feature — the generic two-hander table only boosts at L8),
  giving 16 -> 18@6 -> 20@8. `tools/prog_abilities.py` now reports "no build jumps >+2".
  The third `Ability(...)` argument is a cap that does **not** limit the cumulative result —
  the owner reads 22 DEX in-game on a 16-base build (cap 20 not enforced across sources).

- **LevelOverride + Progressions grant REAL class levels on top of the cumulative
  Vitality curve** → observed HP = curve + max hit dice. Custom stat blocks must set
  Vitality = level-1 pool only; the engine rolls real hit dice per level (v3.37
  diagnosis, v3.39 fix; owner wants the dice variance, deterministic 5e pools rejected).
- The stats token `data "Level"` exists on only ~2 entries — a template's real level
  is **LevelOverride** in root templates (build_creature_db parses it via a
  pending-buffer since LevelOverride sorts before the MapKey opening the node).
- Ability tokens: abbreviations are silently DROPPED — `data "STR"` is a no-op,
  `data "Strength"` works (all CHAOST mobs ran on base 10s until v3.37).
- ⚠️ **Progression resource basenames are engine-fixed**: ship
  `Public/<Module>/Progressions/Progressions.lsx` (plain `.lsx` is sufficient;
  unlike RootTemplates it does not need `.lsf`). `bg3.exe` lists that fixed
  resource path; in the live 2026-12-29 test an invented `ChaosProgressions.lsx`
  was present in the pak while its tables were not applied — a CHAOST L4 fighter
  spawned at Vitality-only 19/19 with no progression kit instead of the expected
  61 HP. The fixed-name rename was verified in obs 027-2: a fresh baseline
  packtest read 61/61 and the screenshot showed the progression passives.
  Check the pak listing and respawn for future A/Bs; do not assume an already-created
  actor retroactively gains the tables (save/reload semantics are still unproven).
- `Progressions` refs UCL progression **TableUUIDs** — a 1-char typo silently yields
  no class (Fighter entry `1c4c6006-0b49…`).
- Vanilla Characters NEVER carry spell-list tokens in stats; generic mobs' spells come
  from the root-template `SpellSet` attribute. Custom spells/slots go via per-level
  `DefaultBoosts`: `ActionResource(SpellSlot,n,lvl)` curves + level-gated
  `UnlockSpell(id,,,,ability)` kits (vanilla precedent, v3.38).
- ⚠️ **Obs031 (2026-12-29): spell-slot resources do NOT prove that caster spells were
  granted, and `SpellBook` UUID output is not a spell name.** The exact live level-1
  `HalfElf_Caster` (`HalfElves_Male_High_Zhentarim_Caster`) inherited only
  `CommonNPCActions`; its six `SpellBook.Spells` prototypes were Jump/Shove/Dash/Throw,
  MainHandAttack and Topple — zero caster spells. One `d136c5d9-…` action-resource pool
  read `Level=1, Amount=2, MaxAmount=2`, matching `NPC_Wizard` level 1's
  `ActionResource(SpellSlot,2,1)`; there was no level-2+ pool. The old `!chaos_kit`
  repeatedly printed that resource UUID as `SpellUUID`, so use `spell.Id.Prototype` /
  `OriginatorPrototype` / `SourceType`, not `SpellUUID`, for identity. All eight offline
  `Tiefling_Caster` candidates had the same relevant chain; the owner's earlier
  level-2-spell report remains unreproduced and needs an actual spell/combat-log name,
  not an inference from HP or the level panel. Evidence:
  `docs/disposable-text/031-3-console.txt`, `031-3-review.md`.
- Eldritch Blast comes from `UCL_CanEldritchBlast` passives at levels 1/5/10 — NOT a
  spell row.
- The `DualWielder` feature table does NOT grant Two-Weapon Fighting (only
  BonusAC@4/Dex+2@8) — re-add `style2_twf 5b91e529` in prog or
  `UnlockPassive(FightingStyle_TwoWeaponFighting)`.
- Hexblade-style CHA melee: `WeaponAttackRollAbilityOverride(SpellCastingAbility)` via
  DefaultBoosts (SHILLELAGH grammar); `WPN_*_Pact` item templates grant NO CHA boost.
- Monk: UCL has none; vanilla Monk progression table uses SubClass-entity refs +
  selectors — unusable; `UCL_FourElements_Thief 3c756b75` is the stand-in.
- Treasure tables with item ids that have no root template (`I_ARM_*_Body`) silently
  drop ZERO items — body armor goes via direct `TemplateAddTo` of real `ARM_*`
  templates instead; log GenerateTreasure failures loudly (v3.37).
  Historical NPC-gear note called `ST_ArmorShield` unusable (StartLevel 6), and v3.28
  moved Chaos NPC shields to direct templates. That does **not** make its player vendor
  route redundant: on 2026-12-27 all 11 active custom `ARM_Shield_*` refs mapped only to
  `ST_ArmorShield`; the owner kept the route for custom shop stock.
- ⚠️ **Weapon-table skips also remove item sources (2026-12-27).** The five
  level-scaled `Equip.lua` tables are the only treasure refs for all **107 new Weapon
  entries** (46/24/20/8/9); tier-4/base-4+ `GenerateTreasure` uses them, and martial
  ranged has no staged parent. The owner kept all five. The finesse override also
  removes `Rapier_2`/`Scimitar_2` from their only known table source; explicitly accepted.
- Spell ids/class/level must pass BOTH checks after any registry edit:
  `tools/spell_registry.py` (id→name/BG3-level/classes + BANNED, hard-gated in
  gen_teams.py) and `tools/parse_wiki_spells.py --check` vs `docs/wiki-dumps/`
  (re-dump a class page: `lynx -dump .../List_of_<Class>_spells`). BG3 deviates from
  the 5e PHB (druid HAS Thunderwave/Blight/WallOfFire, NO MassHealingWord; Fly on no
  list; Sunbeam also sorc/wiz lvl6).
- `tools/build_creature_db.py` inputs: converted merged root-template lsx + vanilla
  stats `using` chains (**plural parents**: `_Giants`→Giant) + the live 32017-entry
  root-template dump. Generated `CreatureDB.lua` MUST be `Ext.Require`d BEFORE
  Chaos in BootstrapServer.

- ⚠️ **The item colour band is `data "Rarity"` in the STATS entry — root templates carry
  only name + look.** A "+1" item rendering blue is a Rarity typo, not a wrong template
  (2026-12-19: `WPN_Spear_10`/`WPN_Mace_10` were `Rare`; owner saw "blue Spear +1").
  Two laws, both gated by `tools/check_item_rarity.py` (exit 1 on error):
  (a) **weapons** — the enchantment level IS the band: `WeaponEnchantment(1)`=Uncommon,
  (2)=Rare, (3+)=VeryRare. That is vanilla's own law (vanilla anchors `WPN_Mace_1`
  Uncommon / `WPN_Mace_2` Rare), and it also reads off the tier suffix
  (`WPN_Spear_10..13` → Uncommon,Uncommon,Rare,VeryRare);
  (b) **armor** — the AC rung is NOT the law (`ARM_RingMail_Body_11` is a +2 AC rung but
  Uncommon by design), so armor is audited by **ladder shape** against sibling families:
  4-rung = Uncommon/Uncommon/Rare/VeryRare, 5-rung adds the epic `*_150` = VeryRare, and a
  group whose members have identical boosts+rung is a cosmetic variant group (not checked).
  Deliberate deviations go in the tool's `ACK` table with a reason (see ARM_Shield_11,
  ARM_RingMail_Body_20 legacy row). Rarity changes are display/economy only: the
  per-rarity flag columns in TreasureTable are all `0` and concrete `I_` items ignore
  them (drop-chains §5), and no Lua reads Rarity.
- **What a shop/tooltip PRINTS comes from the ROOT TEMPLATE, never from stats**: `DisplayName`
  and `Description` are loca handles on the template, and the template carries a `Stats`
  back-pointer to the vanilla entry it belongs to (template `WPN_HUM_Maul_A_2` → `WPN_Maul_2`).
  A stats entry that borrows another item's template therefore prints THAT item's name (and
  icon/look): `WPN_Maul_10` with `WeaponEnchantment(1)` on the Maul_A_2 template reads
  "Maul +2". **Vanilla ships only "+1" (46) and "+2" (43) item templates — no "+3" or higher**,
  so a ladder rung above +2 can never be named honestly by borrowing, and descriptions carry no
  "+N" at all (verified: 0 of 971 indexed templates) — only names can lie.
- What a custom entry *really* grants: weapons = `WeaponEnchantment(N)`; armour/shields =
  `data "ArmorClass"` **minus the family's mundane entry** (`ARM_ChainMail_Body` 16 → `_11` 18 =
  a "+2" item even though it sits on rung 1 of our ladder; vanilla `ARM_Shield` AC 2, `+1` = 3).
  Gate: `tools/check_item_rarity.py --only name-vs-stats`, which needs
  `tools/item_name_index.json` (rebuild: `tools/gen_item_name_index.py`, it extracts the
  RootTemplates + English loca to `/tmp/opencode/rt` itself). `--fix-templates` repoints
  `data "RootTemplate"` at the family template whose printed name matches the real bonus —
  for weapons that changes the model/icon too (A_1 and A_2 differ), for armour only name+icon.
  v3.85 applied 20 such swaps (the reported "vendor sells Maul +2 that is really +1" plus 19
  siblings); the 60 remaining warnings need our own root template + `.loca` name (backlog).
- **Our own item templates (v3.86)**: `tools/gen_item_templates.py` clones the donor node
  verbatim from the vanilla dumps into
  `mods/chaos-reinforcements/Public/ChaosReinforcements/RootTemplates/ChaosItems.lsx`
  (`CHAOI_<stats entry>`, `Stats` back-pointer = our entry, `DisplayName` = a handle in our
  own loca block) and repoints the stats `RootTemplate`. MapKeys are `uuid5` from the FROZEN
  namespace `chaos-reinforcements/items` — changing it orphans every save, same rule as the
  CHAOST templates (v3.55). Names live in `tools/item_name_table.json` (missing = derived
  "<family> +<real bonus>"); a changed string mints a new handle, so old saves keep their old
  name until the item is seen again. `!chaos_root` still expects **1958**: it counts
  `CHAOST_*` only, the `CHAOI_*` item templates (72 since v3.88) are not part of that number.
  ✅ **HISTORICAL LINK VERIFIED in game** (owner, 2026-12-07, v3.88.1, pre-relocation): a
  `data "RootTemplate"` in a *Data/Public override* stats file DID resolve a template that
  ships only in the mod `.pak`. A level-7 vendor sold `WPN_Sickle_30` as **"Sickle +1"** —
  green/Uncommon (stats `Rarity`), +1d4 poison and Con+1 (stats boosts), correct sickle icon
  and model (pak template), name from the pak's `.loca`. That proved the old cross-channel
  reference; it did NOT prove a current loose-file route. Post-relocation the repointed stats
  travel through the variant generator into the own-module pak, alongside the template/loca.
  (Offline gates alone were never proof: lsx→lsf→lsx round-trip, 72 nodes, loca converts,
  `check_item_rarity.py` 0/0/0 — the name index reads our own staged templates, so it cannot
  catch a template the game fails to load.)

- **An in-game "settings panel" is pure vanilla stats — no UI code (v3.91)**. Reverse-engineered
  from the installed `Configurable Party Limit` pak: the button + options menu is a `PassiveData`
  with `data "Properties" "IsToggled;ToggledDefaultAddToHotbar;Highlighted"` plus
  `ToggleOnFunctors "ApplyStatus(SELF,X,100,-1)"` / `ToggleOffFunctors "RemoveStatus(SELF,X)"`,
  and status `X` carries `Boosts "UnlockSpell(Shout_...);UnlockSpell(...)"`. The option buttons
  exist only while that status does → "one call opens a panel of options". Both halves are
  stock BG3: 45 vanilla passives use `ToggledDefaultAddToHotbar` (`NonLethal`, Shared
  Passive.txt:90 is the exact toggle→status shape), 152 vanilla statuses use `UnlockSpell`
  (several on `Shout_*`). CPL instead teaches/removes its shouts from Osiris on
  `StatusApplied`/`StatusRemoved`, and pays for it with the "after loading a save the spells are
  missing, toggle off/on to fix" note in its own tooltip — `UnlockSpell` removes both the code
  and that bug. Consequences for us: option shouts must NOT be `AddSpell`-taught any more (a
  `RemoveSpell` pass migrates pre-panel saves), the panel-open flag has to be replayed after a
  load (`CHAOS_STATE.menu` → `Osi.ApplyStatus` in Toggle.lua), and `ToggleForParty` (NonLethal)
  is the flag if a toggle should be party-wide. Grant passives with
  `Osi.AddPassive(entity, passiveID)` (story_header.div:867); `RemoveStatus` is arity **3**
  (`target,status,cause`, :851), `ApplyStatus` arity 5 (:850), `StatusApplied/Removed`
  listeners arity **4** (`object,status,causee,storyActionID`, :1169/1170).

- **A hotbar icon cannot carry a live number, and its tooltip is static (v3.105 — do not
  re-litigate)**. BG3 draws the corner badge on an ability icon from the spell's CHARGES, and
  nothing can set charges at runtime: no `Charge*` call in `story_header.div`, none in the vendored
  SE API. `DisplayName`/`Description` on a passive, shout or status are loca handles, so
  hover-over text is fixed at build time — "show the current count on the settings button" has no
  stats/Lua route. The dynamic-text channel that DOES work is the IMGUI toast (`Announce`,
  Common.lua), width rule ≤82 chars per line (`sim_join_toast.py`), plus console readouts.

- **The engine's numbers have ONE read point, and two couplings to respect (v3.92)**. Every wave /
  escalation / wild-heartbeat decision calls `diffProfile()` (Common.lua) at roll time — nothing
  caches the profile numbers (v3.103 caches only the positively-probed difficulty *tier*, and a
  tier can be forced from the console, so the knobs still resolve per roll) — so wrapping that
  function (`Server/Tune.lua`, loaded in BootstrapServer
  *after* Common/Toggle and *before* Chaos/Wild) retunes the whole engine mid-fight, next roll
  onward: no stats edit, no repack, no restart. Two traps found while doing it:
  * raising `reinforce` without raising `chanceCap` does **nothing** — v3.90 clamps the opening roll
    and its miss-stack ratchet at `chanceCap`, so a chance knob must scale both (33→41 with +25%).
  * the ladder percentages are `local ESC_PCT1/ESC_PCTN` in Rounds.lua, but `RoundEscNextSlot`
    already prefers `P.escW1`/`P.escWN`; exporting `ESC_PCT1_DEFAULT`/`ESC_PCTN_DEFAULT` from
    Rounds.lua and re-publishing scaled copies as those keys is how the odds knob works without
    touching the ladder code. `escMaxWaves = 0` cleanly switches escalation off (the outer guard
    `escTier <= escMaxWaves` fails on tier 1).
  Gate: `tools/sim_tune.py` runs the real Tune.lua (step/wrap/default-index-clears, tier isolation,
  settings round-trip, revert shout) **and** cross-checks the wiring the game would silently drop —
  each knob shout must have a `new entry` in stats, an `UnlockSpell` in `CHAOS_CONFIG_MENU`, and
  both loca handles in the xml; a defined shout that no status unlocks is reported too.

## 5. Templates / visuals

- ⚠️⚠️ **Obs028 controlled A/B (2026-12-29): equipment-pack gives are settled-state/timing
  sensitive, REPLACE the current equipment set, and did NOT recompose the tested CHAOST body
  art.** A production halfling team received its custom packs immediately after
  `CreateAtObject`; the fighter had a weapon but Breast/Underwear/Boots were all empty (host
  and weapon controls proved the reads work). On a settled fighter, vanilla `EQP_Leather`
  equipped Breast and cleared the weapon; vanilla `EQ_Underwear_Halflings` then equipped
  Underwear `1eb368f4-…` despite having NO `add initialweaponset`, and cleared Breast. The
  original `CHAOS_EQ_Leather` then equipped Breast `6a1716a7-…` + Boots `e9f597f1-…` and
  cleared Underwear. The same custom pack on the previously untouched settled berserker
  independently equipped Breast `11d75357-…` + Boots `35559120-…` and cleared its weapon,
  ruling out the earlier-vanilla-initialization confound. **Every give replaced the prior
  set; sequential armor + underwear calls do not stack.** `initialweaponset` is not required
  by this API. Front/back screenshots kept identical body art while weapons disappeared and
  controlled AC changed, so post-spawn slot mutation is not visual-composition proof on this
  body. Consequences: (1) any actual-equipment fix must defer the WHOLE `EquipMob` sequence,
  not just the pack call, preserving pack-before-weapons order; the exact delay and a fresh
  production verification are still pending; (2) real armor equip changes AC, so that fix is
  a balance decision; (3) the clothing fix needs template-level visual work, not post-spawn
  pack stacking; obs029 below proves spawn-time `Equipment` alone can still fail and a complete
  donor CVRID can win. Scope: proven on the halfling
  CHAOST inspect panel; other bodies/monsters still need their own eye tests. This supersedes
  the general v3.80 post-spawn-composition verdict below; the older spawn-time composition
  evidence remains valid. Evidence: `docs/disposable-text/028-2-readback.md`,
  `028-3-ab-results.md`, `screenshots/028-2/` and `screenshots/028-3/`.
- ⚠️⚠️ **Obs029 (2026-12-29): actual equipment—even spawn-time equipment—is NOT visual-composition
  proof; a complete donor CVRID won on the tested CHAOST halfling.** On the same L8 male halfling
  `CHAOST_fighter_dual_L8` child of `BASE_Halflings_Male_Crowd_Refugee_A`, BARE had no default set
  or slots. The `EQ-UNDERWEAR` child honored root-template `Equipment="EQ_Underwear_Halflings"`:
  `!chaos_gear` read default set `EQ_Underwear_Halflings` and real item
  `8d26d2c9-…` / template `Underwear_Halflings_A_78063154-…`, yet the owner saw **no visual change**
  from BARE. The `PARENT-BODY` child explicitly stamped CVRID
  `41332b02-4b5a-6d4b-ccc7-d9109ce3b12e` (the refugee parent's resource), inherited VisualTemplate,
  had no Equipment override/slots, and rendered **fully clothed**. Empty slots therefore do not prove
  nakedness when clothing is baked into a CVRID. Direct `!chaos_look` bypasses production `EquipMob`,
  so empty weapons on all three actors are expected, not a regression. **Scope:** one L8 male
  halfling duelist; promotion and other roles/races/sexes still need review/eye tests. This scopes
  the older spawn-time-composition verdict below: it can be true for a vanilla NPC and still fail
  on a CHAOST body. Evidence: `docs/disposable-text/029-equipment-investigation.log`,
  `029-log-analysis.md`, and the no-apply donor review `build/obs029-donor-review/review.md`.
- ⚠️⚠️ **Obs029-2 H2Brute (2026-12-29): spawn-time armor packs can equip real items and change AC
  without changing the baked body art.** On L8 male halfling `CHAOST_fighter_brute_L8`, all five children
  carrying refugee CVRID `41332b02-4b5a-6d4b-ccc7-d9109ce3b12e` looked identical; only BARE differed.
  `!chaos_gear` proved `EQP_Robe` → `ARM_Robe_…` / AC 10, `EQP_Leather` → `ARM_Leather_…` / AC 11,
  `EQP_ScaleMail` → `ARM_ScaleMail_…` / AC 14, and `EQP_Splint` → `ARM_Splint_…` / AC 17; REFUGEE had
  no default set/slots and AC 14. HEAVY front/back screenshots still show the refugee outfit at AC 17.
  The current visual-resource row also says `ShowEquipmentVisuals=False` (corroboration, not the proof).
  **Consequence:** on this body, packs are a mechanics/AC lever, not an outfit-variety lever; use
  distinct complete CVRIDs for visual variety. The same complete CVRID did render clothed on
  fighter_brute, but other roles/races/sexes remain separate eye tests. Log registration was **1958
  CHAOST among 34076** (exactly +17 total) with the original 13 dress mappings. Scope is this one
  L8 male halfling/CVRID/pack matrix, not a universal prohibition. Evidence:
  `docs/disposable-text/029-2-equipment-investigation.log`, `029-2-log-analysis.md`, and
  `screenshots/029-2/`.
- ⚠️ **Obs029-2/029-3/029-4 appearance review (2026-12-29): changing `ParentTemplateId` is NOT
  mechanics-neutral; isolate CVRID-only donor tests.** Four male CVRID-only variants on the original
  CHAOST bard parent rendered complete, distinct outfits. 029-4 completed their gear readbacks:
  **`CHAOST_bard_L8 / L8 / Halfling`**, empty default set, zero occupied slots, done (**16/16 coverage**).
  Their portraits stayed the same older male despite bald/hair/cap differences—a separate cosmetic issue.
  Optional H2Male BARE/REFUGEE controls remain unread, but the four priority donors are now gear-verified.
  The latest five role pairs had already gear-confirmed intended stat / L8 / Halfling in 029-3. The owner
  then reported every **male REFUGEE** variant visually identical to the blue-ish fully clothed H2Brute
  HEAVY front/back reference. No duplicate screenshots are needed: those images are a **shared reference,
  not per-role captures**; the owner’s verdict plus per-role gear closes the male role visual check.
  F-CIVILIAN changed both parent and CVRID: 029-3 gear confirmed **`stat CHAOST_cleric_L8` but effective
  level 1 / race `Halfling_Lightfoot`**, so the stat entry survived while level/race inheritance is wrong.
  F-REFUGEE gear confirmed `CHAOST_cleric_L8 / L8 / Halfling`; its separate bare thigh/knee still needs
  vanilla-donor comparison and is not settled by the male verdict. **Do not promote the current female
  parent+CVRID variants as-is.** The follow-up CVRID-only pair is installed and **obs030 mechanics pass
  (37/37); body pairs match and the obs030-2 Icon-only portrait follow-up is accepted**. Both new variants retain the
  original `CHAOST_cleric_L8` parent/stats and read **level 8 / Halfling**, so changing only CVRID fixes the civilian effective
  level/race confound; old F-CIVILIAN still reads level 1/Lightfoot as the known-bad control. Registration
  was **1,958 CHAOST among 34,078** with 13 mappings. Empty default sets/slots are expected for direct
  look and are not visual proof. Candidate/install verification passed **68/68 / 59/59**; owner front/back
  screenshots are complete; the separate vanilla female-leg comparison remains open. Evidence:
  `docs/disposable-text/029-4-equipment-investigation.log`, `029-4-log-analysis.md`,
  `build/obs029-h2-probe/029-4-coverage.log` (**16/16**), `029-3-log-analysis.md` (**44/44**),
  `screenshots/029-2/SHA256SUMS.txt`, and `docs/disposable-text/030-log-analysis.md` (**37/37**).
- ⚠️⚠️ **Obs031 native neutral group (2026-12-29): exact root template + visual resource
  must be read before diagnosing nakedness; equipment success and body composition are
  independent.** Raw `OriginalTemplate` readbacks identified all six level-1 actors.
  The naked female Dwarf Ranger (`Dwarves_Female_Hill_Guard_Ranger`) had a REAL equipped
  `ARM_Breastplate_4814825e-…` and hand crossbow, yet its inherited visual resource has
  `ShowEquipmentVisuals=False` and only a `Head` slot. The naked female Tiefling Ranger
  was exactly `Tieflings_Female_Asmodeus_Zhentarim_Ranger`, CVRID `0d301a8e-…`, with
  `ShowEquipmentVisuals=False` and only `Head/Private Parts/ModestyLeaf/Horns` slots.
  Conversely, the Gnome Ranger was visibly clothed with empty clothing slots (baked body
  art), and the Elf Melee was clothed with real hide armor/battleaxe/shield; its live
  MaxHP 24 matches stats, clearing the apparent panel mismatch. Garment-role weapons landed
  but Underwear/Boots stayed empty after `LOOK` lines, while medium-armor Dwarf/Elf breast
  items landed through `TemplateAddTo`/auto-equip. **Do not generalize obs028 into “all
  EquipMob calls no-op”: the immediate garment-pack route remains suspect, but weapons and
  some armor do land, and native visual resources independently prevent or preserve the
  look.** `LOOK` is not equipped-item proof; `LOOK-SKIPPED` is not nakedness proof (the
  skipped Elf was clothed). A settled pack A/B is still only a diagnostic and needs owner
  approval because it replaces equipment/changes AC. Evidence: `031-3-review.md`,
  `031-3-console.txt`, `screenshots/031-2/manifest.md`; verifier **171/171** in
  `build/obs031-verify.txt`.
- ⚠️⚠️ **Obs031-4 natural alias roots (2026-12-29): generic equipment-race visual IDs and ordinary `Visuals-*` resources are different reference shapes; native-pack item evidence does not settle body composition.** Raw roots resolved uniquely: Human `Humans_Female_Zhentarim_Ranger`, Elf `Elves_Female_High_Guard_Caster`, Dwarf `Dwarves_Male_Hill_FlamingFist_Ranger`, Halfling `Halflings_Male_Zhentarim_Caster`; all are entity/Osiris level 1 with `CHAOS_HONOUR_BOOST=0`, guard `1`, hardcore `0`. Elf CVRID `24bcc44f-…` resolves in `Visuals-Shared.lsx` with `Head,Body,Footwear,Hair,Body`; Halfling `97da69f1-…` resolves with `Head,Hair,Body,Footwear`; both have no native Equipment and are visibly clothed despite empty garment slots. Human CVRID `08bd8ca8-…` and Dwarf `5763e87c-…` instead inherit generic `BASE_Humans_Female` / `BASE_Dwarves_Male` IDs mapped as **Human Female** / **Dwarf Male** in `EquipmentSettings/EquipmentRaces.lsx`; their absence from ordinary `Visuals-*.lsx` is expected reference shape, not a missing root. Dwarf has no native Equipment and is naked with a real heavy crossbow. **Human is the unresolved anomaly:** his exact root directly declares `Equipment="EQP_Longbow_Leather"`; that pack's `ARM_Leather_Body` RootTemplate `02ae5d88-…` exactly matches his equipped leather, while the mod `ST_MartialRangedWeapons` table contains weapons only and matches his hand crossbow. He is still naked. This ties item sources but does NOT prove when native items arrived or why composition failed; immediate post-`CreateAtObject` `EquipMob` interference is only a hypothesis. Require a direct temporary no-`EquipMob` root control before donor/pack changes. Real combat-discovery `enemy: … type Humanoid` lines remain pending because this neutral group produced none. Evidence: `docs/disposable-text/031-4-review.md`, `031-4-console.txt`, `screenshots/031-4/manifest.md`; verifiers `build/obs031-4-verify.txt` (**101/101**) and `build/obs031-4-console-template-verify.txt` (**91/91**).
- ⚠️ **Obs030-1/030-2: portrait `Icon` inheritance is independent of body `CharacterVisualResourceID`; paired Icon overrides are the isolated fix.**
  Old/new refugee and civilian front/back captures show no visible body/outfit change within each pair,
  but both NEW CVRID-only variants inherited the original male CHAOST parent's Icon
  `91d0c768-02d0-054d-ed11-231ddb33292e-_(Icon_Halfling_Male)` and showed that older male portrait. Old
  civilian inherited `8d56822f-…-(Icon_Halfling_Female)` and kept its bald female portrait; old refugee
  inherited **`Portrait_Unknown`** from `BASE_Halflings_Female_Crowd`, explaining its dark placeholder.
  `tools/gen_look_templates.py` now emits paired `GeneratePortrait`/`Icon` overrides and supports tagged
  look filters. **Do not fix portraits with another parent override** — that reintroduces the
  level/race/stat inheritance confound. Obs030-2 live acceptance passed **33/33**: **1,958 CHAOST among
  34,080**, 13 dress mappings and exactly three `H2IconFemale` actors. BARE `58331d79-112a-da90-62f2-4c0170bdf731`,
  F-REFUGEE-ICON `4438a82e-c7df-02c7-d73e-463813eee7d2` and F-CIVILIAN-ICON
  `95d93707-c466-4623-95a9-57bc61e87d14` all read **`CHAOST_cleric_L8 / level 8 / Halfling`**. Six front/back
  captures retain the CVRID-only bodies/L8 panels; BARE's male portrait is the expected control, while the
  generic refugee female portrait and exact civilian female portrait were accepted by the owner. Installed
  Extended remains **822,872 bytes / `2b79ef088ad428753446cc65546e021a20de5629954f4344ccc66ce3ab0633cf`**,
  **112/112** installed checks. The old `H2Female` filter was not re-run in 030-2; offline isolation review
  passed **67/67**, but that is not a live old-filter pass. Evidence: `docs/disposable-text/030-2-icon-acceptance.md`,
  `screenshots/030-2/manifest.md` + `SHA256SUMS.txt`, `030-1-visual-review.md`,
  `build/obs029-h2-probe/030-portrait-template-evidence.txt`, `icon-probe-review.md`, and
  `icon-installed-verification-98fdbd1.md`.
- ✅ **Obs030-3 vanilla control closed (2026-12-29):** the unmodified
  `BASE_Halflings_Female_Crowd_Refugee_A_770d7241-…` actor (CVRID `e9363efc-…`, level 1,
  empty default set/all 17 slots) reproduced the same single bare thigh/knee on the same
  leg as our probe. The bare leg is vanilla donor body-art fidelity for this tested
  root/no-pack control, not our parent/CVRID override or a missing mod pack; do not try to
  fix it with another pack. The same capture also live-closed old-filter isolation:
  `!chaos_look H2Female` spawned exactly its original five actors, separate from the three
  `H2IconFemale` actors. Evidence: `docs/disposable-text/030-3-vanilla-refugee-review.md`
  (**9/9**), `screenshots/030-3/manifest.md` + `SHA256SUMS.txt`.
- ⚠️ **Historical v3.41 shorthand — “BG3 does NOT attach body-armor art to NPC bodies /
  only hand props attach” is TOO BROAD; do not apply it without the obs028/029/031
  bullets above and the spawn-time-pack evidence below.** Body art is often BAKED into
  each template's `CharacterVisualResourceID`, but actual items, AC and some pack
  composition are real and template-dependent. A mob's appearance therefore needs its
  exact root/CVRID/visual slots plus slot readback and an eye test (v3.41: gen_teams
  stamps CVRID per CHAOST node from RACE_VISUALS — vanilla Guard_Melee/Ranger/Caster
  bodies per donor race; HalfOrc bodies live in SharedDev/_merged root templates).
- ⚠️ Those generic `<Race>_..._Guard_*` CharacterVisualBank bodies are HALF-COMPOSED:
  one `Body` art part (torso only for armored variants), no `Underwear`/leg layer; vanilla
  NPCs get legs/boots from the template's spawn-time `Equipment` (EQP_*) pack composition,
  which our post-spawn GenerateTreasure/TemplateAddTo route never triggers (obs #007 dig,
  2026-12-05, `docs/disposable-text/007-bare-legs-investigation.md`). **CONFIRMED by A/B**:
  vanilla `Dwarves_Female_Duergar_StoneGuard_Melee_55afea2c-…` (same CVRID `ef5208d8` as our
  dwarf_f stamp) spawned fully clothed → the art is fine, composition is the missing piece;
  this also REVISES the v3.41 bullet above — BG3 *does* compose body/leg art, but only from the
  template's spawn-time pack. EQP packs are **stats entries**, not RootTemplate entities:
  defined in `<Layer>/Stats/Generated/Equipment.txt` as `new equipment "EQP_X"` +
  `add initialweaponset` + repeated `add equipmentgroup` / `add equipment entry "ARM_…"`
  (Shared.pak copy has 485; armor-only race packs exist: `EQP_Duergar_ScaleMail`,
  `EQP_Chainmail`, `EQP_Leather`…). The root template only carries `Equipment="EQP_X"`.
  **HISTORICAL VERDICT (v3.80, owner A/B 2026-12-05): post-spawn `CharacterGiveEquipmentSet`
  was believed to compose the body. OBS028 ABOVE SUPERSEDES this as a general claim: controlled
  slot readbacks proved equip success while the tested CHAOST body art stayed unchanged.**
  ⚠️⚠️ **v3.89 obs #009: that category is keyed on the FILE NAME.** `new equipment` blocks
  register only from a file named `Equipment.txt` directly under `Stats/Generated/` (vanilla ships
  one per layer; ManyMoreMonsters and FlareCommonerClass in our Mods/ do exactly that). In a
  new-named file under `Stats/Generated/Data/` — where our `CHAOS_Equipment.txt` sat since v3.81 —
  they are DEAD TEXT: the packs never exist, every give no-ops, and armored CHAOST humanoids walk
  in bare-legged (`EQ_Underwear_<race>` kept working because it is a vanilla pack, which is why
  the bug stayed half-hidden). Loot obeys the same rule: `new treasuretable`/`new subtable` belong
  in `Stats/Generated/TreasureTable.txt`. `tools/pack_mod.sh` now hard-fails both shapes and
  `tools/sim_pack_pick.py` gates the pick logic plus every pack name Equip.lua can name.
  ⚠️ The log cannot tell you either: `CharacterGiveEquipmentSet` returns **nil for an unknown pack
  name** exactly as on success (GOTCHAS 2), so `equip: PACK <name>` was zero evidence for five
  versions. The honest witness is the stats table —
  memoized behind Equip.lua's `EquipmentSetLoaded(name)`; `!chaos_packs` dumps it.
  ⚠️ v3.93.1 (live console): on this SE build `Ext.Stats.GetStats("EquipmentSet")` is an UNKNOWN
  type name (C++ prints `Unknown stats entry type: EquipmentSet`, the Lua call returns an EMPTY
  table) — the probe therefore tries `"Equipment"`, `"EquipmentSet"`, `"EquipmentSets"`, then
  falls back to the no-arg `GetStats()` filtered by the pack-name prefixes (`^CHAOS_EQ_`,
  `^EQP_`, `^EQ_Underwear_`), and logs which source worked.
  Fix shipped: `EquipMob` gives CHAOST humanoids armor-tier packs instead of the old armor roll
  (ours = `CHAOS_EQ_*` in the pak's `Stats/Generated/Equipment.txt`, band-random since v3.81,
  checked against the loaded stats with vanilla `EQP_Leather`/`EQP_ScaleMail`/`EQP_Splint`/
  `EQP_Robe` as the net since v3.89) and `EQ_Underwear_<race>` packs to no-armor ones;
  `!chaos_packtest` / `!chaos_packs` remain as the regression probes.
- ⚠️⚠️ **v3.93 obs #010 — bare monster templates: `BASE_*` creature root templates carry NO
  `Equipment` attribute at all** (verified in `Public/Shared/RootTemplates/_merged.lsf`:
  `BASE_Undead_Vampire` MapKey `d9f878df-…`, Stats `Vampire`, no Equipment, no own CVRID — the
  clothed vanilla vampires are separate story templates `Vampire_Spawn_Human_Male` etc., which
  `build_creature_db.py` filters out). So a spawned pool creature is a BARE body. The old
  hypothesis was that a post-spawn pack give would compose art; OBS028 ABOVE DISPROVED that
  generalization on CHAOST, so this monster route still needs its own in-game eye test rather
  than trusting the pack log. The old armour-ITEM fallback cannot compose and just replaces
  what the template was born with (none). Monsters also fight in their NATIVE
  AC — the Vampire sheet is `data "Armor" "12"` + `data "ArmorType" "Cloth"`, i.e. designed to wear
  clothes, not plate. Fix shipped (v3.93): non-CHAOST spawns get a GARMENT pack
  (`CHAOS_EQ_Outfit_*` in our `Stats/Generated/Equipment.txt`, entries = vanilla `ARM_Vanity_Body_*`
  / `ARM_Camp_*` — all non-Breast-slot, so native AC is untouched; race chosen by `Osi.GetRace`,
  humanoid races still get their `EQ_Underwear_<race>`, unknown races are logged `LOOK-SKIPPED` and
  left as vanilla dressed them). ⚠️ Vanilla's own monster packs are weapon + optional `ARM_*_Body`
  only — no monster pack references clothing entries — so whether a garment renders on a given
  monster body is an IN-GAME question: A/B it with `!chaos_packtest <pack> vampire` (now takes a
  creature name, and logs race + default equipment set). Offline gate for the new failure class
  (pack entry that resolves to nothing): `python3 tools/check_pack_entries.py` — every
  `add equipment entry` must exist in vanilla stats with a RootTemplate on its `using` chain.
  Vanilla stats have NO race gate on items (0 of 545 Armor.txt entries carry `data "Race"`), so a
  garment entry resolves for any race string; only the art fit is unproven.
  Fully-composed
  bodies stack multiple `Body` parts / an `Underwear` slot (story S_/GUS_, cult-robe,
  Sergeant_* variants); goblin/robe art is full-body by design. Bank slot-art GUIDs do not
  resolve to named entities offline — art-content questions are in-game only.
- ⚠️ **Live `Osi.GetRace` strings are not necessarily template-name stems.** Obs 027
  returned `HalfElf_High`, `Elf_WoodElf`, `Gnome_Rock`, `Dragonborn_Gold` and
  `Tiefling_Mephistopeles`; these were absent from the race maps, so garment
  selection logged `LOOK-SKIPPED` and the humanoid HP guardrail could miss too.
  Keep `HUMANOID_RACES`, `RACE_TO_TYPE` and `RACE_TO_DONOR` aligned from live
  logs, not guesses. Clothing-only donors (gnome/dragonborn have packs but no
  CHAOST team templates) must not win `dominantRaceKey`: it counts only
  `RACE_LABEL` team races, otherwise `teamEntry` falls back to a mixed squad.
  Unknown monster races still fail open; every new donor needs an in-game art
  eye test because pack resolution does not prove the garments fit the body.
  **Obs031 identified three more missing live aliases:** `Dwarf_GoldHill`,
  `Elf_HighElf`, and `Halfling_Lightfoot`. The first two produced `LOOK-SKIPPED` and no
  humanoid HP-guard apply/verify lines in natural group 16; mapped Half-Elf/Tiefling/Gnome
  controls verified guard `1/1`, hardcore `0/0`. A readable but unmapped race returns
  `other` from `mobHumanoidState` (fail-open for the Honour boost) and can be typed `?`
  during combat discovery. Actual `CHAOS_HONOUR_BOOST` application on those two actors was
  not read back in the old capture. **Local fix `38ab17a` now maps all three consistently**
  (`dwarf`/`elf`/`halfling` donors); preserved pre-fix source fails exactly 15 HP/alias + 9
  pack checks, while the fixed tree passes 157/157 + 748/748 and all 25 sims. Extended
  `c169f248` is installed (**88/88**). Natural obs031-4/031-5 now proves all three intended
  pack routes plus raw level 1 / `CHAOS_HONOUR_BOOST=0` / guard `1` / hardcore `0` for each
  and the Human control; exact roots are resolved. Real combat-discovery `enemy: … type
  Humanoid` lines remain pending because that neutral group produced none. This mechanical
  pass does NOT prove naked body art will recompose: Gold Dwarf and Human remain naked while
  the new Elf/Halfling are clothed. Evidence: `docs/disposable-text/031-3-review.md`,
  `031-alias-fix-review.md`, `031-alias-install.md`, `031-4-review.md`, `031-4-console.txt`,
  `build/obs031-alias-prefix/`, `build/obs031-alias-install/`, `build/obs031-verify.txt`,
  `build/obs031-4-verify.txt`, `build/obs031-4-console-template-verify.txt`.
- Root templates overriding inherited art with an explicit EMPTY `VisualTemplate=""`
  AND lacking own `CharacterVisualResourceID` spawn INVISIBLE (Phase Spider case);
  build_creature_db drops them (vis=="" WITH own CVRID is kept).
- Parent/donor template ids must be root-template **MapKeys** from the live dump —
  runtime INSTANCE guids (e.g. from an equip-log line) create dangling
  ParentTemplateId → invisible mob, stats fine (v3.34; gen_teams `validate_donors()`
  now hard-fails non-MapKey donors).
- Blank-name templates render NAMELESS mobs — flavor-name fixing must run BEFORE any
  despawn branch (Orthon mystery, v3.30).
- **Names come from the root template**, not from stats: character stats entries have no
  usable `DisplayName` (`data "DisplayName"` exists only in Passive/Spell_* files), a
  character template uses `<attribute id="DisplayName" type="TranslatedString"
  handle="h…" version="1" />` (597 vanilla Gustav `_merged` templates carry one). A
  template WITHOUT it inherits its parent's name — that is why our spawns used to show the
  donor's name ("Skeleton", "Apostate Librarian").
- **Runtime naming does not survive a save.** `Osi.SetStoryDisplayName` (and any runtime
  loca write) registers a SESSION-LOCAL `TranslatedStringRepository` entry — the log's
  `DisplayName` dump shows the fresh `h…` handle — while the save stores only that handle.
  After a restart the handle is unregistered and resolves to
  `ls::TranslatedStringRepository::s_HandleUnknown` → the mob tooltips as **"Unknown"**
  with gear/talents/skills perfectly intact (owner 2026-11-30; not a restore failure).
  Only a handle shipped in a pak's `.loca` is durable → v3.56 stamps a static
  `DisplayName` on every CHAOST template (handle = `uuid5(LOCA_NS, "<Race> <Class>")` in
  loca spelling, text written into `Localization/English/ChaosReinforcements.xml` by
  `gen_teams.py`; `pack_mod.sh` rebuilds the `.loca` from that XML at pack time — a stale
  `.loca` means "Unknown" names again). Keep the text equal to `Common.lua` `teamEntry`'s
  `RACE_LABEL.." "..BUILD_LABEL` so the runtime relabel stays a no-op.
- **Rolled names must be remembered, not just applied** (v3.57). A villain name is random
  per spawn, so it cannot be baked into a template; the reusable pattern is a
  savegame-persistent mod variable (`ChaosLeaderNames`, `RememberLeaderName` /
  `RestoreLeaderNames` in `Common.lua`, registered in BOTH bootstraps, `Server`+`Client`+
  `Persistent`, whole-table assign on write — sub-property writes are not dirtied) plus a
  `SessionLoaded` → `Ext.Timer.WaitFor(6000, …)` re-apply. Existence check: use
  `Ext.Entity.Get(guid)` (nil = gone, still returns a DEAD actor so a corpse keeps its name);
  `Osi.GetPosition` cannot be used for this — it returns `true, nil` for dead actors too
  (v3.48). On a failed query or a throwing rename, KEEP the entry (never guess/drop); it is
  retried next load. Verified in `tools/sim_leader_names.py` (18 checks).
- Gear lives on **level instances**, NOT root templates. Non-humanoids keep innate
  attacks — equipping would replace them.
- `Osi.Equip(char, item, 1, 0, 1)` — trailing args are HAND args (vanilla offhand uses
  1,0,0): main-hand was forced on everything and body armor failed at Osiris level.
  Bare `Osi.Equip(char, item)` auto-slots (v3.40, verified in-game AC 15/16).
- Raw `ent.Equipment` / `ent.Inventory` components are CLIENT-side — nil on server.
- Auto-equip of added items: `TemplateAddedTo` listener + `Osi.Equip`.
- **Native level panel vs. display label (owner revisited 2026-12-29).** The template-native
  "Level 1" panel is not an encounter/budget level; never "fix" it with `Osi.SetLevel`
  (§2: hard-crash landmine, and it does not rescale fixed stat blocks). The owner-selected
  local patch instead appends the actor's post-spawn `Osi.GetLevel` to the runtime display
  name (`Minotaur [L1]`) via `NativeLevelName` in `Common.lua`. This changes **display text
  only**: not the panel, `LevelOverride`, stats, HP, AC, progressions, or budget. The label
  is recomputed inside `FlavorNameFix`'s existing retry ladder; there a failed/unsettled read
  preserves nonblank existing text and never invents `[L?]` (the helper itself returns the
  original text on failure). `SweepSpawnNames` and
  `RestoreLeaderNames` recompute it on load without duplicating suffixes or overwriting a
  distinct leader name. Offline regression: `tools/sim_native_level_names.py` (real Common
  + Flavor). Obs033 forced waves confirmed 22/22 kit name/level matches; wild/save restore and
  the later leader-race fix still need live revalidation. Do not claim the panel itself changed.
- **Spawn-log `hp` is not live MaxHP under Honour (obs033).** CreatureDB/spawn `hp` is native
  DB/Vitality used for pick/budget logging. Extended Honour stacks packed
  `HEALTHBOOST_HARDCORE` (15% + 1d20) and `CHAOS_HONOUR_BOOST` (15% + 2d20), approximately
  **base × 1.30 + 3d20** with per-mob rolls; all 11 sampled beasts fit that envelope. Never
  infer native level from HP or treat spawn `hp` as a live readback—use `Osi.GetMaxHitpoints`.
  Whether expected Honour HP should feed threat/budget is a separate balance decision.
- **A delayed ordinary namefix can overwrite a newer leader name (obs033).** Spawn paths arm
  `FlavorNameFix` before the caller renames a leader; three live leaders lost their villain
  names when the older +500 ms callback fired. A successful leader rename must invalidate the
  older attempt (unique cancellation token in local fix `3f1ed93`) before the callback touches
  display text or `ChaosLeaderNames`. Offline mutation: 37/39 pre-fix, 39/39 fixed; live
  revalidation is pending a later pak install.

- **A staged item-template `.lsx` that will not convert = the whole item set is missing in
  game** (v3.88). RootTemplates load from `.lsf` only, and `pack_mod.sh` converts staged `.lsx`
  on the way — so a malformed `.lsx` (divine: `Parsing error at or near line N: The 'children'
  start tag … does not match the end tag of 'region'`) silently ships nothing. This happened
  because a generated file was rebuilt by cutting old nodes with `split("</node>")`: an item
  template has nested `<node>` children (GameMaster, OnDestroyActions…), so that cut stops at
  the FIRST child close and leaves the tree open. Cut template nodes with a balanced
  `<node>`-depth walk (`node_span`/`node_spans` in `gen_item_templates.py`), and after
  generating anything there: `python3 -c "import xml.etree.ElementTree as ET; ET.parse(p)"`
  then `./tools/pack_mod.sh mods/chaos-reinforcements` (build only) and check it lists the
  `.lsf`. `gen_item_name_index.py` reads staged templates too, so a broken file also poisons
  the name gate.
- **Stats inheritance: `using "X"` has ONE string, `data "K" "V"` has two** (v3.88). A regex
  like `(data|using|type)\s+"([^"]*)"(?:\s+"([^"]*)")?` leaves the parent entry name in
  group(2) and group(3) = None; storing group(3) blind writes `using = None` and every
  inheritance walk (`real_bonus`, `family_of`, donor resolution) silently stops at the entry
  itself — the tools under-reported inherited boosts for versions without noticing.
  Consequence worth remembering: an entry that only `using`s a vanilla weapon inherits that
  item's `RootTemplate`, so it *prints the ancestor's name* while granting our bonuses — the
  name/rarity gate (v3.85+) exists exactly for this.

- **An empty `DisplayName` on a root template does NOT prove the item prints no name**
  (v3.88.2, so do not gate on it). Vanilla ships item templates with the attribute absent or
  the handle empty — `MAG_Hat_Butler`, `ARM_Robe_1`, `LOOT_GEN_Amulet_Necklace_E_Pearl_B/C`,
  `ARM_Vanity_Circus_Shoes_A` — and the string isn't in the loca either: the only text source
  on this install is `Localization/English.pak → Localization/English/english.loca`
  (30.8 MB, 232,878 entries; `Game/Gustav/GustavX/Shared.pak` carry **no** `.loca`, and the
  gender/`M_to_X` files are 12-byte stubs), and e.g. "Butler Hat" appears nowhere in it. So
  there is a naming path (auto-translation / story name) our RootTemplate+loca index cannot
  see, and `dn == ''` in `tools/item_name_index.json` is not evidence of a blank tooltip —
  a `name-missing` gate built on it fired 23 times and was reverted.
  What IS proven the other way: our own entries get no automatic name — `WPN_Sickle_30` only
  printed "Sickle +1" after `gen_item_templates.py` minted a template + `.loca` handle
  (v3.86/v3.88.1). So: mint names for what we invent, and treat vanilla's blanks as unknown
  until seen in a shop (14 robe rungs + 2 pearl necklaces + 1 boot pair still unconfirmed).

- **SE has NO read API for equipment sets on this build (v3.94/v3.95, obs #011)** — do not build a
  gate on one. Live evidence: `Ext.Stats.GetStats("Equipment"/"EquipmentSet"/"EquipmentSets"/"SpellSet")`
  → C++ `bg3se::lua::stats::FetchStatEntries(): Unknown stats entry type: X` + Lua receives an EMPTY
  table, while `GetStats("Character")` works (it is a real type here). The docs' type list is
  aspirational: only the stats-object types (Spell/Status/Passive/Interrupt/Armor/Weapon/Character/
  Object) exist, and the per-name route is blind too — `Ext.Stats.Get("EQP_Robe")` → nil, so an
  EquipmentSet is not in the stats registry at all. Registration of our packs is therefore
  **unknowable from Lua**: the only witnesses are (a) `divine -a list-package` on the built pak and
  (b) what you see in game. `!chaos_packs` now reports the census failure honestly instead of
  pretending `0/N`.
  Second gotcha in the same call: SE's returned tables may not be walkable by `pairs()`
  (`GetStats("Character")` → pairs threw). Count/sample by INDEX first, `pairs()` only as fallback,
  and log which walk produced the number — "empty table" and "table we cannot read" are different
  diagnoses (that is the obs #009 lesson again).
  ⚠️ v3.99 — **those four `FetchStatEntries()` lines under `!chaos_packtest` are OUR own census**, not
  a game fault, and they made a clean v3.98 run look broken. Since the route is known blind here, the
  give/`!chaos_packtest` path no longer runs it (it calibrates the per-name witness only, which costs
  three quiet `Ext.Stats.Get` calls); the census runs only when forced — `!chaos_packs` — or when
  `Ext.Stats.Get` is missing entirely (another SE build, and the sim's census scenarios). Related
  console noise that is NOT ours: `!chaos_root` walking 34k vanilla templates prints
  `MakePolymorphicRef(): Found template of unknown type 'lightProbe' … proxied as GameObjectTemplate`
  — SE's own proxy, harmless, expect it on every call.
- **What decides whether a pack shows anything on a creature is the EFFECTIVE body resource
  (own or inherited `CharacterVisualResourceID`) — v3.95/v3.96, obs #011**: on a spawn whose
  template inherits `c0807a07-…` (that is where `BASE_Undead_Vampire`, `BASE_Humans` and the
  `Humans_Male_*` faction templates end up), the pack give composes NOTHING —
  our `CHAOS_EQ_Outfit_*` and vanilla `EQP_Leather`/`EQP_Robe`/`EQP_CC_Barbarian` alike. So obs #007's
  "packs compose body art post-spawn" is conditional on a real per-family CVRID (our CHAOST templates
  always set one). Scope in the pool (measured across all six `_merged` lsx files, walking
  `ParentTemplateId`): **507 of 526** entries carry a family body, **13** rode the shared one
  (the vampire has since been minted a body of its own → 12 left), **6** have none — the
  naked-vampire problem is rare, not systemic.
- **`c0807a07-…` is not a "no body" marker — it is `BASE_Humans_Male`'s OWN body resource**
  (v3.100 census; `BASE_Bipedal` carries the same id, plus the props `Brewer` /
  `PUZ_SHA_TrapJunction_Thief`). Inheriting it renders a *human* body that composes partially
  (obs #009's Guard traveller: fine shirt torso, bare legs, bare feet), whereas a CVRID that is not a
  complete character resource renders a floating head. So "rides `c0807a07-…`" ≠ "invisible": before
  minting anything for a human stem, test the garment route first (`!chaos_look <stem> <PACK>` — if
  LOOK BARE arrives dressed, the stem needs nothing). No *male* Guard/Harper/Zhentarim/Aggressive/
  StoneCursed template in vanilla carries its own CVRID, so a donor has to come from a neighbouring
  human stem (`BASE_Humans_Male_Crowd_Guard_A` `d1f4b7e5-…`, `Cine_Humans_Male_Guild_Melee_01`
  `2f4005b0-…`, the `..._Crowd_Citizen_*`/`_Crowd_Rich_A` set), and there is no offline way to rank
  them: the shipped `[PAK]_CharacterVisuals/_merged.lsf` and `[PAK]_Character_Visual_Templates/_merged.lsf`
  are `MaterialPresetBank`s (id → CVRID, Name → owning template, no garments).
- **A CVRID only dresses a mob if it is a COMPLETE NPC body resource — "same family" is not the test
  (v3.97/v3.98, obs #011 #4, labelled ladder on children of `BASE_Undead_Vampire`)**:
  `13f69fca-…` (`Vampire_Spawn_Human_Male`, an NPC that is clothed in the shipped game) +
  `VisualTemplate=""` → **fully clothed**; `bafff507-…` (`Vampire_Spawn_A`'s own body resource) →
  **a floating head in all three shapes** (inherited VisualTemplate / cleared / one level under the
  donor template); Cazador's `9101c480-…` → bare head; our `human_m` body `f70e62b1-…` → torso only.
  So the CVRID must be a resource vanilla dresses a real NPC with; `VisualTemplate=""` neither fixes
  nor breaks it, but it is part of the proven shape. Neither `Vampire` nor `Vampire_Spawn` stats
  carries `Equipment`/`EquipmentSets` (`Shared/.../Character.txt:4240/4264`), so the body resource is
  the only lever — packs cannot dress these bodies at all.
- **Probe spawns land on top of each other: `CreateAtObject` has NO offset parameter**
  (v3.49 signature: TemplateId, Anchor, Temporary, PlaySpawn, SpawnFinishEvent, MatchOrientation).
  Two variants at one anchor overlap until the engine's settle pass pushes them apart, which is what
  made the v3.96 pair report unreadable ("a floating head and then a fully naked vampire" — in
  unknown order, and it poisoned the v3.95 verdict too). Label actors instead:
  `Osi.SetStoryDisplayName(guid, "LOOK <label>")` is session-local and made the next answer exact.
- **Spawning vanilla's own clothed story template is NOT a fix**: `Vampire_Spawn_A`
  (`c8bdda43-…`, own CVRID, inherited VisualTemplate, stats `Vampire_Spawn`, Archetype `beast`)
  rendered a HEAD ONLY through `CreateAtObject` (obs #011). What transfers is its CVRID — but only
  when the CVRID itself is a complete body resource (see above: `bafff507-…` is not).
- **Equipment slots decide whether a pack is visible at all: vanity ≠ Breast (v3.94, obs #010)**.
  `ARM_Camp_Body` / `ARM_Vanity_Body_*` are `data "Slot" "VanityBody"` (+ `VanityBoots`) and
  AC-neutral by design, while every pack proven to change an NPC's look on this install
  (`EQP_Duergar_ScaleMail`, the `EQP_*` bands) uses Breast-slot `_Body` items. So "the pack give
  did nothing" has three causes the log cannot separate: pack not registered, slot not present on
  that body, or that body's art cannot compose garments. A/B across both slot kinds to tell them
  apart (`EQP_Leather`/`EQP_Robe` = Breast, `CHAOS_EQ_Outfit_*` = vanity).
- **Vanilla dresses monsters by CVRID, not by equipment (v3.94)**. `BASE_Undead_Vampire`
  (MapKey `d9f878df-…`, stats `Vampire`, `VisualTemplate` set, **no** `CharacterVisualResourceID`,
  no equipment list) is a bare body by design; the clothed vampires are CHILD templates —
  `Vampire_Spawn_A` (`c8bdda43-…`, own CVRID `bafff507-…`, stats `Vampire_Spawn`),
  `Vampire_Spawn_Male_Cazador`, `Vampire_Spawn_Male_Cazador_Shirt` — each with its own CVRID.
  Different clothes = different CVRID, never a pack give. If pack gives cannot compose on a
  creature body, the template-level route (clothed child template) is how vanilla does it.
- **v3.106: NO vanilla MALE tiefling Guard_* template carries its own CVRID** (obs #015).
  The tiefling donor chain `Tieflings_Male_Asmodeus_Guard_Caster` (`806815fc-…`) →
  `BASE_Tieflings_Male_Asmodeus_Guard` → `BASE_Tieflings_Male_Asmodeus` → `BASE_Tieflings_Male`
  inherits the naked base body `576a9e8f-…`; the ONLY tiefling Guard_* with its own CVRID is
  `Tieflings_Female_Asmodeus_Guard_Ranger` (`d358b064-…`). So the v3.41 RACE_VISUALS harvester
  fell back to PLAYER character-creation bodies for `tiefling_m` (melee/ranged `351d13d4-…` =
  `…_Player_Strong`, caster `a178a41d-…` = `…_Player`) — naked CHAOST tiefling teams with working
  AC + weapons (owner report, wild log group 18). Every other race maps to a clothed Guard body,
  which is why only tieflings were affected. Fix: stamp `d358b064-…` (the female Guard_Ranger
  body — the only armoured tiefling body that exists) for ALL tiefling_m classes; probed live
  first via the `!chaos_look TieflingTeam` ladder (probe-only entry in gen_look_templates.py,
  removed after promotion), owner approved the female silhouette on the male templates.
  Clothed male tiefling bodies that exist but were NOT needed: `Tieflings_Male_Asmodeus_Civilian`
  (`be6f2283-…`), `Tieflings_Male_Mephistopheles_Civilian` (`39c15103-…`), Bhaal cultist robes
  (`72a212aa-…`/`6c83e062-…`/`3c771edf-…`).

- **Obs032: `Osi.GetRace` can return the broad creature type, not the template family
  needed by clothing logic (2026-12-29).** Cambions return `Fiend`, not `Cambion`; existing
  production logs therefore show `equip: LOOK-SKIPPED Fiend` followed by an `ARM_*` item
  fallback (`docs/disposable-text/027-5-lifting-ucl-maxhp-adjustments.log` and
  `016-wild-spawns-inside-ebonlake-grotto-myconid-colon.log`).
  `CLOTHED_RACES.Cambion` was never reached. `creatureOutfit` now also receives the selected
  CreatureDB `entry` and recognizes only the exact cambion/archcambion id/name family before
  using the broad race string. **Never map all `Fiend` to clothing**: Imp and Orthon are the
  negative controls and must keep their vanilla look. The real-`Equip.lua` regression passes
  799/799 and fails exactly 20 intended checks on pre-fix source, but a `LOOK` call is still
  not rendered-proof; the production-route screenshot/readback test remains separate. A raw
  `CreateAtObject` probe bypasses `EquipMob` and cannot reproduce this production path.

## 6. Environment (Proton)

- Windows build under Proton: prefix `compatdata/1086940`, game logs `bin/gold.*.log`,
  profile `…/AppData/Local/Larian Studios/Baldur's Gate 3/`.
- Black-screen hangs during fights = Proton/Vulkan swapchain thrash from rapid
  alt-tabbing (13x "0x0 extent → offscreen" in gold log, zero mod errors — logs were kept in
  `game-logs/`, removed from HEAD 2026-12-26; git history has them), NOT the mod. Owner PERM fix: **Borderless window** instead of Full
  screen.
- ⚠️ v3.48.2: loading a save made AT CAMP fires NO `TeleportedToCamp` — the camp event
  pair only fires on real enter/leave transitions. To know "at camp" right after load,
  persist the flag in a ModVar (`Ext.Vars.RegisterModVariable`, savegame-persistent) and
  restore it on `SessionLoaded`; don't rely on the events alone across a load.
- ⚠️ v3.48.3: NEVER spawn mobs from `*_Player_*` root templates (`S_Player_*`,
  `*_Player_Trailer_*`, `*_Player_Dev_*`) — the spawned character is player-flagged and
  the engine can add it to the party (a lvl1 commoner joined mid recruit-dialog), and
  player templates carry LevelOverride 1. Guard at the pool gate (`passesGate` rejects
  any id containing `_Player_`); `pr = true` in CreatureDB means "player RACE", not a
  safe spawn template.
- ⚠️ v3.48.4: a spawned mob's `DisplayName` component is NOT reliably present 500ms
  after `CreateAtObject` (settle window) — a single-shot name check silently no-ops and
  the mob can render "Not Found" (unresolved template loca) forever. Use a retry ladder,
  and remember spawn names in a savegame ModVar so a SessionLoaded sweep can re-fix mobs
  that persisted through a save. **The old parenthetical claim that their `CHAOS_Spawn` tag
  survives is DISPROVEN by OBS034; use SpawnNames/registry evidence, not that tag.**

## 7. Team templates (CHAOS_TEAMS / CHAOST ids)

- ⚠️ obs #018 (nemesis MVP): the CHAOS_TEAMS matrix assigns each donor a **FIXED
  sex per list** — it is NOT a race × gender cross product (`fighter_brute` L1
  carries `human_m`, `elf_f`, `halfelf_m`, `halfling_m`, `dwarf_f`,
  `tiefling_m`, `gith_m`, `goblin_m/f`, `halforc_m/f`). Rolling race and gender
  **independently** produces combinations no ladder contains (`barb_brute elf_m`,
  `ranger tiefling_f`) and such members can never spawn. Always roll a combo
  parsed from the build's own template ids (Nemesis.lua `buildCombos`); for
  pre-existing bad ledger entries, `entryForMember` substitutes any same-build
  template (`subst` flag, logged at spawn).
- ⚠️ obs #018/#018-2: a freshly created actor (`CreateAtObject`) reads **HP = -1
  until it settles** (~1 s) — treat non-positive HP readings as "not ready",
  never as a real value. `Osi.GetHitPoints` resolves inside the mod at any
  casing (the SE lua console's symbol check is case-sensitive — 'GetHitpoints'
  — but in-mod lookups work; PROVEN 32 -> 1 damage). A `Died` Osiris listener
  — registered at runtime OR at file load — **never fired for our _Temporary
  spawns** (obs #018-2: bodies died and +20 XP was awarded, but no listener
  ran; MMM's pre-placed NPCs do respond to Died). Nemesis therefore drives
  the death chain with a shared **IsDead poll** (500 ms realtime) over an
  armed registry; the load-time Died listener is kept only as backup.

- ⚠️ **Every persistent ledger name must be registered in BOTH bootstraps before
  save deserialization.** v3.117 used `ChaosNemesisTrigger` without registering
  it (or its fallback `ChaosUL_NemesisTrigger`); in-session writes looked normal,
  but obs #018-12..14 showed fresh budget rolls after each load. Register the mod
  variable in `BootstrapServer.lua` + `BootstrapClient.lua`, and register/map the
  fallback user variable on both sides; `tools/sim_bootstrap_vars.py` is the
  regression gate (pre-fix 4/12, post-fix 12/12).

## 8. Runtime reads (XP/HP on this SE build)

- ⚠️ obs #018-2 (phase-2 XP probe SOLVED): ALL Osiris XP getters are absent
  (`GetExperience`, `GetXP`, `GetExplorationExperience`, `GetCurrentExperience`,
  `GetExperiencePoints`, `GetTotalExperience`), but
  `Ext.Entity.Get(host).Experience` is a readable component with fields
  **`TotalExperience`, `CurrentLevelExperience`, `NextLevelExperience`**
  (+ `field_28`). A mob kill granted +20 XP and `TotalExperience` reflected it
  immediately (GUI 20/26 to level 2 on the owner's modded curve). Obs #054
  later proved the semantics: **Current = XP inside the level, Total = cumulative
  XP, Next mirrors Total and is NOT the requirement**. Nemesis now reads the
  effective `LevelN` requirement and cumulative base through
  `Ext.Stats.GetStatsManager().ExtraData` (guarded `Ext.Stats.ExtraData`
  fallback), with no file parsing; level/total mismatch fails closed. See §23.
  **Obs061 confirmed the pending-level-up exception:** at host level 7 the live values were
  `Total=25354`, `Current=1628`, cumulative Level1…6 base `16526`, and `Level7=7200`, so
  `Total = base + Level7 + Current` exactly. While the level-up is unconfirmed, `Osi.GetLevel`
  remains 7 and Total includes the completed level requirement plus overflow; this is valid
  engine state, not corrupt XP. After the owner confirmed level 8, the gate recovered at
  `1628 / Level8 9600 = 16.958%` (log displays 17.0%). Keep fail-closed pacing but diagnose this
  case as `level-up pending`, not `XP progress unreadable`; allowing spawns before confirmation
  would be a separate owner pacing decision. Evidence: `061-2-clothing-5.log` (+00:06:12 →
  +00:06:27).
  (`ExperienceComponent`/`StatsComponent` are NOT valid EntityProxy
  component names — use `Experience`.)
- ⚠️ **Obs031 exact entity read paths (2026-12-29):** for a runtime character GUID,
  `Ext.Entity.Get(guid):GetComponent("OriginalTemplate").OriginalTemplate` is the exact
  root-template MapKey (with `TemplateType="RootTemplate"`); `Data.StatsId` and
  `EocLevel.Level` independently identify the stats entry and entity level. Actual
  spell identity is under `GetComponent("SpellBook").Spells` → `spell.Id.Prototype`;
  `GetComponent("ActionResources").Resources` maps resource UUIDs to entry arrays whose
  `Level`, `Amount` and `MaxAmount` are readable. Wrap component/entry reads in `pcall`,
  use `type(x)`/truthiness rather than SE-object `== nil`, and do not retain entity or
  component references beyond the console call. Use this entity component for character
  roots; the existing `Osi.GetTemplate` gear helper is an item-template query. This
  removed the offline candidate ambiguity. Probe/evidence:
  `docs/disposable-text/031-2-readback.lua`, `031-3-console.txt`,
  `031-4-readback.lua`, `031-4-console.txt`.

## 9. Agent sandbox filesystem (2026-12-26)

- The agent shell/file tools run in a bubblewrap sandbox: root is tmpfs and only
  selected host paths are bind-mounted from the host disk. Observed rw mounts: this
  repo (`~/src/games/games-bg3-mod`; formerly `Data/Public`), `~/.local/share/Steam`,
  `~/Documents/mods/bg3-new/bg3-vanilla-data`, and a few dotfiles (`.gitconfig`, `.vibe`,
  `.config/gh`, ...); most of `~` is
  mounted **ro**; `~/Documents` (except that one subdir) and `/tmp` are not mounted.
- Consequence: writes outside the rw mounts land in sandbox tmpfs — invisible to the
  host and lost when the sandbox is recreated. This bit the v3 review workflow
  (flags/diffs written to `~/Documents/mods/bg3-new/` never reached the owner).
- `~` expands to `/home/martin` inside the sandbox too — `~` vs full path makes NO
  difference (tested: same device, inode, content).
- Rule: durable artifacts live INSIDE the repo (tracked, or gitignored local dirs:
  `bg3-vanilla-data/`, `variant-review/`, `docs/disposable-text/`). Git state is
  shared both ways — agent commits move the host's **current branch** directly.

## 10. Pak meta.lsx serialization (2026-12-26 — cost us the v4.0 release)

- ⚠️ A mod pak whose meta.lsx the game can't parse is **invisible in the Mods
  menu** (not "shown with an error" — just absent), its Lua never runs (no mod
  log), and BG3 drops its modsettings entry on the next rewrite. Symptom
  checklist: pak present in Mods/ + no fresh `ChaosReinforcements.log` + SE
  runtime log listing no mods.
- The `Dependencies` → `ModuleShortDesc` block in a **pak** meta.lsx must NOT
  use the profile modsettings.lsx serialization. `UUID type="guid"` plus an
  extra `PublishHandle type="uint64"` attribute (copied from modsettings.lsx
  style) made our v4.0 paks invisible; the working v3.127 pak differed ONLY in
  this block (`git diff v3.127-qa..HEAD -- mods/` proved nothing else changed).
  Proven-working pak metas (ManyMoreMonsters, EncountersOverhaul — both in SE
  runtime logs) use: Folder/MD5/Name as `LSWString` (or `FixedString`),
  `UUID type="FixedString"`, `Version64 type="int64"`, and **no PublishHandle**.
- Pak filename ≠ mod Folder is FINE (`Goon's Library.pak` vs Folder
  `Goon's_Library`, proven loaded) — don't chase pak renames for visibility
  bugs. Our other meta quirks (LSString Name, int32 Type, no BOM, LF endings)
  are tolerated — the v3.127 pak had them and worked.
- Verify meta changes against real pak metas extracted with
  `divine -a extract-package -x "Mods/*/meta.lsx"` from known-working mods
  before shipping. lslib parses leniently (a successful divine round-trip
  proves nothing about the game's stricter parser) — the only real test is
  in-game.

## 11. Stats inside a mod pak must live under the mod's OWN module folder (2026-12-26 — cost us the v4.0.x Extended stats)

- ⚠️ **Layer-pathed stats trees inside a mod pak are IGNORED by the game.**
  v4.0/v4.0.1 Extended emitted `Public/Gustav/Stats/...`, `Public/Shared/Stats/...`
  etc. — the pak loaded (meta fixed, Lua ran, mobs spawned) but applied **zero**
  stats overrides (XP stayed vanilla 300/level). Pak sweep of the profile: every
  working mod ships stats ONLY under its own module Folder; ours was the only
  pak with layer-pathed stats. Loose `Data/Public/<Layer>/...` files were a different
  channel (they overrode per layer) until the repo moved out on 2026-12-27; that channel
  no longer exists locally — see §12 (historical).
- **Proven routes from the own module folder** (`Public/<Folder>/Stats/Generated/...`):
  entry redefinition with **vanilla OR invented file names** (controlled Greataxe probe
  below), key override (d20initiative ships `key "InitiativeDie","20"` in its own
  Data.txt over vanilla's 4), invented names for additions (ManyMoreMonsters'
  "MMM Character.txt" and our `CHAOS_*.txt`), and **custom/new TreasureTable.txt tables
  from a pak** (observation 021: custom `FOR_Random_Ring` and `ST_ClothArmor_Shoes`
  generated real items from the Extended pak through raw-console `Osi.GenerateTreasure`
  after relocation). **Redefining an existing vanilla treasure table is also PROVEN**
  (observation 022: a temporary guaranteed Danthelon probe generated 85 items, including
  a unique blue/Rare +2 Charisma custom ring). That probe changed only Danthelon's roll
  from `0,65;1,1` to `1,1`. Observation 023 later loaded the exact approved build and
  produced two valid probable misses with guaranteed non-ring output but no custom ring;
  that is not positive low-percent or rate proof. Observation 024 then proved an actual
  vendor-stock route: after controlled depletion/reset, Arron's `DEN_Entrance_Trade`
  generated a new custom `FOR_Random_Ring_Con_2` ring with its exact tooltip. This proves
  that vendor parent route and temporary guaranteed override, not Danthelon/LOW wiring
  or the approved rate. Binary encounter wiring and other vendor routes remain
  unverified; see §14.
- **Build-only pak preservation requires `--out`** (2026-12-29). `tools/pack_mod.sh`
  without `--out` creates the pak in a temporary stage and deletes that stage on exit;
  it does NOT refresh `build/paks/` and does not install unless `--install` is given.
  Preserve a candidate with `--out build/<evidence-dir>` and extract/hash that exact
  artifact — an older same-named file in `build/paks/` or the profile is not the build
  you just made. `pak-switch.sh` remains the separate install/swap route.
- ⚠️ **Redefinition blocks must be complete — Greataxe A/C/D probe, 2026-12-27 (obs #019).**
  Core baseline on a new Barbarian: `WPN_Greataxe` = **1d12 / Slashing / Weight 3.15**.
  Probe A (invented `ZZ_OverrideProbe.txt`, minimal block, Damage → 2d12) **did override**
  the entry, but omitted fields reset: **Bludgeon / Weight 1 / no special actions**. Probe C
  (same invented filename, complete current-vanilla block, only Damage → 2d12) preserved
  **Slashing / 3.15 / prepare-lacerate-cleave**. Probe D (original `Weapon.txt`, same
  complete block) matched C exactly. B (original + minimal) was not run. Fresh mod log and
  live modsettings UUID were verified after every arm. **Rule:** invented filenames work for
  overrides, but never rely on omitted fields inheriting from the old entry — copy the complete
  current-vanilla block and edit it deliberately; clear a field explicitly with `data "K" ""`.
- **Layer precedence when merging the four repo layer dirs (formerly Data/Public)
  into one module file** (generator v2, `tools/build_variant_stats.py`): later layer wins a
  (kind, name) conflict. `SharedDev > Shared` confirmed in-game (MaxXPLevel
  50 vs 5; SavageAttacker's complete SharedDev version is the live one).
  `GustavDev > Gustav` follows the module dependency chain (patch-8 base module
  is **GustavX**, which depends on GustavDev, which depends on Gustav; Shared and
  SharedDev have no deps but both load). Cross-family order is unexercised —
  zero changed collisions exist between the Shared and Gustav families, and
  unchanged collisions are safe to omit (both sides equal their own vanilla, so
  vanilla's own layered resolution reproduces local behavior).
- Generator v2 semantics: winner's manifest decision applies; unlisted winners
  compare against their own layer's vanilla (identical → omit; differs →
  Extended only; absent → entries in baseline ffdc1a0 are LEGACY, excluded from
  both per owner ruling; absent tables ship Extended per the unlisted-table ruling).
  `ST_ArmorShield` is now explicitly `extended` after its full vendor route was reviewed.
  Treasure tables are atomic (whole-table verbatim); subtable manifest lines are ignored
  (names repeat up to 699×/file). XPData-67/-80/-FAST.txt are repo-only test curves
  (setXPMode.sh hardlinks) and are skipped by the generator; XPData.txt supplies the curve.
- ⚠️ **Treasure line-set comparison is not a complete review oracle (2026-12-27).**
  The generator still compares payload line SETS: comment-only edits can ship as
  changes, while order/duplicate-count edits can be omitted (`PLA_ZhentarimTrader_Extra`
  changes three `"-1"` headers to `"1,1"` but is set-identical). The owner chose `skip`
  for PLA: vanilla forced drops remain. Larian semantics are `"-1"` = forced one,
  ignoring level restrictions; `"1,1"` = normal guaranteed one, subject to restrictions.
  `variant_review.py diffs` now uses atomic tables plus ordered active lines and labels
  comment-only, set-hidden, winner, and masked sections; emission is unchanged. The
  unlisted report excludes listed and set-hidden tables, so it is not the full review
  inventory (0 unlisted and 0 open decisions; original queue closed, after the
  SharedDev/ring/WLD/shield/weapon/special/gold-valuables batches, shoes/boots
  reaffirmation, clothes coverage, necklace/ring ruling, four cloth-armor keeps,
  ring-trader stock, batch-081 supplies/automaton/book skips, batch-082 exploration
  decisions, batch-083 goblin-corpse keeps, batch-084 tutorial-loot keeps, batch-085
  guaranteed-drop skips, batch-086 Druid-treasure skips, batch-087 TrueSoul-treasure
  skips, batch-088's Harpy corpse skip plus Nest/HiddenChest keeps, batch-089's two
  Myconid reward skips, batch-090's nine exact early-forced skips, batch-091's eight
  exact UND-forced skips, batch-092's nine graph-proven early-T_ skips, batch-093's 11
  graph-proven UND-T_ skips, batch-094's five strict vanilla-subset skips, and
  batch-095's six owner-reviewed central-route Extended keeps, and batch-096's nine
  owner-reviewed post-import subset skips, and batch-097's six owner-reviewed superset
  Extended keeps, batch-098's owner-approved butler-hat skip, batch-099's four
  owner-reviewed mixed ring/clothes skips, batch-100's owner-reviewed weaponsmith
  Extended keep, batch-101's five owner-approved mixed-table skips, batch-102's seven set-C skips,
  and batch-103's final four set-D skips). The original 200-row queue is closed; new/unlisted
  blocks still require explicit curation and enforced build gating.
  Global-vanilla notes use the audit's whole extract
  (including Honour) and are not load-order proof. `validate_treasure.py` checks repo ∪ vanilla
  names, not the variant; run `validate_staged_treasure.py <staged-Public>` after skip
  batches. Warnings require the same table/ref pair in vanilla; new-table or new-ref
  collisions are errors. Current Extended: **82 tables / 636 refs / 0 variant-only
  errors / 0 already-vanilla warnings**. Removing `ST_ArmorShield` in a current-stage
  copy still produces 2 errors; the two SharedDev supply tables are identical to vanilla
  Shared and their removal mutations produce 0 errors.
- ⚠️ **Verbatim-fragment gluing bug (fixed in v2)**: preamble lines are collected
  from throughout a source file and re-emitted at the top, so a source line
  without a trailing newline (only possible for a file's final line) fused with
  the next emitted line — this silently dropped XPData's `Level1` key into a
  comment (`// END - ORIGkey "Level1","26"`). `emit_text()` now guarantees every
  emitted line is newline-terminated; always round-trip re-parse generated files.
- The generator needs the live repo's `.git` (baseline legacy check via
  `git show ffdc1a0:<rel>`) — run it from the repo, not a git-archive copy. Its
  `<Layer>2` fallback is legacy tolerance only; `local-datamode.sh` is obsolete.

## 12. Loose stats file loading — PRE-RELOCATION HISTORY (probes 2026-12-26)

> **Historical only:** the repo moved out of `Data/Public` on 2026-12-27. No loose layer
> directory exists now, and `tools/probe-loose-loading.sh` is disabled/obsolete. Repo `.txt`
> files are generator input, not live game files. The probe results below are kept because
> they explain the old full-file shadowing problem; do not use them as current load rules.

Verified with XP-key probes on fresh level-1 characters (legacy script:
`tools/probe-loose-loading.sh` — backs up + restores `Shared/.../XPData.txt`, moves our
pak aside; game must be closed between steps). Model for stats `.txt` under
`Data/Public/<Layer>/Stats/`:

1. **Invented-name loose files DO load** (probe C: `ZZZ_PROBE.txt` with
   `key "Level1","7777"` → fresh character needed 7777 XP for level 2). They are read
   **first**. The old AGENTS.md landmine ("invented names under Data/Public are NOT
   loaded") is **wrong for stats .txt** — corrected there.
2. **Pak-listed files read afterwards, through the VFS**: if a loose file exists at the
   same path, its content is read *instead of* the pak's — **same-path shadowing,
   file-level** (probe B: a key-less loose `XPData.txt` → the pak's `Level1=300` was
   never parsed; the observed 25 came from the invented-name `XPData-FAST/-67.txt`
   curve variants, the only other `Level1=25` sources in the entire setup).
3. **Later reads win** per key/entry name in the global registry (probe A: with no loose
   file shadowing the path, the pak's 300 overrode the invented-name file's 7777).
4. Mod paks load after the base game (v4.0.2 pak overrode vanilla XP/cap in-game); layer
   order applies within the base pass (SharedDev > Shared, confirmed via MaxXPLevel).

Consequences:
- **Deleting entries from a loose file at a vanilla path removes them from the game**
  (no fallback to the pak). Cleanup = re-sync files to current vanilla + intentional
  edits, or go pak-only. **Never sparsify loose files by deletion.**
- Invented-name files can **add** new entries/keys but **lose ties** to pak-listed files
  (they read first) — they cannot override existing vanilla content. Vanilla-name loose
  files beat invented-name files (read later, via the pak-listed pass).
- **Any stray `.txt` in a layer's Stats dir loaded.** Backups and test curves had to stay out of
  `Data/Public/<Layer>/Stats/` — the `XPData-67/-80/-FAST.txt` curve variants were live in
  normal play (mostly overridden by the real `XPData.txt`, which read later; any key
  unique to a variant still applied). Post-relocation these files are generator input only,
  and the generator explicitly skips the three variant curves.

## 13. Mod-loading diagnostics: visible in the Mods menu ≠ loaded (2026-12-27)

- The BG3 mod list **resets silently** (crash, pak removed while enabled, mod removal):
  `PlayerProfiles/Public/modsettings.lsx` ends up listing only the base module (GustavX)
  and NO mods are enabled — even though every pak still sits in `Mods/` and shows in the
  Mods menu. A pak being present/visible in the menu says nothing about whether it loads.
- **Verify a mod actually loaded via witnesses, not the menu:** (1) the mod's own log —
  `Script Extender/ChaosReinforcements.log` gets a fresh timestamp at session start when
  Lua runs (a stale timestamp = never loaded); (2) `Script Extender Logs/Extender Runtime
  *.log` per launch; (3) a `ModuleShortDesc` entry for the mod UUID in
  `PlayerProfiles/Public/modsettings.lsx` (the LIVE file — the profile-root
  `modsettings.lsx` is a stale 2024 artifact); and (4) the **full ordered Folder+UUID
  module list** against a known-good backup, not just the one mod being tested. The
  Chaos log can be replaced on a save reload, so preserve each required witness before
  the next reload. Fix =
  restore the exact known-good modsettings/module set + full game restart; **do not
  blindly Enable all**, because inactive paks may be present (`ModFixer.pak` in
  observation 024). Mod-list changes do not apply mid-session.
- Same-UUID variant swaps (Core/Extended/Dev paks) are safe file-wise, but after any
  swap expect the reset above and re-check the witnesses before concluding "the pak
  applies no stats" (cost a false bug report on the dev variant, 2026-12-27).

## 14. GenerateTreasure probe harness & treasure boundaries (obs 021–025, 2026-12-27)

- Raw console Lua without `!` runs in the **client** VM. `Osi.GenerateTreasure(
  inventoryHolder, tableID, level, finder)` worked there and generated real items from
  custom own-module pak tables. Observation 021 used new custom tables; observation 022
  then proved an existing-vanilla redefinition with a temporary guaranteed Danthelon ring.
  Argument 3 is the effective **treasure level**, independent of character level: level-7
  characters produced the predicted explicit-level 5/8/13/14 bands. Never use
  `Osi.SetLevel` for this; it historically hard-crashed bg3.exe.
- Observation 022's probe-only pak (SHA256 `7c847ed7…`) differed from the approved build
  only by Danthelon `0,65;1,1` → `1,1`; the other 174 tables were identical. One roll
  generated 85 items, including a unique blue/Rare +2 Charisma ring and 3 Revivify scrolls.
  The custom ring is decisive; Revivify is secondary because vanilla fallback has it too.
  Source was restored before installation and the exact Core profile was restored afterward.
- Observation 023 loaded the exact approved Extended artifact (SHA256 `2d380d91…`) and
  passed the fresh-log/runtime/modsettings/`!chaos_root` 1958 load gate. At explicit level
  7, Danthelon produced 85 items including 3 trap-disarm kits but no ring; after a clean
  reload, LOW produced normal gold/gems/jewels only. **Guaranteed non-ring output is the
  execution control:** control output + no ring = valid probable miss; zero output =
  suppressed/failed call, not a trial. Danthelon's +1 Charisma necklace is a separate
  clothing route. Two misses give no positive low-percent witness or rate measurement;
  vendor phase was not performed. Later reloads without documented fresh calls/controls
  were not counted. The exact Core profile was restored afterward.
- Observation 024 proved **actual vendor stock**, not just raw generation. Arron's
  placed template uses `DEN_Entrance_Trade`; a temporary complete atomic parent override
  added one guaranteed `T_FOR_Random_Ring` roll. Initial custom stock was baseline only.
  On a disposable level-7 save, the owner bought one Revivify scroll and the one custom
  Amethyst ring (3→2 and 1→0), saved, took one long rest, saved/reloaded, and verified
  purchase persistence. Controls regenerated (Revivify 3, torches 2), and a **new Dark
  Ring — Rare, Constitution +2, Proficiency in Constitution Saving Throws — matched
  `FOR_Random_Ring_Con_2` exactly**. The six-variant pool makes the changed ability
  valid and rules out simple rollback of the bought Cha ring. This proves Arron's live
  vendor route and temporary parent override, plus a working reset route in that save;
  it does not prove initial stock origin, Danthelon/LOW wiring, approved `0,65;1,1`
  behavior, or a rate. Initial vendor stock can persist across pak swaps, so depletion,
  a guaranteed control, and purchase-persistence checks are required for attribution.
  The full active Folder+UUID module set matched backup; other mods remain outside the
  offline attribution graph. Exact Core was restored afterward.
- Observation 025 isolated Arron's remaining necklace chain. The temporary pak omitted
  only packaged `ST_DEN_Trader_Ranged_Arrows`; the mod-wins graph then had no Arron
  all-clothes route. On a level-7 disposable save, the initial `ARM_Zeth_DEX_Necklace_1`
  was bought 1→0 with one Revivify 3→2, and a reload proved those depletions persisted.
  One full long rest regenerated all controls (Revivify 3 / torches 2 / tools 4 / kits 5)
  and produced a new **Bronze Pendant — Uncommon, Constitution +1 — matching
  `ARM_Zeth_CON_Necklace_1` exactly**, different from the depleted item. This proves the
  remaining `DEN_Entrance_Trade` → armor → magic-armor → necklace-wrapper →
  `ST_ClothArmor_Necklace` chain is live and sufficient at level 7. It does not prove
  approved-build all-clothes behavior/contribution, Danthelon/LOW wiring, initial-stock
  origin, or a rate. Exact Core was restored afterward.
- **Vendor-stock attribution harness (observations 024–025):** initial stock is baseline
  only. Deplete every custom/ambiguous target wearable, save/reload and prove depletion
  persisted, then use one documented reset with a guaranteed regeneration control.
  **Never sell or make undocumented transactions:** sold items re-enter vendor stock and
  can mimic regeneration; log every permitted depletion purchase. Record full
  name/rarity/all boosts/description and compare the candidate with every current-vanilla
  stat sharing its root GUID, resolving effective `using`-chain rarity/boosts. Name and
  description alone can be shared with vanilla; identical or unresolved collisions are
  ambiguous, not positive. Require the exact artifact hash, fresh logs/`!chaos_root`, and
  the full **ordered** active Folder+UUID module list. A positive proves only the route
  left live by that probe, never an unmeasured probability.
- Repeated raw calls in one session were suppressed per **inventory recipient**: A→A
  produced a ring, A→B produced no second ring on A, and B→A produced a ring on B.
  Changing finder alone did not unlock A; a fresh recipient or clean reload did, and
  reusing the finder worked. This is a raw-probe-route observation, **not** normal
  chest/corpse/vendor loot semantics. Calls may print no output; the inventory change
  is the witness. Raw client calls do not appear in the server ChaosReinforcements.log.
- Overlapping guaranteed subtables rolled independently in two live probes:
  `ST_ClothArmor_Shoes` at explicit level 8 produced one green/+1 and one blue/+2 pair;
  `Clothes_Magic_Random` at explicit level 14 produced one SL7+ pool item plus one SL14+
  blue/+2 necklace. The owner chose to **keep this multi-item behavior for this PR**.
  Boots level 8 and `ST_ClothArmor` levels 4/7/9/12/22+ were not individually probed.
  Actual binary encounter wiring and other vendor routes remain unverified; Arron's
  guaranteed parent route is proven by observation 024 and its remaining necklace chain
  by observation 025.
- **CreatureDB entries without an `lvl` tag are NOT "unknown level" — they are entries
  the builder computed as native level 1** (394/526 as of v4.4; `tools/build_creature_db.py`
  emits `lvl` only when level > 1, from stats `Level` walked through the `using` chain or
  the root-template `LevelOverride`, whichever is higher). Consequence: pick-time level
  gates (`passesGate`) cannot see their real level — both the jitter check and the v4.1
  "no lvl>=5 vs host<5" rule are guarded by `if e.lvl`, so untagged entries bypass them.
  v4.4 holds untagged entries to the lvl-3 native-power ceiling `GATES[min(host,3)]`
  while host<5, and the **post-spawn real-level backstop is the actual enforcement**:
  every production `Osi.CreateAtObject` path must read back `Osi.GetLevel` and
  ladder-delete (`ScheduleOverlevelDelete`) before registering the mob — Chaos.lua
  `spawnCreature`, Wild.lua `spawnWildMob`, and (added v4.4) Nemesis.lua `spawnParty`.
  A beta-reported "lvl6 Shadow Mastiff Alpha vs a lvl4 party" is exactly this class;
  note it may also simply have been a vanilla act-3 mob (Despawn All only touches
  registered guids — check the log before blaming the gate).
- **Variants share byte-identical Lua** — `pack_mod.sh --variant` swaps only the stats
  tree. Per-variant Lua behavior reads the `CHAOS_VARIANT` global stamped into
  `Shared/ChaosVariant.lua` (workspace default `"dev"`, nil fails open; the build
  overwrites the staged copy only and hard-fails without it). First consumer: nemesis
  is dev-only since v4.4. Details: docs/dual-release-plan.md §8.
- **Visual evidence has two scopes (visual chain audit, 2026-12-29):** `root <MapKey>`
  observations apply to THAT exact root only; `cvrid <visual-id>` records are
  donor-level — they can explain an offline index gap (`index-gap-explained`) but never
  prove composition on another root/race/gender or promote a probe.
  `unresolved-offline-cvrid` means ABSENT FROM THE SUPPLIED INDEXES, not confirmed
  broken; expand/verify the current CharacterVisuals extraction before treating those
  rows as defects. Tool: `tools/visual_chain_audit.py` (read-only, reports only),
  evidence `tools/visual_evidence.txt`, rules + baseline `docs/visual-chain-audit.md`.
- **Inherited `VisualTemplate=""` does NOT sever deeper CVRID art (2026-12-29):** only
  an OWN empty VisualTemplate + no own CVRID is the proven invisible/artless drop rule.
  Vanilla female-Guild roots (`Humans_Female_Guild_Melee` `827aae38-…`,
  `Humans_Female_Guild_Ranger` `d3378977-…`, `Elves_Female_High_Guild_Caster`
  `0f2f33d3-…`, `Dwarves_Female_Hill_Guild_Melee` `aeae5751-…`,
  `HalfElves_Female_High_Guild_Melee` `03f29f32-…`) clear VisualTemplate at
  `BASE_*_Female_Guild` (e.g. `d384171e-…`) yet render body art from the deeper generic
  `BASE_Humans_Female` CVRID `08bd8ca8-…` — the same generic ID obs031 observed as a
  NAKED BUT VISIBLE female. Do not flag inherited-clear roots as invisible; they belong
  to composition review and tie directly into the obs030 female-clothing investigation.
- **CharacterVisualBank coverage extends far beyond `Content/[PAK]_CharacterVisuals`
  (expanded index, 2026-12-29):** production CVRIDs also live in `Creature_Presets`,
  `Character_Presets`, creature body/head banks, crowds, and key-art banks. The approved
  public `_merged.lsf` build converted **130 banks into 7 layers**; canonical + resume
  outputs were byte-identical with 130/130 strong-sidecar reuse. Only the actual Divine
  shape `region → CharacterVisualBank node → children → direct Resource` counts; ASCII
  GUID/marker presence and MaterialPresetBank entries are not definitions. Builder:
  `tools/expand_visual_index.py`; default index `build/visual-index-expansion/current/`.
- **An EquipmentRaces mapping remains composition-relevant even when a CharacterVisualBank
  entry exists (2026-12-29):** generic Human/Dwarf IDs resolve to `HUM_F_Body_A` /
  `DWR_M_Body_A` with only `Head` and `ShowEquipmentVisuals=False`. Do not reclassify
  them as proof of clothing, and do not let derived `live-dressed` bypass composition
  review. Six residual index-gap IDs also occur as portrait/icon identifiers; that is
  not evidence of a body-bank definition or of a broken spawn.
- **World-entity enumeration APIs are LIVE-PROVEN on the server (OBS034, 2026-12-30;
  installed Extended `e4d7a816…`).** The old categorical “no iterator” claim came from the
  abbreviated v30 vendored API. `!chaos_identityprobe [radius]` ran as a registered server
  command: `GetAllEntities`, `GetAllEntitiesWithComponent`, `GetAllEntitiesWithUuid`,
  `GetEntitiesAroundPosition`, `HandleToUuid`/`UuidToHandle`,
  `Ext.Vars.GetEntitiesWithVariable`, and `Ext.Timer.ClockEpoch` all answered `type=function`.
  `HandleToUuid` resolved all 1,521 initial ServerCharacter handles and all 75 around-position
  handles; nine production spawns raised the global scan to 1,530 (+9). The UUID-map scan hit
  its intentional 5,000 cap. A radius-30 around-scan missed a group ~65m away as expected.
  `!chaos_log` simultaneously proved the registry/ledger union and live HP/status/gear reads
  on all nine. This does **not** prove tagged-orphan coverage or justify automatic despawn.
- **⚠️ `CHAOS_Spawn` is currently a BROKEN ownership tag (OBS034, 2026-12-30).** The positive
  registry GUID and all nine living records returned `Osi.IsTagged = nil`; the paladin's real
  `TagComponent` contained 13 UUID tags but no `CHAOS_Spawn`. Two arguments are the valid
  `IsTagged` arity—three fails explicitly. A known vanilla GUARD tag returned 1 in both full
  `NAME_GUID` and raw-UUID forms; valid negative controls return 0. Vanilla root-template
  `Tags` are `type="guid"`, while our current `CHAOS_TAG = "CHAOS_Spawn"` has no GUID suffix.
  A raw client-console `SetTag` of GUID-suffixed candidate
  `CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3` had no effect (client VM, inconclusive).
  **Live server proof (OBS035, 2026-12-30, installed `bd841a2`):** on a living, registered,
  non-host, out-of-combat spawn, `Osi.SetTag(guid, candidate)` executed with no Lua error
  (nil returns = normal Osiris CALL shape) but the `TagComponent` was identical at four
  readbacks (post-set immediate, post-clear immediate, +500ms, +2s): same 12 raw-UUID tags,
  candidate absent → `set=no`. This rules out combat/context and async settle lag.
  `IsTagged` returned **nil** (not 0) for the candidate in both full and raw forms at every
  phase; combined with the OBS034 controls (vanilla GUARD = 1, valid negatives = 0) the
  working semantics are **nil = tag name unknown to the engine, 0 = known-but-absent,
  1 = present**. Leading hypothesis: tags must be defined in content and runtime `SetTag`
  cannot mint unknown names (alternatives: Osiris-side store split, or `Osi.SetTag` absent and
  resolving to a no-op object — the vendored API warns any `Osi` key returns an object and
  resolution happens at call time by arity).
- **⚠️ Tag channel FULLY CHARACTERIZED live (OBS036, 2026-12-30, installed `e5483bc`
  `!chaos_tagprobe2`, target Tiefling Cleric [L6], out of combat):** (1) **`Osi.SetTag` exists
  with exactly a 2-parameter overload** — 1-arg and 3-arg calls error explicitly ("No function
  named 'SetTag' exists that can be called with N parameters."), every 2-arg call executes
  (H3 dead). (2) **Engine-known tag names ARE accepted**: writing AVATAR flipped `IsTagged`
  0→1 IMMEDIATELY (full and raw forms). (3) **Unknown/invented names are silently refused**:
  the `CHAOS_Spawn_7dbec34c-…` candidate stayed `IsTagged=nil` and never entered the component
  at any readback incl. +2s (H1 confirmed for unknown names). (4) **NEW: the `TagComponent`
  syncs ASYNCHRONOUSLY from the Osiris tag DB** — the component gained the AVATAR raw UUID
  only between the immediate readback and +500ms (scan 10→11, shape=raw), and `ClearTag`
  removed it by +2s with the same lag; the component normalizes storage to raw UUID even when
  the full `NAME_GUID` form was written. **Immediate component readbacks are unreliable
  witnesses for tag writes** — use delayed readbacks or `IsTagged`. (5) The v2 safety design
  proved itself live: `knownTouched` skipped the initial known clears (tag not yet observed),
  the +500ms watcher caught the late-landing tag, the bounded retry cleared it, final
  `known-clear=CLEARED`, no residual. Caveat: the v2 RESULT line's `known-set=no` is computed
  from immediate readbacks only — a conservative false negative; the full report shows the
  known write took (async) and was cleaned up. **Production implication:** runtime `SetTag`
  can be the ownership-tag mechanism ONLY for engine-known names → mint the tag in content
  first (GUARD/AVATAR `NAME_UUID` shape suggests content-defined names+UUIDs; which content
  channel defines them = open research question). `IsTagged` semantics re-confirmed: nil =
  unknown name, 0 = known-absent, 1 = present; full and raw forms both work. Earlier
  statements that this tag works or survives saves are superseded. Do not build tag-based
  despawn/metadata until a content-minted tag is designed and approved; any tag-based logic
  must tolerate the async component sync (never judge a write by an immediate component read).
- **Engine-known tag names are minted by `Public/<Layer>/Tags/<uuid>.lsf` resources
  (OBS036 research, 2026-12-30).** One resource per tag (region/node id="Tags"): `Name`
  (FixedString, e.g. "GUARD") + `UUID` (guid) + Description + DisplayName/DisplayDescription
  (TranslatedString loca handles) + Icon + Categories children (Code/Dialog/Story/
  DialogHidden) + optional Properties. The full `IsTagged` query form is `Name"_"UUID`
  (GUARD_0b52f35e-…); the raw UUID form also works; template `Tags` nodes reference tags as
  `type="guid"` and components store raw UUIDs. Vanilla counts (old full unpack): Shared 539,
  SharedDev 95, Gustav 94, GustavDev 303. Stats do NOT define tags. **Pipeline landmine
  (PATCHED 2026-12-30): `tools/pack_mod.sh` auto-converted only `*/RootTemplates/*.lsx` to
  .lsf — a staged `Tags/*.lsx` would NOT have been converted and would load as nothing
  (binary-.lsf-only rule). The glob now covers `*/Tags/*.lsx` too** (build-gate test
  `test_workspace_pack_converts_roottemplates_and_tags_lsx` guards it, mutation-checked).
  Full research + design proposal + implementation status: `docs/tag-minting-research.md`.
- **CHAOS_Spawn tag minted offline, Option A (2026-12-30, owner-approved design; NOT yet
  built/installed — install needs fresh explicit approval).** Frozen identity: UUID
  `7dbec34c-6623-5560-9064-d31f69aeb3e3` (uuid5 URL-namespace, the OBS034/035/036 probe
  candidate — do not regenerate), Name `CHAOS_Spawn`, full form
  `CHAOS_Spawn_7dbec34c-…`; loca handles `h089dc1ab…` ("Chaos Spawn") /
  `h53db632c…` (description) in the same frozen handle space as the team names. Applied by
  `tools/gen_spawn_tag.py` (in-place idempotent patcher — **never run `tools/gen_teams.py`
  casually, it re-rolls spell kits**; the patcher edits the committed masters directly):
  Tags resource `.lsx` + tag UUID in all 1958 ChaosTeams + 40 ChaosDressed template Tags
  nodes + 2 loca entries. Both generators import `tag_block_lines` from it so future regens
  emit the same node. Helpers return UNTERMINATED lines — every caller adds its own line
  ending (gen_teams joins with `"\r\n"`, gen_look_templates appends `"\r\n"` per line); a
  terminated-line convention here double-terminates on regen (9 blank lines per template).
  Template masters are CRLF: always `read_bytes().decode()` / `write_bytes()`, never
  `read_text()` (universal newlines silently corrupt them). Validation runs BEFORE any write
  and asserts UUID occurrence count == GameObjects count (double-tag guard); merge branch
  tags only the FIRST existing Tags node. **Pre-existing bug fixed in the same pass:
  `gen_teams.py` `LOCA_BEGIN` had a leading tab the shipped .xml BEGIN marker lacks, so
  `write_loca_names`' `find()` missed and its fallback appended a duplicate generated block
  (duplicate contentuids) on every regen — constant corrected; simulated regen now
  byte-identical.** Tag ships in all variants as inert data (templates are not
  variant-filtered) — owner confirmation of that scope pending. Live verification (obs 037:
  IsTagged full/raw at creation + save/reload + donor-tag additivity) still pending.
- **OBS037 LIVE (install-4, pak `e6a144a8…`, 2026-12-30): the minted CHAOS_Spawn tag is fully
  proven and the ownership channel is activated.** (1) **The name is engine-known**: after a
  runtime write, `IsTagged` full AND raw = **1/1** for `CHAOS_Spawn_7dbec34c-…` (OBS036: nil) —
  writing does not register unknown names, so the Tags resource registered it. (2) **Template-
  borne tags ride on our-template spawns from creation** (team-mode wild packs, humanoid
  reinforcement waves, nemesis — all use CHAOS_TEAMS = the tagged ChaosTeams/ChaosDressed
  templates; before-scan contained the raw UUID with no runtime write) and are **NOT
  runtime-clearable** (ClearTag → RESIDUAL at +2s after retries). (3) **Runtime-set tags
  clear normally** (write → IsTagged 1/1 → clear → gone by +2s) — the template-borne vs
  runtime-set contrast is proven on two live targets. (4) **Coverage gap found + fixed**:
  pool-mode wild spawns use CreatureDB's 484 VANILLA template MapKeys (Worg/Owlbear/Mimic…)
  which cannot carry our tag; the fix was pointing `CHAOS_TAG` (Common.lua) at the minted
  full form — `tagAsOurs` already runs at every production spawn (Wild.lua:502,
  Chaos.lua:215, Nemesis.lua:653) and `isOurs` at discovery (Chaos.lua:297/372), so the one
  constant activates runtime tagging for pool-mode spawns AND tag-channel ownership
  discovery (incl. reloaded orphans, whose template-borne tags IsTagged now sees).
  IdentityLog/IdentityProbe read paths updated from the bare literal to `CHAOS_TAG`.
  (5) **The mutating probe's registry gate refuses every reloaded actor** (SPAWNED is
  session-local, Common.lua:1844; the adopt pass rebuilds group caps, not per-GUID
  registry) — `!chaos_tagprobe2 <guid> readonly` (zero writes, separate report
  `Chaos_tag_read.txt`) was added for exactly that; local commit only until the next
  approved install. (6) RESULT-line `*-set=no` values are immediate-component-watch false
  negatives when IsTagged shows 1/1 — trust IsTagged + delayed readbacks. Donor-tag
  additivity (vanilla donor tags surviving on our minted child templates) remains
  unverified.
- **Character stat objects have no readable `Boosts` property on this SE build (OBS034).**
  `IdentityLog.lua` originally probed `entry.Boosts`, producing one native warning per character
  stat while `DefaultBoosts` and `Passives` worked. Local `0734878` removes that read, emits
  `NOT_APPLICABLE:character-stat`, and adds `statReadErrors` to the summary; fixed harness
  72/72 + 10/10 exporters, preserved pre-fix fails five intended checks. **Live-verified
  OBS035 (install-2):** `!chaos_log` shows `NOT_APPLICABLE:character-stat`, zero `Boosts`
  native warnings (old pak: ten per run), summary `warnings=0 statReadErrors=0`.
- **Diagnostic ledger reads must not initialize the storage backend (2026-12-30, `e0fd58f`).**
  `resolveBackend()` proves modvar/host storage with a write/read marker, so calling ordinary
  `readLedger()` from a supposedly read-only report can mutate a variable on first use. New
  `LedgerReadOnly` / `readLedgerSnapshot` reads only the selected existing view, or merges
  existing modvar+host views without writes while the backend is undecided/failed, and labels
  merged/partial results. `!chaos_log` uses this for gear/name/group/persistence-probe ledgers;
  it never clears or migrates them. Mutable HP/abilities/statuses/gear are live reads at dump
  time; `ChaosLeaderNames` is ordinary rename evidence, not leader/boss role proof.

## 15. Invisible spawns: dangling CharacterVisualResourceID (obs040, 2026-12-30)

- **A pool entry whose root template's CharacterVisualResourceID resolves in no
  Visuals-*.lsx spawns an INVISIBLE entity (live-proven).** The entity instantiates
  normally — stats, combat, tags, equipped weapons all work and gear slots read fine — but
  no body is built, and the portrait falls back to a default (the template's Icon
  references the same dead CVRID). Live proof: `BASE_Cambion_Male` (CVRID
  `152169a5-f19c-16b9-9bfa-ef05ed4e4740`, present in no Visuals file of the current index
  or the old pre-patch unpack); his L10 children (PlanarAlly/WildMagic) carry their own
  working CVRID — vanilla never spawns the broken BASE_ directly. Contrast:
  `BASE_Cambion_Female` resolves (Visuals-Shared.lsx) and is Mizora's body
  (`GeneratePortrait=Icon_Mizora_Cambion`), rendered clothed via baked art. **Detect
  offline:** join CreatureDB ids against `build/visual-index-expansion/audit-final/
  audit.csv` — empty `visual_file` = dangling (11 of 484 entries at obs040;
  `tools/visual_chain_audit.py --check` review=yes / queue=index-gap rows are this class).
  **Fix:** blocklist (`tools/db_blocklist.txt` + the CSV `add_to_db_blocklist.txt` column,
  synced via `csv_to_threat.py --sync-blocklist`) or mint a dressed child with a
  live-verified donor CVRID (`tools/gen_look_templates.py`, probe-only via `!chaos_look`
  first). Never infer nakedness/invisibility from equipment slots or `equip: LOOK` lines
  (obs031) — eyes + the audit are the witnesses.

## 16. The vanilla "Ambushing" state and its SE-Lua port (2026-12-30, feat-nemesis-ambush-status)

- **Vanilla's ambush system is `Shared/Story/RawFiles/Goals/_Global_Ambush.txt`** (readable in
  the Steam install `Data/Mods/*/Story/RawFiles/` — NOT in `bg3-vanilla-data/`, which is a
  stats-only extract). Idiom: ambushers get `ApplyStatus(_A,"AMBUSHING",-1.0,1,NULL)` +
  optionally `"INVISIBLE"` (`DB_AmbushTrigger_Ambusher(...,_ManageInvisibility=1)`) +
  `SetCanJoinCombat(_A,0)`; detection = a larger detect trigger registered via
  `DB_KnowledgeCheckTrigger(uuid,_DetectTrigger,"Perception",_DetectDC)` (party rolls
  Perception on entry; success removes INVISIBLE but keeps AMBUSHING + grants surprise
  immunity); launch (non-sneaking player enters the ambush trigger) removes both statuses,
  re-enables CanJoinCombat and SURPRISEs party within 15 m. Concrete example: the Act 1
  wilderness goblin ambush, `Gustav/.../Act1_FOR_Boosters.txt` (5 goblins, DC_Legacy_15).
- **`AMBUSHING` status** = `Shared/.../Status_BOOST.txt:448` (StackId `AMBUSH`, sneaking
  still-animation; per vanilla's own comment in `Act1_UND_Bulette.txt:7` it hides the
  minimap icon + outline). The actual unseeability comes from **INVISIBLE**, not AMBUSHING.
- **`SetAmbushing(_Entity,1)`** (engine call, `story_header.div:1129`) is a DIFFERENT
  mechanism — vanilla uses it to hide helper/dummy entities (bulette burrow helper,
  petrified drow, circus statue dummies), not as part of the _Global_Ambush idiom.
- **SE-Lua port primitives (all `Osi.*` engine calls):** `Osi.ApplyStatus(guid,status,-1,1,guid)`
  / `Osi.RemoveStatus(guid,status,cause)` (3 args — story_header.div:823-824),
  `Osi.SetCanJoinCombat(guid,0|1)`, and a REAL skill check via
  `Osi.RequestPassiveRoll(roller,subject,"SkillCheck","Perception",DC_GUID,0,eventName)`
  (story_header.div:1049; idiom from `Act3b_LOW_PhilgravesMansion.txt:838`). The result
  arrives as the **`RollResult` event, arity 6** — `(EventName, Roller, RollSubject,
  ResultType, IsActiveRoll, Criticality)` (story_header.div:1191) — register with
  `Ext.Osiris.RegisterListener("RollResult",6,"after",fn)` and filter on EventName.
  **ResultType 1 = success** (every vanilla handler branches `_Result != 1` = failure).
  DC_Legacy_15 GUID = `bddbb9b8-a242-4c3e-a2eb-3fd274c0c539`.
- ⚠️ **Live-proven 2026-12-30 (owner playtest, INSTALL-9 Dev pak):** `RequestPassiveRoll`
  accepts the DC GUID string from SE Lua and `RollResult` (arity 6) reaches the Lua
  listener — the nemesis ambush detect worked end-to-end in-game (party untargetable
  until a Perception success; first two chars failed DC 15). When adding new `Osi.*`
  calls, remember: key existence cannot be probed (any key returns an object — vendored
  API doc) — call under `pcall` and witness via log lines.

## 17. Osi wrapper multi-returns through pcall + the shared location gate (2026-12-30, feat-nemesis-tier)

- **A wrapper answering `(true, nil)` yields `rg = true` through `pcall`.** `pcall(f)` returns
  `(true, ...f's returns)`, so an Osi read shaped like the GetPosition dead-actor landmine
  (`true, nil`) gives `okRg = true, rg = true` — the first out-value, not nil. Any
  `if ok and value then use(value)` guard then passes `true` through as the value (a region
  read became the string `"true"` in sim). **Guard string reads with `type(v) == "string"`**
  (the check-values-first landmine) — `ChaosRegionSafe` / `ChaosLocationGate` do.
- **Shared spawn-location gate (owner 2026-12-30):** `Common.lua ChaosLocationGate(host,
  levelName)` + `ChaosRegionSafe(host)` + the pattern lists `CHAOS_LEVEL_PATTERNS`
  (`^WLD_`), `CHAOS_SAFE_PATTERNS` (grove/camp/cinematics/vistas/`^WLD_CAMP_`),
  `CHAOS_SAFE_CRIME_PATTERNS` (`_DEN$`, `CAMP`, `d8a5e451`). The wild rules adopted as ONE
  pipeline for wild groups AND the nemesis party (P1 town-spawn stopgap; nemesis enabled on
  dev+extended, core stays out). Add new safe havens to the Common.lua lists — every channel
  picks them up. Sim: `tools/sim_location_gate.py` (25 checks). The `^TUT_` branch is
  unreachable while the allowlist is `^WLD_` (anchors never overlap) — defense in depth for
  a future widening.
- **Nemesis tiers (owner 2026-12-30):** in-game knob `Shout_CHAOS_TuneNemesis` (Tune.lua
  `TUNE_KNOBS.nemesis`, values = level bumps {-2, 0, +2} = Easy/Normal/Hard, `defaultValue`
  0 = Normal = the playtested sweet spot). Nemesis.lua reads it at trigger time via
  `TuneNemesisTier()` (guarded for sim harnesses) — NOT via diffProfile(). Easy also drops
  the budget to rand(0,1) with a pity counter (own ledger `ChaosNemesisPity`) and disables
  the ambush channel. Knob gotcha: `defaultIndex` needs the new `spec.defaultValue` field
  for non-factor knobs, and `valueText` needs a `spec.labels` branch — factor-knob defaults
  (value == 1) would otherwise default the tier to Easy.

## 18. Tune knob indices are persisted, runtime loca overrides, removing a panel shout (2026-12-30, feat-nemesis-off / v4.8.1)

- **Tune knob positions are persisted by INDEX** (`ChaosReinforcements.tune` stores
  `tier:knob=idx`). Only ever APPEND new positions to a knob's `values` list — never insert
  or reorder — or every existing settings file silently changes meaning. v4.8.1 appended the
  nemesis Off position as index 4 for exactly this reason (indices 1-3 = Easy/Normal/Hard
  unchanged). `restore()` validates `1 <= idx <= #values`, so a shrunk list drops old settings
  with a log line; a reordered list corrupts them silently.
- **`Ext.Loca.UpdateTranslatedString(handle, text)` exists** (vendored API doc "Localization -
  Ext.Loca") and overrides a loca entry at RUNTIME — used in v4.8.1 to make the Nemesis Tier
  shout's name carry the current setting ("Chaos Tune: Nemesis Tier (current: Normal)").
  Caveats: (a) the override is NOT persisted — a load resets loca to the pak strings, so
  re-apply on every `SessionLoaded` and after every change; (b) tooltips render in the CLIENT
  state while our tuning logic lives in Server Lua — whether a server-side loca write alone
  reaches the client tooltip is UNVERIFIED, so v4.8.1 writes both sides: the server write plus
  a broadcast over a net channel (`Shared/Channels.lua Channels.TuneText`) that
  `Client/TuneTextClient.lua` applies client-side (the proven Announce pattern). Both sides
  log their write result (server `ChaosReinforcements.log`, client
  `ChaosReinforcements_client.log`) — check those lines first when the title text misbehaves.
- **Removing a panel shout = three wiring places plus the Lua dispatch**: the `new entry` block
  in `CHAOS_Spells.txt`, its `UnlockSpell(...)` segment in the `CHAOS_CONFIG_MENU` Boosts line
  (`CHAOS_Config.txt`), its name+description `content` lines in the loca xml (the .loca is
  rebuilt from the xml at pack time via `divine.sh -a convert-loca`), and the knob spec's
  `spell = "..."` field in Tune.lua (the `SPELL_TO_KNOB` loop must guard nil — v4.8.1 removed
  the five wave shouts this way; the knobs themselves stay console-driven via `!chaos_tune`).
  A leftover `UnlockSpell` of a nonexistent spell is silently ignored by the game —
  `tools/sim_tune.py` check_wiring now asserts the removed shouts/handles are gone.

## 19. Donor templates carry binary Treasures nodes; quest-item unreachability proof (2026-12-30)

- **Character root templates can carry `Treasures`/`TradeTreasures` child nodes**
  (`TreasureItem` `Object` = treasure table name or `Empty`). The engine rolls those
  tables into the character at creation and/or on death (`Die()` takes a
  `_GenerateTreasure` flag), so a `CreateAtObject` spawn inherits the loot with no
  story-goal wiring — corpse/vendor loot is NOT only story-binary (drop-chains.md §1
  corrected in §14). 49 of our spawn donors roll tables today (list:
  `docs/donor-treasures.md`; gate: `tools/scan_donor_treasures.py`). None of those
  tables is manifest-overridden, so the loot is vanilla-only — but any OTHER mod
  injecting into shared tables surfaces on our mobs through this channel first.
- **Proving an item is unreachable via loot tables** (method used for the
  "Sussur Tree Bark on our mobs" report): grep every layer's `TreasureTable.txt`
  (live paks, not just repo extracts) for the stats id — an `I_<id>` line is the only
  direct route; then check the item's `ObjectCategory` in its stats entry + `using`
  chain (empty = category rolls cannot pick it); then `Equipment.txt` and the mod's
  own Lua/templates/paks. `QUEST_FOR_SussurBark` fails all of these (world-pickup
  only, `S_UND_SussurBark_…`), so vanilla + our pak cannot put it on a mob.
- **lslib Divine lsx conversion emits `<node id="">` empty-id nodes** — line-based
  lsx parsers must accept empty ids on open or the stack desyncs (cost us a
  silently-truncated template scan; regression test in
  `tools/test_scan_donor_treasures.py`).
- **Audit released bytes, not build leftovers**: `build/final-audit-current/` paks
  predate the 2026-12-27 curation (199 tables, Eagle/Gnoll rings still in); the
  released `install/` v4.8.1 Extended pak has 82 tables = the manifest's extended
  rows, Eagle/Gnoll absent. Stale build paks caused a false "our pak injects rings
  into Monster_Eagle/Gnoll" alarm.

## 20. OBS042 scale probe — runtime scaling levers on monsters, live-confirmed (2026-12-31, feat-scale-probe)

Probe: `!chaos_scaleprobe` (Server/ScaleProbe.lua + temporary CHAOS_PROBE_* statuses in
CHAOS_Boosts.txt), one neutral untagged `_Temporary` BOAR_A at the host; readbacks via
Osi.GetAbility / GetMaxHitpoints / HasPassive. Log: docs/disposable-text/042-*.log;
screenshots: docs/disposable-text/screenshots/042-1/.

- **Ability(Stat,N) status boosts move LIVE monster ability scores** (Boar Str 13→17 with
  Ability(Strength,4)) and **same-stat boosts from different statuses stack additively**
  (17→19 with STR4+STR2). → stat-scaling ladders can compose (e.g. binary
  +1/+2/+4/+8/+16 per stat) instead of one status per amount.
- **Monster attack rolls = d20 + Proficiency + ability modifier** (combat-log
  decomposition: "18 (1d20) + 2 (Proficiency) + 4 (Strength Modifier) = 24" vs AC 16;
  damage 1d6+4 at Str 19, tooltip 5~10). Pool monsters carry **+2 Proficiency** — the
  earlier "+1 to hit from 13 Str" math missed it.
- **Ability(Constitution,N) does NOT move baked monster max HP** (Con 12→16, HP 11/11
  unchanged) — Con saves only. Monster HP lever = IncreaseMaxHP (or a per-instance
  Vitality write, still unproven).
- **IncreaseMaxHP(%)+IncreaseMaxHP(ndm) works on monsters** (11→39 HP with 50%+2d20);
  **IncreaseMaxHP(Owner.Level) works but Owner.Level = the MOB's level** (pool mobs = 1 →
  +1 HP only) — mob-level-keyed, useless for host-keyed scaling.
- **Osi.AddPassive(guid,"ExtraAttack") works on spawned monsters** — HasPassive 0→1,
  shows in Notable Features, and the mob actually **attacks twice per round**. No new
  root template needed for runtime passive grants. **Osi.RemovePassive exists**
  (userdata; untested).
- Status-Boost **UnlockPassive(ExtraAttack) applied cleanly but INCONCLUSIVE** (readback
  confounded: passive already granted via AddPassive earlier in the same session) —
  re-test on a fresh mob. Open: AddPassive/status persistence across save/reload.
- **Ext.Stats.Get works on live character stat entries (server VM)**: entry.Vitality
  readable (Boar = 11); level-scaled Get(stat,5) returns the same (boar block doesn't
  level-scale). Per-instance Vitality write still unknown (entity component scan failed
  silently — probe pcall swallowed the error; logging gap to fix).
- Probe hygiene gaps found: vit component scan logs nothing on failure; eastatus must run
  on a fresh mob; always run cleanup (probe boar left alive in the save).

## 21. Divine pak rebuilds are NOT byte-stable — hash the candidate once, never re-run the packer (2026-12-31, obs043 promotion)
- `tools/pack_mod.sh` rebuilds the pak from source on EVERY invocation (even when you only
  wanted to re-read the audit output). Two builds of identical source produced different
  bytes: 957,403 B `27ec5775…` vs 957,081 B `fe89b87b…` (observed during the obs043
  promotion install). Timestamp/header encoding differences change size, not just hash.
- Rule: run the packer exactly ONCE per candidate → sha256sum the artifact immediately →
  extraction-verify THOSE bytes → install THOSE bytes. Never re-invoke pack_mod.sh to
  "just check the log" afterwards (pipe the first run's full output to a file instead).
  Never cite a hash taken from an earlier build; after any rebuild, re-hash and re-verify.
- Install-time verification must extract THE INSTALLED FILE (profile copy), not the build
  dir copy — that is what caught the wrong-hash record during obs043 (record:
  build/obs043-promotion/install-verification.md).
- divine.sh syntax that works: `tools/divine.sh -g bg3 -a list-package|extract-package|
  convert-resource -s <abs> -d <abs>` (the `--action=` form in the script header comment is
  stale/wrong; `convert-resource` does lsf→lsx round-trips, `convert-lsf` is not a valid
  action name).

## 22. Portraits: minted children inherit the parent chain's Icon; BASE_* commoners inherit Portrait_Unknown (2026-12-31, obs043 follow-up)
- Portrait mechanics (obs030 + obs043 live proof): body CVRID and portrait Icon are
  INDEPENDENT. A minted child that omits Icon inherits the first Icon up its
  ParentTemplateId chain. Icon key format: "<body-cvrid>[-<equipment>]_((Icon_<Race>_<Sex>))";
  the atlas lookup is STATIC template text — children wearing donor bodies different from
  the icon-key body still render the keyed portrait (HumanF round-3/promoted proof), so
  equipment infixes in the key are safe.
- All seven BASE_* commoner roots (Elves/Githyanki/Gnomes/Goblins/HalfElves/HalfOrcs/
  Tieflings) chain -> BASE_Bipedal_Civil -> BASE_Bipedal, whose Icon = 'Portrait_Unknown'
  (Shared.lsx) = the shadowed-face placeholder. Any minted child of these roots renders
  the placeholder unless given an explicit Icon. Owner report + round-3 screenshot
  205418 (goblin commoner) confirm live.
- Fix shape (live-proven obs030-2, owner-accepted): set BOTH Icon and GeneratePortrait on
  the variant (generator enforces the pairing); GeneratePortrait = the icon name portion
  inside _( ). Choose keys that vanilla roots actually carry (key must exist in shipped
  atlases); prefer no-equipment-infix keys and own-body/proven-rendering keys.
- Faction roots are unaffected: their chains carry real icons keyed to their (naked)
  bodies, which render real portraits (round-3 shots 204811/204903).

## 23. Kill-XP mechanism: stats `XPReward` Guid -> `ExperienceRewards.lsx` region (researched 2026-12-31 from current paks; beta-tester XP-tier request)
- Kill XP is NOT computed from level curves at death time by script — it is a flat
  per-level table lookup: the VICTIM's Character-stat **`XPReward`** (a `Guid`
  modifier, `Modifiers.txt`) resolves to a node in region **`ExperienceRewards`**
  (`Public/<module>/Levelmaps/ExperienceRewards.lsx`). Node = `Level1..Level10`
  uint32 columns + `LevelSource` (uint8) + `RewardType` (uint8: 0 = kill reward,
  1/2 = quest/booster) + `Name` + `UUID`. Most kill nodes only fill Level1-5;
  Level6-10 absent (0 or clamp — UNPROBED, see backlog XP-tier entry).
- The region **merges additively across paks**: Shared.pak carries 19 nodes,
  Gustav.pak adds 4 more (disjoint UUIDs, same region id) — so a mod pak can ship
  its own `Public/<Mod>/Levelmaps/ExperienceRewards.lsx` with new-UUID nodes and
  they merge. Verified 2026-12-31: none of the 19 installed profile mod paks
  overrides ExperienceRewards or XPData → clean merge space on this install.
- Vanilla kill-reward nodes (RewardType=0): **Zero** `40806669-8c6b-4068-8bc4-07e4981bb020`
  (all columns 0), Civilian `c83d6caa-...` (1 flat), Pack `c1d87aaa-...`
  (3/5/10/20/40), **Combatant** `810b5510-...` (10/15/20/40/75 = `_Base` default),
  Elite `4ee02692-...`, **Miniboss** `206b753f-bc3b-46af-98b9-0c711d98c678`
  (20/40/50/100/150 at L1-5), Boss `484393d9-...` (30/75/100/150/250). `_Hero`
  (players) has `XPReward ""` = gives none.
- Our 178 `CHAOST_*` stats (CHAOS_Teams.txt, L1-12 rungs) ALL point at **Miniboss**;
  obs#018's "+20 XP per kill" at L1 matches Miniboss Level1=20 → mechanism
  confirmed end-to-end in-game. Current Shared.pak `XPData.txt` is only
  Level1-5/MaxXPLevel 5 (the L6+ requirement curve lives elsewhere, unprobed);
  obs#018's "20/26 to level 2" was a TUTORIAL save (tutorial curve), not an
  owner-modded curve.
- Runtime lever (NOT yet probe-verified in-game): `Ext.Stats.Get(name).XPReward =
  "<guid>"` + `stat:Sync()` — XPReward is a writable Guid modifier per SE docs.
  Stats reload from pak every session → any runtime swap must re-apply on load.
- ⚠️ COVERAGE SPLIT: CHAOS_DB wild-ambush/reinforcement spawns use VANILLA root
  templates → their XPReward lives on SHARED vanilla stats entries (our wolf =
  the campaign's wolf stats entry; swapping it nerfs vanilla content too). Only
  the CHAOST_ class (nemesis + humanoid team fights, `CHAOS_TEAMS`) is ours alone.
  Full-coverage alternatives need probes: post-kill clawback via negative
  `Osi.AddExplorationExperience` or `entity.Experience` writes (readable per §8,
  writability unproven), or per-spawn stats reassignment.

### obs044 addendum (2026-12-31, probe round 1 — log docs/disposable-text/044-limit-xp-options.log)
- ⚠️ MECHANISM CONFIRMED IN-GAME: kill XP = `ExperienceRewards[XPReward GUID][victim
  level]`. L1 victim paid +20 (= Miniboss Level1), L6 victim paid +230 (= SharedDev
  extended Miniboss **Level6=230**; Shared's own Miniboss stops at L5=150). Two exact
  column matches. The award is the FULL amount to EACH party member (6 members each
  +20 — not split).
- ⚠️ The EFFECTIVE ExperienceRewards table in this install has **L1-12 columns**
  (SharedDev's extended version: Miniboss 20/40/50/100/150/230/280/350/500/640/800/
  1000). No SharedDev module in modsettings.lsx — the engine appears to merge
  Levelmaps regions across loaded pak contents (Shared.pak carries both
  Public/Shared/ and Public/SharedDev/ Levelmaps). Exact loading rule unpinned;
  design consequence: any custom reward node must mirror the L1-12 column shape.
- ⚠️ POST-SPAWN stats-entry `XPReward` swaps do NOT change kill XP: read-backs
  proved Zero/custom GUIDs landed on the entry, yet kills paid Miniboss rates.
  The reward is **snapshotted at spawn** (entity stats copied per-entity at
  creation — consistent with CreatureDB's "NATIVE stat blocks" note). Any tier
  knob must swap BEFORE `CreateAtObject`; mobs already alive keep their
  spawn-time rate.
- ⚠️ **XP pacing denominator (obs044 + obs054, fixed in `3916219`):**
  `entity.Experience.NextLevelExperience` tracked `TotalExperience` 1:1 in
  every obs044 read and in the obs054 level-10 dump (`Current=14702`,
  `Total=Next=59228`, `field_28=0`). The GUI showed 1298 XP remaining to level
  11; live `Ext.Stats.GetStatsManager().ExtraData.Level10=16000` and
  `MaxXPLevel=50`. Correct progress = **14702/16000 = 91.8875%**, not
  14702/59228 = 24.82%; Total−Current = 44526 = cumulative Level1…Level9.
  Nemesis now uses Current/effective LevelN, ignores Next, and fails closed on
  missing keys or level/total mismatch. The documented `Ext.Stats.ExtraData`
  alias was **absent** in the owner's post-install live console probe on this SE
  build (`attempt to index a nil value (field 'ExtraData')`; live log preserved as
  obs055). Use `Ext.Stats.GetStatsManager().ExtraData` here; the guarded
  alias fallback remains only for other builds. Mid-save XP-curve
  replacement is unsupported. The 0.34/0.67 thresholds are unchanged. Obs061 has since
  confirmed one pending-level-up/recovery case (§8); real pacing at level 7+ and engine
  behavior at level 50 still need live playtests.
- ⚠️ obs044 round 2 (log 044-2-limit-xp-options.log) — PRE-SPAWN SWAPS WORK:
  `run zero 1 pre` paid +0, `run custom 1 pre` paid +7 (the mod-pak
  CHAOS_XP_PROBE node merges + resolves), `van zero`/`van custom` on the vanilla
  Boar entry paid +0/+7 vs its Pack baseline. So: (a) the tier knob swaps
  entry GUIDs BEFORE CreateAtObject (at tier change + on load; mobs already
  alive keep their spawn-time rate); (b) FULL coverage is feasible via a
  swap->spawn->restore window around each vanilla-template spawn (our spawn
  sites: Chaos.lua spawnCreature, Wild.lua, Nemesis.lua) — no clawback needed;
  (c) custom ExperienceRewards nodes shipped in our own pak's Levelmaps work.
- ⚠️ Timer hygiene landmine (obs044-2): long-lived timers must be guarded by a
  PER-RUN GENERATION counter, not a global busy flag — a previous run's 30 s
  watchdog fired during the next run and crossed the restore chain (results
  stayed valid only because every mob had snapshotted first). Pattern:
  Nemesis.lua fleePoll's generation counter; sim regression test in
  tools/sim_xpprobe.py (validated against unfixed code).
- ⚠️ obs044 round 3 (log 044-3-limit-xp-options.log): the stats snapshot is
  ASYNC — restoring the entry IMMEDIATELY after CreateAtObject returns makes
  the mob pay its ORIGINAL rate (van zero fast / van custom fast both paid the
  Pack L1 baseline +3 instead of +0/+7). Swap windows therefore need a short
  DELAYED restore (feature default 2000 ms, XPTier.lua XP_WINDOW_MS; ~1 s
  actor settle time per obs#018). Overlapping windows on the same entry need
  a refcount (capture the original only on the first open; restore when the
  last close lands) or a later window captures the tier GUID as its
  'original' and leaves the entry swapped forever. XPTier.lua's close timers
  carry NO generation guard on purpose: the refcount + a window-table
  identity check (a stale timer no-ops when its table is no longer the live
  window) is the correctness mechanism — a gen guard would strand counts and
  leave an entry swapped forever; force-close on LevelGameplayStarted + tier
  change clears the table so stranded timers become no-ops. Sim:
  tools/sim_xptier.py (stale-timer identity, refcount overlap, throw/arm-
  failure no-strand).

## 24. Crime-region reads are a trigger signal, not faction or spawn-point proof (2027-01-01, feat-scl-discovery-gate)

- `Osi.CharacterGetCrimeRegion(guid)` has been observed returning a non-empty region string
  inside a trigger and **nil outside any crime-region trigger** (the colony-edge observation in
  the Underdark section above); empty reads also occur. The new gate treats only a non-empty
  string as confirmed crime. Nil, empty, boolean, or thrown wrapper reads are unconfirmed and
  fail open rather than inventing a block; use `pcall` plus `type(value) == "string"` because
  Osiris wrapper multi-returns can otherwise leak `true` into a string read.
- Current automatic policy: wild + nemesis use `ChaosLocationGate(..., { anyCrime = true })`
  for the host; reinforcement waves use `ChaosCrimeRegionGate(host, anchors)` and check every
  discovered enemy anchor, with the host as the empty-discovery fallback. Explicit console force
  routes intentionally bypass only this new crime gate. Existing level, region, safe-pattern,
  and camp gates still apply. This is deliberately not a claim that all spawn points are safe,
  nor that crime presence proves friendly/neutral/hostile faction standing.
- Live host-gate evidence (2027-01-01): Last Light Inn/Haven read `SCL_Main_A_HAV`; wild and
  nemesis both block there. At the toast boundary the host read can become nil (`wild:
  crime-region -> (nil)` at +00:09:41), opening the gate; automatic wild groups 1/2 spawned at
  +00:10:41/+00:12:41, and the host read returned to HAV by +00:13:41. This is a host/trigger
  result, not spawn-point proof: wild's `findGroupSpot` checks walkability/reachability, not the
  candidate point's crime region, and the log cannot distinguish spawn-inside from
  spawn-outside-then-entry. The reported inn NPC kill remains a separate placement follow-up.
- Goblin-camp owner-reported evidence (2027-01-01; chat snippet, original log not preserved):
  `WLD_Main_A_GOB` blocked wild/nemesis throughout the camp, including after neutral mobs were
  killed; `wild: crime-region -> (nil)` at +00:08:43 outside opened spawning. The `already
  active` nemesis lines are a separate gate. This is scoped trigger-region evidence, not proof
  of faction standing or spawn-point safety.
- Reinforcement positive control (2027-01-01; live log read directly): vanilla combat at
  `WLD_Main_A` missed at rounds 2/3, then round 4 roll 3 <= 6.0% at +00:16:58; 13 anchors were
  discovered and `wave done: 4 spawned` at +00:16:59, with no `wave: crime-region gate` line.
  This confirms that normal waves can still arrive outside a crime region; it does not test
  enemy-anchor blocking.
- Reinforcement host-block evidence (2027-01-01; live log read directly): goblin-camp vanilla
  combat hit at round 16 (roll 3 <= 10.0%); after anchor discovery, `wave: crime-region gate -
  host crime region WLD_Main_A_GOB`; no `wave done`/spawn lines followed. Cooldown was set
  before the delayed rejection, so a blocked attempt may consume cooldown; refund semantics
  remain an owner follow-up.
- Live evidence still needed: enemy-anchor crime reads during a blocking reinforcement fight
  (host outside, anchor inside), a copied controlled-boundary log, and whether a hub's coarse
  region hides a sub-area exception. Neutral `WLD_Main_A_GOB` and a hostile-goblin counterpart
  remain the faction-standing comparison, not a reason to hard-code either as universally
  safe/hostile. Regression coverage: `tools/sim_crime_gate.py` (28 checks; pre-fix discrimination
  observed).
- Offline API feasibility + probe (2027-01-01, commit `e4f44a6`): BG3SE source exposes live
  `ServerCrimeRegionTrigger` entities (`Ext.Entity.GetAllEntitiesWithComponent`), GUIDs via
  `Ext.Entity.HandleToUuid` / `handle.Uuid.EntityUuid`, and `Region` (including empty values).
  The generated Osiris signature is `PositionIsInTrigger(x, y, z, trigger) -> integer bool`.
  This is a candidate route for exact spawn-point checks, NOT yet a live-proven gate. The
  read-only `!chaos_crimeprobe` dev pak is installed; live inside/outside agreement and the
  two logged unsafe centres must be checked before candidate-point validation is enabled.
  Offline polygon check: both log-049 centres are inside `S_GOB_CrimeRegion_Festivities`.
- Obs #050 correction: the live line `PositionIsInTrigger unavailable` was printed by the
  probe's own `type(Osi.PositionIsInTrigger) ~= "function"` guard before any Osiris call;
  it does **not** prove the installed SE build lacks the function. SE can resolve an Osiris
  symbol through a callable non-function proxy, so invoke it inside a `pcall` closure and
  retain the real error. The revised read-only probe also accepts negative/comma coordinate
  forms and treats an empty trigger list or total call failure as unconfirmed, never outside.
  Focused lupa regression: 28/28; pre-fix source fails the new discrimination cases. Live
  inside/outside agreement is still pending; no candidate-point gate is enabled.

- Obs #051 (2027-01-01): the corrected probe enumerated 11/11 live triggers with no skips/errors; inside and both logged unsafe centres hit Festivities, while outside host `(-102.9,9.9,379.7)` returned zero point hits but retained `hostCrime=WLD_Main_A_GOB`. The initial offline dump omitted `Mods/GustavDev/Levels/WLD_Main_A/Triggers/_merged.lsf` (four triggers) and `Mods/Gustav/Globals/WLD_Main_A/Triggers/_merged.lsf` (the eleventh, `303267df…`, `S_DEN_CrimeRegionTrigger`); after extracting both, offline geometry agrees with all live point answers. Obs #052 then confirmed the checkpoint mismatch is vertical: low-Y exact points miss, while the same X/Z at checkpoint height and the checkpoint centre hit `556b9e9f…`; the transform/extents are consistent with center +/- extents (lower Y `11.094817`). `CharacterGetCrimeRegion` can still report the region at a low-Y host, possibly because of character capsule/tolerance (mechanism unproven). Therefore `PositionIsInTrigger` is useful but an exact ground-level candidate point is NOT sufficient for spawn safety; use a capsule/vertical-aware check or another safe fallback. No candidate-point gate enabled.

- Obs #053 (2027-01-01, source commit `0d4c33e`): the vendored BG3SE definitions expose
  `TriggerArea` (`ls::trigger::AreaComponent`) with a `Physics` variant (box `Extents`, poly
  `Height`/`Points`, sphere `Radius`), `Bounds` (`BoundsMin`/`BoundsMax`/`Position`), and
  `RotationInv`. `!chaos_crimeprobe` now dumps each live component read-only with
  `Ext.DumpExport`; focused sim 32/32 and dev pak `e0c5f873…` are installed with owner
  approval under BG3-closed. The live dump is now complete; the candidate gameplay gate and
  its remaining live-validation limits are recorded in the subsection below.

### Candidate geometry gate + bounded final-position verification (code snapshot `a8201ed`, 2027-01-01)

- Obs #053 is now a completed live read-only dump: 11 triggers, `skipped=0 hits=0 errors=0`, and 11 `TriggerArea` dumps in `docs/disposable-text/053-read-only-triggerarea-geometry-probe-installed.log` (MD5 `e5241b35c9f82acd16a1be89e8a9bedb`). The candidate gate uses those live shapes, not an exact-point assumption. Checkpoint, Festivities polygon, and rotated-box fixtures are in `tools/sim_crime_area_gate.py`.
- `ChaosCrimeSpawnGate` tests a conservative character capsule (1 m horizontal radius, 3 m upward) against box/polygon/sphere/generic-AABB trigger geometry. It reconstructs world bounds and requires agreement with engine `field_40`/`field_4C` within 0.1. Automatic callers fail closed on absent/malformed/uncertain geometry; a confirmed hit wins over an earlier unreadable trigger. Explicit console force routes are the only bypass. Empty trigger enumeration is therefore intentionally a silent-level condition, not proof of safety.
- A single early `GetPosition` is NOT a final-position witness (GOTCHAS §3). `ChaosCrimePlacementWatch` now uses bounded asynchronous ladders: reinforcement `{3000,1000,1000,1000}` normally with two readable reads (movement allowed), wild `{5000,1000,1000}` normally with stable reads within 25 m of the requested member target, and nemesis `{3000,1000,1000,1000}` realtime with the same target/stability rule. Nil/off-target/unstable reads retry. At the last rung the latest readable position is still geometry-gated; movement/settlement uncertainty is logged rather than deleting a healthy actor, while persistent unreadable positions or uncertain geometry fail closed. Automatic creation refuses if the watcher is missing. The old immediate destructive check in `Chaos.lua` was removed after a regression proved transient nil could delete a healthy fresh actor.
- Cleanup is stateful: `crimePlacementReject` returns `deleted`, `corpse`, or `unknown`. A successful not-dead read permits temporary-actor deletion and registry forgetting; a confirmed corpse is forgotten but never deleted; an `IsDead` fault or refused/failed deletion leaves the actor registered for ordinary cleanup. Wild group and nemesis `NEM_ACTIVE`/waiting-ambush references are removed only for confirmed cleanup; dead actors use a separate non-crime exit that forgets the spawn registry without deleting the corpse. Last-member wild rejection untracks the group and rewrites the empty group ledger.
- Missing `ChaosCrimeRegionGate`/`ChaosLocationGate` helpers no longer silently disable automatic layers. Force routes remain explicit console test routes, not a fallback for automatic uncertainty.
- Offline evidence after independent review: 39/39 sim harnesses + lint 29/0; focused area/watcher 56/56, reinforcement 37/37, nemesis 895/895, wild monitor 79/79, wild budget/persistence 28/28, reach/spot 27/27. These are sims, not live spawn-safety proof. Mutation copies restoring movement-rejection or the old cleanup each fail the two intended checks (54/56; logs `build/crime-spawn-gate/mutation-movement.log` and `mutation-cleanup.log`). Still require an approved dev-pak live pass for final per-member positions, safe outdoor controls, force controls, rotated polygons/spheres, and trigger-less levels. Full per-trigger reads on every candidate may also need performance measurement before release.

## 25. Camp/load latch needs a session witness, not a behavior guess (obs #048, 2027-01-01)

- Preserved live log `docs/disposable-text/048-load-leaves-wild-spawns-camped-until-camp-exit.log`
  shows the persisted-restore branch really ran: `restored AT CAMP from save (modvar WildAtCamp,
  +10.0s)` at +00:00:23, followed by `host CAMPED (TeleportedToCamp latched)` at +00:04:44.
  Real `TeleportedToCamp` events arrived at +00:04:54 and the host `FromCamp`/`camp done` at
  +00:04:59; the later crime-region block at +00:06:14 is a separate gate. This proves the
  restore path and event ordering, **not** why the save carried `WildAtCamp=true` in the first
  place. Do not claim that camp+exit is a general fix without another captured load.
- Code-level distinction for the next probe: `LevelLoaded` outside the flap clears the in-memory
  `campers` table but deliberately leaves the persisted ModVar untouched; a matching host
  `TeleportedFromCamp` clears both. Thus `saved=true` with `hostLatched=false` is a meaningful
  diagnostic state, not something to "repair" by changing camp behavior blindly.
- Added read-only `!chaos_camp` (and `camp saved … host-latch …` in `!chaos_status`): it reports
  the normalized host/key/latch, quiet window, time since load, and a bounded 32-entry trail of
  SessionLoaded/LevelLoaded/camp/restore-timer events. The trail is memory-only and the command
  writes no ModVar or camp state. `tools/sim_camp_probe.py` covers restore success/failure,
  GUID normalization, flap protection, host-leave clearing, false-flag load, read-only output,
  and trail bounding (31/31); existing wild-monitor coverage remains 74/74.

## 26. Act 2 Shadow Curse is a five-status reapplication chain (obs047 follow-up, 2027-01-02)

- Vanilla `GustavDev/Stats/Generated/Data/Status_BOOST.txt` proves `SCL_AREA` applies
  `SCL_SHADOW_CURSE` (`:491-500`). The base status's `OnRemoveFunctors` can immediately
  apply `SCL_SHADOW_CURSE_1` while `SCL_AREA` remains (`:359`); `_1/_2/_3` tick onward
  (`:517-550`), and `_4` deals **16d4 necrotic** on apply and EndTurn (`:364-375`).
  `_1.._4` inherit the base, including its removal functor. Therefore a plain
  `RemoveStatus(SCL_SHADOW_CURSE)` is not a durable fix and removing only the visible
  top stack leaves the lower/reapplication routes alive.
- Do not solve this with an invented runtime tag: OBS036 proved unknown `Osi.SetTag`
  names are silently refused. `ACT2_SHADOW_CURSE_IMMUNE` also participates in Moonshield
  aura logic, so the implementation deliberately does not alter that tag or `SCL_AREA`,
  travel, Moonshield, or the separate `SCL_SHADOW_CURSE_UNDEAD` status.
- Source snapshot `82661a6` adds hidden `CHAOS_SCL_CURSE_GUARD` with exactly five
  `StatusImmunity` boosts (base + `_1.._4`) and applies it immediately after
  `CreateAtObject` in the three gameplay spawn functions on exact `^SCL_` levels.
  Non-SCL levels, vanilla mobs, and direct diagnostic probes are untouched. The
  StatusImmunity clear-and-block mechanism is live-proven for HEALTHBOOST_HARDCORE
  (obs027-10), but **curse-specific clearance is not yet live-proven**. Bounded 500 ms/2 s
  active+applied readbacks check guard + all five statuses, allow at most one repair on
  confirmed failure, never blindly repair uncertain reads, and end in a persistent WARNING.
- Limits for the live runbook: the engine may apply a first tick before Lua regains
  control; pre-feature actors get no retroactive load sweep; `currentLevel` transitions
  and save persistence need in-game proof. `apply sent` is not success—require the
  `scl curse guard verified` line and subsequent flat HP/end-turn behavior.
- Obs056/056-2 (2027-01-02) recorded 45 unique new-spawn verified readbacks across the
  extended capture with `curse present none`, zero repairs and zero WARNINGs. The only
  unverified apply in each capture is the same actor who died immediately afterward,
  consistent with the dead-actor stop. This is evidence of guard application/readback on
  those new spawns, **not** clearance of pre-existing stacks, flat HP/end-turn behavior,
  reinforcement-route coverage, WLD↔SCL transitions or save persistence. Both proximity
  aggro lines were followed by `EnterCombatFailed` bursts, so on-aggro budget spending is
  still unisolated. Evidence: `docs/disposable-text/observations_playing.md` #056.

## 27. Selective visual-donor patches and append-only look probes (obs056/057, 2027-01-02)

- A full `tools/gen_teams.py` run is still unsafe for a donor-only change: the obs029
  baseline review reproduced 46 `DefaultBoosts` re-rolls and duplication of all 144 loca
  names. Obs056 therefore patched `ChaosTeams.lsx` selectively and changed only 218 / 1,958
  CVRIDs (103 half-elf melee, 12 half-elf ranged, 103 halfling melee). Independent
  baseline comparison proved 1,740 unchanged nodes, zero non-CVRID attribute changes and
  stable MapKeys/icons/parents/stats/levels. `tools/test_team_visual_donors.py` passes on
  the candidate and fails on the preserved pre-fix source; keep that mutation evidence.
  The 103 halfling-melee nodes intentionally keep Icon `e682cca7-…`, so their portraits
  still depict the old guard body after the CVRID change; portrait remediation is a separate
  owner-approved probe, not part of this patch.
- Do not add a new key to the sorted `DRESSED` map when a new probe must preserve existing
  `!chaos_look` indices: sorted insertion renumbers later filters, and a second ladder on
  the same base would replace the frozen entry. `APPEND_DRESSED` is a separate list of
  `(base_id, entry)` pairs, so obs029 H2 and obs056 H3 can share a real base safely. The
  generator emits old entries first, then old extra filters, then append probes. Obs056
  preserved all 179 old nodes, 115 live mappings and 125 old filter blocks byte-for-byte,
  and appended 27 probe-only variants in seven filters. `tools/test_look_append_probes.py`
  checks exact scope, real parents/stats, frozen MapKeys and pre-fix output preservation.
- Static slot lists are candidate evidence, not rendered-clothing proof. In particular an
  `Underwear` slot does not prove the legs render correctly on a different parent, and a
  complete donor on one role/sex does not promote every other role/sex. H3 entries have no
  `pool` key and no parent override; owner front/back eye tests are required before any
  promotion. The obs056 screenshots came from older installed pak `4975cc4e…`, before the
  clothing edits, so they are the baseline defect report—not a candidate failure.
- Obs057 separated **portrait presence from portrait matching**. All 25 captured H3 images were
  reviewed directly: several bodies were fully clothed with a real but inherited, visibly mismatched
  portrait; `BASE_Halflings` still rendered the shadow placeholder, and REFUGEE variants could still
  have bare knees. The H3 probes declare no explicit Icon/GeneratePortrait, so a real portrait does
  not prove the donor body and portrait match. No reviewed image was an identified natural
  production spawn; `H3HalfElfFCaster` had no screenshot. Owner verdict: clothing picks only, no
  production promotion. Full matrix: `build/clothing-056/obs057-screenshot-manifest.md`.
- Obs057 H4 uses a second append list, `APPEND_PORTRAIT_DRESSED`, combined as `ALL_APPEND_DRESSED`;
  this lets H3/H4 share base IDs while preserving every H3 node/filter. Each H4 variant keeps the
  exact H3 parent/stats/CVRID/VisualTemplate and adds only a vanilla-traced Icon + GeneratePortrait
  pair. Verify the direct donor Icon and the donor/ancestor GeneratePortrait, and require the icon
  name inside `_( )` to equal GeneratePortrait. CITYWATCH intentionally reuses the exact
  equipment-infix key already owner-proven in obs043; §22's no-infix preference does not justify
  inventing a different key. Direct parser verification passed 6/6 against 25,560 vanilla MapKeys,
  but live rendering remains unproven.
- Duplicate append bases also affect diagnostic code: plain `sorted(ALL_APPEND_DRESSED)` compares
  the entry dicts when base IDs match and raises `TypeError`; the final print sort must key on
  `(base_id, filter_name)`. Generation itself sorts on `(filter_name, base_id)`. Obs057 preserved
  the old 206-node LSX as an exact byte prefix + six nodes and identical footer, plus the first 132
  Lua filter blocks and all 115 live mappings byte-for-byte; totals are 212 nodes / 136 filters.
  Baseline env vars are optional in the test files, so retain the explicit byte-preservation and
  deterministic-generation logs rather than assuming a default pytest run exercised them. Evidence:
  `build/clothing-056/h4-gates/` and `tools/test_look_portrait_probes.py`.
- Obs061 direct production-root captures resolved the candidate question: the three sampled
  half-elf city-watch roots pass strict front/back clothing, while all three sampled halfling
  refugee roots still show bare knee/thigh skin. All six sampled portraits mismatch as well.
  `pack NONE` proves the exact root render without an equipment pack, not natural-roll or
  production-`EquipMob` behavior; nevertheless the representative halfling failures are enough
  to reject the current candidate as a completed fix. Do not automatically substitute HARPER:
  that is a new owner-approved production scope. Full per-image map:
  `build/clothing-056/production-inspection/obs061-step1-screenshot-manifest.md`.
- Obs061 H5 exact-root probes use a third append list, `APPEND_EXACT_ROOT_DRESSED`. Each
  REFUGEE-CONTROL/HARPER child parents to the exact failed production root, inheriting its level,
  stats, Icon and DisplayName; mint re-emits the standard CHAOS_Spawn tag (the only tag on these
  roots today). The pair differs only by Name/MapKey/CVRID. The duplicate
  REFUGEE child is required as an A/B/A control because older REFUGEE probe verdicts and obs061's
  strict direct-root captures disagree—without it, a HARPER difference could be a minted-child
  inheritance effect rather than a donor effect. Never add parent/VisualTemplate/Equipment/Icon/
  GeneratePortrait overrides to these probes. Generated totals are 218 nodes / 139 filters; all
  212 old nodes, 136 old filters, 115 live mappings and `ChaosTeams.lsx` stay byte-identical.
  Spec: `tools/test_look_exact_root_probes.py`; scope proof:
  `build/clothing-056/h5-gates/scope-verification.log`.

- Obs062 live labelled A/B/A validated the H5 probe shape on three exact halfling roots: HARPER
  passed strict front/back clothing 3/3, BARE/REFUGEE-CONTROL controls matched, and level/race/
  stats/HP/AC panels matched within each trio. The owner clarified that the controls' asymmetric
  knee opening is intentional rags/commoner clothing. Inherited portraits still mismatch. This is
  direct labelled-probe evidence only—not natural-roll, production-mapping or production-EquipMob
  proof—and did not itself authorize production remapping. The owner subsequently selected exactly
  three roots; see the next bullet. Evidence: observation 062,
  `docs/disposable-text/062-h5-exact-root-harper.log`, and
  `build/clothing-056/production-inspection/obs062-screenshot-manifest.md`.

- Obs062 owner-approved selective source candidate: `TEMPLATE_CVRID_OVERRIDES` names only
  druid_shifter L11, fighter_brute L8 and fighter_dual L11. The raw `ChaosTeams.lsx` delta is
  exactly three CVRID lines (1622/4937/19744), REFUGEE 103→100 and HARPER 0→3; all identity fields
  and the other 100 halfling-melee roots are unchanged. Generated look files stay byte-identical.
  Focused/full/sim/lint/content/boost/pack/treasure/variant/visual gates are green and independent
  review found no blockers. One dev build/install then completed: pak `3a15ab7f…` is installed,
  candidate-identical and fresh-extraction verified; obs063 direct-root live testing then passed
  3/3 strict front/back clothing and 3/3 mechanical-identity checks. Natural-production proof was
  explicitly deferred by the owner; portrait remediation remains open.
  Evidence: `build/clothing-056/pre-harper-three/verification.md` and
  `build/clothing-056/harper-three-install/install-verification.md`.

- Obs063 independently inspected all six installed-candidate direct-root captures: the three approved
  halfling roots have front/back views, no visible bare torso/thighs/knees/legs/feet, and exact
  expected level/race/stats/HP/AC panels (**3/3 clothing and 3/3 mechanics**). Log:
  `docs/disposable-text/063-clothing-6.log` (16,358 B, SHA256
  `24650e8e05caffc2988bfa7ac481d1bd6221553589bb7c07132a89426f967982`); GUID/view mapping and
  hashes: `build/clothing-056/production-inspection/obs063-screenshot-manifest.md` and
  `obs063-screenshot-sha256.txt`. Every spawn explicitly used `PACK=none`, so this proves the
  installed root-template rendering only—not natural rolls or production `EquipMob`. Inherited
  portraits still mismatch; the other 100 roots remain REFUGEE and unauthorized. The log's
  `EnterCombatFailed listener registered` line does not close that separate investigation. Next
  new observation: **064**.
