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
| `first_host` | **owner intent** for the first party-host level. Where it differs from the native gates, `csv_to_threat.py --write` emits a `min_host` row into `tools/db_hosts.txt` → the builder emits `min_host = N` → `passesGate` replaces the stat GATES table + heavy-type floor for that entry (both directions). The tagged-level rules (v4.1: tagged lvl≥5 never below host 5) and the post-spawn backstops stay absolute — untagged entries curated below host 5 rely on the backstop for their real level, so watch the spawn log's `lvl N` / `lvl>=5 gate despawn` lines in playtest. Rows where intent matches the native gates get NO override (they keep following the live gates). `--check-gates` reports intent vs current production (remaining diffs = intents the hard rules still refuse) |
| `scale_prio` | **owner override** for non-humanoid stat-scaling priority (optional, new): value `str>con>dex` — 2 or 3 ability tokens (`str dex con int wis cha`) separated by `>`, meaning primary>secondary>tertiary stat for level-scaling point distribution. Empty/missing = auto-derive (no override, no row). Valid rows are emitted by `csv_to_threat.py --write` into `tools/db_scale_prio.txt` → the builder emits `sp`/`ss`/`st` fields on that entry (2-token rows emit `sp`+`ss` only); invalid values warn + skip the row |
| `native_lvl`, `hp`, `cost`, `ac`, `str`…`cha`, `ea`, `imm`, `unarmed`, `caster`, `pr`, `prof`, `nm` | evidence from CreatureDB.lua (cost = hp/10 already prices HP) |
| `threat` | tool draft multiplier (proxy model) — superseded by `eff_cost_adjusted` when present |
| `eff_cost` | tool draft absolute cost (cost × threat) |
| `eff_cost_adjusted` | **owner absolute budget cost** — the authoritative value; the converter derives multiplier = eff_cost_adjusted ÷ cost |
| `add_to_db_blocklist.txt` | `yes` = this entry belongs in `tools/db_blocklist.txt` (wrong names, story/quest/location-specific, duplicates) |
| `notes` | tool-generated factor breakdown (draft model) |
| `passives` | resolved Passives string from CreatureDB.lua (added 2026-12-29; what the stats know — hidden abilities like `Multiattack_Owlbear`) |
| `my_notes` | owner free-form observations from in-game fights (add whenever) — the why behind a score |

## Workflow

1. Edit `pool-evidence.csv` (values, blocklist marks, first_host intent, my_notes).
2. `/tmp/opencode/luachk/bin/python3 tools/csv_to_threat.py --sync-blocklist --write`
   — mirrors the blocklist column into `tools/db_blocklist.txt` and writes the
   derived multipliers into `tools/db_threat.txt` (multiplier = eff_cost_adjusted ÷ cost;
   rows with neither value stay fail-open 1.0) PLUS first-host overrides into
   `tools/db_hosts.txt` (emitted where first_host intent differs from the native
   gates; native gates are computed with min_host stripped, so re-runs are
   idempotent). The `scale_prio` column is mirrored into `tools/db_scale_prio.txt`
   the same way (pure CSV parsing — no lupa needed; invalid values warn + skip
   the row; empty/missing = auto-derive, no row). **The lupa venv python is required** (real-gate computation);
   recreate it with `python3 -m venv /tmp/opencode/luachk && /tmp/opencode/luachk/bin/pip install lupa` if gone.
   The run prints every override (native → intent) plus warnings: tagged lvl≥5
   rows curated below host 5 are INEFFECTIVE (v4.1 stays absolute), untagged
   rows curated below host 5 rely on the post-spawn backstop.
3. `/tmp/opencode/luachk/bin/python3 tools/csv_to_threat.py --check-gates` — reports
   where your `first_host` intent still differs from CURRENT production (after
   overrides; remaining diffs = hard-rule refusals).
4. Owner-triggered: `python3 tools/build_creature_db.py` regenerates CreatureDB.lua
   (applies threat + min_host + scale-prio + blocklist + passives, warns on unmatched names),
   then rebuild the pak (`tools/pack_mod.sh mods/chaos-reinforcements --variant core --out build/paks`)
   and playtest (`tools/pak-switch.sh core`). `tools/sim_threat.py` +
   `tools/sim_wild_budget.py` + `tools/sim_hp_gates.py` cover the math and gates.

Fail-open reminder: entries with no multiplier stay 1.0 at every band — neutral,
never cheap. Band overlays (<lvl5/<lvl8) stay budget-side on top of threat.
