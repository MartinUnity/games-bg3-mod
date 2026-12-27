# Development

Dev setup, tooling and design notes for this repo. Players should start at the
root `README.md` and `install/README.md` instead.

## How this repo works

This repo is detached build input (moved out of `Data/Public` on 2026-12-27). The layer
directories are not live game files: stats edits go through `variant-review/v3-flags.txt` →
`tools/variant_review.py collect --strict` → `tools/build_variant_stats.py` →
`tools/pack_mod.sh --variant core|extended|dev`. Lua, templates and loca come from
`mods/chaos-reinforcements/`. Use `tools/pak-switch.sh` to build and install one variant;
the installed pak is the only in-game truth. Saves are modded and achievements are off.

Repo-wide orientation: `docs/overview.md` (historical layout plus current-model banners).
Agent/session rules: `AGENTS.md`. Current variant workflow: `docs/dual-release-plan.md` §8.
Pre-pack addition/override detection, completeness checks, and README counts:
`docs/content-audit.md` (`python3 tools/test_audit_content.py -v` runs its fixtures).

## Testing in-game

Console commands `!chaos`, `!chaos_status`, `!chaos_wolf`, `!chaos_root`, `!chaos_force`
(see `docs/console-commands.md`); details and design notes in `docs/`.
