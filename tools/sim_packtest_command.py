#!/usr/bin/env python3
"""Regression sim for !chaos_packtest, including PACK=none direct-root inspection.

Loads the REAL Common.lua and Chaos.lua through the sim_hp_gates stub world.
PACK=none must spawn the exact requested root without calling EquipmentSetLoaded or
Osi.CharacterGiveEquipmentSet; default and explicit-pack behavior must remain unchanged.
The direct-root route is deliberately not represented as natural-roll/EquipMob proof.

Usage: /tmp/opencode/luachk/bin/python tools/sim_packtest_command.py
Mutation override: CHAOS_LUA_PATH=/path/to/old/Chaos.lua (expected to fail the NONE checks).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_hp_gates as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(
    ROOT, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
    "ScriptExtender", "Lua", "Server")
H.TARGET = os.path.join(SERVER, "Common.lua")
CHAOS_PATH = os.environ.get("CHAOS_LUA_PATH", os.path.join(SERVER, "Chaos.lua"))
FULL_ID = "CHAOST_druid_shifter_L11_halfling_m_d74818c9-93e4-5360-9eef-fca52516630c"
RACE_ID = "CHAOST_fighter_brute_L4_dwarf_f_00000000-0000-0000-0000-000000000000"

H.boot()
H.LUA.execute(r'''
    PACKTEST_CALLS = { spawns = {}, gives = {}, witness = {} }
    PACKTEST_FAIL_CREATE = false
    CHAOS_DB = {}
    CHAOS_DRESSED = nil
    CHAOS_TEAMS = { fighter_brute = { [4] = {
        "CHAOST_fighter_brute_L4_dwarf_f_00000000-0000-0000-0000-000000000000"
    } } }
    SIM.players = {}
    SIM.levels = { ["host-guid"] = 7 }
    Osi.DB_Players = { Get = function () return {} end }
    Osi.DB_Is_InCombat = { Get = function () return {} end }
    Osi.GetHostCharacter = function () return "host-guid" end
    Osi.CreateAtObject = function (id, host)
        if PACKTEST_FAIL_CREATE then return nil end
        local n = #PACKTEST_CALLS.spawns + 1
        PACKTEST_CALLS.spawns[n] = { id = id, host = host }
        return "created-" .. n
    end
    Osi.GetRace = function () return "Halfling" end
    Osi.GetDefaultEquipmentSet = function () return "TEMPLATE_DEFAULT" end
    Osi.CharacterGiveEquipmentSet = function (guid, pack)
        local n = #PACKTEST_CALLS.gives + 1
        PACKTEST_CALLS.gives[n] = { guid = guid, pack = pack }
        return nil
    end
    function EquipmentSetLoaded(pack)
        local n = #PACKTEST_CALLS.witness + 1
        PACKTEST_CALLS.witness[n] = pack
        return true
    end
    function DumpEquipmentSets() end
    function diffProfile()
        return { label = "test", maxSpawns = 3, budgetMul = 1,
                 extraDice = 0, ceiling = 0, chaosType = 0, leader = 0,
                 cooldownBudget = 0, ramp = 0, minRound = 2, diffMul = 1 }
    end
    function levelBudgetFactor() return 1 end
    function effective_cost(entry) return entry.cost or 1 end
    function scaleCostFactor() return 1 end
    function gatedPool() return { { id = "TestMob", hp = 10, cost = 1, lvl = 1 } } end
    function pickFrom() return { id = "TestMob", hp = 10, cost = 1, lvl = 1 } end
    function EquipResetPending() end
    function JoinToast() return "test toast" end
    function Announce() end
    function markSpawned() end
    function tagAsOurs() end
    function applyHonourBoost() end
    function applyHumanoidHpGuard() end
    function applyLevelScale() end
    function applyShadowCurseGuard() end
    function EquipMob() end
    function FlavorNameFix() end
    function ScheduleOverlevelDelete() end
    function resetPacktestCalls()
        PACKTEST_CALLS = { spawns = {}, gives = {}, witness = {} }
        PACKTEST_FAIL_CREATE = false
    end
''')

chaos_src = open(CHAOS_PATH, encoding="utf-8").read()
try:
    chaos_fn = H.LOAD(chaos_src, "Chaos.lua")
    H.check("real Chaos.lua parses for packtest command sim", chaos_fn is not None)
    if chaos_fn is not None:
        chaos_fn()
        H.check("real Chaos.lua loads for packtest command sim", True)
except Exception as exc:
    H.check("real Chaos.lua loads for packtest command sim", False, str(exc))

H.check("chaos_packtest command registered", H.lua("type(rec.commands.chaos_packtest)") == "function",
        H.lua("type(rec.commands.chaos_packtest)"))


def q(value):
    return "nil" if value is None else json.dumps(value)


def run(pack, target):
    H.LUA.execute("resetPacktestCalls()")
    H.LUA.execute(
        f"rec.commands.chaos_packtest('chaos_packtest', {q(pack)}, {q(target)})")
    return {
        "spawns": H.lua("#PACKTEST_CALLS.spawns"),
        "gives": H.lua("#PACKTEST_CALLS.gives"),
        "witness": H.lua("#PACKTEST_CALLS.witness"),
        "spawn_id": H.lua("PACKTEST_CALLS.spawns[1] and PACKTEST_CALLS.spawns[1].id or ''"),
        "give_pack": H.lua("PACKTEST_CALLS.gives[1] and PACKTEST_CALLS.gives[1].pack or ''"),
        "log": H.logtext(),
    }


r = run("none", FULL_ID)
H.check("NONE spawns the exact full production root", r["spawns"] == 1 and r["spawn_id"] == FULL_ID, r)
H.check("NONE makes zero equipment-give calls", r["gives"] == 0, r)
H.check("NONE makes zero equipment-stats witness calls", r["witness"] == 0, r)
H.check("NONE log states direct-template / no-EquipMob limit",
        "direct template render only; no equipment pack and no production EquipMob" in r["log"]
        and "GiveEquipmentSet skipped (NONE)" in r["log"], r["log"][-1200:])

r = run("NoNe", FULL_ID)
H.check("NONE is case-insensitive and still gives nothing",
        r["spawns"] == 1 and r["spawn_id"] == FULL_ID and r["gives"] == 0 and r["witness"] == 0, r)

r = run("none", "dwarf_f")
H.check("NONE also works with the existing race-token route",
        r["spawns"] == 1 and r["spawn_id"] == RACE_ID and r["gives"] == 0 and r["witness"] == 0, r)

r = run(None, None)
H.check("default pack and race token are preserved",
        r["spawns"] == 1 and r["spawn_id"] == RACE_ID
        and r["gives"] == 1 and r["give_pack"] == "EQP_Duergar_ScaleMail"
        and r["witness"] == 1, r)

r = run("EQP_Robe", FULL_ID)
H.check("explicit pack + full template id is preserved",
        r["spawns"] == 1 and r["spawn_id"] == FULL_ID
        and r["gives"] == 1 and r["give_pack"] == "EQP_Robe" and r["witness"] == 1, r)

r = run("none", "not-a-real-template")
H.check("unknown target still refuses without spawn or give",
        r["spawns"] == 0 and r["gives"] == 0 and "no creature in CHAOS_DB matches" in r["log"], r)

H.LUA.execute("resetPacktestCalls(); PACKTEST_FAIL_CREATE = true")
H.LUA.execute(f"rec.commands.chaos_packtest('chaos_packtest', 'none', {q(FULL_ID)})")
H.check("creation failure cannot fall through to an equipment give",
        H.lua("#PACKTEST_CALLS.gives") == 0 and H.lua("#PACKTEST_CALLS.witness") == 0)

failed = [name for name, ok, _ in H.results if not ok]
print(f"PACKTEST_SIM_DONE checks={len(H.results)} fail={len(failed)}")
for name in failed:
    print("FAILED:", name)
sys.exit(1 if failed else 0)
