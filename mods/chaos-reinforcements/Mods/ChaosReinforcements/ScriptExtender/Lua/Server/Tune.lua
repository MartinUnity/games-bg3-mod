-- Chaos LIVE TUNING (server side). Ext.Require'd after Common.lua + Toggle.lua.
--
-- Owner request 2026-12-08: the reinforcement waves (opening wave / second wave / escalation
-- ladder) still need balancing, and every attempt used to cost "stop game -> edit stats ->
-- pack -> relaunch -> walk back to the fight" (5+ min, mostly load screens). This file puts the
-- hot numbers behind the settings panel (v3.91): one shout per knob, cast = one step up, wraps
-- back to the lowest value after the highest, plus a Revert-to-defaults shout.
--
-- Why this is cheap to build: EVERY wave decision re-reads diffProfile() (Common.lua:218) at roll
-- time - Chaos.lua/Wild.lua/Rounds.lua never cache it - so wrapping that ONE function changes the
-- whole engine mid-fight, next roll onward. No stats repack, no restart.
--
-- Two tuning rules worth remembering:
--  * raising `reinforce` WITHOUT raising `chanceCap` does nothing - v3.90 clamps the opening roll
--    (and its miss-stack ratchet) at chanceCap, so the chance knob scales both.
--  * the ladder percentages live as locals in Rounds.lua (ESC_PCT1/ESC_PCTN); they are exported
--    there as ESC_PCT1_DEFAULT/ESC_PCTN_DEFAULT and the odds knob re-publishes them as
--    P.escW1/P.escWN, which RoundEscNextSlot already prefers over its own defaults.
--
-- Scope agreed with the owner: knobs are FACTORS on the current difficulty profile, so the whole
-- difficulty ladder stays intact and switching difficulty gives untouched vanilla numbers again.
-- Values persist across restarts (Ext.IO.SaveFile) and every value is printed on the load log and
-- by !chaos_status, so nothing is silently off.

TUNE_KNOBS = {
    -- order = shout order on the action bar
    chance = {
        label = "wave chance", spell = "Shout_CHAOS_TuneChance",
        values = { 0.5, 0.75, 1, 1.25, 1.5, 1.75 },      -- factors of the tier's `reinforce`
    },
    round = {
        label = "arrival round", spell = "Shout_CHAOS_TuneRound",
        values = { 1, 2, 3, 4, 5, 6 },                    -- absolute rounds
    },
    ladder = {
        label = "escalation waves", spell = "Shout_CHAOS_TuneLadder",
        values = { 0, 1, 2, 3, 4, 5 },                    -- ladder length (0 = no escalation)
    },
    odds = {
        label = "ladder odds", spell = "Shout_CHAOS_TuneOdds",
        values = { 0.5, 0.75, 1, 1.25, 1.5, 2 },          -- factors of the window percentages
    },
    size = {
        label = "wave size", spell = "Shout_CHAOS_TuneSize",
        values = { 0.5, 0.75, 1, 1.25, 1.5, 1.75 },       -- factors of the tier's `budgetMul`
    },
}
TUNE_RESET_SPELL = "Shout_CHAOS_TuneReset"
TUNE_FILE = "ChaosReinforcements.tune"

-- knob id -> chosen index (1..#values); absent = the profile default for that tier.
-- Per tier, so a Tactician session never bends Honour's numbers (owner decision).
TUNE = {}

-- absolute knobs: which index a tier's own value sits on (nearest at or above); absent for
-- factor knobs, whose default is the factor 1.
local ABS_DEFAULT_KEY = { round = "waveRound", ladder = "escMaxWaves" }

local function baseProfile(tier)
    return DIFF_PROFILES[tier] or DIFF_PROFILES.baseline
end

local function defaultIndex(tier, knob)
    local spec = TUNE_KNOBS[knob]
    local key = ABS_DEFAULT_KEY[knob]
    if not key then
        for i, v in ipairs(spec.values) do if v == 1 then return i end end
        return 1
    end
    local want = baseProfile(tier)[key]
    if want == nil then return 1 end
    local best, bestD = 1, nil
    for i, v in ipairs(spec.values) do
        local d = math.abs(v - want)
        if bestD == nil or d < bestD then best, bestD = i, d end
    end
    return best
end

local function chosenIndex(tier, knob)
    return (TUNE[tier] and TUNE[tier][knob]) or defaultIndex(tier, knob)
end

local function num(v)
    if v == nil then return "?" end
    if math.floor(v) == v then return tostring(v) end
    local s = ("%.2f"):format(v):gsub("0+$", "")
    if s:sub(-1) == "." then s = s:sub(1, -2) end
    return s
end

local function valueText(tier, knob)
    local spec = TUNE_KNOBS[knob]
    local idx = chosenIndex(tier, knob)
    local factor = spec.values[idx]
    if ABS_DEFAULT_KEY[knob] then
        return num(factor)
    end
    if knob == "chance" then
        return num(math.max(5, math.floor((baseProfile(tier).reinforce or 30) * factor + 0.5))) .. "%"
    end
    if knob == "odds" then
        -- a scale on the ladder window percentages, not on a profile number of its own
        return num(factor) .. "x"
    end
    return num((baseProfile(tier).budgetMul or 1) * factor) .. "x"
end

-- one line, all knobs: "chance 38% | round 3 | waves 3 | odds 1x | size 1.25x" with `*` on the
-- ones the owner has bent. Used by the panel-open toast, !chaos_tune and the load log.
function tuneSummaryLine(tier)
    tier = tier or difficultyTier()
    local parts = {}
    for _, knob in ipairs({ "chance", "round", "ladder", "odds", "size" }) do
        local mark = (TUNE[tier] and TUNE[tier][knob]) and "*" or ""
        parts[#parts + 1] = TUNE_KNOBS[knob].label .. " " .. mark .. valueText(tier, knob)
    end
    return table.concat(parts, " | ")
end

-- merged view of the profile (rebuilt only when a knob moves) -------------------
local merged = {}

local function buildMerged(tier)
    local P = baseProfile(tier)
    local t = TUNE[tier]
    if not t or not next(t) then return nil end
    local Q = {}
    for k, v in pairs(P) do Q[k] = v end

    if t.chance then
        local f = TUNE_KNOBS.chance.values[t.chance]
        Q.reinforce = math.max(5, math.floor((P.reinforce or 30) * f + 0.5))
        -- the opening roll is clamped by chanceCap (v3.90) - scale it too or the knob is dead
        Q.chanceCap = math.max(5, math.floor((P.chanceCap or 33) * f + 0.5))
    end
    if t.size then
        Q.budgetMul = (P.budgetMul or 1) * TUNE_KNOBS.size.values[t.size]
    end
    if t.round then
        Q.waveRound = TUNE_KNOBS.round.values[t.round]
    end
    if t.ladder then
        Q.escMaxWaves = TUNE_KNOBS.ladder.values[t.ladder]
    end
    if t.odds then
        local f = TUNE_KNOBS.odds.values[t.odds]
        local src1 = P.escW1 or ESC_PCT1_DEFAULT or { 8, 30, 50 }
        local srcN = P.escWN or ESC_PCTN_DEFAULT or { 25, 50 }
        Q.escW1, Q.escWN = {}, {}
        for i, v in ipairs(src1) do Q.escW1[i] = math.floor(v * f + 0.5) end
        for i, v in ipairs(srcN) do Q.escWN[i] = math.floor(v * f + 0.5) end
    end
    return Q
end

-- THE hook: every consumer (Chaos.lua reinforce/escalation, Wild.lua heartbeat, Rounds.lua
-- ladder) calls diffProfile() at decision time, so retuning lands on the next roll.
local baseDiffProfile = diffProfile
function diffProfile()
    local tier = difficultyTier()
    local t = TUNE[tier]
    if not t or not next(t) then return baseDiffProfile() end
    if not merged[tier] then merged[tier] = buildMerged(tier) end
    return merged[tier]
end

-- persistence ("tier:knob=idx,knob=idx" per tuned tier) -------------------------
local function persist()
    local lines = {}
    for tier, t in pairs(TUNE) do
        local kv = {}
        for knob, idx in pairs(t) do kv[#kv + 1] = knob .. "=" .. idx end
        if #kv > 0 then
            table.sort(kv)
            lines[#lines + 1] = tier .. ":" .. table.concat(kv, ",")
        end
    end
    local ok, err = pcall(Ext.IO.SaveFile, TUNE_FILE, table.concat(lines, ";"))
    if not ok then log("tune: SaveFile threw:", tostring(err)) end
end

local function restore()
    local ok, text = pcall(Ext.IO.LoadFile, TUNE_FILE)
    if not ok then
        log("tune: LoadFile threw:", tostring(text))
        return
    end
    if type(text) ~= "string" or text == "" then return end
    for line in text:gmatch("[^;]+") do
        local tier, body = line:match("^([%w_]+):(.+)$")
        if tier and TUNE_KNOBS then
            TUNE[tier] = TUNE[tier] or {}
            for knob, idx in body:gmatch("(%w+)=(%d+)") do
                local spec = TUNE_KNOBS[knob]
                local i = tonumber(idx)
                if spec and i and i >= 1 and i <= #spec.values then
                    TUNE[tier][knob] = i
                else
                    log("tune: dropped unknown knob/value in the settings file:", knob, idx)
                end
            end
        end
    end
    merged = {}
    for tier, t in pairs(TUNE) do
        if next(t) then log("tune: restored", tier, "->", tuneSummaryLine(tier)) end
    end
end

local function markChanged(tier)
    merged[tier] = nil
    if TUNE[tier] and not next(TUNE[tier]) then TUNE[tier] = nil end
    persist()
end

-- the shout behaviour: one step up, wrap to the low end -------------------------
local function stepKnob(knob, caster)
    local tier = difficultyTier()
    local spec = TUNE_KNOBS[knob]
    if not spec then return end
    local cur = chosenIndex(tier, knob)
    local nxt = cur % #spec.values + 1
    if nxt == defaultIndex(tier, knob) then
        if TUNE[tier] then TUNE[tier][knob] = nil end
    else
        TUNE[tier] = TUNE[tier] or {}
        TUNE[tier][knob] = nxt
    end
    markChanged(tier)
    local tuned = TUNE[tier] and TUNE[tier][knob] ~= nil
    log("tune:", knob, "->", valueText(tier, knob), tuned and "(tuned)" or "(profile default)",
        caster and ("cast by " .. tostring(caster)) or "(console)")
    Announce("Chaos " .. spec.label .. ": " .. valueText(tier, knob)
        .. (tuned and " [tuned]" or " [default]") .. " - " .. tuneSummaryLine(tier))
end

local function resetTune(caster)
    local tier = difficultyTier()
    if not (TUNE[tier] and next(TUNE[tier])) then
        log("tune: nothing to revert for", tier)
        Announce("Chaos: no tuning active - " .. tier .. " defaults already in use")
        return
    end
    TUNE[tier] = nil
    markChanged(tier)
    log("tune: reverted to", tier, "defaults", caster and ("(cast by " .. tostring(caster) .. ")") or "")
    Announce("Chaos: tuning reverted to " .. tier .. " defaults - " .. tuneSummaryLine(tier))
end

-- spell -> knob dispatch --------------------------------------------------------
local SPELL_TO_KNOB = {}
for knob, spec in pairs(TUNE_KNOBS) do SPELL_TO_KNOB[spec.spell] = knob end

pcall(function ()
    Ext.Osiris.RegisterListener("CastedSpell", 5, "after", function (caster, spell)
        spell = tostring(spell)
        if spell == TUNE_RESET_SPELL then
            resetTune(caster)
            return
        end
        local knob = SPELL_TO_KNOB[spell]
        if knob then stepKnob(knob, caster) end
    end)

    Ext.Events.SessionLoaded:Subscribe(function ()
        restore()
        log("tune: loaded knobs " .. tuneSummaryLine() .. " (difficulties tuned:",
            (function ()
                local n = 0
                for tier, t in pairs(TUNE) do if next(t) then n = n + 1 end end
                return n
            end)() .. ")")
    end)
end)

-- !chaos_tune - the console route: lists, steps, sets and reverts the same knobs the
-- shouts drive, so the numbers can also be set exactly (a shout only steps).
Ext.RegisterConsoleCommand("chaos_tune", function (cmd, knob, value)
    local tier = difficultyTier()
    if not knob then
        log("tune (" .. tier .. "):", tuneSummaryLine(tier))
        log("usage: !chaos_tune <chance|round|ladder|odds|size> [index] " ..
            "(no index = one step up, wraps) | !chaos_tune reset")
        for k, spec in pairs(TUNE_KNOBS) do
            log("  ", k, "= " .. spec.label .. ":", table.concat(spec.values, " / "),
                "(default index " .. defaultIndex(tier, k) .. ")")
        end
        return
    end
    if knob == "reset" then resetTune(nil) return end
    if not TUNE_KNOBS[knob] then
        log("tune: unknown knob", knob, "- try chance|round|ladder|odds|size|reset")
        return
    end
    if value == nil then
        stepKnob(knob, nil)
        return
    end
    local idx = tonumber(value)
    local spec = TUNE_KNOBS[knob]
    if not idx or idx < 1 or idx > #spec.values then
        log("tune:", knob, "index must be 1-" .. #spec.values, "(",
            table.concat(spec.values, " / "), ")")
        return
    end
    if idx == defaultIndex(tier, knob) then
        if TUNE[tier] then TUNE[tier][knob] = nil end
    else
        TUNE[tier] = TUNE[tier] or {}
        TUNE[tier][knob] = idx
    end
    markChanged(tier)
    log("tune:", knob, "set to index", idx, "=", valueText(tier, knob))
end)
Ext.RegisterConsoleCommand("chaos_tune_next", function (cmd, knob)
    if not TUNE_KNOBS[knob] then
        log("usage: !chaos_tune_next chance|round|ladder|odds|size")
        return
    end
    stepKnob(knob, nil)
end)
