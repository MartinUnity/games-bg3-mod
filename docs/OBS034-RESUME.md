# OBS034 resume — identity, spawn log, and tag probe

Checkpoint: 2026-12-30 (UTC), updated after OBS036 live results. Branch: `feat/visual-chain-audit`.
Purpose: continue after a session wipe without relying on chat history or scratchpad files.

## 1. Start here

1. Read the repo `AGENTS.md`, this file, the newest `docs/HANDOVER.md` entry, and
   `docs/console-commands.md` §3.19–§3.20.
2. Run `git status --short`, `git branch --show-current`, and `git log --oneline -12`.
   Code checkpoints through **`bd841a2`** were complete before this resume document was
   written; later commits may be documentation-only. Do not assume the worktree is clean.
3. Re-check the installed artifact rather than trusting this document. At the latest checkpoint
   (install-3, 2026-12-30; full record `build/obs036-install-3/verification.md`) it was:

   ```text
   Mods/ChaosReinforcements-Extended.pak
   size   850039 bytes
   SHA256 64fef1c84d7e372d0fcd644ab0fe876323c47c2318177c934ef0fc786f602319
   ```

   `PlayerProfiles/Public/modsettings.lsx` was
   `a7fecf7eebd4ee5750a149cb6c4f426e58d92484bb6c97bbf8005310059ef7c6`.
   Among `ChaosReinforcements*.pak`, only `ChaosReinforcements-Extended.pak` was present.
   The profile root is:

   ```text
   /home/martin/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3
   ```

4. **Installed code now INCLUDES `0734878` + `bd841a2` (install-2) and the tag probe v2
   `e5483bc` (install-3, owner-approved strict Extended, 2026-12-30; verification
   `build/obs036-install-3/verification.md`).** The installed pak contains `3f1ed93`,
   `1734a16`, `e0fd58f`, `0734878`, `bd841a2`, `e5483bc`. Live status: `0734878` live-verified
   (OBS035); v1 tag probe live result `set=no` (OBS035); **v2 (`!chaos_tagprobe2`) live-tested
   (OBS036) — tag channel fully characterized** (see §3 OBS036 subsection). Previous paks
   preserved under `build/obs034-install-2/pre-install/` (838,222 / `e4d7a816…`) and
   `build/obs036-install-3/pre-install/` (842,660 / `da6c4b82…`).
5. The owner was closing the computer at this checkpoint. Current BG3/process/save state is
   unknown; never infer it from `ps` alone. The owner drives BG3. Any build/install requires a
   **fresh explicit owner approval with BG3 fully closed**. No push, PR, merge, release, Dev
   swap, or save/reload is authorized by this document.

## 2. Checkpoints and verification already done

```text
OBS037   live tag verification on install-4   STEPS 1-2 DONE: name engine-known, template-borne tags proven; persistence on reloaded actors open
A+B      pool-mode runtime tagging (CHAOS_TAG constant) + readonly probe mode   INSTALLED (install-5, pak d1e12fd8…), obs 038 pending
OBS038   live verification of A+B on install-5   COMPLETE: team-mode regression, BOTH tag mechanisms persist across save/reload, !chaos_log tag column live, pool-mode tagging proven
INSTALL-4  strict Extended install of the CHAOS_Spawn tag minting (owner-approved)  INSTALLED (pak e6a144a8…)
edb9e68 feat: mint CHAOS_Spawn ownership tag offline (Option A)   INSTALLED (install-4), obs 037 pending
OPTION-A tag minting implemented offline (gen_spawn_tag.py + patched masters)  DONE, GATES GREEN; install + obs 037 need owner approval
OBS036   live tag probe v2 on install-3   DONE: channel characterized (SetTag exists; known
         names accepted; unknown refused; component syncs async; safety gates held)
INSTALL-3  strict Extended install of probe v2 (owner-approved)  INSTALLED, LIVE-TESTED (OBS036)
e5483bc feat: add discriminating server tag probe v2   INSTALLED (install-3), live-tested
OBS035   live tag probe + stat-log re-run on install-2   DONE: set=no; 0734878 live PASS
INSTALL-2  strict Extended build/install (owner-approved)  INSTALLED, LIVE-TESTED (OBS035)
bd841a2 feat: add supervised server tag probe       INSTALLED (install-2), live result set=no
0734878 fix: avoid invalid stat boosts read         INSTALLED (install-2), live-verified
c8eb457 docs: record verified identity tooling install
aa95b15 docs: document identity probe and spawn log
e0fd58f feat: add file-based spawn registry log     INSTALLED
1734a16 feat: add read-only server identity probe   INSTALLED
3f1ed93 fix: keep leader names ahead of delayed namefix  INSTALLED
```

Installed-artifact verification is in `build/identity-live-install/verification.md` (install-1,
pak `e4d7a816…`) and `build/obs034-install-2/verification.md` (install-2, pak `da6c4b82…`:
strict pak-switch exited 0; built/installed paks byte-identical; variant gate 2,144 rows / 0
missing / 0 stale / manifest fresh; strict build and extracted-installed audits 0 findings;
staged treasure 0 errors / 0 warnings; package 47 files (previous 46, +TagProbe.lua); old-vs-new
delta exactly BootstrapServer.lua + IdentityLog.lua + added TagProbe.lua; .lsf containers
round-trip byte-identical; previous pak/modsettings preserved under
`build/obs034-install-2/pre-install/`).

Offline evidence at `bd841a2` (real Lua source with lupa, not live proof):

- `0734878`: identity log **72/72**, Common read-only exporters **10/10**. Preserved pre-fix
  source fails exactly five intended checks (**68/73**). Evidence: `build/obs034-boosts-fix/`.
- `bd841a2`: tag probe **60/60**; all **29/29** sims; **104 pytest passed / 1 skipped /
  26 subtests**; Lua lint **23 files / 0 errors**.
- Logs: `build/obs034-tag-probe-sim.log`, `build/obs034-tag-probe-lint.log`,
  `build/obs034-full-sims-v2/`, `build/obs034-pytest-v2.log`.
- Two read-only reviews occurred. Review 2 found prior High/Medium issues resolved and no
  install blockers in `TagProbe.lua` / `sim_tag_probe.py`; it could not execute shell and
  relied on the reported test results. See `build/obs034-tag-probe-review/review2-verdict.txt`.

If `/tmp` was wiped, recreate the Lua venv before running Lua harnesses:

```bash
python3 -m venv /tmp/opencode/luachk
/tmp/opencode/luachk/bin/python3 -m pip install lupa
```

## 3. What live OBS034 actually proved

### Enumeration and registry/log reads — proven within their stated scope

The owner ran registered server commands `!chaos_identityprobe 30` and `!chaos_log` on the
installed Extended pak. These are not raw client-console Lua.

- `GetAllEntities`, `GetAllEntitiesWithComponent`, `GetAllEntitiesWithUuid`,
  `GetEntitiesAroundPosition`, `HandleToUuid`, `UuidToHandle`,
  `Ext.Vars.GetEntitiesWithVariable`, and `Ext.Timer.ClockEpoch` all answered `type=function`.
- Initial ServerCharacter scan: **1,521 scanned / 0 errors**, all resolved through
  `HandleToUuid`. Around-position: **75 scanned / 0 errors**, all resolved. UUID-map scan hit
  its intentional **5,000** cap.
- A forced out-of-combat Humanoid tier-2 production group spawned nine Half-Orcs. The global
  ServerCharacter scan rose **1,521 → 1,530** exactly +9; registry control found all nine.
  A radius-30 around-scan missed the group because it was ~65m away, as expected.
- `!chaos_log` reported 31 records: nine new living members + 21 old unavailable SpawnNames
  entries + one dead persistence-probe corpse. `registry`, `wild-groups`, `wild-group-ledger`,
  `gear-ledger`, and `name-ledger` each contributed all nine new GUIDs.
- All nine new records had `entityRead=ok`, `dead=0`, current HP=MaxHP, matching stat/entity
  levels, guard **1/1**, hardcore **0/0**, honour **0/0**, and real equipped weapons.
- Initial host user-variable scans (`ChaosUL_*`) were empty but **INCONCLUSIVE**: the active
  backend was modvar, not host user vars.

Scope limits remain: `!chaos_log` is a **registry/ledger union**, not a world iterator;
tag-only actors absent from every source and unregistered diagnostic spawns are outside it.
There is deliberately no `leaders` filter because `ChaosLeaderNames` also contains ordinary
renamed mobs. Enumeration does not yet prove tagged-orphan recovery or justify automatic
despawn.

### Wild leader fix — initial acceptance only

Wild leader `cd522909-e0d4-9f6c-d594-50b8808d9deb` read
**`Rokka the Nine-Fingered [L9]`** in both the live record and name ledger, with no overwrite
through +60 seconds. This is initial **wild** acceptance of `3f1ed93` only. Fresh **wave**
leader verification and save/reload suffix/leader restoration remain open.

### Current `CHAOS_Spawn` tag — broken, not merely unproven

Historical paladin `1940071d-22eb-f611-71e0-f6a4692d6ae1` (do not assume it still exists):

- `Osi.GetMaxHitpoints = 80`; entity and `TagComponent` were readable.
- Actual `Tag.Tags` contained 13 raw UUID tags, including
  `0b52f35e-fb1f-4865-bcd2-5d21ef7343cd`, but **no `CHAOS_Spawn`**.
- `Osi.IsTagged(guid, "CHAOS_Spawn")` returned nil on the registry positive and all nine new
  records. Two arguments are the valid arity; three arguments fail explicitly.
- A known vanilla GUARD tag returned **1** in both full `NAME_GUID` and raw-UUID forms; valid
  negative controls returned **0**. Thus both query forms can work.
- Vanilla root-template tags are GUID-valued; production still has `CHAOS_TAG = "CHAOS_Spawn"`.

A raw client-console `SetTag` of the GUID-suffixed candidate produced no component change.
That is **inconclusive**, because raw console is the client VM and combat/context was not
isolated. Combat is not established as the cause. Do not retry the same client write or run
away solely to change the test condition.

### OBS035 live results (install-2 pak `da6c4b82…`, 2026-12-30) — supersedes the open questions above

- **`0734878` LIVE PASS.** `!chaos_log` on the new pak: summary `records=26 names=29
  templates=1 gearRows=442 warnings=0 statReadErrors=0`; 5× `NOT_APPLICABLE:character-stat`;
  zero `Boosts` native warnings (old pak: ten per run). No further action needed.
- **`bd841a2` LIVE RESULT: `set=no`, `clear=CLEARED` (trivial).** Target `fc977d75-c7ab-6782-1afb-7bd5c40995e5`
  (Dwarf Druid [L7] from a fresh forced Humanoid tier-2 group): living, registered, non-host,
  **combat=0 at every phase**. `Osi.SetTag(guid, candidate)` executed with no Lua error (nil
  returns = normal Osiris CALL shape) but the `TagComponent` was identical at four readbacks
  (post-set immediate, post-clear immediate, +500ms, +2s): same 12 raw-UUID tags, candidate
  absent. `IsTagged` nil (not 0) for the candidate in both full and raw forms at every phase.
  This rules out combat/context and async settle lag. Working `IsTagged` semantics (with the
  OBS034 controls): **nil = unknown tag name, 0 = known-absent, 1 = present**. Leading
  hypothesis H1: tags must be defined in content; runtime `SetTag` cannot mint unknown names.
  Alternatives H2 store-split (weakened: `IsTagged` also stayed nil), H3 silent no-op
  (`Osi.SetTag` absent; vendored API: any `Osi` key returns an object, resolution at call time
  by arity). Full analysis: `docs/disposable-text/035-analysis.md` (gitignored).
- Probe harness itself verified live: target gates, report-before-write, all phase saves
  (+07:45→+07:47, timers fired), fixed report file preserved before any second run.

### OBS036 live results (install-3 pak `64fef1c8…`, 2026-12-30) — tag channel FULLY CHARACTERIZED

Probe v2 (`!chaos_tagprobe2`) ran clean on a living registered out-of-combat **Tiefling Cleric
[L6]** (`d830092d-60ca-2c14-c9e8-34ff9fafac49`) from a fresh forced group. Controls all as
designed (own tag=1, GUARD=1/1 present, AVATAR=0/0 absent→selected). Proven semantics:

1. **H3 dead — `Osi.SetTag` exists with exactly a 2-parameter overload.** 1-arg/3-arg calls
   error explicitly ("No function named 'SetTag' exists that can be called with N
   parameters."); every 2-arg call executes.
2. **H1 confirmed for unknown names, refined — engine-known names ARE accepted.** The
   candidate was refused (IsTagged nil at every phase; component never gained it even at
   +2s), while AVATAR flipped IsTagged 0→1 IMMEDIATELY after `write-known-set-full`.
3. **NEW — the TagComponent syncs ASYNCHRONOUSLY from the Osiris tag DB.** The component
   gained the AVATAR raw UUID only between the immediate readback and +500ms (scan 10→11,
   shape=raw; storage normalizes to raw UUID even when the full NAME_GUID form was written);
   ClearTag removed it by +2s with the same lag. **Immediate component readbacks are
   unreliable witnesses for tag writes** — use delayed readbacks or IsTagged.
4. **Safety design proven live:** `knownTouched` skipped the initial known clears (tag not yet
   observed), the +500ms watcher caught the late-landing tag, the bounded retry cleared it,
   final `known-clear=CLEARED`, no residual, no WARNING.
5. **Caveat:** the RESULT line's `known-set=no` is computed from immediate readbacks only —
   a conservative false negative; the full report shows the known write took (async) and was
   cleaned up. Optional summary-line patch needs its own build/install approval.
6. **IsTagged semantics re-confirmed:** nil=unknown name, 0=known-absent, 1=present; full and
   raw forms both work.

**Production implication:** runtime `Osi.SetTag` CAN be the ownership-tag mechanism but ONLY
for engine-known names → mint the tag in content first (GUARD/AVATAR `NAME_UUID` shape suggests
content-defined names+UUIDs; which content channel defines tag names = open research question).
Any tag-based logic must tolerate the async component sync. Full analysis:
`docs/disposable-text/036-analysis.md` (gitignored).

## 4. The two fixes — design record (both INSTALLED in install-2; live results in §3)

### `0734878` — invalid character-stat `Boosts` read

Live `!chaos_log` produced ten native warnings because character stat objects have no readable
`Boosts` property on this SE build; `DefaultBoosts` and `Passives` worked. The fix removes that
read, emits **`NOT_APPLICABLE:character-stat`**, and adds **`statReadErrors=N`** to the summary
while retaining source `warnings`.

After an approved install, rerun `!chaos_log`: the old `Boosts` warnings should be gone, the
field should read `NOT_APPLICABLE:character-stat`, and the normal case should have
`statReadErrors=0`. Investigate any nonzero count rather than hiding it behind `warnings=0`.
**DONE in OBS035: all expectations met live** (see §3).

### `bd841a2` — supervised mutating server tag probe

Files:

```text
mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/TagProbe.lua
mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/BootstrapServer.lua
tools/sim_tag_probe.py
```

Command/report:

```text
!chaos_tagprobe <guid>
Script Extender/Chaos_tag_probe.txt
```

Hardcoded probe candidate only:

```text
CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3
raw UUID: 7dbec34c-6623-5560-9064-d31f69aeb3e3
```

It was generated with UUIDv5, URL namespace, name
`https://github.com/MartinUnity/games-bg3-mod/tags/CHAOS_Spawn/v1`.
**Production adoption and namespace freezing are not approved.**

Safety/scope:

- Requires a **currently living, registered, non-host mod spawn**. Spawn first, then choose a
  current GUID from `!chaos_log`; never reuse the historical paladin by assumption.
- Refuses invalid GUIDs, unavailable host, host itself, dead/unreadable-dead targets, targets
  outside `SpawnedRegistryGuids()`, and missing entity/`Tag.Tags` before writing.
- Saves the report **before** `SetTag`; initial save failure fails closed.
- Records combat, full/raw `Osi.IsTagged`, and actual `Tag.Tags`; recognizes raw UUID, full
  `NAME_GUID`, and mixed storage. Component evidence, not `IsTagged` alone, determines the
  immediate set result.
- Performs `SetTag` + immediate read/report, then `ClearTag` + immediate read/report
  **synchronously before any timer**. Post-clear +500ms and +2s readbacks follow, with at most
  one additional `ClearTag` retry.
- Existing candidate skips `SetTag` and runs cleanup-only.
- No spawn, delete, save, status, gear, level, faction, registry, or other mutation.
- Fixed report filename is overwritten each run; **preserve it after every run**.

Live-only unknowns that plain-table stubs cannot settle: actual `IsDead` return shape,
`ClearTag` existence/effect, real `Tag.Tags` storage and `ipairs` semantics, `SetTag`
acceptance, timer survival across level transitions, and SE userdata/lifetime behavior.

## 5. Status — OBS038 COMPLETE: tag channel fully verified live (install-5, pak `d1e12fd8…`)

**Outcome 2026-12-30 (steps 1–4 below were executed):** install-2 verified; owner spawned a
fresh Humanoid tier-2 group (four living members), ran `!chaos_log`, then `!chaos_tagprobe
fc977d75-c7ab-6782-1afb-7bd5c40995e5` (Dwarf Druid [L7]). All captures preserved before any
second probe (`docs/disposable-text/035-*`, gitignored; `link-log.py --check` 0 problems).
Result: **`set=no`, `clear=CLEARED` (trivial)** — see §3 OBS035 subsection for the full
evidence. `0734878` expectations confirmed live (`statReadErrors=0`, no `Boosts` warnings).
Per the decision tree: evidence preserved, diagnosis only, **no production change, no raw
client-write retry**.

**Probe v2 IMPLEMENTED, INSTALLED, and LIVE-TESTED (commit `e5483bc`, install-3; obs 036
DONE 2026-12-30):** owner
approved the design on 2026-12-30. `!chaos_tagprobe2 <guid>` (`Server/TagProbe2.lua`, report
`Script Extender/Chaos_tag_probe2.txt`) keeps all v1 gates and adds: same-actor `IsTagged`
controls (own component tag + engine-proven GUARD/AVATAR names, dynamic selection with a
truncation guard); `SetTag` arity discrimination aimed only at the nonexistent GUID
`00000000-0000-0000-0000-000000000000`; the unknown-candidate repeat write; and a
known-valid-absent tag write (GUARD preferred over AVATAR; full then raw form, bounded) with
component readback — known-tag ClearTag only when the write was observed to take. Offline:
sim 82/82 (H1/H2/H3 worlds, fault injection, truncation world, 3 mutation regressions), 30/30
sims, pytest 104/1 skipped/26 subtests, lint 24/0; independent read-only review found no
install-blocker (9 findings addressed; record `build/obs035-tagprobe2/review.md`). Full command
reference: `docs/console-commands.md` §3.21.

**OBS036 DONE (2026-12-30):** install-3 verified; owner spawned a fresh group (Tiefling
Hunter [L9], Paladin [L7], Cleric [L6]), ran `!chaos_log`, then `!chaos_tagprobe2
d830092d-60ca-2c14-c9e8-34ff9fafac49` (Tiefling Cleric [L6]). All captures preserved before
any second probe (`docs/disposable-text/036-*`, gitignored; `link-log.py --check` 0 problems).
Result: **tag channel fully characterized** — see §3 OBS036 subsection. `SetTag` exists
(2-param overload; wrong arities error explicitly); engine-known names accepted (AVATAR:
IsTagged 0→1 immediately); unknown names refused (candidate nil throughout); **component syncs
asynchronously** (gained raw UUID by +500ms, cleared by +2s); safety gates held (knownTouched
skip + bounded retry → known-clear=CLEARED, no residual). Spawn log still `warnings=0
statReadErrors=0`.

**INSTALL-4 DONE (2026-12-30, owner-approved with BG3 closed):** strict Extended pak
**`e6a144a8e4d26005f62766fb69eb2c5781e9eb5bd385a975b53fd0f8723e6aab`**, 887,948 bytes
(previous 850,039 / `64fef1c8…`, preserved in `build/obs037-install-4/pre-install/`),
built == installed byte-identical, 50 files (+2 Tags), modsettings unchanged, variant gate
CHECK OK, strict audits PASS 0 findings + treasure 0/0, delta exactly the intended one
(NO Lua changes), binary round-trips prove 1958/1958 + 40/40 templates tagged in the
shipped .lsf (old→new diff = 17,622 additions / 0 deletions = exactly the tag blocks) and
the Tags resource + both loca handles intact. Full record:
`build/obs037-install-4/verification.md`. **Variant scope DECIDED: all-variants inert data
accepted** (review finding #6 closed). The Option A implementation record (patcher, review
findings + fixes, gates) is in `docs/tag-minting-research.md` (implementation-status
section) and commit `edb9e68`.

**OBS037 STEPS 1–2 DONE (2026-12-30, owner-driven on install-4):** the minted tag is
PROVEN live. Fresh team-mode spawn (Elf Guardian [L7]): before-write component scan already
contained the raw UUID `7dbec34c-…` — template-borne from creation, no runtime write;
ClearTag cannot remove it (RESIDUAL at +2s — expected, desirable). Fresh pool-mode spawn
(Worg [L2]): no template tag (CreatureDB vanilla MapKeys) — but the probe's runtime write
proved the name ENGINE-KNOWN (`IsTagged` full/raw = 1/1; OBS036: nil) and runtime
set/clear works (CLEARED). Both pre-reload members were REFUSED post-reload (registry
gate; SPAWNED is session-local) — save/reload persistence on reloaded actors still
unverified. Captures + analyses: `docs/disposable-text/037*` (gitignored).

**Follow-up work items A+B IMPLEMENTED OFFLINE (owner-approved 2026-12-30; gates green;
local commit pending; NOT built/installed):**
- **A — pool-mode runtime tagging:** `CHAOS_TAG` (Common.lua) now points at the minted full
  form `CHAOS_Spawn_7dbec34c-…`. The production channel already existed (`tagAsOurs` at
  every spawn: Wild.lua:502, Chaos.lua:215, Nemesis.lua:653; `isOurs` discovery:
  Chaos.lua:297/372) but used the broken bare name — the one constant activates runtime
  tagging for pool-mode spawns AND tag-channel ownership discovery (incl. reloaded
  orphans). IdentityLog/IdentityProbe read paths moved to `CHAOS_TAG` too.
- **B — read-only probe mode:** `!chaos_tagprobe2 <guid> readonly` — zero writes, skips the
  registry gate (works on reloaded/unregistered actors), separate report
  `Chaos_tag_read.txt`, explicit candidate IsTagged full/raw + legacy bare-name contrast.
- Gates: sim_tag_probe2 99/99 (incl. M4 readonly-writes mutation), sim_ownership 22/22 with
  a name-aware mock proven to FAIL on a bare-name revert (6 checks fail when temporarily
  reverted), identity sims updated with cross-check pychecks, full suite 31 PASS / fail=0,
  pytest 123/1/26, lint 24/0. Details: HANDOVER top entry, GOTCHAS OBS037 bullet,
  console-commands.md §1 row + §3.21.

**INSTALL-5 DONE (2026-12-30, owner-approved, BG3 shut down):** strict Extended pak
**`d1e12fd86471446263c332afe9d7e9d0d2422c9fa3ab0259bc2e3fc0d54a57c7`**, 889,159 bytes
(previous 887,948 / `e6a144a8…`, preserved in `build/obs038-install-5/pre-install/`),
built == installed byte-identical, 50 files (same count), modsettings unchanged, variant
gate CHECK OK, strict audits PASS 0 findings + treasure 0/0, delta exactly the A+B one
(4 Lua files; all bytewise .lsf diffs proven pure repack artifacts by identical
round-trips; installed Lua matches the workspace except the variant stamp). Full record:
`build/obs038-install-5/verification.md`. Work items A+B are now LIVE.

**OBS038 COMPLETE (2026-12-30, owner-driven on install-5):** all of install-5's changes
verified live. 038-1 team-mode regression PASS (Goblin Paladin tagged from creation;
template-borne, clear-RESIDUAL expected). 038-2 **PERSISTENCE PROVEN** — quicksave
(QuickSave_355, copied pre-load to `build/obs038-install-5/save-pre-reload/`) + load +
`!chaos_tagprobe2 <guid> readonly` on the reloaded Goblin Paladin: candidate-in-component
present=true, IsTagged full/raw 1/1 — template-borne tags survive save/reload; legacy bare
name still nil. 038-3 `!chaos_log` tag column live (all 5 live records tag=1). 038-5
**WORK ITEM A PROVEN** — forced type Beast (pool mode), readonly on the Raven: our UUID
first in component, IsTagged full/raw 1/1 — vanilla template, so the tag came from
tagAsOurs' runtime SetTag at spawn; pool-mode gap closed. The readonly mode worked live on
its first runs. Captures + analyses: `docs/disposable-text/038-*` (gitignored).

**038-6 addendum: RUNTIME-SET PERSISTENCE PROVEN** — quicksave (QuickSave_356, copied
pre-load to `build/obs038-install-5/save-pre-reload-2/`) with the beast pack alive, load,
readonly on the reloaded Raven: identical component with our UUID first, IsTagged full/raw
1/1. Both tag mechanisms (template-borne AND runtime-set) now verified persistent.

**Open / optional (no approval requested yet):** (1) donor-tag additivity; (3) probe-design caveat from 038-1 — the MUTATING probe's
unconditional candidate clear can strip production tags off pool-mode mobs (patch: skip
the candidate clear when already present at run start; needs owner approval);
(4) optional RESULT known-set summary-line patch. No push, PR, merge, release, or Dev swap
is authorized.

Full v2 reference: `docs/console-commands.md` §3.21; v2 design/verification:
`build/obs035-tagprobe2/` (sim 82/82, review record `review.md`); install-3 record:
`build/obs036-install-3/verification.md`; obs 036 analysis:
`docs/disposable-text/036-analysis.md` (gitignored).

Original step list (kept for the record):

1. **Install-2 is complete** (owner-approved 2026-12-30, BG3 closed): strict Extended pak
   `da6c4b82…` (842,660 bytes) containing `0734878` + `bd841a2` is installed; verification in
   `build/obs034-install-2/verification.md`. **Do not build/install again without fresh explicit
   owner approval.** No push, PR, merge, release, Dev swap, or save/reload is authorized.
2. The owner starts/loads BG3 and spawns a fresh production group. The previous setup was:

   ```text
   !chaos_force spawn on
   !chaos_force type Humanoid
   !chaos_force tier 2
   ```

   Wait for a heartbeat/group, then clear overrides with `!chaos_force off`. Sanity gates still
   apply. If no group arrives, capture `!chaos_status` rather than repeatedly forcing spawns.
3. Run `!chaos_log`, choose a **currently living, registered, non-host** GUID from the new
   group, then run:

   ```text
   !chaos_tagprobe <guid>
   ```

   Wait approximately 3 seconds. Preserve `Script Extender/Chaos_tag_probe.txt`, the mod log,
   and the spawn log before any second probe overwrites the fixed report.
4. Re-run `!chaos_log` and check the `0734878` expectations in §4. Use the next unused
   observation number (check `docs/disposable-text/observations_playing.md`; likely 035) and
   `docs/disposable-text/link-log.py` for captures. Raw captures stay gitignored.

Decision tree:

- **`set=yes` and final `clear=CLEARED`**, with component readbacks agreeing: only then design
  a production `CHAOS_TAG` change with regressions and raw/full/mixed component readback.
  That change and any save/reload test need separate owner approval.
- **`set=no`, `set=unknown`, `clear=RESIDUAL`, or `clear=UNKNOWN`:** preserve evidence and
  diagnose; do not change production or retry raw client writes. `RESIDUAL` can reflect async
  settle lag—read the +500ms and `.after-retry` rows, not just the final word.
- **Refused target gate:** no write occurred. Spawn/select a valid current registered target;
  do not bypass the gate.

## 6. Deferred identity/metadata work

Until identity, enumeration, and persistence are proven and the owner approves, do not build:

- visible Notable Features passive or NPC `AddPassive` grants/persistence;
- full per-entity creation metadata/epoch or dynamic CSV tooltips;
- explicit nearby despawn, periodic automatic killing, or tag-based orphan sweeps.

Mutable HP/abilities/statuses/gear must be read live at dump time; only static metadata belongs
in creation records. Read-only diagnostics must use `LedgerReadOnly` / `readLedgerSnapshot`,
not ordinary `readLedger()` (which can call `resolveBackend()` and perform a marker write).

## 7. Older open work — do not drop

- OBS033 same-GUID Honour/HP/status evidence; owner decision whether expected Honour HP should
  feed non-humanoid threat/budget.
- Fresh wave leader verification for `3f1ed93`; save/reload native-level suffix migration and
  leader restoration; production cambion visual A/B and nemesis coverage.
- Repair `tools/mob_hp_ranges.py`: it leaves **362 untagged** monsters without boost columns.
- P1 UCL flat-HP rework/low-level calibration, then HEALTHBOOST reintroduction; missing-guard
  load repair.
- P1 nemesis safe-location/town spawning and lvl6 Shadow Mastiff Alpha registration,
  over-level/invisibility/despawn investigation.
- Visual-index curation and direct Human/Dwarf controls; UCL phase 2; non-humanoid type
  mixing/curation; full-generator safety; parked duplicate-pick penalty; unreproduced
  level-2-spell report.
- Release state remains Core **v4.4**; published **v4.5 is Extended only** via PR **#68**.
  No new release is authorized.

Pre-existing unrelated caveat: `tools/check_equip_gate.py` expects two Wild.lua prof-gate
strings while HEAD/worktree contain one. Do not misattribute or repair it as part of OBS034.
Do not run full `tools/gen_teams.py` as-is: fresh output re-rolls **46 `DefaultBoosts` entries**
and duplicates **144 loca names**.

## 8. Safety rules that matter for the next probe

- Never compare SE objects with `nil` using `==`/`~=`; use `type()`, truthiness, and `pcall`.
  `Osi.*` callables may be userdata.
- Never call `Osi.SetLevel` (previous bg3.exe hard crash). Do not use `IsDestroyed` on a living
  actor. Guard `GetPosition` nil out-params and check `Osi.IsDead` first.
- Raw console Lua without `!` is the **client VM**. Raw `Osi.*` queries can work, but raw writes
  are not server acceptance. Registered server commands are required for authoritative evidence.
- Every bug fix needs a regression that fails against preserved pre-fix source and passes
  against fixed source, exercising real Lua source rather than only grep checks.
- Durable docs belong in tracked `docs/`; raw captures and verification artifacts belong in
  gitignored `docs/disposable-text/` and `build/`. Do not commit disposable captures.
- Local commits only. Required commit trailer:

  ```text
  Generated by Mistral Vibe.
  Co-Authored-By: Mistral Vibe <vibe@mistral.ai>
  ```

## 9. Evidence map

Tracked orientation:

```text
docs/OBS034-RESUME.md                 this resume guide
docs/HANDOVER.md                     newest state-of-play entry
docs/console-commands.md             §3.19 identity/log; §3.20 tag probe
docs/GOTCHAS.md                      live enumeration, broken tag, stat Boosts findings
docs/tag-minting-research.md         tag minting channel research + design proposal + Option A implementation status
build/obs037-install-4/verification.md  install-4 record (gitignored build/): pak e6a144a8…, delta, round-trips, audits
tools/gen_spawn_tag.py               Option A in-place patcher (--check validates; never run gen_teams.py casually)
tools/test_gen_spawn_tag.py          18 hermetic fixtures (insert/merge/wrap/already/mixed-endings/self-closing/double-tag)
docs/despawn-all-switch.md           despawn remains registry-only
docs/backlog.md                      P2 identity entry and older priorities
```

Gitignored live captures under `docs/disposable-text/`:

```text
034-identity-tooling-initial-live-probe.log
034-identity-probe-initial.txt
034-spawn-log-initial.txt
034-initial-analysis.md
034-2-identity-tooling-live-group.log
034-2-identity-probe-live-group.txt
034-2-spawn-log-live-group.txt
034-2-live-group-analysis.md
034-3-tag-console.txt
034-3-tag-analysis.md
034-4-tag-format-console.txt
034-4-tag-format-analysis.md
034-5-tag-write-console.txt
034-5-identity-tooling-combat.log
034-5-server-probe-plan.md          final v2 status, not the old v1 checkpoint
035-tag-probe-report.txt           OBS035 !chaos_tagprobe report (set=no)
035-spawn-log.txt                  OBS035 !chaos_log (0734878 live pass)
035-mod-log.log                    OBS035 server log capture
035-client-log.log                 OBS035 client log capture
035-analysis.md                    OBS035 full analysis + hypotheses + proposed next probe
036-tag-probe2-report.txt         OBS036 !chaos_tagprobe2 report (channel characterized)
036-spawn-log.txt                 OBS036 !chaos_log (0734878 still clean on install-3)
036-mod-log.log                   OBS036 server log capture
036-client-log.log                OBS036 client log capture
036-analysis.md                   OBS036 full analysis: proven tag semantics + production route
```

Note: `034-2-live-group-analysis.md` predates the later tag controls; its “open anomaly 1” is
superseded by `034-3` / `034-4`, which proved the component absence and valid two-argument
query forms. `034-5-server-probe-plan.md` records final committed v2 `bd841a2`.

Live report/log locations:

```text
<profile>/Script Extender/ChaosReinforcements.log
<profile>/Script Extender/Chaos_identity_probe.txt
<profile>/Script Extender/Chaos_spawn_log.txt
<profile>/Script Extender/Chaos_tag_probe.txt       after approved install/run
```

Lua source root:

```text
mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/
```

`tools/divine.sh` requires absolute paths; correct verbs use `-s`/`-d`, for example
`./tools/divine.sh -a list-package -g bg3 -s "$pak"` and
`./tools/divine.sh -a extract-package -g bg3 -s "$pak" -d "$out"`.
