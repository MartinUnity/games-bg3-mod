-- Combat-round clock (server side). Ext.Require'd AFTER Common.lua, BEFORE Chaos.lua.
--
-- v3.83, owner spec: reinforcements must ARRIVE at a ROUND instead of the instant combat
-- starts (win fast and they never show), and a drawn-out fight needs its own escalating
-- danger. Both need a round number, which the engine may or may not give us:
--
--   event CombatRoundStarted((GUIDSTRING)_CombatGuid, (INTEGER)_Round)   (arity 2)
--   event TurnStarted((GUIDSTRING)_Object)                               (arity 1)
--
-- Both are declared in every story_header.div (Shared + Gustav/GustavX, SharedDev), but NO
-- vanilla goal uses CombatRoundStarted, so nothing proves it FIRES on this build. Hence the
-- clock runs TWO sources and reports which one is live (log per combat, printable with
-- !chaos_rounds): the engine event when it arrives, otherwise turns/ combatants. The first
-- playtest settles it from the log; if "source osiris" shows up, the turn estimate is dead
-- code kept as insurance.
--
-- Round numbers are never trusted: the first CombatRoundStarted seen for a combat becomes
-- "round 1" (0- vs 1-based is unknowable from the header).
--
-- Landmines respected: no `os` global (RNG = math.random), SE objects never compared to nil
-- (everything here is strings/numbers), listeners wrapped so a throw cannot kill the clock.

local clock = {}      -- combatGuid -> { round, roundBase, source, turns, participants, ended }
local order = {}      -- insertion order, so the cap evicts the oldest
local subs = {}       -- fn(combatId, round, ended) - Chaos.lua drives its policy from here

local MAX_CLOCKS = 40

local function clockFor(combatId)
    if not combatId or combatId == "" then return nil end
    local st = clock[combatId]
    if not st then
        while #order >= MAX_CLOCKS do
            local old = table.remove(order, 1)
            clock[old] = nil
        end
        st = { round = 1, roundBase = nil, source = "start", turns = 0,
               participants = 0, ended = false }
        clock[combatId] = st
        order[#order + 1] = combatId
    end
    return st
end

-- the single open combat, for attributing TurnStarted events. nil when there is none or
-- when two fights are live at once (wild aggro during a battle) - guessing wrong there
-- would move both clocks, so we rather stall and say so once.
local ambiguousLogged = false
local function openCombat()
    local found, n = nil, 0
    for id, st in pairs(clock) do
        if not st.ended then n = n + 1; found = id end
    end
    if n == 1 then return found end
    if n > 1 and not ambiguousLogged then
        ambiguousLogged = true
        log("round clock:", n, "combats open at once - the turn-derived estimate stalls")
    end
    return nil
end

local function notify(combatId, st)
    for _, fn in ipairs(subs) do
        local ok, err = pcall(fn, combatId, st.round, st.ended)
        if not ok then log("round listener threw:", err) end
    end
end

-- monotonic: only ever move forward; notify on every step, so a jump that crosses the
-- escalation window still rolls once per round (Chaos.lua wants per-round rolls, not one)
local function advance(combatId, st, to, why)
    if not to or to <= st.round then return end
    while st.round < to do
        st.round = st.round + 1
        log("round clock:", combatId, "-> round", st.round, "(" .. why .. ")",
            st.participants > 0 and ("participants " .. st.participants) or "")
        notify(combatId, st)
        if st.ended then break end
    end
end

-- public: subscribe to round changes (registered at load by Chaos.lua)
function RoundsSubscribe(fn)
    subs[#subs + 1] = fn
end

-- public: current round for a combat (1 before anything fires), nil for unknown combats
function RoundsCurrent(combatId)
    local st = clock[combatId]
    return st and st.round or nil
end

function RoundsSource(combatId)
    local st = clock[combatId]
    return st and st.source or "unknown"
end

-- public: did this combat already end? The wave delivery runs on a short timer, so the
-- fight can be over by the time it fires - nobody gets dropped into a finished battle.
function RoundsEnded(combatId)
    local st = combatId and clock[combatId] or nil
    return st ~= nil and st.ended == true
end

-- public: drive the clock by hand (the !chaos_round probe - test round-gated features
-- without fighting ten rounds)
function RoundsTick(combatId, steps)
    local st = clock[combatId]
    if not st then return nil end
    advance(combatId, st, st.round + math.max(1, tonumber(steps) or 1), "!chaos_round")
    return st.round
end

-- ---------------------------------------------------------------------------
-- long-fight escalation formula (owner spec, v3.83)
--
-- From round P.escalate, every round adds rand(escMin, escMax) to an accumulator that rolls
-- under 1d100. On a hit the wave's STRENGTH is rand(strMin, strMax) + that same accumulator,
-- capped at P.escCap - i.e. the fight not only gets likelier the longer it drags on, it gets
-- bigger, up to a ceiling. Pure function: state in, roll out, RNG injectable so a harness can
-- drive it (Chaos.lua owns when to call it and what to spawn with the result).
-- ---------------------------------------------------------------------------
function RoundEscRoll(st, P, rnd)
    rnd = rnd or math.random
    if not st or not P or not P.escalate or P.escalate <= 0 then return nil end
    local escMin, escMax = P.escMin or 5, P.escMax or 10
    local strMin, strMax = P.escStrMin or 20, P.escStrMax or 40
    local add = rnd(escMin, escMax)
    st.chance = (st.chance or 0) + add
    local roll = rnd(1, 100)
    local out = { add = add, chance = st.chance, roll = roll, hit = roll <= st.chance }
    if out.hit then
        out.strength = math.min(P.escCap or 60, rnd(strMin, strMax) + st.chance)
        st.chance = 0     -- the clock pays out and resets
    end
    return out
end

-- one-line snapshot for !chaos_rounds (and !chaos_status)
function RoundsStatus()
    local n = 0
    local parts = {}
    for _, id in ipairs(order) do
        local st = clock[id]
        if st and not st.ended then
            n = n + 1
            parts[#parts + 1] = ("round %d (%s, %d turns, %d participants)"):format(
                st.round, st.source, st.turns, st.participants)
        end
    end
    return string.format("rounds: %d open combat(s)%s", n,
        n > 0 and (" - " .. table.concat(parts, " | ")) or "")
end

-- listeners ------------------------------------------------------------------
pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        -- the Lua state resets on load anyway (vendor doc "Persistence"); this is for the
        -- case where it does not, so a restored combat cannot inherit a stale round number
        clock, order, ambiguousLogged = {}, {}, false
    end)

    Ext.Osiris.RegisterListener("CombatStarted", 1, "after", function (combatId)
        local st = clockFor(combatId)
        if not st then return end
        -- snapshot who is fighting; the combat DB is often still filling at CombatStarted
        -- (same lag the wave code works around), so it is re-read on the first turn too
        st.participants = #factGuids("DB_Is_InCombat", 2)
        log("round clock opened for", combatId, "- participants", st.participants)
    end)

    Ext.Osiris.RegisterListener("CombatRoundStarted", 2, "after", function (combatId, round)
        local st = clockFor(combatId)
        if not st then return end
        local r = tonumber(round)
        if not r then
            log("CombatRoundStarted gave a non-number round:", tostring(round))
            return
        end
        if not st.roundBase then
            st.roundBase = r
            log("CombatRoundStarted IS FIRING - raw round", r, "treated as round 1")
        end
        st.source = "osiris"
        advance(combatId, st, 1 + (r - st.roundBase), "CombatRoundStarted raw " .. r)
    end)

    Ext.Osiris.RegisterListener("TurnStarted", 1, "after", function (object)
        if object == nil or object == "" then return end
        local id = openCombat()
        if not id then return end
        local st = clock[id]
        st.turns = st.turns + 1
        if st.source == "osiris" then return end   -- the engine knows better than we do
        if st.participants < 1 then
            st.participants = #factGuids("DB_Is_InCombat", 2)
        end
        -- BG3 groups initiative per side, so "turns / participants" only lands near the
        -- truth on average; it is a fallback for gating, not a scoreboard.
        local p = st.participants > 0 and st.participants or 8
        st.source = "turns"
        advance(id, st, math.floor(st.turns / p) + 1, "turn " .. st.turns .. "/" .. p)
    end)

    Ext.Osiris.RegisterListener("CombatEnded", 1, "after", function (combatId)
        local st = clock[combatId]
        if not st then return end
        st.ended = true
        notify(combatId, st)
    end)
end)

-- !chaos_rounds: is the round clock live, and which source drives it?
Ext.RegisterConsoleCommand("chaos_rounds", function ()
    log(RoundsStatus())
end)

-- !chaos_round [n]: push the clock of the open combat n rounds (default 1) without
-- fighting them - drives round-gated waves/escalation for testing.
Ext.RegisterConsoleCommand("chaos_round", function (_, steps)
    local id = openCombat()
    if not id then log("chaos_round: no single open combat to advance"); return end
    local n = RoundsTick(id, steps)
    log("chaos_round:", id, "clock now at round", n, "(synthetic - the engine is unaffected)")
end)

log("Rounds.lua loaded (combat round clock; source pending first CombatRoundStarted)")
