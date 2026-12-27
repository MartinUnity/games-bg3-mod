# Owner-driven attribution and re-curation

Status 2026-12-27: the owner completed **manual pass 1** using per-file diffs.
At that checkpoint, 1,994 flags/manifest rows were valid and curated (527 extended /
18 dev / 1,449 skip), and offline comparison removed 1,292 entry blocks with zero
additions. Entry/key curation is verified. The owner batches have since applied
200 decisions; **0 winning-table decisions remain open**, all unlisted changed
(no earlier-listed, absent, or set-hidden rows). Current flags + manifest have
**2,144 rows: 558 extended / 18 dev / 1,568 skip**, zero uncurated. Eagle/Gnoll
are skipped; the owner kept WLD, the shield route, and all five Equip.lua weapon
tables, chose vanilla PLA, skipped the three comment-only overrides, skipped ten
Shared gold/valuables tables, reaffirmed eight Shared shoes/boots tables as
extended, resolved 22 body/cloak/orphan-leaf clothes routes as covered while
retaining every one as `extended`, skipped the two unique UND_Tower chest
overrides, reaffirmed six necklace tables plus `FOR_Random_Ring` /
`Clothes_Magic_Random`, reaffirmed the final four cloth-armor tables, then approved
`0,65;1,1` ring stock in `LOW_JewelTrader` and `WYR_Danthelon_Trader` and restored
Danthelon's missing current-vanilla RevivifyScrolls subtable. Batch 081 then chose
current-vanilla fallback for `GEN_AutomatonPart`, `GEN_Book_Alchemy`, the three
`Supply_Alcohol*` overrides, and `Supplies_Vendor_Fish`. Batch 082 then skipped the two
minor exploration pack overrides, rebased `Exploration_Minor` / `Exploration_Major` to
complete current vanilla plus only their documented ring/clothes roll, and kept
`Exploration_Additional` unchanged. Batch 083 then explicitly kept both
`GOB_Goblin_Generic_Common` / `GOB_Goblin_Generic_Rare` as `extended`; their only
current-vanilla diff is the documented `0,65;1,1` ring/clothes roll. Batch 084 then
explicitly kept all seven tutorial loot tables as `extended`; each is current vanilla
plus only its documented owner additions. Batch 085 then chose current-vanilla fallback
for `CHA_LooterBackpack`, `WLD_CHA_BanditLockpick`, and `DEN_CapturedGoblin`, restoring
two guaranteed trap-disarm kits and the captured goblin's forced `-1` dagger roll. Batch
086 then chose current-vanilla fallback for all four `DEN_DruidTreasure_*` tables,
restoring their vanilla supply/gold rolls, forced SerpentVenom and Robe of Summer, and
Animal Speaking/Greater Healing/Animal Friendship counts. Batch 087 then chose full
current-vanilla fallback for all three `FOR_DeathOfATrueSoul_*` tables, explicitly
accepting the loss of their ring/clothes routes and restoring SeluneStash's forced `-1`
amulet. Batch 088 then skipped only `DEN_Harpy_Corpse` to restore `T_Gold_Meager`, while
explicitly keeping `DEN_Harpy_Nest` and `DEN_Harpy_HiddenChest` as `extended`, preserving
the new nest-ring source and all current ring/clothes reach. Batch 089 then skipped both
`UND_MyconidRevenge_QuestReward_*` tables, restoring forced `-1` Evil/Good amulet rolls
while preserving their refs and stats through vanilla. Batch 090 then automatically
applied the same exact forced-header precedent to nine early-Gustav tables; all had
identical refs and no outgoing `T_` refs, with vanilla item fallback proven. Batch 091
then automatically applied that precedent to the remaining eight exact `UND_` tables;
all 13 valid item definitions were preserved through vanilla. Batch 092 then applied the effective-graph gate to nine early `T_`-ref forced-header tables; every mutation preserved effective ancestry and all nine valid item definitions. Batch 093 then applied the same graph gate to the remaining 11 `UND_` `T_`-ref tables; all 12 valid item definitions survived. Batch 094 then skipped five unchanged-old-import strict vanilla subsets after proving zero route losses and only current-vanilla-supported gains. Batch 095 then explicitly kept six central Shared routes as `extended` after owner diff review; output stayed byte-identical because they previously shipped as unlisted changed. Batch 096 then skipped nine owner-reviewed post-import vanilla subsets after proving zero route losses and only current-vanilla-supported gains. Batch 097 then explicitly kept six repo supersets as `extended` after owner diff review, with byte-identical output. Batch 098 then skipped the owner-approved addition-only butler-hat superset after proving that only its explicit hat route was lost. Batch 099 then skipped four mixed ring/clothes tables after proving that every effective graph change exactly matched the reviewed vanilla delta. Batch 100 then explicitly kept `DEN_Weaponsmith_Trade` as `extended` after owner diff review; every generated/staged file stayed byte-identical, so no pak rebuild was needed. Batch 101 then skipped five owner-approved mixed tables after exact active-line, staged-mutation, item-source, and effective-graph delta proof. Batch 102 then skipped all seven owner-approved set-C tables with the same exact-delta gates. Batch 103 then skipped the final four set-D tables and closed the original 200-row queue. Observation 021 proved
own-module custom pak treasure tables and independent guaranteed rolls at shoes level 8
and `Clothes_Magic_Random` level 14; the owner kept that multi-item behavior for this PR.
Observation 022 subsequently proved an existing-vanilla redefinition with a temporary
guaranteed Danthelon roll (85 items, including a blue/Rare +2 Charisma custom ring).
Observation 023 loaded the exact approved build and produced two valid probable misses
with guaranteed non-ring output but no custom ring; this is not positive low-percent or
rate proof. Observation 024 then proved a temporary guaranteed Arron parent override in
actual vendor stock after controlled depletion/reset; approved Danthelon/LOW stock and
rate remain unverified. The six incomplete Character findings were completed on
2026-12-27, and `MaxXPLevel` was then resolved with the in-game-proven
`SharedDev > Shared` reference; all variants now pass `--audit-strict` with zero
findings offline. The owner's ability edits, remaining wearable/ring coverage and live
vendor verification, and eventual source cleanup remain open. Classifier/attribution labels remain review aids, not authorship proof. No
flags, manifest rows, or source content are changed by the diff tool.

## Regenerate review diffs safely

```bash
# All current layer stats files
python3 tools/variant_review.py diffs

# One file, using its canonical repo-relative path
python3 tools/variant_review.py diffs GustavDev/Stats/Generated/Data/Passive.txt

# The generated diff filename is also accepted (basenames work only if unique)
python3 tools/variant_review.py diffs GustavDev__Stats__Generated__Data__Passive.txt.diff
```

Output goes to `variant-review/v3-review/*.diff` (gitignored). The command reads
current layer files, current vanilla, and the git baseline for category labels.
It **does not read or modify** `variant-review/v3-flags.txt` or
`mods/chaos-reinforcements/variant-manifest.txt`, and it does not delete other
diff files. Regeneration overwrites the selected generated diff, so do not keep
the only copy of a decision as an annotation in these files.

`generate` remains the separate operation that creates a new flags template and
refuses to overwrite curated flags. For blocks added since the last curation,
use the non-destructive incremental workflow instead of appending rows by hand:

```bash
python3 tools/variant_review.py incremental
# Curate each appended flag=both,1 row in variant-review/v3-flags.txt, then:
python3 tools/variant_review.py collect --strict
python3 tools/variant_review.py check
```

`incremental` preserves all existing flag bytes and newline style, appends only
missing required rows, regenerates review diffs, and leaves the manifest
untouched. It refuses invalid, duplicate non-subtable, or stale non-subtable
input rather than rewriting owner decisions. `check` is read-only and compares parsed flag/manifest decision
maps plus current repo identities; category drift is reported without changing
the owner's variant decision. Every variant `pack_mod.sh` build runs this check
before staging or Divine, and the generator independently fails on unlisted or
stale winners. `--allow-unlisted` / `ALLOW_UNLISTED=1` is only for explicit
review-evidence builds: it permits missing rows, never malformed, duplicate,
invalid-variant, uncurated, or stale state. Workspace-only packs do not use the
variant gate.

## What to review

Pass 1 covered the ordinary entry/key files, beginning with the GustavDev
`Passive.txt` example. The SharedDev clear batch is now applied; its 11-table diff
remains useful evidence and can be regenerated with:

```bash
python3 tools/variant_review.py diffs SharedDev/Stats/Generated/TreasureTable.txt
```

The ring-skip, WLD-keep, shield-route-keep, weapon-table-keep, special-case-skip,
Shared gold/valuables skip, shoes/boots reaffirmation, clothes coverage,
necklace/ring, four-cloth-armor, and batch-081/082/083/084/085 supplies, exploration,
goblin-corpse, tutorial, guaranteed-drop, Druid-treasure, TrueSoul, Harpy, Myconid,
early-forced, UND-forced, early-T_, UND-T_, and strict-subset batches are also applied, batch 095 explicitly kept six central Shared routes, batch 096 skipped nine owner-reviewed post-import subsets, batch 097 kept six repo supersets, batch 098 skipped the approved butler-hat route, and batch 099 skipped four mixed ring/clothes tables, batch 100 kept the weaponsmith table Extended, batch 101 skipped five approved mixed tables, batch 102 skipped seven set-C tables, and batch 103 closed the final four set-D tables. The original 200-row queue is closed; new blocks still require explicit curation. No earlier-listed rows remain.
The expanded pre-PR wearable/ring drop/trader coverage and boundary task is
tracked separately in `docs/backlog.md`.

Diff headers and per-table sections mark special cases:

- `SKIPPED by generator (XPData variant)`: do not spend attribution time here.
  The current flags contain 155 such key rows, and the generator excludes those
  files.
- `whole tables only`: treasure tables are atomic. Each `# Table:` section compares
  ordered active lines, preserving duplicates. `# winner:` identifies the exact row
  that needs a flag; `# masked:` is lower-layer context and is not emitted. The 24
  legacy subtable flag rows remain ignored; do not treat subtable names as identities.
- `# Preamble:`: leading directives/comments are shown separately; the generator emits the
  highest-precedence non-empty preamble and no table flag controls it.
- `global-vanilla`: uses the audit's whole current extract, including Honour, and reports
  addition/override/identical plus `AMBIGUOUS` definitions. This is context, not engine
  load-order proof; even an identical copy needs fallback and staged-reference review. The
  two SharedDev supply tables are verified safe-skip candidates because vanilla Shared has
  identical tables and both real removal mutations pass the staged gate.
- `comment/format-only`: ordered active lines are identical, so these are safe skip
  candidates. The three identified tables were skipped in the special-case batch;
  vanilla fallback supplies the same active tables.
- `generator line-set comparison hides`: order/duplicate counts differ even though
  the generator's set payload matches. `PLA_ZhentarimTrader_Extra` was the set-hidden
  case; the owner chose `skip`, so its omission is now intentional. Always review the
  ordered diff rather than trusting the unlisted report.
- The original review inventory was **200 winning tables**. The owner batches
  resolved 200, leaving **0 open**; the original queue is closed. No earlier-listed,
  absent, or set-hidden decision remains. The four source diffs contain 203 sections because
  3 Gustav copies are masked by GustavDev; flags now record the batch decisions.

### Ring probe (2026-12-27)

Before the ring-skip batch, all 41 source ring occurrences had staged matches.
The owner then skipped Eagle/Gnoll, removing exactly 4 direct Str/Dex occurrences.
At that probe checkpoint, the stage retained **37 ring occurrences in 24
`T_FOR_Random_Ring` parent tables**, the 12-entry level-banded selector, and 26 clothes
occurrences in 25 parents. The only direct external ring item left then was WLD's
guaranteed Con roll.
History (`4c44333`, `74e8a8d`, `75bd7eb`, `183551c`) shows direct edits and later
retuning, but prepare-2 did not touch SharedDev: Gnoll retained old `0,25`, and
Eagle used an undocumented band. The owner accepted the cleanup evidence and both
are now `skip`; source blocks remain untouched. For WLD, `4c44333` added guaranteed
Con, `8c07e65` replaced direct Str/Dex with the nested selector but left Con, and
later `74e8a8d` / `183551c` retuning also left it. The owner explicitly chose **Keep
whole override**, now `extended`; guaranteed Con and nested ring/clothes rolls remain,
and before/after Core/Extended/Dev generated trees are byte-identical.
Full artifact: `build/treasure-review/ring-probe.log` (gitignored).

### Shield vendor route keep (2026-12-27)

The owner asked whether removal would eliminate purchasable shields; the source map
confirmed that it would remove the **custom** variants' only known treasure source.
The route is `EquipmentTrader_BodyArmor_Magic` → `EquipmentTrader_Shield_Melee` →
`ST_ArmorShield`, plus `DisplayCase_Weapons_Melee` → `ST_ArmorShield`. All 11 active
custom `ARM_Shield_*` stats entries were already explicit `extended`, and every matching
`I_ARM_Shield_*` reference occurs only in `ST_ArmorShield` across repo + current vanilla
treasure tables. The separate vanilla `EquipmentTrader_Shield` still sells base shields,
but would not preserve those custom variants. Current Lua shield templates equip Chaos
NPCs; they do not restock player vendors.

The owner chose **Keep shield route**. New `extended` rows cover `ST_ArmorShield`,
`EquipmentTrader_BodyArmor_Magic`, and `DisplayCase_Weapons_Melee`;
`EquipmentTrader_Shield_Melee` was reaffirmed at its existing flag and is recorded in
HANDOVER because a reaffirmed row has no diff. Unrelated finesse/cloth/necklace/
body-armor additions remain untouched, and all variant outputs are byte-identical.
Artifacts: `build/treasure-review/shield-item-sources.log` and `shield-keep-*.log`.

### Equip.lua weapon table keep (2026-12-27)

The owner marked `ST_SimpleMeleeWeapons_1`, `ST_MartialMeleeWeapons_1`,
`ST_Finesse_MeleeWeapons_Magic`, `ST_SimpleRangedWeapons_1`, and
`ST_MartialRangedWeapons_1` explicit `extended`. Their additions (46/24/20/8/9)
exactly match all **107 staged new Weapon definitions**; every custom entry was already
explicit `extended` and has no alternate treasure-table source. `Equip.lua` selects the
tables at tier 4 / base level 4+ and calls `Osi.GenerateTreasure`; martial ranged has no
staged parent and only that Lua consumer. A skip-all mutation was reference-safe (184
tables / 958 refs / 0 errors) but would strand all 107 custom weapons, so it was rejected.

The finesse decision explicitly accepted a vanilla tradeoff: the override removes
`Dagger_2`, `Rapier_2`, `Scimitar_2`, and `Shortsword_2`. `Rapier_2` and `Scimitar_2`
have no other known repo/vanilla treasure source; `Dagger_2` remains in
`LOW_MurderTribunal_Merchant`, and `Shortsword_2` in
`LOW_CountingHouse_CommonVault_2_Treasure`. All variant outputs remain byte-identical.
Artifacts: `build/treasure-review/weapon-batch-probe.log`, `weapon-coverage-check.log`,
`finesse-removed-sources.log`, and `weapon-keep-*.log`.

### Special-case skip batch (2026-12-27)

The owner chose `skip` for `PLA_ZhentarimTrader_Extra` and the three comment-only
tables. PLA was already omitted by the legacy set comparison and remains omitted;
vanilla forced drops therefore remain. Its repo edit changes three `"-1"` headers to
`"1,1"`: Larian defines the former as forced one ignoring level restrictions and the
latter as a normal guaranteed-one roll subject to restrictions. The three stats chains
inherit Level 1 and their root chains show no positive LevelOverride, but no in-game
semantics probe was run, so the edit is not recorded as a proven no-op. The exact
`extended` mutation would add one table / 12 refs with 0 errors; `skip` preserves the
current output.

`Clothes_Variation_Boots`, `EquipmentTrader_Melee_Finesse`, and
`DEN_SecretTunnelCrate` have ordered active lines identical to vanilla and differ only
by comments. Skipping them removes exactly 3 override tables / 12 refs, with 0 errors;
Core is byte-identical and Extended/Dev have no other table edits. The finesse parent’s
vanilla fallback has the same active refs, so the previous custom finesse keep is
unaffected. Artifacts: `build/treasure-review/special-batch-mutations.log`,
`special-skip-*.log`, and `pla-roottemplates/`.

### Shared gold/valuables skip batch (2026-12-27)

The owner chose `skip` for ten Shared winner tables: six gold tables
(`Gold_Meager`, `Gold_Pocket_Poor`, `Gold_Pocket_Modest`, `Gold_Pocket_Normal`,
`Gold_Pocket_Wealthy`, `Gold_Pocket_Opulent`) and four baseline-drift tables
(`ST_Gold_Trader_Part`, `ST_Gold_QuestReward_Part`, `Valuables_MetalBars`,
`Valuables_Generic`). The six gold edits date to `9eac6a5` (`Added more
treasure`); the four drift tables match the initial baseline while current
vanilla moved. `Gold_Meager` merely doubles every weight, leaving its documented
uniform 1–4 distribution unchanged on paper; Poor/Modest also feed the current
`GiveLeaderGold` Lua route. The owner chose to skip all ten, so new
Extended/Dev paks use current-vanilla gold counts, ST_Gold EndLevel 12, and
current-vanilla valuables content. No source block or legacy subtable row was
deleted, and no in-game drop test was run.

Flags + manifest are **2,020 rows = 529 extended / 18 dev / 1,473 skip**, zero
uncurated; **165 decisions remain open** (123 unlisted + 42 earlier extended).
Core's full stage is byte-identical. Extended/Dev remove exactly the ten tables
(**186 → 176**), with zero added tables or common-table edits; the gate is
**1,073 refs / 0 errors / 2 inherited warnings**. Extended audit is **849 =
633 new / 213 overridden / 3 identical**, with the same 7 findings; README was
regenerated at 633 / 213 / 3 and 32 tests pass. Offline paks were built without
installing; extracted Extended/Dev content differs only in `TreasureTable.txt`
(**91,501 → 88,214 bytes**) and the three known binary `.lsf` containers, whose
round-trips are identical. Artifacts: `build/treasure-review/gold-batch-*`,
`gold-skip-*`, and `current-open-queue.tsv`.

### Shoes/boots route reaffirmation (2026-12-27)

The owner reaffirmed eight Shared custom tables as `extended`:
`Clothes_Variation_Shoes_Magic`, `Clothes_Variation_Shoes_Magic_2`,
`Clothes_Variation_Boots_Magic`, `Clothes_Variation_Boots_Magic_2`,
`Clothes_Magic_Shoes_Random`, `Clothes_Magic_Shoes_Random_2`,
`Clothes_Magic_Boots_Random`, and `Clothes_Magic_Boots_Random_2`. All eight rows
were already correct, so this batch has **no flag or manifest diff** and retires
the decisions through this record and the queue accounting.

Skipping only the eight produced five errors in `ST_ClothArmor_Shoes`,
`ST_ClothArmor_Boots`, and `FOR_Village_SleepingBugbear`. The valid 14-table
closure was not chosen: it would reverse the earlier `DisplayCase_Weapons_Melee`
shield-route keep and remove both 50% injections from `FOR_Village_SleepingBugbear`
(ring + shoes). The unapplied closure mutation measured 162 tables / 1,026 refs /
0 errors and audit 835 = 621 / 211 / 3; current content remains 176 tables /
1,073 refs and audit 849 = 633 / 213 / 3.

Strict collect remains **2,020 rows = 529 extended / 18 dev / 1,473 skip**, zero
uncurated, with byte-identical flags + manifest. Queue accounting is **43
resolved / 157 open = 123 unlisted + 34 earlier extended**. All generated trees
and full stages are byte-identical; offline pak listings remain 34 / 42 / 42,
extracted non-LSF content is identical, and all `.lsf` round-trips match. Ring
state remains 37 occurrences / 24 selector parents; clothes remains 26 / 25.
Each shoes/boots item currently has three direct sources (variation table,
`Clothes_Magic_Random`, and `FOR_Random_Clothes_*`); those alternate routes stay
open for holistic review. **32 tests pass**. Artifacts:
`build/treasure-review/shoes-boots-*` and `shoes-keep-*`.

### Clothes alternate/orphan coverage ruling (2026-12-27)

The owner chose **Resolved + task** for 22 tables, with every row retained as
`extended` (no skip/delete authorization):

- Body/cloak 12: `Clothes_Variation_Body_Magic_1/2`,
  `Clothes_Variation_Cloak_Magic_1/2`, `Clothes_Magic_Body_Random_1/2`,
  `Clothes_Magic_Cloak_Random_1/2`, `ST_ClothArmor_Body`, `ST_ClothArmor_Cloak`,
  `EquipmentTrader_BodyArmor_Cloth_Body_Magic`, and
  `EquipmentTrader_BodyArmor_Cloth_Cloak_Magic`.
- Orphan leaf 10: `FOR_Random_Clothes_{Shoes,Boots,Body,Cloak}_1/2`
  (eight tables), `EquipmentTrader_BodyArmor_Cloth_Shoes_Magic`, and
  `EquipmentTrader_BodyArmor_Cloth_Boots_Magic`.

All 60 intended stat-boost wearables are direct entries in live
`Clothes_Magic_Random` (**60 direct items / 26 occurrences / 25 parents / 35
vanilla-root reachers**). `DEN_Weaponsmith_Trade` and
`ST_DEN_Trader_Ranged_Arrows` directly roll that pool at `0,65;1,1` (about 1.5%),
so the owner accepted item coverage as sufficient to retire these review rows.
This is not full route verification: body/cloak/shoes/boots per-slot vendor
wrappers remain unwired, the necklace vendor route is guaranteed `1,1` rather
than low-percent, and ring-only parents `FOR_ThayanCellar_Coffin_First` /
`FOR_Village_SleepingBugbear` lack `T_Clothes_Magic_Random` injections (the
bugbear has a separate shoes-only roll). The pre-PR task in `docs/backlog.md`
requires completing/deciding those routes without duplicate
rolls, preserving tier gating, and verifying actual drops/vendor stock in-game.

Strict collect remains **2,020 rows = 529 extended / 18 dev / 1,473 skip**, zero
uncurated, with byte-identical flags + manifest. Queue accounting is **65
resolved / 135 open = 123 unlisted + 12 earlier extended**. All Core/Extended/Dev
generated stages are byte-identical to the shoes/boots baseline; current content
remains **176 tables / 1,073 refs**, audit **849 = 633 / 213 / 3**, with the same
seven findings. The combined 22-table skip mutation (**154 tables / 989 refs**)
was analysis only and was not applied. The remaining 12 listed rows are the four
necklace variation/random tables, `ST_ClothArmor_Shoes`, `ST_ClothArmor_Boots`,
`ST_ClothArmor_Necklace`, `ST_ClothArmor`,
`EquipmentTrader_BodyArmor_Cloth_Magic`,
`EquipmentTrader_BodyArmor_Cloth_Necklace_Magic`, `FOR_Random_Ring`, and
`Clothes_Magic_Random`; they require separate decisions. Original `review.tsv`
remains SHA256 `600679bb90688ffbc405b039ab7f2f8b6aefb755e0171226dc656bc691710afe`.
Artifacts: `build/treasure-review/clothes-coverage-*`,
`clothes-orphans22-*`, `clothes-route-reachability.log`,
`clothes-parent-coverage.log`, and `vendor-coverage-verification.log`.

### Necklace/ring and unique-chest batch (2026-12-27)

The owner skipped `UND_Tower_RingArcana_Chest` and
`UND_Tower_AmuletDetectThoughts_Chest`, adding the only two flag rows in this
batch. Current-vanilla fallback restores forced `-1` drops instead of the repo's
normal `1,1` rolls. The unique item stats are unchanged; level-1 inheritance and
root chains without positive `LevelOverride` do not prove the old edit was an
in-game no-op. No source block or legacy subtable row was deleted.

The owner reaffirmed six necklace tables, `FOR_Random_Ring`, and
`Clothes_Magic_Random` as `extended` (eight keeps, no flag diff). Each necklace
item retains two direct sources; the six-table vendor chain has four name-based
roots. Its parent roll remains guaranteed `1,1` pending the design task. The ring selector retains
12 items through 24 parents / 34 root reachers but has zero name-based trader
roots. The all-clothes pool retains 60 items through 26 occurrences / 25 parents
/ 35 root reachers, with two trader-like direct parents. Removing the ring
selector alone causes 24 errors; removing the all-clothes pool alone causes 26.
The full ring closure would strand all 12 custom rings and revert WLD plus 23
other parents. Necklace simplification was validated at 170 tables / 1,055 refs
but was not chosen: it reduces direct sources from two to one and name-based
trader-like roots from four to two, and requires a parent source edit. Removing the entire
prior-kept trader parent was also rejected because it reverses the shield keep.

The expanded pre-PR task covers custom-ring trader stock, the necklace's
low-percent vendor roll and DEN duplicate route, and the level-14+ independent
SL7+ 30-item / SL14+ six-necklace subtables (two items per successful parent
roll versus one ring). Ring-only parents lack `T_Clothes_Magic_Random`: Thayan
has no clothes roll; the bugbear has a separate 50% shoes-only roll.

Flags + manifest are **2,022 rows = 529 extended / 18 dev / 1,475 skip**, zero
uncurated. Queue accounting is **75 resolved / 125 open = 121 unlisted + 4
listed extended**. The remaining listed rows are `ST_ClothArmor_Shoes`,
`ST_ClothArmor_Boots`, `ST_ClothArmor`, and
`EquipmentTrader_BodyArmor_Cloth_Magic`. Core is byte-identical; Extended/Dev
remove exactly the two chest overrides (**176 → 174 tables / 1,073 → 1,069
refs**), with every common table byte-identical and packaged `TreasureTable.txt`
**88,214 → 87,801 bytes**. Both gates are **0 errors / 2 inherited warnings**.
Audits: Core **220 new / 0 findings**; Extended **847 = 633 / 211 / 3**; Dev
**865 = 633 / 226 / 6**, with the same seven findings in Extended/Dev. **32
tests pass**. Offline paks retain **34 / 42 / 42 entries**; non-LSF extracted
changes are limited to `TreasureTable.txt`, and all nine `.lsf` round-trips
match. Original `review.tsv` remains SHA256
`600679bb90688ffbc405b039ab7f2f8b6aefb755e0171226dc656bc691710afe`.
Artifacts: `build/treasure-review/neck-ring-*` and `neck-ring-resolved.tsv`.

### Four cloth-armor keeps (2026-12-27)

The owner reaffirmed `ST_ClothArmor_Shoes`, `ST_ClothArmor_Boots`,
`ST_ClothArmor`, and `EquipmentTrader_BodyArmor_Cloth_Magic` as `extended`, with
boundary/vendor behavior explicitly left in the pre-PR task. No flag, manifest,
source, or generated-content diff resulted.

All 23 `ARM_Robe_Body_*` items have `ST_ClothArmor` as their only readable direct
source, even including current-vanilla fallback. Shoes/boots items retain three
direct references, but DisplayCase is a distinct rooted route. Removal-only
mutations produced 2 / 2 / 2 / 1 errors respectively and 6 for all four. Minimum
clean closures are not isolated:

- Shoes or boots: 3 tables including prior-kept DisplayCase; **171 tables / 1,058
  refs**, audit **844 = 631 / 210 / 3**. The entire DisplayCase keep is reversed,
  not only the removed slot.
- `ST_ClothArmor`: 4 tables including DisplayCase and prior-kept
  EquipmentTrader_BodyArmor_Magic; **170 / 1,031**, audit **843 = 631 / 209 / 3**.
  All 23 robes then have zero direct sources.
- Plain-cloth wrapper: 2 tables including that trader parent; **172 / 1,062**,
  audit **845 = 632 / 210 / 3**. Robes retain their direct source and DisplayCase
  route, but the trader-parent route is reverted.
- Combined: 8 tables including both prior parents and two resolved wrappers;
  **166 / 1,025**, audit **839 = 627 / 209 / 3**. Every robe is stranded and two
  prior parent keeps plus two resolved wrappers are reversed. Not chosen.

The design task now records on-paper overlaps: shoes/boots at level 8 and robes at
levels 4, 7, 9, 12, and 22+. `EndLevel` is inclusive per Larian's document; actual
boundary behavior is not in-game proven. Guaranteed vendor rolls and DisplayCase
frequency weights remain design inputs.

Flags + manifest remain **2,022 = 529 extended / 18 dev / 1,475 skip**, zero
uncurated and byte-identical. Queue accounting is **79 resolved / 121 open**, all
unlisted; no earlier-listed rows remain. All generated stages are byte-identical,
so no pak rebuild was needed. Gates remain **174 tables / 1,069 refs / 0 errors /
2 inherited warnings**. Audits remain Core **220 new / 0 findings**, Extended
**847 = 633 / 211 / 3**, Dev **865 = 633 / 226 / 6**, with the same seven findings
in Extended/Dev. **32 tests pass**. Original `review.tsv` remains SHA256
`600679bb90688ffbc405b039ab7f2f8b6aefb755e0171226dc656bc691710afe`.
Artifacts: `build/treasure-review/cloth-four-*` and `cloth-four-resolved.tsv`.

Reference checks are part of the decision, not an afterthought. `ST_ArmorShield` has
two direct referrers and one indirect parent through the custom trader table; skipping
it alone produces 2 staged errors, and removing only the custom trader leaves another
dangling ref. The full route is explicitly `extended`. The five weapon tables are also
explicit `extended`; their vanilla fallback made the skip mutation reference-safe, but
item availability drove the keep decisions. `validate_treasure.py` checks repo ∪ vanilla
names, so use `python3 tools/validate_staged_treasure.py <staged-Public>` for the variant
itself. The post-special-skip Extended baseline was 186 tables / 1,086 references;
after the subsequent curation batches through batch 103, current Extended is
**82 tables / 636 references / 0 variant-only errors / 0 already-vanilla warnings**.
Removing `ST_ArmorShield` in a current-stage copy still produces 2 errors. Removing either supply table produces 0
errors because vanilla Shared provides an identical fallback.

The initial provisional join against `attribution-v1.txt` gave 834
`unique-payload`, 566 baseline-drift, 373 addition-candidate, and 42
edited-own-content rows, plus the 155 skipped XP and 24 ignored subtable rows.
Those numbers prioritized the first review; they did not prove ownership. The
verified pass-1 decision matrix is recorded in `docs/HANDOVER.md`.

Do not use the retained old unpack as an automatic Larian-drift oracle without
establishing its provenance. For example, carry multipliers are `70/90/100` in
that unpack, `7/9/10` in current vanilla, `35/45/50` at the git baseline, and
`125/140/150` in the repo.

### Ring trader stock + live treasure/boundary probes (2026-12-27)

Owner approved `0,65;1,1` (about 1.52%) `T_FOR_Random_Ring` stock in
`LOW_JewelTrader` and `WYR_Danthelon_Trader`, both `extended`. LOW was byte-identical
to current vanilla. Danthelon's whole-table review found only a missing current-vanilla
guaranteed `T_EquipmentTrader_RevivifyScrolls` subtable; the owner explicitly approved
restoring those two lines. Each table's final diff against current vanilla is only the
two ring lines. No necklace or clothes-parent route changed. Danthelon/LOW vendor
wiring/stock remained unverified after observation 023; observation 024 later proved a
separate Arron route (below).

Observation 021 proved own-module loading of new custom treasure tables and explicit
`GenerateTreasure` treasure levels. Observation 022 then proved an existing-vanilla
redefinition with a temporary guaranteed Danthelon roll (85 items, including a unique
blue/Rare +2 Charisma ring). Observation 023 loaded the exact approved build and produced
two valid probable misses with guaranteed non-ring output but no custom ring; this is not
positive low-percent or rate proof. Observation 024 subsequently proved actual vendor
stock for Arron's temporary guaranteed parent route; approved Danthelon/LOW stock remains
untested.
`ST_ClothArmor_Shoes` level 8 produced one green/+1
and one blue/+2 pair; `Clothes_Magic_Random` level 14 produced one SL7+ pool item plus
one SL14+ blue/+2 necklace. Overlapping guaranteed subtables rolled independently in
both tables; the owner kept that multi-item behavior for this PR. Boots and robe
boundaries were not individually probed. The raw-console repeat suppression followed
the inventory recipient in that probe session; fresh recipients/reloads worked and
finder reuse was safe. This is not normal loot semantics (GOTCHAS §14).

Strict collect is deterministic at **2,024 = 531 extended / 18 dev / 1,475 skip**, zero
uncurated or stale. Queue accounting is **80 resolved / 120 open**, all unlisted;
original `review.tsv` SHA256 is unchanged. Core stage is byte-identical. Extended/Dev
change only `TreasureTable.txt`: **174 → 175 tables / 1,069 → 1,075 refs**, adding only
LOW and changing only Danthelon among common tables; the other 173 common tables are
byte-identical. Both gates have **0 errors / 2 inherited warnings**. Audits: Core **220
new / 0 findings**, Extended **848 = 633 / 212 / 3**, Dev **866 = 633 / 227 / 6**, same
seven findings; **32 tests pass**. README regenerated canonically at **633 / 212 / 3**.
Offline paks retain **34 / 42 / 42 entries**, all nine `.lsf` round-trips match, and the
exact pre-probe Core pak was restored; the new ring-trader paks are NOT installed.
Artifacts: `build/treasure-review/ring-trader-final/`, `ring-trader-resolved.tsv`, and
observation 021. This section supersedes the earlier open boundary/probe task status.

### Arron guaranteed vendor probe (observation 024, 2026-12-27)

A separate temporary Extended artifact (794,146 bytes, SHA256 `82aae231…`) emitted a
complete atomic current-vanilla Gustav+GustavDev union of Arron's actual
`DEN_Entrance_Trade` parent without `CanMerge`, plus only `new subtable "1,1"` and
`object category "T_FOR_Random_Ring",1,0,0,0,0,0,0,0`. Danthelon/LOW stayed at approved
`0,65;1,1`. Source was restored byte-for-byte immediately after building. Fresh
re-extraction of both hash-pinned paks proved 42 identical package paths, approved 175
tables vs probe 176 with only `DEN_Entrance_Trade` added, all 175 common tables
byte-identical, and an effective Arron diff of exactly the two probe lines. Non-table
text was identical; three rebuilt LSF binaries differed byte-wise but round-tripped to
identical LSX. Staged refs were 176 tables / 1,100 refs / 0 errors / 2 inherited warnings.

Arron's placed template is `S_DEN_ServantPlight_005`, MapKey
`13db744d-8a48-4131-8801-fd5fc289fdf6`; its DisplayName loca resolves to Arron and its
`TradeTreasures` root is `DEN_Entrance_Trade`. Load gate PASS required the exact hash,
fresh client/server logs, `!chaos_root` 1958, and all **19 active Folder+UUID module
entries** matching the fresh backup. **Do not blindly Enable all:** `ModFixer.pak` is
present but inactive. Recovery is exact known-good modsettings/module-set restoration,
not enabling every pak.

Initial custom Amethyst/Tarnished stock was baseline only. On disposable level-7 save
`Tav - Quicksave 347 - Wilderness`, the owner bought one Revivify scroll and the one
custom Amethyst ring (3→2 and 1→0), saved, took one long rest, saved/reloaded, and
verified every step including purchase persistence. Controls regenerated (Revivify 3,
torches 2). A **new Dark Ring — Rare, Constitution +2, Proficiency in Constitution
Saving Throws, exact custom root description — matched `FOR_Random_Ring_Con_2`**.
The six-variant pool makes the changed ability valid and rules out simple rollback of
the bought Cha ring. Burnished Necklace matched `ARM_Zeth_CHA_Necklace_1`, but no
specific necklace route is attributed.

**Conclusion:** actual post-reset stock proves Arron's live vendor route and temporary
guaranteed parent override. It does not prove initial stock origin, Danthelon/LOW
wiring, approved `0,65;1,1` behavior, or a live rate. Other installed mods remain
outside the offline attribution graph; the full module set matched backup and the exact
custom tooltip is the live identifier. No direct GenerateTreasure call was needed.
After explicit closed/restore confirmation, `RESTORE_OK` returned only Core 753,931
bytes, SHA256 `492da4ba…`, with modsettings `a7fecf7e…`; Extended/Dev are absent and
both match backup byte-for-byte. Evidence: `build/treasure-review/arron-vendor-probe/`
and `docs/disposable-text/024-arron-guaranteed-vendor-probe.log`.

### Arron necklace isolation (observation 025, 2026-12-27)

A separate temporary Extended artifact (794,144 bytes, SHA256 `2e3b1ebc…`) omitted only
packaged `ST_DEN_Trader_Ranged_Arrows`, leaving current-vanilla arrows-only fallback.
Arron's parent and armor/necklace tables were unchanged. Fresh extraction proved 175
approved vs 174 probe tables, all 174 common tables byte-identical, and identical LSF
round-trips; the mod-wins graph had no Arron all-clothes route and reached only the two
necklace emitters. The pak still contained `Clothes_Magic_Random` and 24 other referrers.
Independent artifact/protocol review ended PASS before installation.

The live gate required the exact hash, fresh logs/`!chaos_root` 1958, and all **19 ordered
Folder+UUID entries**. On disposable level-7 save `Wilderness`, the initial
`ARM_Zeth_DEX_Necklace_1` was baseline only. The owner bought that necklace 1→0 and one
Revivify 3→2, then proved both depletions persisted on reload. Exactly one full long rest
regenerated all controls (Revivify 3 / torches 2 / tools 4 / kits 5) and produced a new
**Bronze Pendant — Uncommon, Constitution +1 — matching `ARM_Zeth_CON_Necklace_1`
exactly**, root `15be2ce4-3f2c-4b75-8068-bd13fd69a3d5`. It differed from the depleted
item; no other custom wearable categories appeared. The owner confirmed the command was
`!chaos_root` and no probe/despawn command or combat occurred.

**Conclusion:** the remaining Arron `DEN_Entrance_Trade` → armor → magic-armor →
necklace-wrapper → `ST_ClothArmor_Necklace` chain is live and sufficient at level 7. This
does not prove initial-stock origin, approved-build all-clothes behavior/contribution,
Danthelon/LOW wiring, or a rate. The guaranteed `1,1` design choice and DEN_Weaponsmith
duplicate/all-clothes routes remain open.

The attribution harness now explicitly requires:

- deplete every custom/ambiguous target wearable and prove persistence **before** reset;
- one documented reset with guaranteed control regeneration, not repeated-rest grinding;
- **no selling or undocumented transactions** — sold items re-enter stock and can mimic
  regeneration; log every permitted depletion purchase;
- full name/rarity/boosts/description plus every current-vanilla stat sharing the root
  GUID, resolving effective `using`-chain rarity/boosts; identical/unresolved collisions
  are ambiguous, not positive;
- exact artifact/load witnesses and the full **ordered** module list; preserve the Chaos
  log before each reload because it can be replaced.

After separate closed/restore authorization, `RESTORE_OK` returned only Core 753,931
bytes / `492da4ba…`, modsettings `a7fecf7e…`, Extended/Dev absent, all backup files
byte-identical; an independent Divine listing confirmed Core readable. Evidence:
`build/treasure-review/arron-necklace-probe/` (`owner-results.md`,
`positive-conclusion.txt`, preserved reload logs) and
`docs/disposable-text/025-arron-necklace-isolation-probe.log`.

### Batch 081 — supplies/automaton/book vanilla fallbacks (2026-12-27)

The owner selected **Vanilla (`skip`)** for all six reviewed tables:
`GEN_AutomatonPart`, `GEN_Book_Alchemy`, `Supply_Alcohol_Cheap`, `Supply_Alcohol`,
`Supply_Alcohol_Light`, and `Supplies_Vendor_Fish`. Every one has a current-vanilla
fallback. Only the six winner rows were appended to `variant-review/v3-flags.txt`; no
source blocks, flag rows, or legacy subtable rows were deleted. Exact repo/vanilla
payloads are preserved in `selected-diffs.md`.

Strict collect passed at **2,030 = 531 extended / 18 dev / 1,481 skip**, zero uncurated.
The queue advanced from 80 resolved / 120 open to **86 resolved / 114 open**, all
unlisted changed; original `review.tsv` SHA256 remains
`600679bb90688ffbc405b039ab7f2f8b6aefb755e0171226dc656bc691710afe`.

Fresh same-HEAD pre/post offline builds and staged gates were compared without
installing anything. Core's full stage and package listing are byte-identical.
Extended/Dev atomic tables went **175 → 169** and refs **1,075 → 1,043**: exactly the
six approved removals, no additions, all 32 removed refs accounted for by those blocks,
and all 169 common tables byte-identical. Package listing size changed only
`TreasureTable.txt` (88,721 → 86,132 bytes). Extracted differences were only the three
rebuilt LSF files plus Extended/Dev `TreasureTable.txt`; all nine LSF pairs round-trip
to identical LSX. Both Extended/Dev gates have **0 errors / 2 inherited warnings**.
Audits are Core **220 new / 0 findings**, Extended **842 = 633 new / 206 overridden /
3 identical**, and Dev **860 = 633 / 221 / 6**, with the same seven findings.
`comparison.log` ends `BATCH_081_COMPARISON_OK`. Offline paks are Core 754,059 /
Extended 793,569 / Dev 796,260 bytes; they are **not installed**. Evidence:
`build/treasure-review/batch-081-supplies/`.

### Batch 082 — exploration pools (2026-12-27)

The owner approved one coupled five-table batch:

| Table | Applied decision |
|---|---|
| `Exploration_Minor_DoublingPack` | `skip`; source block untouched; current vanilla restores `T_Exploration_Minor_AdditionalGold` and removes the direct common-alchemy addition. |
| `Exploration_Minor_GuaranteedSinglePack` | `skip`; source block untouched; current vanilla restores `T_Exploration_Minor_Ingredients`. |
| `Exploration_Minor` | Complete current-vanilla block plus only the documented `0,200;1,1` ring/clothes roll; `extended`. Restores drop counts `3,3;4,2;5,1;6,1;7,1` and DoublingPack frequency 3. |
| `Exploration_Major` | Complete current-vanilla block plus only that roll; `extended`. Restores Modest frequency 2, Valuables 3, and `T_Exploration_Major_Ingredients`. |
| `Exploration_Additional` | Keep byte-identical; `extended`. Its only current-vanilla diff is the documented three-line roll. |

The roll comes from owner commits `74e8a8d` and `183551c`. Current vanilla's
`Exploration_Minor_AdditionalGold`, `Exploration_Minor_Ingredients`, and
`Exploration_Major_Ingredients` tables are absent from every repo layer; the approved
decisions stop the old full-table copies from masking those newer routes. Exact blocks and
repo→proposal diffs are in `build/treasure-review/batch-082-exploration/rebase-proposals.md`.

Strict collect passed at **2,035 = 534 extended / 18 dev / 1,483 skip**, zero uncurated.
The queue advanced from 86 resolved / 114 open to **91 resolved / 109 open**, all
unlisted changed; original `review.tsv` SHA256 is unchanged. A temporary clean clone at
`da86aa2` supplied the true pre-build; post used the same HEAD with only the approved
edits. Core stage and package listing are byte-identical. Extended/Dev atomic tables went
**169 → 167** and refs **1,043 → 1,038**: exactly two removals containing 5 refs, two
reference-count-neutral rebases, no additions, and all 165 non-rebased common blocks
(including Additional) byte-identical. Ring reach remains **26 occurrences / 26 parents**
and clothes **26 / 25**. Package listing size changed only
`TreasureTable.txt` (86,132 → 85,706 bytes); all nine LSF pairs round-trip identically.
Gates have **0 errors / 2 inherited warnings**. Audits are Core **220 new / 0 findings**,
Extended **840 = 633 / 204 / 3**, Dev **858 = 633 / 219 / 6**, same seven findings.
`comparison.log` ends `BATCH_082_COMPARISON_OK`; 32 tests pass, source treasure
validation is identical pre/post at 0 errors / 364 warnings, and observation links report
0 problems. Offline paks are Core 754,059 / Extended 793,696 / Dev 796,387 bytes; none is
installed.

**Graph-count safeguard (batch-082 checkpoint):** the ring selector then had **26 direct
parents**, not the 24 recorded before `LOW_JewelTrader` and `WYR_Danthelon_Trader` were
added. The 34/35 root-reacher counts are reproduced only with base-layer (`Gustav` +
`Shared`) vanilla root names. At that checkpoint base-scope roots were 34/35;
four-normal-layer roots were 36/36 because the two trader roots are Dev-layer names.
Batch 082–084 changed none of these sets. See `graph-reach.log`; the earlier 24-parent or
24-error mutation is historical, not a current measurement. Batch 087's later measured
delta is recorded below.

### Batch 083 — goblin corpse keeps (2026-12-27)

The owner kept `GOB_Goblin_Generic_Common` and `GOB_Goblin_Generic_Rare` as `extended`.
Each complete repo block is byte-identical to current vanilla plus exactly:

```txt
new subtable "0,65;1,1"
object category "T_FOR_Random_Ring",5,0,0,0,0,0,0,0
object category "T_Clothes_Magic_Random",4,0,0,0,0,0,0,0
```

Blame attributes those lines to owner commits `74e8a8d` and `183551c`. Their only direct
parent is `GOB_Goblin_Generic` (Common frequency 4, Rare frequency 1) in repo and current
vanilla. No game-data source file changed; only two winner flag rows were appended.
Skip mutations were reference-safe but would reduce ring direct parents 26 → 24 and
clothes parents 25 → 23, so they were not chosen.

Strict collect passed at **2,037 = 536 extended / 18 dev / 1,483 skip**, zero uncurated;
the queue advanced from 91 resolved / 109 open to **93 resolved / 107 open**, all
unlisted changed. A clean clone at `456cc93` supplied the pre-build. Every generated and
full-stage file is byte-identical for Core/Extended/Dev, so **no pak rebuild was needed**.
Core's absent generated directory correctly represents zero emitted files; full stages
contain 8/16/16 files including the three LSX files (the gate separately counts only
stats files). Generator unlisted changed went 109 → 107. Staged counts, gates, and audits
are unchanged: Extended/Dev **167 tables / 1,038 refs / 0 errors / 2 inherited warnings**,
Extended **840 = 633 / 204 / 3**, Dev **858 = 633 / 219 / 6**. Ring/clothes reach remains
26/26 and 26/25. **32 tests pass** and observation links report 0 problems. Evidence:
`build/treasure-review/batch-083-goblin/` (`comparison.log` ends
`BATCH_083_COMPARISON_OK`). Nothing installed.

### Batch 084 — tutorial loot keeps (2026-12-27)

The owner kept all seven tutorial tables as `extended`. Every complete repo block is
byte-identical to current vanilla plus only its documented additions from `74e8a8d`:

| Table | Addition beyond current vanilla |
|---|---|
| `TUT_Imp_Handaxe` | Guaranteed healing potion frequency 4 + `0,5;1,1` ring/clothes frequency 1 each |
| `TUT_Imp_Scimitar` | Guaranteed healing potion frequency 3 + the same roll |
| `TUT_Imp_Crossbow` | Guaranteed healing potion frequency 2 + the same roll |
| `TUT_Imp_Dagger` | Guaranteed healing potion frequency 1 + the same roll |
| `TUT_Mindflayer_Dead` | Guaranteed `1,1` ring frequency 1 / clothes frequency 2 |
| `TUT_Victim_Generic` | `0,2;1,1` ring frequency 1 / clothes frequency 2 |
| `TUT_Chest_Potions` | `0,5;1,1` ring/clothes frequency 1 each |

No game-data source file changed; only seven winner flag rows were appended. Mindflayer's
only text-table parents are `CRA_MindFlayer` and `GOB_DeadMindFlayer`, identical in repo
and vanilla; the other six have no text-table referrers. Every individual skip mutation
and the all-seven mutation were reference-safe, but skipping all seven would reduce ring
direct parents 26 → 19 and clothes parents 25 → 18, so the keeps were chosen.

Strict collect passed at **2,044 = 543 extended / 18 dev / 1,483 skip**, zero uncurated;
the queue advanced from 93 resolved / 107 open to **100 resolved / 100 open**, all
unlisted changed. A clean clone at `1b8a3c3` supplied the pre-build. Every generated and
full-stage file is byte-identical for Core/Extended/Dev, so **no pak rebuild was needed**.
Generator unlisted changed went 107 → 100. Staged counts, gates, audits, and reach are
unchanged: Extended/Dev **167 tables / 1,038 refs / 0 errors / 2 inherited warnings**,
Extended **840 = 633 / 204 / 3**, Dev **858 = 633 / 219 / 6**, ring/clothes 26/26 and
26/25. **32 tests pass** and observation links report 0 problems. Evidence:
`build/treasure-review/batch-084-tutorial/` (`comparison.log` ends
`BATCH_084_COMPARISON_OK`). Nothing installed.

### Batch 085 — guaranteed-drop skips (2026-12-27)

The owner explicitly chose `skip` for all three reviewed tables:

| Table | Exact repo difference from current vanilla | Fallback restores |
|---|---|---|
| `CHA_LooterBackpack` | Missing guaranteed `I_OBJ_Kit_TrapDisarm` subtable | The trap-disarm kit |
| `WLD_CHA_BanditLockpick` | Missing guaranteed `I_OBJ_Kit_TrapDisarm` subtable | The trap-disarm kit |
| `DEN_CapturedGoblin` | `I_DEN_CapturedGoblin_MurderDagger` header `"1,1"` instead of `"-1"` | Forced `-1`, ignoring level restrictions |

None has a text-table referrer in repo or current vanilla. All three shapes date to
`45d9f0a` (version 1.1) with no later edits, so history is inconclusive; the owner's
explicit skip is the decision. No game-data source file changed; only three winner flag
rows were appended. Strict collect passed at **2,047 = 543 extended / 18 dev / 1,486
skip**, zero uncurated; the queue advanced from 100 resolved / 100 open to **103 resolved
/ 97 open**, all unlisted changed.

A temporary clean clone at `5e8db29` supplied the true pre-build. Core listing and full
stage are byte-identical. Extended/Dev tables went **167 → 164** and refs **1,038 →
1,030**: exactly the three removals containing 5 + 2 + 1 refs, no additions, and all 164
common blocks byte-identical. `TreasureTable.txt` is the only package-size change
(**85,706 → 84,990 bytes**); all nine LSF pairs round-trip identically and ring/clothes
reach remains 26/26 and 26/25. Generator unlisted changed went **100 → 97**. Gates have
0 errors / 2 inherited warnings; audits are Core **220 new / 0 findings**, Extended
**837 = 633 / 201 / 3**, Dev **855 = 633 / 216 / 6**, with the same seven findings.
**32 tests pass**, source treasure validation is 0 errors / 364 warnings, and observation
links report 0 problems. Evidence: `build/treasure-review/batch-085-guaranteed-drops/`
(`comparison.log` ends `BATCH_085_COMPARISON_OK`). Nothing installed.

### Batch 086 — Druid treasure skips (2026-12-27)

The owner explicitly chose `skip` for all four Druid treasure tables:

| Table | Repo difference from current vanilla | Fallback restores |
|---|---|---|
| `DEN_DruidTreasure_Potions` | Animal Speaking `1,1 → 3,1`; Greater Healing `1,1 → 2,1`; omits `T_Alchemy_Potion_Supply` | Vanilla counts and the supply-potion roll |
| `DEN_DruidTreasure_Poisons` | Replaces forced `-1` `I_OBJ_SerpentVenom` with normal `1,1` `T_Alchemy_Poison` | Forced SerpentVenom |
| `DEN_DruidTreasure_Scrolls` | Animal Friendship `1,1 → 2,1`; replaces `T_Supply_Scrolls` with `I_OBJ_Scroll_HoldPerson` | Vanilla count and supply-scroll roll |
| `DEN_DruidTreasure_Equipment` | Robe of Summer `-1 → 1,1`; omits `T_Gold_Stash_Normal`; Jade unchanged | Forced Robe of Summer and the gold stash |

None has a text-table parent in repo, current vanilla, or the staged variant; this proves
reference safety, not that the engine never calls the tables. Every line blames to
`45d9f0a` (version 1.1) with no later edits, so history is inconclusive; the owner's
explicit skip is the decision. No game-data source file changed; only four winner flag
rows were appended. Strict collect passed at **2,051 = 543 extended / 18 dev / 1,490
skip**, zero uncurated; the queue advanced from 103 resolved / 97 open to **107 resolved
/ 93 open**, all unlisted changed.

A temporary clean clone at `b0873b7` supplied the true pre-build. Core listing and full
stage are byte-identical. Extended/Dev tables went **164 → 160** and refs **1,030 →
1,020**: exactly the four removals containing 2 + 4 + 2 + 2 refs, no additions, and all
160 common blocks byte-identical. `TreasureTable.txt` is the only package-size change
(**84,990 → 84,021 bytes**); all nine LSF pairs round-trip identically and ring/clothes
reach remains 26/26 and 26/25. Generator unlisted changed went **97 → 93**. Gates have
0 errors / 2 inherited warnings; audits are Core **220 new / 0 findings**, Extended
**833 = 633 / 197 / 3**, Dev **851 = 633 / 212 / 6**, with the same seven findings.
**32 tests pass**, source treasure validation is 0 errors / 364 warnings, and observation
links report 0 problems. Evidence: `build/treasure-review/batch-086-druid-treasure/`
(`comparison.log` ends `BATCH_086_COMPARISON_OK`). Nothing installed.

### Batch 087 — TrueSoul treasure skips (2026-12-27)

The owner explicitly chose full current-vanilla fallback for all three tables, declining
the proposed pure-addition keeps and SeluneStash rebase:

| Table | Repo addition/change removed by fallback | Additional restoration |
|---|---|---|
| `FOR_DeathOfATrueSoul_TrueSoul` | `0,65;1,1` ring/clothes frequency 1 each | None; rest is current vanilla |
| `FOR_DeathOfATrueSoul_Novice` | Guaranteed `1,1` ring frequency 1 + `0,65;1,1` clothes frequency 1 | None; rest is current vanilla |
| `FOR_DeathOfATrueSoul_SeluneStash` | `0,65;1,1` ring frequency 5 / clothes frequency 4 | Forced `-1` `I_MAG_LowHP_IgnoreAttackOfOpportunity_Amulet` |

The additions blame to `8c07e65` / `74e8a8d` / `183551c`; SeluneStash's amulet header
dates to `45d9f0a`. The owner explicitly accepted the reach reduction. None has a
text-table parent in repo, current vanilla, or the staged variant; this proves reference
safety, not that the engine never calls the tables. No game-data source file changed;
only three winner flag rows were appended. Strict collect passed at **2,054 = 543
extended / 18 dev / 1,493 skip**, zero uncurated; the queue advanced from 107 resolved /
97 open to **110 resolved / 90 open**, all unlisted changed.

A temporary clean clone at `29321f5` supplied the true pre-build. Core listing and full
stage are byte-identical. Extended/Dev tables went **160 → 157** and refs **1,020 →
1,004**: exactly the three removals containing 5 + 5 + 6 refs, no additions, and all 157
common blocks byte-identical. Packaged ring reach changed **26/26 → 23/23**, clothes
**26/25 → 23/22**. Independent graph analysis proved the removed set is exactly those
three tables in every scope: ring direct **26 → 23**, base roots **34 → 31**, four-layer
roots **36 → 33**; clothes direct parents **25 → 22**, base roots **35 → 32**, four-layer
roots **36 → 33**. `TreasureTable.txt` is the only package-size change (**84,021 →
82,698 bytes**); all nine LSF pairs round-trip identically. Generator unlisted changed
went **93 → 90**. Gates have 0 errors / 2 inherited warnings; audits are Core **220 new /
0 findings**, Extended **830 = 633 / 194 / 3**, Dev **848 = 633 / 209 / 6**, with the same
seven findings. **32 tests pass**, source treasure validation is 0 errors / 364 warnings,
and observation links report 0 problems. Evidence:
`build/treasure-review/batch-087-true-soul/` (`comparison.log` ends
`BATCH_087_COMPARISON_OK`; `graph-reach.log` ends `GRAPH_REACH_OK`). Nothing installed.

### Batch 088 — Harpy mixed curation (2026-12-27)

The owner approved one skip and two explicit Extended keeps:

| Table | Decision | Effect |
|---|---|---|
| `DEN_Harpy_Corpse` | `skip` | Restores current-vanilla `T_Gold_Meager` instead of `T_Gold_Pocket_Normal` |
| `DEN_Harpy_Nest` | `extended` | Preserves normal `1,1` `I_DEN_HarpyMeal_Nest_Ring_2` and its only active treasure source |
| `DEN_Harpy_HiddenChest` | `extended` | Preserves `0,65;1,1` ring frequency 5 / clothes frequency 4 |

Corpse/Nest's active replacements date to `45d9f0a`; HiddenChest's additions blame to
`74e8a8d` / `183551c`. No game-data source file changed; only three winner flag rows were
appended. Strict collect passed at **2,057 = 545 extended / 18 dev / 1,494 skip**, zero
uncurated; the queue advanced from 110 resolved / 90 open to **113 resolved / 87 open**,
all unlisted changed.

A temporary clean clone at `bed6a7a` supplied the true pre-build. Core listing and full
stage are byte-identical. Extended/Dev tables went **157 → 156** and refs **1,004 →
1,002**: exactly the corpse removal containing 2 refs, no additions, and all 156 common
blocks byte-identical, including both keeps. Ring/clothes reach remains **23/23** and
**23/22**. Independent graph analysis confirmed no direct/base/four-root changes: ring
**23/31/33**, clothes **22/32/33**, with HiddenChest still a direct parent of both
selectors. The new nest-ring stats entry remains packaged with exactly one active
treasure parent, `DEN_Harpy_Nest`; no active old-ring ref was introduced.
`TreasureTable.txt` is the only package-size change (**82,698 → 82,435 bytes**); all nine
LSF pairs round-trip identically. Generator unlisted changed went **90 → 87**. Gates have
0 errors / 2 inherited warnings; audits are Core **220 new / 0 findings**, Extended
**829 = 633 / 193 / 3**, Dev **847 = 633 / 208 / 6**, with the same seven findings.
**32 tests pass**, source treasure validation is 0 errors / 364 warnings, and observation
links report 0 problems. Evidence: `build/treasure-review/batch-088-harpy/`
(`comparison.log` ends `BATCH_088_COMPARISON_OK`; `graph-reach.log` ends
`GRAPH_REACH_OK`). Nothing installed.

### Batch 089 — Myconid reward skips (2026-12-27)

The owner explicitly chose `skip` for both reward tables:

| Table | Exact repo difference | Vanilla fallback |
|---|---|---|
| `UND_MyconidRevenge_QuestReward_Evil` | `I_UND_MyconidAmulet_Evil` header `-1 → 1,1` only | Forced `-1`; same active ref and stats through vanilla |
| `UND_MyconidRevenge_QuestReward_Good` | `I_UND_MyconidAmulet_Good` header `-1 → 1,1` only | Forced `-1`; same active ref and stats through vanilla |

Forced `-1` ignores level restrictions; `1,1` is a normal level-restricted roll. All table
lines date to `45d9f0a` with no later edits, so intent is inconclusive; the owner explicitly
chose skip. Neither table has a text-table parent. No game-data source file changed; only
two winner flag rows were appended. Strict collect passed at **2,059 = 545 extended / 18
dev / 1,496 skip**, zero uncurated; the queue advanced from 113 resolved / 87 open to
**115 resolved / 85 open**, all unlisted changed.

A temporary clean clone at `147cfee` supplied the true pre-build. Core listing and full
stage are byte-identical. Extended/Dev tables went **156 → 154** and refs **1,002 →
1,000**: exactly two one-ref removals, no additions, and all 154 common blocks
byte-identical. Neither removed block contains a `T_` ref, so selector graphs cannot
change; ring/clothes reach remains **23/23** and **23/22**, with direct/base/four-root
counts unchanged at ring **23/31/33** and clothes **22/32/33**. Comparison and
`item-sources.log` prove vanilla fallback preserves each amulet in its corresponding
reward table, restores forced `-1`, and retains its stats definition. `TreasureTable.txt`
is the only package-size change (**82,435 → 82,161 bytes**); all nine LSF pairs round-trip
identically. Generator unlisted changed went **87 → 85**. Gates have 0 errors / 2
inherited warnings; audits are Core **220 new / 0 findings**, Extended **827 = 633 / 191 /
3**, Dev **845 = 633 / 206 / 6**, with the same seven findings. **32 tests pass**, source
treasure validation is 0 errors / 364 warnings, and observation links report 0 problems.
Evidence: `build/treasure-review/batch-089-myconid-rewards/` (`comparison.log` ends
`BATCH_089_COMPARISON_OK`; `item-sources.log` ends `ITEM_SOURCES_OK`). Nothing installed.

### Batch 090 — early forced-roll skips (2026-12-27)

The owner's standing automation instruction was applied conservatively to nine exact
matches of the batch-089 pattern: `DEN_Volo_Adventure`, `GOB_DrowCommander`,
`FOR_BlacksmithsCellar_FineWeapon`, `FOR_IncompleteMasterwork`,
`PLA_ConflictedFlind_EA`, `PLA_Tollhouse_Secret_Chest`,
`PLA_Tavern_SaveFlorrick_QuestReward`, `GOB_King_MagicItems`, and
`GOB_PriestChanber_Chest`. Every active difference is a forced `-1` → normal `1,1`
subtable header; ref multisets and full object-category lines are identical, and no
removed block has an outgoing `T_` ref. All lines blame to `45d9f0a`; this is not treated
as authorship proof. Tables with `T_` refs or any other content/behavior difference were
not auto-skipped.

Strict collect passed at **2,068 = 545 extended / 18 dev / 1,505 skip**, zero uncurated;
the queue advanced from 115 resolved / 85 open to **124 resolved / 76 open**. A clean
clone at `6f6cfcb` supplied the pre-build. Core listing/stage are byte-identical.
Extended/Dev went **154 → 145 tables / 1,000 → 982 refs**, exactly nine removals with 18
refs, no additions, and all 145 common blocks byte-identical. Ring/clothes reach remains
**23/23** and **23/22**. Vanilla fallback preserves all 16 valid item definitions; the
mace and shortbow refs were already dangling in vanilla, so inherited warnings fell from
two to zero without losing a working item. `TreasureTable.txt` changed **82,161 → 80,209
bytes** only; all nine LSF round-trips match. Gates have zero errors; audits are Extended
**818 = 633 / 182 / 3** and Dev **836 = 633 / 197 / 6**, with the same seven findings.
**32 tests pass**. Evidence: `build/treasure-review/batch-090-early-forced/`
(`comparison.log` ends `BATCH_090_COMPARISON_OK`; `item-sources.log` ends
`ITEM_SOURCES_OK`). Nothing installed.

### Batch 091 — UND forced-roll skips (2026-12-27)

The standing automatic policy was applied to eight exact `UND_` matches:
`UND_MushroomHunter_QuestReward`, `UND_MycoVillage_BroodingSovereign_QuestReward`,
`UND_Bulette`, `UND_SeluneOutpost_Paladin_Treasure`, `UND_LoneDuergar_QuestReward`,
`UND_DuergarBlacksmith_Chest`, `UND_KC_AdamantineGolem`, and
`UND_KC_Mimic_BardReward`. Only forced `-1` → normal `1,1` headers differ; refs and full
object-category lines are identical, and no removed block has an outgoing `T_` ref. All
lines blame to `45d9f0a`, without treating that as authorship proof. The 20 header-only
`T_`-ref tables and 48 other content/behavior changes were not auto-skipped.

Strict collect passed at **2,076 = 545 extended / 18 dev / 1,513 skip**, zero uncurated;
the queue advanced from 124 resolved / 76 open to **132 resolved / 68 open**. A clean
clone at `0f2d4d5` supplied the pre-build. Core listing/stage are byte-identical.
Extended/Dev went **145 → 137 tables / 982 → 969 refs**, exactly eight removals with 13
refs, no additions, and all 137 common blocks byte-identical. Ring/clothes reach remains
**23/23** and **23/22**. All 13 valid item definitions survive through identical vanilla
fallback; gates remain zero errors / zero warnings. `TreasureTable.txt` changed
**80,209 → 78,741 bytes** only; all nine LSF round-trips match. Audits are Extended
**810 = 633 / 174 / 3** and Dev **828 = 633 / 189 / 6**, with the same seven findings.
**32 tests pass**. Evidence: `build/treasure-review/batch-091-und-forced/`
(`comparison.log` ends `BATCH_091_COMPARISON_OK`; `item-sources.log` ends
`ITEM_SOURCES_OK`). Nothing installed.

### Batch 092 — early T_-ref forced-roll skips (2026-12-27)

The standing automatic policy was extended only after independent effective-graph proof for nine exact old-import forced-header overrides: `FOR_ShadowheartOM_Skeletons`, `FOR_VillageFightReward`, `FOR_Goblin_OverlookChest`, `HAG_WoodWoad_Chest`, `PLA_Cave_BanditChest`, `FOR_Spiders_ApprenticeSkeleton`, `FOR_Goblin_WarMapStash`, `PLA_Tavern_Chest_Guest`, and `GOB_Minthara_Chest`. Full object-category lines and refs are identical to current vanilla; outgoing `T_` refs are present, so the no-`T_` rule was not relaxed implicitly. Every individual and combined mutation has zero effective packaged+vanilla ancestry losses/gains and identical effective ring/clothes direct/base/four routes. All nine valid item definitions survive fallback. Four packaged-root reductions are exactly skipped tables replaced by vanilla; `graph-reach.log` ends `GRAPH_REACH_OK`.

Strict collect passed at **2,085 = 545 extended / 18 dev / 1,522 skip**, zero uncurated; queue **141 resolved / 59 open**. A clean clone at `0a01d46` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **137 → 128 tables / 969 → 947 refs**, nine removals with 22 refs, no additions, and all 128 common blocks byte-identical. Packaged direct ring/clothes reach remains **23/23** and **23/22**. `TreasureTable.txt` changed **78,741 → 76,556 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **801 = 633 / 165 / 3** and Dev **819 = 633 / 180 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-092-tref-early/` (`BATCH_092_COMPARISON_OK`, `ITEM_SOURCES_OK`, `GRAPH_REACH_OK`). Nothing installed.

### Batch 093 — UND T_-ref forced-roll skips (2026-12-27)

The standing automatic policy was applied to 11 exact old-import `UND_` forced-header overrides only after effective-graph proof: `UND_SeluneOutpost_Treasure`, `UND_PetrifiedDrow_Drow_Commander`, `UND_Tower_SecretCellar_RewardChest`, `UND_DeepGnome_Dead_TreasureNearMyco`, `UND_Duergar_Raft_Chest`, `UND_DrowDisguiseBooster`, `UND_KuoToa_MushroomChest`, `UND_KC_Thrinn`, `UND_KC_TrappedChasmChest`, `UND_KC_GargoyleTrap_Chest`, and `UND_KC_MerregonTreasure`. Full object-category lines and refs are identical to current vanilla. Every individual and combined mutation has zero effective packaged+vanilla ancestry losses/gains and identical effective ring/clothes routes. All 12 valid item definitions survive fallback. Five packaged-root reductions are exactly skipped tables replaced by vanilla; `graph-reach.log` ends `GRAPH_REACH_OK`.

Strict collect passed at **2,096 = 545 extended / 18 dev / 1,533 skip**, zero uncurated; queue **152 resolved / 48 open**. A clean clone at `18f5fa1` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **128 → 117 tables / 947 → 920 refs**, 11 removals with 27 refs, no additions, and all 117 common blocks byte-identical. Packaged direct ring/clothes reach remains **23/23** and **23/22**. `TreasureTable.txt` changed **76,556 → 73,767 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **790 = 633 / 154 / 3** and Dev **808 = 633 / 169 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-093-tref-und/` (`BATCH_093_COMPARISON_OK`, `ITEM_SOURCES_OK`, `GRAPH_REACH_OK`). Nothing installed. No exact forced-header candidates remain; the 48 content/behavior rows require actual-diff review.

### Batch 094 — strict vanilla-subset skips (2026-12-27)

The standing automatic policy was applied to five proper ordered subsets that are unchanged since `45d9f0a` and contain no repo-only object refs: `DEN_Volo_Trade`, `DEN_Thieflings_Pickpocket_Trade`, `PLA_ZhentarimTrader_Common`, `UND_KC_Trader_Utility`, and `UND_KC_Mimic`. `ST_LightArmor` matched the mechanical test but remained excluded as a protected central route. Every individual and combined mutation has zero effective ancestry losses. Nine gains are all supported by current vanilla plus custom-only packaged tables: music instruments, dye remover, Revivify scrolls, and the mimic's gold/empty rolls. Ring/clothes effective routes are unchanged; all 28 existing valid item definitions and both restored dye-remover definitions are preserved. `graph-reach.log` and `item-sources.log` end with their success markers.

Strict collect passed at **2,101 = 545 extended / 18 dev / 1,538 skip**, zero uncurated; queue **157 resolved / 43 open**. A clean clone at `d74b848` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **117 → 112 tables / 920 → 867 refs**, five removals with 53 refs, no additions, and all 112 common blocks byte-identical. `TreasureTable.txt` changed **73,767 → 69,536 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **785 = 633 / 149 / 3** and Dev **803 = 633 / 164 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-094-vanilla-subsets/` (`BATCH_094_COMPARISON_OK`, `ITEM_SOURCES_OK`, `GRAPH_REACH_OK`). Nothing installed. The automatic safe-skip set is now exhausted; 43 mixed, edited-subset, superset, or protected-central rows require an explicit policy.

### Batch 095 — owner diff review keeps six central routes Extended (2026-12-27)

Automatic skipping was paused at the owner's choice. Read-only current-vanilla reports for all 43 then-open rows were extracted to `build/treasure-review/remaining-43/` with per-table and combined group diffs; flags and manifest hashes stayed unchanged during extraction. The owner reviewed the six protected central routes and explicitly kept all six as `extended`: `ST_LightArmor`, `ST_MediumArmor`, `EquipmentTrader_Melee_Magic`, `EquipmentTrader_BodyArmor_Light_Magic`, `EquipmentTrader_BodyArmor_Medium_Magic`, and `EquipmentTrader_BodyArmor_Heavy_Magic`. The diffs respectively remove an `EndLevel "4"`, change Breastplate weight 3 → 2, reduce simple/martial melee rolls from `2,1` to `1,1` while adding a finesse route, and substantially rewrite the three armor traders' level bands/item routes. These decisions record owner intent; labels and blame were not used as authorship proof.

Only six winner flag rows were appended. Strict collect passed at **2,107 = 551 extended / 18 dev / 1,538 skip**, zero uncurated; queue **163 resolved / 37 open**. Every pre/post generated and full-stage file is byte-identical for Core, Extended, and Dev, so no pak rebuild was needed. Unlisted changed went **43 → 37**; Extended/Dev retain **112 tables / 867 refs**, gates remain zero errors/warnings, and audits remain Extended **785 = 633 / 149 / 3**, Dev **803 = 633 / 164 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-095-central-keeps/` (`BATCH_095_COMPARISON_OK`). Nothing installed. The remaining 37 edited-subset, superset, and mixed rows stay paused for owner diff review.

### Batch 096 — owner diff review skips nine post-import vanilla subsets (2026-12-27)

Automatic skipping remained paused for actual-diff review. The owner chose current-vanilla fallback for nine proper ordered subsets with no repo-only object refs: `GLO_Orin`, `CRE_Expeditioner_Trade`, `CRE_GithQuartermistress_Trade`, `CRE_Temple_Buried_Treasure`, `HAV_Thiefling_Trade`, `WYR_SharranInformer_Basic`, `WYR_SharessCaress_Bartender_Trade`, `WYR_FigaroSister_Trader`, and `LOW_FireworksHouse_BaniteClerk02`. Their GustavDev source file is absent from `45d9f0a`, and every target line blames `8c07e65`; this is recorded as post-import file/table history, not authorship proof. Every analyzed diff section is byte-identical to the owner-reviewed report. The restored routes are Orin cloth, music instruments, dye remover, Revivify scrolls, temple gold/gems/utility scrolls, bartender gold, and two special arrows.

Every individual and combined mutation has zero effective ancestry losses. The combined mutation's 30 gains are all current-vanilla-supported; ring/clothes effective routes are unchanged. All 29 existing valid item-ref checks remain defined, and all five restored vanilla-only item refs have shipped definitions. Strict collect passed at **2,116 = 551 extended / 18 dev / 1,547 skip**, zero uncurated; queue **172 resolved / 28 open**. A clean clone at `51d797a` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **112 → 103 tables / 867 → 802 refs**, nine removals with 65 refs, no additions, and all 103 common blocks byte-identical. `TreasureTable.txt` changed **69,536 → 63,885 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **776 = 633 / 140 / 3** and Dev **794 = 633 / 155 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-096-owner-edited-subsets/` (`BATCH_096_COMPARISON_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). Nothing installed. The remaining 28 superset and mixed rows stay paused for owner diff review.

### Batch 097 — owner diff review keeps six repo supersets Extended (2026-12-27)

Automatic skipping remained paused for actual-diff review. The owner explicitly kept six addition-only repo supersets as `extended`: `MagicItems`, `TUT_BackupCambion_Reward`, `ST_DEN_Trader_Ranged_Arrows`, `FOR_SchoolOgre_DeadTiefling`, `FOR_SchoolOgre_Stash_Valuables`, and `FOR_Village_SleepingBugbear`. The reviewed additions are a unique-magic-items roll; medium-combat-leader gold plus Exploration_Major `2,1`; an active `0,65;1,1` all-clothes route despite a stale inactive `0,25`/4% comment; a martial-weapon roll; guaranteed ring plus `0,65;1,1` all-clothes routes; and separate `0,1;1,1` ring and shoes routes. These are owner intent decisions, not classifier or blame inference. The separate butler-hat skip is batch 098.

Only six winner flag rows were appended. Strict collect passed at **2,122 = 557 extended / 18 dev / 1,547 skip**, zero uncurated; queue **178 resolved / 22 open**. Every pre/post generated and full-stage file is byte-identical for Core, Extended, and Dev, so no pak rebuild was needed. Unlisted changed went **28 → 22**; Extended/Dev retain **103 tables / 802 refs**, gates remain zero errors/warnings, and audits remain Extended **776 = 633 / 140 / 3**, Dev **794 = 633 / 155 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-097-superset-keeps/` (`BATCH_097_COMPARISON_OK`). Nothing installed. Batch 098 handles the approved single skip; 21 mixed rows then remain for owner diff review.

### Batch 098 — owner diff review skips the addition-only butler-hat superset (2026-12-27)

The owner chose current-vanilla fallback for `LOW_DevilsFee_Diabolist_Trade_Magic`. The analyzed section is byte-identical to the owner-reviewed report and proves that the only active additions are `new subtable "-1"` and `I_MAG_Hat_Butler`; every vanilla active line is preserved in order. Both independent mutations pass with zero errors/warnings. The effective graph loses only the approved hat item's direct ancestry from this table, with zero other losses and zero gains; ring/clothes routes are unchanged. All six common item refs retain identical vanilla fallback and valid definitions, and the staged validator proves no dangling ref after the intentional hat-route removal.

Strict collect passed at **2,123 = 557 extended / 18 dev / 1,548 skip**, zero uncurated; queue **179 resolved / 21 open**. A clean clone at `61e03a7` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **103 → 102 tables / 802 → 792 refs**, one removal with 10 refs, no additions, and all 102 common blocks byte-identical. `TreasureTable.txt` changed **63,885 → 62,843 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **775 = 633 / 139 / 3** and Dev **793 = 633 / 154 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-098-butler-hat-skip/` (`BATCH_098_COMPARISON_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). Nothing installed. The final 21 mixed-change rows remain paused for owner diff review.

### Batch 099 — owner diff review skips four mixed ring/clothes tables (2026-12-27)

The owner chose current-vanilla fallback for `DEN_BardChest`, `DEN_GoblinHunt_RewardBag`, `FOR_UnfortunateGnome_MillCellarChest`, and `FOR_Spiders_Cocoon`. Exact active-line checks prove only the reviewed header replacements and ring/clothes object additions differ; every analyzed section is byte-identical to the owner-reviewed report. Every individual and combined mutation passes with zero errors/warnings, and actual post edges/nodes/ancestry/metrics exactly match the reviewed repo-to-vanilla delta with zero gain nodes. Combined effective ring direct/base/four routes change **23/39/48 → 19/36/45**, clothes **22/41/51 → 18/38/48**, and packaged roots **24 → 20**. All 11 common item refs retain valid definitions.

Strict collect passed at **2,127 = 557 extended / 18 dev / 1,552 skip**, zero uncurated; queue **183 resolved / 17 open**. A clean clone at `fd35d36` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **102 → 98 tables / 792 → 763 refs**, four removals with 29 refs, no additions, and all 98 common blocks byte-identical. `TreasureTable.txt` changed **62,843 → 60,807 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **771 = 633 / 135 / 3** and Dev **789 = 633 / 150 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-099-mixed-ring-clothes-skips/` (`BATCH_099_COMPARISON_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). Nothing installed. The remaining 17 mixed rows stay paused in three small owner-review sets.

### Batch 100 — owner diff review keeps DEN_Weaponsmith_Trade Extended (2026-12-27)

Automatic skipping remained paused for actual-diff review. The owner explicitly kept `DEN_Weaponsmith_Trade` as `extended`. Its reviewed repo diff changes the Hunting Shortbow and Safeguard Shield headers from forced `-1` to normal `1,1`, removes vanilla's `new subtable "-5"` plus `I_OBJ_Dye_Remover`, and adds an active `new subtable "0,65;1,1"` plus `T_Clothes_Magic_Random`. The adjacent `0,25`/4% text is only an inactive comment. This records owner intent, not classifier or blame inference.

Only one winner flag row was appended; no game-data source file changed. Strict collect passed at **2,128 = 558 extended / 18 dev / 1,552 skip**, zero uncurated; queue **184 resolved / 16 open**. Every pre/post generated and full-stage file is byte-identical for Core, Extended, and Dev, so no pak rebuild or README change was needed. Unlisted changed went **17 → 16** and the generator's listed Extended count went **533 → 534**; Extended/Dev retain **98 tables / 763 refs**, Core remains zero, gates remain zero errors/warnings, and audits remain Extended **771 = 633 / 135 / 3**, Dev **789 = 633 / 150 / 6**, with the same seven findings. **32 tests pass**. Evidence: `build/treasure-review/batch-100-weaponsmith-keep/` (`BATCH_100_COMPARISON_OK`). Nothing installed. Batch 101 applies the five already approved skips; 11 set-C/D rows then remain paused for owner diff review.

### Batch 101 — owner diff review skips five approved mixed tables (2026-12-27)

The owner chose current-vanilla fallback for `FOR_SchoolOgre_Smart_Corpse`, `FOR_ThayanCellar_Coffin_First`, `HAG_MuderousFrog_Pouch`, `GOB_Festivities_Trader_GoblinWeapons`, and `GOB_Festivities_Trader`. Exact active-line checks prove the reviewed header replacements, repo-only removals, and vanilla-only tail restorations; every analyzed section is byte-identical to the owner-reviewed report. Every individual and combined mutation passes with zero errors/warnings, and actual post edges/nodes/ancestry/metrics exactly match the reviewed repo-to-vanilla delta. Combined effective ring direct/base/four routes change **19/36/45 → 18/35/44**, packaged roots **20 → 19**, and packaged direct reach **19/19 → 18/18**; clothes remain **18/38/48**, packaged roots **20**, and packaged direct reach **19/18**. All 21 common item refs retain valid definitions, and both restored vanilla-only item refs have shipped definitions.

Strict collect passed at **2,133 = 558 extended / 18 dev / 1,557 skip**, zero uncurated; queue **189 resolved / 11 open**. A clean clone at `74a2467` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **98 → 93 tables / 763 → 724 refs**, five removals with 39 refs, no additions, and all 93 common blocks byte-identical. `TreasureTable.txt` changed **60,807 → 57,674 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **766 = 633 / 130 / 3** and Dev **784 = 633 / 145 / 6**, with the same seven findings. README regenerated at **633 / 130 / 3**. **32 tests pass**. Evidence: `build/treasure-review/batch-101-owner-approved-skips/` (`BATCH_101_COMPARISON_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). Nothing installed. The remaining 11 set-C/D rows stay paused for explicit owner diff review.

### Batch 102 — owner diff review skips all seven set-C tables (2026-12-27)

The owner chose current-vanilla fallback for `HAV_HarperQuarterMaster`, `WYR_BlacksmithCellar_Grease`, `WYR_Circus_FacePainter`, `WYR_Bridge_Trader_Art`, `LOW_SteepsTrader_Armor`, `LOW_DevilsFee_Diabolist_Trade`, and `LOW_Figaro_Assistant`. Exact active-line checks prove the five single-line replacements and the Steeps/Diabolist vanilla dye-remover tail restorations; every analyzed section is byte-identical to the owner-reviewed report. Every individual and combined mutation passes with zero errors/warnings, and actual post edges/nodes/ancestry/metrics exactly match the reviewed delta. Ring/clothes metrics are unchanged; there are zero ancestry loss nodes and only the expected restored dye-remover gain. All 18 common item refs retain valid definitions, and both restored dye-remover refs have shipped definitions.

Strict collect passed at **2,140 = 558 extended / 18 dev / 1,564 skip**, zero uncurated; queue **196 resolved / 4 open**. A clean clone at `75782ce` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **93 → 86 tables / 724 → 669 refs**, seven removals with 55 refs, no additions, and all 86 common blocks byte-identical. `TreasureTable.txt` changed **57,674 → 53,087 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **759 = 633 / 123 / 3** and Dev **777 = 633 / 138 / 6**, with the same seven findings. README regenerated at **633 / 123 / 3**. **32 tests pass**. Evidence: `build/treasure-review/batch-102-set-c-skips/` (`BATCH_102_COMPARISON_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`). Nothing installed. Only the four set-D rows remain for explicit owner diff review.

### Batch 103 — final four set-D skips close the original review queue (2026-12-27)

The owner chose current-vanilla fallback for `MOO_InfernalTrader_Trade`, `WYR_Circus_KoboldMerchant`, `LOW_Hag`, and `LOW_SteelwatcherTitan_Extra`. Exact sequence opcodes with indices/full lines prove every active change, including the complete six-opcode KoboldMerchant rewrite; every analyzed section is byte-identical to the owner-reviewed report. Every individual and combined mutation passes with zero errors/warnings, and actual post edges/nodes/ancestry/metrics exactly match the reviewed delta. Ring/clothes metrics are unchanged. Item checks cover nine common valid refs, one approved repo-only route removal, and three restored vanilla refs with shipped definitions. Empty-queue handling was tested fail-closed.

Strict collect passed at **2,144 = 558 extended / 18 dev / 1,568 skip**, zero uncurated; queue **200 resolved / 0 open**. A clean clone at `33afcdd` supplied the pre-build. Core listing/stage are byte-identical. Extended/Dev went **86 → 82 tables / 669 → 636 refs**, four removals with 33 refs, no additions, and all 82 common blocks byte-identical. `TreasureTable.txt` changed **53,087 → 50,324 bytes** only; all nine LSF round-trips match. Gates have zero errors/warnings; audits are Extended **755 = 633 / 119 / 3** and Dev **773 = 633 / 134 / 6**, with the same seven findings. README regenerated at **633 / 119 / 3**. **32 tests pass**. Evidence: `build/treasure-review/batch-103-set-d-skips/` (`BATCH_103_COMPARISON_OK`, `GRAPH_REACH_OK`, `ITEM_SOURCES_OK`, `ZERO_QUEUE_COMPARATOR_OK`). Nothing installed. The original queue is closed. The follow-up incremental curation/build gate is now implemented and verified offline: real incremental/strict-collect runs were idempotent, all three offline variant packs preserved batch-103 content, 47 tests pass, and a disposable-clone unlisted-block mutation fails closed by default but was silently packed at pre-fix HEAD `2286dea`. Evidence: `build/gate-check/`. Separate source cleanup remains open.

## Record and apply decisions in small batches

For each reviewed block, make two independent decisions:

1. **Attribution:** keep, drop, or undecided.
2. **Variant, only if kept:** `both` (all three), `core` (Core-only),
   `extended` (Extended+Dev), or `dev` (Dev-only).

A confirmed drop becomes `flag=skip` (ships nowhere; current vanilla wins).
Leave undecided rows at their current flag until reviewed. Do not use
`extended` as a permanent substitute for an attribution decision.

Record decisions in the tracked flags file or in an explicit batch instruction
to the agent, such as “in this file, drop all except these named entries.” Do
not rely on annotations in gitignored diffs. No batch is applied without the
owner identifying its scope and exceptions. If review reaffirms an already-correct
flag (especially `extended`), the row has no diff; record that keep explicitly in
the batch HANDOVER entry so later queue accounting can retire it.

For each applied batch:

1. Snapshot the current tracked decisions with a local commit.
2. Run `python3 tools/variant_review.py incremental` to append any missing winner
   rows, then edit only the reviewed `# winner:` / appended flag lines; do not
   delete source blocks or legacy subtable rows during review.
3. Run `python3 tools/variant_review.py collect --strict` followed by
   `python3 tools/variant_review.py check`; inspect the flags + manifest diff.
4. Build without installing (`tools/pack_mod.sh ... --variant extended --out
   /absolute/path`). The read-only curation gate and pre-pack content audit run
   automatically before packing.
5. Compare old/new pak listings and extracted content; confirm that only the
   reviewed blocks changed. Run `python3 tools/validate_staged_treasure.py <staged-Public>`
   and investigate every new variant-only `T_`/`I_` error. Complete current-vanilla blocks
   remain mandatory for every retained
   entry override; treasure decisions remain whole-table decisions.
6. Install or switch variants only with separate owner authorization, then use
   a fresh Script Extender log as the in-game witness.

Once the kept set is stable, retained changes can be migrated incrementally into
small invented-name files using complete current-vanilla blocks. That migration
is a later step, not a prerequisite for curated flag review; the enforced gate
now protects each incremental migration batch from silently shipping new rows.

## Tool fixtures

```bash
python3 -m unittest discover -s tools -p 'test_*.py'
```

The 20 variant-review fixtures cover decision-file preservation, regeneration and
scope notices, selectors, the `generate` overwrite guard, atomic CRLF/header-only
tables, repeated subtables, preambles, comment-only/set-hidden/absent sections,
target-scoped winner/masked labels, global-vanilla context, generate→collect→
load round-trips, incremental append/idempotence, category drift, read-only
freshness, narrow opt-out behavior, and malformed/duplicate/uncurated/stale
rejection. Six build-gate fixtures cover default generator rejection, curated
success, stale rejection under the opt-out, fake-Divine pack failure before
Divine, explicit review-opt-out packing, and unchanged workspace-only packing.
All **50 repo tests pass**. The audit-content fixtures also prove the narrow
`SharedDev` reference selection and preserve cross-pak/cross-family ambiguity
controls; the two new precedence tests fail pre-fix for the intended reason.
The key new generator/pack fixtures fail against
pre-fix `2286dea` for the intended reasons; a real disposable-clone
`CHAOS_GateMutation` addition was also rejected by the new default check,
generator, and pack but silently generated and packed at that pre-fix HEAD.
Earlier review fixtures failed against pre-change `9a12f8e` for their intended
reasons; real stage mutations separately prove the reference gate fails when
`ST_ArmorShield` is removed.
