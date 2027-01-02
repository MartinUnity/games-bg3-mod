# Validation gates — full tool inventory

Moved verbatim from AGENTS.md on 2026-12-30 (PR #72). AGENTS.md keeps
only the everyday commands; this file is the on-demand inventory. Release-time gate
list: docs/release-cycle.md section 2.

---


- Content audit: `tools/pack_mod.sh` now audits the staged stats before packing
  (warnings by default; `--audit-strict` / `AUDIT_STRICT=1` blocks the pak).
  Standalone: `python3 tools/audit_content.py <staged-Public> [--strict] [--md REPORT]`;
  fixtures: `python3 tools/test_audit_content.py -v`. Rules + README regeneration:
  `docs/content-audit.md`.
- Treasure tables: `python3 tools/validate_treasure.py` (exit 1 on duplicate entry
  names or dangling `I_`/`T_` refs; `--strict` escalates warnings); after variant
  staging also run `python3 tools/validate_staged_treasure.py <staged-Public>`
  (catches variant-only dangling refs from skipped custom content; manual gate today)
- Donor-inherited loot: `python3 tools/scan_donor_treasures.py [--md docs/donor-treasures.md]
  [--strict]` — scans every template the mod can spawn (CreatureDB ids, Lua
  `Name_UUID` refs, shipped template MapKeys + parents) against the live paks'
  RootTemplates for binary `Treasures`/`TradeTreasures` nodes and cross-checks the
  rolled tables against `variant-manifest.txt` (drop-chains.md §14). Default extracts
  from the live game paks via divine.sh; `--lsx-dir DIR` reuses pre-converted dumps.
  Report-only by default; `--strict` exits 1 when any donor rolls loot. Fixtures:
  `python3 tools/test_scan_donor_treasures.py -v`
- Story goals: channel **dormant** — no goal files to validate (removed 2026-12-26).
  Tooling remains for a revival: `tools/check_goal.py` / `tools/compile_goals.py`
  (grammar + per-rule compile gates; both report "no goal files" today),
  `tools/deploy_story.sh` (--dry-run/--copy/--remove; globs layer `Story/` dirs, finds
  nothing), `tools/e8b_inject.py` (E8b probe; expects `docs/goals/MARTIN_SpawnProbe.txt`,
  recoverable from git history). Details: `docs/spawn-chains.md`.
- Team templates / spells: `tools/gen_teams.py` hard-validates against
  `tools/spell_registry.py`; run `tools/parse_wiki_spells.py --check` after registry edits;
  boost-overlap gate: `tools/audit_boost_overlap.py` (kit vs UCL progression stacking; refresh
  digest after updating UtutsCoreLibrary); offline Lua syntax check via python+lupa (venv
  `/tmp/opencode/luachk` — recreate with `python3 -m venv` + `pip install lupa` if gone):
  `python3 tools/lint_lua.py` parses every Server lua (parse only — the sims cover logic).
  Lua logic harnesses that run the real Server/*.lua in that venv: `tools/sim_rounds.py`
  (round clock + escalation math), `tools/sim_join_toast.py` (toast wording),
  `tools/sim_native_level_names.py` (display-only post-spawn level suffix; real Common/Flavor,
  retry/leader/save-restore checks; optional pre-fix Common.lua + Flavor.lua paths),
  `tools/sim_panel_toggle.py` (settings-panel state machine: grant / migrate / persist / re-open),
  `tools/sim_tune.py` (live tuning knobs: step / wrap / default-clears / tier isolation / settings
  round-trip, + every knob shout must be in stats, unlocked by the panel and have its loca handles),
  `tools/sim_pack_pick.py` (equipment-pack pick + every pack name must be defined in a stats file),
  `tools/sim_gear_command.py` (read-only `!chaos_gear` slot/template witness + read-API-only gate;
  optional pre-fix Equip.lua path as first arg),
  `tools/sim_reach_gate.py` (wild reachability + crime-aware spot/exact validation: 27 checks;
  accepts an optional pre-fix Wild.lua path as 2nd arg), `tools/sim_crime_area_gate.py` (live
  #053 box/polygon/rotated-box fixtures, capsule overlap, fail-closed geometry, and bounded
  final-position watcher: 56 checks), `tools/sim_crime_gate.py` (real Common/Chaos
  host/anchor/geometry/force-route/fresh-actor regression: 37 checks),
  `tools/sim_crime_point_probe.py` (read-only live-trigger/point witness: 28 checks, including
  callable Osi proxies and pre-fix discrimination), `tools/sim_wild_monitor.py` (monitor +
  real wild member crime/final-placement paths: 79 checks), `tools/sim_wild_budget.py`
  (composition + last-member rejection/empty-ledger persistence: 28 checks), and
  `python3 tools/check_pack_entries.py` (every `add equipment entry` in our
  `Stats/Generated/Equipment.txt` must exist in vanilla stats with a RootTemplate on its `using`
  chain — the obs #009 failure class one level down: a pack entry that resolves to nothing).
- Visual/parent-chain audit (read-only, reports only): `python3 tools/visual_chain_audit.py --check`
  (default expanded index `build/visual-index-expansion/current`, 50-review baseline);
  fixtures `python3 tools/test_visual_chain_audit.py -v` and
  `python3 tools/test_expand_visual_index.py -v` (opt-in real smoke:
  `BG3_VISUAL_AUDIT_REAL=1`). Rebuild the index only with owner-approved
  extraction/conversion via `tools/expand_visual_index.py` (exact commands in its
  docstring). Evidence: `tools/visual_evidence.txt` (root vs cvrid scope; unused records
  warn). Rules + baseline: `docs/visual-chain-audit.md`.
- Dress layer (bare-body pool entries, v3.96): `python3 tools/gen_look_templates.py` regenerates
  `RootTemplates/ChaosDressed.lsx` + `Server/LookTemplates.lua` from its curated `DRESSED` table
  plus the append-only `APPEND_DRESSED`, `APPEND_PORTRAIT_DRESSED` and
  `APPEND_EXACT_ROOT_DRESSED` probe lists (combined as `ALL_APPEND_DRESSED`). Parent = the pool
  template; curated CVRID + optional spawn-time
  `Equipment`; known-bad donor CVRIDs and empty pack names are refused; the
  uuid5 namespace is frozen). An entry with no `pool` key is **probe-only**: `!chaos_look` can
  spawn it, but it never joins `CHAOS_DRESSED` or a live spawn table. Use `APPEND_DRESSED` for a
  new ladder that must preserve every existing filter index or share a base with a frozen ladder;
  adding a sorted `DRESSED` key can renumber filters or replace the old entry. Obs057 paired portraits
  use `APPEND_PORTRAIT_DRESSED` so the H3 controls stay byte-identical; every portrait variant must
  keep its H3 parent/stats/CVRID/VisualTemplate and add only a vanilla-supported `Icon` +
  `GeneratePortrait` pair. Obs061 exact-root HARPER probes use `APPEND_EXACT_ROOT_DRESSED`: each
  REFUGEE-CONTROL/HARPER child parents to the exact failed production root and the pair may differ
  only by Name/MapKey/CVRID; no production mapping or portrait field changes in that probe.
  Obs062 subsequently promoted only three exact base roots in source through
  `TEMPLATE_CVRID_OVERRIDES`; generated look files and the other 100 roots stay unchanged. Fixtures:
  `python3 -W error::ResourceWarning tools/test_gen_look_templates.py -v`,
  `python3 tools/test_look_append_probes.py -v`,
  `python3 tools/test_look_portrait_probes.py -v` (set `H4_BASELINE_LUA` + `H4_BASELINE_LSX` to the
  pre-H4 outputs for the 206-node/132-filter preservation check),
  `python3 tools/test_look_exact_root_probes.py -v` (set `H5_BASELINE_LUA` + `H5_BASELINE_LSX` to
  the pre-H5 outputs for the 212-node/136-filter preservation check), and (for selective CHAOST
  donor patches) `python3 tools/test_team_visual_donors.py -v` (also set
  `CHAOS_TEAMS_HARPER_BASELINE` to the pre-obs062 `ChaosTeams.lsx` so the exact-three raw-delta
  test runs rather than skips). Then rebuild and confirm the pak lists `ChaosDressed.lsf`.
- Item tier/rarity wiring (`WPN_*`/`ARM_*` tier families): `python3 tools/check_item_rarity.py`
  — the in-game colour band is `data "Rarity"` in stats (never the root template), but the printed
  NAME/ICON are the root template's loca handles: `python3 tools/gen_item_name_index.py` rebuilds
  `tools/item_name_index.json` (extracts RootTemplates + English loca itself) for the
  `name-vs-stats` check; `--fix NAME,..` rewrites Rarity, `--fix-templates [NAME,..]` repoints
  RootTemplate. Where vanilla has no honest name (`+3`/epic), `tools/gen_item_templates.py`
  mints our own root template + `.loca` name (`tools/item_name_table.json`; its uuid5
  namespaces are FROZEN). Rules + exceptions: GOTCHAS §4. ⚠️ After that tool writes, rebuild
  (`tools/pack_mod.sh mods/chaos-reinforcements`, no `--install`) and confirm the pak lists
  `ChaosItems.lsf` — a staged template `.lsx` that will not convert loads as ZERO templates
  (GOTCHAS §5).
- Pak: `tools/pack_mod.sh` (+ `tools/divine.sh`; unpack verb
  `divine -a extract-package -g bg3`; absolute paths).
  **To build + install an intended variant, use `./tools/pak-switch.sh core|extended|dev`**:
  it rebuilds from the workspace and swaps the profile `Mods/` pak (same UUID, one variant at
  a time). This does not touch the running process; the next load/reload picks it up, and it is
  reversible by re-running after a revert. `pack_mod.sh --install` without `--variant` is the
  legacy workspace-only route — check the intended variant before installing. If a change must
  NOT be installed yet, the owner says so in the HANDOVER entry for that version.**
- Variants (dual release + local dev pak; current allocation rules: `docs/dual-release-plan.md` §8):
  `tools/pack_mod.sh mods/chaos-reinforcements --variant core|extended|dev`;
  `tools/pak-switch.sh core|extended|dev` rebuilds + swaps the installed pak
  (same mod UUID — only ONE variant loadable at a time; reload game between
  switches). Flag curation: `variant-review/v3-flags.txt`
  (`both|core|extended|dev|skip`; actual: core = Core-only, extended = Extended+Dev,
  dev = Dev-only, both = all three; Dev is local-only, never released) → `python3 tools/variant_review.py
  collect --strict` → manifest `mods/chaos-reinforcements/variant-manifest.txt`
  feeds `tools/build_variant_stats.py`. Review diffs: `python3 tools/variant_review.py
  diffs [FILE ...]` regenerates per-file diffs without touching flags/manifest; manual
  attribution batches: `docs/attribution-workflow.md`.
  **Re-run `collect --strict` after every flag edit**:
  the pack script does not enforce it yet. Do not park layer dirs; `local-datamode.sh` and
  `probe-loose-loading.sh` are obsolete. Classification/generation retain only a legacy
  `<layer>2` read fallback for old worktrees. Lua source is shared across variants (the
  packed `CHAOS_VARIANT` stamp differs by design) — per-variant Lua gates read it from
  `Shared/ChaosVariant.lua` (workspace
  default `dev`, nil fails open; `pack_mod.sh --variant` stamps the staged copy only) —
  nemesis is enabled on Extended/Dev and refused on Core (the v4.4 dev-only state was
  superseded on 2026-12-30; dual-release-plan §8).
- Gear coverage (what each family/ladder carries, per class ability):
  `python3 tools/item_coverage.py [--classes|--csv F|--md docs/item-coverage.md]` — reads the
  wiki dump `docs/wiki-dumps/class_weapons_and_armors.md` for class proficiencies + ability
  priorities; regenerate the snapshot `docs/item-coverage.md` when item ladders change.

