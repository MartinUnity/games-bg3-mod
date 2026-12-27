# How a stat item reaches the player (item → treasure table → vendor / drop)

Reference chain: the Zeth stat cloaks (`ARM_Zeth_*_Cloak_*`) and the new Zeth stat
necklaces (`ARM_Zeth_*_Necklace_*`).

## 1. The layers

All `Stats/Generated` files with the same name across the four build dirs
(`Gustav/`, `GustavDev/`, `Shared/`, `SharedDev/`) are **one logical table** — the
engine merges them by entry name. An entry defined in `Gustav/Stats/Generated/TreasureTable.txt`
can be referenced as `T_...` from `Shared/Stats/Generated/TreasureTable.txt` and vice
versa. Vanilla (game-pak) entries are the base layer under all of these; redefining a
vanilla entry name in our files overrides it (that is the whole mod's mechanism).

Reference copy of the vanilla stats: repo-local `bg3-vanilla-data/` (gitignored;
fresh stats-only unpack 2026-12-26, layout `<Pak>/Public/<Layer>/`; hotfix paks
carry no stats so base paks are current). The older full unpack at
`~/Documents/mods/bg3-new/bg3-vanilla-data` (Oct 3, pre-patch, 16G) is kept as
historical reference.

## 2. Item entry (Armor.txt)

`Shared/Stats/Generated/Data/Armor.txt`, modeled on the cloaks:

```
new entry "ARM_Zeth_STR_Necklace_1"
type "Armor"
using "_Amulet_Magic"                      <- base template (vanilla, also: _Back_Magic, _Ring_Magic, ...)
data "RootTemplate" "<mesh UUID>"          <- which model/texture is worn
data "ValueLevel" "7"                      <- item power level (price/value scaling)
data "Rarity" "Uncommon"                   <- Uncommon = +1, Rare = +2
data "Boosts" "Ability(Strength, 1)"       <- the actual effect; no separate Passive needed
```

`Boosts` grammar used in this mod: `Ability(<Str|Dex|Con|Int|Wis|Cha>, <n>)`,
`Skill(<name>, <n>)`, `ProficiencyBonus(SavingThrow, <Ability>)`,
`UnlockSpell(<spell name>)`. Multiple boosts are `;`-separated.

For plain stat boosts **no Passive.txt entry is needed** — `Boosts` carries it.
Passives are only needed for conditional/triggered effects.

## 3. Treasure tables (TreasureTable.txt)

```
new treasuretable "Name"                   <- referenced elsewhere as T_Name
new subtable "<drop spec>"                 <- "1,1" = roll 1 item (100%); "0,25;1,1" = 1/25 chance to roll 1
StartLevel "7"                             <- optional, player-level window for this subtable
EndLevel "13"                              <- optional
object category "<ref>",<weight>,0,0,0,0,0,0,0
```

- `<ref>` = `I_<ItemEntryName>` (a concrete item), `T_<OtherTable>` (nested table),
  or a raw ObjectCategory name.
- The first number after the name is the **weight** (relative probability inside the
  subtable). The 7 zeros are rarity flags (Common…Unique) — always `0` in this mod.

### Table naming conventions (user-added)

| Prefix / name | Meaning |
|---|---|
| `Clothes_Variation_<slot>_Magic_<tier>` | flat pool of the 6 attribute variants of one tier |
| `Clothes_Magic_<slot>_Random_<tier>` | wrapper pointing at one variation pool (drop side) |
| `ST_ClothArmor_<slot>` | vendor-side level-gated selector (`ST_` = subtable per Larian convention) |
| `EquipmentTrader_BodyArmor_Cloth_<slot>_Magic` | per-slot vendor wrapper (single subtable → ST_ table) |
| `Clothes_Magic_Random` (in Gustav/) | the "giga-random" pool mixed into mob drops |

### The full chain (necklaces)

```
VENDOR (vanilla equipment trader, reads table "EquipmentTrader_BodyArmor_Magic"
       via its Treasure property set in the binary Story data)
  └─ EquipmentTrader_BodyArmor_Magic            Shared/TreasureTable.txt (vanilla name, user-extended)
       └─ T_EquipmentTrader_BodyArmor_Cloth_Necklace_Magic   (user wrapper)
            └─ T_ST_ClothArmor_Necklace                       (StartLevel 7 / 14 gating)
                 ├─ (lvl 7-13)  T_Clothes_Magic_Necklace_Random_1
                 │     └─ T_Clothes_Variation_Necklace_Magic_1
                 │          ├─ I_ARM_Zeth_STR_Necklace_1 ... I_ARM_Zeth_CHA_Necklace_1
                 └─ (lvl 14+)   T_Clothes_Magic_Necklace_Random_2
                       └─ T_Clothes_Variation_Necklace_Magic_2
                            ├─ I_ARM_Zeth_STR_Necklace_2 ... I_ARM_Zeth_CHA_Necklace_2

MOB DROP (phase 2, cloaks already wired):
  GOB_Goblin_Generic_Common / Exploration_Minor / Exploration_Major / ...
    └─ [subtable "0,25;1,1"  i.e. 1/25 chance] T_Clothes_Magic_Random     (Gustav/)
         ├─ (StartLevel 1-6)  I_ARM_Zeth_*_Cloak_1, I_FOR_*, I_ARM_Vanity_*_1  (+ necklaces, phase 2)
         └─ (StartLevel 7+)   I_ARM_Zeth_*_Cloak_2, I_FOR_*_2, I_ARM_Vanity_*_2
```

Level gating for vendors comes from the `StartLevel`/`EndLevel` lines inside the
`ST_ClothArmor_*` subtables — the vendor re-rolls the table against the party level,
so the same vendor sells tier 1 at lvl 7 and tier 2 from lvl 14.

## 4. Vendor wiring details

- The in-game "equipment trader" character gets `Treasure` =
  `EquipmentTrader_BodyArmor_Magic` (and the other `EquipmentTrader_*` tables) from
  the **binary Story data** (goals/`.lsf`) — that part is vanilla and not text-editable.
- The only text-level lever is the *content of those tables*: the user extends the
  vanilla `EquipmentTrader_BodyArmor_Magic` by adding `object category "T_..."` lines.
  That is how the cloth armor and shields currently reach the vendor.
- To sell a new slot: create the wrapper table, then add one subtable line to
  `EquipmentTrader_BodyArmor_Magic`.

## 5. Bugs found & fixed in the cloth chain (2026-10-03)

1. **Fixed:** `ST_ClothArmor_Cloak` referenced `T_Clothes_Magic_Cloak_Random` and
   `ST_ClothArmor_Body` referenced `T_Clothes_Magic_Body_Random` — tables that never
   existed (only the `_1`/`_2` variants do). Both now point at `_Random_1` / `_Random_2`
   with StartLevel windows (Cloak 8–12/12+, Body 3–8/8+).
2. **Fixed:** the "Body" vendor wrapper was misnamed
   `EquipmentTrader_BodyArmor_Cloth_Boots_Magic` (duplicate of the Boots wrapper,
   silently overwriting it). Renamed to `..._Cloth_Body_Magic`.
3. **Item coverage resolved; vendor completion tracked (owner, 2026-12-27):** the
   22 body/cloak/shoes/boots alternate/orphan tables remain `extended` and their
   review rows are resolved as covered because all 60 stat-boost wearables are
   direct entries in `Clothes_Magic_Random`. After batch 087's approved TrueSoul skips,
   that live pool has 23 occurrences in 22 parents; batch 088 kept HiddenChest and
   revalidated those counts. `DEN_Weaponsmith_Trade` and `ST_DEN_Trader_Ranged_Arrows` roll it with
   `0,65;1,1` (about 1.5%). This is **not** complete vendor coverage or in-game
   proof: `EquipmentTrader_BodyArmor_Cloth_{Cloak,Shoes,Boots,Body}_Magic` still
   have no parent path to `EquipmentTrader_BodyArmor_Magic`; the connected necklace
   route uses guaranteed `1,1`, not a low-percent roll; and ring-only parents
   `FOR_ThayanCellar_Coffin_First` / `FOR_Village_SleepingBugbear` lack
   `T_Clothes_Magic_Random` injections (the bugbear has a separate shoes-only roll).
   The pre-PR task in `docs/backlog.md` is to finish the intended
   low-chance drop/trader coverage without duplicate rolls, preserve level gating,
   and verify actual drops/vendor stock in-game. The ruling does not authorize
   deleting the retained tables.

Validator note: ~40 `I_` refs (e.g. `I_OBJ_Scroll_GuidingBolt`,
`I_ARM_Amulet_Necklace_A_Bronze_A`, `I_I_OBJ_Candle`) are **already dangling in
vanilla** — Larian dead code, harmless. The script downgrades those to warnings.

## 6. Necklace spec (implemented 2026-10-03)

- 12 items in `Shared/Stats/Generated/Data/Armor.txt` (after the cloak block):
  `ARM_Zeth_{STR,DEX,CON,WIS,INT,CHA}_Necklace_1` (+1, Uncommon, ValueLevel 7) and
  `_2` (+2, Rare, ValueLevel 14), `using "_Amulet_Magic"`.
- Visuals: 12 distinct vanilla amulet meshes — tier 1 bronze/silver, tier 2
  silver-purple/pearl/gold (UUIDs from vanilla `ARM_Amulet_Necklace_*` entries).
- Tables added to `Shared/Stats/Generated/TreasureTable.txt` mirroring the cloak layout:
  `Clothes_Variation_Necklace_Magic_1/2`, `Clothes_Magic_Necklace_Random_1/2`,
  `ST_ClothArmor_Necklace` (lvl 7–13 / 14+), `EquipmentTrader_BodyArmor_Cloth_Necklace_Magic`,
  plus one subtable line inside vanilla `EquipmentTrader_BodyArmor_Magic`.
- Phase 2 (mob drops): add the 6 `_1` items to the `StartLevel "7"` subtable of
  `Clothes_Magic_Random` (Gustav/) and the 6 `_2` items to a new `StartLevel "14"`
  subtable.

## 7. Validation

`tools/validate_treasure.py` — parses all 4 layer TreasureTable.txt + Data tables and
reports: duplicate entry names within a file, and `I_`/`T_` references that resolve
neither in the repo nor (with `--vanilla bg3-vanilla-data`) in the vanilla baseline.

## 8. Necklace/ring review (2026-12-27)

The owner kept all six custom necklace vendor tables, `FOR_Random_Ring`, and
`Clothes_Magic_Random` as `extended`. Each custom necklace retains two direct
sources (its variation table and the all-clothes pool). The vendor chain has four
name-based roots and a guaranteed `1,1` parent roll; choosing its low-percent behavior
and resolving DEN's duplicate direct all-clothes route remain open. Observation 021
confirmed the independent SL7+/SL14+ rolls at level 14, and the owner chose to **keep
the resulting two-item behavior for this PR** (see §10).

`FOR_Random_Ring` remains the central source for all 12 custom rings (**23 direct
parents / 31 base-layer root reachers**, or 33 in the four-normal-layer scope).
`LOW_JewelTrader` and `WYR_Danthelon_Trader` accounted for the earlier increase from 24
to 26 direct parents and 36 four-scope roots; the owner approved their offline `0,65;1,1`
stock overrides. Batch 087 then removed the three `FOR_DeathOfATrueSoul_*` parents with
the owner's explicit approval, producing the current 23/31/33 counts. Danthelon/LOW
vendor wiring remains unverified; observation 024 proved a separate Arron route (see
§10). Batch 088 kept HiddenChest and proved these sets unchanged. Current scoped evidence:
`build/treasure-review/batch-088-harpy/graph-reach.log`; batch-087 records the transition
to these counts and batch-082 remains the historical 26/34/36 checkpoint. Do not reuse the
earlier 24-parent/24-error or 26-parent measurements as current closure evidence.

The unique `UND_Tower_AmuletDetectThoughts` amulet is distinct from the custom
`ARM_Zeth_*_Necklace_*` family even though both use `_Amulet_Magic`. The owner
skipped both unique UND_Tower chest overrides, restoring vanilla's forced `-1`
drops; their item stats are unchanged. Level-1 inheritance and root chains without
positive `LevelOverride` are evidence, not an in-game no-op proof. Current batch
counts and packaged validation are recorded in `docs/drop-chains.md` §11 and
`docs/HANDOVER.md`.

## 9. Cloth-armor selector review (2026-12-27)

The owner reaffirmed `ST_ClothArmor_Shoes`, `ST_ClothArmor_Boots`, `ST_ClothArmor`,
and `EquipmentTrader_BodyArmor_Cloth_Magic` as `extended`. `ST_ClothArmor` is the
only readable direct source for all 23 `ARM_Robe_Body_*` items, including when
current-vanilla fallback is considered. Shoes/boots items have three direct
references each, but DisplayCase remains a distinct rooted route.

No clean skip is isolated: the minimum closures include prior-kept DisplayCase
and/or EquipmentTrader_BodyArmor_Magic, and the combined closure strands every
robe. Exact mutations and counts are in `docs/drop-chains.md` §12.

The kept tables are not certified as final tuning. Observation 021 has since proven
the shoes level-8 and `Clothes_Magic_Random` level-14 overlaps through live
`GenerateTreasure`; the owner kept the resulting multi-item behavior for this PR.
Boots level 8 and robe levels 4/7/9/12/22+ remain individually unprobed. Guaranteed
vendor rolls and DisplayCase frequency weights remain design inputs in
`docs/backlog.md`.

## 10. Ring trader stock and live treasure probes (2026-12-27)

Owner approved `0,65;1,1` (about 1.52%) `T_FOR_Random_Ring` stock in
`LOW_JewelTrader` and `WYR_Danthelon_Trader`, both `extended`. LOW was identical to
current vanilla. Danthelon's whole-table review found only a missing current-vanilla
guaranteed `T_EquipmentTrader_RevivifyScrolls` subtable; the owner explicitly approved
restoring it. Each table's final diff against current vanilla is only the two ring
lines. This adds a table-roll chance followed by the existing one-ring level selector;
it is not proof of vendor-restock probability or actual stock. Danthelon/LOW wiring
remains unverified; observation 024 proved a separate Arron route (below).

Observation 021 proved own-module loading of new custom treasure tables and explicit
`GenerateTreasure` treasure levels after relocation. Observation 022 subsequently proved
an existing-vanilla redefinition with a temporary guaranteed Danthelon roll: 85 items,
including a unique blue/Rare +2 Charisma ring. Observation 023 then loaded the exact
approved build: Danthelon produced guaranteed non-ring output but no ring; after a clean
reload, LOW produced normal gold/gems/jewels only. Both are **valid probable misses**, not
positive low-percent or rate proof. Vendor phase was not performed; actual vendor stock
remains untested. Custom `FOR_Random_Ring` produced
a real +1 Strength ring. `ST_ClothArmor_Shoes` level 5 produced one green/+1 pair and
level 8 produced two (green/+1 and blue/+2). `Clothes_Magic_Random` level 13 produced
one green/+1 Charisma necklace and level 14 produced two blue/+2 items (Wisdom
necklace and Constitution clothes). Overlapping guaranteed subtables rolled
independently in both tables; the owner kept that behavior for this PR. Boots and the
robe boundaries were not individually probed.

The raw console probe suppressed repeat calls per inventory recipient in that session;
fresh recipients or clean reloads worked and finder reuse was safe. This is not normal
chest/corpse/vendor loot semantics (GOTCHAS §14). Raw client calls are not in the
server Chaos log.

Observation 024 then proved **actual vendor stock** with a separate temporary guaranteed
Arron probe. After controlled depletion of one Revivify scroll and the initial custom
Amethyst ring, a documented long rest + save + reload regenerated the controls and
produced a **new Dark Ring — Rare, Constitution +2, Proficiency in Constitution Saving
Throws — matching `FOR_Random_Ring_Con_2` exactly**. The six-variant pool makes the
changed ability valid and rules out simple rollback of the bought Cha ring. This proves
Arron's live `DEN_Entrance_Trade` route and temporary guaranteed parent override, not
initial stock origin, Danthelon/LOW wiring, approved `0,65;1,1` behavior, or a rate.
Initial vendor stock was baseline only; purchase persistence and guaranteed controls
were required. Burnished Necklace matched `ARM_Zeth_CHA_Necklace_1`, but no specific
necklace route is attributed. No direct GenerateTreasure call was needed; exact Core
was restored afterward. Evidence: `build/treasure-review/arron-vendor-probe/`.

Current batch state: flags + manifest **2,144 = 558 extended / 18 dev / 1,568 skip**;
queue **200 resolved / 0 open**. Extended/Dev have **82 tables / 636 refs / 0
errors / 0 inherited warnings**. Audits: Extended **755 = 633 / 119 / 3**, Dev **773 =
633 / 134 / 6**, same seven findings; **32 tests pass**. Offline paks retain **34 / 42 /
42 entries**, all nine `.lsf` round-trips match, and the exact pre-probe Core pak was
restored. The ring-trader, batch-081, batch-082, and batch-085–094, batch-096, batch-098, batch-099, batch-101, batch-102, and batch-103 paks are NOT installed;
batches 083, 084, 095, 097, and 100 were byte-identical and required no pak rebuild. Evidence:
`build/treasure-review/ring-trader-final/`,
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
`build/treasure-review/remaining-43/`, and observations 021–025. Observation 023
produced two valid probable misses; observation 024 produced the Arron guaranteed-parent
positive; observation 025 produced the narrow necklace-chain positive. The exact Core
profile was restored after each probe. Logs:
`docs/disposable-text/022-guaranteed-danthelon-override-probe.log`,
`docs/disposable-text/023-approved-low-percent-ring-trader-smoke-test.log`,
`docs/disposable-text/024-arron-guaranteed-vendor-probe.log`, and
`docs/disposable-text/025-arron-necklace-isolation-probe.log`.

## 11. Arron necklace isolation (observation 025, 2026-12-27)

A temporary Extended artifact (794,144 bytes, SHA256 `2e3b1ebc…`) omitted only the
packaged `ST_DEN_Trader_Ranged_Arrows` override, leaving current-vanilla arrows-only
fallback. Arron's parent and the armor/necklace tables were unchanged. Offline extraction
proved 175 approved vs 174 probe tables with all 174 common tables byte-identical; the
mod-wins graph had no Arron route to `Clothes_Magic_Random` and reached only the two
necklace variation emitters. The probe still packaged that pool and 24 other referrers.

On disposable level-7 save `Wilderness`, the initial Dexterity Burnished Necklace
(`ARM_Zeth_DEX_Necklace_1`) was baseline only. The owner bought it 1→0 and one Revivify
3→2, then proved both depletions persisted on reload. Exactly one full long rest
regenerated all controls (Revivify 3 / torches 2 / tools 4 / kits 5) and produced a new
**Bronze Pendant — Uncommon, Constitution +1 — matching `ARM_Zeth_CON_Necklace_1`
exactly**, root `15be2ce4-3f2c-4b75-8068-bd13fd69a3d5`. It differed from the depleted
item. No other custom wearable categories appeared, and the owner confirmed no probe/
despawn command or combat.

**Conclusion:** the remaining `DEN_Entrance_Trade` → `ST_DEN_Entrance_Trade_Armor` →
`EquipmentTrader_BodyArmor_Magic` → `EquipmentTrader_BodyArmor_Cloth_Necklace_Magic` →
`ST_ClothArmor_Necklace` chain is live and sufficient at level 7. This does not prove
initial-stock origin, the approved build's all-clothes behavior/contribution,
Danthelon/LOW wiring, or a rate. The current guaranteed `1,1` design choice and the
DEN_Weaponsmith duplicate/all-clothes routes remain separate open decisions.

Attribution required no selling/undocumented transactions, proven depletion persistence,
guaranteed control regeneration, and a current-vanilla root-sharing effective
rarity/boost collision check; the vanilla stat sharing this root is Common/no boosts.
Those safeguards and the exact restore evidence are in GOTCHAS §14 and
`build/treasure-review/arron-necklace-probe/positive-conclusion.txt`. Exact Core was
restored byte-for-byte afterward; the linked stock evidence is observation 025.
