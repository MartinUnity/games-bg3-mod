# Backlog — could-look-into notes

Small parking lot for observations and half-ideas that are NOT worth fixing right now,
so they don't get lost. Move items to HANDOVER "Open right now" (or resolve them)
when they graduate. Date each entry; delete when done or rejected.

## PRIO 1 (owner 2026-12-28 — start prioritizing; these three lead)

- **P1 — Rework the UCL flat IncreaseMaxHP grants, then re-introduce HEALTHBOOST for
  humanoids** (owner 2026-12-28; **beta report 2026-12-29 promotes this:
  lvl3-4 humanoid groups near-impossible — his lvl4 chars 24-32 hp vs
  70-85 hp goblins; he'd accept player +10-20**). v4.4 ships scale 0.00 (humanoids get NO
  HEALTHBOOST_HARDCORE, stripped at spawn via `stripHardcoreHealthBoost`) as a hotfix;
  the owner prefers random health pools for humanoids long-term. The dominant HP term
  is the base curve, not the boost: CHAOST Vitality + the UCL progressions' flat
  per-level `IncreaseMaxHP` grants (`tools/ucl_progressions_digest.json`) put lvl4
  humanoids at 43–63 base vs a player band of 18–45 — even a 100% boost cut cannot
  reach parity. Plan: lower/reshape the UCL HP grants (and/or the CHAOST Vitality
  curve), then re-introduce HEALTHBOOST_HARDCORE for humanoids (guard/remove the v4.4
  strip) to restore random pools. Decision tables: `build/mob-hp-ranges-v4.4.md`
  (regenerate with `python3 tools/mob_hp_ranges.py --variant all --md ...`).
  **2026-12-29 decomposition (validated model, honour-hp-guardrails §3):** L4
  members = Vitality (flat 14–19) + UCL flat grants (cum. 36–46) = 51–63 —
  the UCL grants are ~70% of base at L4 (42 of 61 fighter); leaders add
  CHAOS_VIT +20/35/50% → up to 94. **Gap:** the beta's 70–85 EACH exceeds the
  model's L4 member max (63) — consistent with the v4.4 strip NOT removing
  HEALTHBOOST in-game (core +30% → 66–82; extended 15%+1d20 → ~60–92), higher-
  rung templates despite the backstop (L5 50–74 / L6 58–84), or an unmodeled
  engine term (anchors say unlikely). Every strip/miss is logged and
  `!chaos_kit <guid>` gives a numeric MaxHP read (obs #026) — one beta log
  settles it and calibrates the scale factor. Execution route: the UCL lift
  (item below) — phase 1 clones the tables with a per-level HP-grant factor
  knob (tools/ucl_hp_scale.txt, all 1.0 now); ~0.5 below lvl5 lands L4
  members ≈ 33–42 = his target band.
- **P1 — Non-humanoid composition parity: per-monster threat/budget multiplier**
  (**CLOSED 2026-12-30 by owner**: shipped — v4.5 threat re-curation + v4.7 budget
  bands; v4.7 installed + published 2026-12-30. Re-open if owner/beta finds issues —
  expect several tuning passes. The parked complement at the end of this entry
  (per-type budget shares) stays parked. Original entry kept for history: owner idea
  2026-12-28; design CLOSED 2026-12-28; mechanism + owner curation APPLIED 2026-12-29).
  Beta feedback: 1x lvl5 harpy ≠ 1x lvl5 owlbear (owlbear ~2-3x more powerful
  via abilities/damage). **Obs033 addendum 2026-12-30:** live Honour beasts prove spawn-log
  `hp` is native DB/Vitality, not final MaxHP. Packed statuses total approximately 30% + 3d20;
  all 11 readings fit that independent envelope. `effective_cost` remains cost × threat and
  does not read boosted HP. Keep `[L<n>]` as native level; owner to decide whether expected
  Honour HP should feed threat/budget. Obs033-3 adds two wild groups / 19 suffixed members and
  two more leader overwrites; its 12 HP hyena exactly matches native stats and its 18 HP reading
  matches the logged leader buffs, but explicit kit GUIDs/raw statuses were not captured, so it
  is not same-GUID Honour proof. `mob_hp_ranges.py` leaves 362 untagged rows without boost
  columns—repair with live root/level evidence before calibration. Evidence:
  `docs/disposable-text/033-analysis.md` and `build/obs033-wild/verification.txt` (19/19).
  **Decided design (owner 2026-12-28):**
  1. SEPARATE factors: one band-independent threat number per monster in a
     hand-maintained `tools/db_threat.txt` (name→multiplier, `db_blocklist.txt`
     pattern — CreatureDB.lua is auto-generated; builder emits `threat = X`,
     omitted = 1.0 fail-open, neutral at ALL bands). Band overlays stay a
     global code factor (`levelBudgetFactor`), NOT folded into per-monster
     values. Fold was rejected: 3x curation matrix, and fail-open default 1.0
     would make forgotten monsters cheap pre-5 (opposite of the ramp).
  2. One pre-computed spending function shared by waves and wild:
     `effective_cost(entry) = base_cost × (threat or 1)`; band stays
     budget-side initially (zero v4.4 behavior change): budget ×
     levelBudgetFactor, spend effective_cost until exhausted.
  3. Wild ambushes convert to FULL budget spending, reusing the wave roll
     (`waveBudgetFor`) and the SAME band overlays (owner confirmed: overlays
     apply to wild too — pre-5/pre-8 ambushes shrink as well).
  Streamlining scope: reinforcements + wild end up on ONE budget pipeline
  (party levels → waveBudgetFor roll → × band factor → budget; entry →
  base_cost × threat → effective_cost → spend until exhausted). NEMESIS stays
  a curated party composition (tank/healer/dps rungs via entryForMember), NOT
  budget-spent — forcing it onto budget would dissolve the composition; it
  shares the level gates only (threat-aware rung picking = separate later
  decision). Verified current mechanics: native pool `cost = max(1, round(hp/10))`
  (HP-derived; damage/abilities NOT priced); waves spend via `pickFrom`
  maxCost + `spent += e.cost` (Chaos.lua); humanoid team members use a
  separate formula (`TEAM_COST = 0.7 × lvl`); leaders outside budget (beefier
  half by cost sort); wild today = uniform `pool[rand]` pick, head-count
  group size × partyScale, cap 12, NO cost.
  Remaining implementation scope (settle in code, not design-blocking):
  - leaders: re-sort by effective_cost (threat-aware) but stay budget-free
    (proposed default);
  - wild conversion details: tier 2/3 bonuses as budget vs leader slots,
    partyScale redundancy (budget already scales with total party levels),
    boss +3 lvl bump handling, keep cap 12 as safety; `sim_wild_monitor`
    (74 checks) needs rework;
  - humanoid team members keep the TEAM_COST formula; threat applies to the
    native pool (humanoids all 1.0 → no-op for CHAOST picks);
  - evidence first: dump the non-humanoid pool by level with hp/cost/ea/str/
    dex/unarmed/prof before curating 400+ entries (extend `mob_hp_ranges.py`
    loaders); casters (prof groups) are the hidden damage multiplier.
  Sequence: (1) threat lever on waves — DONE 2026-12-28 → (2) wild budget
  conversion — DONE 2026-12-28 → (3) evidence dump — DONE 2026-12-28 →
  (4) owner curation passes (regeneration gate cleared 2026-12-28: builder
  layer fix + DB regenerated at 528 with the approved delta — see ⚠️ entry
  below). Step 3 artifact: `tools/pool_evidence.py` → `build/pool-evidence.csv`
  (164 non-humanoid rows, blank `threat` curation column) + `.md` report;
  first-host levels computed by the REAL gatedPool via lupa. Curation notes
  from the dump: 40/164 are casters (prof groups = hidden damage multiplier),
  host-4 band has only 2 non-humanoid entries vs 76 at host 5 (pre-5 pool is
  thin; the power spike is visible in the data), ZOM_OGRE_F is typed Construct
  with Flesh Golem's exact stats + nm (using-chain inheritance — blocklist
  candidate), `Djinni_PlanarAlly ` has a trailing space in its template name
  (db_threat.txt key must match exactly; the builder's unmatched-row warning
  catches typos). First-pass DRAFT generated 2026-12-28 (`pool_evidence.py
  --draft`): proxy model threat = damage x survivability x ability (0.25
  steps, clamp [0.75, 4.0]), factor breakdown per row in the CSV `notes`
  column, eff_cost column, and REACH-hard flags where eff_cost exceeds the
  MAX-roll wave budget at the entry's first host (40/164 flagged — includes
  the entire host-4 band being priced out and big mobs becoming late/rare;
  owner reviews row by row before anything lands in db_threat.txt). Both
  merged to main 2026-12-28 as prep for the curation stage;
  UNRELEASED (no pak installed, no tag) — in-game playtest of the new wild
  feel still owed. Step 1: `tools/db_threat.txt` ships EMPTY (zero behavior
  change), builder emits `threat = X` + warns on unmatched rows,
  `effective_cost()` / `pickFromPool()` in Common.lua, both Chaos.lua
  spending sites + threat-aware leader sort, `tools/sim_threat.py` 35/35.
  Step 2 design settlements (owner-tunable, Wild.lua tunables block):
  - budget = `waveBudgetFor(total, rand(2-4), P.budgetMul) ×
    levelBudgetFactor(base) × WILD_TIER_BUDGET[tier]` {1.0, 1.5, 2.0},
    floored, min 1 (solo/duo parties still get a small group);
    WILD_BUDGET_LO/HI and WILD_TEAM_COST mirror the Chaos.lua constants
    (keep in sync manually).
  - pool mode buys members with `effective_cost` via `pickFromPool` until
    spent; WILD_GROUP_CAP = 12 kept; 3-failed-spawns guard (mirrors waves);
    partyScale removed from wild (redundant with the total-levels budget).
  - team mode: slots = floor(budget / flat WILD_TEAM_COST), ≥2 else pool
    mode (same approximation as Chaos.lua wave team mode).
  - boss/leader roles attach to the first successful spawns (old slot
    indices 1/2/3 preserved; a role carries over a failed spawn instead of
    vanishing with it).
  - spawn log now carries budget + spent. New harness:
    `tools/sim_wild_budget.py` 24/24 (emergent sizes, threat pricing, band
    overlays 3/6/10 at base 4/6/8, tier roles, neutral/evil, solo floor,
    team mode, failure guard).
  ⚠️ REGENERATION REVIEW (2026-12-28; pre-existing builder bug, NOT caused by
  the threat work) — root cause FOUND + FIXED same day (owner approved all
  three decisions). Naive
  regeneration gives 499 vs committed 526, but the OLD Oct-3 unpack reproduces
  the committed DB byte-identically (RT extracts + in-game dump stable; no
  builder filter changes since v3.32). Root cause: `load_stats` sorted-path
  first-wins lets upper-layer override entries (Honour/GustavX — absent from
  the old unpack) shadow base definitions; Larian self-`using` overrides
  ("Automaton using Automaton" = inherit same-named entry from a lower layer)
  then read as infinite loops → `resolve_type` drops the entry (23 self-using
  entries parse from the current unpack vs 0 from the old). All 31 naive drops
  are this artifact. A base-layer-first experiment yields 528 = committed +
  GENUINE residual delta: 2 dropped (Orthon_A, ShamblingMound_Dark_A —
  SharedDev/Honour-only entries, need self-using fallthrough), 4 added
  (GustavX-era content; blocklist candidates: Undead_Ghoul_WakeTheDead
  spell-product, |BOOOAL's Bulwark| END story ally), 7 modified (patch stat
  changes, e.g. Owlbear_Armoured hp 75→105). Full artifact:
  `python3 tools/regen_diff_review.py` → `build/regen-review/regen-diff.md`
  (+ .json + 3 scratch DBs). RESOLVED 2026-12-28: `load_stats` rewritten with
  explicit LAYER_PRIORITY (Shared → Gustav → SharedDev/GustavDev → GustavX →
  Honour/HonourX/PhotoMode) + self-`using` fallthrough; blocklist gained
  Undead_Ghoul_WakeTheDead + |BOOOAL's Bulwark|; CreatureDB.lua regenerated
  at 528 entries with EXACTLY the approved delta (0 dropped — Orthon_A +
  ShamblingMound_Dark_A recovered via fallthrough; +Shadow_Hound_A(_Lesser);
  the 7 accepted stat modifications). Regeneration gate cleared — curation
  proceeds on the new truth. RT rebuild recipe for the
  tmpfs: `python3 tools/gen_item_name_index.py` then
  `ln -sf Shared.lsx /tmp/opencode/rt/merged.lsx` (the builder expects the
  Shared extract under the old `merged.lsx` name).
  Parked complement: per-type budget shares (cap % of wave budget per
  creature type) for composition control without per-monster curation.
> **Parked 2026-12-30:** moved to PRIO 3 at the clothing
> investigation close-out — see the PRIO 3 section above. Original entry kept for history.

- **P1 — Race-alias mechanical fix VERIFIED; native-template clothing controls remain (obs031-4/031-5; local fix `38ab17a`, Extended installed `c169f248`, 2026-12-29 — MECHANICAL PASS).** `Dwarf_GoldHill` → `dwarf`, `Elf_HighElf` → `elf`, `Halfling_Lightfoot` → `halfling` are mapped in `RACE_TO_DONOR` and present in `HUMANOID_RACES` / `RACE_TO_TYPE=Humanoid`. Offline mutation/validation remains **15 HP/alias + 9 pack-route** expected pre-fix failures, then **157/157 + 748/748**, all **25/25** sims, **59 pytest + 9 subtests**, **6/6** generator tests and Lua lint; installed Extended is **823,258 / `c169f24836d041e21825090e1e25f58ef4993cd8b7e105d0098a47b6845d64be`**, **88/88**. Natural neutral group 1 now proves all three intended pack routes and raw level 1 / `CHAOS_HONOUR_BOOST=0` / guard `1` / hardcore `0` for each plus the Human control; registration is **1,958 CHAOST among 34,080**, 13 dress mappings. Exact roots are `Humans_Female_Zhentarim_Ranger`, `Elves_Female_High_Guard_Caster`, `Dwarves_Male_Hill_FlamingFist_Ranger` and `Halflings_Male_Zhentarim_Caster`. Screenshots show Elf/Halfling clothed despite empty garment slots, Dwarf naked with a real heavy crossbow, and Human naked with a real hand crossbow **and native-matching leather Breast**. **Human is the next decisive control:** his root directly declares `EQP_Longbow_Leather`, whose `ARM_Leather_Body` exactly matches the equipped leather; the mod weapon table supplies only weapons. Item sources are tied, but native-pack timing/composition is unproven. Next needs owner approval for a direct temporary spawn of that exact root with no `EquipMob`/pack/faction/status/save, then gear/screenshots and explicit temporary cleanup; repeat Dwarf if useful. Real combat-discovery `enemy: … type Humanoid` also remains pending because the neutral group produced none. Do not use parent overrides or infer visuals from empty slots/`LOOK`; any settled pack A/B still needs separate approval. Evidence: `docs/disposable-text/031-4-review.md`, `031-4-console.txt`, `screenshots/031-4/manifest.md`, `build/obs031-4-verify.txt` (**101/101**), `build/obs031-4-console-template-verify.txt` (**91/91**), and the earlier `031-3-review.md` / `build/obs031-verify.txt`.
- **P1 — UCL lift loader fix VERIFIED; production HP calibration next (2026-12-29).** Obs 027 proved the cloned CHAOST progressions were not applied (L4 fighter 19/19 = Vitality only). The engine binary lists the fixed `Progressions/Progressions.lsx` resource path; our invented `ChaosProgressions.lsx` was present but its tables were not applied, so the fixed-name rename was applied and then verified in-game. Branch `fix/ucl-progression-load` renames the bank and repairs repeat `--apply`/`--check` (including mutation tests); offline Core+Extended packs pass and list the fixed path. **Owner authorized the Extended swap; it is installed (810,204 bytes, extracted files hash-match the workspace), and obs 027-2 passed:** a fresh baseline L4 fighter read 61/61 with progression passives visible in `Screenshot_20261229_120221.png`. Next: measure a fresh production wave mob and actual strip behavior, then calibrate the low-level HP bands; keep HP factors at 1.0 until those readings exist. Details and the separate `HalfElf_High` missing-pants finding are in the newest HANDOVER entry.
- **P1 — Lift the UCL dependency closure into our own pak (owner-approved
  2026-12-29, "phase 0 + 1 now")** — self-host the CHAOST content so UCL
  releases can't impact us in hidden ways, and control every aspect.
  Closure (variant-review/ucl-closure-map.txt, refreshed 2026-12-29 —
  byte-identical classifications to Dec 27; UCL pak unchanged since Jul 2024):
  34 referenced progression tables / 161 nodes; referenced names 70 vanilla
  (no lift needed) / 76 UCL-custom / 1 UNKNOWN (UCL_FullCasterPts_6); 15
  UCL spell-list UUIDs. **Phase 0 DONE:** UCL re-extracted
  (/tmp/ucl_extract, recipe in tools/map_ucl_closure.py), closure map
  refreshed, map tool extended to parse our lifted file + definition-based
  UUID classification ("ours" category). **Phase 1 DONE (factor 1.0 = zero
  behavior change):** tools/lift_ucl_progressions.py clones the 34 tables
  into mods/.../Public/ChaosReinforcements/Progressions/ChaosProgressions.lsx
  (frozen uuid5 namespace c5055672-…; content-identity verified node-by-node;
  Progressions ship as plain .lsx like UCL — no binary needed), repoints
  gen_teams.py's UCL dict (34 values) + CHAOS_Teams.txt mechanically (530
  UUID substitutions on 178 Progressions lines, CRLF preserved, 0 other diff
  lines — NOT a regen, which re-rolls kits by design), ref check 34/34.
  tools/ucl_hp_scale.txt is the per-level HP-grant factor knob (all 1.0
  now); tools/ucl_progressions_digest.json regenerated from the lifted file
  (34/34 content-identical to the old UCL-keyed digest; mob_hp_ranges +
  audit_boost_overlap verified identical output). **Phase 2 (remaining):**
  lift/replace the 76 UCL-custom passives + 15 spell-list UUIDs (vanilla
  equivalents exist for some; our own DefaultBoosts curves can replace the
  slot/caster-tier markers), loca handles for lifted content, then acceptance
  = closure map with zero UCL/UNKNOWN + the old open V2 UCL-removal in-game
  test. Also open: 7 unused gen_teams.py UCL-dict keys still point at
  UCL/vanilla UUIDs (latent dependency if a future build uses them).
  **HP calibration pending** the beta's log + !chaos_kit reading (see P1 #1) —
  then set the band-shaped factors in tools/ucl_hp_scale.txt (~0.5 below
  lvl5 → 1.0 at 8+) and re-run the lift tool.
- **P1 — Nemesis team spawn locations** (owner 2026-12-28; core functionality of the
  mod). v4.4 dev-only'd the nemesis party as a hotfix (`CHAOS_VARIANT` gate,
  `Nemesis.lua nemesisEnabled()`) because it spawned everywhere including towns/safe
  places. **2026-12-30 stopgap SHIPPED** (feat-nemesis-tier): the wild rules adopted as
  one shared pipeline — `Common.lua ChaosLocationGate` (^WLD_ allowlist, live region +
  crime-region safe havens, level-name safe patterns, tutorial) now gates BOTH nemesis
  channels, and nemesis is enabled on dev + extended (core stays out) for beta feedback.
  **2027-01-01 candidate update (not closed):** live #053 TriggerArea geometry now feeds a
  conservative candidate-position gate plus bounded final-position verification for wild,
  nemesis, and reinforcements. Independent review prompted stable-read and corpse/registry
  cleanup hardening; all 39 sim harnesses + lint pass. NO gameplay pak is built/installed and
  no live final-position pass has run. See newest `docs/HANDOVER.md` + `docs/GOTCHAS.md` §24.
  **Still open:** the finer investigation — location/safe-zone detection beyond the
  pattern lists (level templates, area tags, Osiris DBs), more safe havens as discovery
  logs map them (add to the Common.lua pattern lists), and whether core should ever get
  nemesis.
  **2026-12-30 evening (v4.8.1, feat-nemesis-off):** the tier knob gained an **Off**
  position — the beta escape hatch (owner: if nemesis is a big problem for the beta
  tester, he can switch it off in-game and keep reporting on the newest releases).
  Off = fully inert (no triggers/force spawns/budget/pity accrual; waiting ambush
  cancelled on the next heartbeat; active party finishes the fight).
  Fold in the confirmed-ours Shadow Mastiff Alpha incident (owner 2026-12-28:
  mastiffs don't spawn before act 3 and this is the only mod that dynamically
  spawns mobs, so it was ours): it appeared vs a party <lvl5 and survived
  Despawn All — if it recurs, check spawn-path registration and the
  over-level/lvl>=5 backstop logs (STUCK ladder delete vs registration gap).

## PRIO 2 (owner 2026-12-29 — parked, test separately from P1 work)

- **P2 — Clothing/portrait production-scope follow-up (owner parked 2027-01-02 after obs063
  closure; revisit during open-item review).** The three approved halfling roots are HARPER,
  direct-root verified and owner-closed; this item is not a blocker for the explicitly accepted
  accumulated playtest beta. Remaining scope: inherited portrait/body mismatches on those roots,
  the other **100 halfling-melee roots still on REFUGEE**, natural-roll/production-`EquipMob`
  visual evidence, and any races/genders/roots not encountered during the owner/beta playthroughs.
  The upcoming playthrough survey has **not run** and will cover only spawns actually encountered.
  Revisit portrait remediation and any broader promotion together rather than implicitly sweeping
  all roots. Future changes require a new owner decision, selective deltas only (never unsafe full
  `tools/gen_teams.py` regeneration), regression gates, and fresh closed-game install approval.
  Evidence: observation 063, `docs/disposable-text/063-clothing-6.log`,
  `build/clothing-056/production-inspection/obs063-screenshot-manifest.md`, and HANDOVER's
  owner-release-scope entry.
- **Spawn identity / entity enumeration — LIVE API + registry/log PASS; tag repair gate and
  full metadata system remain P2 (owner idea 2026-12-30; installed `1734a16` / `e0fd58f`;
  local uninstalled `0734878` / `bd841a2`; resume: `docs/OBS034-RESUME.md`).** OBS034 proved
  the registered server enumeration/handle APIs live: 1,521 initial ServerCharacter handles and
  75 around-position handles resolved with zero errors; nine production spawns raised the global
  scan exactly +9. `!chaos_log` proved its canonical registry/ledger union and live HP/status/
  gear reads on all nine. It remains **not a world iterator** and has no `leaders` filter because
  the name ledger also contains ordinary renames. Host `ChaosUL_*` empty scans were inconclusive
  (active backend = modvar), and tagged-orphan recovery is not proven.
  **Current `CHAOS_Spawn` is broken:** registry-positive `IsTagged` returned nil and the real
  `TagComponent` lacked the tag. Two-argument queries are valid; a known vanilla GUARD tag works
  in full and raw-UUID forms. Raw client-console `SetTag` was inconclusive (client VM), not a
  server verdict. Local `0734878` fixes the invalid stat `Boosts` read (72/72 + 10/10; pre-fix
  fails five intended checks). Local `bd841a2` adds the supervised mutating server
  `!chaos_tagprobe <guid>` (60/60; 29/29 sims; review2 no install blockers); **neither is
  installed**. Next gate is fresh explicit closed-game install approval, then a fresh living
  registered non-host target, preserved `Chaos_tag_probe.txt`, and a repeat `!chaos_log`.
  Only proven server set + clear permits a separately approved production tag design.
  Only after identity/enumeration/persistence proof should we add explicit nearby despawn or
  per-entity static creation metadata (`Ext.Timer.ClockEpoch` candidate). A visible Notable
  Features passive, NPC `AddPassive` grants and save persistence remain unproven/optional UI,
  not a prerequisite. Defer dynamic CSV tooltip text and periodic automatic kills. Potential
  P1-enabling for stuck despawn / Mastiff, but still behind the P1 HP/nemesis work; this update
  does not change owner priorities. Exact command/decision tree and evidence:
  `docs/OBS034-RESUME.md` §5–§9, HANDOVER top entry, `docs/console-commands.md` §3.19–§3.20,
  and GOTCHAS.
- **Native neutral-caster spell grants / old level-2-spell report (obs031, 2026-12-29).** The exact level-1 `HalfElves_Male_High_Zhentarim_Caster` has only six non-caster spellbook prototypes and one level-1 `d136c5d9-…` pool at 2/2, matching `NPC_Wizard` level 1; it has no actual caster spells and no level-2+ resource. All eight offline `Tiefling_Caster` candidates share `CommonNPCActions`, no native Equipment, `LevelOverride=-1`, mage archetype and the same AiHint. Thus slot progression alone does not explain castable spells, and the owner's earlier level-2-spell sighting is not reproduced. Park until the actual spell name/combat-log line is captured; then repeat `031-2-readback.lua` on that exact actor. Do not infer hidden levels from static NPC Vitality or the panel, and do not treat repeated `SpellUUID` output as spell identity. Evidence: `docs/disposable-text/031-3-review.md`, `031-3-console.txt`.
- **Make full `gen_teams.py` regeneration safe before choosing it (obs029 review,
  2026-12-29; suggested PRIO 2, owner to prioritize).** Isolated baseline review in
  `build/obs029-donor-review/` reproduced two unrelated hazards: 46 `DefaultBoosts`
  entries re-roll by design, and the current loca BEGIN marker is unindented while
  `LOCA_BEGIN` expects a tab, so `write_loca_names()` appends a duplicate set of all
  144 team names instead of replacing the existing block. Fix marker matching with a
  failing-pre-fix fixture and decide spell-roll policy separately. The halfling donor
  promotion does not need to wait for this if the owner approves the reviewed selective
  `ChaosTeams.lsx`-only route; do not run the full generator accidentally. **Obs056 used that
  selective route on 2027-01-02**: exactly 218 / 1,958 CVRIDs changed, 1,740 nodes and every
  non-CVRID attribute preserved, with current-pass/pre-fix-fail tests in
  `tools/test_team_visual_donors.py`. This does NOT make full regeneration safe. Obs057 reviewed all
  25 screenshots and the owner selected **clothing picks only**. Follow-up source appends four H4
  filters / six paired-portrait probe templates (212 nodes / 136 filters), preserving all 206 old
  nodes, 132 old filter blocks and 115 live mappings byte-for-byte. H4 dev pak `6409ca5f…`
  is installed (1,022,124 bytes); obs060 now completes the labelled H3/H4 A/B matrix with all
  32 images reviewed, including the added HIGHCIV-PORTRAIT pair. Production-inspection dev pak
  **1,022,506 B / SHA256 `3f04439f966f34f95af7331721e05a47e867cb79d84e431b48a22692e89c9614`**
  is installed and extraction-verified after one owner-approved build with BG3 closed;
  `!chaos_packtest none <full-template-id>` has 13/13 focused checks and the full suite is 40/40.
  `build/clothing-056/production-inspection/` has the six-root core and optional 24-root matrices,
  real-path runbook and `install/install-verification.md`. The owner selected an **accumulated dev beta** after inspection, not a
  clean clothing-only release; Act2/crime/nemesis/curse open items therefore need resolution or
  explicit owner acceptance before release. **Obs061 result (2027-01-02):** all three sampled
  half-elf direct roots pass strict clothing; all three sampled halfling direct roots still fail
  with bare knee/thigh skin, so the current candidate is not fixed. All six sampled portraits
  mismatch. The later forced-session capture produced only human/gith/dwarf groups and no target
  real-path visual capture; the owner stopped random rolls. Park natural-roll/full-matrix and
  portrait promotion unless explicitly accepted with honest release notes. The owner then selected
  **Probe HARPER first**: three H5 exact-root A/B/A ladders / six probe-only templates are installed
  in dev pak `b3dc4d61…` and fresh-extraction verified, with every production mapping byte-identical.
  Obs062 live A/B/A passed: HARPER is fully clothed on all three exact roots, with valid controls
  and mechanical identity; portraits still mismatch. The owner selected **only those three roots**
  for a selective source candidate, now offline-green with exactly three CVRID line changes and
  the other 100 halfling-melee roots unchanged. Dev pak `3a15ab7f…` is installed and
  fresh-extraction verified. Obs063 then passed direct-root live inspection: **3/3 strict
  front/back clothing passes and 3/3 mechanical-identity matches** on the installed candidate;
  inherited portraits still mismatch. **Owner closure:** the owner accepted obs063 and closed the
  three-root direct-root task. A natural-production visual survey is planned during the upcoming
  normal playthrough across spawns actually encountered; it has **not run** and will not prove
  unseen races/genders/roots. Portraits and the remaining 100 roots stay parked. Evidence:
  `build/clothing-056/harper-three-install/install-verification.md`,
  `build/clothing-056/pre-harper-three/verification.md`,
  `build/clothing-056/production-inspection/obs062-screenshot-manifest.md`, observation 062's
  preserved log, `build/clothing-056/production-inspection/obs063-screenshot-manifest.md`,
  observation 063's preserved log, `build/clothing-056/production-inspection/obs061-step1-screenshot-manifest.md`
  and observation 061's two preserved logs. Separately parked: obs061 confirmed pending-level-up XP recovery;
  changing the diagnostic to `level-up pending` is optional and unimplemented.
- **Stacking duplicate-pick budget penalty (repetition diversification).** Owner
  rejected unique-per-group picking (repeats can be the only way to fill a
  roster) but wants a soft deterrent: picking the exact same mob again within
  one group incurs a rolling cost penalty (+15% / +20% / +25% per repeat), so at
  some point a pricier monster becomes the better buy (same group or a bonus
  group). Isolated change in `pickFromPool`/spending bookkeeping; owner: "park
  this as prio 2; it's fairly isolated and we can test this separately."


## PRIO 3 (owner 2026-12-30 — parked, investigate later)

- **P3 — Bring back basic BASE_* pool entities (specifically the L1 male cambion)**
  (owner 2026-12-30: "fine for now… might be worth investigating at a later stage").
  Context (obs040/041, install-6 pak 654427d0…): BASE_Cambion_Male was blocklisted
  because its own CharacterVisualResourceID 152169a5-… resolves in no Visuals-*.lsx →
  the spawn is INVISIBLE (live-proven); the female BASE_Cambion_Female was kept (her
  CVRID resolves — she is Mizora's body, baked clothed art; all live females confirmed
  Mizora-skinned and clothed). 11 of 484 pool entries were blocklisted for dangling
  body visuals (5 of them BASE_*; 47 other BASE_* entries resolve fine and stay). At
  low host level the Fiend pool now rolls female cambion / imp / quasit only; the two
  remaining male templates (PlanarAlly/WildMagic) are L10 and overlevel-gated.
  **Routes to revive an L1 male cambion (both need owner approval + a build/install
  cycle):** (a) dress-layer mint — gen_look_templates.py child of BASE_Cambion_Male
  carrying a working donor body; candidates that resolve offline: 10fca4b2-… (plain
  Cambion_Male db4e657f… body, Visuals-Shared.lsx) or 04ee7c95-… (PlanarAlly body,
  Visuals-SharedDev.lsx); probe-only via !chaos_look → owner eye test → promote with a
  pool key (the tool's rule: only live-verified donors go live); (b) add plain
  Cambion_Male db4e657f-… as a new DB entry — but it is LevelOverride=8, so L8 males
  gated to host ~8, not L1. The same donor-mint route could revive the other 10
  blocklisted entries if ever wanted. Evidence: docs/disposable-text/040-6-analysis.md,
  GOTCHAS §15, HANDOVER obs040/041 entries.


- **P3 — Clothing investigation close-out leftovers (parked 2026-12-30 at
  close-out; owner: "park all as P3").** Three items moved out of active
  priority, pointers preserved: (a) **neutral HalfElf_High eye test** — natural
  rolls only (never `type Humanoid`, which disables neutral rolls), expect
  `equip: LOOK EQ_Underwear_HalfElves` + visible pants/boots; originally tracked
  in the HANDOVER obs031 entries and the P1 UCL-lift entry below;
  (b) **visual-index curation** — `tools/visual_chain_audit.py --strict` is
  expected to fail until curation is done; see the "Visual chain audit
  follow-ups" section below and docs/visual-chain-audit.md; (c) **native-template
  clothing controls** — the former P1 item "Race-alias mechanical fix VERIFIED;
  native-template clothing controls remain…" below (the Human decisive-control
  direct-spawn test needs separate owner approval). Verdicts that closed the
  investigation live in HANDOVER (2026-12-30 close-out entry) + GOTCHAS §15.

## PRIO 2 additions (owner-agreed 2026-12-30 — formerly unprioritized items)

Grouping proposed in-session 2026-12-30, owner agreed same day. One line each; full
detail stays in the historical sections pointed to. (From the original proposal, the
Lua-syntax-checker item is DONE — marked at "v3.83 follow-ups" below.)

- **Type-mixing matrix implementation** — design decided 2026-12-29
  (`tools/db_typemix.txt` → `TYPE_MIX`: symmetrized adjacency, normal guest weighting,
  waves + wild unified, own-type ≥1 when budget allows); owner scheduled it AFTER the
  v4.7 curation playtest. Detail: "Owner proposals 2026-12-28/29".
- **Treasure gate enforcement decision** — measure Core/Dev staged-reference
  baselines; decide whether `pack_mod.sh` auto-runs `validate_staged_treasure.py`
  (manual today). Detail: "Repo layer-file cleanup".
- **Content-audit `--diff` / `--report`** — owner idea 2026-12-27; define the report
  format with the owner before generating a tracked release doc. Detail: "Owner ideas
  under discussion (2026-12-27)".
- **Gnome Deep Ranger `prof` gap** — no prof in vanilla stats → gets no equip
  anywhere; a DB-generator change if wanted. Detail: "Owner ideas under discussion
  (2026-12-18)".
- **Detonation arrows mlvl gate** — flagged 2026-12-18, unchanged (Smokepowder has
  ≥11, Detonation none). Detail: "Owner ideas under discussion (2026-12-18)".
- **`!chaos_rename` one-line fix** — `select(2, ...)`; documented in
  `docs/console-commands.md` §3.7, never shipped. Detail: "v3.83 follow-ups".

## PRIO 3 additions (owner-agreed 2026-12-30 — formerly unprioritized items)

Same provenance as the PRIO 2 additions above. (From the original proposal, the
balance-tweaks split and the caster Cha/Int weapon gap are DONE — marked at "Owner
ideas under discussion (2026-12-26)" and "v3.44 class roster" below.)

- **Full V5 Core/Extended in-game validation** — deferred past beta; esp. Core mobs
  whose `Equip.lua` gear refs resolve to Extended-only entries. Detail: "Beta
  follow-ups" (+ dual-release-plan V5 checkbox).
- **Option-A HP clamp** — require measured boosted current/max HP before/after,
  status-removal + save/reload behavior, and an owner-chosen cap formula first.
  Detail: "Beta follow-ups".
- **Vendor/wearable deferred coverage** — 4 items: ring-trader actual-stock
  verification, necklace vendor roll choice, `FOR_Village_SleepingBugbear` clothes
  coverage, guaranteed-roll/DisplayCase weight review. Detail: "Repo layer-file
  cleanup".
- **Weapon stat distribution pass** — proficiency-category × ability × band grid;
  Con over-represented (17 vs 2–3 per ability); prefer additive rungs. Detail:
  "v3.88 follow-ups".
- **Item name polish** — epic `_150` name drafts, duplicate "+1" shop names, Zeth
  jewellery shared names, robe-rung DisplayNames, own item icons. Detail: "v3.88
  follow-ups" + "v3.44 class roster".
- **Nemesis open questions** — save-mid-fight handling, loot/calling-card, pursuit
  behaviour, true-death roster removal, XP-farm acceptance. Detail: "Owner ideas
  under discussion (2026-12-18)".
- **Dressed-spawn portrait curation** — the 13 live `CHAOS_DRESSED` mappings need
  owner-selected donors/promotion (no parent overrides). Detail: "v3.98 follow-ups".
- **Body variety / FlamingFist livery / female faction humans** — `dressPool()`
  per-spawn body roll; untried vanilla same-stem donors. Detail: "v3.98 follow-ups".
- **Class roster verdicts** — warlock reference build, hexblade to-hit/damage
  numbers, barb javelin throw (never observed), sorcerer metamagic rows, monk Thief
  layer, composition weights tuning. Detail: "v3.44 class roster".
- **Leader visual distinction** — `Osi.PlayEffect` tint/VFX or a visible overhead
  leader status icon. Detail: "Leader visual distinction".
- **Equipment phase 2 own ItemDB** — deferred by design; Larian tables approximate
  the cost tiers today. Detail: "Equipment phase 2".
- **Release prep** — Honour-only gate + workshop-ready `meta.lsx` description.
  Detail: "Release prep".
- **Balancing routine items** — run `grow_race_to_type.py` after long sessions;
  lvl-2 gate playtest; budget formula vs real 6–8 party; `MOB_HP_BOOST` migration.
  Detail: "Balancing / tuning".
- **Source-block cleanup + 24 legacy subtable rows** — needs separate owner
  authorization; the 200/200 review queue itself is closed. Detail: "Repo layer-file
  cleanup" (treasure curation + pack-gate integration entry).
- **Ability edits + source migration** — the owner's ability edits and the eventual
  migration into a minimal set of clearly named files remain open. Detail: "Repo
  layer-file cleanup" (attribution entry) + `docs/HANDOVER.md`.
- **Bare engine categories in the treasure gate** — outside
  `validate_staged_treasure.py`'s scope today; need separate semantics if desired.
  Detail: "Repo layer-file cleanup" (treasure gate entry).

Parked (owner verdict: no action unless it resurfaces; each carries its own note
inline in the sections below): escalation-ladder XP farming, save-restored-fight
escalation clock, spawn-placement combat edge, region-themed wild types, the six
residual visual index gaps, per-member post-spawn reachability check (conditional),
thrown-grenade sighting, `build_creature_db.py` latent `CHAOS_DRESSED` name filter,
per-type budget shares, 8+ `budgetMul` bump (only if beta still finds 8+ too easy).

## Visual chain audit follow-ups (2026-12-29)

- **Curate the 50 review rows** (6 index-gap, 42 composition-review,
  2 confirmed-visual) into `tools/visual_evidence.txt` as playtests/probes produce
  evidence; root-vs-cvrid scope rules are in `docs/visual-chain-audit.md`. `--strict`
  is expected to exit 1 until this is done — do not hide queues to make it pass.
- **Investigate the six residual index gaps only with new evidence or separately
  approved scope**: `BASE_Unique_Snake`, `BASE_Cambion_Male`,
  `Dwarves_Male_Duergar_StoneGuard_Melee`, `Githyanki_Female_Gish_Strong`,
  `Gnomes_Male_Regular_Guard_Ranger`, `DarkVine_Tentacle_Giant`. Their IDs also occur
  as portrait/icon identifiers, which is not proof of a CharacterVisualBank definition.
  The approved public `_merged.lsf` index is fuller but not proof against every
  individual non-merged resource or a stale reference; do not auto-fix these rows.
  Obs032 located the TUT_ backup-cambion control, but those are level-instance CVRID/
  equipment overrides of `Cambion_Male`, not evidence that closes `BASE_Cambion_Male`'s
  gap or identifies the beta's root. See the newest HANDOVER entry and
  `docs/visual-chain-audit.md` §Level-instance overrides; the production lookup fix is
  offline-green and still needs its separately approved rendered A/B.
- **Bold cross-race/CVRID probes and the direct no-`EquipMob` Human/Dwarf controls**
  (roots `7201328a-…`, `9d69a887-…`) remain separate owner-approved actions; record
  outcomes as root evidence + screenshots, then re-run fixtures + real audit. The
  auditor intentionally has no automatic fix.

## Owner proposals 2026-12-28/29 (from the curation review — status after owner answers)

- **Curation source of truth — APPLIED 2026-12-29.** `curation/pool-evidence.csv`
  is the owner-curated master sheet (workflow: `curation/README.md`).
  `tools/csv_to_threat.py --write` (lupa venv) wrote `tools/db_threat.txt`
  (120 multipliers = eff_cost_adjusted ÷ cost, range 0.5–4.0) and the NEW
  `tools/db_hosts.txt` (21 first-host overrides); `--sync-blocklist` mirrors the
  CSV blocklist column into `tools/db_blocklist.txt` (70 entries; re-run = zero
  drift). CreatureDB.lua regenerated 528 → 484 (exactly the 44 blocklisted
  removed, 0 unexpected field drift — verified programmatically). UNRELEASED.
- **first_host intent → min_host gate overrides — DONE 2026-12-29.** CSV
  `first_host` is owner intent; where it differs from the NATIVE gates (computed
  by booting real Common.lua with min_host stripped — idempotent re-runs), the
  converter emits a `min_host` row; the builder emits `min_host = N`;
  `passesGate(e, base, typeName)` replaces the stat GATES table + heavy-type
  floor for that entry in BOTH directions. NOT replaced: tagged-level rules
  (v4.1 stays absolute) and post-spawn backstops. Exact pre-GUID name matching
  (old prefix matching produced phantom diffs). 3 rows warned INEFFECTIVE below
  host 5 (Bird_Eagle, SPIDER_Sword_A, Undead_Hound_A — tagged lvl 5, intent 4);
  untagged entries curated below host 5 rely on the post-spawn backstop for real
  level (watch spawn logs in playtest). Owner vetoes any row by editing the CSV
  and re-running the converter + builder.
- **Type-mixing matrix — DESIGN DECIDED 2026-12-29, implementation NOT started.**
  Owner's directed "can go with" lists (Beast→Aberration/Fey/Fiend/Giant/
  Monstrosity/Ooze/Plant; Construct→Elemental/Undead; Elemental→Construct/
  Fiend/Fey; Fey→Beast/Elemental/Monstrosity/Plant; Fiend→Beast/Elemental/
  Monstrosity/Giant; Giant→Beast/Fey/Fiend/Monstrosity; Monstrosity→Beast/Fey/
  Fiend/Giant/Ooze/Plant; Ooze→Beast/Plant; Plant→Beast/Fey/Monstrosity;
  Undead→Construct). Owner answers: (1) SYMMETRIZE (he missed some reverse
  edges); (2) NORMAL weighting all around — a guest mob pays its normal
  effective_cost ("a Minotaur could have tamed 2 wolves at normal budget");
  (3) BOTH waves and wild, UNIFIED through one lookup table — the wave's type is
  the anchor/primary; strive to include ≥1 own-type member when the budget
  allows, then pick freely among the mixed set; (4) leader AFFINITY jackpot
  stays separate (owner: "whatever is easiest"). Future lever parked: picks
  OUTSIDE the main type table could cost 1.5×/2.0× (owner may refine as we go).
  Capture: hand-maintained `tools/db_typemix.txt` (symmetrized adjacency) →
  global TYPE_MIX; composition draws own-type ∪ guest pools, all spending
  effective_cost from the same budget. Schedule AFTER the curation playtest so
  the curated threat values are tested on the current composition logic first.
- **Unique-per-group picking — REJECTED by owner 2026-12-29** (repeats can be
  the only way to fill a roster); replaced by the PRIO 2 stacking-penalty item
  above.
- **Passive emission — DONE 2026-12-29.** Builder emits the resolved `passives`
  string per entry; `pool_evidence.py` dumps a `passives` column; the tracked
  CSV gained the column (raw-line append, zero cell drift verified). Owner's
  ability intel lands in `my_notes` (free text) as he fights — the passives
  column shows what the stats know, his notes explain the why.
- **Host-1 fizzle accepted by owner** (encounter fizzles, budget grows with
  levels). Current behavior already graceful: waves log "nothing fits
  budget" and stop; wild counts the roll as a miss and the stack raises
  future chance. No change needed.

## Repo layer-file cleanup (formerly Data/Public; from 2026-12-26)

- **Attribution + cleanup over the repo layer files (owner, 2026-12-26; pass 1
  checkpoint 2026-12-27)**: owner suspected many diffs came from a pre-mods-era
  direct-Data mod or Larian patches, and chose manual per-file review rather than
  automated authorship labels. Pass 1 is curated and collected: **527 extended /
  18 dev / 1,449 skip**, zero uncurated or stale lines. Offline comparison removed
  **1,292 entry blocks and added zero**; Core/Extended/Dev build at 32/40/40 pak
  entries. Entry/key review is verified. The original treasure queue is **200/200 resolved,
  0 open**; no earlier-listed, absent, set-hidden, or unlisted-changed review rows remain.
  Eagle/Gnoll are skipped; the owner kept WLD, the shield route, and all 107 custom
  weapons, retained vanilla PLA, skipped three active-identical comment overrides,
  skipped ten Shared gold/valuables tables, reaffirmed eight Shared shoes/boots
  tables as extended, resolved 22 clothes alternate/orphan routes as covered while
  retaining all 22 as `extended`, skipped two unique UND_Tower chest overrides,
  reaffirmed six necklace tables plus `FOR_Random_Ring` / `Clothes_Magic_Random`,
  reaffirmed the final four cloth-armor tables as `extended`, then approved
  `0,65;1,1` ring stock in `LOW_JewelTrader` and `WYR_Danthelon_Trader` and restored
  Danthelon's missing current-vanilla RevivifyScrolls subtable. Observation 021 proved
  own-module custom pak treasure tables and the shoes level-8 / clothes level-14
  independent rolls; the owner kept that multi-item behavior for this PR. Observation
  022 then proved an existing-vanilla redefinition with a temporary guaranteed
  Danthelon roll (85 items, including a blue/Rare +2 Charisma custom ring). Observation
  023 loaded the exact approved build and produced two valid probable misses with
  guaranteed non-ring output but no custom ring; this is not positive low-percent or rate
  proof. Observation 024 then proved a temporary guaranteed Arron parent override in
  actual vendor stock after controlled depletion/reset; this does not positively verify
  the approved low-percent Danthelon/LOW routes or their rate. Observation 025 then
  proved Arron's remaining armor-to-necklace chain sufficient at level 7 after isolated
  depletion/persistence/reset; approved-build all-clothes contribution, Danthelon/LOW,
  and rates remain open. Batch 081 then skipped six supplies/automaton/book overrides.
  Batch 082 skipped two minor exploration packs, rebased Minor/Major to current vanilla
  plus only the documented ring/clothes roll, and kept Additional unchanged. Batch 083
  explicitly kept both generic goblin corpse overrides as `extended`. Batch 084 kept all
  seven tutorial loot overrides as `extended`. Batch 085 skipped `CHA_LooterBackpack`,
  `WLD_CHA_BanditLockpick`, and `DEN_CapturedGoblin`, restoring two guaranteed trap-disarm
  kits and the captured goblin's forced `-1` dagger roll. Batch 086 skipped all four
  `DEN_DruidTreasure_*` tables, restoring their vanilla supply/gold rolls and forced
  SerpentVenom/Robe of Summer drops. Batch 087 skipped all three
  `FOR_DeathOfATrueSoul_*` tables, explicitly accepting their ring/clothes reach reduction
  and restoring SeluneStash's forced `-1` amulet. Batch 088 skipped only
  `DEN_Harpy_Corpse` to restore `T_Gold_Meager`, while keeping `DEN_Harpy_Nest` and
  `DEN_Harpy_HiddenChest` Extended to preserve the new nest-ring source and graph reach.
  Batch 089 skipped both `UND_MyconidRevenge_QuestReward_*` tables, restoring forced `-1`
  Evil/Good amulet rolls while preserving their refs and stats through vanilla. Batch 090
  automatically skipped nine exact early-Gustav forced-header matches with identical refs,
  no outgoing `T_` refs, and proven vanilla item fallback; `T_`-ref and content-changing
  rows remain open. Batch 091 automatically skipped the remaining eight exact `UND_`
  forced-header matches, preserving all 13 valid item definitions through vanilla. Batch 092
  skipped nine early `T_`-ref exact matches only after every mutation preserved effective
  packaged+vanilla ancestry and all nine valid item definitions. Batch 093 skipped the remaining
  11 `UND_` `T_`-ref exact matches after the same effective-graph proof, preserving all 12 valid
  item definitions. Batch 094 skipped five unchanged-old-import strict vanilla subsets after proving zero route losses and only vanilla-supported gains. Batch 095 explicitly kept six central Shared routes as `extended` after owner diff review, with byte-identical output. Batch 096 skipped nine owner-reviewed post-import vanilla subsets after proving zero route losses and only vanilla-supported gains. Batch 097 explicitly kept six repo supersets as `extended` after owner diff review, with byte-identical output. Batch 098 skipped the owner-approved addition-only butler-hat superset after proving that only its explicit hat route was lost. Batch 099 skipped four mixed ring/clothes tables after proving that every effective graph change exactly matched the reviewed vanilla delta. Batch 100 explicitly kept `DEN_Weaponsmith_Trade` as `extended` after owner diff review, with byte-identical output. Batch 101 skipped five owner-approved mixed tables after exact active-line, item-source, and effective-graph delta proof. Batch 102 skipped all seven owner-approved set-C tables with the same gates. Batch 103 skipped the final four set-D tables and closed the original queue. Current flags + manifest are **2,144 = 558 extended / 18 dev / 1,568 skip**, with **200 resolved / 0 open** and clean-HEAD offline comparison PASS. Batches 083, 084, 095, 097, and 100 were content-neutral, so no pak
  rebuild was needed; batches 085–094, 096, 098, 099, 101, 102, and 103 changed only the generated treasure table and were
  built offline. Nothing was installed.
  The content-audit queue is clear: all three variants pass `--audit-strict`
  offline with zero findings. The six Character overrides were completed on
  2026-12-27, and `MaxXPLevel` was resolved using the in-game-proven
  `SharedDev > Shared` reference (vanilla 12; intentional repo value 50 remains).
  The owner's ability edits and eventual source cleanup/migration into a minimal
  set of clearly named files remain open; see `docs/HANDOVER.md`. `python3 tools/variant_review.py diffs [FILE ...]`
  regenerates review diffs without touching flags/manifest. Workflow and batch
  safeguards: `docs/attribution-workflow.md`; current evidence: `docs/HANDOVER.md`.
  Related: the balance-mod split item below.

- **Treasure curation + pack-gate integration (review tooling + standalone
  reference gate done 2026-12-27)**: atomic parsing, ordered per-table diffs,
  winner/masked/global-vanilla labels, and `validate_staged_treasure.py` are
  implemented and verified. The owner batches applied all 200 original decisions; the queue is
  closed. Incremental review and enforced variant build gating are implemented
  (`59edaba`); source-block cleanup and the 24 ignored legacy subtable rows need
  separate authorization. Measure Core/Dev staged-reference baselines and decide
  whether `pack_mod.sh` should also enforce `validate_staged_treasure.py`
  automatically; that treasure-reference gate remains manual today. `ST_ArmorShield` removal remains the
  proven failure case (2 staged errors), but the owner kept the full route after the
  item-source review. Bare engine categories remain outside the gate's scope and need
  separate semantics if desired.

- **Pre-PR wearable + custom-ring drop/vendor coverage (owner rulings 2026-12-27)**:
  the 22 alternate/orphan clothes tables, six necklace vendor tables, four final
  cloth-armor tables, `FOR_Random_Ring`, and `Clothes_Magic_Random` are retained
  `extended`; this is not authorization to delete them. Use `Clothes_Magic_Random`
  as the canonical pool for all 60 wearables and `FOR_Random_Ring` for the 12 custom
  rings. The clothes pool has **60 direct items / 19 packaged occurrences in 18 packaged parents**;
  its effective direct/base-layer/four-layer/packaged ancestor counts are **18/38/48/20**.
  The ring selector has **12 items / 18 packaged occurrences in 18 packaged parents**, with
  effective counts **18/35/44/19**. `DEN_Weaponsmith_Trade` and
  `ST_DEN_Trader_Ranged_Arrows` remain clothes parents at `0,65;1,1` (about 1.5%).
  Batch 087 and batch 088 are earlier checkpoints; batch 099 removed four mixed ring/clothes
  parents, batch 101 removed Thayan's custom ring parent, and batches 102/103 restored set C/D
  with no ring/clothes metric changes. Current scoped graph evidence: `build/treasure-review/batch-103-set-d-skips/graph-reach.log`
  and `comparison.log`; earlier checkpoints are historical.
  Observation 024 proved
  Arron's live vendor route with a separate temporary guaranteed parent probe; the
  approved Danthelon/LOW routes remain
  unverified.
  **Resolved for this PR:** observation 021 proved independent guaranteed rolls at
  shoes level 8 and `Clothes_Magic_Random` level 14, and observation 022 proved an
  existing-vanilla override with a temporary guaranteed Danthelon probe. Observation 023
  passed the approved build's load/call controls but produced two valid probable misses,
  not a positive low-percent witness. Observation 024 then produced a positive actual-stock
  witness for Arron's temporary guaranteed parent route after controlled depletion/reset;
  observation 025 then proved the remaining Arron necklace chain sufficient at level 7
  with no Arron all-clothes route in the temporary mod-wins graph. The owner kept the
  multi-item behavior and made no band edits. A positive approved-low% witness,
  Danthelon/LOW actual stock, the approved all-clothes contribution, and the live rate
  remain open verification items.
  **Beta scheduling note (owner, 2026-12-27):** the current vendor state is accepted
  for the beta tester because confirmed Arron is his primary trader until level 5–7.
  Further vendor testing is deferred to a later round, **not cancelled or marked
  complete**. Revisit the items below before calling vendor coverage complete; the
  v4.3 public beta does not close them or prove the untested routes.
  **Deferred past the v4.3 beta (not complete):**
  1. Verify actual stock for the two new ring-trader overrides with a fresh authorized
     accessible vendor/save (Arron's mechanism proof does not substitute), and complete
     the intended very-low-chance mob-drop/specific-trader routes, including the unwired
     body/cloak/shoes/boots vendor wrappers.
  2. Choose the necklace vendor's roll (currently guaranteed `1,1`; chain sufficiency
     is now live-proven by observation 025) and resolve `DEN_Weaponsmith_Trade`'s
     duplicate guaranteed vendor-chain plus direct all-clothes routes/contribution.
  3. Decide all-clothes coverage in ring-only parent
     `FOR_Village_SleepingBugbear` (separate 50% shoes-only roll). Batch 101 restored
     `FOR_ThayanCellar_Coffin_First` to current vanilla, so its former custom ring route
     is intentionally no longer shipped. Shared parent subtables can be weighted
     alternatives, not independent ring+clothes rolls.
  4. Review guaranteed vendor rolls and DisplayCase frequency weights. Boots level 8
     and robe levels 4/7/9/12/22+ remain individually unprobed; shoes level 8 and
     `Clothes_Magic_Random` level 14 are proven and intentionally retained.
  Preserve tier level gating, avoid duplicate rolls, run
  `validate_staged_treasure.py`, and verify actual drops/vendor stock in-game.
  All 200 original review decisions are resolved and the queue is empty; this does not authorize source-block or legacy-row deletion.

## Owner ideas under discussion (2026-12-27)

- **Content-audit `--diff` / `--report` (owner idea, 2026-12-27)**: extend
  `tools/audit_content.py` with an optional active-line diff against the selected
  current-vanilla block, accepting no filter (all files), one file, or one entry;
  and a concise release report such as `docs/changed_items.md` (one line per
  changed item with a short recap, not every field). Keep this separate from the
  strict completeness gate; define the report format with the owner before
  generating a tracked release document.

## Beta follow-ups (owner decisions 2026-12-27)

- **Scroll spell-level cap — FIXED, merged to main via PR #74 (owner approved
  as-is 2026-12-30), UNRELEASED (no version bump yet)**
  (beta report + owner ruling 2026-12-30): the beta tester's lvl-5 fight dropped
  a "Scroll of Sunbeam" (BG3 lvl-6 spell, needs lvl-11 slots). Root cause:
  `supportSlot` (Server/Equip.lua) picked scrolls by GROUP-TIER band, and band 3
  mixes spell levels 3-6. Fix: caster scrolls capped by the holder's max
  spell-slot level = ROUNDUP(mlvl/2) cap 6 (lvl2 spells from char lvl 3, lvl3
  from 5, lvl4 from 7, lvl5 from 9, lvl6 from 11; mlvl = entry.fixedLevel or the
  encounter base level); band clamped so low-mlvl casters in high-tier groups
  still draw lower-band scrolls instead of nothing; pick filter fails closed
  inside band 3. Spell levels cross-checked vs `tools/spell_registry.py` +
  `docs/wiki-dumps` (BG3 deviates from 5e: **Fly is lvl 3, not 5**). Casters vs
  non-casters were already distinguished (only caster-role mobs draw scrolls).
  Gates: new `tools/sim_scroll_levels.py` 26065 checks (6761 fail pre-fix =
  mutation proof, incl. Sunbeam at mlvl 5), full suite 31/31 sims + lint 24/0 +
  pytest 123/1/26. Status 2026-12-30: INSTALLED in the profile as INSTALL-8
  (pak `9935a4ba…`) and merged to main; owner watches the `support:` log lines +
  beta reports during ongoing play (verdict: minor inconvenience at most —
  re-open this issue if over-level scrolls persist; if one shows up anyway,
  check whether it came from a vanilla treasure table — different channel, not
  the support slot). Release cut (version bump + both-variant builds per
  docs/release-cycle.md) whenever the owner says.
- **Full V5 Core/Extended in-game validation — deferred past the v4.3 beta**: especially
  Core mobs whose `Equip.lua` gear refs resolve to Extended-only entries. The owner
  explicitly deferred this until after beta feedback; do not mark it complete.
- **Option-A HP clamp — deferred for v4.3**: observation 026 proves numeric MaxHP reads
  (82/82 at level 7; 73/73 at level 11), but both characters were at full HP. Before
  implementing a clamp, require a measured boosted mob's current/max HP before and after,
  negative-status semantics, status-removal behavior, save+reload behavior, an
  owner-selected cap formula, and mutation coverage. No clamp shipped in v4.3.
- **Beta leggings report — GRADUATED to the obs028 investigation (2026-12-29)**: current paks
  contain the dress-layer files, but that was not reproduction or fix evidence. Obs028 has now
  reproduced the bare-leg/seat visuals and isolated immediate-spawn pack timing, equipment-set
  replacement and baked body art with controlled slot readbacks and screenshots. Current fix
  direction and evidence are in the newest HANDOVER entry and GOTCHAS §5; the original evidence
  request remains at `build/v4.3-investigations/leggings-evidence-request.md`.

## Owner ideas under discussion (2026-12-26)

- **Split game-changing balance tweaks into a separate mod (owner, 2026-12-26)** —
  **DONE 2026-12-30 (owner note, verified against `docs/dual-release-plan.md`)**: the
  Core/Extended variant split **is** this split — direct game changes (level cap,
  `XPData*` curves, short rests, carry weight, pet buffs) ship Extended-only; Core =
  original progression + chaos content (§D2 pure/extended boundary; V5 "pure: vanilla
  progression intact, chaos content present"). Original idea kept for history: some
  players prefer the original game — max level 12, original progression speed/XP curve,
  default short rests and carry weight. Those tweaks currently live as repo layer-file
  edits (build input), shipped through generated pak overrides: level cap 50 + tuned XP
  curves (`XPData*.txt`), 3 short rests, 10x
  carry weight (global balance in `Shared/.../Data.txt`), buffed pets/companions, and
  possibly the custom armors/weapons/passives. Plan: enumerate the exact override set
  (stats diff vs vanilla), move it into its own mod/pak so the main chaos mod can be
  played with original progression. README Highlights already omits the old-school
  bullet (PR #31) pending this split.

## Owner ideas under discussion (2026-12-18)

- **Non-humanoid power gap (owner, 2026-12-18, planning stage — nothing implemented)**:
  tuned humanoids (warbands with sub-leaders, class kits) are very dangerous opponents,
  while non-humanoids are much easier to deal with — no heals, no control, no massive
  damage spikes, because they carry no class progressions. Look into (a) how non-humanoid
  groups are composed today and (b) cheap parity levers before raw stat tuning: support-slot
  scrolls/potions are proven class-agnostic (scrolls cast WITHOUT the spell being known,
  obs #005; healing potions used on each other) — a "monster leader" variant carrying
  heal/control scrolls may close much of the gap; rolled spell kits or leader statuses are
  the bigger lever. Owner-raised.
- **Non-humanoid budget multiplier (owner idea, 2026-12-18)**: +10/15/25% wave budget on
  non-humanoid fights depending on difficulty. Hook: `waveBudget` (Chaos.lua:363) already
  multiplies by `P.budgetMul` from `diffProfile()` — the single read point `Tune.lua` hooks
  — so a per-difficulty multiplier fits as a live-tunable knob; fight typing exists
  (`RACE_TO_TYPE` + `AFFINITY`). Caveats: the per-combat spawn cap (`P.maxSpawns - 1`,
  Chaos.lua:388) clips mob count — a budget bump that hits the cap is dead (the v3.84
  ladder needed explicit `spawnCap` overrides for exactly this), so extra budget needs cap
  headroom or must buy BIGGER mobs (cost = hp/10, so +budget can buy a Beholder instead of
  wolves — that does add danger). Budget buys HP, not capability: pair with the
  support/leader lever, which treats the actual gap (heals/control/spikes).
- **Support-item gating — keep the generic `prof` trigger (owner preference 2026-12-18:
  no per-creature special-rule lists)**: the generic gate ALREADY exists in the wild path —
  `doEquip = (entry.prof ~= nil and entry.prof ~= "")` (Wild.lua:699) gates the whole
  `EquipMob` (weapons + armor + support + potions): innate attackers (wolf, bulette, imp —
  `unarmed`, no prof) get nothing; prof-carrying monsters (minotaur = `SimpleWeapons`)
  get the full kit. **DONE v3.110 (branch `fix-reinforce-prof-gate`)**: combat
  reinforcements used the older coarse gate `etype == "Humanoid"` (Chaos.lua pack/leader
  spawn sites), so non-humanoid fights got NO equip at all — the spawn sites now use the
  same `canEquip` prof gate (pack + team-fallback `canEquip(e)`, leaders `teamLeader or
  canEquip(leader)`; CHAOST team entries keep always-equip). 40 non-humanoid entries
  newly equipped; gate tool `tools/check_equip_gate.py`. No template minting needed
  (runtime `TemplateAddTo` gives). Giving imps scrolls would be a DB-entry data change
  (add `prof`), not a new rule system — owner decision, not requested now. Open data gap:
  Gnome Deep Ranger has no prof in vanilla stats, so it now gets nothing everywhere
  (consistent with the wild path) — equipping it is a DB-generator change if wanted.
  (Correction 2026-12-18: an earlier chat claim that potions/support run ungated for
  every mob was wrong — the call sites gate on prof/type.)
- **Level-label disconnect (owner question, answered 2026-12-18)**: the "lvl 1" on spawned
  monsters is the template's native level — cosmetic (v3.28 finding: `SetLevel` removed in
  v3.3; HP/ExtraAttack come from the fixed stat block). The 100-200 HP is native Vitality
  of big stat blocks (Beholder 180, Vampire Squid 142 — `CreatureDB.lua` carries them
  verbatim); encounter scaling is the budget math (cost = hp/10 vs hostLevel × rand(2-4) ×
  profile), `MOB_HP_BOOST` is off. Anything vanilla gates on character level would see "1" —
  probe only if observed in play; do not chase.
  **Superseded in part 2026-12-29:** the owner explicitly selected a display-name-only
  `[L<n>]` suffix using post-spawn `Osi.GetLevel` (see the newest HANDOVER entry and
  `tools/sim_native_level_names.py`). This does not revive `SetLevel`, native stat scaling,
  or a claim that the suffix is an encounter/budget level; the old mechanics warning stands.
- **Spiky arrow stacks (owner bug report 2026-12-18 — FIXED in v3.109, branch
  `fix-spiky-arrow-stacks`)**: a mlvl-11 hunter rolled a 5-arrow
  Smokepowder stack (`supportSlot` gives every ranged pick a 3-6 stack; the v3.48 ruling
  gated WHO gets Smokepowder, not HOW MANY) and fired 2/round. Owner ruling: spiky arrows
  (Smokepowder AND Detonation) are qty 1 and at most ONE spiky pick per mob — never both,
  never 3-5x; extra spiky rolls reroll to a plain arrow of the same pool. The two live in
  different band pools (2 vs 3) so they cannot co-occur today; the guard makes it
  structural. Detonation has no mlvl gate (unlike Smokepowder's >= 11) — flagged,
  unchanged. Verified by `tools/sim_support_arrows.py` (new): 8512/8512 checks on the real
  `Equip.lua`; the old code failed 223/300 trials with stack > 1.
- **Recurring nemesis party (owner, 2026-12-18; MVP SHIPPED in workspace,
  not packed — see status at entry end)**: named rival party, persisted per run in a ledger, recurring
  ~1-2 fights per player level, levelling via the pre-minted CHAOST template
  ladder (no runtime leveling — SetLevel crash landmine). **Decisions**:
  (a) REUSE the CHAOST matrix (`CHAOS_TEAMS[build][level]` × race/gender) — no
  NEM_ template minting; (b) BOTH spawn modes eventually — ambush 30-40m out
  out-of-combat AND crash into existing fights, crash does NOT skip boss
  fights (owner: no 'safe' zones/fights); (c) roster generated when the ledger
  is EMPTY (backfills old saves) — no new-game detection needed; (d) DYNAMIC
  SIZING: party size read at spawn time = #DB_Players (players only, pets
  excluded — v3.114 partyInCombat already uses this; probe to confirm it
  reflects the full party outside combat); owner's enemy_size_range table
  (party 1→(1,1), 2→(2,2), 3→(2,4), 4→(3,5), 5→(4,7), 6→(5,8), 7→(6,9),
  8→(6,10), 9→(7,11), 10→(8,12); >10 clamps to row 10) rolls N; the roster is
  an ORDERED GROWING list — spawn the FIRST N members; while #roster < N
  append new members (new name/build/race/gender) and persist, so a 3-man
  party met earlier keeps its names/classes when the team later grows to 5
  (core members first, recruits appended); roster only grows, max 12; (e)
  trigger = per-level budget rand(1,2) spent by two channels
  (exploration-heartbeat ambush / CombatStarted crash), timing paced by XP
  progress toward next level — probe FIRST for a readable current-XP query
  (vendor doc proves Osiris XP calls exist, `AddExplorationExperience`; ⚠️
  repo XPData.txt curve is owner-modded, read requirements at runtime);
  (f) tutorial gate = reuse the ^TUT_ level check (Chaos.lua/Wild.lua v3.76
  pattern) to disable BOTH channels on TUT_ levels; (g) names = plain strings
  persisted in the roster ledger + SetStoryDisplayName re-apply (leader-name
  pattern), name pool reuse Flavor.lua FIRST×EPITHET — no new loca needed.
  One active nemesis party at a time. Members yield-and-flee at low HP
  (intercept before death, ledger-tracked return) — open technical question
  (HP poll vs death-event hook). OPEN: whether nemesis spawns are tagged
  CHAOS_Spawn (→ patrol guard suppresses ordinary reinforcement waves in
  nemesis fights); ambush channel default = no spawn while camped
  (WildAtCamp pattern). Fully separable: own `Server/Nemesis.lua`,
  `NEM_`-prefixed stats/loca/ledger keys/console commands. Open questions:
  save-mid-fight handling, loot/calling-card, pursuit behaviour, true-death
  roster removal. Phasing: MVP (roster + growing-roster logic + persistence +
  console commands incl. XP and party-size probes) → ambush channel → crash
  channel → ladder+flee → polish.

  **MVP status (2026-12-18, branch `feat-nemesis-party`, uncommitted→committed
  as checkpoint)**: `Server/Nemesis.lua` + `tools/sim_nemesis.py` (669 checks,
  all green; full sim suite + `lint_lua.py` green). Ledger `ChaosNemesis`
  (mod var + `ChaosUL_Nemesis` user var), entry format
  `name|build|race|gender|role`; `ensureRoster()` fills core of 4 via
  `pickBuild` then appends to the party-size row; `spawnNemesisTeam()` picks
  `CHAOS_TEAMS[build][*]` at the host-level rung (race/gender-filtered, ties
  lower); tutorial gate `^TUT_`; spawns `markSpawned` + `tagAsOurs`
  (CHAOS_Spawn) so the patrol guard suppresses ALL reinforcement channels in
  nemesis fights. No auto-trigger yet. Console: `!chaos_nemesis` (status),
  `!chaos_nemesis probe` (XP getters + DB_Players + TUT flag — the phase-2
  probe), `!chaos_nemesis force [N]`. Flavor.lua: `villainName` → global
  `VillainName()`. NEXT: owner packs+installs, runs `probe` in-game.

  **ManyMoreMonsters lift (2026-12-18, offline pak extract `/tmp/opencode/mmm`)**:
  their "Team Trajectile" (Adam1/Liam1/Mike1 = pre-placed level NPCs,
  `MMM_THIEFTRIO_*` root templates, NOT Lua-spawned) uses a **post-death
  resurrect+flee** in `MonsterJam/Wildlands.lua` ~1291: `Died` listener
  (arity 1, after) per member → `Osi.SetCanFight(g,0)` +
  `Osi.Resurrect(g,"",0)` + `Osi.AddBoosts(g,"Invulnerable","",g)` →
  `WaitFor(2000)` → `Osi.CharacterMoveToPosition(g,x,y,z,"Sprint","",0)` flee
  + overhead speak + `MMM_IGNOREAOO` status + `Osi.PlayEffect` +
  `Osi.SetOnStage(g,0)` despawn. Candidate for phase 3 (owner open to
  lifting it, replaces the pre-death HP-intercept idea — owner 2026-12-18:
  post-death resurrect is one-shot-proof, a killing crit never gives an HP
  poll a chance; Died always fires). Phase-3 open probes: does Resurrect
  restore full HP; do loot/XP/combat-end fire on the death tick before the
  revive.

  **fleetest probe implemented (2026-12-18, same branch, packed+installed)**:
  `!chaos_nemesis fleetest [kill]` in Nemesis.lua lifts the chain verbatim
  (Died arity 1 → SetCanFight 0 → Resurrect → AddBoosts Invulnerable →
  WaitForRealtime 2 s → CharacterMoveToPosition Sprint +25 m on X →
  WaitForRealtime 3 s → SetOnStage 0) with per-step logging + a
  post-resurrect HP re-read (candidate getters GetHitPoints/GetHp/GetHealth
  + entity StatsComponent.HitPoints; the 1-HP setup damages via the
  !chaos_leak-proven ApplyDamage). The Invulnerable boost is MMM's own
  (MMM Utility.txt) — pcall-guarded, present on MMM installs. sim_nemesis
  +10 checks (680/680). In-game verification pending: Resurrect HP restore,
  loot/XP/combat-end on the death tick.

  **obs #018 (2026-12-18, tutorial save; log in `disposable-text/`)**: force
  VERIFIED in game (1 hostile spawned, named, equipped, fought rounds 1-7,
  died; tutorial gate bypass logged). fleetest chain did NOT fire (runtime
  Died listener registered from the console command never fired); fresh
  actors read HP=-1 until settled; 2 of 3 forced recruits were unspawnable
  (independent race/gender rolls vs the matrix's FIXED-sex donor combos —
  GOTCHAS §7). All three fixed: load-time Died listener + FLEE_ARMED
  registry, 1 s HP settle guard, combo-based generation + substitution
  fallback + `!chaos_nemesis reset`. Probe results: DB_Players works (party
  size 1 read in tutorial, outside combat); ALL Osiris XP getters absent;
  `entity.Experience` exists (userdata) — phase-2 XP lead, probe now dumps
  its fields. RETEST PENDING: fleetest kill with the load-time listener;
  then Resurrect HP restore + loot/XP on the death tick.

  **obs #018-2 (2026-12-18 retest)**: the 1-HP setup is PROVEN (32 -> 1 via
  GetHitPoints after the 1 s settle; the SE console's 'GetHitpoints' case
  warning is console-only, in-mod lookups work at any casing). The load-time
  Died listener ALSO did not fire for our spawns — deaths and +20 XP were
  registered by the game — so the chain now runs off a shared IsDead poll
  (500 ms realtime); the Died listener is kept as backup. XP probe SOLVED:
  `entity.Experience` fields TotalExperience / CurrentLevelExperience /
  NextLevelExperience are readable (GOTCHAS §8) — phase-2 XP pacing
  unblocked, no XPData parsing needed. RETEST PENDING: fleetest kill via
  the poll; then Resurrect HP restore + loot on the death tick (+20 XP on
  kill is already confirmed).

  **obs #018-3 (2026-12-18, CHAIN VERIFIED end-to-end in game)**: IsDead
  poll caught the kill same-tick -> Resurrect ok -> Invulnerable boost sent
  -> flee sprint ordered -> SetOnStage(0) despawn. Resurrect read HP=0 at
  the resurrect tick, but the mob AUTO-HEALED +32 (full) just after
  respawn — phase-3 members return at full HP, no healing code needed.
  Death-tick side effects (owner observations): **-20 faction reputation**
  on the kill (the spawned CHAOST body carries a faction), **+20 XP to the
  player per kill** (repeatable farm if nemeses return), and the resurrected
  mob can initiate conversation. Phase-3 open: reputation handling
  (probe a restore route via Osiris faction functions / accept the cost /
  other), loot on the death tick, XP-farm acceptance.

  **reptest probe implemented (2026-12-18, same branch, packed+installed)**: the
  owner asked whether reputation can be stripped WITHOUT new templates/roots
  and accepts silent accumulation "if or when". `!chaos_nemesis reptest [probe]`
  spawns THREE passive bodies around the host — chaost (CHAOST class-build,
  the nemesis/fleetest route), poolguard (the vanilla Duergar Guard Melee
  template `Dwarves_Female_Duergar_Guard_Melee_94f7da13-…` straight from the
  pool — the SAME template CHAOST uses as its dwarf_f donor, so the A/B
  isolates derivation vs direct spawn), wolf (negative control, expected NO
  reputation cost). All candidate Osiris faction/reputation getters
  (GetFaction/GetCharacterFaction/GetFactionFromCharacter/GetFactionReputation/
  GetReputation) and entity components (Faction/FactionComponent/Reputation/
  ReputationComponent) are pcall-guarded — existence AND signatures unknown,
  the probe maps both. Owner kills the three bodies, watches for floating
  reputation text, then `reptest probe` re-reads host + all guids. Template
  route (mint a faction-less root) remains the fallback, but faction also
  drives AI hostility — needs its own probe. NEXT: full BG3 restart (a save
  reload does not reload mods), then run `reptest`.

  **obs #018-4 (2026-12-18, log in `disposable-text/`)**: reptest RAN after
  the owner's full BG3 restart + load (mods reload ONLY on restart — owner
  confirmed 2026-12-20). Probe results: **Osi.GetFaction
  WORKS** (returns "Name guid": host = `Hero Player1_…`; wolf, pool Guard
  AND CHAOST monk all = `Neutral NPC_cfb709b3-220f-9682-bcfb-6f0d8837462e`);
  GetCharacterFaction/GetFactionFromCharacter/GetFactionReputation/
  GetReputation all ABSENT; `entity.Faction` component EXISTS (userdata;
  keys SummonOwner, field_0, field_18, field_8 — values not yet dumped);
  no Reputation component. Owner killed all three: NO floating reputation
  text on any. The obs #018-3 -20 is therefore NOT explained by GetFaction
  (the 018-3 fleetest body was also a no-SetFaction CreateAtObject spawn) —
  context (witnesses/region/dialogue) or a stale read is the leading
  theory. **reptest v2 (same commit)**: dumps entity.Faction field VALUES,
  new `reptest evil` mode (SetFaction(EVIL) on chaost + poolguard, wolf
  neutral control — the mod's own runtime route, no new templates) + a 2 s
  delayed re-probe for the stale-after-SetFaction note (Wild.lua). Owner
  retest pending: `!chaos_nemesis reptest evil`, kill all three, watch for
  floating rep text.

  **obs #018-5 (2026-12-20, log in `disposable-text/`, single session — the
  ~2x file size is just the extra probe rounds + long field-value lines)**:
  `reptest evil` VERIFIED SetFaction(EVIL): immediate post-SetFaction reads
  are STALE (Neutral NPC), +2 s reads show `Evil_4be9261a-e481-8d9d-3528-
  f36956a19b17` via BOTH Osi.GetFaction and entity.Faction field_18/field_8
  (both = faction GUID; field_0 = entity handle carrying a [DEAD] tag only
  while the actor is unsettled; SummonOwner=nil). Wolf control stayed
  Neutral NPC_cfb709b3-… Host faction GUID = 6545a015-1b3d-66a4-6a0e-
  6ec62065cdb7 (Hero Player1). Post-kill `reptest probe` (+00:02:13) still
  read all three fine with no [DEAD] — inconclusive whether the kills
  registered; **IsDead is now logged every probe round**. OPEN (owner input
  needed): did the kills actually happen, and did any floating reputation
  text appear over the head on EVIL kills vs the neutral wolf? That A/B
  decides whether SetFaction is a reputation-control route for phase 3.
  **OWNER CONFIRMATION (2026-12-20): all three bodies DID die; NO floating
  reputation text on ANY kill — EVIL-faction chaost + poolguard AND the
  neutral wolf alike.** => faction assignment does NOT drive the visible
  reputation outcome in the wild; the obs #018-3 -20 is context-linked
  (tutorial level / witnesses / resurrect-dialogue), not faction. Also
  confirmed: dead bodies stay readable via GetFaction/entity.Faction
  (corpses not reaped immediately), and field_0's [DEAD] tag marks only the
  unsettled fresh actor, NOT actor death — Osi.IsDead (now logged every
  round) is the death authority.

  **phase-3 integration (2026-12-20, owner chose "accept & proceed" after the
  reputation A/B came back negative)**: every real roster member spawned via
  `spawnParty` (the `force` console route for now; ambush/crash channels
  later) is armed with the verified MMM chain — `armFleeOnDeath(mob, name,
  hostX + FLEE_DIST, hostY, hostZ)` at spawn, forward-declared because the
  chain section sits below spawnParty in the file. Death → 500 ms IsDead
  poll → SetCanFight(0) → Resurrect → Invulnerable boost → flee sprint →
  SetOnStage(0) despawn; NEM_ACTIVE keeps the alive/dead bookkeeping for
  `status`. sim_nemesis 727/727 (scenario 21: 2 members armed, both chains
  run, registry drained). Reputation cost accepted for now (owner
  tolerant; wild kills show no visible rep change on any faction). NEXT:
  owner in-game test — restart + load, `!chaos_nemesis force 2`, kill one
  member, watch the chain in the log; then the ambush/crash trigger
  channels (phase 2 XP-paced timing uses the solved entity.Experience
  reads).

  **obs #018-6 + flee polish (2026-12-20)**: owner force-2 test VERIFIED the
  phase-3 chain end-to-end on real members (hostile but wait for first
  attack; skills used; died → revived full HP → despawned; XP yes, loot
  no). TWO gaps: members despawned ON THE SPOT (no visible run) and said
  nothing. Fixes shipped: (1) MMM timeline — sprint order issued TWICE
  (+2 s, +4.5 s) with ~6.5 s of running before the despawn (~8.5 s total),
  every Osiris call now logs its pcall result and each sprint logs the
  actor's position before the order (diagnostics); (2) corny overhead
  lines — six bombastic lines via the MMM ForceOverhead status pattern
  (CHAOS_SPEAK_TEMPLATE + CHAOS_FLEELINE_1..6 in CHAOS_Boosts.txt, texts
  hand-written in ChaosReinforcements.xml), random pick per flee; (3)
  NEM_ACTIVE entry cleared at despawn (despawned members no longer count
  as ghost "alive" in `status`). sim_nemesis 731/731. Owner retest:
  restart + load, `!chaos_nemesis force 2`, kill both, watch the sprint +
  overhead line, then capture log 018-7.

  **obs #018-7 (2026-12-20, VERIFIED in game)**: both members showed a
  corny overhead line (CHAOS_FLEELINE_1 + _5 in the log) and mob #2
  visibly sprinted away before despawning; mob #1 despawned on the spot —
  owner: he was semi-surrounded, likely no path to the fixed flee point
  (host + 25 m on X). Accepted as a pathing limitation for now. Log
  nuance: the sprint#1/#2 position readings are identical for both mobs
  because they are taken AT order time, before the engine processes the
  move — the log cannot prove movement as timed; a position read at the
  despawn step (right before SetOnStage) would show start-vs-end coords
  if we ever want log-level proof (one-line addition, owner's call).
  Phase-3 flee chain + corny lines: DONE. Next: ambush/crash trigger
  channels with XP-paced timing.

  **phase-2 trigger channels (2026-12-20, shipped)**: per-level budget
  rand(1,2) spent by two channels, XP-paced (trigger 1 >= 34%, trigger 2
  >= 67% of CurrentLevelExperience/NextLevelExperience — semantics to
  verify in-game via the `trigger` state dump). **crash** = CombatStarted
  with host in combat -> party spawns in round 1 (boss fights included,
  no safe zones); members keep the CHAOS_Spawn tag so Chaos.lua's
  reinforce() guard no-ops further waves ("fight vs our own patrol").
  **ambush** = 15 s heartbeat, out of combat, 60 s load grace, 30 s camp
  quiet window (any camp event refreshes it); spawns 30-40 m out on a
  random bearing; aggro at 12 m via the Wild.lua pattern (SetFaction(EVIL)
  + SetHostileAndEnterCombat(EVIL, HERO, mob, host)). Gates: ^TUT_,
  one active party (NEM_ACTIVE), channel-used flags, budget. Console:
  `trigger` (state dump), `trigger ambush|crash` (forced, no budget
  spent). MVP calibration items for in-game verification: XP field
  semantics, load-grace length (wild uses 210 s), budget persistence
  across game restarts (in-memory only for now). sim_nemesis 756/756
  (scenarios 22-26: budget roll, XP gates, ambush spawn + proximity
  aggro, crash gates + load grace, tutorial/camp gates, forced routes).
  Sim isolation fix: resetGlobals now clears LISTENERS/SUBSCRIBERS/
  COMMANDS so each fresh() module load starts clean (old instances'
  heartbeats no longer cross-talk).

  **obs #018-8 + disengage cleanup (2026-12-20, shipped v3.116)**: playtest
  of the forced ambush (party 6 / level 7, 5 members): automatic triggers
  correctly gated at 13% XP (3611/27337); four members died and ran the
  full flee chain; Grimjaw the Twice-Dead survived outside the walkable
  area and kept NEM_ACTIVE non-empty, so every future trigger stayed
  gated even after COMBAT ENDED. **Owner rule**: player leaves combat ->
  despawn LIVING members (dead ones finish their chain; a waiting ambush
  party is skipped; no budget refund). Implementation: dedicated 1 s poll
  on any-DB_Players-in-combat, true->false edge only, started from the
  CURRENT state; SessionLoaded invalidates + restarts via a 1 s
  WaitForRealtime (DB reads outside the SessionLoaded restricted context,
  GOTCHAS §3). sim_nemesis 773/773 (scenarios 27-33: basic despawn, dead
  member skipped, waiting ambush skipped, no-transition force route
  preserved, false->true edge, SessionLoaded restart, gate reopens);
  mutation test pre-fix: 10 checks fail. Owner retest: restart + load,
  `trigger ambush`, aggro, flee -> survivors vanish ~1 s, gate reopens.
  Follow-up candidate: walkability-validated ambush spawn positions (the
  Grimjaw case) - needs a position probe; cleanup covers it meanwhile.

  **v3.117 edge cases (2026-12-20, owner pre-test review, shipped)**: four
  additions on top of v3.116 - (1) ambush centres now use Wild.lua's
  exported `WildFindSpot` (parameterized `pickSpot`; `findGroupSpot` kept its
  signature for sim_reach_gate's instrumentation anchor): walkable + reachable
  centre, automatic channel skips when no spot exists (no spend), forced
  route fails open; this also resolves the follow-up candidate above at the
  source. (2) Per-level trigger state persisted in the `ChaosNemesisTrigger`
  ledger (`level|budget|spent|ambushUsed|crashUsed`) - restored on load,
  written on roll + every spend; level-up re-rolls; `reset` clears it
  (supersedes the earlier "in-memory only" calibration item above). (3)
  Automatic ambush spends ON AGGRO instead of at spawn (owner's preferred
  semantics; the "any spawn = spend" alternative is unnecessary - forced
  console routes still never spend). (4) 20 min TTL sweeper for parties
  stuck out of combat (active player fights exempt; owner range 10-30 min,
  one constant). sim_nemesis 801/801 (scenarios 34-38: save+load restore,
  level-up, TTL sweep + no-sweep-in-combat, unengaged-sweep retry, forced
  no-spend, WildFindSpot ok/none/absent, reset clears trigger ledger);
  mutation test pre-fix fails; full sim suite green.

  **Edge case from obs #018-9 (2026-12-20, owner to decide)**: a waiting
  ambush party can become engaged WITHOUT our aggro code firing, in two
  ways - (a) ENGINE-engaged: dragged into another group's fight / turned
  hostile by the engine (018-9: yellow during the wisps fight, red when the
  owner circled back in stealth); (b) PLAYER-PROVOKED: the owner shot and
  damaged one member before fleeing (still yellow at that point; the
  engine's retaliation turned the party red on the player). In both cases
  nemAmbush stays set, so the disengage cleanup's waiting-party skip
  applies and only the 20 min TTL cleans the party up (budget never spent
  either). Possible refinement: in the 15 s heartbeat, if any waiting
  member reads IsInCombat == 1, treat the party as engaged - spend the
  budget (automatic channel only; forced never spends) and clear the
  waiting state so the disengage despawn can act when the player next
  leaves combat. One check covers both engagement sources. **RESOLVED in
  v3.118 (owner chose "implement the check")** - proximity aggro keeps
  precedence when the host is within 12 m; sim_nemesis scenario 39.

## v3.98 follow-ups (2026-12-10, dress layer settled for the vampire)

- **The rest of the pool, censused (2026-12-10, offline: 526 `CHAOS_DB` entries, walking
  `ParentTemplateId` through the six cached RootTemplate extracts)**: **507** carry a body
  resource of their own (wolf, bear, devil, displacer beast ... — a creature's resource *is* its
  pelt, so they are dressed by definition), **12 still inherit `c0807a07-...`**, and **6** have none
  at all (Beholder, both Vampire Squids + the Tentacle, Corpse Flower, Myconid — body-less by nature,
  and nobody has ever seen them naked). `c0807a07-...` is **`BASE_Humans_Male`'s own** body resource
  (`BASE_Bipedal` carries the same id), so these 12 are not invisible — they are the "neutral
  traveller" spawns of obs #009, already showing as *half-composed* (fine shirt torso, bare legs, bare
  feet): same disease as the vampire's, milder stage.

  | pool entry | MapKey | same-stem template that HAS a body resource |
  |---|---|---|
  | Human Commoner | `BASE_Humans_26287685-...` | many (`BASE_Humans_Female*`, `HumansCrowd_*`, `HumansCitizen_*`) |
  | Human Commoner (aggressive) | `BASE_Humans_Male_Aggressive_e0eaf4bd-...` | none |
  | Human Melee — FlamingFist | `Humans_Male_FlamingFist_Melee_e135793f-...` | `..._Melee_Attacker`, `..._Melee_Defender`, `HAV_Marcus...` |
  | Human Melee / Ranger — Guard | `Humans_Male_Guard_Melee_d3b7cade-...`, `_Ranger_d69a8013-...` | none |
  | Human Melee — Guild | `Humans_Male_Guild_Melee_20ad8b35-...` | none |
  | Human Melee / Ranger — Harper | `Humans_Male_Harper_Melee_1954daf0-...`, `_Ranger_a196cb6b-...` | none |
  | Human Melee / Ranger — Zhentarim | `Humans_Male_Zhentarim_Melee_58876bb3-...`, `_Ranger_5c6e3640-...` | none |
  | Human Melee — Oathbound | `UND_StoneCursed_99e81cea-...` | none |

  Only Commoner and FlamingFist have a same-stem template with its own body resource; for Guard,
  Harper, Guild, Zhentarim, Aggressive and StoneCursed the male stem has **zero** same-stem donors, so
  the candidate is a human resource from a neighbouring stem (the vampire's donor came from a
  different template in the same family — a *monster's* resource is what breaks). Human candidates
  worth trying, all copied from vanilla root templates: `BASE_Humans_Male_Crowd` `4047c801-…` (street
  clothes), `BASE_Humans_Male_Crowd_Rich_A` `6efa6e3e-…` (fine clothes),
  `BASE_Humans_Male_Crowd_Guard_A` `d1f4b7e5-…` (a guard crowd body — same job, same race/gender),
  `BASE_Humans_Male_Crowd_Citizen_A_Pattern_A` `b447444a-…` / `_Patterned` `7b2a4fad-…`, and
  `Cine_Humans_Male_Guild_Melee_01` `2f4005b0-…` (the only male faction human with a CVRID).
  **Closed by v3.101/v3.102**: all 12 human stems now carry a promoted body (`CHAOS_DRESSED` = 13
  entries with the vampire), each dressed node carrying the pool entry's own vanilla stats, so
  `chaos: pool dressed - 13 entries` is the line to watch in the load log. The probe mechanism
  (an entry with no `pool` key) stays in the generator for the next candidate that shows up.
  What is left, if the owner ever wants it:
  * **Body variety**: `CHAOS_DRESSED` maps exactly one body per pool entry, so the unused variants
    (`RICH`, `GUILD`, `CROWD`-on-Guard, `CROWD`-on-StoneCursed) never spawn. Mixing bodies across a
    squad needs `dressPool()` to pick per spawn (roll, or hash the actor) instead of rewriting the id
    once at load — a small change in `Chaos.lua`, not in the generator.
  * **FlamingFist livery**: those two stems currently get the generic guard-crowd armour. Vanilla's
    own same-stem bodies exist and are untried — `Humans_Male_FlamingFist_Melee_Attacker`
    `9328ba05-…`, `..._Melee_Defender` `e4fa651c-…`, `..._Ranger_B` `f534bbdd-…`, `..._Cleric`
    `6e90a7dd-…` — one `!chaos_look flamingfist` ladder each to see whether the red livery is worth
    the swap.
  * **Female faction humans**: the pool only draws `Humans_Male_*` stems, so a
    `Humans_Female_Guard_Melee` body (`80b279c0-…` carries its own CVRID) is moot unless the roster
    grows.
  **There is no offline shortcut for the rest**: the resource is only a pointer. `Shared.pak`'s
  `Content/[PAK]_CharacterVisuals/_merged.lsf`
  (1.97 MB) is a `MaterialPresetBank` — 622 `Resource` nodes, id → CVRID, `Name` → the owning
  template (`bafff507-...` → `Vampire_Spawn_A_c8bdda43-...`) — and
  `[PAK]_Character_Visual_Templates/_merged.lsf` (18 KB, 168 nodes) is the same kind of thing.
  Neither lists garments, so "has a CVRID" ≠ "is clothed": every candidate earns its place by an
  in-game eye test. Recipe to extend the ladder: add the entry to `DRESSED` in
  `tools/gen_look_templates.py` (one `variants` line per candidate donor, and NO `pool` key while
  probing) and re-run it — `!chaos_look <fragment>` then spawns BARE plus each candidate, labelled;
  give the winner a `pool` label to make it live.
- **Production dressed spawns still need portrait curation (2026-12-29)** — obs030-2 proved that paired `Icon` +
  `GeneratePortrait` overrides on the original parent fix the probe portraits without changing body art
  or L8 mechanics, and `tools/gen_look_templates.py` now supports those fields. The **13 live mappings
  remain unchanged** and still need owner-selected donors/promotion; do not use parent overrides. The
  generic female refugee and exact female civilian probe donors were accepted, but production scope
  beyond those probes is not curated.
- Now that a dressed vampire's look is baked into its body resource, the garment **pack** give on such
  races is a visual no-op but may still fill equipment slots (loot). Worth a look if a dressed mob
  starts carrying gear nobody asked for: `Equip.lua`'s `CLOTHED_RACES` route vs `CHAOS_DRESSED` entries.
- `tools/build_creature_db.py` keys `CHAOS_DRESSED` on the BARE pool id, so if that tool ever
  reads our own pak templates it would list `CHAOSDRESSED_*` as a second entry. Add a name
  filter then; today it only reads vanilla extracts, so this is latent.

## v3.88 follow-ups (2026-12-07)

- **Weapon stat distribution needs a balance pass (owner asked for this note)**: v3.88 closed
  the *coverage* holes (every class now finds its own ability at +1..+3 —
  `tools/item_coverage.py --classes` reports "no gaps"), but the **mix inside a category is
  lopsided**. Con is deliberately the generic filler, yet it rides along on nearly every rung
  (17 Con weapons at +1 vs 2-3 each for Wis/Cha/Int), and the family a build actually wants
  may carry the wrong ability: a two-weapon fighter wants **light** weapons granting **Str**
  (Handaxe, Light Hammer, Scimitar, Dagger), while our light rungs hand out Dex; a sword-and-
  board cleric wants one-handed **Wis** beyond Mace/Morningstar. Next move when balance is
  picked up: lay out a grid of *proficiency category* (light / one-handed / two-handed /
  versatile / ranged / finesse) × *ability served* × *band*, and fill so each category has at
  least one honest option per ability that a class using that category cares about — the owner
  explicitly wanted additive rungs last time ("do not change existing items"), so prefer new
  rungs/families over re-pointing `Ability(...)` on items players may already own. Also worth
  revisiting then: whether Con should keep doubling onto every ability rung now that the
  specific abilities are covered (it dilutes the "pick between plain +3 or +1-with-stat"
  choice the ladder exists to create).
- **`tools/item_coverage.py` counts a rung per *family*, so 20 of the v3.88 rungs share a
  template with vanilla's own `+1`/`+2` item** (only 12 needed minting). Harmless for the
  matrix, but the shop will list several identically-named "+1"s per family — if that reads
  badly in game, the lever is distinct `DisplayName`s in `tools/item_name_table.json`
  (re-run `gen_item_templates.py`), not new stats.
- **Zeth stat-jewellery prints vanilla jewellery names, several of them shared** (owner saw
  "Burnished Necklace +1 Dex" in a shop, 2026-12-07). The 12 `ARM_Zeth_<ABILITY>_Necklace_1/2`
  entries (ours, from 39de7a9) borrow `LOOT_GEN_Amulet_Necklace_*` templates, so
  **"Burnished Necklace" is both +1 Dex and +1 Cha**, and "Polished Necklace" is +1 Wis
  (Uncommon) *and* +2 Dex (Rare) — same words, different ability and rarity on one shelf.
  Weapons/armour escape this because the "+N" carries the difference; jewellery has no "+N".
  If it ever reads badly, the fix is `tools/item_name_table.json` + `gen_item_templates.py`
  (name variants like *Burnished Necklace of the Quick*), not new stats. 74 printed names are
  shared by 2+ of our entries overall — most are ladder rungs (three `Chain Mail +1`s from
  different ladders) and read fine.
- **Do our robe rungs print a name?** 14 `ARM_Robe_Body_*` rungs + `FOR_Boots_Cha_2` point at
  root templates with no `DisplayName` (`ARM_Robe_1`, `ARM_Vanity_Circus_Shoes_A`), and two
  `ARM_Zeth_*_Necklace_2` at unused pearl variants with the same gap. Vanilla does the same
  thing and is not visibly broken, so the in-game answer decides whether this is worth
  minting names for (HANDOVER v3.88 has the details; GOTCHAS §5 explains why the offline
  tools cannot answer it).

## v3.84 follow-ups (2026-12-06)

- **Escalation ladder = farmable XP/gear (owner raised it, deliberately not fixed now)**:
  a long fight now ends in up to three escalating waves (x1/x2/x3 of a normal wave budget),
  so a party that *wants* the extra mobs can stall a fight and harvest the rewards. Owner's
  own read: "pretty irrelevant — the player could just as well wait in the world for 3x
  spawns to happen and then engage", so it is not worth neutering the feature for. Revisit
  if it shows up in practice; the levers would be a per-wave XP/loot discount for waves the
  party summoned by stalling (the log already records tier + round), tightening the wild-pack
  cap that already limits idle farming, or capping escalation waves per save rather than per
  combat. Nothing XP-side has been touched.

## v3.83 follow-ups (2026-12-06)

- **`!chaos_rename <text>` renames to "chaos_rename <text>"**: SE passes the command name as
  the handler's FIRST arg (vendor doc: `!test 1 2` → `testCmd("test", 1, 2)`), and this
  handler joins every varargs. One-line fix (`select(2, ...)`) — documented in
  `docs/console-commands.md` §3.7, not worth a version on its own.
- **The offline Lua syntax checker lives in /tmp and keeps disappearing** — **DONE
  2026-12-30 (owner note + verified)**: the checker already lives in the repo as
  `tools/lint_lua.py` (offline parse of every mod .lua via lupa; file read and
  confirmed present). `/tmp/opencode/` is wiped — the old `luacheck.py` is gone and
  not missed. Owner ruling: /tmp is just a tmpfs dir, files always vanish — only the
  lupa **venv** needs regenerating on demand, recipe already in AGENTS.md ("Lua"
  validation gate). No separate `tools/check_lua_syntax.py` needed. Original note:
  (`/tmp/opencode/luacheck.py`, lupa venv `/tmp/opencode/luachk`).
- **Round estimates are per-character-turn based.** PROVEN in playtest 2026-12-06: the engine's
  `CombatRoundStarted` fires, and `TurnStarted` is per character (11 events inside one engine
  round), so the fallback is only insurance — and it now re-snapshots who-is-in-combat on every
  round step. If it ever has to drive, expect it to lag when participants die mid-fight (dead
  chars stop accruing turns); a better model then: count only the host's turns.
- **Escalation is off for a fight restored from a save mid-way**: the round clock + `armed`
  are session tables (the Lua state resets on load), so a save loaded INTO a round-9 fight
  restarts its escalation clock at whatever round the new session counts. Only costs a
  late wave in a rare case; persisted ledgers would be needed to fix it properly.

## Wild ambushes: random fights WITHOUT an existing combat (owner question, 2026-10-31)

Vanilla has NO engine-level random encounters: the Osiris header only offers
`Random(modulo, out)` + trigger hooks (`EnteredTrigger`, `TriggerGetRandomPosition`),
and triggers are level objects placed in binary level data — every vanilla "random"
ambush is a designer-authored trigger + small authored candidate set rolled at runtime.
BUT the chaos engine can do genuinely unprovoked random fights with proven primitives:
- heartbeat `Ext.Timer` loop (30-60 s) while exploring + not-in-combat/not-in-dialog
  checks (guard with `DB_Is_InCombat` / `IsInCombat` query);
- spawn near but not on the player: `GetPosition(player)` then `CreateAt(template,
  x, y, z, ...)` (raw coordinates — call exists, story_header.div:507) with offsets,
  or `CreateAtObject` at larger distances;
- `SetFaction` + `SetHostileAndEnterCombat` STARTS the combat (no existing fight
  needed — the call's purpose is starting one);
- same pools/budget/gates/leader logic as the reinforcement engine; maybe a lower
  chance + the existing stacking trigger, and honour-gate at release.
Candidate UX wrinkle: pick mob type by the region? (no cheap region->theme map yet;
RACE_TO_TYPE-style discovery would be needed — or just roll the DEFAULT_TYPES pool).

## Spawn placement / combat edge (owner note, 2026-10-31)

A leader spawned next to an enemy at the edge of the player's vision and stood OUT of
combat, joining only when the player approached. Probably the anchor enemy's combat did
not propagate to the spawned mob at `SetHostileAndEnterCombat` time (distance or turn
boundaries). Owner verdict: fine for now, keep an eye on it.
Possible fix directions if it becomes annoying:
- after spawn, verify with `Osi.IsInCombat(created, ...)` and if false, force-join via
  the combat id we already have from `CombatStarted`;
- spawn closer to the fight's "center" instead of a random single enemy anchor
  (e.g. average of enemy positions, or the dominant-type enemy);
- ~~`CreateAtObject` offsets (`dx, dy` 1-3) could try larger radii~~ **FALSE PREMISE
  (2026-11-02 correlation):** args 3/4 of `CreateAtObject` are `_Temporary`/`_PlaySpawn`,
  not x/y offsets (legacy naming in old call sites) — placement radius work must happen
  in our own anchor math (Common.lua), not in the call args.

## In-game announcements: IMGUI toast RESOLVED (2026-11-02, owner: "imgui toasts works well")

Osiris DebugText is dead (silent no-op, see Toggle feedback entry), and BG3 has NO Osiris
combat-log call (CombatLogText/DisplayText are DOS2-family, absent from story_header.div).
The MVP (in the pak since 2026-10-31) is CONFIRMED WORKING in playtests:
- server pushes `Channels.Announce:Broadcast(text)` (Shared/Channels.lua, `Ext.Net.CreateChannel`
  - the doc pattern + proven live by ManyMoreMonsters on this install; SAME channel object
  required by BOTH bootstraps);
- client (BootstrapClient.lua) shows a Dear-ImGui toast: `Ext.IMGUI.NewWindow`,
  `win:AddText`, `obj:SetColor("Text", {r,g,b,a})`, `Ext.IMGUI.GetViewportSize()`;
  auto-destroys after 5s; logs to profile `ChaosReinforcements_client.log`.
- wired to: leader/boss join (Flavor), wild group spawn (Wild), toggle flips (Toggle).
Noesis route (Ext.UI.GetRoot, crash risk, needs Ext.UI.Defer in v33) stays parked.

## Toggle feedback: RESOLVED (2026-10-31)

The toggle spell tooltips now carry the live state and the owner VERIFIED in-game that
the description swaps correctly on cast (Ext.Stats Description swap + Sync() works - the
hotbar does NOT cache it). Casting the shout also leaves its own entry in the combat log
(from the shout invocation itself), which doubles as confirmation feedback. DebugText is
CONFIRMED DEAD: the call logs "shown" while nothing renders (owner saw no floating text
on any toggle cast) - removed from Toggle.lua and Flavor.lua; do not re-enable. A
leader-join combat-log/banner line remains an Ext.UI (client Lua) experiment, below.

## Leader visual distinction (owner idea, earlier)

Beyond the villain name + buffs: tint/color or VFX the leader. Candidate primitives:
- `Osi.PlayEffect(object, fxName, bone, scale)` (story_header.div:635) — needs valid
  effect resource names (probe: dump/try common ones);
- an overhead status icon: add a visible (NOT DisableOverhead) CHAOS_LeaderStatus to
  `CHAOS_Boosts.txt` — the buff statuses are proven to apply, just drop the
  Disable* flags on a variant.

## Equipment phase 2: own ItemDB with cost control (deferred by design)

`tools/` can generate an ItemDB.lua from Weapon.txt/Armor.txt/Object.txt
(`RootTemplate` GUID -> dump Name_GUID, `ValueScale`, `ValueLevel`, `Proficiency
Group`) for the owner's exact cost-multiplier tiers. Currently Larian tables
approximate it. Also queued:
- shields: ✅ shipped v3.28 for Chaos NPC equip — the historical note called
  `ST_ArmorShield` unusable (StartLevel 6 gate), so direct `WPN_HUM_Shield_B_0/C_0/D_1`
  templates are used instead; shields are off-hand weapons, the auto-equip listener
  places them (tank 100%, other Shields-prof melee ~55%). This does not replace player
  vendor stock: the owner kept the full `ST_ArmorShield` shop route on 2026-12-27;
- ranged weapons for dex-based humanoids: ✅ shipped v3.28 as the ranged-ROLE primary
  weapon (name-pattern role guess + ST_SimpleRangedWeapons/Martial + _1 at tier 4) —
  ✅ bow + elemental arrows CONFIRMED used in-game (owner, 2026-11-11; see playtest item);
- chaos fodder tables: `ST_RandomPotion`, `ST_RandomConsumable`, `ST_Throwable`.
- **loot budget per mob (owner idea 2026-12-30, parked as phase 2 of the loot-redesign)** —
  price support items (vanilla `ValueLevel` vs our band — axis undecided, see
  `docs/loot-redesign.md` §2 tension note) and let each mob "buy" items until its budget
  is spent, within the bands its member-level clamp enables. Do AFTER the D1–D5 band
  redesign ships; spec and open questions in `docs/loot-redesign.md` §5.
- **support-slot playtest** (v3.21 shipped the slot; ⚠️ needs in-game confirmation): does NPC
  AI actually **use** the new items — scrolls (`LOOT_SCROLL_*` cast without knowing the spell?),
  special arrows (ammo consumed? bow picked up from `ST_SimpleRangedWeapons` and fired?),
  grenades/poisons (thrown/applied?) — and does the bow grant interfere with melee-role weapon
  rolls. Log lines `support: <role> band <n> ...` in `ChaosReinforcements.log` mark recipients;
  if AI ignores items, consider swapping to items kits natively use, or drop the dead pools.
  **Partial verdict (owner 2026-11-01): healing potions ✅** — "they use healing potions to heal
  each other" (the item-use AI path works). Scroll still untested: the Chromatic-Orb caster died
  before acting (owner keeping one alive next fight); arrows/grenades/poisons open. v3.28 moved
  the bow into the ranged role's PRIMARY weapon slot, so the support-bow/melee-weapon
  interference question is moot.
  **Partial verdict (owner 2026-11-11): special arrows ✅** — ranged mobs fire the
  elemental stacks (fire/thunder…), i.e. bows get picked up AND used; **potions broadly
  ✅** — self-strengthening (Haste etc.) AND offensive use, and damaging/debuff flasks
  get thrown at the party. Scroll casting ✅ 2026-12-03 (obs #005): a CHAOST goblin
  druid cast a `LOOT_SCROLL_Fireball` at the party — scrolls are class-agnostic
  consumables, cast WITHOUT the spell being known. Poison application ✅ (owner
  2026-11-30: mobs coat weapons AND throw every status/damage flask they carry).
  Still NOT observed: thrown grenades as such (flask-throwing works, so the
  throw-AI path exists — `ALCH_Solution_Grenade_*` likely fine, awaiting a sighting).
- **fizzle-backoff watch** (v3.25): ✅ RESOLVED 2026-11-02 — owner: "fizzle backoff ...
  works well" (real-fight confirmation vs fizzle anomaly, and the backoff pacing feel right).

## Balancing / tuning (from playtests)

- RACE_TO_TYPE map grows from discovery logs (`enemy: ... type ?` lines) — v3.33 seeded
  it with stats-verified entries (Bugbear/Gnoll/Ogre/Raven/HalfElf/Halfling/Meazel) and
  added `tools/grow_race_to_type.py`: parses the log, groups resolved/unknown races with
  frequency + sample templates, prints ready-to-paste suggestion lines. Run it after long
  sessions, verify each candidate against vanilla stats `_Type` chains, add to Chaos.lua.
- Level-2 gate (hp<=35/ac<=15/ability<=14) is guessed, not playtested at lvl 2 yet.
- Budget formula vs party size: `CombatGetInvolvedPartyMembersCount` worked in the
  tutorial (returned 3); re-check with the real 6-8 char party (NPC-keeper mod).
- Global HP boost migration: `MOB_HP_BOOST` placeholder in Chaos.lua is OFF; once
  native stats are gauged, implement as a CHAOS status in `CHAOS_Boosts.txt`
  (statuses proven) and remove the commented override in
  `GustavDev/Stats/Generated/Data/Status_BOOST.txt`.

## Release prep (when the mod leaves this machine)

- Honour-only gate: vanilla predicate `DB_HonorMode_Enabled(1)` or an SE-side
  difficulty check (currently the engine runs on every difficulty — intentional for
  testing).
- ~~TEST_MODE / LEADER_TEST / EQUIP test knobs -> config or remove~~ **DONE v3.33
  (2026-11-02):** TEST_MODE/LEADER_TEST/WILD_TEST deleted (no EQUIP knobs ever existed);
  targeted console probes (`!chaos*`) stay.
- Custom bark/bark-like text: loca route now PROVEN and in the pak
  (`Localization/English/ChaosReinforcements.loca`, recipe in docs/lua-modding.md) - if we
  ever want custom tell lines instead of DebugText, just extend the xml and reconvert.
- Version bump + workshop-ready description in meta.lsx.

## DECISION: all spawns stay Temporary=1 (owner confirmed 2026-10-31)

Everything the mod spawns (wild groups + wave reinforcements) uses CreateAtObject
Temporary=1 and is therefore excluded from savegames; group state (TTLs, registry,
backoff) lives in Lua memory only and resets with the session. Owner explicitly
rejected the persistent alternative (Temporary=0 + Ext.IO.SaveFile state +
re-adopting groups at SessionLoaded) as "way too potentially troublesome".
Do not revisit without a new owner request. (Side effect: save-scumming removes
a wave mid-fight - accepted as a feature.)

CORRECTION (same day, in-game evidence): BG3 DOES save temporary characters -
a wild imp pack survived save/load and attacked in a later session. Consequence:
orphaned packs (no Lua state after reload) are now recognized by persistent
signatures instead: every spawn gets the CHAOS_Spawn tag (SetTag; IsTagged
survives saves) and evil wild packs carry our unique Evil NPC faction string;
the reinforcement engine skips fights against anything matching either. The
"wipe-on-exit" expectation above is wrong; the owner decision (keep Temporary=1)
stands unchanged.

**RE-CORRECTION v3.52/v3.53 (2026-11-30, owner playtest + probes):** the picture is finer —
DEAD temporary actors (corpses) survive a load with their loot inside, but a temporary actor
still ALIVE at save time does NOT come back, while the items in its inventory do, left lying
where the pack stood (owner: 3 neat gear piles == the 3-group cap, no bodies). Orphan packs
after a reload therefore really only come from corpses; the live-pack case is what v3.53's
leaked-gear ledger + load-time sweep now cleans up. The Temporary=1 decision still stands
(`RequestDeleteTemporary` is refused on non-temporary actors, so it is our only cleanup
route) — but treat "a live pack that was saved" as gone, not as a future orphan.

## Reinforcements never got the team/group composition treatment (owner feedback, 2026-11-01)

Owner playtest vs the ambush goblins: human reinforcements looked "kinda half-done":
High-elf Harper_Caster (INT18/WIS) got rapier+cloak, no caster vibe (scrolls did land —
support slot); gnome "tank" AC12, scale-mail look but no shield; goblin Sharp-Eye (DEX15,
"Sharpsooter: Low ground") got a scimitar, only later a shortbow; Dragonborn Fighter =
correct. Also: goblin joined the Humanoid pool mix (expected — Goblin maps to type
Humanoid via RACE_TO_TYPE; it IS the type-affinity feature working).

Answer at the time: yes, this was a deliberate deferral — combat reinforcements still use
the LEGACY per-member equip rolls (no group tier, no roles), while wild groups got tiered
composition (v3.14→v3.21). Options if the owner wants parity, ranked:
1. **Cheap parity (Equip.lua only):** pick weapon tables by role guess + profs — casters:
   staff/no weapon + more scrolls; Shield-profits get a shield (`ST_Shields`?); finesse
   tables only when DEX is the higher attack stat. Fixes most "wrong vibe" cases, no new tech.
2. **Full parity:** run combat reinforcements through the same CHAOST team composer
   (templates now finally register — see HANDOVER v3.27 .lsf fix; ⚠️ verify `!chaos_root`
   first). Bigger change: reinforce() has no group plan today; needs slotting + level math
   per wave (budget already exists).
3. **Naked/underwear look:** vanilla NPC root templates carry NO equipment (gear lives on
   level instances), so spawns start visually bare before our equip lands; consider a
   baseline clothing pass (cheap alch/loot clothing ids) or accept as "rough mercenary".

**STATUS v3.28 (2026-11-01): option 1 SHIPPED** (role parity in Equip.lua — see HANDOVER
v3.28: staff for casters, bow-primary for ranged, Shields-prof shields, finesse gated to
melee, unified role guess; offline grid-sim verified incl. the owner's exact complaint
cases). ⚠️ in-game verdict pending next playtest. **Option 2 is the agreed next move** once
the owner confirms parity + first CHAOST class-teams on v3.28: route `reinforce()` through
the team composer (slots per wave budget; budget math already exists in Chaos.lua).
Cosmetic side-note from the same playtest: tooltips show the template's native "Level 1"
for reinforcements (SetLevel removed v3.3; the number is cosmetic — HP/ExtraAttack come
from the fixed stat block). Not fixable via Lua; only stat-file edits would change it —
do not chase this.

**STATUS v3.29 (2026-11-01): option 2 SHIPPED** (trigger was the owner's "humans + 2
goblins + 1 Meazel — too odd" wave): `reinforce()` runs the CHAOST composer for Humanoid
fights at base ≥ 3; ONE donor race per wave from `dominantRaceKey(enemies)` (goblin fight
→ goblin squad; 20% chaos override = random race); composer moved to Common.lua shared
globals; goblin + half-orc donors added (504 → 792 templates). Wild squads race-coherent
too. ⚠️ in-game: race-match verdict + `!chaos_root` 792 pending next boot. Remaining
composition follow-ups: ~~leader is still a pool mob even in team mode~~ **RESOLVED
v3.33: donor-race CHAOST tank leads team waves** (wildcard backup, capped level, pool
fallback); non-Humanoid fights stay on the pool path (no
creature-class content for them); Meazel-style oddities now only via the 20% override.

**Cosmetic visuals (v3.41, 2026-11-03)** — NPC gear is baked into the template's
CharacterVisualResourceID body; every CHAOST node now stamps a vanilla guard-style body
per race (RACE_VISUALS in gen_teams.py). Parking lot:
- Goblin **_Tier2** bodies (fb5c6d24 melee / 66a0dc01 f / b1825b38 ranger) = beefier
  look for tier>=3 squads (swap by group tier inside EquipMob? no — CVRID is template
  static, would need per-tier CHAOST variants or accept one look per race).
- Tiefling body CHOSEN on taste only (Asmodeus Player_Strong melee / InvokeDuplicity
  caster) — needs owner in-game verdict; originals looked "naked".
- human_m + dwarf_f casters reuse the melee body (no clean vanilla cleric CVRID;
  TEST_Humans_Male_JOBO_CC_Previs_* skipped as dev placeholders).
- Body vs stats mismatch is cosmetic: rolled armor (AC) may not match the baked look
  (e.g. plate AC on a light-armored body). Accept unless owner complains.
- **obs #007 (2026-12-03, owner)**: player-selectable humanoid visuals (dwarf, gnome,
  halfling, elf etc.) often show bare legs/feet under armor (eg scale armor), while
  created goblins have pants. Since body appearance is baked into the template's
  `CharacterVisualResourceID`, fixing needs better vanilla CVRIDs + template regen +
  pak rebuild. Low priority cosmetic investigation; no code change made.
  **HISTORICAL — v3.80 release-blocker fix, SUPERSEDED by obs028 (2026-12-29)**: the old A/B
  was read as proof that `Osi.CharacterGiveEquipmentSet` composes art POST-spawn, so
  `EquipMob` gave armor/underwear packs and no template regen was done. Obs028's controlled
  slot readbacks now prove that a give can equip items while the tested CHAOST body art stays
  unchanged; immediate-post-CreateAtObject gives also no-op while settled gives work. Treat
  the old verdict as historical, not current guidance. Chain + design notes:
  `docs/disposable-text/007-bare-legs-investigation.md`; current evidence and fix options are
  in the newest HANDOVER entry and GOTCHAS §5.

**v3.44 class roster — owner follow-ups (2026-11-03)** — framework shipped; these
need owner references / in-game verdicts before tuning:
- ✅ VERDICTS IN: hexblade skills/stats good; cleric shields work; Duelist looked
  right EXCEPT missing TWF + lone magic warhammer (both FIXED v3.45 — re-verdict:
  duelist now fights with a light pair + off-hand bonus attack).
- WARLOCK KIT: current = blast passive + Hex + ChromaticOrb; owner to supply a
  reference build (invocations/patron taste). GreatOldOne chosen arbitrarily.
- HEXBLADE: melee CHA via WeaponAttackRollAbilityOverride(SpellCastingAbility) +
  Fiend patron (no hexblade table exists). Check to-hit/damage numbers match CHA;
  owner may want 2h pact (WPN_*_Pact exist) or shield.
- BARB THROWER: 3-8 javelins added, but NPC AI may not THROW them (melee-first);
  verdict needed — may require a thrown-weapon spell or Tag, compare vanilla
  javelin mobs (BASE_WEAPON_Javelins donor exists for reference).
  **Update 2026-11-11: still no javelin throw observed** — the barb instead picked up an
  environment ROCK and threw it (the vanilla throw path works; our javelin kit never
  triggered). Next lever: diff against the BASE_WEAPON_Javelins donor / try a
  thrown-weapon spell or Tag on the kit.
- ✅ DRUID SHIFTER — **CLOSED (owner 2026-12-03):** Wild Shape fixed and verified in
  game, including tiered forms through lvl6 and the new lvl6+ Moon forms (Panther,
  Owlbear; v3.70/v3.71 on `fix-wild-monitor-nil-position`). No further work needed;
  ⚠️ port/merge that branch if we want this branch's code to match the tested pak.
- SORCERER: no metamagic rows in UCL_WildMagic (points granted, unused) — cosmetic.
- MONK: UCL_FourElements_Thief carries a Thief layer (lvl 7-9: fast hands/purse) —
  acceptable garnish or swap to vanilla fe1319a2+Shadow if owner objects.
- Weights are first-guess (tank 50/30/20, caster 40/15/15/15/15): tune on feel.
- CASTER WEAPONS (from `tools/item_coverage.py --classes`, 2026-12-07) — **DONE
  2026-12-30 (owner note, verified)**: re-ran `python3 tools/item_coverage.py --classes`
  → verdict line "no gaps at +1..+3" (the same tool that detected the original gap);
  the Cha rows for Bard/Sorcerer/Warlock and the Int rows for Wizard/Rogue now carry
  +1/+2/+3 entries. Original 2026-12-07 gap note kept for history: no weapon at
  +1..+3 grants **Cha** to Bard/Sorcerer/Warlock or **Int** to Wizard/Rogue —
  `WPN_Warhammer_*` is the only Cha weapon and it is Martial, so none of those classes
  can hold it. Cheapest fixes, in
  order of leverage: (1) re-aim existing rungs (Dagger `10/11/12/13`, Quarterstaff `10-13` are
  the whole caster weapon shelf — swap one variant per ladder to cha/int instead of dex/wis),
  (2) start a `WPN_LightCrossbow` ladder (simple weapon, casters allowed, currently only
  vanilla +1/+2 with no perks), (3) same for Club/Sickle/Dart/Handaxe/Javelin/LightHammer/
  Shortbow which have no ladder of ours at all. Wisdom is thin as well (2-3 weapons per band vs
  7-8 for Str/Dex, 17 for Con) — Morningstar/Mace/Quarterstaff are the only Wis options.
  Any new rung: `check_item_rarity.py` gates the band, `gen_item_templates.py` mints the
  honest name when the ladder goes past +2.
- ITEM NAMES / OWN TEMPLATES (v3.85 gate + v3.86 generator, built 2026-12-07):
  `check_item_rarity.py --only name-vs-stats` is at 0 error / 0 warn. Follow-up (a)
  (Data/Public stats CAN reference a pak-side template) was verified in game v3.88.1 —
  see GOTCHAS §4. Follow-up (b) is half done: all eight perk shields now carry owner-
  picked names (v3.86 five + v3.108 the _30/_31/_32 ability tier); the epic `_150` names
  are still first drafts in `tools/item_name_table.json` — the owner may want their own
  flavour names (note: gen_item_templates.py keeps already-minted nodes verbatim, so a
  name change needs the node dropped first, not just a table edit).
  Also unexplored: giving the generated items their own `Icon` (all 60 still wear the donor's
  `Item_ARM_ChainMail_2_Magic`-style icon), and `WPN_HUM_HandCrossbow_A_2_NOT_APPROVED` /
  `WPN_HUM_Longbow_A_2_NOT_APPROVED` are unfinished Larian art we can now drop.
- EQUIPMENT PACKS / MOB LOOKS (v3.89, obs #009; HISTORICAL): the old advice to try a
  LAYER-level `Data/Public/Equipment.txt` override is **superseded** — the packs now ship in
  the own-module pak's `Stats/Generated/Equipment.txt`, and loose `Data/Public` is gone.
  Obs028 (2026-12-29) answered the coexistence question: sequential post-spawn `EQ_Underwear_*`
  + armour gives DO NOT coexist—each give replaces the prior set. Immediate-spawn gives no-op;
  settled gives equip slots but did not recompose the tested CHAOST body. Remaining untried
  levers: (a) stamp ONE complete `Equipment="CHAOS_EQ_*"` pack into each CHAOST root template
  via gen_teams so BG3 composes at spawn natively (cost: one pack per template, no per-spawn
  variety, and every needed layer must be in that one pack); (b) use a complete donor CVRID
  with the leg/seat layer already baked; (c) if actual armor/boot items are wanted, defer the
  WHOLE EquipMob sequence and recalibrate AC—this does not by itself fix the baked visuals.
  Whether any route also fixes enemy PORTRAIT art remains an in-game question.

## Spawn reachability gate — GRADUATED 2026-12-18 (v3.113 shipped, see HANDOVER)

- Witness proven live (`!chaos_pathprobe`: positive true/5 waypoints, negative false);
  center-only gate shipped in `findGroupSpot` with fail-open + one-time warning; gated by
  `tools/sim_reach_gate.py` (16/16). Conditional follow-up (NOT parked here — see HANDOVER
  v3.113): a per-member post-spawn reachability check, only if playtests still show packs
  spawning inside geometry (the half-in/half-out split came from per-member
  `AppearAtPosition` fallback solves, which center-only gating cannot fully catch).

## OBS042 scaling follow-ups (parked 2026-12-31, feat-scale-probe; owner reviews done same day)

- **Round-2 mini-probe** (needs rebuild+reinstall): fresh-mob `eastatus` (status-Boost
  UnlockPassive — first run was confounded by a prior AddPassive in the same session);
  AddPassive/status save-reload persistence (!chaos_persist pattern) — decides the
  production passive route; Osi.RemovePassive behavior (exists, untested); vit entity
  component scan with error logging (first run failed silently — pcall swallowed it);
  per-instance Vitality write feasibility (owner's HP-lever idea; Ext.Stats.Get reads
  entry.Vitality fine but a per-mob write is unknown).
- **CSV scale_prio column — plumbing DONE 2026-12-31** (commit 442fa52); header added
  to curation/pool-evidence.csv in the working tree (uncommitted, alongside the
  owner's blocklist marks — owner commits both together). Owner playtest plan: stick
  to auto-derive defaults up to ~lvl 8-10, take notes, then curate exceptions here.
  Remaining: owner values for exception mobs.
- **Budget coupling precision**: spent accumulators coupled (Chaos.lua pack loop,
  Wild.lua pool mode) but pick-fitting (pickFromPool maxCost) stays uncoupled ->
  bounded overshoot of at most one mob per wave; mixed-type wild pools (neutral/themed)
  couple by dominant etype. Review after first playtest.
- **Knob review — RESOLVED 2026-12-31**: owner approved the HP band 40+ (HP_6, cost
  x3.0) addition; EA groundrules implemented per owner ruling — casters (non-str/dex
  primary) never get EA, physical attackers roll 50% at host 5 +10%/level, guaranteed
  from host 10 (knobs SCALE_EA_CHANCE_BASE/STEP; sim checks the curve).
- **obs037 broken logfile link — RESOLVED 2026-12-31 (owner ruling: consider it
  lost, historical only).** The obs042 capture had been saved under obs037's
  logfile name; the original install-4 log is unrecoverable (disposable-text is
  gitignored, no build/ copy). observations_playing.md #037 now carries a LOST
  note instead of the broken logfile: line; link-log.py --check is clean.
- **Probe hygiene**: ScaleProbe.lua vit scan swallows errors (silent pcall); always run
  !chaos_scaleprobe cleanup (probe boar left alive in the save).
- **obs043 (2026-12-31) — visual_chain_audit queue gap**: the composition-review queue only
  flags `equipment-race-visual` class roots; ordinary-visual roots with the same naked shape
  (thin slots + ShowEquipmentVisuals=False) are missed — it missed all 11 female halfling
  roots, Halflings_Male_Guild_Melee/Ranger, Humans_Female_Guard_Melee (own thin CVRID),
  9 Tieflings_Female_Asmodeus_* (proven live-naked obs031), BASE_Gnomes/BASE_Goblins/
  BASE_HalfElves_Male_Drow commoners — ALL now promoted (2026-12-31). Re-derivation found the
  gap also hides: 11 Dwarves_Female_Hill_* (second cycle), BASE_Dragonborn, BASE_Kobolds,
  Meazel, and mis-tags fish folk (Sahuagin/Kuotoa) as Humanoid. Candidate fix: screen
  ordinary-visual rows for no-Body-art slots + SeqVis=False into the review queue. Evidence:
  build/obs043-visual-audit/, docs/disposable-text/043-scope-scan.txt.
- **obs043 (2026-12-31) — torso-only second batch (~83 pool roots, PARTIALLY resolved)**: roots
  with exactly one baked Body part and no leg/Underwear art show bare legs under armor —
  historically accepted cosmetic (obs007). The in-family ones (12 HalfElves_Male_High_* + 9
  halfling-male single-Body suspects) ARE now promoted with the round-3 winners; the OUT-of-family
  rest (elves, gnomes, gith raiders etc.) remains open. Caveat found during promotion:
  Halflings_Male_Zhentarim_Caster (single-Body shape) was live-CLOTHED obs031-4, so the
  one-Body slot shape is NOT a reliable defect predictor for halfling males — eye-test before
  extending. List derivable from build/obs043-visual-audit/audit.csv (slots with exactly one
  Body, no Underwear).
- **obs043 second cycle — DONE 2026-12-31 (branch feat-obs043-cycle2, commits 47bd935/a6cab46/6bddffb)**:
  probe ladders + eye test (screenshots/043-4/) + promotion + owner in-game verification
  (log 043-3-investigate-clothing-round-3.log: "pool dressed - 115 entries", all 13 filters log
  live winners). Winners: DwarfF Melee→DEFENDER / Ranger→RANGERB / Caster→CASTERB (11 roots,
  role-mapped, own stats), BASE_Dragonborn→CHAINMAIL-M, BASE_Kobolds→MELEE. Live mappings
  102→115, templates 169→179, !chaos_look filters 115→125. Still EXCLUDED by owner: Meazel
  (level-5 story root) and Sahuagin x3 + BASE_Kuotoa (fish folk). Awaiting owner release
  decision (v5.2).
- **obs043 follow-up — CHAOST team stamps with torso-only bodies**: the halfelf_m melee team
  stamp is eaf54c93 (HalfElves_Male_High_Guard_Melee's own single-Body body) and the halfling
  team stamp e682cca7 was proven bare-legs obs028 — team spawns share the defect shape but were
  OUT of the owner's pool-root scope ruling. Same donor-swap pattern would apply via
  tools/gen_teams.py if the owner wants team looks fixed too.
- **obs043 follow-up — wild Drow race-string gap**: round-3 log +00:31:52 logged
  `equip: LOOK-SKIPPED Drow - race not in CLOTHED_RACES` — the "Drow" race string is missing
  from CLOTHED_RACES/RACE_TO_DONOR (Common.lua); wild drow spawns get no dress mapping.
- **obs043 (2026-12-31) — grep pitfall**: "HalfElves" does NOT contain the substring
  "HalfElf" (halfelves ≠ halfelf); race greps must use "HalfElves" or "half elf" (with space).

## XP tier knob for spawned mobs (beta-tester request 2026-12-31) — FEATURE BUILT 2026-01-01, all gates green, AWAITING pack + install approval + in-game verification (HANDOVER top entry); owner decisions locked: FULL coverage + floor rounding; mechanism in GOTCHAS §23 + obs044 addenda; history below
- Wanted: in-game 3-position knob (100% / 25% / 0%) scaling kill XP of the mobs WE
  spawn, mirroring the `Shout_CHAOS_TuneNemesis` pattern (shout + UnlockSpell in
  CHAOS_CONFIG_MENU + Tune.lua dispatch + persisted position — append-only index,
  GOTCHAS §18). Quest/exploration XP stays untouched; battles + loot unchanged.
- Design (data-proven, swap route not yet probe-verified): ship one custom
  `Public/ChaosReinforcements/Levelmaps/ExperienceRewards.lsx` node = exact ¼ copy
  of Miniboss columns (same LevelSource/RewardType/column shape so engine semantics
  are identical, only values scale; rounding of 12.5/37.5 to be decided). 100% =
  keep Miniboss GUID; 0% = vanilla **Zero** GUID `40806669-...` (no custom data
  needed). On tier change + every load: loop our CHAOST_* entries,
  `Ext.Stats.Get(n).XPReward = guid; Sync()`.
- ⚠️ Scope decision needed (owner): CHAOST_-class only (nemesis + humanoid team
  fights — clean, exact) vs ALL our spawns (wild ambushes/reinforcements use
  vanilla shared stats — needs the clawback probe route instead).
- **2026-12-31 UPDATE: round 1 RAN (obs044).** Mechanism CONFIRMED in-game:
  kill XP = ExperienceRewards[GUID][victim level] (L1=+20 Miniboss L1, L6=+230
  SharedDev extended Miniboss L6 — effective table has L1-12 columns); award =
  full amount per party member. Post-spawn swaps DO NOT change awards (spawn-time
  snapshot) — round 2 (`run ... pre`, `van <reward>`) tests pre-spawn swaps and
  the vanilla-entry swap-spawn-restore window (full-coverage route). Design
  consequence: 25% node must mirror the L1-12 column shape; tier knob swaps on
  change + load, affecting future spawns only. HANDOVER top entry has the
  round-2 runbook + candidate hash (`020f128e…`).
  P4 (only if full coverage wanted) negative `Osi.AddExplorationExperience` and/or
  `entity.Experience` field writability for a post-kill clawback on tagged spawns
  (we already tag all spawns + run IsDead polls).

## 2027-01-01 — Act 2 (SCL_Main_A) spawned mobs carry the Shadow Curse condition (obs 047 live find, dev pak feat-scl-discovery-gate)

Owner live observation (2027-01-01, discovery walk): every mob spawned in Act 2 / Shadow-Cursed Lands comes with the **Shadow Curse** condition — 16d4 necrotic damage every few seconds, instant heal afterwards while not in combat = never-ending damage+heal chain; if engaged they auto-die after 2-4 rounds of kiting from the DoT. Mobs examined DEAD did NOT carry it. Owner call: unset the condition on spawn for this act (design TBD — spawn-time strip vs aura source); **POSTPONED by owner until location testing is done**. Related uninvestigated note from the same session: group aggro "fizzled" with EnterCombatFailed (obs 047).

**SOURCE IMPLEMENTED + DEV PAK INSTALLED 2027-01-02 (`82661a6`; live verification pending):** vanilla stats showed the damaging condition is a five-status reapplication/tick chain (`SCL_SHADOW_CURSE` + `_1.._4`), so plain removal can reapply `_1`. Added hidden `CHAOS_SCL_CURSE_GUARD` with five targeted `StatusImmunity` boosts at the earliest post-`CreateAtObject` point in reinforcement, wild, and nemesis gameplay spawns on exact `^SCL_` levels. Non-SCL/probe spawns and area/travel/Moonshield/UNDEAD mechanics are unchanged. Bounded active+applied readbacks allow one repair and then warn; no RemoveStatus or runtime SetTag. Focused 197/197, full gates green, four intended mutation failures, independent follow-up no blockers. The combined dev pak with the nemesis 80/20 split is installed: 1,012,522 bytes, SHA256 `4975cc4e371234d9111a4657d4b2ba3e1bda9d0d2fdb0350d8cedc57cd7f92f1`; record: `build/scl-curse-nemesis-explore-install/install-verification.md`. Live runbook: `build/scl-curse-guard/live-runbook.md`; existing-stack clearance, pre-Lua ticks, transitions, and persistence remain live-test items. The EnterCombatFailed note remains separate and uninvestigated.

## 2027-01-01 — Crime-region gate: live validation and faction-standing follow-up

- **Corrected spawn-point probe installed; #051/#052 point API pass, vertical bounds confirmed, candidate gate pending (obs #049/#050/#051/#052, commit `f0213aa`).** The preserved forced-roll log's two group centres are both inside vanilla `S_GOB_CrimeRegion_Festivities` by offline polygon check, confirming the candidate-point gap. Obs #050's `PositionIsInTrigger unavailable` was the old probe's own type guard, not proof of a missing API; the revised read-only probe handles callable Osi proxies, real call errors, negative/comma coordinates, and unconfirmed empty/failed reads (28/28 focused checks; pre-fix discrimination fails). Candidate `build/crime-point-probe-corrected/ChaosReinforcements-Dev.pak` = 996019 B SHA256 `a1cdeff8a1d4e0ab8bfe4a5121892213b9afd64c9b46eeb0970faca5db50d18b`; extraction/audits green. Profile now has the exact candidate installed (996019 B, SHA256 `a1cdeff8…`, cmp-verified; previous pak + modsettings backed up, modsettings unchanged); no candidate-point gate. Obs #051/#052: all 11 triggers enumerate cleanly; inside and both unsafe centres hit Festivities. #052 confirmed the checkpoint mismatch is vertical: low-Y points miss, while the same X/Z at checkpoint height and the checkpoint centre hit `556b9e9f…`. The exact ground-level point API is therefore not sufficient for candidate spawn safety; a capsule/vertical-aware check or another safe fallback is needed. No candidate-point gate yet. See HANDOVER top entry and `build/crime-point-probe-corrected/install-verification.md`.

- Offline implementation is committed as `f593269` (wild/nemesis host any-crime gate; reinforcement host + enemy-anchor gate; explicit force route preserved). The new sim is 28/28 and the full offline gate suite is green; see HANDOVER top entry for the results and live-test runbook. **Dev pak installed and hash-verified: `d4bbd7c8ba5e5fda6f2dc181ae8843600a5b04cea1554e96e81db58ef57f0f24`; host-gate plus reinforcement allow/host-block live checks complete; enemy-anchor case and cooldown-on-block follow-up pending.**
- Live result (2027-01-01; live log read directly, no copy made): inside Last Light Inn both wild and nemesis block on `SCL_Main_A_HAV`; outside the toast boundary the host crime read becomes nil and the gate opens (`wild: crime-region -> (nil)` at +00:09:41), followed by automatic wild groups 1/2 at +00:10:41/+00:12:41. The host read returns to HAV by +00:13:41 and later automatic attempts block. This validates the host-level gate only.
- The reported inn NPC kill is **not** explained by this gate: wild spawn-point selection checks walkability/path, not the candidate point's crime region, and the log cannot distinguish spawn-inside from spawn-outside-then-entry. Keep this as the separate placement follow-up; do not rebuild for it in this pass. No nemesis spawn appears in the live log (only XP/crime gate rejections); the two spawn records are wild.
- Goblin-camp owner-reported mapping (2027-01-01; chat snippet, original log not preserved): `WLD_Main_A_GOB` blocked wild at +00:04:43 and nemesis repeatedly; `wild: crime-region -> (nil)` at +00:08:43 outside, where spawns resumed. `nemesis: ... a nemesis party is already active` is a separate earlier gate, not a crime-gate failure. This supports the host/trigger policy in this save, including neutral/cleared camp areas; it is not universal faction-standing proof.
- Reinforcement positive control (2027-01-01; live log read directly, no copy made): vanilla combat at `WLD_Main_A` missed at rounds 2/3, then round 4 roll 3 <= 6.0% at +00:16:58; 13 anchors were discovered and `wave done: 4 spawned` at +00:16:59, with no `wave: crime-region gate` line. This confirms the allow path, not enemy-anchor blocking.
- Reinforcement negative control (2027-01-01; live log read directly): goblin-camp vanilla combat hit at round 16 (roll 3 <= 10.0%); after anchor discovery, `wave: crime-region gate - host crime region WLD_Main_A_GOB`; no `wave done`/spawn lines followed. This confirms host-side reinforcement blocking. `wave: cooldown set to 5 rounds` was logged before the delayed rejection, so a blocked attempt may consume cooldown; owner follow-up on refund semantics.
- Next: a fight with the host outside but an enemy anchor inside a crime region to exercise anchor blocking; copy the log afterward. Use vanilla enemies, not our own patrol.
- Open design question: crime-region presence is **not** a faction-standing probe. Neutral `WLD_Main_A_GOB` was observed with a crime region, while nil can mean outside a trigger; use neutral/hostile goblin saves (and an evil-route reversal if available) before deciding whether this policy needs exceptions. Do not claim that every spawn point is safe from these host/anchor reads. Shadow Curse guard is implemented at 82661a6 and installed in the combined `4975cc4e…` dev pak (live pending; see entry above).
