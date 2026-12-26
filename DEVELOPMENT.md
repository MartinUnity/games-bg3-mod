# Development

Dev setup, tooling and design notes for this repo. Players should start at the
root `README.md` and `install/README.md` instead.

## How this repo works

This repo *is* the game's `Data/Public` folder cloned in place (Steam -> right-click
game -> Manage -> Browse Local Files -> `Data`). Editing game files directly instead of
using .pak mods keeps achievements alive for the stats-side changes; the Script Extender
feature ships as one pak via `tools/pack_mod.sh` and does flag saves as modded.

Repo-wide orientation: `docs/overview.md` (start here). Agent/session rules: `AGENTS.md`.

## Testing in-game

Console commands `!chaos`, `!chaos_status`, `!chaos_wolf`, `!chaos_root`, `!chaos_force`
(see `docs/console-commands.md`); details and design notes in `docs/`.
