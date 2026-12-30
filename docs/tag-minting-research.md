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
