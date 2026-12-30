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
  (Confirmed: "Uniform over union".)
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

## 4. Data-source pipeline (proposed, mirrors existing precedents)

1. **Price axis (local, no fetch):** scanner tool reads `ValueLevel`/`Rarity` per root
   template from `bg3-vanilla-data/*/Object.txt` → seed CSV.
2. **Curation axis (wiki):** owner drops `lynx -dump` captures of bg3.wiki
   Coatings / Arrows / Elixirs / Potions / Scrolls into `docs/wiki-dumps/` (or agent fetches
   via web tools); a parse tool cross-checks like `tools/parse_wiki_spells.py --check`.
   Wiki settles facts stats cannot: e.g. whether serpent venom bottles are throwable
   (stats show only Basic has a dedicated `Solution_Toxin_*` grenade form).
3. **Band assignments (hand-maintained):** `tools/db_loot.txt` — one line per item:
   `template band flags` (pattern of `tools/db_hosts.txt` → `tools/build_creature_db.py`).
   Generator `tools/build_loot_pools.py` merges (1)+(3) → emits the `SUPPORT_POOLS` /
   `POTION_POOLS` Lua tables, replacing the hand-maintained lists in `Equip.lua`;
   `--check` reports wiki items with no curation row instead of silently missing them.

## 5. Phase 2 (parked — owner idea, see backlog)

Loot **budget** per mob: items priced (ValueLevel or band), mob "buys" support items until
the budget is spent, within the bands its clamp enables. Bigger change; do after D1–D5.

## 6. Open items

- Malice destination (band 3 proposed) and crawler mucus (mid proposed) — confirm in the
  curation pass.
- Does D1 cumulative apply to `POTION_POOLS` too (currently one weighted pick from the
  member's band pool), or support slot only?
- Serpent-venom grenade usability — verify from the wiki Coatings dump.
- Scroll curation by ValueLevel vs spell level (both axes exist; `SCROLL_SPELL_LEVEL`
  already maps spell level).
- Wiki dumps not yet in `docs/wiki-dumps/` (owner fetching).

## 7. Implementation + verification plan (when approved)

- Extend the `tools/sim_support_arrows.py` pattern (loads real `Equip.lua` via lupa):
  clamp tests (lvl1 member in a tier-3 group never draws band-2/3 items; mlvl 9+ can),
  cumulative tests (band-3 draw can yield band-1 items; uniform-over-union distribution),
  caster 0–1 scroll count, lightning absent below its band.
- Gates: `tools/lint_lua.py`, `python3 -m pytest tools/ -q`, sims need the lupa venv
  (`/tmp/opencode/luachk`, ephemeral — recreate per AGENTS.md).
- Docs on completion: drop-chains.md (treasure calculation section), GOTCHAS if new engine
  findings, HANDOVER state-of-play, CHANGELOG via commit message per repo convention.
