# obs #010 — "undead vampire completely naked except for the weapon they wield" (2026-12-10)

Owner report: first encounter with an undead vampire; it was naked except for the weapon in hand.
They have native armor (stats) and only need clothes.

## Evidence in this session's log (`010-naked-vampire.log`)

```
[CHAOS +00:21:52] enemy: BASE_Undead_Vampire_ddd3b237-9656-7287-d31c-9beaea065ba2 lvl 1 race Vampire type ? faction Evil_4be9261a-…
[CHAOS +00:21:52] enemy: BASE_Undead_Vampire_7f7a119f-da58-d088-25d8-2361357f0d42 lvl 1 race Vampire type ? faction Evil_4be9261a-…
[CHAOS +00:21:52] fight vs our own patrol - no reinforcements     (the probe sampled OUR adopted wild group)
```

`type ?` because `Vampire` was missing from `RACE_TO_TYPE` (fixed in v3.93).
Our wild undead pack of the same session (log +00:34:51) shows the old route: pool creature
gets an armour ITEM, never a pack:

```
equip: tier 3 (group 1) role melee ST_MartialMeleeWeapons + medium-armor + 1 extra prof SimpleWeapons;MartialWeapons;MediumArmor;HeavyArmor;Shields;Greatclubs
equip: armor ARM_ScaleMail_ca0aafad (medium)          <- TemplateAddTo item; cannot compose a body (obs #007)
```

## Root cause (settled offline, v3.93)

Root-template ground truth (`Public/Shared/RootTemplates/_merged.lsf`, extracted with divine):

- `BASE_Undead_Vampire` MapKey `d9f878df-5c96-4ab1-87e4-a6c9d655dfae`, Stats `Vampire`,
  ParentTemplateId `4bc22186-…`, VisualTemplate `e6e5f405-…`, **no `Equipment` attribute, no own
  CharacterVisualResourceID**. So a spawned pool creature is born with NO equipment set at all.
- Vanilla's clothed vampires are separate templates (`Vampire_Spawn_Human_Male`, `Vampire_Spawn_A`,
  Cazador variants…) — story/named templates that `tools/build_creature_db.py` filters out.
- Stats sheet `Vampire` (Shared Character.txt): `data "Armor" "12"`, `data "ArmorType" "Cloth"`,
  `data "Proficiency Group" "HeavyArmor;MartialWeapons;LightArmor;MediumArmor;SimpleWeapons"` —
  i.e. native AC 12, designed to wear CLOTHES; the prof group is real (that is why our engine
  rolled it a martial weapon — the weapon in its hand was OURS).
- The pack-give route in `Equip.lua` only fired for ids with a `<race>_<m|f>_<guid>` token (our
  CHAOST humanoids). Creatures fell through to the armour-item fallback, which per obs #007 never
  composes body art — it only replaces the (empty) birth state. Result: bare body + our weapon.
- No stats-level race gate exists on items (0 of 545 Armor.txt entries carry `data "Race"`), so a
  garment entry resolves for any race string; only the art fit on a monster body is unproven
  (in-game A/B, see below).

## v3.93 fix (branch fix-monster-clothes)

- 7 garment packs `CHAOS_EQ_Outfit_*` in `Public/ChaosReinforcements/Stats/Generated/Equipment.txt`
  (vanilla `ARM_Camp_*` / `ARM_Vanity_Body_*` + `ARM_Shoes` / `ARM_Boots_Leather`; no Breast-slot
  entry → native AC untouched).
- `Equip.lua`: non-CHAOST spawns read their race via `Osi.GetRace`; known humanoid races get their
  `EQ_Underwear_<race>`; races in the new `CLOTHED_RACES` allow-list get a random outfit pack;
  unknown races log `equip: LOOK-SKIPPED <race>` and keep the vanilla look. When a garment is
  applied, `armor = nil` — creatures keep their native AC and get no armour/magic-armour items.
- `!chaos_packtest [PACK] [TARGET]` now also accepts a creature (`vampire`, `BASE_Undead_Vampire`,
  a full template id) and logs race + default equipment set.
- Gates: `python3 tools/check_pack_entries.py` (24/24 entries resolve with a RootTemplate);
  `tools/sim_pack_pick.py` 459/459; 15/15 Lua files compile; pak rebuilt, lists
  `Stats/Generated/Equipment.txt` with 17 packs.

## What still needs the owner's eyes (in-game, after --install)

1. `!chaos_packs` → `our packs 17/17`.
2. A/B the garment families on a bare monster body, one command each:
   `!chaos_packtest CHAOS_EQ_Outfit_Camp vampire`, then `_Traveller`, `_Rich`, `_Leathers` —
   plus `ghoul` / `ghast`. Verdict decides whether `ARM_Vanity_Body_*` composes on monster bodies or
   only the Camp set does (prune the ladder accordingly).
3. One real undead wave/pack: expect `equip: LOOK CHAOS_EQ_Outfit_* outfit/Vampire` and dressed mobs.
