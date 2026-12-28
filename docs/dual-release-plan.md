# Dual-release plan — pak packaging & game-change split

Living document (started 2026-12-26; updated 2026-12-27). Sections 1–7 record the
design decisions and validation history; references to a live `Data/Public` clone there
are **pre-relocation context**. Section 8 is the current post-relocation workflow.
Git history keeps the old versions.

## 1. Why

- Players exist who want **vanilla progression** (max level 12, original XP curve,
  default rests/carry weight) but still want the chaos content.
- Today the release is one pak (QA bundle) that depends on an **undocumented**
  prerequisite (UtutsCoreLibrary) and coexists with a `Data/Public` clone whose
  custom gear is **two-way bridged** into the pak (stats in Data/Public ↔ minted
  templates in the pak, 75 item families, verified both directions).
- Owner direction: one mod, **two pak variants** players pick between; items/templates
  may live in the pak; direct game-behavior changes must be separable.

## 2. Current state (verified 2026-12-26, evidence in git history / files)

- Pak workspace `mods/chaos-reinforcements/`: own stats (`CHAOST_*` 178 entries,
  `CHAOS_*` statuses/spells/config), own root templates (`ChaosTeams`, `ChaosDressed`,
  `ChaosItems`), equipment packs referencing **vanilla** items only, own loca, 17 Lua files.
- **UCL dependency**: all 34 distinct progression UUIDs used in `CHAOS_Teams.txt`
  are UtutsCoreLibrary tables (11 class tables, 13 subclasses, 5 ASIs, 4 styles,
  ActionSurge). `meta.lsx` declares an **empty** Dependencies node;
  `install/README.md` does not mention UCL. Monk builds ride UCL's
  FourElementsThief (UCL has no monk table).
- **Gear bridge**: 75 custom item stats entries live only in Data/Public
  (`Shared/.../Armor.txt`, `Weapon.txt`); their minted `CHAOI_*` root templates live
  only in the pak; each side references the other (75/75 both directions).
  Data/Public treasure tables loot these items. Pak Lua never instantiates `CHAOI_*`
  templates (grep of all 75 MapKeys: empty) → inert orphans for pak-only players.
- **ChaosDressed** templates wrap **vanilla** stats entries (Human_Commoner etc.,
  confirmed present at baseline `ffdc1a0`) → safe pak-only.
- **Data/Public custom content** (overview.md §5): old-school gear/passives/statuses
  (`TWN_*` sets etc.), reworked treasure tables, and value-edits to vanilla entries
  (balance/XP/loot). Data/Public references **no** pak entry names (precise grep: empty).
- Build pipeline `tools/pack_mod.sh`: stages workspace to a temp dir → converts
  RootTemplates `.lsx→.lsf` and loca `.xml→.loca` at build time → stats-channel guard
  (obs #009) → `create-package` → entry-count guard → optional install. Pak name and
  mod identity derive from the workspace `Mods/<folder>` name + `meta.lsx` UUID.

## 3. Decisions to make

### D1 — UCL: declare, lift, or replace? (decides the path)

**DECIDED 2026-12-26: Option A for now** — declare + document UCL
(Nexus: <https://www.nexusmods.com/baldursgate3/mods/11061>). B/C stay on the
table and get revisited after the V1 closure map + V6 permission check.
Implementation: PR #33 (install/README + meta.lsx Dependencies).

Owner question: "can we include the UCL changes directly into our own mod?"
We use 34 UCL progression tables (class/subclass/style/ASI — no feats except
ActionSurge; unused: Archfey, Champion, EldritchBlaster1/2, dualwielder,
sharpshooter, defence style). Options:

- **A. Declare the dependency** (short-term recommendation): add UCL to
  `install/README.md` prerequisites + fill `meta.lsx` Dependencies so the mod
  manager warns/enforces load order. Zero content risk, standard practice.
- **B. Lift the 34 tables into our pak**: copy tables + their dependency closure
  (passives/statuses/spell lists/loca — closure not yet mapped, see V1), remint
  UUIDs (avoid collision when both mods installed), rewire `CHAOST_*` Progressions.
  Requires UCL license/permission check (V6). Full control, but we inherit
  tracking UCL updates.
- **C. Generate our own minimal progression tables** in `tools/gen_teams.py`
  (which already generates all `CHAOST_*` stats). Most work, cleanest IP and
  no external dependency at all.

### D2 — What counts as a "direct game change" (the pure/extended boundary)

**DECIDED 2026-12-26**: value-edits to vanilla entries (spells/XP/rests/carry
weight/level cap/pet buffs) = **Extended-only**. **Treasure-table reworks stay in
Core for now** (custom items are an opt-in player choice — you don't have to loot
or use them); owner ultimately wants them in Extended too, but suspects dual
maintenance is a big investment — revisit when V7 prototypes pack-time
generation. Preliminary measurement (vs `ffdc1a0`, indicative pending V3):
Shared rework = +642/−71 lines, 269 added item-drop categories of which **265
reference custom items** (name-filterable at build time); only ~71 removed
vanilla lines need one-time manual classification. Gustav/GustavDev/SharedDev
tables are whole post-baseline files → need the true-vanilla reference (V3)
before their shape can be classified.

Owner line: items/templates/additions may ship in both variants; changes to
existing game behavior ship only in **extended**. Owner examples: Prayer of
Healing level, changed XP approach, extra short rest, max level 50, carry weight,
pet/companion buffs. Candidate boundary (owner to confirm) — now confirmed
except the treasure-table timing above:

- **Extended-only**: value-edits to vanilla entries (spell levels, `XPData*` curves,
  `Data.txt` keys like rest points/carry weight, level cap, pet/companion buffs)
  — and possibly the **treasure-table reworks** (loot changes are gameplay-impacting;
  owner to rule).
- **Both variants**: all additions (new items, templates, passives, statuses,
  the entire chaos engine content).

⚠️ Baseline caveat: spot-checks against git ref `ffdc1a0` were inconclusive for
`Data.txt` (carry/rest values identical at baseline) and Prayer of Healing —
the true vanilla reference must be re-established (V3) before classifying.

**SUPERSEDED by curation v1 (2026-12-26)**: owner curated all 1994 blocks —
1975 `extended` + 19 local test items (now `dev`, formerly `skip`), 0 uncurated. Everything except
the test items ships in Extended for v1 (coarse default pending the attribution /
cleanup pass — backlog 2026-12-26); the fine-grained boundary above (additions →
both, treasure reworks → Core) becomes re-derivable once attribution is known.
Manifest: `mods/chaos-reinforcements/variant-manifest.txt`.

### D3 — Dual-pak build mechanism (is it doable? Yes — assessment)

`pack_mod.sh` already stages into a temp dir before packing, so a **variant filter
step** fits naturally: a manifest (file + entry-level include/exclude lists) that
the build applies per variant. Extended-only content that today lives as value-edits
inside Data/Public layer files must be **extracted into pak override files**
(small stats files carrying just the changed entries — standard mod route) by a
generation tool. Both variants share the mod UUID/Folder so players swap paks like
updates (saves stay valid); distinct pak file names (e.g. `ChaosReinforcements.pak`
vs `ChaosReinforcements-Extended.pak`) — requires an output-name override in the
build script. Release process churns 2 paks per version.

**DECIDED 2026-12-26: variant names = "Core" and "Extended"** (pak files
`ChaosReinforcements.pak` / `ChaosReinforcements-Extended.pak`, same mod UUID).

**Review/flag mechanism implemented 2026-12-26** (`tools/variant_review.py`):
- `generate` writes per-file unified diffs (current vanilla → repo) to
  `variant-review/v3-review/` (29 files, category summary in each
  header) + a flags template `variant-review/v3-flags.txt` (tracked; the rest of
  `variant-review/` is gitignored) with one line per changed block (1994 blocks,
  all starting `flag=both,1` uncurated). All artifacts repo-local since 2026-12-26
  (agent-sandbox finding, GOTCHAS §9).
- Flag values: `both | core | extended | skip`; every line starts UNCURATED as
  `flag=both,1` (owner default 2026-12-26: everything starts in both paks;
  curating = remove `,1` and/or set the value). Legacy `?` = category default,
  uncurated.
- `collect` resolves flags into the build manifest
  `mods/chaos-reinforcements/variant-manifest.txt` (workspace-root file, not
  packed), marks uncurated blocks `:: uncurated`, reports curated/uncurated
  counts, and `--strict` exits 1 while any block is uncurated (pre-release
  gate). `generate` refuses to overwrite a flags file containing curated lines
  (multi-session curation safety). Round-trip tested incl. override, strict
  mode and the overwrite guard; parser bugs found in testing fixed (`?` flag,
  subtable names with spaces).

### D4 — Role of the repo layers going forward

**RESOLVED 2026-12-27 (relocation):** the repo is detached **build input**, not a live
mount; players never clone it and all play is pak-only. The layer dirs remain the curated
source for the variant generator. Longer term, new custom content can live directly in the
pak workspace so the old gear bridge disappears; that also helps the balance-mod split
(backlog 2026-12-26).

## 4. Validation items (before/while implementing)

- [x] **V1 — UCL closure map** (DONE 2026-12-26): 34 tables = 161 progression
  nodes in UCL's Progressions.lsx. References: **76 UCL-custom names + 15 UCL
  spell lists** (the D1-B lift payload, plus loca handles) vs ~70 vanilla
  (40 confirmed at baseline `ffdc1a0` + ~30 vanilla passives absent from that
  baseline — proof the baseline is incomplete, reinforces V3) + 1 dangling name
  (`UCL_FullCasterPts_6`, referenced only inside UCL's own Progressions.lsx).
  Full map: `variant-review/ucl-closure-map.txt`. Lift payload is
  bounded and mostly mechanical. Regenerated same day against the fresh vanilla
  reference (V3 below) after a session wipe lost the first copy: clean
  classification = **70 vanilla / 76 UCL-custom / 1 dangling / 0 repo-layers**
  (the earlier "30 Data/Public" bucket was baseline-coverage noise). Mapper
  vendored as `tools/map_ucl_closure.py` (verified run 2026-12-26) after a
  session wipe lost the first copy — reproducibility lesson learned.
- [ ] **V2 — in-game: pak without UCL**: what actually breaks (mobs without class
  features? spawn failures? errors?). Needs a test profile / load-order experiment.
- [ ] **V3 — true vanilla reference + full classification diff**: re-extract stats
  from the vanilla paks (old full unpack kept at `~/Documents/mods/bg3-new/bg3-vanilla-data`,
  pre-patch; `ffdc1a0` spot-checks inconclusive), then diff every layer file and
  produce the classified inventory behind D2 (owner list + treasure-table ruling).
  **Strategy RESOLVED 2026-12-26**: divine's `-x` glob filter works on extract →
  stats-only extraction from Shared/Gustav/GustavX paks = **167 files / 12 MB in
  seconds** at repo-local `bg3-vanilla-data/` (no 4–13 GB full
  extracts needed). Hotfix paks 9/10/11 carry **0 stats files** → base paks ARE
  the current vanilla stats, no patch overlay required. First classification
  result: **Prayer of Healing vanilla Level 2 → repo Level 1** (owner memory
  confirmed; the old baseline had been inconclusive). Remaining V3 work: the
  full entry-level classification diff — must merge repo layers per layer-name
  first (e.g. SharedDev holds entries absent from Shared's own file), then diff
  against the fresh reference.
  **Classifier built + first inventory (2026-12-26)**: `tools/classify_game_changes.py`
  triangulates repo HEAD vs baseline `ffdc1a0` vs fresh vanilla (line-set payload
  comparison, entry + treasure + key blocks). Inventory:
  `variant-review/v3-classification.txt` (totals, per-file counts,
  line-level diffs, per-file git history for attribution). Confirmed captures
  matching the owner's list: Prayer of Healing L2→L1 (+2d8→1d8 upcast), 
  MaxShortRestPoints 2→3, carry weight = EncumberedMultiplier 7→125 /
  HeavilyEncumbered 9→140 / CarryLimit 10→150. **Known confound, documented**:
  the baseline already contains some owner edits (pre-import), so those hide in
  the vanilla-drift bucket (573, now listed with diffs); and post-baseline
  entries mix owner edits with Larian drift in owner-edit-vanilla (839
  candidates) — per-file git history is included for attribution. Next: owner
  reviews the candidate lists (or a pickaxe `-S` attribution pass per entry). Old 16 GB full unpack (`bg3-vanilla-data`):
  owner decision 2026-12-26 = **KEEP permanently** (may be referenced from
  elsewhere); tools + AGENTS.md/item-chains.md repointed to the fresh
  reference in the Phase 0 batch PR.
- [x] **V4 — prototype dual build** DONE 2026-12-26, **superseded same evening**:
  core listing identical to the legacy default build (32 entries); extended =
  core + 29 generated override files, 0 removals. **Correction (v2 generator):
  the V4 emission route was wrong** — it mirrored `Public/<Layer>/Stats/...`
  paths into the pak, and layer-pathed stats inside a mod pak are **ignored by
  the game** (v4.0.1 Extended loaded fine but applied zero stats overrides: XP
  stayed vanilla 300). v2 emits under the mod's **own module folder**
  (`Public/ChaosReinforcements/Stats/Generated/...`, vanilla file names) with
  cross-layer precedence merge — the route every working mod uses (GOTCHAS §11).
- [ ] **V5 — in-game test both variants** on disposable saves (pure: vanilla
  progression intact, chaos content present; extended: current behavior).
  v2 local test paks built at `build/release/v4.0.2/` (NOT published): owner
  verifies XP curve applies (level 2 at 26 XP, cap 50), then loot tables.
  ⚠️ Custom/new TreasureTable.txt tables are PROVEN from the own-module Extended pak
  (observation 021), and an existing-vanilla redefinition is PROVEN by observation 022's
  temporary guaranteed Danthelon probe (85 items, including a unique blue/Rare +2
  Charisma ring). Observation 023 loaded the exact approved `0,65;1,1` build and produced
  two valid probable misses with guaranteed non-ring output but no custom ring; this is
  not positive low-percent or rate proof. Observation 024 then proved Arron's actual vendor
  route with a temporary guaranteed parent override and a new exact custom ring after
  controlled depletion/reset. Observation 025 then proved Arron's remaining necklace
  chain sufficient at level 7, not the approved build's all-clothes contribution or a
  rate. Danthelon/LOW, other vendor routes, and binary encounter wiring remain untested.
  Full V5 both-variant validation also remains open, including Core mobs whose Equip.lua
  gear refs resolve to Extended-only entries. The owner deferred further vendor testing
  for the current beta (Arron is the primary trader until level 5–7); that scheduling
  decision does not close V5 or mark vendor coverage complete.
- [ ] **V6 — UCL permission/license** (only if D1-B): check UtutsCoreLibrary's
  license page / ask Ututs before lifting content.
- [ ] **V7 — treasure-table split feasibility** (the revisit trigger for D2):
  measure the rework shape per layer against the true vanilla reference (V3),
  then prototype **build-time generation** of a Core `TreasureTable.txt` from the
  Extended one (custom-item drop lines are identifiable by name — preliminary
  Shared numbers in D2 look promising). Report effort before committing to
  dual manual maintenance; if generation works, revisit moving treasure reworks
  to Extended.

## 5. Proposed phases

- [~] **Phase 0** — IN PROGRESS 2026-12-26: V1 done (mapper vendored in tools/);
  V3 reference extracted + classifier built + first inventory produced (owner
  review of candidates pending); V2 needs the owner in-game
  (temporary UCL-removal test; note the live pak does not yet carry the PR #33
  meta declaration until the next `pack_mod.sh --install`).
- [~] **Phase 1** — D1 = A (decided): declare UCL in `install/README.md` +
  `meta.lsx` Dependencies. **IN PROGRESS** — PR #33 (README + meta.lsx, format
  verified against real mod metas; build verified in /tmp). Live pak deliberately
  not rebuilt/installed.
- [x] **Phase 2** — DONE 2026-12-26: classified inventory (V3) + review/flag
  workflow live; **owner curation v1 complete**: 1975 `extended` + 19 `dev`
  (local test items, formerly `skip` — see §7), 0 uncurated, `collect --strict` exits 0. Manifest
  (`mods/chaos-reinforcements/variant-manifest.txt`) feeds the Phase 3 build.
- [x] **Phase 3** — DONE 2026-12-26: `tools/build_variant_stats.py` + `pack_mod.sh
  --variant core|extended` (extended packs as ChaosReinforcements-Extended.pak,
  same mod UUID; `--remove` clears both names; no --variant = legacy build).
  Core v1 = zero repo-layer overrides; Extended = all except the 19 dev-only blocks,
  plus the changed tables unlisted at that point (owner ruling 2026-12-26).
- [~] **Phase 4** — IN PROGRESS 2026-12-26: release docs + dual-pak release
  process DONE (v4.0 published: tag + GitHub release with Core / Extended
  zips; install/ dual layout + variant-aware installers). In-game validation
  (V2, V5) still open — beta testers + owner local test via `pak-switch.sh`;
  the old layer-rename method is obsolete after the 2026-12-27 relocation.

## 6. Open questions

- **Resolved 2026-12-26 (curation v1)**: custom gear additions are flagged
  `extended` — Extended carries them via the Phase 3 generated override files;
  Core v1 does not. Scope revisit after the attribution cleanup pass (backlog).
- Keep both paks on the same mod UUID (swap-like-updates) vs separate UUIDs
  (side-by-side installable)? Same UUID recommended; confirm save-compat behavior
  in V5.
- Treasure-table move to Extended: revisit trigger = V7 prototype result
  (decided 2026-12-26 to defer).

## 7. Dev variant — local-only third pak (added 2026-12-26)

- Flag value `dev` in `variant-review/v3-flags.txt`; the 19 former `skip`
  blocks (18 `ARM_Underwear_*` + `UND_StrengthChair_Leg_Passive`) are now
  `dev`. `skip` remains a valid value meaning "ships nowhere".
- **Dev pak = extended + dev-flagged blocks**, same mod UUID
  (`d5afd252-101b-449b-ae74-c792a73d64ff` — only one variant loadable at a
  time), built via `pack_mod.sh --variant dev` → `ChaosReinforcements-Dev.pak`.
  Local-only, never released. Promoting an experiment = re-flag
  `dev`→`extended`/`core` + rebuild.
- `tools/pak-switch.sh core|extended|dev` rebuilds the variant
  (`pack_mod.sh --variant X --out build/paks`) and swaps the installed pak in
  the profile Mods dir (removes all three `ChaosReinforcements*.pak` first,
  leaves other mods untouched). Reload the game between switches; if the mod list was
  reset, restore the exact known-good modsettings/active module set rather than blindly
  using Enable all (inactive paks may be present), and verify the full Folder+UUID set.
- Classification/review tools retain a legacy `<layer>2` read fallback for old
  worktrees; `tools/local-datamode.sh` itself is obsolete after the relocation.
  `classify_game_changes.py` and `variant_review.py` resolve canonical rel paths either way.
- **Verified in-game 2026-12-27** (owner, pak-only mode): dev = underwear stats +
  XP 26/carry weight; extended = XP 26/carry weight, no underwear stats;
  core = vanilla. All three discriminate correctly.

## 8. Current content-to-pak workflow (post-relocation, 2026-12-27)

### Decision flow

1. **Classify:** `python3 tools/classify_game_changes.py` triangulates the on-disk repo
   layers against git baseline `ffdc1a0` and repo-local `bg3-vanilla-data/`. Its categories
   (`owner-addition`, `owner-edit-vanilla`, `vanilla-drift`, etc.) are review aids, **not
   proof of authorship**; the attribution pass is still required.
2. **Review:** `python3 tools/variant_review.py diffs [FILE ...]` regenerates per-file
   diffs from current layers + vanilla without reading or changing curated flags/manifest.
   `generate` remains the new-template operation and refuses to overwrite a curated flags
   file. For new blocks, `python3 tools/variant_review.py incremental` appends only missing
   required rows as `flag=both,1`, preserves existing flag bytes/newlines, regenerates
   diffs, and leaves the manifest untouched. Owner-driven attribution batches:
   `docs/attribution-workflow.md`.
3. **Curate:** edit tracked `variant-review/v3-flags.txt`. Actual shipping meanings are
   `core` = Core-only, `extended` = Extended+Dev, `dev` = Dev-only, `both` = all three,
   and `skip` = none; `,1` and legacy `?` mean uncurated (comma is not a list separator).
   Then run `python3 tools/variant_review.py collect --strict` and
   `python3 tools/variant_review.py check`. Collect writes
   `mods/chaos-reinforcements/variant-manifest.txt`; strict collect and the read-only
   check reject uncurated, missing, stale, invalid, or duplicate state. Manifest
   freshness compares parsed decision maps, not header bytes. Every variant pack runs
   the check automatically before staging or Divine. Pass 1
   produced 527 extended / 18 dev / 1,449 skip. After the SharedDev clear, ring-skip,
   WLD-keep, shield-route-keep, weapon-table-keep, special-case-skip, and Shared
   gold/valuables and later batches, flags + manifest have **2,144 rows: 558 extended /
   18 dev / 1,568 skip**, with **0 open table decisions**; original queue closed. The owner kept WLD,
   the shield route, and all five weapon tables, retained vanilla PLA, skipped three
   active-identical comment overrides, skipped ten Shared gold/valuables tables,
   reaffirmed eight Shared shoes/boots tables as extended (no flag diff), resolved
   22 clothes alternate/orphan routes as covered while retaining all 22 as
   `extended`, skipped two unique UND_Tower chest overrides, reaffirmed six necklace
   tables plus `FOR_Random_Ring` / `Clothes_Magic_Random`, reaffirmed the final
   four cloth-armor tables (no flag diff for those keeps), then approved `0,65;1,1`
   ring stock in `LOW_JewelTrader` and `WYR_Danthelon_Trader` and restored
   Danthelon's missing current-vanilla RevivifyScrolls subtable. Batch 081 then skipped
   six supplies/automaton/book overrides in favour of current-vanilla fallback. Batch
   082 skipped two minor exploration packs, rebased Minor/Major to complete current
   vanilla plus only the documented ring/clothes roll, and kept Additional unchanged.
   Batch 083 explicitly kept both generic goblin corpse overrides as `extended`; all
   generated and staged files were byte-identical, so no pak rebuild was needed. Batch
   084 likewise kept all seven tutorial loot overrides as `extended` with byte-identical
   output. Batch 085 skipped `CHA_LooterBackpack`, `WLD_CHA_BanditLockpick`, and
   `DEN_CapturedGoblin` in favour of current-vanilla fallback. Batch 086 likewise skipped
   all four `DEN_DruidTreasure_*` tables in favour of current vanilla. Batch 087 likewise
   skipped all three `FOR_DeathOfATrueSoul_*` tables, accepting their ring/clothes reach
   reduction. Batch 088 skipped only `DEN_Harpy_Corpse` and kept `DEN_Harpy_Nest` plus
   `DEN_Harpy_HiddenChest` Extended, preserving item sources and graph reach. Batch 089
   skipped both `UND_MyconidRevenge_QuestReward_*` tables, restoring forced `-1` rolls
   while preserving item refs and stats through vanilla. Batch 090 automatically skipped
   nine exact early-Gustav forced-header matches with identical refs, no outgoing `T_` refs,
   and proven vanilla item fallback; other content/behavior rows remain open. Batch 091
   automatically skipped the remaining eight exact `UND_` matches, preserving all 13 valid
   item definitions through vanilla. Batch 092 skipped nine early `T_`-ref exact matches only after every mutation preserved effective packaged+vanilla ancestry and item sources. Batch 093 skipped the remaining 11 `UND_` `T_`-ref exact matches after the same effective-graph proof, preserving all 12 valid item definitions. Batch 094 skipped five unchanged-old-import strict vanilla subsets after proving zero route losses and only vanilla-supported gains. Batch 095 explicitly kept six central Shared routes as `extended` after owner diff review; every generated/staged file stayed byte-identical, so no pak rebuild was needed. Batch 096 skipped nine owner-reviewed post-import vanilla subsets after proving zero route losses and only vanilla-supported gains. Batch 097 explicitly kept six repo supersets as `extended` after owner diff review; every generated/staged file stayed byte-identical, so no pak rebuild was needed. Batch 098 skipped the owner-approved addition-only butler-hat superset after proving that only its explicit hat route was lost. Batch 099 skipped four mixed ring/clothes tables after proving that every effective graph change exactly matched the reviewed vanilla delta. Batch 100 explicitly kept `DEN_Weaponsmith_Trade` as `extended` after owner diff review; every generated/staged file stayed byte-identical, so no pak rebuild was needed. Batch 101 skipped five owner-approved mixed tables after exact active-line, item-source, and effective-graph delta proof. Batch 102 skipped all seven owner-approved set-C tables with the same gates. Batch 103 skipped the final four set-D tables and closed the original queue. All offline comparisons passed
   and nothing was installed. Evidence:
   `docs/attribution-workflow.md`, `build/treasure-review/batch-081-supplies/`,
   `build/treasure-review/batch-082-exploration/`,
   `build/treasure-review/batch-083-goblin/`,
   `build/treasure-review/batch-084-tutorial/`,
   `build/treasure-review/batch-085-guaranteed-drops/`,
   `build/treasure-review/batch-086-druid-treasure/`,
   `build/treasure-review/batch-087-true-soul/`,
   `build/treasure-review/batch-088-harpy/`,
   `build/treasure-review/batch-089-myconid-rewards/`,
   `build/treasure-review/batch-090-early-forced/`,
   `build/treasure-review/batch-091-und-forced/`,
   `build/treasure-review/batch-092-tref-early/`,
   `build/treasure-review/batch-093-tref-und/`,
   `build/treasure-review/batch-094-vanilla-subsets/`,
   `build/treasure-review/batch-095-central-keeps/`,
   `build/treasure-review/batch-096-owner-edited-subsets/`,
   `build/treasure-review/batch-097-superset-keeps/`,
   `build/treasure-review/batch-098-butler-hat-skip/`,
   `build/treasure-review/batch-099-mixed-ring-clothes-skips/`,
   `build/treasure-review/batch-100-weaponsmith-keep/`,
   `build/treasure-review/batch-101-owner-approved-skips/`,
   `build/treasure-review/batch-102-set-c-skips/`,
   `build/treasure-review/batch-103-set-d-skips/`, and
   `build/treasure-review/remaining-43/`.
4. **Generate:** `tools/build_variant_stats.py` scans layer `Stats/**/*.txt`, groups files
   by path minus the layer, and resolves duplicate `(kind, name)` blocks by layer precedence
   (`Shared < SharedDev < Gustav < GustavDev`). It emits allowed blocks under the mod's own
   module folder. Core allows `core|both`; Extended allows `extended|both`; Dev allows
   `extended|dev|both`. Unlisted changed/addition/table blocks are **strict errors by
   default**; `--allow-unlisted` restores the old Extended/Dev default only for explicit
   review evidence. Baseline-legacy blocks are excluded; `skip` ships nowhere; XPData
   variant files are skipped. Stale manifest decisions always fail, even with the opt-out.
5. **Pack/swap:** `pack_mod.sh --variant ...` first runs the read-only curation gate,
   then merges that tree, converts root templates and loca, guards stats channels, audits
   the staged content, and checks pak entry count. `--allow-unlisted` /
   `ALLOW_UNLISTED=1` is passed to both check and generator for review evidence only;
   workspace-only packs and `--remove` remain outside the variant gate.
   The audit warns by default; `--audit-strict` / `AUDIT_STRICT=1` aborts before packing
   (see `docs/content-audit.md`). After treasure curation, also run
   `validate_staged_treasure.py <staged-Public>` (manual gate today). All variants share
   one UUID; `pak-switch.sh
   core|extended|dev` builds and installs exactly one.

### Consequences for small files and new content

- The generator emits **selected entry blocks, not whole source files**. Each emitted
  redefinition must be a **complete entry block**, not a field-level partial override:
  the 2026-12-27 Greataxe probe showed omitted fields reset and normal actions disappear.
  Treasure tables are atomic whole tables; subtable-level flag lines are ignored.
  Treasure review diffs are per table and label the winning decision row versus
  masked lower-layer copies.
- An invented-name `.txt` under a layer's `Stats/Generated/` **is detected and emitted**.
  A new entry absent from both current vanilla and the git baseline is an unlisted addition
  and fails the default generator/pack. Run `incremental`, curate its appended row to the
  intended variant (`core`, `both`, `extended`, `dev`, or `skip`), then run
  `collect --strict` and `check`; no variant silently inherits new content.
- **Additions** can use new entry names and new filenames. **Overrides** still need the exact
  vanilla entry name and the correct stats category, but **invented filenames are now proven
  to work** (obs #019). `tools/audit_content.py` detects additions versus overrides globally
  from current vanilla — no `// override` comment is required — and checks block completeness.
  Invented + complete and original + complete Greataxe blocks produced
  identical results. Use a **complete current-vanilla entry block** for every redefinition;
  the minimal invented-file block reset omitted fields and removed actions. Equipment packs
  must remain in `Equipment.txt`; loot tables in `TreasureTable.txt`.
- To escape old full-file copies and Larian patch drift: **attribute first**, then move only
  intentional owner changes into small invented-name files. For each override, copy the
  **complete block from current vanilla** (not an old repo template), apply the intentional
  edits, and re-curate the block. This avoids both patch drift and omitted-field reset.
  Do not delete vanilla entries to express removals — entry deletions cannot be represented
  as pak overrides.
- For a large migration, use `incremental` → owner curation → `collect --strict` → `check`
  for each small batch. Variant packing enforces the same freshness gate before staging, so
  new, uncurated, or stale blocks cannot silently ship. Source-block deletion and legacy-row
  cleanup remain separate owner-authorized steps.

### Per-variant Lua marker (v4.4, added 2026-12-28)

The three variants share one mod UUID and **byte-identical Lua** — `--variant` only swaps
the packed stats tree. Features that must be variant-gated inside Lua therefore read a
build stamp instead:

- `Mods/ChaosReinforcements/ScriptExtender/Lua/Shared/ChaosVariant.lua` sets the global
  `CHAOS_VARIANT`. The **workspace master defaults to `"dev"`** (legacy/unstamped installs
  — plain `pack_mod.sh --install` without `--variant` — keep their pre-v4.4 behavior;
  a nil read fails OPEN to `"dev"` for the same reason).
- `tools/pack_mod.sh --variant core|extended|dev` **overwrites the staged copy only**
  (never the workspace) with `CHAOS_VARIANT = "<variant>"` and hard-fails if the stamp
  target is missing — an unstamped core pak would fail open to dev behavior.
- `BootstrapServer.lua` requires the file first, before any Server module.
- First consumer (v4.4): the **nemesis party is dev-only** — `Nemesis.lua`
  `nemesisEnabled()` gates every spawn route (`nemTriggerGate` + `spawnParty`, so
  automatic channels, `!chaos_nemesis force` and trigger tests all refuse with a log
  line on core/extended). Beta feedback 2026-12-28: it spawned in towns/safe places.
