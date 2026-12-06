#!/usr/bin/env python3
"""Offline harness for the join-toast wording in Server/Flavor.lua (v3.83).

Loads the REAL Flavor.lua against stubbed Ext/Osi and checks the toast text the reinforcement
engine pushes to the client: the {t} creature-family slot is always filled, an unknown family
falls back, the leader name rides as a second line, the escalation tiers really draw from
different wording pools, and every line stays short enough for the IMGUI width estimate.

Needs the lupa venv AGENTS.md documents (see tools/sim_rounds.py).
Run:
    /tmp/opencode/luachk/bin/python tools/sim_join_toast.py
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAVOR = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                      "ScriptExtender", "Lua", "Server", "Flavor.lua")

STUBS = r"""
-- stubs (Flavor.lua's load path only touches these) -------------------
function log(...) return nil end
function Announce(text, ms) return nil end
function GiveLeaderGold(guid, isBoss) return nil end
function RememberLeaderName(guid, name) return nil end
function RememberSpawnName(guid, name) return nil end
Ext = {
    Events = { SessionLoaded = { Subscribe = function (self, fn) end } },
    Osiris = { RegisterListener = function (name, arity, when, fn) end },
    Timer = { WaitFor = function (ms, fn) return true end,
              MonotonicTime = function () return 0 end },
    Entity = { Get = function (guid) return nil end },
    IO = { SaveFile = function () return true end },
    DumpExport = function (x) return "" end,
}
function Osi() return nil end
function Ext.RegisterConsoleCommand(name, fn) end
ModuleUUID = "test-uuid"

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

TESTS = r"""-- the wording must exist for every kind the engine sends ------------------------
for _, kind in ipairs({ "wave", "second", "incoming", "turned", "nudge", "nudgeElite" }) do
    local t = JoinToast(kind, "Humanoid")
    check("kind " .. kind .. " yields text", type(t) == "string" and t ~= "", tostring(t))
    check("kind " .. kind .. " has no unfilled slot", not t:find("{t}"), t)
end

-- creature-family substitution (owner: nice-to-have, must never break) ---------
local sawLabel = false
for i = 1, 60 do
    if JoinToast("wave", "Humanoid"):find("humanoids") then sawLabel = true end
end
check("the family label does appear in the pool", sawLabel)
for _, fam in ipairs({ "Fiend", "Undead", "Beast", "Monstrosity", "Giant", "Dragon" }) do
    local filled = false
    for i = 1, 30 do
        local t = JoinToast("wave", fam)
        if not t:find("{t}") then filled = true end
    end
    check("family " .. fam .. " always substitutes", filled)
end
for _, fam in ipairs({ "?", "NotAType" }) do
    local ok = true
    for i = 1, 30 do
        local t = JoinToast("wave", fam)
        if t:find("{t}") then ok = false end
    end
    check("unknown family falls back", ok, fam)
end
check("nil family falls back", not JoinToast("wave", nil):find("{t}"), JoinToast("wave", nil))

-- escalation wording scales with the wave's strength (owner asked for relative,
-- not numeric: light / medium / heavy / full pools must be distinct) -----------
local function sample(strength, n)
    local set = {}
    for i = 1, n do
        local t = JoinToast("escalation", "Humanoid", strength)
        if t:find("{t}") then return nil end
        set[t] = (set[t] or 0) + 1
    end
    local n2 = 0
    for _ in pairs(set) do n2 = n2 + 1 end
    return set, n2
end
local light,  nLight  = sample(25, 60)
local medium, nMedium = sample(35, 60)
local heavy,  nHeavy  = sample(50, 60)
local full,   nFull   = sample(60, 60)
local elite,  nElite  = sample(150, 60)   -- v3.84 ladder tiers 2-3 (x2/x3 of wave 1)
check("all five escalation tiers draw text",
      light and medium and heavy and full and elite)
check("tiers use distinct pools",
      (function ()
          for t in pairs(light) do if medium[t] or heavy[t] or full[t] or elite[t] then return false end end
          for t in pairs(heavy) do if medium[t] or full[t] or elite[t] then return false end end
          for t in pairs(full) do if medium[t] or elite[t] then return false end end
          for t in pairs(elite) do if medium[t] then return false end end
          return true
      end)(), "overlap between tier pools")
check("full tier is the smallest pool (the ceiling reads as special)",
      nFull == 2, nFull)
check("ladder tiers over 100% get their own wording", nElite >= 3, nElite)
local at99 = sample(99, 30)
local at100 = sample(100, 30)
check("band edge: 99% still reads as the rolled ceiling", (function ()
      if not at99 then return false end
      for t in pairs(at99) do if not full[t] then return false end end
      return true end)())
check("band edge: 100% enters the elite pool", (function ()
      if not at100 then return false end
      for t in pairs(at100) do if not elite[t] then return false end end
      return true end)())

-- v3.84 nudge toasts: a vague warning only - no creature family, no numbers, no promise
-- (owner: "you might regret it, or you might not, you don't know").
local nudgeBad = 0
for _, kind in ipairs({ "nudge", "nudgeElite" }) do
    for i = 1, 40 do
        local t = JoinToast(kind, "Fiend")
        local low = t:lower()
        if t:find("{t}") or t:find("%d") or low:find("fiend") or low:find("humanoid")
           or low:find("undead") then nudgeBad = nudgeBad + 1 end
    end
end
check("nudge toasts stay vague (no family, no numbers)", nudgeBad == 0, nudgeBad)
local poolN, poolNE = {}, {}
for i = 1, 60 do poolN[JoinToast("nudge")] = true end
for i = 1, 60 do poolNE[JoinToast("nudgeElite")] = true end
local function poolSize(set) local c = 0 for _ in pairs(set) do c = c + 1 end return c end
check("the two nudge pools never share a line", (function ()
      for t in pairs(poolN) do if poolNE[t] then return false end end
      return true end)())
check("the elite nudge has fewer, weightier lines than the routine one",
      poolSize(poolN) >= 4 and poolSize(poolNE) >= 3 and poolSize(poolNE) <= poolSize(poolN),
      poolSize(poolN) .. "/" .. poolSize(poolNE))

-- leader name rides as a second line ------------------------------------------
local withName = JoinToast("wave", "Humanoid", nil, "Vorhax the Cruel")
check("leader line appended",
      withName:find("\nVorhax the Cruel leads them!") ~= nil, withName)
check("no leader line without a name", JoinToast("wave", "Humanoid"):find("leads them") == nil)

-- toast length stays inside what the client's width estimate handles -----------
local tooLong = 0
for _, kind in ipairs({ "wave", "second", "incoming", "turned", "nudge", "nudgeElite" }) do
    for _, fam in ipairs({ "Humanoid", "Fiend", "Undead" }) do
        for _, strength in ipairs({ false, 45, 120, 180 }) do   -- false = "no strength given"
            for i = 1, 20 do
                local t = JoinToast(kind, fam, strength, "Ashmaw of the Howling Fen")
                for line in t:gmatch("[^\n]+") do
                    if #line > 82 then tooLong = tooLong + 1 end
                end
                if #t > 130 then tooLong = tooLong + 1 end
            end
        end
    end
end
check("no runaway toast text", tooLong == 0, tooLong)

-- the combat-toast duration the engine uses -----------------------------------
check("JOIN_TOAST_MS is the short combat stay",
      type(JOIN_TOAST_MS) == "number" and JOIN_TOAST_MS >= 2000 and JOIN_TOAST_MS <= 4000,
      JOIN_TOAST_MS)

REPORT = string.format("%d checks, %d failed", PASSED, FAILED)
DETAIL = table.concat(FAILS, "; ")
"""


def main() -> int:
    from lupa import LuaRuntime

    src = open(FLAVOR, "rb").read().decode("utf-8")
    # only the definitions matter here: the file's own listener registrations run through
    # the stubs above, nothing else is reached
    lua = LuaRuntime()
    lua.execute(STUBS + "\n" + src + "\n" + TESTS)
    g = lua.globals()
    print(f"Flavor.lua join-toast harness: {g.REPORT}")
    if int(g.FAILED) == 0:
        return 0
    print("FAILURES:", g.DETAIL)
    return 1


if __name__ == "__main__":
    sys.exit(main())
