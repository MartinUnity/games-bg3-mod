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
-- the escalation ANCHOR round (v3.85). P.escalate is the anchor for a party of
-- PARTY_BASELINE (10/9/8 baseline->honour); each character past the baseline pulls it one
-- round earlier, never below P.escalateFloor. Baseline: party 4 -> round 10, party 8 -> 6,
-- party 9 -> 5. The anchor is where the MIDDLE roll window sits, so an 8-character party has
-- its first (small) chance in round 4, a real one in round 6 and its best one in round 8.
-- ---------------------------------------------------------------------------
PARTY_BASELINE = 4
function escalateRoundFor(P, party)
    if not P or not P.escalate or P.escalate <= 0 then return nil end
    local over = math.max(0, (tonumber(party) or PARTY_BASELINE) - PARTY_BASELINE)
    return math.max(P.escalateFloor or 4, P.escalate - over * (P.escalatePerParty or 1))
end

-- ---------------------------------------------------------------------------
-- escalation LADDER (v3.84 ladder; v3.85 swapped the accumulator for fixed roll WINDOWS -
-- owner: "almost guaranteed around round 8-9... there should always be a chance it will
-- [not] happen"). A cumulative accumulator that rolls every round becomes certain whatever
-- cap sits on it - 75% a round over six rounds is 99.9% - so the ladder now gets a handful
-- of fixed rolls and is then SPENT for this fight:
--
--   tier 1: three rolls around the anchor (anchor-2, anchor, anchor+2)
--   tier 2+: two rolls after the free timeslot (+2, +5)
--   miss every window of a tier and the ladder is over, because tier N needs tier N-1 to
--   have landed (owner) - so a long fight genuinely can stay escalation-free.
--
-- The percentages are the owner's curve (8/30/50 for tier 1, 25/50 later) and each one is
-- clamped by P.escChanceCap (75), so no single roll is ever certain.
--
--   RoundEscNextSlot    - which window (if any) is due this round, and its chance
--   RoundEscWindowRounds- the tier's window rounds, for !chaos_rounds
--   RoundEscSizeFor     - tier-1 size: later = bigger (20% + 5% a round from round 4, cap
--                         P.escCap). v3.85 replaced "half the accumulator" as the size
--                         driver, because the accumulator is gone; "the longer they stall
--                         the worse it gets" carries the same meaning
--   RoundEscGrace       - the free timeslot after a wave lands (unchanged since v3.84)
--   RoundEscStrength    - tier N = tierMul[N] x the tier-1 wave that landed (unchanged)
-- ---------------------------------------------------------------------------
local ESC_OFFS1 = { -2, 0, 2 }        -- tier 1 windows, relative to the anchor
local ESC_OFFSN = { 2, 5 }            -- tier 2+ windows, relative to the quiet timeslot end
local ESC_PCT1 = { 8, 30, 50 }        -- the owner's curve
local ESC_PCTN = { 25, 50 }
-- exported for the live tuning layer (Tune.lua scales these into P.escW1 / P.escWN, which
-- RoundEscNextSlot prefers over the locals above) - single source of truth stays here
ESC_PCT1_DEFAULT, ESC_PCTN_DEFAULT = ESC_PCT1, ESC_PCTN
local ESC_STR_ANCHOR, ESC_STR_BASE, ESC_STR_PER_ROUND = 4, 20, 5

-- Pure: the earliest unspent window whose round has passed (">=" so a fast-forwarded clock
-- via !chaos_round still catches windows it jumped over). `done` is the caller's per-tier
-- bookkeeping and is never mutated here. baseRound = the anchor for tier 1, the quiet
-- timeslot end for later tiers. Returns (slot, chance) or nil when no window is due.
-- NOTE nil means "nothing due (yet)", NOT "this tier is over" - the caller decides that when
-- the LAST window of a tier rolls and misses (slot == #windows), which is what keeps the
-- ladder from ending after its first miss.
function RoundEscNextSlot(P, tier, round, baseRound, done)
    if not baseRound or not round then return nil end
    local first = (tier or 1) <= 1
    local offs = first and ESC_OFFS1 or ESC_OFFSN
    local pct = first and ((P and P.escW1) or ESC_PCT1) or ((P and P.escWN) or ESC_PCTN)
    local cap = (P and P.escChanceCap) or 75
    -- no ladder roll in the opening rounds: the warned opening wave already lands on round
    -- 2-3, and a ladder wave before it would read as one huge arrival, not a second lever
    local wf = (P and P.escWindowFloor) or 3
    for i = 1, #offs do
        local wr = baseRound + offs[i]
        if wr >= wf and not (done and done[i]) and round >= wr then
            return i, math.min(cap, pct[i] or 50)
        end
    end
    return nil
end

function RoundEscWindowRounds(P, tier, baseRound)
    if not baseRound then return {} end
    local offs = (tier or 1) <= 1 and ESC_OFFS1 or ESC_OFFSN
    local out = {}
    for i = 1, #offs do out[i] = baseRound + offs[i] end
    return out
end

function RoundEscSizeFor(P, round)
    local per = (P and P.escStrPerRound) or ESC_STR_PER_ROUND
    local base = (P and P.escStrBase) or ESC_STR_BASE
    return math.min((P and P.escCap) or 60,
                    base + per * math.max(0, (round or ESC_STR_ANCHOR) - ESC_STR_ANCHOR))
end

function RoundEscGrace(P, round, lastRound)
    return math.max(P.escalateFloor or 4, (round or 0) - (lastRound or 0))
end

function RoundEscStrength(baseStrength, tier, tierMul)
    local mul = (tierMul and tierMul[tier]) or tier or 1
    return math.floor((baseStrength or 0) * mul)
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
