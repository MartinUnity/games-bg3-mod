#!/usr/bin/env python3
"""Regression sim for the crime-region spawn policy (owner 2027-01-01).

Loads the REAL Common.lua and Chaos.lua through the sim_hp_gates stub world:
  * a confirmed (non-empty) host crime region blocks automatic wild/nemesis
    location-gate mode and reinforcement waves;
  * reinforcement waves also inspect every possible enemy anchor, including
    the host fallback when discovery has no enemies;
  * nil/empty/throwing crime-region reads are not treated as confirmed crime
    regions and never throw out of the gate;
  * explicit console force routes remain able to spawn for controlled tests.

The Chaos.lua checks call the real local reinforce() via a test-only appended
export.  The spawn fixture makes a successful wave observable without requiring
the game's creature database; the production gate is still the code under test.

Usage: /tmp/opencode/luachk/bin/python tools/sim_crime_gate.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_hp_gates as H

H.boot()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(
    ROOT, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
    "ScriptExtender", "Lua", "Server")


def set_reads(reads):
    """Install per-GUID crime reads: string, NIL, EMPTY, or THROW."""
    H.LUA.execute("CRIME_READS = {}")
    for guid, value in reads.items():
        H.g().CRIME_READS[guid] = value
    H.LUA.execute(r'''
        Osi.CharacterGetCrimeRegion = function (guid)
            local value = CRIME_READS[guid]
            if value == "THROW" then error("crime read failed") end
            if value == "NIL" then return nil end
            if value == "BOOL" then return true, nil end
            if value == nil or value == "EMPTY" then return "" end
            return value
        end
    ''')


def crime_gate(host='"host-guid"', anchors="{}"):
    if H.lua("type(ChaosCrimeRegionGate)") != "function":
        return "missing"
    return H.lua(
        f"(function() local ok, reason = ChaosCrimeRegionGate({host}, {anchors}); "
        f"return tostring(ok) .. '|' .. tostring(reason) end)()")


def location_gate(level="WLD_Main_A", any_crime=True):
    opts = "{ anyCrime = true }" if any_crime else "nil"
    return H.lua(
        f"(function() local ok, reason, region, crime = "
        f"ChaosLocationGate('host-guid', '{level}', {opts}); "
        f"return tostring(ok) .. '|' .. tostring(reason) .. '|' .. "
        f"tostring(region) .. '|' .. tostring(crime) end)()")


# --- shared crime-region reader/gate ------------------------------------------------
H.check("crime-region gate exists in Common.lua",
        H.lua("type(ChaosCrimeRegionGate)") == "function",
        H.lua("type(ChaosCrimeRegionGate)"))

set_reads({"host-guid": "SCL_Main_A_HAV", "enemy-1": ""})
r = crime_gate(anchors="{ 'enemy-1' }")
H.check("confirmed host crime region blocks",
        r.startswith("false|host crime region SCL_Main_A_HAV"), r)

set_reads({"host-guid": "", "enemy-1": "", "enemy-2": "SCL_Main_A_HAV"})
r = crime_gate(anchors="{ 'enemy-1', 'enemy-2' }")
H.check("a crime-region enemy anchor blocks the whole wave",
        r.startswith("false|spawn anchor enemy-2 crime region SCL_Main_A_HAV"), r)

set_reads({"host-guid": "", "enemy-1": "", "enemy-2": ""})
r = crime_gate(anchors="{ 'enemy-1', 'enemy-2' }")
H.check("clear host and anchors allow",
        r == "true|", r)

set_reads({"host-guid": "SCL_Main_A_HAV"})
r = crime_gate(anchors="{ 'host-guid' }")
H.check("host fallback anchor cannot bypass the host check",
        r.startswith("false|host crime region SCL_Main_A_HAV"), r)

for value in ("NIL", "EMPTY", "THROW", "BOOL"):
    set_reads({"host-guid": value, "enemy-1": value})
    r = crime_gate(anchors="{ 'enemy-1' }")
    H.check(f"unconfirmed crime read {value} does not throw or invent a block",
            r == "true|", r)

r = crime_gate(host="nil")
H.check("missing host is refused without an Osiris call",
        r == "false|no host character", r)
r = crime_gate(host='""')
H.check("empty host is refused without an Osiris call",
        r == "false|no host character", r)

# --- optional any-crime mode on the existing host location gate ---------------------
# The two-argument form retains the old safe-pattern behavior for callers that
# have not opted into the new automatic-spawn policy.
set_reads({"host-guid": "WLD_Main_A_GOB"})
H.LUA.execute('Osi.GetRegion = function () return "WLD_Main_A" end')
r = location_gate()
H.check("automatic location mode blocks an arbitrary crime region",
        r.startswith("false|crime region WLD_Main_A_GOB|"), r)
r = location_gate(any_crime=False)
H.check("legacy two-argument location behavior is preserved",
        r.startswith("true||"), r)

set_reads({"host-guid": "SCL_Main_A_HAV"})
r = location_gate(level="SCL_Main_A")
H.check("TEMP SCL discovery level still receives the crime block",
        r.startswith("false|crime region SCL_Main_A_HAV|"), r)

set_reads({"host-guid": "NIL"})
r = location_gate()
H.check("nil crime read remains non-throwing in automatic mode",
        r.startswith("true||"), r)

# --- wiring of the two automatic host-gated channels --------------------------------
wild_src = open(os.path.join(SERVER, "Wild.lua"), encoding="utf-8").read()
nem_src = open(os.path.join(SERVER, "Nemesis.lua"), encoding="utf-8").read()
for name, src in (("Wild.lua", wild_src), ("Nemesis.lua", nem_src)):
    H.check(f"{name} automatic location gate opts into any-crime blocking",
            re.search(r"ChaosLocationGate\(host, currentLevel,\s*"
                      r"\{\s*anyCrime\s*=\s*true\s*\}\)", src) is not None)

# --- real Chaos.lua reinforcement integration ---------------------------------------
# Reboot Common so the fixture does not inherit the location-gate stubs above.
H.boot()
H.LUA.execute(r'''
    SPAWN_CALLS = {}
    CRIME_READS = {}
    SIM.players = {}
    SIM.levels = { ["host-guid"] = 5 }
    Osi.DB_Players = { Get = function () return {} end }
    Osi.DB_Is_InCombat = { Get = function () return {} end }
    Osi.GetHostCharacter = function () return "host-guid" end
    Osi.GetLevel = function (guid)
        return SIM.levels[guid] or 1
    end
    Osi.CreateAtObject = function (tpl, anchor)
        local n = #SPAWN_CALLS + 1
        SPAWN_CALLS[n] = { tpl = tpl, anchor = anchor }
        SIM.levels["created-" .. n] = 1
        return "created-" .. n
    end
    Osi.SetFaction = function () return true end
    Osi.SetHostileAndEnterCombat = function () return true end
    Osi.IsTagged = function () return 0 end
    Osi.SetTag = function () return 1 end
    Osi.GetRace = function () return "Wolf" end
    Osi.GetFaction = function () return "Evil" end
    Osi.IsCharacter = function () return 1 end

    function diffProfile()
        return { label = "test", maxSpawns = 3, budgetMul = 1,
                 extraDice = 0, ceiling = 0, chaosType = 0, leader = 0,
                 cooldownBudget = 0, ramp = 0, minRound = 2, diffMul = 1 }
    end
    function levelBudgetFactor() return 1 end
    function effective_cost(entry) return entry.cost or 1 end
    function scaleCostFactor() return 1 end
    function gatedPool()
        return { { id = "TestMob", hp = 10, cost = 1, lvl = 1 } }
    end
    function pickFrom() return { id = "TestMob", hp = 10, cost = 1, lvl = 1 } end
    function EquipResetPending() end
    function JoinToast() return "test toast" end
    function Announce() end
    function markSpawned() end
    function tagAsOurs() end
    function applyHonourBoost() end
    function applyHumanoidHpGuard() end
    function applyLevelScale() end
    function EquipMob() end
    function FlavorNameFix() end
    function ScheduleOverlevelDelete() end
    CHAOS_TEAMS = nil
''')

chaos_path = os.path.join(SERVER, "Chaos.lua")
chaos_src = open(chaos_path, encoding="utf-8").read()
chaos_src += "\nreturn { reinforce = reinforce, deliverWave = deliverWave }\n"
try:
    chaos_mod = H.LOAD(chaos_src, "Chaos.lua")()
    H.g().CHAOS_MOD = chaos_mod
    H.check("real Chaos.lua loads for reinforcement gate sim", chaos_mod is not None)
except Exception as exc:  # keep the remaining checks readable on a broken fixture
    H.check("real Chaos.lua loads for reinforcement gate sim", False, str(exc))
    chaos_mod = None


def reinforce(enemies="{}", opts="{}", host="host-guid"):
    if chaos_mod is None:
        return "missing", 0
    H.LUA.execute("SPAWN_CALLS = {}")
    result = H.lua(
        f"(function() local ok, n = pcall(function() "
        f"return CHAOS_MOD.reinforce('{host}', {enemies}, 'combat', 0, {opts}) end); "
        f"return tostring(ok) .. '|' .. tostring(n) end)()")
    return result, H.lua("#SPAWN_CALLS")


def set_crime(reads):
    H.LUA.execute("CRIME_READS = {}")
    for guid, value in reads.items():
        H.g().CRIME_READS[guid] = value


# The same per-GUID reader used by the helper tests is installed after reboot.
H.LUA.execute(r'''
    Osi.CharacterGetCrimeRegion = function (guid)
        local value = CRIME_READS[guid]
        if value == "THROW" then error("crime read failed") end
        if value == "NIL" then return nil end
        if value == "BOOL" then return true, nil end
        if value == nil or value == "EMPTY" then return "" end
        return value
    end
''')

if chaos_mod is not None:
    set_crime({"host-guid": "SCL_Main_A_HAV", "enemy-1": ""})
    result, spawns = reinforce(enemies="{ { guid = 'enemy-1', type = 'Beast' } }")
    H.check("automatic reinforcement blocks on host crime region",
            result == "true|0" and spawns == 0, f"{result}, spawns={spawns}")

    set_crime({"host-guid": "", "enemy-1": "", "enemy-2": "SCL_Main_A_HAV"})
    result, spawns = reinforce(
        enemies="{ { guid = 'enemy-1', type = 'Beast' }, "
                "{ guid = 'enemy-2', type = 'Beast' } }")
    H.check("automatic reinforcement blocks on any enemy anchor",
            result == "true|0" and spawns == 0, f"{result}, spawns={spawns}")

    set_crime({"host-guid": "", "enemy-1": ""})
    result, spawns = reinforce(enemies="{ { guid = 'enemy-1', type = 'Beast' } }")
    H.check("clear reinforcement still spawns (control)",
            result.startswith("true|") and not result.startswith("true|0")
            and spawns > 0, f"{result}, spawns={spawns}")

    set_crime({"host-guid": "SCL_Main_A_HAV"})
    result, spawns = reinforce()
    H.check("empty enemy discovery uses the guarded host fallback",
            result == "true|0" and spawns == 0, f"{result}, spawns={spawns}")

    set_crime({"host-guid": "SCL_Main_A_HAV", "enemy-1": ""})
    result, spawns = reinforce(
        enemies="{ { guid = 'enemy-1', type = 'Beast' } }",
        opts="{ force = true }")
    H.check("explicit forced reinforcement remains a test route",
            result.startswith("true|") and not result.startswith("true|0")
            and spawns > 0, f"{result}, spawns={spawns}")

    for value in ("NIL", "THROW", "BOOL"):
        set_crime({"host-guid": value, "enemy-1": value})
        result, spawns = reinforce(
            enemies="{ { guid = 'enemy-1', type = 'Beast' } }")
        H.check(f"reinforcement survives unconfirmed read {value}",
                result.startswith("true|") and spawns > 0,
                f"{result}, spawns={spawns}")

# Console force must be marked all the way through deliverWave -> reinforce.
H.check("console forced wave is marked as a force route",
        "deliverWave(nil, { kind = \"wave\", force = true })" in chaos_src)
H.check("deliverWave preserves the force flag for reinforce",
        re.search(r"reinforce\(host, enemies, combatId, 0,\s*"
                  r"\{[^}]*force\s*=\s*opts\.force", chaos_src, re.S) is not None)

failed = [r for r in H.results if not r[1]]
print(f"\ncrime gate: {len(H.results) - len(failed)}/{len(H.results)} checks passed")
if failed:
    print("FAILED:", [f[0] for f in failed])
sys.exit(1 if failed else 0)
