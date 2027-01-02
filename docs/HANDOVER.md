# HANDOVER — state of play (2026-12-27)

## Open right now

- **V5.4 PUBLISHED + REMOTE ASSETS HASH-VERIFIED; PROFILE INSTALL NOT PERFORMED (2027-01-02, main post-release entry).** PR **#85** merged as `a36ee32edbbf6445902fd314ae2bd6930f5ae000`; annotated tag `v5.4` object `37fb2c6a9ce236f2bf5042f2a2bb56551613b05a` dereferences to that exact merge. Release: <https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.4>. Both published zips were downloaded to `build/v5.4-release/github-assets/` and are `cmp`-identical to the verified local zips: Core **707,159 B** SHA256 `4b4facd0cf4d7e6234a75cf894f25a4aacf6c21efa4ded4bd6c959747ef45069`; Extended **735,095 B** SHA256 `f0f39ca11d0bb3e86835d79dcd51e741ce594ce88f5d1b0f483ec961b110ef6f`. GitHub asset sizes match, the release body matches `install/README.md`, and `targetCommitish=main` was checked separately against the annotated tag dereference. Released pak bytes remain Core `bbfe17164c4cf6250cd4bdbabe554a3e38710c6b7408e1132f77ec277c9af90f` / Extended `c3d3dbefe8f70687ec0022f06c5059a8f50de216fff8310a8a2da798792079ec`.

  **Profile untouched:** the only installed Chaos pak is still the earlier HP-investigation Dev pak **1,025,445 B** SHA256 `daedd8e3024cbf0f71ec67f67bea94596b33f10defa3e5c5fcceae953a4b7db0` (with its approved probe gate enabled), **not v5.4**; `modsettings.lsx` remains `a7fecf7e…ef7c6`. No released Core/Extended bytes were installed. Any profile switch needs fresh owner approval with BG3 confirmed closed, one variant at a time, using the released candidate bytes above — never a fresh rebuild. The HP branch remains local at `c812ba4` with observation **066** pending. Beta/playtest live acceptance and all open items in the entry below remain unchanged.

- **V5.4 CORE + EXTENDED CANDIDATES AND ZIPS VERIFIED; RELEASE COMMIT/PUBLISH PENDING (2027-01-02, branch `release/v5.4`, source `39ff345`).** Owner selected the full accumulated beta scope at `fd6d9f0`, with intentional `^WLD_` + `^SCL_` Act 1/Act 2 allowlist wording (`4090591`; not the undecided spawn-unless-safe policy) and Version64 5.4.0.0 = `180706935048241152` (`39ff345`). The four HP-investigation commits and their docs remain only on `feat/hp-fluctuation-investigation` @ `c812ba4`; no `hpspawn` code, HP calibration or MaxHP-work is in production source/tools or packed trees (the docs mention the probe only as excluded). Approved HP observation **066 remains pending on that separate branch**.

  **Independent review + replacement bytes:** review found one low-severity SE-object `== nil` in read-only `crimeAreaDump` (`Wild.lua`), plus stale active “nemesis dev-only” docs. `c3c7286` uses `type(area) == "nil"`, adds a source-guard regression (**32/33 pre-fix with intended failure → 33/33 post-fix**), and corrects the docs; automatic spawn paths were unchanged. Pre-review source/candidates are preserved at `docs/v5.4-pre-review-checkpoint` (`295a035`) and `build/v5.4-pre-review-fix/`; their `d6c3f839…` / `0709a0b0…` hashes are **not** release hashes. Replacement-vs-pre-review extraction delta is only `Wild.lua` + four LSF repack artifacts, with every LSF round-trip identical.

  **Final offline/pak/zip evidence:** fresh **40/40 sims**, lint **29/0**, pytest **181 passed / 1 skipped / 26 subtests**, boost/pack/variant/treasure/link gates green; consolidated candidate verifier **126/126 assertions**. Strict extracted content **0 findings both**, staged treasure **0/0 both**, extracted Lua **29/0 both**. v5.3 delta is exactly 13 intended files per variant, no entry additions/removals; cross-variant delta is only stamp + four LSF + eight Extended stats; old/new text matches git/workspace and LSF semantics match source. Core candidate **987,291 B** SHA256 `bbfe17164c4cf6250cd4bdbabe554a3e38710c6b7408e1132f77ec277c9af90f`; Extended **1,021,672 B** SHA256 `c3d3dbefe8f70687ec0022f06c5059a8f50de216fff8310a8a2da798792079ec`. Five-file zips verified by extraction + `sha256sum -c` + `cmp`: Core **707,159 B** SHA256 `4b4facd0cf4d7e6234a75cf894f25a4aacf6c21efa4ded4bd6c959747ef45069`; Extended **735,095 B** SHA256 `f0f39ca11d0bb3e86835d79dcd51e741ce594ce88f5d1b0f483ec961b110ef6f`. Full record: `build/v5.4-release/verification.md`, `candidate-verification.json`, `zip-verification.json`.

  **Live status / next:** **no v5.4 release-candidate live pass has run**. Feature-candidate evidence is partial (host crime blocks + outdoor reinforcement allow, one automatic ambush placement, partial Shadow Curse readbacks, effective-XP proof, three direct-root clothing passes). Full crime/geometry/enemy-anchor and camp/load matrix, Shadow Curse reinforcement/persistence controls, automatic nemesis distribution/on-aggro spend/`EnterCombatFailed`/level-50 pacing, natural-production visuals/portraits/other 100 halfling roots, and HP root cause remain open; `install/README.md` carries the honest beta notes. Next: docs + release commits, then the owner-authorized push/PR/merge/tag/GitHub release and asset verification. **No profile install is approved**; that remains a separate fresh-approval step with BG3 confirmed closed.

- **OBS063 THREE-ROOT DIRECT-ROOT TASK OWNER-CLOSED; NATURAL-PRODUCTION PLAYTHROUGH SURVEY PLANNED, NOT YET RUN (2027-01-02, branch `feat-scl-discovery-gate`, installed pak `3a15ab7f`).** **Obs061 baseline (historical, pre-HARPER):** All 12 step-1 images were inspected and mapped in `build/clothing-056/production-inspection/obs061-step1-screenshot-manifest.md`; the preserved log has six exact direct-root `pack NONE` spawns and zero equipment gives. **Half-elf:** ranger L10, fighter_brute L8 and druid_shifter L8 pass strict front/back clothing (**3/3**), including the original ranger failure. **Halfling:** druid_shifter L11, fighter_dual L11 and fighter_brute L8 still show bare knee/thigh skin (**3/3 FAIL**), including both original failure leads. All six sampled portraits also mismatch (helmeted half-elf bodies versus unhelmeted portraits; capped/bald halfling bodies versus brown-haired portraits). This is direct-root evidence, not natural-roll or production-`EquipMob` proof, but it is sufficient to reject that pre-HARPER candidate as a completed fix.

  **Final separate-session capture:** `docs/disposable-text/061-2-clothing-5.log` is **32,867 B / 332 lines / MD5 `71dff693e9ce50323525342d81883778` / SHA256 `7628dd8813638921ae2af047283e922840929300a37c9126c525044046fcaf76`**. It is not an append to step 1—the live log had been overwritten by a later session—so step 1 (`061-clothing-5.log`, MD5 `8ec575a064134993aeb3eabe2925e8d4`) and the final capture are both linked under observation **061**. Forced Humanoid/tier-1 groups were human (7), gith (4) and dwarf (7); no half-elf/halfling target group or target screenshots were captured. The owner then stopped random sampling and confirmed BG3 fully closed before preservation. The profile `Chaos_spawn_log.txt` was stale (2026-12-30), not current evidence.

  **Nemesis XP pending-level-up case confirmed:** the final log repeats level-7 `total 25354, base 16526, current 1628` through +00:06:12, then changes at +00:06:27 to level 8 and `XP progress below 0.34 (actual 17.0%)` through the final line. The installed curve proves `25354 = 16526 + Level7 7200 + 1628`; after the owner confirmed the level-up, `1628 / Level8 9600 = 16.958%`, displayed as 17.0%. Thus an unconfirmed level-up can leave `Osi.GetLevel` at the old level while Total includes the completed level requirement plus overflow. The current fail-closed behavior is safe pacing; changing the message from `XP progress unreadable` to `level-up pending` is a separate unimplemented diagnostic decision, not a spawn-math failure.

  **Obs062 live result and owner scope:** HARPER passed strict front/back clothing on all three exact roots (**3/3**), with valid BARE/REFUGEE-CONTROL controls and matching mechanics (**3/3 each**). The owner clarified that the controls' asymmetric knee opening is intentional rags/commoner clothing, then selected **only those three roots** for production source promotion; no broader 103-root remap was approved. All 18 images are mapped in `build/clothing-056/production-inspection/obs062-screenshot-manifest.md`; the preserved log is `docs/disposable-text/062-h5-exact-root-harper.log` (15,167 B / 137 lines, SHA256 `49562047974889a2535781d10bf8933bb8597644879a7cd51a8da09b5e2f99f2`). Inherited portraits still mismatch.

  **Three-root candidate is installed, extraction-verified and direct-root live-verified (obs063).** `TEMPLATE_CVRID_OVERRIDES` names only druid_shifter L11, fighter_brute L8 and fighter_dual L11. Source/offline gates were green (pytest **181 passed / 1 skipped / 26 subtests**, sims **40/40**, lint **29/0**, strict content **0**, boost/pack PASS, treasure **0/364**, variant **CHECK OK**, visual audit **2,531 / review 3 / structural 0**). One approved dev build then ran exactly once from `08a78b8`; candidate and installed pak are **1,024,360 bytes**, SHA256 **`3a15ab7f558ccf8d4945d54e250916db8fe80f00ce255ef44a2cd4271820410a`**. Packed delta is exactly `ChaosTeams.lsx` plus four usual LSF artifacts; raw CVRID delta is three lines (1622/4937/19744), REFUGEE **103 → 100**, HARPER **0 → 3**, with 1,958-node round-trip/source agreement and all identity fields unchanged. Packed tests **5 + 2 + 13** passed, strict extracted content **0**, staged treasure **0/0**, and independent review found **no blockers**. Atomic install preserved `modsettings.lsx` and one-pak state; fresh installed extraction matched all **56 files with empty diff**. Evidence: `build/clothing-056/harper-three-install/install-verification.md`. **Obs063 direct-root live result:** all six front/back captures were independently inspected: **3/3 strict clothing passes and 3/3 mechanical-identity matches** on installed `3a15ab7f…`; inherited portraits still mismatch. Evidence: observation **063**, `docs/disposable-text/063-clothing-6.log`, and `build/clothing-056/production-inspection/obs063-screenshot-manifest.md` plus `obs063-screenshot-sha256.txt`. This is direct-root `PACK=none` evidence only, not natural-roll or production-`EquipMob` proof. **Owner closure:** the owner accepted this evidence and closed the three-root direct-root task. The upcoming normal playthrough will survey natural production across spawns actually encountered as the final visual check; it has **not run** and will not prove unseen races/genders/roots. Portraits and the other 100 roots remain parked for separate owner decisions. No push, PR, merge, version bump or release was performed. Next new observation: **064**.

  **Previous state before obs061 (historical detail):** the reported bare-leg bodies were captured on installed pak `4975cc4e…`, which predates all clothing edits: half-elf ranger L10 Vorhax (`CHAOST_ranger_L10_halfelf_m_9886fcff…`) and halfling druid_shifter L11 Krevv (`CHAOST_druid_shifter_L11_halfling_m_d74818c9…`). These are baseline defects; the two body plans are related coverage issues, not proven to share one root cause.

  **Production source:** selective CVRID-only delta of exactly **218 / 1,958 CHAOST nodes** — 103 half-elf melee + 12 half-elf ranged to city-watch `c352110b…`, and 103 halfling melee (including druid_shifter) to obs029-proven refugee `41332b02…`. The other **1,740 nodes** and every non-CVRID attribute are preserved; stats, loca and `TeamTemplates.lua` are directly diff-unchanged. Half-elf caster, halfling ranged/caster and every female production mapping remain unchanged. Icons are intentionally frozen: the 103 halfling-melee portraits still depict the old guard body and need a separate owner-approved portrait decision.

  **Probe-only source:** `APPEND_DRESSED` adds **27 H3 variants in seven filters** for half-elf caster, halfling ranged/caster, representative female high-elf melee/caster pool roots, `BASE_Halflings`, and the unmapped male FlamingFist caster. All keep original parents/real stats, have no `pool` key or parent override, and include OLD + inherited/cleared controls. The player trailer and complete Harper root are excluded. All **179 old dressed nodes, 115 live mappings and 125 old filter blocks are byte-identical**; new filters are idx 126–132. Runbook and exact filter table: `docs/console-commands.md` §3.10c.

  **Verification:** current-pass/pre-fix-fail donor and append-probe tests; **39/39 sims**, lint **29/0**, pytest **175 passed/1 skipped/26 subtests**, strict content **0 findings**, treasure **0/364 known warnings**, variant/link checks clean, visual audit **2,519 rows / review 3 / structural 0** (+27 probe-only rows only). Independent read-only review reproduced the delta and found **no blockers**; its comment findings were resolved without behavior changes. Evidence: `build/clothing-056/review.md`, `gates/`, and mutation logs; build/install + eye-test runbook: `build/clothing-056/live-runbook.md`.

  **Obs056 live limits:** the extended capture has 45 unique verified new-spawn curse-guard readbacks with `curse present none`, zero repairs/WARNINGs; the sole unverified apply is the same immediately dead Gorthok, consistent with dead-actor stop. Three visible EXPLORE spawns, one hidden AMBUSH and two proximity-aggro lines are present, but **zero `exploration roll` and zero `trigger spent`**. Both aggro lines were followed by `EnterCombatFailed` bursts (14 actual failures), so automatic 80/20 distribution and budget spending remain unproven and combat entry is a separate open investigation. Reinforcement curse coverage, existing stacks, non-SCL controls, transitions and persistence also remain pending. Both captures and analysis are linked in observation **056**; observation **057** was preserved at that point, and obs058 has since been captured and is recorded below.

  **Install verified (owner explicitly confirmed BG3 closed and approved build + install):** the previous `4975cc4e…` pak and modsettings were backed up. The packer ran **once**; candidate = **1,020,395 B SHA256 `5ff2a00e874e5ca4812aa779c57021ea0bb8e4ba8232f0af83c506d186188ec9`**, hashed immediately and never rebuilt. Both extracts have 56 files; exact delta = intended `LookTemplates.lua` + ChaosDressed/ChaosTeams LSX+LSF + two known repack artifacts (ChaosItems/Tags), with no additions/removals. All 28 non-stamp Lua files match source, template round-trips and packed 218-node/206-node checks pass, strict extracted content = 0 findings and staged treasure = 0/0. **INSTALLED AT THAT TIME:** the profile pak was `cmp`-identical to those exact bytes and the only Chaos pak; modsettings remained `a7fecf7e…ef7c6`. The current H4 install is recorded below. Historical record: `build/clothing-056/install/install-verification.md`.

  **Obs057 review (owner selected clothing picks only):** all 25 screenshots are mapped in `build/clothing-056/obs057-screenshot-manifest.md`; the capture is 86,547 B / 880 lines / MD5 `ccd91769e8f73ac52a5160a74976feb8`. Provisional literal picks (fully clothed + real non-shadow portrait) are `H3HalfElfMCaster` CITYWATCH (preferred over CLEAR), `H3HalflingMRanged` HARPER, `H3HalflingMCaster` HARPER, and female `H3HalfElfFMelee` HIGHCIV-CLEAR with DROW-CONTROL as the inherited alternative. Their real portraits are inherited and visibly body-mismatched; portrait presence is not portrait correctness. `H3HalflingBase` has no pick (shadow portrait; REFUGEE also bare knees), `H3HalfElfFCaster` and the Gith control had no screenshots in obs057 (obs058 later captured them), and no reviewed obs057 image proves a natural production spawn or the 218 production nodes. Obs057 also has 32 unique curse-guard applies + 32 matching verifications, zero WARNINGs and `curse present none` throughout (16 wild + 16 nemesis actors), one automatic EXPLORE roll 87 → 7 and one AMBUSH roll 5 → 9, but zero aggro/`trigger spent` lines and no scheduled reinforcement wave; none of the open matrices is closed by this capture.

  **H4 paired-portrait source `e9f5615` is now installed as dev pak `6409ca5f`:** separate `APPEND_PORTRAIT_DRESSED` appends **four probe-only filters / six templates** at idx **133–136**, leaving the H3 controls unchanged. Each variant keeps its exact H3 parent/stats/CVRID/VisualTemplate and adds only a vanilla-traced `Icon` + `GeneratePortrait` pair (CITYWATCH, HARPER ranged/caster, female HIGHCIV inherited+CLEAR and DROW-CONTROL). Direct comparison proves **206 old nodes unchanged + 6 added / 0 removed**, the first **132 filter blocks and all 115 live mappings byte-identical**; new totals **212 nodes / 136 filters**, and `ChaosTeams.lsx` remains `2313836d…c6816`. Fresh pre-build gates passed: **39/39 sims**, lint **29/0**, pytest **177 passed/1 skipped/26 subtests**, strict content **0**, treasure **0/364**, variant CHECK OK. The owner confirmed BG3 closed and approved one build/install; the packer ran **once**, candidate = **1,022,124 B SHA256 `6409ca5f66d0a8de8521896cad5f47758a0574e18e99397aaf97e38af39f1918`**, hashed immediately and never rebuilt. Both extracts have 56 files; the exact six-file delta, four LSF round-trips, packed six-H4 identity, packed 218-node production invariant, strict extracted content **0**, and staged treasure **0/0** all passed. **INSTALLED:** profile pak is `cmp`-identical to those exact bytes and the only Chaos pak; modsettings remains `a7fecf7e…ef7c6`; a fresh installed-pak extraction matches the candidate file-for-file. Record: `build/clothing-056/h4-install/install-verification.md`.

  **Obs058 labelled-probe capture:** all 12 screenshots are mapped in `build/clothing-056/obs058-screenshot-manifest.md`; logs are `058-leggings-2.log` (MD5 `ee836e6d…f4169`) and the final live snapshot `058-leggings-2-final.log` (MD5 `a1de419d…ffb`), which adds only two heartbeat lines. `H3HalfElfFCaster` BARE/OLD/HIGHCIV/DROW-CONTROL and `GithMGuardCaster` BARE/WARRIOR now have front/back plus inspect portraits. Female HIGHCIV and DROW-CONTROL are fully clothed with real but mismatched portraits; OLD/BARE have bare legs/feet. Gith BARE is the expected naked control; WARRIOR is fully plated with a portrait-match caveat. The log has six look actor lines and `no match for 'druid_shifter'`, but **no natural production spawn and no H4 rendering result**. The 218 production nodes therefore remain visually unproven.

  **Obs059/060 labelled A/B:** obs059 was partial because dressed H3 controls were missing; obs060 now has all **32 images** reviewed and mapped in `build/clothing-056/obs060-screenshot-manifest.md`. Complete front/back pairs exist for male CITYWATCH/CITYWATCH-PORTRAIT, both halfling HARPER/HARPER-PORTRAIT pairs, female HIGHCIV/HIGHCIV-PORTRAIT, HIGHCIV-CLEAR/HIGHCIV-CLEAR-PORTRAIT and DROW-CONTROL/DROW-CONTROL-PORTRAIT. **The required labelled matrix is complete.** All required captured dressed forms are fully clothed. H4 `CITYWATCH-PORTRAIT`, `HIGHCIV-PORTRAIT` and `HIGHCIV-CLEAR-PORTRAIT` are apparent matches; halfling `HARPER-PORTRAIT` is closer/broadly aligned but not an exact hair match; DROW-CONTROL remains a blonde-body/brown-haired-portrait mismatch with the cross-subrace caveat. The added HIGHCIV-PORTRAIT pair has the exact visible label and maps to original actor GUID `891b14cf…b8d`; the latest log has no new look command. Obs060 also records real half-elf (Guardian/Shapechanger/Hunter), Undead and Beast wild groups, but no natural-spawn screenshots; the **218 production nodes remain visually unproven** and natural halfling `druid_shifter` is still uncaptured.

  **Production inspection prepared; owner approved one dev build+install with BG3 closed:** `!chaos_packtest none <full-template-id>` skips both the equipment-stats witness and `CharacterGiveEquipmentSet`, with explicit direct-root/no-`EquipMob` log limits. Focused sim **13/13** (pre-none source fails **6 intended checks**), full suite **40/40**, lint **29/0**, pytest **177 passed/1 skipped/26 subtests**. `build/clothing-056/production-inspection/` contains the owner runbook, a six-root core matrix (both original failures + melee controls), an optional 24-root matrix, release-scope analysis, and attribute-invariance proof: each changed race family shares one parent/CVRID and has no `VisualTemplate`/default `Equipment` override. Previous `6409ca5f…` is backed up; new dev pak **1,022,506 B / SHA256 `3f04439f966f34f95af7331721e05a47e867cb79d84e431b48a22692e89c9614`** is installed and extraction-verified (exact `Chaos.lua` + four known LSF delta, 28 Lua + six LSX source-identical, four round-trips byte-identical, packed command 13/13, donor tests 3/3, strict content 0, staged treasure 0/0, one Chaos pak, modsettings unchanged). Record: `build/clothing-056/production-inspection/install/install-verification.md`. The separate real-path `!chaos_force type Humanoid` + `tier 1` + `spawn on` check remains available; race/build are random and forced groups are hostile.

  **Owner release-scope acceptance (2027-01-02, after obs063 closure):** the owner explicitly wants **all accumulated items in the next playtest build**. Owner and beta tester will both play through it and report issues, knowingly accepting that hidden bugs, issues and visual defects may remain. This accepts the current outstanding validation scope for beta—including natural-production visual coverage, the parked clothing/portrait scope, TEMP `^SCL_`, crime/camp geometry, automatic nemesis distribution/budget spending, Shadow Curse coverage and `EnterCombatFailed`—but is **not** evidence that those items passed and is not a permanent policy decision or publish authorization. The three approved halfling roots remain direct-root verified and owner-closed; clothing/portrait follow-up is a distinct P2 backlog item. The obs061 pending-level-up XP mismatch is explained and recovered after level-up; only its diagnostic wording remains optional. Any natural-roll/full-build-matrix coverage not obtained during playthrough remains unverified. No release branch, version bump, push, PR, merge or publish has been authorized or performed.

- **ACT 2 SHADOW CURSE GUARD — DEV PAK INSTALLED; PARTIAL LIVE READBACKS (056); FULL MATRIX PENDING (2027-01-02, branch `feat-scl-discovery-gate`, source `82661a6`).** The backlog obs047 item is now implemented in source. Vanilla data proved a five-status chain, not one debuff: `SCL_AREA` applies `SCL_SHADOW_CURSE`; base removal can reapply `_1` while the area is present; `_1/_2/_3` tick onward and `_4` deals 16d4 necrotic. Plain `RemoveStatus` is therefore insufficient, and runtime `SetTag` has the repo's unknown-name refusal landmine.

  **Implemented:** hidden permanent `CHAOS_SCL_CURSE_GUARD` carries exactly five `StatusImmunity` boosts (base + `_1.._4`) and preserves `DIFFICULTY` hidden-flag inheritance. `applyShadowCurseGuard(guid, currentLevel)` runs immediately after `CreateAtObject` in the three gameplay paths—`Chaos.lua` reinforcements, `Wild.lua` groups, `Nemesis.lua` parties—only for exact `^SCL_` levels. Non-SCL levels, vanilla mobs, direct diagnostic probes, `SCL_AREA`, travel, Moonshield, and the separate UNDEAD status are untouched; no `RemoveStatus` or runtime `SetTag` is used. Bounded 500 ms/2 s active+applied readbacks verify guard + all five curse statuses, with at most one repair apply on confirmed failure, no blind repair on uncertain reads, dead-actor stop, and a persistent final WARNING.

  **Verification:** focused **197/197**, all **39/39 sims**, lint **29/0**, pytest **170 passed/1 skipped/26 subtests**, strict content audit **0 findings**, boost/pack audits PASS, treasure **0 errors/364 accepted warnings**. Missing-helper, missing-call-site, missing-status, and weakened-verification-bound mutations each fail their intended checks. Independent review and follow-up found no remaining correctness blockers; the review's single-apply reliability finding was resolved with the bounded readback/repair. Evidence: `build/scl-curse-guard/`.

  **Build/install (2027-01-02):** owner confirmed BG3 closed and approved the combined dev pak. The old `2dce3b99…` pak and `modsettings.lsx` were backed up and `cmp`-verified in `build/scl-curse-nemesis-explore-install/pre-install/`. Pre-build gates passed: **39/39 sims**, lint **29/0**, pytest **170 passed/1 skipped/26 subtests**, strict content **0 findings**, boost/pack PASS, treasure **0/364 accepted**, variant fresh. The packer ran **ONCE** with `--variant dev --audit-strict`; candidate = **1,012,522 B SHA256 `4975cc4e371234d9111a4657d4b2ba3e1bda9d0d2fdb0350d8cedc57cd7f92f1`**, hashed immediately. Extraction found 56 files and exactly nine delta files (four intended Lua + `CHAOS_Boosts.txt` + four known LSF artifacts); all LSF round-trips matched, all 28 non-stamp Lua files matched source, and extracted strict content/treasure audits were **0 findings / 0 errors**. **INSTALLED:** profile pak is `cmp`-identical to those exact bytes, same size/hash, and the only Chaos pak; `modsettings.lsx` remains `a7fecf7e…ef7c6`. Record: `build/scl-curse-nemesis-explore-install/install-verification.md`.

  **Next:** obs056/056-2 and obs057 provide partial new-spawn readbacks, not a full pass. Obs057 adds **32 unique applies + 32 matching verifications**, zero WARNINGs and `curse present none` throughout (16 wild + 16 nemesis actors), but no scheduled reinforcement wave. Continue `build/scl-curse-guard/live-runbook.md`: all three routes, non-SCL control, existing-stack/manual reapplication, WLD↔SCL transitions, and save/reload. Engine clearance of pre-existing stacks, any tick before Lua regains control, currentLevel transitions, and persistence are **not yet live-proven**; pre-feature actors get no retroactive load sweep. New captures are expected at observation **058**. No push, PR, merge, version bump, or release was performed. TEMP `^SCL_` discovery allowlist and its sim assertion still must be reverted before release.

- **NEMESIS 80/20 EXPLORATION SPLIT — DEV PAK INSTALLED; FORCED FORMS SEEN (056), AUTOMATIC DISTRIBUTION/BUDGET PENDING (2027-01-02, branch `feat-scl-discovery-gate`, source `6faa78b`).** Code review answered the owner's spawn-distribution question: the old implementation had no weighted choice—out of combat always attempted hidden ambush, while CombatStarted attempted crash. Owner selected **80% visible exploration / 20% hidden ambush**.

  **Implemented:** on Normal/Hard the out-of-combat heartbeat passes all shared gates first, then rolls d100 (`1–20` hidden / `21–100` visible). Both variants use 30–40 m pathable placement and 12 m proximity aggro, and spend the same legacy `ambushUsed` out-of-combat slot only on engagement; crash keeps its separate slot and spends at spawn. Visible spawns have no AMBUSHING/INVISIBLE status, CanJoinCombat 0, detect timer, or Perception roll; hidden ambush keeps its 20 m reveal. Easy remains crash-only; Off cancels either waiting variant without spend; disengage/TTL/despawn/final-crime cleanup covers both; the five-field trigger ledger is unchanged. Added forced `!chaos_nemesis trigger explore` alongside `ambush`/`crash`.

  **Verification:** focused sim **942/942**, all **39/39 sims**, lint **29 files/0**, pytest **170 passed/1 skipped/26 subtests**. Independent read-only review found no correctness blockers; its two requested edge cases (stale hidden→visible detect chain and visible engaged-by-others) were added and pass. Final pre-change source fails **14** intended assertions; removing either review guard also fails its decisive test. Evidence: `build/nemesis-explore-distribution/mutation-pre-fix.log`, `mutation-review-guards.log`, and `gates/`; live steps: `build/nemesis-explore-distribution/live-runbook.md`.

  **Next:** obs056/056-2 recorded both forced forms and two proximity-aggro lines followed by `EnterCombatFailed` bursts. Obs057 now supplies one automatic roll **87 → EXPLORE (7 spawned)** and one **5 → AMBUSH (9 spawned)**, but still **zero `trigger spent` and zero proximity-aggro lines**; one example of each branch does not prove an 80/20 distribution or on-aggro budget spend. Follow `build/nemesis-explore-distribution/live-runbook.md`: observe automatic rolls over several levels and prove shared-slot spend on engagement, plus save/reload and crime-boundary controls. Investigate the separate combat-entry failures before treating aggro as a budget test. Do not claim live distribution or safety from sims. New captures are expected at observation **058**. No push, PR, merge, version bump, or release was performed. TEMP `^SCL_` and its sim assertion still must be reverted before release. Separately, review confirmed the SessionLoaded heartbeat chain's missing generation guard is pre-existing in `HEAD` (timer/log leak only; gates prevent double spend); it was not changed here.

- **NEMESIS XP PACING FIX — DEV PAK INSTALLED; LIVE XP + AMBUSH PLACEMENT PASS, AGGRO/PACING PENDING (2027-01-02, branch `feat-scl-discovery-gate`, code snapshot `3916219`).** Obs #054 proved the 0.34/0.67 thresholds were not the problem—the denominator was. Owner live dump at level 10: `CurrentLevelExperience=14702`, `NextLevelExperience=59228`, `TotalExperience=59228`, `field_28=0`; GUI showed 1298 XP remaining to level 11. Live `Ext.Stats.GetStatsManager().ExtraData.Level10=16000` and `MaxXPLevel=50`. Correct progress is **14702/16000 = 91.8875%**, while old cur/Next produced 24.82%; Total−Current = 44526 = cumulative Level1…Level9. `NextLevelExperience` mirrors Total and is no longer used.

  **Fix + evidence:** `xpProgress` now reads effective LevelN and cumulative base from StatsManager ExtraData, with a guarded documented `Ext.Stats.ExtraData` fallback, and fails closed on missing keys or level/total mismatch. The owner's later live console probe found that alias **absent** on this SE build (`attempt to index a nil value (field 'ExtraData')`); `Ext.Stats.GetStatsManager().ExtraData` is the proven route here, while the guarded fallback remains for other builds. Probe-log preservation is complete as observation `055` (`055-xp-denominator-fix-and-automatic-ambush-placemen.log`). Mid-save XP-curve replacement is unsupported. `!chaos_nemesis trigger` now reports `current/requirement (percent, total)`; expected for the captured save is `14702/16000 (91.9%, total 59228)`. Gates: **sim_nemesis 908/908**, all **39/39 sims**, lint 29/0, pytest **170 passed/1 skipped/26 subtests**. Exact mutation evidence: pre-fix fails the live-value checks at 24.82%, current passes at 91.89% (`build/crime-spawn-gate/xp-fix-mutation-pre-fix.log`, reusable `xp_mutation_check.py`). Independent review found no core-math blocker; follow-up found no correctness blockers. Thresholds remain 0.34/0.67, but real encounter frequency at level 7+, a real level-up frame, and engine level-50/current-total behavior still need live playtests; at static max level the existing per-level budget never re-rolls.

  **Build/install verification (2027-01-02):** the pre-fix pak `0865659d…b326` and modsettings were backed up in `build/nemesis-xp-fix/pre-install/`. The packer ran ONCE; candidate = **1,009,331 B SHA256 `2dce3b99dadd58d8345f8b79293090bd26ba0b7fa47d9d732b39329842eb7af0`**. Extraction delta was exactly `Server/Nemesis.lua` plus the four known `.lsf` repack artifacts; all round-trips matched, packed Lua matched `HEAD`, variant = dev, strict content = 0 findings and staged treasure = 0/0. **INSTALLED under fresh owner Build + install / BG3-closed approval:** profile pak is `cmp`-identical to those exact bytes, same size/hash, and the only Chaos pak; modsettings remains `a7fecf7e…ef7c6`. Record: `build/nemesis-xp-fix/install-verification.md`.

  **Live result after install (owner report + live-log inspection; preserved as observation `055`):** `!chaos_nemesis trigger` reported level 10, budget 2/spent 0, `xp 14632/16000 (91.5%, total 59158)` (XP had changed since the earlier 14702 dump, and the effective-denominator formula remained correct). After valid load-grace/pathable-spot retries, an automatic hidden ambush spawned four members at `+00:02:11`; all four delayed final placement checks passed at `+00:02:15` (`drift 0.0–1.2 m`, all `ok`). Aggro and budget spending have not yet been shown live.

  **Next:** observation `055` is now preserved with the values above, the successful four-member placement, and the absent `Ext.Stats.ExtraData` alias. Finish live aggro/budget-spend, real level-7+ pacing, level-up mismatch/recovery, and level-50 checks. The current profile pak is `5ff2a00e…` (the prior Shadow Curse/nemesis feature source plus the obs056 clothing/template candidate; see the top entry), so new captures are expected at observation **058**. Any further install needs fresh approval with BG3 closed. No push, PR, merge, version bump, or release was performed. TEMP `^SCL_` and its sim assertion still must be reverted before release.

- **CRIME-GEOMETRY SPAWN-SAFETY CANDIDATE — DEV PAK INSTALLED; LIVE PASS PENDING (2027-01-01, branch `feat-scl-discovery-gate`, code snapshot `a8201ed`).** Owner asked for completion plus an independent soundness review. Live obs #053 is complete: `docs/disposable-text/053-read-only-triggerarea-geometry-probe-installed.log` (MD5 `e5241b35c9f82acd16a1be89e8a9bedb`) has 11 triggers, 11 area dumps, and `skipped=0 hits=0 errors=0`. The candidate uses live `ServerCrimeRegionTrigger`/`TriggerArea` geometry with a conservative 1 m-radius/3 m-upward capsule, box/polygon/sphere/AABB support, and engine `field_40`/`field_4C` transform validation within 0.1. Automatic wild, nemesis, and reinforcement paths check requested positions before creation and bounded final positions afterward; missing/malformed/uncertain geometry or shared helpers fail closed. Documented explicit force routes remain bypasses; `!chaos_force` intentionally remains subject to sanity/crime gates.

  **Review hardening:** the first independent pass found no topology blocker but flagged single early position reads, unknown-liveness deletion, dead-member handling, and helper-missing fallbacks. The follow-up confirmed those fixes and caught a movement-during-watch deletion risk. The final watcher now retries nil/off-target/unstable reads (3 s first attempt for reinforcement/nemesis, 5 s wild), but movement or an incomplete settle window alone never deletes: the latest readable position is geometry-gated and `settlement unconfirmed` is logged; persistent unreadable positions or uncertain geometry still fail closed. Cleanup returns `deleted`/`corpse`/`unknown`; corpses are never deleted, unknown/refused cleanup stays registered, and wild group/nemesis active/ambush state is removed only for confirmed cleanup. Dead actors use a separate registry-forget/no-delete exit. Mutation copies restoring movement-rejection or old cleanup each fail the two intended checks (54/56); logs: `build/crime-spawn-gate/mutation-movement.log` and `mutation-cleanup.log`. No third independent review has re-reviewed the final movement-policy change; the final bytes have mutation/regression evidence, not reviewer sign-off.

  **Final offline evidence:** all 39 `tools/sim_*.py` harnesses + lint pass (`GATE_SUITE_DONE sims=39 fail=0`; lint 29 files/0). Focused: area/watcher 56/56, reinforcement 37/37, nemesis 895/895, wild monitor 79/79, wild budget/group persistence 28/28, reach/spot 27/27. Pytest 170 passed/1 skipped/26 subtests; boost overlap and pack entries PASS; treasure 0 errors/364 accepted warnings; strict variant collection OK (2 pre-existing category notes); log links 0 problems. **Build/install verification (2027-01-01):** the old read-only probe (`996,337 B`, SHA256 `e0c5f8737c1b95043cf702358107faec614e3eaee428c1dfd6ef609dae0171bf`) and modsettings were backed up and `cmp`-verified in `build/crime-spawn-gate/pre-install/`. The packer ran ONCE with `--variant dev --audit-strict`; candidate `ChaosReinforcements-Dev.pak` = **1,008,366 B SHA256 `0865659dc9e397c102e4f98b24c66248c5b96c8b8d83263f2f4b63c0b07bb326`**. Both old and new paks extracted to 56 files; delta was exactly `Server/{Chaos,Common,Nemesis,Wild}.lua` plus the four known `.lsf` repack artifacts, all four old/new round-trips byte-identical. All 28 non-stamp Lua files match source; packed stamp = `dev`; strict extracted content audit = 0 findings and staged treasure = 0 errors/0 warnings. **INSTALLED under the owner's Build + install / BG3-closed approval:** profile pak is `cmp`-identical to those exact candidate bytes, same size/hash, and the only Chaos pak; modsettings remains 13,338 B SHA256 `a7fecf7eebd4ee5750a149cb6c4f426e58d92484bb6c97bbf8005310059ef7c6`. Records: `build/crime-spawn-gate/install-verification.md`, `install.log`, `verify/`, and `roundtrip/`.

  **Next: owner runs the live acceptance matrix in `build/crime-spawn-gate/install-runbook.md`.** Cover safe outdoor controls, outside/inside boundaries, final per-member and moving-combatant checks, reinforcement host-outside/anchor-inside, nemesis and explicit force controls, corpse/registry checks, rotated-polygon/sphere/trigger-less levels, performance, and camp/load + save/reload regressions. Preserve the log after each distinct test; observations `055`, `056` and `057` are preserved and new captures are expected at `058`, confirm before `link-log.py`. Unsupported geometry intentionally fails closed and can make a level silent; persistent nil can still end in deletion after the bounded ladder, and timer-infrastructure failure leaves an actor registered but unvalidated—all need live observation. Do not claim spawn safety from sims or the install check. TEMP `^SCL_` and its sim assertion must be reverted before release; Shadow Curse guard is implemented in source at 82661a6 (partial obs056 readbacks; full matrix pending; see top entry). Any further profile install needs fresh owner approval with BG3 confirmed closed. No push, PR, merge, version bump, or release was performed. Previous probe install record: `build/crime-point-geometry-probe/install-verification.md`.

- **SUPERSEDED CRIME-POINT PROBE CORRECTION — INSTALLED; #051/#052 POINT API PASS, VERTICAL BOUNDS CONFIRMED, CANDIDATE GATE PENDING (2027-01-01, branch `feat-scl-discovery-gate`, commit `f0213aa`).** Obs #050's `PositionIsInTrigger unavailable` was a probe bug: the old code rejected a non-`function` Lua type BEFORE making any Osiris call, while SE can expose callable non-function Osi proxies. The revised read-only `!chaos_crimeprobe` invokes through `pcall` closures, retains real errors, accepts negative/comma coordinate forms, and treats an empty trigger list or total call failure as unconfirmed (never outside). Focused sim 28/28; pre-fix source fails the new callable-proxy/comma/error/empty-list cases. Full gates: 38/38 sims, lint 29/0, pytest 170 passed/1 skipped/26 subtests, strict workspace audits clean, treasure 0 errors/364 accepted warnings, variant strict OK. Candidate `build/crime-point-probe-corrected/ChaosReinforcements-Dev.pak` = 996019 B SHA256 `a1cdeff8a1d4e0ab8bfe4a5121892213b9afd64c9b46eeb0970faca5db50d18b`, built once with `--audit-strict`; extraction `Wild.lua` cmp-identical, strict content 0 findings, staged treasure 0/0, delta only Wild.lua + four known binary repack artifacts (round-trip identical). **INSTALLED with owner approval under the BG3-closed condition:** profile `Mods/ChaosReinforcements-Dev.pak` = 996019 B SHA256 `a1cdeff8a1d4e0ab8bfe4a5121892213b9afd64c9b46eeb0970faca5db50d18b`, cmp-identical to the candidate and the only Chaos pak; previous pak + modsettings backed up in `build/crime-point-probe-corrected/pre-install/`, modsettings unchanged. No push, PR, release, or candidate-point gameplay gate. Record/runbook: `build/crime-point-probe-corrected/install-verification.md`. **Obs #051/#052 results:** #051 (`docs/disposable-text/051-corrected-crime-point-probe-live-results.log`, MD5 `1972ad3052e03c720ce89dff8fb252d7`) enumerated all 11 triggers with `skipped=0 errors=0`; inside host and both unsafe centres hit Festivities. Offline extraction completed the trigger map: GustavDev supplies four level triggers and the missing eleventh `303267df…` is `S_DEN_CrimeRegionTrigger` in Gustav's separate `Globals/WLD_Main_A/Triggers/_merged.lsf`. #052 (`docs/disposable-text/052-crime-probe-vertical-bounds.log`, MD5 `0385a624e1340fd5d40cd878d36d2299`) confirmed the checkpoint mismatch is vertical: low-Y points `(-105.1,10.0,382.1)` and `(-104.8,10.6,376.3)` returned zero hits, while `(-104.8,21.1,376.3)` and checkpoint centre `(-110.7,21.1,346.4)` each hit `556b9e9f…` (`GOB`). The checkpoint transform/extents are consistent with center +/- extents (lower Y `11.094817`); `CharacterGetCrimeRegion` at the low-Y host still read `GOB`, possibly due to character capsule/tolerance, but that mechanism is unproven. **Do not enable candidate-point validation using only an exact ground-level point.** Next is a capsule/vertical-aware candidate check or another safe fallback, with regression sims and fresh BG3-closed approval before any pak install. TEMP `^SCL_` and its sim assertion remain and must be reverted before release; Shadow Curse guard is implemented in source at 82661a6 (partial obs056 readbacks; full matrix pending; see top entry).

- **CRIME-POINT READ-ONLY PROBE INSTALLED — source commit `e4f44a6` (2027-01-01, branch `feat-scl-discovery-gate`).** Obs #049's preserved log (`049-spawn-outside-crime-region-landed-in-goblin-camp.log`, MD5 `eebacdaa6ead49ba4e9877398bfe497c`) shows `chaos_force: forced spawn = ON`, so it is a forced-chance placement test, not a natural-roll proof. Offline polygon verification against vanilla `S_GOB_CrimeRegion_Festivities` puts both logged centres `(-74,427)` and `(-105,440)` inside the goblin crime polygon: the spawn-point gap is real. Added read-only `!chaos_crimeprobe [x y z]` in `Wild.lua`: enumerates live `ServerCrimeRegionTrigger` entities, resolves trigger GUIDs (with `handle.Uuid.EntityUuid` fallback), reads `Region` including empty values, and tests `Osi.PositionIsInTrigger`; thrown/malformed reads are explicitly unconfirmed. `tools/sim_crime_point_probe.py` passes 21/21; full gates 38/38 sims + lint 29/0, pytest 170 passed/1 skipped/26 subtests, strict content audit 0, treasure 0 errors/364 accepted warnings, variant strict OK, log links 0 problems. Dev pak `build/crime-point-probe/ChaosReinforcements-Dev.pak` = 995440 B SHA256 `d73f10ad0f038aa7e04a60153394680d9af1e55ee48bd0878f7c602121e60b6f`; extraction-verified Wild.lua byte-identical. **INSTALLED with fresh owner approval + BG3 confirmed closed:** profile `Mods/ChaosReinforcements-Dev.pak` is cmp-identical to that candidate; previous `d4bbd7c8…` pak and `modsettings.lsx` backed up in `build/crime-point-probe/pre-install/`; record `build/crime-point-probe/install-verification.md`. No spawn gate or gameplay behavior changed; no push/PR. **Next: owner runs `!chaos_crimeprobe` inside and outside the goblin crime region, plus `!chaos_crimeprobe -74 11 427` and `-105 10 440`; report trigger counts, hits/skipped/errors and preserve the log.** Do not enable candidate-point validation until the live API agreement is known. TEMP `^SCL_` and its sim assertion remain and must be reverted before release; Shadow Curse guard is implemented in source at 82661a6 (partial obs056 readbacks; full matrix pending; see top entry).

- **CAMP/LOAD READ-ONLY DIAGNOSTIC IMPLEMENTED — source commit `4021dfc` (2027-01-01, branch `feat-scl-discovery-gate`).** Owner reported `wild: no spawn - host CAMPED (TeleportedToCamp latched)` after loading in the last three saves, sometimes cleared only by camp + exit; frequency is not proven "always". Preserved live log `docs/disposable-text/048-load-leaves-wild-spawns-camped-until-camp-exit.log` (MD5 `cef7cdc1e6c2102913ce6862782a9e88`) proves the persisted restore branch ran: `restored AT CAMP from save (modvar WildAtCamp, +10.0s)` at +00:00:23, then the latched heartbeat reason at +00:04:44; real camp events at +00:04:54 and host `FromCamp`/`camp done` at +00:04:59. It does **not** prove why the save carried `WildAtCamp=true`; the later crime-region block is separate. Added `!chaos_camp` and `camp saved … host-latch …` to `!chaos_status`: read-only normalized host/key/latch, quiet window, time since load, and a bounded 32-entry session trail for SessionLoaded/LevelLoaded/camp/restore-timer events. No camp gate or persisted-value behavior changed. `tools/sim_camp_probe.py` covers restore success/failure, GUID normalization, flap protection, host-leave clearing, false-flag load, read-only output, and trail bounding (31/31); existing wild-monitor 74/74. Full offline gates: 37/37 sims + lint 29 files/0, pytest 170 passed/1 skipped/26 subtests, boost/pack audits PASS, treasure 0 errors/364 accepted warnings, variant check OK (2 pre-existing category notes), log links 0 problems. **No camp-probe pak built or installed; no push/PR.** Next requires fresh owner approval with BG3 closed: build/install the dev candidate, load an affected save, and when the block appears run `!chaos_camp`; report `saved`, `hostLatched`, and the `SessionLoaded`/`Restore+` trail, then preserve the log with `link-log.py 048`. TEMP `^SCL_` and its sim assertion remain and must be reverted before release; Shadow Curse guard is implemented in source at `82661a6` (live pending; see top entry), and the separate spawn-point/faction-safety issues remain open.

- **CRIME-REGION SPAWN GATE IMPLEMENTED + DEV PAK INSTALLED — source commit `f593269`, INSTALLED (2027-01-01, branch `feat-scl-discovery-gate`).** Owner policy after the Act 2 Last Light Inn incident: automatic wild + nemesis now pass `{ anyCrime = true }` to `Common.lua ChaosLocationGate`, so any confirmed non-empty host crime region refuses; automatic reinforcement waves call `ChaosCrimeRegionGate(host, anchors)` and refuse a crime-region host OR any discovered enemy anchor (empty discovery falls back to host). Nil/empty/boolean/thrown reads are unconfirmed and do not invent a block; wild/nemesis retain their existing location/camp gates, while reinforcement waves use the crime-anchor gate rather than the shared location gate. Explicit `!chaos` forced waves remain a test route. Added `tools/sim_crime_gate.py` (real Common/Chaos Lua + stubbed engine): pre-fix 8/28 checks passed with intended failures; post-fix 28/28. Full gates: 36/36 sims, lint 29 files/0, pytest 170 passed/1 skipped/26 subtests, strict content audit 0 findings, treasure 0 errors/364 accepted baseline warnings, variant collect --strict OK, pack entries/boost-overlap/spell registry PASS. **Limits:** not a proof of spawn-point safety; crime reads are host/anchor-scoped and can be coarse (Last Light Inn/Haven both `SCL_Main_A_HAV`), nil can mean outside a trigger, and enemy-anchor reads still need live validation. TEMP `^SCL_` + matching sim assertion remain and must be reverted before release; Shadow Curse guard is implemented in source at 82661a6 (partial obs056 readbacks; full matrix pending; see top entry). **Next live test:** controlled boundary crossing with a copied log, then hostile outdoor combat with enemy anchors plus a clear-area control and explicit `!chaos` route. Installed profile `Mods/ChaosReinforcements-Dev.pak` = 992,879 B SHA256 `d4bbd7c8ba5e5fda6f2dc181ae8843600a5b04cea1554e96e81db58ef57f0f24` (cmp-identical to candidate; backup + record `build/crime-gate-install/`); no push/PR/publish was done. Live host-gate pass (2027-01-01; live log read directly, no copy made): inside Last Light Inn +00:03:41 wild logged `no spawn - crime region SCL_Main_A_HAV` and nemesis logged `ambush gate: location - crime region SCL_Main_A_HAV`. Crossing the toast boundary changed nemesis to `XP progress below 0.34` at +00:07:56; +00:08:41/+00:08:56 returned to the crime block, and +00:09:41 wild read `crime-region -> (nil)`. Automatic wild groups 1 and 2 then spawned at +00:10:41 and +00:12:41; the host read returned to HAV by +00:13:41 and later automatic attempts blocked. This confirms the host/trigger gate, not spawn-point safety: wild spot selection checks walkability/path only, and the log cannot establish whether the reported inn NPC kill was a spawn inside or a group spawned outside before entry. No nemesis spawn is visible in this live log (only gate rejections); the two spawn records are wild. Keep the NPC-kill placement issue separate and Shadow Curse guard implemented in source at 82661a6 (partial obs056 readbacks; full matrix pending; see top entry). Owner-reported goblin-camp mapping (chat snippet; original log not preserved) also showed `WLD_Main_A_GOB` blocking wild/nemesis in camp and `crime-region -> (nil)` outside at +00:08:43, with spawns resuming; `already active` nemesis lines are a separate gate. Reinforcement positive control (live log read directly, no copy made): vanilla combat at `WLD_Main_A` missed at rounds 2/3, then round 4 roll 3 <= 6.0% at +00:16:58; 13 anchors were discovered and `wave done: 4 spawned` at +00:16:59, with no `wave: crime-region gate` line. This confirms the allow path, not enemy-anchor blocking. Reinforcement negative control (live log read directly): goblin-camp vanilla combat hit at round 16 (roll 3 <= 10.0%); after anchor discovery, `wave: crime-region gate - host crime region WLD_Main_A_GOB`; no spawn followed. Host-side blocking is confirmed; enemy-anchor blocking remains. Cooldown was set before the delayed rejection, so blocked attempts may consume cooldown; owner follow-up on refund semantics. Next: host outside/enemy anchor inside a crime region to exercise anchor blocking; copy the log afterward. Use vanilla enemies, not our own patrol. No source/pak change from this pass.
- **SCL DISCOVERY DEV PAK BUILT — install pending owner approval with BG3 closed (2027-01-01, branch `feat-scl-discovery-gate`, commit 7616e7c).** Context: beta tester's Act 2 report root-caused to the `^WLD_` allowlist (Common.lua:366); log 046 (`docs/disposable-text/046-act1-act2-warp-gate-proof.log`, preserved) proved cross-root-level warps DO fire `LevelLoaded` (`gate OPEN WLD_Main_A` +00:02:25 / `gate CLOSED SCL_Main_A` + crime `SCL_Main_A_HAV` +00:03:38) — no warp bug; the owner's whole Shadow-Cursed Lands save is ONE root level `SCL_Main_A` with sub-areas (Haven/Moontower/Temple of Shar/Gauntlet of Shar/inn). Change: `CHAOS_LEVEL_PATTERNS = { "^WLD_", "^SCL_" }` TEMP (Common.lua) + matching TEMP assertion in tools/sim_location_gate.py — **revert both before any release**. Dev pak: `build/scl-discovery/ChaosReinforcements-Dev.pak` 992,109 B SHA256 `b6176f21b155237e270abecc38684a0f2c8025970ad247abe9033137a6aac345` (SHA256.txt alongside); gates green: lint 29/0, pytest 170p/1s/26sub, full sim suite pass (location gate 25/25), pack --audit-strict clean, extraction-verified Common.lua byte-identical to source. **INSTALL DONE 2027-01-01 (owner-approved, BG3 confirmed closed):** profile `Mods/ChaosReinforcements-Dev.pak` = 992,109 B SHA256 `b6176f21b155237e270abecc38684a0f2c8025970ad247abe9033137a6aac345`, cmp-identical to build candidate; only Chaos pak in Mods/ (v5.3 Extended `14eff083…` + modsettings.lsx backed up in `build/scl-discovery/pre-install/`); record `build/scl-discovery/install-verification.md`. **Discovery walk runbook (after install)**: load the SCL save, walk sub-areas (Haven, Moontower, Temple of Shar, Gauntlet of Shar, Last Light Inn, Ruined Battlefield) — while the level is allowed the heartbeat logs live `wild: region ->` / `wild: crime-region ->` transitions; harvest those strings as safe-haven pattern candidates (hubs/inn/temple), then draft pattern additions + re-test; copy the session log to docs/disposable-text/ after (obs 047). Note: spawns will be LIVE in SCL_ during this dev pak (wild + nemesis both open) — expected for discovery.
- **v5.3 PUBLISHED (2026-01-01, owner-authorized full release).** PR #84 (release/v5.3 -> main) merged as `03fb055`; annotated tag `v5.3` on the merge commit, pushed; GitHub release https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.3 with both zips (Core-v5.3.zip 681,381 B `24dbb327…`, Extended-v5.3.zip 710,845 B `9b1ca042…` — downloaded assets hash-verified byte-identical to local). Content: the **XP-tier knob** — panel shout "Chaos Tune: XP Tier" cycling Full/Quarter/None (+ `!chaos_tune xp`), per-category Quarter nodes = true floor(25% of each mob's own current rate), shout title shows the current setting, probes gated off (`PROBES_ENABLED=false`), Version64 5.3.0.0. Candidates: Core 954,778 B `92bf3120…`, Extended 988,975 B `14eff083…` (in install/ + SHA256SUMS.txt). Verification: `build/v5.3-release/verification.md` (delta vs v5.2 = exactly the intended files, all 8 .lsf round-trip identical, strict audits 0 findings both, staged treasure 0/0 both). Live pass: feature verified in-game by the owner on the same-source candidate (`7bd351a6…`, obs044 round 4, log 044-4) — Quarter tier with a forced reinforcement wave, all swaps/windows clean; **caveats in the release notes**: None tier not combat-tested, single combat vs one wave, nemesis/wild-ambush channels not combat-tested at non-Full; release bytes differ from the verified candidate by PROBES_ENABLED=false + Version64 + the shout-title feature. **PROFILE INSTALL DONE 2026-01-01 (owner-approved, BG3 closed):** profile `Mods/ChaosReinforcements-Extended.pak` = RELEASED Extended bytes 988,975 B SHA256 `14eff083368eccc8c0769dec9b7cce744dec1cb4423a376fb2e999950761e294`, cmp-identical to the released candidate and install/ bytes; feature-candidate pak `7bd351a6…` + modsettings.lsx backed up in `build/v5.3-install/pre-install/` (modsettings NOT edited); record `build/v5.3-install/verification.md` with the first-live-pass smoke expectations (probes refuse, title shows current setting). Beta tester gets the GitHub release zips with the caveats.
- **XP-TIER KNOB — FEATURE INSTALLED for in-game verification (obs044, branch `feat-xp-probe`, 2026-01-01; owner run pending).** Owner decisions 2026-01-01: FULL coverage, floor rounding, and (after pre-install measurement showed the flat Miniboss-derived node would pay Combatant-native wild mobs ~50-62% of current instead of 25%) PER-CATEGORY Quarter nodes = true floor(25% of each mob's own current rate): CHAOS_XP_QUARTER_COMBATANT `829816ca…` / _PACK `537270e4…` / _ELITE `b2838b0c…` added to the Levelmaps lsx, XP_QUARTER_MAP in XPTier.lua keys each entry's live native category GUID (Civilian/Zero → Zero GUID; unknown categories refuse the window). Measured wild-pool categories: Combatant 391, Pack 35, Civilian 23, Elite 14, Zero 6, Miniboss 1 of 470 — all mapped. Owner decisions LOCKED 2026-01-01: FULL coverage (every spawn type — wild ambushes, reinforcements, team fights, nemesis) and FLOOR rounding for the 25% tier. Round 3 (log 044-3) proved the spawn-time stats snapshot is ASYNC (immediate restore paid the original +3 Pack rate) => windows use a 2000 ms delayed restore. Built: `Server/XPTier.lua` — tier GUIDs Full = vanilla Miniboss `206b753f…` (the CHAOST pak default) / Quarter = NEW `CHAOS_XP_QUARTER` Levelmaps node `7a45e11f…` (floor(1/4 x SharedDev Miniboss L1-12 20/40/50/100/150/230/280/350/500/640/800/1000) = 5/10/12/25/37/57/70/87/125/160/200/250, LevelSource=1, RewardType=0) / None = vanilla Zero `40806669…`; route 1 = one session-wide swap of all 178 CHAOST_ Character entries, re-applied on every load (Common.lua RunLoadWork hook) and on every tier change; route 2 = refcounted ~2 s XPReward swap windows around the two gameplay spawn sites (Chaos.lua spawnCreature, Wild.lua spawnWildMob) for vanilla-template spawns, using the new CreatureDB `stat` field (regenerated, all 470 entries carry it; builder patched); stale close timers no-op via window-table identity (NO gen guard — the refcount is the correctness mechanism), force-close on LevelGameplayStarted + tier change, timer-arm failure never strands a swap; Tune.lua `xp` knob APPENDED after nemesis (index-persisted, append-only) with `Shout_CHAOS_TuneXP` (Full/Quarter/None, icon PassiveFeature_BlessingsOfKnowledge, loca handles `hd208fa0f…`/`ha1b40b3d…` + xml entries + UnlockSpell in CHAOS_CONFIG_MENU) + `TuneXPTier()` reader + guarded `XPOnTierChanged` hooks in stepKnob/resetTune/!chaos_tune; BootstrapServer requires XPTier.lua after Tune.lua. Gates ALL GREEN: lint 29 files/0, all sims incl. NEW `tools/sim_xptier.py` (26 checks: skip matrix, refcount overlap, stale-timer identity, spawn-throw + timer-arm-failure no-strand, apply filter/skip/refuse matrix) and sim_tune's generic wiring check auto-picked the new shout (3 knob shouts, 6 chaos shouts / 6 unlocked), pytest 170 passed / 1 skipped / 26 subtests (= baseline), audit_boost_overlap OK, check_pack_entries PASS, validate_treasure 0 errors / 364 warnings (= accepted baseline), spell_registry + parse_wiki_spells --check rc=0, link-log --check 0 problems. ⚠️ PROBES_ENABLED still TRUE on this branch — release prep MUST flip it false (probe files stay in the pak gated, like ScaleProbe; CHAOS_XP_PROBE node stays inert). Accepted limits to document for the tester: live mobs keep their spawn-time rate on tier change; during a ~2 s window a same-type ENGINE spawn pays the tier rate once (rare, harmless); console diagnostic spawns (!chaos_packtest/look/leak/persist) keep native rates; quest/exploration XP and vanilla campaign mobs are never affected. **INSTALLED 2026-01-01 (owner-approved, BG3 closed):** profile `Mods/ChaosReinforcements-Extended.pak` = final Extended candidate 988,209 B SHA256 `7bd351a69490fc49869db450a48e45198f97e29bf63567e8c4ada72a9bdddea3` (cmp-identical; Core candidate 953,437 B `7f126dc1…` in `build/xp-tier/final/core/`); round-3 probe pak `4ced3616…` + modsettings.lsx backed up in `build/xp-tier/pre-install/` (modsettings NOT edited). Install record + in-game verification runbook: `build/xp-tier/install-verification.md` — cast the new shout, fight a wild ambush + a team fight, measure deltas via `!chaos_xpprobe status` (probes ON in these bytes), None → +0, save+load persistence; copy the session log to `docs/disposable-text/045-…` after. Stale flat-table first-pass packs in `build/xp-tier/core/` + `extended/` — never install those.
- **v5.2 RELEASE PUBLISHED + INSTALLED (2026-12-31, owner-authorized full publish).** PR #83 (release/v5.2 -> main) merged as `37ac78a`; annotated tag `v5.2` on the merge commit, pushed; GitHub release https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.2 with both zips (Core-v5.2.zip 662,691 B `5cc321c0…`, Extended-v5.2.zip 690,481 B `0a4bc6d3…` — asset sizes verified against local via `gh release view --json assets`). Content: OBS043 cycle 2 — the last 13 clothing roots (11 DwarfF role-mapped Melee→DEFENDER / Ranger→RANGERB / Caster→CASTERB, BASE_Dragonborn→CHAINMAIL-M, BASE_Kobolds→MELEE; mappings 102→115, filters 112→125, templates 158→179; portraits fine — chains carry real icons; Meazel + fish folk still excluded); Version64 5.1.0.0→5.2.0.0; PROBES_ENABLED=false. Candidates: Core 930,821 B `ec33f3cb…`, Extended 965,339 B `ceba5c08…`. Verification: `build/v5.2-release/verification.md` (delta vs v5.1 = exactly 7 intended entries/variant, .lsf round-trip proofs, strict audits 0 findings both, staged treasure 0/0). PROFILE INSTALL DONE same day (owner-approved, BG3 closed): released Extended bytes installed — profile `Mods/ChaosReinforcements-Extended.pak` 965,339 B SHA256 `ceba5c08f70900f745f44ac75be8359436a5d290c882679e2391f8c42032d95d`, cmp-identical to the released candidate and install/ bytes; promotion dev pak `2aa5f52e…` + modsettings.lsx `70cedc09…` backed up in `build/v5.2-install/pre-install/` (modsettings NOT edited); record `build/v5.2-install/verification.md`. Live pass: cycle 2 owner-verified in-game on the dev pak from the same source (log 043-3: "pool dressed - 115 entries", live winners, real spawns wear winners); the RELEASE bytes are now installed — owner's next load is the release-bytes live pass (expect "pool dressed - 115 entries"; copy ChaosReinforcements.log out after play via link-log.py). OBS043 clothing arc COMPLETE: v5.1 (89 roots) + v5.2 (13 roots) = 115 live dressed mappings; humanoid pool fully dressed except owner-excluded Meazel + Sahuagin/Kuotoa fish folk.
- **OBS043 cycle 2 DONE + OWNER-VERIFIED in-game (2026-12-31, branch `feat-obs043-cycle2`, commits 47bd935/a6cab46/6bddffb — UNPUSHED).** The 3 parked groups are now live: 11 DwarfF roots (role-mapped Melee→DEFENDER / Ranger→RANGERB / Caster→CASTERB, each root carrying its own vanilla stats), BASE_Dragonborn→CHAINMAIL-M, BASE_Kobolds→MELEE. Workflow followed the round-3 pattern: probe-only ladders (11 donor variants, all offline-verified complete bodies) → dev pak 2cc96107… → owner eye test (screenshots/043-4/ 28 png, log 043-2-…; assistant vision review: no failure shapes, portraits on everyone incl. BARE — all 3 chains carry real icons, no Portrait_Unknown follow-up needed) → owner verdicts → promotion → dev pak 2aa5f52e… (968,156 B, built ONCE + extraction-verified: 179 nodes .lsx+.lsf, 115 mappings/125 filters, all 13 winner nodes parent/stats/CVRID-verified) → INSTALLED owner-approved BG3-closed → OWNER VERIFIED in-game (log 043-3-investigate-clothing-round-3.log: "pool dressed - 115 entries" at load; all 13 !chaos_look filters log live winners; real spawns wear the winners). Counts now: CHAOS_DRESSED 115 live mappings (102 + 13), 179 dressed templates, 125 !chaos_look filters (115 live + 10 probe-only), 9 probe-only entries. Gates green throughout (33/33 sims, lint 27/0, pytest 170p/1s/26sub, audits 0 findings, collect --strict OK, visual audit rc=0 structural=0 review=3). Docs updated: console-commands.md (125 filters), backlog.md (cycle item marked DONE), observations #043. Backups: build/obs043-cycle2/pre-install/ (released v5.1 Extended 3a3c19e3… + modsettings) and build/obs043-cycle2/promotion/pre-install/ (probe pak 2cc96107… + modsettings); install records in both dirs. Profile right now: promotion dev pak 2aa5f52e… installed. AWAITING OWNER: release decision — cut v5.2 carrying cycle 2 (version bump 5.1→5.2, both-variant builds, full docs/release-cycle.md procedure, publish + profile install of released bytes all need fresh owner say-so), or keep the dev pak for more playtesting first. Still excluded by owner: Meazel (L5 story root), Sahuagin/Kuotoa (fish folk).
- **v5.1 RELEASE PUBLISHED + INSTALLED (2026-12-31, owner-authorized full publish).** PR #82 (release/v5.1 -> main) merged as `2fae490`; annotated tag `v5.1` on the merge commit, pushed; GitHub release https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.1 with both zips (Core-v5.1.zip 656,137 B `381d8e02…`, Extended-v5.1.zip 683,493 B `ab8fc5ad…` — asset sizes verified against local via `gh release view --json assets`). Content: OBS043 systemic clothing (89 pool roots live-dressed; CHAOS_DRESSED 13->102, !chaos_look 23->112, dressed templates 40->158) + portrait follow-up fix (7 BASE_* commoners, paired Icon+GeneratePortrait vs parent-chain Portrait_Unknown, GOTCHAS §22); Version64 5.0.0.0 -> 5.1.0.0; PROBES_ENABLED=false. Candidates: Core 921,541 B `c244d566…`, Extended 956,186 B `3a3c19e3…`. Verification: `build/v5.1-release/verification.md` (delta vs v5.0 = exactly 7 intended entries/variant, .lsf round-trip proofs, strict audits 0 findings both, staged treasure 0/0). PROFILE INSTALL DONE same day (owner-approved, BG3 closed): released Extended bytes installed — profile `Mods/ChaosReinforcements-Extended.pak` 956,186 B SHA256 `3a3c19e3f694cd3b14168c92e56e1956fd64d77b5581a57fd15e5f692b32fb75`, cmp-identical to the released candidate and install/ bytes; Dev pak `d9a57f63…` + modsettings.lsx `70cedc09…` backed up in `build/v5.1-install/pre-install/` (modsettings NOT edited); record `build/v5.1-install/verification.md`. Live pass: owner-verified the fixes in-game on the dev pak from the same source; the RELEASE bytes are now installed — owner's next load is the release-bytes live pass (expect "pool dressed - 102 entries"; copy ChaosReinforcements.log out after play via link-log.py). Parked second cycle (NOT in v5.1): DwarfF 11 roots + BASE_Dragonborn + BASE_Kobolds probe ladders -> dev pak -> eye test -> promote; Meazel + Sahuagin/Kuotoa excluded.
- **OBS043 systemic clothing fix — CLOSED, shipped in the v5.1 release candidate (see top entry).** 89 pool roots live-dressed with owner-confirmed winners, owner-verified in-game; CHAOS_DRESSED 13->102, filters 23->112, templates 40->158. Full history: observations #043 (docs/disposable-text/) + git log `9cd5c2f`; scope lists in docs/disposable-text/043-promotion-plan-roots.txt. Lightning-arrow question CLOSED (already band 1;2;3 since f093f1e).
- **OBS043 portrait follow-up — CLOSED, shipped in the v5.1 release candidate (see top entry).** 7 promoted BASE_* commoners got explicit paired Icon+GeneratePortrait (parent-chain Portrait_Unknown inheritance, GOTCHAS §22); owner-verified in-game — every race's spawn set has portrait-bearing actors, BARE controls intentionally show vanilla's placeholder. Git log `0dacdec` + `91690d1`.
- **v5.0 RELEASE PUBLISHED (2026-12-31, owner-authorized full publish).** PR #80
  (release/v5.0 → main) merged as `657d453ea6956e2b32464300672abe55ceaa826a`;
  annotated tag `v5.0` on the merge commit, pushed; GitHub release
  https://github.com/MartinUnity/games-bg3-mod/releases/tag/v5.0 with both zips
  (Core 621,989 B `c26dfd7f…`, Extended 649,765 B `fd095a00…` — asset sizes
  verified against local). Content: OBS042 non-humanoid scaling engine (stat
  ladders, HP bands host 5/9/15/25/40, EA groundrules — casters excluded,
  50%@5/+10%/lvl guaranteed 10+, budget coupling ×1.25–3.0, CSV scale_prio),
  blocklist marks applied (2 ravens + phase spider spawn), probe gate
  PROBES_ENABLED=false in released bytes. Verification:
  `build/v5.0-release/verification.md`. **Live pass: NONE for the integrated
  engine yet** (levers probe-verified only) — the beta round is the live pass;
  release notes state this. Owner installs the released Extended zip himself
  (same setup as beta tester); the currently-installed profile pak is the
  pre-release engine pak `13e20ff0…` (backups in `build/scale-engine/pre-install/`
  and `build/obs042-scale-probe/pre-install/`).
- **OBS042 scale probe INSTALLED (2026-12-31, owner-approved, BG3 closed per owner; branch `feat-scale-probe`, commits `42d2263`+`d522356`).** Profile `Mods/ChaosReinforcements-Extended.pak` = probe bytes 908,181 B SHA256 `ce2b9320…` (cmp byte-identical to `build/obs042-scale-probe/extended/`); v4.9 backup 902,778 B `1a529f13…` + modsettings.lsx in `build/obs042-scale-probe/pre-install/`; modsettings.lsx NOT edited; record: `build/obs042-scale-probe/install-verification.md`.
  Beta feedback: non-humanoids (beasts etc.) spawn at native stats and become irrelevant as
  the party levels (tester ~lvl 9 in Act 1; XP from our spawns intended). Owner direction:
  **universal stat-anchored scaling for ALL non-humanoids** (real `Ability()` boosts,
  60/30/10 primary/secondary/tertiary, points = clamp(host−2, 0, 20), HP via IncreaseMaxHP
  bands or a Vitality lever, pure scaling — no band-gating), **probe-first** (+ runtime
  ExtraAttack-grant probe, owner ask: `ea` = proven Osi.AddPassive route, `eastatus` =
  unproven status-Boost UnlockPassive candidate; combat log answers whether a granted
  ExtraAttack actually double-attacks). Probe =
  `!chaos_scaleprobe` (Server/ScaleProbe.lua + CHAOS_PROBE_* statuses in CHAOS_Boosts.txt +
  BootstrapServer require + console-commands §3.22 runbook). **RESULTS IN (2026-12-31, obs042):** stat scaling via Ability() statuses CONFIRMED (live monster ability scores move; same-stat statuses stack additively → composable ladders); monster attack = d20 + Proficiency(+2) + ability mod (combat-log decomposition, screenshots/042-1); Con does NOT move baked HP; IncreaseMaxHP works (11→39), Owner.Level useless (mob lvl 1); Osi.AddPassive(ExtraAttack) CONFIRMED and double-attacks; Osi.RemovePassive exists (untested); status-UnlockPassive inconclusive (confounded readback); Vitality readable via Ext.Stats.Get (Boar=11) but per-instance write unknown. Findings promoted to GOTCHAS §20; log linked as obs042 via link-log.py. **ENGINE BUILT, NOT installed (2026-12-31, feat-scale-probe):** `applyLevelScale` (Common.lua) hooked at all 3 spawn sites (Chaos/Wild/Nemesis); binary Ability() ladders + HP bands generated into CHAOS_Boosts.txt by tools/gen_scale_statuses.py (marked block, ASCII/CRLF); knobs SCALE_* in Common.lua (points=clamp(host-2,0,20), 60/30/10 priority, HP bands at host 5/9/15/25/40, cost x1.25-3.0, EA floor host 5 with 50%+10%/lvl per-mob chance and caster exclusion); budget coupling wired at the 2 spent accumulators (pick-fitting uncoupled, bounded overshoot); auto stat priority (highest of str/dex/wis/cha > con > next) with CSV scale_prio override plumbing DONE (commit 442fa52). Gates: lint 27/0, pytest 152 passed, sim_scale ALL PASS, pack --audit-strict PASS both variants; paks in build/scale-engine/. **Owner reviews DONE 2026-12-31:** EA groundrules implemented (casters never get EA — str/dex primary only; per-mob chance 50% at host 5, +10%/level, guaranteed from 10+); HP band 40+ approved; CSV scale_prio header added (working tree, uncommitted alongside the owner's blocklist marks); obs037 marked LOST per owner ruling. **ENGINE INSTALLED 2026-12-31 (owner-approved, BG3 closed):** profile `Mods/ChaosReinforcements-Extended.pak` = engine bytes 912,210 B SHA256 `13e20ff0…` (cmp byte-identical to `build/scale-engine/extended/`); probe pak backup (908,181 B `ce2b9320…`) + modsettings.lsx in `build/scale-engine/pre-install/`; v4.9 release backup still in `build/obs042-scale-probe/pre-install/`; record: `build/scale-engine/install-verification.md`. EA groundrules live (caster exclusion + 50%@5/+10%/lvl chance, guaranteed 10+); CSV scale_prio header in working tree (uncommitted with owner's marks). **Next: owner playtest (new game to ~lvl 8-10) — watch `scale:` log lines per non-humanoid spawn (pts/tiers/hp band/ea outcome incl. caster-skip, rolled-no), notes for the scale_prio column, copy ChaosReinforcements.log to docs/disposable-text/ after; tune SCALE_* knobs from findings; restore chain in the install record when done.**
  Findings → docs/GOTCHAS.md, then the scaling design is finalized. Owner's uncommitted
  `curation/pool-evidence.csv` edits are deliberately NOT part of this branch's commits.
- **INSTALL-12 DONE — RELEASED v4.9 Extended pak INSTALLED (2026-12-31, owner-approved,
  BG3 confirmed closed).** Backup of the v4.8.1 pak (SHA256 `4d32f6c3…` = old release
  hash) + modsettings.lsx in `build/v4.9-install/pre-install/`; installed the RELEASED
  bytes from `build/v4.9-release/` (not a rebuild): profile `Mods/ChaosReinforcements-Extended.pak`
  now 902,778 B SHA256 `1a529f13…`, cmp byte-identical to the released candidate and to
  the pak inside the published GitHub zip. No Core pak present (one variant at a time
  holds); modsettings.lsx not edited. Record: `build/v4.9-install/verification.md`.
  Next load picks up v4.9 — beta re-test per the release notes (member-clamp violations,
  potion spam, nemesis Off, location gate, HP calibration); copy the session
  `ChaosReinforcements.log` to `docs/disposable-text/` after play.
- **v4.9 RELEASE PUBLISHED (2026-12-31, owner-authorized full publish).** PR #79
  (release/v4.9 → main) merged as `b1c341b`; annotated tag `v4.9` on the merge
  commit, pushed; GitHub release
  https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.9 with both zips
  (Core 616,267 B SHA256 `58543f11…`, Extended 644,523 B SHA256 `83052fff…` —
  downloaded assets hash-verified byte-identical to the locally verified zips;
  paks inside: Core 868,388 B `25e9ac34…`, Extended 902,778 B `1a529f13…`).
  Release body = `install/README.md`; full verification record in
  `build/v4.9-release/verification.md` (local, gitignored). Loot-band redesign
  D1–D5 history: `docs/loot-redesign.md`; changelog: commit `ac96469`.
  **Next: profile install needs FRESH owner approval with BG3 closed** (sandbox
  PID isolation — ask, don't pgrep; previous install was Extended v4.8.1, ask
  which variant); install the RELEASED bytes from `build/v4.9-release/` (SHA256
  must match the release notes), one variant at a time; no live pass for the
  v4.9 loot changes yet. After play: copy the session `ChaosReinforcements.log`
  to `docs/disposable-text/`. Beta requests in the release notes (member-clamp
  violations, potion spam, nemesis Off, location gate, HP calibration P1).
  Phase-2 loot budget (wiki-cost axis) still parked in backlog.
- **BETA-TESTER REPORT INVESTIGATED — "Sussur Tree Bark" looted off our mobs: NOT
  reproducible from vanilla + our pak (2026-12-30, branch `docs-donor-treasures`).**
  The item is `QUEST_FOR_SussurBark` (display name verified via the game's
  english.loca), a StoryItem for the Act 2 `FOR_IncompleteMasterwork` forge quest.
  Verified against the LIVE game paks (Patch 8 HF11), not just repo extracts: it is in
  NO layer's `TreasureTable.txt`, has no `ObjectCategory`, is in no `Equipment.txt`,
  and is referenced nowhere in our Lua, shipped templates, packs, or any of the three
  released variant paks — vanilla places it only as world pickups at the Sussur tree
  (`S_UND_SussurBark_…`, `WLD_Main_A`). **Next step: ask the tester for (1) his mod
  list + load order, (2) where the fights happened (Act 2 Sussur tree → ground-pickup
  sweep is plausible), (3) the item tooltip text, (4) whether other quest items drop
  too.** Most likely explanations: another installed mod injecting quest items into
  shared tables (our mobs roll vanilla tables constantly, so they would show it
  first), or area-loot attribution near the tree.
- **NEW LOOT CHANNEL DOCUMENTED + GATED — donor templates carry binary
  `Treasures`/`TradeTreasures` nodes** (root-template attribute, not story goals;
  drop-chains.md §1 corrected in new §14, GOTCHAS §19). Scan of all 25,560 live
  root templates vs every template we spawn: **49 character donors roll treasure
  tables** (e.g. Intellect_Devourer→`Monster_IntellectDevourer`, ~19
  githyanki/duergar→`CRE_Gith_Generic`/`UND_Duergar_Generic` trade). None of those
  tables is manifest-overridden today, so the loot is vanilla-only — but this is the
  route any OTHER table-injecting mod would use to reach our mobs. Deliverables:
  `tools/scan_donor_treasures.py` (+ 9 fixtures in `tools/test_scan_donor_treasures.py`,
  incl. a regression test for Divine's `<node id="">` empty-id lsx quirk),
  generated `docs/donor-treasures.md`, docs updates (drop-chains §14, GOTCHAS §19,
  validation-gates, AGENTS.md landmine one-liner). Open question: whether
  `ParentTemplateId` inheritance re-rolls a parent's nodes at runtime (unverified).
- **EAGLE/GNOLL RING "MISMATCH" RESOLVED — false alarm from stale build paks.**
  `build/final-audit-current/` paks (2026-12-27 10:53) predate the `9dcaf9a` skip and
  batch 091–103 curation (199 tables, Eagle/Gnoll rings still in). The RELEASED
  `install/ChaosReinforcements-Extended.pak` v4.8.1 (SHA256 `4d32f6c3…`) has 82
  tables = exactly the manifest's 82 `extended` treasuretable rows, with
  `Monster_Eagle`/`Monster_Gnoll` absent — §7's skip decision verified in the shipped
  bytes. Rule going forward: audit `install/` released bytes, never `build/`
  leftovers (recorded in drop-chains §14 + GOTCHAS §19).

- **INSTALL-11 DONE — RELEASED v4.8.1 Extended pak INSTALLED (2026-12-30 21:42 CET,
  owner-approved, BG3 confirmed closed; variant swap Extended v4.8 → v4.8.1 release).**
  Installed `ChaosReinforcements-Extended.pak` SHA256 `4d32f6c3…` (899,622 B) —
  byte-identical (`cmp`) to the verified release candidate and the `install/` bytes
  shipped in the GitHub v4.8.1 release zip. v4.8 Extended pak (INSTALL-10, `07eef6ab…`)
  removed from profile Mods/ and backed up with both modsettings.lsx in
  `build/v4.8.1-install/pre-install/`; modsettings.lsx NOT edited (byte-identical to
  backups, mod UUID `d5afd252…` still present → load order holds). Full record
  `build/v4.8.1-install/verification.md`. **Next: owner playtest on v4.8.1 — Off switch
  end-to-end (`gate: team DISABLED (tier Off)` log lines, zero encounters while off,
  spawns resume on re-enable), panel shows 5 shouts, wave knobs via `!chaos_tune`, and
  the shout title text ("(current: …)") — if missing, grab `tune: nemesis title loca
  write (server)…` + `tune title loca write (client)…` from the two logs; copy the
  session logs to `docs/disposable-text/` after play. Beta tester gets the Extended zip
  from the GitHub v4.8.1 release.**

- **RELEASE v4.8.1 PUBLISHED (2026-12-30, owner-requested follow-up to v4.8).** From
  feat-nemesis-off @ `1e2b974`. Version64 4.8.0.0 → 4.8.1.0 (commit `6a8dd6b`,
  decode-verified). Both variant paks built + verified (build/v4.8.1-release/
  verification.md): Core 865,232 B `15a119f1…`, Extended 899,622 B `4d32f6c3…`; delta vs
  v4.8 = exactly 14 intended files/variant, 4 .lsf proven repack artifacts (round-trip
  old == new == cross-variant), cross-variant delta = stamp + 4 .lsf + 8 extended stats;
  32/32 sims (nemesis 887 incl. section 50 Off; sim_tune section 12 + removal wiring),
  lint 25/0, pytest 123/1/26, strict audits 0 findings both extracts. Changes: nemesis
  **Off** (tier knob 4th position, appended), five wave tune shouts removed from the panel
  (knobs console-only), Nemesis Tier shout name shows the current setting (runtime loca
  override, server + client write — client visibility UNVERIFIED). **PUBLISHED 2026-12-30:**
  PR #77 merged to main (merge `611b16d`), annotated tag v4.8.1 pushed, GitHub release live
  at https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.8.1 with
  ChaosReinforcements-Core-v4.8.1.zip (614,293 B) + ChaosReinforcements-Extended-v4.8.1.zip
  (642,331 B; asset sizes verified against local). **Install done: INSTALL-11 (entry
  above).** Remaining: owner playtest feedback on v4.8.1 + hand the beta tester the
  Extended zip from the release.

- **INSTALL-10 DONE — RELEASED v4.8 Extended pak INSTALLED (2026-12-30 21:24 CET,
  owner-approved, BG3 confirmed closed; variant swap Dev → Extended release).**
  Installed `ChaosReinforcements-Extended.pak` SHA256 `07eef6ab…` (896,654 B) —
  byte-identical (`cmp`) to the verified release candidate and the `install/` bytes
  shipped in the GitHub v4.8 release zip. Dev pak (INSTALL-9, `315547b3…`) removed
  from profile Mods/ and backed up with both modsettings.lsx in
  `build/v4.8-install/pre-install/`; modsettings.lsx NOT edited (byte-identical to
  backups, mod UUID `d5afd252…` still present → load order holds). Full record
  `build/v4.8-install/verification.md`. **Next: owner playtest on Extended — tier
  knob cycling + announce, Easy ambush-off log line, pity "pity owed N" lines, Hard
  +2 levels, `gate: location - …` log lines, nemesis spawning on Extended; copy the
  session log to `docs/disposable-text/` after play. Beta tester gets the Extended
  zip from the GitHub v4.8 release.**
- **RELEASE v4.8 PUBLISHED (2026-12-30, owner-approved full release cut).** From
  feat-nemesis-tier @ 894bcda (contains PR #74 scroll cap + PR #75
  ambush state via main). Version64 bumped 4.7.0.0 → 4.8.0.0 (commit b3e9c48, encoding
  decode-verified). Both variant paks built + verified (build/v4.8-release/
  verification.md): Core 862,138 B `e2193cc6…`, Extended 896,654 B `07eef6ab…`; delta vs
  v4.7 = exactly 14 intended files/variant, 4 .lsf proven repack artifacts, cross-variant
  delta = stamp + 4 .lsf + 8 extended stats; 32/32 sims, lint 24/0, pytest 123/1/26,
  strict audits 0 findings both extracts. install/ refreshed (paks + SHA256SUMS +
  README as release notes), per-variant zips built + verified
  (build/v4.8-release/zips/). Changelog: scroll cap, real nemesis ambushes, tier knob
  (Easy/Normal/Hard, Normal = sweet spot), shared location gate (P1 stopgap), nemesis on
  Extended (core stays out). **PUBLISHED 2026-12-30:** PR #76 merged to main (merge
  0842668), annotated tag v4.8 pushed, GitHub release live at
  https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.8 with
  ChaosReinforcements-Core-v4.8.zip (611,655 B) + ChaosReinforcements-Extended-v4.8.zip
  (639,763 B; asset sizes verified against local). **Install done: INSTALL-10 (entry
  above).** Remaining: owner playtest feedback on Extended + hand the beta tester the
  Extended zip from the release.
- **PLAYTEST PASS — nemesis ambush-state verified in-game; owner approved merge
  as-is (2026-12-30 evening, on the INSTALL-9 Dev pak).** Owner report: ambushers
  invisible and untargetable until a party Perception success — the first two chars
  failed the DC 15 roll (owner: "DC 15 is perfectly fine"); approaching from the far
  side lets the ambushers strike first. Owner verdict: "just perfect". The previously
  untested SE-Lua items (`RequestPassiveRoll` DC-GUID marshalling + `RollResult`
  arity-6 listener delivery) are now **live-proven working**. Branch
  `feat-nemesis-ambush-status` → PR + merge to main on owner say-so (this entry).
  Installed Dev pak bytes == merged code (only docs commits after the code commit
  `1b0caac`) — no reinstall needed. **Release cut done: shipped in v4.8 (PR #76);
  nemesis now enabled on Extended (core stays out). Session log not yet copied to
  `docs/disposable-text/`.**
- **INSTALL-9 DONE — nemesis ambush-state Dev pak INSTALLED (2026-12-30 ~20:09 CET,
  owner-approved, BG3 confirmed closed; variant swap Extended → Dev approved).**
  Branch `feat-nemesis-ambush-status` @ `f1e3a61` (local only, not pushed). Installed
  `ChaosReinforcements-Dev.pak` SHA256 `315547b3…` (895,054 B) — byte-identical to the
  verified candidate `build/nemesis-ambush-test/ChaosReinforcements-Dev.pak`; Extended
  pak (INSTALL-8 bytes `9935a4ba…`) removed from profile Mods/ and backed up with both
  modsettings.lsx in `build/nemesis-ambush-test/pre-install/`; full record
  `build/nemesis-ambush-test/verification.md`. Dev variant required: nemesis is
  dev-only (`nemesisEnabled()`), untestable on Extended. modsettings.lsx untouched;
  UUID `d5afd252…` matches, load order holds. Gates at build: 31/31 sims (nemesis
  860/860), lint 24/0, pytest 123/1/26, strict audits 0 findings, treasure 0/0,
  packed Lua byte-identical to branch except the expected ChaosVariant.lua dev stamp.
  **Next: done — see PLAYTEST PASS entry above.** Known edge (unchanged): save+load
  while waiting drops tracking and returned _Temporary members keep statuses until
  engine reap. Restore Extended anytime from `build/nemesis-ambush-test/pre-install/`
  (BG3 closed). Findings: GOTCHAS §16. Wild spawns stay NON-ambushing per owner spec
  (Wild.lua:4).**
- **INSTALL-8 DONE — scroll spell-level cap Extended INSTALLED (2026-12-30 ~19:50 CET,
  owner-approved, BG3 confirmed closed); PR #74 MERGED to main as-is (owner
  2026-12-30 — in-game confirmation deferred to ongoing play + beta reports).**
  Branch `fix-scroll-level-cap` @ `d55f379`. Installed pak
  `ChaosReinforcements-Extended.pak` SHA256 `9935a4ba…` (889,610 B) — byte-identical
  to the `build/scroll-level-cap/` candidate (direct cp). Pre-install backup (v4.7
  Extended `26c1227b…` + modsettings `a7fecf7e…`, verified unchanged post-install) in
  `build/scroll-level-cap/pre-install/`; full record
  `build/scroll-level-cap/verification.md`. Fix: caster scrolls capped by holder's
  max spell-slot level = min(6, ceil(mlvl/2)) in `supportSlot` (owner ruling
  2026-12-30, beta Sunbeam report); delta vs v4.7 = exactly `Equip.lua` + 4 `.lsf`
  repack artifacts (roundtrip-proven), no meta.lsx change (version bump =
  release-time decision). Gates: 31/31 sims incl. new `tools/sim_scroll_levels.py`
  (26,065 checks; 6,761 fail pre-fix = mutation proof), lint 24/0, pytest 123/1/26,
  strict audits 0 findings + treasure 0/0 on both extracts. **Next: owner starts BG3
  → in-game confirmation via `support:` lines in `Script Extender/ChaosReinforcements.log`
  — a caster in a lvl-5 fight must never carry a scroll above spell level 3
  (Sunbeam/ChainLightning/Disintegrate = 6, Cloudkill = 5); low-mlvl casters in
  high-tier groups should still carry lower-band scrolls. If an over-level scroll
  appears anyway, check for a vanilla treasure-table source (different channel).
  Copy the session log to `docs/disposable-text/` after play. Owner verdict
  2026-12-30: minor inconvenience at most — re-open the scroll issue if
  over-level scrolls persist. **Next: cut a release (version bump + both-variant
  builds per docs/release-cycle.md) whenever the owner says; watch `support:`
  log lines + beta reports meanwhile.**
- **INSTALL-7 DONE — v4.7 Extended INSTALLED in the profile (2026-12-30 ~19:15 CET,
  owner-approved, BG3 confirmed closed by owner).** Installed pak
  `ChaosReinforcements-Extended.pak` SHA256 `26c1227b…` (888,650 B) — byte-identical
  to the released v4.7 candidate / GitHub zip (direct `cp` of the candidate, not a
  pak-switch rebuild). Pre-install backup (v4.6 Extended `e4009bee…` +
  modsettings `a7fecf7e…`, the latter verified unchanged) in
  `build/v4.7-install/pre-install/`; record `build/v4.7-install/verification.md`.
  **Next: owner starts BG3 → beta tester re-tests wave sizes at host lvl<5 and
  5–7 (~+33% budget vs v4.6; 8+ unchanged) — report with log + pak SHA256;
  copy the session log to docs/disposable-text/ after play.** If 8+ still feels
  too easy, the parked follow-up is a budgetMul bump in DIFF_PROFILES.
- **V4.7 BUDGET BANDS RELEASED (2026-12-30, branch release/v4.7, owner pick).** Beta
  tester on v4.6: too easy — the v4.4 -25%/-25% band overlays stacked on top of the
  v4.5 threat re-curation (dangerous non-humanoids cost more budget → spawn much less).
  Owner picked option 3 of 3 proposed: **remove the <lvl8 overlay, keep a single -25%
  below lvl5** (`levelBudgetFactor` in Common.lua, commit be1c530 on
  fix/v4.7-budget-bands). Effective factors: host<5 x0.5625→**x0.75**, host 5–7
  x0.75→**x1.0**, host 8+ x1.0 unchanged — exactly +33% budget on both previously
  limited bands (the tester's ask; 0.5625×4/3=0.75, 0.75×4/3=1.0). Applies to waves
  AND wild ambushes (same call). 8+ deliberately untouched; **if the tester still
  finds 8+ too easy, the parked follow-up is a budgetMul bump in DIFF_PROFILES
  (Common.lua), not the band overlays.** Safety note vs the original v4.4 "11
  reinforcements at lvl4": that wave had the OLD cheap threat costs; maxSpawns
  (8/10/12) still hard-caps wave size. Sims updated (sim_hp_gates matrix,
  sim_wild_budget T3 3/6/10→4/8/10). Release mechanics: meta Version64 → 4.7.0.0
  (1136ea3), both variant paks built strict-audited (Core 854,069 B 05fd0145… /
  Extended 888,650 B 26c1227b…; delta vs v4.6 = meta 2 lines + 3 budget Lua files +
  4 .lsf repack artifacts, round-trip-identical), zips assembled + hash-verified at
  `build/v4.7-release/zips/`, full evidence in `build/v4.7-release/verification.md`.
  Gates: 30/30 sims + lint 24/0 (GATE_SUITE_DONE fail=0), pytest 123/1/26, strict
  audits 0 findings both paks, staged treasure 0/0 both. **NOT installed in the
  profile** (needs owner approval with BG3 closed, pak-switch.sh) — **next: owner
  installs + beta tester re-tests wave sizes at lvl<5 and 5–7** (expect ~+33%
  budget; report with log + pak SHA256). **PUBLISHED 2026-12-30:** PR #70 merged
  to main (merge 9e50654), annotated tag v4.7 pushed, GitHub release live at
  https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.7 with
  ChaosReinforcements-Core-v4.7.zip (602,805 B) +
  ChaosReinforcements-Extended-v4.7.zip (631,176 B).
- **CLOTHING INVESTIGATION CLOSED (2026-12-30, on release/v4.6 prep branch).**
  Verdicts, durable in GOTCHAS §15 + docs/visual-chain-audit.md: (1) body art is
  BAKED into the root template's CharacterVisualResourceID — the CVRID and the
  visual-chain audit are the witness, never equipment slots or `equip: LOOK`
  lines (obs030/031); (2) bare-body pool entries are dressed by minted child
  templates carrying live-verified donor CVRIDs + `VisualTemplate=""`
  (tools/gen_look_templates.py, 13 live CHAOS_DRESSED entries; unproven donors
  give floating heads/torsos — probe-only via `!chaos_look` first); (3) legs/
  boots compose only from an equipment pack, and only on a real family body —
  monster garments are slot-sensitive; (4) templates whose CVRID resolves in no
  shipped Visuals resource spawn INVISIBLE entities (obs040 live proof on
  BASE_Cambion_Male; 11 pool entries blocklisted in install-6, CreatureDB
  484→473); (5) cambion outfit lookup routes by template entry (41ffeac,
  obs032) — female BASE_Cambion_Female is Mizora's baked body (clothed), the
  male base is broken → revival parked as P3; (6) three neutral humanoid race
  aliases mapped (38ab17a, obs031). **Leftovers parked in docs/backlog.md
  PRIO 3:** neutral HalfElf_High eye test, visual-index curation, native-template
  clothing controls (formerly the P1 item, now marked parked). **Release prep:
  v4.6 Core+Extended built + verified locally on `release/v4.6`** (core pak
  b2e76bb3… / extended e4009bee…; meta Version64 bumped to 4.6.0.0; extended
  content-identical to live-verified install-6 apart from the version stamp); published 2026-12-30 as PR #69 (merge 3f0f6ab), annotated tag v4.6, GitHub release with both per-variant zips.
- **OBS041 LIVE PASS — install-6 verified in play (2026-12-30):** 11 forced-Fiend
  cambion spawns this session, all [L1] female base (Mizora skin, fully clothed per
  owner eye tests), zero invisible males. Owner confirmed the female-only low-level
  Fiend pool is fine for now; reviving basic BASE_* entities (specifically the L1 male
  cambion) parked as **P3 in docs/backlog.md** (routes: dress-layer donor mint via
  gen_look_templates.py, probe-only `!chaos_look` first — donor candidates 10fca4b2-… /
  04ee7c95-…; or plain Cambion_Male db4e657f… as an L8-gated entry — both need owner
  approval + a build/install cycle). Captures `docs/disposable-text/041-*`.
- **INSTALL-6 DONE — obs040 blocklist fix INSTALLED (strict Extended pak `654427d0…`,
  888,457 bytes, source `8b202e3`; owner approved with BG3 shut down 2026-12-30; no
  save/reload, push, PR, merge, or release authorized).** Verification record:
  `build/obs041-install-6/verification.md`. Built == installed byte-identical; 50 files
  (same count as install-5); modsettings unchanged (`a7fecf7e…`); variant gate CHECK OK
  (2,144 rows, 0 missing/stale, manifest unchanged); strict content audit PASS 0 findings
  + staged treasure 0/0. Delta EXACTLY the intended one: CreatureDB.lua only (11 entry
  lines removed, 484→473, all 11 dangling-visual ids absent, female BASE_Cambion_Female
  present) + 4 bytewise-differing .lsf (ChaosDressed/ChaosItems/ChaosTeams/Tags) proven
  pure repack artifacts (old/new lsx round-trips identical). Previous pak (`d1e12fd8…`)
  + modsettings preserved in `build/obs041-install-6/pre-install/`. **Next: owner loads
  the game → obs041 live check** — forced type Fiend should no longer roll the invisible
  male (female cambions / imps / quasits at low tiers); confirm a female cambion still
  spawns visible+clothed; tag channel and `!chaos_root` 1958 expectation untouched (no
  template changes). Pre-install evidence: second cambion 6ea107ea confirmed
  BASE_Cambion_Female (nemesis line + owner eye test "Mizora skin") — female base renders
  fine, only the male base was broken. Note for future sessions: /tmp (incl.
  /tmp/opencode) is ephemeral tmpfs — recreate the lupa venv / extraction dirs on demand.
- **OBS040 — MALE CAMBION INVISIBLE: root cause found (dangling body CVRID), fix PREPPED
  + committed locally, NOT yet built/installed (2026-12-30, branch `feat/visual-chain-audit`;
  install-5 pak `d1e12fd8…` still loads; build+install needs fresh owner approval with BG3
  closed).** Forced type Fiend rolled L1 male cambion 710e66fc-… INVISIBLE (no body,
  fallback portrait). Live-proven root cause: `BASE_Cambion_Male`'s own
  CharacterVisualResourceID `152169a5-f19c-16b9-9bfa-ef05ed4e4740` resolves in NO
  Visuals-*.lsx (current index or old pre-patch unpack) — the entity instantiates fine
  (stats, combat, our tag, equipped battleaxe all work → NOT the outfit lookup, NOT our
  equip path) but no body builds; his Icon references the same dead CVRID → fallback
  portrait. The visual-chain audit had already flagged it (review=yes/index-gap); the
  owner's CSV miss is confirmed (only parent BASE_Bipedal_Fiend_Cambion marked; both
  BASE_Cambion_* children unmarked). Female BASE_Cambion_Female resolves
  (Visuals-Shared.lsx) and is literally Mizora's body (GeneratePortrait=Icon_Mizora_Cambion)
  — KEPT per owner. Audit join (484 DB ids × 2469-row audit): **11 entries have dangling
  body visuals** — BASE_Aberration_Beholder, BASE_Aberration_VampireSquid,
  BASE_Aberration_VampireSquid_Tentacle, VampireSquid, BASE_Unique_Snake, BASE_Cambion_Male
  (live-confirmed), Dwarves_Male_Duergar_StoneGuard_Melee, Githyanki_Female_Gish_Strong,
  Gnomes_Male_Regular_Guard_Ranger, DarkVine_Tentacle_Giant, PLANT_CorpseFlower (other 10
  offline-flagged only). 52 BASE_* remain but 47 resolve fine (Raven rendered live) — no
  blanket purge. **Fix (owner chose blocklist-all-11); gates green (GATE_SUITE_DONE fail=0;
  pytest 123 passed / 1 skipped / 26 subtests).** CreatureDB.lua + tools/CreatureDB.review.lua
  surgically 484→473 (full regen blocked: /tmp/opencode/rt wiped — re-run
  build_creature_db.py after re-extraction; the blocklist keeps them out); pool-evidence.csv
  marks the 8 non-humanoid rows yes + `csv_to_threat.py --sync-blocklist` run (managed
  section +8, db_threat/db_hosts untouched); db_blocklist.txt hand section carries the
  3 Humanoid names (absent from the non-humanoid CSV) + obs040 comment; sim_pack_pick.py
  dropped the BASE_Cambion_Male_ assertions (female covers the cambion EquipMob case).
  Captures `docs/disposable-text/040-*` + analysis 040-6-analysis.md (gitignored). **Live
  byproducts:** our tag additive on both cambions (male = ours + 7 vanilla tags, female =
  ours + 6 — different templates, no stripping); second cambion 6ea107ea-… (group 8)
  spawned — owner eye-balling it, ping → capture logs immediately. Donor bodies if male
  cambions are ever re-added via the dress layer (probe-only `!chaos_look` first):
  10fca4b2-… (plain Cambion_Male db4e657f… body, resolves; that template is LevelOverride=8)
  and 04ee7c95-… (PlanarAlly body). Beta "male naked" report predates this install — here
  he is fully invisible (worse).
- **OBS038 COMPLETE — install-5's changes all verified live; the CHAOS_Spawn ownership
  channel is fully operational (2026-12-30, branch `feat/visual-chain-audit`; pak
  `d1e12fd8…` installed; docs commit pending at time of writing).** Live results (captures
  `docs/disposable-text/038-*`, analyses alongside): 038-1 team-mode regression PASS
  (Goblin Paladin tagged from creation post-install-5, template-borne, clear-RESIDUAL as
  expected); 038-2 **PERSISTENCE PROVEN** (quicksave QuickSave_355 copied to
  build/obs038-install-5/save-pre-reload/ first, then load + readonly on the reloaded
  Goblin Paladin: candidate-in-component present=true, IsTagged full/raw 1/1 — template-
  borne tags survive save/reload; legacy bare name still nil); 038-3 `!chaos_log` tag
  column live (all 5 live records tag=1); 038-5 **WORK ITEM A PROVEN** (forced type Beast →
  12-mob pool-mode group; readonly on the Raven 80acccee-…: our UUID first in component,
  IsTagged full/raw 1/1 — vanilla CreatureDB template, so the tag came from tagAsOurs'
  runtime SetTag at spawn; pool-mode gap closed). The readonly mode (work item B) worked
  live on its first runs. **038-6 addendum: RUNTIME-SET PERSISTENCE ALSO PROVEN** (quicksave QuickSave_356 with the
  beast pack alive, copied to build/obs038-install-5/save-pre-reload-2/, load, readonly the
  reloaded Raven: identical component with our UUID first, IsTagged full/raw 1/1) — BOTH tag
  mechanisms (template-borne AND runtime-set) now verified persistent across save/reload.
  **Open / optional:** (1) donor-tag additivity (vanilla donor tags on our minted child
  templates);
  (3) probe-design caveat from 038-1: the MUTATING probe's unconditional candidate clear
  can strip production tags off pool-mode mobs — patch (skip candidate clear when already
  present at run start) needs owner approval; (4) optional RESULT known-set summary-line
  patch. The install-5 entry below is the pak record; OBS037 entry below that is the
  live-evidence + A+B implementation record.
- **INSTALL-5 DONE — tag channel activation + readonly probe INSTALLED (strict Extended
  `d1e12fd8…`, 889,159 bytes, source `50ac0cc`); LIVE OBS 038 IS THE NEXT GATE, owner-driven
  (2026-12-30, branch `feat/visual-chain-audit`; owner approved install with BG3 shut down;
  no save/reload, push, PR, merge, or release authorized).** Verification record:
  `build/obs038-install-5/verification.md`. Built == installed byte-identical; 50 files (same
  count as install-4); modsettings unchanged (`a7fecf7e…`); variant gate CHECK OK (2,144 rows,
  0 missing/stale, manifest fresh/unchanged); strict audits PASS 0 findings + treasure 0/0;
  delta EXACTLY the intended A+B one — 4 Lua files changed (Common.lua CHAOS_TAG constant,
  IdentityLog/IdentityProbe read paths, TagProbe2.lua readonly mode), all 4 bytewise-differing
  .lsf binaries proven pure repack artifacts (old/new round-trips identical), installed Lua
  carries the changes and matches the workspace except the variant stamp. Previous pak
  (`e6a144a8…`) + modsettings preserved in `build/obs038-install-5/pre-install/`.
  **Next: owner drives obs 038** — (1) pool-mode spawn carries the tag now (readonly mode or
  `!chaos_log` tag column); (2) save/reload then `!chaos_tagprobe2 <reloaded-guid> readonly`
  answers the persistence question the mutating mode could not; (3) team-mode re-check;
  (4) `!chaos_log` sanity. Full instructions in the verification record bottom + RESUME §5.
  Still unverified: donor-tag additivity. The OBS037 entry below is the live-evidence +
  A+B implementation record.
- **OBS037 LIVE: TAG MINTING PROVEN + OWNERSHIP CHANNEL ACTIVATED; follow-up work items A+B
  implemented offline, gates green, committed locally (this commit; 2026-12-30, branch
  `feat/visual-chain-audit`; install-4 pak `e6a144a8…` is what the game loads; the A+B
  changes are NOT built/installed — that needs a fresh explicit approval with BG3 closed).**
  Live results (captures `docs/disposable-text/037*` + `037-2/3/4-*`, analyses alongside):
  (1) the minted name is ENGINE-KNOWN — `IsTagged` full/raw = 1/1 after a runtime write
  (OBS036: nil); (2) template-borne tags ride on team-mode/wave/nemesis spawns from creation
  (Elf Guardian before-scan had the raw UUID, no write) and are NOT runtime-clearable
  (RESIDUAL at +2s); (3) runtime-set tags clear normally (Worg: CLEARED) — contrast proven;
  (4) **coverage gap found**: pool-mode spawns (CreatureDB's 484 vanilla MapKeys) had no tag.
  **Work item A (owner chose runtime SetTag at spawn):** turned out the production channel
  already existed but used the broken bare name — `CHAOS_TAG` (Common.lua) now points at the
  minted full form, activating `tagAsOurs` at every spawn (Wild.lua:502, Chaos.lua:215,
  Nemesis.lua:653) and `isOurs` tag-channel discovery (Chaos.lua:297/372, incl. reloaded
  orphans); IdentityLog/IdentityProbe read paths moved from the bare literal to `CHAOS_TAG`.
  **Work item B (owner approved offline prep):** `!chaos_tagprobe2 <guid> readonly` — zero
  writes, skips the registry gate (the mutating mode refuses every reloaded actor because
  SPAWNED is session-local), separate report `Chaos_tag_read.txt`, explicit candidate
  IsTagged full/raw + legacy bare-name contrast. Gates: sim_tag_probe2 **99/99** (incl. M4
  readonly-writes mutation), sim_ownership **22/22** with a name-aware mock that FAILS on a
  bare-name revert (verified live: 6 checks fail when CHAOS_TAG is temporarily reverted),
  identity sims updated (prelude mirrors CHAOS_TAG + cross-check pychecks), full suite 31
  PASS / fail=0, pytest 123/1/26, lint 24/0. **Next:** owner approval to build/install A+B,
  then live verification — pool-mode spawn carries the tag (tagAsOurs), `readonly` on a
  reloaded actor answers save/reload persistence, `!chaos_log` tag column now meaningful.
  Still unverified: donor-tag additivity. The install-4 entry below is the pak record; the
  Option A entry below that is the minting implementation record.
- **INSTALL-4 DONE — CHAOS_Spawn tag minting pak INSTALLED (strict Extended `e6a144a8…`,
  887,948 bytes, source `edb9e68`); LIVE OBS 037 IS THE NEXT GATE, owner-driven
  (2026-12-30, branch `feat/visual-chain-audit`; owner approved install with BG3 closed;
  no save/reload, push, PR, merge, or release authorized).** Verification record:
  `build/obs037-install-4/verification.md`. Built == installed byte-identical; 50 files
  (previous 48, +2 = Tags .lsf/.lsx); modsettings unchanged (`a7fecf7e…`); variant gate
  CHECK OK (2,144 rows, 0 missing/stale, manifest fresh/unchanged); strict audits on the
  extracted installed content PASS 0 findings + treasure 0/0; old-vs-new delta EXACTLY the
  intended one (added Tags/, changed loca + ChaosTeams/ChaosDressed .lsx/.lsf, ChaosItems.lsf
  proven pure repack artifact by identical round-trips, NO Lua changes); binary round-trips
  prove the shipped .lsf carries the tag on **1958/1958 + 40/40** templates (old→new diff =
  17,622 additions / 0 deletions = exactly 1958×9 tag-block lines) and the Tags resource
  definition intact (Name/UUID/both loca handles/Category Code); installed .loca carries
  both new handles. Previous pak (`64fef1c8…`) + modsettings preserved in
  `build/obs037-install-4/pre-install/`. **Variant scope DECIDED: owner accepted the tag
  shipping in all variants (core/extended/dev) as inert data** (review finding #6 closed).
  **Next: owner drives obs 037** — load (next load picks up the new pak), spawn a fresh
  group, verify `IsTagged` full/raw = 1/1 on a fresh spawn (the OBS036 refusal should flip
  now that the name is engine-known; component readback may lag — async sync), save/reload
  re-check (template-borne tag should survive free), and donor-tag additivity (e.g. GUARD
  still present — UNVERIFIED). Preserve captures as obs 037 via `link-log.py 037`. Full
  instructions in `build/obs037-install-4/verification.md` bottom + OBS034-RESUME §5. The
  Option A entry below is the implementation record.
- **OPTION A TAG MINTING — implementation record (commit `edb9e68`; INSTALLED as install-4,
  see top entry; live obs 037 pending)**. The owner-approved Option A design was applied and
  committed as `edb9e68`: new `tools/gen_spawn_tag.py` (in-place idempotent patcher — never runs
  `gen_teams.py`, which re-rolls) minted the `CHAOS_Spawn` tag: Tags resource
  `Public/ChaosReinforcements/Tags/7dbec34c-6623-5560-9064-d31f69aeb3e3.lsx` (frozen UUID =
  the OBS034/035/036 probe candidate), the tag UUID added to all **1958/1958** ChaosTeams +
  **40/40** ChaosDressed root templates (pure insertions, byte-exact CRLF preserved), 2 loca
  entries ("Chaos Spawn" + description) above the generated-block marker, and the
  `pack_mod.sh` conversion glob patched to cover `*/Tags/*.lsx` (the landmine below is now
  FIXED). Both generators (`gen_teams.py`, `gen_look_templates.py`) now emit the same node on
  future regens (single source of truth: `gen_spawn_tag.tag_block_lines`). **Independent
  review (no-blocker, 6 findings) addressed:** helper line-ending convention fixed (unterminated
  lines; callers add their own eol — kills the 9-blank-lines-per-template regen bug), validation
  now runs BEFORE any write and asserts UUID occurrence count == template count (catches
  double-tagging), merge branch is first-match-only, and **pre-existing bug fixed:
  `gen_teams.py` `LOCA_BEGIN` carried a leading tab the shipped .xml marker lacks, so any
  regen's `find()` missed and the fallback appended a DUPLICATE generated loca block
  (duplicate contentuids) — constant corrected, simulated regen now reproduces the real file
  byte-identically (242/242 unique contentuids)**. New fixtures cover mixed line endings +
  self-closing `<node/>` lines. Gates all green after the fixes: `gen_spawn_tag.py --check`
  exit 0 ("already fully minted", 1958+40 validated), pytest **123 passed / 1 skipped / 26
  subtests** (18 in test_gen_spawn_tag.py), 31 PASS gate lines + `GATE_SUITE_DONE fail=0`
  (30 sims incl. tag probes 82/82 + 60/60, lint 24 files 0 errors), content audit PASS 0
  findings, rewritten patcher reproduces both masters byte-identically from HEAD, both
  generator emission paths verified clean (no blank lines, tag exactly once). Divine
  round-trips from the pre-fix verification still apply (working-tree bytes unchanged:
  Tags lsx↔lsf stable, ChaosTeams.lsf 1958/1958 tagged, loca 23,332 bytes with both handles).
  **Owner decisions RESOLVED 2026-12-30:** (1) install approved + DONE as install-4 (see top
  entry); (2) **variant scope: all-variants inert data ACCEPTED** (review finding #6 closed);
  (3) optional: patch probe v2's RESULT `known-set` summary line (immediate-readback false
  negative) — still open. Details: `docs/tag-minting-research.md`
  (implementation-status section), `docs/OBS034-RESUME.md` §5. The OBS036 entry below remains
  the live-evidence record.
- **TAG MINTING RESEARCH DONE — design proposal awaits owner decision (2026-12-30, branch
  `feat/visual-chain-audit`; read-only research, nothing built/installed).** Found the
  minting channel: **`Public/<Layer>/Tags/<uuid>.lsf`** — one resource per tag (region/node
  id="Tags") with `Name` (FixedString) + `UUID` (guid) + Description + DisplayName/
  DisplayDescription (loca handles) + Icon + Categories (Code/Dialog/Story/DialogHidden) +
  optional Properties. The full `IsTagged` form is `Name"_"UUID`; template Tags nodes use
  `type="guid"`; components store raw UUIDs. Vanilla counts: Shared 539 / SharedDev 95 /
  Gustav 94 / GustavDev 303 tags. Stats do not define tags. **Pipeline landmine found:
  `pack_mod.sh` auto-converts only `*/RootTemplates/*.lsx` — a staged `Tags/*.lsx` would not
  be converted and would load as nothing; any design must patch that glob or ship
  pre-converted .lsf.** Loca handles come from our `ChaosReinforcements.xml` → convert-loca
  pipeline. Proposal (`docs/tag-minting-research.md`): **Option A (recommended) — mint a
  `CHAOS_Spawn` Tags resource (frozen UUID `7dbec34c-…`, the probe candidate) + add its UUID
  to CHAOST root-template Tags nodes via `gen_teams.py`** (creation-time tagging; IsTagged
  0/1 both forms; save/reload free) vs Option B (runtime SetTag with the minted name;
  async-sync caveats). Both need the pack-script conversion patch, loca entries, variant
  curation, and a live obs 037 verification (incl. save/reload). GOTCHAS updated with the
  channel + conversion landmine. **Next: owner decision — approve Option A design work
  (build/install still separate approvals), Option B, both, or hold.** The OBS036 entry
  below remains the live-evidence record.
- **OBS036 LIVE: TAG CHANNEL FULLY CHARACTERIZED — `SetTag` EXISTS (2-param), KNOWN NAMES
  ACCEPTED, UNKNOWN NAMES REFUSED, COMPONENT SYNCS ASYNC; CONTENT-MINTING IS THE PRODUCTION
  ROUTE (2026-12-30, branch `feat/visual-chain-audit`; installed Extended `64fef1c8…`
  install-3; owner-driven session; no production change, no save/reload, no push/PR/release).**
  Probe v2 ran clean on a living registered out-of-combat **Tiefling Cleric [L6]**
  (`d830092d-…`) from a fresh forced group (Tiefling Hunter [L9], Paladin [L7], Cleric [L6]);
  spawn log `records=26 warnings=0 statReadErrors=0` (`0734878` still clean). Controls all as
  designed: own component tag → IsTagged=1; GUARD full/raw=1/1 present (not selected); AVATAR
  full/raw=0/0 absent (selected). **H3 dead:** 1-arg/3-arg `SetTag` error explicitly ("No
  function named 'SetTag' exists that can be called with N parameters.") while every 2-arg
  call executes → a 2-param overload exists. **H1 confirmed for unknown names, refined:** the
  `CHAOS_Spawn_7dbec34c-…` candidate was refused (IsTagged nil at every phase, component never
  gained it even at +2s), while engine-known **AVATAR was accepted — IsTagged flipped 0→1
  IMMEDIATELY** (full and raw). **NEW: the TagComponent syncs ASYNCHRONOUSLY from the Osiris
  tag DB** — the component gained the AVATAR raw UUID only between the immediate readback and
  +500ms (scan 10→11, shape=raw; storage normalizes to raw UUID even when the full NAME_GUID
  form was written), and ClearTag removed it by +2s with the same lag. **Immediate component
  readbacks are unreliable witnesses for tag writes** — use delayed readbacks or IsTagged.
  Safety design proven live: `knownTouched` skipped the initial known clears (tag not yet
  observed), the +500ms watcher caught the late-landing tag, the bounded retry cleared it,
  final `known-clear=CLEARED`, no residual, no WARNING. Caveat: the RESULT line's
  `known-set=no` is computed from immediate readbacks only (conservative false negative; the
  full report shows the known write took async and was cleaned up) — an optional summary-line
  patch needs its own build/install approval. **Production implication:** runtime `Osi.SetTag`
  CAN be the ownership-tag mechanism but ONLY for engine-known names → **mint the tag in
  content first** (GUARD/AVATAR `NAME_UUID` shape suggests content-defined names+UUIDs; which
  content channel defines tag names = open research question, separate approval); any
  tag-based logic must tolerate the async component sync. `IsTagged` semantics re-confirmed:
  nil=unknown name, 0=known-absent, 1=present; full+raw forms both work. Captures (gitignored
  `docs/disposable-text/`): `036-tag-probe2-report.txt`, `036-spawn-log.txt`,
  `036-mod-log.log`, `036-client-log.log`, `036-analysis.md`; section `# 036` in
  `observations_playing.md`; `link-log.py --check` 0 problems; GOTCHAS tag entry rewritten
  with the proven semantics. **Next (owner decision):** research how vanilla content defines
  tag names (GUARD/AVATAR) to design a content-minted `CHAOS_Spawn` tag — design + regressions
  + separate install approval; optionally patch the v2 RESULT summary line. The entries below
  remain the install-3 record and the OBS035 live-evidence record; their "obs 036 pending"
  status lines are superseded by this entry.
- **OBS035 LIVE: `0734878` VERIFIED; TAG PROBE `set=no` — SERVER `SetTag` NO-OP ON UNKNOWN TAG;
  DISCRIMINATING PROBE v2 INSTALLED (install-3); OBS 036 LIVE RUN PENDING (2026-12-30, branch
  `feat/visual-chain-audit`; installed Extended `da6c4b82…`; owner-driven session; no production
  change, no save/reload, no push/PR/release).** Forced Humanoid tier-2 group spawned four living
  members (barb_brute_L9, paladin_L9 "Dwarf Paladin [L9]", ranger_L6, druid_healer_L7
  "Dwarf Druid [L7]"); overrides cleared. **`0734878` live PASS:** `!chaos_log` summary
  `records=26 … warnings=0 statReadErrors=0`, 5× `NOT_APPLICABLE:character-stat`, zero `Boosts`
  native warnings (old pak: ten per run). Mod log confirms the extended stamp live
  ("nemesis: ambush gate: dev-only build (variant extended)"). **`bd841a2` live result
  `set=no`, `clear=CLEARED` (trivial):** target `fc977d75…` (Dwarf Druid [L7]), living,
  registered, non-host, combat=0 at every phase. `Osi.SetTag(guid, candidate)` executed with no
  Lua error but the `TagComponent` was identical at four readbacks (post-set immediate,
  post-clear immediate, +500ms, +2s): same 12 raw-UUID tags, candidate absent. `IsTagged` nil
  (not 0) for the candidate in both full and raw forms at every phase. This rules out
  combat/context and async settle lag — the two escape hatches from the inconclusive raw
  client-console test. Working `IsTagged` semantics (with OBS034 controls): **nil = unknown tag
  name, 0 = known-absent, 1 = present**. Leading hypothesis H1: tags must be defined in content;
  runtime `SetTag` cannot mint unknown names (→ production ownership tag would need content
  minting, e.g. `Tags` on our CHAOST root templates). Alternatives H2 store-split (weakened:
  `IsTagged` also stayed nil) and H3 silent no-op (`Osi.SetTag` absent; vendored API warns any
  `Osi` key returns an object, resolution at call time by arity). **Probe v2 (`!chaos_tagprobe2`,
  commit `e5483bc`, INSTALLED in install-3):** owner approved the design; implemented with all v1 gates plus
  same-actor `IsTagged` controls (own component tag + engine-proven GUARD/AVATAR names, dynamic
  per-target selection, truncation guard), `SetTag` arity discrimination aimed only at the
  nonexistent GUID `00000000-…`, unknown-candidate repeat write, and a known-valid-absent tag
  write (GUARD preferred over AVATAR; full then raw form, bounded) with component readback —
  known-tag ClearTag only when the write was observed to take, so pre-existing content tags are
  never removed. Offline: sim **82/82** (H1/H2/H3 worlds, fault injection, truncation world,
  3 mutation regressions), all **30/30** sims, pytest **104/1 skipped/26 subtests**, lint
  **24/0**. Independent read-only review: **no install-blocker**, 9 findings addressed (review
  record `build/obs035-tagprobe2/review.md`; gates `build/obs035-tagprobe2/`). **Install-3 DONE
  (owner-approved, BG3 closed, source `e5483bc`):** strict Extended pak **850,039 bytes /
  `64fef1c84d7e372d0fcd644ab0fe876323c47c2318177c934ef0fc786f602319`**, 48 files
  (+TagProbe2.lua); built = installed byte-identical; modsettings unchanged; variant gate
  2,144 rows / 0 missing / 0 stale / fresh; strict build + extracted audits 0 findings;
  treasure 0/0; delta exactly BootstrapServer.lua (+1 require) + added TagProbe2.lua; .lsf
  round-trips identical; previous pak `da6c4b82…` preserved in
  `build/obs036-install-3/pre-install/`; record `build/obs036-install-3/verification.md`.
  **Next: owner starts/loads BG3, spawns a fresh group (`!chaos_force spawn on` / type
  Humanoid / tier 2, then off), runs `!chaos_log`, picks a living registered non-host GUID,
  runs `!chaos_tagprobe2 <guid>` as obs 036, and preserves `Chaos_tag_probe2.txt` + mod/spawn
  logs before any second run.** Reading the result: known-set=yes +
  unknown-set=no → H1 confirmed (production tag must be content-minted, e.g. `Tags` on CHAOST
  root templates — separate approval); known-set=no + arity errors → H3; IsTagged=1 but
  component absent → H2. Any final RESIDUAL fires a loud mod-log WARNING; residual bound is one
  engine-known tag on a disposable _Temporary spawn until despawn. Full v2 command reference:
  `docs/console-commands.md` §3.21.
  Decision tree honored: `set=no` → evidence preserved, diagnosis only, no production change,
  no raw client-write retry. Captures (gitignored `docs/disposable-text/`): `035-tag-probe-report.txt`,
  `035-spawn-log.txt`, `035-mod-log.log`, `035-client-log.log`, `035-analysis.md`; section
  `# 035` in `observations_playing.md`; `link-log.py --check` 0 problems. GOTCHAS tag + Boosts
  entries updated. The two entries below remain the install record and the OBS034 live-evidence
  record; their "live proof pending" status lines are superseded by this entry.
- **OBS034 INSTALL-2 DONE — `0734878` + `bd841a2` NOW INSTALLED IN EXTENDED; LIVE OBS 035 PENDING
  (2026-12-30, branch `feat/visual-chain-audit`; source `21c8ac1`; owner-approved strict install
  with BG3 closed; no save/reload, Dev swap, push, PR, merge, or release).** Fresh offline gates at
  HEAD all green (29/29 sims incl. tag probe 60/60, identity log 72/72 + exporters 10/10; pytest
  104 passed / 1 skipped / 26 subtests; lint 23 files / 0 errors; /tmp venv was wiped and
  recreated). `AUDIT_STRICT=1 ./tools/pak-switch.sh extended` exited 0; variant gate 2,144 rows /
  0 missing / 0 stale / manifest fresh (same two known category notes); strict build + extracted
  audits 0 findings; staged treasure 0 errors / 0 warnings (13 files / 601 entries / 82 tables /
  636 refs). New installed pak: **842,660 bytes /
  `da6c4b827889aa14c3fdeab5baf9f7378c24636c486de448a2e179b8db872096`**, 47 files (was 46;
  +TagProbe.lua); built = installed byte-identical; modsettings unchanged (`a7fecf7e…`); only
  Extended present. Old-vs-new delta is exactly `BootstrapServer.lua` (+1 require),
  `IdentityLog.lua` (`0734878`), + added `Server/TagProbe.lua` (`bd841a2`); the three `.lsf`
  containers round-trip byte-identical. Previous pak (838,222 / `e4d7a816…`) + modsettings
  preserved in `build/obs034-install-2/pre-install/`; full record:
  `build/obs034-install-2/verification.md`; resume guide updated (`docs/OBS034-RESUME.md`).
  **Next (owner drives BG3):** start/load, force a fresh Humanoid tier-2 group
  (`!chaos_force spawn on` / `!chaos_force type Humanoid` / `!chaos_force tier 2`, wait for the
  group, then `!chaos_force off`; if none arrives capture `!chaos_status`), run `!chaos_log`,
  pick a currently living registered non-host GUID, run `!chaos_tagprobe <guid>`, wait ~3 s, and
  preserve `Script Extender/Chaos_tag_probe.txt` + mod/spawn logs BEFORE any second probe
  (fixed report filename is overwritten). Re-run `!chaos_log`: old `Boosts` warnings gone,
  `NOT_APPLICABLE:character-stat` present, normal `statReadErrors=0` (investigate any nonzero).
  Capture as obs 035 via `link-log.py`. Only `set=yes` + final `clear=CLEARED` with component
  readbacks agreeing opens a production `CHAOS_TAG` change design (separate approval);
  `no`/`unknown`/`RESIDUAL`/`UNKNOWN` = preserve and diagnose, no production change, no raw
  client-write retry. The entry below remains the live-evidence record; its "NOT INSTALLED /
  awaits fresh install approval" status lines are superseded by this entry.
- **OBS034 IDENTITY + ENUMERATION LIVE PASS; `CHAOS_Spawn` BROKEN; TWO LOCAL FIXES AWAIT FRESH INSTALL APPROVAL
  (2026-12-30, branch `feat/visual-chain-audit`; code through `bd841a2`; self-contained resume:
  **`docs/OBS034-RESUME.md`**; no save/reload, Dev swap, push, PR, merge, release, or new pak
  install during this handover).** Installed Extended was re-hashed at the checkpoint:
  **838,222 bytes / `e4d7a816d75f6dc6ffb252d2fe3a14bb5a574c008e22d9f684dbf99df61c97b6`**,
  only `ChaosReinforcements-Extended.pak` present; modsettings remained
  `a7fecf7eebd4ee5750a149cb6c4f426e58d92484bb6c97bbf8005310059ef7c6`. It contains `3f1ed93` +
  `1734a16` + `e0fd58f`, but **predates local `0734878` and `bd841a2`**. Install verification:
  `build/identity-live-install/verification.md` (strict switch/audits/treasure/variant gate PASS;
  46 files; previous state preserved).
  **Live server evidence:** `!chaos_identityprobe 30` proved all requested enumeration/handle/
  epoch APIs are functions; ServerCharacter scanned 1,521 with 0 errors and around-position 75
  with 0 errors, all handle→GUID routes succeeding; UUID-map hit its intentional 5,000 cap.
  A forced out-of-combat Humanoid tier-2 group produced nine Half-Orcs and raised the global scan
  to 1,530 (+9). `!chaos_log` found all nine through each of registry/wild-groups/wild-group-
  ledger/gear-ledger/name-ledger, with live entity/HP/level/guard/hardcore/honour/gear reads
  (guard 1/1, hardcore 0/0, honour 0/0). Its 31 records = nine living + 21 old unavailable + one
  dead corpse. This is a registry/ledger union, **not** a world iterator; host `ChaosUL_*` empty
  scans were inconclusive because the backend was modvar. Evidence: `docs/disposable-text/034-*`.
  **Wild leader `cd522909…` initially passed `3f1ed93`:** live + name-ledger read
  `Rokka the Nine-Fingered [L9]`, stable through +60s. Fresh wave leader and save/reload restore
  remain open.
  **Tag channel is a proven live defect; the exact write-fix remains unproven:** every
  registry-positive `IsTagged(..., "CHAOS_Spawn")` was nil; the historical paladin's real `TagComponent` had 13
  UUID tags but no `CHAOS_Spawn`. Two-argument `IsTagged` is valid; three arguments fail. A known
  vanilla GUARD tag returned 1 in full `NAME_GUID` and raw-UUID forms, and valid negatives return
  0. Thus the current non-GUID production tag is not a usable persistent engine tag. A raw
  client-console GUID-candidate `SetTag` had no effect but is **inconclusive** (client VM;
  combat/context not isolated); do not retry it or infer combat causation.
  **Local, NOT installed `0734878`:** removes invalid character-stat `entry.Boosts` reads, emits
  `NOT_APPLICABLE:character-stat`, adds `statReadErrors`; fixed 72/72 + exporters 10/10, preserved
  pre-fix fails five intended checks. **Local, NOT installed `bd841a2`:** adds mutating registered-
  server `!chaos_tagprobe <guid>` → `Script Extender/Chaos_tag_probe.txt`, hardcoded candidate
  `CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3`; living/registered/non-host gate, report
  before write, raw/full/mixed component readback, synchronous ClearTag before timers, +500ms/+2s
  checks and one bounded retry. Offline: 60/60, 29/29 sims, 104 pytest/1 skipped/26 subtests,
  lint 23/0; review2 found no install blockers. Candidate namespace is not approved/frozen.
  **Next:** obtain fresh explicit closed-game approval before any strict Extended build/install;
  then spawn a fresh production group, clear force overrides, select a current living registered
  non-host GUID from `!chaos_log`, run `!chaos_tagprobe <guid>`, wait ~3s, and preserve the fixed
  report + mod/spawn logs. Rerun `!chaos_log` to confirm old `Boosts` warnings are gone,
  `NOT_APPLICABLE:character-stat` appears, and normal `statReadErrors=0`. Only `set=yes` +
  `clear=CLEARED` with component agreement permits designing a production tag change (separate
  approval); `no`/`unknown`/`RESIDUAL` means preserve and diagnose, no production change or raw
  client retry. Full metadata/UI/nearby or automatic despawn remains deferred. Older OBS033
  Honour, cambion, nemesis, UCL/HP, visual, curation, and generator items remain open; exact
  priorities, commands, evidence map, and safety rules are in `docs/OBS034-RESUME.md`.
- **OBS033 WAVE + WILD NAMING PASS + LEADER FIX INSTALLED — HONOUR STATUS + FRESH LEADER ACCEPTANCE OPEN
  (2026-12-30, branch `feat/visual-chain-audit`; owner-driven read-only game session; no save,
  push, PR, or release).** Forced production waves captured in
  `docs/disposable-text/033-native-level-display-suffix-live-test.log` and a later `033-2` capture:
  **22/22 `!chaos_kit` name/level pairs match** (11 beasts L1/L2 + 11 humanoids L11), with no
  `[L?]` or duplicated kit suffix. `!chaos_root` = **1,958 CHAOST among 34,090**, REGISTERED;
  total roots are context-dependent, and the installed template round-trips are unchanged.
  `033-3-native-level-display-suffix-live-test.log` then captured **two production wild Beast
  groups** (12 + 7 mobs): all **19 unique member namefixes** have `[L<n>]` suffixes (17 L1 / one
  L2 / one L3), and both wild kit readbacks independently match `Hyena [L1]` at level 1. Independent verifier:
  **19/19**, `build/obs033-wild/verification.txt`. Coverage is now waves + wild members; nemesis,
  save/reload, wild leader restore, and the level-read failure path remain untested.
  **Leader bug found:** three wave villain names (Ygrul, Moloth, Nurv) and two wild leaders
  (Slizzik the Iron-Fanged → Hyena; Slizzik the Unmourned → Spider Phase) were overwritten by
  older ordinary namefix callbacks. Local commit **`3f1ed93`** adds cancellation tokens; preserved
  pre-fix source fails exactly two intended checks (**37/39**), fixed source passes **39/39**,
  all **26/26 sims**, **104 pytest / 1 skipped / 26 subtests**, and Lua lint. **Install status
  superseded by the top entry:** `3f1ed93` is now in installed Extended `e4d7a816…`; the earlier
  `f4692948…` pak had `Flavor.lua` byte-identical to `3f1ed93^`, so the new wild overwrites were
  pre-fix reproductions, not a failed fix test. Initial wild leader acceptance is recorded in the
  top OBS034 entry; fresh wave leader acceptance and save/reload restoration remain open.
  The wild source order (`Wild.lua:477` arms namefix, `:844` renames the leader) matches the
  regression. **Honour HP explained in the earlier session:** it reads
  Honour/STATUS_HARD; packed `HEALTHBOOST_HARDCORE` = 15% + 1d20 and `CHAOS_HONOUR_BOOST` =
  15% + 2d20. All **11/11** beast MaxHP readings fit the independent **base × 1.30 + 3d20**
  envelope. In `033-3`, one hyena instead reads exactly native **12 HP / 11-13-12 abilities** and
  the other **18 HP / +2 abilities**, consistent with the logged leader `CHAOS_VIT_3` +
  `CHAOS_STAT_2`; this is consistent with an unboosted native/leader-buff control, not Honour
  proof. Explicit `!chaos_kit <guid>` does not log its target, and no raw status answers were
  pasted, so same-GUID Honour statuses remain open. Spawn-log `hp` is native DB/Vitality used by
  cost/threat, not final boosted MaxHP; `effective_cost` does not read final HP. Keep `[L<n>]` as
  native level—random Honour HP is not an effective level. Whether expected Honour HP should feed
  threat/budget is a separate owner decision. `mob_hp_ranges.py` also leaves **362 untagged** monsters without boost
  columns and needs repair before calibration. Full analysis/probe:
  `docs/disposable-text/033-analysis.md`; model check:
  `build/obs033-leader-race/hp-model-check.txt`; wild verification:
  `build/obs033-wild/verification.txt`. **Next:** no more forced spawning while the owner is in
  combat—clear overrides with `!chaos_force off`, run read-only `!chaos_diff`, and paste raw
  same-GUID status/HP/level answers (plus the kit command GUID) for an existing actor. On the now-
  installed `e4d7a816…`, use `!chaos_log` for same-GUID evidence and check a fresh wave leader
  and production cambion; initial wild leader acceptance is now recorded in the top entry. Do
  not rebuild/swap while the game is open; save/reload and Dev remain separate approvals.
- **NATIVE-LEVEL DISPLAY SUFFIX + OBS032 CAMBION FIX — EXTENDED INSTALLED; LIVE TEST OPEN
  (2026-12-30, branch `feat/visual-chain-audit`; owner-approved strict build/install completed;
  owner-driven wave pass captured; no save, push, PR, or release).** Owner-selected behavior:
  append the actor's post-spawn `Osi.GetLevel` to the existing runtime display name, e.g.
  `Minotaur [L1]`.
  This is **not** a native-level-panel change, a stat/HP/AC/progressions change, or an
  encounter/budget-level mapping. `Common.lua` now has `NativeLevelBase` / `NativeLevelName`;
  `Flavor.lua` applies the helper in `FlavorNameFix` (the shared wave/wild/nemesis member
  path) and `renameViaStory` (wave/wild leaders), recomputing inside the existing retry
  ladder. In `FlavorNameFix`, a failed or unsettled read never invents `[L?]`: nonblank
  existing text is preserved and a later retry can add the suffix; the shared helper itself
  returns the original text on failure. `SweepSpawnNames` and `RestoreLeaderNames` migrate old
  ledger entries, replace stale suffixes without stacking them, and leave distinct leader
  names alone. `Osi.SetLevel` remains forbidden. Verification: preserved pre-fix Common +
  Flavor fail **18 intended checks (17/35)**; fixed real files pass **35/35** in
  `tools/sim_native_level_names.py`, including production call-site checks, leader/save
  restore, idempotence, and a forbidden-`SetLevel` stub. Full suite: **26/26 sims**, **104
  pytest passed / 1 skipped / 26 subtests**, **20 Lua files / 0 syntax errors**, `git diff
  --check` clean. Offline artifacts: `build/obs033-native-level-names/` (`prefix.log`,
  `fixed.log`, `sims.log`, `pytest.log`, `lint.log`). **Install evidence (2026-12-30):**
  owner approved testing with BG3 closed; two process checks confirmed it stayed closed.
  Previous Extended **823,258 / `c169f24836d041e21825090e1e25f58ef4993cd8b7e105d0098a47b6845d64be`**
  and modsettings `a7fecf7e…` are preserved in `build/obs033-native-level-live/pre-install/`.
  A strict candidate (**824,923 / `cb622132c194baca5e59a5afebf2d75ca4c69e20e75ff90969424c97c143223f`**)
  passed build/extracted audits and staged treasure 0/0. `AUDIT_STRICT=1 tools/pak-switch.sh extended`
  then installed **824,667 bytes / `f4692948468b1e9a3bafa3c3215baec5faed9336299a1cd12dd2474dd3e8a63c`**,
  byte-matching its build output; only Extended is present and modsettings is byte-identical.
  Installed extraction has 44 files; the only non-LSF delta from the old pak is the intended
  `Common.lua` + `Flavor.lua` + cambion `Equip.lua`, all workspace-identical. All three
  installed LSF→LSX round-trips match old and candidate content; installed strict audit has
  0 findings, staged treasure 0/0, and the 2,144-row variant gate is fresh with 0 missing/stale.
  Reports/logs: `build/obs033-native-level-live/`. **Live update:** forced-wave results and the
  local leader fix are recorded in the OBS033 analysis entry above. Continue the targeted
  wild-Beast/HP probe in `docs/disposable-text/033-analysis.md`; `3f1ed93` is now installed per the
  top entry; initial wild leader acceptance is recorded there, while fresh wave leader checks
  remain open. Extended intentionally disables nemesis; save/reload and Dev remain separate
  approvals.
- **OBS032 CAMBION CLOTHING LOOKUP FIX — INCLUDED IN OBS033 EXTENDED; PRODUCTION VISUAL VERIFICATION OPEN
  (code 2026-12-29; installed with OBS033 on 2026-12-30, branch `feat/visual-chain-audit`;
  owner-driven wave pass captured but no production cambion yet; no save/push/PR/release).**
  Existing production logs prove the lookup miss:
  cambions return `Osi.GetRace = "Fiend"`, so `CLOTHED_RACES.Cambion` never matched and
  `EquipMob` logged `LOOK-SKIPPED Fiend` before the old `ARM_*` item fallback (obs027-5:
  WildMagic males received Splint/Plate; obs016: PlanarAlly took the same skip path).
  `creatureOutfit(raceStr, entry)` now recognizes the exact cambion/archcambion template
  family from the selected DB entry's id/name, and the real call site passes `entry`.
  **No global `Fiend` clothing mapping**: Imp and Orthon remain negative controls. The owner's
  TUT_ reference is also identified: `S_TUT_Helm_BackUpCambion_001/002` are level instances of
  `Cambion_Male` (`db4e657f-…`), with instance CVRIDs `9f030a69-…` / `80355d4a-…`, level 4,
  and `TUT_BackupCambion_Trident` = trident + scale-mail body. A raw parent-root spawn is not
  an equivalent control; this does not close `BASE_Cambion_Male`'s separate index gap or prove
  the beta's exact root. Verification: preserved pre-fix `Equip.lua` fails exactly **20
  intended checks (779/799)**; fixed source passes **799/799 `sim_pack_pick`**, all **25/25
  sims**, **104 pytest passed / 1 skipped / 26 subtests**, and Lua lint **20 files / 0 errors**.
  Full-path tests prove one outfit pack + zero `ARM_*` fallback for BASE and WildMagic males;
  Imp/Orthon stay unmapped. Logs: `build/obs032-prefix-pack.log`, `obs032-mutation-pack.log`,
  `obs032-fixed-pack.log`, `obs032-sims.log`, `obs032-pytest.log`. Separate pre-existing caveat:
  `check_equip_gate.py` still expects two Wild.lua prof-gate strings but HEAD and worktree both
  have one after the wild-budget refactor; its logic census/spot checks pass and this diff
  touches neither file. **Next:** in the OBS033 live pass, capture a production-`EquipMob`
  cambion with exact root readback, gear/AC and front/back screenshots; raw
  `CreateAtObject` alone bypasses the fixed path. Do not save during equipment mutation or mark
  any root `live-naked` until the exact spawned root and rendered result are captured.
- **EXPANDED VISUAL INDEX IS NOW THE AUDIT DEFAULT — 130 BANKS / 7 LAYERS; REVIEW 107 → 50 (2026-12-29, branch `feat/visual-chain-audit`, code checkpoints `1ba24a7` + hardening `3e9de63`; owner-approved extraction/conversion only, no pak/install/BG3/save/push/PR/release).** `tools/expand_visual_index.py` + `tools/test_expand_visual_index.py` build `build/visual-index-expansion/current/` from approved current-vanilla extracts; `tools/visual_chain_audit.py` defaults to it. Extraction matched inventory exactly (Gustav 381/381, GustavX 258/258, Engine 5/5; Shared already 2,545/2,545). Canonical and no-op resume builds produced byte-identical 13 root/visual LSX files + manifest and reused 130/130 strong-sidecar conversions. Final default audit: **2,469 rows = unique roots; 50 review = 6 index-gap + 42 composition-review + 2 confirmed-visual**, classes 2,419 ordinary / 39 equipment-race / 6 unresolved / 5 VisualTemplate-only; `--check` PASS, `--strict` exit 1 expected. Explicit legacy root still gives 107 review (63 gap + 42 composition + 2 confirmed), so expansion resolved 57 gaps without hiding composition candidates. Only direct `CharacterVisualBank` Resources count; EquipmentRaces mappings stay in composition review even with a bank entry or live-dressed delivery (generic Human/Dwarf bodies are Head-only + ShowEquipmentVisuals=False). Remaining gaps: `BASE_Unique_Snake`, `BASE_Cambion_Male`, `Dwarves_Male_Duergar_StoneGuard_Melee`, `Githyanki_Female_Gish_Strong`, `Gnomes_Male_Regular_Guard_Ranger`, `DarkVine_Tentacle_Giant`; their IDs also occur as portrait/icons, not proof of body-bank definitions. Verification: 17 builder + 29 auditor fixtures, full suite **104 passed / 1 skipped / 26 subtests**, real-default smoke 29/29, four report files deterministic, lint_lua 20/0. Independent review rounds led to fail-closed empty builds, exact Divine-shape tests, strong resume hashes + lock, atomic publication, full-XML conflict signatures, and label/layer warnings. **Next:** curate the 50 rows into `tools/visual_evidence.txt`; investigate the six residual gaps only with new evidence or separately approved scope; direct no-`EquipMob` Human/Dwarf controls still need exact approval. Other P1/P2 work unchanged.
- **OBS031-4/031-5 NATURAL ALIAS MECHANICAL PASS — EXACT ROOTS/STATUSES RESOLVED; COMBAT DISCOVERY + VISUAL CONTROLS OPEN (2026-12-29, branch `fix/neutral-clothing-aliases`; local evidence/docs only, no build/install/save/restore/push/PR/release/production promotion).** Chance-only setup read back `spawn=on`; natural neutral group 1 spawned **10 Humanoids, budget 31/31**. Startup loaded **13** dress mappings and `!chaos_root` reported **1,958 CHAOST among 34,080 — REGISTERED**. All three new aliases fired their intended Duergar/Elves/Halflings pack routes; raw readback for those actors and the pre-existing Human control proves entity/Osiris level 1, **`CHAOS_HONOUR_BOOST=0`, guard `1`, hardcore `0`**, with mod-log verify `1/1` / `0/0`. Exact roots: Human `7201328a-…` = `Humans_Female_Zhentarim_Ranger`; Elf `bdf4f7c8-…` = `Elves_Female_High_Guard_Caster`; Dwarf `9d69a887-…` = `Dwarves_Male_Hill_FlamingFist_Ranger`; Halfling `cc99709f-…` = `Halflings_Male_Zhentarim_Caster`. Six individually reviewed screenshots show Elf/Halfling **clothed despite empty Breast/Underwear/Boots**, Dwarf **naked** with a real heavy crossbow, and Human **naked** with a real hand crossbow **and leather Breast**; all panels say Humanoid. Verbatim console `031-4-console.txt` = **3,746 / `d8b3e57e…`**; independent verifiers passed **101/101** log/screenshot and **91/91** console/template checks. **Human is the key visual anomaly:** his exact root directly declares native `EQP_Longbow_Leather`; its `ARM_Leather_Body` root exactly matches his equipped leather, while the mod weapon table supplies only weapons and matches his hand crossbow. This ties item sources but does not prove native-pack timing/composition. Elf/Halfling have ordinary Body/Footwear visual resources and no native pack; Dwarf has the generic male-dwarf equipment-race visual and no pack; Human has the generic female-human visual **plus** the native pack. Full review `docs/disposable-text/031-4-review.md`; captures `031-4-tiefling.log` **25,484 / `56bbb94f…`**, exact prefix of `031-5-tiefling.log` **29,579 / `0234363f…`**. Installed Extended remains **823,258 / `c169f248…`**, unchanged. **Next:** owner-approved direct temporary spawn of the exact Human root with **no `EquipMob`/pack/faction/status/save**, then gear + screenshots and explicit temporary cleanup; repeat Dwarf if useful. Direct clothed implicates immediate production equip interference; direct naked implicates dynamic spawn/generic-visual composition itself. Real combat-discovery `enemy: … type Humanoid` lines also remain pending because this neutral group has none. Other P1/P2 work is unchanged.
- **OBS031 ALIAS EXTENDED INSTALLED — 88/88 CHECKS; NATURAL-ROLL IN-GAME TEST NEXT (2026-12-29, branch `fix/neutral-clothing-aliases`; owner-approved build+install only, no save/restore/push/PR/release/production promotion).** Owner confirmed BG3 closed at 23:03:25+01:00; final pre-swap log SHA256 stayed unchanged across the last 6-second wait. Backup `build/obs031-alias-install/pre-install-38ab17a/`: old Extended **822,872 / `2b79ef088ad428753446cc65546e021a20de5629954f4344ccc66ce3ab0633cf`**, modsettings `a7fecf7e…`, **392 save-metadata rows**, all preserved/cmp-checked. Preserved strict candidate **823,001 / `a0bcdb4bf2939469fabbd6df6f9e605ad120e1e8f6b695e9aa47c3b4b5057990`**, **70/70**. Installed via `AUDIT_STRICT=1 tools/pak-switch.sh extended`: **823,258 bytes / `c169f24836d041e21825090e1e25f58ef4993cd8b7e105d0098a47b6845d64be`**, byte-matching pak-switch output, **88/88 installed checks**, only Extended present. Exact delta is only `Common.lua` + `Chaos.lua` among non-LSF files (the six alias lines, no legacy removals); all other non-LSF content matches, and binary LSF→LSX attributes match baseline/candidate/workspace at **40/75/1,958**. `LookTemplates.lua` is byte-identical: **23 filters / 13 live mappings**. Variant gate **2,144 fresh / 0 missing / 0 stale**, strict build+extracted audits **0 findings**, staged treasure **0/0**, package **44 files**. Modsettings and all **392** save rows are byte-identical; no save/restore. Reports: `build/obs031-alias-install/candidate-verification-38ab17a.md`, `installed-verification-38ab17a.md`; owner test plan `docs/disposable-text/031-alias-install.md`. **Next:** owner starts BG3 with usual Proton/Borderless settings and uses natural neutral rolls only (never `!chaos_force type Humanoid`). Expected `!chaos_root` = **1,958 CHAOST among 34,080**, 13 mappings. For each `Dwarf_GoldHill`/`Elf_HighElf`/`Halfling_Lightfoot`, verify type `Humanoid` not `?`, no Honour boost, guard `1/1` / hardcore `0/0`, expected Duergar/Elves/Halflings pack call + actual slots and screenshots. Empty garment slots or naked native body art may remain independent timing/visual issues; do not use the old parent+CVRID Lightfoot confound as control. Next capture should be `031-4-...` via `link-log.py 031`. Other P1/P2 work is unchanged.
- **OBS031 THREE-ALIAS FIX LOCAL COMMIT `38ab17a` — OFFLINE GREEN; PAK + NATURAL-ROLL IN-GAME TEST PENDING (2026-12-29, branch `fix/neutral-clothing-aliases`; no build/install/save/restore/push/PR/release).** Commit **`38ab17a9f20be06e221aecabdf8216bd001d811f`** maps `Dwarf_GoldHill` → `dwarf`, `Elf_HighElf` → `elf`, and `Halfling_Lightfoot` → `halfling` in `RACE_TO_DONOR`, and adds all three to `HUMANOID_RACES` and `RACE_TO_TYPE=Humanoid`. Existing donor keys preserve `dominantRaceKey` team coherence; pack routes are the current Duergar/Elves/Halflings underwear conventions. No parent/template/CVRID or visual-donor change is included, so this is not yet a naked-body visual fix. Regression proof: updated sims against preserved pre-fix source fail exactly the intended **15 HP/alias + 9 pack-route** checks; fixed tree passes **157/157 `sim_hp_gates` + 748/748 `sim_pack_pick`**, **25/25** sim harnesses, **59 pytest + 9 subtests**, **6/6** generator tests, **20 Lua files / 0 errors**, and obs031 evidence **171/171**. Exact diff `build/obs031-alias-diff.patch`; review `docs/disposable-text/031-alias-fix-review.md`; pre-fix/fixed artifacts `build/obs031-alias-prefix/`, `build/obs031-alias-hp-fixed.txt`, `build/obs031-alias-pack-fixed.txt`, `build/obs031-alias-sims-summary.log`. Installed profile is unchanged: **Extended only 822,872 bytes / `2b79ef088ad428753446cc65546e021a20de5629954f4344ccc66ce3ab0633cf`**, modsettings `a7fecf7e…`. **Next:** after separate build/install approval, use natural neutral rolls only (never `!chaos_force type Humanoid`) and verify all three aliases for type `Humanoid` not `?`, no Honour boost, guard `1/1` / hardcore `0/0`, expected pack call + real slots, and screenshots. The old parent+CVRID Lightfoot confound is not a valid control. Template-level naked-body work and any settled equipment A/B remain separate owner decisions; P1 HP/UCL, missing-guard load repair, nemesis, UCL phase 2 and non-humanoid work are unchanged.
- **OBS031 EXACT NATIVE TEMPLATES + CASTER READBACK COMPLETE; 030-3 VANILLA/ICON CONTROLS CLOSED (2026-12-29, branch `fix/neutral-clothing-aliases`; local evidence/docs only — no production code/pak/install/save/restore/push/PR/release).** Natural neutral group 16 was inspected with `!chaos_gear`, raw entity components and 12 screenshots; independent `python3 build/obs031-verify.py` passed **171/171** checks. Evidence: `docs/disposable-text/031-3-tiefling.log` (**115,074 bytes / `3ff83dab59887166b3e2604d807670e1052588c87162c4aebdb52885368de2ed`**, exact live prefix at analysis), verbatim `031-3-console.txt` (**6,152 / `da2628a7970c04035fe40cac72a286d2d32c38c26d3821c819af00ba677e5243`**), `031-3-review.md`, `031-2-readback.lua`, `screenshots/031-2/manifest.md` + `SHA256SUMS.txt`, and `build/obs031-verify.txt`. Exact roots are now known: Half-Elf caster `0e31d88e-…` = `HalfElves_Male_High_Zhentarim_Caster`; naked Tiefling Ranger `2032e492-…` = `Tieflings_Female_Asmodeus_Zhentarim_Ranger`; naked Dwarf Ranger `d7c250e0-…` = `Dwarves_Female_Hill_Guard_Ranger`; Half-Elf melee `772eb5f4-…`; clothed Elf melee `2057dd33-…`; clothed Gnome ranger `ca7c6b28-…`. All six are genuinely level 1. **Clothing verdict:** the naked Dwarf has a real breastplate equipped but its native visual has `ShowEquipmentVisuals=False` and only a `Head` slot; the naked Tiefling has a sparse `Head/Private Parts/ModestyLeaf/Horns` visual; the Gnome is clothed with empty slots because its body art is baked; the Elf has real hide armor/battleaxe/shield and live MaxHP 24 (matching stats, clearing the apparent panel mismatch). Weapons and some armor land immediately, while garment-role Underwear/Boots remain empty after `LOOK` lines. Therefore do not call all of `EquipMob` a no-op and do not infer nakedness from slots or `LOOK`/`LOOK-SKIPPED`; immediate garment-pack timing is still only a hypothesis, and native visual composition is an independent layer. **Caster verdict:** the exact Half-Elf caster has six non-caster spell prototypes (`Projectile_Jump`, `Target_Shove`, `Shout_Dash_NPC`, `Throw_Throw`, `Target_MainHandAttack`, `Target_Topple`), no actual caster spells, and one `d136c5d9-…` pool at `Level=1 / 2.0 / 2.0`, matching `NPC_Wizard` level 1's two level-1 slots; no level-2+ resource exists. `SpellUUID` was the repeated resource UUID, not identity — use `spell.Id.Prototype`. All eight offline `Tiefling_Caster` candidates share `CommonNPCActions`, no native Equipment, `LevelOverride=-1`, mage archetype and the same AiHint. The earlier level-2-spell report is **not reproduced**; next occurrence needs the actual spell/combat-log name and entity dump, not an HP/panel inference. **New mechanical alias gap:** `Dwarf_GoldHill`, `Elf_HighElf`, and `Halfling_Lightfoot` are absent from `HUMANOID_RACES`, `RACE_TO_TYPE`, and `RACE_TO_DONOR`; Dwarf/Elf logged `LOOK-SKIPPED` and no HP-guard lines, while mapped actors verified guard `1/1` / hardcore `0/0`. Readable unmapped races fail open as `other` and can type `?`; actual Honour-boost application was not read back. **030-3 is also closed:** unmodified vanilla female refugee root/no-pack reproduced the same bare thigh/knee (**9/9**, `030-3-vanilla-refugee-review.md`), so it is donor body-art fidelity, not our override/pack; the same capture live-confirmed old `H2Female` isolation at exactly five actors. No more refugee-leg or Icon screenshots are needed. Installed profile remains **Extended only, 822,872 bytes / `2b79ef088ad428753446cc65546e021a20de5629954f4344ccc66ce3ab0633cf`**, modsettings `a7fecf7e…`; 40 nodes / 23 filters / 13 live mappings / 1,958 CHAOST unchanged. **Next:** add/test the three aliases separately; owner decides whether a settled equipment A/B is still useful (it mutates slots/weapons/AC and needs baseline captures + approval) versus template-level visual donor work. Any deferred-equipment production fix remains unselected. P1 UCL/HP calibration, missing-guard load repair, nemesis investigation, UCL phase 2 and non-humanoid curation/type mixing remain independent and unchanged.
- **OBS030-2 ICON-ONLY PROBE ACCEPTED — PORTRAITS CHANGE WITHOUT BODY/MECHANICS CHANGES (2026-12-29, branch `fix/neutral-clothing-aliases`; installed Extended probe only, no push/PR/release, production promotion or save/restore).** Live capture `docs/disposable-text/030-2-female-clothing-investigation.log` = **10,001 bytes / `a4b7b7cc825504ca7da89963854522630e310efc93934682e56ee8e8105cbce6`**, exact live-log prefix at analysis; `build/obs029-h2-probe/verify_030_icon.py` passed **33/33** stable checks and all six screenshot hashes pass. Observed **1,958 CHAOST among 34,080**, **13** dress mappings and exactly three `H2IconFemale` actors. BARE `58331d79-112a-da90-62f2-4c0170bdf731`, F-REFUGEE-ICON `4438a82e-c7df-02c7-d73e-463813eee7d2` and F-CIVILIAN-ICON `95d93707-c466-4623-95a9-57bc61e87d14` all read **`CHAOST_cleric_L8 / level 8 / Halfling`**; empty default sets/17 slots are expected for direct look. Six front/back captures in `screenshots/030-2/` show the same bodies/L8 panels as the 030-1 CVRID-only controls. BARE keeps its expected male control portrait; the generic refugee female portrait and exact civilian female portrait replace the male/placeholder results, and the owner verdict is **“Portraits looks good btw”**. **No more Icon screenshots are needed.** Installed Extended remains **822,872 bytes / `2b79ef088ad428753446cc65546e021a20de5629954f4344ccc66ce3ab0633cf`**, **112/112** installed checks; 40 nodes / 23 filters / 13 live mappings, CHAOST 1,958 and production content untouched. The old `!chaos_look H2Female` filter was **not re-run** in 030-2; offline isolation review **67/67** is the evidence, not a live isolation pass. **Next:** the Icon probe is closed; any production promotion needs a separate owner decision/build/install. Independent P1 HP/nemesis work remains, plus the separate vanilla female-refugee natural-equipment leg control and neutral `HalfElf_High` production clothing test via natural wild rolls. Evidence: `docs/disposable-text/030-2-icon-acceptance.md`, `screenshots/030-2/manifest.md` + `SHA256SUMS.txt`, and `030-1-visual-review.md`.
- **OBS029 FEMALE CVRID-ONLY EXTENDED INSTALLED — MECHANICS PASS; BODY PAIRS MATCH; PORTRAIT ICON ISSUE ISOLATED (2026-12-29, branch `fix/neutral-clothing-aliases`, source `3aed50a`; no push/PR/release, production promotion or save/restore).** Owner approved build/testing with BG3 closed. Strict preserved candidate: **822,489 bytes / `ece19af2d650d31293862dbf8c37af6811354314ad43fce420926557721ecf50`**, **68/68 checks**; installed via `AUDIT_STRICT=1 tools/pak-switch.sh extended` after two exact-process closed-game checks: **822,489 bytes / `5dfba9cd4b958fea3bb839e27d06504a6692b6c4b1bff71d050aaa4c872709ee`**, **59/59 checks**. Against the previous verified 36-node H2 pak, only `LookTemplates.lua` and `ChaosDressed.lsx` differ among non-LSF files; exactly `CHAOSDRESSED_H2FemaleCvridRefugee` and `...CvridCivilian` were added and all 36 old nodes survived. Independent builds' three binary LSF containers differ bytewise, but every non-LSF file matches and all LSF→LSX round-trips match exactly at **ChaosDressed 38 / ChaosItems 75 / ChaosTeams 1,958**. Strict build/extracted/installed audits 0 findings; staged treasure 0/0; variant gate 2,144 rows, 0 missing/stale. Only Extended is installed. Previous pak **821,784 / `ec86e031…`** and modsettings are backed up at `build/obs029-h2-probe/pre-install-3aed50a/`; modsettings remains **`a7fecf7e…`** and all **390 save metadata rows** are unchanged. Evidence: `female-cvrid-installation-addendum-3aed50a.md`, `female-cvrid-candidate-verification-3aed50a.md`, and `female-cvrid-installed-verification-3aed50a.md` in that build directory. **Obs030 mechanics PASS (37/37):** capture `docs/disposable-text/030-female-clothing-investigation.log` = **12,589 bytes / `47e20070dbe5a472324f34921827e9a3fd24b6e1b60310f61dacae17760183d8`**, exact prefix of the still-appending live log. Observed **1,958 CHAOST among 34,078**, 13 mappings, Extended, and all five H2Female GUIDs/gear blocks. Both new CVRID-only variants read **`CHAOST_cleric_L8 / level 8 / Halfling`**; new F-CIVILIAN-CVRID `027c1a94-6f0b-9863-b2ad-5e5d098e7c50` therefore fixes the effective level/race confound. Old F-CIVILIAN `85322a2b-5d72-c757-aec3-1032ca7c8499` still reads level 1/Lightfoot, reproducing the known-bad control rather than a new regression. Every default set/17 slots is empty as expected for direct look. Full matrix: `docs/disposable-text/030-log-analysis.md`; verifier `build/obs029-h2-probe/verify_030_female.py`. **Obs030-1 visual review:** eight labelled screenshots (original filenames preserved; mapping/hashes in `docs/disposable-text/screenshots/030-1/manifest.md`) show no visible body/outfit difference within old/new refugee or civilian pairs. Refugee retains the same single bare thigh/knee on both parents; civilian retains the same clothed body while mechanics change L1→L8. Both NEW variants show the original male CHAOST portrait; old refugee's dark placeholder was already in 029-2, and old civilian keeps its bald female portrait. Template chains prove portrait Icon is independent of body CVRID: new nodes inherit male `91d0c768-…-(Icon_Halfling_Male)`, old civilian female `8d56822f-…`, old refugee `Portrait_Unknown`. Evidence: `docs/disposable-text/030-1-visual-review.md` and `build/obs029-h2-probe/030-portrait-template-evidence.txt`. **Next:** owner decision on separate Icon-only probes on the original parent—civilian has an exact female donor; refugee needs a curated valid female portrait donor because its only vanilla CVRID carrier inherits `Portrait_Unknown`. Do not use another parent override. Vanilla female-refugee natural-equipment control remains open for the bare leg. No source/pak change made for portraits.
- **OBS029 FEMALE CVRID-ONLY PAIR PREPARED — CODE-ONLY CHECKPOINT (2026-12-29, branch `fix/neutral-clothing-aliases`; at this checkpoint no pak build/install, production promotion, push/PR, release or save/restore; later install recorded above).** Owner approved code only. The existing probe-only `H2Female` ladder now also has `F-REFUGEE-CVRID` → `CHAOSDRESSED_H2FemaleCvridRefugee_ce3e6277-4ef0-5029-8e26-c3cee468d6e4` and `F-CIVILIAN-CVRID` → `CHAOSDRESSED_H2FemaleCvridCivilian_1a0035cd-df84-5059-ad79-b0e06f1a07cd`. Both keep parent **`5cf6b0ec-c576-5a29-8885-eb4f5a9a8834`**, stats **`CHAOST_cleric_L8`**, inherited LevelOverride/VisualTemplate and **no Equipment override**; the two older parent+CVRID variants remain unchanged for comparison. Workspace totals are **22 entries / 38 variants + template nodes / 19 H2 variants / 13 live mappings / 9 probe-only entries / 22 CHAOS_LOOK entries**. `H2Female` is now 4 variants = **5 actors including BARE**; largest filters remain `H2Brute`/`H2Male` at 6. CHAOST stays **1,958**, and production spawn tables, `EquipMob`, AC and `ChaosTeams.lsx` are untouched. Exact-delta review: `build/obs029-h2-probe/female-cvrid-review.md` (**54/54**); saved pre-change generator fails the new tests with the expected **36 != 38 / 17 != 19** (3 failures), while current fixtures pass **5/5**, pytest **58 + 9 subtests**, Lua lint **20 files / 0 errors**, sims **25/25**, and deterministic regeneration is byte-identical. Installed Extended remains **821,784 bytes / `ec86e03192a04e47fd8f9400963b6ba6270599d5f56a0aa6e4200a5b4ff428d3`** and modsettings **`a7fecf7e…`**, both hash-verified unchanged; the two new templates are **not live-tested**. Next needs separate owner approval for build/install, then front/back eye tests plus `!chaos_gear` on old and new female variants. A future install would be expected to report 34,078 total roots (34,076 + 2), still 1,958 CHAOST; that is an expectation, not an observed result. The vanilla female-refugee bare-leg comparison remains open.
- **OBS029 VISUAL VERDICT: PARENT-BODY WINS; H2 INSTALLED — MALE + ROLE PROBES COMPLETE; FEMALE PARENT+CVRID CONFOUNDED (2026-12-29, branch `fix/neutral-clothing-aliases`, local install checkpoint; no production promotion, push or save/restore).** On the probe-only L8 male halfling `CHAOST_fighter_dual_L8` child of `BASE_Halflings_Male_Crowd_Refugee_A`, **EQ-UNDERWEAR showed no visual change from BARE** even though `!chaos_gear` proved default set `EQ_Underwear_Halflings` and real item `8d26d2c9-579a-f363-f438-8d84f6299049` / `Underwear_Halflings_A_78063154-288f-41aa-a99f-e56cbf601129`. **PARENT-BODY rendered fully clothed** with explicit CVRID **`41332b02-4b5a-6d4b-ccc7-d9109ce3b12e`**, inherited VisualTemplate and no Equipment override. BARE/PARENT-BODY empty slots do not prove nakedness; empty weapons are expected because direct `!chaos_look` bypasses `EquipMob`. `!chaos_root` reported **1958 among 34059**, the existing 13 dress mappings loaded, and `!chaos_gear` now has live verification. Evidence: `docs/disposable-text/029-equipment-investigation.log` (SHA256 `8e67cd79…`), `029-log-analysis.md`, linked observation 029; durable guidance updated in GOTCHAS §5. **Scope is exactly this one template**, not all roles/races/sexes. The previous obs028 Extended pak (816,413 bytes / `bf6ecb8a…`) is backed up under `build/obs029-h2-probe/pre-install-08e48aa/`; its two variants remain probe-only and production spawn mappings are unchanged. **Owner selected more probes before promotion; the earlier no-apply donor review remains at `build/obs029-donor-review/review.md` (28/28 checks).** Unapplied candidate: change only `RACE_VISUALS[halfling_m][melee]` from `e682cca7-…` to `41332b02-…`; exactly **103 nodes across 10 melee builds** change only CVRID, while **1,855 nodes**, all MapKeys, parents, stats, levels, display names and portrait Icons stay identical. All **12 ranged + 63 caster** halfling templates remain untouched/unproven. Artifacts: `mapping.diff`, `ChaosTeams.donor-only.diff`, `changed-templates.txt`, `scope-by-build.txt`, isolated baseline/candidate outputs. **Full `gen_teams.py` output is ON HOLD:** fresh baseline re-rolls **46 `DefaultBoosts` entries**, and the current unindented loca BEGIN marker makes the generator append a **duplicate set of all 144 team names**. Neither drift is caused by the donor (baseline=candidate for those outputs). **H2 follow-up is installed and verified; visual acceptance is pending:** 8 filtered probe-only ladders / **17 new `CHAOSDRESSED_H2*` templates**, bringing `ChaosDressed.lsx` to **36 nodes** and `CHAOS_LOOK` to **22 entries** while `CHAOS_DRESSED` stays byte-identical at **13 live mappings**. `H2Brute` tests BARE + refugee/robe/light/medium/heavy on the proven CVRID with one spawn-time pack per armed variant; `H2Barb`/`H2Rogue`/`H2Monk`/`H2Ranger`/`H2Wizard` test role reach; `H2Male` tests refugee/civilian/Harper/pattern-A/pattern-D appearances; `H2Female` tests female refugee/civilian parent+CVRID pairs with the same cleric stats. Largest filter = 6 actors including BARE. `ChaosTeams.lsx`, production spawn tables, `EquipMob` and AC are untouched; the installed H2 Extended pak is **821,784 bytes / `ec86e03192a04e47fd8f9400963b6ba6270599d5f56a0aa6e4200a5b4ff428d3`**, byte-matching the pak-switch output; the preserved candidate is 821,657 bytes / `7f556fa2…`. Distinct evidence: `build/obs029-donor-review/probe2-review.md` (**40/40 checks**), `probe2-generation.log`, `probe2-prefix-tests.log` (expected pre-fix failures), `probe2-pytest.log` (**58 passed + 9 subtests**), `probe2-sims-summary.log` (**25/25 exit 0**), and `probe2-lint-lua.log` (**20 files / 0 syntax errors**). Owner then approved **Build + install**; two closed-game process checks passed, the old pak/modsettings and 390 save-metadata rows were preserved, candidate verification passed **48/48**, and installed verification passed **50/50** (all non-LSF files match; three binary LSF containers differ bytewise but round-trip exactly at **36/75/1958**). Strict installed audit **0 findings**, staged treasure **0/0**, only Extended is installed, modsettings and all 390 save-metadata rows are unchanged, and no save/restore occurred. Installation evidence: `build/obs029-h2-probe/installation-addendum-08e48aa.md`, `candidate-verification-08e48aa.md`, `installed-verification-08e48aa.md`. **H2Brute in-game result (029-2):** registration passed at **1958 CHAOST among 34076** (exactly +17 total) with the original **13** mappings. All five children on refugee CVRID `41332b02-…` looked identical; only BARE differed. Gear readback proved real Breast items/default sets and AC changes: ROBE 10, LIGHT 11, MEDIUM 14, HEAVY 17; REFUGEE had no set/slots and AC 14. HEAVY front/back screenshots still show the refugee outfit at AC 17. Verdict: the complete body works on fighter_brute, but these spawn-time packs change mechanics without replacing its baked outfit; use distinct complete CVRIDs for visual variety. Evidence: `docs/disposable-text/029-2-equipment-investigation.log`, `029-2-log-analysis.md`, `screenshots/029-2/`; durable rule appended to GOTCHAS §5. **H2Male/H2Female screenshot review:** all four male CVRID-only donors are complete and visually distinct (civilian/Harper/pattern-A/pattern-D), with consistent **L8 / 85 HP / AC 13** bard panels; portraits remain the same older male and mismatch body hair/caps, and gear is still pending. F-REFUGEE is panel-consistent (**L8 / 86 HP / WIS 20**, cleric features) but has one bare thigh/knee front+back and needs gear plus vanilla-donor comparison. **F-CIVILIAN is mechanically wrong for the probe:** **Level 1 Lightfoot Halfling / 26 HP / WIS 16**, not L8 cleric; its parent chain contains `Halfling_Commoner` and `LevelOverride=1`. Changing parent+CVRID together was therefore confounded—do not promote either female variant as-is. Evidence: `docs/disposable-text/029-2-visual-review.md` and `screenshots/029-2/SHA256SUMS.txt`. **029-4 male/role probe closure (16/16):** the owner ran the four priority H2Male commands and asked whether identical screenshots were still needed. The new session was preserved as `docs/disposable-text/029-4-equipment-investigation.log` (71,949 bytes / SHA256 `c9289915…`; exact 029-3 prefix + 8,861 appended bytes; live/capture hash-identical at analysis). M-CIVILIAN/M-HARPER/M-PATTERN-A/M-PATTERN-D now all confirm **`CHAOST_bard_L8 / L8 / Halfling`**, empty default set, zero occupied slots, done; with their distinct screenshots, all four male appearance donors have visual + mechanical evidence. Portraits remain a separate older-male mismatch. The owner reports every **male REFUGEE** variant across the completed roles looks identical to the blue-ish fully clothed H2Brute HEAVY front/back reference. **No duplicate screenshots are needed**: those images are a shared reference, not per-role captures; the owner’s verdict plus 029-3’s per-role stat/L8/Halfling gear closes the male role visual check. Earlier duplicate Barb/Rogue actors and optional H2Male BARE/REFUGEE + H2Female BARE controls remain unread but do not block the four donors. F-CIVILIAN still reads **`stat CHAOST_cleric_L8` but level 1 / `Halfling_Lightfoot`**—stat entry survived, level/race inheritance is wrong. F-REFUGEE gear confirms `CHAOST_cleric_L8 / L8 / Halfling`; its separate bare-leg comparison remains open. Evidence: `docs/disposable-text/029-4-log-analysis.md`, `build/obs029-h2-probe/029-4-coverage.log` (**16/16**), and `029-3-log-analysis.md` (**44/44**). **Next:** the CVRID-only pair is now prepared code-only in the newer entry above; any build/install still needs separate approval. Compare female F-REFUGEE’s bare leg with vanilla during that eye test. Future same-topic captures use `python3 docs/disposable-text/link-log.py 029`; older logs stay on disk as history. No production promotion is implied. The selective 103-node candidate and full-generator hazards remain unapplied history, not the current next decision. Fresh neutral `HalfElf_High` coverage, low-level HP calibration, missing-guard load repair, nemesis investigation and other open items remain separate.
- **V4.5 EXTENDED-ONLY BETA PUBLISHED; NEUTRAL CLOTHING BRANCH OPEN (2026-12-29, branch `fix/neutral-clothing-aliases`, local docs checkpoint only; no new push).** PR **#68** merged to `main` as **`499ac05a00fdecbb0e0883dc530ecb3f139f3400`**, annotated tag **`v4.5`** points there, and the GitHub release is live at **https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.5**. Only `ChaosReinforcements-Extended-v4.5.zip` was published (581,773 bytes, SHA256 **`ee4b90c9a2bcce4eafac1f1108c412d4f0d655e39d134f8f1f28e132ea5a1a00`**); no Core or Dev asset. Core remains at v4.4 and its stale binary was removed from current `install/` (preserved in the v4.4 tag/history). Extended pak: **814,105 bytes / 44 entries**, SHA256 **`e4f2988cc4d70a8adb93736a3acbe0a2ce69e76f22681ea7ad3343dccec56849`**. Downloaded the published asset back: metadata has exactly one Extended asset, zip hash matches, extraction + `sha256sum -c` pass, five flat files only, and its pak cmp-matches the release artifact. **Verification:** fresh-production and owner-approved save/reload HP-guard tests passed (11/11 same GUIDs, identical HP, guard `1/1` / hardcore `0/0`, monster/host controls); 24/24 sims, 53 pytest + 9 subtests, 20 Lua files / 0 syntax errors, fresh 2,144-row variant gate, UCL identity + 34/34 refs, strict workspace/extracted audits 0 findings, staged treasure 0/0. Independent clean clones at release commit `5c8d030` and merged main `499ac05` produced identical package listings, non-LSF content and all three LSF round-trips; merged tree is identical to the release tree. Flat zip and real `install.sh` fake-prefix test pass. Evidence: `build/v4.5-release/` (`validation/`, `candidate-build.log`, `clean-*`, `merged-*`, `notes.md`, `pr-body.md`, `published/`). **Scope:** release includes the post-v4.4 threat/curation/wild-budget work, UCL loader fix and expanded race aliases—not just the HP guard. Release notes explicitly leave low-level HP calibration, UCL phase 2, neutral clothing, nemesis locations and production repair of a *missing* guard during load open. **Local profile was NOT swapped:** installed Extended remains the production-tested 813,915-byte / `a0609fc52bfa3fa6802707ad6aacc2339970378d7e4ec9931e8ca71c925f3ad3` container; release candidate content matches it as witnessed above. Any new install/swap needs separate owner approval with BG3 closed. Original pre-test save backup remains intact; post-test live save is `88057b9463d418036bf4cd432e6699eb300b83cd094907428eeb0fc5ec083f39`, no restore performed. **Next on this branch:** fresh neutral `HalfElf_High` production wild clothing eye test. Use natural faction/race rolls (`!chaos_force off`, then `spawn on` and optionally `tier 1`; **never `type Humanoid`**, which disables neutral rolls), respecting combat/load-grace/backoff/safe-region gates. Expect `equip: LOOK EQ_Underwear_HalfElves underwear/HalfElf_High` and visible pants/boots; the give call alone is not proof. Then resume HP-model repair using the independent production anchors; `tools/ucl_hp_scale.txt` remains all 1.0.
- **HUMANOID HARDCORE HP GUARD — PRODUCTION + SAVE/RELOAD PASS; NEUTRAL CLOTHING + HP MODEL NEXT (2026-12-29, branch `fix/humanoid-race-aliases`, local only; no push/PR).** Obs 027-9 proved difficulty reapplication: explicit-null removal briefly cleared hardcore, then a **new** handle/sync/boost entities appeared at +500 ms and MaxHP rerolled 104 → 112. Obs 027-10b proved the fix mechanism on that fighter: permanent `StatusImmunity(HEALTHBOOST_HARDCORE)` cleared the existing instance **without RemoveStatus**, MaxHP stabilized 112 → 99, and hardcore stayed `0/0/0` through +500 ms and +10 s while the guard settled to active/applied `1/1`. Independent ruleset queries returned `STATUS_HARD` and Honour `1`. Evidence: `docs/disposable-text/027-9-reapplication-probe.md`, `027-10-guard-probe.md`, linked scripts and 027-8 summaries. **Implementation:** packed `CHAOS_HUMANOID_HP_GUARD` in `CHAOS_Boosts.txt`; all three production spawn paths guard humanoids only on every tier; load sweep unions SpawnNames + gear/leader/group ledgers; bounded race/backend retries and read-only verification; ownership-gated combat discovery; ruleset-first difficulty detection; **zero RemoveStatus calls**. Vanilla monsters/players receive no guard. Offline validation: 142/142 HP checks, 34/34 difficulty checks, all 24 sims, 53 pytest + 9 subtests, Lua lint 20/0, boost/pack checks PASS, treasure 0 errors / 364 known warnings; mutation evidence in `build/mutation-hp-guard/`. Code snapshots: `5fef1da`, `11c7b78`; install checkpoint `3174641`. **Owner-authorized install completed after backup** `build/save-backups/20261229T130401Z-d9ac1ded` (`BACKUP_OK`, cmp-verified). `tools/pak-switch.sh extended` installed only `ChaosReinforcements-Extended.pak`, **813,915 bytes**, SHA256 **`a0609fc52bfa3fa6802707ad6aacc2339970378d7e4ec9931e8ca71c925f3ad3`**; Core/Dev absent and installed pak cmp-matches `build/paks/ChaosReinforcements-Extended.pak`. Fresh extraction: `build/hp-guard-installed-11c7b78/`; guard present, legacy `ChaosProgressions.lsx` absent, changed Lua/stats/progressions byte-identical to workspace. Pak container bytes differ from the preserved candidate (`814,170` / `e36703b5…`), so content was the witness: every non-LSF extracted file matches `build/hp-guard-extract-11c7b78/`; only `ChaosDressed.lsf`, `ChaosItems.lsf`, `ChaosTeams.lsf` differ binary-wise, and all three LSF→LSX round-trips are byte-identical between candidate and installed (`build/hp-guard-lsf-roundtrip-11c7b78/`). Strict installed audit: **756 definitions = 634 new / 117 overridden / 5 identical, 0 findings**; staged treasure **0 errors / 0 warnings**. Honour `.lsv` remains SHA256 `ba120ed76788e8b40eb959b1e28f311160d96fc2904be1db47cd59219a25b87a`; live `PlayerProfiles/Public/modsettings.lsx` remains `a7fecf7eebd4ee5750a149cb6c4f426e58d92484bb6c97bbf8005310059ef7c6`; save, WebP, root and live modsettings all cmp-match the backup. Evidence logs/reports: `build/pak-switch-extended-11c7b78.log`, `build/hp-guard-installed-11c7b78-extract.log`, `build/hp-guard-installed-11c7b78-audit.md`. **Fresh production acceptance PASS (obs 027-11/027-12).** The installed pak loaded 1958 templates and ruleset-based Honour detection. A Fiend wave supplied negative controls; after a Beast wave was despawned, a real `!chaos` Honour wave spawned 11 humanoids. The capture has 11 unique apply-sent GUIDs and the same 11 verified at guard `1/1` / hardcore `0/0`, zero warnings. Independent read-only Osi queries passed for all 11 (race Duergar, guard `1/1`, hardcore `0/0`): fighter 99, barbarian 105, four rangers 94, cleric 111, rogue 68, sorcerer 65, two bards 85, current=MaxHP. Fighter/sorcerer entity snapshots before/+500 ms/+10 s kept the same guard handles (`1026820757990152182` / `1026820727925381115`), zero hardcore instances, stable HP and identical boost entities (8/7 IncreaseMaxHP; zero RollBonus/SpellSaveDC; SpellSaveDCBoost 0). Controls passed: our Orthon race Fiend / guard 0 / hardcore 1 / MaxHP 152; vanilla Myconid hardcore 1 / guard 0; host hardcore 0 / guard 0. Evidence: `docs/disposable-text/027-11-production-controls.md`, `027-12-production-humanoid-readback.md` + read-only `.lua`, log `027-6-lifting-ucl-maxhp-adjustments.log`. **Save/reload persistence PASS (obs 027-13).** Under the owner's explicit save+reload approval, all 11 same production GUIDs returned with identical HP and guard `1/1` / hardcore `0/0`; fighter/sorcerer post-load handles, zero hardcore counts and boost entities stayed stable through +500 ms/+10 s. New post-load guard handles were `1026820723630412459` / `1026820723630413027`; entity recreation across load is expected. Post-reload controls passed: host `ad9af97d-75da-406a-ae13-7071c563f604` hardcore/guard `0/0`, vanilla Myconid `1/0`. Log `027-8-lifting-ucl-maxhp-adjustments.log` shows 1958 templates, ruleset Honour and load sweep `68 remembered / apply sent 0`—correct deduplication because every guard persisted. This does **not** prove production repair of a *missing* guard during load; that path remains untested. Evidence: `docs/disposable-text/027-13-post-reload-readback.md` + `.lua`, manifests in `build/hp-guard-persistence-027-12/`. Original backup remains intact at SHA256 `ba120ed76788e8b40eb959b1e28f311160d96fc2904be1db47cd59219a25b87a`; post-test live save is `88057b9463d418036bf4cd432e6699eb300b83cd094907428eeb0fc5ec083f39`; no restore performed. **Next:** fresh neutral `HalfElf_High` production wild clothing eye test—expect `equip: LOOK EQ_Underwear_HalfElves underwear/HalfElf_High` plus visible pants/boots; do **not** use `!chaos_force type Humanoid` because it disables neutral rolls. Then repair the HP model using the independent pre/post anchors; no calibration fitted and `tools/ucl_hp_scale.txt` remains all 1.0. The fresh neutral `HalfElf_High` production clothing eye test is also pending. These HP readings are independent anchors for model repair, not a fitted calibration; `tools/ucl_hp_scale.txt` remains all 1.0.
- **RACE ALIAS + LOADER STACK PRODUCTION-READ ON HONOUR (2026-12-29, branch `fix/humanoid-race-aliases`, PARTIAL PASS — STATUS/ALIAS TESTS OPEN).** Commit `2492b62` maps the nine observed live subrace strings consistently through `HUMANOID_RACES`, `RACE_TO_TYPE` and `RACE_TO_DONOR`; `dominantRaceKey` retains the `RACE_LABEL` guard so clothing-only donors cannot break team coherence. Combined merge `4f6abbf` stacks this on the verified loader fix; offline validation was 24 sims green (HP 120/120, equipment 739/739), 53 pytest + 9 subtests, lint 20/0 and Extended audit PASS, with mutation failures on the old maps. At that checkpoint the owner-authorized combined Extended pak was **811,228 bytes**, SHA256 `3199283d9d5cdcce5b49cee43b8fb5c39978c1201bb0bf052f11003f50e44b6c`; it was replaced by the verified guard pak in the newest entry above. **Obs 027-3/027-4 (real Honour, lvl11, WLD_Main_A):** `chaos_root` = 1958; a production wave spawned eight L11 dwarf_f team members; every mob logged the deferred recheck and then `hardcore HP boost stripped ... +500ms ... ok`. Expanded `!chaos_kit` readings: fighter 119, barbarians 118/113, rangers 115/114, druid 105, wizard 97, bard 106; screenshots in `docs/disposable-text/screenshots/027-3/` show composed clothing and expected progression features. This verifies the loader/progression/equipment path in production, but the raw follow-up **disproved the strip at probe time**: obs 027-5 read production fighter `d16b26ea-...` as `HEALTHBOOST_HARDCORE=1`, MaxHP **119**, while the vanilla Myconid control was `1` and the host was `0`. Obs 027-6 (owner-authorized, unsaved) then showed the two-argument `RemoveStatus` changed nothing (`1`/119), while the explicit null-GUID cause changed MaxHP to **106** but immediately still read status `1`. Obs 027-7 after a delay remained `HasActiveStatus=1`, `HasAppliedStatus=1`, **106/106**; obs 027-8's second identical null-cause call produced another durable drop to **104/104**, still with both status queries `1`. Thus null cause has a real but incomplete/repeated effect, not a proven fix: multiple instances, partial state removal and difficulty reapplication remain open. This dwarf TEAM wave does not test the neutral `HalfElf_High` alias route. The explicit-UCL-only HP report undercounts these L11 readings (real-level hit dice and equipment are not modeled), so **no HP calibration yet**; `tools/ucl_hp_scale.txt` remains all 1.0. **Next:** read-only server-entity dump of `ServerCharacter.StatusManager` / status instances and causes (no more removal calls), then an instrumented production spawn with `StatusApplied`/`StatusRemoved` evidence and same-GUID before/after readback; separately spawn a fresh neutral half-elf through the production wild route. No save/reload or pak install is authorized by these probes.
- **UCL LIFT LOADER FIX VERIFIED IN-GAME (2026-12-29, branch `fix/ucl-progression-load`, PRODUCTION HP CALIBRATION NEXT).** Observation `docs/disposable-text/027-lifting-ucl-maxhp-adjustments.log`: `!chaos_packtest` spawned `CHAOST_fighter_brute_L4` at level 4 with the right stats-sheet abilities but **19/19 HP = Vitality only**, no progression grants/kit; expected baseline 61 = 19 + UCL_Fighter L1–4 grants 13+10+9+10. The wild controls (`Githyanki_Warrior` 44/44, `HalfElf_Melee` 22/22) are vanilla stat blocks, not CHAOST clones, so they do not clear the lift. `bg3.exe` lists the fixed resource path `Progressions/Progressions.lsx`; our packed `ChaosProgressions.lsx` was therefore the leading loader mismatch. Renamed the bank to `Progressions.lsx` and updated all tool references. Also fixed repeat lift runs: the old tool looked up new clone UUIDs in UCL's old-UUID source, reported `cloned: 0` yet exited green, and could erase the bank on a later scale apply; it now reverses `ucl_lift_map.json`, canonically compares nodes, and has mutation-tested fixtures (`tools/test_lift_ucl_progressions.py`: 3 pass on fix / 3 fail on pre-fix). Real repeat `--apply` was byte-identical (34 tables / 161 nodes, same SHA256); lift `--check`, closure map, boost audit, 24 sims, lint, 53 pytest + 9 subtests, and offline Core+Extended packs all pass; both pak listings contain only the fixed filename. **Owner authorized and `tools/pak-switch.sh extended` completed with BG3 closed:** profile `ChaosReinforcements-Extended.pak` is 810,204 bytes (SHA256 `4527ef0787f8063bf7c35662d628903bc148762d6cceb7c55c299dfdd0f83011`); extracted `Progressions.lsx` and `CHAOS_Teams.txt` hashes match the workspace and no legacy filename is listed. **Live A/B PASS (obs `027-2-lifting-ucl-maxhp-adjustments.log`):** after despawn/respawn at baseline, the fresh CHAOST L4 fighter read **61/61 HP**, level 4, Str 16/Dex 10/Con 15; `docs/disposable-text/Screenshot_20261229_120221.png` shows AC 14, composed clothing, and the previously missing progression features (Great Weapon Master: All In, Great Weapon Master: Bonus Attack, Great Weapon Fighting, Opportunity Attack). This proves the fixed-filename loader path and cloned progression grants in-game. **Next:** obs 027-3/027-4 now supplies the fresh production-wave readings; settle actual status/MaxHP semantics and the high-level HP model before changing `ucl_hp_scale.txt` (still all 1.0), then calibrate the low-level HP bands. Separate visual finding in obs 027: `LOOK-SKIPPED HalfElf_High` (plus Wood Elf/Rock Gnome/Gold Dragonborn/Mephistopeles Tiefling) matches the unmapped race garment path; see the race-alias/combined-stack entry above (production-read; neutral alias eye test still pending).
- **UCL LIFT PHASE 0+1 DONE (2026-12-29, branch feat/ucl-lift, factor 1.0 = zero behavior change).** Owner approved lifting the UCL dependency closure into our own pak (self-host CHAOST content; UCL releases can no longer impact us in hidden ways) with the humanoid HP fix riding on the same machinery. **Phase 0:** UCL pak re-extracted to /tmp/ucl_extract (pak dated Jul 2024); closure map refreshed — classifications byte-identical to Dec 27 (34 tables / 161 nodes; names 70 vanilla / 76 UCL-custom / 1 UNKNOWN = UCL_FullCasterPts_6; 15 UCL spell-list UUIDs). map_ucl_closure.py extended: parses our lifted ChaosProgressions.lsx too, "ours" definition category (definition-based UUID scan — mentions in Selectors don't count). **Phase 1:** NEW tools/lift_ucl_progressions.py clones the 34 referenced tables into mods/.../Public/ChaosReinforcements/Progressions/ChaosProgressions.lsx (frozen uuid5 ns c5055672-e30a-454d-8734-6142e3ddf41c; 161 nodes; content-identity verified node-by-node; Progressions ship as plain .lsx like UCL — pack_mod.sh stages Public wholesale, no script changes). NEW tools/ucl_hp_scale.txt = per-level HP-grant factor knob (all 1.0 now; band-shaped ~0.5 pre-5 → 1.0 at 8+ planned after calibration). gen_teams.py UCL dict repointed (34 values, in place) + CHAOS_Teams.txt repointed MECHANICALLY (530 UUID substitutions on 178 Progressions lines, CRLF preserved, 0 other diff lines — deliberately NOT a gen_teams regen, which re-rolls spell kits by design; CHAOS_SEED=<int> for reproducible rolls). Ref check 34/34 (every CHAOS_Teams.txt Progressions ref resolves into our clones, zero old UCL UUIDs remain); lift tool --check green (content-identity + emitted-vs-fresh + refs). tools/ucl_progressions_digest.json regenerated from the lifted file (34/34 content-identical to the old UCL-keyed digest; now covers exactly the 34 referenced tables vs 99 before) — mob_hp_ranges.py output identical to the v4.4 report, audit_boost_overlap.py exit 0 (178 entries / 891 tokens / 34 tables). Two bugs found+fixed during the work: repoint initially replaced only the FIRST UUID per Progressions line (lines carry 4–5) and read/write flipped CRLF→LF — both fixed, tool now newline-preserving and verifies refs. **Next:** (a) beta log + !chaos_kit reading (message drafted in session) → calibrate tools/ucl_hp_scale.txt (~0.5 below lvl5 → 1.0 at 8+; L4 members then ≈ 33–42 = player+10–20) and re-run the lift tool; the beta's 70–85 hp exceeds the model's L4 member max (63) so the v4.4 strip may be silently failing — the log settles it; (b) phase 2: lift/replace the 76 UCL-custom passives + 15 spell-list UUIDs (+ loca), acceptance = closure map zero UCL/UNKNOWN + the old open V2 UCL-removal in-game test; 7 unused gen_teams UCL-dict keys still point at UCL UUIDs (latent); (c) full validation + pack + PR pending at time of writing. Backlog: new P1 item "Lift the UCL dependency closure" + P1 #1 updated with the HP decomposition (UCL grants ~70% of L4 base; leaders +20/35/50% on top).

- **P1 #3 CURATION APPLIED + min_host GATE FEATURE (2026-12-29, UNRELEASED — nothing installed, no tag).** Owner confirmed the interpretation (threat = eff_cost_adjusted ÷ cost) and closed his CSV data points. Applied: `tools/db_threat.txt` **120 multipliers** (range 0.5–4.0); NEW `tools/db_hosts.txt` **21 first-host overrides**; blocklist 70 (44 CSV marks; `--sync-blocklist` re-run = zero drift); **CreatureDB.lua regenerated 528 → 484** (verified programmatically vs HEAD: exactly the 44 CSV-blocklisted entries removed, 0 added, **0 unexpected field drift** on survivors; threat on 111, min_host on 21, passives on 433; the trailing-space `Djinni_PlanarAlly ` row round-tripped via last-space name parsing — no unmatched warnings). **New gate feature:** `passesGate(e, base, typeName)` — a curated `min_host` REPLACES the stat GATES table (incl. the v4.4 untagged ceiling + ea ban) and the heavy-type floor for that entry, in BOTH directions (earlier or later); the tagged-level rules (v4.1 no-lvl≥5-before-host-5) and the post-spawn backstops stay ABSOLUTE. `gatedPool` keeps its nil contract for heavy types below HEAVY_LEVEL when nothing curated passes. **3 rows warned INEFFECTIVE below host 5** (Bird_Eagle, SPIDER_Sword_A, Undead_Hound_A — tagged lvl 5, owner intent 4): owner to lower the intent to 5 or accept; `--check-gates` post-regen shows exactly these 3 as the only remaining intent-vs-production diffs. **Untagged entries curated below host 5** (Owlbear→4, Minotaur→4, Imp→1, Bat_A→2, DEEP_ROTHE→2, Bear/Wolf→2, Wolf_Dire/SPIDER_Ranged_A/Automaton_A/BASE_Undead_Skeleton_Giant→4, BASE_Ogres→3 incl. heavy-floor bypass) rely on the post-spawn backstop for their REAL level — in playtest watch the spawn log's `lvl N` field and any `lvl>=5 gate despawn` lines. **Passives now emitted** in CreatureDB.lua (`passives = "..."`), the evidence dump, and a new tracked-CSV column (merged with zero cell drift) — owner's hidden-ability intel is now visible in data (drider `Multiattack_Drider;ImprovedCritical`, owlbear `Multiattack_Owlbear`); owner writes `my_notes` as he playtests. Converter hardening: exact pre-GUID name matching (the old prefix match produced phantom diffs — VampireSquid/Boar_Devil), native gates computed with min_host STRIPPED so re-runs are idempotent (verified byte-identical), `--write`/`--check-gates` now require the lupa venv. Sims: sim_hp_gates 99/99 (16 new min_host checks, mutation-verified FAIL against pre-fix Common.lua), sim_threat 41/41 (load_threat/load_hosts last-space parsing fixtures), all other sims green. **Next:** (a) in-game playtest via `tools/pak-switch.sh core` — owlbear at host 4 budget math: eff cost 14 vs host-4 wave budget ≤9 (4-person party) means waves can't afford it; wild tier-3 (×2.0) top roll ≈18 affords exactly ONE — owner to confirm that matches his intent or lower eff_cost_adjusted; (b) owner fills `my_notes`, adjusts `eff_cost_adjusted`/`first_host`, re-runs converter + builder; (c) type-mixing implementation (design DECIDED 2026-12-29, see backlog §Owner proposals) after the playtest; (d) P1 #1 (UCL/HEALTHBOOST) and P1 #2 (nemesis locations) untouched; (e) v4.4 in-game verification still pending (entry below).

- **P1 #3 MECHANISM COMPLETE ON MAIN — threat multiplier + wild budget spending (2026-12-28, UNRELEASED).** Design closed by owner 2026-12-28 (SEPARATE factors; band overlays apply to wild too; wild reuses the wave roll). **Step 1 — threat lever on waves:** `tools/db_threat.txt` (hand-maintained `<TemplateName> <multiplier>`, ships EMPTY = zero behavior change, fail-open 1.0 at every band), builder emits `threat = X` + warns on unmatched rows, `effective_cost()` / `pickFromPool()` in Common.lua, both Chaos.lua spending sites + threat-aware leader sort (leaders stay budget-free), `tools/sim_threat.py` 35/35. **Step 2 — wild ambushes now spend the wave budget:** budget = `waveBudgetFor(total, rand(2-4), P.budgetMul) × levelBudgetFactor(base) × WILD_TIER_BUDGET[tier]` {1.0/1.5/2.0}, floored, min 1 (solo floor), cap 12; pool mode buys members via `pickFromPool` + `effective_cost` (3-failed-spawns guard); team mode slots = floor(budget / flat WILD_TEAM_COST), ≥2 else pool mode; partyScale removed from wild (redundant with the total-levels budget); boss/leader roles attach to the first successful spawns (old slot order preserved); spawn log carries budget + spent. New harness `tools/sim_wild_budget.py` 24/24 (the composer previously had NO sim coverage — sim_wild_monitor covers monitor() only). Full suite green (21 sims exit 0, 50 pytest + 9 subtests, lint 20 files clean); core pack builds, audit PASS, **nothing installed, no tag**. **Next (owner-involved):** (a) CreatureDB regeneration review RESOLVED 2026-12-28: root cause was a builder layer-shadowing bug (upper-layer self-`using` overrides shadowing base stats; the old Oct-3 unpack reproduced the committed 526 byte-identically). Owner approved all three decisions; `load_stats` now merges with explicit LAYER_PRIORITY + self-`using` fallthrough, the blocklist gained the WakeTheDead ghoul + END Kuotoa ally, and CreatureDB.lua is regenerated at 528 entries with EXACTLY the approved delta (0 dropped, +2 Shadow_Hounds, 7 accepted stat modifications). Pre-fix artifact preserved at `build/regen-review/regen-diff.md`. NEXT: curation source of truth live (`curation/pool-evidence.csv` + `curation/README.md` + `tools/csv_to_threat.py`): owner reviewed all 164 rows, adjusted 54 absolute costs (eff_cost_adjusted), marked 44 for blocklist (applied to tools/db_blocklist.txt; DB regen to ~484 PENDING owner go-ahead), adjusted first_host intent on ~30 rows (24 differ from production gates). Open design (docs/backlog.md §Owner proposals): type-mixing matrix, min/max_host gate overrides, unique-per-group picking, passive emission. Then: csv_to_threat --write + build_creature_db + rebuild + in-game playtest; (b) step 3 evidence dump of the non-humanoid pool; (c) step 4 owner curation of `db_threat.txt`; (d) in-game playtest of the new wild feel (group sizes now emerge from party levels + budget, not rand(2-6)); (e) v4.4 in-game verification still pending (entry below). Prio-1 #1 (UCL grant rework + HEALTHBOOST) and #2 (nemesis spawn locations) untouched.

- **V4.4 BETA HOTFIX IN PROGRESS (2026-12-28, branch `fix-v4.4-beta-feedback`, local commits only — no push/PR authorized).** Beta-tester feedback on v4.3, five items; owner picked #1/#2/#4 for implementation, #5 as analysis, #3 not taken.
  **#2 level-gate holes (commit ba7b077):** (a) `passesGate` now holds the 394 untagged CreatureDB entries (no `lvl` tag = builder-computed level 1, NOT unknown) to the lvl-3 ceiling `GATES[min(base,3)]` while host<5 — no change at base 1-3, at base 4 drops the beefy unknowns (Minotaur 84hp, Hag 82, Cambion 82) while keeping ~299 picks; (b) Nemesis `entryForMember` never picks a rung above the level cap while host<5 (paladin/monk L5+ ladders used to resolve to their lowest rung ≥5 — lvl5 is where UCL grants ExtraAttack, the likely "lvl6 humanoids with Extra Attack" sighting); (c) Nemesis `spawnParty` gained the real-level backstop it was missing (only production CreateAtObject path without one) + explicit skipHumanoid flag on applyHonourBoost. **#1 nemesis dev-only:** new `Shared/ChaosVariant.lua` stamp (`CHAOS_VARIANT`; workspace default "dev", nil fails open; `pack_mod.sh --variant` overwrites the staged copy only, hard-fails without it; BootstrapServer requires it first) — `nemesisEnabled()` gates every spawn route. Mechanism documented in dual-release-plan §8 + GOTCHAS. **#4 budget overlays:** `levelBudgetFactor(base)` in Common.lua (−25% host<5, further −25% host<8, multiplicative: <5 ×0.5625, 5–7 ×0.75, 8+ ×1.0, keyed off host level), applied at the Chaos.lua `waveBudget` call site (main + extra-die); `waveBudgetFor` untouched. **#5 implemented (third commit):** owner picked scale 0.00 — `stripHardcoreHealthBoost` (Common.lua) RemoveStatus-es the whole HEALTHBOOST_HARDCORE instance at spawn for humanoids (percentage AND dice; monsters keep it; unknown races fail open; +500ms deferred re-check for late application; HasActiveStatus is ground truth, not the tier probe), called from all three production spawn paths (Chaos.lua spawnCreature, Wild.lua spawnWildMob, Nemesis.lua spawnParty); shared `mobIsHumanoid` extracted from applyHonourBoost. ⚠ Engine semantics UNPROVEN in-game (deferred-clamp evidence rule): MaxHP recalc on removal, late-application timing, save/reload re-application — verify with a measured boosted humanoid before shipping. `mob_hp_ranges.py` models the shipped scale (live humanoid = pure base + VIT3 leaders; report `build/mob-hp-ranges-v4.4.md`). **#3 (single-target despawn hotfix) NOT taken** — owner selected only #1/#2/#4. Mastiff update (owner 2026-12-28): it was definitively OURS (shadow mastiffs do not spawn before act 3 and this is the only mod that dynamically spawns mobs) — written off as a one-off for now; if it recurs, check spawn-path registration + backstop logs (it appeared vs a party <lvl5 and survived Despawn All: registration gap or STUCK ladder delete). Folded into the prio-1 nemesis investigation in docs/backlog.md. **Validation:** lint_lua 20 files 0 errors; sim_hp_gates 83/83 (untagged ceiling matrix, levelBudgetFactor, mobIsHumanoid/strip matrix incl. late-application re-check); sim_nemesis 841/841; full remaining sim suite green; python tests all OK. **Paks BUILT, not installed (owner pick 2026-12-28):** `build/paks/ChaosReinforcements.pak` (core, 757,606 bytes, sha256 bef620d5dd64065e7c6eaaad39acb7201d8e0ddd30b24777c3020eda49de648b, stamp CHAOS_VARIANT=core) and `build/paks/ChaosReinforcements-Extended.pak` (792,126 bytes, sha256 42e5e844a08a41ad365ba3b7de27835246e85e89a1e691a4fa33938ba7fb3be2, stamp=extended); curation CHECK OK, content audit 0 findings. **Still pending:** install (pak-switch, owner says when) + in-game verification: no lvl≥5 vs host<5 incl. untagged, nemesis silent on core/extended, smaller waves at lvl<8, humanoid MaxHP actually drops on strip (measured before/after) and stays dropped across save/reload, beta tester re-test. Live profile still the old restored Core pak — untouched. **Release v4.4 COMPLETED (owner authorized 2026-12-28):** branch pushed, PR #58 merged to main (merge commit 5a831e5), tag `v4.4` pushed, GitHub release published at https://github.com/MartinUnity/games-bg3-mod/releases/tag/v4.4 with `ChaosReinforcements-Core-v4.4.zip` (533,889 B) and `ChaosReinforcements-Extended-v4.4.zip` (561,646 B) — flat five-file zips (variant pak + install.bat + install.sh + README.md + variant SHA256SUMS.txt), extraction + `sha256sum -c` verified. Release integrity: independent clean-clone rebuild of merged main produced identical package listings (35 core / 43 extended entries) and byte-identical extracted `Mods/` trees vs the released paks (pak container bytes differ across builds, as in v4.3 — listings/extracted content are the witness). Pak SHA256: core bef620d5dd64065e7c6eaaad39acb7201d8e0ddd30b24777c3020eda49de648b, extended 42e5e844a08a41ad365ba3b7de27835246e85e89a1e691a4fa33938ba7fb3be2 (also in `install/SHA256SUMS.txt`). Dev not released. Evidence: `build/v4.4-release/` (zips + notes.md + stage dirs). Prio-1 backlog items added (UCL grant rework + HEALTHBOOST re-introduction; nemesis spawn-location investigation). Next work happens on targeted branches off this new main.

- **V4.3 PUBLIC RELEASE CUT (2026-12-27, branch `release/v4.3`, tag `v4.3`) — Core + Extended built and verified; exact old Core profile restored.**
  Owner priority changed: **full V5 in-game validation is deferred until after beta feedback**, not completed. The authorized order was beta leggings evidence, HP-clamp/MaxHP and Mephit investigations, then a **public GitHub v4.3 with Core + Extended only** for the beta tester. Dev must not be released. Vendor coverage also remains deferred and must not be described as complete.
  **MaxHP / HP clamp:** observation 026 preserves the owner-pasted level-7 `HeroElfFemale | level 7 | HP 82/82` and level-11 `POC_Player_Fighter | level 11 | HP 73/73` results from the existing `!chaos_kit` server command; no temporary Lua was added. Both characters were at full HP. This proves numeric current/max HP reads through `Wild.lua`, but provides no boosted-mob before/after measurement and no negative-status, status-removal, or save+reload semantics. The owner chose **Option-A clamp deferred for v4.3**. Before any clamp ships, require a measured boosted mob, negative-status and removal behavior, save+reload, an owner-selected cap formula, and mutation coverage. Vanilla `IncreaseMaxHP(-(MaxHP-1))` proves only that the expression exists, not that a clamp is safe.
  **Mephit:** the owner reports: “I tested summoning mephits, no issues at all; it would immediately crash before, so that is fixed.” This verifies the current Dev build, not the historical root cause. Offline evidence already showed the relevant Mephit/level-4 spell active blocks identical to current vanilla; current Extended/Dev omit the old Character override and its flag is `skip`. No Mephit stats changed.
  **Leggings:** still open by owner decision. All current variant listings contain `Stats/Generated/Equipment.txt`, `RootTemplates/ChaosDressed.lsf/.lsx`, `Equip.lua`, and `LookTemplates.lua`, but that neither reproduces nor clears the beta report. The evidence request is `build/v4.3-investigations/leggings-evidence-request.md`; v4.3 notes must request the build/variant, installed pak hash, live modsettings/log, and save/party/location/race/sex/pack/template details.
  **Profile restored exactly:** after a fresh explicit closed-game confirmation, `build/v4.3-investigations/restore-core.log` ends `RESTORE_OK` at 2026-12-27T22:07:10Z. Backup `profile-backup-20261227T215645Z` passed its own hash check; all 21 original Mods files match `mods-sha256-before.txt` and the exact pre-Dev file list/sizes. Original Core is `ChaosReinforcements.pak`, 753,931 bytes, SHA256 `492da4baa2ee1ef6e533d02a59b89c52233cb083977605773d76559972b5066b`; both backup-suffixed files and all unrelated mods are unchanged. `modsettings.lsx` is SHA256 `a7fecf7eebd4ee5750a149cb6c4f426e58d92484bb6c97bbf8005310059ef7c6`; Extended/Dev are absent. This is the old Core profile, not a newly installed v4.3 artifact.
  **Release candidate verified:** final paks were built without `--install` from an isolated clean clone at `56c098d8042222432306e0d9aea80df7543ff157`, with live `.git` and the current vanilla reference; the clone and source HEADs match. Gates pass: **50 tests**, 19 Lua files with 0 syntax errors, curation 2,144 rows / 0 missing / 0 stale, source treasure 0 errors / 364 known warnings, observation links 0 problems, and strict build + extracted audits with zero findings. Staged treasure is Core **0 tables / 0 refs**, Extended **82 tables / 636 refs**, both 0 errors / 0 warnings. All non-LSF listing metadata and extracted bytes match the verified `e12b2b3` investigation artifacts, and all six final LSF→LSX round-trips match; binary pak hashes were not compared across independent builds. Evidence/markers: `build/v4.3-release/` (`CLEAN_CLONE_OK`, `STRICT_RELEASE_BUILDS_OK`, `V43_CONTENT_PRESERVATION_OK`, `V43_EXTRACTED_AUDITS_AND_STAGED_TREASURE_OK`, `V43_ZIPS_OK`).
  Final Core: **753,996 bytes**, SHA256 `1479a45e792d85577d7b8500df82fca0242da794b561f19eb39ec6d5d8869079`. Final Extended: **788,450 bytes**, SHA256 `60f3467dd930550e5e4dbd62e61325b419cf59fec34f9a56e8b46035d6e55d26`. Tracked `install/` paks byte-match the clean artifacts and `install/SHA256SUMS.txt` verifies both. The flat five-file zips pass extraction + `sha256sum -c`: Core **532,972 bytes**, Extended **559,900 bytes**; each contains only its variant pak, `install.bat`, `install.sh`, `README.md`, and variant-specific `SHA256SUMS.txt`. The live profile remains the **old restored Core**, not either new artifact. Full V5, the HP clamp, leggings, and deferred vendor coverage remain exactly as scoped above. **Release steps:** push `release/v4.3`, open/merge its PR to `main`, tag `v4.3`, and publish the two authorized zips; no Dev pak was built for release or will be published.

- **MAXXPLEVEL AUDIT RESOLUTION — zero findings in all variants under --audit-strict; no stat value changed; nothing installed.**
  Current vanilla defines `MaxXPLevel` as **5** in `Shared` and **12** in `SharedDev`; the repo intentionally keeps **50** in `SharedDev`. GOTCHAS §11–12 already records the in-game-proven `SharedDev > Shared` base-pass order, so `tools/audit_content.py` now uses 12 as the reference for exactly two candidates in the `Shared` pak, one from each layer. Cross-pak, cross-family, and more complex duplicates remain `ambiguous-vanilla`; no XPData file or pak content changed.
  Three fixtures were added: vanilla 12 is identical, vanilla 5 is an override, and same-layer/different-pak duplicates remain ambiguous. The two new precedence tests failed pre-fix with `ambiguous_vanilla=1`; the cross-pak and existing cross-family controls pass before and after. **50 tests pass**. Real Core/Extended/Dev offline packs all pass `--audit-strict` with zero findings: Core **220 new**, Extended **755 = 633 / 117 / 5**, Dev **773 = 633 / 132 / 8**. Every non-LSF listing field and extracted byte is identical to the pre-change artifacts, and all nine LSF round-trips match. Evidence: `build/maxxp-resolution/` (`MAXXP_CONTENT_PRESERVATION_OK`, `MAXXP_STRICT_OFFLINE_PACKS_OK`) and `pre-fix-tests.log`. Curation remains fresh with only the two expected companion category notes; treasure and link checks are unchanged. No install, push, PR, or release.
  **Next:** full V5 Core/Extended in-game validation, especially Core mobs whose equipment references resolve to Extended-only entries. Gameplay verification, deferred vendor work, beta leggings evidence, HP-clamp/Mephit investigations, optional reporting, source cleanup, and minimal-file migration remain open.

- **CHARACTER COMPLETENESS FIXES — six audit findings cleared; only MaxXPLevel remained at that checkpoint; nothing installed.**
  Added exactly six lines across `Shared/Stats/Generated/Data/Character.txt` and `SharedDev/Stats/Generated/Data/Character.txt`: `Companion_GiantSpider_5` → `SoundSize="Huge"`; `Companion_Raven` → `SpellCastingAbility="Wisdom"`; Air/Earth/Water Myrmidon wildshapes → `Strength`; Fire Myrmidon → `Dexterity`. The owner selected Huge/Wisdom after repo analogues conflicted with vanilla. The four Myrmidon values are independently supported by exact current-vanilla entries, each form's highest physical ability, and analogous physical elementals. All existing stats and intentional edits were preserved; the `_12` forms inherit from the fixed parents. `MaxXPLevel` was not touched.
  Offline audits are now Core **220 new / 0 findings**, Extended **755 = 633 new / 117 overridden / 5 identical**, and Dev **773 = 633 / 132 / 8**; Extended/Dev have only the one `MaxXPLevel` ambiguous-vanilla finding. The pre-fix Extended audit contained all six targets plus MaxXPLevel, providing the failing pre-fix mutation evidence. Generated Extended/Dev `Character.txt` equals the pre-fix artifact plus exactly the six requested insertions; every other non-LSF file and all package paths are unchanged, Core has no non-LSF changes, and all nine LSF round-trips match. Flags/manifest hashes are unchanged and the manifest is fresh; the two companions produce expected category notes because they now match current vanilla exactly, while their `extended` decisions remain unchanged. README regenerated at **633 / 117 / 5**. **47 tests pass**; source treasure validation is 0 errors / 364 known warnings; staged treasure is Core 0 tables/refs and Extended/Dev 82 tables/636 refs with zero errors/warnings; observation links and the CRLF-aware diff check are clean. Evidence: `build/character-audit-fixes/final/` (`CHARACTER_FIX_COMPARISON_OK`, `CHARACTER_AUDIT_MUTATION_OK`). No install, push, PR, or release; live profile hashes remain unchanged.
  **Next:** `MaxXPLevel` was resolved in the newest entry above; continue with full V5 Core/Extended validation. Gameplay verification, deferred vendor work, beta leggings evidence, HP-clamp/Mephit investigations, optional reporting, source cleanup, and minimal-file migration remain open.

- **INCREMENTAL CURATION + ENFORCED BUILD GATE — implemented and verified offline; nothing installed.**
  `variant_review.py incremental` now appends only missing required rows as uncurated `flag=both,1`, preserves every existing flag byte and the newline style, regenerates review diffs, and never reads or modifies the manifest. The read-only `check` validates invalid/duplicate/uncurated/missing/stale flag state and manifest freshness by **parsed decision maps**, not header bytes (the header's absolute flags path legitimately differs in a clean clone). `collect --strict` shares the manifest renderer and runs the full gate. The generator and every variant `pack_mod.sh` build now fail by default on unlisted changed/addition/table winners and stale manifest decisions; the pack gate runs before staging or Divine. `--allow-unlisted` / `ALLOW_UNLISTED=1` permits only missing rows for explicit review evidence and never relaxes malformed, duplicate, invalid-variant, uncurated, or stale state. Workspace-only packs and `--remove` are unchanged.
  Real-repo verification: `incremental` appended **0** rows; flags and manifest hashes stayed unchanged; `collect --strict` reproduced the manifest byte-for-byte; `check` reports **2,144 rows / 0 missing / 0 stale / 0 category changes / fresh=True**. **47 tests pass**, including hermetic generator fixtures and fake-Divine pack fixtures that cannot touch the profile. Offline Core/Extended/Dev packs have **34/42/42 entries**; package paths, all non-LSF listing metadata and extracted bytes match batch 103, and all nine RootTemplate LSF round-trips are identical. A disposable-clone `CHAOS_GateMutation` addition is rejected by the new default check/generator/pack, built only with the explicit opt-out, and was silently generated + packed at pre-fix HEAD `2286dea`; the new unit tests also fail there for the intended reasons. Evidence: `build/gate-check/` and `build/gate-check/mutation/`. No game-data, flags, or manifest content changed; no install, push, PR, or release.
  **Next:** for every new block use `incremental` → owner curation → `collect --strict` → `check`; variant packing enforces the same gate automatically. Source-block cleanup and the 24 legacy subtable rows still require separate authorization. The content-audit queue is clear in the newest entries; full V5 validation, gameplay verification, deferred vendor work, beta leggings evidence, HP-clamp/Mephit investigations, optional reporting, and eventual minimal-file migration remain open.

- **BATCH 103 OWNER-DIFF REVIEW — final four set-D tables restored to vanilla; original 200-row queue CLOSED; nothing installed.**
  The owner approved `skip` for `MOO_InfernalTrader_Trade`, `WYR_Circus_KoboldMerchant`, `LOW_Hag`, and `LOW_SteelwatcherTitan_Extra`. Exact sequence-opcode checks with indices/full lines and byte-identical owner diff sections prove every active change: InfernalTrader removes the repo-only forced BarbMonk cloth route and restores vanilla's `-7` dye remover; KoboldMerchant restores all six reviewed header/food/alchemy opcodes, including Neogi Claws, Giant Hamster, and `T_Ingredient_Alchemy_Rare`; LOW_Hag restores Strong leader gold and the `3,1` gems / `9,1` rare-alchemy headers; SteelwatcherTitan restores forced `T_Monster_SteelWatcher` instead of repo `T_Empty`. No source block was deleted.
  Every individual and combined `ALL_4` mutation passed with zero errors/warnings. Actual post edges, nodes, ancestry, and ring/clothes metrics exactly match the reviewed repo-to-vanilla delta for every mutation. Combined ancestry has four loss nodes and ten gain nodes, all expected; ring direct/base/four/packaged remains **18/35/44/19**, clothes **18/38/48/20**, and packaged direct reach remains ring **18/18**, clothes **19/18**. Item checks cover nine common valid refs, one explicitly approved repo-only route removal, and three restored vanilla refs with shipped definitions. Empty-queue apply/compare handling was tested fail-closed (`ZERO_QUEUE_COMPARATOR_OK`). `graph-reach.log` ends `GRAPH_REACH_OK` and `item-sources.log` ends `ITEM_SOURCES_OK`.
  Strict collect is **2,144 = 558 extended / 18 dev / 1,568 skip**, zero uncurated; queue **200 resolved / 0 open**. A clean clone at `33afcdd` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **86 → 82 tables / 669 → 636 refs**: four removals containing 33 refs, no additions, and all 82 common blocks byte-identical. `TreasureTable.txt` changed **53,087 → 50,324 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **755 = 633 / 119 / 3**, Dev **773 = 633 / 134 / 6**, with the same seven findings. README regenerated canonically at **633 / 119 / 3**. Offline post-paks: Core 754,123 / Extended 788,511 / Dev 791,138 bytes; binary pak hashes are not deterministic. Evidence: `build/treasure-review/batch-103-set-d-skips/` (`BATCH_103_COMPARISON_OK`, `BATCH_103_ANALYSIS_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next:** the original attribution/treasure review queue is complete, and the incremental curation/build gate is implemented in the newest entry above. Source-block cleanup and the 24 legacy subtable rows require separate authorization. Seven audit findings, full V5 validation, gameplay verification, deferred vendor work, beta leggings evidence, HP-clamp/Mephit investigations, optional reporting, and eventual minimal-file migration remain open.

- **BATCH 102 OWNER-DIFF REVIEW — seven set-C tables restored to vanilla with exact delta proof; nothing installed.**
  The owner approved `skip` for `HAV_HarperQuarterMaster`, `WYR_BlacksmithCellar_Grease`, `WYR_Circus_FacePainter`, `WYR_Bridge_Trader_Art`, `LOW_SteepsTrader_Armor`, `LOW_DevilsFee_Diabolist_Trade`, and `LOW_Figaro_Assistant`. Exact active-line checks and byte-identical owner diff sections prove the complete repo-to-vanilla transformations: HarperQuarterMaster/FacePainter/BridgeTraderArt/FigaroAssistant restore dye-remover headers from repo `-5` to vanilla `-10`; BlacksmithCellarGrease restores the grease-bottle object's first parameter from 0 to 1; SteepsTraderArmor restores `T_ST_DyeRandom` from `7,1` to `10,1` plus the vanilla `-10` dye-remover tail; and DevilsFeeDiabolistTrade restores `T_ST_DyeVeryRare` from `3,1` to `5,1` plus the vanilla `-5` dye-remover tail. No other active-line change is allowed and no source block was deleted.
  Every individual and combined `ALL_7` mutation passed with zero errors/warnings. Actual post edges, nodes, ancestry, and ring/clothes metrics exactly match the reviewed repo-to-vanilla delta for every mutation. Combined ancestry has zero loss nodes and one expected gain node (the restored dye-remover route); ring direct/base/four/packaged remains **18/35/44/19**, clothes **18/38/48/20**, and packaged direct reach remains ring **18/18**, clothes **19/18**. All 18 common item refs retain valid definitions, and both restored vanilla-only dye-remover refs have shipped definitions. `graph-reach.log` ends `GRAPH_REACH_OK` and `item-sources.log` ends `ITEM_SOURCES_OK`.
  Strict collect is **2,140 = 558 extended / 18 dev / 1,564 skip**, zero uncurated; queue **196 resolved / 4 open**. A clean clone at `75782ce` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **93 → 86 tables / 724 → 669 refs**: seven removals containing 55 refs, no additions, and all 86 common blocks byte-identical. `TreasureTable.txt` changed **57,674 → 53,087 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **759 = 633 / 123 / 3**, Dev **777 = 633 / 138 / 6**, with the same seven findings. README regenerated canonically at **633 / 123 / 3**. Offline post-paks: Core 753,484 / Extended 788,769 / Dev 791,715 bytes; binary pak hashes are not deterministic. Evidence: `build/treasure-review/batch-102-set-c-skips/` (`BATCH_102_COMPARISON_OK`, `BATCH_102_ANALYSIS_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next diff review:** only four set-D rows remain (`MOO_InfernalTrader_Trade`, `WYR_Circus_KoboldMerchant`, `LOW_Hag`, and `LOW_SteelwatcherTitan_Extra`). Automatic skipping remains paused for explicit owner decisions. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 101 OWNER-DIFF REVIEW — five approved mixed-table skips restored to vanilla with exact delta proof; nothing installed.**
  The owner approved `skip` for `FOR_SchoolOgre_Smart_Corpse`, `FOR_ThayanCellar_Coffin_First`, `HAG_MuderousFrog_Pouch`, `GOB_Festivities_Trader_GoblinWeapons`, and `GOB_Festivities_Trader`. Exact active-line checks and byte-identical owner diff sections prove the complete repo-to-vanilla transformations: SchoolOgre restores the headband's forced `-1` header and removes the medium-armor addition; Thayan restores the poor-gold `1,1` header and removes the normal-gold plus random-ring additions; MuderousFrog restores the scroll `3,1` header and the vanilla gems tail; GoblinWeapons restores the TempHP-boots forced `-1` header and the vanilla `-10` dye-remover tail; and Festivities restores the music-instrument `3,1` header and the vanilla forced `-1` DoomHammer tail. No other active-line change is allowed and no source block was deleted.
  Every individual and combined `ALL_5` mutation passed with zero errors/warnings. Actual post edges, nodes, ancestry, and ring/clothes metrics exactly match the reviewed repo-to-vanilla delta for every mutation. Combined ancestry changes are 40 loss nodes and 9 gain nodes, all expected. Effective ring direct/base/four routes change **19/36/45 → 18/35/44**, packaged roots **20 → 19**, and packaged direct reach **19/19 → 18/18**; clothes remain **18/38/48**, packaged roots **20**, and packaged direct reach **19/18**. All 21 common item refs retain valid definitions, and both restored vanilla-only item refs (dye remover and DoomHammer) have shipped definitions. `graph-reach.log` ends `GRAPH_REACH_OK` and `item-sources.log` ends `ITEM_SOURCES_OK`.
  Strict collect is **2,133 = 558 extended / 18 dev / 1,557 skip**, zero uncurated; queue **189 resolved / 11 open**. A clean clone at `74a2467` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **98 → 93 tables / 763 → 724 refs**: five removals containing 39 refs, no additions, and all 93 common blocks byte-identical. `TreasureTable.txt` changed **60,807 → 57,674 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **766 = 633 / 130 / 3**, Dev **784 = 633 / 145 / 6**, with the same seven findings. README regenerated canonically at **633 / 130 / 3**. Offline post-paks: Core 754,059 / Extended 789,596 / Dev 792,157 bytes; binary pak hashes are not deterministic. Evidence: `build/treasure-review/batch-101-owner-approved-skips/` (`BATCH_101_COMPARISON_OK`, `BATCH_101_ANALYSIS_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next diff review:** 11 rows remain: seven set-C rows and four set-D rows. Automatic skipping remains paused; the owner decides from the extracted actual diffs. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 100 OWNER-DIFF REVIEW — one weaponsmith table explicitly kept Extended; content-neutral, nothing installed.**
  Automatic skipping remained paused for actual-diff review. The owner explicitly kept `DEN_Weaponsmith_Trade` as `extended`. Its reviewed repo diff changes the Hunting Shortbow and Safeguard Shield headers from forced `-1` to normal `1,1`, removes vanilla's `new subtable "-5"` plus `I_OBJ_Dye_Remover`, and adds an active `new subtable "0,65;1,1"` plus `T_Clothes_Magic_Random`. The adjacent `0,25`/4% text is only an inactive comment. This is an owner intent decision, not classifier or blame inference.
  Only one winner flag row was appended; no game-data source file changed. Strict collect is **2,128 = 558 extended / 18 dev / 1,552 skip**, zero uncurated; queue **184 resolved / 16 open**. Every pre/post generated and full-stage file is byte-identical for Core, Extended, and Dev; unlisted changed went **17 → 16** and the generator's listed Extended count went **533 → 534**. Extended/Dev remain **98 tables / 763 refs**, Core remains zero, and gates have 0 errors/warnings. Audits remain Core **220 new / 0 findings**, Extended **771 = 633 / 135 / 3**, Dev **789 = 633 / 150 / 6**, with the same seven findings. No pak rebuild or README change was needed. Evidence: `build/treasure-review/batch-100-weaponsmith-keep/` (`BATCH_100_COMPARISON_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent (`final-profile.log`). No push/PR/release authorization.
  **Next:** batch 101 applies the five owner-approved skips (`FOR_SchoolOgre_Smart_Corpse`, `FOR_ThayanCellar_Coffin_First`, `HAG_MuderousFrog_Pouch`, `GOB_Festivities_Trader_GoblinWeapons`, and `GOB_Festivities_Trader`). Then 11 set-C/D rows remain paused for explicit owner diff review. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 099 OWNER-DIFF REVIEW — four mixed ring/clothes tables restored to vanilla with exact delta proof; nothing installed.**
  The owner chose `skip` for `DEN_BardChest`, `DEN_GoblinHunt_RewardBag`, `FOR_UnfortunateGnome_MillCellarChest`, and `FOR_Spiders_Cocoon`. The analyzer proves the exact reviewed active-line transformations and byte-identical owner diff sections: three forced `-1` item headers return from repo `1,1`, the spider cocoon's `1,3; 2,1` header returns from `0,65;1,1`, and all repo-added ring/clothes objects are removed. No other active-line change is allowed and no source block was deleted.
  Every individual and combined mutation passed with zero errors/warnings. Actual post edges, nodes, ancestry, and ring/clothes metrics exactly match the reviewed repo-to-vanilla delta; there are zero gain nodes. Combined effective ring direct/base/four routes change **23/39/48 → 19/36/45**, clothes **22/41/51 → 18/38/48**, and packaged roots **24 → 20** for both. Packaged direct reach changes ring **23/23 → 19/19** and clothes **23/22 → 19/18**. All 11 common item refs retain valid definitions. `graph-reach.log` ends `GRAPH_REACH_OK` and `item-sources.log` ends `ITEM_SOURCES_OK`.
  Strict collect is **2,127 = 557 extended / 18 dev / 1,552 skip**, zero uncurated; queue **183 resolved / 17 open**. A clean clone at `fd35d36` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **102 → 98 tables / 792 → 763 refs**: four removals containing 29 refs, no additions, and all 98 common blocks byte-identical. `TreasureTable.txt` changed **62,843 → 60,807 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **771 = 633 / 135 / 3**, Dev **789 = 633 / 150 / 6**, with the same seven findings. Offline post-paks: Core 753,740 / Extended 790,111 / Dev 792,545 bytes. Evidence: `build/treasure-review/batch-099-mixed-ring-clothes-skips/` (`BATCH_099_COMPARISON_OK`, `BATCH_099_ANALYSIS_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next diff review:** 17 mixed rows remain in three small sets (6 + 7 + 4). Automatic skipping remains paused; the owner decides from the extracted actual diffs. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 098 OWNER-DIFF REVIEW — one approved repo-only hat route skipped; all other routes preserved, nothing installed.**
  The owner chose current-vanilla fallback for `LOW_DevilsFee_Diabolist_Trade_Magic`. The analyzed diff is byte-identical to the owner-reviewed report and proves an addition-only superset: the only active additions are `new subtable "-1"` and `I_MAG_Hat_Butler`; every vanilla active line is preserved in order. No source block was deleted and blame was not used as authorship proof.
  Both independent mutations passed with zero errors/warnings. The effective graph loses only the approved hat item's direct ancestry from this table: **zero other losses and zero gains**. Ring/clothes effective direct/base/four routes remain **23/39/48** and **22/41/51**; packaged direct reach remains **23/23** and **23/22**, with packaged roots **24 → 24**. All six common item refs retain identical vanilla fallback and valid definitions. The hat's repo-only route is intentionally removed, and the staged validator proves no dangling ref. `graph-reach.log` and `item-sources.log` end with their success markers.
  Strict collect is **2,123 = 557 extended / 18 dev / 1,548 skip**, zero uncurated; queue **179 resolved / 21 open**. A clean clone at `61e03a7` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **103 → 102 tables / 802 → 792 refs**: one removal containing 10 refs, no additions, and all 102 common blocks byte-identical. `TreasureTable.txt` changed **63,885 → 62,843 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **775 = 633 / 139 / 3**, Dev **793 = 633 / 154 / 6**, with the same seven findings. Offline post-paks: Core 753,931 / Extended 790,239 / Dev 792,994 bytes. Evidence: `build/treasure-review/batch-098-butler-hat-skip/` (`BATCH_098_COMPARISON_OK`, `BATCH_098_ANALYSIS_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next diff review:** the final 21 noncentral mixed-change rows remain. Automatic skipping remains paused; the owner decides from the extracted actual diffs. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 097 OWNER-DIFF REVIEW — six repo supersets explicitly kept Extended; content-neutral, nothing installed.**
  Automatic skipping remained paused for actual-diff review. The owner kept `MagicItems`, `TUT_BackupCambion_Reward`, `ST_DEN_Trader_Ranged_Arrows`, `FOR_SchoolOgre_DeadTiefling`, `FOR_SchoolOgre_Stash_Valuables`, and `FOR_Village_SleepingBugbear` as `extended`. Their additions are respectively a unique-magic-items roll; medium-combat-leader gold plus Exploration_Major `2,1`; an active `0,65;1,1` all-clothes route (the adjacent `0,25`/4% comment is inactive); a martial-weapon roll; guaranteed ring plus `0,65;1,1` all-clothes routes; and separate `0,1;1,1` ring and shoes routes. The owner separately chose vanilla for `LOW_DevilsFee_Diabolist_Trade_Magic`, handled as batch 098.
  Only six winner flag rows were appended; no game-data source file changed. Strict collect is **2,122 = 557 extended / 18 dev / 1,547 skip**, zero uncurated; queue **178 resolved / 22 open**. Pre/post generated and full-stage trees are byte-identical for Core, Extended, and Dev; unlisted changed went **28 → 22**. Extended/Dev remain **103 tables / 802 refs**, Core remains zero; gates have 0 errors/warnings. Audits remain Core **220 new / 0 findings**, Extended **776 = 633 / 140 / 3**, Dev **794 = 633 / 155 / 6**, with the same seven findings. No pak rebuild was needed. Evidence: `build/treasure-review/batch-097-superset-keeps/` (`BATCH_097_COMPARISON_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next:** batch 098 applies the already approved single butler-hat skip with independent graph/item proof; 21 mixed-change rows then remain paused for owner diff review. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 096 OWNER-DIFF REVIEW — nine post-import vanilla-subset skips with no route losses; nothing installed.**
  Automatic skipping remained paused while the owner reviewed the exact current-vanilla diffs. All nine repo blocks are proper ordered subsets with no repo-only object refs, and the owner chose `skip` for `GLO_Orin`, `CRE_Expeditioner_Trade`, `CRE_GithQuartermistress_Trade`, `CRE_Temple_Buried_Treasure`, `HAV_Thiefling_Trade`, `WYR_SharranInformer_Basic`, `WYR_SharessCaress_Bartender_Trade`, `WYR_FigaroSister_Trader`, and `LOW_FireworksHouse_BaniteClerk02`. Their source file is absent from `45d9f0a`; every target line blames `8c07e65` (post-import file/table addition), recorded as history rather than authorship proof. The analyzed sections are byte-identical to the owner-reviewed reports in `build/treasure-review/remaining-43/group-2-edited-subsets/`; no source block was deleted.
  Every individual and combined mutation passed with zero errors/warnings and **zero effective ancestry losses**. The combined mutation has 30 gains, all supported by current vanilla: Orin cloth, music instruments, dye remover, Revivify scrolls, temple gold/gems/utility scrolls, bartender gold, and both special arrows. No unrelated gain is allowed. Ring/clothes effective direct/base/four routes remain **23/39/48** and **22/41/51**; packaged direct reach remains **23/23** and **23/22**, with packaged roots **24 → 24**. All 29 existing valid item-ref checks remain defined, all five restored vanilla-only item refs have shipped definitions, and no pre-existing dangling ref is involved. `graph-reach.log` ends `GRAPH_REACH_OK`; `item-sources.log` ends `ITEM_SOURCES_OK`.
  Strict collect is **2,116 = 551 extended / 18 dev / 1,547 skip**, zero uncurated; queue **172 resolved / 28 open**. A clean clone at `51d797a` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **112 → 103 tables / 867 → 802 refs**: nine removals containing 65 refs, no additions, and all 103 common blocks byte-identical. `TreasureTable.txt` changed **69,536 → 63,885 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **776 = 633 / 140 / 3**, Dev **794 = 633 / 155 / 6**, with the same seven findings. Offline post-paks: Core 753,997 / Extended 790,431 / Dev 793,249 bytes. Evidence: `build/treasure-review/batch-096-owner-edited-subsets/` (`BATCH_096_COMPARISON_OK`, `BATCH_096_ANALYSIS_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next diff review:** 28 rows remain: seven repo supersets and 21 noncentral mixed changes. Automatic skipping remains paused; the owner decides from the extracted actual diffs. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 095 OWNER-DIFF REVIEW — six central Shared routes explicitly kept Extended; content-neutral, nothing installed.**
  At the owner's choice, automatic skipping is paused for actual-diff review. Read-only reports for all 43 then-open rows were extracted to `build/treasure-review/remaining-43/` (`REMAINING_43_DIFFS_OK`; flags/manifest hashes unchanged). The owner reviewed group 1 and kept `ST_LightArmor`, `ST_MediumArmor`, `EquipmentTrader_Melee_Magic`, `EquipmentTrader_BodyArmor_Light_Magic`, `EquipmentTrader_BodyArmor_Medium_Magic`, and `EquipmentTrader_BodyArmor_Heavy_Magic` as `extended`. The actual changes are: light armor drops `EndLevel "4"`; medium armor changes Breastplate weight 3 → 2; melee trader changes simple/martial rolls `2,1` → `1,1` and adds a finesse route; the three armor traders rewrite level bands and item routes (light 20 vs 6 vanilla ref occurrences, medium 26 vs 10, heavy 25 vs 8). These are explicit intent decisions, not classifier or blame inference.
  Only six winner flag rows were appended; no game-data source file changed. Strict collect is **2,107 = 551 extended / 18 dev / 1,538 skip**, zero uncurated; queue **163 resolved / 37 open**. Pre/post generated and full-stage trees are byte-identical for Core, Extended, and Dev; unlisted changed went **43 → 37**. Extended/Dev remain **112 tables / 867 refs**, Core remains zero; gates have 0 errors/warnings. Audits remain Core **220 new / 0 findings**, Extended **785 = 633 / 149 / 3**, Dev **803 = 633 / 164 / 6**, with the same seven findings. No pak rebuild was needed. Evidence: `build/treasure-review/batch-095-central-keeps/` (`BATCH_095_COMPARISON_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next diff review:** 37 rows remain: nine strict subsets with post-import edits, seven repo supersets, and 21 noncentral mixed changes. Automatic skipping remains paused; the owner decides from the extracted actual diffs. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 094 STRICT VANILLA-SUBSET SKIPS (2026-12-27) — five automatic restorations with no route losses; nothing installed.**
  Under the owner's standing automation instruction, batch 094 skipped `DEN_Volo_Trade`, `DEN_Thieflings_Pickpocket_Trade`, `PLA_ZhentarimTrader_Common`, `UND_KC_Trader_Utility`, and `UND_KC_Mimic`. Each repo block is byte-equivalent to its `45d9f0a` old-import block after newline normalization and is a proper ordered subset of current vanilla with no repo-only object refs. Thus skipping cannot remove repo-only content; it restores only current-vanilla lines. `ST_LightArmor` also matched the mechanical subset test but was explicitly excluded as a protected central route. Blame is not authorship proof; no source block was deleted.
  Every individual and combined mutation passed with zero errors/warnings and **zero effective ancestry losses**. Nine gained routes are all supported by the reference graph of current vanilla plus custom-only packaged tables: music instruments, dye remover, Revivify scrolls, and the mimic's gold/empty rolls. No unrelated gain is allowed by the gate. Ring/clothes effective direct/base/four routes remain **23/39/48** and **22/41/51**; packaged direct reach remains **23/23** and **23/22**. All 28 existing valid item definitions are preserved, and both restored dye-remover refs have shipped definitions. `graph-reach.log` ends `GRAPH_REACH_OK` and `item-sources.log` ends `ITEM_SOURCES_OK`.
  Strict collect is **2,101 = 545 extended / 18 dev / 1,538 skip**, zero uncurated; queue **157 resolved / 43 open**. A clean clone at `d74b848` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **117 → 112 tables / 920 → 867 refs**: five removals containing 53 refs, no additions, and all 112 common blocks byte-identical. `TreasureTable.txt` changed **73,767 → 69,536 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **785 = 633 / 149 / 3**, Dev **803 = 633 / 164 / 6**, with the same seven findings. Offline post-paks: Core 754,059 / Extended 791,265 / Dev 793,890 bytes. Evidence: `build/treasure-review/batch-094-vanilla-subsets/` (`BATCH_094_COMPARISON_OK`, `ITEM_SOURCES_OK`, `GRAPH_REACH_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Automatic safe-skip set exhausted:** 43 rows remain: six protected central Shared routes, nine strict subsets with post-import edits, 21 noncentral mixed changes, and seven repo supersets. These require an explicit keep/skip policy because authorship and intent cannot be inferred safely from classifier labels or blame. Automatic mode pauses at that boundary rather than guessing. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 093 UND T_-REF FORCED-ROLL SKIPS (2026-12-27) — 11 automatic restorations with effective-graph proof; nothing installed.**
  Under the owner's standing automation instruction, batch 093 skipped `UND_SeluneOutpost_Treasure`, `UND_PetrifiedDrow_Drow_Commander`, `UND_Tower_SecretCellar_RewardChest`, `UND_DeepGnome_Dead_TreasureNearMyco`, `UND_Duergar_Raft_Chest`, `UND_DrowDisguiseBooster`, `UND_KuoToa_MushroomChest`, `UND_KC_Thrinn`, `UND_KC_TrappedChasmChest`, `UND_KC_GargoyleTrap_Chest`, and `UND_KC_MerregonTreasure`. Each is an old-import (`45d9f0a`) exact forced `-1` → normal `1,1` header-only override with identical full object-category lines and outgoing `T_` refs. Blame is not authorship proof; no source block was deleted.
  Every individual and combined mutation passed with zero errors/warnings, **zero effective packaged+vanilla ancestry losses or gains**, and identical effective ring/clothes direct/base/four routes. All 12 valid item definitions survive identical vanilla fallback. Packaged direct reach remains **23/23** and **23/22**. Five packaged-root reductions are exactly skipped tables replaced by vanilla; effective roots remain ring **23/39/48** and clothes **22/41/51**. `graph-reach.log` ends `GRAPH_REACH_OK`.
  Strict collect is **2,096 = 545 extended / 18 dev / 1,533 skip**, zero uncurated; queue **152 resolved / 48 open**. A clean clone at `18f5fa1` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **128 → 117 tables / 947 → 920 refs**: 11 removals containing 27 refs, no additions, and all 117 common blocks byte-identical. `TreasureTable.txt` changed **76,556 → 73,767 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **790 = 633 / 154 / 3**, Dev **808 = 633 / 169 / 6**, with the same seven findings. Offline post-paks: Core 753,931 / Extended 791,713 / Dev 794,403 bytes. Evidence: `build/treasure-review/batch-093-tref-und/` (`BATCH_093_COMPARISON_OK`, `ITEM_SOURCES_OK`, `GRAPH_REACH_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next automatic review:** 48 content/behavior rows remain; no exact forced-header candidates are left. Review their actual diffs, history, dependents, and item sources in small groups. Do not automatically skip the six central Shared routes or unique/content-changing tables. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 092 EARLY T_-REF FORCED-ROLL SKIPS (2026-12-27) — nine automatic restorations with effective-graph proof; nothing installed.**
  Under the owner's standing automation instruction, batch 092 skipped `FOR_ShadowheartOM_Skeletons`, `FOR_VillageFightReward`, `FOR_Goblin_OverlookChest`, `HAG_WoodWoad_Chest`, `PLA_Cave_BanditChest`, `FOR_Spiders_ApprenticeSkeleton`, `FOR_Goblin_WarMapStash`, `PLA_Tavern_Chest_Guest`, and `GOB_Minthara_Chest`. Each is an old-import (`45d9f0a`) exact forced `-1` → normal `1,1` header-only override with identical full object-category lines. Unlike batches 090–091, these tables have outgoing `T_` refs, so the no-`T_` shortcut was not used. Blame is a review aid, not authorship proof; no source block was deleted.
  Every individual and combined mutation passed the staged gate with zero errors/warnings and the stronger effective packaged+vanilla graph gate: **zero ancestry losses or gains for every node**, with identical effective ring/clothes direct/base/four routes. All nine valid item definitions survive identical vanilla fallback. Packaged direct reach remains **23/23** and **23/22**. Four packaged-root reductions (`FOR_Goblin_OverlookChest`, `FOR_VillageFightReward`, `HAG_WoodWoad_Chest`, `PLA_Cave_BanditChest`) are exactly skipped tables replaced by vanilla; effective roots remain ring **23/39/48** and clothes **22/41/51** in the graph model. `graph-reach.log` ends `GRAPH_REACH_OK`.
  Strict collect is **2,085 = 545 extended / 18 dev / 1,522 skip**, zero uncurated; queue **141 resolved / 59 open**. A clean clone at `0a01d46` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **137 → 128 tables / 969 → 947 refs**: nine removals containing 22 refs, no additions, and all 128 common blocks byte-identical. `TreasureTable.txt` changed **78,741 → 76,556 bytes** only; all nine LSF round-trips match. Audits are Core **220 new / 0 findings**, Extended **801 = 633 / 165 / 3**, Dev **819 = 633 / 180 / 6**, with the same seven findings. Offline post-paks: Core 753,997 / Extended 792,225 / Dev 794,852 bytes. Evidence: `build/treasure-review/batch-092-tref-early/` (`comparison.log` ends `BATCH_092_COMPARISON_OK`; `item-sources.log` ends `ITEM_SOURCES_OK`). **32 tests pass**; source validation is 0 errors / 364 warnings. The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent. No push/PR/release authorization.
  **Next automatic review:** 59 open rows remain: 11 `UND_` header-only tables with outgoing `T_` refs and 48 content/behavior changes. The next small batch is the `UND_` graph-reviewed group; central Shared routes and unique content remain untouched. Seven audit findings, V5, gameplay verification, deferred vendor work, and beta leggings evidence remain separate open work.

- **BATCH 091 UND FORCED-ROLL SKIPS (2026-12-27) — eight automatic exact-pattern restorations; clean-HEAD comparison PASS, nothing installed.**
  Under the owner's standing automation instruction, batch 091 applied the same conservative
  precedent to `UND_MushroomHunter_QuestReward`,
  `UND_MycoVillage_BroodingSovereign_QuestReward`, `UND_Bulette`,
  `UND_SeluneOutpost_Paladin_Treasure`, `UND_LoneDuergar_QuestReward`,
  `UND_DuergarBlacksmith_Chest`, `UND_KC_AdamantineGolem`, and
  `UND_KC_Mimic_BardReward`. Each differs from current vanilla only by forced `-1` →
  normal `1,1` subtable headers; refs are identical and no block has an outgoing `T_` ref.
  All lines blame to `45d9f0a` (review aid, not authorship proof). No source block was
  deleted. Strict collect is **2,076 = 545 extended / 18 dev / 1,513 skip**, zero
  uncurated; queue **132 resolved / 68 open**. The 20 header-only tables with outgoing
  `T_` refs and 48 content/behavior changes remain open; all six central Shared routes
  remain untouched.
  A temporary clean clone at `0f2d4d5` supplied the true pre-build. Core listing/stage
  are byte-identical. Extended/Dev went **145 → 137 tables / 982 → 969 refs**: exactly
  eight removals containing 13 refs, no additions, and all 137 common blocks
  byte-identical. Ring/clothes reach remains **23/23** and **23/22**. All 13 valid item
  definitions are preserved through identical vanilla table fallback; gates remain zero
  errors / zero warnings. `TreasureTable.txt` is the only package-size change
  (**80,209 → 78,741 bytes**); all nine LSF round-trips match. Audits are Core **220 new /
  0 findings**, Extended **810 = 633 / 174 / 3**, Dev **828 = 633 / 189 / 6**, with the
  same seven findings. Offline post-paks: Core 754,122 / Extended 792,607 / Dev 795,299
  bytes. Evidence: `build/treasure-review/batch-091-und-forced/` (`comparison.log` ends
  `BATCH_091_COMPARISON_OK`; `item-sources.log` ends `ITEM_SOURCES_OK`). **32 tests pass**;
  source validation is 0 errors / 364 warnings and the diff check is clean. The live
  profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings
  `a7fecf7e…`, with Extended/Dev absent (`final-profile.log`). Nothing installed; no
  push/PR/release authorization.
  **Next automatic review:** 68 open rows remain: 20 header-only tables with outgoing
  `T_` refs and 48 content/behavior changes. No exact no-`T_` forced-header candidates
  remain. The next step is per-table graph and item-source analysis of the `T_` group;
  central routes and unique content will not be guessed away. Seven audit findings, V5,
  gameplay verification, deferred vendor work, and beta leggings evidence remain open.

- **BATCH 090 EARLY FORCED-ROLL SKIPS (2026-12-27) — nine automatic exact-pattern restorations; clean-HEAD comparison PASS, nothing installed.**
  Under the owner's standing automation instruction, batch 090 applied the established
  batch-089 precedent only to exact matches: `DEN_Volo_Adventure`, `GOB_DrowCommander`,
  `FOR_BlacksmithsCellar_FineWeapon`, `FOR_IncompleteMasterwork`,
  `PLA_ConflictedFlind_EA`, `PLA_Tollhouse_Secret_Chest`,
  `PLA_Tavern_SaveFlorrick_QuestReward`, `GOB_King_MagicItems`, and
  `GOB_PriestChanber_Chest`. Each repo block differs from current vanilla only by
  forced `-1` → normal `1,1` subtable headers; active refs are identical and there are
  no outgoing `T_` refs. All target lines blame to `45d9f0a` (old full-file import), which
  is a review aid, not authorship proof. No game-data source block was deleted.
  Strict collect is **2,068 = 545 extended / 18 dev / 1,505 skip**, zero uncurated;
  queue **124 resolved / 76 open**, all unlisted changed. Tables containing `T_` refs or
  other content/behavior changes were deliberately left open, including all six central
  Shared armor/trader routes.
  A temporary clean clone at `6f6cfcb` supplied the true pre-build. Core package listing
  and full stage are byte-identical. Extended/Dev atomic tables went **154 → 145** and
  refs **1,000 → 982**: exactly nine removals containing 18 refs, no additions, and all
  145 common blocks byte-identical. Ring/clothes reach remains **23/23** and **23/22**;
  the removed blocks have no outgoing `T_` refs, so selector graphs cannot change.
  Sixteen valid item definitions are preserved through identical vanilla table fallback.
  `I_GOB_DrowCommanderMace` and `I_FOR_IncompleteMasterwork_SussurShortbow` were already
  dangling in current vanilla; their removal reduces inherited warnings **2 → 0** and
  strands no previously working item. `TreasureTable.txt` is the only package-size change
  (**82,161 → 80,209 bytes**); extracted differences are only that file plus the three
  rebuilt LSF binaries, and all nine LSF pairs round-trip identically. Gates have zero
  errors; audits are Core **220 new / 0 findings**, Extended **818 = 633 / 182 / 3**, Dev
  **836 = 633 / 197 / 6**, with the same seven findings. Offline post-paks: Core 753,997 /
  Extended 792,864 / Dev 795,299 bytes; binary pak hashes are not deterministic. Evidence:
  `build/treasure-review/batch-090-early-forced/` (`comparison.log` ends
  `BATCH_090_COMPARISON_OK`; `item-sources.log` ends `ITEM_SOURCES_OK`). **32 tests pass**;
  source treasure validation is 0 errors / 364 warnings, observation links report 0
  problems, and the CRLF-aware diff check is clean. The live profile remains only Core
  **753,931 bytes**, SHA256 `492da4ba…`, modsettings `a7fecf7e…`, with Extended/Dev absent
  (`final-profile.log`). Nothing installed; no push/PR/release authorization.
  **Next automatic review:** 76 open rows remain. The inventory separates 20 header-only
  tables with outgoing `T_` refs and 48 content/behavior changes from the 17 exact
  no-`T_` candidates; the latter's remaining eight `UND_` tables are the next small batch.
  Central routes, unique content, seven audit findings, build gates, V5, gameplay
  verification, deferred vendor work, and the beta leggings report remain separate work.

- **BATCH 089 MYCONID REWARD SKIPS (2026-12-27) — two owner-approved forced-roll restorations; clean-HEAD comparison PASS, nothing installed.**
  The owner chose `skip` for `UND_MyconidRevenge_QuestReward_Evil` and
  `UND_MyconidRevenge_QuestReward_Good`. Each repo block is exactly current vanilla except
  its amulet header changing forced `-1` to normal `1,1`: `I_UND_MyconidAmulet_Evil` and
  `I_UND_MyconidAmulet_Good`, respectively. Fallback restores forced `-1`, which ignores
  level restrictions, and preserves each amulet's active ref and stats definition through
  vanilla. All table lines date to `45d9f0a` with no later edits, so intent is inconclusive;
  the owner explicitly chose skip. None has a text-table parent. No game-data source file
  changed; only two winner flag rows were appended. Strict collect is **2,059 = 545
  extended / 18 dev / 1,496 skip**, zero uncurated; queue **115 resolved / 85 open**, all
  unlisted changed.
  A temporary clean clone at `147cfee` supplied the true pre-build; post used the same
  HEAD plus only the approved curation edits. Core package listing and full stage are
  byte-identical. Extended/Dev atomic tables went **156 → 154** and refs **1,002 → 1,000**:
  exactly two one-ref removals, no additions, and all 154 common blocks byte-identical.
  Neither removed block contains a `T_` ref, so selector graphs cannot change; packaged
  ring/clothes reach remains **23/23** and **23/22**, with the current direct/base/four-root
  counts unchanged at ring **23/31/33** and clothes **22/32/33**. Comparison and
  `item-sources.log` (`ITEM_SOURCES_OK`) prove vanilla fallback preserves each amulet in
  its corresponding reward table, restores its forced `-1` header, and retains its stats
  definition. `TreasureTable.txt` is the only package-size change (**82,435 → 82,161
  bytes**); extracted differences are only that file plus the three rebuilt LSF binaries,
  and all nine LSF pairs round-trip identically. Generator unlisted changed went **87 →
  85**. Gates have 0 errors / 2 inherited warnings; audits are Core **220 new / 0
  findings**, Extended **827 = 633 / 191 / 3**, Dev **845 = 633 / 206 / 6**, with the same
  seven findings. Offline post-paks: Core 753,997 / Extended 793,122 / Dev 795,877 bytes;
  binary pak hashes are not expected to be deterministic. Evidence:
  `build/treasure-review/batch-089-myconid-rewards/` (`comparison.log` ends
  `BATCH_089_COMPARISON_OK`). **32 tests pass**; source treasure validation is 0 errors /
  364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean.
  The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings
  `a7fecf7e…`, with Extended/Dev absent (`final-profile.log`). Nothing installed; no
  push/PR/release authorization.
  **Next non-vendor work:** review the remaining **85** unlisted decisions in small batches
  (do not automatically skip the central armor routes), resolve the seven audit findings
  with the owner's exact values, add incremental curation/build gates, and run full V5.
  Gameplay verification also remains: honour-HP guardrails, despawn-all save+reload, and
  the `!chaos_despawn` console twin. Deferred vendor work and the beta leggings report
  remain open; Option-A HP clamp, Mephit reproduction, reporting/balance-split ideas, and
  eventual minimal-file migration stay separately parked.

- **BATCH 088 HARPY MIXED CURATION (2026-12-27) — one skip + two Extended keeps; clean-HEAD comparison and graph-invariance PASS, nothing installed.**
  The owner chose `skip` only for `DEN_Harpy_Corpse`, restoring current-vanilla
  `T_Gold_Meager` instead of `T_Gold_Pocket_Normal`. They kept `DEN_Harpy_Nest` and
  `DEN_Harpy_HiddenChest` as `extended`: Nest preserves the normal `1,1`
  `I_DEN_HarpyMeal_Nest_Ring_2` roll and its only active treasure source, while
  HiddenChest preserves the `0,65;1,1` ring-frequency-5/clothes-frequency-4 addition.
  Corpse/Nest's active replacements date to `45d9f0a`; HiddenChest's additions blame to
  `74e8a8d` / `183551c`. No game-data source file changed; only three winner flag rows
  were appended. Strict collect is **2,057 = 545 extended / 18 dev / 1,494 skip**, zero
  uncurated; queue **113 resolved / 87 open**, all unlisted changed.
  A temporary clean clone at `bed6a7a` supplied the true pre-build; post used the same
  HEAD plus only the approved curation edits. Core package listing and full stage are
  byte-identical. Extended/Dev atomic tables went **157 → 156** and refs **1,004 → 1,002**:
  exactly the corpse removal containing 2 refs, no additions, and all 156 common blocks
  byte-identical, including both keeps. Ring/clothes reach remains **23 occurrences / 23
  parents** and **23 / 22**. Independent graph analysis confirmed no direct/base/four-root
  changes: ring **23/31/33**, clothes **22/32/33**, with HiddenChest still a direct parent
  of both selectors (`graph-reach.log` ends `GRAPH_REACH_OK`). The new nest-ring stats
  entry remains packaged with exactly one active treasure parent, `DEN_Harpy_Nest`; no
  active old-ring ref was introduced. `TreasureTable.txt` is the only package-size change
  (**82,698 → 82,435 bytes**); extracted differences are only that file plus the three
  rebuilt LSF binaries, and all nine LSF pairs round-trip identically. Generator unlisted
  changed went **90 → 87**. Gates have 0 errors / 2 inherited warnings; audits are Core
  **220 new / 0 findings**, Extended **829 = 633 / 193 / 3**, Dev **847 = 633 / 208 / 6**,
  with the same seven findings. Offline post-paks: Core 753,675 / Extended 793,246 / Dev
  795,876 bytes; binary pak hashes are not expected to be deterministic. Evidence:
  `build/treasure-review/batch-088-harpy/` (`comparison.log` ends
  `BATCH_088_COMPARISON_OK`). **32 tests pass**; source treasure validation is 0 errors /
  364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean.
  The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings
  `a7fecf7e…`, with Extended/Dev absent (`final-profile.log`). Nothing installed; no
  push/PR/release authorization.
  **Next non-vendor work:** review the remaining **87** unlisted decisions in small batches
  (do not automatically skip the central armor routes), resolve the seven audit findings
  with the owner's exact values, add incremental curation/build gates, and run full V5.
  Gameplay verification also remains: honour-HP guardrails, despawn-all save+reload, and
  the `!chaos_despawn` console twin. Deferred vendor work and the beta leggings report
  remain open; Option-A HP clamp, Mephit reproduction, reporting/balance-split ideas, and
  eventual minimal-file migration stay separately parked.

- **BATCH 087 TRUE-SOUL TREASURE SKIPS (2026-12-27) — three owner-approved vanilla fallbacks; clean-HEAD offline comparison and graph-delta PASS, nothing installed.**
  The owner chose `skip` for `FOR_DeathOfATrueSoul_TrueSoul`,
  `FOR_DeathOfATrueSoul_Novice`, and `FOR_DeathOfATrueSoul_SeluneStash`, declining the
  proposed keeps/rebase. Fallback removes TrueSoul's `0,65;1,1` ring/clothes frequency-1
  roll, Novice's guaranteed `1,1` ring and `0,65;1,1` clothes frequency-1 rolls, and
  SeluneStash's `0,65;1,1` ring-frequency-5/clothes-frequency-4 roll while restoring its
  forced `-1` `I_MAG_LowHP_IgnoreAttackOfOpportunity_Amulet`. The additions blame to later
  owner commits `8c07e65` / `74e8a8d` / `183551c`; SeluneStash's amulet header dates to
  `45d9f0a`. The owner explicitly accepted full vanilla fallback and the resulting reach
  reduction. None has a text-table parent in repo, current vanilla, or the staged variant;
  this proves reference safety, not that the engine never calls them. No game-data source
  file changed; only three winner flag rows were appended. Strict collect is **2,054 =
  543 extended / 18 dev / 1,493 skip**, zero uncurated; queue **110 resolved / 90 open**,
  all unlisted changed.
  A temporary clean clone at `29321f5` supplied the true pre-build; post used the same
  HEAD plus only the approved curation edits. Core package listing and full stage are
  byte-identical. Extended/Dev atomic tables went **160 → 157** and refs **1,020 → 1,004**:
  exactly the three approved removals containing 5 + 5 + 6 refs, no additions, and all
  157 common blocks byte-identical. Packaged ring reach changed **26 occurrences / 26
  parents → 23 / 23**, clothes **26 / 25 → 23 / 22**. Independent mod-wins graph analysis
  proved the removed set is exactly those three tables in every scope: ring direct parents
  **26 → 23**, base roots **34 → 31**, four-layer roots **36 → 33**; clothes direct parents
  **25 → 22**, base roots **35 → 32**, four-layer roots **36 → 33** (`graph-reach.log` ends
  `GRAPH_REACH_OK`). `TreasureTable.txt` is the only package-size change (**84,021 →
  82,698 bytes**); extracted differences are only that file plus the three rebuilt LSF
  binaries, and all nine LSF pairs round-trip identically. Generator unlisted changed went
  **93 → 90**. Gates have 0 errors / 2 inherited warnings; audits are Core **220 new / 0
  findings**, Extended **830 = 633 / 194 / 3**, Dev **848 = 633 / 209 / 6**, with the same
  seven findings. Offline post-paks: Core 753,997 / Extended 793,248 / Dev 795,939 bytes;
  binary pak hashes are not expected to be deterministic. Evidence:
  `build/treasure-review/batch-087-true-soul/` (`comparison.log` ends
  `BATCH_087_COMPARISON_OK`). **32 tests pass**; source treasure validation is 0 errors /
  364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean.
  The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings
  `a7fecf7e…`, with Extended/Dev absent (`final-profile.log`). Nothing installed; no
  push/PR/release authorization.
  **Next non-vendor work:** review the remaining **90** unlisted decisions in small batches
  (do not automatically skip the central armor routes), resolve the seven audit findings
  with the owner's exact values, add incremental curation/build gates, and run full V5.
  Gameplay verification also remains: honour-HP guardrails, despawn-all save+reload, and
  the `!chaos_despawn` console twin. Deferred vendor work and the beta leggings report
  remain open; Option-A HP clamp, Mephit reproduction, reporting/balance-split ideas, and
  eventual minimal-file migration stay separately parked.

- **BATCH 086 DRUID TREASURE SKIPS (2026-12-27) — four owner-approved vanilla fallbacks; clean-HEAD offline comparison PASS, nothing installed.**
  The owner chose `skip` for `DEN_DruidTreasure_Potions`, `DEN_DruidTreasure_Poisons`,
  `DEN_DruidTreasure_Scrolls`, and `DEN_DruidTreasure_Equipment`. Fallback restores:
  vanilla `1,1` Animal Speaking/Greater Healing plus `T_Alchemy_Potion_Supply` (repo had
  `3,1`/`2,1` and omitted the supply roll); forced `-1` `I_OBJ_SerpentVenom` instead of
  normal `1,1` `T_Alchemy_Poison`; vanilla `1,1` Animal Friendship plus
  `T_Supply_Scrolls` instead of `2,1` and `I_OBJ_Scroll_HoldPerson`; and forced `-1`
  `I_UNI_RobeOfSummer` plus `T_Gold_Stash_Normal` instead of `1,1` and no gold roll. Jade
  is unchanged. None has a text-table parent in repo, current vanilla, or the staged
  variant; this proves reference safety, not that the engine never calls the tables. All
  lines date to `45d9f0a` with no later edits, so history is inconclusive; the owner
  explicitly chose skip. No game-data source file changed; only four winner flag rows
  were appended. Strict collect is **2,051 = 543 extended / 18 dev / 1,490 skip**, zero
  uncurated; queue **107 resolved / 93 open**, all unlisted changed.
  A temporary clean clone at `b0873b7` supplied the true pre-build; post used the same
  HEAD plus only the approved curation edits. Core package listing and full stage are
  byte-identical. Extended/Dev atomic tables went **164 → 160** and refs **1,030 → 1,020**:
  exactly the four approved removals containing 2 + 4 + 2 + 2 refs, no additions, and all
  160 common blocks byte-identical. Ring/clothes reach remains **26 occurrences / 26
  parents** and **26 / 25**. `TreasureTable.txt` is the only package-size change
  (**84,990 → 84,021 bytes**); extracted differences are only that file plus the three
  rebuilt LSF binaries, and all nine LSF pairs round-trip identically. Generator unlisted
  changed went **97 → 93**. Gates have 0 errors / 2 inherited warnings; audits are Core
  **220 new / 0 findings**, Extended **833 = 633 / 197 / 3**, Dev **851 = 633 / 212 / 6**,
  with the same seven findings. Offline post-paks: Core 753,931 / Extended 793,440 / Dev
  796,069 bytes; binary pak hashes are not expected to be deterministic. Evidence:
  `build/treasure-review/batch-086-druid-treasure/` (`comparison.log` ends
  `BATCH_086_COMPARISON_OK`). **32 tests pass**; source treasure validation is 0 errors /
  364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean.
  The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings
  `a7fecf7e…`, with Extended/Dev absent (`final-profile.log`). Nothing installed; no
  push/PR/release authorization.
  **Next non-vendor work:** review the remaining **93** unlisted decisions in small batches
  (do not automatically skip the central armor routes), resolve the seven audit findings
  with the owner's exact values, add incremental curation/build gates, and run full V5.
  Gameplay verification also remains: honour-HP guardrails, despawn-all save+reload, and
  the `!chaos_despawn` console twin. Deferred vendor work and the beta leggings report
  remain open; Option-A HP clamp, Mephit reproduction, reporting/balance-split ideas, and
  eventual minimal-file migration stay separately parked.

- **BATCH 085 GUARANTEED-DROP SKIPS (2026-12-27) — three owner-approved vanilla fallbacks; clean-HEAD offline comparison PASS, nothing installed.**
  The owner chose `skip` for `CHA_LooterBackpack`, `WLD_CHA_BanditLockpick`, and
  `DEN_CapturedGoblin`. The first two repo blocks are exactly current vanilla minus a
  guaranteed `I_OBJ_Kit_TrapDisarm` subtable, so fallback restores that kit. The captured-
  goblin block changes only `new subtable "-1"` to `"1,1"` for
  `I_DEN_CapturedGoblin_MurderDagger`; fallback restores the forced `-1` roll, which ignores
  level restrictions, instead of the normal level-restricted `1,1` roll. None has a text-table
  referrer in repo or current vanilla. History is inconclusive (all three shapes date to
  `45d9f0a`, version 1.1, with no later edits), but the owner explicitly chose skip. No
  game-data source file changed; only three winner flag rows were appended. Strict collect is
  **2,047 = 543 extended / 18 dev / 1,486 skip**, zero uncurated; queue **103 resolved / 97
  open**, all unlisted changed.
  A temporary clean clone at `5e8db29` supplied the true pre-build; post used the same HEAD
  plus only the approved curation edits. Core package listing and full stage are byte-identical.
  Extended/Dev atomic tables went **167 → 164** and refs **1,038 → 1,030**: exactly the three
  approved removals containing 5 + 2 + 1 refs, no additions, and all 164 common blocks
  byte-identical. Ring/clothes reach remains **26 occurrences / 26 parents** and **26 / 25**.
  `TreasureTable.txt` is the only package-size change (**85,706 → 84,990 bytes**); extracted
  differences are only that file plus the three rebuilt LSF binaries, and all nine LSF pairs
  round-trip identically. Generator unlisted changed went **100 → 97**. Gates have 0 errors /
  2 inherited warnings; audits are Core **220 new / 0 findings**, Extended **837 = 633 / 201 /
  3**, Dev **855 = 633 / 216 / 6**, with the same seven findings. Offline paks: Core 754,059 /
  Extended 793,505 / Dev 795,939 bytes; binary pak hashes are not expected to be deterministic.
  Evidence: `build/treasure-review/batch-085-guaranteed-drops/` (`comparison.log` ends
  `BATCH_085_COMPARISON_OK`). **32 tests pass**; source treasure validation is 0 errors /
  364 warnings, observation links report 0 problems, and the CRLF-aware diff check is clean.
  The live profile remains only Core **753,931 bytes**, SHA256 `492da4ba…`, modsettings
  `a7fecf7e…`, with Extended/Dev absent (`final-profile.log`). Nothing installed; no
  push/PR/release authorization.
  **Next non-vendor work:** review the remaining **97** unlisted decisions in small batches (do
  not automatically skip the central armor routes), resolve the seven audit findings with the
  owner's exact values, add incremental curation/build gates, and run full V5. Gameplay
  verification also remains: honour-HP guardrails, despawn-all save+reload, and the
  `!chaos_despawn` console twin. Deferred vendor work and the beta leggings report remain open;
  Option-A HP clamp, Mephit reproduction, reporting/balance-split ideas, and eventual minimal-
  file migration stay separately parked.

- **BATCH 084 TUTORIAL LOOT KEEPS (2026-12-27) — seven owner-approved Extended keeps; content-neutral comparison PASS, no pak rebuild needed.**
  The owner kept `TUT_Imp_Handaxe`, `TUT_Imp_Scimitar`, `TUT_Imp_Crossbow`,
  `TUT_Imp_Dagger`, `TUT_Mindflayer_Dead`, `TUT_Victim_Generic`, and
  `TUT_Chest_Potions` as `extended`. Every complete repo block is exactly current
  vanilla plus its documented additions from owner commit `74e8a8d`: the four imp
  healing-potion rolls and `0,5;1,1` magic drops, Mindflayer's guaranteed roll,
  Victim's `0,2;1,1` roll, and the potion chest's `0,5;1,1` roll. No game-data source
  file changed; only seven winner flag rows were appended. Strict collect is **2,044 =
  543 extended / 18 dev / 1,483 skip**, zero uncurated; queue **100 resolved / 100 open**,
  all unlisted changed.
  A clean clone at `1b8a3c3` supplied the pre-build. Every generated and full-stage file
  is byte-identical for Core/Extended/Dev, so no pak rebuild is needed. Generator
  unlisted changed went 107 → 100; staged counts, gates, audits, and ring/clothes reach
  are unchanged: Extended/Dev **167 tables / 1,038 refs / 0 errors / 2 inherited
  warnings**, Extended **840 = 633 / 204 / 3**, Dev **858 = 633 / 219 / 6**. **32 tests
  pass** and observation links report 0 problems. Evidence:
  `build/treasure-review/batch-084-tutorial/` (`comparison.log` ends
  `BATCH_084_COMPARISON_OK`). Nothing installed; no push/PR/release authorization.

- **BATCH 083 GOBLIN CORPSE KEEPS (2026-12-27) — two owner-approved Extended keeps; content-neutral comparison PASS, no pak rebuild needed.**
  The owner kept `GOB_Goblin_Generic_Common` and `GOB_Goblin_Generic_Rare` as
  `extended`. Each complete repo block is exactly current vanilla plus the documented
  `0,65;1,1` subtable, `T_FOR_Random_Ring` frequency 5, and
  `T_Clothes_Magic_Random` frequency 4 from owner commits `74e8a8d` / `183551c`.
  No game-data source file changed; only two winner flag rows were appended. Strict
  collect is **2,037 = 536 extended / 18 dev / 1,483 skip**, zero uncurated; queue
  **93 resolved / 107 open**, all unlisted changed.
  A clean clone at `456cc93` supplied the pre-build and the main worktree the post-build.
  Every generated and full-stage file is byte-identical for Core/Extended/Dev (Core's
  absent generated directory correctly means zero emitted files), so no pak rebuild is
  needed. Generator unlisted changed went 109 → 107; staged counts, gates, and audits are
  unchanged: Extended/Dev **167 tables / 1,038 refs / 0 errors / 2 inherited warnings**,
  Extended **840 = 633 / 204 / 3**, Dev **858 = 633 / 219 / 6**. Ring/clothes reach is
  unchanged at 26/26 and 26/25. **32 tests pass** and observation links report 0 problems.
  Evidence: `build/treasure-review/batch-083-goblin/` (`comparison.log` ends
  `BATCH_083_COMPARISON_OK`). Nothing installed; no push/PR/release authorization.

- **BATCH 082 EXPLORATION POOLS (2026-12-27) — five owner-approved decisions applied; clean-HEAD offline comparison PASS, nothing installed.**
  The owner approved `skip` for `Exploration_Minor_DoublingPack` and
  `Exploration_Minor_GuaranteedSinglePack` (source blocks untouched), complete
  current-vanilla rebases plus only the documented `0,200;1,1` ring/clothes roll for
  `Exploration_Minor` and `Exploration_Major`, and keeping `Exploration_Additional`
  byte-identical. Together, these decisions restore current-vanilla drop
  counts/frequencies and the newer `Exploration_Minor_AdditionalGold`,
  `Exploration_Minor_Ingredients`, and `Exploration_Major_Ingredients` routes while
  preserving owner commits `74e8a8d` /
  `183551c`. Strict collect is **2,035 = 534 extended / 18 dev / 1,483 skip**, zero
  uncurated; queue **91 resolved / 109 open**, all unlisted changed.
  A temporary clean clone at `da86aa2` supplied the true pre-build; post used the same
  HEAD with only the approved edits. Core stage/package listing are byte-identical.
  Extended/Dev tables went **169 → 167** and refs **1,043 → 1,038**: exactly two removals
  (5 refs) plus two reference-count-neutral rebases. All 165 non-rebased common blocks
  (including Additional) are byte-identical; ring reach remains **26 occurrences / 26
  parents**, clothes **26 / 25**. `TreasureTable.txt` is the only package-size change (86,132 → 85,706
  bytes), and all nine LSF pairs round-trip identically. Gates have 0 errors / 2
  inherited warnings. Audits: Core **220 new / 0 findings**, Extended **840 = 633 / 204
  / 3**, Dev **858 = 633 / 219 / 6**, same seven findings. **32 tests pass**; source
  treasure validation is identical pre/post at 0 errors / 364 warnings; observation
  links report 0 problems. Offline paks: Core 754,059 / Extended 793,696 / Dev 796,387
  bytes. Evidence: `build/treasure-review/batch-082-exploration/` (`comparison.log` ends
  `BATCH_082_COMPARISON_OK`). No push/PR/release authorization.

- **BATCH 081 SUPPLIES/AUTOMATON/BOOK SKIPS (2026-12-27) — six owner-approved vanilla fallbacks applied; offline comparison PASS, nothing installed.**
  The owner chose `skip` for `GEN_AutomatonPart`, `GEN_Book_Alchemy`,
  `Supply_Alcohol_Cheap`, `Supply_Alcohol`, `Supply_Alcohol_Light`, and
  `Supplies_Vendor_Fish`; all six have current-vanilla fallbacks. Only winner flag rows
  were appended — no source blocks were deleted. Strict collect is now **2,030 = 531
  extended / 18 dev / 1,481 skip**, zero uncurated; the queue is **86 resolved / 114
  open**, all unlisted changed.
  Fresh same-HEAD pre/post Core/Extended/Dev builds and staged gates passed. Core stage
  and package listing are byte-identical. Extended/Dev atomic tables went **175 → 169**
  and refs **1,075 → 1,043**: exactly the six approved removals and their 32 refs, with
  all 169 common tables byte-identical and no additions. Gates have 0 errors / 2
  inherited warnings. Audits: Core **220 new / 0 findings**, Extended **842 = 633 / 206
  / 3**, Dev **860 = 633 / 221 / 6**, same seven findings. All nine LSF pairs round-trip
  to identical LSX. Offline paks are Core 754,059 / Extended 793,569 / Dev 796,260
  bytes; binary pak hashes are not expected to be deterministic. Evidence:
  `build/treasure-review/batch-081-supplies/` (`comparison.log` ends
  `BATCH_081_COMPARISON_OK`). No push/PR/build-release authorization.

- **ARRON NECKLACE-ISOLATION PROBE (observation 025, 2026-12-27) — CLEAN POSITIVE for remaining necklace-chain sufficiency; exact Core restored.**
  Temporary Extended artifact 794,144 bytes, SHA256 `2e3b1ebc…`, omitted only the
  packaged `ST_DEN_Trader_Ranged_Arrows` override; Arron's parent and armor/necklace
  tables were unchanged and source was restored byte-for-byte. Offline review PASS:
  175 → 174 tables with 174 byte-identical common tables, no Arron all-clothes route
  in the mod-wins graph, and 24 other packaged `Clothes_Magic_Random` referrers still
  present. Strict collect remains 2,024 = 531/18/1,475.
  Live load gate passed with exact hash, fresh logs, `!chaos_root` 1958, and all
  **19 ordered Folder+UUID entries**. On disposable level-7 save `Wilderness` at DEN,
  the initial Dexterity Burnished Necklace (`ARM_Zeth_DEX_Necklace_1`) was baseline
  only. The owner bought that necklace 1→0 and one Revivify 3→2, then proved depletion
  persisted on reload. After exactly one full long rest, all controls regenerated
  (Revivify 3 / torches 2 / tools 4 / kits 5) and a **new Bronze Pendant — Uncommon,
  Constitution +1, exact description/root — matched `ARM_Zeth_CON_Necklace_1`**.
  No other custom wearable categories appeared; the owner confirmed the command was
  `!chaos_root` and no probe/despawn command or combat occurred.
  **Conclusion:** Arron's remaining `DEN_Entrance_Trade` → armor → magic-armor →
  necklace-wrapper → `ST_ClothArmor_Necklace` chain is live and sufficient at level 7.
  This does not prove initial-stock origin, approved-build all-clothes behavior or
  contribution, Danthelon/LOW wiring, or any rate. Vendor attribution now explicitly
  requires no selling/undocumented transactions and a current-vanilla root-sharing
  tooltip collision check; identical/unresolved collisions are ambiguous.
  `RESTORE_OK` at 2026-12-27T18:50:22Z plus independent cmp/Divine checks: only Core
  753,931 bytes / `492da4ba…` remains, modsettings `a7fecf7e…`, Extended/Dev absent,
  all backup files byte-identical. Evidence: `build/treasure-review/arron-necklace-probe/`
  (`positive-conclusion.txt`, `owner-results.md`) and observation 025.
  **Beta scheduling note (owner, 2026-12-27):** the current vendor state is accepted
  for the beta tester; confirmed Arron is his primary trader until level 5–7, leaving
  time for a later vendor round. Further vendor testing is **deferred, not cancelled or
  marked complete**: revisit approved-low% Danthelon/LOW stock/rate, the necklace and
  DEN_Weaponsmith rolls plus all-clothes routes, remaining wearable/drop coverage, and
  full V5 before calling vendor coverage complete for public release.
  **Next non-vendor work:** review the 100 unlisted decisions, resolve the seven audit
  findings with the owner's exact values, add incremental curation/build gates, and run
  full V5. Current gameplay verification also remains: the beta tester's honour-HP
  reports for the shipped v4.1 guardrails, plus despawn-all save+reload and the
  `!chaos_despawn` console twin. Option-A HP clamp stays deferred pending a MaxHp probe
  and tiered negative-`IncreaseMaxHP` statuses. Reporting/balance-split ideas remain
  parked separately. No push/PR authorized.

- **ARRON GUARANTEED VENDOR PROBE (observation 024, 2026-12-27) — POSITIVE live vendor route; exact Core restored.**
  Temporary Extended artifact 794,146 bytes, SHA256 `82aae231…`, emitted a complete
  atomic current-vanilla union of Arron's actual `DEN_Entrance_Trade` parent plus only
  a guaranteed `T_FOR_Random_Ring` roll. Fresh re-extraction proved all 175 approved
  common tables byte-identical and the effective Arron diff exactly two lines; source
  was restored immediately and strict collect remained 2,024 = 531/18/1,475.
  Load gate PASS: exact hash, fresh client/server logs, `!chaos_root` 1958, and all
  **19 active Folder+UUID module entries** matching backup. Do not blindly Enable all:
  `ModFixer.pak` is present but inactive.
  Initial custom Amethyst/Tarnished stock was baseline only. On disposable level-7 save
  `Tav - Quicksave 347 - Wilderness`, the owner bought one Revivify scroll and the one
  custom Amethyst ring (3→2 and 1→0), saved, took one long rest, saved/reloaded, and
  verified every step including purchase persistence. Controls regenerated (Revivify 3,
  torches 2). A **new Dark Ring — Rare, Constitution +2, Proficiency in Constitution
  Saving Throws, exact custom root description — matched `FOR_Random_Ring_Con_2`**.
  The six-variant pool makes the changed ability valid; it also rules out simple
  rollback of the bought Cha ring. Burnished Necklace matched `ARM_Zeth_CHA_Necklace_1`,
  but no specific necklace route is attributed.
  **Conclusion:** actual post-reset vendor stock proves Arron's live route and the
  temporary guaranteed parent override. It does not prove initial stock origin,
  Danthelon/LOW wiring, approved `0,65;1,1` behavior, or a live rate. No direct
  GenerateTreasure call was needed. Other mods remain outside the offline graph.
  After explicit closed/restore confirmation, `RESTORE_OK`: only Core 753,931 bytes,
  SHA256 `492da4ba…`, remains; modsettings `a7fecf7e…`; Extended/Dev absent and both
  match backup byte-for-byte. Evidence: `build/treasure-review/arron-vendor-probe/`
  and observation 024. **Next:** approved-low% Danthelon/LOW stock still needs an
  accessible authorized vendor/save; continue the necklace/duplicate route, remaining
  wearable coverage, 120 unlisted decisions, seven audit findings, and full V5.

- **APPROVED LOW% RING-TRADER SMOKE TEST (observation 023, 2026-12-27) — load/call controls passed; two valid misses; no positive ring/vendor proof; exact Core restored.**
  The exact approved Extended artifact (793,890 bytes, SHA256 `2d380d91…`) was installed
  directly without rebuilding. Load gate PASS: fresh Chaos bootstrap and Extender Runtime
  logs, live `ModuleShortDesc` UUID `d5afd252-…`, and `!chaos_root` logged **1958 REGISTERED**.
  The console's `Schematic` proxy warning was not the result or a load failure. Vendor phase
  was not performed because the owner has no Danthelon access; **actual vendor wiring/stock
  remains unverified**.
  Host `c7c13742-bacd-460a-8f65-f864fe41f255`, level 7. Danthelon at explicit level 7 produced
  **85 items including 3 trap-disarm kits**, but no ring; the guaranteed output proves execution,
  so this is a **valid probable miss**. The uncommon +1 Charisma necklace is a separate clothing
  route, not a ring witness. After a clean reload, LOW produced normal gold/gems/jewels only and
  no green/blue items: a second **valid probable miss**. Two misses do not measure or contradict
  nominal 1/66; neither produced a positive approved-low% ring witness. Later reloads without
  documented fresh calls/controls are not counted as trials.
  Owner explicitly confirmed BG3 closed. The exact fresh Core backup was restored (753,931 bytes,
  SHA256 `492da4ba…`), modsettings matched byte-for-byte, and Extended/Dev are absent. Observation
  023 and its final log are captured; link check reports zero problems. Load-gate snapshots and
  verbatim owner results are under `build/treasure-review/ring-approved-vendor-verification/phase1/`.
  **Next:** choose an accessible vendor/save for actual stock verification; any further probe needs
  separate authorization. Then the necklace guaranteed/duplicate route, remaining wearable coverage,
  and the 120 unlisted decisions.

- **EXISTING-VANILLA TREASURE-TABLE OVERRIDE PROVEN (observation 022, 2026-12-27) — temporary guaranteed Danthelon probe; exact Core restored.**
  One raw-client `Osi.GenerateTreasure` roll of `WYR_Danthelon_Trader` at explicit
  level 7 generated **85 items**, including a **blue/Rare +2 Charisma custom ring**
  and 3 Revivify scrolls. Vanilla Danthelon has no `T_FOR_Random_Ring`, so the custom
  ring is decisive proof that an existing-vanilla table override loaded from the pak.
  Revivify is secondary because vanilla fallback also has that subtable.
  The probe pak (SHA256 `7c847ed7…`) differed from the approved build by exactly one
  line: Danthelon `0,65;1,1` → `1,1`; the other 174 tables were identical. The source
  table was restored before installation and matched `2fc630a`; this follow-up changes
  docs only. **The approved
  `0,65;1,1` build and its probability remain untested in-game, and actual vendor
  wiring/stock remains unverified.** The profile was restored to the exact Core pak
  (753,931 bytes, SHA256 `492da4ba…`), with modsettings unchanged. Observation 022
  and its log are captured under `docs/disposable-text/`; link check reports zero
  problems. No content changed and no pak rebuild is needed. **Next:** approved-low%
  and actual vendor-stock verification, the necklace guaranteed/duplicate route,
  remaining wearable coverage, then the 120 unlisted decisions.

- **RING TRADER STOCK + TREASURE/BOUNDARY PROBES (2026-12-27, `feat/override-file-probe`) — 2 extended table overrides; 120 decisions open.**
  Owner approved `0,65;1,1` (about 1.52%) `T_FOR_Random_Ring` stock in
  `LOW_JewelTrader` and `WYR_Danthelon_Trader`, both `extended`. LOW was identical
  to current vanilla. Danthelon's whole-table review found only a missing
  current-vanilla guaranteed `T_EquipmentTrader_RevivifyScrolls` subtable; the owner
  explicitly approved restoring it. The final diff of EACH table against current
  vanilla is only the two ring lines. No necklace or clothes-parent routes changed.
  Live observation 021 on Extended proved own-module loading of **new custom**
  treasure tables (not existing-vanilla redefinitions) and raw-client
  `Osi.GenerateTreasure`: a custom `FOR_Random_Ring` roll produced a
  real +1 Strength ring, and argument 3 set the treasure level independently of the
  level-7 characters. Raw-console repeat suppression followed the inventory recipient
  in this probe session: a fresh recipient or clean reload was required, while finder
  reuse worked. That is a probe-harness caveat, not normal chest/corpse/vendor loot
  semantics. Raw client calls do not appear in the server Chaos log.
  Boundary results: `ST_ClothArmor_Shoes` level 5 gave one green/+1 pair; level 8 gave
  **two** pairs (green/+1 and blue/+2). `Clothes_Magic_Random` level 13 gave one
  green/+1 Charisma necklace; level 14 gave **two** blue/+2 items (Wisdom necklace and
  Constitution clothes). Overlapping guaranteed subtables therefore rolled
  independently in both tables. The owner chose **KEEP this multi-item behavior for
  this PR**; no band edits were made. Boots level 8 and robe levels 4/7/9/12/22+ were
  not individually probed. Actual binary encounter wiring and vendor stock remain
  unverified.
  Strict collect is **2,024 rows = 531 extended / 18 dev / 1,475 skip**, zero
  uncurated or stale. Queue accounting is **80 resolved / 120 open**, all unlisted.
  Core stage is byte-identical; Extended/Dev change only `TreasureTable.txt`:
  **174 → 175 tables / 1,069 → 1,075 refs**, adding only LOW and changing only
  Danthelon among common tables; the other 173 common tables are byte-identical.
  Both gates have **0 errors / 2 inherited warnings**. Audits: Core **220 new / 0
  findings**; Extended **848 = 633 / 212 / 3**; Dev **866 = 633 / 227 / 6**, with the
  same seven findings. **32 tests pass**; README regenerated at **633 / 212 / 3**.
  Offline paks retain **34 / 42 / 42 entries**, and all nine `.lsf` round-trips match.
  **The profile was restored to the exact pre-probe Core pak** (753,931 bytes,
  SHA256 `492da4ba…`); the new ring-trader paks are NOT installed. Evidence:
  `build/treasure-review/ring-trader-final/` and observation 021. **Next:** an
  existing-vanilla treasure-table override probe (Danthelon's restored guaranteed
  RevivifyScrolls roll is the positive witness), a live vendor wiring/stock verification
  plan, the necklace guaranteed/duplicate route,
  remaining wrapper/parent coverage, then the 120 unlisted decisions.

- **FOUR CLOTH-ARMOR ROUTES REAFFIRMED (2026-12-27, `feat/override-file-probe`) — 4 extended keeps; 121 decisions open, all unlisted.**
  Owner kept `ST_ClothArmor_Shoes`, `ST_ClothArmor_Boots`, `ST_ClothArmor`, and
  `EquipmentTrader_BodyArmor_Cloth_Magic` as `extended`, with boundary/vendor
  behavior explicitly left in the pre-PR design task. No flags, manifest rows,
  source files, or generated content changed. All 23 `ARM_Robe_Body_*` items have
  `ST_ClothArmor` as their only readable direct source, even including vanilla
  fallback. Shoes/boots items retain three direct references, but removal would
  lose their DisplayCase route. Every clean removal closure pulls in prior-kept
  parents; the combined eight-table closure strands all 23 robes and reverses two
  prior parent keeps plus two resolved wrappers, so it was not chosen.
  The design task now also records on-paper band overlaps: shoes/boots at level 8
  and robes at levels 4, 7, 9, 12, and 22+. `EndLevel` is inclusive per Larian's
  document; actual boundary behavior is not in-game proven. Guaranteed vendor rolls
  remain design inputs, not certified behavior.
  Strict collect remains **2,022 rows = 529 extended / 18 dev / 1,475 skip**, zero
  uncurated, with byte-identical flags + manifest. All Core/Extended/Dev stages are
  byte-identical, so no pak rebuild was needed. Queue accounting is **79 resolved /
  121 open = 121 unlisted changed + 0 listed**. Gates remain **174 tables / 1,069
  refs / 0 errors / 2 inherited warnings**. Audits remain Core **220 new / 0
  findings**, Extended **847 = 633 / 211 / 3**, Dev **865 = 633 / 226 / 6**, with
  the same seven findings in Extended/Dev. **32 tests pass**. No install/switch/push.
  **Next:** the expanded pre-PR design and in-game verification task, then the 121
  unlisted owner decisions; post-relocation validation needs separate authorization.

- **NECKLACE/RING ROUTES KEPT; UNIQUE CHEST OVERRIDES SKIPPED (2026-12-27, `feat/override-file-probe`) — 2 skips + 8 extended keeps; 125 decisions open.**
  Owner approved skipping `UND_Tower_RingArcana_Chest` and
  `UND_Tower_AmuletDetectThoughts_Chest`, restoring current-vanilla forced `-1`
  drops instead of the repo's normal `1,1` rolls. The unique item stats are
  unchanged. Their level-1 stats/root chains have no positive `LevelOverride`,
  but that is not in-game proof that the old edit was a no-op. No source block
  was deleted. Owner also reaffirmed six custom necklace vendor tables,
  `FOR_Random_Ring`, and `Clothes_Magic_Random` as `extended`; those eight keeps
  have no flag diff, and the prior trader/shield/WLD routes are untouched.
  The pre-PR task now explicitly includes custom-ring trader stock (the readable
  ring graph currently has zero name-based trader roots), the necklace vendor's
  guaranteed `1,1` and DEN's duplicate route, and the level-14+ all-clothes double
  roll. Ring-only parents lack `T_Clothes_Magic_Random`: Thayan has no clothes
  roll; the bugbear has a separate 50% shoes-only roll.
  Flags + manifest are **2,022 rows = 529 extended / 18 dev / 1,475 skip**, zero
  uncurated; only the two skip rows were added. Queue accounting is **75 resolved /
  125 open = 121 unlisted changed + 4 listed extended**. The four remaining listed
  rows are `ST_ClothArmor_Shoes`, `ST_ClothArmor_Boots`, `ST_ClothArmor`, and
  `EquipmentTrader_BodyArmor_Cloth_Magic`.
  Core is byte-identical. Extended/Dev remove exactly the two chest overrides:
  **176 → 174 tables / 1,073 → 1,069 refs**, with every common table byte-identical;
  packaged `TreasureTable.txt` is **88,214 → 87,801 bytes**. Both gates report
  **0 errors / 2 inherited warnings**. Audits: Core **220 new / 0 findings**;
  Extended **847 = 633 / 211 / 3**; Dev **865 = 633 / 226 / 6**, with the same
  seven findings in Extended/Dev. **32 tests pass**; README regenerated at
  **633 / 211 / 3**. Offline paks retain **34 / 42 / 42 entries**; extracted
  non-LSF changes are limited to `TreasureTable.txt`, and all nine `.lsf`
  round-trips match. No install/switch/push. **Next:** the expanded pre-PR design
  and in-game verification task plus the remaining 125 owner decisions;
  post-relocation in-game validation still needs separate authorization.

- **CLOTHES ALTERNATE ROUTES RESOLVED AS COVERED (2026-12-27, `feat/override-file-probe`) — 22 extended keeps; 135 decisions open; pre-PR coverage task recorded.**
  Owner chose **Resolved + task** for the 12 body/cloak tables and ten orphan-leaf
  tables reviewed together. All 22 remain `extended`: this is not a skip/delete
  ruling. It resolves item coverage, not every intended drop/trader route and not
  in-game behavior. All 60 stat-boost wearables are direct entries in the live
  `Clothes_Magic_Random` pool (**60 direct items / 26 occurrences / 25 parents /
  35 vanilla-root reachers**). Two trader-like direct parents,
  `DEN_Weaponsmith_Trade` and `ST_DEN_Trader_Ranged_Arrows`, roll that pool with
  `0,65;1,1` (about 1.5%).
  The recorded pre-PR task is to finish and verify the remaining coverage using
  `Clothes_Magic_Random` as the canonical pool and the ring route as the model:
  body/cloak/shoes/boots per-slot vendor wrappers are still unwired; the necklace
  vendor route uses guaranteed `1,1`, not a low-percent roll; and ring-only parents
  `FOR_ThayanCellar_Coffin_First` and `FOR_Village_SleepingBugbear` lack
  `T_Clothes_Magic_Random` injections (Thayan has none; the bugbear has a separate
  shoes-only roll). Avoid duplicate rolls, preserve tier level gating, run the staged
  reference gate, and verify actual drops and vendor stock in-game before PR.
  Strict collect remains **2,020 rows = 529 extended / 18 dev / 1,473 skip**, zero
  uncurated, with byte-identical flags + manifest. All Core/Extended/Dev generated
  stages are byte-identical to the shoes/boots baseline, so no content rebuild is
  needed. Queue accounting is **65 resolved / 135 open = 123 unlisted changed + 12
  earlier-listed `extended`**. The remaining 12 listed rows include the necklace
  chain, `Clothes_Magic_Random`, and `FOR_Random_Ring`; those were not swept into
  this ruling. Final gates: Extended **13 files / 600 entries**, Dev **13 / 618**;
  both have **176 tables / 1,073 refs / 0 errors / 2 inherited warnings**. Audits:
  Core **220 new / 0 findings**; Extended **849 = 633 / 213 / 3**; Dev **867 =
  633 / 228 / 6**, with the same seven findings in Extended/Dev. **32 tests pass**.
  Original `review.tsv` is preserved; retired rows and the new queue are under
  `build/treasure-review/clothes-coverage-*`. No install/switch/push. **Next:**
  the pre-PR wearable coverage task and the remaining 135 owner decisions;
  post-relocation in-game validation still needs separate authorization.

- **SHOES/BOOTS ROUTE REAFFIRMED (2026-12-27, `feat/override-file-probe`) — 8 extended keeps; 157 decisions open.**
  Owner reaffirmed `Clothes_Variation_Shoes_Magic`,
  `Clothes_Variation_Shoes_Magic_2`, `Clothes_Variation_Boots_Magic`,
  `Clothes_Variation_Boots_Magic_2`, `Clothes_Magic_Shoes_Random`,
  `Clothes_Magic_Shoes_Random_2`, `Clothes_Magic_Boots_Random`, and
  `Clothes_Magic_Boots_Random_2` as `extended`. All eight rows were already
  correct, so flags, manifest, source files, and generated content are unchanged.
  Skipping only the eight produced 5 errors in three dependents. The valid
  14-table closure was **not** chosen: it would reverse the earlier
  `DisplayCase_Weapons_Melee` shield-route keep and remove both 50% injections
  from `FOR_Village_SleepingBugbear` (ring + shoes). Dependent clothes routes
  remain for separate holistic review.
  Strict collect remains **2,020 rows = 529 extended / 18 dev / 1,473 skip**,
  zero uncurated, with byte-identical flags + manifest. Queue accounting now
  has **43 resolved / 157 open = 123 unlisted changed + 34 earlier-listed
  `extended`**. All Core/Extended/Dev generated trees and full stages are
  byte-identical; the gate remains **176 tables / 1,073 refs / 0 errors / 2
  inherited warnings**, and **32 tests pass**. Offline rebuild listings remain
  **34 / 42 / 42 entries**; extracted non-LSF content is identical and all three
  `.lsf` round-trips match. Ring state remains **37 occurrences / 24 selector
  parents**, and clothes remains **26 occurrences / 25 parents**. No
  install/switch/push. **Next:** the remaining 157 decisions, including the
  dependent clothes routes; in-game validation still needs separate authorization.

- **SHARED GOLD/VALUABLES SKIP BATCH APPLIED (2026-12-27, `feat/override-file-probe`) — 10 overrides removed; 165 decisions open.**
  Owner chose `skip` for all ten reviewed Shared winner tables: `Gold_Meager`,
  `Gold_Pocket_Poor`, `Gold_Pocket_Modest`, `Gold_Pocket_Normal`,
  `Gold_Pocket_Wealthy`, `Gold_Pocket_Opulent`, `ST_Gold_Trader_Part`,
  `ST_Gold_QuestReward_Part`, `Valuables_MetalBars`, and `Valuables_Generic`.
  No layer source file was edited; the 24 legacy subtable rows remain untouched
  and ignored. In newly built Extended/Dev paks, current-vanilla fallback supplies
  the gold counts (including leader/boss Poor/Modest content), ST_Gold EndLevel 12
  instead of the repo's 20, and current-vanilla metal-bar/valuables content.
  This is offline wiring evidence, not a new in-game test.
  Flags + manifest now have **2,020 rows: 529 extended / 18 dev / 1,473 skip**,
  zero uncurated. **35 decisions are resolved; 165 remain open** = 123 unlisted
  changed + 42 earlier-listed `extended`. Core's full stage is byte-identical;
  Extended/Dev remove exactly the ten approved tables (**186 → 176**), with 0
  added tables and 0 common-table edits. Current gate: **1,073 T_/I_ refs / 0
  errors / 2 inherited warnings**; the `ST_ArmorShield` mutation still gives
  exactly 2 variant-only errors.
  Audit: Extended **849 = 633 new / 213 overridden / 3 identical**; Dev **867 =
  633 / 228 / 6**; Core **220 new / 0 findings**. Extended/Dev retain the same
  **7 findings**. README regenerated deterministically at **633 / 213 / 3**;
  **32 tests pass**.
  Offline paks (not installed): **Core 34 entries / 753,997 B; Extended 42 /
  794,146 B; Dev 42 / 796,643 B**. `TreasureTable.txt` shrank **91,501 → 88,214
  bytes**. Extracted Extended/Dev paks contain exactly the ten removals and no
  other text edits; the three known binary `.lsf` files round-trip identically.
  No install/switch/push. **Next:** the remaining 165 owner-approved decisions;
  post-relocation in-game and TreasureTable-from-pak validation still need
  separate authorization.

- **MAIN v4.2 INTEGRATED LOCALLY (2026-12-27, `feat/override-file-probe`, merge `d58908d`) — offline validation green; 175 treasure decisions remain.**
  Merged `origin/main` (`d58908d`, tag `v4.2`, PR #56) into `52cfcd9`; the sole
  conflict was this file. The resolution keeps main's v4.2/HP/despawn entries and
  this branch's curation/probe history. Owner says the emergency beta-tester work
  is complete; this entry records offline integration checks only, not a new
  in-game pass. No push/PR/install/variant switch.
  Strict collect: **2,016 blocks = 535 extended / 18 dev / 1,463 skip**, zero
  uncurated; flags + manifest are byte-identical to pre-merge HEAD, and generated
  Extended/Dev trees are byte-identical to their pre-merge outputs. **175 decisions
  remain open**: 127 unlisted changed + 48 earlier-listed `extended`. Unit tests:
  **32 pass**. Lua lint: **19 files / 0 errors**. All **22 Lua sims** exit 0:
  `sim_hp_gates` **54/54**, `sim_despawn_all` **52/52**, `sim_despawn_probe`
  **17/17**, `sim_wild_monitor` **74/74**, `sim_nemesis` **838/838**, and panel /
  tune green.
  Integrated Extended treasure gate: **13 stats files / 600 entries / 186 tables /
  1,086 refs / 0 errors / 2 inherited warnings**. The `ST_ArmorShield` removal
  mutation still exits 1 with exactly **2 variant-only errors**. Audit: **859
  definitions = 633 new / 223 overridden / 3 identical** (+1 new SpellData:
  `Shout_CHAOS_DespawnAll`), with the same **7 findings**; Core **220 new / 0
  findings**; Dev **877 = 633 / 238 / 6**, same 7. README regenerated
  deterministically at **633 / 223 / 3** and retains main's v4.2 release link.
  Offline paks (not installed): **Core 34 entries / 753,997 B; Extended 42 /
  794,658 B; Dev 42 / 797,411 B**. Core extracted content matches main v4.2 except
  the three known binary `.lsf` files; all compared `.lsf` round-trips are
  identical. Extended vs pre-merge differs only by main's v4.2 Lua/loca/config/
  spell changes (+ the two Despawn Lua files) and those containers; generated
  stats are unchanged. Dev vs Extended differs only in `Armor.txt` + containers.
  **Next:** resume the 175 owner-approved treasure decisions. Post-relocation
  in-game and TreasureTable-from-pak validation still need separate authorization.

- **v4.2 PUBLIC RELEASE CUT (2026-12-27, branch `release/v4.2`, tag `v4.2`).**
  Core & Extended zips on the GitHub release, built from an isolated clone of main
  (curation v1 stats + v4.1 HP guardrails + v4.2 despawn-all switch). Release gates
  on the exact shipped content: lint 19 files 0 errors, sim_hp_gates 54/54,
  sim_despawn_all 52/52, sim_despawn_probe 17/17, sim_wild_monitor 74/74, sim_nemesis
  / sim_panel_toggle / sim_tune green; Core pak Lua diff-verified == main; Extended
  stats under the own module folder (GOTCHAS §11). install/ paks + SHA256SUMS +
  README.md + install/README.md (v4.2 beta notes) updated in the release commit.
  Beta tester starts testing this build; the v4.1 guardrails are newly shipped and
  NOT yet in-game verified by the owner — the tester's reports are the first
  verification. Owner's local install untouched (still the workspace-route pak).
  **Next:** collect the tester's honour-mode HP reports against the guardrail model
  (docs/honour-hp-guardrails.md); the other agent's curation pass
  (feat/override-file-probe) lands in a FUTURE release, not this one.

- **DESPAWN-ALL SWITCH v4.2 MERGED + IN-GAME VERIFIED (2026-12-27, PR #54, branch
  `feat/despawn-all-switch`).** Panel button **Chaos: Despawn All** (ninth shout on the
  settings panel) + console twin `!chaos_despawn [nocorpses] [nonemesis]` remove
  everything the mod spawned: wild packs (tracked + adopted), spawned-registry
  leftovers, the nemesis party (disarmed + fully reset FIRST so the
  death→resurrect→flee chain cannot undo the sweep; it re-arms fresh on its next
  trigger roll — reset ≠ disable), our corpses (loot goes with the body; `nocorpses`
  keeps them), and dropped gear. One delete path (`RequestDeleteTemporary`,
  `SetOnStage` fallback), dedup by raw guid, host skipped, registries + ledgers cleared
  so a save+reload cannot resurrect. **Owner verified in multiple saves: one cast
  removed both the wild packs and the nemesis party.** Probe result behind it (obs
  #020): in-combat instant despawn works and ends the combat (GOTCHAS §3). Docs:
  `docs/despawn-all-switch.md` §1–§9, `docs/console-commands.md` §3.18; sim
  `tools/sim_despawn_all.py` 52/52 + full suite green; installed pak diff-verified
  against the branch tip. **Next:** (a) in-game verify the v4.1 HP guardrails (PR #53,
  merged but not yet tested in-game); (b) one explicit save+reload immediately after a
  sweep + the `!chaos_despawn` console twin (both unconfirmed; same code path as the
  verified panel route); (c) option A HP clamp (needs a MaxHp read probe + tiered
  negative-`IncreaseMaxHP` statuses).

- **SPECIAL-CASE SKIP BATCH APPLIED (2026-12-27, `feat/override-file-probe`) — vanilla PLA retained; three redundant overrides removed; 175 decisions open.**
  Owner chose `skip` for `PLA_ZhentarimTrader_Extra`, `Clothes_Variation_Boots`,
  `EquipmentTrader_Melee_Finesse`, and `DEN_SecretTunnelCrate`. No layer source file
  was edited. PLA's three repo `"-1"` → `"1,1"` header edits remain in source but are
  intentionally omitted: vanilla's forced drops remain. Larian defines `"-1"` as a
  forced drop ignoring level restrictions and `"1,1"` as a normal guaranteed-one roll
  subject to them. The three stats chains inherit Level 1 and their root chains show
  no positive LevelOverride, but no in-game semantics probe was run, so the repo edit
  is **not** documented as a proven no-op.
  The other three tables have ordered active lines identical to vanilla; their only
  differences are comments. Skipping them removes exactly **3 override tables / 12
  refs**, with 0 added tables and 0 common-table edits. Vanilla fallback supplies the
  same active tables, and the previous custom finesse-table keep is unaffected.
  Flags + manifest now have **2,016 rows: 535 extended / 18 dev / 1,463 skip**, zero
  uncurated; the unlisted report dropped **130 → 127**. Core output is byte-identical;
  Extended/Dev remove only those three tables, and PLA is absent before and after.
  Current Extended stage: **186 tables / 1,086 refs / 0 variant-only errors / 2
  inherited warnings**. Audit: **858 definitions = 632 new / 223 overridden / 3
  identical**; treasure tables **44 new / 142 overridden / 0 identical**; 7 findings
  unchanged. README was regenerated at **632 / 223 / 3**.
  The offline pak has 40 entries; `TreasureTable.txt` shrank **92,456 → 91,501 bytes**.
  Extracted differences are limited to that text file and the three known binary
  `.lsf` files, whose round-trips are identical. The current-stage `ST_ArmorShield`
  removal mutation still produces exactly 2 errors.
  **175 decisions remain open**: 127 unlisted changed + 48 earlier listed `extended`;
  no absent or set-hidden decision remains. **Next:** the remaining Gustav/Shared
  unlisted tables and earlier-listed `extended` rows. Offline builds only; no agent
  install/switch; nothing pushed.

- **EQUIP.LUA WEAPON TABLE KEEP BATCH CHECKPOINT (2026-12-27, `feat/override-file-probe`) — historical; see special-case entry above.**
  Owner marked all five level-scaled weapon tables explicit `extended`:
  `ST_SimpleMeleeWeapons_1`, `ST_MartialMeleeWeapons_1`,
  `ST_Finesse_MeleeWeapons_Magic`, `ST_SimpleRangedWeapons_1`, and
  `ST_MartialRangedWeapons_1`. No layer source file was edited. Their additions
  (**46 / 24 / 20 / 8 / 9 = 107**) exactly match the staged **107 new Weapon
  definitions**; every custom entry was already explicit `extended` and has no
  alternate treasure-table source. `Equip.lua` selects these tables at tier 4 /
  base level 4+ and calls `Osi.GenerateTreasure`; `ST_MartialRangedWeapons_1` has
  no staged parent and its only current consumer is that Lua route. A skip-all
  mutation was reference-safe (**184 tables / 958 refs / 0 errors**) but would
  strand all 107 custom weapons, so it was not chosen.
  **Finesse caveat explicitly accepted:** the owner kept the custom override even
  though it removes `Dagger_2`, `Rapier_2`, `Scimitar_2`, and `Shortsword_2`.
  `Rapier_2` and `Scimitar_2` have no other known repo/vanilla treasure source;
  `Dagger_2` remains in `LOW_MurderTribunal_Merchant` and `Shortsword_2` in
  `LOW_CountingHouse_CommonVault_2_Treasure`.
  Flags + manifest now have **2,012 rows: 535 extended / 18 dev / 1,459 skip**, zero
  uncurated; the unlisted report dropped **135 → 130**. Before/after generator outputs
  for **Core, Extended, and Dev are byte-identical**. Extended remains **189 tables /
  1,098 refs / 0 variant-only errors / 2 inherited warnings**. Audit remains **861
  definitions = 632 new / 223 overridden / 6 identical**, with **7 findings**. The
  offline pak has 40 entries and an identical listing; extracted text is unchanged,
  and all three differing binary `.lsf` pairs round-trip to identical LSX.
  **Historical checkpoint:** 179 decisions were open here (130 unlisted changed + 48
  earlier listed `extended` + 1 set-hidden). **Historical next:** the owner subsequently
  retained vanilla PLA and skipped all three comment-only overrides; see the special-case
  entry above. Offline builds only; no agent install/switch; nothing pushed.

- **SHIELD ROUTE KEEP BATCH CHECKPOINT (2026-12-27, `feat/override-file-probe`) — historical; see weapon-table entry above.**
  Owner chose **Keep shield route** after the item-source review corrected the initial
  removal hypothesis. The preserved route is `EquipmentTrader_BodyArmor_Magic` →
  `EquipmentTrader_Shield_Melee` → `ST_ArmorShield`, plus `DisplayCase_Weapons_Melee` →
  `ST_ArmorShield`. New explicit `extended` rows were added for `ST_ArmorShield`,
  `EquipmentTrader_BodyArmor_Magic`, and `DisplayCase_Weapons_Melee`;
  `EquipmentTrader_Shield_Melee` was reaffirmed at its existing `extended` flag (no row
  diff; this entry is its review record). No layer source file was edited.
  Evidence: all 11 active custom `ARM_Shield_*` stats entries were already explicitly
  `extended`, and each corresponding `I_ARM_Shield_*` reference occurs **only** in
  `ST_ArmorShield` across repo + current vanilla treasure tables. The separate vanilla
  `EquipmentTrader_Shield` remains, but removing this route would strand the custom
  variants' only known treasure/vendor source. Current Lua shield templates equip Chaos
  NPCs; they do not restock player vendors. Unrelated finesse/cloth/necklace/body-armor
  additions in the two vanilla overrides also remain untouched.
  Flags + manifest now have **2,007 rows: 530 extended / 18 dev / 1,459 skip**, zero
  uncurated. Before/after generator outputs for **Core, Extended, and Dev are
  byte-identical**; the unlisted report dropped **138 → 135**. Extended remains **189
  tables / 1,098 refs / 0 variant-only errors / 2 inherited warnings**. Audit remains
  **861 definitions = 632 new / 223 overridden / 6 identical**, with **7 findings**.
  The offline pak has 40 entries and an identical listing; extracted text is unchanged,
  and all three differing binary `.lsf` pairs round-trip to identical LSX. Container
  size/hash differed and were not treated as a content regression.
  **Historical checkpoint:** 184 decisions were open here (135 unlisted changed + 48
  earlier listed `extended` + 1 set-hidden). **Historical next:** the owner subsequently
  kept all five Equip.lua weapon tables; see the weapon-table entry above. No pak was
  installed or switched; nothing pushed.

- **WLD KEEP BATCH CHECKPOINT (2026-12-27, `feat/override-file-probe`) — historical; see shield-route entry above.**
  Owner chose **Keep whole override** for `WLD_CRA_RidgeSecretChest`: its guaranteed
  direct Con roll and nested ring/clothes rolls all remain. History showed Con was added
  in `4c44333`, survived the same-day direct-Str/Dex cleanup in `8c07e65`, and remained
  through later retuning in `74e8a8d` / `183551c`; an intentional secret-chest reward was
  plausible, and the owner explicitly retained it. Flags + manifest now have **2,004 rows:
  527 extended / 18 dev / 1,459 skip**, zero uncurated. No layer source file was edited.
  Before/after generator outputs for **Core, Extended, and Dev are byte-identical** (the
  Core generated overlay remains empty); only listed/unlisted accounting changed. The
  Extended stage remains **189 tables / 1,098 T_/I_ refs**, byte-identical to the ring-skip
  baseline, with **0 variant-only reference errors / 2 inherited warnings**. Audit remains
  **861 definitions = 632 new / 223 overridden / 6 identical**, with **7 findings**.
  The offline Extended pak has 40 entries and an identical listing; extracted text is
  unchanged, and all three differing binary `.lsf` pairs round-trip to identical LSX.
  Container size/hash differed, so those bytes were not treated as a content regression.
  Ring state is unchanged: **37 ring occurrences / 24 `T_FOR_Random_Ring` parents**, the
  12-entry selector, and **26 clothes occurrences / 25 parents**. WLD is the only direct
  external ring-item injection left and is now explicitly `extended`.
  **Historical checkpoint:** 188 decisions were open here (137 unlisted changed + 1
  absent + 49 earlier listed `extended` + 1 set-hidden). **Historical next:** the owner
  subsequently kept the full shield route; see the shield-route entry above. No pak was
  installed or switched; nothing pushed.

- **RING SKIP BATCH CHECKPOINT (2026-12-27, `feat/override-file-probe`) — historical; see WLD-keep entry above.**
  Owner chose `skip` for both direct ring injections after the probe. Flags + manifest
  now have **2,003 rows: 526 extended / 18 dev / 1,459 skip**, zero uncurated.
  Extended generated tables went **191 → 189**: exactly `Monster_Eagle` and
  `Monster_Gnoll` removed, 0 added, 0 common-table edits. WLD, Mindflayer, and
  `FOR_Random_Ring` are byte-identical. Core output is unchanged; Dev has the same
  2-table removal. The offline Extended pak has 40 entries / 783,605 bytes; only
  `TreasureTable.txt` changed in the listing, and all three binary template pairs
  round-trip to identical LSX. Audit is **861 definitions = 632 new / 223 overridden
  / 6 identical**, with **7 findings** (6 incomplete Character overrides + `MaxXPLevel`).
  Staged gate: **1,098 T_/I_ refs / 0 variant-only errors / 2 inherited warnings**.
  Exactly 4 direct Str/Dex occurrences were removed. **37 ring occurrences remain**,
  including 24 `T_FOR_Random_Ring` parents and the 12-entry selector; 26 clothes
  occurrences in 25 parents are unchanged. The only direct external ring item left is
  `WLD_CRA_RidgeSecretChest`'s guaranteed Con roll. **189 decisions remain open**
  (138 unlisted changed + 1 absent + 49 earlier listed extended + 1 set-hidden).
  **Historical next:** owner subsequently chose to keep WLD's whole override; see the
  WLD-keep entry above. No pak installed or switched; nothing pushed.

- **SHAREDDEV CLEAR BATCH CHECKPOINT (2026-12-27, `feat/override-file-probe`) — historical; see ring-skip entry above.**
  Flags + manifest now have **2,001 rows: 526 extended / 18 dev / 1,457 skip**, zero
  uncurated. Applied: both supply tables `skip`; `TUT_Monster_Mindflayer` explicit
  `extended` (double roll retained); six numeric/level tables `skip`
  (`ST_Alchemy_Mushroom_Rare`, `ST_Alchemy_Loot_Common`, `ST_Alchemy_Loot_Rare`,
  `Alchemy_Potion_Elixir`, `Monster_Hyena`, `Monster_Worg`). `Monster_Eagle` and
  `Monster_Gnoll` remain unlisted and byte-identical.
  Offline Extended generated tables went **199 → 191**: exactly 8 removed, 0 added,
  0 common-table edits. Core generated output is unchanged; Dev has the same exact
  8-table removal. The real offline Extended pak has 40 entries / 783,924 bytes;
  only `TreasureTable.txt` changed in the listing, and all three binary template
  pairs round-trip to identical LSX before/after. Audit is now **863 definitions =
  632 new / 225 overridden / 6 identical**, with **8 findings** (6 incomplete
  Character overrides + `MaxXPLevel` + still-pending `Monster_Gnoll`). Staged gate:
  **1,104 T_/I_ refs / 0 variant-only errors / 2 inherited warnings**.
  Ring probe: all 41 source ring occurrences had exact staged matches before this
  batch, and the ring/clothes signature multisets are unchanged after it (41 ring /
  26 clothes; 24 `T_FOR_Random_Ring` parents). Direct external ring items occur only
  in Eagle, Gnoll, and `WLD_CRA_RidgeSecretChest` (guaranteed Con); the 12-entry
  level-banded selector remains intact. History: `4c44333` introduced direct ring
  edits, `74e8a8d` added the level/random selector, `75bd7eb` retuned Eagle/Gnoll,
  and `183551c` later lowered the documented bands without touching SharedDev.
  Gnoll retains old `0,25`; Eagle uses an undocumented band. **Historical next:**
  owner subsequently chose to skip both; see the ring-skip entry above. At this
  checkpoint 191 decisions were open. No pak was installed/switched or pushed.

- **TREASURE REVIEW TOOLING CHECKPOINT (2026-12-27, `feat/override-file-probe`) — historical; see batch entry above.**
  `variant_review.py diffs` now shares an atomic treasure splitter with the classifier and
  generator, emits preamble + ordered-active-line diffs per table, and labels the winning
  provider, masked copies, comment-only/set-hidden edits, and global-vanilla disposition or
  ambiguity (whole extract, including Honour; not engine load-order proof). Generator emission rules
  are unchanged. Full inventory: **1,538 unique winning tables / 200 review decisions** =
  148 unlisted changed/absent + 51 listed `extended` + 1 set-hidden
  (`PLA_ZhentarimTrader_Extra`, currently omitted by the line-set comparison). The four diffs
  have 203 source sections: 200 winners + 3 masked Gustav copies (`DEN_Entrance_Trade`,
  `FOR_Spiders_SpiderQueen`, `UND_MycoVillage_AlchemistDwarf_Trade`; GustavDev wins).
  Three comment-only tables are explicitly marked: `Clothes_Variation_Boots`,
  `EquipmentTrader_Melee_Finesse`, `DEN_SecretTunnelCrate`. The 24 legacy subtable flag rows
  remain present and ignored; no flags, manifest rows, or layer source files were changed.
  Verification: **32 tests pass**; all 5 new review fixtures fail against pre-change `9a12f8e`;
  real diff regeneration preserved flags/manifest hashes; fresh Extended output is byte-identical.
  Global review matches the independent audit on the 199 staged tables: **44 new / 150 overridden
  / 5 identical**, with 7 ambiguous treasure names. New `validate_staged_treasure.py` checks the
  actual variant stage (warnings require the same table/ref pair in vanilla): **1,206 T_/I_ refs /
  0 variant-only errors / 2 already-vanilla warnings**.
  Real removal mutations prove the gate: `ST_ArmorShield` removal produces 2 errors; removing
  either SharedDev supply table produces 0 because current vanilla Shared carries an identical
  table (both are verified safe-skip candidates). Baseline `validate_treasure.py --strict` remains
  0 errors / 364 existing warnings. Reference review found 44/148 unlisted tables referenced by
  other tables; five unlisted weapon tables are named in the real `ScriptExtender/Lua/Server/Equip.lua`.
  **Historical next (superseded):** the 11 SharedDev tables were reviewed; the clear batch is
  recorded above and Eagle/Gnoll remain pending. No pak was installed/switched or pushed at
  this tooling checkpoint.

- **CURATION PASS 1 CHECKPOINT (2026-12-27, `feat/override-file-probe`) — entry/key flags curated; treasure + 14 findings open.**
  Owner completed the manual pass. Projection and the chair are intentionally `skip`;
  the only correction needed was `Target_controlUndead` → `Target_ControlUndead` (also
  `skip`), after which flags + manifest contain 1,994 valid unique rows: **527 extended /
  18 dev / 1,449 skip**, no `core` or `both`, zero uncurated. Actual flag meanings are
  now documented as extended = Extended+Dev, dev = Dev-only, both = all three.
  `collect --strict` succeeds and the generator reports **zero stale lines**. Offline
  builds succeed: **Core 32 / Extended 40 / Dev 40 pak entries**; Core audits 219 new
  workspace definitions with zero findings. Full pre/post comparison removed **1,292
  entry blocks and added zero**; generated `Spell_Shout.txt` and `Spell_Target.txt`
  disappear entirely. `Target_ControlUndead` and Projection are absent as intended;
  the chair is absent from Dev. README regenerated at **871 definitions = 632 new /
  231 overridden / 8 identical**.
  **Open:** 148 unlisted treasure tables (147 changed + 1 absent from vanilla) still
  ship through the Extended/Dev default and need table-level curation. The audit has
  **14 findings**: 6 incomplete Character overrides + 8 ambiguous vanilla definitions
  (`MaxXPLevel` + 7 treasure tables). Strict therefore remains opt-in. Owner's smaller
  ability edits and eventual source-file cleanup/migration are separate next steps.
  **No pak was installed or switched; nothing was pushed.**

- **PRE-PACK CONTENT AUDIT ADDED (2026-12-27, `feat/override-file-probe`) — additions/overrides detected globally; strict gate is opt-in.**
  `tools/audit_content.py` compares unique `(kind, name)` blocks in the actual staged
  stats tree against all current vanilla files, reports new/overridden/identical
  counts, and checks overridden `new entry` blocks for omitted vanilla fields
  (explicit `data "K" ""` counts as an intentional clear). `pack_mod.sh` runs it
  after variant merging and before `create-package`; `--audit-strict` or
  `AUDIT_STRICT=1` aborts without a pak. Fifteen fixtures pass, including minimal
  override strict-fail / complete override strict-pass, missing RootTemplate,
  malformed/unsupported input, ambiguous vanilla, trailing comments, and
  treasure/directive parsing.
  Pre-curation Extended baseline (historical; current pass-1 state is above):
  **2,163 definitions = 632 new / 1,510 overridden / 21 identical; 623 findings**
  (560 incomplete legacy overrides + 63 ambiguous vanilla names; one identical
  treasure directive is included in the total). Final builds: Core/Extended/Dev/
  workspace exited 0 with 32/42/42/32 entries; strict Extended exited 1 with no
  pak, and a missing-vanilla build also exited 1 with no pak. Old/new pak listings
  and file sets were identical; only the three known binary `.lsf` templates
  differed, and every old/new pair converted back to byte-identical LSX. README
  now has a marked, regenerable Extended quick-count table; usage + staging recipe are in
  `docs/content-audit.md`, full findings stay in gitignored `build/`. **No pak was
  installed or switched.** Next: review the findings during attribution and keep
  strict opt-in until the inherited-block debt is cleaned up.

- **OVERRIDE ROUTE PROVEN (2026-12-27, `feat/override-file-probe`, obs #019) — invented filenames work; complete entry blocks required. Core restored.**
  Live baseline on Core, new level-1 Barbarian: pre-equipped **Greataxe = 1d12 / Slashing /
  Weight 3.15**, matching vanilla `WPN_Greataxe`. Probe paks were workspace-only builds under
  gitignored `build/override-probe/`; installed bytes were verified and fresh mod log +
  live modsettings UUID were checked after every arm.
  **A** (invented `ZZ_OverrideProbe.txt`, minimal block, Damage → 2d12): **2d12**, but
  **Bludgeon / Weight 1 / no special actions**. **C** (same invented filename, complete
  current-vanilla block, only Damage → 2d12): **2d12 / Slashing / 3.15**, with
  **prepare / lacerate / cleave**. **D** (original `Weapon.txt`, same complete block)
  matched C exactly. **B** (original + minimal) was not run and is not part of the claim.
  **Verdict:** invented-name pak files can override vanilla entries; original filename is
  not required. Minimal redefinitions reset omitted fields/actions, so every override must
  carry a **complete current-vanilla entry block** with deliberate edits. TreasureTable-from-
  pak remains separately unproven. D's log is captured as obs #019; A/C full logs were not
  captured before overwrite, but their timestamps/results are recorded here.
  Core was restored after D: only `ChaosReinforcements.pak` remains, its 32-entry listing
  matches the pre-probe baseline, and no probe `Weapon.txt` is present.
  **Next:** attribution + incremental curation before bulk migration (the pre-pack
  content audit/strict gate is now implemented; see the entry above); optional later
  probe for effects/passives using the same complete-block method. The
  post-relocation Extended in-game signature pass remains open.

- **REPO RELOCATION DONE + POST-MOVE CLEANUP (2026-12-27, `docs/relocation-plan`) — detached repo verified; historical checkpoint.**
  Owner moved the whole repo to `~/src/games/games-bg3-mod`; the game `Data/Public`
  is verified absent. At that checkpoint the profile contained `ChaosReinforcements-Dev.pak`
  (owner reported it worked in-game). The cleanup audit found real path bugs the
  initial inventory missed: repo-parent derivations in the equipment gates and
  dormant story tools now use `BG3_DATA` (default: the real game `Data/`);
  `build_creature_db.py` / `db_report.py` / `pool_types.py` use repo-local
  `BG3_VANILLA`; `role_catalog.py` requires live Progressions extracts and refuses
  missing/empty output; generated outputs are repo-anchored. `pack_mod.sh` creates
  `/tmp/opencode`; loose deploy/probe/datamode tools are
  obsolete and refuse to run. Current-model docs were rewritten and historical
  loose-loading material marked as such.
  **Verified this session:** `collect --strict` exit 0 (1994 blocks = 1975 extended
  + 19 dev, 0 uncurated) and manifest header regenerated; classifier exit 0 across
  29 files with the repo-local vanilla path; `check_pack_entries` PASS with 3134
  vanilla entries (its existing six extract-skip notes remain); `sim_pack_pick`
  sees 485 vanilla packs and passes 712/712 (pre-fix it silently skipped that
  cross-check; a missing pak now exits 1, tested); story tools see 5 headers /
  944 goals / 1316 API names at the real `Data/Mods`; creature/pool stats loads now
  see 1550 entries; UCL closure map regenerated (34 tables / 161 nodes).
  `role_catalog.py` fails missing extracts without writing a file and, with real
  extracts, writes 25 NPC tracks only to its ROOT output from a foreign CWD;
  `team_composer.py` / `build_creature_db.py` pass old/new output-path fixtures.
  Core/Extended/Dev all build offline with
  32/42/42 pak entries. Rebuilt Dev has the same 42 listings and extracted content
  as the installed pak except three binary `.lsf` files, which convert back to
  byte-identical LSX. `validate_treasure.py` reports 0 errors / 364 warnings on
  unchanged treasure inputs; Lua lint is 17 files / 0 errors. **No pak was installed
  or switched during cleanup.**
  `Data/Armor.txt` is verified absent; the inert `Data/Projects/HPChaos_*` editor
  trace remains optional.
  **Next:** owner-only Extended install/in-game pass remains (`pak-switch.sh extended`,
  new honour character: XP 26 + carry weight, no underwear, fresh SE log witness).
  Before migrating owner edits into small invented-name files, do the attribution pass and
  graduate the incremental-curation + strict/stale-build-gate item from backlog.
  Current allocation rules are documented in `docs/dual-release-plan.md` §8: new additions
  default to Extended/Dev unless explicitly flagged. The filename question was resolved by
  the override probe above: invented files work when redefinition blocks are complete.

- **DEV VARIANT VERIFIED IN-GAME (2026-12-27, branch `feat/dev-variant`) — all three paks discriminate correctly.**
  Owner tested pak-only (layers parked via `tools/local-datamode.sh disable`, restored after):
  **dev** = underwear stats (18 `ARM_Underwear_*` + chair passive) + XP 26/carry weight;
  **extended** = XP 26 + carry weight, NO underwear stats; **core** = vanilla (300 XP,
  no carry weight, no underwear). False start diagnosed first: the mod list had been
  fully reset (`modsettings.lsx` listed only GustavX) — a pak visible in the Mods menu
  is NOT necessarily enabled/loaded; verdict via fresh `Script Extender/ChaosReinforcements.log`
  timestamp + modsettings entry (GOTCHAS §13). Implementation: flag `dev` in
  `variant-review/v3-flags.txt` (19 blocks, formerly `skip`); dev pak = extended + dev
  blocks, same mod UUID, local-only, never released; `tools/pak-switch.sh core|extended|dev`
  rebuilds + swaps the installed pak. Classification/review tools are parked-dir tolerant.
  Next: on-disk layout for the 3-pak workflow (what goes where + storage), then the
  attribution cleanup pass.

- **Loose-file loading model VERIFIED (2026-12-26, probes A/B/C — GOTCHAS §12; HISTORICAL, pre-relocation).** Fresh-level-1
  XP-key probes (`tools/probe-loose-loading.sh`) proved: invented-name loose `.txt` files DO
  load (read first; add-only, lose ties to pak-listed files); loose files at vanilla paths
  SHADOW the pak file (deleting entries removes them from the game — cleanup = re-sync or
  pak-only, never delete); later reads win per name; mod paks load last. Probe C (7777)
  confirmed invented-name loading after probe B's 25 traced to the live `XPData-FAST/-67`
  curve variants (only `Level1=25` sources in the setup). AGENTS.md landmine corrected in
  the same PR. At the time this queued moving `XPData-*` variants out of layer Stats dirs;
  post-relocation they no longer load loosely and the generator skips the three variants,
  so that loose-load cleanup is moot. Attribution list at
  `variant-review/attribution-v1.txt` (10,274 blocks) still feeds the cleanup pass.

- **v4.0.2 RELEASED (2026-12-26) — Extended stats fix confirmed in-game by owner, beta tester next.**
  Owner verified the v2 paks in-game: XP curve applies (level 2 = 26 XP, cap 50)
  and carry weight increased — the own-module stats route works. Released as
  tag `v4.0.2` + GitHub release with `ChaosReinforcements-Core-v4.0.2.zip` /
  `ChaosReinforcements-Extended-v4.0.2.zip` (pak + install.bat/sh + README +
  per-zip SHA256SUMS); `install/` holds both paks + regenerated SHA256SUMS +
  README bumped to v4.0.2; root README release link bumped; v4.0.1 (and v4.0)
  notes marked superseded. Zips verified (testzip + `sha256sum -c` after
  extract; published zips downloaded back and hash-matched). Release commit
  message carries the full changelog. **Open:** beta tester pulls v4.0.2;
  watch for loot-table reports (TreasureTable-from-pak is the least-proven
  route — no shipped mod does it). Historical test setup: the owner's layers were parked
  then; post-relocation parking is obsolete and the current layer dirs are canonical build input.
  Carried-over notes: ST_ArmorShield ships in Extended (referenced via
  T_ST_ArmorShield by emitted tables — veto if unwanted); 4 masked blocks
  (Shared's SavageAttacker + 3 Gustav tables) are not live locally either —
  input for the attribution cleanup backlog item.

- **HOTFIX v4.0.1 RELEASED (2026-12-26 evening), awaiting in-game confirmation: v4.0 paks were invisible in the Mods
  menu.** Beta tester (clean Linux install) reports the old v3.127 pak shows
  up fine, v4.0 does not. Root cause: PR #33's Dependencies ModuleShortDesc
  used the profile modsettings.lsx serialization (`UUID type="guid"` + extra
  `PublishHandle`) which the game's pak-meta parser rejects — pak absent from
  the menu, Lua never runs. `git diff v3.127-qa..HEAD -- mods/` proves
  meta.lsx is the only pak-content change; filename-vs-Folder exonerated
  (Goon's Library). Fixed by reserializing like proven-working pak metas
  (ManyMoreMonsters/EncountersOverhaul: LSWString strings, FixedString UUID,
  no PublishHandle) — GOTCHAS §10. Hotfix paks are built from a `git archive`
  of HEAD because the owner's layer dirs are renamed (Gustav2/ etc.) for
  pak-only testing — builds use a git-archive of HEAD, not the live working tree. `tools/local-datamode.sh enable|disable|status` now toggles the layer renames for manual pak-only testing (tested on a fake tree via DATAMODE_ROOT). Release
  shape: released as v4.0.1 (tag + GitHub release with fixed Core/Extended zips; v4.0 notes marked superseded, broken assets kept but warned). Beta tester had tried the Extended zip; owner retesting locally too.
  Owner's local modsettings was reset by BG3 (normal) — "Enable all" in
  Installed mods restores the other mods.

- **v4.0 RELEASED (2026-12-26): dual release Core + Extended** — tag `v4.0` +
  GitHub release with two zips (ChaosReinforcements-Core-v4.0.zip /
  ChaosReinforcements-Extended-v4.0.zip; each = pak + install.bat/sh + README +
  SHA256SUMS). `install/` now holds both paks + dual-variant README; installers
  detect the pak next to them (or take `core|extended`), install under the
  pak's own name and remove the other variant from Mods (same UUID). Verified
  sandboxed: swap / both-present / missing-pak paths + hash match; zips
  verified (testzip + `sha256sum -c` after extract). `pack_mod.sh` gained
  `--out` for persisting release builds. Beta testers next (no local
  Data/Public on their side); owner local test via layer-dir rename
  (verbatim-path loading — reversible mv, don't commit while renamed, one pak
  in Mods at a time). Still open: **V5 in-game validation of both variants**
  (esp. the pak-carried Public/<Layer>/ stats override route in Extended) and
  **V2** (UCL-removal test).

- **Phase 3 build pipeline DONE + V4 prototype green (2026-12-26)**: new
  `tools/build_variant_stats.py` materializes per-variant stats override trees
  from the manifest; `pack_mod.sh --variant core|extended` merges them
  (extended packs as ChaosReinforcements-Extended.pak, same mod UUID; --remove
  clears both names; no --variant = unchanged legacy build). Verified: extended
  emits 2102 blocks (1900 entry/key per manifest + 202 whole treasure tables),
  honors all 19 skips, excludes the 11 legacy entries from both variants with
  warnings; core emits zero files. V4 list-package diff: core == legacy default
  build (identical 32 entries); extended == core + exactly the 29 generated
  Public/<Layer>/Stats files, 0 removals. **Paks NOT installed** — V5 in-game
  validation is next (owner-driven; local Core testing is confounded by the
  loose Data/Public files still applying — methodology to work out). Classifier
  gap found in the audit (backlog): subtable flag lines ambiguous, 151 changed
  tables + 11 legacy entries never had flag lines — owner ruling: unlisted
  changed tables ship in Extended, legacy entries stay out of both; workflow
  fix (table-level flags) needed before cleanup-pass re-curation.

- **Curation v1 COMPLETE — Phase 3 starting (2026-12-26)**: all 1994 flag blocks
  curated — **1975 `extended` + 19 `skip`** (18 underwear test items +
  `UND_StrengthChair_Leg_Passive`), 0 uncurated; `collect --strict` exits 0
  (pre-release gate passes). Owner ruling: everything except the local test items
  ships in **Extended** for v1 — coarse default because many Data/Public diffs
  likely come from a pre-mods-era core-file "mod" installed long ago, not from the
  owner's own edits (backlog: attribution + cleanup pass). **Build implication**:
  Core v1 carries NO Data/Public stats overrides (≈ today's pak-only experience);
  Extended = workspace + all stats overrides except the 19 skips — custom
  gear/loot/balance are Extended-only in v1, so V4/V5 in-game validation must
  check Core mobs whose Equip.lua gear refs resolve to Extended-only entries.
  Manifest regenerated. Next: Phase 3 variant build (generation tool +
  `pack_mod.sh --variant`), then V4/V5 in-game.

- **Variant-review workspace moved repo-local (2026-12-26, branch
  `feat/repo-local-workspace`)**: the agent sandbox bind-mounts only selected host
  paths (repo rw; `~/Documents` + `/tmp` are sandbox tmpfs — writes there never
  reached the host; GOTCHAS §9). All v3 curation artifacts now live in the repo:
  `variant-review/v3-flags.txt` (**tracked** — curation syncs via git),
  `variant-review/v3-review/` (29 diffs), `variant-review/v3-classification.txt`,
  `variant-review/ucl-closure-map.txt` (gitignored, regenerable), and the fresh
  vanilla stats reference at repo-local `bg3-vanilla-data/` (gitignored, layout
  `<Pak>/Public/<Layer>/`). Tool defaults repointed to repo-relative paths
  (`variant_review.py`, `classify_game_changes.py`, `map_ucl_closure.py`).
  Regenerate anywhere: `python3 tools/classify_game_changes.py`,
  `python3 tools/variant_review.py generate` (refuses if curated lines exist),
  `python3 tools/map_ucl_closure.py` (needs the UCL pak extracted to
  `/tmp/ucl_extract` first — see its docstring). **Owner curation pass starts now**
  from `variant-review/v3-flags.txt` (all 1994 lines still `flag=both,1`); progress
  via `python3 tools/variant_review.py collect`. Stale host-side copies at
  `~/Documents/mods/bg3-new/v3*` can be deleted. Loose end at the time: the creature/
  pool tools still defaulted to external unpacks. **Resolved in the 2026-12-27 relocation
  cleanup:** `build_creature_db.py`, `db_report.py` and `pool_types.py` now default to
  repo-local `BG3_VANILLA`; `role_catalog.py` instead requires its live Progressions
  extracts and fails safely when they are missing.

- **Repo house-cleaning (2026-12-26, branch `chore-repo-cleanup`)**: three removals,
  all reversible via git history. (1) `game-logs/` deleted (3 Nov-2 crash logs) and
  gitignored; GOTCHAS §6 pointer updated. (2) `docs/disposable-text/` is now **local-only**:
  51 captures + `observations_playing.md` untracked (`git rm --cached`, disk copies and
  checksums verified intact), gitignored with a `!link-log.py` exception — the helper stays
  tracked and `link-log.py --check` still passes (18 observations, 0 problems). Note: doc
  citations of those logs (HANDOVER/GOTCHAS/backlog) now resolve only via git history for
  anyone but the owner. (3) `docs/goals/` deleted — both files were concluded E1–E8b Osiris
  probe code, not docs; verified no `MARTIN_*` deployed in the live `Data/Mods` story mount
  (channel dormant). Pointers updated in AGENTS.md/overview/encounters/GOTCHAS/spawn-chains;
  `compile_goals.py` exits 1 "no goal files to check", `deploy_story.sh --dry-run` finds 0,
  `e8b_inject.py` errors only if invoked (expects the SpawnProbe master from git history).
  Revival recipe: restore masters from git history into `docs/goals/`.

- **install/ docs cover Windows + Linux (2026-12-26, merged via PR #27)**:
  single `install/README.md` (shared prereqs + SE wiki link + per-OS sections)
  and new `install/install.sh` (Linux counterpart of `install.bat`; auto-detects
  the Proton `compatdata/1086940` prefix, `STEAM_ROOT` override). Verified
  sandboxed: copy + sha256 match against `SHA256SUMS.txt`, failure paths exit 1
  without writes. **Still open:** include `install.sh` when building the next
  QA zip (the v3.127 zip predates it).

- **v3.127 — first nemesis XP gate restored to 34% (2026-12-25, branch
  `feat-nemesis-party`)**: owner asked to restore normal pacing after the
  test-save calibration. `NEM_XP_GATE_1` is back to **0.34**; the second gate
  remains **0.67**. Forced console routes still bypass gates and spend no
  budget. `tools/sim_nemesis.py` now checks 33% blocked / 34% open; the pre-fix
  2% mutation fails `no ambush below 34% XP` (**836/837**, exit 1). Offline:
  Lua lint **17/0**, `sim_nemesis` **838/838**, `sim_reach_gate` **22/22**,
  `sim_wild_monitor` **74/74**, `sim_rounds` **65/65**, `sim_ownership` **18/18**.
  Packed+installed **742942 bytes**; installed-pak extraction confirms
  `NEM_XP_GATE_1 = 0.34` in `Nemesis.lua` (**76207 bytes**). Normal-save play:
  no forced trigger is needed; watch automatic timing and the existing open
  physical-participation, restored-party adoption, and spend-persistence checks.

- **v3.126 — explicit nemesis combat join LIVE VERIFIED (2026-12-24, branch
  `feat-nemesis-party`)**: 018-25 (six-player party, seven-member forced
  ambush) exercised automatic aggro without `probe join` or `probe group`. At
  +00:01:40, five members outside combat logged `canJoin sent enter sent`;
  Gnash and Slizzik were already in combat and skipped those calls. At
  +00:02:01 all seven read `IsInCombat=1` with combat
  `90279a4b-4c30-5043-421f-204e91c7c9c9`; raw `DB_Is_InCombat` had **8 rows
  (host + 7)**, all with that one GUID, and there were no `EnterCombatFailed`
  events. This verifies the automatic join path and DB membership; it does
  **not** prove physical participation. Vhalder was 31.1 m away at y=13.5
  (host y=27.0), and Thanvur 40.5 m away. **Next live check:** watch the full
  fight/pathing and capture a new log if needed; then probe restored-party
  adoption (018-11) and automatic trigger-spend persistence. Offline checks
  remain green (Lua lint 17/0; `sim_nemesis` 838/838; `sim_reach_gate` 22/22;
  `sim_wild_monitor` 74/74; `sim_rounds` 65/65; `sim_ownership` 18/18).
  Packed+installed **743006 bytes**; installed-pak extraction matches the
  workspace Lua files. Malreth's 16.2 m vertical placement witness in 018-24
  remains a separate observation, not a proven join blocker.

- **v3.125 — nemesis placement guard INSTALLED (2026-12-24, branch
  `feat-nemesis-party`)**: 018-22 (forced ambush) showed the remaining
  placement failure directly: `WildFindSpot` rejected four candidates, the
  forced raw-bearing fallback was used, and five members were absent from the
  player combat DB; four sat around `(-437,-376)`, about 950 m from the host.
  The raw arity-2 rows contained only the host, Malreth and Zarvok. The first
  DB column can be `TemplateName_GUID` (not only a bare runtime GUID); existing
  discovery logs show the Osiris queries still accept that form, so the shared
  `rowGuid` path was deliberately left unchanged. **Fix:** `WildValidateSpot`
  validates an exact point (FindValidPosition drift + host reachability when
  available); `Nemesis.lua` validates the ambush centre and each member jitter,
  skips invalid automatic centres, uses the host as the forced-test fallback,
  tracks the actual centre, and logs a 2 s placement-drift witness. The witness
  is diagnostic only: it does not repair or despawn an actor, and API trouble
  remains fail-open. Offline: Lua lint **17 files / 0 errors**,
  `sim_nemesis` **835/835**, `sim_reach_gate` **22/22**, `sim_wild_monitor`
  **74/74**, `sim_rounds` **65/65**, `sim_ownership` **18/18**. The pre-fix
  nemesis mutation fails the three new placement assertions (**829/832**).
  Packed+installed **742430 bytes**; installed-pak extraction matches the
  workspace `Nemesis.lua` (**74996 bytes**) and `Wild.lua` (**95697 bytes**).
  **018-23 result:** the fresh ambush placed all seven members; every delayed
  `placement check` reported 0.0–0.3 m drift / ok. Combat `c530c44f-1564-b82b-1130-ff0f2a1ce4d7`
  had only three raw `DB_Is_InCombat` rows: host, Vhalder and Moloth. The other
  five read `IsInCombat=0`, `CombatGetGuidFor=nil` (Thanvur also `CanJoinCombat=0`);
  engine radii were 7 m enter / 8 m group join. Placement is therefore no longer
  the evident failure; combat joining/radius/pathing remains open. The Osiris
  header confirms the existing probe call shapes: `EnterCombat(source,target)`
  takes two GUIDs and `SetCombatGroupAndEnterCombat(target,groupID,enemy)` takes
  a STRING group ID, not a combat GUID. **018-24 completed this probe:** the
  explicit join settled successfully; see the v3.126 entry above for the shipped
  automatic-aggro fix and the next live retest. Restored-party adoption remains
  a separate open issue.

- **v3.123 — shared-group/pathing probe INSTALLED (2026-12-24, branch
  `feat-nemesis-party`, code `96e4399`)**: 018-20 (v3.122, six-player party,
  seven-member ambush) found four members in the initial combat. Uzzak and
  Thanvur read `IsInCombat=0`, `CanJoinCombat=0`; Skarn read `0/1`; every
  member's `GetCombatGroupID` was empty. The engine radii are **7 m enter /
  8 m group join**. `probe join` sent the calls, but all three still read
  `IsInCombat=0` / `CombatGetGuidFor=nil` immediately; the final probe showed
  all seven with the same combat GUID. No `EnterCombatFailed` event lines were
  recorded. The owner visually saw Skarn join and the other two run in the
  opposite direction near a narrow bridge; the final flags do NOT prove their
  physical participation. The new probe-only build adds positions, host
  distances, and actual `CombatGetInvolvedPartyMember` enumeration, plus
  `!chaos_nemesis probe group` (`SetCombatGroupID` + `SetCombatGroupAndEnterCombat`
  with `CHAOS_NEMESIS_PROBE`; host group left unchanged). Automatic aggro is
  unchanged. Offline: Lua lint **17 files / 0 errors**, `sim_nemesis`
  **826/826**. Packed+installed **740830 bytes**; installed pak extraction
  verified `Nemesis.lua` (**70052 bytes**). **Live next step:** full BG3 restart
  + load, fresh ambush, engage, run `probe`, then `probe group`, wait ~2 s and
  run `probe` again; capture a NEW 018-21 log. Compare positions/distances and
  actual party enumeration. If the host group remains empty, explicitly
  assigning a shared host group is the next candidate, not something this probe
  changes. Restored-party adoption remains a separate open issue.

- **v3.121 — whole-party aggro + halfling portraits SHIPPED (2026-12-22, branch
  `feat-nemesis-party`)**: obs #018-18 (v3.120) had an automatic ambush fire and
  log `ambush trigger spent (1 / 2)`, but after the owner shot one member the
  combat log showed only 3 participants; the other living members did not join.
  `nemAggroMembers()` now applies EVIL + `SetHostileAndEnterCombat` to every
  living member on both proximity and player-provoked engagement. The latter
  requires the host to be in combat, so a nemesis/wild brawl is not redirected
  onto the player. `tools/sim_nemesis.py` scenarios 40/41: **816/816**; the
  pre-fix mutation fails the new whole-party assertion; Lua lint **17 files /
  0 errors**. `PORTRAIT_ICONS` + explicit `Icon` attributes fix the crowd-donor
  `Portrait_Unknown` inheritance: **178** halfling templates, including Moloth.
  An isolated generator run produced **1958 templates / 178 icons**, and the
  installed pak was extracted and checked (**738913 bytes**). The Moloth/halfling
  portrait eye-check is confirmed in 018-19; whole-party aggro remains open and is
  being probed by v3.123. Flee/despawn and save/reload spent-ledger checks remain
  pending. Restored-party adoption remains a separate open issue.

- **v3.120 — first nemesis XP gate lowered to 2% (2026-12-21, branch
  `feat-nemesis-party`)**: owner requested a much earlier automatic trigger
  after the 34% gate blocked the current save. `NEM_XP_GATE_1` is now `0.02`;
  the second gate remains `0.67`. This applies to the first automatic
  ambush/crash gate; forced console routes still bypass gates and never spend.
  `sim_nemesis` **811/811** (new 1%-blocked / 2%-spawn boundary), Lua lint
  **17 files / 0 errors**. Packed and installed (**737245 bytes**); live
  automatic-spend retest pending. After a full restart/load, wait for the
  automatic ambush at the current low XP, aggro it, confirm
  `nemesis: ambush trigger spent`, then save/reload and verify the restored
  spent count. **Superseded by v3.127: the first gate is again 34%.** The
  restored-party adoption gap remains a separate open issue.

- **Nemesis party MVP + obs #018 fixes (2026-12-18, branch `feat-nemesis-party`)**:
  recurring named rival party. MVP packed+installed: `ChaosNemesis` ledger
  (ordered growing roster, core of 4, owner party-size table), commands
  `!chaos_nemesis [status|probe|force [N]|fleetest [kill]|reptest [probe]|reset]`. **force
  WORKS in game** (tutorial save: 1 hostile spawned, named "Zarvok the
  Horned Shadow", equipped, fought rounds 1-7, died; gate bypass logged).
  obs #018 (log in `docs/disposable-text/`) found three bugs, all fixed:
  (a) runtime-registered Died listener never fired → now ONE load-time
  listener + `FLEE_ARMED` registry (MMM load-time pattern); (b) fresh actors
  read HP=-1 until settled → fleetest's 1-HP setup waits 1 s and rejects
  non-positive readings; (c) independent race/gender rolls vs the matrix's
  FIXED-sex donor combos made 2 of 3 recruits unspawnable → combo-based
  generation + same-build substitution fallback for pre-fix entries.
  **obs #018-3: CHAIN VERIFIED in game** — `!chaos_nemesis fleetest kill`:
  poll caught the death same-tick, Resurrect ok, Invulnerable boost, flee
  sprint, despawn. Resurrect reads HP=0 at the tick but the mob AUTO-HEALS
  +32 (full) just after respawn. **Phase-2 XP probe SOLVED**:
  `entity.Experience` fields TotalExperience / CurrentLevelExperience /
  NextLevelExperience readable live (GOTCHAS §8) — XP-paced triggers
  unblocked. **Phase-3 design input from owner**: death tick costs -20
  faction reputation (CHAOST body carries a faction), grants +20 XP per
  kill (repeatable farm), resurrected mob can initiate dialogue — reputation
  handling is the open design question (backlog entry has the options).
  Use `!chaos_nemesis reset` to clear old test rosters. sim_nemesis
  721/721, full suite green; GOTCHAS §7/§8 have the findings. **Mods reload
  ONLY on a full BG3 restart + load** (owner confirmed 2026-12-20: "load a
  game" always means restart). **obs #018-4**: all no-SetFaction spawns read
  Neutral NPC_cfb709b3-… via GetFaction; no reputation API among candidates.
  **obs #018-5 (reptest evil)**: SetFaction(EVIL) VERIFIED — immediate reads
  stale (Neutral), +2 s reads Evil_4be9261a-… via BOTH GetFaction and
  entity.Faction field_18/field_8 (= faction GUID; field_0 = entity handle,
  [DEAD] tag only while unsettled; wolf control stayed Neutral). Post-kill
  probe inconclusive on death/rep — IsDead now logged every probe round.
  **OWNER CONFIRMED (2026-12-20): all three 018-5 bodies died; NO floating
  rep text on ANY kill (EVIL or neutral) — faction does NOT drive visible
  rep in the wild; the 018-3 -20 is context-linked (tutorial/witnesses/
  dialogue). Dead bodies stay readable; field_0 [DEAD] = unsettled marker,
  not death. **Phase-3 integration SHIPPED (owner chose accept & proceed
  2026-12-20)**: every `spawnParty` member is now armed with the verified
  death→resurrect→Invulnerable→flee→despawn chain at spawn (forward-
  declared armFleeOnDeath/FLEE_DIST). sim_nemesis 731/731, full suite
  green. Reputation cost accepted for now. **Flee polish shipped
  (obs #018-6)**: double sprint (MMM timeline, ~8.5 s to despawn) + random
  corny overhead line per flee (CHAOS_FLEELINE_1..6 statuses + XML loca
  texts) + pcall/position diagnostics in the log + NEM_ACTIVE cleanup at
  despawn. **obs #018-7 VERIFIED in game**: corny lines on both members,
  mob #2 sprinted off visibly; mob #1 boxed in (no path to the fixed flee
  point) despawned on the spot — accepted pathing limitation. Next:
  ambush/crash trigger channels, XP-paced timing.****
- **v3.119 — trigger-ledger registration fix SHIPPED + INSTALLED
  (2026-12-21, branch `feat-nemesis-party`)**: obs #018-12..14
  proved the same-save chain re-rolled the level-7 budget instead of restoring
  it. Root cause: `ChaosNemesisTrigger` was absent from both bootstrap mod-variable
  registration lists, and its fallback user variable was not registered either;
  SE requires registration before save deserialization. v3.119 registers the mod
  variable on server + client and maps/registers `ChaosUL_NemesisTrigger` for
  the fallback backend. New `tools/sim_bootstrap_vars.py`: pre-fix **4/12**
  (the four trigger registrations missing), post-fix **12/12**; lint 17 files,
  sim_nemesis **810/810**, sim_storage_backend **33/33**. **Packed and installed;
  018-15..16 partially verified live (2026-12-21).** 018-15 rolled/wrote level-7
  budget 2, then used forced `trigger ambush`; forced routes do not spend. After
  a full restart/load, 018-16 restored `budget 2 spent 0`, proving registration/read
  of the initial row. Spend persistence still needs an automatic ambush/crash
  engagement (or another path that actually calls `nemTriggerSpend`) before
  save/load. 018-17 verified the full seven-member death/flee/despawn chain,
  but was another forced-route ambush (no `trigger spent`), so spend
  persistence remains pending. The 018-11 restored-party adoption gap remains
  a separate open code issue.
- **v3.118 — engaged-by-others check SHIPPED (2026-12-20, branch
  `feat-nemesis-party`, owner decision after obs #018-9)**: a waiting
  ambush party that ends up in combat WITHOUT our aggro code firing —
  dragged into another group's fight OR provoked by the player attacking a
  member (the engine's retaliation turns them hostile on the player) — now
  counts as ENGAGED: in the 15 s heartbeat, any waiting member reading
  `IsInCombat == 1` spends the budget (automatic channel only; forced
  console routes never spend) and clears the waiting state, so the v3.116
  disengage despawn applies when the player next leaves combat (living
  members vanish ~1 s after combat ends) instead of waiting for the TTL.
  Our proximity aggro keeps precedence when the host is within 12 m
  (player-facing behavior unchanged). sim_nemesis 810/810 (scenario 39);
  mutation test pre-fix fails the 4 new checks; full suite green.
  Owner retest: provoke a waiting party by shooting a member, watch for
  "engaged by others/player" in the log within ~15 s, then flee -> living
  members despawn when combat ends. **018-11 CONFIRMS active-party adoption
  gap**: after loading a save with an active nemesis party, status loaded a
  7-member roster but reported `active this session: 0 alive / 0 dead`;
  restored actors are not re-registered. Save+load trigger-ledger test is
  deferred to the planned older-save probe (018-10 was inconclusive).
- **v3.117 — nemesis edge cases SHIPPED (2026-12-20, branch
  `feat-nemesis-party`, owner pre-test review)**: (1) **pathable-only ambush
  centres** — Wild.lua's v3.113 spot picker is parameterized (`pickSpot`) and
  exported as `WildFindSpot`; the ambush centre is walkable AND reachable
  from the host (the obs #018-8 Grimjaw fix at the source). Automatic channel
  skips the heartbeat when no pathable spot exists (no spend); the forced
  console route and a missing gate fail open to a raw bearing (one-time log).
  (2) **trigger state persists**: per-level budget/spent/channel-flags live in
  the `ChaosNemesisTrigger` ledger (one line `level|budget|spent|au|cu`),
  restored on upkeep after load, written on roll and on every spend —
  save+load can no longer re-roll or refund; level-up rolls fresh;
  `!chaos_nemesis reset` clears it too. (3) **spending on engagement**:
  automatic ambush spends ON AGGRO (our combat-start detection), crash at
  spawn (= engagement); a party swept while unengaged leaves the budget
  intact so a retry can happen. (4) **TTL sweeper**: a party stuck in any
  blocked state while the PLAYER is out of combat is cleared after 20 min
  (owner range 10-30 min; one constant `NEM_PARTY_TTL_MS`); active fights are
  never swept. sim_nemesis 801/801 (scenarios 34-38), mutation test pre-fix
  fails; sim_reach_gate + full suite green (`findGroupSpot` signature anchor
  preserved). Owner retest after restart + load: `trigger ambush` -> aggro ->
  flee (despawn + gate reopen); reload mid-level -> `trigger` shows the spent
  budget restored; leave a waiting ambush unengaged > 20 min -> swept, budget
  intact, retry possible.
- **v3.116 — nemesis disengage cleanup SHIPPED (2026-12-20, branch
  `feat-nemesis-party`)**: obs #018-8 playtest (v3.115, party 6 / level 7,
  forced ambush of 5): the XP gate correctly blocked automatic triggers at
  13% (3611/27337); 4 members died and completed the resurrect->flee->despawn
  chain; **Grimjaw the Twice-Dead survived outside the walkable area**
  ("No path" forever) and — because any NEM_ACTIVE member blocks the
  one-party gate — the ambush gate stayed blocked even after COMBAT ENDED.
  **Owner decision**: when the player party leaves combat (fleeing etc.),
  despawn any LIVING nemesis members; no budget refund (they return 1-2 per
  level anyway; fleeing is a valid strategy). Implemented as a dedicated
  1 s poll on the `DB_Players` combat state (true->false transition only) —
  NOT an Osiris CombatEnded listener (obs #018 Died-listener lesson); dead
  members keep their flee chain; a waiting (not yet aggroed) ambush party is
  skipped; SessionLoaded restarts the poll via WaitForRealtime so the first
  DB read happens outside the restricted context (GOTCHAS §3). sim_nemesis
  773/773 (scenarios 27-33); mutation test: pre-fix code fails 10 checks.
  **Owner test**: full restart + load, `trigger ambush`, aggro, then flee
  out of combat -> survivors should vanish within ~1 s and the gate reopen.
  Open calibration: the ambush spawn centre can land outside walkable space
  (the Grimjaw case) — cleanup covers it now; a walkability-validated spawn
  probe is a possible follow-up. Budget persistence still in-memory only.
- **v3.115 — phase-2 nemesis ambush/crash triggers SHIPPED (2026-12-20,
  branch `feat-nemesis-party`)**: per-level budget `rand(1,2)` + XP gates
  (34%/67% of `CurrentLevelExperience/NextLevelExperience`), 15 s ambush
  heartbeat (30–40 m spawn, 12 m proximity aggro via EVIL faction +
  `SetHostileAndEnterCombat`), `CombatStarted` crash channel, tutorial /
  load-grace (60 s) / camp-quiet (30 s) / active-party gates. Crash fights
  reuse the `CHAOS_Spawn` tag so `reinforce()` suppresses further waves
  (fight vs our own patrol). New console: `!chaos_nemesis trigger`
  (budget/XP/level state dump) + forced `trigger ambush|crash`.
  `spawnParty` accepts an optional centre `(cx,cy,cz)`. sim_nemesis
  756/756, full suite green, lint clean. **Owner test instructions**: full
  restart + load, then `!chaos_nemesis trigger` to verify budget/XP
  semantics; `trigger ambush` / `trigger crash` for quick forced tests.
  Calibration items: XP semantics (owner read 20/26 at lvl1→2), budget
  persistence (in-memory only for now), ambush spawn distance tuning.
  Real-gate test: reach 34% XP → ambush/crash roll; walk within 12 m to
  aggro an ambush; confirm crash fights get no extra reinforcement waves.
- **v3.114 — per-round reinforcement trigger model SHIPPED (2026-12-18, branch
  `feat-per-round-reinforcement`)**: owner-approved redesign from obs #017. Replaces the
  opening-roll + miss-stack + escalation-ladder + second-wave system with per-round rolls.
  Each combat round (from minRound=2), roll against `min(ceiling, pressure)`. Pressure ramps
  quadratically: `ramp * (rounds_in)^2 * (party/4) * diffMul`, resets each fight and after
  each wave. On hit: wave lands this round, `cooldown = cooldownBudget/party` rounds
  (persists across fights, ticks down only during combat). Ceiling 10/20/30%
  (baseline/tactician/honour). **Pets excluded from party count** (`partyInCombat` now uses
  DB_Players only). Simulated in `tools/sim_per_round.py` — party 8 honour: 17.3% of fights,
  peak arrival R4-R5, round 3 only 10% of arrivals (was: the clock round). Tune.lua knobs
  remapped (chance→ceiling, round→minRound, ladder→cooldownBudget, odds→ramp); shout spells
  unchanged. All sims PASS (sim_difficulty_probe.py and sim_tune.py updated for new model).
  **Next playtest eyeball: reinforcement frequency feels right (~1 in 6 fights for 8-party),
  arrivals spread across R3-R6 not clustered at R2-R3, cooldown prevents back-to-back brutal
  fights.** Rounds.lua escalation functions and Flavor.lua incoming/turned/nudge toasts are
  now dead code (kept for sim_rounds.py compat).
- **v3.113 — wild-spawn reachability gate ("pocket guard") SHIPPED (2026-12-18, branch
  `feat-spawn-reach-gate`)**: the witness is PROVEN — owner reran `!chaos_pathprobe`
  with open ground east: positive control `FindPath=true, GoalFound=true, waypoints=5`,
  negative (300m up) `FindPath=false`. (The first run's positive failure was the target
  being inside rock at the sigil — the witness was honest, the control was badly placed.)
  Field honesty noted in GOTCHAS §2: gate on `GoalFound` only (`ErrorCause`/`DestinationReached`
  are not honest). The gate itself: `findGroupSpot` (Wild.lua) now runs one synchronous
  host→candidate pathfind (`spotReachable`) after a candidate passes walkability + drift +
  clash; `GoalFound=false` → reject + try the next angle (≤6) with a `wild: spot rejected -
  no path from host (pocket guard)` log line. **Fail-open** on any API trouble (no
  Ext.Level / no AiGrid / throw / unresolvable host handle) with a one-time `gate inactive`
  warning. Center-only per owner ruling; the per-member post-spawn check stays a
  CONDITIONAL follow-up (the half-in/half-out split came from per-member fallback solves) —
  add it only if playtests still show pocket spawns. New gate `tools/sim_reach_gate.py`:
  16/16 checks (accept / reject-all-6-tries / fail-open-on-throw with one-time warning /
  fail-open-on-no-AiGrid / silent-off-on-no-handle / pre-fix discrimination — pre-gate
  Wild.lua accepts the unreachable spot, post-gate rejects it). lint + all sims PASS.
  **Next playtest eyeball: watch for `spot rejected` log lines (proves the gate fires) and
  that no pack spawns inside geometry.** v3.111/v3.112 probe story lives in GOTCHAS §2/§3
  and console-commands §3.17.
- **v3.110 — reinforcement equip gate aligned to the generic `prof` rule (2026-12-18,
  branch `fix-reinforce-prof-gate`)**: owner request — consistency with the wild path.
  New `canEquip(entry)` helper in Chaos.lua (prof present = equipable); the reinforcement
  spawn sites no longer use the coarse `etype/ltype == "Humanoid"` check: pack members and
  the team-pool fallback pass `canEquip(e)`, leaders pass `teamLeader or canEquip(leader)`;
  CHAOST team entries (no prof field) keep their explicit always-equip. Effect: **40
  non-humanoid DB entries** (minotaur, azer, mind flayer, skeletons, cambions, ogre,
  drider, red caps, myrmidons, animated armor, vampire …) now carry weapons/armor/potions/
  support in reinforcement waves — a lever for the non-humanoid power gap; innate
  attackers (wolf, imp, owlbear, werewolf …) still get nothing. The 2 prof-less humanoid
  entries (Werewolf, Gnome Deep Ranger) now match wild-path behaviour (nothing) — Gnome
  Deep Ranger looks like a data gap (vanilla stats carry no Proficiency Group); equipping
  it would be a DB-generator data change, not a rule change. New gate
  `tools/check_equip_gate.py` (static call-site assertions + real canEquip × real
  CreatureDB census via lupa): PASS, and fails on the pre-fix Chaos.lua. lint_lua clean.
  In-game verify next session: minotaur/ogre/skeleton waves should show `equip:` log
  lines; wolf packs still none.
- **v3.109 — spiky-arrow cap (2026-12-18, branch `fix-spiky-arrow-stacks`)**: owner bug report — a mlvl-11 hunter
  carried a 5-arrow Smokepowder stack and fired 2/round (near party wipe). Root cause:
  `supportSlot` (Equip.lua) gives every ranged pick a 3-6 stack, and the v3.48 ruling
  gated only WHO gets Smokepowder (mlvl >= 11), not HOW MANY. Fix per owner ruling: spiky
  arrows (Smokepowder + Detonation) are qty 1, at most ONE spiky pick per mob (never both,
  never stacked); extra spiky rolls reroll to a plain arrow of the same pool; plain arrows
  keep their stacks; the mlvl >= 11 gate is preserved. New gate
  `tools/sim_support_arrows.py` (lupa venv `/tmp/opencode/luachk`, recreated 2026-12-18):
  8512/8512 checks on the real Equip.lua; old code proven broken (223/300 trials with
  stack > 1, 46 mobs with > 1 spiky pick). `tools/lint_lua.py` clean — run it with the
  venv python, system python3 has no lupa. Backlog updated with the owner's non-humanoid
  ideas (budget multiplier +10/15/25%, generic `prof` gating — the wild path already gates
  on `entry.prof`, the reinforcement path still uses the coarse `etype == "Humanoid"`
  gate, Chaos.lua:505/554 — and the level-label answer: cosmetic, HP is native stat-block
  Vitality, scaling is budget math). Detonation's missing mlvl gate flagged, unchanged.
  Pak rebuilt + installed via `tools/pack_mod.sh mods/chaos-reinforcements --install` at
  merge time. In-game verify next session (log line `support: ranged band N` marks
  recipients).
- **v3.108 — perk-shield names + full item name/colour audit (2026-12-18, branch
  `fix-perk-shield-names`; PAK INSTALLED)**: owner asked for a re-audit of name /
  description / colour / actual enchantment across the custom items. Verdict: **weapons
  fully aligned** — every printed "+N" equals `WeaponEnchantment(N)` and the colour band
  is correct; the v3.85/v3.86 lying-name bug stays fixed (the owner had misremembered it
  as recent — it was armor all along, and armor colours are BY DESIGN ladder-position,
  GOTCHAS §4: "the AC rung is NOT the law"). Armor names are honest (printed claim == AC
  delta over the mundane base); descriptions can never lie (0 of 1046 indexed templates
  carry "+N" in the description text). Shipped change: the three ability shields
  `ARM_Shield_30/31/32` (Wis/Str/Cha +2, the stronger tier of the _2x perk shields) got
  their own names — **Shield of the Oracle / Shield of the Titan / Shield of the
  Champion** — via `item_name_table.json` + `gen_item_templates.py` (now 75 CHAOI
  templates) and are ACKed in `check_item_rarity.py` (flavour name on a +1 AC rung is
  deliberate). Gate: 0 error / 7 warn (the known epic `_150` rungs). **Tool fixes along
  the way**: `gen_item_templates.py` now treats an explicit `item_name_table.json` entry
  as a rename request even when the borrowed name is honest (previously such entries
  could never be targeted); `gen_item_name_index.py` GAME now points at the documented
  Steam install path — the repo has been a bind mount of the game's Data/Public since
  2026-12-18, so ROOT.parent no longer holds the vanilla paks. **Owner: look at the three
  shields in a shop next session** — old saves keep the old "Shield +1" name until the
  item is re-acquired.

- **Harness repair (2026-12-17, branch `fix-sim-wild-monitor-vars-mock`; tools-only, no
  pak/version change)**: `tools/sim_wild_monitor.py` was broken since Wild.lua gained the
  WildAtCamp ModVar (v3.48.2) — `pcall(Ext.Vars.RegisterModVariable, …)` indexes Ext.Vars
  BEFORE pcall runs and the sim's proxy answers unknown keys with a no-op function, so the
  main chunk died at load. Mock now provides a real `Ext.Vars` table (RegisterModVariable
  recorded, GetModVariables returns a live per-uuid vars table), the
  `Ext.Events.SessionLoaded:Subscribe` self-first mock, and CHAOS_MODULE_UUID.
  **All 13/13 sims green** (wild_monitor 74/74). Remaining coverage gap, not addressed
  here: the heartbeat gate itself (safe patterns / crime-region carve-outs) still has no
  harness check — monitor() is covered, heartbeat() is not.

- **v3.107 — wild spawns inside Ebonlake Grotto FIXED (2026-12-17, branch
  `fix-tiefling-team-bodies`; PAK INSTALLED)**: owner reported wild packs spawning inside
  the Myconid Colony hub (obs #016, captured live: Fiend pack at map (74,-53), Beast pack
  at (137,-123)). Root cause: the Underdark shares WLD_Main_A with the surface (no
  LevelLoaded entering the colony), and the colony's crime trigger has an EMPTY
  TriggerRegion, so the crime region reads as the GUID fallback
  `WLD_Main_A_d8a5e451-…` — matching no safe pattern (GOTCHAS §3, new bullet). Fix:
  `"d8a5e451"` added to WILD_SAFE_CRIME_PATTERNS. **Owner: reload, then walk the colony
  edges** — rolls stop inside the ~90x76m trigger polygon; if packs still spawn within
  the visual hub from the outskirts, next step is a position-based gate. Harness: lint
  16/0, 12/13 sims green — `sim_wild_monitor.py` is broken PRE-EXISTING (stale Ext.Vars
  mock, fails on committed code too; backlog entry added). Untouched from v3.106:
  **tiefling team body fix awaiting owner confirmation on the next wild tiefling team**;
  **obs #014 re-test still pending** from v3.104.

- **v3.106 — naked CHAOST tiefling teams FIXED (2026-12-17, branch `fix-tiefling-team-bodies`;
  PAK INSTALLED)**: owner reported a wild team-mode pack of 4 naked tieflings with full AC +
  equipped weapons (obs #015, wild log group 18). Root cause: RACE_VISUALS["tiefling_m"] stamped
  PLAYER character-creation bodies because no vanilla MALE tiefling Guard_* carries its own CVRID
  (GOTCHAS §5, new bullet). Fix: probed live via a !chaos_look TieflingTeam ladder (probe-only
  entry, since removed), owner picked GUARD-F — the female Asmodeus Guard_Ranger armoured body
  `d358b064-…`, the only armoured tiefling body that exists — and it is now stamped for ALL
  tiefling_m classes (single-body pattern like halforc/gith). Verified in the installed pak:
  178x new CVRID, 0x old player bodies. **Owner: confirm on the next wild tiefling team.**
  Side effect: the gen_teams.py regen re-rolled the cleric/druid spell kits (by design — every
  regen re-rolls; CHAOS_SEED=<int> pins them if ever needed). Untouched from v3.105: **obs #014
  owner re-test still pending.**

- **v3.105 — "how many wild packs are up?" is visible in play (2026-12-11, branch
  `fix-difficulty-probe`; PAK INSTALLED)**:
  the owner asked for the 0-3 wild count on the settings-panel button (or as hover text). Both are
  **impossible from Lua** — that badge is a spell's CHARGES and nothing sets charges at runtime, and
  tooltips are loca handles (GOTCHAS §4, new bullet, so this is not re-litigated). What shipped
  instead rides channels we already own: the live count is a suffix on the wild toasts —
  `A hostile warband prowls nearby... (2/3 up)`, and on the side that removes a pack
  (`The wilds quiet down (1/3 up)`, fired by the idle reaper / TTL expiry / a wiped pack, never by
  aggro: an engaged pack left the pool and the party notices) — plus **`!chaos_up`** (one line per
  pack: alive/total, type, faction, map coords, metres from the host, which clock ends it).
  `!chaos_status` already carried the total as `groups N/3`. Adopt toast wording was shortened so the
  suffix stays inside the 82-char toast width. Gates: lint_lua 16/0, all eight sims green; no harness
  executes Wild.lua, so the count lines themselves are unverified until the owner runs
  `!chaos_up` (also: `dropped` counter + `Announce` sit inside the wild monitor tick, which has no
  sim).
  Untouched from v3.104: **obs #014 owner re-test still pending.**

- **v3.104 — obs #014: rolled waves were being cancelled by a false "our own patrol" (2026-12-11,
  branch `fix-difficulty-probe`; PAK INSTALLED)**:
  the owner's honour fight rolled twice (`TRIGGERED (chance 60%)` → round-2 wave; escalation
  `30% rolled 16 HIT`) and nothing ever spawned. The log names the culprit:
  `party: 8 enemies: 19` then `fight vs our own patrol - no reinforcements`. The patrol guard tested
  `e.fac == WILD_EVIL_FACTION`, but `Evil NPC_64321d50-…` is **vanilla's generic evil-NPC faction**
  (vanilla assigns it in `Act1_DEN_DruidAttack.txt:2072`; whole encounters are baked into it) — every
  Duergar and the drow Absolute Guard in that Underdark fight carried it, so enemy #1 matched and both
  waves were cancelled. Ownership is now registry + our own `CHAOS_Spawn` tag only (both persist; the
  registry is also rebuilt on load from the `SpawnNames` ledger), and the cancel logs **which**
  channel matched, which it never did before. Same roster, second defect: that fight started over
  picked-up stolen goods, so potions/torches/bombs/mushroom piles/a toxic wall/decoder fireflies were
  counted as enemies (19 "enemies", ~9 mobs) and each got a `CHAOS_HONOUR_BOOST`; `discover()` now
  filters through the vanilla `Osi.IsCharacter` query and says so once if SE refuses that call.
  Knock-on fixed: a cancelled wave still incremented `cs.waves`, so the next wave paid the 15% size
  penalty for help that never arrived (`already had 1 wave(s) - strength -15% -> 20%` in that log) —
  `reinforce` now returns the spawned count and only landed waves count.
  Gates: lint_lua 16/0, **new** `tools/sim_ownership.py` 18/18 (vanilla evil-NPC mob is not ours +
  source guard that the faction clause stays out + registry/tag channels + ledger rebuild + item
  filter incl. the "query unavailable" fallback), sim_load_work 20/20, sim_difficulty_probe 29/29,
  sim_rounds 65/0, sim_tune 0, sim_panel_toggle 0, sim_join_toast 35/0, sim_pack_pick 712/712,
  check_pack_entries PASS.
  **Owner re-test pending**: the same kind of fight should now spawn
  (`wave: type … budget …` → `spawn …` → `wave done: N spawned`), the roster lines should drop the
  goods (`discovery: skipped N non-character participant(s): …`), and a genuine own-patrol cancel
  should read `fight vs our own patrol - no reinforcements ( <guid> is ours by tag|registry )`.

- **v3.103 — the difficulty probe was never firing: honour playtests ran the BASELINE ladder
  (2026-12-11, branch `fix-difficulty-probe`; PAK INSTALLED)**:
  obs #013 ("second wave band 0-10% on Honour") is not a wave-math bug — the engine never knew the
  save was Honour. Every captured log since v3.74 prints `difficulty probe: baseline`, so the whole
  honour ladder (`secondWaveMax 30`, `reinforce 60`, `chanceCap 60`, `extraDice 2`, `chaosType 30`,
  wild 45 / 60 s, budget ×1.5, arrival round 2, anchor 8, and `CHAOS_HONOUR_BOOST` on our mobs) has
  been dead in every session. Three facts, all in GOTCHAS §3: Osiris DB reads are **refused inside
  the `SessionLoaded` handler** ("restricted context", already known from Probe.lua v2);
  `DB_HonorMode_Enabled` is written by the vanilla `GLO_HonorMode` goal off **`LevelLoaded`**, ~10 s
  later, so the early read was empty; and the fallback half read `HEALTHBOOST_HARDCORE` off the
  **host**, which `_Hero` guarantees can never carry it (players get
  `STATUS_EASY:PLAYER_BONUSES_EASYMODE` instead). The probe now runs on `LevelGameplayStarted+3s`
  and lazily at roll points, tests the status on **mobs** (`DB_Is_InCombat` minus `DB_Players`),
  keeps positive tiers sticky for the save while a `baseline` read stays provisional and retried
  (15 s throttle), resets (without probing) on `SessionLoaded`, and keeps a raw evidence string
  printed by `!chaos_status` and the new `!chaos_diff` (which can also force a tier for A/B,
  console-commands.md §3.15). Gates: lint_lua 16/0, **new** `tools/sim_difficulty_probe.py` 29/29
  (restricted read, honour-arrives-with-the-level, mob-only hard check, host-with-status must not
  read tactician, throttle + self-heal, override), sim_load_work 20/20, sim_rounds 65/0, sim_tune 0,
  sim_panel_toggle 0, sim_join_toast 35/0, sim_pack_pick 0, check_pack_entries PASS.
  **VERIFIED in play by the owner (2026-12-11)**: the load log now reads
  `difficulty: honour (LevelGameplayStarted+3s) - honour: DB_HonorMode_Enabled has 1 row(s) |
  hard: HEALTHBOOST_HARDCORE: no mob in reach to test` (+00:00:31) and the first fight draws
  `encounter draw: second wave 6% (band 0-30%, difficulty honour)` (+00:01:51) — honour found the
  moment the level is up; `no mob in reach` at load is the expected shape (the hard check only has
  subjects in a fight, and honour short-circuits it). The +4 s line still prints
  `baseline (lazy) … DB_HonorMode_Enabled:Get refused - … restricted context`, which is now the
  point: a too-early probe says so and stays provisional instead of lying for the session.
  obs #013 closed (both captures: `013-…log` / `013-2-…log`).
  Still untested live: the **mob-status path on its own** (a Tactician-without-Honour save), and how
  the honour ladder *feels* now that it actually runs — wave chance 60 / cap 60, band 0-30, extra
  dice, chaos type, wild 45% / 60 s, budget ×1.5. `!chaos_diff` prints the live ladder, `!chaos_tune`
  (v3.92) is the lever if it overshoots.


- **v3.102 — dress hunt CLOSED: 13 `CHAOS_DRESSED` rewrites, no probes left (2026-12-10, branch
  `fix-monster-clothes`; PAK INSTALLED: `ChaosDressed.lsf` = 17 templates)**:
  obs #012's owner runs settled the last open stem — `!chaos_look stonecursed` rendered
  GUARDA = armoured, CROWD = civilian, BARE = bare ("all look like their name suggests"), so the
  Oathbound mob gets the armoured body (`CHAOSDRESSED_StoneCursedGuardA_ac6fff7d-…`) and CROWD stays
  in the ladder as the contrast case. `!chaos_look guard` spawning 5 actors (BARE×2 + CITIZEN +
  GUARDA×2) is correct: the fragment matches Guard Melee and Guard Ranger, CITIZEN only exists on the
  melee ladder, and every BARE row is the pre-fix template, not a live spawn.
  Live dressing (verified re-extracted from the installed pak): vampire + `BASE_Humans`,
  `BASE_Humans_Male_Aggressive`, `Humans_Male_{Guard,Guild,Harper,Zhentarim,FlamingFist}_{Melee,Ranger}`,
  `UND_StoneCursed` — 13 keys, all present in `CHAOS_DB`, each dressed node carrying the pool entry's
  own vanilla stats. The load log now reads `chaos: pool dressed - 13 entries swapped to a
  CHAOSDRESSED template`; that line is the marker to watch on the owner's next session.
  Gates: lint_lua 16/0, sim_pack_pick 712/712, sim_rounds 65/0, sim_tune 0, sim_panel_toggle 0,
  sim_join_toast 35/0, check_pack_entries PASS.
  Open follow-ups (not defects): the unused variants (`RICH`, `GUILD`, `CROWD`-on-Guard,
  `CROWD`-on-StoneCursed) are only there for variety if the owner wants the pool to mix bodies —
  `CHAOS_DRESSED` maps one body per pool entry today, so mixing needs a small code change; and
  dressed spawns still show the default face-in-shadow portrait (no vanilla donor in this family has
  a `Portrait` attribute to copy).

- **v3.100 — the naked-body case: whole pool censused, three human ladders pre-staged as PROBES
  (2026-12-10, branch `fix-monster-clothes`; PAK INSTALLED, 7 templates in `ChaosDressed.lsf`)**:
  owner asked whether the other naked-candidate monsters can be found up front instead of bumping
  into them. Answer: yes, and the surface is small — of **526** `CHAOS_DB` entries, **507** carry a
  body resource of their own, **13** inherited `c0807a07-…` (the vampire has since been minted a body
  → **12** left) and **6** have none at all (Beholder, Vampire Squid + Tentacle, Corpse Flower,
  Myconid). The 12 are all *humans* — the neutral-traveller stems of obs #009, already seen
  half-composed — and `c0807a07-…` turns out to be **`BASE_Humans_Male`'s own** resource
  (`BASE_Bipedal` carries the same id), so they are half-dressed, not invisible. Donor search: no
  male Guard/Harper/Zhentarim/Aggressive/StoneCursed template in vanilla carries a CVRID of its own,
  so the candidates are human resources from neighbouring stems (`..._Crowd_Guard_A d1f4b7e5-…`,
  `Cine_Humans_Male_Guild_Melee_01 2f4005b0-…`, `..._Crowd`, `..._Crowd_Rich_A`, the citizen
  patterns). No offline ranking exists: both shipped visual catalogs in `Shared.pak` are
  `MaterialPresetBank`s (pointer + owning template, no garments).
  Shipped: `tools/gen_look_templates.py` gained **probe-only entries** (no `pool` key ⇒ template in
  the pak, listed by `!chaos_look`, never in `CHAOS_DRESSED`, so an unproven body cannot reach a live
  spawn) and minted Commoner (CROWD/RICH), Guard (GUARDA/CITIZEN), Harper (GUILD/PATTERNED);
  `!chaos_look` now logs `the pool spawns <id>` vs `PROBE ONLY` per entry and points at the fragment
  filter. **Pending the owner's run** (see `docs/console-commands.md` §3.10c): first
  `!chaos_look guard CHAOS_EQ_Outfit_Camp` — if LOOK BARE arrives dressed the stem needs nothing;
  then the labelled ladder per stem. A winner is promoted by giving its variant a `pool` label.
  Gates: lint_lua 16 files 0 errors, sim_pack_pick 712/712, sim_rounds 65/0, sim_tune,
  sim_panel_toggle, sim_join_toast 35/0, check_pack_entries PASS; the installed pak's
  `ChaosDressed.lsf` was re-extracted and read back (7 nodes, each parented to the pool entry's own
  MapKey, `VisualTemplate=""`, a vanilla CVRID). `!chaos_root` still expects 1958 (probe templates are
  not pool entries). Table + remaining candidates in `docs/backlog.md`.

- **v3.93 — obs #010: spawned monster creatures (the vampire) are naked except for our weapon —
  garment packs for them (2026-12-10, branch `fix-monster-clothes`; PAK INSTALLED incl. v3.94)**:
  owner's first vampire sighting: `BASE_Undead_Vampire` spawned bare, holding only the weapon the
  engine rolled for it. Root cause (root-template ground truth, `merged.lsx`): `BASE_Undead_Vampire`
  (MapKey `d9f878df-…`, stats `Vampire`) has **no `Equipment` attribute and no own CVRID** — vanilla's
  clothed vampires are separate story templates (`Vampire_Spawn_Human_Male`, Cazador's court) that
  `build_creature_db.py` filters out, so a spawned pool creature is a bare body. The pack route only
  fired for CHAOST ids (they carry a `<race>_<m|f>_` token); creatures took the armour-item fallback,
  which cannot compose a body (obs #007) and only overwrites the (empty) birth state. Monsters also
  keep NATIVE AC — the Vampire sheet is `Armor 12` + `ArmorType "Cloth"`.
  Shipped shape:
  * 7 new garment packs `CHAOS_EQ_Outfit_*` in `Public/ChaosReinforcements/Stats/Generated/Equipment.txt`
    (vanilla `ARM_Camp_*`/`ARM_Vanity_Body_*` + `ARM_Shoes`/`ARM_Boots_Leather`; no Breast-slot entry
    → native AC untouched). Camp set leads the pool (those are the garments vanilla ships in packs);
    the `ARM_Vanity_Body_*` variants are real stats entries no vanilla pack references — the variety
    bet, to be confirmed in-game.
  * `Equip.lua`: non-CHAOST spawns now read their race (`Osi.GetRace`), get `EQ_Underwear_<donor>` if
    the race is a known humanoid one, else a random `CHAOS_EQ_Outfit_*` if the race is in the new
    `CLOTHED_RACES` allow-list (Vampire/Ghoul/Ghast/Zombie/Mummy/… — grow it from `LOOK-SKIPPED` log
    lines like `RACE_TO_TYPE`), else nothing (`LOOK-SKIPPED`). armour items are no longer handed to
    creatures when a garment is applied (`armor = nil` → native AC, no magic-armour slot either).
  * `Chaos.lua`: `!chaos_packtest [PACK] [TARGET]` now also takes a creature (`vampire`,
    `BASE_Undead_Vampire`, full id) and logs race + default equipment set — the one-command A/B for
    "do garments render on a monster body?". `RACE_TO_TYPE` learned Vampire/Ghast/Mummy/Wight/
    Banshee/Specter/Lich/DarkJusticiar = Undead (vampires used to log `type ?`).
  * Gates: `tools/check_pack_entries.py` (NEW — every pack entry must exist in vanilla stats with a
    RootTemplate on its using-chain; PASS, 24/24); `tools/sim_pack_pick.py` extended to the outfit
    route (459/459, incl. the obs-#009 state where an unregistered outfit pack is rejected and the
    creature keeps its vanilla look); 15/15 Lua files compile; pak rebuilt and lists
    `Stats/Generated/Equipment.txt` (17 packs). `sim_wild_monitor.py` fails identically on pristine
    `main` (harness stub vs recreated lupa venv) — pre-existing, not from this change.
  ⚠️ **v3.93.1 (live console finding): `Ext.Stats.GetStats("EquipmentSet")` is an unknown type
    name on this SE build — it returned an EMPTY table, so the runtime gate read `0/17` and every
    pack give fell back / was rejected (the whole look route was a no-op). Fixed: the probe now
    tries `"Equipment"`/`"EquipmentSet"`/`"EquipmentSets"`, then the no-arg `GetStats()` with a
    pack-name prefix filter, and logs the source; `!chaos_packs` no longer crashes on
    `pairs(boolean)` (it read `EquipmentSetLoaded("")` instead of the probed table); and
    `!chaos_packtest … vampire` no longer matches "Vampire Squid" (ranked match: exact nm wins).
    sim_pack_pick.py covers all three probe paths (657/657).**
  * **v3.94 (probe v2 + calibrated witness)**: the census route looks dead on this SE build, so the
    probe now says so out loud instead of silently mis-gating. Every `GetStats` attempt logs its own
    shape (`threw:` / entry count / first names), two control types (`SpellSet`, `Character`) show
    whether `GetStats` works at all here or only the equipment-set type is missing, and when no
    census exists the gate falls back to a per-name witness, `Ext.Stats.Get(name)` (hands back an
    object only for an entry the game parsed). That witness **calibrates itself on vanilla pack
    names first**: if `EQP_Robe`/`EQ_Underwear_Humans`/`EQP_Splint` are invisible too the witness is
    blind and every name stays UNCHECKED — a fake NO can never reject a give again. `!chaos_packs`
    now arms the probe itself (it used to read the memo table before anything had probed) and in
    witness mode writes YES/NO verdicts for all our packs + the vanilla controls to
    `Chaos_equipment_sets.txt`. `tools/sim_pack_pick.py` covers calibrated/blind/no-Ext.Stats (708/708).
  * **Offline finding that reframes obs #010**: all seven `CHAOS_EQ_Outfit_*` packs put their garment
    in a **VanityBody/VanityBoots** slot (`ARM_Camp_Body`, `ARM_Vanity_Body_*` → `data "Slot"
    "VanityBody"`), while the packs PROVEN to compose in the v3.81 A/B (`EQP_Duergar_ScaleMail` on
    `dwarf_f`) are **Breast-slot** (`_Body`). Vanity slots may simply not exist on a monster body.
    And vanilla never dresses its vampires by pack either: `Vampire_Spawn_A` (MapKey
    `c8bdda43-03ed-4e01-a596-bf67d0b8f6d0`, child of `BASE_Undead_Vampire`, stats `Vampire_Spawn`)
    carries its own `CharacterVisualResourceID` — clothes baked into the CVRID, no equipment list.
  ⚠️ **RUNNED (obs #011, 2026-12-10) — the ladder answered**:
    * census AND witness are dead: `GetStats("Equipment"/"EquipmentSet"/"EquipmentSets"/"SpellSet")`
      → C++ "Unknown stats entry type" + an empty table, while `GetStats("Character")` DOES return a
      table — one our `pairs()` could not walk (v3.95 reads by index first and logs the pairs error).
      `Ext.Stats.Get` returns nil even for vanilla `EQP_Robe`/`EQP_Underwear_Humans`/`EQP_Splint`
      ⇒ **SE has no eyes on equipment sets on this build at all**; whether our packs registered is
      unknowable from Lua (the pak does ship `Public/ChaosReinforcements/Stats/Generated/Equipment.txt`
      — verified with `divine -a list-package`).
    * the visual answer: our `CHAOS_EQ_Outfit_Camp` AND vanilla `EQP_Leather`, `EQP_Robe`,
      `EQP_CC_Barbarian` (Breast-slot, the proven kind) all left the vampire **naked**. Slot was not
      the issue: a template with **no `CharacterVisualResourceID` composes nothing**. obs #007's
      "packs compose body art" only holds for templates that already carry a CVRID — our CHAOST
      donors do. (v3.96 counted this properly, walking `ParentTemplateId`: 506 of 525 pool entries
      inherit a family body, 13 ride the generic `BASE_Bipedal` one — `BASE_Undead_Vampire`,
      `BASE_Humans`, the `Humans_Male_*` faction templates, `UND_StoneCursed` — and 6 have none:
      beholder, squid/tentacle, myconid, corpse flower.)
    * spawning vanilla's clothed child template (`Vampire_Spawn_A`, own CVRID, no VisualTemplate of
      its own) rendered a **head only** ⇒ routing the pool through vanilla story templates is out.
  * **settled live (obs #011 #4, v3.97 ladder + v3.98 pick)**: on children of `BASE_Undead_Vampire`,
    `bafff507-…` (`Vampire_Spawn_A`'s body resource) renders a **floating head in every shape** -
    VisualTemplate inherited, cleared, or parented to the donor template itself - while
    `13f69fca-…` (`Vampire_Spawn_Human_Male`, a body resource vanilla dresses a real NPC with) +
    `VisualTemplate=""` renders **fully clothed**. Cazador's body → bare head, our `human_m` body →
    torso only. So the rule is: the body resource must be a complete NPC resource, not merely
    "same family" (`BAD_DONORS` now carries `bafff507-…` too).
  * **live shape (v3.98)**: `tools/gen_look_templates.py` mints one child per dressed entry from the
    pool template's OWN template (Name/MapKey/Stats/SpellSet/Type + `VisualTemplate=""` +
    `CharacterVisualResourceID`) → `RootTemplates/ChaosDressed.lsf` (uuid5 namespace frozen) +
    `Server/LookTemplates.lua` (`CHAOS_DRESSED` pool rewrite + `CHAOS_LOOK` for the probe).
    `Chaos.lua dressPool()` rewrites the id inside `CHAOS_DB` at load, so every spawn route gets the
    dressed body with stat block/AC/abilities untouched. The winner reuses the v3.96 MapKey
    (`CHAOSDRESSED_Vampire_9b57719f-…`), so spawns saved under the old broken shape simply get the
    fixed body.
  ✅ **VERIFIED in play (2026-12-10)**: `!chaos_look` → `LOOK BARE` bare, `LOOK DRESSED` clothed;
  `!chaos_packtest CHAOS_EQ_Outfit_Camp vampire` spawns a **dressed** vampire; `!chaos_root` still 1958.
  * **v3.99 console hygiene**: the owner's paste showed four `FetchStatEntries(): Unknown stats entry
    type` lines after `!chaos_packtest` — that was OUR census (known blind, GOTCHAS §5), not a failure.
    The give/`!chaos_packtest` path now calibrates only the per-name witness; the census runs when
    forced (`!chaos_packs`) or when `Ext.Stats.Get` is absent. `sim_pack_pick` grew the two checks that
    pin that behaviour (712/712). Also recorded: `!chaos_root` prints SE's own
    `MakePolymorphicRef(): … unknown type 'lightProbe'` noise when it walks 34k vanilla templates.
  ⏭️ **Owner's next move**: a REAL vampire in play (`!chaos_force` / wild ambush) should now be clothed;
    `!chaos_look` is the regression check (BARE naked / LOOK DRESSED clothed), and
    `!chaos_look 1 EQP_Leather` says whether garments compose on top of a dressed body. Known cosmetic
    gap: dressed spawns still show the default face-in-shadow portrait (no `Portrait` override in the
    minted node). Dressing the other 13 generic-body pool entries stays on the backlog until one is
    seen bare - each needs a body resource proven on that body, and `!chaos_look` is the test.

- **v3.92 — live number TUNING behind that panel: rebalance the waves in-game, no repack (2026-12-08,
  new `Server/Tune.lua`; PAK BUILT BUT NOT INSTALLED — needs
  `./tools/pack_mod.sh mods/chaos-reinforcements --install` + restart; `!chaos_root` still 1958)**:
  the owner's real problem is iteration cost — "tweak a config, repack + relaunch and get back is
  5min+ (the game takes ages to load)" — while the three reinforcement waves still need balancing.
  The enabling fact (GOTCHAS §4): every decision calls `diffProfile()` at roll time, so wrapping
  that one function bends the engine mid-fight, from the next roll on.
  * Six shouts under the panel (v3.91's `CHAOS_CONFIG_MENU` unlocks them): **Wave Chance**, **Arrival
    Round**, **Escalation Waves**, **Ladder Odds**, **Wave Size**, plus **Revert To Defaults**. Owner
    picked the compact interaction: one button per knob, cast = one step up, **wraps** back to the
    lowest after the highest — so opening the panel toasts the whole current line
    (`wave chance 38% | arrival round *4 | escalation waves *2 | ladder odds 1x | size 1.0x`, `*`
    = bent) and every cast toasts the new value too.
  * Knobs are **factors on the current difficulty's profile** (chance/odds/size) or absolute small
    ranges (round 1-6, ladder 0-5), so the difficulty ladder keeps its shape and Honour's numbers
    stay vanilla while you tune Tactician. Landing back on the default index clears the knob.
  * Persistence: `ChaosReinforcements.tune` (`tier:knob=idx,...`), restored at SessionLoaded and
    logged; `!chaos_status` now prints a `tuning (tier): ...` line so a bent session can never read
    as vanilla. Console: `!chaos_tune` (list) / `!chaos_tune <knob> [index]` / `!chaos_tune reset`
    (exact values, since the shouts only step).
  * Offline: `tools/sim_tune.py` — 16 checks on the real Tune.lua (step, wrap, default-clears,
    chanceCap scaling, `escW1/escWN` rescale, tier isolation, save/load round-trip, revert shout,
    toast wording) **plus** the wiring gate (every knob shout exists in stats, is unlocked by the
    panel, and has both loca handles). All pass; `sim_rounds.py` still 65/65 (Rounds.lua now exports
    `ESC_PCT1_DEFAULT/ESC_PCTN_DEFAULT`); 15 Lua files compile; pak 690305 bytes.
  ⚠️ **Needs an in-game pass**: the six new buttons appear when the panel is open (10 total);
  casting one mid-fight changes the *next* roll (a wave already armed for this combat keeps its
  plan); `!chaos_status` shows the tuned line. Untouched knobs to add later if the owner wants them:
  `stackMin/stackMax` (the miss ratchet), `heartbeatMs`/`wild` (the wild engine), `secondWaveMax`,
  `extraDice`, `leader`, `maxSpawns`, and the dynamic tooltip (per-value loca handles, ~42 strings —
  skipped in favour of toasts).
- **v3.91 — the two switches move behind a settings PANEL toggle (2026-12-08, stats + Lua, branch
  `feat-config-panel`; PAK BUILT BUT NOT INSTALLED — needs
  `./tools/pack_mod.sh mods/chaos-reinforcements --install` + restart; `!chaos_root` still 1958)**:
  the owner pointed at the installed `Configurable Party Limit` mod ("one call opens a small
  side-panel with all the options") and asked whether we can do the same, because more options are
  coming. Answer: yes, and with zero UI code — the effect is built out of a toggled passive + a
  status whose `UnlockSpell` boosts make the option shouts appear (full write-up GOTCHAS §4).
  Shipped shape (owner's two calls: this pass only moves the existing switches, and the button goes
  on the HOST character only):
  * new stats file `Stats/Generated/Data/CHAOS_Config.txt`: `Passive_CHAOS_Config`
    (`IsToggled;ToggledDefaultAddToHotbar;Highlighted`, `ToggleGroup "ChaosConfig"`) →
    `CHAOS_CONFIG_MENU` status (`UnlockSpell(Shout_CHAOS_Wilds);UnlockSpell(Shout_CHAOS_Reinforce)`,
    portrait indicator kept on purpose so "the panel is open" is visible). 4 new loca handles.
  * `Toggle.lua`: grants the **passive** (was: `AddSpell` of both shouts), un-learns those shouts
    across `DB_Players` (pre-panel saves carry them permanently), persists a third settings field
    (`w r m`) and replays an open panel after a load, and listens to `StatusApplied`/`StatusRemoved`
    (arity 4) so any route — hotbar toggle, console, right-clicking the status — reports the same.
  * new console command `!chaos_menu [on|off]` (recovery path if `AddPassive` is refused; docs).
  ⚠️ **Needs an in-game pass**: host shows the "Chaos: Settings Panel" button (log
  `panel: passive granted to <guid>`); ON → toast + both shouts on the bar + status icon; OFF →
  they vanish; companions no longer have the shouts permanently; save with the panel open → reload
  → log `panel: re-opened after load`. Known cosmetic wart: `!chaos_menu off` does not un-tick the
  hotbar toggle, so one click re-syncs it.
- **v3.90 — the pressure channels dialled DOWN: the ladder becomes WINDOWS, the opening roll
  gets a ceiling (2026-12-07, Lua only; `!chaos_root` still 1958; PAK REBUILT BUT NOT
  INSTALLED — game running; needs `./tools/pack_mod.sh mods/chaos-reinforcements --install` +
  restart)**: the owner played v3.84 and called it "a little too aggressive — almost always the
  toast in round 1 and reinforcements by round 3 or 4, which removes pretty much all the Chaos
  factor". The diagnosis, asked for before touching code: there was ONE trigger
  (`CombatStarted` → `reinforce()`), ratcheted by `reinforcementPenalty`, and it fed BOTH the
  round-arrival wave and the escalation accumulator, on top of wild ambushes that reinforce into
  any fight and the honour second wave — three channels, all biased to yes. Rework (the owner's
  calls, mine the shape):
  * **Opening roll has a ceiling**: new `chanceCap` per profile — **33 / 45 / 60%**
    (baseline/tactician/honour). The ratchet is kept, so a stall-heavy session still drifts up,
    but it stops at 1/3 of baseline fights.
  * **The ladder no longer accumulates per round**: `RoundEscRoll` and the `cs.esc` accumulator
    are gone. Each tier gets a **fixed set of rolls** around the party-aware anchor — tier 1:
    **anchor-2 / anchor / anchor+2 at 8 / 30 / 50%**; tiers 2-3: two rolls after the free
    timeslot at **25 / 50%**; both clamped by `escChanceCap` 75. Miss the tier's last roll and
    **the ladder is spent**: that fight gets no escalation wave at all, however long it runs
    (owner: "there should always be a chance it will work"). Per-combat state
    `escTier / escSlotDone / escBaseRound`; `!chaos_rounds` prints
    `escalation ladder: tier 1 - next roll round 6 (30%)` or `tier 1 SPENT - no more waves`.
    A round can hold at most ONE window roll — with grace the tiers never overlap, but a
    fast-forwarded clock or a party-size change mid-fight could, and one roll per round keeps
    that from doubling the odds.
  * **Anchor pushed back**: `escalate` (the party-4 base) 8/7/6 → **10/9/8**, floor `escalateFloor`
    4/4/3 unchanged. Owner's 8-char party: anchor **6** → tier-1 windows on **rounds 4, 6, 8**.
  * **Wave size now rides the round** (no accumulator left to share): `escStrMin` 20% at the
    first window + `escStrMax` 5% per round after, cap `escCap` 60 — the later hit is the bigger
    wave (4/6/8 → 20/30/40%). Tier multipliers x1/x2/x3, the spawn-capacity raise and the elite
    toast band from v3.84 are untouched.
  * **Second wave is a per-encounter draw**: flat honour-only 35% → `secondWaveMin/Max`
    **0-10 / 0-20 / 0-30%** by profile (honour ≈ 1 fight in 7), rolled at `CombatStarted`,
    shown by `!chaos_rounds` (`second wave 17% (this encounter's draw)`).
  * Measured on the harness, 8-char party, baseline: opening wave 75%, escalation tier 1 68%,
    second wave 18%, **all three in one fight 9%** (the rare pile-up the owner wants), **nothing
    at all 5%**. Harness `tools/sim_rounds.py` 61 → **65 checks** (its `ladderRun` mirrors the
    subscriber's state machine — if the subscriber changes, the harness must match).
  * Knobs: `chanceCap`; the curve itself is `WINDOW_CHANCES` in Rounds.lua (one array per tier
    group); `escalate`/`escalateFloor`; `escStrMin/Max`, `escCap`, `escChanceCap`,
    `escGraceMul`; `ESC_TIER_MUL` in Chaos.lua.
  The v3.83.3 and v3.84 escalation entries below are cut as superseded — the trail (half ramp,
  party-aware anchor, three-wave ladder, spawn capacity) lives in `git log --grep=v3.8`.
  Farming the ladder for XP/gear stays parked in `docs/backlog.md`.
- **v3.89 — obs #009: the bare-legged wave was our packs never loading (2026-12-07; needs
  `./tools/pack_mod.sh mods/chaos-reinforcements --install` + restart)**: the owner's half-elf
  TEAM wave (`docs/disposable-text/009-half-elf-humanoids-spawn-without-pants-boots.log`) logged
  `equip: PACK CHAOS_EQ_HalfPlate` for all five mobs and still arrived with no pants and no boots.
  Cause found offline, no A/B required: **`new equipment` blocks are a FILE-NAME-keyed stats
  category** — they register from `Stats/Generated/Equipment.txt` (vanilla per layer,
  ManyMoreMonsters and FlareCommonerClass likewise), and our v3.81 file sat at
  `Stats/Generated/Data/CHAOS_Equipment.txt`, where only `new entry` blocks are parsed. So the ten
  `CHAOS_EQ_*` packs did not exist, `CharacterGiveEquipmentSet` no-opped — and it returns nil for
  an unknown set just as on success, so the log line proved nothing (the same trap as the v3.37
  armor tables). Race was irrelevant: every member of that wave was ARMORED, and armour art is
  pack-composed; the no-armor route uses vanilla `EQ_Underwear_<race>` names and stayed clothed,
  which is why the hole stayed half-hidden. Full write-up:
  `docs/disposable-text/009-equipment-pack-channel-investigation.md`, rule in GOTCHAS §5.
  Shipped: packs moved to `Public/ChaosReinforcements/Stats/Generated/Equipment.txt` (blocks
  byte-identical, pak confirmed to carry it); Equip.lua now checks every pack name against the
  loaded `Ext.Stats.GetStats("EquipmentSet")` table before the give, logs
  `equip: EquipmentSets loaded N | our packs visible M/10` once and `pack NOT IN STATS <name>`
  per miss, and falls back to vanilla armour-only packs (`EQP_Leather`/`EQP_ScaleMail`/
  `EQP_Splint`/`EQP_Robe`) so a stats-channel mistake can never undress a squad again; new
  `!chaos_packs [PATTERN]` census (+ `Chaos_equipment_sets.txt` dump), `!chaos_packtest` now
  reports `in loaded stats: YES/NO` before it gives; `pack_mod.sh` hard-fails on
  `new equipment|treasuretable|treasurecategory|subtable` inside staged `Stats/Generated/Data/`;
  new gate `tools/sim_pack_pick.py` (real pick helpers, both states + pack-name definition gate):
  **403/403 checks pass**, 24/24 pack names defined somewhere.
  **Owner's next move:** after install+restart run `!chaos_packs` → expect `our packs 10/10`
  (if `0/10`, the channel rule is wrong a second way and the packs must ride as a layer-level
  `Equipment.txt` override — the vanilla net means mobs stay clothed either way), then
  `!chaos_packtest CHAOS_EQ_HalfPlate halfelf_m` (legs/boots = obs #007's A/B re-run on the
  reported race) and one `!chaos` wave. Still unanswered from obs #007: does pack composition
  also fix enemy PORTRAITS?

- **v3.88 — caster weapon ladders: Cha / Int / Wis now reach the classes that need them
  (2026-12-07; needs `./tools/pack_mod.sh mods/chaos-reinforcements --install` + restart)**:
  implements the v3.87 read-out the owner's way — **additive only, no existing item touched**.
  32 new entries at the end of `Shared/Stats/Generated/Data/Weapon.txt`, 8 families × 4 rungs:
  Club (Wis/Thunder), Sickle (Wis/Poison), Javelin (Wis/Lightning), Shortbow (Wis/Cold),
  Light Hammer (Cha/Radiant), Quarterstaff `_40-43` (Cha/Cold), Dagger `_40-43` (Int/Necrotic),
  Light Crossbow (Int/Psychic). Rung shape is the house ladder: r0 enchant1+Con (Uncommon,
  extra 1d4) → r1 enchant1+ability (Uncommon, 1d6) → r2 enchant2+ability&Con (Rare, 1d8) →
  r3 enchant3+ability&Con ×2 (VeryRare, 2d6). Loot: one `new subtable "1,1"` block per rung in
  `ST_SimpleMeleeWeapons_1` / `ST_SimpleRangedWeapons_1`, level bands 6-8 / 7-9 / 9-13 / 13-
  like the existing ladders (`validate_treasure.py`: 0 errors).
  Names: 20 rungs honestly reuse vanilla's own `+1`/`+2` item templates, 12 were minted here →
  `ChaosItems.lsx` is now **72 nodes**, 61 names in the `.loca` master; name gate =
  **0 error / 0 note** (the 7 warns stay: deliberate epic flavour names), and
  `item_coverage.py --classes` reports **"no gaps at +1..+3"** (snapshot regenerated).
  Two tool bugs fixed on the way, both capable of shipping silently: the generated
  template file was being rebuilt by cutting old nodes with `split("</node>")` — an item
  template has nested `<node>` children, so the cut truncated trees and divine refuses the
  file (`'children' start tag … does not match the end tag of 'region'`), which for
  RootTemplates means ZERO templates in game (v3.86's staged set was in that state); and
  `cir.parse()` never recorded `using "X"`, so every inheritance walk in the gate stopped at
  the entry itself. Rules in GOTCHAS §5.
  ✅ **Verified in game** (owner, 2026-12-07): a level-7 vendor sold **Sickle +1**
  (`WPN_Sickle_30`) — green/Uncommon, +1d4 poison, Con+1, correct sickle icon. That answers the
  question v3.86 left open: a `data "RootTemplate"` in a Data/Public stats file resolves a
  template that ships only in the mod pak (GOTCHAS §4). More sightings the same evening:
  **Ring Mail Armour +3**, **+3 Hide Armour** and **Shield of the Vigilant** (+1 Wis/Con) —
  4 of the 9 minted-template items that fit a level-7 trader window are now confirmed; the
  other 4 renamed shields are still unseen. Only 9 of the 72 sit in that window at all, so
  the rest (every caster rung from band 2 up) need levels 9-13 / 13+.
  ⚠️ Open question raised by the same shopping trip: our 14 robe rungs (`ARM_Robe_Body_10…62`)
  and `FOR_Boots_Cha_2` borrow root templates that carry **no `DisplayName` at all**
  (`ARM_Robe_1`, `ARM_Vanity_Circus_Shoes_A`) — what do they print in a shop: a real name,
  a generic one, or "Unknown"? Same for the two pearl necklaces (`ARM_Zeth_{CON,WIS}_Necklace_2`
  → `LOOT_GEN_Amulet_Necklace_E_Pearl_B/C`). See GOTCHAS §5 before building a gate on this.
- **v3.87 — gear coverage matrix + the caster-weapon hole (2026-12-07, design read-out, no
  game data touched)**: new `tools/item_coverage.py` puts every weapon/armour family in the
  game (vanilla + ours) on one row per ladder with what each rung actually carries — real
  bonus, stat boosts, extra damage dice, Skill/RollBonus/Advantage/Resistance, passives — and
  joins it to `docs/wiki-dumps/class_weapons_and_armors.md` (class proficiencies + primary/
  secondary/tertiary abilities). Snapshot regenerated with `--md docs/item-coverage.md`;
  `--csv` for spreadsheets. Two parsing traps fixed on the way: the wiki spells
  "Quarterstaves" where stats say "Quarterstaffs" (tokens are now matched against the real
  proficiency universe and corrected), and shields/robes/footwear have NO `Proficiency Group`
  in stats, so they silently dropped out of every class join.
  **What it says:** ARMOUR is fine — every class finds its own ability at every band (robes
  carry int/cha/wis, shields carry str/wis/cha/con). WEAPONS are not: **nothing at +1..+3
  grants Int or Cha to a class that can actually wield it** — the only Cha weapon is
  `WPN_Warhammer_*`, which is Martial, so Bards/Sorcerers/Warlocks cannot use it; Wizard
  (int) and Rogue (int tertiary) have no Int weapon at all. Their whole weapon world is
  Dagger / Quarterstaff / Light Crossbow, and those ladders hand out Dex and Wisdom instead.
  Wisdom weapons are thin too (2-3 per band: Mace, Quarterstaff, Morningstar) versus 7-8 for
  Str/Dex and 17 for Con. And these families have no ladder of ours at all: LightCrossbow,
  Club, Sickle, Dart, Handaxe, Javelin, LightHammer, Shortbow.
- **v3.86 — 60 items got their OWN root templates + names (2026-12-07; needs `./tools/pack_mod.sh
  mods/chaos-reinforcements --install`, a game restart, and a vendor look)**: closes the 60
  warnings v3.85 left by construction — vanilla has no "+3"/"+4"/epic item, so those rungs
  printed "+2". `tools/gen_item_templates.py` clones each entry's current donor template node
  (icon/visual/physics/children untouched), re-keys it to a deterministic `CHAOI_<entry>`
  MapKey, gives it a `DisplayName` handle from our own `.loca` block, and repoints the stats
  `RootTemplate`. Outputs: `RootTemplates/ChaosItems.lsx` (60 nodes) + 52 names in
  `ChaosReinforcements.xml`; names come from `tools/item_name_table.json` (edit + re-run).
  Renamed per the owner call (their AC stays as-is, the "+1" claim goes): the 5 perk shields →
  *Edgeward Targe, Shield of the Vigilant, Shield of the Bulwark, Shield of the Envoy,
  Mirrorguard Shield*; epics → *Breastplate of the Unbroken, Half Plate of the Last Stand,
  Plate of the Iron Saint, Studded Leather of a Thousand Cuts, Aegis of the Undying, Longbow of
  the Far Mark, Longsword of the Iron Wall*; ladders get honest "+3"/"+4"/"+5".
  Offline proof: lsx→lsf→lsx 60/60 nodes, loca converts, pak lists `ChaosItems.lsf`,
  `check_item_rarity.py` = **0 error / 0 warn / 0 note** (the index now reads our staged
  templates too).
  **Answered in v3.88.1** (owner, vendor sighting 2026-12-07): yes — the route works, a
  minted pak template named `Sickle +1` came up correctly named/coloured/iconed while its
  stats stayed in Data/Public (GOTCHAS §4). The individual renames (shields, epics, `+3`
  armours) have still not been eyeballed in a shop: they mostly sit above the party's level.
- **v3.85 — item NAMES are now audited against what the stats grant (2026-12-07; game-data
  edits, needs a vendor walk-through in game)**: the shop "Maul +2" that was really a +1 is a
  class of bug — our stats entry borrowed a vanilla ROOT TEMPLATE and inherited its printed
  name (names/icons are loca handles on the template, never in stats: GOTCHAS §4). New gate
  `tools/check_item_rarity.py --only name-vs-stats`, fed by `tools/gen_item_name_index.py` →
  `tools/item_name_index.json` (committed; rebuild needs the paks, extracts to
  `/tmp/opencode/rt`). Weapons measure `WeaponEnchantment(N)`, armour/shields the
  `ArmorClass` delta over the family's mundane entry. `--fix-templates` applied **20 swaps**:
  8 weapons (Maul/Dagger/Longsword/HandCrossbow `_10/_11` were +2-named +1 items;
  Morningstar `12/22` + Battleaxe `12` the reverse — these change model+icon) and 12 armour
  rungs (`*_Body_11` grant +2 AC and now say "+2"; `ARM_StuddedLeather_Body_10` the reverse).
  **60 warnings left on purpose**: vanilla ships only "+1"/"+2" item templates, so the `_13`
  (+3) weapon rungs, armour `_12/_13` (+3/+4 AC), the `*_150` epics (up to +12 AC printing
  "Breastplate +1") and 5 shields that print "Shield +1" while granting no AC cannot be named
  honestly by borrowing. Owner calls: build **our own root templates + mod `.loca` names**
  (pilot = the 5 shields, renamed rather than AC-buffed), then roll out over the ladders —
  backlog entry "OWN ITEM TEMPLATES + .loca NAMES".
- **Round clock VERIFIED FIRING (owner log 2026-12-06, first v3.83 fight)**:
  `rounds: 1 open combat(s) - round 1 (osiris, 11 turns, 6 participants)` in round 1 of a
  boss-spider fight → the engine's `CombatRoundStarted(CombatGuid, Round)` DOES fire, and its
  guid is the same key `CombatStarted` gave (one clock entry, not two), so arrival gating and
  the escalation clock are driven by real rounds. Reading that line also taught us:
  `TurnStarted` is per CHARACTER (11 events inside engine round 1 of a 8-player + pet vs
  3-spiders fight) so the turn fallback is a coarse insurance, never a round counter; and
  `DB_Is_InCombat` at `CombatStarted` under-counts badly (6 rows for a ~12-actor fight).
  v3.83.1 therefore re-reads participants every round step and `!chaos_rounds` now prints
  `round N [osiris raw N] T turn events, M in combat` plus a second `round policy:` line
  (wave rolled / arrival round / escalation ladder tier and its next window — v3.90 wording).
  Full findings: GOTCHAS §3.
- **STILL OPEN on v3.83 (needs play data, not code)**:
  * raw round base: `raw 0` vs `raw 1` still unseen (both normalize to round 1 — cosmetic).
  * Never yet seen live: a warned wave actually LANDING (round 3) in a fight that runs past
    it, and the turned-back "distant shouting fades" toast (v3.83.2). The escalation wave,
    its budget share and the family-aware join toast are now proven (above).
  * Watch the `escalation window: combat … round 6 (30%) -> chance 30%, rolled 42 miss` lines of
    real (unstaged) fights: v3.90 puts an 8-party's tier-1 windows on rounds 4/6/8 on baseline —
    the numbers to judge by feel. (`round policy:` still prints the party->anchor line.)
- **v3.83.2 — warned wave that stands down now says so (owner log 2026-12-06)**: a fight that
  "ended in round 2" still produced `CombatRoundStarted raw 3` one second BEFORE
  `CombatEnded`, so the round-3 arrival armed and the settle-delay guard stood it down
  (`wave stood down: wave - the fight ended before it landed`) — correct, but the party had
  been warned and then heard nothing. `deliverWave(..., warned)` now fires the
  "distant shouting fades" toast on that path too, so every warned wave ends with either a
  join toast or the fade. Lesson for round math: `CombatEnded` can arrive AFTER the next
  round's `CombatRoundStarted` — never treat "round N reached" as "fight still alive".
- **v3.83 round pressure + join toasts (owner's three ideas, PENDING PLAYTEST)**: three
  interlocking changes, all Lua-only (pak installed, `!chaos_root` still expects 1958).
  1. **Every reinforcement wave now says something.** One short IMGUI toast per wave
     (3 s, `JOIN_TOAST_MS` in Flavor.lua), wording rolled from pools the same way villain
     names are, with the fight's creature family substituted into the text ("The noise of
     battle draws fiends into the fight."). A rolled leader's name rides as a second line
     instead of firing its own toast (`FlavorLeader(created, host, silent)` — two toasts in
     a row only replace each other on screen). `Announce(text, ms)` + a
     `{ text, ms }` channel payload let a message choose its stay; nothing is announced when
     a wave spawned zero mobs, so a toast never lies.
  2. **Waves ARRIVE on a round instead of at CombatStarted** (`waveRound`: 3 baseline,
     2 tactician/honour). At CombatStarted the party gets a warning toast ("Distant
     shouting - another group has heard this fight.") and the wave is delivered when the
     round clock reaches that round; end the fight earlier and it stands down (toast:
     "The distant shouting fades - the fight ended before reinforcements arrived.").
     So: win inside two rounds on baseline and they never show.
  3. **Long fights escalate** (`escalate`: round 10 baseline / 9 tactician / 8 honour —
     owner picked 8 as the starting number). From that round every round adds rand(5,10)%
     to an accumulator that rolls under 1d100; on a hit the extra wave's SIZE is
     rand(20,40)% **plus that same accumulator**, capped at 60% of a normal wave budget
     (`RoundEscRoll`, pure + unit-tested), minus 15% if this combat already got a wave
     (owner's "unfair at full strength"). Toast wording scales with that share
     (stragglers → reserve → rear guard in force). Cap per combat: `escMaxWaves` 1/1/2.
- **Was THE decisive unknown, now RESOLVED (see the VERIFIED entry above): does
  `CombatRoundStarted(CombatGuid, Round)` fire?** Yes. `Rounds.lua` keeps the second source
  (`TurnStarted` count / who-is-in-combat) anyway, so a future engine change cannot make
  the feature silently no-op, and `!chaos_rounds` reports which one drives.
  `!chaos_round [n]` fast-forwards the clock to test a round-8 escalation without playing it;
  `!chaos_toast [ms] [text]` probes the toast channel/stay. Both sides covered by
  `tools/sim_rounds.py` (37 checks: normalization, fallback, caps, escalation math) and
  `tools/sim_join_toast.py` (25 checks: substitution, tiers, lengths). ⚠️ The lupa venv
  AGENTS.md references (`/tmp/opencode/luachk`) had vanished — recreated with
  `python3 -m venv /tmp/opencode/luachk && pip install lupa`; syntax gate:
  `/tmp/opencode/luachk/bin/python /tmp/opencode/luacheck.py <files>` (script lives in
  /tmp, worth promoting into tools/ if it keeps going missing).
- **v3.81 randomized NPC looks (pack route, PENDING OWNER INSPECTION)**: squads no longer
  uniform — `EquipMob` now picks a RANDOM pack per CHAOST humanoid spawn from our own set
  (pak stats `Stats/Generated/Data/CHAOS_Equipment.txt`: `CHAOS_EQ_Leather/Studded/Scale/
  Chain/Breastplate/HalfPlate/Ring/Splint/Plate/Robe`; all ARM_* ids proven to resolve in
  vanilla packs; some add helmets/boots; no weapon entries). Band gates same as v3.80;
  no-armor humanoids: 40% robe / 60% race-underwear. Inspect: variety per squad, no
  race rendering bare (esp. small races + heavy packs); probe single combos with
  `!chaos_packtest CHAOS_EQ_Plate halfling_m` style. If a race lacks a mesh, drop that
  pack from the band list (one Lua line).
- **Wild Shape ✅ VERIFIED (owner verdict 2026-12-03)**: druid Wild Shape is fixed and
  tested in game — tiered forms through lvl6 and the new lvl6+ forms (Moon 6 Panther and
  Owlbear from v3.71 on `fix-wild-monitor-nil-position`) both appear. **CLOSED** the old
  v3.44 "druid Wild Shape pending" task; the v3.70/v3.71 code is merged into this line.
- **obs #006 (monk abilities, 2026-12-03)**: owner met a spawned monk: normal attack +
  monk's follow-up bonus attack only, no other monk abilities (Ki/Elemental etc.).
  Likely expected NPC-usable-spell limitation, not a bug — monk uses the `FourElementsThief`
  UCL stand-in and unarmed entry, and NPC AI does not activate the class abilities.
  **No code change**; if owner wants abilities used, need expose as usable NPC spells.
- **obs #007 (bare legs/feet — RELEASE BLOCKER, FIX SHIPPED v3.80, PENDING OWNER VERDICT)**:
  A/B #2 PROVED `Osi.CharacterGiveEquipmentSet` composes body art post-spawn (packtest dwarf
  fully clothed; owner also noticed enemy combat PORTRAITS lost the bare-torso look).
  v3.80 (Equip.lua EquipMob): CHAOST humanoid spawns get vanilla armor-only packs
  (EQP_Leather/ScaleMail/Splint by armor band) INSTEAD of the old TemplateAddTo armor roll
  (fallback kept); no-armor humanoids get race `EQ_Underwear_<race>` packs (leg layer).
  BASE_* creatures and weapon/shield kits untouched. To verify: normal play — watch
  dwarf/halfling/gnome/tiefling spawns for legs+boots; log line `equip: PACK <name>` per mob.
  Details + full chain: `docs/disposable-text/007-bare-legs-investigation.md`.
- **Installed pak was STALE (2026-12-05 finding)**: the live game ran the Dec-3 v3.48.5
  playtest-line build — i.e. WITHOUT the merged v3.49-v3.78 fix-wild line, and with
  pre-v3.55 churned MapKeys (hand-typed repo template ids don't exist in game until a
  repack). v3.79 packed+installed from merged main; after restart `!chaos_root` must show
  1958. Rule of thumb: check the installed pak (divine extract) before trusting ids.
- **v3.48.5 (obs #005 log 2026-12-03)**: "goblin druid has fireball". NOT a druid
  spell - the CHAOST_druid_caster kit (CHAOST_druid_caster_L4 DefaultBoosts) has only
  druid-list spells, and no Fireball exists anywhere in our generated data. The fireball
  was a `LOOT_SCROLL_Fireball` from the caster SUPPORT slot: mid band (party lvl 4-8,
  reached at equip tier 3 via `band = gt + 1`) contained Fireball/ChainLightning/
  Confusion (lvl 3-4, 8d6/10d8) - NPC AI does cast scrolls. Fix: mid band now holds only
  lvl<=2 scrolls (Web, Shatter); the lvl3+ scrolls moved to the top band. Same TPK curve
  as obs #001 smokepowder arrows. Pak installed. **Playtest confirm**: `support: caster
  band 2` rolls must only produce Web/Shatter scrolls; Fireball scrolls only at band 3.
- **v3.48.4 (obs #004 log 2026-12-03)**: 4 halfling humanoids rendered "Not Found".
  The linked log contains NO halfling spawn (wild groups were Monstrosity/Undead/Beast,
  TEAM wave half-elf) - so the group was either persisted from an older save or spawned
  after the log was copied. Either way the defect is in `FlavorNameFix`: a SINGLE +500ms
  check, and if the `DisplayName` component wasn't attached yet (settle window) it
  returned without retry - the mob then kept its template loca, which for some
  templates doesn't resolve and renders "Not Found". Fix: retry ladder
  (0.5/2/5/15/30s, "nil" counts as blank) + spawn names remembered in savegame ModVar
  `SpawnNames` (guid->nm, capped 500) + `SweepSpawnNames()` on SessionLoaded
  (2/10/30/60s retries) re-applies names to persisted tagged mobs. Pak installed.
  **Playtest confirm**: load a save with old wild mobs present -> expect
  `sweep namefix: <guid> (Not Found) -> <nm>` lines; freshly spawned groups must show
  `namefix:` within ~0.5-2s and never "Not Found" in the UI.
- **v3.48.3 (obs #003 log 2026-12-03)**: a lvl1 "Dwarf Commoner" JOINED THE PARTY
  during Karlach's recruit dialog. Root cause: the neutral-travelers pool is built from
  `pr = true` CreatureDB entries, and 6 of those are `*_Player_Trailer_*` ROOT templates
  (character-creator donors). `Osi.CreateAtObject` on a player template spawns a
  player-flagged character — the engine then added it to the party on the next
  party-composition change (Karlach joining). Player templates also carry
  LevelOverride 1, hence "lvl1 commoner at party lvl4". Fix: `passesGate` (Common.lua)
  now rejects any entry id containing `_Player_` — one choke point covering wild evil
  packs, neutral travelers, themed pools and Chaos.lua reinforcements (all funnel
  through `gatedPool`). CHAOST team templates are unaffected (their gen_teams.py donors
  are all BASE_*/Guard NPC templates). Neutral pool still populated at low levels via
  the BASE_* player-race entries. Pak installed. **Playtest confirm**: force a neutral
  traveler group (`!chaos_force` tier 1) near a recruit dialog — travelers must spawn
  as plain NPCs (namefix names, no party join), and no `toggle: shouts granted to
  <race>_..._Player_...` lines.
- **v3.48.2 (obs #002 load-into-camp log 2026-12-03)**: loading a save made IN CAMP
  fires NO `TeleportedToCamp` at all (the pair only fires on real enter/leave) — the
  latch could never engage on load and wilds resumed once the 210s load grace expired.
  Fix: host-camped flag persisted in ModVar `WildAtCamp` (saved with the savegame),
  restored into the latch on SessionLoaded (+0/10/30/60s retries for the late host
  store; the flap window shields it from the LevelLoaded reset). `charKey` GUID
  normalization from v3.48.1 covers the live enter/leave transitions. Pak installed.
  **Playtest confirm**: save in camp → quit → load → expect `restored AT CAMP from
  save` and `host CAMPED` idle reasons, zero warband spawns while camped; leave+re-enter
  camp still worth one manual pass to see `at CAMP` fire with normalized keys.
- **v3.48.1 (obs #002 follow-up log 2026-12-03)**: the camp latch NEVER matched the
  host — Osiris camp event params stringify as `TemplateName_GUID` while
  `GetHostCharacter()` returns the bare GUID, so `campers[tostring(...)]` keys never
  lined up; only the 30s flap window ever worked (why camp "sometimes" leaked).
  Fixed with `charKey()` (trailing-GUID normalization) in both event handlers and
  `hostAtCamp()`. Also from that log: (a) load-into-camp save → level gate OPEN at
  LevelLoaded, first wild heartbeat rolls at +90s, camp events arrive only at +186s →
  new `WILD_LOAD_QUIET_MS` 210s post-SessionLoaded grace before any wild roll;
  (b) `LevelLoaded` no longer wipes `campers` while inside the flap window (re-enter
  camp race). Note: `CharacterGetCrimeRegion` appears to return EMPTY in these logs
  (no `crime-region ->` lines at all) — the v3.48 region/crime probe is harmless but
  is NOT the camp signal; the camp events are. ⚠️ the `_DEN$` grove gate likely never
  fired either — re-check grove courtyard separately. Pak installed. **Playtest
  confirm**: camp, idle >60s, re-enter camp, load a camp-save — expect `host CAMPED`
  idle reasons and zero `wild: spawned group` while camped.
- (carried over from 2026-11-11, updated 2026-12-03) v3.44 in-game verdicts pending:
  barb thrower AI, paladin smites, warlock blast; dual-wield re-verdict. Druid Wild Shape
  ✅ closed above; monk follow-up bonus attack ✅ observed (obs #006) but other monk
  abilities remain unused by NPC AI. Support-slot AI: scroll casting ✅ (obs #005), poison
  ✅ (2026-11-30). HP re-verdict ✅ (2026-11-30). Black-screen hangs = alt-tab swapchain
  thrash → borderless. See the 2026-11-30 section below for the full list.

# HANDOVER — state of play (2026-11-30)

## 2026-11-30 (thirty-second) — v3.78 duelist weapons: finesse-only dual pool (Honour-run observation)

Owner's Honour run field report: the Duelist (fighter_dual, 18 DEX / 10 STR) wielded a light
hammer + handaxe and did 1-6/hit — vanilla Weapon.txt gives both "Light" WITHOUT "Finesse",
so they swing with STR (+0). Fixed: `WP_DUAL`/`WP_DUAL_1` in Equip.lua are now strictly the
finesse light set — Shortsword, Scimitar, Dagger, Rapier (all "Finesse;Light" in vanilla;
rapier ids = WPN_Rapier(_1) RootTemplate guids, same id pattern as the other HUM A_1
weapons). Handaxe/LightHammer removed.

Hexblade was actually CORRECT, no change: the build ships
`WeaponAttackRollAbilityOverride(SpellCastingAbility)` (the SHILLELAGH-precedent grammar,
CHAOST_hexblade_* DefaultBoosts) which makes ALL his melee weapon attacks CHA-based — no pact
binding needed, so the battleaxe already hits/damages with 18 CHA. Scale Mail + shield on a
hexblade is 5e Hex Warrior fantasy and our PROF_MARTIAL_SH grants it deliberately. His only
spells seen were Eldritch Blast (at-will cantrip, AI spams it) + Hex — leveled warlock slots
are in the book (cast="Charisma"); if he never casts leveled spells in a fight that's AI
spending, not a missing kit.

Pak repacked + installed; lupa syntax OK.

## 2026-11-30 (thirty-first) — v3.77 Honour-run report: "Unknown" names after reload FIXED; observation-capture convention

Owner's first Honour run: worked well overall; one flag — after save→quit→load, the spawned
undead pack (SHA_* skeleton/caster templates) reloaded as "Unknown" while other mobs kept
their names. Diagnosis: `FlavorNameFix` renames blank-named pool mobs via
`SetStoryDisplayName`, which is SESSION-local (GOTCHAS 5) — only leaders were remembered in
the `ChaosLeaderNames` ledger, so pool-mob fallback names died on reload; templates with a
real loca DisplayName (most vanilla mobs) were never renamed and kept their names. Fix:
`FlavorNameFix` now also calls `RememberLeaderName`, so every applied name is re-applied on
load by the existing `RestoreLeaderNames` pass. Pak repacked + installed; lupa OK.

Observation capture convention (owner ask): raw per-run notes + a copy of the session log go
to `docs/disposable-text/` (`observations_honour-001.md`, `chaos-honour-001-<time>.log` —
the live `ChaosReinforcements.log` is overwritten every session, so copy it before quitting);
confirmed findings get promoted to GOTCHAS/HANDOVER. One-liner added to AGENTS.md.

## 2026-11-30 (thirtieth) — v3.76 tutorial fully chaos-free (^TUT_ levels)

Owner starts a real Honour run; lvl 1-2 party on the Nautiloid is ultra-squishy. Log showed
wilds were already gated shut in TUT (the `^WLD_` allowlist shows "gate CLOSED TUT_Avernus_C"),
but combat reinforcements still rolled there. v3.76:

- Chaos.lua tracks the level (`LevelLoaded`) and skips every `CombatStarted` roll on
  `^TUT_` — without touching the miss stack (same rule as the save-load quiet window);
  logged as `skipped: tutorial level TUT_…`. `!chaos_status` shows the level + `(TUTORIAL: rolls off)`.
- Wild.lua gets an explicit `^TUT_` early-out in the heartbeat (belt-and-braces on top of
  the allowlist, which already closed TUT).
- Story channel: `MARTIN_Reinforcements.txt` now blacklists `TUT_Avernus_C` (was the
  deliberate test bed) — honour-gated story spawns stay out of the prologue too.
  `check_goal.py` + `compile_goals.py` clean; no MARTIN files currently deployed in
  Data/Mods, so nothing to re-deploy.

Manual `!chaos` / `!chaos_force` still work in TUT on purpose (explicit test commands).
Pak repacked + installed; lupa syntax OK on all Server files.

## 2026-11-30 (twenty-eighth) — v3.74 difficulty-scaled chaos profiles (baseline / tactician / honour)

Owner starts an Honour run; before that, the flat "baseline 100%" engine got per-difficulty
levers. Detection is engine-native (GOTCHAS §3): honour = `DB_HonorMode_Enabled` has a row,
hard = host carries `HEALTHBOOST_HARDCORE` (vanilla `DifficultyStatuses STATUS_HARD` covers
Tactician AND Honour); cached per session, re-probed on `SessionLoaded`. Profiles live in
`DIFF_PROFILES` (Server/Common.lua), resolved via `diffProfile()`:

| knob | baseline | tactician | honour |
|---|---|---|---|
| combat wave chance / miss stack | 30% +10-30 | 45% +12-32 | 60% +15-35 |
| wave budget multiplier / cap / leader | x1.0 / 8 / 10% | x1.25 / 10 / 15% | x1.5 / 12 / 25% |
| extra dice (each adds budget at wave chance) | 0 | 1 | 2 |
| second wave ~12 s later | 0% | 0% | 35% |
| chaos type (wave ignores the fight's type) | 0% | 15% | 30% |
| wild heartbeat / chance / stack | 90s / 25% +2-8 | 75s / 35% +3-9 | 60s / 45% +4-10 |
| wild tier thresholds (t1/t2 roll) | 80/98 | 70/94 | 60/90 |

Baseline reproduces the historical values exactly (sim-verified knob-by-knob). `!chaos_status`
prints the live tier + knobs. Offline checks: lupa syntax on all 13 Lua files OK; sim
(`difficultyTier`/`diffProfile` under mocked Osi) passes for all three tiers. Pak repacked + installed.

**HP-boost audit (same day, owner ask before the Honour run):** the old
`HEALTHBOOST_HARDCORE` override was NOT actually disabling anything — its Boosts lines were
merely commented, and stat overrides merge field-wise (omitted fields inherit), so vanilla's
`IncreaseMaxHP(30%);RollBonus(Attack,2);SpellSaveDC(2)` (Shared Status_BOOST.txt) still applied
to every non-player on Tactician AND Honour, on top of the v3.74 levers. Fixed: the GustavDev
override now assigns `Boosts` explicitly while keeping the status shell, because v3.74's
`HasActiveStatus(host, "HEALTHBOOST_HARDCORE")` probe needs the status still applied on hard.
Lua-side `MOB_HP_BOOST` is `""` (off); the pak's `CHAOS_VIT_*`/`CHAOS_STAT_*` statuses are
defined but never applied (dormant).

## 2026-11-30 (twenty-ninth) — v3.75 random per-mob HP buff instead of the static one

Owner: make the hard-difficulty buff CHAOTIC but keep the same ballpark average; HP is the
lever that matters, attack/DC can stay static vanilla. Verdict from vanilla pak greps
(GOTCHAS §4): dice/range boosts roll **per character at application** and the rolled instance
is saved with the character — exactly per-mob random, stable across saves, no re-roll on
load, already-encountered mobs keep their roll. Only vanilla-proven syntax used (flat dice,
flat %, RollBonus range/dice, flat SpellSaveDC; no `Level*` math, no SpellSaveDC dice).
`DifficultyStatuses` has no HONOUR key, so the stats layer cannot split tiers:

- `HEALTHBOOST_HARDCORE` (GustavDev override, applies to every NPC on Tactician AND Honour
  via `_Base` DifficultyStatuses): `IncreaseMaxHP(15%);IncreaseMaxHP(1d20);
  RollBonus(Attack,2);SpellSaveDC(2)` — random HP per mob, static attack/DC at vanilla values.
- `CHAOS_HONOUR_BOOST` (pak CHAOS_Boosts.txt): `IncreaseMaxHP(15%);IncreaseMaxHP(2d20)` —
  honour-only extra random HP (~30% + 3d20 total). Applied from Lua (`applyHonourBoost`,
  Common.lua) only when `difficultyTier()=="honour"`, to our spawns at spawn time and to every
  enemy discovered in combat; `HasActiveStatus`-guarded so re-apply never re-rolls.

SpellSaveDC has no dice/range form in vanilla, so DC stays flat (+2 both tiers) — the one
non-random knob. Pak repacked + installed; lupa syntax OK; difficulty sim still green.

## 2026-11-30 (twenty-seventh) — v3.73 `!chaos_kit` + the StoryCompiler goal gate; both owner asks

Owner picked the last two open engineering items: the in-game kit inspector and the lslib
StoryCompiler offline check (working reverse through the open list — remaining verdicts:
scroll casting, dual-wield, warlock blast, paladin smites, monk flurry, barb javelins).

- **`!chaos_kit [guid]`** (v3.73, Wild.lua): no arg = the live group member nearest the host
  (adopted packs included). Logs identity (stat/level/HP via Osi queries), post-progression
  abilities, the shipped kit (DefaultBoosts split into spells/passives/slot boosts), the live
  spellbook (entity SpellBook) and a bounded live ActionResources dump — component reads are
  shape-defensive (a surprise prints property names instead of dying; paste it back and the
  next build targets them). Offline Lua check caught a real one: Lua 5.4 treats for-loop
  control vars as const — the first draft assigned to one (GOTCHAS §2). Pak repacked +
  installed.
- **`tools/compile_goals.py`** — the authoritative story-goal gate: lslib StoryCompiler
  (--check-only) type-checks every rule. Build shortcut vs the old recipe: the 5 upstream
  CLI sources (v1.20.4, minus protobuf-needing DebugInfoSaver.cs) compile against the
  ALREADY-BUILT `tools/divine-cli/LSLib.dll` — no parser regeneration, no native dance.
  Three BG3-vs-lslib mismatches were found and fixed as STAGED-header rewrites/whitelists
  (GOTCHAS §3): enum_type lines, alias chains, engine-maintained DBs. Verified both ways:
  known-good masters compile CLEAN; a typo'd call name in ONE rule fails with per-rule
  locations (the exact silent-drop class check_goal.py cannot see). AGENTS validate list
  now points here first.
## 2026-11-30 (twenty-sixth) — full boost-overlap audit: CLEAN; `tools/audit_boost_overlap.py` is the standing gate

Owner verified the v3.72 fix in play (L6 shifter: Panther form + its extra attack — which comes from
UCL's ExtraAttack progression, not from us — plus sane spell volume) and asked whether the
doubled-slot class of bug warranted inspecting ALL boosts. Did the full audit:

- **Our side (DefaultBoosts, all 178 CHAOST entries, 891 tokens):** only 4 categories —
  UnlockSpell (819), UnlockPassive (44, five distinct feat passives), ActionResource (20, only the
  deliberate EXTRA_SLOTS residuals), WeaponAttackRollAbilityOverride (8, hexblade).
- **UCL side (the 34 progression tables our entries reference, 161 entries):** grants slots, class
  resources (Rage/Ki/Sorcery/WildShape/BardicInspiration/ChannelDivinity…), per-level
  IncreaseMaxHP (the known Vitality=level-1-pool compensation), ASI `Ability(...)` only in the
  dedicated ASi/subclass tables, proficiencies, saves/skills, tags, passives (ExtraAttack at L5,
  fighting styles, SneakAttack…).
- **Verdict: zero stacking overlaps.** UnlockSpell/UnlockPassive/Tag/Proficiency are idempotent
  anyway; near-miss worth knowing: UCL's `UCL_2_FightingStyle_TwoWeaponFighting` table adds the
  passive our kit also unlocks — but the kit unlock is on ROGUES only, which never reference that
  fighter table. Equip.lua grants no boosts at all (proficiency groups + item equips); leader
  buffs are one-shot statuses (CHAOS_VIT_% / CHAOS_STAT_N) by design.
- **`tools/audit_boost_overlap.py`** now makes this a re-runnable gate: diffs every CHAOST
  DefaultBoosts + UnlockPassive against the UCL tables that entry references; fails on any
  stackable category appearing on both sides; allowlists the two EXTRA_SLOTS residual tokens.
  UCL data lives in committed `tools/ucl_progressions_digest.json` (99 tables, rebuilt from the
  extracted UtutsCoreLibrary Progressions.lsx via `--refresh <lsx>` — do that after ever updating
  that mod). No mod-version bump: no game-data change, tool + digest only.

## 2026-11-30 (twenty-fifth) — v3.72 found the "too many spells": our slot boosts doubled the
## progression's slots

Owner did the arithmetic ("a lvl6 druid has 4x lvl1, 3x lvl2, 3x lvl3 spells" — yet the L6 shifter
cast ~20 leveled spells) and asked how to see a mob's kit. Answer, and it found the bug:

- **Offline (authoritative):** the generated `CHAOST_<build>_L<lvl>` entry in
  `CHAOS_Teams.txt` — its `data "DefaultBoosts"` line is the complete kit (spells + slot boosts).
  The L6 shifter: 4/3/3 slot boosts + 10 spells + 5 forms. In-game inspection would need a new
  console command (offer stands).
- **Root cause of the volume:** the UCL class progressions (UtutsCoreLibrary — where our
  `Progressions` UUIDs come from) grant the full vanilla slot curve per level (UCL_Druid L1-6 =
  4/3/3 cumulative, plus WildShape 2 at L2; UCL_Warlock = pact slots with upcast overrides;
  UCL_Cleric goes all the way to the 6th). Our kit boosts granted the curve AGAIN, and
  `ActionResource` boosts ADD to the max — every caster ran with DOUBLE slots (≈8/6/6 at L6).

v3.72: the kit boosts no longer emit the curve; slots come from the progression plus an
`EXTRA_SLOTS` residual table for the levels UCL does not reach — druid/wizard get a 6th-level
slot at L11/12 (keeps the Heal design), sorcerer/bard get 5th (and 6th at L11/12), cleric and
warlock nothing. The curves still drive how many spells a kit KNOWS (roll_spell_kit). Verified in
the generated file: L6 shifter has zero slot boosts, L11 exactly one 6th-level grant, the only
lvl1-5 grants left are the intended sorcerer/bard 5th-level residuals. Both gates pass (71
spells); regeneration touched only CHAOS_Teams.txt; 1958 MapKeys untouched. Pak repacked +
installed.

Retest expectation (L6 shifter): 4 Healing Words max, 3 lvl-2 casts total (Moonbeam re-casts under
interrupt now come out of 3 slots), 1 Call Lightning — and the forms, which are now the
cost-effective plan.
## 2026-11-30 (twenty-fourth) — v3.71 WILD SHAPE ✅ confirmed; Moon L6 forms added

Owner verdict on v3.70: **the shapechanger works.** Moon-druid loop and everything: round 1 Moonbeam /
Call Lightning, then bonus action into Polar Bear, later Dire Wolf; 2 Wild Shape charges at level 6
("that fits" - the CircleOfTheMoon L2 progression grants exactly that). Only gap: level 6 should
unlock Panther + Owlbear ("would make the shapeshifter much more formidable"); Dilophosaurus (L10)
explicitly not wanted.

v3.71: FORM_KITS gains the two entries from vanilla's "Druid Wild Shape Combat 6" list (the exact
Moon-L6 selector): `Shout_Wildshape_Combat_Panther` (vanilla spells the lowercase 's') and
`Shout_WildShape_Combat_Owlbear` — both bonus-action combat variants with AI_HELPER wiring via the
`using` chain, and player-tier status scaling by class level (the L6 druid gets the base tier,
_WILDSHAPE_*_PLAYER_8 kicks in at class level 8 — same as the owner's own druid). Both gates pass
(71 spells), regeneration touched only CHAOS_Teams.txt (levels 6-12 gain the two forms), 1958
MapKeys untouched. Pak repacked + installed.

Owner observation to decide on (balance, owner's call): the shifter "had too many spells" - L6
fight: 1x Call Lightning, 4x Hold Person, 9x Moonbeam (owner interrupted each turn, so Moonbeam was
re-cast from slots every round). Options:
  a) leave as-is (vanilla L6 full-caster slot count is what a real druid has),
  b) give the shifter a TRIMMED slot curve (e.g. half the FULL_SLOTS counts) so shifting is the
     plan, not the fallback,
  c) drop the concentration-damage staples (Moonbeam/Flaming Sphere) from the shifter's roll only.
## 2026-11-30 (twenty-third) — v3.70 Wild Shape option A shipped: *_NPC_Moon forms for the shifter

Owner picked option A ("I have this save game for the shapeshifter ready to replay - quick test; if
that doesn't work, we try B"). Reading the vanilla data sharpened it: instead of the
`Shout_WildShape_Combat` container, the grant is the three vanilla **`*_NPC_Moon` form spells**
(Bear / Dire Wolf / Spider) — the variants actual NPC druids carry, with
`AI_ONLY ApplyStatus(SELF,AI_HELPER_WILDSHAPE_MELEE,…)` AI wiring, `IsEnemySpell`, and a
**bonus-action** cost (Circle of the Moon identity; the player container has no AI wiring at all).

- `gen_teams.py`: new `FORM_KITS` table (build → [(min level, sid)]) granted as `UnlockSpell`
  boosts level-gated like the kits, separate from the rolled spell roll so a shifter ALWAYS has
  the forms.
- `spell_registry.py`: the three ids registered as druid/2 class features + `FEATURE_IDS` (absent
  from the wiki spell tables by design), and `validate()` now gates `FORM_KITS` like every other
  kit - both gates pass (69 spells, cross-check clean).
- Regeneration: only `CHAOS_Teams.txt` changed (11 shifter level entries × the three forms);
  root templates and all 1958 MapKeys untouched (uuid5), roster count unchanged.

Pak repacked + installed. Test: replay the shapeshifter save - expect the shifter to spend a bonus
action on a form instead of only casting. If the AI still refuses, option B (point `prog` at the
vanilla `NPC_Druid` table) is the next lever.
## 2026-11-30 (twenty-second) — combat-kit verdicts: Wild Shape root-caused; poison ✅; HP ✅

Owner playtest verdicts (druid encountered with the Wild Shape passives — he cast Call of
Lightning / Moonbeam / heals all fight and never shifted):

- **Wild Shape: NOT firing, root cause found.** The mod grants **zero** WildShape spells anywhere
  (grep across pak + generator). The shifter build carries `Druid + CircleOfTheMoon`, so the
  progression hands over the `WildShape` resource and the `WildShape_Combat` passive — that is the
  "talents for it" the owner saw — but the *trigger* is a spell we never grant. Full vanilla wiring
  is now in `docs/spells-categories.md` ("Wild Shape wiring"): `Shout_WildShape` container +
  forms, the `_Combat` variants NPCs use (SpellList `2df1a00f-…`), the Moon polar bear list
  (`db963d3f-…`), and the dedicated **`NPC_Druid`** progression — the path the owner's reference
  NPCs (Grove druids Wren / Olodan / Pinta) take. No web search needed: all of it is in
  Shared.pak (Character.txt, Progressions.lsx, SpellLists.lsx, Spell_Shout.txt). Next lever, for
  the owner's call: grant the "Wild Shape Combat" list to `druid_shifter` or point its `prog` at
  the `NPC_Druid` table — then check whether the AI picks shifting over Call of Lightning.
- **Poison application: CONFIRMED ✅** (owner: mobs apply poisons to weapons and throw every
  status/damage flask they carry — "surprisingly difficult to deal with, so that is pretty
  awesome"). Closes the last support-slot item except scrolls.
- **HP re-verdict: CONFIRMED ✅** — "roughly half the HP" is exactly the v3.39 double-count fix
  behaving (CHAOST Vitality = level-1 pool, engine rolls real hit dice per level).
- Still unobserved: scroll casting; monks / paladins / hexblades not yet kept alive long enough
  to test.
## 2026-11-30 (twenty-first) — THE ORIGINAL BUG IS CLOSED (owner verdict)

Full end-to-end pass on v3.66+ storage / v3.67-69 timing, owner-verified in play:

1. 3 humanoid packs spawned (`!chaos_force type Humanoid`), gear recorded — `gear 60` in the load
   report (first time ever above 0).
2. save → quit → relaunch → load: probe marker persisted, `adopted 3 persisted group(s) … 3/3
   slots`, plural toast readable at login, all three counting down `fades in ~ 5 min`.
3. Ignored 5 min: all three `reaped ( idle timeout )` — 11 mobs gone, `0 loose item(s) deleted`
   (deleting the temporary actors destroyed their inventories with them, so nothing needed
   deleting; the 60 ledger entries were dropped as "went with its actor").
4. Owner ran the spawn spots: **no gear piles anywhere** (coordinates in the reap line are the
   group centre; close enough - nothing found in the area, and the earlier loads' piles are gone).
5. Slots freed, normal wild spawns resumed immediately.

So: gear recorded on spawn → deleted/dropped on reap → swept on load if anything ever slips
through. Packs persist across save/load, adoption rebuilds the cap, adopted strays fade in 5 min
(fight resets), fresh packs keep their 20-30 min TTL, toasts queue behind the loading screen.

Next open work (unchanged, whenever the owner feels like it):
- owner-owed reference builds: warlock/hexblade; full/half/1-3-caster spell lists
  (`docs/spells-categories.md`)
- older verdicts: barb thrower javelins, druid Wild Shape, monk flurry, paladin smites,
  warlock blast, dual-wield, HP re-verdict, scroll casting, poison application
- backlog: goblin Tier-2 bodies, tiefling body verdict, leader visual distinction, equipment
  phase 2, level-2 gate guess, budget vs real party size, global HP-boost migration, release
  prep (honour-only gate, version bump/meta.lsx)
## 2026-11-30 (twentieth) — v3.69 the idle budget is for ADOPTED packs only

Owner watching a FRESH forced pack: "wild: group 4 idle - fades in ~ 5 min" — and asked "shouldn't
this be 20min reaps?". Correct: the 5-minute no-fight budget is the owner's rule for strays
restored from a save; a freshly spawned pack should live its ordinary 20-30 min out-of-sight TTL.
v3.59 wrongly armed the budget for EVERY group (the monitor initialized `idleMs` unconditionally).

v3.69:
- the monitor arms `idleMs` only for `group.adopted`; decrement/log/reap all run only when armed;
  aggro resets the budget only for a pack that has one.
- a fresh pack therefore shows only the TTL countdown (`despawns in ~ N min`, un-gated by v3.68
  because `idleMs` is nil) and expires the ordinary way.
- TTL expiry now also calls `ReapOwnedGear` for the live members that wander on — same
  belt-and-braces as the idle reaper, so neither exit can leave our kit on the floor.

Sim: `sim_wild_monitor` 74/74 — idle scenarios mark their groups adopted, and a new scenario
proves a fresh pack gets no idle reap, no "fades in" line, and expires the ordinary way; all other
sims unchanged (33/20/18/21/19). Pak repacked + installed.
## 2026-11-30 (nineteenth) — v3.68 one countdown, not two

Owner spotted both clocks logging for the same adopted pack: `idle - fades in ~ 3 min` (the v3.59
no-fight budget, which reaps the pack AND its gear) next to `despawns in ~ 18 min` (the older
20–30 min out-of-sight TTL, which lets live members "wander on" and keeps corpses). The idle
budget is always the shorter clock while it runs, so the TTL countdown was contradictory noise.

v3.68: the TTL countdown only logs when the TTL is the clock that will actually fire
(`idleMs` absent or longer than `ttlMs`). The expiry itself stays as the safety net for a pack
that keeps resetting its idle budget through fight after fight.

Owner UX confirmed: the queued toast (v3.67) now shows in-game for most of its lifetime on his
low-end box - considered done.

Sim: `sim_wild_monitor` 70/70 with a new scenario proving both sides (suppressed while idle is
shorter, returns when the TTL becomes the shorter clock); all other sims unchanged
(33/20/18/21/19). Pak repacked + installed.
## 2026-11-30 (eighteenth) — v3.67 PERSISTENCE CLOSED; load-screen toasts are queued

Owner load log, the whole chain green for the first time:

    vars: backend = modvar (mod variable table round trip works)
    vars: backend modvar | previous-session probe marker: probe 867018771
    vars: OK | backend modvar | gear 0 | leader names 0 | probes 0 | groups 1 entry(ies)
    wild: adopt pass (triggered by SessionLoaded+5s)
    wild: adopted 1 persisted group(s) from the save ( 1 / 3 slots now used, ... )
    announce: A stray pack still roams the area - no fight within 5 min and it fades away.
    wild: group 3 idle - fades in ~ 5 min unless a fight starts

So: mod variable persisted across save+reload, group ledger restored, adoption rebuilt `groups`,
the cap counts the real world, and the idle reaper owns the adopted pack. `gear 0` is expected
(the pack was spawned under v3.65, whose writes hit the FixedString refusal; v3.66+ record gear).

One owner UX item: that toast fired ~5 s before the loading screen unblacked and was gone before
he could see it. v3.67 (client `AnnounceClient.lua`): announcements received before the client
session is ready are QUEUED and shown joined, 2 s after the client's `SessionLoaded`
(the client event fires when the level is actually up); the toast duration went 5 s → 10 s;
queue capped at 5.

Still to verify in play (v3.66 storage): a spawn shows `gear N` in the report; a pack left alone
5 min reaps and leaves NO gear pile (the original bug); two loads in a row still cap at 3 packs.
## 2026-11-30 (seventeenth) — v3.66 ledgers become tables (SE strings are FixedStrings, ~254 max)

First session with working storage (v3.65): `backend = modvar`, round trip OK, ledgers honestly
empty. Then the first spawn hit the next wall, in the SE console:

    Tried to create FixedString of length 2145 - this will crash!
    <the gear-ledger blob: item|owner pairs>

A mod/user variable stores a STRING as a FixedString, so the joined ledger blob (~2 KB, gear cap
96 KB) can never fit. Ledgers now store a **TABLE** — an array of entry strings, JSON-serialized by
SE (which also retroactively explains the v3.53 "tables store nothing" claim: that was the `== nil`
proxy bug again, not the storage).

- `listFromStored(value)`: decodes a table/proxy (`#v`+`v[i]` under pcall), a legacy joined string,
  or nothing — so old data and both shapes read.
- `writeLedger` keeps the caps (count + estimated bytes) but stores the capped ENTRY LIST.
- the backend probe round-trips a TABLE on purpose (`{ stamp }`), so it proves the JSON path the
  ledgers actually use — a short-string probe would have passed while every real write crashed.
- host fallback (`ChaosUL_*`) stores the same table shape per ledger.
- caught a self-inflicted bug on the way (sim): the `storeWrite` rename left `raw` as an undefined
  global — writes silently stored nil; the sims caught it immediately.

Verified offline: `sim_storage_backend` 33/33, `sim_load_work` 20/20, `sim_wild_monitor` 67/67,
`sim_gear_sweep` 18/18, `sim_leader_names` 21/21, `sim_persist_probe` 19/19 — all shape assertions
updated to the table store. Pak repacked + installed.

Test that settles it now: spawn a pack (log: `gear N`, `groups 1`) → save → quit → relaunch → load:
`previous-session probe marker: probe …` non-nil, `groups 1`, `wild: adopt pass` adopting it +
toast; then ignore the pack 5 min → it reaps and its gear goes with it.
## 2026-11-30 (sixteenth) — v3.65 THE bug: comparing an SE object with nil throws

The +00:00:16 traceback ended the four-version hunt, and it was never about storage:

    [CHAOS +00:00:16] vars: backend probe THREW (try 2):
        Common.lua:474: attempt to call a nil value
      ... Common.lua:644: in metamethod '__eq'
          Common.lua:474: in upvalue 'modVars'

Line 474 was `elseif vars == nil then`. **SE gives its Lua objects a metatable whose `__eq` faults**,
so testing the `Vars` proxy against nil raised "attempt to call a nil value" and aborted every ledger
read/write before it ever touched the variable. Everything since v3.53 ("ledgers never persist",
"mod variables are broken", "Module is not loaded") was that one comparison plus its downstream
symptoms: the console line `GetModVariables(): Module '…' is not loaded!` is module-load noise, and
`Ext.Mod.IsModLoaded(ModuleUUID)` is **true** — the api dump proves the store was fine all along.

v3.65:
- `modVars()` uses `type(vars)` and truthiness only; the whole file was audited (also
  `ent ~= nil` in `ReportProbeSpawns`, `raw == nil` in `readLedger`, `prev ~= nil` probe reads).
- `Osi.*` callables are **userdata**, not functions: the `type(f) == "function"` gate in the host
  anchor rejected `GetHostCharacter` outright. Now: `type(f) ~= "nil"` + `pcall`, with
  `factGuids("DB_Players", 1)[1]` as the second route.
- the host fallback stores **one string per ledger** (`ChaosUL_Gear/_Names/_Probes/_Groups`, plus
  `ChaosUL_Probe`) instead of a table in one variable — a table reads back as a proxy, not a table.
- kept from v3.63/v3.64 (all still valid): `RunLoadWork` on `LevelGameplayStarted`+`SessionLoaded`,
  the `IsModLoaded` gate, the reason-carrying probe, the api dump, and park-after-3.

Verified offline: `sim_storage_backend` 33/33 including a new **regression scenario** that stubs a
`__eq` which throws (exactly SE's behaviour) and asserts the store still round-trips;
`sim_load_work` 20/20, `sim_wild_monitor` 67/67, `sim_gear_sweep` 18/18, `sim_leader_names` 21/21,
`sim_persist_probe` 19/19. Pak repacked + installed.

Next load should finally show the real thing: `vars: GetModVariables -> ok (table …)`,
`vars: backend = modvar …`, `vars: OK | backend modvar | gear N | …`, then — the actual open
question — whether the gear/leader/group lines survive a save+reload, i.e. `previous-session probe
marker:` non-nil and `groups N > 0` on the adopt pass.
## 2026-11-30 (fourteenth) — v3.63 why nothing was logged: SessionLoaded timers die on load

Owner ran 3 minutes with no `vars:` line, no `gear: swept`, no adopt line — but the wild monitor
ticked fine (`wild: no spawn - chance roll 93` at +101 s, 65 at +191 s). So it was never "storage
broken" or "pak too old": **every `Ext.Timer.WaitFor` armed inside the `SessionLoaded` handler is
lost in the level transition** (game clock, paused/throttled while loading). The v3.60 session only
looked healthy because those lines eventually fired 12 s after SessionLoaded, right after the level
came up.

- Load work is now ONE pass, `RunLoadWork(origin)`: backend probe marker, ledger sizes, gear sweep,
  probe verdicts — previously three separate timers.
- Two triggers, run-once: `SessionLoaded + 5 s` **realtime** (`WaitForRealtime`) and Osiris
  `LevelGameplayStarted` (arity 2: `level_name, is_editor_mode`) `+ 3 s` realtime. Both log
  `load: running the load-time ledger pass (triggered by …)` and both name themselves if the hook
  cannot be registered (`hooks: … FAILED`).
- Adoption uses the same pair (`adoptOnce`), and the +3 s after the level is up also stops adopt
  from mistaking "entities not restored yet" for "pack is gone".
- v3.62 stays useful: the backend is still probed at module load, so `vars: backend = …` is in the
  first lines regardless of any timer.

Verified offline: new `tools/sim_load_work.py` 20/20 (both trigger orders, run-once, sweep inside
the pass, failed-hook path), `sim_storage_backend` 22/22, `sim_wild_monitor` 67/67, `sim_gear_sweep`
18/18, `sim_leader_names` 21/21, `sim_persist_probe` 19/19; pak repacked + installed.

Next (in the game that is already running, no relaunch needed): `!chaos_persist status` prints the
backend + ledger sizes on demand. After a fresh start with v3.63 the same lines appear by themselves
right after the level loads — then send the `vars:`/`wild: adopt` lines (and whether the toast about
stray packs shows).
## 2026-11-30 (thirteenth) — v3.62 storage decision logged at module load

Owner's v3.61 log again had no `vars:` line — but it also stopped at `+00:00:14`, and the ledger
lines come from `SessionLoaded + 5 s` timers that fired at `+00:00:15` in the previous session, so
the log was grabbed too early. What it DOES show: no registration-failure lines at all, i.e. all six
registrations (four mod vars + `ChaosStoreProbe` + the `ChaosLedgerStore` user var) succeeded — so
`Ext.Vars` and `RegisterUserVariable` exist, which narrows the fault to `GetModVariables` alone.

Fix: the backend is now probed at MODULE LOAD (`pcall(resolveBackend)` at the end of Common.lua), so
the first lines of the log say `vars: backend = modvar…` / `backend = host-entity…` / the mod-var
throw reason, instead of waiting for the +5 s report (which is still there, pcall'd inside timers).
Also: in-game `!chaos_persist status` runs the same report on demand — the fastest way to read the
backend without a relaunch.
## 2026-11-30 (tenth) — v3.59 packs are stored + adopted, idle reaper frees the slots

Owner finding: forced packs now survive save/load WITH their static names (v3.56 works) and a single
long rest did not remove them — the rest-purge theory is dead. What the owner did spot is the real
bug: `groups` is session memory, so each load resets the 3-group cap and the world stacks another
three packs per load, forever.

v3.59 implements the owner's design:
- **Store**: `ChaosGroups` (persistent string, one line per group: `id|tier|faction|centre|members`),
  rewritten on spawn, aggro, re-track, expiry and wipe.
- **Adopt on load** (SessionLoaded + 5 s): verify each member with `Ext.Entity.Get`, rebuild
  `groups` so `WILD_MAX_GROUPS` counts what the world really holds, drop corpses from the group
  (they stay as loot), drop stale lines, restart the idle budget, and tell the player
  ("A stray pack still roams the area - no fight within 5 min and it fades away.").
- **Idle reaper**: no fight touching the group (no member and no party member in combat) for
  `WILD_IDLE_MS` (5 min) → delete the members AND their recorded gear (`ReapOwnedGear`), freeing the
  slot. Aggro resets the clock; settling groups are exempt. No slot lock from packs parked in an old
  area, and no gear left behind.

Tunables at the top of `Wild.lua`: `WILD_IDLE_MS`, `GROUP_LEDGER_BYTES`. Watch in play whether 5 min
reaps a pack the player was walking toward — raise it if that feels wrong.

Verification: sim_wild_monitor 62/62 (new: ledger round-trip, adoption of live/corpse/stale lines,
cap accounting, idle reap deleting members+gear, idle clock frozen during PvE and party combat,
ledger emptied when a group leaves), sim_gear_sweep 18/18, sim_leader_names 21/21,
sim_persist_probe 16/16, 13/13 Lua parse.

## 2026-11-30 (ninth) — v3.58 the ledgers never persisted (mod vars hold ONE primitive)

> ⚠️ **CORRECTED by (sixteenth):** the ledgers did not die because a table stores nothing — they
> died on `if vars == nil then`, which throws on an SE proxy. The string serialization below is
> still the right shape (one primitive per variable) and stays; the "root cause" paragraph is
> wrong. See the top entry.

Owner: after the v3.56/v3.57 repack the three packs vanished again and left their gear. Two hard
facts killed the v3.55 story as the explanation **for this load**:

- All **1958 MapKeys are byte-identical** v3.55 → v3.56 → v3.57 (`git show <v>:…ChaosTeams.lsx`
  → sorted key list, same md5). No template identity changed, yet the actors went away.
- The mod log has **no `gear: swept` line and no `names: restored` line** — both load paths
  early-return on an empty ledger. So the ledgers were empty despite many spawns since v3.53.

Root cause of the empty ledgers: **an SE mod variable stores ONE primitive value** (bool /
number / string). Our ledgers assigned a Lua TABLE (`vars["ChaosLeakedGear"] = {…}`), which
stores nothing, reads back nil and throws no error — so the gear sweep and the leader-name
restore have been no-ops their entire life. Femto-second classic: no error, no log, feature
quietly dead.

Fixed: `readLedger` / `writeLedger` in `Common.lua` serialize to ONE `\n`-joined string, capped
by entry count AND bytes (gear 2000 / 96 KB, names 400 / 24 KB, probes 8 KB). Every load now
logs `vars: gear N | leader names M | probes K entry(ies)` unconditionally — an empty ledger is
now visible instead of inferred.

**Settled by the owner (2026-11-30, double-checked): `_Temporary` actors DO come back** — the
three packs at the v3.55 load were the same mobs, spots, weapons, HP, skills and talents, only
the tooltips read "Unknown", and no wild spawn had fired yet. So the v3.55 MapKey theory stands
for the original piles.

**New owner evidence (telling):** killed spawns keep ordinary corpses for 1-2 long rests, like
vanilla bodies — the save really does hold these actors.

Best remaining explanation: the **long-rest / corpse-cleanup cycle purges `_Temporary` actors**
and their owned items stay on the ground in formation. That fits the recent packs AND the
original week-old piles, and it makes the ≤ v3.55 MapKey churn unnecessary (real, but no longer
the explanation).

One-minute test, no restart needed: `!chaos_persist spawn` → `!chaos_persist` (expect ALIVE) →
**long rest** → `!chaos_persist`. ALIVE → GONE confirms the rest purge; `DEAD (corpse)` means it
died instead. Then pick the fix: standing wild groups spawned with `Temporary = 0` (persist like
real NPCs; loses the clean-delete route), re-spawn packs from a ledger after a rest, or leave the
now-working gear sweep to clean up.

Verification: sim_gear_sweep 18/18 (now asserts string storage), sim_leader_names 21/21,
new sim_persist_probe 14/14 (drives the real `!chaos_persist` command: temp arg, CHAOST id,
ALIVE/GONE verdicts, size report, clear), sim_wild_monitor 41/41, 13/13 Lua parse.

## 2026-11-30 (eighth) — v3.57 leader villain names survive a load

Owner picked the persisted-name option. Same ledger pattern as the gear sweep:

- `ChaosLeaderNames` (ModVar, `Server`+`Client`+`Persistent`, registered in both bootstraps,
  400-entry cap). `RememberLeaderName` is called from `Flavor.renameViaStory` right after a
  successful `Osi.SetStoryDisplayName`, so BOTH engines are covered (combat-reinforcement
  leaders via `FlavorLeader`, wild leaders/bosses via `FlavorLeaderCommon`).
- `RestoreLeaderNames` runs 6 s after `SessionLoaded` (after the gear sweep) and re-applies
  every recorded name. Existence is checked with `Ext.Entity.Get` — nil means the leader is
  really gone (entry dropped); a DEAD actor still returns an entity, so a corpse keeps the
  name too. `Osi.GetPosition` was rejected for this: it returns `true, nil` for dead actors
  (the v3.48 trap). A failed entity query or a throwing rename KEEPS the entry (retry next
  load), never deletes it.
- Why it can't be simpler: the villain name is rolled per spawn, so unlike the v3.56 class
  names it cannot be baked into a template's `DisplayName`/`.loca`.

Verification: new `tools/sim_leader_names.py` 18/18 (dedupe on re-rename, cap/oldest-drop,
restore/forget/drop-malformed, fault branches, re-run on a second load); regressions green —
sim_gear_sweep 15/15, sim_wild_monitor 41/41, 13/13 Lua files parse.

Expected in the log on load: `names: restored N leader name(s) ( M tracked )`. `restored 0` with
a stale evil name on screen means the mod variable never wrote (a save made before this build).

## 2026-11-30 (seventh) — v3.56 static mob names ("Unknown" after a load, explained + fixed)

Owner follow-up on the surviving packs: the mobs keep gear/talents/skills but tooltip as
**"Unknown"**. Mechanism (evidence in the session log's `DisplayName component dump`):

- Our templates shipped **no** `DisplayName` attribute, so at spawn the engine showed the
  DONOR's loca name ("Skeleton", "Apostate Librarian") — the v3.38 complaint exactly.
- `FlavorNameFix` then relabelled via `Osi.SetStoryDisplayName`, which registers a
  **session-local** loca entry (dump: `Handle h10a67ff3…`, `Version 4`) while the save stores
  only that handle. Next session the handle is gone → `s_HandleUnknown` → "Unknown".
  So it is cosmetic: the actor restored fully (hence gear/talents/skills), only the label died.
- **Fix:** every CHAOST template now carries a real translated `DisplayName` handle
  (`uuid5` of `"<Race> <Class>"`, 144 distinct texts, "Human Guardian"/"Dwarf Cleric"/…) served
  by the mod's own `.loca`; `pack_mod.sh` now rebuilds that `.loca` from the `.xml` master at
  pack time (never-stale rule, same as RootTemplates lsx→lsf). Text mirrors `teamEntry`'s
  `RACE_LABEL.." "..BUILD_LABEL`, so the runtime relabel becomes a no-op.
- Verified offline: 1958/1958 templates have a handle, all 1958 resolve in the **packed**
  `.loca`, generation is byte-identical across runs, 152 loca entries (8 hand-written shouts +
  144 names). Caveat: leader villain names are still runtime-only, so a loaded leader falls
  back to its class name (e.g. "Dwarf Cleric") instead of "Unknown" — acceptable unless the
  owner wants a persisted name ledger.

Also answered: with the v3.55 uuid5 keys, a future release will **not** orphan saved packs any
more (ids only change if a build/race key is renamed). The one-time churn was v3.54→v3.55.

## 2026-11-30 (sixth) — v3.55 ROOT CAUSE of the gear piles: template MapKey churn

Owner test: 3 live humanoid packs, stealth character next to each, save, **quit the game**,
restart, load → **all three packs were still there, intact**. That kills the previous theory
(temporary actors dying on load) and nails the real mechanism:

- `gen_teams.py` minted a fresh `uuid.uuid4()` MapKey for every template on every
  regeneration (`CHAOST_ranger_L8_human_m` = `268bac29…` at v3.47b, `b59be96d…` at v3.54).
- `CreateAtObject` resolves a template by `Name_GUID`, so a save made under an older pak
  referenced ids that no longer existed → the actor could not be restored, was dropped, and
  its gear (its own item entities) stayed exactly where the pack stood. Three groups ≈
  `WILD_MAX_GROUPS` = the three neat piles, weeks-old save, numerous repacks in between.
- Temporary actors therefore DO survive saves — the old 2026-10-31 orphan note was right, and
  the v3.53 "live pack lost on load" write-up was wrong (corrected in GOTCHAS §3).

**Fix:** MapKeys are now `uuid.uuid5(TEMPLATE_NS, "CHAOST_<build>_L<lvl>_<race>")` with a
pinned namespace — regeneration is byte-identical (verified by running the generator twice),
so a template's identity is permanent and saves keep their spawns across mod updates. That
also restores the intended gameplay: save in front of a warband, load, and it is still there.

**One-time cost:** this repack re-mints all keys once more (random → deterministic), so packs
spawned by ≤ v3.54 vanish on their first load under v3.55 — and the v3.53 sweep should delete
their gear at that moment (`gear: swept N …`), which doubles as the end-to-end test of the
sweep. The sweep stays as the safety net for genuinely removed/renamed templates.

## 2026-11-30 (fifth) — v3.54 SHIPPED: level-8 double ASI removed, no build jumps > +2

Option 3 (owner's pick) done, with the owner's fighter remark folded in:

- **No replacement table exists**: every UCL/vanilla table that grants `Sharpshooter_*`,
  `GreatWeaponMaster_*` or `DualWielder_*` passives also carries an `Ability(...)` boost
  (checked UCL + Shared + SharedDev + Gustav + GustavDev `Progressions.lsx`). So the feats are
  now granted as **passives** instead of via the feat table: new BUILDS keys `feat_at` +
  `feat_passives` emit `UnlockPassive(<passive>)` in `DefaultBoosts` from that level on (all
  six passive names verified in `Shared/Stats/Generated/Data/Passive.txt`).
- `ranger`: dropped `UCL_Generic_Sharpshooter`, keeps `asi_dex` → **16 → 18@4 → 20@8**
  (`Sharpshooter_AllIn`+`Sharpshooter_Bonuses` from L4).
- `fighter_dual`: dropped `UCL_Generic_DualWielder`, keeps `asi_dex` → **16 → 18@4 → 20@8**
  (`DualWielder_BonusAC`+`DualWielder_PassiveBonuses` from L4; TWF still from `style2_twf`).
- `fighter_brute`: dropped OUR `asi_str` and kept `UCL_Fighter_TwoHander`, because that is the
  Fighter's own table — GWM passives at L4 **plus the Fighter's extra ASIs at L6 and L8**,
  which the owner wants ("special treat for fighters only"; the generic two-hander table only
  boosts at L8). Curve: **16 → 18@6 → 20@8**.

Verified: regenerated (178 stat entries, **1958 templates** unchanged, so `!chaos_root` still
expects 1958) and `tools/prog_abilities.py` now prints "no >+2 jump in a single level";
13/13 Lua files parse, sim harnesses 41/41 + 15/15. In-game re-verdict pending (look at a
lvl-8 hunter: 20 DEX, and a lvl-6/8 Guardian: 18/20 STR, with the feats still active).

## 2026-11-30 (fourth) — ability-score jump at level 8: real, quantified, fix = owner's call

Owner: "a lvl-7 hunter has 18 dex, a lvl-8 one 22 — that looks like +4 in one level, and a
2h fighter at lvl 8 had 24 STR". Confirmed from the actual tables, not from memory:

- `!chaos` build chains carry our own `asi_*` table (`UCL_Generic_Dex_Asi` etc.), which grants
  `Ability(X,2,20)` at **L4 and L8** — that is the 16 -> 18 at L7.
- Some class/feat tables grant their OWN boost at the SAME level: `UCL_Generic_Sharpshooter`
  DEX+2@8 and `UCL_Generic_GWMBonusDamage` STR+2@6 + STR+2@8. So L8 = two sources = **+4**.
- Three builds double-dip: `ranger` (16 -> 18 @4 -> **22 @8**), `fighter_brute`
  (16 -> 18 @4 -> 20 @6 -> **24 @8**), `fighter_dual` (16 -> 18 @4 -> **22 @8**). Every other
  build is a clean +2 per step. The `Ability(...,2,20)` cap does NOT clamp the sum (22 observed).

Tool: `tools/prog_abilities.py <Progressions.lsx>` audits every build (L1-12, per-source,
`--verbose`); it reads BUILDS/UCL from `tools/gen_teams.py`. Getting the source lsx:
`Divine -a extract-package -g bg3 -s <UtutsCoreLibrary.pak> -d DIR -x "*Progressions*"`
(pak lives in the profile `Mods/` folder). Documented in `docs/GOTCHAS.md` §4.

**Decision for the owner** (each needs `tools/gen_teams.py` + `pack_mod.sh`, regeneration
inputs are present): (a) leave the spike — mobs get a difficulty bump at 8; (b) smooth it by
dropping `asi_*` from the three builds whose chain already boosts that stat at L8 (curve
becomes +2 L6/+2 L8 jumps instead of doubling, mobs ~2 points weaker at 8+); (c) re-tune the
base stats of exactly those three builds so the L8 total lands where the owner wants it.

## 2026-11-30 (third) — v3.53 SHIPPED: leaked-gear ledger + load-time sweep

Owner picked **sweep the leaked gear** over making packs persist. So a pack saved while
still undiscovered keeps vanishing on load (unchanged), and its gear no longer stays behind:

- `Equip.lua` notes every template it hands a spawn (`GEAR_ADDED`, all add sites incl.
  magicGear), then 1.5 s later resolves them to **item guids** via
  `GetItemByTemplateInInventory` plus `GetEquippedWeapon`/`GetEquippedItem("Breast")` (the
  GenerateTreasure weapon/clothes have no known template, the slots cover them).
- `Common.lua RememberGear` writes `item|owner` into the savegame-persistent mod variable
  `ChaosLeakedGear` (`Ext.Vars.RegisterModVariable` in BOTH bootstraps, 2000-entry cap,
  ~74 B per entry; whole-table assignment because sub-property writes are not dirtied).
- `SweepLeakedGear` runs 5 s after `SessionLoaded`: deletes a recorded item **only** when its
  owner has no position AND `IsInInventory` is 0. Errored owner query, surviving actor or
  any container => kept.

Verified offline (`tools/sim_gear_sweep.py`, 15/15: pairs, cap/eviction, delete-only-loose,
keeps actor gear / container gear / already-destroyed-malformed handling, idempotent) plus
41/41 in `sim_wild_monitor.py` and all 13 Lua files parsing. **Not yet in-game verified.**

Two limits worth remembering: the ledger starts empty for a save made before v3.53, so
**existing piles will not be cleaned** (nothing was recorded) — they stay as loot; and packs
saved alive are still lost, which is now the remaining design question if the owner ever
wants the ambush to survive a load.

## 2026-11-30 (second) — v3.52: the mechanism is a LIVE pack lost on load

Owner evidence is decisive and rules out every alternative source: exactly **3 gear piles
≈ `WILD_MAX_GROUPS` = 3** within ~100 m of one load point, one pile laid out in the shape of
5 standing mobs, **no corpses anywhere**, and the case they remember is a **tier-2 humanoid
group standing undiscovered ~40 m away when the game was saved**, loaded weeks later (game
restarted): mobs gone, only their gear. Not the other spawn mods (static spawns only).

Synthesis of all observations so far:

| what was saved | after load |
|---|---|
| DEAD temp actor (corpse) — probe `persist`, `kill` | present, loot inside, nothing spills |
| deleting temp actor, or its corpse | clean: items go with the actor |
| **LIVE temp actor (standing pack)** | **actor gone, its items left in the world** |

So temporary actors that are ALIVE at save time do not come back, while their gear (real
`TemplateAddTo` item entities) does — at the actor's exact position, which is why a 5-mob
group becomes 5 neat gear piles. That also explains the old 2026-10-31 "orphan" note only
partially: a corpse survives, a live pack does not.

Probe v3.52 tests exactly this: `!chaos_leak persist` now leaves **two LIVE** temporary
spawns (nothing is killed), records actor + item guids, and `!chaos_leak persist perm` does
the same with `_Temporary = 0`. Workflow: run it, **save, quit the game, restart, load** —
the `[reload]` block then says per actor `present: false` and per item
`LOOSE ON THE GROUND` (bug confirmed) or `inside holder <guid>` (pack survived).

**Fix direction (owner decision):**
- **A) keep temporary spawns + sweep the leak** — record the gear guids the mod handed out
  (`GetEquippedWeapon`/`GetEquippedItem` per member, plus the known potion/arrow templates)
  in `Ext.Vars` `PersistentVars` (documented: written with the savegame, restored before
  `SessionLoaded`), then on load delete every recorded item that no longer has an inventory
  owner. No more piles; packs still vanish on load as today.
- **B) make packs persist** — spawn with `_Temporary = 0` so the warband you saved in front
  of is still there after loading (arguably the better game). Cost: the `perm` probe showed
  `RequestDeleteTemporary` is refused for non-temporary actors, so the "wandered on" cleanup
  needs another route (kill with `GenerateTreasure = 0` leaves a corpse; there is no Osi
  character-destroy call). Pending the `persist perm` probe.

## 2026-11-30 — v3.51: save/load is clean too; my report wording was the problem

Owner ran `persist`, saved, reloaded (the corpse arm aggroed its neighbour, so they killed
that one too — both arms ended up as corpses). Log verdict: `actor alive … present: true
dead: 1 at 37,32,395`, `actor corpse … present: true dead: 1 at 33,32,395`, and all four
items at their **actors' exact coordinates** — i.e. still inside the corpses. So the save
load reaps nothing and spills nothing; it was my `IN WORLD` label (meaning only "exists")
that made a clean result look alarming. **New inference: a bare gear pile with no body is
probably not ours** — our corpses persist with their loot in them, across saves.

Probe improvements (v3.51): per item it now reports `destroyed - went with its actor` /
`inside holder <guid>` / `LOOSE ON THE GROUND at x,y,z` using `IsInInventory` +
`GetInventoryOwner` (the discriminator the first version lacked); the report no longer
self-empties — it fires on every session load AND every level entry (+3 s, deduped 10 s)
until `!chaos_leak clear`, which covers the **level/area-change** reaper (the one path still
unobserved); the two probe spawns are now 10 m apart and killed with no player attribution
so they stop starting a fight.

**Next:** keep `persist` armed while playing, and when a pile turns up, note whether our
corpses are lying there too. If the reports stay clean (`inside holder` / `destroyed`), the
piles are most likely another spawn source (EncountersOverhaul / ManyMoreMonsters /
extra_enemies_honour are installed and also create temporary actors) or vanilla loot — then
the useful next step is inspecting a pile's actual items, not more Lua.

## 2026-11-29 (third round) — v3.50: every deliberate reaper is clean, `persist` arm armed

`!chaos_leak kill` (owner, in-game): the corpse despawns quickly and leaves **no loot**
behind. Together with the earlier runs that clears **all three** deliberate paths:

| path | result |
|---|---|
| `temp` — our TTL expiry / over-level delete | clean, gear goes with the actor |
| `perm` — `_Temporary = 0` + delete | call ignored, actor stays (no cleanup route for us) |
| `kill` — death, corpse reaped | clean, loot goes with the body |

So nothing we do on purpose leaves gear, and the wild expiry code needs no stripping. The
only reaper left untested is **session/level teardown — what an "earlier save" did to our
actors**, which is exactly where the owner found the piles. New arm `!chaos_leak persist`:
leaves two temporary spawns behind (one alive, one corpse), writes actor + item guids to
profile `Script Extender/Chaos_leak_persist.txt`, and the next `SessionLoaded` (+3 s) reports
per actor/item whether it survived and where, then empties the file (fires once). Parsing is
covered by `tools/sim_wild_monitor.py` §8 (37/37 checks overall).

**Next playtest, ~1 min:** `!chaos_leak persist` → save → reload → read the
`chaos_leak: [reload]` lines. `item … IN WORLD at x,y,z` while its actor reads
`present: false` = the teardown spills loot, i.e. the piles are explained and the only
decision left is accept-vs-handle. If everything reads `destroyed = 1 | not in world`, the
actors' items are innocent too and the hunt moves to gear that never attached (equip-leak) or
to another mod's spawns (EncountersOverhaul / ManyMoreMonsters / extra_enemies_honour are
installed and also spawn temporary actors).

## 2026-11-29 (later) — v3.49: leak probe verdict, reinforcement spawn-arg bug

**Probe verdict (owner, in-game; corrected 2026-11-29):** deleting a TEMPORARY actor
removes it and leaves nothing behind — our despawn paths (wild TTL expiry, over-level
ladder) are **clean**, nothing to strip there. The `perm` arm did NOT despawn: on a
`_Temporary = 0` actor `RequestDeleteTemporary` was simply ignored, and the gear the owner
looted came from its **ordinary corpse** (death path), not from a delete. Takeaway:
`_Temporary = 0` is not a viable fix for anything — our cleanup depends on that call
working. **Still open:** the no-mob gear piles. Prime suspect is the death path — a killed
spawn leaves a corpse, and when the engine reaps that body its contents may stay behind
(exactly the owner's "gear before a fight from an earlier save" spot). Armed and cheap:
`!chaos_leak kill` — kill -> per-item fates -> reap body -> per-item fates; `IN WORLD` after
the reap would prove it. Then the choice is accept the piles vs. some other handling.

**v3.49 bug fixed while chasing it:** the reinforcement engine called
`CreateAtObject(id, anchor, dx, dy, "", 1)` with `dx/dy = rand(1,3)` — the pre-2026-11-01
"args 3/4 are offsets" belief — so every reinforcement spawn got `_Temporary = 1..3` and
`PlaySpawn = 1..3` instead of flags (wild engine was already correct). Now `1, 0`.

**Probe v2** (`!chaos_leak [temp|perm|kill]`) reports item fates from the log
(`IsDestroyed` + `GetPosition` per equipped item), because the owner could not inspect the
mob in the 8 s window — and it also says whether the equip landed at all.

## 2026-11-29 — v3.48 crash + dead-group fixes; gear-pile question armed

Owner playtest log (`docs/disposable-text/`, kept as evidence) had two defects, both fixed
in `Server/Wild.lua` and proven offline by a new harness (`tools/sim_wild_monitor.py`,
29/29 checks, includes a reproduction of the pre-fix throw):

- **CRASH** `Wild.lua:647: attempt to perform arithmetic on a nil value (local 'mx')` —
  `Osi.GetPosition` answers `true, nil` (no error!) for a dead/reaped actor, so the
  `pcall` guard let nil reach the distance math. Monitor now type-checks the returned
  coordinates and asks `Osi.IsDead` first. Full finding in `docs/GOTCHAS.md` §2 ("pcall
  does NOT protect you from nil out-params") — one-liner promoted to `AGENTS.md`.
- **AGGRO/FIZZLE PING-PONG** — group 2 "aggroed → never engaged → re-tracked" every 6 s
  for minutes (65 log lines, zero gameplay effect; the same dead/corpse members explain
  it: corpses answer `IsDead == 1` and never enter combat, and `aggroGroup` was re-poking
  them). Now: dead members never count for aggro, are never poked, are never TTL-deleted
  (corpses = the loot), a fully dead group is untracked ("wiped"), and a live group that
  fizzles one aggro is re-tracked **for expiry only** (`aggroBlocked`) instead of being
  re-armed every grace period. Expiry now logs the spot it deleted.

- **SMOKEPOWDER ARROWS GATED** to mob level 11+ (`Equip.lua` `SMOKEPOWDER_MIN_MLVL`),
  per the owner's own note in `docs/disposable-text/observations_playing.md`: two lvl-8
  hunters put 2 arrows/round (8d6 each) into a lvl-7 party and wiped it in two rounds.
  Arrow kept, just out of reach until the party is 9+. Verified by simulation: 0/400 rolls
  below 11, ~30% at 11-12; pre-fix source hands them out at 7 (103/400) — the wipe case.

**Open (owner-held): the gear piles.** Owner reports several spots with equipment on the
floor and no mobs, one of them where an earlier save's fight happened. Prime suspect: our
spawns are **temporary actors** (`CreateAtObject` `_Temporary = 1`) while their gear is
real `TemplateAddTo` item templates — a reaped actor (our TTL expiry, or the engine
cleaning up temporary corpses) plausibly dumps the gear on the ground. Evidence chain in
`docs/GOTCHAS.md` §3. **Next playtest, 10 s:** `!chaos_leak` then `!chaos_leak perm` (see
`docs/console-commands.md` §3.8) and report where the gear ended up. Verdict picks the
fix: strip/delete the gear in the expiry path (`RequestDelete(item)` per tracked template,
`ScatterStoryItems` shows the channel) vs. making spawns non-temporary (`_Temporary = 0`,
only if the `perm` probe proves `RequestDeleteTemporary` still removes them).

## Rotation rule

Fresh sessions append a dated entry HERE, newest on top; when an entry is
fully superseded, cut it — the archive is git (`git log --grep=v3.NN`; commit messages are
full changelog entries). Durable API/engine findings go to `docs/GOTCHAS.md`, not here.
The previous full snapshot (2026-10-31: E1/E7/E8 forensics, pak-toolchain hunt, v3.1–v3.21
playtest detail, ranked next-moves at the time) is preserved verbatim in git:
`git show 1c35216:docs/HANDOVER.md`.

## Open right now

- **v3.54 stat-curve verdict ✅ (owner, 2026-11-30)**: lvl-8 hunter 20 DEX, lvl-8 Guardian
  20 STR / 15 CON + GWM; `UnlockPassive` route lands, no build jumps > +2.
- **Persistence chain ✅ (owner, 2026-11-30)**: adopted packs reload with names intact, idle
  reaper frees slots, spawns resume; SE's "Module is not loaded!" line is known-harmless.
- **v3.44 in-game verdicts still pending**: barb thrower javelins (never seen thrown),
  paladin smites, warlock blast, dual-wield re-verdict. ✅ so far: hexblade, cleric shields,
  Wild Shape (v3.70-72), scroll casting (obs #005), poison (2026-11-30), monk follow-up
  bonus attack (obs #006; other monk abilities unused by NPC AI).
- **Owner owes**: warlock/hexblade reference builds; full/half/1-3-caster spell lists.
- **Support-slot item AI**: arrows ✅, potions ✅, poison ✅ (2026-11-30), scroll casting ✅
  (obs #005). Still unobserved: thrown grenades as such.
- **HP re-verdict ✅ (owner, 2026-11-30)**: ~½ vanilla target confirmed in play.
- **Black-screen hangs**: Proton/Vulkan swapchain thrash from alt-tabbing; owner PERM fix =
  Borderless window. Watch for recurrence.
- Backlog taste items: goblin Tier2 bodies + tiefling body choice (RACE_VISUALS); leader visual
  distinction; equipment phase 2 (own ItemDB). See `docs/backlog.md`.
- Optional big win (older, still open): lslib **StoryCompiler** offline-compiles
  `MARTIN_*.txt` — gplex/gppg already work on this box (`docs/lua-modding.md` §4); it
  would catch the silent per-rule drops that whole-file errors don't.

## Shipped recently (one line each — full entry in git)

- **v3.47b**: bg3.wiki class-spell pages as ground truth (`docs/wiki-dumps/`,
  `tools/parse_wiki_spells.py --check`); registry class sets rebuilt (BG3 ≠ 5e PHB).
- **v3.47**: spell registry gate (`tools/spell_registry.py`, hard-validated by gen_teams).
- **v3.46**: rolled known-spell kits for cleric+druid (priority groups + Pri weights, CHAOS_SEED).
- **v3.45**: playtest fixes (TWF grants, kit-aware magicGear, cleric kit).
- **v3.44**: class-build roster — BUILDS/SLOT_VARIANTS → 178 entries × 11 donors =
  **1958 CHAOST templates (`!chaos_root` expects 1958)**; pickBuild lvl5+ gates.

## Pointers

- Engine internals: read the code — `mods/chaos-reinforcements/Server/{Common,CreatureDB,Equip,Chaos}.lua`.
- Repo map + landmines: `AGENTS.md`; findings: `docs/GOTCHAS.md`; commands:
  `docs/console-commands.md`; routes to add encounters: `docs/encounters.md`.
- Regeneration needs external inputs: vanilla unpack at
  `/home/martin/Documents/mods/bg3-new/bg3-vanilla-data` (stats only) + live dumps
  (profile `Script Extender/Chaos_root_templates.txt`, 32017 entries); `/tmp` files may be wiped.
