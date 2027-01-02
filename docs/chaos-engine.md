# Chaos engine — state and internals

Moved verbatim from AGENTS.md on 2026-12-30 (PR #72), with one fix:
the original current-version line said v4.0 and was stale (v4.7 is current) — version
now lives in meta.lsx Version64 / the latest git tag; per-version history in
git log --grep=v. The stale line is corrected in place below.

---


SE Lua mod `mods/chaos-reinforcements/` (pak, Script Extender v33): combat
reinforcements + wild ambushes + CHAOST team composer; current version = see
`meta.lsx` Version64 / the latest git tag (this line said "v4.0" when moved from
AGENTS.md on 2026-12-30 — stale; v4.7 was current then)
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
(GOTCHAS §4). v4.8.1: the five WAVE knobs lost their panel shouts (owner: clutter) — they are
console-only now (`!chaos_tune`); the panel keeps the nemesis tier + revert shouts.
Console commands: `docs/console-commands.md` — its §1 at-a-glance table is the authority
(one row per live command; grep that table rather than enumerating them here).
Per-version history: `git log --grep=v3`. Open items: `docs/HANDOVER.md`.


---

## Shared spawn protection — Act 2 Shadow Curse (source `82661a6`, live pending)

The damaging condition is a five-status chain (`SCL_SHADOW_CURSE` + `_1.._4`), not a
single removable debuff. Hidden `CHAOS_SCL_CURSE_GUARD` carries five targeted
`StatusImmunity` boosts and is applied immediately after `CreateAtObject` in reinforcement,
wild, and nemesis gameplay spawns on exact `^SCL_` levels. Non-SCL levels, vanilla mobs,
direct diagnostic probes, `SCL_AREA`, travel, Moonshield, and UNDEAD mechanics are unchanged;
there is no plain `RemoveStatus` or runtime `SetTag`. Bounded active+applied readbacks allow
one repair on confirmed failure and end in a persistent WARNING. Engine clearance, initial
pre-Lua ticks, level transitions, and save persistence remain live-test items. Full mechanism:
`GOTCHAS.md` §26; current evidence/runbook: newest `HANDOVER.md` entry and
`build/scl-curse-guard/live-runbook.md`.

## Nemesis party (recurring named rival team — `Server/Nemesis.lua`)

Roster-persisted named party (ledger `ChaosNemesis`, 12-member cap, identity continuity)
that spawns as a composed CHAOST class team. Two automatic channel slots: **exploration**
(out of combat; after all shared gates, a d100 rolls **80% visible / 20% hidden ambush**.
Both spawn 30–40 m out and aggro at 12 m; budget spends on aggro into one shared usage
slot) and **crash** (joins an ongoing fight on CombatStarted, spends at spawn into its own
slot). Visible exploration has no AMBUSHING/INVISIBLE status, CanJoinCombat 0, detect timer,
or Perception roll; hidden ambush keeps the passive Perception reveal at 20 m. The legacy
`ambushUsed` field/ledger position means the shared exploration slot, so the five-field
`ChaosNemesisTrigger` format is unchanged. Per-level budget + XP gates (34% / 67%) persist
in that ledger. Every member carries the death→resurrect→flee→despawn chain.

- **Variant gate** (`nemesisEnabled()`): v4.4 dev-only hotfix (P1 town spawns) →
  **2026-12-30 enabled on dev + extended, core stays out**, behind the shared location
  gate below. All nemesis content (Lua, CHAOST templates) ships in every variant — only
  this Lua check gated it.
- **Location + candidate-position gates**: wild + automatic nemesis pass
  `ChaosLocationGate(..., { anyCrime = true })`; the owner-approved v5.4 beta allowlist is
  `^WLD_` + `^SCL_` (Act 1 + Act 2, not the undecided spawn-unless-safe policy), and any
  confirmed non-empty host crime region blocks. Automatic
  reinforcement waves use `ChaosCrimeRegionGate` on the host + every enemy anchor. The legacy
  character read still treats nil/empty/boolean/thrown values as unconfirmed rather than inventing
  a crime string, but missing shared helpers now fail closed on automatic paths.
- **Spawn-point geometry**: `Common.lua ChaosCrimeSpawnGate` independently checks live
  `ServerCrimeRegionTrigger`/`TriggerArea` geometry with a conservative 1 m-radius, 3 m-upward
  capsule (box/polygon/sphere/AABB), validating reconstructed bounds against engine
  `field_40`/`field_4C` within 0.1. Missing/malformed/uncertain geometry fails closed; a confirmed
  hit beats an earlier unreadable trigger. Wild spot selection, nemesis centres/members, and
  reinforcement host/anchors all opt in. This is a crime-trigger safety signal, not proof of
  faction standing or a universal safe-haven classification.
- **Final placement**: requested positions are checked before creation, then
  `ChaosCrimePlacementWatch` performs bounded repeated final-position reads (wild/nemesis stable
  near-target reads; reinforcement repeated readable reads because combatants move). Movement or
  an incomplete settle window alone never deletes: the last readable position is geometry-gated
  and the uncertainty is logged; unreadable positions/geometry still fail closed. Rejection
  cleanup distinguishes deleted/corpse/unknown, preserves corpses, and keeps uncertain cleanup
  registered. Explicit console force routes bypass the automatic candidate/final gates but keep
  diagnostic-only placement reads where they existed. Current offline gates and remaining live
  risks: `GOTCHAS.md` §24 and the newest `HANDOVER.md` entry.
- **Tiers** (owner 2026-12-30; v4.8.1 adds Off): in-game knob `Chaos Tune: Nemesis Tier`
  (panel shout or `!chaos_tune nemesis`) — Easy / **Normal (default = the playtested sweet
  spot)** / Hard / **Off**. The shout's name shows the current setting (runtime loca
  override, v4.8.1). Easy: team levels −2 (`teamLevelFor(base, -2)`), budget rand(0–1) with
  a pity counter (ledger `ChaosNemesisPity`; a zero-spawn level forces the next budget roll
  ≥1 — guarantees the roll, not the encounter), both out-of-combat variants disabled
  (crash only). Hard: levels +2, else Normal. **Off (v4.8.1)**: fully inert — no triggers,
  no force spawns, no budget/pity accrual while off (the gate zeroes `NEM_TRIG.level`
  before the upkeep; the ledger line survives for same-level re-enable); a waiting
  unengaged exploration party (visible or hidden) is cancelled on the next heartbeat
  (no spend); an active party finishes the fight (disengage/TTL cleanup owns it).
  Read at trigger time via `TuneNemesisTier()`; persists per difficulty like other knobs
  (positions persisted by INDEX — append only, GOTCHAS §18).
- Sims: `tools/sim_nemesis.py` (80/20 boundaries, shared-slot spending, visible/hidden
  placement and engagement, stale-detect disarm, tiers/pity/location/Off),
  `tools/sim_location_gate.py`. Console reference: `docs/console-commands.md` §1
  `!chaos_nemesis` row + §3.22.
