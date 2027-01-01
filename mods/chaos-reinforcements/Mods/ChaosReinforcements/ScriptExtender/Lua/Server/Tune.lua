-- Chaos LIVE TUNING (server side). Ext.Require'd after Common.lua + Toggle.lua.
--
-- v3.114 (obs #017 redesign): knobs remapped to the per-round trigger model.
-- Old model had: opening roll chance, arrival round, escalation ladder, ladder odds, wave size.
-- New model has: ceiling, ramp, minRound (grace), cooldownBudget, wave size.
-- The shout spells are unchanged (stats wiring intact); only their effects are remapped:
--   chance (Shout_CHAOS_TuneChance)  -> scales `ceiling`     (was: reinforce/chanceCap)
--   round  (Shout_CHAOS_TuneRound)   -> sets `minRound`       (was: waveRound)
--   ladder (Shout_CHAOS_TuneLadder)  -> scales `cooldownBudget` (was: escMaxWaves)
--   odds   (Shout_CHAOS_TuneOdds)    -> scales `ramp`         (was: escW1/escWN)
--   size   (Shout_CHAOS_TuneSize)    -> scales `budgetMul`    (unchanged)
--   nemesis (Shout_CHAOS_TuneNemesis) -> the nemesis party TIER (owner 2026-12-30):
--                                       positions are Easy / Normal / Hard / Off
--                                       (v4.8.1); Normal (the default) is the
--                                       playtested sweet spot, Off (v4.8.1, owner:
--                                       the beta tester must be able to switch the
--                                       team off without leaving the newest release)
--                                       makes Nemesis.lua fully inert. Read by
--                                       Nemesis.lua via TuneNemesisTier() at trigger
--                                       time - not merged into diffProfile() (the tier
--                                       drives nemesis-only constants, not wave fields).
--
-- v4.8.1 (owner 2026-12-30): the five WAVE shouts (TuneChance/TuneRound/TuneLadder/
-- TuneOdds/TuneSize) were REMOVED from the panel - they cluttered the spellbook.
-- Their knobs are untouched and stay fully drivable from the console (!chaos_tune /
-- !chaos_tune_next); only the CastedSpell dispatch lost those five spells. The panel
-- keeps Shout_CHAOS_TuneNemesis + Shout_CHAOS_TuneReset.
--
-- XP tier (owner 2026-01-01, beta-tester request, obs044): the "xp" knob below -
-- Shout_CHAOS_TuneXP cycles Full / Quarter / None - scales the KILL XP of the mobs
-- the engine spawns. Like the nemesis tier it is NOT a diffProfile() factor: the
-- semantics live in Server/XPTier.lua (XPReward GUID swaps), read via TuneXPTier().
-- Tier changes re-apply the swaps through the guarded XPOnTierChanged() hooks in
-- stepKnob / resetTune / the !chaos_tune console below.
--
-- Why this is cheap to build: EVERY wave decision re-reads diffProfile() at roll
-- time - Chaos.lua/Wild.lua never cache it - so wrapping that ONE function changes the
-- whole engine mid-fight, next roll onward. No stats repack, no restart.
--
-- Scope: knobs are FACTORS on the current difficulty profile, so the whole
-- difficulty ladder stays intact and switching difficulty gives untouched vanilla numbers again.
-- Values persist across restarts (Ext.IO.SaveFile) and every value is printed on the load log and
-- by !chaos_status, so nothing is silently off.

TUNE_KNOBS = {
    -- order = shout order on the action bar
    -- v4.8.1: the wave knobs lost their panel shouts (owner: clutter) - no `spell`
    -- field anymore, so the CastedSpell dispatch below skips them; the console
    -- commands drive them exactly as before.
    chance = {
        label = "ceiling",
        values = { 0.5, 0.75, 1, 1.25, 1.5, 1.75 },      -- factors of the tier's `ceiling`
    },
    round = {
        label = "grace round",
        values = { 1, 2, 3, 4, 5, 6 },                    -- absolute minRound
    },
    ladder = {
        label = "cooldown",
        values = { 0.5, 0.75, 1, 1.25, 1.5, 2 },          -- factors of `cooldownBudget`
    },
    odds = {
        label = "ramp",
        values = { 0.5, 0.75, 1, 1.25, 1.5, 2 },          -- factors of `ramp`
    },
    size = {
        label = "wave size",
        values = { 0.5, 0.75, 1, 1.25, 1.5, 1.75 },       -- factors of the tier's `budgetMul`
    },
    -- Nemesis party tier (owner 2026-12-30; v4.8.1 adds the OFF position so the beta
    -- tester can disable the team in-game). POSITION INDICES ARE PERSISTED in the tune
    -- file (nemesis=<idx>) - only ever APPEND new positions, never insert or reorder,
    -- or old settings files silently change meaning. The values column is a display
    -- anchor only (defaultIndex matches defaultValue against it); the actual
    -- bump/budget/ambush/pity/off semantics live in Nemesis.lua NEM_TIERS.
    -- defaultValue 0 = index 2 = Normal = current behavior = the playtested sweet spot.
    nemesis = {
        label = "nemesis tier", spell = "Shout_CHAOS_TuneNemesis",
        values = { -2, 0, 2, 0 }, defaultValue = 0,   -- idx 4 = Off (value unused)
        labels = { "Easy", "Normal", "Hard", "Off" },
    },
    -- XP tier (owner 2026-01-01, obs044; beta-tester request): kill XP of the mobs
    -- the engine spawns - Full (100%, default) / Quarter (25%, floor) / None (0%).
    -- POSITION INDICES ARE PERSISTED (xp=<idx>) - append-only, never reorder.
    -- The values column is a display anchor only (defaultIndex matches defaultValue
    -- against it); the actual semantics live in Server/XPTier.lua (tier GUID swaps),
    -- read via TuneXPTier() - not merged into diffProfile() like the wave knobs.
    xp = {
        label = "xp tier", spell = "Shout_CHAOS_TuneXP",
        values = { 1, 0.25, 0 }, defaultValue = 1,   -- idx 1 = Full = current behavior
        labels = { "Full", "Quarter", "None" },
    },
}
TUNE_RESET_SPELL = "Shout_CHAOS_TuneReset"
TUNE_FILE = "ChaosReinforcements.tune"

-- knob id -> chosen index (1..#values); absent = the profile default for that tier.
-- Per tier, so a Tactician session never bends Honour's numbers (owner decision).
TUNE = {}

-- absolute knobs: which index a tier's own value sits on (nearest at or above); absent for
-- factor knobs, whose default is the factor 1.
local ABS_DEFAULT_KEY = { round = "minRound" }

local function baseProfile(tier)
    return DIFF_PROFILES[tier] or DIFF_PROFILES.baseline
end

local function defaultIndex(tier, knob)
    local spec = TUNE_KNOBS[knob]
    if spec.defaultValue ~= nil then
        for i, v in ipairs(spec.values) do if v == spec.defaultValue then return i end end
    end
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
    if spec.labels then return spec.labels[idx] end
    if ABS_DEFAULT_KEY[knob] then
        return num(factor)
    end
    if knob == "chance" then
        return num(math.max(5, math.floor((baseProfile(tier).ceiling or 30) * factor + 0.5))) .. "%"
    end
    if knob == "ladder" then
        return num(math.max(5, math.floor((baseProfile(tier).cooldownBudget or 30) * factor + 0.5)))
    end
    if knob == "odds" then
        return num((baseProfile(tier).ramp or 0.8) * factor)
    end
    return num((baseProfile(tier).budgetMul or 1) * factor) .. "x"
end

-- one line, all knobs, with `*` on the ones the owner has bent.
function tuneSummaryLine(tier)
    tier = tier or difficultyTier()
    local parts = {}
    for _, knob in ipairs({ "chance", "round", "ladder", "odds", "size", "nemesis", "xp" }) do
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
        Q.ceiling = math.max(5, math.floor((P.ceiling or 30) * f + 0.5))
    end
    if t.size then
        Q.budgetMul = (P.budgetMul or 1) * TUNE_KNOBS.size.values[t.size]
    end
    if t.round then
        Q.minRound = TUNE_KNOBS.round.values[t.round]
    end
    if t.ladder then
        local f = TUNE_KNOBS.ladder.values[t.ladder]
        Q.cooldownBudget = math.max(5, math.floor((P.cooldownBudget or 30) * f + 0.5))
    end
    if t.odds then
        local f = TUNE_KNOBS.odds.values[t.odds]
        Q.ramp = (P.ramp or 0.8) * f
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

-- Nemesis.lua reads the party tier at trigger/spawn time (guarded there for sim
-- harnesses that do not load Tune.lua): 1 = Easy, 2 = Normal (default), 3 = Hard,
-- 4 = Off (v4.8.1 - the team is fully inert, see Nemesis.lua nemTierOff).
function TuneNemesisTier()
    return chosenIndex(difficultyTier(), "nemesis")
end

-- XPTier.lua reads the XP tier at spawn/apply time (guarded there for sim
-- harnesses that do not load Tune.lua): 1 = Full (default), 2 = Quarter, 3 = None.
function TuneXPTier()
    return chosenIndex(difficultyTier(), "xp")
end

-- v4.8.1 (owner 2026-12-30): the Nemesis Tier shout's NAME carries the current setting
-- - "Chaos Tune: Nemesis Tier (current: Normal)" - so the panel itself shows the state
-- instead of only the cast announce. The loca text is overridden at RUNTIME via
-- Ext.Loca.UpdateTranslatedString (vendor doc "Localization - Ext.Loca"); it is NOT
-- persisted, so it is re-applied on every SessionLoaded and after every change, and
-- pushed to the CLIENT state over the ChaosTuneText net channel (Shared/Channels.lua)
-- because tooltips render client-side - whether a server-side loca write alone reaches
-- the client tooltip is unverified, hence both writes, each logged on its own side
-- (server: ChaosReinforcements.log, client: ChaosReinforcements_client.log).
local NEMESIS_TITLE_HANDLE = "h72108e3ag6aa5g4e7dg84eagb77f958730da"  -- Shout_CHAOS_TuneNemesis DisplayName
local NEMESIS_TITLE_BASE = "Chaos Tune: Nemesis Tier"

local function nemesisTitleText()
    return NEMESIS_TITLE_BASE .. " (current: "
        .. valueText(difficultyTier(), "nemesis") .. ")"
end

local function pushNemesisTitle()
    local text = nemesisTitleText()
    if Ext.Loca and Ext.Loca.UpdateTranslatedString then
        local ok, err = pcall(Ext.Loca.UpdateTranslatedString, NEMESIS_TITLE_HANDLE, text)
        log("tune: nemesis title loca write (server):",
            ok and "ok" or ("threw: " .. tostring(err)), "-", text)
    else
        log("tune: Ext.Loca.UpdateTranslatedString absent - title text server-side skipped")
    end
    if Channels and Channels.TuneText then
        -- payload carries the handle so the client can serve BOTH tune shouts
        -- over the one channel (v5.3: the xp shout title works the same way)
        local ok, err = pcall(function ()
            Channels.TuneText:Broadcast({ handle = NEMESIS_TITLE_HANDLE, text = text })
        end)
        if not ok then log("tune: nemesis title broadcast failed:", tostring(err)) end
    end
end

-- v5.3 (owner 2026-01-01): the XP Tier shout's NAME carries the current setting
-- too - "Chaos Tune: XP Tier (current: Quarter)" - same runtime-loca pattern as
-- the nemesis title above (server write + ChaosTuneText broadcast; the client
-- applies per-handle, see Client/TuneTextClient.lua). Runtime-only, re-applied
-- on every SessionLoaded and after every change.
local XP_TITLE_HANDLE = "hd208fa0fg698fg4e58gb6a2g32f272cd5f72"  -- Shout_CHAOS_TuneXP DisplayName
local XP_TITLE_BASE = "Chaos Tune: XP Tier"

local function xpTitleText()
    return XP_TITLE_BASE .. " (current: "
        .. valueText(difficultyTier(), "xp") .. ")"
end

local function pushXPTitle()
    local text = xpTitleText()
    if Ext.Loca and Ext.Loca.UpdateTranslatedString then
        local ok, err = pcall(Ext.Loca.UpdateTranslatedString, XP_TITLE_HANDLE, text)
        log("tune: xp title loca write (server):",
            ok and "ok" or ("threw: " .. tostring(err)), "-", text)
    else
        log("tune: Ext.Loca.UpdateTranslatedString absent - xp title server-side skipped")
    end
    if Channels and Channels.TuneText then
        local ok, err = pcall(function ()
            Channels.TuneText:Broadcast({ handle = XP_TITLE_HANDLE, text = text })
        end)
        if not ok then log("tune: xp title broadcast failed:", tostring(err)) end
    end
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
    if knob == "nemesis" then pushNemesisTitle() end   -- v4.8.1: shout name shows the state
    if knob == "xp" then
        pushXPTitle()   -- v5.3: the xp shout name shows the state too
        if type(XPOnTierChanged) == "function" then
            pcall(XPOnTierChanged, "step")   -- re-apply the XP swaps at the new tier (XPTier.lua)
        end
    end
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
    pushNemesisTitle()   -- v4.8.1: the reset moves the nemesis tier too
    pushXPTitle()   -- v5.3: and the xp tier back to Full
    if type(XPOnTierChanged) == "function" then
        pcall(XPOnTierChanged, "reset")   -- the reset moves the xp tier back to Full too
    end
end

-- spell -> knob dispatch (v4.8.1: only knobs that still HAVE a panel shout - the wave
-- knobs are console-only now, their specs carry no `spell` field)
local SPELL_TO_KNOB = {}
for knob, spec in pairs(TUNE_KNOBS) do
    if spec.spell then SPELL_TO_KNOB[spec.spell] = knob end
end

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
        pushNemesisTitle()   -- v4.8.1: loca overrides are runtime-only - re-apply on load
        pushXPTitle()   -- v5.3: same for the xp shout title
    end)
end)

-- !chaos_tune - the console route: lists, steps, sets and reverts the same knobs the
-- shouts drive, so the numbers can also be set exactly (a shout only steps).
Ext.RegisterConsoleCommand("chaos_tune", function (cmd, knob, value)
    local tier = difficultyTier()
    if not knob then
        log("tune (" .. tier .. "):", tuneSummaryLine(tier))
        log("usage: !chaos_tune <chance|round|ladder|odds|size|nemesis|xp> [index] " ..
            "(no index = one step up, wraps) | !chaos_tune reset")
        for k, spec in pairs(TUNE_KNOBS) do
            log("  ", k, "= " .. spec.label .. ":",
                table.concat(spec.labels or spec.values, " / "),
                "(default index " .. defaultIndex(tier, k) .. ")")
        end
        return
    end
    if knob == "reset" then resetTune(nil) return end
    if not TUNE_KNOBS[knob] then
        log("tune: unknown knob", knob, "- try chance|round|ladder|odds|size|nemesis|xp|reset")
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
            table.concat(spec.labels or spec.values, " / "), ")")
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
    if knob == "nemesis" then pushNemesisTitle() end   -- v4.8.1: shout name shows the state
    if knob == "xp" then
        pushXPTitle()   -- v5.3: the xp shout name shows the state too
        if type(XPOnTierChanged) == "function" then
            pcall(XPOnTierChanged, "console")   -- re-apply the XP swaps at the new tier
        end
    end
end)
Ext.RegisterConsoleCommand("chaos_tune_next", function (cmd, knob)
    if not TUNE_KNOBS[knob] then
        log("usage: !chaos_tune_next chance|round|ladder|odds|size|nemesis|xp")
        return
    end
    stepKnob(knob, nil)
end)
