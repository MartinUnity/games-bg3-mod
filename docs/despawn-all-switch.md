# In-game "despawn all our spawned mobs" switch — feasibility investigation (2026-12-27)

Owner ask: a player-facing way to despawn every mob this mod spawned — both not-yet-
encountered packs and mobs in direct combat — so testing can continue without restarting
and replaying the tutorial. Must be invocable from the game UI, not the Lua console.
Status: **investigation only, no code written.** Branch: `feat/despawn-all-switch`
(off main after PR #53 merged the v4.1 guardrails).

## Short answer

**Yes, it can be invoked directly from the game** — the settings panel pattern is proven
and documented (CHAOS_Config.txt: *"Adding an option = one shout in CHAOS_Spells.txt + one
UnlockSpell() in the Boosts"*). A new shout button on the host's action bar, behind the
existing panel toggle, with a `CastedSpell` listener in Lua. No console needed.

**The despawn itself is proven for out-of-combat spawns** (owner verdicts in
console-commands.md §3.8: temporary actors despawn clean, gear goes with the actor, no
stripping needed). **The one unproven piece is instant despawn of mobs that are IN
COMBAT** — the existing proven pattern (`ScheduleOverlevelDelete`) deliberately defers
combatant deletion to outside combat. That needs one in-game probe before the feature
shape is final (see §4).

## 1. Invocation route (proven pattern, no UI code)

The settings panel (v3.91/3.92, Toggle.lua + CHAOS_Config.txt) is exactly the route the
owner remembered:

- One toggled passive `Passive_CHAOS_Config` on the **host's** action bar (granted by
  Toggle.lua `grantAll`, host-only, retried after load) applies status `CHAOS_CONFIG_MENU`.
- That status' `Boosts` are `UnlockSpell(...)` entries — each one makes a shout appear as
  a button while the panel is open; toggling off removes them. Save-safe, no AddSpell.
- Lua side: `Ext.Osiris.RegisterListener("CastedSpell", 5, "after", ...)` matches the
  spell name and runs the action (Toggle.lua `flip()` pattern); feedback via `Announce()`
  toast + tooltip Description swap + the shout's combat-log entry.
- Adding the option = 1 shout entry in `CHAOS_Spells.txt` (SpellType Shout, Self target,
  ImmediateCast) + 1 `UnlockSpell(Shout_CHAOS_...)` in CHAOS_CONFIG_MENU's Boosts +
  loca handles (DisplayName/Description) + the CastedSpell branch.
- Console twin as recovery route (repo convention: every panel option has a `!chaos_*`
  command, e.g. `!chaos_toggle` / `!chaos_menu`): `!chaos_despawn` calling the same Lua
  function. Console commands work without re-packing; the panel button needs a repack.

## 2. What "all mobs we spawned" enumerates today (live enumeration proven; despawn registry-only)

The 2026-12-27 conclusion that the SE API had **no world-wide entity iterator** was based on
the abbreviated v30 vendored document and is superseded. OBS034 live-proved the registered
server commands from `1734a16` / `e0fd58f` on installed Extended `e4d7a816…`:
`GetAllEntities`, `GetAllEntitiesWithComponent`, `GetAllEntitiesWithUuid`,
`GetEntitiesAroundPosition`, `HandleToUuid`/`UuidToHandle`,
`Ext.Vars.GetEntitiesWithVariable`, and `Ext.Timer.ClockEpoch` all answered as functions.
ServerCharacter and around-position handle→GUID routes had zero errors; nine production spawns
raised the global scan exactly +9. Raw console Lua remains the client VM.

**Current production despawn is still unchanged and registry-only.** The live API proof does
not establish tagged-orphan coverage, and the current `CHAOS_Spawn` ownership tag is broken:
registry-positive queries returned nil and the real component lacked the tag. Local `bd841a2`
adds a supervised server set/clear probe, but it is not installed. Do not wire world enumeration
or tag sweeps into despawn until that probe and a separately approved production design settle
the ownership channel. `!chaos_log` remains a read-only registry/ledger union, not a despawn
source expansion. See GOTCHAS and `console-commands.md` §3.19–§3.20.

| Source | Where | Covers |
|---|---|---|
| `SPAWNED` registry | Common.lua (`markSpawned`/`isSpawned`, in-memory, both guid shapes) | every wave + wild + nemesis spawn this session |
| `CHAOS_Spawn` tag | `tagAsOurs`/`isOurs` — **BROKEN in OBS034; old save-persistence claim disproven** | no proven coverage; real `TagComponent` lacked the tag and registry-positive `IsTagged` returned nil |
| wild `groups` table + `ChaosGroups` ledger | Wild.lua (`GROUP_LEDGER_VAR`) | wild pack members, incl. adopted-after-load |
| nemesis roster | Nemesis.lua `ChaosNemesis` ledger + `NEM_ACTIVE` | nemesis party members |
| gear ledger owners | Common.lua `ChaosLeakedGear` (`item|owner` entries) | any spawned mob that was equipped (owner guids) |

Design consequence: despawn-all = union of the working registry/ledger sources, dedup by raw
guid. Current limitation: a spawn whose registry entries were all lost (very old save) can be
missed. The old tag fallback cannot be relied on to recover it—OBS034 disproved the claim that
`CHAOS_Spawn` arrives/persists. `!chaos_identityprobe` is installed and live-proven for bounded
enumeration, but is not wired into despawn; `!chaos_log` also remains a registry/ledger union
rather than a world scan. Local `bd841a2` is the next supervised tag diagnostic, not a production
fix.

**Filestore follow-up (owner suggestion, checked 2026-12-27):** the profile
`Script Extender/` dir holds `ChaosReinforcements.log` (current session only — overwritten
every session), `ChaosReinforcements.settings` (panel state), `ChaosReinforcements.tune`,
`Chaos_root_templates.txt` (32k template GUIDs, not spawn instances), `Chaos_gear_dump.txt`
(one-shot v3.39 probe: item guids + **owner guids** of equipped spawns — probe-scoped),
`Chaos_leak_persist.txt` (actor+item guids, only while the persist probe runs; currently
empty), `Chaos_race_dump.txt`, `Chaos_probe.log`. Installed checkpoints `1734a16` / `e0fd58f` add
`Chaos_identity_probe.txt` (bounded live server-VM enumeration evidence) and `Chaos_spawn_log.txt`
(deterministic registry/ledger union + live reads); both are diagnostic reports, not despawn
registries. Local `bd841a2` adds the overwritten-per-run `Chaos_tag_probe.txt`, but is not
installed. The **ledgers themselves are NOT files** —
`readLedger`/`writeLedger` (Common.lua) store them as savegame mod variables with a
user-variable fallback on the host (`ChaosUL_*`), probed at runtime via
`resolveBackend()`/`storeRead`/`storeWrite`. Conclusion: the filestore gives supplementary
clues (log lines carry spawn guids within the session; the gear dump proves owner guids
were recorded for equipped spawns) but is not a spawn registry — the registry union in §2
remains the enumeration design, and the savegame ledgers are readable at runtime through
the existing ledger helpers, so no filestore parsing is needed.

## 3. Despawn mechanics — what is proven

- Our spawns are **`_Temporary` actors** (CreateAtObject arg 3 = 1) and
  `Osi.RequestDeleteTemporary` is the clean route. Owner verdicts (console-commands.md
  §3.8, 2026-11-29/30): `temp` — *"despawns, leaves nothing behind. Our delete paths
  (wild TTL expiry, over-level ladder) are clean; no gear stripping needed"*; `perm` —
  RequestDeleteTemporary is **ignored for non-temporary** actors (so `_Temporary = 0` is
  not a cleanup route); `kill` — our own corpse reap takes the loot with it, clean.
- `reapGroup` (Wild.lua) already implements "despawn a whole group": per member,
  `RequestDeleteTemporary` + `ReapOwnedGear(guid)` (Common.lua — deletes only items this
  mod created, per the `ChaosLeakedGear` ledger), dead members' corpses are left
  (`isDeadGuid` → kept).
- `ScheduleOverlevelDelete` (Common.lua) is the proven **combatant** pattern: check
  `Osi.IsInCombat`; if in combat, retry outside combat at 3 s / +10 s / +30 s / +90 s and
  log a STUCK survivor. Built because *"deleting a fresh char can crash (2026-11-02
  lesson), and deleting a combatant is worse"* (GOTCHAS / Common.lua comments).
- Settle guard: a freshly created actor reads HP = -1 until it settles (~1 s, obs #018) —
  any delete sweep must respect a settle delay for just-spawned mobs.

## 4. The one open technical question: instant despawn of IN-COMBAT mobs

The ladder defers combatant deletion until the mob is out of combat — but a panic button
mid-fight needs them gone *now*, and as long as they exist and are hostile, the fight
continues (chicken-and-egg for the ladder). Evidence that in-combat delete is refused:
the 2026-11-01 lesson behind the ladder — *"the single deferred delete found them already
in combat (SetFaction(EVIL) had dragged them in) and skipped forever"*. Not fully proven
for `_Temporary` actors specifically.

**Probe before implementing** (extends the proven `!chaos_leak` pattern): spawn one
_temporary mob, `SetFaction(EVIL)` + `SetHostileAndEnterCombat` so it is genuinely in
combat, wait for settle, call `Osi.RequestDeleteTemporary` immediately, then log
`IsDestroyed` / position / `IsInCombat` after ~1 s. Outcomes and fallbacks:

- **Delete works in combat** → simplest feature: sweep = immediate RequestDeleteTemporary
  per mob + ReapOwnedGear + registry/ledger cleanup.
- **Delete refused in combat** → fallback designs, in order of preference:
  1. **Leave-combat-then-delete**: if an Osiris primitive can pull the mob out of combat
     first (candidate to probe: `Osi.RemoveFromCombat` / `SetCanJoinCombat(0)` +
     combat-group removal — existence unverified on this build), then delete immediately.
  2. **Kill-then-reap**: damage to 0 (the §3.8 `kill` route is proven clean for gear) —
     but this grants XP/loot and fires death chains; the nemesis phase-3 chain
     (IsDead poll → Resurrect → flee) must be disarmed first (`NEM_ACTIVE` cleanup), and
     the owner must accept XP/loot semantics. This is the "kill-all" variant of the ask.
  3. **Ladder-defer** (current proven pattern): mobs vanish when the fight ends — does
     NOT solve the mid-fight panic case; only acceptable as a secondary behavior.

## 5. Hygiene requirements (so a load cannot resurrect or double-count)

A despawn-all must clear every structure that remembers the mobs, or the v3.59 lesson
("every load stacks another 3 packs") repeats:

- `SPAWNED` registry entries (Common.lua) — drop the guids.
- wild `groups` table + `ChaosGroups` ledger — remove reaped groups (reapGroup callers
  already do this; the sweep must too).
- `ChaosLeakedGear` ledger — `ReapOwnedGear(guid)` per mob handles its entries.
- `ChaosLeaderNames` ledger — leader name entries for despawned leaders.
- Nemesis: `ChaosNemesis` roster + `NEM_ACTIVE` — and **disarm the phase-3 death chain**
  (the 500 ms IsDead poll would otherwise try to Resurrect deleted guids; pcall-guarded
  but noisy).
- Tags: the old assumption that `SetTag` adds a persistent `CHAOS_Spawn` is **disproven by
  OBS034**; do not design cleanup around that channel. Local `bd841a2` tests one GUID-suffixed
  candidate with server-side `SetTag`/`ClearTag` and actual component readback, but is not
  installed and is not a production change. Cleared registries/ledgers remain the current
  hygiene mechanism; any future tag fallback needs proven write, removal, and persistence.
- Corpses: decide explicitly — leave them (current reapGroup behavior) or reap them too
  (§3.8 kill mode proves corpse reap is clean). Owner call.

## 6. Proposed implementation shape (when the probe answers §4)

1. `DespawnAllSpawned(opts)` global in Common.lua: enumerate per §2, settle-guard,
   per-mob delete route per §4 outcome, `ReapOwnedGear` per mob, registry/ledger cleanup
   per §5, summary log + `Announce()` toast ("Chaos: N spawned mobs despawned").
2. Panel button: `Shout_CHAOS_DespawnAll` in CHAOS_Spells.txt + `UnlockSpell` in
   CHAOS_CONFIG_MENU Boosts + loca handles + CastedSpell branch (Toggle.lua pattern).
3. Console twin `!chaos_despawn` (works without repack; also the probe vehicle for §4).
4. Gates: new sim (sim pattern — drive the real Common.lua against stubbed Osi:
   enumeration union, dedup, ledger cleanup, in-combat routing) + update
   docs/console-commands.md §1 table + §2 panel description.
5. Semantics decision for the owner: **despawn** (no XP/loot, clean — recommended) vs
   **kill** (XP/loot + death chains — the "kill-all" wording in the ask). The panel
   button should be despawn; a kill variant only if wanted.

## 7. Risks

- Deleting a fresh char can crash (2026-11-02) → settle guard mandatory.
- In-combat deletion unproven (§4) — the feature's critical path.
- Delete vs save: `_Temporary` actors persist in saves (§3.8 persist mode); deleted ones
  should stay deleted, but a save taken mid-sweep needs an in-game check.
- Nemesis death-chain disarm must happen before any kill-route despawn.

## 8. Probe implemented (2026-12-27) — RUN, in-combat delete WORKS (obs #020)

- `Server/DespawnProbe.lua` (new, required from BootstrapServer.lua after Nemesis.lua):
  `!chaos_despawnprobe [control|incombat|prims]`. Spawns the E8b-proven wolf template as an
  untagged/unregistered `_Temporary` actor at the host; `incombat` (default) additionally
  SetFaction(EVIL) + SetHostileAndEnterCombat, waits 2 s realtime settle, logs IsInCombat,
  calls `Osi.RequestDeleteTemporary` immediately, readbacks (IsDestroyed/IsInCombat/
  position/HP) at +1 s and +3 s, logs a RESULT line, and arms `ScheduleOverlevelDelete`
  cleanup if still alive. `control` = same without combat (proven route). `prims` = dump
  `type()` of RequestDeleteTemporary/RequestDelete/RemoveFromCombat/SetCanJoinCombat/
  GetHitPoints (fallback-route reconnaissance). Also dumps primitive existence at the start
  of every run.
- Offline gate: `tools/sim_despawn_probe.py` — **17/17 checks** driving the real
  DespawnProbe.lua + Common.lua against stubbed Osi/timers (call sequence, _Temporary=1
  arg, combat entry, delete attempt, readbacks, RESULT lines, cleanup ladder on refusal,
  control mode, BootstrapServer require + parse).
- Semantics confirmed with owner: **despawn, not kill** (no XP/loot).
- Pak built + installed from this branch (workspace-only route, no layer stats — matches
  the currently installed pak's shape); backup of the previous pak kept next to it as
  `ChaosReinforcements.pak.pre-probe-backup` (non-.pak extension so the game ignores it).
- **In-game steps for the owner** (game reload picks up the new pak):
  1. Load a save somewhere safe (the incombat wolf is hostile if the delete is refused).
  2. Open the SE console (~) and run `!chaos_despawnprobe control` → expect
     `RESULT: control - DELETED`.
  3. Run `!chaos_despawnprobe incombat` → read the RESULT line:
     - `DELETED (in-combat delete works)` → feature shape = immediate sweep (§6 step 1).
     - `STILL ALIVE` → in-combat delete refused → implement a fallback (§4), and check the
       `prims:` line for whether RemoveFromCombat exists.
  4. Also run `!chaos_despawnprobe prims` and note which primitives exist.
  5. Read the log: `tail -f ".../Baldur's Gate 3/Script Extender/ChaosReinforcements.log"`
     (all `despawnprobe` lines; the console window itself shows nothing).
  6. Restore the previous pak afterwards if desired: delete the installed
     `ChaosReinforcements.pak` and rename `ChaosReinforcements.pak.pre-probe-backup`
     back to `ChaosReinforcements.pak` (or re-run the normal pack/install route).

### Probe RESULT (owner run, obs #020 = docs/disposable-text/020-test-despawning-mobs.log)

- `control`: wolf deleted cleanly (`RESULT: control - DELETED`).
- `incombat`: SetFaction + SetHostileAndEnterCombat both true, combat started (6
  participants, round clock fired), pre-delete `incombat= 1`, then
  `RequestDeleteTemporary returned ok= true` and **the combat ENDED at the same second as
  the delete** (removing the enemy terminated the fight); +1 s `destroyed= 1` →
  `RESULT: incombat - DELETED (in-combat delete works)`. **The critical open question of
  §4 is answered: instant in-combat despawn works.**
- `prims`: `RequestDeleteTemporary`/`RequestDelete`/`SetCanJoinCombat`/`GetHitPoints` =
  userdata; **`RemoveFromCombat` = nil (does not exist on this build)** — not needed.
- Quirk: `IsDestroyed` **throws** on a living actor (returned 1 only after deletion) →
  liveness must be read with `Osi.IsDead` (the reapGroup/isDeadGuid precedent), never
  `IsDestroyed`.
- Live sweep targets seen in the same log: 3 persisted wild groups adopted on load, gear
  ledger with 7 entries, 3 leader names, one dead CHAOST corpse — a real sweep test bed.

## 9. Implemented (v4.2, 2026-12-27) — despawn-all switch

Owner decisions implemented: **despawn, not kill**; **reap our corpses too** (vanilla never
touched); **nemesis sweep + full reset**.

- `Server/DespawnAll.lua` (new, required from BootstrapServer.lua after Nemesis.lua):
  `DespawnAllSpawned(opts)` — opts.corpses (default true), opts.nemesis (default true).
  Order: nemesis disarm/reset FIRST → enumerate the union (nemesis guids ∪ wild group
  members ∪ spawned registry ∪ gear-ledger owners), dedup by raw guid keeping every
  original shape as an alias (ReapOwnedGear matches the owner string verbatim), skip the
  host → per guid: `Osi.IsDead` liveness, live → `RequestDeleteTemporary`, dead → corpse
  reap only when opts.corpses, `SetOnStage(guid, 0)` fallback on refusal (the nemesis TTL
  sweeper's proven primitive; Osiris CALLs return nil even on success, only explicit false
  = refusal) → `ReapOwnedGear` per alias + `ForgetSpawned` + `ForgetLeaderName` →
  `WildClearGroups()` → summary log + `Announce()` toast.
- Exports added: Common.lua `RawGuid` / `SpawnedRegistryGuids` / `ForgetSpawned` /
  `GearLedgerOwners` / `ForgetLeaderName`; Wild.lua `WildGroupsSnapshot` /
  `WildClearGroups` (also nils `pendingEngage`, persists the now-empty ChaosGroups ledger);
  Nemesis.lua `NemesisSweepReset` (collects NEM_ACTIVE ∪ nemAmbush.members ∪ FLEE_ARMED,
  nils the waiting ambush — nemesisReset does not clear it — then calls the local
  `nemesisReset()` which disarms FLEE_ARMED/NEM_ACTIVE/nemPartySince and clears the
  ChaosNemesis + ChaosNemesisTrigger ledgers and NEM_TRIG state).
- Panel: `Shout_CHAOS_DespawnAll` in CHAOS_Spells.txt (icon `Spell_Abjuration_DispelMagic`,
  verified present in vanilla stats) + `UnlockSpell(Shout_CHAOS_DespawnAll);` appended to
  the CHAOS_CONFIG_MENU Boosts in CHAOS_Config.txt + two loca handles in
  Localization/English/ChaosReinforcements.xml (minted with the gen_teams.py LOCA_NS
  scheme) + a CastedSpell listener in DespawnAll.lua (Toggle.lua pattern). The panel
  description loca was also updated (it still said "two switches" although the tune knobs
  existed). Console twin: `!chaos_despawn [nocorpses] [nonemesis]`.
- Cosmetic fix: DespawnProbe.lua RESULT messages are now mode-aware (control no longer
  claims "(in-combat delete works)").
- Gates: `tools/sim_despawn_all.py` — **52/52 checks** (nemesis-before-delete ordering,
  union/dedup across guid shapes, host skip raw+named, alive/corpse routing, corpses=false,
  nemesis=false, SetOnStage fallback + refused counting, ReapOwnedGear/ForgetSpawned/
  ForgetLeaderName per guid, WildClearGroups after deletes, toast, console + panel
  listener wiring, real Common.lua exporter round-trips against the real ledger backend,
  parse + stats/loca wiring checks). Full suite on the branch export tree: all 22 sims
  pass (incl. sim_wild_monitor 74/74, sim_nemesis, sim_hp_gates 54/54, sim_despawn_probe
  17/17), lint_lua 19 files 0 errors, validate_treasure 0 errors, check_pack_entries PASS,
  content audit PASS (SpellData new 9 = +1 shout).
- **Nemesis re-arm note** (answered during implementation): after the sweep the nemesis
  system is NOT disabled — the trigger ledger and budget are cleared, so it re-arms fresh
  on its next trigger roll. The switch resets it; disabling it stays a separate concern.
- **Limitation** (current production design): mobs that are ours but in NO registry (true
  orphans from old saves) cannot be enumerated by the existing registry union. World-enumeration
  APIs are now live-proven (§2), but they are not wired into despawn and the old `CHAOS_Spawn`
  recovery tag is broken; local `bd841a2` is the next supervised server diagnostic, not installed.
- In-game test steps (pak built + installed from this branch, previous pak backed up as
  `ChaosReinforcements.pak.pre-despawnall-backup`):
  1. Reload the game/load a save — the obs #020 save is ideal (3 wild packs + gear + a
     corpse live).
  2. Open the settings panel (Chaos: Settings Panel toggle) → cast **Chaos: Despawn All**,
     or run `!chaos_despawn` in the SE console.
  3. Expect the toast `Chaos: despawned N mob(s) + M corpse(s) …` and the packs/corpses/
     gear gone; `!chaos_up` should show 0 packs; the log lists every delete.
  4. Save + reload: nothing may come back (ledgers cleared); new waves/packs spawn normally
     afterwards (the engines themselves are untouched).

### In-game VERIFIED (owner, 2026-12-27)

Owner cast the panel button **Chaos: Despawn All** in multiple saves: both the wild packs
and the nemesis party were removed in one cast. That exercises the two riskiest paths
live — the wild-group registry sweep (tracked + adopted groups, ledger clear) and the
nemesis disarm chain (no resurrect/flee after the delete). Still unconfirmed in-game:
save+reload immediately after a sweep (ledgers are cleared by design, so nothing should
come back — worth one explicit check) and the console twin `!chaos_despawn` (panel route
verified; same `DespawnAllSpawned({})` code path).
