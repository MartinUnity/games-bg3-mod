# Release cycle — how to ship a version (v4.7 pattern, written 2026-12-30)

The full procedure for cutting a release, distilled from the v4.6/v4.7 releases.
Follow it top to bottom; every step below was actually executed and verified.
Pointer from AGENTS.md ("Release cycle" section). Owner rules that override
anything here: push + PR + merge to main **only when the owner says so**; main
stays the release line; installs into the game profile need **fresh owner
approval with BG3 closed**.

## 0. Branch layout

- Work happens as local commits on `feat-*` / `fix-*` / `docs-*` branches off main.
- When the owner asks for a release, cut `release/vX.Y` **from the feature branch
  tip** (v4.6 did this from `feat/visual-chain-audit`; v4.7 from
  `fix/v4.7-budget-bands`). The release branch accumulates: fix commit(s) →
  version bump → docs → release commit (see §7).
- The per-version changelog lives in **commit messages** (full entries), not in
  docs. `git log --grep='^v'` is the archive.

## 1. Implement + update the sims

- Make the change on the feature branch. Grep for every test/tool that asserts
  the old behavior (`grep -rn <old-value> tools/*.py`) and update them in the
  same commit — sims are the executable spec.
- Recreate the Lua venv if gone (/tmp is ephemeral tmpfs):
  `python3 -m venv /tmp/opencode/luachk && /tmp/opencode/luachk/bin/pip install lupa`

## 2. Offline gates (all must pass before building)

- Full sim suite + lint — copy the runner pattern from
  `build/obs035-tagprobe2/run-gates.sh` (loop `tools/sim_*.py` with the venv
  python, then `tools/lint_lua.py`; expect `GATE_SUITE_DONE fail=0`).
  v4.7 baseline: 30 sims + lint 24 files / 0 errors.
- `python3 -m pytest tools/ -q` with the **system** python (the venv has no
  pytest). v4.6/v4.7 baseline: 123 passed, 1 skipped, 26 subtests.
- `python3 tools/audit_boost_overlap.py` (kit vs UCL stacking),
  `python3 tools/check_pack_entries.py` (equipment pack entries resolve),
  `python3 tools/validate_treasure.py` (workspace treasure; 364 known warnings
  is the accepted baseline), `python3 docs/disposable-text/link-log.py --check`.
- Variant gate: `pack_mod.sh --variant` runs `variant_review.py check`
  automatically; after any flag edit run `python3 tools/variant_review.py
  collect --strict` first (the pack script does not enforce the re-collect).

## 3. Version bump (meta.lsx)

- Bump **both** `ModuleInfo` and `PublishVersion` `Version64` attributes in
  `mods/chaos-reinforcements/Mods/ChaosReinforcements/meta.lsx`.
- Encoding (verified against docs/lua-modding.md and the UCL dependency):
  `Version64 = (major << 55) | (minor << 47) | (revision << 31) | build`
  (9-bit major, 8-bit minor, 16-bit revision, 31-bit build).
  Examples: 1.0.0.0 = 36028797018963968, 4.6.0.0 = 144959613005987840,
  4.7.0.0 = 145100350494343168. Compute with python3, don't hand-type.
- Leave the root `<version>` element (serializer format) and the **UCL
  dependency** Version64 untouched.
- Commit message should record old → new value and the encoding check.

## 4. Build both variant paks (never --install here)

```
bash tools/pack_mod.sh mods/chaos-reinforcements --variant core     --audit-strict --out build/vX.Y-release
bash tools/pack_mod.sh mods/chaos-reinforcements --variant extended --audit-strict --out build/vX.Y-release
```

- `--audit-strict` for release builds; the script auto-runs the variant check,
  .lsx→.lsf conversion (RootTemplates + Tags), .loca build, the stats-channel
  guard, the content audit, and the pak entry-count guard.
- **Do not use `--install`** — installing is a separate owner-approved step (§9).
- Record sizes + SHA256 of both candidates.

## 5. Verify the paks by extraction + diff

Extract with `tools/divine.sh -g bg3 -a extract-package -s <abs-pak> -d <abs-dir>`
(**absolute paths required**). Extract the new paks AND the previous release's
paks (preserve them first, e.g. `build/vX.Y-release/pre-vA.B/`).

- `diff -rq` old-vs-new per variant: the delta must be **exactly** the intended
  files + `meta.lsx` (two Version64 lines) + the 4 usual `.lsf` repack artifacts
  (ChaosDressed/ChaosItems/ChaosTeams/Tags).
- Prove the `.lsf` differences are pure repack artifacts: convert **both** old
  and new `.lsf` back to `.lsx` (`divine -a convert-resource -i lsf -o lsx`) and
  compare old-round-trip vs new-round-trip. Do NOT compare a round-trip against
  the hand-maintained master `.lsx` — divine's serializer adds a BOM/header, so
  that comparison always "differs".
- Cross-variant `diff -rq` core-vs-extended: expect only the
  `Shared/ChaosVariant.lua` stamp, the 4 `.lsf` artifacts, and the 8
  extended-flagged stats files. All other Lua/templates/Tags byte-identical.
- Files that must not change (e.g. `CreatureDB.lua`, `Progressions.lsx`):
  `cmp` byte-identity against the previous release carries their prior
  verifications (blocklist absence, UCL refs) forward without re-running them.
- Strict audits on both extracted trees:
  `python3 tools/audit_content.py <extract>/Public --strict` (0 findings) and
  `python3 tools/validate_staged_treasure.py <extract>/Public` (0/0).
- Check the packed `Shared/ChaosVariant.lua` stamp matches the variant.

## 6. install/ + release zips + notes

- `cp` both candidate paks into `install/`; regenerate `install/SHA256SUMS.txt`
  (both lines) and run `sha256sum -c`.
- Update `install/README.md` — it **doubles as the GitHub release notes body**:
  title/mix-warning/version refs, "What changed since vX.Y-1", and the
  verification section with the real numbers + an honest live-pass status
  ("no vX.Y live pass yet" unless one happened). Keep the "Get the files"
  section describing the actual per-variant zips (it went stale at v4.6
  referencing a single combined zip that was never published — fixed at v4.7).
- Assemble per-variant zips at `build/vX.Y-release/zips/` (flat five-file
  pattern): `<variant pak> + install.sh + install.bat + README.md +
  SHA256SUMS.txt` (the zip's SHA256SUMS carries only that variant's pak line).
  Names: `ChaosReinforcements-Core-vX.Y.zip`,
  `ChaosReinforcements-Extended-vX.Y.zip`. Use absolute paths when staging
  (relative-path arithmetic from the zips dir has bitten twice).
- Verify each zip: extract to a temp dir, `sha256sum -c SHA256SUMS.txt` inside,
  `cmp` the extracted pak/README against `install/`.
- Write `build/vX.Y-release/verification.md` (full evidence record) and
  `build/vX.Y-release/pr-body.md`. `build/` is gitignored — evidence stays local.

## 7. Commits on release/vX.Y (in order)

1. The fix/feature commit(s) (already on the feature branch; the release branch
   is cut from its tip).
2. `feat: bump mod meta Version64 to X.Y.0.0 for the vX.Y release (owner decision)`
3. `docs: prepare vX.Y release notes (installer README + HANDOVER entry)` —
   HANDOVER gets a new top entry (state of play, newest on top).
4. `vX.Y: release — Core & Extended (<summary>)` — the full changelog commit;
   includes `install/*.pak` + `install/SHA256SUMS.txt`. This message is the
   per-version archive: factors, validation numbers, candidate sizes/SHA256,
   delta-vs-previous proof, install/live-pass status, next steps.

## 8. Publish (only on owner say-so)

```
git push -u origin release/vX.Y
gh pr create --base main --head release/vX.Y --title "vX.Y: <summary>" --body-file build/vX.Y-release/pr-body.md
gh pr merge <N> --merge
git fetch origin main && git checkout main && git merge --ff-only origin/main
git tag -a vX.Y <merge-sha> -m "vX.Y: Core & Extended — <summary>"   # annotated, on the MERGE commit
git push origin vX.Y
gh release create vX.Y --title "Chaos Reinforcements vX.Y — Core & Extended (beta)" \
  --notes-file install/README.md \
  build/vX.Y-release/zips/ChaosReinforcements-Core-vX.Y.zip \
  build/vX.Y-release/zips/ChaosReinforcements-Extended-vX.Y.zip
```

- `gh` is authed as MartinUnity; remote is HTTPS. Verify the release afterwards
  (`gh release view vX.Y --json assets`) — asset sizes must match local.
- Post-release: HANDOVER completion commit **direct on main** (precedent:
  82a07e1 for v4.6, 459def7 for v4.7) recording PR number, merge sha, tag,
  release URL + zip sizes; `git push origin main`.

## 9. Install into the game profile (separate step, owner approval + BG3 closed)

- Precondition: **BG3 fully closed**. The agent sandbox has PID isolation
  (`--unshare-pid`), so `pgrep` cannot see a running game — ask the owner to
  confirm, don't guess. Heuristic only: the mod log
  `.../Script Extender/ChaosReinforcements.log` mtime going quiet.
- Back up first: copy the current profile pak + `modsettings.lsx` into
  `build/vX.Y-install/pre-install/`.
- Install the **released candidate bytes** (`build/vX.Y-release/<pak>`, the one
  whose SHA256 is in the release notes) — NOT a fresh rebuild — so
  installed == released byte-identical (v4.6 pattern). `tools/pak-switch.sh`
  rebuilds from the workspace first (container bytes then differ from the
  released pak); use it only when a fresh workspace build is explicitly wanted.
- One variant at a time (same mod UUID): removing the other variant's pak is
  correct; old `*.pre-*-backup` files with non-.pak extensions don't load.
- Do NOT edit `modsettings.lsx` — BG3 maintains it.
- Verify the installed file's SHA256, record a short `verification.md` next to
  the backup, and tell the owner: next load/reload picks it up; then the beta
  re-test. Copy the session's `ChaosReinforcements.log` out to
  `docs/disposable-text/` after play (the live log is overwritten every session).

## 10. Landmines hit during v4.7 (don't relearn these)

- /tmp is ephemeral: the lupa venv, UCL extracts, zip-check dirs vanish between
  sessions — recreate on demand.
- `divine.sh` needs absolute paths; silently produces empty paks on paths with
  spaces (pack_mod.sh stages into a space-free temp dir for this reason).
- Version64 is bit-packed, not decimal — always compute with python3.
- The GitHub release body = `install/README.md`; keep them in sync or users
  get stale install instructions.
- Core/extended file counts (42/50 at v4.6/v4.7) are a consequence of the flag
  curation, not a constant — re-derive from the actual diff, don't hardcode.
