# obs #009 investigation — "reinforcement wave with no pants or boots" (2026-12-07)

Owner report: a TEAM-mode half-elf wave (5 CHAOST L9: fighter_brute / druid_shifter / ranger /
cleric / bard) arrived bare-legged and bare-foot. Log:
`half-elf-humanoids-spawn-without-pants-boots-009.log`. The log ALSO shows the v3.80/v3.81 fix
firing for every one of them:

```
spawn CHAOST_fighter_brute_L9_halfelf_m_a2fdcb3a-…
equip: PACK CHAOS_EQ_HalfPlate
equip: PACK CHAOS_EQ_Scale
equip: PACK CHAOS_EQ_Breastplate
```

So the pack route LOOKED healthy and was not.

## The blind spot (why the log could lie)

`Osi.CharacterGiveEquipmentSet` is an Osiris CALL: it returns **nil for an unregistered pack
name exactly as it returns nil on success** (GOTCHAS 2). The v3.80 log line
`equip: PACK <name>` only means "the call did not return false" — it never proved the pack
existed. Same trap as the armor treasure tables in v3.37: a silent no-op dressed as a success.

## Root cause (settled offline, no A/B needed)

The equipment packs are **a file-name-keyed stats category**, not generic `Data/` entries:

- vanilla defines them in `<Layer>/Stats/Generated/Equipment.txt` (Shared.pak copy: 485
  `new equipment` blocks) — NOT under `Stats/Generated/Data/`;
- our packs shipped at `Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Equipment.txt`
  (confirmed inside the installed pak via `tools/divine.sh -g bg3 -a list-package`) — the
  `Data/` channel is parsed for `new entry` blocks only, so `new equipment` blocks there are
  dead text: **CHAOS_EQ_Leather/Studded/Scale/Chain/Breastplate/HalfPlate/Ring/Splint/Plate/Robe
  never existed in the running game**;
- the mods on this install that add packs all use the vanilla shape
  `Public/<Module>/Stats/Generated/Equipment.txt` — checked in the installed paks of
  **ManyMoreMonsters** (`EQP_StankyGoblin_MMM`, `EQP_Longsword_HalfPlate_Gith_MMM`, …) and
  **FlareCommonerClass** (`EQP_CC_Commoner_Flare`). Nobody puts them under `Data/`.

That explains the sighting precisely: every member of the 009 wave was an ARMORED humanoid, so
each one's body art was supposed to come from a CHAOS_EQ pack. The give no-opped → the mob kept
the half-composed generic Guard body (obs #007 §1: torso art only, no leg layer) → no pants,
no boots. Races are irrelevant; the no-armor route (`EQ_Underwear_<race>`, robe) uses VANILLA
names and was fine, which is why earlier sessions did not look uniformly naked.

Why obs #007's A/B passed: that test used `EQP_Duergar_ScaleMail`, a vanilla pack, so the
conclusion "packs compose post-spawn" was right — the v3.81 switch to our own pack names is
what broke it, five versions before anyone looked at legs again.

## v3.89 fix

1. `Data/CHAOS_Equipment.txt` → `Public/ChaosReinforcements/Stats/Generated/Equipment.txt`
   (same 10 packs, byte-identical blocks; the pak now ships
   `Public/ChaosReinforcements/Stats/Generated/Equipment.txt`).
2. `Equip.lua`: the pack name is now checked against the LOADED stats table
   (`Ext.Stats.GetStats("EquipmentSet")`, memoized) before it is handed to Osiris; a name the
   game does not know is logged (`equip: pack NOT IN STATS …`) and the vanilla armour-only net
   (`EQP_Leather` / `EQP_ScaleMail` / `EQP_Splint` / `EQP_Robe`) is used instead, so a stats
   channel mistake can never strip a squad's legs again. First equip also logs
   `equip: EquipmentSets loaded N | our packs visible M/10` — the line that would have
   caught this in v3.81.
3. `!chaos_packs [LUA_PATTERN]` prints the same census and dumps matching names to
   `Script Extender/Chaos_equipment_sets.txt`; `!chaos_packtest` now says up front whether the
   pack it is about to give is in the stats.
4. `tools/pack_mod.sh` hard-fails when a `new equipment|treasuretable|treasurecategory|subtable`
   block sits in any staged `Stats/Generated/Data/*.txt`.
5. `tools/sim_pack_pick.py` (lupa): drives the REAL pick helpers in both states — packs loaded
   (our variety) and packs missing (vanilla net catches it) — plus a definition gate that every
   pack name Equip.lua can name exists in our Equipment.txt or vanilla's. 403/403 checks pass.

## What still needs the owner's eyes

- Install (`./tools/pack_mod.sh mods/chaos-reinforcements --install`) + restart, then:
  1. `!chaos_packs` → expect `our packs 10/10` (if it says `0/10`, the channel rule is wrong
     and the net is holding the look together — then the file has to move again, into a
     `GustavX`-layer `Equipment.txt` override);
  2. `!chaos_packtest CHAOS_EQ_HalfPlate halfelf_m` → log must read `in loaded stats: YES` and
     the mob should show legs/boots (this is obs #007's A/B re-run on the reported race);
  3. one real `!chaos` wave: `equip: PACK …` lines + legs on all five.
- Not yet answered (obs #007 side note, still open): does a pack also fix the PORTRAIT art, or
  only the model?
