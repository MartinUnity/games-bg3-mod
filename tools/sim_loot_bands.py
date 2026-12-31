#!/usr/bin/env python3
"""Offline harness for the curated loot-band redesign (D1-D4, owner 2026-12-31).

Loads the REAL Server/LootPools.lua (generated from tools/db_loot.csv) and the REAL
Server/Equip.lua (same stub pattern as tools/sim_support_arrows.py) and drives
supportSlot / drawUnion / memberBand across ceilings and member levels:

  - D2 clamp: a mlvl-1 member in a tier-3 group draws from band 1 ONLY (no wyvern,
    no smokepowder) — the beta-report bug (lvl1 mobs rolling endgame loot) cannot
    recur through the support slot.
  - D1 union: a ceiling-3 draw yields BOTH band-1-only and band-3-only items, each
    distinct item roughly equally likely (deduped union — catches multiset weighting).
  - D3: casters get at most ONE scroll per mob.
  - holder cast-cap: over-cap scrolls are never picked (fail closed), incl. a
    synthetic level injection.
  - v3.48/v3.109 arrow rulings intact: smokepowder mlvl>=11 gate, spiky qty 1,
    at most one spiky per mob, plain stacks 3-6.
  - consumables: drawUnion respects the member band ceiling both directions.

Needs the lupa venv AGENTS.md documents. Run:
    /tmp/opencode/luachk/bin/python tools/sim_loot_bands.py
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                   "ScriptExtender", "Lua", "Server")
EQUIP = os.path.join(LUA, "Equip.lua")
POOLS = os.path.join(LUA, "LootPools.lua")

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

EXPORT = ("return { supportSlot = supportSlot, memberBand = memberBand, "
          "drawUnion = drawUnion, maxScrollSpellLevel = maxScrollSpellLevel, "
          "SMOKEPOWDER = SMOKEPOWDER, DETONATION = DETONATION, "
          "SPIKY_ARROWS = SPIKY_ARROWS, SMOKEPOWDER_MIN_MLVL = SMOKEPOWDER_MIN_MLVL }")

TESTS = r"""
math.randomseed(20261231)

-- load generated pools first, then the real Equip.lua with its locals exported
assert(load(__POOLS))()
local mod = assert(load(__SRC .. "\n" .. __EXPORT))()
local LP, SL = LOOT_POOLS, LOOT_SCROLL_LEVELS
local SMOKE, DETO, SPIKY = mod.SMOKEPOWDER, mod.DETONATION, mod.SPIKY_ARROWS

local function inPool(role, band, tid)
    for _, t in ipairs(LP.support[role][band] or {}) do if t == tid then return true end end
    return false
end
local function unionSet(role, ceiling)
    local s = {}
    for b = 1, ceiling do
        for _, t in ipairs(LP.support[role][b] or {}) do s[t] = true end
    end
    return s
end

-- ---- memberBand boundaries
check("memberBand 1 -> 1", mod.memberBand(1) == 1)
check("memberBand 3 -> 1", mod.memberBand(3) == 1)
check("memberBand 4 -> 2", mod.memberBand(4) == 2)
check("memberBand 8 -> 2", mod.memberBand(8) == 2)
check("memberBand 9 -> 3", mod.memberBand(9) == 3)
check("memberBand nil -> 1", mod.memberBand(nil) == 1)

local MELEE = { role = "melee_dps", nm = "Brute" }
local RANGED = { role = "ranged", nm = "Hunter" }
local CASTER = { role = "caster", nm = "Wizard" }

-- ---- D2 clamp: mlvl-1 member in a tier-3 group draws band 1 ONLY
local WYVERN = "CONS_Poison_Wyvern_eca393b0-3f8e-4862-814b-9e236a0d4129"
local bad, bands = 0, {}
for _ = 1, 3000 do
    local role, band, picked = mod.supportSlot(MELEE, 3, 3, 1)
    bands[band] = true
    if picked then
        for _, s in ipairs(picked) do
            if not inPool("melee", 1, s[1]) then bad = bad + 1 end
            if s[1] == WYVERN then bad = bad + 1000 end
        end
    end
end
check("D2: mlvl1 in tier-3 group always draws band 1", bands[1] and not bands[2] and not bands[3], bands)
check("D2: mlvl1 picks only band-1 pool items (no wyvern leaks)", bad == 0, bad)

-- ---- D1 union: ceiling-3 draw yields band-1-only AND band-3-only items, ~uniform
local u3 = unionSet("ranged", 3)
local only1, only3 = {}, {}
for t in pairs(u3) do
    if inPool("ranged", 1, t) and not inPool("ranged", 3, t) then only1[#only1 + 1] = t end
    if inPool("ranged", 3, t) and not inPool("ranged", 1, t) then only3[#only3 + 1] = t end
end
check("fixture: ranged union has band-1-only items", #only1 > 0, #only1)
check("fixture: ranged union has band-3-only items", #only3 > 0, #only3)

local counts, total = {}, 0
local outside = 0
for _ = 1, 30000 do
    local role, band, picked = mod.supportSlot(RANGED, 3, 4, 12)
    check("D1: ceiling-3 draw reports band 3", band == 3, band)
    if picked then
        for _, s in ipairs(picked) do
            total = total + 1
            if not u3[s[1]] then outside = outside + 1 end
            counts[s[1]] = (counts[s[1]] or 0) + 1
        end
    end
end
check("D1: every pick is inside the union", outside == 0, outside)
local sawOnly1, sawOnly3 = false, false
local mn, mx = math.huge, 0
for t, c in pairs(counts) do
    mn, mx = math.min(mn, c), math.max(mx, c)
    for _, o in ipairs(only1) do if t == o then sawOnly1 = true end end
    for _, o in ipairs(only3) do if t == o then sawOnly3 = true end end
end
check("D1: band-1-only items appear in ceiling-3 draws (cumulative)", sawOnly1)
check("D1: band-3-only items appear in ceiling-3 draws", sawOnly3)
check("D1: deduped union ~uniform (max/min pick ratio < 2)", mx / math.max(1, mn) < 2.0,
      string.format("%.2f (%d..%d)", mx / math.max(1, mn), mn, mx))

-- ---- D3: casters get at most ONE scroll
local maxN, sawZero, sawOne = 0, false, false
for _ = 1, 3000 do
    local role, band, picked = mod.supportSlot(CASTER, 3, 2, 12)   -- tier 2 -> p=60
    local n = picked and #picked or 0
    maxN = math.max(maxN, n)
    if n == 0 then sawZero = true end
    if n == 1 then sawOne = true end
end
check("D3: caster never gets more than 1 scroll", maxN <= 1, maxN)
check("D3: caster sometimes gets 0 and sometimes 1", sawZero and sawOne)

-- ---- holder cast-cap (fail closed), incl. synthetic level injection
local function casterPicks(mlvl, trials)
    local seen = {}
    for _ = 1, trials do
        local role, band, picked = mod.supportSlot(CASTER, 3, 4, mlvl)
        if picked then for _, s in ipairs(picked) do seen[s[1]] = true end end
    end
    return seen
end
local cap5 = casterPicks(9, 4000)     -- maxScrollSpellLevel(9) = 5
local overCap = 0
for t in pairs(cap5) do
    local lvl = SL[t]
    if not lvl or lvl > 5 then overCap = overCap + 1 end
end
check("cast-cap: mlvl 9 (cap 5) never picks over-cap or level-less scrolls", overCap == 0, overCap)

local victim = nil
for t in pairs(unionSet("caster", 3)) do victim = t break end
SL[victim] = 6                          -- synthetic: make one pool scroll level 6
local cap5b = casterPicks(9, 4000)     -- cap 5 -> victim must never appear
check("cast-cap fail-closed: synthetic lvl-6 scroll never picked at cap 5", not cap5b[victim])
local cap6 = casterPicks(11, 4000)     -- maxScrollSpellLevel(11) = 6
check("cast-cap: synthetic lvl-6 scroll pickable at cap 6", cap6[victim] == true)
SL[victim] = nil                        -- restore: missing level must also fail closed
local cap6b = casterPicks(11, 2000)
check("cast-cap fail-closed: level-less scroll never picked", not cap6b[victim])

-- ---- v3.48 smokepowder gate + v3.109 spiky rules (ranged, ceiling 3)
local function rangedPicks(mlvl, trials)
    local picks = {}
    for _ = 1, trials do
        local role, band, picked = mod.supportSlot(RANGED, 3, 4, mlvl)
        if picked then picks[#picks + 1] = picked end
    end
    return picks
end
local p10 = rangedPicks(10, 4000)      -- ceiling 3 but mlvl 10 < 11
local smoke10 = 0
for _, picked in ipairs(p10) do
    local spiky = 0
    for _, s in ipairs(picked) do
        if s[1] == SMOKE then smoke10 = smoke10 + 1 end
        if SPIKY[s[1]] then
            spiky = spiky + 1
            check("v3.109: spiky qty is exactly 1", s[2] == 1, s[2])
        else
            check("v3.109: plain arrow stack 4-6 at tier 4", s[2] >= 4 and s[2] <= 6, s[2])
        end
    end
    check("v3.109: at most one spiky per mob", spiky <= 1, spiky)
end
check("v3.48: smokepowder never picked below mlvl 11", smoke10 == 0, smoke10)
local p11 = rangedPicks(11, 4000)
local smoke11 = 0
for _, picked in ipairs(p11) do
    for _, s in ipairs(picked) do if s[1] == SMOKE then smoke11 = smoke11 + 1 end end
end
check("v3.48: smokepowder CAN be picked at mlvl 11 (curated band 3)", smoke11 > 0, smoke11)

-- plain arrow stacks at lower tiers: rand(3,5) with no tier bonus (v3.109 ruling)
local lowTierBad = 0
for _ = 1, 3000 do
    local role, band, picked = mod.supportSlot(RANGED, 1, 2, 12)   -- tier 2, group tier 1
    if picked then
        for _, s in ipairs(picked) do
            if not SPIKY[s[1]] and (s[2] < 3 or s[2] > 5) then lowTierBad = lowTierBad + 1 end
        end
    end
end
check("plain arrow stacks are 3-5 below tier 3", lowTierBad == 0, lowTierBad)

-- ---- consumables drawUnion respects the member band both directions
local CONS_SPEED = "CONS_Potion_Speed_ad9f3f24-d755-48b6-aa7b-c34da068209f"  -- tagged 2;3
local inC = function(band, tid)
    for _, t in ipairs(LP.consumables[band] or {}) do if t == tid then return true end end
    return false
end
check("fixture: speed potion tagged into consumables pools 2 and 3",
      inC(2, CONS_SPEED) and inC(3, CONS_SPEED) and not inC(1, CONS_SPEED))
local lowSeen, highSeen = {}, {}
for _ = 1, 3000 do
    local t = mod.drawUnion(LP.consumables, 1)
    if t then lowSeen[t] = true end
    local t3 = mod.drawUnion(LP.consumables, 3)
    if t3 then highSeen[t3] = true end
end
local lowBad = 0
for t in pairs(lowSeen) do if not inC(1, t) then lowBad = lowBad + 1 end end
check("consumables: ceiling-1 draw only yields pool-1 items", lowBad == 0, lowBad)
check("consumables: ceiling-1 draw never yields the 2;3-tagged speed potion", not lowSeen[CONS_SPEED])
check("consumables: ceiling-3 draw can yield the 2;3-tagged speed potion", highSeen[CONS_SPEED] == true)
"""


def run_lua(pool_src, equip_src):
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute(STUBS)
    g = rt.globals()
    g["__POOLS"] = pool_src
    g["__SRC"] = equip_src
    g["__EXPORT"] = EXPORT
    rt.execute(TESTS)
    msgs_raw = str(rt.eval("table.concat(FAILS, '|')") or "")
    return int(g["PASSED"]), int(g["FAILED"]), [m for m in msgs_raw.split("|") if m]


def main():
    pool_src = open(POOLS, encoding="utf-8").read()
    equip_src = open(EQUIP, encoding="utf-8").read()
    passed, failed, msgs = run_lua(pool_src, equip_src)
    for m in msgs:
        print("   FAIL:", m)
    print(f"loot-band redesign sim: {passed - failed}/{passed} checks passed")
    print("PASS" if failed == 0 else "FAIL")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
