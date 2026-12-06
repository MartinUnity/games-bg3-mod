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
        -- re-count who is fighting: DB_Is_InCombat is still filling at CombatStarted (the
        -- same lag the wave code works around), and summons/deaths move it mid-fight
        local live = #factGuids("DB_Is_InCombat", 2)
        if live > 0 then st.participants = live end
        log("round clock:", combatId, "-> round", st.round, "(" .. why .. ")",
            st.participants > 0 and ("in combat " .. st.participants) or "")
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
-- when the escalation clock opens (v3.83.3, owner: "the grace period is sized for a
-- 4-character party and we run 8-9"). P.escalate is the party-4 BASE (8/7/6
-- baseline->honour); every character past PARTY_BASELINE shortens the wait by one round,
-- never below P.escalateFloor. Baseline: party 4 -> round 8, party 8 -> round 4,
-- party 9+ -> floor 4. Only the START moves - the accumulator still has to pay out
-- (rand(escMin,escMax) per round against 1d100), so an early window means more rolls, not
-- a guaranteed wave.
-- ---------------------------------------------------------------------------
PARTY_BASELINE = 4
function escalateRoundFor(P, party)
    if not P or not P.escalate or P.escalate <= 0 then return nil end
    local over = math.max(0, (tonumber(party) or PARTY_BASELINE) - PARTY_BASELINE)
    return math.max(P.escalateFloor or 4, P.escalate - over * (P.escalatePerParty or 1))
end

-- ---------------------------------------------------------------------------
-- escalation LADDER (v3.84, owner: "trigger this at later intervals at increasingly higher
-- budgets to put a real timer on fight duration... but allow longer fights without them
-- being constantly interrupted"). Two pure helpers, driven by Chaos.lua:
--
--   RoundEscGrace   - the free timeslot after a wave lands: as many rounds as the last wave
--                     took to arrive (rounds since the previous wave, or since combat start
--                     for the first one), never below P.escalateFloor. Owner's example:
--                     window opens round 4, wave lands round 4 -> grace 4 -> rounds 5-8 are
--                     safe, rolls resume round 9.
--   RoundEscStrength- tier N's budget is tierMul[N] x the strength of the wave that landed
--                     first (owner: x1, x2, x3 of what actually showed up, so the ladder
--                     stays proportional to how big the first escalation was).
-- ---------------------------------------------------------------------------
function RoundEscGrace(P, round, lastRound)
    return math.max(P.escalateFloor or 4, (round or 0) - (lastRound or 0))
end

function RoundEscStrength(baseStrength, tier, tierMul)
    local mul = (tierMul and tierMul[tier]) or tier or 1
    return math.floor((baseStrength or 0) * mul)
end

-- ---------------------------------------------------------------------------
-- long-fight escalation formula (owner spec, v3.83; size retuned v3.83.3)
--
-- From the escalation window every round adds rand(escMin, escMax) to an accumulator that
-- rolls under 1d100. On a hit the wave's STRENGTH is rand(strMin, strMax)% + HALF that
-- accumulator, capped at P.escCap. Half, not the whole thing (owner call 2026-12-06): a hit
-- typically lands 3-5 rounds into the window, so the full accumulator (20-45) pushed
-- strength onto the ceiling nearly always and the "slow tail end" wording was unreachable.
-- The trigger still rolls against the FULL accumulator - only the size ramp is softer.
-- Pure function: state in, roll out, RNG injectable so a harness can drive it (Chaos.lua owns
-- when to call it and what to spawn with the result).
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
        out.strength = math.min(P.escCap or 60, rnd(strMin, strMax) + math.floor(st.chance / 2))
        st.chance = 0     -- the clock pays out and resets
    end
    return out
end

-- one-line snapshot for !chaos_rounds (and !chaos_status). Vocabulary matters here (owner
-- playtest 2026-12-06): `round` is the ENGINE round (raw = the number the event itself
-- carried, normalized so the first one seen = 1); `turn events` is how many characters have
-- begun a turn, counted for information only once the engine drives; `in combat N` is the
-- live DB_Is_InCombat count for this fight.
function RoundsStatus()
    local n = 0
    local parts = {}
    for _, id in ipairs(order) do
        local st = clock[id]
        if st and not st.ended then
            n = n + 1
            local live = #factGuids("DB_Is_InCombat", 2)
            parts[#parts + 1] = ("round %d [%s%s] %d turn events, %d in combat"):format(
                st.round, st.source,
                st.rawRound ~= nil and (" raw " .. tostring(st.rawRound)) or "",
                st.turns, live > 0 and live or st.participants)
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
            log("CombatRoundStarted IS FIRING - raw round", r, "treated as round 1",
                "(combat", combatId, ")")
        end
        st.source = "osiris"
        st.rawRound = r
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

-- !chaos_rounds: is the round clock live, which source drives it, and what is the
-- reinforcement engine doing with those rounds (Chaos.lua's ChaosRoundsDebug)
Ext.RegisterConsoleCommand("chaos_rounds", function ()
    log(RoundsStatus())
    if ChaosRoundsDebug then log(ChaosRoundsDebug()) end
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
