# Adding encounters to BG3 — cookbook of every known route

Catalog of every mechanism this project has found (proven or ruled out) for adding mobs /
encounters / encounter pressure to the game on this install (Linux/Proton, text-only editing,
SE v33 available, achievements irrelevant). Cross-refs: `spawn-chains.md` (story channel
forensics + E1–E8b), `lua-modding.md` (SE fundamentals), `drop-chains.md` (loot wiring),
`HANDOVER.md` (state of play). Routes are ranked by how proven they are.

---

## Route 1 — SE Lua runtime spawning (chaos engine) — ✅ PROVEN, THE PRODUCT ROUTE

The engine in `mods/chaos-reinforcements/.../Server/*.lua` does this today. Fully random at runtime,
no level-editing needed.

**Proven primitive chain** (probe v3 + E8b pair, verbatim):

```
-- NB args 3/4 are _Temporary/_PlaySpawn (NOT x/y offsets - legacy dx/dy naming in
-- our call sites): CreateAtObject(_Template,_Anchor,_Temporary,_PlaySpawn,_SpawnFinishEvent,_MatchOrientation,out _Created)
created = Osi.CreateAtObject(templateName_GUID, anchor, dx, dy, "", 1)
Osi.SetFaction(created, "Evil_4be9261a-e481-8d9d-3528-f36956a19b17")
Osi.SetHostileAndEnterCombat("Evil_4be9261a-...", "Hero_a1542c81-...", created, anchor)
```

- Template ids = **global root templates** (`Name_GUID` from the live dump; the
  32017-entry `Chaos_root_templates.txt`). Level-placed *instance* ids (`S_*`) do NOT
  resolve as roots.
- Hostility only works with the E8b faction pair verbatim; `GetFaction(host)` returns
  per-player factions (`Hero Player1_<guid>`) and is useless for this; `Evil_fb046e51-…`
  is inert.
- Trigger points available: `CombatStarted` listener (proven), plus any Osiris event
  (`EnteredCombat`, `ObjectTurnEnded`, `Died`, …) and facts read inside combat
  (`DB_Is_InCombat` — 2 columns!, `DB_Players`). Reading DB facts at `SessionLoaded`
  throws (restricted context).
- `Osi.SetLevel(created, n)` sets the level NUMBER but does NOT rescale fixed monster
  stat blocks — difficulty must be chosen at pick time (CreatureDB native stats).
  ⚠️ The call is REMOVED from our Lua: it faulted inside the SE wrapper (OsirisWrappers::
  CallWrapper → bg3.exe hard crash, 2026-11-01); pcall cannot survive native faults.
- Equipment at runtime: `Osi.GenerateTreasure(char, "ST_SimpleMeleeWeapons", level, finder)`
  + `TemplateAddTo` for potions + `Osi.Equip`; auto-equip via the `TemplateAddedTo` event.
- Delayed logic: `Ext.Timer.WaitFor(ms, fn)`.
- RNG: `math.random` ONLY (`Ext.RandomInteger` does not exist; `math.randomseed` throws).
- NPCs can be given items to drink (`TemplateAddTo` potions; AI quaffs them).

**Limits**: root templates only (no level-placed instances or their gear/visuals),
spawned mobs start naked (equipment module fixes this for humanoids), no control over
AI personality scripts (vanilla AI picks targets/uses potions on its own — a feature).

## Route 2 — Osiris story goal files in the `Data/Mods` mount — ✅ PROVEN (E8b/E8)

Story text compiles and fires from `Data/Mods/<Module>/Story/RawFiles/Goals/*.txt`
(both appended entries in vanilla files AND invented `MARTIN_*.txt` file names).
`Data/Public/<Module>/Story/` never loads (E1/E7 nulls).

```
// inside a goal file (CRLF endings; validate with tools/check_goal.py)
IF
    DB_Is_InCombat((CHARACTER)_Player, _)
    DB_HonorMode_Enabled(1)          // honour-only gate (vanilla predicate)
THEN
    CreateAtObject("Wolf_41da0eff-...", (SFXGUID)_Anchor, ...);
```

- Our probe files lived in repo `docs/goals/` until 2026-12-26 (channel now dormant;
  files in git history, see `docs/spawn-chains.md`).
- Join an existing combat properly: vanilla pattern `PROC_Appear` +
  `PROC_GLO_NarrativeCombat_JoinCombat` (see `Data/Mods/Gustav/.../TUT_Helm.txt:896-1010`).
- ⚠️ A whole-file grammar error **refuses new-game creation**; a bad name in one rule
  silently drops just that rule (imp-instance ids died silently while the wolf rule fired).
- Good for: *deterministic* encounter changes at specific story points (a chosen fight
  that always gets +N mobs). Not random per se — combine with Route 1 for chaos.

## Route 3 — Pre-placed level instances via `.lsf` level editing — 🟡 WORKS (third-party proof), STATIC

How the third-party "extra enemies (honour)" mod does it (unpacked to `/tmp/opencode/paks/eeh`):
extra characters **pre-placed in the level `.lsf` files** + anubis `.anc` data. No Lua.

- Tools: `tools/divine.sh` can extract/convert level `.lsf` → `.lsx` (text) → repack into a
  pak. Placed characters keep their vanilla gear/visuals/AI (unlike root-template spawns).
- Downsides: fully static (no randomness), large diff surface, must patch many level files
  for game-wide coverage, conflicts with other mods that touch the same levels.
- Useful for: a handful of *authored* new encounters (e.g., an ambush on a road) rather
  than global chaos.

## Route 4 — Treasure-table re-wiring (loot for encounters) — ✅ PROVEN (docs + runtime)

- Offline: edit `<Layer>/Stats/Generated/TreasureTable.txt` as **build input** (pool contents,
  subtable probabilities, `subtable "x,y"` semantics — see `drop-chains.md`), then curate,
  generate and pack the intended variant. Encounter→table wiring itself is binary/uneditable.
- Runtime (SE): `Osi.GenerateTreasure(inventoryHolder, tableID, level, finder)` rolls a
  table into a character at an explicit treasure level — this is how the equipment
  module works. Observation 021 proved argument 3 independently of character level;
  the raw-console probe suppressed repeats per inventory recipient in that session,
  so use a fresh recipient or clean reload (GOTCHAS §14), not `Osi.SetLevel`.
- Generic tables worth knowing: `ST_RandomWeapon`, `ST_Simple/MartialMeleeWeapons`,
  `ST_Light/Medium/HeavyArmor`, `ST_Finesse_MeleeWeapons`, `ST_RandomPotion`,
  `ST_RandomConsumable`, `ST_Throwable`, `EquipmentTrader_*` (vendor-side).

## Route 5 — Custom stat blocks in the pak (own creature variants) — ✅ IN USE; overrides variant-dependent

A pak can carry `Public/ChaosReinforcements/Stats/Generated/Data/*.txt` with new stat
entries and generated overrides. Repo layer files are build input only; the variant generator
emits the pak-side own-module tree. Use cases:

- bespoke `CHAOS_*` boost statuses (HP/stat scaling to replace the disabled
  `HEALTHBOOST_HARDCORE` override, and to make spawned mobs scale at high player levels);
- custom character entries that `using`-inherit vanilla ones (e.g. "Goblin, but +2 CR")
  referenced from Lua via the `Stats` field on custom root templates (Route 6).
- Current evidence (GOTCHAS §11/§14): invented filenames are proven for additions; vanilla-named
  files under the own module are the proven override route. **Custom/new treasure tables from a
  pak are also proven** (observation 021): `FOR_Random_Ring` and `ST_ClothArmor_Shoes` generated
  real items from the Extended pak. **Redefining an existing vanilla treasure table is also
  proven** (observation 022: a temporary guaranteed Danthelon roll generated 85 items,
  including a unique blue/Rare +2 Charisma ring). Observation 023 loaded the exact approved
  build and produced two valid probable misses with guaranteed non-ring output but no custom
  ring; this is not positive low-percent or rate proof. Observation 024 then proved actual
  vendor stock for Arron's temporary guaranteed `DEN_Entrance_Trade` parent after controlled
  depletion/reset, producing a new exact `FOR_Random_Ring_Con_2` ring. This does not prove
  Danthelon/LOW wiring or the approved rate. Binary encounter wiring and other vendor routes
  remain unverified.

## Route 6 — Custom root templates via pak-level template files — ✅ PROVEN MECHANISM (registration), ⚠️ first live spawn pending

New root templates (with visuals/gear baked in) could be authored as `.lsx` character
templates and shipped in the pak's `RootTemplates/` — that is how mods add fully-dressed
creatures. Then `Osi.CreateAtObject` works with them like any root template. **Verdict
2026-11-01:** the channel works ONLY as BINARY `.lsf` — vanilla packs store root
templates as `_merged.lsf`, and every working mod pak here (MMM, EncountersOverhaul,
extra_enemies_honour, Goon's) ships `.lsf` under `RootTemplates/`; an `.lsx`-only file
there registers NOTHING (silent: `CreateAtObject` just returns empty — cost us 5 failed
CHAOST team spawns). Generate with
`tools/divine.sh -g bg3 -a convert-resource -i lsx -o lsf -s IN.lsx -d OUT.lsf`
(absolute paths; roundtrip-checked against EncountersOverhaul's shipped pair and our
504-template `ChaosTeams.lsx`). `tools/pack_mod.sh` now auto-converts staged
`RootTemplates/*.lsx` at build time. Verify registration in-game with `!chaos_root`
(counts CHAOST_* in `Ext.Template.GetAllRootTemplates()`). Stats-side caveat learned the
hard way: `data "Progressions"` references progression **TableUUID**s — one wrong hex
char silently strips a whole class kit from the template.

## Route 7 — Ruled out on this install

- **Loose goal files under `Data/Public/*/Story/`** — never compiles (E1/E7).
- **Loose folders in `Data/Mods/` with `Mod.json`/no `meta.lsx`** — ignored entirely
  (post-mortem of `HealthBoostLocal` in `lua-modding.md` §3).
- **Editing encounter→loot or encounter→level wiring in text** — binary (drop-chains.md).
- **`Ext.RandomInteger` / `math.randomseed`** — do not exist / throw in SE v33.
- **`Osi.DB_*:Get` in restricted contexts** (SessionLoaded) — throws; read facts in combat.

## Combining routes (recommended shapes)

| Goal | Route |
|---|---|
| Random reinforcements everywhere (current engine) | 1 |
| One specific story fight always escalated | 2 (+1 for the random part) |
| Authored ambush with dressed NPCs at a map spot | 3 or 6 |
| Loot/pressure scaling without touching levels | 1 + 4 (+5 for bespoke boosts) |
| Fully-custom creature variants, game-wide | 5 + 6, spawned via 1 |
