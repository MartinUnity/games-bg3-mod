# Pre-pack content audit

`tools/audit_content.py` checks the **actual staged stats tree** before Divine
creates a pak. It is intentionally separate from `classify_game_changes.py`:
the classifier attributes repo history; this audit answers "what will this pak
add or redefine, and is each redefinition complete?"

## Classification and safety rules

- Lookup is global by **`(block kind, entry name)`** against the current
  vanilla extract (`bg3-vanilla-data/`, override with `BG3_VANILLA` or
  `--vanilla`). An invented filename therefore cannot disguise an override as
  an addition.
- **New**: no vanilla block with that kind/name. **Overridden**: a vanilla
  block exists and the active payload differs. **Identical copy**: the active
  payload matches. Comments, blank lines, statement order, and formatting of
  recognized `type`/`using`/`data` statements do not create false edits.
- For an overridden `new entry`, every active vanilla `type`, `using`, and
  `data` field must be present. This implements the proven Greataxe probe rule
  (GOTCHAS §11): omitted fields can reset and remove actions. Copy the complete
  **current-vanilla** block and change only intended values. To clear a field,
  write `data "Field" ""`; an explicit empty value counts as present.
- Additions are not required to carry vanilla fields. Equipment packs and
  treasure tables are counted/compared as whole blocks; their specialized
  validators remain authoritative because their grammars differ from entries.
  The known `treasure itemtypes` directive is compared as a directive block;
  unknown block kinds and other unsupported pre-block content produce findings
  rather than disappearing silently. Malformed staged statements are findings
  and never satisfy field presence; this is intentionally conservative and also
  applies to an identical copy containing a malformed line.
- Duplicate staged names are reported, and the summary counts each staged name
  once. Differing duplicate vanilla definitions remain findings **except** for
  exactly two candidates in the `Shared` pak, one from `Shared` and one from
  `SharedDev`: the in-game-proven `SharedDev > Shared` base-pass order selects
  the `SharedDev` reference (GOTCHAS §11–12). Cross-pak, cross-family, and more
  complex duplicates still report `ambiguous-vanilla`; unresolved references
  use the most active fields, then lexical source path.

Findings are warnings by default. `--strict` exits 1 on any finding; an
operational error such as a missing vanilla extract exits 2 in either mode.
Thus warning-only packing still requires a readable current vanilla reference
(`BG3_VANILLA`/`--vanilla`); it does not silently skip the audit on a fresh
clone. The pack wrapper also aborts without creating a pak on this error.

## Build gate

`tools/pack_mod.sh` runs the audit after workspace + generated variant stats
are merged and after the file-name-keyed stats guard, but **before**
`create-package`:

```bash
# Normal build: report findings, still pack (current legacy baseline has debt).
tools/pack_mod.sh mods/chaos-reinforcements --variant extended

# Enforce: findings abort before a pak is created.
tools/pack_mod.sh mods/chaos-reinforcements --variant extended --audit-strict
# Equivalent: AUDIT_STRICT=1 tools/pack_mod.sh ...
```

The pre-curation Extended baseline (2026-12-27, after parser hardening) was
**2,163 unique definitions: 632 new / 1,510 overridden / 21 identical**, with
**623 findings**. At the pass-1 checkpoint, Extended was **871 definitions: 632 new
/ 231 overridden / 8 identical**, with **14 findings**, 148 unlisted tables, and a
200-table review inventory. After main v4.2 integration, the subsequent curation batches,
and the 2026-12-27 six-Character completeness fixes, current Extended is
**755 definitions: 633 new / 117 overridden / 5 identical**, with **0 findings**.
Dev is **773 = 633 / 132 / 8**, also with **0 findings**; Core is **220 new / 0
findings**. All three pass `--audit-strict` offline. `MaxXPLevel` was resolved
without changing its value: current vanilla is `Shared=5` and `SharedDev=12`,
the proven `SharedDev` reference is therefore 12, and the repo's intentional
`SharedDev=50` remains an override. The six restored fields were `SoundSize="Huge"` for
`Companion_GiantSpider_5`, `SpellCastingAbility="Wisdom"` for `Companion_Raven`, and
`Strength` / `Strength` / `Dexterity` / `Strength` for the Air / Earth / Fire / Water
Myrmidon wildshapes. The generator reports 0 unlisted
changed tables and **0 open review decisions**; original queue closed, after the
unique-chest skips, necklace/ring keeps, four cloth-armor keeps, the approved
LOW_JewelTrader / WYR_Danthelon_Trader ring-stock batch, batch 081's six
supplies/automaton/book skips, batch 082's two exploration skips plus two
current-vanilla rebases, batch 083's two goblin-corpse keeps, batch 084's seven
tutorial-loot keeps, batch 085's three guaranteed-drop skips, batch 086's four
Druid-treasure skips, batch 087's three TrueSoul-treasure skips, batch 088's Harpy
corpse skip plus Nest/HiddenChest Extended keeps, batch 089's two Myconid reward
skips, batch 090's nine exact early-forced skips, batch 091's eight exact UND-forced
skips, batch 092's nine graph-proven early-T_ skips, and batch 093's 11 graph-proven UND-T_
skips, batch 094's five strict vanilla-subset skips, batch 095's six owner-reviewed central-route Extended keeps, batch 096's nine owner-reviewed post-import subset skips, batch 097's six owner-reviewed superset Extended keeps, batch 098's owner-approved butler-hat skip, batch 099's four owner-reviewed mixed ring/clothes skips, batch 100's owner-reviewed weaponsmith Extended keep, batch 101's five owner-approved mixed-table skips, batch 102's seven owner-approved set-C skips, and batch 103's final four set-D skips; see `docs/attribution-workflow.md`. The original 200-row queue is closed.
Strict mode remains opt-in for future findings; findings are a cleanup queue,
not proof of authorship or of an in-game failure in every case. The ring-trader measurements were offline. Observation 021
used a separately authorized Extended probe pak, and the exact pre-probe Core pak
was restored afterward.

## Variant-staged treasure references

`tools/audit_content.py` classifies content but does not resolve loot references.
`tools/validate_treasure.py` checks repo source ∪ vanilla, which can hide a custom
definition removed by variant curation. Use the staged-tree gate after generating
and merging a variant:

```bash
python3 tools/validate_staged_treasure.py <staged-Public>
# Optional: --vanilla /path/to/current-bg3-vanilla-data --quiet
```

Only definitions in the staged tree plus current vanilla resolve `T_`/`I_` refs.
Exit 0 means no variant-only dangling references, 1 means errors, and 2 means an
operational failure (missing roots or no staged stats). Only the same `(table, ref)`
pair already dangling in vanilla is a warning; new tables or newly introduced refs
are errors even when the ref string collides with an unrelated vanilla table. Scope
is staged `TreasureTable.txt` `T_`/`I_` object refs; bare engine categories, equipment,
and root templates are not evaluated. Gate vanilla scope is the four normal layers;
review's whole-extract context also includes Honour, so Honour-only definitions fail
closed in the gate. The post-special-skip Extended baseline was 186 tables / 1,086
refs; after the subsequent curation batches through batch 103, current Extended is
**82 tables / 636 refs / 0 variant-only errors / 0 already-vanilla warnings**. PLA remains
intentionally omitted; the three active-identical comment overrides, ten
Shared gold/valuables overrides, batch 081's six supplies/automaton/book overrides,
batch 082's two minor exploration pack overrides, batch 085's three guaranteed-drop
overrides, batch 086's four Druid-treasure overrides, batch 087's three
TrueSoul-treasure overrides, batch 088's `DEN_Harpy_Corpse` override, and batch 089's
`UND_MyconidRevenge_QuestReward_Evil`/`_Good` overrides and batch 090's nine
`DEN_Volo_Adventure`, `GOB_DrowCommander`, `FOR_BlacksmithsCellar_FineWeapon`,
`FOR_IncompleteMasterwork`, `PLA_ConflictedFlind_EA`, `PLA_Tollhouse_Secret_Chest`,
`PLA_Tavern_SaveFlorrick_QuestReward`, `GOB_King_MagicItems`, and
`GOB_PriestChanber_Chest` overrides and batch 091's `UND_MushroomHunter_QuestReward`,
`UND_MycoVillage_BroodingSovereign_QuestReward`, `UND_Bulette`,
`UND_SeluneOutpost_Paladin_Treasure`, `UND_LoneDuergar_QuestReward`,
`UND_DuergarBlacksmith_Chest`, `UND_KC_AdamantineGolem`, `UND_KC_Mimic_BardReward`, and batch 092's `FOR_ShadowheartOM_Skeletons`, `FOR_VillageFightReward`, `FOR_Goblin_OverlookChest`, `HAG_WoodWoad_Chest`, `PLA_Cave_BanditChest`, `FOR_Spiders_ApprenticeSkeleton`, `FOR_Goblin_WarMapStash`, `PLA_Tavern_Chest_Guest`, `GOB_Minthara_Chest`, and batch 093's `UND_SeluneOutpost_Treasure`, `UND_PetrifiedDrow_Drow_Commander`, `UND_Tower_SecretCellar_RewardChest`, `UND_DeepGnome_Dead_TreasureNearMyco`, `UND_Duergar_Raft_Chest`, `UND_DrowDisguiseBooster`, `UND_KuoToa_MushroomChest`, `UND_KC_Thrinn`, `UND_KC_TrappedChasmChest`, `UND_KC_GargoyleTrap_Chest`, `UND_KC_MerregonTreasure`, and batch 094's `DEN_Volo_Trade`, `DEN_Thieflings_Pickpocket_Trade`, `PLA_ZhentarimTrader_Common`, `UND_KC_Trader_Utility`, `UND_KC_Mimic`, and batch 096's `GLO_Orin`, `CRE_Expeditioner_Trade`, `CRE_GithQuartermistress_Trade`, `CRE_Temple_Buried_Treasure`, `HAV_Thiefling_Trade`, `WYR_SharranInformer_Basic`, `WYR_SharessCaress_Bartender_Trade`, `WYR_FigaroSister_Trader`, `LOW_FireworksHouse_BaniteClerk02`, batch 098's `LOW_DevilsFee_Diabolist_Trade_Magic`, and batch 099's `DEN_BardChest`, `DEN_GoblinHunt_RewardBag`, `FOR_UnfortunateGnome_MillCellarChest`, and `FOR_Spiders_Cocoon`, plus batch 101's `FOR_SchoolOgre_Smart_Corpse`, `FOR_ThayanCellar_Coffin_First`, `HAG_MuderousFrog_Pouch`, `GOB_Festivities_Trader_GoblinWeapons`, and `GOB_Festivities_Trader`, plus batch 102's `HAV_HarperQuarterMaster`, `WYR_BlacksmithCellar_Grease`, `WYR_Circus_FacePainter`, `WYR_Bridge_Trader_Art`, `LOW_SteepsTrader_Armor`, `LOW_DevilsFee_Diabolist_Trade`, and `LOW_Figaro_Assistant`, plus batch 103's `MOO_InfernalTrader_Trade`, `WYR_Circus_KoboldMerchant`, `LOW_Hag`, and `LOW_SteelwatcherTitan_Extra` overrides are omitted from the staged variant (their source blocks remain). Batch 088's Nest/HiddenChest keeps remain
byte-identical in the staged variant. Batch 100's `DEN_Weaponsmith_Trade` keep is also
byte-identical; no pak rebuild was needed. Batch 082 also rebased Minor/Major to complete
current vanilla plus only the documented ring/clothes roll. In the current-stage copy,
removing `ST_ArmorShield` still produces 2 errors; removing either SharedDev
`Supply_Alchemy_Potion_Healing` or `Supply_Alchemy_Poison` produces 0 because
current vanilla Shared provides an identical table. Six fixtures cover the gate,
including the new-table/ref-collision regression; it is manual today, not yet
enforced by `pack_mod.sh`.

## Regenerate the README overview

The marked section in `README.md` is for the **Extended** pak and includes
workspace stats as well as generated variant stats. Run this from the repo
root (all outputs under `build/` are gitignored):

```bash
rm -rf build/content-audit
mkdir -p build/content-audit/stage build/content-audit/generated
cp -r mods/chaos-reinforcements/Public build/content-audit/stage/
python3 tools/build_variant_stats.py extended --out build/content-audit/generated
cp -r build/content-audit/generated/Public/. build/content-audit/stage/Public/
python3 tools/audit_content.py build/content-audit/stage/Public \
  --label Extended --readme README.md \
  --md build/content-audit/extended.md
```

Omit `--readme`/`--md` for a read-only report. The Markdown report contains the
per-stats-type table and every finding; keep it in `build/` while the legacy
finding list is large. Use `--label Core` or `--label Dev` with the corresponding
variant staging command for another variant.

## Fixtures

```bash
python3 tools/test_audit_content.py -v
```

The 18 fixtures prove that an invented-file minimal override fails strict mode,
a complete current-vanilla override passes, missing `RootTemplate` is called
out, identical copies and additions are distinguished, explicit empty clears
are accepted, duplicate names are not double-counted, trailing comments do not
create false overrides (including a value ending in a backslash), malformed and
unsupported input fail closed, ambiguous vanilla definitions fail strict,
treasure subtables fold into their parent table, directives are compared,
key/equipment blocks are counted, and the README markers update correctly.
They also prove that the exact `Shared`/`SharedDev` pair selects vanilla 12,
while cross-pak and cross-family duplicates remain ambiguous. Mutation checks
in a temporary directory reintroduced the pre-fix trailing-comment,
backslash-scanning, malformed-data, and unsupported-block behaviors; each
corresponding fixture exited 1 there. The two new precedence fixtures also
failed pre-fix with `ambiguous_vanilla=1`, while the real suite passes.
