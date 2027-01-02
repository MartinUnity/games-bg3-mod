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
    -- A real, valid TriggerArea far from the default (0,0,0) test position keeps
    -- the real Common.lua geometry gate on the allow path. Tests can move it onto
    -- an anchor to prove the automatic block without replacing production code.
    local function crimeFixtureArea(cx, cz)
        return {
            Bounds = {
                Position = { cx, 0, cz }, BoundsMin = { -1, -1, -1 },
                BoundsMax = { 1, 1, 1 }, field_40 = { cx - 1, -1, cz - 1 },
                field_4C = { cx + 1, 1, cz + 1 },
            },
            Physics = { Extents = { 1, 1, 1 } }, RotationInv = { 0, 0, 0, 1 },
        }
    end
    CRIME_FIXTURE_HANDLE = {
        id = "safe-trigger", Uuid = { EntityUuid = "safe-trigger" },
        ServerCrimeRegionTrigger = { Region = "" },
        TriggerArea = crimeFixtureArea(1000, 1000),
    }
    function setCrimeFixtureCenter(cx, cz)
        CRIME_FIXTURE_HANDLE.TriggerArea = crimeFixtureArea(cx, cz)
    end
    CRIME_POSITION_MAP = {}
    CRIME_POSITION_SEQUENCE = {}
    function setCrimePosition(guid, x, y, z)
        CRIME_POSITION_MAP[guid] = { x, y, z }
    end
    function setCrimePositionSequence(guid, ...)
        local sequence = {}
        for i = 1, select('#', ...) do sequence[i] = select(i, ...) end
        CRIME_POSITION_SEQUENCE[guid] = sequence
    end
    Ext.Entity.GetAllEntitiesWithComponent = function (name)
        return { CRIME_FIXTURE_HANDLE }
    end
    Ext.Entity.HandleToUuid = function (handle) return handle.id end
    Osi.GetPosition = function (guid)
        local sequence = CRIME_POSITION_SEQUENCE[guid]
        if sequence and #sequence > 0 then
            local p = table.remove(sequence, 1)
            if p == "nil" then return nil end
            return p[1], p[2], p[3]
        end
        local p = CRIME_POSITION_MAP[guid]
        if p then return p[1], p[2], p[3] end
        return 0, 0, 0
    end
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
    function applyShadowCurseGuard() end
    function EquipMob() end
    function FlavorNameFix() end
    function ScheduleOverlevelDelete() end
    CHAOS_TEAMS = nil
''')

chaos_path = os.path.join(SERVER, "Chaos.lua")
chaos_src = open(chaos_path, encoding="utf-8").read()
chaos_src += "\nreturn { reinforce = reinforce, deliverWave = deliverWave, spawnCreature = spawnCreature }\n"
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

# --- real spawnCreature timing and geometry integration ------------------------------
if chaos_mod is not None:
    H.LUA.execute(r'''
        DELETE_CALLS = {}
        FORGET_CALLS = {}
        Osi.RequestDeleteTemporary = function (guid)
            DELETE_CALLS[#DELETE_CALLS + 1] = guid
        end
        ForgetSpawned = function (guid)
            FORGET_CALLS[#FORGET_CALLS + 1] = guid
        end
        function resetCrimeSpawnFixture()
            SPAWN_CALLS = {}
            DELETE_CALLS = {}
            FORGET_CALLS = {}
            CRIME_POSITION_MAP = { ["host-guid"] = { 0, 0, 0 } }
            CRIME_POSITION_SEQUENCE = {}
            rec.timers = {}
            SIM.dead = {}
            setCrimeFixtureCenter(1000, 1000)
        end
        function runLastCrimeTimer()
            local n = 0
            while #rec.timers > 0 and n < 12 do
                n = n + 1
                local t = table.remove(rec.timers, 1)
                local ok, err = pcall(t.fn)
                if not ok then return tostring(err) end
            end
            return n > 0 and "ok" or "no timer"
        end
    ''')

    def reset_spawn_fixture():
        H.LUA.execute("resetCrimeSpawnFixture()")

    def direct_spawn(force=False):
        flag = "true" if force else "false"
        return H.lua(
            "(function() local created = CHAOS_MOD.spawnCreature('host-guid', "
            "{ id = 'TestMob', hp = 10, cost = 1, lvl = 1 }, 1, nil, 5, "
            + flag + "); return tostring(created) end)()"
        )

    # A newly-created actor can briefly have no readable position. The immediate
    # placement check must not turn that transient read into a destructive rejection.
    reset_spawn_fixture()
    H.LUA.execute("setCrimePositionSequence('created-1', 'nil', { 10, 10, 10 })")
    created = direct_spawn()
    H.check("fresh actor with transient nil position is not deleted immediately",
            created == "created-1" and H.lua("#DELETE_CALLS") == 0,
            f"created={created}, deletes={H.lua('#DELETE_CALLS')}")
    H.LUA.execute("CRIME_POSITION_SEQUENCE['created-1'] = { { 10, 10, 10 } }")
    timer_result = H.lua("runLastCrimeTimer()")
    H.check("delayed safe final position keeps the fresh actor",
            timer_result == "ok" and H.lua("#DELETE_CALLS") == 0,
            f"timer={timer_result}, deletes={H.lua('#DELETE_CALLS')}")

    # The delayed check remains the final witness when the engine corrects a spawn
    # into a crime trigger after the requested anchor passed validation.
    reset_spawn_fixture()
    H.LUA.execute("setCrimePositionSequence('created-1', { 0, 0, 0 })")
    created = direct_spawn()
    H.check("automatic spawn reaches delayed final verification",
            created == "created-1" and H.lua("#rec.timers") == 1,
            f"created={created}, timers={H.lua('#rec.timers')}")
    H.LUA.execute("setCrimeFixtureCenter(0, 0)")
    timer_result = H.lua("runLastCrimeTimer()")
    H.check("confirmed final crime position deletes the temporary actor",
            timer_result == "ok" and H.lua("#DELETE_CALLS") == 1
            and H.lua("#FORGET_CALLS") == 1,
            f"timer={timer_result}, deletes={H.lua('#DELETE_CALLS')}, "
            f"forgot={H.lua('#FORGET_CALLS')}")

    # The explicit route remains a test escape hatch even with confirmed unsafe
    # geometry; it must not accidentally schedule a destructive automatic check.
    reset_spawn_fixture()
    H.LUA.execute("setCrimeFixtureCenter(0, 0)")
    created = direct_spawn(force=True)
    H.check("forced spawn bypasses confirmed unsafe geometry",
            created == "created-1" and H.lua("#DELETE_CALLS") == 0
            and H.lua("#rec.timers") == 0,
            f"created={created}, deletes={H.lua('#DELETE_CALLS')}, "
            f"timers={H.lua('#rec.timers')}")

    # Exercise the geometry gate through the real reinforce() path, not only the
    # standalone helper. The old character-scoped reads are clear; the fixture is
    # the sole unsafe signal and sits on the enemy anchor.
    reset_spawn_fixture()
    H.LUA.execute(r'''
        setCrimeFixtureCenter(0, 0)
        setCrimePosition('host-guid', 100, 100, 100)
        setCrimePosition('enemy-1', 0, 0, 0)
    ''')
    set_crime({"host-guid": "", "enemy-1": ""})
    result, spawns = reinforce(
        enemies="{ { guid = 'enemy-1', type = 'Beast' } }")
    H.check("automatic reinforcement refuses unsafe enemy geometry",
            result == "true|0" and spawns == 0,
            f"{result}, spawns={spawns}")
    result, spawns = reinforce(
        enemies="{ { guid = 'enemy-1', type = 'Beast' } }",
        opts="{ force = true }")
    H.check("forced reinforcement bypasses the same unsafe geometry",
            result.startswith("true|") and not result.startswith("true|0")
            and spawns > 0, f"{result}, spawns={spawns}")

    # The legacy character-read layer must not silently disappear either. Keep
    # geometry clear here so this specifically proves the missing-helper branch.
    reset_spawn_fixture()
    set_crime({"host-guid": "", "enemy-1": ""})
    H.LUA.execute("REAL_CRIME_REGION_GATE = ChaosCrimeRegionGate; ChaosCrimeRegionGate = nil")
    result, spawns = reinforce(
        enemies="{ { guid = 'enemy-1', type = 'Beast' } }")
    H.check("automatic reinforcement refuses a missing character-crime helper",
            result == "true|0" and spawns == 0,
            f"{result}, spawns={spawns}")
    result, spawns = reinforce(
        enemies="{ { guid = 'enemy-1', type = 'Beast' } }",
        opts="{ force = true }")
    H.check("forced reinforcement remains available without the helper",
            result.startswith("true|") and not result.startswith("true|0")
            and spawns > 0, f"{result}, spawns={spawns}")
    H.LUA.execute("ChaosCrimeRegionGate = REAL_CRIME_REGION_GATE")

failed = [r for r in H.results if not r[1]]
print(f"\ncrime gate: {len(H.results) - len(failed)}/{len(H.results)} checks passed")
if failed:
    print("FAILED:", [f[0] for f in failed])
sys.exit(1 if failed else 0)
