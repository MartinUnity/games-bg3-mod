# obs #007 investigation — "bare legs/feet under armor" (offline data dig, 2026-12-05)

Owner report: player-selectable humanoid races (dwarf, gnome, halfling, elf, human, half-elf,
tiefling) render bare-legged/bare-foot while armored; created goblins have pants; robefeed
casters look fine. Investigation below is offline (divine-extracted banks); the ONE remaining
question is settled by an in-game A/B at the end.

## What was checked (all green, so NOT the cause)

- Staged/packed `ChaosTeams.lsx`: all 1958 CHAOST nodes carry a valid `CharacterVisualResourceID`;
  every stamped GUID exists in the vanilla `CharacterVisualBank` banks (halforc ones only in
  the SharedDev bank — v3.41 note confirmed correct).
- Donor inheritance chains (`chain_trace.py`): race `VisualTemplate`, `EquipmentRace`, `Race`
  all inherited intact in our donor chains (Crowd shells, BASE_* donors) — equivalent to the
  vanilla Guard chains.
- Layer/override order: all 7 banks (`{Shared,SharedDev,Gustav,GustavDev,Honour,GustavX}/Content/
  [PAK]_CharacterVisuals/_merged.lsf`) parsed with last-layer-wins; patch paks carry none.

## What the bank data shows (the culprit chain)

1. The bodies we harvest (`Humans_Male_CountingHouseGuard_*`, `Halflings_Male_Guard_*`,
   `Dwarves_Female_Duergar_StoneGuard_*`, `HalfElves_Male_High_Guard_*`,
   `Elves_Female_Drow_Guard_Lolth_*`, `Tieflings_Male_Asmodeus_Player*`) are base bodies:
   exactly ONE `Body` slot art part, no `Underwear` slot. The tiefling one is literally the
   character-creator body (`ShowEquipmentVisuals=True`, only ModestyLeaf/Private Parts slots).
2. Vanilla bodies that ARE fully composed stack MULTIPLE `Body` art parts and/or an `Underwear`
   slot (`HFL_M_ARM_Cult_Absolute_Robe_B`: 6x Body + Underwear; `Sergeant_Thrinn_With_Boots`,
   `Githyanki_Male_Guard_*`: Underwear slot).
3. The vanilla templates we harvest FROM carry a spawn-time **equipment pack**:
   `Dwarves_Female_Duergar_StoneGuard_Melee` (MapKey `55afea2c-…`, CVRID `ef5208d8-…` = OUR
   dwarf_f melee stamp) has `Equipment=EQP_Duergar_KingsKnife_RingMail`;
   `Goblins_Male_Guard` has `Equipment=EQP_Goblin_Scimitar`.
4. Our templates have NO `Equipment` attr; gear arrives post-spawn via `Osi.GenerateTreasure`/
   `Osi.TemplateAddTo` into inventory — and post-spawn inventory adds never re-compose the
   body-slot art (this IS the v3.41 "only hand props attach" observation).
5. Race exceptions line up perfectly with art content: goblin Body art meshes are full-body
   (legs baked) → pants; caster robe art is one full-length mesh → fine; gith bodies carry an
   Underwear layer → fine; tiefling CHAOST = creator body with zero body art → worst case.
6. Pool (non-CHAOST) humanoids are even more exposed: most generic Guard/Harper/Zhentarim race
   templates (High elves, Duergar Guards, Deep gnomes…) have NO own CVRID at all → they render
   on the creator BASE body; gnome/dragonborn only ever spawn through that pool path.

Working hypothesis (single decisive test below): vanilla armored NPC leg/boots art is NOT baked
into the generic race Guard bodies — the engine composes it at spawn time from the template's
EQP_* pack. Our spawns wear the same base bodies but nothing ever composes the armor layers,
so legs/feet stay skin.

## Decisive A/B (one console session, raw Lua)

```lua
-- vanilla duergar stone guard: SAME body we stamp (ef5208d8) + EQP pack ->
Osi.CreateAtObject("Dwarves_Female_Duergar_StoneGuard_Melee_55afea2c-0b8f-4960-9228-de4dd1e27beb", Osi.GetHostCharacter(), 0, 0, "", 1)
```

**RESULT (owner, 2026-12-05): fully armed AND fully clothed.** Same CVRID as our dwarf_f stamp
renders legs/boots when the template carries the EQP pack → **culprit = missing spawn-time
equipment composition** (branch (a)); the bank art itself is fine, fix (c) is off the table.

## Fix-side discovery (2026-12-05, offline)

- EQP packs are NOT RootTemplate entities — the template only carries `Equipment="EQP_*"` (a name);
  the pack itself is a **stats entry** in `<Layer>/Stats/Generated/Equipment.txt`
  (Shared.pak copy: 105 KB, 485 packs). Grammar is trivial:
  ```
  new equipment "EQP_Duergar_ScaleMail"
  add initialweaponset "Melee"
  add equipmentgroup
  add equipment entry "ARM_ScaleMail_Body"
  ```
  → new packs can ship as a stats override (vanilla file identity, append entries), and vanilla
  already has **armor-only, race-specific packs** (`EQP_Duergar_ScaleMail`, `EQP_Chainmail`,
  `EQP_Leather`, robe/staff variants…) — no weapon entries in those, so our weapon rolls stay intact.
- Osiris exposes `CharacterGiveEquipmentSet(Character, EquipmentSet)` +
  `GetDefaultEquipmentSet(Character)` (`story_header.div` L255/256). If it re-composes art
  POST-spawn, the fix is one Lua call per spawn, no template regen and no new packs.
  (Caveat: v3.41 taught us post-spawn equips don't recompose — this is the pack pipeline, untested.)

## A/B #2 (decides fix shape, raw Lua)

NOTE (first try failed): CHAOST template ids need the `Name_MapKey` form —
`CreateAtObject("CHAOST_fighter_brute_L4_dwarf_f", …)` returns nil silently
(every CreatureDB id is `Name_MapKey`; staged MapKey confirmed 1d9953f9-…).

Line 1 — spawn our template (expect bare dwarf, `t=GM_…` printed):

```lua
t = Osi.CreateAtObject("CHAOST_fighter_brute_L4_dwarf_f_1d9953f9-6bd9-5490-afde-66e1971541b7", Osi.GetHostCharacter(), 1, 0, "", 1); _P("t="..tostring(t))
```

Line 2 — apply an armor-only vanilla pack post-spawn (global `t` persists):

```lua
_P("set="..tostring(Osi.GetDefaultEquipmentSet(t))); Osi.CharacterGiveEquipmentSet(t, "EQP_Duergar_ScaleMail"); _P("gave set")
```

- legs + scale mail appear → fix = Lua-only (race→pack map in the spawn handler).
- armour equips but legs stay bare (or nothing happens) → fix = stamp `Equipment="EQP_*"` into
  the CHAOST templates via gen_teams (regen + repack; vanilla armor-only packs, no authored packs needed).

Note: raw-Lua spawns are unregistered (no gear rolls / name ledger) — expected: no weapons,
question is purely legs/boots + body armour.

## Tooling left behind (gitignored /tmp)

- `/tmp/cv/*.lsx` — the 7 CharacterVisualBank banks + Character_Presets/CC_Presets/Visual_Templates
  (the presets banks hold MORE CharacterVisualBank entries — the Absolute-cult bodies live there).
- `/tmp/opencode/rt/*.lsx` — the 6 root-template layers re-extracted (build_creature_db paths recreated).
- `/tmp/opencode/visual_probe.py`, `/tmp/opencode/chain_trace.py`, output `/tmp/opencode/visual_probe2.out`.
- divine verbs that work on this build: `-a list-package|extract-single-file|convert-resource`
  (NOT `--action=list`); `-d` for extract-single-file is the OUTPUT FILE, not a dir;
  CharacterCreation/*.lsx inside Shared.pak are already text XML (convert-resource rejects them).
- The slot/Base/BodySet art GUIDs referenced BY CharacterVisualBank entries do not resolve to
  named entities in any bank (34650 refs, 0 hits) — art names live in a compiled layer, so any
  "is this mesh full-body?" question must be answered in-game, not offline.
