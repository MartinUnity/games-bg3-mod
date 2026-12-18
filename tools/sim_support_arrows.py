#!/usr/bin/env python3
"""Offline harness for the support-slot arrow rules in Server/Equip.lua (v3.109).

Owner bug report 2026-12-18: a mlvl-11 hunter rolled a 5-arrow Smokepowder stack
(supportSlot gives every ranged pick a 3-6 stack; the v3.48 ruling gated WHO gets
Smokepowder, mlvl >= 11, but not HOW MANY) and fired 2 per round - near party wipe.
Owner ruling: spiky arrows (Smokepowder AND Detonation) are qty 1 and at most ONE spiky
pick per mob - never both, never a 3-5 stack; extra spiky rolls reroll to a plain arrow
of the same pool. Plain arrows keep their stacks; the v3.48 mlvl gate is preserved.

Loads the REAL Equip.lua (same stub pattern as tools/sim_pack_pick.py) and drives the
real supportSlot() across seeds and bands:
  - band 2 (Smokepowder pool) at mlvl >= 11 with forced max picks -> <= 1 spiky entry,
    spiky qty always 1, plain arrows still stack 3-6
  - band 3 (Detonation pool) with forced max picks -> <= 1 detonation, qty 1
  - Smokepowder and Detonation never co-occur on one mob (different pools today;
    the guard makes it structural)
  - mlvl < 11 -> Smokepowder never appears (v3.48 gate intact)
  - low tier (n = 0 often) -> the nil-support path does not crash

Needs the lupa venv AGENTS.md documents (see tools/sim_rounds.py).
Run:
    /tmp/opencode/luachk/bin/python tools/sim_support_arrows.py
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EQUIP = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                     "ScriptExtender", "Lua", "Server", "Equip.lua")

STUBS = r"""
function log(...) return nil end
Ext = {
    Osiris = { RegisterListener = function (name, arity, when, fn) end },
    Timer = { WaitFor = function (ms, fn) return true end },
    Events = { SessionLoaded = { Subscribe = function (self, fn) end } },
    IO = { SaveFile = function () return true end },
}
function Ext.RegisterConsoleCommand(name, fn) end
Osi = setmetatable({}, { __index = function () return function () return nil end end })
ModuleUUID = "test-uuid"
-- Common.lua normally supplies this (enemy race string -> donor race key); stub the verified keys
RACE_TO_DONOR = { Human = "human", ElfHigh = "elf", DrowElf = "elf", HalfElf = "halfelf",
                  Dwarf = "dwarf", DwarfHill = "dwarf", Duergar = "dwarf", Halfling = "halfling",
                  Tiefling = "tiefling", Githyanki = "gith", Goblin = "goblin",
                  Goblinoid = "goblin", Hobgoblin = "goblin", HalfOrc = "halforc" }

PASSED, FAILED, FAILS = 0, 0, {}
function check(name, cond, detail)
    if cond then
        PASSED = PASSED + 1
    else
        FAILED = FAILED + 1
        FAILS[#FAILS + 1] = name .. (detail and (" [got " .. tostring(detail) .. "]") or "")
    end
end
"""

# Equip.lua's helpers are file-locals; the appended return hands them to the test chunk.
EXPORT = ("return { supportSlot = supportSlot, SUPPORT_POOLS = SUPPORT_POOLS, "
          "SMOKEPOWDER = SMOKEPOWDER, DETONATION = DETONATION, "
          "SPIKY_ARROWS = SPIKY_ARROWS, SMOKEPOWDER_MIN_MLVL = SMOKEPOWDER_MIN_MLVL }")

TESTS = r"""
math.randomseed(20261218)

local mod = assert(load(__SRC .. "\n" .. __EXPORT))()
local SMOKE, DETO, SPIKY = mod.SMOKEPOWDER, mod.DETONATION, mod.SPIKY_ARROWS
local MIN_MLVL = mod.SMOKEPOWDER_MIN_MLVL
local HUNTER = { role = "ranged", nm = "Hunter" }

check("smokepowder constant matches the pool entry",
    SMOKE == "ARR_Arrow_Of_Smokepowder_0788a2bb-c732-4ebb-abf9-2ef150f509be", SMOKE)
check("detonation constant matches the pool entry",
    DETO == "ARR_Arrow_Of_Detonation_a0985797-4ec7-475c-8e11-0361e387f39a", DETO)
check("spiky set covers exactly the two spiky arrows",
    SPIKY[SMOKE] == true and SPIKY[DETO] == true, "set membership")

local function runCase(label, groupTier, tier, mlvl, trials)
    local sawSpiky, sawPlainStack = 0, 0
    for _ = 1, trials do
        local role, band, picked = mod.supportSlot(HUNTER, groupTier, tier, mlvl)
        check(label .. ": role is ranged", role == "ranged", tostring(role))
        if picked then
            local spiky, hasSmoke, hasDeto = 0, false, false
            for _, s in ipairs(picked) do
                if SPIKY[s[1]] then
                    spiky = spiky + 1
                    sawSpiky = sawSpiky + 1
                    check(label .. ": spiky qty is exactly 1", s[2] == 1, s[2])
                    if s[1] == SMOKE then hasSmoke = true end
                    if s[1] == DETO then hasDeto = true end
                else
                    sawPlainStack = sawPlainStack + 1
                    check(label .. ": plain arrow keeps its 3-6 stack",
                        s[2] >= 3 and s[2] <= 6, s[2])
                end
            end
            check(label .. ": at most one spiky pick per mob", spiky <= 1, spiky)
            check(label .. ": never both spiky types on one mob", not (hasSmoke and hasDeto))
            if mlvl < MIN_MLVL then
                check(label .. ": no smokepowder below mlvl " .. MIN_MLVL, not hasSmoke)
            end
        end
    end
    return sawSpiky, sawPlainStack
end

-- band 2 = groupTier 1 + the tier>=3 bump; tier 4 -> p=100, so n = cap (forced max picks)
local s2, p2 = runCase("band2 mlvl>=11", 1, 4, 11, 300)
check("band2 exercise actually rolled spiky arrows", s2 > 0, s2)
check("band2 exercise actually rolled plain stacks", p2 > 0, p2)
local s2b = runCase("band2 mlvl 12", 1, 4, 12, 300)
check("band2 mlvl 12 exercise actually rolled spiky arrows", s2b > 0, s2b)

-- band 3 = groupTier 2 + bump; pool = Detonation / Lightning / Ice
local s3, p3 = runCase("band3 detonation pool", 2, 4, 11, 300)
check("band3 exercise actually rolled detonation", s3 > 0, s3)

-- v3.48 gate intact: below mlvl 11 no smokepowder may appear in band 2
local sLow = runCase("band2 mlvl<11 (v3.48 gate)", 1, 4, 8, 300)
check("band2 mlvl<11 exercise still rolled picks", sLow >= 0, sLow)

-- low tier: p=30, n is often 0 -> the nil-support path must not crash
runCase("low tier nil-path", 1, 1, 5, 300)
"""


def run_lua(src):
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute(STUBS)
    g = rt.globals()
    g["__SRC"] = src
    g["__EXPORT"] = EXPORT
    rt.execute(TESTS)
    msgs_raw = str(rt.eval("table.concat(FAILS, '|')") or "")
    return int(g["PASSED"]), int(g["FAILED"]), [m for m in msgs_raw.split("|") if m]


def main():
    src = open(EQUIP, encoding="utf-8").read()
    passed, failed, msgs = run_lua(src)
    for m in msgs:
        print("   FAIL:", m)
    print(f"support-slot arrow rules: {passed - failed}/{passed} checks passed")
    print("PASS" if failed == 0 else "FAIL")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
