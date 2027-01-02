#!/usr/bin/env python3
"""Offline check of the v4.5 P1 #3 step 2 wild-budget composer (owner 2026-12-28).

Drives the REAL Server/Wild.lua spawnWildGroup() (plus real Common.lua) against a
stubbed Ext/Osi world - sim_wild_monitor covers monitor() only, the group composer
had NO harness before this. Wild.lua locals are rewritten to globals (same
instrumentation technique as sim_wild_monitor) so the sim can inject pools, force
type/tier and record spawns; spawnWildMob/findGroupSpot/persistGroups/Announce/
FlavorLeaderCommon/log are replaced with recorders AFTER load.

Checks (baseline difficulty profile, deterministic clamp(math.random) stub):
  - emergent group size from budget spending (no head-count roll), incl. the
    nothing-fits-budget stop and the 12-member cap
  - threat multiplier changes what the same budget buys (owlbear 2.5x)
  - v4.4/v4.7 band overlay applies to wild too (base 4/6/8 -> x0.75/x1.0/x1.0)
  - tier budget multipliers 1.0/1.5/2.0 + boss/leader roles on the first spawns
  - neutral travelers (pr-only pool, no faction) vs evil packs
  - solo-party floor: budget clamps to 1 so a small group still spawns
  - team mode: slot count derives from budget (flat WILD_TEAM_COST), too-small
    budget falls back to pool mode
  - spawn-failure guard (3 fails -> give up, no infinite loop)
  - pickFromPool unit checks (arbitrary arrays, effective-cost fallback)

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_wild_budget.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_hp_gates as H   # stubbed Ext/Osi world + LuaRuntime + boot() (loads Common.lua)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WILD = os.path.join(ROOT, "mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                          "ScriptExtender/Lua/Server/Wild.lua")

INSTRUMENT = [
    ("local function spawnWildGroup(host, base, opts)", "function spawnWildGroup(host, base, opts)"),
    ("local function spawnWildMob(entry, host, x, y, z, base, doEquip, faction, groupTier, isBoss, isLeader, force, onCrimeReject)",
     "function spawnWildMob(entry, host, x, y, z, base, doEquip, faction, groupTier, isBoss, isLeader, force, onCrimeReject)"),
    ("local function findGroupSpot(px, py, pz, host, opts)", "function findGroupSpot(px, py, pz, host, opts)"),
    ("local function persistGroups()", "function persistGroups()"),
    ("local currentLevel = \"\"", "currentLevel = \"\""),
    ("local groups = {}", "groups = {}"),
    ("local nextGroupId = 0", "nextGroupId = 0"),
    ("local WILD_FORCE = { roll = false, type = nil, tier = nil }",
     "WILD_FORCE = { roll = false, type = nil, tier = nil }"),
]

OVERRIDES = r"""
rec.spawns = {} rec.leaderCalls = {} rec.announcements = {} rec.loglines = {}
rec.spawnCounter = 0 rec.persistCalls = 0
rec.savedPersistGroups = persistGroups

findGroupSpot = function (px, py, pz, host, opts) return 110, 0, 210, 25 end
persistGroups = function () rec.persistCalls = rec.persistCalls + 1 end
Announce = function (text, ms) rec.announcements[#rec.announcements + 1] = text end
FlavorLeaderCommon = function (guid, isBoss)
    rec.leaderCalls[#rec.leaderCalls + 1] = { guid = guid, isBoss = isBoss }
    return "Villain"
end
spawnWildMob = function (entry, host, x, y, z, base, doEquip, faction, groupTier, isBoss, isLeader, force, onCrimeReject)
    rec.lastCrimeReject = onCrimeReject
    if entry.id:find("^FAIL") then return nil end
    rec.spawnCounter = rec.spawnCounter + 1
    local guid = "mob-" .. rec.spawnCounter
    rec.spawns[#rec.spawns + 1] = { guid = guid, id = entry.id, faction = faction,
        isBoss = isBoss, isLeader = isLeader, fixedLevel = entry.fixedLevel,
        tier = groupTier, doEquip = doEquip }
    return guid
end
Osi.GetPosition = function () return 100, 0, 200 end
log = function (...)
    local out = {}
    for i = 1, select("#", ...) do out[#out + 1] = tostring(select(i, ...)) end
    rec.loglines[#rec.loglines + 1] = table.concat(out, " ")
end

-- deterministic random: every math.random(a, b) returns clamp(simRandomPick, a, b)
simRandomPick = 50
math.random = function (a, b)
    local v = simRandomPick
    if b == nil then b = a; a = 1 end
    if v < a then v = a end
    if v > b then v = b end
    return v
end
function simPick(n) simRandomPick = n end
"""

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def lua(expr):
    return H.LUA.eval(expr)


def exec(code):
    H.LUA.execute(code)


def g():
    return H.LUA.globals()


def vals(t):
    return [t[i] for i in range(1, len(t) + 1)] if t is not None else []


def logs():
    return vals(g().rec.loglines)


def spawns():
    return vals(g().rec.spawns)


def leader_calls():
    return vals(g().rec.leaderCalls)


def set_party(levels):
    gg = g()
    gg.simPlayers(*[f"p{i + 1}" for i in range(len(levels))])
    for i, l in enumerate(levels):
        gg.simLevel(f"p{i + 1}", l)


def reset():
    exec("rec.spawns = {} rec.leaderCalls = {} rec.announcements = {} rec.loglines = {} "
         "rec.spawnCounter = 0 rec.persistCalls = 0 rec.lastCrimeReject = nil")
    exec("groups = {} nextGroupId = 0")
    exec("WILD_FORCE.roll = false WILD_FORCE.type = nil WILD_FORCE.tier = nil")
    exec("CHAOS_TEAMS = nil TEAM_SLOTS = nil BUILD_MIN = nil BUILD_LABEL = nil "
         "BUILD_PROFS = nil BUILD_WP = nil RACE_LABEL = nil TEAM_RACES = nil")
    exec("DEFAULT_TYPES = { 'Beast', 'Monstrosity', 'Humanoid', 'Undead', 'Fiend' }")
    exec("TEAM_FILL = { 'melee_dps', 'ranged', 'caster', 'healer', 'wildcard' }")
    exec("currentLevel = 'WLD_Test_A'")
    exec("simPick(50)")
    set_party([])


def run_group(base):
    return lua(f"spawnWildGroup('host-guid', {base})")


def main():
    H.boot()
    src = open(WILD, encoding="utf-8").read()
    for old, new in INSTRUMENT:
        assert old in src, "instrumentation anchor missing: " + old
        src = src.replace(old, new, 1)
    fn = H.LOAD(src, "Wild.lua")
    assert fn is not None, "Wild.lua does not parse"
    fn()
    H.LUA.execute(OVERRIDES)

    # baseline difficulty profile (budgetMul 1.0, tier1 80 / tier2 98)
    g().simHonour("empty")
    lua("ResetDifficultyProbe('sim')")
    g().simTick(20000)
    check("baseline difficulty profile", lua("difficultyTier()") == "baseline")
    check("spawnWildGroup exposed", lua("type(spawnWildGroup)") == "function")

    # ---- T1/T2: emergent spending + threat changes what the budget buys -------
    # base 8, party 4x8 -> total 32, roll 4 -> budget 32 (band 1.0, tier 1).
    # OBS042: non-humanoid spend is coupled (scaleCostFactor x1.25 at base 8);
    # pick-fitting stays uncoupled -> bounded overshoot of at most one mob.
    POOL_THREAT = ("{ Beast = {"
                   " { id = 'Wolf_1', hp = 11, cost = 1 },"
                   " { id = 'Harpy_1', hp = 30, cost = 3 },"
                   " { id = 'Owlbear_1', hp = 90, cost = 9, threat = 2.5 } } }")
    POOL_PLAIN = POOL_THREAT.replace(", threat = 2.5", "")

    reset()
    exec("CHAOS_DB = " + POOL_THREAT)
    exec("WILD_FORCE.type = 'Beast'")
    set_party([8, 8, 8, 8])
    check("T1 group spawns", run_group(8) is True)
    sp = spawns()
    check("T1 emergent size (coupled x1.25 at base 8): 1 owlbear (28.125) + 3 wolves = 4 members on budget 32",
          len(sp) == 4 and sp[0]["id"] == "Owlbear_1"
          and sum(1 for s in sp if s["id"] == "Wolf_1") == 3,
          f"n={len(sp)} ids={[s['id'] for s in sp]}")
    check("T1 stops when nothing fits the remaining budget",
          any("nothing fits budget" in l for l in logs()))

    reset()
    exec("CHAOS_DB = " + POOL_PLAIN)
    exec("WILD_FORCE.type = 'Beast'")
    set_party([8, 8, 8, 8])
    run_group(8)
    sp = spawns()
    # OBS042: fitting uncoupled (owlbear 9) but spend coupled (11.25) -> the third
    # owlbear fits the picker yet overshoots the budget (33.75 > 32): the bounded
    # one-mob overshoot, by design.
    check("T2 same budget without threat buys 3 owlbears (vs 1 with threat 2.5) - bounded overshoot",
          sum(1 for s in sp if s["id"] == "Owlbear_1") == 3,
          f"owlbears={sum(1 for s in sp if s['id'] == 'Owlbear_1')} n={len(sp)}")

    # ---- T3: band overlay + OBS042 cost coupling apply to wild ------------------
    POOL_HARPY = "{ Beast = { { id = 'Harpy_1', hp = 30, cost = 3 } } }"
    counts = {}
    for base, want in ((4, 4), (6, 6), (8, 8)):
        reset()
        exec("CHAOS_DB = " + POOL_HARPY)
        exec("WILD_FORCE.type = 'Beast'")
        set_party([base] * 4)
        run_group(base)
        counts[base] = len(spawns())
        check(f"T3 base {base}: band overlay + cost coupling -> {want} harpies", counts[base] == want,
              f"got {counts[base]}")
    check("T3 band monotonic 4 < 6 < 8", counts[4] < counts[6] < counts[8])

    # ---- T4: tier multipliers + boss/leader roles + cap -----------------------
    reset()
    exec("CHAOS_DB = " + POOL_HARPY)
    exec("WILD_FORCE.type = 'Beast' WILD_FORCE.tier = 1")
    set_party([8, 8, 8, 8])
    run_group(8)
    check("T4 tier 1 (x1.0, coupled): 8 members, no boss/leader",
          len(spawns()) == 8 and len(leader_calls()) == 0
          and all(not s["isBoss"] and not s["isLeader"] for s in spawns()))

    # ---- T5: OBS042 cost coupling applies to non-humanoids only ----------------
    reset()
    exec("CHAOS_DB = { Humanoid = { { id = 'Harpy_1', hp = 30, cost = 3 } } }")
    exec("WILD_FORCE.type = 'Humanoid'")
    set_party([8, 8, 8, 8])
    run_group(8)
    check("T5 coupling: humanoid wave at base 8 unaffected (10 members, factor 1)",
          len(spawns()) == 10, f"got {len(spawns())}")

    reset()
    exec("CHAOS_DB = " + POOL_HARPY)
    exec("WILD_FORCE.type = 'Beast' WILD_FORCE.tier = 2")
    set_party([8, 8, 8, 8])
    run_group(8)
    sp = spawns()
    check("T4 tier 2 (x1.5): cap 12, leader on the SECOND member (old slot 2)",
          len(sp) == 12 and not sp[0]["isLeader"] and sp[1]["isLeader"]
          and len(leader_calls()) == 1,
          f"n={len(sp)} leaders={len(leader_calls())}")

    reset()
    exec("CHAOS_DB = " + POOL_HARPY)
    exec("WILD_FORCE.type = 'Beast' WILD_FORCE.tier = 3")
    set_party([8, 8, 8, 8])
    run_group(8)
    sp = spawns()
    lc = leader_calls()
    check("T4 tier 3 (x2.0): cap 12, boss first + 2 leaders (old slots 1/2/3)",
          len(sp) == 12 and sp[0]["isBoss"] and sp[1]["isLeader"] and sp[2]["isLeader"]
          and not sp[3]["isBoss"] and not sp[3]["isLeader"],
          f"n={len(sp)}")
    check("T4 tier 3 leader calls: 1 boss + 2 leaders",
          len(lc) == 3 and lc[0]["isBoss"] is True
          and lc[1]["isBoss"] is False and lc[2]["isBoss"] is False)

    # ---- T5: neutral travelers vs evil packs ----------------------------------
    POOL_HUM = ("{ Humanoid = {"
                " { id = 'Human_Traveler_1', hp = 20, cost = 2, pr = true },"
                " { id = 'Human_Traveler_2', hp = 20, cost = 2, pr = true },"
                " { id = 'Bandit_1', hp = 20, cost = 2 } } }")
    reset()
    exec("CHAOS_DB = " + POOL_HUM)
    exec("DEFAULT_TYPES = { 'Humanoid' }")
    set_party([8, 8, 8, 8])
    exec("simPick(50)")   # neutral roll 50 <= WILD_EVIL_CHANCE 50
    run_group(8)
    sp = spawns()
    check("T5 neutral roll: pr-only travelers, no faction, cap 12",
          len(sp) == 12 and all(s["faction"] is None for s in sp)
          and all(s["id"].startswith("Human_Traveler") for s in sp),
          f"n={len(sp)}")

    reset()
    exec("CHAOS_DB = " + POOL_HUM)
    exec("DEFAULT_TYPES = { 'Humanoid' }")
    set_party([8, 8, 8, 8])
    exec("simPick(80)")   # neutral roll 80 > 50 -> evil pack (tier roll 80 <= 80 -> tier 1)
    run_group(8)
    sp = spawns()
    check("T5 evil roll: faction set, full Humanoid pool",
          len(sp) == 12 and all(s["faction"] is not None for s in sp))

    # ---- T6: solo-party floor -------------------------------------------------
    reset()
    exec("CHAOS_DB = { Beast = { { id = 'Wolf_1', hp = 11, cost = 1 } } }")
    exec("WILD_FORCE.type = 'Beast'")
    set_party([1])
    run_group(1)
    check("T6 solo lvl1: budget floors to 1 -> one cheap mob still spawns",
          len(spawns()) == 1, f"n={len(spawns())}")

    reset()
    exec("CHAOS_DB = { Beast = { { id = 'Harpy_1', hp = 30, cost = 3 } } }")
    exec("WILD_FORCE.type = 'Beast'")
    set_party([1])
    check("T6 solo lvl1 with only cost-3 mobs: nothing fits -> no group",
          run_group(1) is None and len(spawns()) == 0
          and any("FAILED" in l for l in logs()))

    # ---- T7/T8: team mode derives slots from budget ---------------------------
    TEAM_STUBS = r"""
TEAM_SLOTS = { tank = {{build='fighter',w=1}}, melee_dps = {{build='fighter',w=1}},
               ranged = {{build='fighter',w=1}}, healer = {{build='fighter',w=1}} }
TEAM_FILL = { 'melee_dps' }
BUILD_MIN = {} BUILD_LABEL = { fighter = 'Fighter' }
BUILD_PROFS = { fighter = 'SimpleWeapons' } BUILD_WP = { fighter = 'table' }
RACE_LABEL = { human = 'Human' }
CHAOS_TEAMS = { fighter = {} }
for lvl = 1, 12 do CHAOS_TEAMS.fighter[lvl] = { 'CHAOST_Fighter_L' .. lvl .. '_human_m_a' } end
"""
    reset()
    exec("CHAOS_DB = { Humanoid = { { id = 'Bandit_1', hp = 20, cost = 2 } } }")
    H.LUA.execute(TEAM_STUBS)
    exec("WILD_FORCE.type = 'Humanoid'")
    set_party([8, 8, 8, 8])
    run_group(8)
    sp = spawns()
    check("T7 team mode: budget 32 / slot cost 7 -> 4 CHAOST slots",
          len(sp) == 4 and all(s["id"] == "CHAOST_Fighter_L10_human_m_a" for s in sp)
          and all(s["fixedLevel"] == 10 for s in sp),
          f"n={len(sp)} ids={[s['id'] for s in sp]}")
    check("T7 team log carries budget + flat slot spending",
          any("team mode" in l for l in logs())
          and any("budget 32" in l and "spent 28" in l for l in logs()),
          f"{logs()}")

    reset()
    exec("CHAOS_DB = { Humanoid = { { id = 'Bandit_1', hp = 20, cost = 2 } } }")
    H.LUA.execute(TEAM_STUBS)
    exec("WILD_FORCE.type = 'Humanoid'")
    set_party([8])   # total 8 -> budget 8 -> floor(8/7) = 1 slot < 2
    run_group(8)
    sp = spawns()
    check("T8 team budget too small -> pool mode (4 bandits on budget 8)",
          len(sp) == 4 and all(s["id"] == "Bandit_1" for s in sp)
          and any("pool mode" in l for l in logs()),
          f"n={len(sp)}")

    # ---- T9: spawn-failure guard ------------------------------------------------
    reset()
    exec("CHAOS_DB = { Beast = { { id = 'FAIL_1', hp = 11, cost = 1 } } }")
    exec("WILD_FORCE.type = 'Beast'")
    set_party([8, 8, 8, 8])
    check("T9 persistent spawn failure: gives up after 3, no infinite loop",
          run_group(8) is None and len(spawns()) == 0
          and any("giving up after 3 failed spawns" in l for l in logs()))

    # ---- T10: pickFromPool units -------------------------------------------------
    exec("simPick(1)")
    check("T10 pickFromPool: effective-cost fallback on an arbitrary array",
          lua("pickFromPool({{id='A',cost=2,threat=4},{id='B',cost=3}}, 5).id") == "B")
    check("T10 pickFromPool: nil/empty pool -> nil",
          lua("pickFromPool(nil, 5)") is None and lua("pickFromPool({}, 5)") is None)

    # ---- T11: delayed rejection of the last member untracks + persists -----------
    reset()
    exec("CHAOS_DB = { Beast = { { id = 'Wolf_1', hp = 11, cost = 1 } } }")
    exec("WILD_FORCE.type = 'Beast'")
    set_party([1])
    exec("persistGroups = rec.savedPersistGroups")
    exec("rec.ledgerWrites = {}")
    exec("LedgerWrite = function (var, entries, ...) "
         "rec.ledgerWrites[#rec.ledgerWrites + 1] = { var = var, entries = entries }; return 0 end")
    check("T11 setup spawns one tracked wild member",
          run_group(1) is True and lua("#groups") == 1 and len(spawns()) == 1,
          f"groups={lua('#groups')}, spawns={len(spawns())}")
    before_writes = lua("#rec.ledgerWrites")
    lua("rec.lastCrimeReject('mob-1')")
    check("T11 last-member crime rejection untracks the empty group",
          lua("#groups") == 0, lua("#groups"))
    check("T11 last-member rejection rewrites an empty group ledger",
          lua("#rec.ledgerWrites") == before_writes + 1
          and lua("#rec.ledgerWrites[#rec.ledgerWrites].entries") == 0,
          f"writes={lua('#rec.ledgerWrites')}, before={before_writes}")

    # ---- summary ------------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", [f[0] for f in failed])
        sys.exit(1)


if __name__ == "__main__":
    main()
