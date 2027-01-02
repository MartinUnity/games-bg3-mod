# Console command reference (ChaosReinforcements)

In-game Script Extender console: press **~** (tilde) during a game session.
Commands below are ours; anything **without** a `!` is executed as raw Lua — on the
**client** VM, not the server (Osi calls proxy, but mod globals and mod root templates
are invisible there; see §4).

**Where output goes:** every command logs through our `log()` into the profile file

```
…/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log
```

not into the console window — watch it live with

```bash
tail -f "/home/martin/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Script Extender/ChaosReinforcements.log"
```

Once the containing pak is installed, commands work without re-packing; force overrides are
memory-only (cleared on game restart, nothing persisted). Newly added commands still require
the approved build/install noted in their entries.

## 1. At a glance

> **Probe gate (OBS042, owner 2026-12-31):** `!chaos_despawnprobe`, `!chaos_identityprobe`,
> `!chaos_tagprobe`, `!chaos_tagprobe2`, `!chaos_scaleprobe` and `!chaos_xpprobe` are gated by the
> code-only global `PROBES_ENABLED` in `Server/Common.lua` — flip that one line and
> repack to enable/disable all of them; NOT console- or in-game-overridable by design.
> Working branches keep it `true`; released paks ship with `false`. Read-only
> inspectors (`!chaos_kit`, `!chaos_log`, `!chaos_gear`, `!chaos_status`, `!chaos_camp`, `!chaos_crimeprobe`) are NOT gated.

| Command | What it does | Skips which gates? |
|---|---|---|
| `!chaos` | Force a **reinforcement wave** into the current fight right now | explicit test route: skips the trigger roll and automatic crime-geometry/final-placement gates |
| `!chaos_status` | One-shot snapshot of both engines (see §3.2) | nothing, read-only |
| `!chaos_camp` | Read-only camp/load witness: persisted `WildAtCamp`, normalized host key/latch, quiet window, and bounded session event trail (§3.2a) | nothing, read-only |
| `!chaos_crimeprobe [x y z]` | Read-only crime-trigger witness: enumerates live `ServerCrimeRegionTrigger` entities, resolves trigger GUIDs, and tests the host or an exact point through `PositionIsInTrigger` (including SE callable Osi proxies; negative/comma coordinate forms accepted) (§3.2b) | nothing, read-only |
| `!chaos_up` | How many wild packs are up right now (0-3) — one line each: alive/total, type, faction, map coords, distance from the host, which clock ends it (v3.105) (§3.16) | nothing, read-only |
| `!chaos_diff [tier]` | Probe the game difficulty and print the **raw evidence** behind the tier + the live ladder; `honour\|tactician\|baseline` forces a tier (memory-only), `auto` clears it (§3.15) | nothing, read-only unless forced |
| `!chaos_wolf` | Spawn one vanilla wolf at the host (spawn-primitive smoke test) | n/a (direct spawn) |
| `!chaos_root` | Count our CHAOST_* root templates registered in the live game (**expect 1958**) | n/a, read-only |
| `!chaos_packtest [PACK] [TARGET]` | obs #007 A/B + look-set probe: spawn one CHAOST L4 fighter_brute at the host (TARGET = race token, default `dwarf_f`) — or, since v3.93, one CREATURE from `CHAOS_DB` (TARGET = stats name/id substring, e.g. `vampire`, or a full template id) — then apply an equipment pack post-spawn (default `EQP_Duergar_ScaleMail`); `PACK=none` skips both the pack and its stats witness for direct exact-root render inspection (not natural-roll or production-`EquipMob` proof); v3.89 says up front whether a real pack exists in the loaded stats; v3.93 also logs the spawn's race + default equipment set | n/a (direct spawn) |
| `!chaos_look [n\|fragment] [PACK]` | Labelled visual probe: spawn the bare template plus every minted `CHAOSDRESSED_*` variant from `tools/gen_look_templates.py`, log CVRID / VisualTemplate / spawn-time Equipment, and say whether the entry is live or probe-only (139 filters: 115 live pool mappings — 13 pre-obs043 + 89 promoted obs043 roots + 13 obs043 cycle2 roots (11 DwarfF role-mapped + BASE_Dragonborn + BASE_Kobolds) — + 24 probe-only rows; the 14 obs043 body-family ladders `GithM`/`GithF`/`HalflingF`/`HalflingMGuild`/`HalfElfM`/`HalfElfMDrow`/`DwarfM`/`HumanF`/`TieflingM`/`TieflingF`/`ElfMCommoner`/`HalfOrcCommoner`/`GnomeCommoner`/`GoblinCommoner` are now LIVE with their eye-tested winners, and 75 per-root filters follow the scheme `<Family><Faction><Role>` e.g. `GithMGuardCaster`, `HalflingFZhentarimCaster`, `DwarfMGuardRanger`, `HumanFGuildMelee`; obs043 cycle2 (2026-12-31) added the `DwarfF`/`Dragonborn`/`Kobold` ladders, now LIVE with owner-confirmed winners (DwarfF role-mapped Melee→DEFENDER / Ranger→RANGERB / Caster→CASTERB, Dragonborn→CHAINMAIL-M, Kobold→MELEE) plus 10 per-root `DwarfF<Faction><Role>` filters; `H2IconFemale` remains idx 125; obs056 appended seven probe-only `H3*` filters at idx 126–132; obs057 source appends four probe-only `H4*` paired-portrait filters at idx 133–136 (installed dev `6409ca5f…`); obs061 source appends three probe-only `H5*` exact-root REFUGEE-control/HARPER filters at idx 137–139 (**installed dev `3a15ab7f…`; obs063 direct-root clothing/mechanics pass 3/3; natural-production proof and portraits open**) — use names/fragments, not numbers); optional 2nd arg gives every actor a post-spawn pack as a regression check, **not visual proof** (§3.10c) | n/a (direct spawn) |
| `!chaos_packs [PATTERN]` | dumps the equipment-set names our stats masters declare to `Chaos_equipment_sets.txt` — **the census/witness is dead on this SE build**: `GetStats` knows no `Equipment*` type and `Ext.Stats.Get` returns nil even for vanilla `EQP_Robe`, so it always prints `CHECKED 0` (v3.89, obs #009; witness removed v3.95) | n/a, read-only |
| `!chaos_toggle wilds\|reinforce` | Flip an engine on/off (same as the two option shouts, which live behind the settings panel) | n/a |
| `!chaos_menu [on\|off]` | Open/close the **Chaos settings panel** from the console (v3.91); argument-less prints OPEN/CLOSED + the host guid (§2) | n/a |
| `!chaos_force …` | Targeted wild-mode test overrides: spawn chance, creature type, tier (§3.6) | chance roll + region theme + faction roll only |
| `!chaos_rename <text>` | Rename the host character (flavor escape hatch) | n/a |
| `!chaos_leak [temp\|perm\|kill\|persist]` | Spawn one equipped mob at your feet, then delete it (or kill + reap, or leave it for a save/reload) and log what happened to each item — the "does despawning leave the gear?" probe (§3.8) | n/a (direct spawn) |
| `!chaos_despawnprobe [control\|incombat\|prims]` | v4.1 investigation probe (docs/despawn-all-switch.md §4/§8): does `Osi.RequestDeleteTemporary` work on an IN-COMBAT `_Temporary` actor? Spawns an untagged/unregistered temporary wolf at the host (E8b template + faction pair), `incombat` (default) adds SetFaction(EVIL) + SetHostileAndEnterCombat, waits 2 s settle, logs IsInCombat, calls RequestDeleteTemporary, readbacks (IsDestroyed/IsInCombat/position/HP) at +1 s/+3 s, RESULT line, ladder cleanup if still alive. `control` = no combat (proven route), `prims` = dump candidate primitive types only. WARNING: incombat mode spawns a hostile wolf - run somewhere safe | n/a (direct spawn) |
| `!chaos_despawn [nocorpses\|nonemesis]` | **Despawn everything this mod spawned** (v4.2, docs/despawn-all-switch.md §9): wild packs (tracked + adopted), reinforcement leftovers in the spawned registry, nemesis party members (disarmed + fully reset FIRST so the death→resurrect→flee chain cannot undo the sweep), our corpses (body takes its loot), and loose gear our mobs dropped. One delete path (`RequestDeleteTemporary`, `SetOnStage` fallback), dedup by raw guid, host skipped; registries + ledgers cleared so a save/load cannot resurrect or double-count. Toast + log summary. `nocorpses` keeps our bodies (lootable), `nonemesis` leaves the nemesis party alone. Vanilla actors are never touched — every guid comes from our own registries/ledgers. Also on the settings panel as **Chaos: Despawn All** (§2) | n/a (direct delete) |
| `!chaos_persist [spawn\|status\|clear]` | Persistence probe (v3.58): spawn one CHAOST mob at your feet, record `guid\|templateId` in a savegame-persistent string, then report ALIVE/GONE per recorded actor on later loads — settles "does a `_Temporary` actor survive a save?" and proves the ledger itself persists (§3.9) | n/a (direct spawn) |
| `!chaos_kit [guid]` | Live kit inspector (v3.73) — what the **engine** thinks a mob is: level/HP, post-progression abilities, the shipped kit from the stat's `DefaultBoosts`, then the live spellbook + action resources (§3.10) | nothing, read-only |
| `!chaos_gear [guid]` | Read-only actual-equipment witness (obs028): host by default or a specific GUID; logs identity + default equipment set, every weapon/armor slot as item GUID + `Osi.GetTemplate` template, EMPTY vs ERROR, and independent weapon/shield API controls (§3.10d) | nothing, read-only |
| `!chaos_identityprobe [radius]` | Read-only registered **server-VM** identity/enumeration probe: API types, host passive/tag controls, registry positive control, ServerCharacter/around-position/UUID-map/variable scans, handle→GUID routes, raw nil/0 shapes, bounded errors and samples. Writes `Script Extender/Chaos_identity_probe.txt` (default radius 30, scan cap 5000, sample cap 25) (§3.19) | nothing; report + mod log only |
| `!chaos_log [all]` | Read-only deterministic spawn-registry dump to `Script Extender/Chaos_spawn_log.txt`: canonical GUID union of eight in-memory/persistent sources, aliases/groups/names, live HP/abilities/statuses/spells/stats/gear. Host skipped; name ledger is **not** leader proof; no `leaders` filter (§3.19) | nothing; report + mod log only |
| `!chaos_tagprobe <guid>` | **MUTATING OBS034 diagnostic — local commit `bd841a2`, NOT installed / approval pending.** On one explicit **living, registered, non-host mod spawn**, persists a report before writing, tries the hardcoded GUID-suffixed candidate `CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3`, reads full/raw `IsTagged` + actual `Tag.Tags`, then synchronously `ClearTag`s before any timer; +500ms/+2s cleanup readbacks with at most one retry (§3.20) | one candidate SetTag/ClearTag pair (plus bounded cleanup retry) on that actor only; no spawn/delete/save/status/gear/level/faction/registry writes |
| `!chaos_tagprobe2 <guid> [readonly]` | **MUTATING OBS035 diagnostic + READ-ONLY witness mode — INSTALLED (install-3/4); obs 036/037 live.** Mutating mode: one explicit **living, registered, non-host mod spawn**, report-before-write fail-closed, IsTagged controls, SetTag arity discrimination on a nonexistent GUID, unknown-candidate + known-tag writes with async-aware cleanup (§3.21). `readonly` mode: **zero writes**, skips the registry gate (works on reloaded/unregistered actors), dumps component scan + candidate IsTagged full/raw + legacy bare-name contrast to a SEPARATE report `Chaos_tag_read.txt` (§3.21) | mutating: one supervised write/clear cycle on that actor only; readonly: nothing |
| `!chaos_scaleprobe <sub>` | **OBS042 scale-design probe — INSTALLED 2026-12-31 (owner-approved, BG3 closed); branch `feat-scale-probe` (restore v4.9 from `build/obs042-scale-probe/pre-install/` after testing).** Non-humanoid scaling feasibility: `spawn` (neutral probe boar at host + baseline readback), `read`, `str`/`stack`/`con`/`hp`/`ownerlvl` (apply one CHAOS_PROBE_* status + auto-readback at +600ms), `ea`/`eastatus` (grant ExtraAttack via proven Osi.AddPassive / unproven status-Boost UnlockPassive candidate), `hostile` (EVIL + combat — owner watches the combat-log attack roll AND attack count per round), `vit` (READ-ONLY Vitality/Ext.Stats/entity-component discovery), `cleanup` (delete probe mob) (§3.22) | probe statuses + one neutral spawn/delete on the probe mob only; vanilla actors never touched |
| `!chaos_xpprobe <sub>` | **XP-reward tier probe — obs044 rounds 1-3 ALL RAN (logs 044-/044-2-/044-3-limit-xp-options.log): mechanism CONFIRMED (spawn-time snapshot, pre-spawn swaps work on CHAOST + vanilla entries, snapshot copy ASYNC so windows need a delayed restore); the XP-tier FEATURE is built on the same branch (Server/XPTier.lua, `!chaos_tune xp` / Shout_CHAOS_TuneXP) — see HANDOVER top entry.** `status` (read-only: host level, party `entity.Experience` fields, reference entry XPReward), `run <miniboss\|zero\|boss\|combatant\|custom> [rung 1..12] [pre\|post]` (pre = swap the deterministic CHAOST_fighter_brute_L<rung> entry BEFORE CreateAtObject + GetStatString verification — the decisive round-2 path; post = round-1 behavior, default), `van <reward>` (pre-spawn swap on the vanilla Boar entry around a BOAR_A spawn — full-coverage route test). Every run: neutral probe mob at host, 1-HP setup, hands-free auto-kill, party TotalExperience deltas at kill+0.5s/+2s/+5s, original Guid restored, corpse deleted; busy guard + 30 s watchdog. Round-2 runbook: `run miniboss 1 pre` (+20 control) → `run zero 1 pre` (expect +0) → `run custom 1 pre` (expect +7) → `van zero` / `van custom` (boar vs Pack baseline). ⚠️ swap is GLOBAL on one entry for the run window — out of combat, no active teams | one neutral spawn/kill/delete + a seconds-long global XPReward swap on ONE entry (always restored); vanilla actors never touched |
| `!chaos_rounds` | Round clock snapshot (v3.83): open combats, their round number and **which source drives it** (`osiris` vs `turns`) (§3.11) | nothing, read-only |
| `!chaos_round [n]` | Push the open combat's round clock n rounds (default 1) — tests round-gated arrival + escalation without fighting them (§3.12) | the rounds themselves; gates still respected |
| `!chaos_toast [ms] [text]` | Fire an IMGUI toast on demand — checks the channel, the wording width and the stay length (v3.83) (§3.13) | n/a (direct announce) |
| `!chaos_tune [knob] [index]` | Live number tuning (v3.91 knobs, v3.92 numbers, v4.8 nemesis tier, v4.8.1 Off position + console-only wave knobs): list the current values, step a knob, or set one exactly — knobs `chance\|round\|ladder\|odds\|size\|nemesis\|xp`; `!chaos_tune reset` reverts the difficulty (§3.14) | nothing — it changes the numbers the next roll uses |
| `!chaos_tune_next <knob>` | Same single step as the panel shout casts (wrap included); for the wave knobs (no panel shout since v4.8.1) this is the shout equivalent | as above |
| `!chaos_pathprobe [m]` | v3.112 reachability witness (source-proven pattern, GOTCHAS §2; PROVEN live + shipped as the v3.113 pocket guard): pathfinds the host to a point N metres east (default 30 = the wild ring, positive control) and 300m straight up (negative control) via `BeginPathfindingImmediate` + `FindPath` (which returns `GoalFound`), logging FindPath/GoalFound/SearchComplete/DestinationReached/ErrorCause/waypoint count (§3.17) | nothing, read-only |
| `!chaos_nemesis [status\|probe [join\|group]\|force [N]\|fleetest [kill]\|reptest [probe\|evil]\|trigger [explore\|ambush\|crash]\|reset]` | **Variant gate** (CHAOS_VARIANT stamp, dual-release-plan §8): v4.4 dev-only'd the party as a P1 hotfix (town/safe-place spawns); **2026-12-30 enabled on dev + extended** (core stays out) behind the shared location gate (`ChaosLocationGate`, the wild rules — §3.22) and the Easy/Normal/Hard tier knob (§3.14). On core paks every spawn route still refuses with a log line via the `nemesisEnabled()` gate. Recurring-nemesis-party MVP + phase-3 probe (packed+installed 2026-12-18, obs #018 fixes in): status prints the `ChaosNemesis` ledger roster + current party size; `probe` dumps the XP getters + `DB_Players` counts + tutorial-level flag + live XP values from `entity.Experience` (Total/CurrentLevel/NextLevelExperience — the phase-2 XP/party-size probe), raw arity-2 `DB_Is_InCombat` rows (both columns, for authoritative participant readback) and combat-join readbacks (`IsInCombat`, `CanJoinCombat`, `CombatGetGuidFor`, `GetCombatGroupID`, enter/join radii); `probe join` is a console-only probe that tries `SetFaction(EVIL)` + `SetCanJoinCombat(1)` + `EnterCombat` on every living active member and logs immediate readbacks (rerun `probe` after ~8s for settled state (018-24: immediate reads can still be 0/nil)); `probe group` is the separate vanilla shared-group route (`SetCombatGroupID` + `SetCombatGroupAndEnterCombat`) with the host group left unchanged; combat probes also dump positions, host distances, and actual combat-party enumeration; `force [N]` spawns N roster members at the host now (default = party-size row of the owner's size table; pre-fix members spawn via same-build template substitution); **every spawned member is armed with the phase-3 death→resurrect→Invulnerable→flee-sprint→despawn chain** (500 ms IsDead poll, flee point fixed at arm time = host + 25 m on X; sprint ordered TWICE +4.5 s apart per the MMM timeline, random corny overhead line at the first order, despawn ~8.5 s after death); `fleetest [kill]` spawns one neutral body on top of the host (1-HP setup after a 1 s settle) and arms the MMM death→resurrect→Invulnerable→flee-sprint→despawn chain, driven by a **500 ms IsDead poll** (the Died event never fires for our spawns; load-time listener kept as backup) with per-step logging (`kill` = hands-free auto-kill after 3 s); `reptest [probe|evil]` spawns three passive bodies around the host — chaost (CHAOST class-build), poolguard (vanilla pool Duergar Guard Melee, the same template CHAOST uses as its dwarf_f donor) and wolf (negative control) — and maps faction reads: `Osi.GetFaction` WORKS + `Osi.IsDead` logged every round (obs #018-4/5), `entity.Faction` field values are dumped, and `evil` mode additionally SetFaction(EVIL) on chaost + poolguard (wolf stays neutral control) with a 2 s delayed re-probe (GetFaction can be stale after SetFaction); owner kills the bodies, watches for floating reputation text, then `reptest probe` re-reads host + all guids; `reset` clears the roster ledger **and the per-level trigger ledger** (`ChaosNemesisTrigger`, so save+load cannot re-roll or refund the budget); `trigger` dumps the per-level encounter budget + channel flags + live `current/effective LevelN` XP progress and total (restored from the ledger on load; `NextLevelExperience` mirrors Total and is not used as the requirement), and `trigger explore` / `trigger ambush` / `trigger crash` force a channel spawn — console test routes that bypass the XP/budget/camp gates like `force` and spend no budget. Automatic channels: **exploration rolls d100 after the shared gates — 80% visible / 20% hidden ambush**. Both variants spawn 30–40 m out, aggro at 12 m, and spend one shared out-of-combat slot on engagement (a waiting party found with any member IsInCombat also counts as engaged - spends and clears the waiting state so fleeing despawns them); visible exploration has no AMBUSHING/INVISIBLE/CanJoinCombat 0/detect roll, while hidden ambush keeps the 20 m Perception reveal. Crash keeps its own slot and spends at spawn; the exploration centre is pathable-only via Wild.lua's exported `WildFindSpot` (walkable + reachable, v3.113 pocket guard); v3.125 additionally validates the exact centre and every member's jitter with `WildValidateSpot`, skips automatic invalid centres, and uses the host as the forced-test fallback; the current candidate adds bounded final-position crime verification (3 s first attempt, stable near-target reads) with temporary-actor rejection cleanup, while force routes retain diagnostic-only placement reads; v3.126 automatic aggro also sends `SetCanJoinCombat(1)` + `EnterCombat` for members outside combat (018-24), without issuing a new explicit join for members already fighting; a party left out of combat is swept after a 20 min TTL so the one-party gate reopens | `force` and `trigger explore\|ambush\|crash` are explicit test routes that bypass the tutorial and automatic crime-geometry/final-placement gates (nemesis variant/Off gates still apply); `fleetest`/`reptest` are direct probes and bypass the tutorial gate; automatic exploration/crash channel slots are gated by tutorial/XP/budget/camp/load-grace/crime geometry |

## 2. Non-console equivalent

**The settings panel** (v3.91, extended by v3.92, slimmed by v4.8.1): one toggle passive button — **"Chaos: Settings
Panel"** — sits on the **host character's** action bar (granted automatically). Toggle it ON and
five shouts appear next to it: the two switches (`Chaos Wilds`, `Chaos Reinforce`),
`Chaos Tune: Nemesis Tier` (cast = one step up, wraps after the highest; **its name shows the
current setting**, e.g. "Chaos Tune: Nemesis Tier (current: Normal)" — v4.8.1 runtime loca
override), `Chaos Tune: Revert To Defaults`, and **`Chaos: Despawn All`** (v4.2 — one cast
removes everything the mod spawned, same as `!chaos_despawn`; §3.18). The five wave tuning
knobs (Wave Chance / Arrival Round / Escalation Waves / Ladder Odds / Wave Size) were
**removed from the panel in v4.8.1** (owner: clutter) — they stay fully drivable from the
console via `!chaos_tune` (§3.14). Toggle OFF and the shouts vanish; the values stay. Opening
the panel toasts the current
numbers (`ceiling 10% | grace round 2 | cooldown 30 | ramp 0.8 | wave size 1x | nemesis tier
Normal`, `*` marks the bent ones), and every tuning cast toasts the new value (§3.14).
Same state as `!chaos_toggle` / `!chaos_tune`; `!chaos_menu on|off` drives the same panel from the
console, which is also the recovery route if the passive ever fails to grant — the shouts come from
the panel *status*, not from a learned spell. Built entirely from vanilla stats (toggled passive →
`ApplyStatus` → `UnlockSpell`), no UI code: see GOTCHAS §4.

## 3. Commands in detail

### 3.1 `!chaos` — force a reinforcement wave
Runs the reinforcement engine against the CURRENT combat immediately:
`wave: type … budget …` lines follow, waves spawn ~1.5 s after the command.
Use mid-fight to test composition (TEAM mode, leaders, gear). Bypasses the per-combat
chance roll AND the v3.83 arrival round (`waveRound`), so it lands on the spot; if the
combat already ended in the meantime the wave stands down instead of spawning
(`wave stood down:`). If no fight is active, `discover(nil, …)` classifies nothing —
it acts like a no-fight call (pool fallback), so call it DURING a fight.

### 3.2 `!chaos_status` — pipeline snapshot
Three lines (v3.74 adds the difficulty profile to both; v3.83 adds arrival/escalation knobs
and a line from the round clock; v3.103 adds the probe-evidence line):
```
status: difficulty honour | level WLD_Feycross_Crossroads | misses N combats seen M armed 1 waves pending 0 | wave chance 60% +stack 15-35 budget x1.5 cap 12 leader 25% extraDice 2 secondWave draw 0-30% per fight chaosType 30% | arrival round 2 | ladder anchor 8 (party-4, floor 3) tier1 windows 8/30/50% tier2+ 25/50% each roll capped 75% ladder waves 3 size cap 60% | toggles: wilds ON reinforce ON
difficulty probe: honour - honour: DB_HonorMode_Enabled has 1 row(s) | hard: HEALTHBOOST_HARDCORE active on mob …
rounds: 1 open combat(s) - round 4 [osiris raw 4] 33 turn events, 12 in combat
wild: diff honour | lvl WLD_Main_A | groups 2/3 | backoff 4min | campers 0 - | crime WLD_Main_A_FAR | fight pending | misses 3 (next 57-69%) | heartbeat 60s | tiers 60/90 | force - | camp saved false host-latch false | gate clear
```
- `difficulty` = probed game tier (baseline / tactician / honour — see GOTCHAS §3); every
  knob shown is the live value from that difficulty's profile (`DIFF_PROFILES`, Common.lua)
- `difficulty probe:` (v3.103) = the raw evidence behind that tier — what each of the two
  checks answered. If the tier ever looks wrong again this line names the cause (a refused DB
  read, an honour fact that is not written yet, no mob in reach for the hard-status check).
  `!chaos_diff` (§3.15) re-runs the probe and prints the ladder it implies.
- `misses` = combat rolls without a wave (each adds +stack to the next roll)
- `armed N` = combats the round clock is driving (arrival + escalation), `waves pending` =
  warned-about waves still waiting for their arrival round
- `arrival round` = round the warned wave lands on; `escalation base round` = where the
  long-fight accumulator starts rolling **for a 4-character party** (0/off = feature off for
  this difficulty). The real window is party-aware (v3.83.3): one round shaved per character
  past 4, never below the `floor` shown — an 8-9 party rolls from round 4 (baseline) / 3
  (honour). The resolved value is logged once per combat as
  `round policy: combat … - party 9 -> escalation rolls from round 4 (base 8, floor 4)`
- `rounds: …` = the round clock (Rounds.lua): `osiris` means the engine's own
  `CombatRoundStarted` is firing (authoritative), `turns` means the derived estimate is
  driving — see §3.11
- `groups n/3` = live wild groups vs cap; `backoff` = minutes left of the post-fight cooldown
- `campers N` = characters with a camp latch (0 when out of camp; summons/pets count and
  never clear — the `camp-quiet Xs` part is the real wake/sleep signal)
- `misses N (next lo-hi%)` = the wild heartbeat stack; `heartbeat` = current roll interval;
  `tiers a/b` = the wild tier roll thresholds (roll <= a → tier 1, <= b → tier 2, else 3)
- `force …` = active `!chaos_force` overrides; `gate` = why the last heartbeat was blocked
- `camp saved … host-latch …` = the persisted `WildAtCamp` value and whether the
  normalized host key is currently latched. Use `!chaos_camp` (§3.2a) for the host key,
  quiet-window timer, and the session's camp/load event trail.

### 3.2a `!chaos_camp` — read-only camp/load witness (obs #048)

Prints the current snapshot and up to 32 session-local trail entries:

```
camp: saved=true host=4cae379d-… hostKey=4cae379d-… hostLatched=true campers=1 quiet=30s sinceLoad=284s
camp: trail 10000|SessionLoaded|10000|saved=true|host=-|hostKey=-|campers=-
camp: trail 10000|Restore+0|timer|saved=true|host=4cae379d-…|hostKey=4cae379d-…|campers=4cae379d-…
```

- `saved` is the persisted `WildAtCamp` ModVar at read time; it is **not** proof that
  the host is physically at camp. `hostLatched` is the normalized host-key match used
  by `hostAtCamp()`; `quiet` is the remaining camp-event flap window and `sinceLoad`
  is the time since `SessionLoaded`.
- The trail records `SessionLoaded`, `LevelLoaded` (including whether the flap
  protected the latch), every `ToCamp`/`FromCamp`, and each `Restore+<delay>` timer.
  It is bounded and memory-only: no new save data, no latch changes, no gate changes.
- If a load reports `saved=true` but `hostLatched=false`, inspect the trail for a
  missing host, a level reset outside the flap, or a restore timer that has not run.
  If `saved=false` but `hostLatched=true`, the in-memory event latch is still active;
  the normal host `FromCamp` or a later level reset clears it. Do not use this probe
  as a manual reset command.

### 3.2b `!chaos_crimeprobe [x y z]` — read-only crime-point witness (obs #049/#052/#053)

With no arguments, tests the host position. With three numeric arguments, tests that exact
`x y z` point instead (useful for a logged candidate centre). Console string arguments,
including negative coordinates, and a quoted/comma-separated coordinate string are accepted.
It is a read-only API witness, not a spawn gate or a toggle for the separate candidate gate:

```
crimeprobe: host pos=(10.0, 11.0, 20.0) hostCrime=WLD_Main_A_GOB triggers=3 skipped=0 hits=1 errors=0
crimeprobe: trigger 1a01368e-… region= GOB
crimeprobe: area 1a01368e-… <read-only TriggerArea dump>
crimeprobe: INSIDE 1a01368e-… region= GOB
```

- `triggers` is the live `ServerCrimeRegionTrigger` entity count; `skipped` counts handles
  whose GUID/component could not be resolved. Empty `Region` values are retained and shown
  as `<empty>` — they still matter because the engine can name those regions by trigger.
- Each `crimeprobe: area` line is a read-only `Ext.DumpExport` of the live `TriggerArea`
  component (obs #053), including its engine bounds/physics data when available. `TriggerArea
  absent` or a dump error is reported explicitly; it is not evidence that a crime region is
  absent. This witness is for designing a candidate-safety check and does not enable one.
- `hits` counts `PositionIsInTrigger` answers of numeric `1` or boolean `true`; `errors`
  counts thrown or malformed answers. The call is made through a closure because SE can
  expose an Osiris symbol as a callable non-function proxy; a Lua `type` check is not an
  availability test. `OUTSIDE all crime triggers` is printed only when there are triggers,
  no hits **and** no errors. Otherwise an unconfirmed read is explicitly labelled, including
  an empty trigger list or a total call failure (with the real error where available).
- The host's `CharacterGetCrimeRegion` value is printed alongside the point result. At
  vertical trigger boundaries they can disagree: obs #052 found low-Y exact points with zero
  hits while the host still reported `WLD_Main_A_GOB`; the same X/Z at checkpoint height hit.
  This is consistent with character capsule/tolerance, but the mechanism is unproven. Do not
  treat zero hits at a ground-level candidate as proof of safety or require host/point
  agreement as an acceptance test. No spawn, delete, ModVar, or gate change is performed.

The current working-tree candidate separately uses this live geometry for automatic
candidate-position and bounded final-position checks; running `!chaos_crimeprobe` does not
enable, disable, or bypass that logic. `!chaos` and nemesis `force`/`trigger explore|ambush|crash`
are the explicit crime-gate bypass test routes. `!chaos_force spawn on` is different: it
forces wild chance/type/tier rolls but deliberately keeps the sanity and crime-geometry gates
(§3.6). See `GOTCHAS.md` §24 for the implementation and live-validation limits.

### 3.3 `!chaos_wolf`
Spawns `Wolf_41da0eff-…` at the host. Proves the create→faction→position primitive chain
still works (e.g. after an engine or game update). It is NOT hostile — just visible.

### 3.4 `!chaos_root` — template registration check
Prints `chaos_root: 1958/32xxx CHAOST_*` — our generated team templates as loaded by the
engine. **Anything but 1958 means the pak's RootTemplates .lsf didn't load** (lsx-only paks
register ZERO — pack_mod.sh converts automatically). Run it after every fresh install.

### 3.5 `!chaos_toggle wilds|reinforce` and `!chaos_menu [on|off]`
`!chaos_toggle` is the same flip as the option shouts; an argument-less call prints usage.
`!chaos_menu` (v3.91) opens/closes the panel itself — logs `panel: OPEN on <guid>` /
`panel: CLOSED on <guid>` and toasts the same, whoever caused it (the hotbar toggle, this
command, or a right-click that clears the status icon). Known quirk: the console path does not
move the hotbar *toggle* visual, so after `!chaos_menu off` the button can still look toggled-ON
and needs one click to re-sync. Opening the panel is also how you reach the switches if
`Osi.AddPassive` is ever refused (e.g. a save that loads straight into combat).

### 3.6 `!chaos_force` — targeted test overrides (v3.35)
```
!chaos_force                # show what's currently forced
!chaos_force off            # clear ALL overrides
!chaos_force spawn on       # every 90s heartbeat passes the chance roll (off to restore)
!chaos_force type Humanoid  # force group flavor: Beast | Monstrosity | Humanoid | Undead | Fiend
!chaos_force tier 2         # force squad tier 1 (pack) / 2 (warband+leader) / 3 (horde+boss)
```
- `type Humanoid` guarantees **TEAM-mode squads** (class roles, one donor race,
  donor-race leader) and forces evil packs (no neutral travelers), and it beats the
  region theme (goblin-camp themed pools are skipped).
- **Sanity gates still apply in force mode**: camp guard/quiet window, host-in-combat,
  safe havens (grove/camp/cinematics + safe crime regions), the candidate/final crime-geometry
  checks, post-fight backoff, and the 3-group cap. (That's deliberate — camp must stay
  spawn-free. Use the separately documented `!chaos`/nemesis force routes when a bypass is
  explicitly wanted.)
- Typical iteration session: `!chaos_force spawn on` + `!chaos_force type Humanoid` →
  one humanoid squad per heartbeat; `!chaos_force off` when satisfied.

### 3.7 `!chaos_rename <text>`
Sets the host's story display name (was the escape hatch for the nameless-mob bug —
kept as flavor/debug tool). Spaces work; empty name is rejected.
⚠️ Known quirk (v3.83, not yet fixed): SE passes the command NAME as the first handler arg
(`!test 1 2` → `testCmd("test", 1, 2)`), and this handler joins ALL of them, so
`!chaos_rename Bob` actually sets `chaos_rename Bob`. Other commands here skip arg 1
(`function (_, …)`); fix = `select(2, ...)`.

### 3.8 `!chaos_leak [temp|perm|kill|persist|clear]` — "gear on the floor with no mobs" probe
Spawns fully equipped CHAOST_* mob(s) next to the host and then reports what happens to each
item. Everything is **logged per item** (`IsDestroyed`, `IsInInventory`, `GetInventoryOwner`,
`GetPosition`), so the answer is in `ChaosReinforcements.log` — no need to catch the moment
in-game:

```
!chaos_leak          # temporary actor, delete it        (control: expect clean)
!chaos_leak perm     # non-temporary actor, delete it    (call is refused - see below)
!chaos_leak kill     # temporary actor: kill it, then reap the body
!chaos_leak persist       # leave two LIVE temporary spawns behind (nothing is killed);
                          #   reports on every save/load AND level entry until cleared
!chaos_leak persist perm  # same, but the pair is spawned with _Temporary = 0
!chaos_leak clear         # stop the persist reports
```

Lines to read:
- `chaos_leak: carries weapon <guid>` / `carries breast <guid>` — proof the equip landed
  (`WARNING - no weapon/armor on the mob` means the run cannot judge the question; the
  server cannot see inventory items like potions/arrows at all).
- `[after delete] … destroyed = 1 | not in world` → the gear went with the actor (clean).
- `[after delete] … destroyed = 0 | IN WORLD at x,y,z` → the deletion dropped the gear.
- `kill` mode prints `[corpse] …` and then `[body reaped] …` (what the loot did when the
  body went away).
- `persist` mode leaves **two LIVE spawns** (nothing is killed — the failing case is a pack
  standing there when you saved) and writes actor + item guids plus `mode|temporary=N` to
  profile `Script Extender/Chaos_leak_persist.txt`. After that **every** session load and
  level entry (+3 s, deduped over 10 s) logs a `[reload]` block and the file is kept, so you
  can keep playing and read the log later. Per item it says one of:
  `destroyed - went with its actor`, `inside holder <guid>` (normal corpse loot) or
  `LOOSE ON THE GROUND at x,y,z` — the last one, with its actor gone, *is* the bug.
  `persist perm` repeats it with `_Temporary = 0`. `!chaos_leak clear` stops it.
  Run it, then **save, quit the game, restart and load** (an in-session reload is not the
  same test — corpses survive that, which is what fooled the first attempt).

**Owner verdicts (2026-11-29/30):**
- `temp` — despawns, leaves nothing behind. Our delete paths (wild TTL expiry, over-level
  ladder) are **clean**; no gear stripping needed.
- `perm` — did **not** despawn at all: `RequestDeleteTemporary` is ignored for a
  non-temporary actor, and the gear was then looted from its ordinary corpse. So
  `_Temporary = 0` is no cleanup route for us.
- `kill` — our own reap of the corpse takes the loot with it. Clean.
- `persist` (save/reload) — both actors came back `present: true dead: 1` with all four
  items sitting at their actors' exact coordinates, i.e. **inside the corpses**: the save
  load does not reap them and spills nothing. (That run's "IN WORLD" wording was
  misleading — it only meant "exists"; the new wording tells the two apart.)
- Left to test: the **level/area change** reaper — the persistent reports now cover it.

### 3.9 `!chaos_persist [spawn|status|clear]` — savegame-persistence probe (v3.58)

Two questions in one save/load cycle, because the answers stopped being obvious:

1. does a `_Temporary` actor created by `Osi.CreateAtObject` come back with the save?
2. does a mod-variable ledger survive a session at all? (v3.53-v3.57 answer was *no*, silently:
   SE mod variables hold ONE primitive, so the ledgers' Lua tables were never stored)

- `!chaos_persist spawn` — spawns one CHAOST melee mob next to the host (level 5, temporary),
  appends `guid|templateId` to the persistent var `ChaosProbeSpawns` (a `\n`-joined STRING),
  and logs `probe: spawned CHAOST_… -> <guid>`. Then: **save, quit the game, restart, load.**
- `!chaos_persist` / `!chaos_persist status|list` — on every load the mod logs, without asking:
  - `vars: OK|UNAVAILABLE | backend <modvar|host-entity|nil> | gear N | leader names M | probes
    K | groups G entry(ies)` (an empty ledger is the tell that persistence itself is broken — that
    is how v3.53-v3.57 hid; since v3.61 the line also names WHICH store answered),
  - `probe: ALIVE|DEAD (corpse)|GONE <tpl> <guid> at x y z name: <rendered name>` per record.
    `ALIVE` = restored and running, `DEAD (corpse)` = restored body (vanilla corpses last 1-2
    long rests), `GONE` = purged; the name field validates v3.56's static `.loca` DisplayName.
  - the verdicts also run **on demand in the same session** (`!chaos_persist`), which is how the
    long-rest question gets tested: spawn → status (ALIVE) → long rest → status again.
- `!chaos_persist clear` — wipe the probe ledger.

Reading the verdict: `ALIVE` → template identity + save restore both work, so a lost pack means
its template id changed; `GONE` → temporary actors never serialize, and persistence needs a
respawn-from-ledger feature instead of stable ids. The probe prunes `GONE` records, so each
`spawn` is a one-shot experiment.

### 3.10 `!chaos_kit [guid]` — live kit inspector (v3.73)

Answers "what does the ENGINE think this mob is" during a playtest — the offline half is the
`CHAOST_…` entry in `CHAOS_Teams.txt`, but slot counts after the UCL progressions, post-ASI
abilities and the actual spellbook only exist on the live entity (born from the v3.72
double-slots bug: the owner could only see the volume by counting casts in a fight).

- `!chaos_kit` — inspects the **live group member nearest to the host** (adopted packs count);
  no members → it says so and hints `!chaos_force spawn on`.
- `!chaos_kit <guid>` — that specific character.

Evidence caveat (obs033-3): the nearest-member form logs the selected GUID, but the explicit
`<guid>` form does not repeat its target in the mod log. When HP/name/status evidence must be
bound to one actor, paste the console command and raw answers together (or use the nearest-member
form); the kit block alone is not same-GUID proof.

Output lines (all in ChaosReinforcements.log): stat name + level + HP; `chaos_kit: name:`
with the rendered display name (compare a native `[L<n>]` suffix against the independent
level); abilities (`Str 16, Dex 17, …` via `GetAbility` — post-progression values); the
shipped kit from the stat's `DefaultBoosts` (spells / passives / slot-boost groups); then
the live side — `live spellbook (N): …` (entity `SpellBook.Spells`) and
`live resource <k> = …` lines
(entity `ActionResources`, bounded dump). The live-side reads are shape-defensive: if a
component's shape surprises us, the log prints the property names instead of dying — paste
that line back and the next build targets them. Identity lines use Osi queries only
(`GetStatString`/`GetLevel`/`GetHitpoints`), so those cannot throw.

### 3.10a `!chaos_packtest [PACK] [TARGET]` — post-spawn equipment-pack or direct-root probe (obs #007, v3.79; race arg v3.81; stats check v3.89; creature arg v3.93; PACK=none obs060 follow-up)
Spawns ONE CHAOST `fighter_brute` L4 at the host (via the engine's own
`CHAOS_TEAMS` table, server VM — raw Lua can't see any of that, see §4); RACE = the
donor-race token from the template id (`dwarf_f`, `tiefling_m`, `halfling_m`, `goblin_m`,
… default `dwarf_f`), then calls `Osi.CharacterGiveEquipmentSet(spawn, PACK)`
(default `EQP_Duergar_ScaleMail`). v3.81 use: probe our randomized look-set packs
(`CHAOS_EQ_*`, see `Stats/Generated/Equipment.txt`) per race before judging
a full squad, e.g. `!chaos_packtest CHAOS_EQ_Plate halfling_m`. Output goes to BOTH
`ChaosReinforcements.log` and `Chaos_probe.log`. **Historical verdict (v3.80), superseded by
obs028 (2026-12-29):** packs were believed to compose body art post-spawn. Controlled slot
readbacks now prove that a give can equip items while the tested CHAOST body art stays
unchanged, and that immediate-post-CreateAtObject gives no-op while settled gives work. Use
`!chaos_gear` (§3.10d) for actual slots and your eyes for visuals; see GOTCHAS §5.

**PACK=none — direct exact-root render inspection (obs060 production follow-up).** Use
`!chaos_packtest none <full-template-id>` to spawn the exact root with **no** equipment-pack
stats witness and **no** `CharacterGiveEquipmentSet` call. This prevents post-spawn gear from
masking the baked CVRID/body result. Example (the original halfling baseline root):

```
!chaos_packtest none CHAOST_druid_shifter_L11_halfling_m_d74818c9-93e4-5360-9eef-fca52516630c
```

The log explicitly says `direct template render only; no equipment pack and no production
EquipMob`. This is deterministic evidence for the packed root template, **not** natural-roll
proof and **not** proof of the production `EquipMob` path. Use `!chaos_force` for the separate
real-path equipment check and `!chaos_gear <guid>` only as mechanical context. Regression sim:
`tools/sim_packtest_command.py` (13 checks; pre-none source fails the six intended checks).
Obs063 used this route on installed dev pak `3a15ab7f…`: all three approved halfling roots passed
strict front/back clothing and exact mechanical panels (**3/3 each**). This validates those direct
root templates only; natural-production/`EquipMob` proof and portrait matching remain open. See
`build/clothing-056/production-inspection/obs063-screenshot-manifest.md`.

**v3.89 (obs #009):** the command prints the decisive line FIRST —

```
chaos_packtest: CHAOS_EQ_HalfPlate in loaded stats: YES
```

`NO - give will do nothing` means the pack name is not in the game's stats at all (obs #009:
our packs sat in the wrong stats channel for five versions, and the give returned nil for an
unknown pack just like it does on success, so the old log line proved nothing). See `!chaos_packs`
for the census.

**v3.93 (obs #010, naked vampire):** TARGET may also name a CREATURE — a `CHAOS_DB` stats name
or id substring (`vampire`, `BASE_Undead_Vampire`, `ghast`, …) or a full template id. The mob
spawned is then a bare monster template (root templates like `BASE_Undead_Vampire` carry NO
`Equipment` attribute — the clothed vanilla vampires are separate story templates), so this is
the one-command A/B for the garment packs: `!chaos_packtest CHAOS_EQ_Outfit_Rich vampire`.
The log prints the spawn's `race` (`Osi.GetRace`) and its `default set`
(`Osi.GetDefaultEquipmentSet`) before the give, so "born with nothing" vs "the pack added it"
is explicit:

```
chaos_packtest: CHAOS_EQ_Outfit_Rich in loaded stats: YES
chaos_packtest: spawn BASE_Undead_Vampire_d9f878df-… -> <guid>
chaos_packtest: race: Vampire
chaos_packtest: default set: <whatever the template was born with, often empty>
chaos_packtest: GiveEquipmentSet CHAOS_EQ_Outfit_Rich -> nil   (nil = call ran, NOT proof — GOTCHAS 2)
```

Whether the garments actually render on that body is a visual question only you can answer —
that is the point of the probe.

**v3.94 — the obs #010 A/B ladder** (run top to bottom, report which ones rendered; the log can
see registration but never the pixels). The point of 3-4 is that they separate the three causes
of "nothing appeared": pack not registered, slot not present on a monster body, or the body's art
cannot compose garments at all (GOTCHAS §5).

```
!chaos_packs                                             registration verdict first
!chaos_packtest CHAOS_EQ_Outfit_Camp vampire             our pack: VanityBody + VanityBoots
!chaos_packtest EQP_Leather vampire                      vanilla Breast-slot body (proven kind)
!chaos_packtest EQP_Robe vampire                         vanilla Breast-slot robe
!chaos_packtest EQP_CC_Barbarian vampire                 vanity garments + a pile of axes (ugly)
!chaos_packtest EQP_Robe c8bdda43-03ed-4e01-a596-bf67d0b8f6d0   control: vanilla's own CLOTHED
```

The last line spawns `Vampire_Spawn_A` (a CHILD template of `BASE_Undead_Vampire` with its own
`CharacterVisualResourceID`, stats entry `Vampire_Spawn`) — that is what "a dressed vampire
spawn" looks like, and vanilla gets it from the CVRID, not from a pack. If nothing in 2-4 renders
but that control does, the fix belongs at template level (clothed child template), not in the pack
channel. A full template id is accepted as TARGET; anything that looks like a
GUID is passed straight to `Osi.CreateAtObject`.

**Verdict (obs #011, closed in v3.98):** lines 2-4 all rendered **nothing** — ours and vanilla's
Breast-slot packs alike — and the `Vampire_Spawn_A` control rendered a **head only**. The cause is the
body resource, not the pack: `BASE_Undead_Vampire` has no CVRID and inherits `BASE_Bipedal`'s generic
one, which composes nothing. Fixed at template level (`CHAOS_DRESSED` + `dressPool()`), so
`!chaos_packtest <PACK> vampire` now spawns the **dressed** vampire (`CHAOSDRESSED_Vampire_9b57719f-…`)
— confirmed in-game 2026-12-10. The pack give is still a no-op on such a body: its clothes are baked
into the body resource, and SE cannot even confirm the pack name (`in loaded stats: UNCHECKED`).
Note (v3.99): the `FetchStatEntries(): Unknown stats entry type` lines that used to follow this
command are our own census; it now only runs under `!chaos_packs`.

### 3.10b `!chaos_packs [LUA_PATTERN]` — which equipment sets does the game really have? (v3.89, obs #009; witness fallback v3.94)

```
chaos_packs: 512 EquipmentSets loaded via type "EquipmentSet" | our packs 10/10 | pattern ^CHAOS_EQ_ -> 10 match(es)
chaos_packs: matching names written to profile file Chaos_equipment_sets.txt
```

Reads the equipment sets the game parsed — the only honest witness, since neither the give call
nor our own log can tell a missing pack from a successful one. Expect **17/17** for the
`CHAOS_EQ_*` look-packs (10 armour/robe + 7 outfit); `0/17` means they are not being parsed (they
must live in a file NAMED `Stats/Generated/Equipment.txt`, not under `Data/` — GOTCHAS §5).
Pattern arg: `!chaos_packs ^EQ` to dump the vanilla `EQP_*` + `EQ_Underwear_*` sets as well. The
equip route also says it once per session at the first mob:
`equip: EquipmentSets loaded 512 via … | our packs visible 10/10`.

⚠️ On this SE build the census itself is suspect: `GetStats("EquipmentSet")` (and `Equipment`,
`EquipmentSets`) print `Unknown stats entry type` on the C++ side and return an empty table
(v3.94, GOTCHAS §5). Since v3.94 the command arms the probe itself and, when the census fails,
falls back to per-name `Ext.Stats.Get` checks calibrated on vanilla controls. **v3.99: this command is
now the ONLY thing that runs the census** — the give path and `!chaos_packtest` just calibrate the
witness (three quiet `Ext.Stats.Get` calls), so those four C++ lines no longer follow every spawn.

```
equip: GetStats("EquipmentSet") -> table, 0 entries []
equip: control GetStats("SpellSet") -> table, 412 entries [CommonNPCActions, …]
equip: EquipmentSet census FAILED - no candidate returned entries - trying the per-name witness
equip: witness control Ext.Stats.Get EQP_Robe -> OBJECT
equip: witness CALIBRATED - per-name checks are DECISIVE
chaos_packs: no census - witness verdicts 0/17 of our packs confirmed - see file Chaos_equipment_sets.txt
```

`witness BLIND` in that output means even the vanilla packs are invisible to the route, so
registration is UNKNOWN (names stay trusted) and the only remaining witness is what you see.

Cross-check from raw Lua (no `!` — client VM, where `Ext.Stats` works fine, §4):

```
print(#Ext.Stats.GetStats("EquipmentSet"), Ext.Stats.Get("EQP_Robe"), Ext.Stats.Get("CHAOS_EQ_Outfit_Camp"))
```

Three numbers/objects on one line: census size, a vanilla pack, one of ours.

⚠️ As of obs #011 both routes are known dead on this build (`GetStats` rejects the type name,
`Ext.Stats.Get` cannot see any EquipmentSet, not even vanilla's), so the expected output IS the
honest failure report — `witness BLIND`, names UNCHECKED. Pack registration is then verified with
`./tools/divine.sh -g bg3 -a list-package -s "<profile>/Mods/ChaosReinforcements.pak"`.

### 3.10c `!chaos_look [n|name-fragment] [PACK]` — bare vs the minted body, labelled (v3.95; ladder v3.97; settled v3.98; human ladders v3.100; promoted v3.101; obs028 CHAOST probe)

Spawns the bare pool template from `CHAOS_LOOK` plus **every minted variant**, one actor per row, and
puts `LOOK <label>` on each with `Osi.SetStoryDisplayName` — needed because `CreateAtObject` has no
offset parameter, so the actors pile up on one tile until the engine settles them (that overlap made
the v3.96 pair report unreadable). Live pool ladders hold their proven variant, so the command is
also the regression check: **BARE should be naked, LOOK DRESSED should be clothed**. Since v3.100 an
entry can be **probe-only** (minted templates with no `pool` key in `tools/gen_look_templates.py`):
it never joins `CHAOS_DRESSED`, so it cannot reach a real spawn, and the command says so —
`the pool spawns <id>` vs `PROBE ONLY: not live yet`. Every row now logs the template's CVRID,
VisualTemplate and spawn-time Equipment. A post-spawn `PACK` argument is only a regression check:
obs028 proved that equipped slots/AC can change while the body art stays identical.

```
!chaos_look                  → refused when more than 3 entries match (139 entries now)
!chaos_look guard            → matching entries by fragment (or use the listed idx)
!chaos_look Halfling         → matches 29 entries after obs057 (previous 27 + two H4Halfling* probes) - use exact names
!chaos_look HalflingF         → obs043 female-halfling ladder, NOW LIVE (pool spawns the FEMCIV winner): BARE + CIVILIAN + REFUGEE + FEMCIV (4 actors)
!chaos_look HalflingFZhentarimCaster → one promoted root: BARE (vanilla root) + FEMCIV (the live winner)
!chaos_look 5 EQP_Leather    → entry 5 by idx, pack afterwards (regression only; idx renumbered - prefer names)
```

Use the exact `Halfling Team` filter name for the obs028 entry (the bare `Halfling` fragment now
matches 29 entries after obs057); quoted multi-word console arguments are not proven. Promoted
entries log `the pool spawns CHAOSDRESSED_...` (live) instead of `PROBE ONLY`. There are 23
probe-only base entries: the nine frozen obs028/H2 ladders, seven obs056 H3 ladders, four
obs057 H4 paired-portrait ladders and three obs061 H5 exact-root ladders. `H2IconFemale` is an
additional filter on the H2Female base, giving 24 probe-only filters total.
The obs028 actors are labelled `LOOK BARE`, `LOOK EQ-UNDERWEAR` and `LOOK PARENT-BODY`.

```
chaos_look: Vampire - the pool spawns CHAOSDRESSED_Vampire_9b57719f…
chaos_look: Vampire BARE -> <guid> | BASE_Undead_Vampire_d9f878df…
chaos_look:       BARE cvrid (the pool template's own) | VisualTemplate - | Equipment - | what the engine spawns today
chaos_look: Vampire DRESSED -> <guid> | CHAOSDRESSED_Vampire_9b57719f…
chaos_look:       DRESSED cvrid 13f69fca-… | VisualTemplate cleared | Equipment - | proven live obs #011 #4 …
chaos_look: Halfling Team - PROBE ONLY: not live yet - promote the winning variant
chaos_look:   (a "pool" label in tools/gen_look_templates.py for pool entries;
chaos_look:    the CHAOST generator tools/gen_teams.py for team templates)
```

**Verdicts (owner's runs, obs #011 #4 — the labelled ladder, all unambiguous):**

| variant on a `BASE_Undead_Vampire` child | what rendered |
|---|---|
| `BARE` = the pool template (generic body) | naked ("well bare") |
| A: CVRID `bafff507-…`, VisualTemplate inherited | floating head ✘ |
| B: same CVRID + `VisualTemplate=""` | floating head ✘ |
| C: same again, parented to vanilla `Vampire_Spawn_A` | floating head ✘ |
| **D: CVRID `13f69fca-…` (`Vampire_Spawn_Human_Male`) + `VisualTemplate=""`** | **fully clothed ✔** |

⇒ the body resource has to be one vanilla dresses a real NPC with; `VisualTemplate=""` alone rescues
nothing, and `bafff507-…` (the donor v3.96 trusted) is now in `BAD_DONORS`. v3.98 minted the winner
into the pool template's own frozen id (`CHAOSDRESSED_Vampire_9b57719f-…`), so saved spawns of that id
pick up the fixed body. Dressed spawns still wear the **default face-in-shadow portrait** (no
`Portrait` override in the minted node).

**The human ladders (v3.100 probes → v3.101 verdicts, all promoted except `stonecursed`).** These 12
pool entries inherit `c0807a07-…`, which is `BASE_Humans_Male`'s *own* body resource (GOTCHAS §5), so
they showed half-composed rather than invisible — but `BARE + pack` stayed **naked** (obs #012), so
packs compose nothing here and each stem got a minted body. Every candidate is a vanilla human CVRID
from a neighbouring stem — no male Guard/Harper/Guild/Zhentarim/Aggressive/StoneCursed template in
vanilla carries one of its own:

| entry (`!chaos_look <fragment>`) | label | body resource | owner's eye (obs #012) | live since |
|---|---|---|---|---|
| `commoner` (`BASE_Humans`) | CROWD | `4047c801-…` `BASE_Humans_Male_Crowd` | street clothes ✔ | v3.101 |
| | RICH | `6efa6e3e-…` `..._Crowd_Rich_A` | finer clothes ✔ | — (variety) |
| `aggressive` (`BASE_Humans_Male_Aggressive`) | CITIZEN | `b447444a-…` `..._Crowd_Citizen_A_Pattern_A` | (same body as Guard CITIZEN) | v3.101 |
| `guard` (`Humans_Male_Guard_Melee`) | GUARDA | `d1f4b7e5-…` `..._Crowd_Guard_A` | clothes + armour ✔ | v3.101 |
| | CITIZEN | `b447444a-…` `..._Crowd_Citizen_A_Pattern_A` | normal clothes ✔ | — |
| `guard ranger` / `flamingfist` (×2) | GUARDA / CITIZEN | same two bodies | — | v3.101 |
| `guild` (`Humans_Male_Guild_Melee`) | GUILD | `2f4005b0-…` `Cine_Humans_Male_Guild_Melee_01` | armour + clothes ✔ | v3.101 |
| `harper` / `harper ranger` | PATTERNED | `7b2a4fad-…` `..._Crowd_Citizen_A_Patterned` | clothes ✔ | v3.101 |
| | GUILD | `2f4005b0-…` | armour + clothes, no weapon ✔ | — |
| `zhentarim` (melee / ranger) | CITIZEN / CROWD | `b447444a-…` / `4047c801-…` | — | v3.101 |
| `stonecursed` (`UND_StoneCursed`) | GUARDA | `d1f4b7e5-…` | armoured, reads right for an Oathbound ✔ | **v3.102** |
| | CROWD | `4047c801-…` | civilian — kept as the contrast case | — |

That closes the hunt: **13 `CHAOS_DRESSED` rewrites** (the vampire + all 12 human stems), and
`!chaos_look` with no filter is a refusal, not a spawn. A fragment can match several ladders —
`!chaos_look guard` = 5 actors (BARE×2 for Guard Melee + Guard Ranger, CITIZEN from the melee ladder
only, GUARDA×2), and the extra BARE rows are the pre-fix templates, never what the live pool spawns.

For a pool entry, promotion is one line: give the variant a `pool` label in
`tools/gen_look_templates.py`, re-run it, rebuild + install. The load log then counts them:
`chaos: pool dressed - 12 entries swapped to a CHAOSDRESSED template` (only 1 while the human
ladders were probes).
**Since v3.101 a bare `!chaos_look` refuses when more than 3 ladders match** — 22 entries would drop
dozens of actors on the host tile, and overlapping actors make the answer unreadable (obs #011); pass
a fragment or the entry index. Numeric indices are generated command-list positions, not persistent
ids; inserting a sorted entry can shift them without changing any live mapping.

**Obs028/029 CHAOST visual probes — obs029 verdict complete; owner selected H2 before promotion.** The original probe-only
`Halfling Team` entry tested two template-side routes on the same `CHAOST_fighter_dual_L8` stats and
parent MapKey `7c8aaae0-2ebd-5096-9029-8010a34b7522`; both inherited VisualTemplate and neither
joined `CHAOS_DRESSED`:

| label | generated template id | CVRID | spawn-time Equipment | obs029 result |
|---|---|---|---|---|
| `EQ-UNDERWEAR` | `CHAOSDRESSED_HalflingTeamEqUnderwear_1ed488c8-a1e6-5607-93cd-c7ab53555121` | `e682cca7-…` (unchanged) | `EQ_Underwear_Halflings` | real underwear item equipped, **no visual change**; rejected for this body |
| `PARENT-BODY` | `CHAOSDRESSED_HalflingTeamParentBody_7d4e7518-a43d-5c44-9955-8dea247d842a` | `41332b02-…` (refugee donor) | none | **fully clothed**; winner on this template |

The installed Extended probe pak was built from commit `e6260d1`: **816,413 bytes**, SHA256
**`bf6ecb8aa81c55e2d4428c4fa1ffd6f3ba455d153087dbee389e02253cbbecac`**. In obs029, `!chaos_root`
reported **1958 among 34059**, all three actors were level-8 Halflings with the intended stats, and
`!chaos_gear` proved the EQ variant's default set plus item
`8d26d2c9-579a-f363-f438-8d84f6299049` / `Underwear_Halflings_A_78063154-288f-41aa-a99f-e56cbf601129`.
Empty weapons were expected because direct `!chaos_look` bypasses production `EquipMob`. Empty slots
on PARENT-BODY did not imply nakedness; its baked CVRID rendered fully clothed. Evidence:
`docs/disposable-text/029-equipment-investigation.log`, `029-log-analysis.md`, and
`build/obs028-visual-probe/installation-addendum-e6260d1.md`.

**Owner decision: more probes before any promotion.** The earlier no-apply review at
`build/obs029-donor-review/review.md` passed **28/28 checks** and remains available, but its selective
103-node melee candidate is **not applied and is not the current next step**. The initial follow-up H2
probe is generated, installed, and verified; male/role visual acceptance is complete. A second female
CVRID-only pair is now installed in the Extended probe pak; **mechanics pass, body pairs match in captures, portrait issue isolated**:

- `H2Brute`: BARE plus `REFUGEE`/`ROBE`/`LIGHT`/`MEDIUM`/`HEAVY` on the proven `41332b02-…` body;
  the four armed variants test one spawn-time pack each (`EQP_Robe`, `EQP_Leather`, `EQP_ScaleMail`,
  `EQP_Splint`). This is a composition probe, not a production equipment set.
- `H2Barb`, `H2Rogue`, `H2Monk`, `H2Ranger`, `H2Wizard`: BARE plus one `REFUGEE` variant to test
  whether the proven body reaches those roles.
- `H2Male`: BARE plus refugee/civilian/Harper/crowd-pattern-A/crowd-pattern-D appearance candidates.
- `H2Female`: the male cleric BARE control plus the original female refugee/civilian parent+CVRID pairs
  and two new CVRID-only variants on the original CHAOST parent, all with `CHAOST_cleric_L8` stats.
- `H2IconFemale`: a separate three-actor Icon-only probe (BARE + refugee/civilian), accepted in obs030-2;
  it remains probe-only and does not match the `H2Female` fragment.

The previous H2 pak had **17 new probe-only templates** and **36 total `ChaosDressed.lsx` nodes**.
The current installed Extended probe pak has **21 H2 variants / 40 total nodes / 23 `CHAOS_LOOK` entries**
after the CVRID-only and Icon-only pairs. `CHAOS_DRESSED` remains byte-identical with **13 live mappings**;
`ChaosTeams.lsx`, production spawn tables, `EquipMob` and AC logic are untouched. Run one filter at a
time: `H2Brute` and `H2Male` spawn six actors including BARE; `H2Female` now spawns five. The distinct review is
`build/obs029-donor-review/probe2-review.md` (**40/40 checks**), with generated IDs in
`probe2-generation.log`; validation is 5/5 generator tests, 58 pytest + 9 subtests, 25/25 Lua harnesses,
and 20 Lua files / 0 syntax errors. After owner approval, the strict preserved candidate passed **48/48**
checks and the installed pak passed **50/50**. That previous H2 Extended pak was **821,784 bytes**, SHA256
**`ec86e03192a04e47fd8f9400963b6ba6270599d5f56a0aa6e4200a5b4ff428d3`**; it is now backed up under
`build/obs029-h2-probe/pre-install-3aed50a/` (the obs028 pak remains under `pre-install-08e48aa/`). Its strict installed audit was 0 findings, staged treasure was
0/0, and modsettings plus all 390 save-metadata rows are unchanged. Evidence:
`build/obs029-h2-probe/installation-addendum-08e48aa.md`. Run one filter at a time:

```text
!chaos_root
!chaos_look H2Brute
!chaos_look H2Barb
!chaos_look H2Rogue
!chaos_look H2Monk
!chaos_look H2Ranger
!chaos_look H2Wizard
!chaos_look H2Male
!chaos_look H2Female
!chaos_gear <guid>
```

**029-2 update: H2Brute is complete—do not repeat its armor captures.** REFUGEE/ROBE/LIGHT/MEDIUM/HEAVY
looked identical and only BARE differed. Gear readback proved real Breast items/default sets and AC
10/11/14/17 respectively (REFUGEE 14), but HEAVY still showed the refugee outfit at AC 17. The packs work
mechanically, not as visual composition on this CVRID.

**029-4 update: male/role probes are complete.** The four priority male donors now gear-confirm
`CHAOST_bard_L8 / L8 / Halfling` with empty default sets and zero occupied slots; with their distinct
screenshots, they have visual + mechanical evidence. The owner reports every **male REFUGEE** variant
identical to the blue-ish fully clothed H2Brute HEAVY front/back reference. **Do not take duplicate
screenshots**: those images are a shared reference, not per-role captures; the owner’s verdict plus 029-3’s
per-role gear closes the male role visual check. Optional H2Male BARE/REFUGEE and H2Female BARE controls
remain unread. F-CIVILIAN still confirms **`stat CHAOST_cleric_L8` but level 1 / `Halfling_Lightfoot`**;
F-REFUGEE confirms `CHAOST_cleric_L8 / L8 / Halfling` but still needs its bare-leg compared with vanilla.
Next: that female leg comparison during the owner eye test; the CVRID-only pair is installed as described
below. The new capture is `029-4-equipment-investigation.log`; coverage verification passed
**16/16**. See
`029-4-log-analysis.md` and GOTCHAS §5.

**029/030 follow-up: female CVRID-only pair installed; mechanics pass, portrait issue isolated.** `F-REFUGEE-CVRID` uses
template `CHAOSDRESSED_H2FemaleCvridRefugee_ce3e6277-4ef0-5029-8e26-c3cee468d6e4`; `F-CIVILIAN-CVRID` uses
`CHAOSDRESSED_H2FemaleCvridCivilian_1a0035cd-df84-5059-ad79-b0e06f1a07cd`. Both retain parent
`5cf6b0ec-c576-5a29-8885-eb4f5a9a8834` and stats `CHAOST_cleric_L8`, with no parent override and no
Equipment or VisualTemplate override. The older parent+CVRID rows are unchanged for comparison. The
strict candidate passed **68/68** and the installed pak **59/59** checks; installed Extended is
**822,489 bytes**, SHA256 **`5dfba9cd4b958fea3bb839e27d06504a6692b6c4b1bff71d050aaa4c872709ee`**.
All non-LSF content matches the candidate and all three LSF→LSX round-trips match at **38/75/1,958**.
Obs030 has now loaded all five labels and completed all five gear blocks (**37/37 checks**). Both new
CVRID-only variants read **`CHAOST_cleric_L8 / level 8 / Halfling`**; old F-CIVILIAN still reproduces the
known level-1/Lightfoot parent confound. Empty default sets/slots are expected for direct look. The GUID
matrix and capture hash are in `docs/disposable-text/030-log-analysis.md`. Obs030-1 front/back captures
show no visible body/outfit difference within old/new pairs. Both new variants instead expose a separate
portrait issue: they inherit the original male parent's Icon, while old refugee inherits `Portrait_Unknown`
and old civilian a female Icon. See `docs/disposable-text/030-1-visual-review.md`.

**Icon probes installed and obs030-2 accepted; no more Icon screenshots are needed.** Filter **23 `H2IconFemale`**
is appended without changing entries 1–22 or the 13 live mappings. `F-REFUGEE-ICON` uses template
`CHAOSDRESSED_H2IconFemaleRefugee_360b5d5e-b9cc-5b40-9bde-86783eedee38` and the generic female Icon;
`F-CIVILIAN-ICON` uses `CHAOSDRESSED_H2IconFemaleCivilian_4ec5c0d9-8edf-59a4-8c26-6253c673fb27`
and the exact female civilian Icon. Both retain the original parent, L8 stats and current body CVRIDs;
only GeneratePortrait + Icon are added. Installed totals are **40 nodes / 23 filters**, with all 38 old
nodes and 22 old filter definitions unchanged. Source review passed **67/67**, strict candidate **98/98**,
and installed verification **112/112**. Installed Extended is **822,872 bytes**, SHA256
**`2b79ef088ad428753446cc65546e021a20de5629954f4344ccc66ce3ab0633cf`**; all non-LSF content matches the
candidate and all three LSF→LSX round-trips match at **40/75/1,958**.

Obs030-2 observed **`!chaos_root` = 1,958 CHAOST among 34,080**, 13 mappings and exactly three
`H2IconFemale` actors. BARE `58331d79-112a-da90-62f2-4c0170bdf731`, F-REFUGEE-ICON
`4438a82e-c7df-02c7-d73e-463813eee7d2` and F-CIVILIAN-ICON `95d93707-c466-4623-95a9-57bc61e87d14`
all read **`CHAOST_cleric_L8 / level 8 / Halfling`**. Six front/back screenshots retain the CVRID-only
bodies and L8 panels; BARE keeps its expected male control portrait, and the owner accepted both new
female portraits (**“Portraits looks good btw”**). Evidence: `docs/disposable-text/030-2-icon-acceptance.md`
(**33/33**), `screenshots/030-2/manifest.md` + `SHA256SUMS.txt`, and
`build/obs029-h2-probe/verify_030_icon.py`. The older `!chaos_look H2Female` filter was not re-run in
this capture; its fragment does not match `H2IconFemale` by construction and offline isolation passed
67/67, but no live old-filter isolation pass is claimed. Install evidence:
`build/obs029-h2-probe/icon-installation-addendum-98fdbd1.md`. The vanilla female-refugee
natural-equipment leg control remains separate.

**Do not apply a full `gen_teams.py` run as-is.** Fresh baseline output re-rolls **46
`DefaultBoosts` entries**, and the current unindented loca BEGIN marker makes the generator append a
**duplicate set of all 144 team names**. Both are independent of the donor mapping and of H2. Fixing
loca marker handling and choosing spell re-rolls are separate PRIO-2 work. The H2 work made no
production promotion or `EquipMob`/AC change; its approved probe pak builds/installs were
content-verified. Obs056 later used the selective 218-node LSX route below, **not** a full generator
run. Any further promotion needs its own owner decision and representative eye tests.

**Obs056 selective CHAOST donors + H3 append-only probes (dev pak installed; obs057 reviewed, coverage gaps remain).** The production patch changes exactly **218 / 1,958 CHAOST nodes**, CVRID only:
103 half-elf melee + 12 half-elf ranged to complete city-watch `c352110b-…`, and 103 halfling melee
to the obs029-proven refugee `41332b02-…`. The other **1,740 nodes**, all MapKeys/icons/parents/
stats/levels, half-elf caster, halfling ranged/caster, every female mapping, loca and
`TeamTemplates.lua` are unchanged. Current-pass/pre-fix-fail regression evidence is in
`tools/test_team_visual_donors.py`.

Seven H3 filters append **27 probe-only templates** at indices **126–132**. All 179 old dressed
nodes, 115 live mappings and 125 old filter blocks remain byte-identical. Every H3 variant keeps the
original parent and real stats, has no `pool` key and no parent override; OLD and inherited/cleared
controls isolate the body effect. `OLD` is an intentional minted-shape control and may match
`BARE`; actors initially pile onto one tile until the engine settles them. Run **one exact filter
at a time**, capture front/back views and use `!chaos_gear <guid>` only for mechanical context
(direct look bypasses production `EquipMob`):

| filter | variants / question |
|---|---|
| `H3HalfElfMCaster` | OLD / CITYWATCH / CITYWATCH-CLEAR — does the complete male donor reach half-elf caster? |
| `H3HalflingMRanged` | OLD / REFUGEE / REFUGEE-CLEAR / HARPER — ranged-role reach and alternative |
| `H3HalflingMCaster` | OLD / REFUGEE / REFUGEE-CLEAR / HARPER — caster-role reach and alternative |
| `H3HalfElfFMelee` | OLD / HIGHCIV / HIGHCIV-CLEAR / DROWCIV / DROW-CONTROL — female high-elf pool melee |
| `H3HalfElfFCaster` | OLD / HIGHCIV / DROW-CONTROL — female high-elf pool caster |
| `H3HalflingBase` | OLD / REFUGEE / REFUGEE-CLEAR / HARPER — unmapped `BASE_Halflings` commoner |
| `H3HalflingMFlamingFistCaster` | OLD / REFUGEE / REFUGEE-CLEAR / HARPER — unmapped male pool caster |

The female Drow roots already resolve to complete bodies; DROW-CONTROL tests that body on the
high-elf parent rather than promoting anything. The player trailer is excluded, and the already
complete `Halflings_Male_Harper_Melee` root is not remapped. **H3 remains probe-only. Obs057
visually reviewed only the captured labels in its manifest; uncaptured labels and natural production
spawns remain unproven.** Installed pre-H4 dev pak: **1,020,395 bytes**, SHA256
`5ff2a00e874e5ca4812aa779c57021ea0bb8e4ba8232f0af83c506d186188ec9`, exact-candidate `cmp` verified;
see `build/clothing-056/install/install-verification.md` and `build/clothing-056/live-runbook.md`.
Source scope and append-only preservation checks: `tools/test_look_append_probes.py`.

**Obs057 review + H4 paired-portrait probes (clothing picks only; dev pak installed).** All 25
screenshots were reviewed in `build/clothing-056/obs057-screenshot-manifest.md`. The owner accepted
only provisional clothing picks: CITYWATCH for `H3HalfElfMCaster`, HARPER for
`H3HalflingMRanged`/`H3HalflingMCaster`, and female HIGHCIV-CLEAR with DROW-CONTROL as the
inherited-template alternative. Their real portraits are inherited and visibly mismatched; no
reviewed shot proves a natural production spawn. `H3HalflingBase` has no acceptable pick (shadow
portrait; REFUGEE also has bare knees). Obs058 subsequently captured `H3HalfElfFCaster` and the Gith control; natural production remains unproven.

The follow-up source appends **four H4 filters / six probe-only templates** at indices **133–136**.
All **206 old nodes, 115 live mappings and 132 old filter blocks are byte-identical**; new totals are
**212 nodes / 136 filters**. Every H4 variant keeps its exact H3 parent, stats, CVRID and
VisualTemplate shape and adds only the vanilla donor's paired `Icon` + `GeneratePortrait`. There is
no `pool` key, parent override or production promotion. The installed dev pak is **1,022,124 bytes**,
SHA256 `6409ca5f66d0a8de8521896cad5f47758a0574e18e99397aaf97e38af39f1918`; it was built once,
hash-verified, installed with owner approval while BG3 was closed, and extracted back file-for-file.
See `build/clothing-056/h4-install/install-verification.md`.

| H4 filter | probe-only variants / A/B question |
|---|---|
| `H4HalfElfMCasterPortrait` | CITYWATCH-PORTRAIT — same H3 CITYWATCH body; exact city-watch portrait pair |
| `H4HalflingMRangedPortrait` | HARPER-PORTRAIT — same H3 ranged HARPER body; exact Harper portrait pair |
| `H4HalflingMCasterPortrait` | HARPER-PORTRAIT — same H3 caster HARPER body; exact Harper portrait pair |
| `H4HalfElfFMeleePortrait` | HIGHCIV-PORTRAIT / HIGHCIV-CLEAR-PORTRAIT / DROW-CONTROL-PORTRAIT — same three H3 body shapes with their exact female portrait pairs |

Run the H3 control and H4 partner in one session; acceptance is unchanged body/clothing/stats with
only the portrait changed. Natural-production captures remain open; obs058 covers the female-caster
and Gith labelled controls. Exact acceptance steps and the next-observation rule are in
`build/clothing-056/live-runbook-h4.md`. Vanilla donor
chains: `build/clothing-056/obs057-portrait-donor-chains.txt`; regression checks:
`tools/test_look_portrait_probes.py` and `tools/test_look_append_probes.py`.

**Obs062/063 HARPER probes and installed direct-root check (both live passes 3/3; natural-production proof open).** After all three
sampled production halfling roots still failed strict clothing with REFUGEE, the owner selected
**Probe HARPER first**. `APPEND_EXACT_ROOT_DRESSED` adds three filters / six probe-only templates
at indices **137–139**. Each filter spawns the exact production root as BARE, a minted-child
REFUGEE-CONTROL and a minted-child HARPER. The children share the exact root as parent and differ
only by Name/MapKey/CVRID; the duplicate REFUGEE child isolates minted-child inheritance from the
donor change. No `pool`, parent override, VisualTemplate, Equipment, Icon or GeneratePortrait is
allowed. Generated look totals remain **218 nodes / 139 filters / 115 live mappings**; both generated
look files remain byte-identical. The source candidate changes exactly three `ChaosTeams.lsx` CVRID
lines: only the three listed roots are promoted and the other 100 stay REFUGEE.

| H5 filter | Exact production root / labels |
|---|---|
| `H5DruidShifterL11` | `CHAOST_druid_shifter_L11_halfling_m_d74818c9…` — BARE / REFUGEE-CONTROL / HARPER |
| `H5FighterBruteL8` | `CHAOST_fighter_brute_L8_halfling_m_c83435e8…` — BARE / REFUGEE-CONTROL / HARPER |
| `H5FighterDualL11` | `CHAOST_fighter_dual_L11_halfling_m_39a0ed84…` — BARE / REFUGEE-CONTROL / HARPER |

Obs062 acceptance passed: mechanics matched within each trio, BARE and REFUGEE-CONTROL reproduced
the obs061 ragged/control appearance, and HARPER passed strict front/back clothing on all three
roots. The owner clarified that the control knee opening is intentional rags/commoner clothing.
Portraits stay inherited and still mismatch; they are judged separately. This remains direct probe
evidence, not natural-roll or production-`EquipMob` proof. Evidence: observation 062 and
`build/clothing-056/production-inspection/obs062-screenshot-manifest.md`. The owner subsequently
selected exactly these three roots. Dev pak `3a15ab7f…` is now installed and fresh-extraction
verified. Obs063 then independently verified all six direct-root front/back captures: **3/3 strict
clothing passes and 3/3 exact mechanical-identity matches**; inherited portraits still mismatch.
Evidence: observation 063 and `build/clothing-056/production-inspection/obs063-screenshot-manifest.md`.
In this candidate BARE uses HARPER and REFUGEE-CONTROL preserves the old donor;
natural-production proof is explicitly open by the owner's direct-roots-only choice. Historical probe steps:
`build/clothing-056/production-inspection/live-runbook-h5-exact-root.md`. Installed-candidate runbook
and commands: `build/clothing-056/production-inspection/live-runbook-harper-three-production.md`
and `harper-three-packtest-commands.txt`. Regression spec: `tools/test_look_exact_root_probes.py`.

### 3.10d `!chaos_gear [guid]` — what is actually equipped? (obs028, read-only)

Answers the question the pack-give log cannot: which item GUIDs occupy the live slots, and
what root template each item resolves to through `Osi.GetTemplate`. No argument inspects the
**host**; `!chaos_gear <guid>` inspects that character. It logs stat/level/race and the
template's `default set`, then one row per slot:

- weapon slots: `Melee Main Weapon`, `Melee Offhand Weapon`, `Ranged Main Weapon`,
  `Ranged Offhand Weapon`;
- body slots: `Breast`, `Underwear`, `Boots`, `VanityBody`, `VanityBoots`, `Helmet`,
  `Cloak`, `Gloves`, `Amulet`, `Ring`, `Ring2`;
- independent `api weapon` (`GetEquippedWeapon`) and `api shield` (`GetEquippedShield`)
  cross-checks.

```text
chaos_gear: <guid> | stat CHAOST_fighter_dual_L8 | level 8 | race Halfling
chaos_gear: default set <template default>
chaos_gear: Melee Main Weapon item <guid> template WPN_HUM_...
chaos_gear: Melee Offhand Weapon item <guid> template WPN_HUM_...
chaos_gear: Breast empty
chaos_gear: Boots item <guid> template ARM_Shoes_...
chaos_gear: api shield empty
```

`empty` means the query succeeded and returned no item; `ERROR` means the query threw and the
remaining rows still run. A template-read failure keeps the item GUID visible and logs a
separate error. The command calls **read APIs only**. Offline gate:
`/tmp/opencode/luachk/bin/python3 tools/sim_gear_command.py` (29 checks; the same sim fails
against the pre-command Equip.lua).

⚠️ This is an **equipment-slot witness, not a visual-composition witness**. Obs028 proved that
slots, weapons and AC can change while the CHAOST body art stays identical. It also proved
that packs given immediately after `CreateAtObject` no-op while the same packs work on settled
mobs, so run this after the spawn has settled when investigating that timing bug. Each
`CharacterGiveEquipmentSet` call replaces the previous set; do not infer additive layers from
two successive gives.

### 3.11 `!chaos_rounds` — is the round clock live? (v3.83)
```
rounds: 1 open combat(s) - round 4 [osiris raw 4] 33 turn events, 12 in combat
round policy: Combat_ab12…: wave 1 landed | escalation 1/3 used, accumulator 0%, rolls from round 4, tier-1 wave 34% -> tiers x1/x2/x3, quiet through round 9, nudge round 6
```
- `round N [source]` — `osiris` = the engine's own `CombatRoundStarted(combat, round)` is
  firing (CONFIRMED in the owner's playtest log 2026-12-06 — authoritative). `turns` = the
  fallback estimate (TurnStarted count / who-is-in-combat), ±1 round coarse. `raw N` is the
  number the engine itself carried; the mod normalizes the FIRST one it sees to round 1, so
  `raw 0` vs `raw 1` only settles how BG3 numbers them.
- `turn events` — characters that have begun a turn. Per CHARACTER, not per round: a
  8-players + pet vs 3-spiders fight logged 11 turn events while still in engine round 1.
- `in combat N` — live `DB_Is_InCombat` count (that DB is still filling at `CombatStarted`,
  which is why a first snapshot of 6 for a ~12-actor fight is normal).
- `round policy:` (from `ChaosRoundsDebug`, Chaos.lua) — per armed combat: wave rolled and on
  which arrival round, escalation waves spent (of the ladder's length), current accumulator %,
  and the round the escalation rolls start for THIS combat. Once a wave has landed the line
  also carries the **ladder state**: the tier-1 strength the later tiers multiply (x1/x2/x3),
  the round the free timeslot runs through, and the round the next nudge toast is due. That window is resolved from the party count on the
  combat's first round tick (counters do not agree that early — `DB_Players` is the floor);
  before it resolves the line shows the party-4 estimate and says so.

⚠️ No need to call this every turn: each round step already logs
`round clock: <combat> -> round N (CombatRoundStarted raw N) in combat M`, and the ladder
narrates itself: `escalation roll:` (the dice), `escalation ladder: tier N = …` (the
multiplier), `escalation: wave N lands in round R - quiet through round Q`,
`quiet timeslot over`, `escalation nudge:` (the toast). Grepping `round clock:` /
`escalation` reconstructs a whole fight in one pass.

### 3.12 `!chaos_round [n]` — fast-forward the round clock (v3.83)
Advances the single open combat's clock n rounds (default 1). Synthetic: the engine keeps
fighting its own round, but the mod's arrival round and the escalation accumulator react as
if those rounds had passed — the way to reach the escalation window (round 4 for an 8-9
party on baseline, v3.83.3) without playing ten rounds.
Needs exactly one open combat (two fights at once = ambiguous, the command refuses).
Pressing it repeatedly walks the whole v3.84 ladder: wave 1, then the free timeslot (the log
says `quiet through round N` and no rolls happen during it), then wave 2 at double the budget,
and so on — one press per round, so a 3-wave ladder is reachable in ~15 presses.
`chaos_round: <combat> clock now at round 9 (synthetic - the engine is unaffected)`

PROVEN live (owner test 2026-12-06, `disposable-text/008-reinfocement-v2-arriving-after-round-1.log`):
ten presses inside one fight produced `escalation roll: … round 10 +6 -> chance 6%, rolled 69
miss`, then `round 11 +7 -> chance 13%, rolled 4 HIT, strength 39%` →
`wave: escalation strength 39% -> budget 12` → `wave done: 2 spawned, pack 10 / 12 spent`
plus the join toast. (That run predates the v3.83.3 half-ramp: 39% would be 32% now.)

### 3.13 `!chaos_toast [ms] [text]` — toast probe (v3.83)
Pushes one announcement through `Channels.Announce` to the client IMGUI toast. Bare call
sends a sample line at the combat stay (3 s). With ms: `!chaos_toast 8000 long stay test`.
Use it to check that the toast channel is up, that a wording line is not too wide, and to
compare stays (combat toasts 3 s vs the 10 s load-time summaries) without needing a fight.

### 3.14 `!chaos_tune` / `!chaos_tune_next` — the numbers, live (v3.92)

Built for the balance loop: this sets the reinforcement numbers exactly — no stats edit, no
repack, no relaunch. Every decision re-reads `diffProfile()` at roll time, so a change lands on
the **next** roll (a wave already armed for the current fight keeps its plan). Since v4.8.1 the
five wave knobs are **console-only** (their panel shouts were removed at owner request); the
nemesis tier and the XP tier keep their panel shouts.

```
!chaos_tune                  # the live line for this difficulty + the knob table
!chaos_tune chance           # one step up (wraps at the top)
!chaos_tune odds 6           # jump straight to an index
!chaos_tune nemesis 4        # nemesis tier straight to Off (v4.8.1)
!chaos_tune xp 2             # XP tier straight to Quarter (obs044 feature)
!chaos_tune reset            # this difficulty back to its defaults
```

| knob | what it bends (v3.114 per-round model, Tune.lua header is authoritative) | steps (index) |
|---|---|---|
| `chance` | `ceiling` — the wave-chance ceiling (factor of the difficulty base) | ×0.5 / 0.75 / 1 / 1.25 / 1.5 / 1.75 |
| `round` | `minRound` — the grace round before waves may arrive (absolute) | 1 / 2 / 3 / 4 / 5 / 6 |
| `ladder` | `cooldownBudget` — escalation cooldown budget (factor) | ×0.5 / 0.75 / 1 / 1.25 / 1.5 / 2 |
| `odds` | `ramp` — the per-round escalation ramp (factor) | ×0.5 / 0.75 / 1 / 1.25 / 1.5 / 2 |
| `size` | `budgetMul` — how big a wave is (factor) | ×0.5 / 0.75 / 1 / 1.25 / 1.5 / 1.75 |
| `xp` | the **kill-XP tier** (obs044, owner 2026-01-01) — how much kill XP the mobs the engine spawns grant; read by XPTier.lua via `TuneXPTier()`, NOT merged into `diffProfile()`; panel shout `Shout_CHAOS_TuneXP` (v5.3: its name shows the current setting, e.g. "Chaos Tune: XP Tier (current: Quarter)", same runtime-loca pattern as the nemesis title) | **Full (default = 100%, current behavior)** / Quarter (25%, floor-rounded, via the pak's `CHAOS_XP_QUARTER` reward node) / None (0% — battles + loot only) |
| `nemesis` | the **nemesis party tier** (v4.8, owner 2026-12-30; v4.8.1 adds Off) — read by Nemesis.lua at trigger time via `TuneNemesisTier()`, NOT merged into `diffProfile()` | Easy (level bump −2, budget rand 0–1 + pity counter, out-of-combat variants off) / **Normal (default = the playtested sweet spot)** / Hard (level bump +2, otherwise Normal) / **Off (v4.8.1: team fully inert — no triggers, no force spawns, no budget/pity accrual)** |

Knobs are factors on the difficulty you are playing, so Tactician stays Tactician and Honour keeps
its own vanilla numbers; landing back on the default index clears a knob. Bent values are marked
`*` in the summary, shown on the panel-open toast, printed after every cast, and listed by
`!chaos_status` (`tuning (tactician): ...`). They persist in `ChaosReinforcements.tune` and are
logged at load — never silently on. **The tune file stores knob positions by INDEX — only ever
append new positions to a knob's value list, never insert or reorder** (v4.8.1 appended Off as
position 4 for exactly this reason; GOTCHAS §18).
Still console-only (not knobs): `stackMin/stackMax` (the miss ratchet), `wild`/`heartbeatMs`,
`secondWaveMax`, `extraDice`, `leader`, `maxSpawns`, `chanceType`.

### 3.15 `!chaos_diff [auto|baseline|tactician|honor]` — the difficulty probe, probed (v3.103)

Obs #013: an Honour playtest logged `encounter draw: second wave 10% (band 0-10%, difficulty
baseline)` — i.e. the honour ladder had never been live in any captured session (GOTCHAS §3).
This command runs the probe on demand and prints what each check actually saw:

```
difficulty: honour (console) - honour: DB_HonorMode_Enabled has 1 row(s) | hard: HEALTHBOOST_HARDCORE active on mob 4adb3f0f-…
difficulty now: honour | wave chance 60% (cap 60%) | second wave draw 0-30% per fight | extra dice 2 | chaos type 30% | wild chance 45% | budget x1.5 | arrival round 2 | ladder anchor 8
```

Reading the evidence half:

| Evidence says | Meaning |
|---|---|
| `DB_HonorMode_Enabled = nil` / `:Get refused` | the Osiris story is not queryable in this context — the probe is running too early (it must not run inside `SessionLoaded`) |
| `DB_HonorMode_Enabled empty` | the level is up but vanilla has not written the honour fact yet (it is written off `LevelLoaded`), **or** the game really is not Honour |
| `HEALTHBOOST_HARDCORE: no mob in reach to test` | the hard check had no subject (out of combat); a `baseline` read like this stays *provisional* and is retried (throttled 15 s) |
| `HEALTHBOOST_HARDCORE absent on N mob(s)` | positively not hard — Tactician/Honour put that status on **mobs**, never on players |

`!chaos_diff honour` (or `tactician` / `baseline`) pins the tier without probing — memory-only,
cleared by `!chaos_diff auto` or a save load — so both ladders can be A/B-ed in one session.
Note the ladder difference is large (baseline 30% waves / band 0-10 vs honour 60% / band 0-30,
plus `extraDice`, `chaosType`, wild rate and budget), which is exactly what obs #013 was missing.

### 3.16 `!chaos_up` — how many packs are up, and where (v3.105)

The owner's convenience ask: the wild engine holds up to `WILD_MAX_GROUPS` = 3 packs at a time and
there was no way to see the current number in play.

⚠️ **A number badge over the settings-panel hotbar icon is not reachable from Lua** (checked
2026-12-11, do not re-litigate): BG3 draws that corner number from a spell's CHARGES, and nothing
can set charges at runtime — no `Charge*` call exists in `story_header.div`, none in the vendored
SE API; the shout's hover text is a static loca handle (`data "Description"`), so "hover shows the
count" is out for the same reason. The live count therefore rides the toasts the wilds already fire:

```
A hostile warband prowls nearby... (2/3 up)
The wilds quiet down (1/3 up)
```

- **up = roaming, not yet engaged**: a pack that aggros leaves `groups` and becomes an ordinary
  fight, so it is not counted (and the `dropped` toast deliberately does not fire for aggro — the
  party notices that by itself).
- The count suffix is on the three arrival toasts, the load-time adopt toast, and on every removal
  the party did not cause by fighting (idle reaper, TTL expiry, wiped-out pack).
- Toast width: the project rule is ≤82 chars/line (`sim_join_toast.py`); the adopt wording was
  shortened so the suffix fits.

Console detail, one line per pack (shape, not a capture):

```
wild packs up: 2/3
  pack 3 - 5/5 alive, Humanoid (evil) map 118, -241 96m away - fades in ~5min
  pack 4 - 3/6 alive, Undead (evil) map 305, -118 214m away - fades in ~17min
```

The total is also in the pipeline snapshot: `!chaos_status` → `groups 2/3` (§3.2). `!chaos_kit`
(§3.10) inspects the nearest pack's gear.

### 3.17 `!chaos_pathprobe [m]` — the reachability witness, live (v3.111 shape probe; v3.112 full pattern; PROVEN + gate shipped v3.113)

Owner report 2026-12-18: a wild pack half-spawned inside a sealed mountain pocket behind
the Underdark sigil (2nd in 100+ packs). Both placement layers validate **walkable, not
reachable** ground (GOTCHAS §3) — an isolated navmesh island passes `FindValidPosition`
and the `AppearAtPosition` fallback alike.

**v3.111 ran** (owner, at the sigil ~(-47, -138)): `type(Ext.Level) = table` on the
server, working call shape = entity handle (`Ext.Entity.Get(guid)`) + vec3 table, but the
console warned "no pathfinding was performed". **Source dive** (Norbyte/bg3se
`BG3Extender/Lua/Libs/Level.inl`, now in GOTCHAS §2) resolved it: `BeginPathfindingImmediate`
only allocates the `AiPath`; **`Ext.Level.FindPath(path)` runs the search and returns
`path->GoalFound`** — a boolean reachability witness. Immediate paths auto-release on the
next engine tick, so begin + find + release must be one Lua execution.

**v3.112** runs that full pattern with two controls: positive (N metres east, default 30 =
the wild spawn ring) and negative (300m straight up, unreachable by construction), logging
`FindPath` / `GoalFound` / `SearchComplete` / `DestinationReached` / `ErrorCause` /
waypoint count per control. Read-only; nothing spawns.

**Reading the result (PROVEN 2026-12-18):** positive `FindPath=true` (5 waypoints on open
ground) + negative `FindPath=false` (300m up) — the witness pair is honest, and the
v3.113 `findGroupSpot` pocket guard now gates on `GoalFound` (GOTCHAS §2/§3). Caveat
learned live: pick the positive control on known-open ground — an early run at the
sigil failed its positive control because 30m east was inside rock, not because the
witness lied. `ErrorCause`/`DestinationReached` are NOT honest fields (ErrorCause=3 on
both success and failure); gate on `GoalFound` only.

### 3.18 `!chaos_despawn [nocorpses] [nonemesis]` — despawn everything we spawned (v4.2)

The panic button for testing: one cast/command and every mob this mod spawned is gone, so a
playtest can continue without reloading the save. Sources enumerated (union, deduped by raw
guid across Osiris guid shapes): the nemesis party (active roster + waiting ambush + armed
flee — disarmed and **fully reset first**, because the death→resurrect→flee chain would
otherwise resurrect a deleted member), every wild group's members (tracked and adopted),
the spawned registry (reinforcement-wave leftovers), and the gear-ledger owners (mobs whose
dropped items may still lie around). Per guid: liveness via `Osi.IsDead` (never `IsDestroyed`
— it throws on living actors, obs #020), live mobs and (by default) corpses get
`Osi.RequestDeleteTemporary` — proven to work **in combat** and to end the fight when the
last enemy is removed (obs #020) — with `Osi.SetOnStage(guid, 0)` as fallback when the delete
is refused (non-temporary actor); corpses take their loot with them (established corpse-reap
behaviour), `nocorpses` keeps them lootable. `ReapOwnedGear` runs per guid (every alias
shape — it matches the owner string verbatim), the spawned registry and leader-names ledger
entries are dropped, and the wild-group registry + its savegame ledger are cleared, so a
save/load afterwards cannot resurrect or double-count anything. The host is skipped
defensively; vanilla actors are never touched because every guid comes from our own
registries. A toast + log line summarize: `despawned N mob(s) + M corpse(s) (K kept,
R refused); G group(s) cleared`. Limitations: mobs that are ours but in NO registry (true
orphans from old saves) cannot be enumerated by the current registry union. Registered
read-only `!chaos_identityprobe` and the wider `!chaos_log` are installed and have live
registry/ledger enumeration evidence (OBS034, §3.19); despawn remains unchanged and
registry-only. The current `CHAOS_Spawn` tag channel is broken—the real component lacks the
tag—so no tag-based expansion is authorized. The nemesis reset re-arms
the system fresh on its next trigger roll (it resets, does not disable). Sim gate:
`tools/sim_despawn_all.py` (52 checks).

### 3.19 `!chaos_identityprobe [radius]` / `!chaos_log [all]` — file-based identity evidence

Local checkpoints **`1734a16`** (probe) and **`e0fd58f`** (log) register both commands in
`BootstrapServer.lua`; they are not raw client-console Lua. They are installed in Extended
**838,222 bytes / `e4d7a816d75f6dc6ffb252d2fe3a14bb5a574c008e22d9f684dbf99df61c97b6`** and
OBS034 has now exercised both on the live server VM. They do not spawn, delete, apply/remove
statuses, tag, equip, set levels, or clear/write registries. The only writes are the normal
mod log and the named report file. Local **`0734878`** subsequently fixes the invalid stat
`Boosts` read described below; that fix is **not installed**. The separate mutating tag
diagnostic is local **`bd841a2`**, also **not installed** (§3.20).

#### `!chaos_identityprobe [radius]`

- One-shot and bounded: radius defaults to **30** and clamps to **1..200**; scan cap defaults
  to **5000** (the exported report function clamps it to **1..10000**); at most **25** tagged
  samples per handle scan. Bad handles, failed iterators, and failed API calls are reported
  without aborting the remaining probes.
- Writes `…/Script Extender/Chaos_identity_probe.txt`; the console/mod log gets only the
  completion summary. It type-checks `GetAllEntities`, `GetAllEntitiesWithComponent`,
  `GetAllEntitiesWithUuid`, `GetEntitiesAroundPosition`, `HandleToUuid`, `UuidToHandle`,
  `Ext.Vars.GetEntitiesWithVariable`, and `Ext.Timer.ClockEpoch`.
- Host controls cover `Passive_CHAOS_Config`, negative `CHAOS_NOPE`, and `CHAOS_Spawn`; a
  registry GUID is the positive tag control. It scans `ServerCharacter`, entities around the
  host, the UUID map, and `ChaosUL_Probe` / `ChaosUL_Gear` / `ChaosUL_Names` /
  `ChaosUL_Groups`. Empty variable results are explicitly **INCONCLUSIVE**, because the live
  ledger backend may be modvar rather than host user vars.
- Handle→GUID fallback order is `Ext.Entity.HandleToUuid(handle)` → `handle.Uuid.EntityUuid`
  → `Ext.Entity.Get(handle).Uuid.EntityUuid`. Only plain GUID strings are retained. Raw
  false/nil answers stay raw: in particular host `IsTagged = nil` is not normalized to `0`.
- **Live OBS034:** every requested enumeration/handle API answered as a function on the
  server. `HandleToUuid` resolved all 1,521 initial ServerCharacter handles and all 75
  around-position handles; after nine production spawns the global scan rose to 1,530 (+9).
  The UUID-map scan reached its intentional 5,000 cap. A radius-30 around-scan did not include
  a group ~65m away (expected, not an enumeration failure). Registry controls found all nine.
- **Tag channel is broken, not merely unproven:** the positive registry GUID and all nine log
  records returned `Osi.IsTagged = nil`, and the living paladin's actual `TagComponent` had 13
  UUID tags but no `CHAOS_Spawn`. Two arguments are correct; a third argument is refused as an
  invalid arity. A known vanilla GUARD tag returned 1 in both full `NAME_GUID` and raw-UUID
  forms. Do **not** build automatic despawn, Notable Features metadata, or periodic kills on
  the current tag channel; see OBS034 and §3.20.

#### `!chaos_log [all]`

- Writes `…/Script Extender/Chaos_spawn_log.txt`; no argument and `all` are equivalent.
  Other arguments are rejected with usage. In particular there is **no `leaders` filter**:
  `ChaosLeaderNames` also contains ordinary `FlavorNameFix` renames and is not role proof.
- Records are deduplicated by canonical raw GUID, with the host skipped in raw and named
  shapes. Original aliases, source labels, wild group IDs, remembered names, and records are
  sorted deterministically. Sources are `registry`, `nemesis`, `gear-ledger`, `spawn-names`,
  `name-ledger`, `persistence-probe`, `wild-groups`, and `wild-group-ledger`.
- This is a **registry/ledger union, not a world iterator**. Tag-only actors absent from every
  source and unregistered diagnostic spawns (for example the despawn-probe wolf) are outside
  its scope. The persistence-probe ledger is included under its own diagnostic label.
- `record` rows have this fixed tab-separated shape (31 fields including the row kind):

  ```text
  record guid sources aliases groups stat level entityLevel race dead hp maxhp rootTemplate templateType statsId displayName position Str Dex Con Int Wis Cha tag guardActive guardApplied hardcoreActive hardcoreApplied honourActive honourApplied entityRead
  ```

  `name`, `creation-template`, `spells`, `stats`, and `gear` rows carry the remaining evidence;
  `source`, `warning`, `host`, and `summary` rows describe coverage. Tabs/CR/LF inside values
  are escaped. `creation-template` is static ledger metadata (currently the persistence
  probe); `rootTemplate` in `record` is a **live entity read**, not proof of the creation
  template. HP, abilities, statuses, spellbook (40 unique entries cap), supported stat fields,
  and the existing 17-row `GearSnapshot` are read **live at dump time**, never pre-recorded as truth.
- `stats` rows have the shape `stats guid stat DefaultBoosts boostsField passives`. On this SE
  build character stats have no readable `Boosts` property; local `0734878` therefore emits
  **`NOT_APPLICABLE:character-stat`** instead of probing it and adding console errors. The
  summary keeps `warnings` for source warnings and adds **`statReadErrors`** for stat-read
  failures, so a clean-looking `warnings=0` cannot hide those errors. The installed pak still
  has the old invalid read until `0734878` is installed.
- Persistent reads use `LedgerReadOnly`, which does **not** call `resolveBackend()` and therefore
  cannot trigger its write/read marker probe. If the backend is undecided/failed, existing
  modvar and host views are read without writes and merged with exact deduplication; the
  source note says `read-only view=…` and marks any partial view. No ledger is cleared or
  migrated by the command.

Offline acceptance at local **`bd841a2`** (real Lua source, lupa): `tools/sim_identity_probe.py`
**65/65**; `tools/sim_identity_log.py` **72/72** plus **10/10** real Common read-only exporter
checks; `tools/sim_nemesis.py` **845/845**; `tools/sim_tag_probe.py` **60/60**. All **29/29**
sim harnesses and **104 pytest passed / 1 skipped / 26 subtests** pass; Lua lint **23 files /
0 errors**. The `0734878` pre-fix source fails exactly five intended stat-read checks; earlier
mutation copies for dropped varargs, false spell truncation, and the missing Nemesis snapshot
also fail as intended. Live evidence and captures are in `docs/disposable-text/034-*`.
**The installed `e4d7a816…` pak predates both `0734878` and `bd841a2`; neither local fix is
installed. Any new build/install needs fresh closed-game owner approval.**

### 3.20 `!chaos_tagprobe <guid>` — MUTATING server tag diagnostic (OBS034)

**Status: commit `bd841a2`, installed since install-2; live OBS035 result `set=no`
(server `SetTag` executed without error but never changed `Tag.Tags`; see §3.21 and
`docs/OBS034-RESUME.md`).** This command exists to settle why the current `CHAOS_Spawn`
ownership tag is absent from real `TagComponent`s. It is not a read-only command and not a
production fix. Raw client-console `SetTag` was inconclusive because raw Lua is client-side;
this registered command runs on the server VM.

- **Target gate:** one explicit raw or named GUID, canonicalized with `RawGuid`. It refuses an
  invalid GUID, unavailable host, the host itself, a dead/unreadable-dead target, a target not
  in `SpawnedRegistryGuids()`, or a missing entity/`Tag.Tags` component **before any write**.
  Companions and vanilla actors therefore fail closed unless they are registered mod spawns.
- **Candidate:** only `CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3` (raw UUID
  `7dbec34c-6623-5560-9064-d31f69aeb3e3`), generated deterministically with UUIDv5. Production
  adoption and namespace freezing are separate owner decisions.
- **Evidence before mutation:** the report is saved before `SetTag`; if that initial save
  fails, the command refuses to write. It then records combat, full/raw `Osi.IsTagged`, and the
  actual `Tag.Tags` component. Both raw UUID, full `NAME_GUID`, and mixed storage shapes are
  recognized; component evidence, not `IsTagged` alone, determines the immediate set result.
- **Cleanup before timers:** `ClearTag` and an immediate component read happen synchronously
  before any timer, with another report saved. Timer loss therefore cannot leave a newly
  written tag that has not at least had a cleanup attempt and report. Post-clear +500ms and
  +2s readbacks follow, with **at most one** additional `ClearTag` retry. Final results are
  `CLEARED`, `RESIDUAL`, or `UNKNOWN`; `RESIDUAL` can include async settle lag, so read the
  +500ms/retry rows rather than treating the final word alone as proof.
- **Scope:** no spawn, delete, save, status, gear, level, faction, registry, or other mutation.
  If a candidate is already present, `SetTag` is skipped and the run is cleanup-only. The
  fixed report `Script Extender/Chaos_tag_probe.txt` is overwritten on each run; preserve it
  after every supervised run. A currently registered living target is required—spawn first,
  then choose one of its GUIDs. No save/reload is authorized as part of this probe.
- **Verification:** `tools/sim_tag_probe.py` **60/60**, all **29/29** sims, **104 pytest /
  1 skipped / 26 subtests**, Lua lint **23/0**. Two independent read-only reviews examined the
  implementation; the second found no install blockers after the report/storage/cleanup
  revisions. Plain-table stubs cannot prove live SE userdata, collection, timer, or `Osi.*`
  behavior. Live server acceptance and any subsequent production `CHAOS_TAG` change remain
  separate approvals. Evidence/review: `build/obs034-tag-probe-review/`,
  `build/obs034-full-sims-v2/`, and `docs/disposable-text/034-5-server-probe-plan.md`.

### 3.21 `!chaos_tagprobe2 <guid> [readonly]` — discriminating tag diagnostic + READ-ONLY witness (OBS035/037)

**Status: commit `e5483bc`, INSTALLED in install-3 (pak `64fef1c8…`); live obs 036 DONE —
tag channel fully characterized (see GOTCHAS tag entry and `docs/disposable-text/036-analysis.md`):**
`SetTag` exists with a 2-param overload (wrong arities error explicitly); engine-known names
are accepted (AVATAR: IsTagged 0→1 immediately) while unknown names are refused (candidate nil
throughout); **the TagComponent syncs asynchronously** (gained the raw UUID by +500ms, cleared
by +2s) so immediate component readbacks are unreliable witnesses; the `knownTouched` gate +
bounded retry left the target clean (known-clear=CLEARED, no residual). Note: the RESULT
line's `known-set` is computed from immediate readbacks only — in obs 036 it read `no` while
the delayed watchers proved the write took (conservative false negative; raw report
conclusive). Follow-up
to §3.20 after the live OBS035 result `set=no`: the v1 server `SetTag` executed without error
but never changed `Tag.Tags`. v2 discriminates the hypotheses in one supervised run —
H1 (engine refuses unknown tag names; tags must be content-defined), H2 (Osiris-side store
split), H3 (`Osi.SetTag` absent / silent no-op).

**OBS037 update (install-4, pak `e6a144a8…`, tag minted):** the candidate name is now
ENGINE-KNOWN — live proof: `IsTagged` full/raw = 1/1 after a runtime write (OBS036: nil).
Template-borne tags ride on team-mode/wave/nemesis spawns from creation (our CHAOST/
CHAOSDRESSED templates) and are NOT runtime-clearable (clear = RESIDUAL); runtime-set tags
clear normally. Pool-mode spawns (CreatureDB vanilla templates) had no tag until the
`CHAOS_TAG` constant was pointed at the minted full form (see GOTCHAS). The mutating mode's
registry gate refuses every reloaded actor (session-local SPAWNED) — use `readonly` mode
for those.

- **Same v1 gates:** living, registered, non-host target; valid GUID; entity + `Tag.Tags`
  readable; report saved BEFORE the first write anywhere (fail closed, one bounded re-save so
  the refusal itself persists); synchronous clears before any timer; at most one bounded
  retry. Fixed report `Script Extender/Chaos_tag_probe2.txt` (separate from v1's file),
  overwritten each run — preserve after every run. A `runEpoch=` header (ClockEpoch) makes
  stale reports detectable.
- **Read-only controls first:** `IsTagged` on the target's own first UUID-shaped component tag
  (expect 1) and on engine-proven vanilla names in both full and raw forms —
  `GUARD_0b52f35e-fb1f-4865-bcd2-5d21ef7343cd` (OBS034: 1 on carriers) and
  `AVATAR_306b9b05-1057-4770-aa17-01af21acd650` (OBS034: 0 on host = known-valid-absent).
  Selection is dynamic per target; nothing assumes a tag is present, and a truncated
  before-scan (cap 256) blocks selection because absence would be unprovable.
- **Arity discrimination, side-effect-free:** 1-arg and 3-arg `Osi.SetTag` calls aimed ONLY at
  the nonexistent GUID `00000000-0000-0000-0000-000000000000`, so any matched overload has no
  real target. Error vs ok distinguishes "no matching overload" from "a call path executed".
- **Unknown-candidate write** (v1 repeat, same-run contrast): `CHAOS_Spawn_7dbec34c-…` +
  component readback.
- **Known-valid-absent tag write (the H1 discriminator):** the first known tag answering 0 in
  both forms and absent from the component (GUARD preferred over AVATAR for narrower
  semantics). Full form first; raw form only if full did not take (bounded). Component
  readback after each; `IsTagged` is recorded but the COMPONENT is the witness. The write only
  ever ADDS an absent tag; known-tag `ClearTag` runs ONLY when the write was observed to take
  (`knownTouched`), so a pre-existing content tag is never removed.
- **Cleanup:** synchronous `ClearTag` of the candidate (unconditional — probe-minted UUID) and
  of the known tag (only if observed present) before timers; +500ms readback with at most one
  retry; +2s final `RESULT` line: `unknown-set=… known-set=… unknown-clear=… known-clear=…
  arity-1arg=… arity-3arg=… known-tag=…`. Any final RESIDUAL also fires a loud mod-log
  WARNING. Residual bound: at most one engine-known vanilla tag on that disposable
  `_Temporary` spawn until it despawns.
- **READ-ONLY mode (`!chaos_tagprobe2 <guid> readonly`, OBS037 follow-up):** zero writes of
  any kind — no SetTag/ClearTag, no timers, no registry gate (works on reloaded and
  unregistered actors, which the mutating mode refuses). Witnesses: component scan,
  `candidate-in-component` presence + storage shape, explicit `candidate.isTagged-full/raw`
  (nil = unknown name, 0 = known-absent, 1 = present), `legacy-bare-name.isTagged` contrast
  (the pre-mint `CHAOS_Spawn` string), own-tag + GUARD/AVATAR read controls. Report goes to
  the SEPARATE fixed file `Script Extender/Chaos_tag_read.txt` so read-only captures never
  clobber mutating-probe evidence; `runEpoch` header as usual.
- **Reading the result:** known-set=yes + unknown-set=no in the same run → H1 confirmed
  (a production ownership tag must be content-minted, e.g. `Tags` on CHAOST root templates —
  separate approval). known-set=no with arity errors → H3 likely. IsTagged=1 but component
  absent → H2.
- **Verification:** `tools/sim_tag_probe2.py` **99/99** (real Lua source via lupa; H1/H2/H3
  world modes; fault-injection and truncation worlds; readonly-mode worlds incl. minted/
  unminted candidate names; mutation regressions M1 arity-on-real-target, M2 fail-closed-
  removed, M3 trust-the-write, M4 readonly-path-writes all fail as intended); all **30/30**
  sims, **123 pytest / 1 skipped / 26 subtests**, lint **24 files / 0 errors**. Independent
  read-only review: no install-blocker, 9 findings addressed (4 fixed in code, 2 mitigated/
  documented, 3 accepted with notes) — `build/obs035-tagprobe2/review.md`. The readonly mode
  itself is local-commit-only until the next approved build/install.

### 3.22 `!chaos_scaleprobe <sub>` — OBS042 non-humanoid scaling probe (2026-12-31)

Design question (owner 2026-12-31, beta feedback): non-humanoids spawn at native stats and
stay irrelevant as the party levels (tester ~lvl 9 in Act 1; XP from our spawns is
intended), while humanoids scale via CHAOST teams. Chosen direction: **universal
stat-anchored scaling for all non-humanoids** (real `Ability()` boosts, not flat
RollBonus; 60/30/10 primary/secondary/tertiary distribution; points = clamp(host−2, 0, 20);
HP via IncreaseMaxHP bands or a Vitality lever), **pure scaling — no band-gating**,
**probe-first**. This command is the probe. Probe statuses live in `CHAOS_Boosts.txt`
(CHAOS_PROBE_*, temporary) and the command in `Server/ScaleProbe.lua`.

Run order (everything logs to `ChaosReinforcements.log`; watch with `tail -f`):

1. `!chaos_scaleprobe spawn` — neutral, untagged, unregistered `_Temporary` boar (BOAR_A,
   str 13 / hp 11) at the host; baseline readback at +800ms (stat, level, HP/max, six
   abilities). Vanilla actors are never touched.
2. `!chaos_scaleprobe str` — applies CHAOS_PROBE_STR4 (`Ability(Strength,4)`); readback at
   +600ms. **Answers: does `Ability()` move a live monster's ability scores?**
   (expect Str 13 → 17)
3. `!chaos_scaleprobe stack` — applies CHAOS_PROBE_STR2 (`Ability(Strength,2)`, different
   StackId). **Answers: do same-stat boosts from two statuses stack?** (expect 17 → 19)
4. `!chaos_scaleprobe con` — CHAOS_PROBE_CON4 (`Ability(Constitution,4)`). **Answers: does
   Con move, and does baked monster max HP move with it?** (expect Con yes, max HP NO —
   monster HP is baked; the HP lever must be IncreaseMaxHP or Vitality)
5. `!chaos_scaleprobe hp` — CHAOS_PROBE_HP (`IncreaseMaxHP(50%);IncreaseMaxHP(2d20)`).
   **Answers: what do % + dice do to an 11 HP base, and does it stack with the difficulty
   status?** Record before/after max HP + your current difficulty.
6. `!chaos_scaleprobe ownerlvl` — CHAOS_PROBE_OWNERLVL (`IncreaseMaxHP(Owner.Level)`;
   vanilla-proven syntax). **Answers: does `Owner.Level` work in a boost, and what is the
   mob's effective level?** (pool mobs expected level 1)
7. `!chaos_scaleprobe ea` — `Osi.AddPassive(guid, "ExtraAttack")` — the PROVEN runtime
   route (Toggle.lua grants the config passive this way; the readback logs `HasPassive
   ExtraAttack` + a negative control + Osi.AddPassive/RemovePassive existence).
   **Answers: can we grant a passive at runtime without a new root template?**
   (expected: yes)
8. `!chaos_scaleprobe eastatus` — applies CHAOS_PROBE_EA (status-Boost
   `UnlockPassive(ExtraAttack)` — NOT vanilla-proven syntax; candidate because a status
   persists in the savegame, a bare AddPassive may not). **Answers: does the status
   route work too?** If yes, prefer it for spawn-time mass application.
9. `!chaos_scaleprobe hostile` — ⚠️ flips the probe boar EVIL + enters combat. **Answers:
   does the boosted Strength actually move the ATTACK ROLL, and does the granted
   ExtraAttack produce a SECOND ATTACK per round?** Watch the combat log: attack totals
   vs your AC (d20 + Str mod) and the attack count per round. Run somewhere safe.
10. `!chaos_scaleprobe vit` — READ-ONLY discovery, zero writes: the boar's stat-entry
   `Vitality` via `Ext.Stats.Get` (incl. the level-scaled `Get(stat, 5)` read) + an entity
   component name scan (stat/health/hp/passive-ish shapes). **Answers: is Vitality
   readable, and is there a per-instance stats component that could carry a per-mob
   Vitality write?** (the owner's Vitality-lever idea)
11. `!chaos_scaleprobe cleanup` — `RequestDeleteTemporary` (proven non-combat route).

Send back: the `scaleprobe` log lines + the combat-log attack roll AND attack count per
round from step 9 + your difficulty. Open follow-up if `ea` works: does a bare
`Osi.AddPassive` grant survive a save/reload (the `!chaos_persist` pattern) — that
decides AddPassive vs status route for production. Findings get promoted to
`docs/GOTCHAS.md`; the scaling design is finalized from them. The CHAOS_PROBE_*
statuses are removed after OBS042.

## 4. Raw Lua (not a command, but powerful — and CLIENT-side)

⚠️ CORRECTION (2026-12-05, obs #007 dig): raw Lua (no `!`) runs in the **client Lua VM**,
not the server's global context. Proven by probes: `CHAOS_TEAMS` reads nil there,
`Ext.Template.GetRootTemplate("CHAOST_...")` returns nil (mod server templates invisible),
and `Osi.CreateAtObject` for CHAOST templates returns nil — while the SAME call for a
vanilla template spawns fine (vanilla root templates exist on the client side).
`Osi.*` calls DO work but only those the client may proxy. Consequence: anything that
needs mod globals or CHAOST templates must run as a registered command (Server/ files
register on the server VM — that's why `!chaos*` handlers see everything).

What still works from raw Lua: `_P(Osi.GetLevel(Osi.GetHostCharacter()))`, vanilla-template
spawns, DB queries — fine for one-off engine pokes. Our server `log()` is NOT visible
client-side. Beware: mistakes can still crash the game — no call in our Lua uses a
crash-prone API for a reason (`Osi.SetLevel` — NEVER).

## 5. Not (yet) commands — candidates when a need shows up

Things people try first that DON'T exist as commands (say the word and we'll add):
- `!chaos_wild` — trigger a wild heartbeat roll NOW instead of waiting ≤90 s (crude stand-in
  today: `!chaos_force spawn on` makes every heartbeat spawn, at the forced tier/type)
- `!chaos_despawn` — despawn all tracked wild groups (clean slate between test waves)
- `!chaos_reset` — clear backoff + miss stacks (skip the 8-10 min post-fight cooldown while iterating)
- `!chaos_force race <key>` — pin the TEAM donor race (human/elf/halfelf/halfling/dwarf/tiefling/gith/goblin/halforc) instead of random-per-wave
- `!chaos_force leader on` — force the 10% leader roll (removed with TEST_MODE in v3.33)

Registered in code but **inert**, so it belongs here and not in §1:
- `!chaos_spawn` (`Server/Probe.lua`) — spawns every `TEMPLATES` entry at the host. `Probe.lua`
  is reference-only: `BootstrapServer.lua` never `Ext.Require`s it, so the handler never
  registers in a running game. **Trap: grepping `RegisterConsoleCommand` finds dead files too —
 ### 3.22 Nemesis party tiers + the shared location gate (v4.8, owner 2026-12-30)

The nemesis party (recurring named rival team) is difficulty-tiered in-game and location-gated
like the wild groups:

- **Tier knob** — `Chaos Tune: Nemesis Tier` panel shout (or `!chaos_tune nemesis [index]`):
  cycles **Easy → Normal → Hard → Off** (wraps; v4.8.1 added Off). The shout's **name shows the
  current setting** ("Chaos Tune: Nemesis Tier (current: Normal)") via a runtime loca override
  (Tune.lua `pushNemesisTitle` + Client/TuneTextClient.lua over the ChaosTuneText net channel;
  re-applied on every load — client log `ChaosReinforcements_client.log` shows the writes).
  Easy: team levels −2, per-level budget rand(0–1)
  with a **pity counter** (a level that passed with no spawn forces the next budget roll to
  ≥1 — it guarantees the budget roll, not the encounter; the 34% XP gate and channel
  conditions still apply), and **both out-of-combat variants disabled** (crash-into-combat only).
  **Normal (default) is the playtested sweet spot** (owner playtest 2026-12-30). Hard:
  team levels +2, otherwise Normal. **Off (v4.8.1, owner: the beta tester can disable the
  team without leaving the newest release)**: fully inert like the old dev-only gate — no
  automatic triggers, no console force spawns, no budget rolls and no pity accrual while off
  (disabled levels never count as zero-spawn pity debt); a waiting unengaged exploration
  party (visible or hidden) is cancelled on the next heartbeat (no budget spent); an active party finishes the fight and
  cleans up via the usual disengage/TTL paths; re-enabling on the same level restores the
  ledger budget/spent, at a new level rolls fresh. The tier is read at trigger/spawn time
  (`TuneNemesisTier()`), so a change lands on the next spawn; it persists per difficulty
  in `ChaosReinforcements.tune` like every other knob. `!chaos_nemesis trigger` dumps the
  current tier + pity debt (and runs no upkeep while Off).
- **Exploration distribution** — on Normal/Hard, the out-of-combat heartbeat passes all
  shared gates first, then rolls d100: **1–20 hidden ambush / 21–100 visible exploration**.
  Both use 30–40 m pathable placement and 12 m proximity aggro, and spend the same legacy
  `ambushUsed` out-of-combat slot only on engagement; crash keeps a separate slot and spends
  at spawn. Visible spawns have no AMBUSHING/INVISIBLE status, CanJoinCombat 0, detect timer,
  or Perception roll. Hidden ambush keeps its 20 m passive Perception reveal. The five-field
  trigger ledger is unchanged. `trigger explore` and `trigger ambush` force the respective
  variant without spending budget; Easy remains crash-only and Off cancels either waiting
  variant without spending.
- **Location gate** — both automatic channel slots (exploration, crash) pass `ChaosLocationGate`
  (Common.lua), the wild groups' rules adopted as one shared pipeline: the owner-approved v5.4
  beta `^WLD_` + `^SCL_` level allowlist (Act 1 + Act 2; not spawn-unless-safe), live region +
  crime-region safe havens (grove, camp, cinematics, vistas, the DEN courtyard, the Myconid
  colony), level-name safe patterns, tutorial. New safe havens
  are added to the pattern lists in Common.lua and every channel picks them up. Console
  force routes (`force`, `trigger explore|ambush|crash`) deliberately bypass it (test routes).
  This is the stopgap for the P1 town/safe-place spawns that dev-only'd nemesis in v4.4;
  nemesis is enabled on **dev + extended** paks (core stays out).

 a command is live only if its file is in the `BootstrapServer.lua` require list.**

Maintenance: when you add/remove an `Ext.RegisterConsoleCommand`, update this file —
this table is the single reference point. Diff against the **live** set (commands in
`Ext.Require`d `Server/*.lua`), never against a raw `RegisterConsoleCommand` grep.
