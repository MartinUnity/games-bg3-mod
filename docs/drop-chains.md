# Mob & Chest Drop Chains

How items reach the player through drops, and how our custom items plug in.
Companion to `item-chains.md` (vendor side) and `larian_treasuretables_description.md` (Larian's own format reference).

## 1. Two layers: text vs binary

| Layer | Editable? | What lives there |
|---|---|---|
| **Text stats** (repo `<Layer>/Stats/Generated/`, build input only) | Yes, via variant generator + pak | `TreasureTable.txt` (loot pools + probabilities), `Data/Armor.txt` etc. (item definitions); no loose `Data/Public` loading since 2026-12-27 |
| **Binary story/scene data** | No | Which chest in which scene rolls which table, which mob corpse rolls which table, vendor stock assignments, scripted item grants |

Verified: no `Character.txt` entry (vanilla, all layers) contains any `Treasure`/`Inventory`/`Loot`/`Corpse`/`Drop` field, and chest entries (e.g. `DEN_BardChest`) exist **only** in `TreasureTable.txt` — the containers themselves live in binary scene data.

Consequences:
- We **cannot** in text say "this new mob drops X" or "this new chest rolls Y". The encounter→table wiring is fixed by Larian's binary data.
- The **only text lever** is the *content* of existing loot pools: whatever table an encounter/chest/corpse already rolls, we control what can come out of it.
- "Scripted" drops (specific story rewards) and "random low chance pr. encounter" (corpse/chest pools) are both wired in binary; the difference is only whether the rolled table uses `subtable "1,1"` (guaranteed) or a weighted `0,N;1,1` (low chance).

## 2. File format refresher (`TreasureTable.txt`)

```
treasure itemtypes "Common","Uncommon","Rare","Epic","Legendary","Divine","Unique"
new treasuretable "NAME"            // a table; referenced elsewhere as "T_NAME"
new subtable "dropcounts"           // weighted drop-count roll, see §3
StartLevel "7"                      // optional: subtable only active if container level in window
EndLevel "13"
object category "X",F,C,U,R,E,L,D,U // Frequency + 7 rarity-type weights
```

- `object category "T_..."` → roll a *subtable* (nested table). `ST_`-prefixed names are the convention for tables meant to be used only as subtables.
- `object category "I_..."` → drop that item directly (rarity columns unused for concrete items; `Frequency` is the weight).
- Table-level flags exist in the editor (`MinLevelDiff`, `MaxLevelDiff`, `IgnoreLevelDiff`, `UseTreasureGroups`); decompiled files omit them when default.

## 3. `new subtable "x,y"` — drop-count semantics

Non-negative specs are weighted pairs `"<count>,<weight>"`: on a roll the engine picks one pair by weight and drops that many items from the subtable. A negative `"-N"` is the separate forced-drop form documented in `larian_treasuretables_description.md` §DropCount.

| Spec | Meaning |
|---|---|
| `"-1"` | **forced** exactly 1 item, ignoring level restrictions |
| `"1,1"` | normal roll: always 1 item, subject to level restrictions |
| `"2,1"` | normal roll: always 2 items, subject to level restrictions |
| `"0,25;1,1"` | 25/26 = 96.2% nothing, **1/26 ≈ 3.8% one item** |
| `"0,5;1,1"` | 1/6 ≈ 16.7% one item |
| `"0,1;1,1"` | 50% one item |
| `"1,3; 2,1"` | 75% one item, 25% two items |

Anti-streak: the engine tracks consumed drop-counts **per shared subtable** — with `"0,1;1,1"` you cannot miss twice in a row; with `"0,25;1,1"` you can (that's the point of the big weight: truly rare). Reusing one shared subtable across many parent tables balances outcomes globally.

## 4. Probability of a specific item

```
P(item) = P(parent table is rolled)
        × P(drop-count ≥ 1 in the subtable)
        × freq(T_pool or item) / Σ freq of all objects in that subtable
        × 1 / (items in pool)        // or recurse into nested tables
```

Example — a generic goblin corpse, player level ≤ 6:

```
corpse rolls GOB_Goblin_Generic                       (binary-wired, 100%)
 → GOB_Goblin_Generic_Common                          100%
   → subtable "0,65;1,1":  T_FOR_Random_Ring freq 5   1/66 × 5/9
     T_Clothes_Magic_Random freq 4                    1/66 × 4/9
 → Clothes_Magic_Random, subtable SL 1–6: 24 items    1/24
P(one specific tier-1 item, per goblin) ≈ 0.0152 × 0.444 × 0.0417 ≈ 0.00028 (0.03%)
```

## 5. The current injection surface for magic clothes

`Clothes_Magic_Random` is **our table** (not in vanilla). We reach every Larian encounter/chest/corpse by re-emitting their tables (decompile → append one subtable block) and adding `T_Clothes_Magic_Random` to it. Verified pattern, e.g. `GOB_Goblin_Generic_Common`:

```diff
 object category "T_ST_Alchemy_Mushroom_Common",2,0,0,0,0,0,0,0
+new subtable "0,25;1,1"
+object category "T_FOR_Random_Ring",5,0,0,0,0,0,0,0
+object category "T_Clothes_Magic_Random",4,0,0,0,0,0,0,0
```

All 25+ parent tables were injected this way. Grouped by roll chance:

**Guaranteed when the table rolls (`"1,1"`)** — fixed/scripted rewards, tutorial only
- `TUT_Mindflayer_Dead`, `TUT_Monster_Mindflayer` (dead mindflayer always drops magic clothes)

**≈33%** (`"0,2;1,1"`) — `TUT_Victim_Generic` (tutorial)

**≈17%** (`"0,5;1,1"`) — tutorial
- `TUT_Imp_Handaxe`, `TUT_Imp_Dagger`, `TUT_Imp_Scimitar`, `TUT_Imp_Crossbow`, `TUT_Chest_Potions`

**≈1.5%** (`"0,65;1,1"`) — the main "low chance pr. encounter" band. In prepare-2 this was set uniformly across everything outside the tutorial/vendor: was `"0,25;1,1"` ≈ 3.8% (corpses/chests/trader stock), `"1,1"`/`"1,3; 2,1"` 100% (spider cocoon, True Soul rewards), and `"0,1;1,1"` 50% (Act 1 stashes) — lowered so any magic drop feels special
- Corpses: `GOB_Goblin_Generic_Common`, `GOB_Goblin_Generic_Rare` (via `GOB_Goblin_Generic`, also used by `GOB_Goblin_Kid`, `FOR_Village_SleepingBugbear`)
- Chests/stashes: `DEN_BardChest`, `DEN_Entrance_Trade`, `DEN_Weaponsmith_Trade`, `DEN_GoblinHunt_RewardBag`, `DEN_Harpy_HiddenChest`, `FOR_DeathOfATrueSoul_SeluneStash`
- Act 1, from 100%: `FOR_Spiders_Cocoon`, `FOR_DeathOfATrueSoul_TrueSoul`, `FOR_DeathOfATrueSoul_Novice`
- Act 1, from 50%: `FOR_SchoolOgre_Stash_Valuables`, `FOR_UnfortunateGnome_MillCellarChest`, `WLD_CRA_RidgeSecretChest`
- Vendor/trader stock: `DEN_Weaponsmith_Trade` and `ST_DEN_Trader_Ranged_Arrows` (each has a direct `0,65;1,1` roll of `T_Clothes_Magic_Random`, about 1.5%)

**≈0.5%** (`"0,200;1,1"`) — generic exploration pools (these feed the biggest surface: dozens of area chests/ambushes; was 2–3.8%, lowered in prepare-2)
- `Exploration_Minor`, `Exploration_Additional` (Shared layer) — rolled `"1,1"` by `HAG_Swamp_Chest`, `HAG_WoodWoad_Chest`, `PLA_Cave_BanditChest`, `UND_KC_TrappedChasmChest`, `UND_SeluneOutpost_Treasure`, `LOW_Undercity_Ambush_Treasure`, `FOR_Goblin_OverlookChest`, `FOR_VillageFightReward`, ...
- `Exploration_Major` (Shared layer) — same pattern via `HAG_*`, `S_HAV_BuriedChest_02`, `S_TWN_BuriedChest_06`, `S_WYR_BuriedChest_08/09`, `UND_KC_*`, `UND_Tower_SecretCellar_RewardChest`, `GOB_WaterfallChest`, `TUT_BackupCambion_Reward` (`"2,1"`), `Combat_Major`

**Inside `Clothes_Magic_Random`** (Gustav, our table):
- subtable `"1,1"` SL 1–6: 6 Shoes + 6 Boots + 6 Vanity body + 6 Zeth Cloak_1 = 24 tier-1 items
- subtable `"1,1"` SL 7+: 6 Shoes_2 + 6 Boots_2 + 6 Vanity body_2 + 6 Zeth Cloak_2 = 24 tier-2 items

The old per-slot vendor wrappers (`EquipmentTrader_BodyArmor_Cloth_{Cloak,Shoes,Boots,Body}_Magic`) are still unwired, but the owner's 2026-12-27 ruling resolves their review rows as **item-covered** by `Clothes_Magic_Random`, not as approved dead-code deletion. Two trader-like parents already roll that pool at about 1.5%; completing the remaining low-percent trader/parent coverage is explicit pre-PR work. See §10.

## 6. Phase 2 (necklaces) — implemented

Done by editing only `Clothes_Magic_Random`; the entire existing injection surface (corpses, chests, exploration pools, vendor stock) carries the necklaces automatically:

1. The 6 `_1` necklaces appended to the existing SL 7+ subtable → 30-item pool (max spread, chosen over separate subtables).
2. New subtable `"1,1"` SL 14+ with the 6 `_2` necklaces.

Larian's documentation says **all eligible subtables roll independently** (see §3 / Example 3). Observation 021 later confirmed this for `GenerateTreasure` at explicit level 14: one item from the 30-item SL7+ pool plus one guaranteed `_2` necklace. The current structure therefore yields **two items per successful GenerateTreasure parent roll at 14+**; actual binary encounter/vendor parent rolls are not individually verified. Below 14, the `_1` necklaces simply add to the 30-item pool. The owner chose to **keep this multi-item behavior for this PR** (current status in §13).

Probability per goblin corpse (level 7–13): 1/66 × 4/9 × 1/30 ≈ 0.00028 per specific necklace, plus the much larger exploration-pool surface at 0.5–1.5% parent roll.

Caveats:
- Adding items to a shared subtable **dilutes** every existing item in it (1/24 → 1/30). If that matters, use a separate subtable/parent slot instead.
- New *encounter* wiring (a new mob or chest that drops our items) is **not possible in text**; it requires the binary story data we don't edit. (Refined in `spawn-chains.md` §2: the *mob itself* can be created by story-goal text; it is only the loot wiring that stays binary.)

## 7. Ring and direct-injection probe (2026-12-27)

Before curation, all 41 source ring occurrences had exact staged matches. The owner
then skipped Eagle/Gnoll, removing exactly 4 direct Str/Dex occurrences. At that probe
checkpoint, the stage retained **37 ring occurrences**, including **24 distinct
`T_FOR_Random_Ring` parents**, and **26 `T_Clothes_Magic_Random` occurrences in 25
parents**. The `FOR_Random_Ring` selector still carried all 12 level-banded entries (six
SL1–6 and six SL7+ `_2`). Source blocks remain untouched; the flags exclude Eagle/Gnoll.

The only direct external `I_FOR_Random_Ring_*` injection left is
`WLD_CRA_RidgeSecretChest`: guaranteed direct Con at `1,1`, plus the nested ring
and clothes rolls at `0,65;1,1`. The owner chose **Keep whole override**, so it is
now explicitly `extended`; the flag change left every variant's generated output
byte-identical.

History: `4c44333` introduced direct ring edits, `74e8a8d` added the level/random
selector, `75bd7eb` retuned Eagle/Gnoll and removed extra Mindflayer ring rolls,
and `183551c` later lowered the documented bands without touching SharedDev.
Gnoll retained the old `0,25` band; Eagle's band was undocumented. The owner accepted
the cleanup evidence and both are now `skip`. Skipping them removed only their direct
Str/Dex injections, not the broader system above.

For WLD specifically, `4c44333` added guaranteed Con; `8c07e65` replaced direct
Str/Dex with the nested selector but left Con; `74e8a8d` added clothes/weights; and
`183551c` lowered the nested chance while again leaving Con. That repeated retention
made an intentional secret-chest reward plausible. The owner explicitly kept the whole
table, so no source cleanup is pending for WLD. Probe artifact:
`build/treasure-review/ring-probe.log`.

## 8. Shared gold/valuables curation (2026-12-27)

The owner chose `skip` for ten whole-table Shared overrides: `Gold_Meager`,
`Gold_Pocket_Poor`, `Gold_Pocket_Modest`, `Gold_Pocket_Normal`,
`Gold_Pocket_Wealthy`, `Gold_Pocket_Opulent`, `ST_Gold_Trader_Part`,
`ST_Gold_QuestReward_Part`, `Valuables_MetalBars`, and `Valuables_Generic`.
Newly built Extended/Dev paks therefore use current-vanilla fallback content:
the vanilla gold-count distributions (including `GiveLeaderGold`'s Poor/Modest
tables), ST_Gold final-band EndLevel 12 rather than the repo's 20, current-vanilla
bronze/metal-bar bands, and `Valuables_Generic` metalbars weight 2 rather than 3.
This is offline package wiring, not a new in-game drop test.

Core is unchanged. Extended/Dev remove exactly those ten tables (**186 → 176**),
with zero added tables or common-table edits; the staged gate is
**1,073 T_/I_ refs / 0 errors / 2 inherited warnings**. Source blocks and all 24
legacy subtable rows remain in place; the winner flags exclude the tables, and the
legacy rows remain ignored. Ring/clothes tables were not edited. Evidence:
`build/treasure-review/gold-skip-*` and `docs/attribution-workflow.md`.

## 9. Shoes/boots route reaffirmation (2026-12-27)

The owner reaffirmed eight custom Shared tables as `extended`:
`Clothes_Variation_Shoes_Magic`, `Clothes_Variation_Shoes_Magic_2`,
`Clothes_Variation_Boots_Magic`, `Clothes_Variation_Boots_Magic_2`,
`Clothes_Magic_Shoes_Random`, `Clothes_Magic_Shoes_Random_2`,
`Clothes_Magic_Boots_Random`, and `Clothes_Magic_Boots_Random_2`.
All eight flags were already correct, so there is no flag, manifest, source, or
generated-content diff. Skipping only these tables produced five errors in
`ST_ClothArmor_Shoes`, `ST_ClothArmor_Boots`, and `FOR_Village_SleepingBugbear`.
The valid 14-table removal closure was not chosen: it would also revert
`DisplayCase_Weapons_Melee` (previously kept for the shield route) and remove the
bugbear's 50% ring and shoes injections.

Current content therefore remains **176 tables / 1,073 refs / 0 errors / 2
inherited warnings**. Ring state remains **37 occurrences / 24 selector parents**;
`Clothes_Magic_Random` remains **26 occurrences / 25 parents**. Each of the 24
shoes/boots items currently has three direct staged sources: its variation table,
`Clothes_Magic_Random`, and the corresponding `FOR_Random_Clothes_*` table. The
eight `FOR_Random_Clothes_*` pools are resolved as covered in §10;
`ST_ClothArmor_Shoes` / `ST_ClothArmor_Boots` and other dependent routes remain
separate open rows. Evidence: `build/treasure-review/shoes-boots-*` and
`shoes-keep-*`.

## 10. Clothes alternate-route coverage ruling (2026-12-27)

The owner chose **Resolved + task** for the 12 body/cloak tables and ten orphan-leaf
tables. All 22 remain `extended`; no source block, flag row, or legacy subtable row
was deleted. The ruling retires their review rows because all 60 stat-boost
wearables are direct entries in `Clothes_Magic_Random`, not because every intended
route is already wired or in-game verified.

Current evidence: `Clothes_Magic_Random` has **60 direct items / 26 occurrences /
25 parents / 35 vanilla-root reachers**. Its 25 parents intersect the ring
selector's 24 parents in 22 tables. `DEN_Weaponsmith_Trade` and
`ST_DEN_Trader_Ranged_Arrows` are clothes-only direct parents and both use
`0,65;1,1` (about 1.5%). The remaining pre-PR work is explicit: unwired
body/cloak/shoes/boots vendor wrappers, the necklace vendor's guaranteed `1,1`
instead of a low-percent roll, and no `T_Clothes_Magic_Random` injection in
ring-only parent `FOR_Village_SleepingBugbear` (it has a separate shoes-only roll).
Batch 101 restored `FOR_ThayanCellar_Coffin_First` to vanilla, intentionally removing
its former custom ring route. Use the canonical
all-clothes pool and ring model, avoid duplicate rolls, preserve tier level gating,
and verify actual drops/vendor stock in-game before PR.

Flags + manifest remain **2,020 = 529 extended / 18 dev / 1,473 skip**, zero
uncurated and byte-identical. Queue accounting is **65 resolved / 135 open = 123
unlisted changed + 12 listed extended**. All generated Core/Extended/Dev stages
are byte-identical to the prior baseline; content remains **176 tables / 1,073
refs / 0 errors / 2 inherited warnings**. Necklace and ring selector decisions are
separate; the combined 22-table removal mutation was not applied. Evidence:
`build/treasure-review/clothes-coverage-*`, `clothes-orphans22-*`,
`clothes-parent-coverage.log`, and `vendor-coverage-verification.log`.

## 11. Necklace/ring ruling and unique-chest skips (2026-12-27)

The owner skipped `UND_Tower_RingArcana_Chest` and
`UND_Tower_AmuletDetectThoughts_Chest`, restoring current-vanilla forced `-1`
drops rather than the repo's normal `1,1` rolls. The unique item stats are
unchanged and no source block was deleted. Their level-1 stats/root chains have
no positive `LevelOverride`, but no in-game probe proves the former edit was a
no-op. Extended/Dev remove exactly these two overrides: **176 → 174 tables /
1,073 → 1,069 refs**, with every common table byte-identical and packaged
`TreasureTable.txt` **88,214 → 87,801 bytes**. Both gates are **0 errors / 2
inherited warnings**.

The owner reaffirmed six custom necklace vendor tables, `FOR_Random_Ring`, and
`Clothes_Magic_Random` as `extended` (eight keeps, no flag diff). Each necklace
item retains two direct sources; the six-table vendor chain has four name-based
roots; the parent roll remains guaranteed `1,1` for now. `FOR_Random_Ring` retains all
12 custom rings through 24 parents / 34 root reachers; removing it alone causes
24 errors, and its full closure would strand every custom ring and revert WLD.
`Clothes_Magic_Random` retains all 60 wearables through 26 occurrences / 25
parents; removing it alone causes 26 errors.

The expanded pre-PR task now covers custom-ring trader stock (currently zero
name-based trader-like ring roots), the necklace's guaranteed vendor roll and
DEN's duplicate route, and the level-14+ all-clothes double roll (independent
SL7+ 30-item and SL14+ six-necklace subtables versus the ring selector's one
eligible band). Ring-only parents lack `T_Clothes_Magic_Random`: Thayan has no
clothes roll; the bugbear has a separate 50% shoes-only roll. Shared parent
subtables may be weighted alternatives rather than independent rolls.

Flags + manifest are **2,022 = 529 extended / 18 dev / 1,475 skip**, zero
uncurated. Queue accounting is **75 resolved / 125 open = 121 unlisted changed +
4 listed extended**. Audits: Core **220 new / 0 findings**; Extended **847 =
633 / 211 / 3**; Dev **865 = 633 / 226 / 6**, with the same seven findings in
Extended/Dev. **32 tests pass**. Offline paks retain **34 / 42 / 42 entries**;
non-LSF extracted changes are limited to `TreasureTable.txt`, and all nine
`.lsf` round-trips match. Evidence: `build/treasure-review/neck-ring-*`.

## 12. Four cloth-armor routes reaffirmed (2026-12-27)

The owner kept `ST_ClothArmor_Shoes`, `ST_ClothArmor_Boots`, `ST_ClothArmor`, and
`EquipmentTrader_BodyArmor_Cloth_Magic` as `extended`, with no flag, manifest,
source, or generated-content diff. All 23 `ARM_Robe_Body_*` items have
`ST_ClothArmor` as their only readable direct source, even including vanilla
fallback. Shoes/boots items retain three direct references, but DisplayCase is a
distinct rooted route in the staged graph, not redundant text.

Removal-only mutations produced 2 / 2 / 2 / 1 errors respectively and 6 errors for
all four. The minimum clean closures require prior-kept parents: shoes or boots
each need a 3-table closure including DisplayCase; `ST_ClothArmor` needs four tables
including DisplayCase and EquipmentTrader_BodyArmor_Magic and strands all 23 robes;
the plain-cloth wrapper needs two tables including that trader parent. The combined
8-table closure is reference-clean at **166 tables / 1,025 refs**, audit **839 =
627 / 209 / 3**, but strands every robe and reverses two prior parent keeps plus
two resolved wrappers. It was not chosen.

The pre-PR design task now includes on-paper band overlaps: shoes/boots at level 8
and robes at levels 4, 7, 9, 12, and 22+. `EndLevel` is inclusive per Larian's
document; actual boundary behavior is not in-game proven. Guaranteed vendor rolls
and DisplayCase frequency weights remain design inputs.

Flags + manifest remain **2,022 = 529 extended / 18 dev / 1,475 skip**, zero
uncurated and byte-identical. Queue accounting is **79 resolved / 121 open**, all
unlisted; no earlier-listed rows remain. All generated stages are byte-identical,
so no pak rebuild was needed. Gates remain **174 tables / 1,069 refs / 0 errors /
2 inherited warnings**; audits and **32 tests** are unchanged. Evidence:
`build/treasure-review/cloth-four-*`. Current boundary/probe status is in §13.

## 13. Ring trader stock and live boundary probes (2026-12-27)

Owner approved `0,65;1,1` (about 1.52%) `T_FOR_Random_Ring` stock in
`LOW_JewelTrader` and `WYR_Danthelon_Trader`, both `extended`. LOW was byte-identical
to current vanilla. Danthelon's whole-table review found only a missing current-vanilla
guaranteed `T_EquipmentTrader_RevivifyScrolls` subtable; the owner explicitly approved
restoring those two lines. The final diff of EACH table against current vanilla is only:

```txt
new subtable "0,65;1,1"
object category "T_FOR_Random_Ring",1,0,0,0,0,0,0,0
```

This is a table-roll chance followed by the existing one-ring level selector, not a
proven vendor-restock probability. No necklace or clothes-parent route changed. These
two traders' vendor wiring/stock remained unverified after observation 023; observation
024 later proved a separate Arron route (below), not Danthelon/LOW or the approved rate.

Observation 021 used a separately authorized Extended pak and raw client console.
Custom `FOR_Random_Ring` generated a real +1 Strength ring, proving own-module loading
of new custom treasure tables after relocation. Observation 022 subsequently proved an
existing-vanilla redefinition with a temporary guaranteed Danthelon roll: 85 items,
including a unique blue/Rare +2 Charisma ring. Observation 023 then loaded the exact
approved build: Danthelon produced 85 items including 3 trap-disarm kits but no ring;
after a clean reload, LOW produced normal gold/gems/jewels only. Both had guaranteed
non-ring output and are **valid probable misses**, not positive low-percent or rate proof.
Vendor phase was not performed; actual vendor stock remains untested. Argument 3 of
`Osi.GenerateTreasure` set the treasure level independently of the level-7 characters. Repeated raw calls were
suppressed per inventory recipient in this probe session; fresh recipients or clean
reloads worked, and finder reuse was safe. This harness behavior is not normal loot
semantics (GOTCHAS §14).

Observation 024 then proved **actual vendor stock** with a separate temporary guaranteed
Arron probe. Arron's placed template uses `DEN_Entrance_Trade`; the probe emitted a
complete atomic current-vanilla union of that parent plus only a guaranteed
`T_FOR_Random_Ring` roll. Initial custom stock was baseline only. On a disposable
level-7 save, the owner bought one Revivify scroll and the one custom Amethyst ring
(3→2 and 1→0), saved, took one long rest, saved/reloaded, and verified purchase
persistence. Controls regenerated (Revivify 3, torches 2), and a **new Dark Ring —
Rare, Constitution +2, Proficiency in Constitution Saving Throws — matched
`FOR_Random_Ring_Con_2` exactly**. The six-variant pool makes the changed ability valid
and rules out simple rollback of the bought Cha ring. This proves Arron's live vendor
route and temporary parent override, not initial stock origin, Danthelon/LOW wiring,
approved `0,65;1,1` behavior, or a rate. Burnished Necklace also matched
`ARM_Zeth_CHA_Necklace_1`, but no specific necklace route is attributed. No direct
GenerateTreasure call was needed; exact Core was restored afterward. Evidence:
`build/treasure-review/arron-vendor-probe/` and observation 024.

Boundary results:

- `ST_ClothArmor_Shoes`: explicit level 5 control produced one green/+1 pair; level 8
  produced **two** pairs, green/+1 and blue/+2.
- `Clothes_Magic_Random`: explicit level 13 produced one green/+1 Charisma necklace;
  level 14 produced **two** blue/+2 items, a Wisdom necklace and Constitution clothes.

Overlapping guaranteed subtables therefore rolled independently in both tables. The
owner chose **KEEP this multi-item behavior for this PR**; no band edits were made.
Boots level 8 and `ST_ClothArmor` levels 4/7/9/12/22+ were not individually probed.
Actual binary encounter drops and other vendor routes remain unverified; Arron's
vendor route is proven by observation 024.

Current state after batch 103: flags + manifest **2,144 = 558 extended / 18 dev /
1,568 skip**, zero uncurated or stale; queue **200 resolved / 0 open**.
Core stage and package listing are byte-identical. The earlier ring-trader batch changed
Extended/Dev only `TreasureTable.txt`: **174 → 175 tables / 1,069 → 1,075 refs**, adding
only LOW and changing only Danthelon among common tables; the other 173 common tables
were byte-identical. Batch 081 then skipped six supplies/automaton/book overrides:
**175 → 169 tables / 1,075 → 1,043 refs**, exactly the six approved removals and their
32 refs, no additions, and all 169 common tables byte-identical. Batch 082 skipped two
minor exploration packs, rebased Minor/Major to complete current vanilla plus only the
documented ring/clothes roll, and kept Additional byte-identical: **169 → 167 tables /
1,043 → 1,038 refs**. The removals contain 5 refs, both rebases are reference-count
neutral, all 165 non-rebased common blocks (including Additional) are byte-identical,
and ring/clothes reach remains 26/26 and 26/25. Batch 083 then explicitly kept both
`GOB_Goblin_Generic_Common` / `GOB_Goblin_Generic_Rare` as `extended`; every generated
and full-stage file was byte-identical, so no pak rebuild was needed and reach did not
change. Batch 084 likewise kept all seven tutorial loot overrides as `extended` with
byte-identical generated and full-stage trees, so it also required no pak rebuild. Batch
085 then skipped `CHA_LooterBackpack`, `WLD_CHA_BanditLockpick`, and
`DEN_CapturedGoblin`: **167 → 164 tables / 1,038 → 1,030 refs**, exactly the three
approved removals containing 5 + 2 + 1 refs, no additions, and all 164 common blocks
byte-identical. Ring/clothes reach remains 26/26 and 26/25, and `TreasureTable.txt` is
the only package-size change (**85,706 → 84,990 bytes**). Core listing/stage are
byte-identical. Batch 086 then skipped all four `DEN_DruidTreasure_*` tables:
**164 → 160 tables / 1,030 → 1,020 refs**, exactly the four approved removals containing
2 + 4 + 2 + 2 refs, no additions, and all 160 common blocks byte-identical. Ring/clothes
reach remains 26/26 and 26/25, and `TreasureTable.txt` is the only package-size change
(**84,990 → 84,021 bytes**). Batch 087 then skipped all three
`FOR_DeathOfATrueSoul_*` tables: **160 → 157 tables / 1,020 → 1,004 refs**, exactly the
three approved removals containing 5 + 5 + 6 refs, no additions, and all 157 common
blocks byte-identical. The owner accepted ring reach **26/26 → 23/23** and clothes
**26/25 → 23/22**; independent graph analysis measured ring direct/base/four roots
**26/34/36 → 23/31/33** and clothes direct-parents/base/four roots **25/35/36 →
22/32/33**. `TreasureTable.txt` is again the only package-size change (**84,021 →
82,698 bytes**). Batch 088 then skipped only `DEN_Harpy_Corpse` and kept `DEN_Harpy_Nest`
plus `DEN_Harpy_HiddenChest` Extended: **157 → 156 tables / 1,004 → 1,002 refs**, exactly
the corpse removal containing 2 refs, no additions, and all 156 common blocks
byte-identical, including both keeps. Ring/clothes reach remains **23/23** and **23/22**;
independent graph analysis confirmed ring direct/base/four roots **23/31/33** and clothes
**22/32/33** unchanged, with HiddenChest still a direct parent of both. The new nest-ring
stats entry and its only active `DEN_Harpy_Nest` treasure parent remain packaged.
`TreasureTable.txt` is the only package-size change (**82,698 → 82,435 bytes**). Core
listing/stage are byte-identical. Batch 089 then skipped both
`UND_MyconidRevenge_QuestReward_*` tables: **156 → 154 tables / 1,002 → 1,000 refs**,
exactly two one-ref removals, no additions, and all 154 common blocks byte-identical.
Neither removed block contains a `T_` ref, so selector graphs cannot change; ring/clothes
reach remains **23/23** and **23/22**, with direct/base/four-root counts unchanged at ring
**23/31/33** and clothes **22/32/33**. Vanilla fallback restores both forced `-1` amulet
rolls and preserves their active refs and stats definitions. `TreasureTable.txt` is the
only package-size change (**82,435 → 82,161 bytes**). All pre/post Extended/Dev gates have
**0 errors / 2 inherited warnings**. Audits: Core **220 new / 0 findings**, Extended
**827 = 633 / 191 / 3**, Dev **845 = 633 / 206 / 6**, same seven findings; **32 tests
pass**. README is **633 / 191 / 3**. Offline paks retain **34
/ 42 / 42 entries**, and all nine `.lsf` round-trips match. The profile was restored to
the exact pre-probe Core pak; the ring-trader, batch-081, and batch-082 paks are NOT
installed; the batch-085–094, batch-096, batch-098, batch-099, batch-101, batch-102, and batch-103 paks are also NOT installed. Evidence: `build/treasure-review/ring-trader-final/`,
`build/treasure-review/ring-approved-vendor-verification/phase1/`,
`build/treasure-review/arron-vendor-probe/`,
`build/treasure-review/arron-necklace-probe/`,
`build/treasure-review/batch-081-supplies/`,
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
`build/treasure-review/batch-095-central-keeps/`, `build/treasure-review/batch-096-owner-edited-subsets/`,
`build/treasure-review/batch-097-superset-keeps/`, `build/treasure-review/batch-098-butler-hat-skip/`, `build/treasure-review/batch-099-mixed-ring-clothes-skips/`, `build/treasure-review/batch-100-weaponsmith-keep/`, `build/treasure-review/batch-101-owner-approved-skips/`, `build/treasure-review/batch-102-set-c-skips/`, `build/treasure-review/batch-103-set-d-skips/`,
`build/treasure-review/remaining-43/`, and observations 021–025. Observation
022's existing-vanilla override proof used a temporary guaranteed probe; observation
023's approved-build smoke test produced two valid probable misses and no positive ring
witness; observation 024 proved a temporary guaranteed Arron parent route; observation
025 proved only the remaining necklace chain's sufficiency at level 7. The exact Core
profile was restored after each probe. Logs:
`docs/disposable-text/022-guaranteed-danthelon-override-probe.log`,
`docs/disposable-text/023-approved-low-percent-ring-trader-smoke-test.log`,
`docs/disposable-text/024-arron-guaranteed-vendor-probe.log`, and
`docs/disposable-text/025-arron-necklace-isolation-probe.log`. Batch 090 then automatically skipped nine exact early-Gustav forced-header matches:
**154 → 145 tables / 1,000 → 982 refs**, exactly nine removals containing 18 refs, no
additions, and all 145 common blocks byte-identical. No removed block has an outgoing
`T_` ref; ring/clothes reach remains **23/23** and **23/22**, with direct/base/four-root
counts unchanged at ring **23/31/33** and clothes **22/32/33**. Identical vanilla table
fallback preserves all 16 valid item definitions; the mace and shortbow refs were already
dangling in vanilla, so warnings fall **2 → 0** without losing a working item.
`TreasureTable.txt` is the only package-size change (**82,161 → 80,209 bytes**). Gates
have zero errors; audits are Core **220 new / 0 findings**, Extended **818 = 633 / 182 /
3**, Dev **836 = 633 / 197 / 6**, with the same seven findings; **32 tests pass**. README
is **633 / 182 / 3**. Offline paks retain **34 / 42 / 42 entries**, and all nine LSF
round-trips match. Nothing was installed. Batch 091 then automatically skipped the remaining eight exact `UND_` forced-header
matches: **145 → 137 tables / 982 → 969 refs**, exactly eight removals containing 13
refs, no additions, and all 137 common blocks byte-identical. No removed block has an
outgoing `T_` ref; ring/clothes reach remains **23/23** and **23/22**, with graph counts
unchanged. All 13 valid item definitions survive through identical vanilla fallback;
gates remain zero errors / zero warnings. `TreasureTable.txt` is the only package-size
change (**80,209 → 78,741 bytes**). Audits are Core **220 new / 0 findings**, Extended
**810 = 633 / 174 / 3**, Dev **828 = 633 / 189 / 6**, with the same seven findings;
**32 tests pass**. README is **633 / 174 / 3**. Offline paks retain **34 / 42 / 42
entries**, and all nine LSF round-trips match. Nothing was installed.
Batch 092 then skipped nine early `T_`-ref exact forced-header matches after effective-graph proof: **137 → 128 tables / 969 → 947 refs**, nine removals with 22 refs, no additions, and all 128 common blocks byte-identical. Every individual and combined mutation has zero effective ancestry losses/gains and identical effective ring/clothes routes; all nine valid item definitions survive vanilla fallback. Packaged direct reach remains **23/23** and **23/22**; four packaged-root reductions are exactly skipped tables replaced by vanilla. `TreasureTable.txt` changed **78,741 → 76,556 bytes** only. Gates have zero errors/warnings; audits are Extended **801 = 633 / 165 / 3**, Dev **819 = 633 / 180 / 6**, with the same seven findings. README is **633 / 165 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 093 then skipped the remaining 11 `UND_` `T_`-ref exact forced-header matches after effective-graph proof: **128 → 117 tables / 947 → 920 refs**, 11 removals with 27 refs, no additions, and all 117 common blocks byte-identical. Every individual and combined mutation has zero effective ancestry losses/gains and identical effective ring/clothes routes; all 12 valid item definitions survive vanilla fallback. Packaged direct reach remains **23/23** and **23/22**; five packaged-root reductions are exactly skipped tables replaced by vanilla. `TreasureTable.txt` changed **76,556 → 73,767 bytes** only. Gates have zero errors/warnings; audits are Extended **790 = 633 / 154 / 3**, Dev **808 = 633 / 169 / 6**, with the same seven findings. README is **633 / 154 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 094 then skipped five unchanged-old-import strict vanilla subsets: **117 → 112 tables / 920 → 867 refs**, five removals with 53 refs, no additions, and all 112 common blocks byte-identical. Every mutation has zero effective ancestry losses; nine gains are all current-vanilla-supported (music, dye remover, Revivify, and mimic gold/empty). Ring/clothes effective routes are unchanged, and all 28 existing valid item definitions plus both restored dye-remover definitions are preserved. `TreasureTable.txt` changed **73,767 → 69,536 bytes** only. Gates have zero errors/warnings; audits are Extended **785 = 633 / 149 / 3**, Dev **803 = 633 / 164 / 6**, with the same seven findings. README is **633 / 149 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 095 then explicitly kept six central Shared routes as `extended` after owner diff review: every generated and full-stage file stayed byte-identical for all variants, unlisted changed went **43 → 37**, Extended/Dev retained **112 tables / 867 refs**, and no pak rebuild was needed. Automatic skipping remained paused for owner review. Batch 096 then skipped nine owner-reviewed post-import vanilla subsets: **112 → 103 tables / 867 → 802 refs**, nine removals with 65 refs, no additions, and all 103 common blocks byte-identical. Every mutation has zero effective ancestry losses; the combined 30 gains are all current-vanilla-supported. Ring/clothes routes are unchanged; all 29 existing valid item-ref checks and all five restored item refs have shipped definitions. `TreasureTable.txt` changed **69,536 → 63,885 bytes** only. Gates have zero errors/warnings; audits are Extended **776 = 633 / 140 / 3**, Dev **794 = 633 / 155 / 6**, with the same seven findings. README is **633 / 140 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 097 then explicitly kept six addition-only repo supersets as `extended` after owner diff review: every generated and full-stage file stayed byte-identical for all variants, unlisted changed went **28 → 22**, Extended/Dev retained **103 tables / 802 refs**, and no pak rebuild was needed. Batch 098 then skipped the owner-approved addition-only butler-hat superset: **103 → 102 tables / 802 → 792 refs**, one removal with 10 refs, no additions, and all 102 common blocks byte-identical. Only the explicit hat ancestry was lost; there were zero other losses/gains and ring/clothes routes were unchanged. All six common item refs retain vanilla fallback and valid definitions, and no staged dangling ref remains. `TreasureTable.txt` changed **63,885 → 62,843 bytes** only. Gates have zero errors/warnings; audits are Extended **775 = 633 / 139 / 3**, Dev **793 = 633 / 154 / 6**, with the same seven findings. README is **633 / 139 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 099 then skipped four mixed ring/clothes tables: **102 → 98 tables / 792 → 763 refs**, four removals with 29 refs, no additions, and all 98 common blocks byte-identical. Actual post edges/nodes/ancestry/metrics exactly match the reviewed vanilla delta with zero gain nodes. Combined effective ring direct/base/four routes change **23/39/48 → 19/36/45**, clothes **22/41/51 → 18/38/48**, and packaged roots **24 → 20**. All 11 common item refs retain valid definitions. `TreasureTable.txt` changed **62,843 → 60,807 bytes** only. Gates have zero errors/warnings; audits are Extended **771 = 633 / 135 / 3**, Dev **789 = 633 / 150 / 6**, with the same seven findings. README is **633 / 135 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 100 then explicitly kept `DEN_Weaponsmith_Trade` as `extended`: the Hunting Shortbow and Safeguard Shield forced `-1` headers become normal `1,1`, vanilla's `-5` dye-remover roll is removed, and an active `0,65;1,1` `T_Clothes_Magic_Random` route is added; the adjacent `0,25`/4% text is an inactive comment. Every generated and full-stage file stayed byte-identical for all variants, unlisted changed went **17 → 16**, Extended/Dev retained **98 tables / 763 refs**, audits stayed Extended **771 = 633 / 135 / 3** and Dev **789 = 633 / 150 / 6**, and no pak rebuild was needed. Nothing was installed. Batch 101 then skipped five owner-approved mixed tables: **98 → 93 tables / 763 → 724 refs**, five removals with 39 refs, no additions, and all 93 common blocks byte-identical. Exact active-line checks prove the SchoolOgre headband/medium-armor, Thayan gold/ring, MuderousFrog scroll/gems, GoblinWeapons boots/dye-remover, and Festivities music/DoomHammer repo-to-vanilla transformations. Every individual and combined mutation passes with zero errors/warnings; actual post edges/nodes/ancestry/metrics exactly match the reviewed delta. Combined effective ring direct/base/four routes change **19/36/45 → 18/35/44**, packaged roots **20 → 19**, and packaged direct reach **19/19 → 18/18**; clothes remain **18/38/48**, packaged roots **20**, and packaged direct reach **19/18**. All 21 common item refs retain valid definitions, and both restored vanilla-only item refs have shipped definitions. `TreasureTable.txt` changed **60,807 → 57,674 bytes** only. Gates have zero errors/warnings; audits are Extended **766 = 633 / 130 / 3**, Dev **784 = 633 / 145 / 6**, with the same seven findings. README is **633 / 130 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 102 then skipped all seven owner-approved set-C tables: **93 → 86 tables / 724 → 669 refs**, seven removals with 55 refs, no additions, and all 86 common blocks byte-identical. Exact active-line checks prove the four dye-remover `-5` → `-10` header restorations, the grease-bottle first-parameter 0 → 1 restoration, and the Steeps/Diabolist header plus vanilla dye-remover tail restorations. Every individual and combined mutation passes with zero errors/warnings; actual post edges/nodes/ancestry/metrics exactly match the reviewed delta, with zero loss nodes and only the expected dye-remover gain. Ring/clothes metrics and packaged direct reach are unchanged. All 18 common item refs retain valid definitions, and both restored dye-remover refs have shipped definitions. `TreasureTable.txt` changed **57,674 → 53,087 bytes** only. Gates have zero errors/warnings; audits are Extended **759 = 633 / 123 / 3**, Dev **777 = 633 / 138 / 6**, with the same seven findings. README is **633 / 123 / 3**; all nine LSF round-trips match. Nothing was installed. Batch 103 then skipped the final four owner-approved set-D tables: **86 → 82 tables / 669 → 636 refs**, four removals with 33 refs, no additions, and all 82 common blocks byte-identical. Exact sequence opcodes prove the InfernalTrader cloth/dye-remover swap, all six KoboldMerchant header/food/alchemy changes, LOW_Hag's Strong/Medium gold and header restorations, and SteelwatcherTitan's `T_Empty` → `T_Monster_SteelWatcher` restoration. Every individual and combined mutation passes with zero errors/warnings; actual post edges/nodes/ancestry/metrics exactly match the reviewed delta, with four loss nodes and ten gain nodes, all expected. Ring/clothes metrics and packaged direct reach are unchanged. Item checks cover nine common valid refs, one approved repo-only route removal, and three restored vanilla refs with shipped definitions. Empty-queue comparison was tested fail-closed. `TreasureTable.txt` changed **53,087 → 50,324 bytes** only. Gates have zero errors/warnings; audits are Extended **755 = 633 / 119 / 3**, Dev **773 = 633 / 134 / 6**, with the same seven findings. README is **633 / 119 / 3**; all nine LSF round-trips match. Nothing was installed. The original 200-row queue is closed; incremental build enforcement and separate source cleanup remain open. Older batch counts above are historical; this section is current through batch 103.

## 14. Template Treasures/TradeTreasures nodes — the donor-inherited loot channel (2026-12-30)

Found while investigating a beta-tester report that our spawned mobs drop the quest
item "Sussur Tree Bark" (`QUEST_FOR_SussurBark`).

**The channel.** Vanilla character root templates can carry binary `Treasures` and
`TradeTreasures` child nodes; each `TreasureItem`'s `Object` attribute names a
treasure table (e.g. `Monster_Hyena`, `CRE_Gith_Generic`, `Gold_Meager`) or `Empty`.
The engine rolls those tables into the character — inventory at creation
(pickpocketable) and/or the corpse on death (the `Die()` query carries a
`_GenerateTreasure` flag; templates also carry `TreasureLevel` /
`UsePartyLevelForTreasureLevel` attributes). A `CreateAtObject` spawn therefore
inherits this loot with **no story-goal wiring** — §1's "corpse→table wiring is
binary story data" is incomplete: part of it lives in the root template itself.
`TradeTreasures` is the vendor-stock variant (cf. attribution-workflow.md).

**Our exposure.** Scanned every template the mod can spawn (CreatureDB ids, all
`Name_UUID` Lua refs, shipped template MapKeys + their `ParentTemplateId` donors)
against the live paks' converted RootTemplates (Patch 8 HF11; 25,560 templates):
**49 character donors carry non-Empty treasure tables**. Full list:
`docs/donor-treasures.md` — regenerate with
`python3 tools/scan_donor_treasures.py [--md docs/donor-treasures.md] [--strict]`
(tests: `tools/test_scan_donor_treasures.py`). Examples: `Intellect_Devourer →
Monster_IntellectDevourer`, `Meazel → Monster_Meazel`, `Hyena_A → Monster_Hyena`,
`Myconid_Slender_* → UND_Myconid_GenericCorpse`, ~19 githyanki/duergar humanoids →
`CRE_Gith_Generic` / `UND_Duergar_Generic` (trade), `…Sergeant_Thrinn_With_Boots →
UND_KC_Supplies` + `UND_Duergar_Officer`, `Undead_Zombie_Melee_Greater_A →
Gold_Meager` + `GEN_Skeleton_Generic`. Our own shipped templates
(ChaosTeams/ChaosDressed/ChaosItems.lsx) carry none; whether `ParentTemplateId`
inheritance re-rolls a parent's nodes at runtime is unverified.

**None of the rolled tables is re-defined by the current manifest** (the scan
cross-checks `variant-manifest.txt`; the released v4.8.1 Extended pak contains no
`Monster_*` tables at all), so today this channel only surfaces *vanilla* loot
(ingredients, gold, valuables) on our mobs. It is however the route through which
any *other* table-injecting mod on a player's install would show up on our mobs
first — our mobs roll vanilla tables constantly (this channel + `Equip.lua`'s
`GenerateTreasure` calls).

**The bark report itself: not reproducible from vanilla + our pak.**
`QUEST_FOR_SussurBark` (display name "Sussur Tree Bark", verified against the
game's english.loca) appears in NO treasure table in any layer (all five live
`TreasureTable.txt` files), has no `ObjectCategory` (so category rolls cannot pick
it), is in no `Equipment.txt`, and is referenced nowhere in our Lua, shipped
templates, equipment packs, or any of the three released variant paks. Vanilla
places it only as world pickups at the Sussur tree (`S_UND_SussurBark_…`,
`WLD_Main_A`) for the `FOR_IncompleteMasterwork` forge quest. Open hypotheses for
the tester: another installed mod injecting quest items into shared tables; ground
pickups swept up by area looting near the tree; a modded same-named item. Questions
to ask him: mod list + load order, fight location, the item's tooltip text, and
whether other quest items drop too.

**Audit-artifact lesson (Eagle/Gnoll false alarm).** `build/final-audit-current/`
paks are stale (built 2026-12-27 10:53, before the `9dcaf9a` Eagle/Gnoll skip and
the batch 091–103 curation): they still show 199 tables including direct
`I_FOR_Random_Ring_Str/Dex` on `Monster_Eagle`/`Monster_Gnoll`. The **released**
`install/ChaosReinforcements-Extended.pak` (v4.8.1, SHA256 `4d32f6c3…`) has **82
tables** — exactly the manifest's 82 `extended` treasuretable rows — with
`Monster_Eagle`/`Monster_Gnoll` absent, verifying §7's skip decision in the shipped
bytes. Always audit `install/` released bytes, not `build/` leftovers.
