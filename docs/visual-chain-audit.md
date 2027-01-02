# Visual chain audit

`tools/visual_chain_audit.py` inventories every production spawn root and walks its
`ParentTemplateId` chain. It classifies the effective `CharacterVisualResourceID`,
`VisualTemplate`, native `Equipment`, stats/level, visual slots, and layer conflicts.
It is **read-only with respect to all source and game inputs**: root templates, Lua,
stats, paks, saves, and BG3 are never changed. Reports are the only writes.

This is an evidence and curation tool, not an automatic clothing fix. Static reference
resolution cannot prove rendered appearance, and an ID absent from the supplied offline
indexes is not automatically broken.

## Quick start

From the repository root:

```bash
python3 tools/visual_chain_audit.py
python3 tools/visual_chain_audit.py --check
python3 tools/visual_chain_audit.py --strict   # expected to fail until curation is done
python3 tools/test_visual_chain_audit.py -v
```

Defaults are anchored at the repository root and use the expanded current-vanilla
index built from the approved package extracts:

- Roots/visuals: `build/visual-index-expansion/current/`
  - six root `*.lsx` files, excluding `Visuals-*.lsx`
  - seven per-layer `Visuals-*.lsx` files containing only `CharacterVisualBank` resources
  - `index-manifest.json` with source hashes, bank counts, and excluded legacy files
- Equipment races: `build/obs029-donor-review/current-shared/`, specifically
  `Mods/*/EquipmentSettings/EquipmentRaces.lsx`
- Workspace: `mods/chaos-reinforcements/`
- Curated evidence: `tools/visual_evidence.txt`
- Reports: `build/visual-chain-audit/`

The legacy four-file partial index remains available for comparison at
`build/obs029-donor-review/current-lsx/`; pass it explicitly with `--root-dir` if needed.

Those build directories are local, gitignored inputs, not portable release artifacts.
If they are absent or a fresh current-vanilla index is approved, pass explicit paths:

```bash
python3 tools/visual_chain_audit.py \
  --root-dir /absolute/current-lsx \
  --shared-dir /absolute/current-shared \
  --workspace /absolute/mods/chaos-reinforcements \
  --evidence /absolute/tools/visual_evidence.txt \
  --out-dir /absolute/report
```

`BG3_VISUAL_ROOTS` and `BG3_VISUAL_SHARED` can override the two default input
directories. New extraction/conversion is a separate owner-approved operation; the
audit command itself never invokes Divine or writes to the game profile.

## Building the expanded index

The original four `Visuals-*.lsx` files covered only `Content/[PAK]_CharacterVisuals`.
Read-only package inventory and conversion probes showed that many production CVRIDs
live in additional `CharacterVisualBank` regions: `Creature_Presets`,
`Character_Presets`, creature body/head banks, crowd banks, and key-art banks. ASCII
presence in an LSF is not sufficient evidence, so the builder converts candidates and
reads the resulting XML rather than inferring definitions from strings.

`tools/expand_visual_index.py` is the reproducible builder. Its docstring contains the
exact owner-approved `Gustav.pak` / `GustavX.pak` / `Engine.pak` extraction commands and
the full build command. In summary, it:

1. reuses the complete existing Shared extract and the approved new extracts;
2. scans for LSFs containing the `CharacterVisualBank` marker and converts only those
   candidates with Divine;
3. accepts only the actual Divine shape `region → CharacterVisualBank node → children
   → direct Resource children`, excluding MaterialPresetBank and other nodes;
4. merges resources per `Public/<Layer>`, preserves duplicate IDs for conflict review,
   and writes source/destination hashes plus `index-manifest.json`;
5. uses strong sidecars, unique temporary files, a conversion lock, and atomic staging
   rename. Empty/all-invalid builds fail closed; partial output is not published.

The approved scope is the public `_merged.lsf` bank family in Shared, Gustav, GustavX,
and Engine. It is substantially fuller than the legacy index, but it is not a proof
about every possible individual non-merged resource or about live rendered composition.
Remaining `index-gap` rows therefore stay visible rather than being called broken or
silently accepted.

## Coverage

The auditor joins:

- every `CreatureDB.lua` entry, including its type and `pr = true` player-race marker;
- every character in workspace `ChaosTeams.lsx`;
- every character in workspace `ChaosDressed.lsx`;
- live `CHAOS_DRESSED` replacements from `LookTemplates.lua`, auditing the replacement
  as the effective spawn while retaining `original_class` for the original root;
- probe-only dressed variants, kept separate from production evidence.

A live replacement is audited **once**: when its CreatureDB/CHAOST entry already covers
the replacement root, the duplicate `DressedVariant:live` row is skipped. Other
collisions (two pool ids dressed to one replacement, a probe variant colliding with a
production root) are still possible; `summary.md` always prints both row and unique-root
counts so any divergence is visible. Commented-out (`--`) Lua lines are ignored in both
`CreatureDB.lua` and `LookTemplates.lua`. Root files are keyed by resolved full path, so
a same-named file in `--root-dir` can never merge into the workspace entry lists, and
symlinked inputs cannot be double-loaded or keyed inconsistently. GUID-shaped IDs are
lowercased on load (LSX, Lua, and evidence), so case cannot break parent walking, dress
matching, or evidence lookup.

Parent lookup includes non-character parent nodes when they occur in an inheritance
chain. Root IDs are template **MapKeys**, never runtime instance GUIDs.

### Effective visual semantics

Inheritance follows the engine rule documented in `tools/build_creature_db.py`:

- Body art is inherited via `ParentTemplateId` **unless the audited node itself
  overrides it with an explicit empty `VisualTemplate=""`**.
- **Own clear (proven rule):** when the root itself has `VisualTemplate=""`, only its
  **own** `CharacterVisualResourceID` counts; an inherited CVRID must not rescue it.
  Own `""` + no own CVRID is the artless/invisible-mob shape → `hard-error`
  (`empty-visual-no-cvrid`). This is the `build_creature_db.py` / GOTCHAS drop rule.
- The minted dressed-variant shape (own CVRID + own `VisualTemplate=""`) therefore
  resolves on its own CVRID, exactly as intended by `tools/gen_look_templates.py`.
- **Inherited clear (documented limit):** when a *parent* supplies the empty
  `VisualTemplate` and the root has no own visual attributes, CVRID resolution stays
  chain-wide. Evidence: vanilla female-Guild roots (`Humans_Female_Guild_Melee`,
  `Humans_Female_Guild_Ranger`, `Elves_Female_High_Guild_Caster`,
  `Dwarves_Female_Hill_Guild_Melee`, `HalfElves_Female_High_Guild_Melee`) clear
  `VisualTemplate` at `BASE_*_Female_Guild` yet render body art from the deeper generic
  `BASE_*_Female` CVRID — obs031 observed exactly that family as **naked but visible**,
  not invisible. An experimental rule that severed CVRID lookup at inherited clears
  flagged these 5 visible vanilla roots as hard-errors and was reverted. These roots
  remain `composition-review`/`static-resolved` candidates, not structural errors.
- Without an own clear, the effective CVRID/VisualTemplate is the first found walking
  child → parent across the whole chain, as before.

## Output

`--out-dir` receives:

- `audit.csv` — every row, classification, queue, evidence, gear/visual fields, and
  full parent chain;
- `review.csv` — only rows whose queue is actionable;
- `summary.md` — inputs, coverage, queue/class counts, warnings, and gate results;
- `input-sha256.txt` — hashes of every parsed input, including the evidence file.

Reports are deterministic across different output directories. The output directory is
refused if it is inside the root/shared extracts, the workspace, repository `mods/`, or
repository `tools/` (all compared as resolved paths). Input/evidence errors — including
an input that disappears between load and hashing — happen before the report directory
is created.

### Queues

| Queue | Review? | Meaning |
|---|---|---|
| `hard-error` | yes | Missing root/parent, parent cycle, explicit empty visual with no CVRID, or no visual reference |
| `layer-conflict` | yes | Duplicate root/visual definitions differ; precedence/effective result needs review |
| `confirmed-visual` | yes | Root-specific live naked/partial observation; the cause is not inferred |
| `needs-probe` | yes | Curated evidence explicitly requests a probe |
| `index-gap` | yes | CVRID is absent from supplied indexes and has no explaining evidence |
| `composition-review` | yes | Equipment-race mapping (with or without a bank entry) or VisualTemplate-only reference; appearance unproven |
| `index-gap-explained` | no | Donor-level evidence explains the offline gap; root composition is still not inferred |
| `live-dressed` | no | Derived live `CHAOS_DRESSED` replacement; root evidence overrides; an unresolved CVRID still surfaces as `index-gap` |
| `live-clothed` | no | Root-specific live-clothed observation |
| `live-verified` | no | Root-specific general live verification |
| `accepted` | no | Owner accepted this exact root state; structural errors still win |
| `probe-only` | no | Intentional probe-only row; donor evidence does not promote it |
| `static-resolved` | no | Static reference resolved; not proof of rendered clothing |

`ordinary-visual` slot names and `ShowEquipmentVisuals` are reported as evidence, not
used as universal naked/clothed heuristics. Equipment-race IDs are valid references and
go to composition review rather than being labelled dangling. A bank entry does **not**
clear that review: generic Human/Dwarf equipment-race IDs resolve to
`HUM_F_Body_A`/`DWR_M_Body_A` with only a `Head` slot and
`ShowEquipmentVisuals=False`, so the mapping remains composition-relevant. The same
rule applies to live-dressed production rows.

Queue precedence is: structural `hard-error` → `layer-conflict` → curated **root**
evidence → derived `probe-only` → `unresolved-offline-cvrid` (`index-gap` /
`index-gap-explained` / `needs-probe`) → `composition-review` → derived `live-dressed`
→ `static-resolved`. In particular, "live-dressed" is derived from a Lua table, not
from observation, so it can hide neither an offline CVRID gap nor an equipment-race
composition candidate on a production row. Gate counts are row-based; after live-root
dedup, rows and unique roots coincide, and `summary.md` prints both counts for review
rows. Duplicate visual signatures cover the canonical resource XML, excluding only
resource Name/format-version metadata; unranked visual layer files produce warnings.

### Gates

- Default: return `0` after a successful report, even when review queues are nonempty.
- `--check`: return `1` for `hard-error` or `layer-conflict` rows; otherwise `0`.
- `--strict`: return `1` for every review queue above; expected to fail until the owner
  curates the index gaps, composition candidates, and confirmed visual issues.
- Input, XML, evidence, or output-safety error: return `2`.

Reports are still written for gate failures. The tool is not currently wired into
`pack_mod.sh`; enabling any gate there would be a separate decision after curation.

## Curated evidence

`tools/visual_evidence.txt` is the hand-maintained evidence source. Format:

```text
root  <root-template-MAPKEY>        <status>  <source-token>  <note>
cvrid <CharacterVisualResourceID>   <status>  <source-token>  <note>
```

Blank lines and lines beginning with `#` are ignored. UUIDs are validated and
normalized. Duplicate root/CVRID keys, unknown statuses, malformed rows, and invalid
UUIDs are errors with file/line context.

Every record must match an audited row. Evidence whose UUID matches no row root (for
`root`) or no row CVRID (for `cvrid`) is listed as an **Input warning** in
`summary.md` and on stderr (`matched no audited row; typo or stale entry?`), so a
valid-UUID typo cannot silently look curated. For dressed rows the effective root is
the **replacement**: root evidence must key the spawned root, not the original pool
root. Warnings do not change exit codes.

Statuses:

- `live-clothed`, `live-naked`, `live-partial` — observed appearance;
- `live-verified` — general live acceptance for the exact root;
- `accepted` — owner accepts the exact root state; structural errors still win;
- `needs-probe` — explicitly requests another probe;
- `probe-only` — intentionally restricted to a probe.

### Root versus CVRID scope

This distinction is intentional:

- **Root evidence** applies only to that exact root MapKey. It can confirm that root as
  clothed/naked/partial or override its derived live-dressed/probe report queue.
- **CVRID evidence** applies only to the donor visual resource. On an otherwise
  unresolved root it can produce `index-gap-explained`; it does not prove composition
  on another root, race, gender, or body shape.
- CVRID evidence does **not** promote a probe-only variant and does not remove an
  equipment-race root from composition review.
- Derived live/probe state comes from `LookTemplates.lua`. Curated **root** evidence can
  override that derived state in the report; this does not change the actual mapping.

Thus “this CVRID worked on Human Female Ranger” never automatically means “all users of
this CVRID are fixed.” Cross-race/gender experiments need their own root-level evidence.

### Level-instance overrides are separate evidence

Obs032 located the owner's TUT_ cambion reference in the existing
`TUT_Avernus_C/Characters/_merged.lsx` extract. `S_TUT_Helm_BackUpCambion_001` and `_002`
both use the `Cambion_Male` root (`db4e657f-13d4-45a9-871e-bc55e26f1a2a`), but the placed
instances override the CVRID (`9f030a69-ea90-0d63-eadf-5290a8506740` and
`80355d4a-4f18-492f-6e5d-54eb09c29d96`), set level 4, and use
`TUT_BackupCambion_Trident` (trident + scale-mail body). A raw spawn of the parent root is
therefore **not** an equivalent visual control. This root-only auditor does not inventory
those level-instance overrides; live evidence must capture the instance/readback as well as
the root. The tutorial data does not resolve the separate `BASE_Cambion_Male` index gap or
identify the beta's exact spawned root.

## Bold probes without losing the evidence trail

A faster cross-race/CVRID experiment is compatible with this auditor, but it is a
separate owner-approved action, not something this command initiates:

1. Commit the current local state and record the baseline audit/evidence.
2. Approve the exact probe variant, build/install route, and disposable savegame.
3. Prefer a probe-only child template with its own CVRID and frozen UUID namespace;
   preserve the original parent/stats rather than using a parent override.
4. Capture exact root MapKey, stats/level, equipped slots, and front/back screenshots.
   Test the intended race/gender/body variants instead of generalizing one success.
5. Record root observations and donor-level CVRID observations separately in
   `tools/visual_evidence.txt`, with log/screenshot references.
6. Clean up raw temporary actors explicitly (`Osi.RequestDeleteTemporary`); mod despawn
   only covers mod-tracked actors. Do not save during equipment-mutating A/B calls.
7. Promote only after owner acceptance, then rerun fixtures, the real audit, content
   gates, and pak verification. Keep every step as a local checkpoint commit.

No probe, build, install, save/restore, or production promotion is performed by the
audit tool or its tests.

## Fixtures

`tools/test_visual_chain_audit.py` is hermetic and uses temporary XML/Lua/evidence
files. It covers inheritance and slots, own/inherited `VisualTemplate=""` semantics,
equipment-race classification with and without bank entries, live-dressed composition,
offline gaps, root-versus-donor evidence scope, live-dress dedup, CHAOST coverage,
idempotent load, symlinked inputs, GUID normalization, unused evidence, structural
errors, layer conflicts, full-XML signature metadata exclusions and GUID case
normalization, the exact Divine bank shape, unranked layers, output safety,
deterministic reports, and exit gates.

`tools/test_expand_visual_index.py` independently covers region filtering, non-Resource
rejection, per-layer merging, duplicate preservation, output overlap refusal, label and
layer validation, empty/all-invalid failure, false markers and wrong-tag Resources,
strong and legacy sidecars, malformed cache recovery and returncode-0 output,
conversion failure/timeout cleanup, atomic staging
cleanup, missing version fallback, and two-run byte determinism with resume. A fake
Divine executable keeps these tests hermetic; real Divine conversion was separately
verified byte-identical against the existing Gustav LSX.

```bash
python3 tools/test_visual_chain_audit.py -v
python3 tools/test_expand_visual_index.py -v
python3 -m pytest tools/test_*.py -q
# Optional smoke run against the real default inputs (not hermetic):
BG3_VISUAL_AUDIT_REAL=1 python3 tools/test_visual_chain_audit.py -v
```

## Current real-data baseline

The default expanded index contains **130 converted banks in 7 layers**, plus 6 root
LSX files. With `tools/visual_evidence.txt` (4 root observations + 2 donor CVRID
observations), the audit reports:

- **2,469 rows = 2,469 unique effective roots** (484 CreatureDB, 1,958 CHAOST,
  27 probe-only dressed variants; 13 live dress mappings audited through their
  production entries);
- classes: 2,419 `ordinary-visual`, 39 `equipment-race-visual`,
  6 `unresolved-offline-cvrid`, 5 `visual-template-only`;
- queues: 2,377 `static-resolved`, 42 `composition-review`, 27 `probe-only`,
  13 `live-dressed`, 6 `index-gap`, 2 `live-clothed`, 2 `confirmed-visual`;
- **50 review rows / 50 unique roots**: 6 index gaps + 42 composition candidates
  + 2 confirmed visual issues. `--check` passes (0 structural); `--strict` exits `1`
  as expected until curation;
- no unused-evidence or unranked-layer warnings; all four report files are
  byte-identical across output directories.

The 42 composition rows are 37 equipment-race rows plus 5 VisualTemplate-only rows.
Two further equipment-race roots have root-specific `confirmed-visual` evidence, which
is why the equipment-race class totals 39. The expansion did not hide these candidates.

### Legacy partial-index comparison

Running the same final auditor against `build/obs029-donor-review/current-lsx/` gives
**107 review rows**: 63 `index-gap`, 42 `composition-review`, and 2 `confirmed-visual`,
plus 6 `index-gap-explained`. The expanded index resolves 57 of those gap rows and
resolves the 6 donor-explained rows as ordinary live-dressed entries, while preserving
all 42 composition candidates and both confirmed visual issues.

The six remaining `index-gap` roots are:

| Root | CVRID |
|---|---|
| `BASE_Unique_Snake` | `5558964d-4680-02e4-e721-683706f98122` |
| `BASE_Cambion_Male` | `152169a5-f19c-16b9-9bfa-ef05ed4e4740` |
| `Dwarves_Male_Duergar_StoneGuard_Melee` | `f0431159-763a-6aa4-d298-b8d865507f86` |
| `Githyanki_Female_Gish_Strong` | `2846e388-922e-d791-855f-cfba339d6bd5` |
| `Gnomes_Male_Regular_Guard_Ranger` | `f6e2d302-e53f-1358-5a46-0091bf5b72f6` |
| `DarkVine_Tentacle_Giant` | `1c18d7d6-9153-8791-96e2-fbb01fc0ac25` |

These IDs also occur as portrait/icon identifiers; that is not proof of a
CharacterVisualBank definition. They remain gaps, not confirmed defects.

### Build and verification anchor

- Approved extraction matched inventory exactly: Gustav 381/381, GustavX 258/258,
  Engine 5/5 public merged LSFs; Shared was already complete at 2,545/2,545.
- The canonical build and a no-op resume build produced byte-identical versions of all
  13 root/visual LSX files and `index-manifest.json`; the resume reused 130/130
  strong-sidecar conversions.
- Fixtures: 17 builder + 29 auditor tests. Full suite: **104 passed, 1 skipped,
  26 subtests**. The opt-in real-default smoke also passes all 29 auditor tests.
- `lint_lua`: 20 files, 0 errors. `git diff --check`: clean.

- obs040 (2026-12-30) live-confirmed the index-gap class end-to-end: `BASE_Cambion_Male`
  (CVRID `152169a5-…`, empty `visual_file`) spawns INVISIBLE in-game; joining all 484
  CreatureDB ids against `audit-final/audit.csv` gives 11 dangling-visual pool entries,
  all blocklisted per owner decision (HANDOVER obs040, GOTCHAS §15). No index change —
  the counts above still hold.

### Obs056 current-workspace check (2027-01-02)

After the selective 218-node CHAOST donor patch and 27 append-only H3 probes, `python3
tools/visual_chain_audit.py --check` reports **2,519 rows; review=3; structural=0**. Queues are
`live-clothed=1`, `live-dressed=112`, `needs-probe=3`, `probe-only=91`, and
`static-resolved=2312`. Against the pre-obs056 run this is exactly +27 rows, all in `probe-only`
(64 → 91); the other queue counts are unchanged. The three review/needs-probe rows are the
pre-existing obs043 DwarfM FlamingFist Ranger, HalflingM Zhentarim Caster and HumanF Zhentarim
Ranger post-promotion cases, not H3 rows. Reports are in `build/visual-chain-audit/` and the gate
log is `build/clothing-056/gates/visual-chain.log`. Static resolution and slot presence
remain candidate evidence, not rendered-clothing proof; H3 promotion still requires owner eye
tests. The older counts above are retained as the original index-expansion baseline.

Treat these counts as the drift anchor: after intentional template/evidence/index
changes, regenerate and compare against this section and update it in the same commit.
