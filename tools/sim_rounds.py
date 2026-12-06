#!/usr/bin/env python3
"""Offline harness for Server/Rounds.lua (the combat-round clock + escalation formula).

Runs the REAL Lua file against stubbed Ext/Osi, fires the Osiris events a fight produces and
asserts the behaviour the reinforcement engine (v3.83 arrival round + long-fight waves)
depends on:

  * CombatRoundStarted is normalized, whether the engine numbers rounds from 0 or from 1
  * a round jump notifies once per round crossed (the escalation clock rolls per round)
  * the TurnStarted fallback lands on the right round for a known participant count, and
    yields to the engine event as soon as that fires
  * turns are NOT guessed when two combats are open at once
  * CombatEnded reaches subscribers with ended = true
  * RoundEscRoll accumulates, rolls, caps at escCap and resets after paying out
  * the clock table is capped (old combats evicted)

Needs the lupa venv AGENTS.md documents:
    python3 -m venv /tmp/opencode/luachk && /tmp/opencode/luachk/bin/pip install lupa
Run:
    /tmp/opencode/luachk/bin/python tools/sim_rounds.py
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROUNDS = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                      "ScriptExtender", "Lua", "Server", "Rounds.lua")

PRELUDE = r"""
-- stubs ---------------------------------------------------------------
local logLines = {}
function log(...)
    local parts = {}
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    logLines[#logLines + 1] = table.concat(parts, " ")
end
LOGCOUNT = function () return #logLines end

-- who is in the fight, per the harness script
PARTICIPANTS = 6
function factGuids(dbName, ncols)
    local out = {}
    for i = 1, PARTICIPANTS do out[i] = "guid_" .. i end
    return out
end

listeners = {}
sessionLoadedFns = {}
Ext = {
    Events = { SessionLoaded = { Subscribe = function (self, fn)
                                    sessionLoadedFns[#sessionLoadedFns + 1] = fn end } },
    Osiris = { RegisterListener = function (name, arity, when, fn)
                                    listeners[name] = { fn = fn, arity = arity } end },
    Timer = { MonotonicTime = function () return 1000 end,
              WaitFor = function (ms, fn) return true end },
    IO = { SaveFile = function () return true end },
    DumpExport = function (x) return "" end,
    Vars = { RegisterModVariable = function () end, RegisterUserVariable = function () end },
    Net = { CreateChannel = function () return { Broadcast = function () end } end },
}
consoleCmds = {}
function Ext.RegisterConsoleCommand(name, fn) consoleCmds[name] = fn end
ModuleUUID = "test-uuid"

function fire(name, ...)
    local l = listeners[name]
    if not l then error("no listener registered for " .. name) end
    return l.fn(...)
end

-- checks --------------------------------------------------------------
PASSED, FAILED = 0, 0
FAILS = {}
function check(name, cond, detail)
    if cond then
        PASSED = PASSED + 1
    else
        FAILED = FAILED + 1
        FAILS[#FAILS + 1] = name .. (detail and (" [got " .. tostring(detail) .. "]") or "")
    end
end
"""

TESTS = r"""
-- ---- the two Osiris vocabularies this feature needs must be listened for -------------
check("listens CombatStarted", listeners["CombatStarted"] ~= nil)
check("listens CombatRoundStarted", listeners["CombatRoundStarted"] ~= nil)
check("CombatRoundStarted arity 2", listeners["CombatRoundStarted"].arity == 2,
      listeners["CombatRoundStarted"] and listeners["CombatRoundStarted"].arity)
check("listens TurnStarted", listeners["TurnStarted"] ~= nil)
check("TurnStarted arity 1", listeners["TurnStarted"].arity == 1)
check("listens CombatEnded", listeners["CombatEnded"] ~= nil)

-- ---- subscriber sees every round step ----------------------------------------------
local seenRounds, endedAt = {}, nil
RoundsSubscribe(function (combatId, round, ended)
    if ended then endedAt = round else seenRounds[#seenRounds + 1] = round end
end)

-- ---- engine numbering normalized: 0-based round sequence ---------------------------
PARTICIPANTS = 6
fire("CombatStarted", "C1")
check("fresh combat is round 1", RoundsCurrent("C1") == 1, RoundsCurrent("C1"))
check("status shows the live in-combat count", RoundsStatus():find("6 in combat") ~= nil,
      RoundsStatus())
fire("CombatRoundStarted", "C1", 0)
check("round-0 start stays round 1", RoundsCurrent("C1") == 1, RoundsCurrent("C1"))
fire("CombatRoundStarted", "C1", 1)
check("0-based: raw 1 -> round 2", RoundsCurrent("C1") == 2, RoundsCurrent("C1"))
seenRounds = {}
fire("CombatRoundStarted", "C1", 5)
check("jump notifies every crossed round",
      #seenRounds == 4 and seenRounds[1] == 3 and seenRounds[2] == 4
      and seenRounds[3] == 5 and seenRounds[4] == 6,
      table.concat(seenRounds, ","))
check("source is osiris once the event fires", RoundsSource("C1") == "osiris", RoundsSource("C1"))
check("status carries the raw engine round", RoundsStatus():find("osiris raw 5") ~= nil,
      RoundsStatus())
check("out-of-order round is ignored", (function ()
    fire("CombatRoundStarted", "C1", 2); return RoundsCurrent("C1") == 6 end)())

-- ---- turn fallback: 4 participants, 8 turns -> round 3 ------------------------------
PARTICIPANTS = 4
fire("CombatEnded", "C1")
check("CombatEnded notifies ended", endedAt == 6, endedAt)
check("RoundsEnded true for a finished combat", RoundsEnded("C1") == true, RoundsEnded("C1"))
check("RoundsEnded false while open", RoundsEnded("C2") == false, RoundsEnded("C2"))
check("RoundsEnded false for unknown/nil", RoundsEnded("nope") == false
      and RoundsEnded(nil) == false)
fire("CombatStarted", "C2")
seenRounds = {}
for i = 1, 4 do fire("TurnStarted", "some_char") end
check("4 participants x1 full round -> round 2", RoundsCurrent("C2") == 2, RoundsCurrent("C2"))
for i = 5, 8 do fire("TurnStarted", "some_char") end
check("4 participants x2 rounds -> round 3", RoundsCurrent("C2") == 3, RoundsCurrent("C2"))
check("source is turns", RoundsSource("C2") == "turns", RoundsSource("C2"))

-- ---- an engine event wins over the estimate ----------------------------------------
fire("CombatRoundStarted", "C2", 40)   -- raw baseline becomes 40 -> round 1, then never back
check("engine event rebases the estimate", RoundsSource("C2") == "osiris", RoundsSource("C2"))
local before = RoundsCurrent("C2")
for i = 1, 20 do fire("TurnStarted", "some_char") end
check("turns no longer move an osiris clock", RoundsCurrent("C2") == before,
      RoundsCurrent("C2"))

-- ---- two fights at once: do not guess ----------------------------------------------
fire("CombatStarted", "C3")
seenRounds = {}
for i = 1, 12 do fire("TurnStarted", "some_char") end
check("ambiguous combats stall the fallback",
      RoundsCurrent("C3") == 1 and RoundsCurrent("C2") == before,
      tostring(RoundsCurrent("C3")) .. "/" .. tostring(RoundsCurrent("C2")))

-- ---- SessionLoaded wipes the clocks -------------------------------------------------
for _, fn in ipairs(sessionLoadedFns) do fn() end
check("SessionLoaded clears the clocks", RoundsCurrent("C3") == nil, RoundsCurrent("C3"))

-- ---- clock table is capped ----------------------------------------------------------
for i = 1, 60 do fire("CombatStarted", "X" .. i) end
local live = 0
for i = 1, 60 do if RoundsCurrent("X" .. i) then live = live + 1 end end
check("clock cap holds", live > 0 and live <= 40, live)
check("newest combat survives eviction", RoundsCurrent("X60") ~= nil)

-- ---- escalation formula ------------------------------------------------------------
local P = { escalate = 8, escMin = 5, escMax = 5, escStrMin = 20, escStrMax = 20, escCap = 60 }
local function scripted(vals)
    local i = 0
    return function (lo, hi) i = i + 1; return vals[i] or lo end
end
local st = { chance = 0 }
local out = RoundEscRoll(st, P, scripted({ 5, 100 }))     -- +5, roll 100 -> miss
check("first escalation round misses", out.hit == false and out.chance == 5, out.chance)
out = RoundEscRoll(st, P, scripted({ 5, 9 }))             -- +5 -> 10, roll 9 -> hit
check("escalation hits under the accumulator", out.hit == true and out.chance == 10, out.chance)
check("strength = band + HALF the accumulator", out.strength == 25, out.strength)
check("accumulator resets after paying out", st.chance == 0, st.chance)
local big = { chance = 100 }
out = RoundEscRoll(big, P, scripted({ 10, 1 }))
check("strength capped at escCap", out.strength == 60, out.strength)
check("accumulator resets even on a capped hit", big.chance == 0, big.chance)
check("no escalation when the knob is off",
      RoundEscRoll({ chance = 0 }, { escalate = 0 }) == nil
      and RoundEscRoll({ chance = 0 }, {}) == nil)
-- v3.83.3 (owner call): the SIZE ramp is half the accumulator, the TRIGGER is not.
-- Two rolls into a window (accumulator 10) the old formula was already 30%; the softer
-- ramp keeps the "slow tail end" band reachable instead of pinning every wave to the cap.
check("trigger still uses the full accumulator",
      RoundEscRoll({ chance = 9 }, P, scripted({ 5, 15 })).hit == false
      and RoundEscRoll({ chance = 9 }, P, scripted({ 5, 14 })).hit == true)
check("early hit stays under the cap band",
      RoundEscRoll({ chance = 0 }, P, scripted({ 5, 1 })).strength == 22)
-- a long grind: +5 every round, rolls high until the accumulator catches up
local grind = { chance = 0 }
local firstHitRound, worstStrength = nil, 0
for r = 8, 30 do
    local o = RoundEscRoll(grind, { escalate = 8, escMin = 5, escMax = 5,
                                    escStrMin = 20, escStrMax = 20, escCap = 60 },
                           scripted({ 5, 99 }))
    if o.hit then
        if not firstHitRound then firstHitRound = r end
        if o.strength > worstStrength then worstStrength = o.strength end
    end
end
check("grind eventually pays out", firstHitRound ~= nil and firstHitRound >= 12,
      tostring(firstHitRound))
check("grind strength never exceeds the cap", worstStrength > 0 and worstStrength <= 60,
      worstStrength)

-- ---- defaults when a profile omits the knobs ----------------------------------------
local dflt = { escalate = 8 }
local o2 = RoundEscRoll({ chance = 0 }, dflt, scripted({ 7, 1 }))
check("defaults fill in (5-10 add, 20-40 band, half ramp)",
      o2.add == 7 and o2.strength == 23, o2.strength)

-- ---- party-aware escalation window (v3.83.3) ----------------------------------------
-- P.escalate is the party-4 base; one round shaved per character past PARTY_BASELINE (4),
-- down to P.escalateFloor. Owner runs 8-9, so on baseline the clock opens at round 4.
local BASE = { escalate = 8, escalateFloor = 4 }      -- baseline
local TACT = { escalate = 7, escalateFloor = 4 }      -- tactician
local HON  = { escalate = 6, escalateFloor = 3 }      -- honour
check("party 4 keeps the profile base",
      escalateRoundFor(BASE, 4) == 8 and escalateRoundFor(TACT, 4) == 7
      and escalateRoundFor(HON, 4) == 6,
      escalateRoundFor(BASE, 4))
check("owner-sized party 8 -> round 4 on baseline",
      escalateRoundFor(BASE, 8) == 4, escalateRoundFor(BASE, 8))
check("party 9 and beyond sit on the floor",
      escalateRoundFor(BASE, 9) == 4 and escalateRoundFor(BASE, 12) == 4
      and escalateRoundFor(HON, 9) == 3, escalateRoundFor(HON, 9))
check("a smaller party is not punished with an earlier clock",
      escalateRoundFor(BASE, 1) == 8 and escalateRoundFor(BASE, 3) == 8)
check("missing party count falls back to the base",
      escalateRoundFor(BASE, nil) == 8 and escalateRoundFor(BASE, "?") == 8)
check("window off stays off",
      escalateRoundFor({ escalate = 0 }, 9) == nil and escalateRoundFor({}, 9) == nil)
check("no profile opens the window before round 3",
      escalateRoundFor(BASE, 99) >= 4 and escalateRoundFor(TACT, 99) >= 4
      and escalateRoundFor(HON, 99) >= 3)

-- ---- the v3.84 ladder: grace period + tier multipliers --------------------------------
check("grace = rounds the wave took to arrive",
      RoundEscGrace(BASE, 4, nil) == 4 and RoundEscGrace(BASE, 9, 4) == 5
      and RoundEscGrace(BASE, 15, 9) == 6, RoundEscGrace(BASE, 9, 4))
check("grace never below the profile floor",
      RoundEscGrace(BASE, 5, 4) == 4 and RoundEscGrace(BASE, 4, 3) == 4
      and RoundEscGrace(HON, 4, 3) == 3, RoundEscGrace(BASE, 5, 4))
check("tier budgets multiply the wave that landed first",
      RoundEscStrength(40, 1, { 1, 2, 3 }) == 40 and RoundEscStrength(40, 2, { 1, 2, 3 }) == 80
      and RoundEscStrength(40, 3, { 1, 2, 3 }) == 120, RoundEscStrength(40, 3, { 1, 2, 3 }))
check("fractional multipliers round down", RoundEscStrength(25, 2, { 1, 1.5, 2 }) == 37,
      RoundEscStrength(25, 2, { 1, 1.5, 2 }))
check("missing multiplier table falls back to the tier number",
      RoundEscStrength(30, 3, nil) == 90)

-- The whole ladder as the round subscriber runs it (always-min RNG: add 5, roll 1 = every
-- round hits, so the sequence is fully determined). Baseline, party 8 -> window round 4.
local LP = { escalate = 8, escalateFloor = 4, escMin = 5, escMax = 5,
             escStrMin = 20, escStrMax = 20, escCap = 60, escMaxWaves = 3 }
local function ladderRun(P, party)
    local cs = { esc = { chance = 0 }, escWaves = 0, waves = 0 }
    local waves, nudges = {}, {}
    local from = escalateRoundFor(P, party)
    for round = 1, 40 do
        if cs.nudgeAt and round >= cs.nudgeAt then
            cs.nudgeAt = nil
            nudges[#nudges + 1] = round
        end
        if cs.escWaves < (P.escMaxWaves or 1)
           and not (cs.escQuietUntil and round <= cs.escQuietUntil)
           and round >= from then
            local out = RoundEscRoll(cs.esc, P, function (lo, hi) return lo end)
            if out and out.hit then
                local tier = cs.escWaves + 1
                local strength = out.strength
                if tier == 1 then cs.escBaseStrength = strength
                else strength = RoundEscStrength(cs.escBaseStrength, tier, { 1, 2, 3 }) end
                cs.escWaves = tier
                local grace = RoundEscGrace(P, round, cs.escLastRound)
                cs.escLastRound = round
                cs.escQuietUntil = round + grace
                if tier < (P.escMaxWaves or 1) then cs.nudgeAt = round + 1 end
                waves[#waves + 1] = { tier = tier, round = round, strength = strength,
                                      grace = grace, quietUntil = cs.escQuietUntil }
            end
        end
    end
    return waves, nudges
end
local w, nd = ladderRun(LP, 8)
check("ladder runs exactly escMaxWaves waves", #w == 3, #w)
check("tiers land in order", w[1].tier == 1 and w[2].tier == 2 and w[3].tier == 3)
-- owner's worked example: window round 4 -> wave lands 4 -> rounds 5-8 free -> round 9 again
check("wave 1 lands in the window round", w[1].round == 4, w[1].round)
check("free timeslot matches the owner example (5-8 safe, 9 rolls again)",
      w[1].grace == 4 and w[1].quietUntil == 8 and w[2].round == 9, w[1].quietUntil)
check("strengths follow x1/x2/x3 of the first wave",
      w[1].strength == 22 and w[2].strength == 44 and w[3].strength == 66,
      tostring(w[2].strength))
check("timeslot grows with the interval the fight just showed",
      w[2].grace == 5 and w[2].quietUntil == 14 and w[3].round == 15, w[2].grace)
-- nudge the round after wave 1 and wave 2, none after the ladder's last tier
check("nudge lands the round after each wave but the last",
      #nd == 2 and nd[1] == 5 and nd[2] == 10, #nd)
check("the ladder never rolls once spent", #w == 3 and (function()
      local more = 0
      for _, x in ipairs(w) do if x.round > 15 then more = more + 1 end end
      return more == 0 end)())
local hw = ladderRun({ escalate = 6, escalateFloor = 3, escMin = 5, escMax = 5,
                       escStrMin = 20, escStrMax = 20, escCap = 60, escMaxWaves = 3 }, 9)
check("honour + party 9: ladder starts round 3 and stays tight",
      hw[1].round == 3 and hw[2].round == 7 and hw[3].round == 12, hw[1].round)
check("honour grace uses its lower floor", hw[1].grace == 3 and hw[2].grace == 4, hw[1].grace)
"""


def main() -> int:
    from lupa import LuaRuntime

    src = open(ROUNDS, "rb").read().decode("utf-8")
    lua = LuaRuntime()
    program = PRELUDE + "\n" + src + "\n" + TESTS + """
REPORT = string.format("%d checks, %d failed", PASSED, FAILED)
DETAIL = table.concat(FAILS, "; ")
"""
    lua.execute(program)
    g = lua.globals()
    print(f"Rounds.lua harness: {g.REPORT}")
    if int(g.FAILED) == 0:
        return 0
    print("FAILURES:", g.DETAIL)
    return 1


if __name__ == "__main__":
    sys.exit(main())
