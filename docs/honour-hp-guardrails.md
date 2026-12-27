# Honour-mode HP guardrails — findings, incident analysis and plan (2026-12-27)

Status: **guardrails B + level gate + party-total budget IMPLEMENTED and sim-verified
offline; merged as PR #53 and shipped in the v4.2 release** (tag `v4.2`). **In-game
verification is still pending** — the beta tester's honour-mode reports are the first
verification (see HANDOVER's v4.2 release entry). Clamp (option A) remains deliberately
deferred per owner. Companion tool: `tools/mob_hp_ranges.py` (deterministic report;
snapshot: `docs/honour-hp-ranges.md`). Logic gate: `tools/sim_hp_gates.py` (54 checks).

## 1. Incident (beta tester report, 2026-12-27)

Honour mode, party level 3, three players: player ~25 HP, Shadowheart 24 HP, Gale 20 HP.
A random patrol of **5 NPCs, all displaying lvl 5, 70–120 HP each, carrying Extra Attack**,
arrived and killed the party in round 1. Owner verdict: unsurvivable by construction.

Player HP cross-check against the vanilla class curve (Shared.pak ClassDescriptions.lsx,
`HP(L) = BaseHp + CONmod + (L-1)*(HpPerLevel + CONmod)`): lvl 3 wizard CON 14 = **20** (Gale ✓),
lvl 3 cleric CON 14 = **24** (Shadowheart ✓). The report is consistent.

## 2. Root cause

Three independent multipliers stacked:

1. **Level mismatch is by design.** `teamLevelFor(base)` = `base + rand(-1..+2)` (Common.lua),
   so a host-level-3 party can face **team mobs up to lvl 5** and **leaders up to lvl 6**
   (`min(base + LEVEL_JITTER + OVERLEVEL_TOLERANCE, …)` = base+3). Native pool picks allow
   `lvl <= base+2`. Wild patrols use the same functions (Wild.lua:786 `teamEntry(role,
   teamLevelFor(base, bump), …)`; pool via `gatedPool`), and Nemesis too (Nemesis.lua:215) —
   one gate change covers all three paths. The tester's "random patrol" matches a **wild**
   pack: honour `wildStackMin/Max = 4..10` members (DIFF_PROFILES, Common.lua).
2. **Wave size ignores party size.** Budget = `hostLevel × rand(2..4) × budgetMul` (honour
   1.5) + up to 2 extra dice; the party knob is only `+15% per member BEYOND 4`. A 3-person
   party draws the same budget as a 5-person one; honour `maxSpawns = 12`. Five lvl-5 mobs
   vs a lvl-3 host is inside the current math (teamCost = ceil(5×0.7) = 4; budget 9–18 + dice).
3. **HP stack on top of already-high bases** (model validated in §3): CHAOST lvl-5 bases are
   50–74, and base *alone* already exceeds the player band (lvl 5 players: 22–55, typical
   d8/d10 @CON14 = 38–44). Honour then multiplies: extended `×1.30 + 3d20` → **68–156**,
   leader VIT3 → up to **193**. The tester's 70–120 sits inside that range.
4. **Extra Attack at team level 5.** UCL class tables grant ExtraAttack at L5, and team
   level 5 is reachable at host level 3 (see 1). Native `ea` mobs are banned at host 1–4 by
   the GATES rows, but CHAOST ea is gated only by the team-level roll. Two attacks/round
   against 20–25 HP players ends the fight in one round regardless of mob HP.

Worst case per host level (honour, extended; full table from `tools/mob_hp_ranges.py`):

| host | player band | max team lvl | team honour max | leader honour max | worst native honour max |
|---|---|---|---|---|---|
| 3 | 14–35 | **5** | **156** | **211** | 135 (Werewolf) |
| 4 | 18–45 | 6 | 169 | 231 | 184 (Elemental Lava) |
| 5 | 22–55 | 7 | 184 | 249 | **297 (Flesh Golem, 182 base)** |
| 8 | 34–85 | 10 | 196 | 260 | 297 (Flesh Golem) |

Note the monster side is *worse* than the humanoid side from host 5 up: the native lvl-4
Flesh Golem (182 base HP) passes the pick gate at host ≥5 (GATES hp caps exist only for host
1–4) and reaches ~297 honour HP. 394 pool entries carry no parsed native level at all, so the
level gate never stops them (only the host 1–4 GATES caps do).

## 3. HP model (findings log — validated)

Stack, in application order (all non-players; players never carry these — `_Hero` replaces
`DifficultyStatuses`):

| layer | core variant | extended variant (v4.0.2+) | source |
|---|---|---|---|
| base | CHAOST: `Vitality` (level-1 pool) + UCL flat per-level `IncreaseMaxHP` grants, levels 1..L. Native: stats Vitality | same | CHAOS_Teams.txt + `tools/ucl_progressions_digest.json`; CreatureDB.lua |
| HEALTHBOOST_HARDCORE (STATUS_HARD = Tactician **and** Honour, via `_Base` DifficultyStatuses) | vanilla `IncreaseMaxHP(30%)` — **core ships zero layer stats** (no `core`/`both` flags exist; `build_variant_stats.py core` emits nothing) | repo override `IncreaseMaxHP(15%);IncreaseMaxHP(1d20)` (flag=`extended` in variant-review/v3-flags.txt) | bg3-vanilla-data Status_BOOST.txt; GustavDev Status_BOOST.txt; verified in v2 builder output |
| CHAOS_HONOUR_BOOST (honour only, Lua `applyHonourBoost`: our spawns at spawn + every enemy discovered in combat) | `IncreaseMaxHP(15%);IncreaseMaxHP(2d20)` | same | CHAOS_Boosts.txt; Common.lua |
| leader (25% of honour waves; wild bosses too) | `CHAOS_VIT_1/2/3` = +20/35/50% | same | Flavor.lua `applyLeaderBuffs` (LEADER_BUFFS=true) |

Model: `HP = base × (1 + Σ%) + Σ dice`; percentages additive on base, dice added after
(owner's documented "~30% + 3d20"). Dice roll once per mob at application and persist in the
save (GOTCHAS §4). **Caveats:** if the engine multiplies percent sources or applies % after
flat dice, results shift a few percent; commit messages say the "engine rolls hit dice" — the
v3.37 observations (+70 = exact UCL_Fighter L1–7 grant sum; pre-fix L5 barb 110 = 53 curve +
57 grants) indicate the flat grants are the whole level-HP grant, but an extra engine dice
roll could not be fully excluded offline.

Validation anchors: pre-v3.39 observation "L5 barbarian 110" = curve 53 + grants 57 exactly;
v3.37 "two d10 L7 +70" = UCL_Fighter L1–7 sum exactly; post-fix owner verdict "roughly half
the HP". Player reference curve reproduces the tester's party HP exactly (§1).

Other observations for the rebalance discussion:
- UCL HP grants **plateau at level 8** for most class tables (Fighter/Barbarian stop at L8;
  Cleric/FourElementsThief run to 12–13) — CHAOST base HP stops growing past L8 for most
  builds (L8–L10 max base stays 105).
- CHAOST base HP exceeds the player band *before any difficulty modifier* (L5: 50–74 vs
  22–55). UCL grants (~9–11/level) dominate the base (51 of 70 at L5 fighter) and cannot be
  removed without dropping `Progressions` (which also carry spells/features/ASIs).
- The pak currently installed in the owner profile contains **no layer stats at all**
  (consistent with core or a pre-v4.0.2 build) — worth confirming which variant the beta
  tester runs, since it changes the stack (core = vanilla 30% flat, no 1d20).

## 4. Item 1 — HP guardrails: options and numbers

Target stated by owner: humanoid NPCs within the player HP range + whatever difficulty boost
exists (+ leader stuff fine). Player band per level is in the script output (§"Player
reference"); lvl 5 = 22–55 (typical 38–44).

**Option A — cap humanoid total HP to player band + difficulty boost.**
- Problem: base HP alone (50–74 at L5) already exceeds the band, and the UCL grant portion
  (51 of 70) is not removable without dropping Progressions. Stats-side Vitality cuts alone
  cannot reach the band.
- Mechanism would need a **Lua-side clamp at spawn**: read the mob's max HP, apply a
  compensating negative-`IncreaseMaxHP` status. Boosts are static per status entry, so this
  needs a tiered status family (e.g. −10/−20/−30% steps) chosen by measured overflow.
  `Osi.GetHitPoints` is proven (obs #018-2); the MaxHp read path (SE entity Health component)
  is **unprobed** — needs a probe first. Negative flat dice are vanilla-proven
  (`IncreaseMaxHP(-2d8)`).
- Alternatively define the target as "player band × difficulty % only, dice excluded/capped" —
  the 3d20 dice (up to +60) are what push otherwise-reasonable bases to 150+.

**Option B — drop CHAOS_HONOUR_BOOST from humanoids only** (owner's alternative).
- One-line change in `applyHonourBoost` (Common.lua): skip CHAOST/humanoid targets. Lua-only,
  no stats regen; reversible.
- Numbers (lvl-5 barbarian, base 74): extended 99–156 → **86–105** (keeps HEALTHBOOST
  15%+1d20); core 109–147 → **96 flat** (vanilla 30%). Still above the player band (38–44
  typical) because the base itself is high — but ~35% lower and no dice on the honour layer.
- Variant: also exclude CHAOST entries from HEALTHBOOST_HARDCORE via explicit
  `data "DifficultyStatuses" ""` in gen_teams.py (field-wise merge: explicit empty clears;
  proven pattern) — stats change, needs regen + repack. Native humanoids (goblins etc.)
  would need per-entry overrides — many entries, higher effort.

**Recommendation:** B now (cheap, reversible, no probe needed) **plus the level gate in §5**
— the gate is what actually prevents the TPK; HP guardrails alone do not stop five lvl-5
ExtraAttack mobs from deleting a lvl-3 party even at 60 HP each. Option A (clamp) as the
structural follow-up once the MaxHp read path is probed; a base-HP rebalance (gen_teams hp
curves) is the other structural lever and needs an owner decision on target bands.

## 5. Item 3 — level gate: options

Current gates (parsed from source by the script): `teamLevelFor` = host+rand(−1..+2) capped 12
(host ≤ 2: never above host); team leaders ≤ host+3; native picks ≤ host+2 (despawn > host+3);
GATES hp/ac/stat caps + ea ban exist only for host 1–4; heavy types (Dragon/Giant/Celestial)
need host ≥ 5; team mode needs host ≥ 3.

- **(a) Literal owner ask:** any mob of level ≥ 5 only when host ≥ 5. Implement in
  `teamLevelFor` (cap at 4 while host < 5), `passesGate` (native lvl ≥ 5 requires host ≥ 5),
  and the leader `llvl` cap. Keeps the −1..+2 jitter below 5.
- **(b) Stricter:** mob level ≤ host level always (drop the positive jitter). Biggest feel
  change; also nerfs high-level casters that are currently fine.
- **(c) ExtraAttack-targeted:** gate any mob that carries Extra Attack — native `ea` flag,
  CHAOST team level ≥ 5 (UCL grants ExtraAttack at L5) — on host ≥ 5. Stops the
  double-attack meat while letting high-level squishies appear early.
- All three are single-point changes in Common.lua (`teamLevelFor` / `passesGate`) that
  automatically cover reinforcement waves, wild patrols (Wild.lua:786) and Nemesis
  (Nemesis.lua:215). The despawn guards (host+3) stay as the safety net.
- **Optional additional guardrail (owner's call):** scale wave budget by party size —
  currently a 3-person party draws the same budget as a 5-person one (party knob only counts
  members beyond 4). E.g. multiply budget by `party/4`.

**Recommendation:** (a) or (c) — (c) targets the actual lethality (Extra Attack) with the
smallest behavior change; (a) is the literal ask and simpler to reason about. Combine with
option B from §4.

## 6. Item 2 — deterministic HP range script (delivered)

`tools/mob_hp_ranges.py` — run from repo root:

```
python3 tools/mob_hp_ranges.py [--variant core|extended|all] [--level N] [--md REPORT.md]
```

Prints, for levels 1–12, deterministically (no dice rolled — exact min/avg/max):
- player reference band (vanilla class curve × CON 10/14/16),
- **humanoids** (CHAOST): base min/avg/max across available builds, then progressive
  honour stacks per variant (+HEALTHBOOST → +HONOUR_BOOST → +leader VIT3),
- **monsters** (native pool) by native level tag: base ranges, ea counts, GATES-aware
  first-host-level, same progressive stacks,
- worst case per host level (beefiest allowed native, max team level, leader max, player band),
- current spawn-level gates vs host level.

All inputs are repo-local read-only files (CHAOS_Teams.txt, ucl_progressions_digest.json,
CreatureDB.lua, CHAOS_Boosts.txt, vanilla + GustavDev Status_BOOST.txt, v3-flags.txt,
Common.lua/Chaos.lua constants). Snapshot of full output committed at
`docs/honour-hp-ranges.md`; regenerate after any stats/Lua change.

## 7. Branch / merge notes

- Another agent is actively committing on `feat/override-file-probe` in the shared working
  tree (HEAD moved during this session). To avoid any disruption, this work was committed
  **via git plumbing on a new branch `fix/honour-hp-guardrails` based off HEAD** — the shared
  working tree, index and branch were never touched (no checkout, no `git commit` in the
  shared tree, which would have swept up the other agent's uncommitted changes).
- Commit 1 adds **new files only** (`tools/mob_hp_ranges.py`, `docs/honour-hp-guardrails.md`,
  `docs/honour-hp-ranges.md`); commit 2 modifies `Common.lua`/`Chaos.lua`/`Wild.lua` and adds
  `tools/sim_hp_gates.py`. Merge expectation: commit 1 clean; commit 2 may conflict if the
  other branch edits the same Lua functions — resolve by keeping both changes (they touch
  different functions).
- A pointer entry in `docs/HANDOVER.md` should be added by whoever merges (that file is
  mid-edit by the other agent; editing it here would conflict).

## 8. Implemented (commit 2) — owner decisions 2026-12-27

Owner picked: **B now, A later** (HP) and **literal lvl5 gate + budget from total party
levels, no lower boundary** (gate/budget; "1-2 players and 8-10 players must both work").

- **Guardrail B** — `applyHonourBoost(guid, skipHumanoid)` (Common.lua): humanoids skip
  CHAOS_HONOUR_BOOST. Callers pass the flag when they know the type (CHAOST team spawns in
  Chaos.lua/Wild.lua via the `CHAOST_` id prefix; typed world enemies via `t == "Humanoid"`);
  otherwise the race is read live (`Osi.GetRace` + `HUMANOID_RACES`, mirrors RACE_TO_TYPE).
  Unknown/unreadable races fail OPEN (boost kept). Nemesis spawns are CHAOST humanoids and
  skip via the race read. Monsters keep the boost.
- **Level gate** — `levelGateCap(base, lvl)` (Common.lua): no lvl >= 5 while host < 5.
  Applied in `teamLevelFor` (incl. wild boss/leader bumps), `targetLevelFor`, the pool
  leader roll (Chaos.lua), and `passesGate` (native lvl >= 5 requires host >= 5).
  Spawn-time backstops in `spawnCreature` (Chaos.lua) and `spawnWildMob` (Wild.lua, outside
  the fixedLevel exemption) despawn any lvl >= 5 mob vs host < 5 — catches fixed-level
  templates that ignore the variable caps.
- **Budget from total party levels** — `partyLevelTotal` (sum of `Osi.GetLevel` over
  DB_Players, with fallback), `waveBudgetFor(total, roll, mul)` = floor(total x roll x mul /
  PARTY_REF), PARTY_REF = 4 (a 4-person same-level party is exactly on the old formula).
  `waveBudget` (Chaos.lua) uses it; the old PARTY_KNOB (+15% per member beyond 4) is
  removed as superseded. Extra-die bonuses scale the same way. **No lower boundary**:
  solo lvl 1 can roll budget 0. Wild group size scales via `partyScale(base)`
  (total / (4 x hostLevel), applied after tier bonuses, floor 1, cap 12 unchanged).
- **Verification (offline, lupa harness)**: new `tools/sim_hp_gates.py` — 54/54 checks
  (gate caps over 300 rolls per level, passesGate matrix, party totals/scales/budget
  incl. the no-floor case, honour-boost skip matrix, parse of all modified files).
  Existing suite re-run against a shadow tree carrying the modified files: 19/20 sims
  pass (difficulty_probe 29/29, reach_gate 22, wild_monitor 74/74, tune, per_round,
  reinforce_odds, rounds 65, nemesis, ownership 18/18, load_work 20/20, bootstrap_vars
  12/12, gear_sweep 18/18, join_toast 35, leader_names 21/21, panel_toggle, persist_probe
  19/19, storage_backend 33/33, support_arrows; lint_lua 17 files 0 errors).
  `sim_pack_pick` fails IDENTICALLY on the unmodified baseline (pre-existing divine.sh
  argument mismatch in this environment — unrelated to this change).
- **Pending**: in-game verification on the shipped v4.2 build or an exact authorized
  variant pak (honour playtest: confirm no lvl >= 5 mobs vs host < 5, humanoids without
  CHAOS_HONOUR_BOOST, wave sizes
  tracking party total levels, and that `Osi.GetRace` reads correctly on fresh spawns —
  if it reads stale, the explicit skipHumanoid flags already cover CHAOST spawns).
  Option A (spawn-time HP clamp to player band) deliberately deferred; needs a MaxHp
  read probe first (Osi.GetHitPoints proven, MaxHp path unprobed) plus a tiered
  negative-IncreaseMaxHP status family.
