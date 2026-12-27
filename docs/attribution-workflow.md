# Owner-driven attribution and re-curation

Status 2026-12-27: the owner completed **manual pass 1** using per-file diffs.
The 1,994 flags/manifest rows are valid and curated (527 extended / 18 dev /
1,449 skip), and offline comparison removed 1,292 entry blocks with zero
additions. Entry/key curation is verified; **148 unlisted treasure tables and
14 audit findings remain open**, as do the owner's ability edits and eventual
source cleanup. Classifier/attribution labels remain review aids, not authorship
proof. No flags or source content are changed by the diff tool.

## Regenerate review diffs safely

```bash
# All current layer stats files
python3 tools/variant_review.py diffs

# One file, using its canonical repo-relative path
python3 tools/variant_review.py diffs GustavDev/Stats/Generated/Data/Passive.txt

# The generated diff filename is also accepted (basenames work only if unique)
python3 tools/variant_review.py diffs GustavDev__Stats__Generated__Data__Passive.txt.diff
```

Output goes to `variant-review/v3-review/*.diff` (gitignored). The command reads
current layer files, current vanilla, and the git baseline for category labels.
It **does not read or modify** `variant-review/v3-flags.txt` or
`mods/chaos-reinforcements/variant-manifest.txt`, and it does not delete other
diff files. Regeneration overwrites the selected generated diff, so do not keep
the only copy of a decision as an annotation in these files.

`generate` remains the separate operation that creates a new flags template and
refuses to overwrite curated flags. `collect [--strict]` remains the separate
operation that writes the manifest after decisions are edited.

## What to review

Pass 1 covered the ordinary entry/key files, beginning with the GustavDev
`Passive.txt` example. The next review is table-level treasure curation. Diff
headers mark special cases:

- `SKIPPED by generator (XPData variant)`: do not spend attribution time here.
  The current flags contain 155 such key rows, and the generator excludes those
  files.
- `whole tables only`: treasure tables are atomic and subtable flag lines are
  ignored. The current flags contain 24 such rows. Use table-level review before
  re-curating treasure; do not treat a subtable diff as an independent decision.
- Unlisted changed tables and legacy blocks can be absent from the flat flags
  file. After pass 1, **148 unlisted treasure tables** still ship through the
  Extended/Dev default (147 changed + 1 absent from vanilla). Check
  generator/classifier reports rather than assuming the flags are a complete
  inventory.

The initial provisional join against `attribution-v1.txt` gave 834
`unique-payload`, 566 baseline-drift, 373 addition-candidate, and 42
edited-own-content rows, plus the 155 skipped XP and 24 ignored subtable rows.
Those numbers prioritized the first review; they did not prove ownership. The
verified pass-1 decision matrix is recorded in `docs/HANDOVER.md`.

Do not use the retained old unpack as an automatic Larian-drift oracle without
establishing its provenance. For example, carry multipliers are `70/90/100` in
that unpack, `7/9/10` in current vanilla, `35/45/50` at the git baseline, and
`125/140/150` in the repo.

## Record and apply decisions in small batches

For each reviewed block, make two independent decisions:

1. **Attribution:** keep, drop, or undecided.
2. **Variant, only if kept:** `both` (all three), `core` (Core-only),
   `extended` (Extended+Dev), or `dev` (Dev-only).

A confirmed drop becomes `flag=skip` (ships nowhere; current vanilla wins).
Leave undecided rows at their current flag until reviewed. Do not use
`extended` as a permanent substitute for an attribution decision.

Record decisions in the tracked flags file or in an explicit batch instruction
to the agent, such as “in this file, drop all except these named entries.” Do
not rely on annotations in gitignored diffs. No batch is applied without the
owner identifying its scope and exceptions.

For each applied batch:

1. Snapshot the current tracked decisions with a local commit.
2. Edit only the reviewed flag lines; do not delete source blocks during this
   review phase.
3. Run `python3 tools/variant_review.py collect --strict` and inspect the flags +
   manifest diff.
4. Build without installing (`tools/pack_mod.sh ... --variant extended --out
   build/...`). The pre-pack content audit runs automatically.
5. Compare old/new pak listings and extracted content; confirm that only the
   reviewed blocks changed. Complete current-vanilla blocks remain mandatory
   for every retained override.
6. Install or switch variants only with separate owner authorization, then use
   a fresh Script Extender log as the in-game witness.

Once the kept set is stable, retained changes can be migrated incrementally into
small invented-name files using complete current-vanilla blocks. That migration
is a later step, not a prerequisite for manual flag review.

## Tool fixtures

```bash
python3 tools/test_variant_review.py -v
```

The six fixtures cover decision-file preservation, all-files regeneration and
scope notices, selector errors, and both sides of the original `generate`
overwrite guard. The key preservation fixture was also run against the
pre-change tool from `HEAD` in a temporary directory and failed there as
expected because `regenerate_diffs` did not exist.
