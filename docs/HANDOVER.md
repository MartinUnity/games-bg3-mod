# HANDOVER — state of play (2026-12-03)

## Open right now

- **Wild Shape ✅ VERIFIED (owner verdict 2026-12-03)**: druid Wild Shape is fixed and
  tested in game — tiered forms through lvl6 and the new lvl6+ forms (Moon 6 Panther and
  Owlbear from v3.71 on `fix-wild-monitor-nil-position`) both appear. **CLOSED** the old
  v3.44 "druid Wild Shape pending" task. ⚠️ This fix is currently on a different branch
  (`feat-link-log-script` does not yet have the `WildShape` additions in `gen_teams.py`);
  if we want the code on this branch to match the tested build, we must port/merge it.
- **obs #006 (monk abilities, 2026-12-03)**: owner met a spawned monk: normal attack +
  monk's follow-up bonus attack only, no other monk abilities (Ki/Elemental etc.).
  Likely expected NPC-usable-spell limitation, not a bug — monk uses the `FourElementsThief`
  UCL stand-in and unarmed entry, and NPC AI does not activate the class abilities.
  **No code change**; if owner wants abilities used, need expose as usable NPC spells.
- **obs #007 (bare legs/feet under armor, COSMETIC, 2026-12-03)**: player-selectable
  humanoid visuals (dwarf, gnome, halfling, elf etc.) often render bare-legged/bare-foot
  under scale armor, while created goblins have pants. Low priority investigation:
  body appearance is baked into `CharacterVisualResourceID` (hand props only), so a fix
  means finding better vanilla CVRIDs, regenerating templates and repacking the mod.
- **v3.48.5 (obs #005 log 2026-12-03)**: "goblin druid has fireball". NOT a druid
  spell - the CHAOST_druid_caster kit (CHAOST_druid_caster_L4 DefaultBoosts) has only
  druid-list spells, and no Fireball exists anywhere in our generated data. The fireball
  was a `LOOT_SCROLL_Fireball` from the caster SUPPORT slot: mid band (party lvl 4-8,
  reached at equip tier 3 via `band = gt + 1`) contained Fireball/ChainLightning/
  Confusion (lvl 3-4, 8d6/10d8) - NPC AI does cast scrolls. Fix: mid band now holds only
  lvl<=2 scrolls (Web, Shatter); the lvl3+ scrolls moved to the top band. Same TPK curve
  as obs #001 smokepowder arrows. Pak installed. **Playtest confirm**: `support: caster
  band 2` rolls must only produce Web/Shatter scrolls; Fireball scrolls only at band 3.
- **v3.48.4 (obs #004 log 2026-12-03)**: 4 halfling humanoids rendered "Not Found".
  The linked log contains NO halfling spawn (wild groups were Monstrosity/Undead/Beast,
  TEAM wave half-elf) - so the group was either persisted from an older save or spawned
  after the log was copied. Either way the defect is in `FlavorNameFix`: a SINGLE +500ms
  check, and if the `DisplayName` component wasn't attached yet (settle window) it
  returned without retry - the mob then kept its template loca, which for some
  templates doesn't resolve and renders "Not Found". Fix: retry ladder
  (0.5/2/5/15/30s, "nil" counts as blank) + spawn names remembered in savegame ModVar
  `SpawnNames` (guid->nm, capped 500) + `SweepSpawnNames()` on SessionLoaded
  (2/10/30/60s retries) re-applies names to persisted tagged mobs. Pak installed.
  **Playtest confirm**: load a save with old wild mobs present -> expect
  `sweep namefix: <guid> (Not Found) -> <nm>` lines; freshly spawned groups must show
  `namefix:` within ~0.5-2s and never "Not Found" in the UI.
- **v3.48.3 (obs #003 log 2026-12-03)**: a lvl1 "Dwarf Commoner" JOINED THE PARTY
  during Karlach's recruit dialog. Root cause: the neutral-travelers pool is built from
  `pr = true` CreatureDB entries, and 6 of those are `*_Player_Trailer_*` ROOT templates
  (character-creator donors). `Osi.CreateAtObject` on a player template spawns a
  player-flagged character — the engine then added it to the party on the next
  party-composition change (Karlach joining). Player templates also carry
  LevelOverride 1, hence "lvl1 commoner at party lvl4". Fix: `passesGate` (Common.lua)
  now rejects any entry id containing `_Player_` — one choke point covering wild evil
  packs, neutral travelers, themed pools and Chaos.lua reinforcements (all funnel
  through `gatedPool`). CHAOST team templates are unaffected (their gen_teams.py donors
  are all BASE_*/Guard NPC templates). Neutral pool still populated at low levels via
  the BASE_* player-race entries. Pak installed. **Playtest confirm**: force a neutral
  traveler group (`!chaos_force` tier 1) near a recruit dialog — travelers must spawn
  as plain NPCs (namefix names, no party join), and no `toggle: shouts granted to
  <race>_..._Player_...` lines.
- **v3.48.2 (obs #002 load-into-camp log 2026-12-03)**: loading a save made IN CAMP
  fires NO `TeleportedToCamp` at all (the pair only fires on real enter/leave) — the
  latch could never engage on load and wilds resumed once the 210s load grace expired.
  Fix: host-camped flag persisted in ModVar `WildAtCamp` (saved with the savegame),
  restored into the latch on SessionLoaded (+0/10/30/60s retries for the late host
  store; the flap window shields it from the LevelLoaded reset). `charKey` GUID
  normalization from v3.48.1 covers the live enter/leave transitions. Pak installed.
  **Playtest confirm**: save in camp → quit → load → expect `restored AT CAMP from
  save` and `host CAMPED` idle reasons, zero warband spawns while camped; leave+re-enter
  camp still worth one manual pass to see `at CAMP` fire with normalized keys.
- **v3.48.1 (obs #002 follow-up log 2026-12-03)**: the camp latch NEVER matched the
  host — Osiris camp event params stringify as `TemplateName_GUID` while
  `GetHostCharacter()` returns the bare GUID, so `campers[tostring(...)]` keys never
  lined up; only the 30s flap window ever worked (why camp "sometimes" leaked).
  Fixed with `charKey()` (trailing-GUID normalization) in both event handlers and
  `hostAtCamp()`. Also from that log: (a) load-into-camp save → level gate OPEN at
  LevelLoaded, first wild heartbeat rolls at +90s, camp events arrive only at +186s →
  new `WILD_LOAD_QUIET_MS` 210s post-SessionLoaded grace before any wild roll;
  (b) `LevelLoaded` no longer wipes `campers` while inside the flap window (re-enter
  camp race). Note: `CharacterGetCrimeRegion` appears to return EMPTY in these logs
  (no `crime-region ->` lines at all) — the v3.48 region/crime probe is harmless but
  is NOT the camp signal; the camp events are. ⚠️ the `_DEN$` grove gate likely never
  fired either — re-check grove courtyard separately. Pak installed. **Playtest
  confirm**: camp, idle >60s, re-enter camp, load a camp-save — expect `host CAMPED`
  idle reasons and zero `wild: spawned group` while camped.
- (carried over from 2026-11-11) v3.44 in-game verdicts pending: barb thrower AI,
  paladin smites, warlock blast; dual-wield re-verdict. Druid Wild Shape ✅ closed above
  (owner verdict 2026-12-03); monk follow-up bonus attack ✅ observed (obs #006) but the
  other monk abilities remain unused by NPC AI. Support-slot AI: scroll casting ✅
  (2026-12-03, obs #005 — NPC AI casts scrolls without knowing the spell), poison
  application still unobserved. HP re-verdict pending. Black-screen hangs = alt-tab
  swapchain thrash → borderless. See 2026-11-11 entry below for the full list.

# HANDOVER — state of play (2026-11-11)

Rotation rule: fresh sessions append a dated entry HERE, newest on top; when an entry is
fully superseded, cut it — the archive is git (`git log --grep=v3.NN`; commit messages are
full changelog entries). Durable API/engine findings go to `docs/GOTCHAS.md`, not here.
The previous full snapshot (2026-10-31: E1/E7/E8 forensics, pak-toolchain hunt, v3.1–v3.21
playtest detail, ranked next-moves at the time) is preserved verbatim in git:
`git show 1c35216:docs/HANDOVER.md`.

## Open right now

- **v3.44 in-game verdicts pending** (class-build roster shipped offline): barb thrower AI
  (3-8 javelins — still no javelin throw seen as of 2026-11-11, a barb grabbed an
  environment ROCK instead), druid Wild Shape, monk flurry, paladin smites, warlock blast.
  Owner ✅ so far: hexblade (CHA melee), cleric shields. **Dual-wield re-verdict pending**
  (v3.45 fix: `style2_twf` + `UnlockPassive(FightingStyle_TwoWeaponFighting)`).
- **Owner owes**: warlock/hexblade refs (v3.44); full/half/1-3-caster spell lists to widen
  the rolled kits beyond cleric+druid (v3.46, `docs/spells-categories.md`).
- **Support-slot item AI** (owner verdicts 2026-11-11): elemental **arrows ✅** (ranged
  mobs fire the stacks — bows picked up AND used), **potions broadly ✅** — self-buff
  (Haste etc.) and offensive, plus damaging/debuff flasks thrown at the party (healing
  ✅ 2026-11-01). Scroll casting ✅ 2026-12-03 (obs #005, Fireball scroll cast by a CHAOST
  druid). **Still unobserved:** poison application (goblins
  poison natively — may just need to meet a poison-carrying team) — see the support-slot
  playtest item in `docs/backlog.md`.
- **HP re-verdict**: v3.39 shipped the double-count fix (CHAOST Vitality = level-1 pool,
  engine rolls real hit dice per level); no explicit in-game re-verdict logged yet.
- **Black-screen hangs**: diagnosed as Proton/Vulkan swapchain thrash from alt-tabbing
  (zero mod errors, `game-logs/` evidence); owner PERM fix = Borderless window.
  Verdict = watch for recurrence with borderless on.
- Backlog taste items: goblin Tier2 bodies + tiefling body choice (RACE_VISUALS);
  leader visual distinction; equipment phase 2 (own ItemDB). See `docs/backlog.md`.
- Optional big win (older, still open): lslib **StoryCompiler** offline-compiles
  `MARTIN_*.txt` — gplex/gppg already work on this box (`docs/lua-modding.md` §4); it
  would catch the silent per-rule drops that whole-file errors don't.

## Shipped recently (one line each — full entry in git)

- **v3.47b**: bg3.wiki class-spell pages as ground truth (`docs/wiki-dumps/`,
  `tools/parse_wiki_spells.py --check`); registry class sets rebuilt (BG3 ≠ 5e PHB).
- **v3.47**: spell registry gate (`tools/spell_registry.py`, hard-validated by gen_teams).
- **v3.46**: rolled known-spell kits for cleric+druid (priority groups + Pri weights, CHAOS_SEED).
- **v3.45**: playtest fixes (TWF grants, kit-aware magicGear, cleric kit).
- **v3.44**: class-build roster — BUILDS/SLOT_VARIANTS → 178 entries × 11 donors =
  **1958 CHAOST templates (`!chaos_root` expects 1958)**; pickBuild lvl5+ gates.

## Pointers

- Engine internals: read the code — `mods/chaos-reinforcements/Server/{Common,CreatureDB,Equip,Chaos}.lua`.
- Repo map + landmines: `AGENTS.md`; findings: `docs/GOTCHAS.md`; commands:
  `docs/console-commands.md`; routes to add encounters: `docs/encounters.md`.
- Regeneration needs external inputs: vanilla unpack at
  `/home/martin/Documents/mods/bg3-new/bg3-vanilla-data` (stats only) + live dumps
  (profile `Script Extender/Chaos_root_templates.txt`, 32017 entries); `/tmp` files may be wiped.
