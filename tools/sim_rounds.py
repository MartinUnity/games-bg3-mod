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

-- ---- the v3.85 ladder: party-aware ANCHOR --------------------------------------------
local BASE = { escalate = 10, escalateFloor = 4 }      -- baseline
local TACT = { escalate = 9, escalateFloor = 4 }       -- tactician
local HON  = { escalate = 8, escalateFloor = 3 }       -- honour
check("party 4 sits on the profile anchor",
      escalateRoundFor(BASE, 4) == 10 and escalateRoundFor(TACT, 4) == 9
      and escalateRoundFor(HON, 4) == 8, escalateRoundFor(BASE, 4))
check("owner-sized party 8 -> anchor 6 on baseline",
      escalateRoundFor(BASE, 8) == 6, escalateRoundFor(BASE, 8))
check("party 9+ sit towards the floor",
      escalateRoundFor(BASE, 9) == 5 and escalateRoundFor(BASE, 12) == 4
      and escalateRoundFor(HON, 9) == 3, escalateRoundFor(HON, 9))
check("a smaller party is not punished with an earlier anchor",
      escalateRoundFor(BASE, 1) == 10 and escalateRoundFor(BASE, 3) == 10)
check("missing party count falls back to the anchor",
      escalateRoundFor(BASE, nil) == 10 and escalateRoundFor(BASE, "?") == 10)
check("ladder off stays off",
      escalateRoundFor({ escalate = 0 }, 9) == nil and escalateRoundFor({}, 9) == nil)
check("no profile anchors below round 3 even for a huge party",
      escalateRoundFor(BASE, 99) >= 4 and escalateRoundFor(TACT, 99) >= 4
      and escalateRoundFor(HON, 99) >= 3)

-- ---- roll WINDOWS (v3.85: a handful of rolls, then the ladder is spent) --------------
check("nothing is due before the first window",
      RoundEscNextSlot(BASE, 1, 3, 6, {}) == nil)
local w1, p1 = RoundEscNextSlot(BASE, 1, 4, 6, {})
local w2, p2 = RoundEscNextSlot(BASE, 1, 6, 6, { [1] = true })
local w3, p3 = RoundEscNextSlot(BASE, 1, 8, 6, { [1] = true, [2] = true })
check("tier 1 windows sit at anchor-2 / anchor / anchor+2",
      w1 == 1 and w2 == 2 and w3 == 3,
      tostring(w1) .. "/" .. tostring(w2) .. "/" .. tostring(w3))
check("the owner's curve: 8 / 30 / 50 percent",
      p1 == 8 and p2 == 30 and p3 == 50, tostring(p1) .. "/" .. tostring(p2) .. "/" .. tostring(p3))
check("a tier is spent once its last window has rolled",
      RoundEscNextSlot(BASE, 1, 30, 6, { [1] = true, [2] = true, [3] = true }) == nil)
check("a clock fast-forwarded past windows still rolls them, one per round",
      RoundEscNextSlot(BASE, 1, 40, 6, {}) == 1
      and RoundEscNextSlot(BASE, 1, 40, 6, { [1] = true }) == 2
      and RoundEscNextSlot(BASE, 1, 40, 6, { [1] = true, [2] = true }) == 3)
check("later tiers roll twice, 2 and 5 rounds after the free timeslot",
      RoundEscNextSlot(BASE, 2, 9, 8, {}) == nil
      and (RoundEscNextSlot(BASE, 2, 10, 8, {})) == 1
      and RoundEscNextSlot(BASE, 2, 12, 8, { [1] = true }) == nil
      and (RoundEscNextSlot(BASE, 2, 13, 8, { [1] = true })) == 2
      and RoundEscNextSlot(BASE, 2, 99, 8, { [1] = true, [2] = true }) == nil)
check("later tiers cost 25 / 50 percent",
      select(2, RoundEscNextSlot(BASE, 2, 10, 8, {})) == 25
      and select(2, RoundEscNextSlot(BASE, 3, 13, 8, { [1] = true })) == 50)
check("escChanceCap clamps any window (never one roll from certain)",
      select(2, RoundEscNextSlot({ escalate = 10, escW1 = { 90, 95, 99 } }, 1, 4, 6, {})) == 75
      and select(2, RoundEscNextSlot({ escalate = 10, escChanceCap = 40,
                                      escW1 = { 90, 95, 99 } }, 1, 4, 6, {})) == 40)
local r1 = RoundEscWindowRounds(BASE, 1, 6)
local r2 = RoundEscWindowRounds(BASE, 2, 8)
check("window rounds (for !chaos_rounds): tier 1 = 4/6/8, tier 2 = 10/13",
      r1[1] == 4 and r1[2] == 6 and r1[3] == 8 and r2[1] == 10 and r2[2] == 13,
      (r2[1] or 0))
-- the design target the owner picked: ~1 in 3 long fights stay escalation-free
local clean = (1 - 0.08) * (1 - 0.30) * (1 - 0.50)
check("tier 1 leaves a third of long fights escalation-free",
      clean > 0.30 and clean < 0.36, string.format("%.3f", clean))

-- ---- size: later means worse (the accumulator is gone) -------------------------------
check("tier-1 size 20% at round 4, +5% a round",
      RoundEscSizeFor({}, 4) == 20 and RoundEscSizeFor({}, 6) == 30
      and RoundEscSizeFor({}, 8) == 40, RoundEscSizeFor({}, 6))
check("tier-1 size caps at escCap", RoundEscSizeFor({}, 12) == 60 and RoundEscSizeFor({}, 30) == 60)
check("an early window never sizes below the light band", RoundEscSizeFor({}, 2) == 20)
check("tier budgets multiply the wave that landed first",
      RoundEscStrength(40, 1, { 1, 2, 3 }) == 40 and RoundEscStrength(40, 2, { 1, 2, 3 }) == 80
      and RoundEscStrength(40, 3, { 1, 2, 3 }) == 120, RoundEscStrength(40, 3, { 1, 2, 3 }))
check("fractional multipliers round down", RoundEscStrength(25, 2, { 1, 1.5, 2 }) == 37,
      RoundEscStrength(25, 2, { 1, 1.5, 2 }))
check("grace = rounds the wave took to arrive, floored",
      RoundEscGrace(BASE, 4, nil) == 4 and RoundEscGrace(BASE, 10, 4) == 6
      and RoundEscGrace(BASE, 5, 4) == 4 and RoundEscGrace(HON, 4, 3) == 3)

-- ---- the whole ladder, driven the way the round subscriber drives it ------------------
local LP = { escalate = 10, escalateFloor = 4, escMaxWaves = 3, escChanceCap = 75, escCap = 60 }
-- alwaysHit: 1 <= every window chance.  neverHit: 100 > every window chance.
local function ladderRun(P, party, rollFn, maxRound)
    local cs = { escTier = 1, escSlotDone = {}, escBaseRound = nil, escWaves = 0, waves = 0,
                 escBaseStrength = nil, escLastRound = nil, escQuietUntil = nil, nudgeAt = nil }
    local waves, nudges, rolls = {}, {}, 0
    for round = 1, (maxRound or 40) do
        if cs.nudgeAt and round >= cs.nudgeAt then cs.nudgeAt = nil; nudges[#nudges + 1] = round end
        if (cs.escTier or 1) <= (P.escMaxWaves or 1) then
            if not cs.escBaseRound then
                cs.escBaseRound = escalateRoundFor(P, party)
                cs.escTier, cs.escSlotDone = 1, {}
            end
            if not (cs.escQuietUntil and round <= cs.escQuietUntil) then
                local slot, chance = RoundEscNextSlot(P, cs.escTier, round, cs.escBaseRound, cs.escSlotDone)
                if slot then
                    cs.escSlotDone[slot] = true
                    rolls = rolls + 1
                    local wins = RoundEscWindowRounds(P, cs.escTier, cs.escBaseRound)
                    local roll = rollFn(chance)
                    if roll <= chance then
                        local tier = cs.escTier
                        local strength
                        if tier == 1 then strength = RoundEscSizeFor(P, round); cs.escBaseStrength = strength
                        else strength = RoundEscStrength(cs.escBaseStrength, tier, { 1, 2, 3 }) end
                        cs.escWaves = tier
                        local grace = RoundEscGrace(P, round, cs.escLastRound)
                        cs.escLastRound = round
                        cs.escQuietUntil = round + grace
                        cs.escTier, cs.escSlotDone = tier + 1, {}
                        cs.escBaseRound = cs.escQuietUntil
                        if cs.escTier <= (P.escMaxWaves or 1) then cs.nudgeAt = round + 1 end
                        waves[#waves + 1] = { tier = tier, round = round, strength = strength,
                                             grace = grace, quietUntil = cs.escQuietUntil }
                    elseif slot >= #wins then
                        cs.escTier = (P.escMaxWaves or 1) + 1     -- ladder over
                    end
                end
            end
        end
    end
    return waves, nudges, rolls
end
-- party 8 on baseline: anchor 6 -> tier-1 windows rounds 4 / 6 / 8
local hit = function () return 1 end
local a, aN, aRolls = ladderRun(LP, 8, hit, 40)
check("all-hits ladder = exactly escMaxWaves waves", #a == 3, #a)
check("tiers land in order 1/2/3", a[1].tier == 1 and a[2].tier == 2 and a[3].tier == 3)
check("free timeslot pauses the next tier (4 -> quiet 8 -> 10 -> quiet 16 -> 18)",
      a[1].round == 4 and a[2].round == 10 and a[3].round == 18, a[2].round)
check("sizes ramp 20 / 40 / 60 percent",
      a[1].strength == 20 and a[2].strength == 40 and a[3].strength == 60, a[2].strength)
check("grace follows the interval the fight just showed",
      a[1].grace == 4 and a[2].grace == 6 and a[3].grace == 8, a[2].grace)
check("nudge lands the round after each wave but the last",
      #aN == 2 and aN[1] == 5 and aN[2] == 11, #aN)
check("each tier stops rolling once it has landed", aRolls == 3, aRolls)
-- never a hit: three rolls, then the fight is escalation-free forever
local miss = function () return 100 end
local b, bN, bRolls = ladderRun(LP, 8, miss, 40)
check("missing every tier-1 window ends the ladder (no waves at all)",
      #b == 0 and bRolls == 3, bRolls)
check("a tier that never landed cannot open the next one",
      #b == 0 and #bN == 0)
-- only the 50% window hits: the wave lands late and therefore lands big
local late = function (chance) return chance >= 50 and 1 or 100 end
local c = ladderRun(LP, 8, late, 45)
check("a late hit lands in the last window and sizes at 40%",
      #c >= 1 and c[1].round == 8 and c[1].strength == 40,
      tostring(c[1] and c[1].round))
check("and its tiers follow off the later timeslot (21 then 39)",
      #c == 3 and c[2].round == 21 and c[3].round == 39
      and c[2].strength == 80 and c[3].strength == 120, tostring(c[2] and c[2].round))
-- a 4-character party: the whole ladder drifts three rounds later
local d = ladderRun(LP, 4, hit, 60)
check("party 4 anchors at 10 -> its first window is round 8", d[1].round == 8, d[1].round)
check("and it sizes bigger for landing that late (40%)", d[1].strength == 40, d[1].strength)
check("no ladder window rolls before round 3 (the opening wave owns rounds 1-2)",
      RoundEscNextSlot(BASE, 1, 1, 3, {}) == nil
      and (RoundEscNextSlot(BASE, 1, 3, 3, {})) == 2
      and (RoundEscNextSlot({ escalate = 10, escWindowFloor = 6 }, 1, 8, 6, {})) == 2)
check("honour + party 9 opens two rounds earlier than baseline",
      (function ()
          local h = ladderRun({ escalate = 8, escalateFloor = 3, escMaxWaves = 3, escCap = 60 }, 9, hit, 40)
          -- anchor 3: the round-1 window is clamped away, so the ladder starts in round 3
          return escalateRoundFor(HON, 9) == 3 and h[1].round == 3 and h[1].strength == 20
      end)())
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
