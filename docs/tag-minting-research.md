# Tag minting research + design proposal (OBS036 follow-up, 2026-12-30)

Status: research COMPLETE (read-only). Design proposal below awaits owner decision.
No files changed, nothing built or installed. Branch `feat/visual-chain-audit`.

## Question

OBS036 proved runtime `Osi.SetTag` works for engine-known tag names but refuses invented
ones. How does vanilla mint an engine-known tag name, and what would it take to mint
`CHAOS_Spawn` in our own content?

## Findings

### 1. Tag definitions live in `Public/<Layer>/Tags/<uuid>.lsf` — one resource per tag

The old full vanilla unpack (`~/Documents/mods/bg3-new/bg3-vanilla-data`, pre-patch Aug 2023,
bind-mounted read-only) contains `Public/<Layer>/Tags/` directories with one small .lsf per
tag, named by the tag UUID:

| Layer | Tag count |
|---|---|
| Shared | 539 |
| SharedDev | 95 |
| Gustav | 94 |
| GustavDev | 303 |

Both probe tags exist there: `Shared/Public/Shared/Tags/0b52f35e-fb1f-4865-bcd2-5d21ef7343cd.lsf`
(GUARD) and `.../306b9b05-1057-4770-aa17-01af21acd650.lsf` (AVATAR).

### 2. Exact definition format (divine LSF→LSX conversion of GUARD, AVATAR, + 3 samples)

```xml
<region id="Tags">
  <node id="Tags">
    <attribute id="Name" type="FixedString" value="GUARD" />        <!-- short name -->
    <attribute id="UUID" type="guid" value="0b52f35e-fb1f-4865-bcd2-5d21ef7343cd" />
    <attribute id="Description" type="LSString" value="Used In Generics" />
    <attribute id="DisplayName" type="TranslatedString" handle="h…" version="0" />
    <attribute id="DisplayDescription" type="TranslatedString" handle="h…" version="0" />
    <attribute id="Icon" type="FixedString" value="" />
    <children>
      <node id="Categories"><children>
        <node id="Category"><attribute id="Name" type="LSString" value="Code" /></node>
        <node id="Category"><attribute id="Name" type="LSString" value="Dialog" /></node>
      </children></node>
      <!-- optional: <node id="Properties">…<node id="Property">
           <attribute id="Name" type="LSString" value="Avatar" /></node>…</node> -->
    </children>
  </node>
</region>
```

All sampled tags share the same attribute set (Name/UUID/Description/DisplayName/
DisplayDescription/Icon + Categories; AVATAR additionally has a Properties node with
`Property Name="Avatar"`). Category values seen: `Code`, `Dialog`, `Story`, `DialogHidden`.
One sample tag has `Name="BARBARIAN"` (class tags exist too).

### 3. This explains every OBS036 observation

- The full query form `IsTagged(guid, "GUARD_0b52f35e-…")` = **`Name` + `"_"` + `UUID`**,
  constructed by the engine from the Tags resource. The raw UUID form also works.
- Template `Tags` nodes reference tags as `type="guid"` attributes (our own
  `ChaosItems.lsx` already carries such a node — `abadcad5-…`, inherited from a donor
  template by `gen_item_templates.py`), which is why components store raw UUIDs.
- Our invented candidate `CHAOS_Spawn_7dbec34c-…` had **no Tags resource** → unknown name →
  `IsTagged` nil and runtime `SetTag` refused. OBS036's AVATAR write succeeded because
  AVATAR has a Tags resource.
- Usage sites confirm consumption patterns: dialogs call
  `IsTagged(1,"GUARD_0b52f35e-…")` inside CONDITION scripts (`Story/Dialogs/ScriptFlags/
  ScriptFlags.lsx`), and Anubis behavior trees use `Tag("GUARD_0b52f35e-…")`
  (`Scripts/anubis/node/BaseCrimeActions.ann`).
- Stats do NOT define tags: the repo-local stats-only unpack (`bg3-vanilla-data/`) has no
  matches for either tag UUID or name, and no tag-named files.

### 4. External corroboration

The BG3 Community Wiki (wiki.bg3.community) documents custom tags at
`Public/<ModName>/Tags/<uuid>.lsx` with a fresh UUID, referenced via `IsTagged`; a community
"Tag Framework" mod exists for meta-tag relations. (The web answer's field list was generic;
the extracted vanilla format in §2 is authoritative for this install.)

## Pipeline implications for this repo

1. **Staging works automatically:** `tools/pack_mod.sh` copies the entire workspace
   `Public/` tree into the stage (`cp -r "$WORKSPACE/Public"`), so a new
   `mods/chaos-reinforcements/Public/ChaosReinforcements/Tags/` directory would be staged
   and packed with no staging changes.
2. **Conversion gap (must be fixed in the design):** the pack script's `.lsx`→`.lsf`
   auto-conversion glob only covers `*/RootTemplates/*.lsx`. A staged `Tags/*.lsx` would
   NOT be converted and — per the binary-.lsf-only landmine (GOTCHAS §5) — would load as
   nothing. The design must either extend that glob to include `*/Tags/*.lsx` (small
   `pack_mod.sh` patch, needs review + fixtures) or ship a pre-converted `.lsf`.
3. **Loca:** `DisplayName`/`DisplayDescription` are TranslatedString handles. Our loca
   pipeline builds the shipped `.loca` from `Localization/English/ChaosReinforcements.xml`
   at pack time (`divine -a convert-loca`), so new handles are added as `<content
   contentuid="h…">` entries in that XML master. Whether the handles are strictly required
   is unverified — all sampled vanilla tags have them; the minimal-risk design mirrors the
   full attribute set with our own loca entries.
4. **UUID freezing:** the probe candidate UUID `7dbec34c-6623-5560-9064-d31f69aeb3e3`
   (UUIDv5, URL namespace, name `https://github.com/MartinUnity/games-bg3-mod/tags/
   CHAOS_Spawn/v1`) is already generated and documented; reusing it for the minted tag
   keeps continuity. It must be FROZEN before any release (save compatibility).

## Design proposal (awaiting owner decision)

**Option A — creation-time tagging (recommended).** Mint the Tags resource
(`Name="CHAOS_Spawn"`, frozen UUID `7dbec34c-…`, our loca handles, Categories `Code`) and
add its UUID to the `Tags` nodes of our CHAOST root templates (emitted by
`tools/gen_teams.py`). Every spawn then carries the tag from creation: `IsTagged` answers
0/1 in both forms, the component shows the raw UUID with no runtime write and no async
concern, and save/reload persistence comes free with the template. This replaces the broken
`CHAOS_TAG = "CHAOS_Spawn"` string channel.

**Option B — runtime tagging.** Keep `Osi.SetTag(guid, "CHAOS_Spawn_7dbec34c-…")` at spawn
time (proven to work for engine-known names in OBS036), accepting the async component sync —
immediate logic must read `IsTagged`, not the component. Useful for tagging actors that
already exist; not needed for creation-time ownership.

**Both options require:** the `pack_mod.sh` Tags conversion-glob patch (+ fixtures), loca
entries, `gen_teams.py` Tags emission (Option A), variant flag curation (which variants
carry the tag), content-audit gate updates if needed, and a live verification pass
(obs 037): spawn → `IsTagged` full/raw + component readback at creation, then save/reload →
re-check. Open live questions: does the game load Tags resources from mod paks (expected
yes, same channel as RootTemplates — unverified), are DisplayName handles strictly required,
does the tag surface in any UI.

**Explicitly out of scope until approved:** any build, install, or production `CHAOS_TAG`
change. The current production `CHAOS_TAG = "CHAOS_Spawn"` string remains broken and unused
for logic until a minted tag is designed and verified.

---

## Implementation status — Option A IMPLEMENTED OFFLINE (2026-12-30)

Owner approved the Option A design work (2026-12-30). Status: **implemented, committed
as `edb9e68`, and INSTALLED as install-4** (strict Extended pak `e6a144a8…`, 887,948 bytes;
record `build/obs037-install-4/verification.md`). Live obs 037 verification is owner-driven
and still pending. Variant scope decided: all-variants inert data accepted (finding #6).

**What was applied** (by `tools/gen_spawn_tag.py`, a new in-place idempotent patcher —
`tools/gen_teams.py` is never run casually because it re-rolls spell kits):

1. **Tags resource** `mods/chaos-reinforcements/Public/ChaosReinforcements/Tags/7dbec34c-6623-5560-9064-d31f69aeb3e3.lsx`
   — Name `CHAOS_Spawn`, the frozen UUID (same identity as the OBS034/035/036 probe
   candidate), Description, both loca handles, Icon empty, Categories `Code`.
2. **Template tagging**: the tag UUID added to the Tags nodes of all **1958/1958**
   `RootTemplates/ChaosTeams.lsx` and **40/40** `RootTemplates/ChaosDressed.lsx` templates —
   pure insertions (+17,622 / +360 lines), CRLF byte-exact, no deletions.
3. **Loca**: 2 entries ("Chaos Spawn" + description) inserted in the hand-written section
   directly above the `BEGIN GENERATED` marker of `Localization/English/ChaosReinforcements.xml`.
4. **Pipeline patch**: `tools/pack_mod.sh` conversion glob now covers `*/Tags/*.lsx` as well
   as `*/RootTemplates/*.lsx` (the landmine in "Pipeline implications" above is FIXED;
   guarded by `test_workspace_pack_converts_roottemplates_and_tags_lsx`, mutation-checked).
5. **Generator wiring**: `gen_teams.py` and `gen_look_templates.py` import
   `tag_block_lines` from `gen_spawn_tag.py` (single source of truth) so any future regen
   emits the same node; `gen_teams.py` also gained an `ET.parse` fail-fast after writing
   templates (a malformed .lsx ships as ZERO templates).

**Independent review** (read-only explore subagent): verdict **NO-BLOCKER**, 6 findings, all
addressed before the gates below were re-run:

| # | Severity | Finding | Resolution |
|---|----------|---------|------------|
| 1 | Medium | Helper lines were `\r\n`-terminated while `gen_teams.py` joins with `"\r\n"` → 9 blank lines per template on any future regen | Helpers now return UNTERMINATED lines; every caller adds its own eol (patcher appends the block eol; gen_teams relies on its join; gen_look_templates appends `"\r\n"` per line). Emission paths re-verified: no blank lines, tag exactly once |
| 2 | Low | `write_bytes` happened before XML validation → partial bytes on failure | `_validate_patched` now runs BEFORE any write |
| 3 | Low | Merge branch inserted after EVERY Tags node → double-tag risk | First-match-only return + `_validate_patched` asserts UUID occurrence count == GameObjects count |
| 4 | Low (PRE-EXISTING) | `gen_teams.py` `LOCA_BEGIN` carried a leading tab the shipped .xml BEGIN marker lacks → `write_loca_names` `find()` missed and the fallback appended a DUPLICATE generated block (duplicate contentuids) on every regen | Constant corrected (no leading tab; `LOCA_END`'s tab does match). Simulated regen on the real file now reproduces it **byte-identically** (144 generated entries, 242/242 unique contentuids, hand-written tag entries preserved) |
| 5 | Low | Test gaps: no mixed-line-ending fixture (ChaosItems.lsx mixes 85 CRLF + 13,989 LF), no self-closing `<node id="X"/>` fixture (402 such lines) | 4 new fixtures in `tools/test_gen_spawn_tag.py` (18 tests total): mixed endings preserved per block, self-closing nodes ignored by the depth count, merge first-match-only with two Tags nodes, validation rejects a valid-XML double tag |
| 6 | Low | Tag ships in all variants unconditionally; research listed "variant flag curation" as required | **RESOLVED 2026-12-30: owner ACCEPTED all-variants inert data** (templates/Tags ride in `Public/`, copied wholesale per variant, not variant-filtered). Dev-only would have needed bigger template-varianting work |

**Gates re-run after the fixes (all green):**

- `python3 tools/gen_spawn_tag.py --check` → exit 0, "already fully minted"; validates
  1958/1958 + 40/40 templates tagged with UUID occurrence counts exactly matching template
  counts (double-tag guard active).
- `python3 -m pytest tools/ -q` → **123 passed, 1 skipped, 26 subtests** (18 in
  `test_gen_spawn_tag.py`, 7 in `test_build_gate.py` incl. the conversion-glob mutation check).
- Gate suite `build/obs035-tagprobe2/run-gates.sh` → **31 PASS lines, `GATE_SUITE_DONE
  fail=0`**: all 30 sims (incl. tag probe v2 82/82, v1 60/60) + `lint_lua` 24 files / 0 errors.
  Log: `build/tagmint-gates.log`.
- `python3 tools/audit_content.py mods/chaos-reinforcements/Public` → PASS, 0 findings.
- Rewritten patcher reproduces both working-tree masters **byte-identically** from the
  committed (pre-patch) HEAD state — 1958 + 40 insertions, 0 merges/wraps.
- Both generator emission paths verified clean (no blank lines, tag exactly once, single
  children wrapper).
- Inline smoke test of all patch branches (insert / wrap / merge / already / idempotency /
  CRLF / mixed endings / self-closing / first-match-only / double-tag rejection): all PASS.
- Divine round-trips from the pre-review verification still apply (working-tree bytes
  unchanged by the review fixes): Tags resource lsx→lsf→lsx stable (only divine's
  `lslib_meta` version stamp differs, as with vanilla); `ChaosTeams.lsf` 810,983 bytes with
  binary round-trip showing **1958/1958 templates carry the tag**; `ChaosDressed.lsf`
  15,106 bytes; `ChaosReinforcements.loca` 23,332 bytes with both new handles present.

**Install-4 DONE (2026-12-30, owner-approved, BG3 closed):** strict Extended pak
`e6a144a8e4d26005f62766fb69eb2c5781e9eb5bd385a975b53fd0f8723e6aab`, 887,948 bytes; built ==
installed byte-identical; 50 files (+2 Tags); modsettings unchanged; variant gate CHECK OK;
strict audits PASS 0 findings + treasure 0/0; delta exactly intended (NO Lua changes); binary
round-trips prove 1958/1958 + 40/40 templates tagged in the shipped .lsf (old→new diff =
17,622 additions / 0 deletions = exactly the tag blocks), Tags resource + both loca handles
intact. Full record: `build/obs037-install-4/verification.md`. Previous pak (`64fef1c8…`)
preserved in `build/obs037-install-4/pre-install/`.

**OBS037 LIVE RESULTS (2026-12-30, install-4) — the design is proven:**

1. **The game loads Tags resources from mod paks** — proven: a fresh team-mode spawn's
   before-write component scan contained the raw UUID (template-borne from creation).
2. **The name is engine-known** — proven: `IsTagged` full/raw = 1/1 after a runtime write
   on a pool-mode spawn (OBS036: nil; writing does not register unknown names).
3. **Template-borne tags are not runtime-clearable** (RESIDUAL at +2s) while runtime-set
   tags clear normally (CLEARED) — contrast proven on two live targets.
4. **Coverage gap found**: pool-mode spawns (CreatureDB's 484 vanilla MapKeys) carried no
   tag. **Fixed offline (owner chose runtime SetTag at spawn):** `CHAOS_TAG` (Common.lua)
   now points at the minted full form, activating the existing `tagAsOurs`-at-every-spawn /
   `isOurs`-at-discovery channel; IdentityLog/IdentityProbe read paths moved to `CHAOS_TAG`.
5. **Read-only probe mode added offline** (`!chaos_tagprobe2 <guid> readonly`) because the
   mutating mode's registry gate refuses every reloaded actor (session-local SPAWNED) —
   save/reload persistence on reloaded actors is still UNVERIFIED until that mode ships.

**Still pending:**

1. **Owner approval to build/install the A+B follow-ups** (BG3 closed), then live
   verification: pool-mode spawn tagged via tagAsOurs; `readonly` on a reloaded actor
   (persistence); team-mode re-check.
2. **Variant scope** (finding #6 above) — RESOLVED: owner accepted all-variants inert data.
3. Optional: probe v2 RESULT `known-set` summary-line patch (immediate-readback false
   negative; obs 037 confirmed the pattern again).
4. Donor-tag additivity (vanilla donor tags on our minted child templates) — unverified.

**Revert path (if obs 037 disproves the channel):** `git revert edb9e68` (or checkout the
pre-`edb9e68` versions of the touched files), then rebuild/reinstall with a separate owner
approval; the previous pak is preserved in `build/obs037-install-4/pre-install/`.
