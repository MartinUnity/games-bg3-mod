#!/usr/bin/env python3
"""Offline harness for the scroll spell-level cap in Server/Equip.lua.

Owner bug report 2026-12-30 (beta tester): a lvl-5 fight dropped a "Scroll of
Sunbeam" - Sunbeam is a BG3 lvl-6 spell (needs a lvl-11 caster's slots). Owner
ruling: a caster's scrolls are capped by the HOLDER's max spell-slot level,
ROUNDUP(mlvl/2) capped at 6 (lvl2 spells from char lvl3, lvl3 from 5, lvl4
from 7, lvl5 from 9, lvl6 from 11). Casters vs non-casters were already
distinguished (supportRoleFor -> weaponRoleFor: only caster-role mobs draw from
the scroll pools); this sim pins that down too.

Loads the REAL Equip.lua (same stub pattern as tools/sim_support_arrows.py) and
drives the real supportSlot() across mlvl 1..12 at top group tier:
  - every granted scroll's spell level <= spec cap for the holder's mlvl
    (spec levels cross-checked 2026-12-30 against tools/spell_registry.py and
    docs/wiki-dumps - BG3 deviates from 5e: Fly is lvl 3, not 5)
  - the beta case: mlvl 5 top tier never drops Sunbeam, but still drops scrolls
  - low-mlvl casters in top-tier groups still GET scrolls (band clamp), not silence
  - mlvl 11 (cap 6) can roll Sunbeam again
  - nil mlvl fails closed to cap 1
  - non-caster roles (ranged arrows) are untouched

Needs the lupa venv AGENTS.md documents (see tools/sim_rounds.py).
Run:
    /tmp/opencode/luachk/bin/python tools/sim_scroll_levels.py [alt-Equip.lua]
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EQUIP = (sys.argv[1] if len(sys.argv) > 1 else
         os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                      "ScriptExtender", "Lua", "Server", "Equip.lua"))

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
# Pre-fix, maxScrollSpellLevel / SCROLL_SPELL_LEVEL do not exist as locals and resolve
# as nil globals - the load still succeeds so the behavioral checks fail cleanly.
EXPORT = ("return { supportSlot = supportSlot, SUPPORT_POOLS = SUPPORT_POOLS, "
          "maxScrollSpellLevel = maxScrollSpellLevel, "
          "SCROLL_SPELL_LEVEL = SCROLL_SPELL_LEVEL }")

TESTS = r"""
math.randomseed(20261230)

local mod = assert(load(__SRC .. "\n" .. __EXPORT))()
local POOLS = mod.SUPPORT_POOLS

-- INDEPENDENT SPEC (owner rule 2026-12-30): max scroll spell level = ROUNDUP(mlvl/2), cap 6
local function specCap(mlvl) return math.min(6, math.ceil((mlvl or 1) / 2)) end
-- INDEPENDENT SPEC: BG3 spell levels, cross-checked 2026-12-30 against
-- tools/spell_registry.py (vanilla pak census) and docs/wiki-dumps (bg3.wiki).
local LVL = {
    ["LOOT_SCROLL_MagicMissile_945cd4f0-991b-4663-b72e-790d49fee27e"] = 1,
    ["LOOT_SCROLL_BurningHands_bc00df72-3c98-4bf2-9650-28e08f79b57c"] = 1,
    ["LOOT_SCROLL_ChromaticOrb_c6aef37e-bc4d-46e7-a963-15b4cd8163bd"] = 1,
    ["LOOT_SCROLL_WitchBolt_e69f52a4-3d86-4f08-a9b4-c70ba4cc3070"] = 1,
    ["LOOT_SCROLL_Thunderwave_94caa680-50b8-46b1-b775-19150d783b2f"] = 1,
    ["LOOT_SCROLL_Web_2eedb4ac-47fa-4039-9684-8b4bb0923a26"] = 2,
    ["LOOT_SCROLL_Shatter_2ad118cb-b11f-45ca-a206-7575bbbaccc6"] = 2,
    ["LOOT_SCROLL_Fireball_79d2bb95-53fc-4e41-a004-5e1b83db8de7"] = 3,
    ["LOOT_SCROLL_Fly_1df15994-c860-4930-beed-3135b74025fa"] = 3,   -- BG3 lvl 3, NOT 5e's 5
    ["LOOT_SCROLL_Confusion_7634cc33-d16b-4640-ba7c-8c6a26653591"] = 4,
    ["LOOT_SCROLL_WallOfFire_0f3c7369-d0bd-4b97-960d-1407f4c8eebf"] = 4,
    ["LOOT_SCROLL_Cloudkill_0e793d2d-1cd7-4b90-a71b-821423e50969"] = 5,
    ["LOOT_SCROLL_ChainLightning_13105f7d-55fa-4292-abfe-b9d80054b48e"] = 6,
    ["LOOT_SCROLL_Sunbeam_049d70c4-7ea3-4b6c-af6f-44dab7813a89"] = 6,
    ["LOOT_SCROLL_Disintegrate_3f737706-57ca-45e6-b0d1-45238da76329"] = 6,
}
local SUNBEAM = "LOOT_SCROLL_Sunbeam_049d70c4-7ea3-4b6c-af6f-44dab7813a89"
local CASTER = { role = "caster", nm = "Caster" }

-- owner's mapping table: lvl1-2 -> 1, 3-4 -> 2, 5-6 -> 3, 7-8 -> 4, 9-10 -> 5, 11+ -> 6
local expect = { [1]=1, [2]=1, [3]=2, [4]=2, [5]=3, [6]=3, [7]=4, [8]=4, [9]=5, [10]=5, [11]=6, [12]=6 }
for lvl, want in pairs(expect) do
    check("spec cap mlvl " .. lvl .. " == " .. want, specCap(lvl) == want, specCap(lvl))
end
if mod.maxScrollSpellLevel then
    for lvl, want in pairs(expect) do
        check("impl maxScrollSpellLevel(" .. lvl .. ") == " .. want,
            mod.maxScrollSpellLevel(lvl) == want, mod.maxScrollSpellLevel(lvl))
    end
    check("impl and spec level tables agree on every pool scroll",
        (function()
            for band = 1, 3 do
                for _, id in ipairs(POOLS.caster[band]) do
                    if mod.SCROLL_SPELL_LEVEL[id] ~= LVL[id] then return false end
                end
            end
            return true
        end)())
else
    check("impl exports maxScrollSpellLevel", false, "missing (pre-fix)")
end

-- every scroll id in the caster pools carries a spec level (guards typos either side)
for band = 1, 3 do
    for _, id in ipairs(POOLS.caster[band]) do
        check("pool scroll has a spec level: " .. id, LVL[id] ~= nil)
    end
end

local function runCaster(label, groupTier, tier, mlvl, trials)
    local cap = specCap(mlvl)
    local picks, sawAny, sawSunbeam = 0, false, false
    for _ = 1, trials do
        local role, band, picked = mod.supportSlot(CASTER, groupTier, tier, mlvl)
        check(label .. ": role is caster", role == "caster", tostring(role))
        if picked then
            sawAny = true
            for _, s in ipairs(picked) do
                picks = picks + 1
                local id = s[1]
                check(label .. ": scroll level <= holder cap " .. cap .. " (mlvl " .. tostring(mlvl) .. ")",
                    (LVL[id] or 99) <= cap, (LVL[id] or "?") .. " " .. id)
                check(label .. ": scroll qty is 1", s[2] == 1, s[2])
                if id == SUNBEAM then sawSunbeam = true end
            end
        end
    end
    return picks, sawAny, sawSunbeam
end

-- THE BETA REPORT: lvl-5 fight (mlvl 5), top group tier -> cap 3, Sunbeam (6) never drops
local p5, any5, sun5 = runCaster("beta lvl5 top-tier", 3, 4, 5, 400)
check("beta lvl5: exercise produced picks", any5 and p5 > 0, p5)
check("beta lvl5: Sunbeam never dropped", not sun5)

-- boundary sweep: every mlvl 1..12 at top tier, cap enforced
for mlvl = 1, 12 do
    runCaster("sweep mlvl " .. mlvl, 3, 4, mlvl, 120)
end

-- low-mlvl casters in top-tier groups still GET scrolls (band clamp), not silence
local p1, any1 = runCaster("mlvl1 top-tier still equipped", 3, 4, 1, 200)
check("mlvl1 top-tier: picks happen", any1 and p1 > 0, p1)
local p3, any3 = runCaster("mlvl3 top-tier still equipped", 3, 4, 3, 200)
check("mlvl3 top-tier: picks happen", any3 and p3 > 0, p3)

-- high-level holder keeps the top pool: mlvl 11 (cap 6) can roll Sunbeam again
local p11, any11, sun11 = runCaster("mlvl11 top-tier", 3, 4, 11, 400)
check("mlvl11: exercise produced picks", any11 and p11 > 0, p11)
check("mlvl11: Sunbeam reachable again (cap 6)", sun11)

-- nil mlvl fails closed to cap 1 (never an over-level scroll)
runCaster("nil mlvl", 3, 4, nil, 120)

-- low tier: p=30, n is often 0 -> the nil-support path must not crash
runCaster("low tier nil-path", 1, 1, 5, 100)

-- non-caster roles untouched: ranged still gets arrows (never scrolls) at low mlvl
local HUNTER = { role = "ranged", nm = "Hunter" }
local sawArrow = false
for _ = 1, 200 do
    local role, band, picked = mod.supportSlot(HUNTER, 2, 4, 5)
    check("ranged: role stays ranged", role == "ranged", tostring(role))
    if picked then
        for _, s in ipairs(picked) do
            sawArrow = true
            check("ranged unaffected: not a scroll", (LVL[s[1]] or 0) == 0, s[1])
        end
    end
end
check("ranged exercise produced picks", sawArrow)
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
    for m in msgs[:25]:
        print("   FAIL:", m)
    if len(msgs) > 25:
        print(f"   ... and {len(msgs) - 25} more failures")
    print(f"scroll level cap: {passed} passed, {failed} failed")
    print("PASS" if failed == 0 else "FAIL")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
