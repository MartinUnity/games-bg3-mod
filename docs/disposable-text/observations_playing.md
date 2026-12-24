# 001. Enemy hunters lvl 8+

Seems to Carry 4x Smokepowder arrows each ( each does 8-48 dam (4d6 fire + 4d6 force) ). Just got hit by 6 of these in 2 rounds by meeting 1x pala, 1x fighter and 2x lvl 8 hunters. The 2x lvl8 hunters each shot 2x Smokepowder arrows in the first round downing 4 out of 7 from my party. Next round one of them shot 2x more and it was a wipe of my lvl7 party. I think we can keep this arrow, but it's too much for a lvl7 party to face (especially that many); so we might want to gate it until a mob is lvl 11 (that means the party will be at least lvl9 and have more hp/buffer/means to disable the enemy team).

Status: Fixed

# 002. Warbands still spawn in camp

While I haven't seen any mobs in the camps, the text it there and sometimes the char goes into combat for a split-second then out again; I'm guessing this is because it cannot place the mobs?
It should never happen in the first place though.

Status: Fixed in v3.48.2 (camped flag persisted in ModVar across save/load + GUID-normalized latch; see HANDOVER 2026-12-03)
logfile: 002-warbands-still-spawn-in-camp.log

# 003. Party joined by a lvl1 commoner

Warband was triggered while I spoke to Karlack (an npc that can join the party) - and I think the warband spawned sometime in between that chat - after Karlach joined me, I had a lvl1 commoner in my party as well. And this lvl1 commoner is part of a party of 3 other rangers waiting for me. They're not hostile to her. All seem to be level 1 as well while I'm lvl4; not sure if that should be possible?

Status: Fixed in v3.48.3 (root cause: neutral-traveler pool contained *_Player_Trailer_* root templates - spawning from a player template creates a player-flagged lvl1 character that can join the party; passesGate now rejects any `_Player_` id. See HANDOVER 2026-12-03)
logfile: 003-party-joined-by-a-lvl1-commoner.log

# 004. Not Found humanoid

A group 4 halfling humanoids - all named Not Found.

I unfortunately do not know if they're freshly spawned or just spawned.

Status: Fixed in v3.48.4 (namefix raced entity creation - single +500ms check, no retry when the DisplayName component wasn't there yet, mob kept unresolved template loca = "Not Found"; now a retry ladder, and spawn names are remembered in a savegame ModVar so a SessionLoaded sweep re-fixes mobs persisted from older saves. See HANDOVER 2026-12-03)
logfile: 004-not-found-humanoid.log

# 005. Goblin druid has a fireball spell.

Just got hit by a fireball from a goblin druid; this is a sorcerer, warlock of mage spell only - druids does not have it. 

Status: Fixed in v3.48.5 (it was not a druid spell - the caster support slot handed out a Fireball SCROLL from the mid band (party lvl 4-8); lvl3+ scrolls Fireball/ChainLightning/Confusion moved to the top band, mid band keeps lvl<=2 scrolls Web/Shatter. See HANDOVER 2026-12-03)
logfile: 005-2-goblin-druid-has-a-fireball-spell.log

# 006. Monk abilities not seen

Finally met a monk spawned by the mod. He only did normal attacks + the follow-up
bonus-action attack a monk has; none of the other abilities a monk normally has were
seen (Ki-powered abilities / Elemental Attunement etc.).

Status: Open — likely expected NPC limitation, NOT a crash/bug. The generated monk
templates use the UCL `FourElementsThief` stand-in (Ki, Martial Arts, Flurry of Blows,
Unarmored Defense, Extra Attack, Evasion) and `wp="unarmed"` means Equip.lua gives them
no gear; NPC AI only uses the plain attack + bonus attack. If owner wants monk abilities
to be used by NPC mobs, they must be offered as usable spells/abilities — no code change
made yet.

# 007. Humanoid player races bare legs/feet under armor

Most humanoid player-selectable races / visuals (dwarf, gnome, halfling, elf etc.) appear
bare-legged and bare-foot when wearing armor (eg scale armor). Created goblins do have
pants. Cosmetic only; not urgent.

Status: Open (low priority) — body gear is baked into the root template's
CharacterVisualResourceID and BG3 only attaches body armor to NPC bodies (hand props
only), so fixing this needs better vanilla CVRIDs + regenerating templates and rebuilding
the pak. See docs/GOTCHAS.md §5 / docs/backlog.md cosmetic visuals note.

# 008. Reinfocement v2 - arriving after round 1

logfile: 008-reinfocement-v2-arriving-after-round-1.log

Status: Not a defect - staged test (owner fast-forwarded one fight with !chaos_round x10).
The log is the first live proof of the escalation path: round 10 roll missed, round 11 HIT at
chance 13% -> strength 39% -> budget 12 -> "2 spawned, pack 10 / 12 spent" + the family-aware
join toast ("Regrouped humanoids filter back into the fight."). Kept as evidence; see
HANDOVER v3.83.3. Retuned right after this run: strength ramp halved (39% here reads ~32%
now) and the window made party-aware (a 9-person party starts rolling at round 4, not 10).

# 009. Half-elf humanoids spawn without pants & boots

logfile: 009-half-elf-humanoids-spawn-without-pants-boots.log

Status: FIXED offline in v3.89, awaiting the owner's in-game confirmation. The log itself showed
the v3.80 fix firing (`equip: PACK CHAOS_EQ_HalfPlate` x5) — and it was a lie: our `CHAOS_EQ_*`
packs had shipped since v3.81 in `Stats/Generated/Data/CHAOS_Equipment.txt`, and `new equipment`
blocks only register from a file NAMED `Stats/Generated/Equipment.txt` (the Data/ channel parses
`new entry` only). So the packs did not exist, `CharacterGiveEquipmentSet` silently did nothing
(it returns nil for an unknown set just as on success), and every ARMORED humanoid kept the
half-composed Guard body: bare legs, bare feet. Race was a red herring — the no-armor route uses
vanilla `EQ_Underwear_<race>` names and was always fine. Fix = packs moved to the right channel,
every pack name now checked against `Ext.Stats.GetStats("EquipmentSet")` before the give with
vanilla `EQP_*` as the net, `!chaos_packs` census, `pack_mod.sh` refuses the wrong channel,
`tools/sim_pack_pick.py` gate. Details: `009-equipment-pack-channel-investigation.md`,
rule recorded in GOTCHAS §5.

# 010. Vampire spawned without clothes and only weapon

logfile: 010-vampire-spawned-without-clothes-and-only-weapon.log

Status: same defect as #011 (see #011 for the full ladder) — FIXED in v3.98: the pool's vampire entry
is rewritten at load to a minted child template whose body resource carries the clothes.

# 011. Vampire spawned without clothes and only weapon - 002

logfile: 011-5-vampire-spawned-without-clothes-and-only-weapon.log

Status: diagnosed + fixed at template level in v3.96 (installed, awaiting confirmation). This run
answered the ladder: `!chaos_packs` is dead (SE has no stats reader for equipment sets —
`FetchStatEntries(): Unknown stats entry type` for `Equipment`/`EquipmentSet`/`EquipmentSets`/`SpellSet`,
and `Ext.Stats.Get` nil even for vanilla `EQP_Robe`), and `!chaos_packtest` with our outfit pack *and*
vanilla `EQP_Leather`/`EQP_Robe`/`EQP_CC_Barbarian` all left the vampire naked — so it is not the pack,
it is the body: `BASE_Undead_Vampire` has no `CharacterVisualResourceID` and inherits the generic
`BASE_Bipedal` one, which composes nothing. `!chaos_look` (three `BASE_Undead_Vampire` children that
change only the CVRID) then ranked the donors: vanilla vampire-spawn body → **complete and clothed**,
Cazador's body → **bare head**, our human body → **torso, no head/limbs**; spawning vanilla's own
`Vampire_Spawn_A` also gave a head only. Same-family donor only. Fix: `CHAOSDRESSED_Vampire_9b57719f-…`
(child of the pool template, CVRID swapped) and `Chaos.lua dressPool()` puts it in the pool at load —
stats/AC untouched. Side note from the same run: all three look-test spawns show the **default
face-in-shadow portrait** (the minted node has no `Portrait` override) — cosmetic, still open.
Details: HANDOVER v3.93 entry + GOTCHAS §5.

Third run (v3.96 installed, this logfile): `!chaos_look` and `!chaos_look 1 EQP_Leather` each gave
"a floating head and then a fully naked vampire" — the dressed template (CVRID swapped only) is
**not** dressed, and the pool entry may be worse than thought. Which actor was which could not be
established: `CreateAtObject` has no offset parameter, so both spawned on the host tile and the
order in the report is ambiguous. The earlier "vanilla vampire-spawn body → complete and clothed"
reading is therefore unreliable too (that run also piled three spawns on one tile).

v3.97 fixes the measurement first: every probe actor now carries a `LOOK <label>` name, and the
ladder adds the shape vanilla's actually-clothed vampires use — **`VisualTemplate=""` cleared plus
their own CVRID** (ours only swapped the CVRID and inherited `BASE_Undead_Vampire`'s `VisualTemplate`;
`Vampire_Spawn_A` inherits it too, which may be why spawning it gave a head only). Neither `Vampire`
nor `Vampire_Spawn` stats has an `Equipment` field, so the body resource is the only lever.
Next answer needed: **which label (B/C/D) is clothed** — then one line in the generator picks it for
the pool.

Fourth run (v3.97 installed): **`LOOK A`, `LOOK B` and `LOOK C` = a floating head only; `LOOK D` = a
fully clothed body that "looks good"; `LOOK BARE` = "well bare"**. That closes it: the body resource
itself is the discriminator — `bafff507-…` (`Vampire_Spawn_A`'s own resource) is unusable in every
shape, while `13f69fca-…` (`Vampire_Spawn_Human_Male`, an NPC vanilla ships clothed) +
`VisualTemplate=""` works. v3.98 minted that shape into the pool template's existing frozen id
(`CHAOSDRESSED_Vampire_9b57719f-…`) and `dressPool()` puts it in `CHAOS_DB`, so real vampire spawns
get it; the bad donor is now refused by the generator (`BAD_DONORS`).

Status: **FIXED in v3.98** (installed), pending the owner seeing a real spawn clothed in play. The
portrait is still the default face-in-shadow (backlog).

Fifth run (v3.98, this logfile): `!chaos_look` → 2 actors, `LOOK BARE` + `LOOK DRESSED`;
`!chaos_packtest CHAOS_EQ_Outfit_Camp vampire` → **spawned a dressed vampire**; `!chaos_root` →
1958 REGISTERED. The console after the packtest showed four
`bg3se::lua::stats::FetchStatEntries(): Unknown stats entry type: Equipment/EquipmentSet/
EquipmentSets/SpellSet` lines and `!chaos_root` showed
`MakePolymorphicRef(): Found template of unknown type 'lightProbe'` — neither is a failure: the first
four are our own stats-census probe (blind on this SE build, GOTCHAS §5) and the second is SE proxying
a vanilla template type while it walks 34k of them. v3.99 stopped running the census under
`!chaos_packtest`/the give path; only `!chaos_packs` runs it now.

# 012. Testing clothing on multiple chars / types

logfile: 012-testing-clothing-on-multiple-chars-types.log

Owner ran the three pre-staged human ladders (v3.100) on the host tile, labelled:

- `!chaos_look guard CHAOS_EQ_Outfit_Camp` → **BARE = weapon only, no clothes** (so garment packs
  compose nothing on these human bodies either — the log's `BARE pack CHAOS_EQ_Outfit_Camp -> nil`
  agrees, and `nil` from an Osiris CALL means "not refused", not "worked": the eye is the only
  witness); **CITIZEN = normal clothes + weapon**; **GUARDA = weapon + armour + clothing**.
  All three had correct portraits in this run.
- `!chaos_look commoner` → **CROWD = clothes**, **RICH = finer clothes**; portraits shadowed.
- `!chaos_look harper` → **PATTERNED** and (from the guard run) **CITIZEN** look the same except
  CITIZEN carries a weapon; **GUILD = armour + clothes, no weapon**. All had portraits.

Verdict: every minted body arrived clothed — the six donor CVRIDs (`4047c801-…` crowd,
`6efa6e3e-…` rich, `d1f4b7e5-…` guard-crowd, `b447444a-…` citizen, `7b2a4fad-…` patterned,
`2f4005b0-…` Guild) are proven on a human-male parent — while the garment-pack route is dead for
these stems. v3.101 therefore promotes a role-appropriate proven body for all 11 remaining human
pool stems (only `UND_StoneCursed` stays probe-only for the owner's eye) and adds a guard so a bare
`!chaos_look` with 13 ladders no longer dumps ~27 actors on one tile.

Status: ** FIXED in v3.101** (installed) — the load log should now read
`chaos: pool dressed - 12 entries swapped to a CHAOSDRESSED template` (it said `1 entry` in this
logfile). Portrait: the shadowed face is not fixable by copying a donor attribute — none of these
vanilla donors carries a `Portrait` attribute at all.

Later runs (no log copied): `!chaos_look stonecursed` → "they all look like their name suggests"
(BARE bare, GUARDA armoured, CROWD civilian) → v3.102 promotes GUARDA for the Oathbound.
`!chaos_look guard` → 5 actors: **BARE ×2** (the two pool templates the fragment matches — Guard
Melee and Guard Ranger, each with its own rolled weapon), **CITIZEN ×1** (only the melee ladder has
it), **GUARDA ×2** (both entries' live bodies: armour + clothing + weapon). That is the expected
shape, not a bug: the BARE rows are pre-fix templates and never get spawned by the pool.

# 013. Encounter - second wave seems wrong (band 0-10%) on honour mode.

This is while playing on Honour.

From log:
"[CHAOS +00:18:53] encounter draw: second wave 10% (band 0-10%, difficulty baseline)"

Root cause (settled offline): the band was computed correctly — for the **baseline** profile. The
engine never detected Honour: `difficulty probe: baseline` appears in *every* captured log since
v3.74. The probe ran inside the `SessionLoaded` handler (+4 s), where Osiris DB reads are refused
("restricted context"), and `DB_HonorMode_Enabled` is only written by the vanilla `GLO_HonorMode`
goal off `LevelLoaded` (~+14 s here, cf. the `wild: gate OPEN WLD_Main_A` line); its fallback half
read `HEALTHBOOST_HARDCORE` off the host, which `_Hero` guarantees players never carry. So the
whole honour ladder (second wave 0-30, wave chance 60/cap 60, extra dice, chaos type, wild rate,
`CHAOS_HONOUR_BOOST`) has been dead in every session — obs #013 is the symptom, not a wave-math bug.

Status: ** FIXED in v3.103 — VERIFIED in play (2026-12-11)** — probe moved to `LevelGameplayStarted+3s`
+ lazy re-probe at roll points, the hard-status check now runs on mobs, and the evidence is printed
by `!chaos_status` plus the new `!chaos_diff`. The v3.103 session log shows both halves working:

```
[CHAOS +00:00:04] difficulty: baseline (lazy) - honour: DB_HonorMode_Enabled:Get refused - [string "ChaosReinforcements/Server/Common.lua"]:211: Attempted to read Osiris database in restricted context | hard: HEALTHBOOST_HARDCORE: no mob in reach to test
[CHAOS +00:00:31] difficulty: honour (LevelGameplayStarted+3s) - honour: DB_HonorMode_Enabled has 1 row(s) | hard: HEALTHBOOST_HARDCORE: no mob in reach to test
```

That is the intended shape: the +4 s read is refused exactly as GOTCHAS §3 now says (so a too-early
probe reports itself instead of lying for the session), honour is found the moment the level is up,
and `no mob in reach` at load is expected — the hard check only has subjects during a fight, and
honour short-circuits it anyway. First real fight of that session, honour ladder live:
`[CHAOS +00:01:51] encounter draw: second wave 6% (band 0-30%, difficulty honour)`.
The buggy capture (quoted above) is kept next to it as `013-encounter-second-wave-seems-wrong-band-0-10-on-h.log`.

logfile: 013-2-encounter-second-wave-seems-wrong-band-0-10-on-h.log

# 014. Reinforcements to a fight did not spawn

From log:
"[CHAOS +00:01:51] ================ COMBAT 9c1d44b4-8f0d-75ca-d466-031e27c9cdc7 STARTED ================
[CHAOS +00:01:51] encounter draw: second wave 6% (band 0-30%, difficulty honour)
[CHAOS +00:01:51] CombatStarted 9c1d44b4-8f0d-75ca-d466-031e27c9cdc7 TRIGGERED (chance 60%, difficulty honour) - the wave lands on round 2
[CHAOS +00:01:51] announce: A whistle carries from the treeline - help is coming.
[CHAOS +00:01:51] CombatRoundStarted IS FIRING - raw round 1 treated as round 1 (combat 9c1d44b4-8f0d-75ca-d466-031e27c9cdc7 )
[CHAOS +00:02:41] wild: no spawn - load grace ~53s left (camp events may still arrive - save could be at camp)
[CHAOS +00:03:41] wild: region -> WLD_Main_A
[CHAOS +00:03:41] wild: no spawn - host in combat
[CHAOS +00:04:42] wild: crime-region -> WLD_Main_A_d8a5e451-bc19-400c-b557-205b2192feb4
[CHAOS +00:05:42] wild: crime-region -> (nil)
[CHAOS +00:06:42] wild: no spawn - host CAMPED (TeleportedToCamp latched)
[CHAOS +00:07:42] wild: crime-region -> WLD_Main_A_d8a5e451-bc19-400c-b557-205b2192feb4
[CHAOS +00:07:42] wild: no spawn - host in combat
[CHAOS +00:08:42] wild: crime-region -> (nil)
[CHAOS +00:09:40] round clock: 9c1d44b4-8f0d-75ca-d466-031e27c9cdc7 -> round 2 (CombatRoundStarted raw 2) in combat 16
[CHAOS +00:09:40] wave scheduled: wave for combat 9c1d44b4-8f0d-75ca-d466-031e27c9cdc7 at round 2  
[CHAOS +00:09:40] round policy: combat 9c1d44b4-8f0d-75ca-d466-031e27c9cdc7 - party 9 -> escalation anchor round 3 (party-4 8, floor 3) - tier 1 windows in rounds 1/3/5
[CHAOS +00:09:41] Race static sample written to profile file Chaos_race_dump.txt"

However, no spawns ever happened.

Since it referenced a second logfile (Chaos_race_dump.txt) I've copied that in here as: 014-Chaos_race_dump.txt
(that file is ours, not the game's: `discover()` writes one Race static sample per session to keep the
combat log readable — it is a side effect of the delivery attempt, not an error.)

Root cause: the wave WAS rolled and DID arrive at its round, then the patrol guard cancelled it —
`party: 8 enemies: 19` followed by `fight vs our own patrol - no reinforcements` (twice: the round-2
opening wave and the round-3 escalation wave). The guard asked
`e.fac == WILD_EVIL_FACTION`, but `Evil NPC_64321d50-…` is vanilla's *generic* evil-NPC faction
(vanilla assigns it itself: `SetFaction(_Druid, (FACTION)Evil_NPC_64321d50-…)` at
`Gustav/.../Act1_DEN_DruidAttack.txt:2072`) — every Duergar and the drow Absolute Guard in this
Underdark fight carried it, so the first enemy matched and the fight read as one of our own patrols.
The 19 "enemies" are the other half of the picture: the stolen-goods brawl rosters the goods too
(potions, torches, bombs, mushroom piles, toxic walls, decoder fireflies), and each of those got a
`CHAOS_HONOUR_BOOST`. Knock-on: the cancelled opening wave still counted as a wave, so the escalation
wave paid `strength -15% -> 20%` for help that never came.

Status: ** FIXED in v3.104** (installed, awaiting owner re-test) — ownership is registry + our own
`CHAOS_Spawn` tag only (rebuilt on load from the `SpawnNames` ledger), the cancel now prints which
channel matched, non-characters are filtered out of the roster via `Osi.IsCharacter`, and only waves
that actually spawned count against the ladder. Harness: `tools/sim_ownership.py` (18 checks).

logfile: 014-reinforcements-to-a-fight-did-not-spawn.log

# 015. Wild tiefling team spawned completely naked (AC + weapons fine)

A wild group of 4x tiefling (small party) - all with proper AC and equipped weapons, but all
completely naked. Log shows it was a wild "team mode" pack (group 18): 4x CHAOST_*_tiefling_m
(fighter brute / ranger / cleric / rogue) that correctly received equipment packs.

Root cause: the CHAOST team templates stamp a per-race baked body (RACE_VISUALS in gen_teams.py),
and tiefling_m was stamped with PLAYER character-creation bodies (Tieflings_Male_Asmodeus_Player
/ _Player_Strong = naked base mesh) because NO vanilla male tiefling Guard_* template carries its
own CVRID (they inherit the naked BASE_Tieflings body). Every other race uses a clothed Guard
body, which is why only tiefling teams were affected.

Fix path: probed candidate clothed tiefling bodies live with a !chaos_look TieflingTeam ladder
(BARE / CIV-ASM / CIV-MEPH / ROBE / GUARD-F - all spawned and rendered as labelled). Owner verdict:
GUARD-F (the female Asmodeus Guard_Ranger armoured body, the only armoured tiefling body that
exists) is the only one that reads as a fighter - approved, female silhouette on the male
templates included.

Status: ** FIXED in v3.106** (installed 2026-12-17) - RACE_VISUALS["tiefling_m"] now stamps
logfile: 015-wild-tiefling-team-spawned-completely-naked-ac-w.log
`d358b064-…` for melee/ranged/caster; all 178 tiefling_m templates verified in the installed pak
(178x new CVRID, 0x old player bodies). Side effect: gen_teams.py regen re-rolled the cleric/druid
spell kits (by design - every regen re-rolls). Owner to confirm on the next wild tiefling team.
See GOTCHAS §5.

# 016. Wild spawns inside Ebonlake Grotto (Myconid Colony hub)

In the Underdark, at the big hub (Ebonlake Grotto / Myconid Colony), wild spawns keep
happening - also inside the colony itself. Owner teleported there and got spawns live
(5x Fiend pack at map (74,-53), then 6x Beast at (137,-123)).

Root cause (found from the level data, not just the log): the Underdark shares WLD_Main_A
with the surface - entering the colony fires NO LevelLoaded, so the level gate stays OPEN.
The colony's crime-region trigger S_UND_MyconidCircle_CrimeRegion (MapKey d8a5e451-...,
~90x76m polygon around (79,-100)) has an EMPTY TriggerRegion attribute, so the engine
names the region by fallback: WLD_Main_A_d8a5e451-bc19-400c-b557-205b2192feb4 - which
matched no safe pattern (only _DEN$ and CAMP existed).

Status: ** FIXED in v3.107** (installed 2026-12-17) - "d8a5e451" added to
logfile: 016-wild-spawns-inside-ebonlake-grotto-myconid-colon.log
WILD_SAFE_CRIME_PATTERNS in Wild.lua. Rolls now stop while the host is inside the
colony's crime-region polygon; the outskirts outside the polygon still roll (same
granularity as the DEN carve-out). Owner to verify the colony edges in play; if the
outskirts still spawn inside the visual hub, the next step is a position-based gate.
Note: tools/sim_wild_monitor.py is broken PRE-EXISTING (Ext.Vars mock stale, fails on
committed code too) - not caused by this change; all other 12 sims green.

# 017. Reinforcement during fights feels almost guranteed to arrive on round 3

logfile: 017-reinforcement-during-fights-feels-almost-gurante.log

# 018. Adding nemesis party

logfile: 018-20-adding-nemesis-party.log

Playtest 018-8 (v3.115, party 6 / level 7, `trigger ambush`): automatic
triggers correctly gated at 13% XP (3611/27337); 4 of 5 members died and
completed the resurrect->flee->despawn chain; Grimjaw the Twice-Dead
survived outside the walkable area ("No path") and kept the one-party gate
blocked even after COMBAT ENDED. Owner rule: despawn living members when
the player leaves combat (fleeing is a valid strategy, no budget refund)
-> shipped v3.116 (1 s combat-state poll, true->false edge only).

Playtest 018-9 (v3.117, **VERIFIED**): the forced ambush logged "no
pathable spot - FORCED spawn fails open" (WildFindSpot found nothing in
that area; the automatic channel would have skipped the heartbeat there
instead). The party spawned on top of a wild encounter (wisps); only the
wisps were hostile to the player (nemesis party yellow/neutral). The player
fled mid-fight; the 11-participant combat ran rounds 2-9 WITHOUT the player
and ended by itself at +13:51 (round clock kept logging after the flee -
the engine finishes fights outside the player's sphere of influence,
owner's guess CONFIRMED). No nemesis member died (0 Died lines) - the
party was left victorious. When the owner circled back in stealth the
nemesis party was RED/hostile - engine-driven hostility (pulled into the
fight / retaliation), NOT our aggro code (no AGGRO log line, no
SetFaction(EVIL) from Nemesis.lua). Because our aggro never fired, nemAmbush
stayed in the waiting state -> the disengage cleanup correctly skipped them
(waiting parties are skipped by design) -> the 20 min TTL swept all 6
members at +21:09 ("gate reopened"), exactly as designed. To see the v3.116
disengage despawn fire, the party must aggro via OUR code (walk within 12 m
of the centre), then flee. Edge case parked in backlog: a waiting party can
become ENGINE-engaged (dragged into others' fights) while nemAmbush stays
set - only the TTL cleans that up; possible refinement: heartbeat checks
member IsInCombat and treats it as engaged. Save+load ledger-restore test
pending (owner starting log 018-10).

Owner addendum (same log): to provoke the party the owner SHOT and
damaged ONE member before fleeing (still yellow at that point; no kill,
no Died lines). On return in stealth the party was red - the engine's
retaliation to the player's attack, not mod aggro (owner hypothesis: without
the shot they would have stayed yellow). So PLAYER-PROVOKED engagement also
leaves nemAmbush set: fleeing after provoking does not despawn the party,
TTL only. The proposed member-IsInCombat heartbeat check covers both
engine- and player-provoked engagement with one rule - **owner chose
"implement the check" -> shipped v3.118** (scenario 39; retest: provoke a
waiting party, watch for "engaged by others/player" in the log, then flee
-> living members despawn when combat ends).

Playtest 018-10 (v3.117 save -> v3.118 load; owner clarification): the
owner did not capture the pre-save session. After load they ran no console
spawn and engaged the nemesis party that BG3 restored from the save. This
confirms the actor-persistence half of the test: temporary actors can survive
save/load (GOTCHAS), and the log also shows a CHAOST corpse in the load pass.
It does NOT verify the trigger ledger. The post-load heartbeat logged a fresh
`level 7 -> encounter budget 2` at +00:00:26, with no restore line. A forced
`trigger ambush` bypasses the gate and never spends; if no automatic gate ran
before the save, there was no trigger row to restore. Without the pre-save
log we cannot distinguish that from a failed ledger write/read.

Separate load gap found by code inspection: `SessionLoaded` clears
`NEM_ACTIVE`, `FLEE_ARMED`, and `nemAmbush`, but there is no nemesis adoption
pass for restored actors. Thus a saved party can be visible and engageable
while the mod considers it inactive: no one-party gate, TTL/disengage cleanup,
or death->resurrect->flee chain for those members. Next probes: (a) capture
pre-save log, initialize/spend through an automatic gate, save with no active
party, then verify `trigger state restored from ledger`; (b) after load, run
`!chaos_nemesis status` and compare `active this session` with the visible
party before designing active-party adoption.

Playtest 018-11 (v3.118, restored active-party save; owner ran status then
quit): status loaded a 7-member roster and reported
`active this session: 0 alive / 0 dead`. Since the owner loaded a save where
the nemesis party was active, this confirms the restored actors are not
adopted into `NEM_ACTIVE`; the empty registry is the direct status witness.
The heartbeat also rolled a fresh level-7 budget 1 at +00:00:25. That remains
a separate, inconclusive ledger test: there is no pre-save log, and forced
routes may never have written one. Next: the planned older-save ledger test;
active-party adoption is now a confirmed code gap, not just a hypothesis.

Playtest 018-12..14 (current pak, three-save chain): 018-12 loaded an older
save with no active nemesis party, let the heartbeat roll level-7 budget 2,
then saved. 018-13 loaded that save and rolled budget 2 again at +00:00:26;
it then used forced `trigger ambush` (5 members, no budget spend) and saved.
018-14 loaded that save and, during restored combat, rolled level-7 budget 1
again at +00:00:15 instead of restoring a row. With the owner confirming the
same save chain, this is a real trigger-ledger persistence failure, not an
inconclusive forced-spawn test. Code inspection finds the likely cause:
`ChaosNemesisTrigger` is absent from both bootstrap mod-variable registration
lists (and its fallback user variable is not registered either), while SE
requires registration before save deserialization. v3.119 now registers the
mod variable on both bootstraps and maps/registers `ChaosUL_NemesisTrigger` for
the fallback backend; `tools/sim_bootstrap_vars.py` failed **4/12** before the
fix and passes **12/12** after it. v3.119 is committed, packed and installed;
repeat this chain after a full BG3 restart/load (live retest pending). The
separate restored-party adoption gap from 018-11 remains open.

Playtest 018-15..16 (v3.119, owner same-save chain): 018-15 loaded an older
save with no active nemesis party; the heartbeat rolled level-7 budget 2 at
+00:00:25. Forced `trigger ambush` spawned 8 at +00:01:53 and explicitly said
`budget spends on aggro`; no `trigger spent` line occurred. 018-16, after a
full BG3 restart/load, restored `budget 2 spent 0` at +00:00:26. This is a pass
for v3.119 registration and initial-row read/write persistence, not for spend
persistence: forced routes never spend. A valid spend retest must use an
automatic ambush/crash and log `nemesis: ... trigger spent` before saving. No
adoption/status evidence was captured in 018-16; the 018-11 active-party
adoption gap remains open.

Playtest 018-17 (v3.119): a seven-member ambush was fought to completion
(rounds 1-6). All seven members completed `Died -> Resurrect -> Invulnerable ->
flee -> SetOnStage(0)`; combat ended and subsequent gates no longer reported an
active party. The roster retained the prior names and the size-6 party rolled 7.
However, this appears to be another forced `trigger ambush`: the preceding
automatic gates were below 0.34 XP, aggro logged at +00:01:55, but no
`nemesis: ambush trigger spent` line appeared. Thus this verifies the
combat/death chain, not automatic budget spending or spend persistence. Next
valid ledger test after v3.120: let the automatic gate fire at >=2% XP, aggro,
confirm `trigger spent`, then save/reload.

Playtest 018-18 (v3.120): the automatic ambush fired and logged
`nemesis: ambush trigger spent ( 1 / 2  this level )`. After the owner shot and
engaged Vorhax the Cruel, the combat log showed only 3 participants; the other
living nemesis members did not all enter combat. The owner also noted that
Moloth the Mad Prophet had the shadowed fallback portrait while the other
members had proper portraits. Fleeing ended combat and all 7 living members
despawned. v3.121 implements whole-party aggro for the player-provoked path
(with an unrelated nemesis/wild brawl left alone) and explicit halfling icons;
live whole-party and portrait verification is pending after a full BG3 restart.
The post-load spent-ledger check and the separate restored-party adoption gap
remain open.

Playtest 018-19 (v3.121, six-player party): the automatic ambush rolled five
members and spent its budget, but the combat log shows combat starting with only
2 participants at +00:18:57. The owner shot one member; one additional member
joined initially, while the remaining members joined only after the owner moved
closer. The log has no per-member aggro diagnostics or proximity `AGGRO` line,
so the later join mechanism is not established. Moloth's halfling portrait now
works. v3.122 is a probe-only build for the next live test: read combat join
state, try the explicit `EnterCombat` route with `probe join`, and capture a new
018-20 log; do not overwrite this raw log.

Playtest 018-20 (v3.122, six-player party, seven-member ambush): at +00:03:02
four members (Grimjaw, Malreth, Vhalder, Thulsa) were in the combat. Uzzak and
Thanvur read `IsInCombat=0`, `CanJoinCombat=0`; Skarn read `0/1`; all group IDs
were empty. The engine reported 7 m enter range and 8 m group-join radius. At
+00:03:47 `probe join` sent `SetCanJoinCombat` and `EnterCombat` to all three,
but their immediate readbacks were still `IsInCombat=0` and no combat GUID. At
+00:04:06 all seven read `IsInCombat=1` with the same combat GUID. No
`EnterCombatFailed` event lines were recorded. The owner visually saw Skarn
join and Uzzak/Thanvur run in the opposite direction near a narrow bridge; the
final flags do not establish that they physically joined. v3.123 adds position,
distance, actual combat-party enumeration, and a separate shared-group probe;
capture the next result as 018-21.
