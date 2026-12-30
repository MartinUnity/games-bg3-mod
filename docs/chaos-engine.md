# Chaos engine — state and internals

Moved verbatim from AGENTS.md on 2026-12-30 (branch docs/agents-trim), with one fix:
the original current-version line said v4.0 and was stale (v4.7 is current) — version
now lives in meta.lsx Version64 / the latest git tag; per-version history in
git log --grep=v. The stale line is corrected in place below.

---


SE Lua mod `mods/chaos-reinforcements/` (pak, Script Extender v33): combat
reinforcements + wild ambushes + CHAOST team composer; current version = see
`meta.lsx` Version64 / the latest git tag (this line said "v4.0" when moved from
AGENTS.md on 2026-12-30 — stale; v4.7 was current then)
(class-build roster: 178 entries × 11 donors = **1958 templates — `!chaos_root` expects
1958**; rolled spell kits + registry gates). Engine internals live in the code
(`Server/{Common,Rounds,CreatureDB,Equip,Chaos}.lua`, loaded in that order) — not documented here.
⚠️ Anything round-gated (wave arrival round, long-fight escalation) runs off `Rounds.lua`'s
combat clock. The engine's `CombatRoundStarted(CombatGuid, Round)` (arity 2) **does fire**
(owner log 2026-12-06: `!chaos_rounds` → `round 1 (osiris, …)`) — the `TurnStarted`
estimate is insurance only; the raw engine value is printed (`[osiris raw N]`) to settle
0- vs 1-based numbering.
⚠️ The in-game options UI is vanilla stats, not code: a toggled passive (`Passive_CHAOS_Config`)
→ status `CHAOS_CONFIG_MENU` whose `UnlockSpell` boosts *are* the option buttons
(`Stats/Generated/Data/CHAOS_Config.txt`). A new option = a shout + one `UnlockSpell` there —
never `Osi.AddSpell` (that path is what the panel replaces; GOTCHAS §4).
⚠️ Live number tuning (`Server/Tune.lua`) hooks the ONE profile read point `diffProfile()`; knobs are
factors on the current difficulty. Two couplings: a raised `reinforce` is dead unless `chanceCap`
moves with it, and the ladder percentages only bend by re-publishing `P.escW1`/`P.escWN`
(GOTCHAS §4).
Console commands: `docs/console-commands.md` — its §1 at-a-glance table is the authority
(one row per live command; grep that table rather than enumerating them here).
Per-version history: `git log --grep=v3`. Open items: `docs/HANDOVER.md`.

