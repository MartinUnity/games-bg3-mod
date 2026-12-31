# Loot band redesign — support slot + consumables (spec agreed 2026-12-30, implementation pending)

Status: **spec aligned with owner, NO code changed yet.** Branch `docs-loot-redesign`.
Trigger: beta-tester report (host lvl6) — humanoid group of ~10 (1x lvl8, 1x lvl4, 8x lvl1),
after the fight he looted **14x wyvern poison + 12x lightning arrows**, most of it off the
lvl1 mobs.

## 1. Root cause (verified against code + offline sim of the real `Equip.lua`)

Treasure on a spawned humanoid comes from five channels (Equip.lua unless noted):

1. **Gear** — `Osi.GenerateTreasure` weapon/clothes tables rolled at `base` = **host level**;
   armor via equipment packs / `TemplateAddTo`. Equip tier has host-level floors
   (`base<=1 → tier 1`, `base>=6 → tier>=3`, `base>=8 → tier 4`).
2. **Support slot** (poisons/arrows/scrolls/grenades) — `TemplateAddTo` from `SUPPORT_POOLS`.
   **Band = groupTier + (equip tier>=3 ? 1 : 0), clamped 1–3 — encounter rank, NOT member
   level** (`supportSlot`, Equip.lua:~758). Count = up to 4 binomial rolls at
   30/60/80/100% by tier; plain arrows stack 3–5 (+1 at tier>=3). Only member-level gates
   today: caster scrolls (holder spell-slot cap, 2026-12-30 Sunbeam fix) and Smokepowder
   arrows (mlvl>=11). **Melee poisons and plain arrows have none.**
3. **Consumables** — healing potion baseline + one extra roll from `POTION_POOLS`, banded by
   `mlvl = entry.fixedLevel or base` (pool mobs therefore key off HOST level).
4. **Leader/boss extras** — pocket gold at own level + `magicGear` +1 items (mlvl>=5).
5. **Donor template `Treasures` nodes** (drop-chains §14) — engine-rolled, outside Lua.

**The report is channel 2.** At host lvl6 the equip-tier floor forces tier>=3 for every
member, so any wild tier-2/3 humanoid group lands every member on support **band 3**:
melee rolls {wyvern, purple worm, toxic grenade}, ranged {detonation, lightning, ice} —
regardless of member level. Sim proof (real `supportSlot()` driven offline, 4000 trials,
11-mob group): **mlvl 1 and mlvl 8 produce identical distributions** (E[wyvern]=6.7 both;
pool-role mix E[wyvern]=9.0, E[lightning]=13.2, ~22% of groups in the tester's 14+12
ballpark). Donor channel ruled out for these items: wyvern poison exists in only 5 vanilla
tables (`Alchemy_Poison`, `DEN_DruidTreasure_Poisons`, 3 TEST_ tables — none wired to any
spawn donor) and lightning arrows appear in **no** vanilla treasure table at all.

Secondary finding (same report): `passesGate` (Common.lua:991) is one-sided — no LOWER
level bound — and `pickFromPool` (Common.lua:1104) picks uniformly at random, falling back
to the **cheapest** mob when budget runs out. That is why a lvl6 fight fills with lvl1
commoners (tester: 8x lvl1 + 1x lvl4 + 1x lvl8).

## 2. Engine value axis — curation data already local

Vanilla Object stats carry Larian's own price scale (`bg3-vanilla-data/*/Object.txt`,
`ValueLevel` + `Rarity` per root template). Verified values:

| Item | ValueLevel | Rarity | Current placement | Verdict |
|---|---|---|---|---|
| Basic Poison | 1 (base) | common | low potion pool | OK for band 1 |
| Solution_Toxin_Basic (grenade form) | 2 | — | unused | only dedicated poison grenade in stats |
| Drow Poison | 3 | Uncommon | melee band 2, mid potions | fits band 2 |
| Serpent Venom | 4 | Uncommon | **melee band 1** | too good for band 1 (owner call, confirmed) |
| Crawler Mucus | 5 | Rare | **low potion pool** | misplaced — curation pass |
| Wyvern Poison | 6 | Rare | melee band 3, top potions | band 3 OK |
| Malice | 7 | Rare | **melee band 2, mid potions** | too good for band 2 (owner call, confirmed) |
| Purple Worm | 9 | VeryRare | melee band 3, top potions | band 3 OK |

Arrows: fire/ice/acid/**lightning**/piercing all **VL2**; detonation/darkness VL5 Uncommon;
ricochet/antimagic/dispelling VL8 Rare; **smokepowder VL10 Rare**. Scrolls carry ValueLevel
per spell (`OBJ_Scroll_*`).

**Tension noted, owner ruled:** lightning arrows are VL2 (same as fire/ice/acid) by value,
but owner ruled them **band 3** on dangerousness (2d4 lightning + ground electrify, Dex DC12
— `Projectile_ArrowOfLightning`). When the phase-2 budget system prices items, decide
whether price = ValueLevel or price = our band.

## 3. Agreed design (owner confirmed 2026-12-30)

- **D1 — Cumulative bands, uniform over union.** A band-N draw picks uniformly from the
  union of pools 1..N, so a band-3 hunter can roll acid arrows instead of smokepowder.
  (Confirmed: "Uniform over union".) **Extended 2026-12-31: cumulative drawing also
  covers POTION_POOLS** (owner: healing potions making fights noticeably harder is
  good — give mobs a chance at more), not just the support slot.
- **D2 — Member-level clamp stays.** Ceiling = `min(group-tier band, memberBand(mlvl))`
  with memberBand: mlvl 1–3 → 1, 4–8 → 2, 9+ → 3 (same boundaries as `POTION_BANDS`).
  Casters keep their finer `scrollBandForLevel` clamp (combined as min of both). The clamp
  decides *who may draw how high*; D1 decides *what they get*. (Confirmed: keep the clamp.)
- **D3 — Casters get 0–1 scrolls** of appropriate level (replaces the 0–4 binomial count).
- **D4 — Pool curation** (owner calls): band 1 melee = **Basic poison** (+ Solution_Toxin_Basic
  grenade, pending wiki confirm) instead of serpent venom; band 2 melee = two poisons
  (**serpent venom + drow**); **malice moves up** (proposed: band 3 — confirm); band 3
  unchanged (wyvern / purple worm / toxic grenade); **lightning out of band 1, band 3 only**;
  crawler mucus out of the low potion pool (proposed: mid — confirm).
- **D5 — lvl1 filler fix** (separate, small): `pickFromPool` becomes a best-of-K tournament —
  pick the most expensive of K random candidates that fits the remaining budget; cheap mobs
  only when nothing else fits. lvl1–2 units become filler, not the default fill.

## 4. Data-source pipeline — BUILT 2026-12-31

`tools/gen_loot_curation_csv.py` (+ `tools/test_gen_loot_curation_csv.py`, 10 tests)
generates **`tools/db_loot.csv`** — the curation sheet (308 rows: 270 joined, 36
unmatched for review, 1 ambiguous, 1 pool-only). Three sources joined:

1. **Wiki dumps** (`docs/wiki-dumps/consumables_*.txt`, owner's captures): candidate
   items + wiki Value/Trade Level/Throwable + section tags. Parsed with a state
   machine (PROSE→HEADER→TABLE; raw-line row detection because wrapped cells carry
   U+202F before their link marker; blank-line lookahead because some tables
   blank-separate rows; v/t/e navbox cutoff; top-section exclusion for
   "Spells without scrolls"). Row names resolve by **longest-prefix match against
   loca display names** (lynx dumps don't delimit link text) via
   `tools/gen_item_name_index.py`'s live-pak extraction.
2. **Vanilla stats** (`bg3-vanilla-data` Object.txt/Weapon.txt): ValueLevel/Rarity
   per root-template GUID — the reliable price axis.
3. **Equip.lua pools**: current placement pre-fills the curation columns with the
   factual current state (keep=yes, band, slot, current_placement).

CSV columns: category, section, name, template_id (`<Name>_<GUID>` — the exact
`Osi.TemplateAddTo` string), stats_entry, guid, join_status, wiki_value,
wiki_trade_level, wiki_rarity, wiki_throwable, wiki_spell_level,
vanilla_valuelevel, vanilla_rarity, current_placement, parse_note, then the four
**curation columns: keep, band, overriden_valuelevel, slot**.

Workflow: owner curates in a spreadsheet; **regeneration preserves the four
curation columns (keyed by category+name) and owner-added rows** (verified
end-to-end); delete `tools/db_loot.csv` to regenerate from scratch. Wrapped-cell
junk in anchor-less tables is dropped-with-report; duplicate template joins keep
the first row and are reported. `python3 -m pytest tools/ -q` gate: 142 passed.

Findings the sheet surfaced (2026-12-31):
- **"Simple Toxin" is a distinct item** — `Solution_Toxin_Basic` (VL2), the
  throwable grenade form of basic poison, NOT the same as "Basic Poison".
- **Wiki confirms poisons/toxins work as grenades when thrown** (Coatings page,
  "How poisons and toxins work as grenades": 1.2 m blast applying the coating's
  condition + a permanent ~1 m surface) — answers the serpent-venom-grenade
  question: yes, throwable.
- **Wyvern Toxin is listed under "Unobtainable coatings" on the wiki** (cannot be
  obtained in-game, spawnable only via 3rd-party tools) — yet it is in our pools
  and the tester looted 14. Curation flag.
- **Scroll of Chromatic Orb is in our caster pool but NOT on the wiki scrolls
  list** (pool-only row) — curation flag.
- The wiki uses in-game display names: our "Detonation" arrow = wiki/loca
  "Arrow of Roaring Thunder", our "Ricochet" = "Arrow of Many Targets",
  "Smokepowder Arrow" (VL10) is listed in the wiki's *Regular* arrows table.

## 5. Phase 2 (parked — owner idea, see backlog)

Loot **budget** per mob: items priced (ValueLevel or band), mob "buys" support items until
the budget is spent, within the bands its clamp enables. Bigger change; do after D1–D5.

## 6. Open items

- **Malice destination and crawler mucus placement: deferred to the owner's
  `tools/db_loot.csv` curation pass** (2026-12-31) — both rows are pre-filled with
  their current (mis)placement for a visible diff.
- Does D1 cumulative apply to `POTION_POOLS` too — **resolved 2026-12-31: yes**
  (see D1).
- ~~Serpent-venom grenade usability~~ — **resolved: wiki confirms all
  poisons/toxins are throwable as grenades** (see §4 findings).
- Scroll curation by ValueLevel vs spell level (both axes exist; `SCROLL_SPELL_LEVEL`
  already maps spell level; the CSV carries wiki_spell_level from the wiki section
  and vanilla_valuelevel from stats).
- 36 unmatched + 1 ambiguous (Essence of Ether, two template GUIDs) rows in
  `tools/db_loot.csv` await owner review; most are wrapped-cell word fragments
  in anchored tables, plus genuine not-in-stats items (Arcane Harpoon Arrow,
  Ballista Arrow, Suspicious Poison, Signed Trade Visa).

## 7. Implementation — DONE 2026-12-31 (branch `docs-loot-redesign`, not yet released)

- **`tools/build_loot_pools.py`** → generated **`Server/LootPools.lua`** (`LOOT_POOLS`
  support.caster/ranged/melee × bands 1-3 + consumables × bands 1-3, plus
  `LOOT_SCROLL_LEVELS`). Pool[k] = kept items whose band tag list contains k; blank-slot
  rows default by category with a build warning (3 rows: Grease Bottle, Cone of Cold,
  Conjure Elemental); scroll levels = spell_registry.py first, wiki section fallback
  (41/41 resolved, 0 mismatches). Tests: `tools/test_build_loot_pools.py` (5 tests).
- **Equip.lua**: old hand-maintained `SUPPORT_POOLS` / `POTION_POOLS` / `POTION_BANDS` /
  `SCROLL_SPELL_LEVEL` / `POTION_SPEED` deleted; `memberBand()` (mlvl 1-3→1, 4-8→2, 9+→3),
  `drawUnion()` (deduped uniform union) added; `supportSlot` rewritten — ceiling =
  min(group band, memberBand, caster scrollBand), D3 casters single chance roll at the
  tier probability (30/60/80/100), D1 deduped-union draw, v3.48/v3.109 arrow rulings
  preserved (both spiky arrows are band 3 now → the one-per-mob guard is load-bearing),
  scroll cap fail-closed on missing level. Potion extra roll = `drawUnion(consumables,
  memberBand)`; count logic untouched. BootstrapServer requires LootPools.lua before
  Equip.lua.
- **Common.lua D5**: `pickFromPool` is now a best-of-K tournament (`PICK_BEST_OF_K = 4`,
  tunable): most expensive of K random fitting samples; cheapest-fitting fallback.
- **Semantics note (owner-confirmed "uniform over union")**: the union is DEDUPED — each
  distinct item is equally likely, so only an item's MINIMUM band tag affects availability
  (upper tags like "1;2;3" vs "1" are inert). If multi-tags should act as weights
  instead, switch the draw to multiset concat.
- **Curation consequences now live**: Chromatic Orb scroll switched to template GUID
  `d338fcb9…` (owner keep=yes on the wiki row; old pool GUID `c6aef37e…` keep=no);
  Chain Lightning / Disintegrate / Sunbeam retired (keep=no) — highest curated scroll is
  spell level 5; healing potions are IN the consumables pools (bands 1/2/3/3) on top of
  the code baseline, so mobs can roll a second heal; Potion of Speed moved to bands 2;3.
- **Gates**: `tools/sim_loot_bands.py` (50k checks: clamp, union both directions,
  deduped-uniformity ratio, D3, cast-cap fail-closed incl. synthetic injection, arrow
  rulings, consumables both directions), `tools/sim_scroll_levels.py` rewritten to the
  generated data (18k checks + python registry cross-check), `sim_pack_pick.py` patched
  to load LootPools.lua, `sim_support_arrows.py` RETIRED (superseded by sim_loot_bands).
  `lint_lua.py` 26 files 0 errors; `pytest tools/` 147 passed / 1 skipped / 26 subtests.
- **Not done**: no pak build / install / release (owner-gated); phase-2 loot budget
  (price axis agreed: wiki_value gold, `overriden_valuelevel` override column empty —
  fallback for rows without a wiki value still open).
