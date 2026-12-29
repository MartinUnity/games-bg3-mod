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

Defaults are anchored at the repository root and use the existing converted inputs from
the obs029/031 investigations:

- Roots/visuals: `build/obs029-donor-review/current-lsx/`
  - root `*.lsx`, excluding `Visuals-*.lsx`
  - `Visuals-*.lsx` character-visual resources
- Equipment races: `build/obs029-donor-review/current-shared/`, specifically
  `Mods/*/EquipmentSettings/EquipmentRaces.lsx`
- Workspace: `mods/chaos-reinforcements/`
- Curated evidence: `tools/visual_evidence.txt`
- Reports: `build/visual-chain-audit/`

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
| `composition-review` | yes | Equipment-race or VisualTemplate-only reference; valid shape, appearance unproven |
| `index-gap-explained` | no | Donor-level evidence explains the offline gap; root composition is still not inferred |
| `live-dressed` | no | Derived live `CHAOS_DRESSED` replacement; root evidence overrides; an unresolved CVRID still surfaces as `index-gap` |
| `live-clothed` | no | Root-specific live-clothed observation |
| `live-verified` | no | Root-specific general live verification |
| `accepted` | no | Owner accepted this exact root state; structural errors still win |
| `probe-only` | no | Intentional probe-only row; donor evidence does not promote it |
| `static-resolved` | no | Static reference resolved; not proof of rendered clothing |

`ordinary-visual` slot names and `ShowEquipmentVisuals` are reported as evidence, not
used as universal naked/clothed heuristics. Equipment-race IDs are valid references and
go to composition review rather than being labelled dangling.

Queue precedence is: structural `hard-error` → `layer-conflict` → curated **root**
evidence → derived `probe-only` → `unresolved-offline-cvrid` (`index-gap` /
`index-gap-explained` / `needs-probe`) → derived `live-dressed` →
`composition-review` → `static-resolved`. In particular, "live-dressed" is derived from
a Lua table, not from observation, so it can no longer hide an offline CVRID gap on a
production row. Gate counts are row-based; after live-root dedup, rows and unique roots
coincide, and `summary.md` prints both counts for review rows.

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
files. It covers inheritance and slots, the own-`VisualTemplate=""`/own-CVRID rule,
equipment-race classification, offline gaps, root-versus-donor evidence scope,
live-dress dedup and gap visibility, CHAOST workspace coverage, idempotent load,
symlinked workspace inputs, GUID case normalization, unused-evidence warnings,
missing roots/parents, parent
cycles, empty visuals, `accepted` not suppressing structural errors, root/visual layer
conflicts, evidence validation, output safety, source preservation, hash-failure
ordering, deterministic reports across independent loads, and exit gates.

```bash
python3 tools/test_visual_chain_audit.py -v
python3 -m pytest tools/test_*.py -q
# Optional smoke run against the real default inputs (not hermetic):
BG3_VISUAL_AUDIT_REAL=1 python3 tools/test_visual_chain_audit.py -v
```

## Current real-data baseline

With the default converted inputs and `tools/visual_evidence.txt` (4 root observations
+ 2 donor CVRID observations), the audit reports:

- **2,469 rows = 2,469 unique effective roots** (484 CreatureDB, 1,958 CHAOST,
  27 probe-only dressed variants; 13 live dress mappings audited through their
  production entries);
- classes: 2,355 `ordinary-visual`, 70 `unresolved-offline-cvrid`,
  39 `equipment-race-visual`, 5 `visual-template-only`;
- queues: 2,320 `static-resolved`, 63 `index-gap`, 42 `composition-review`,
  27 `probe-only`, 7 `live-dressed`, 6 `index-gap-explained`, 2 `live-clothed`,
  2 `confirmed-visual`;
- **107 review rows / 107 unique roots**; `--check` passes (0 structural), `--strict`
  exits `1` as expected until curation;
- no unused-evidence warnings; reports byte-identical across output directories.

Treat these counts as the drift anchor: after intentional template/evidence changes,
regenerate and compare against this section and update it in the same commit.
