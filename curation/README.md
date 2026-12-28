# Curation — source of truth for non-humanoid budgeting

`pool-evidence.csv` in this directory is the **owner-curated master sheet** for
non-humanoid encounter budgeting (P1 #3). Edit it here and commit the updates.
The copies under `build/` are tool-generated drafts and are overwritten on
every `tools/pool_evidence.py` run — never edit those.

## Columns

| column | meaning |
|---|---|
| `name` | template name (exact — trailing spaces matter; matches `db_threat.txt` / `db_blocklist.txt` keys) |
| `type`, `route`, `heavy` | creature type, default-rotation vs theme-only, heavy-type flag |
| `first_host` | **owner intent** for the first party-host level; production gates compute their own today (see `csv_to_threat.py --check-gates` for differences; a min/max_host override feature is design-open in docs/backlog.md) |
| `native_lvl`, `hp`, `cost`, `ac`, `str`…`cha`, `ea`, `imm`, `unarmed`, `caster`, `pr`, `prof`, `nm` | evidence from CreatureDB.lua (cost = hp/10 already prices HP) |
| `threat` | tool draft multiplier (proxy model) — superseded by `eff_cost_adjusted` when present |
| `eff_cost` | tool draft absolute cost (cost × threat) |
| `eff_cost_adjusted` | **owner absolute budget cost** — the authoritative value; the converter derives multiplier = eff_cost_adjusted ÷ cost |
| `add_to_db_blocklist.txt` | `yes` = this entry belongs in `tools/db_blocklist.txt` (wrong names, story/quest/location-specific, duplicates) |
| `notes` | tool-generated factor breakdown (draft model) |
| `my_notes` | owner free-form observations from in-game fights (add whenever) |

## Workflow

1. Edit `pool-evidence.csv` (values, blocklist marks, first_host intent, my_notes).
2. `python3 tools/csv_to_threat.py --sync-blocklist --write`
   — mirrors the blocklist column into `tools/db_blocklist.txt` and writes the
   derived multipliers into `tools/db_threat.txt` (multiplier = eff_cost_adjusted ÷ cost;
   rows with neither value stay fail-open 1.0).
3. `python3 tools/csv_to_threat.py --check-gates` (lupa venv python) — reports where
   your `first_host` intent differs from the production gates.
4. Owner-triggered: `python3 tools/build_creature_db.py` regenerates CreatureDB.lua
   (applies threat + blocklist, warns on unmatched names), then rebuild the pak
   (`tools/pack_mod.sh mods/chaos-reinforcements --variant core --out build/paks`)
   and playtest. `tools/sim_threat.py` + `tools/sim_wild_budget.py` cover the math.

Fail-open reminder: entries with no multiplier stay 1.0 at every band — neutral,
never cheap. Band overlays (<lvl5/<lvl8) stay budget-side on top of threat.
