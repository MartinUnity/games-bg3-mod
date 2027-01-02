-- ChaosReinforcements shared utilities + project-wide constants (server side).
-- MUST be Ext.Require'd FIRST: every other Server/*.lua uses log()/constants from here.
-- Log lands in the profile: Script Extender/ChaosReinforcements.log

local LINES = {}
local function flush()
    pcall(function () Ext.IO.SaveFile("ChaosReinforcements.log", table.concat(LINES, "\n")) end)
end

-- Timestamps (owner 2026-11-01). ⚠️ THE SE SERVER LUA HAS NO `os` GLOBAL: the v3.23
-- pcall(os.date, ...) "guard" indexed os BEFORE pcall ran and threw - log() is called
-- in module main chunks and event handlers, so the whole bootstrap + the wild
-- heartbeat subscription died silently (runtime log 2026-11-01: "attempt to index a
-- nil value (global 'os')" everywhere, zero game log lines). Feature-detect SE's
-- wall clock, fall back to session-monotonic (Ext.Timer.MonotonicTime, vendored docs
-- 1592), then to a bare stamp. Cannot throw.
local monoBase = nil   -- first MonotonicTime reading; that clock counts from OS BOOT,
                      -- not session start (owner: +332:32:15 stamp = machine uptime)

-- Monotonic milliseconds (guarded; nil if the call is missing/thrown). Shared for
-- wall-of-time logic like the save-load quiet window (Chaos.lua).
function MonotonicMs()
    local ok, ms = pcall(function () return Ext.Timer.MonotonicTime() end)
    return ok and tonumber(ms) or nil
end

local function clockStr()
    local ok, t = pcall(function ()
        if Ext.IO and Ext.IO.GetCurrentDateTime then
            return Ext.IO.GetCurrentDateTime("%H:%M:%S")
        end
        return nil
    end)
    if ok and type(t) == "string" and t ~= "" then return t end
    local ok2, ms = pcall(function () return Ext.Timer.MonotonicTime() end)
    local n = ok2 and tonumber(ms) or nil
    if n then   -- "+HH:MM:SS" since MOD LOAD (anchored on first reading)
        if monoBase == nil then monoBase = n end
        local total = math.floor((n - monoBase) / 1000)
        return string.format("+%02d:%02d:%02d", math.floor(total / 3600),
            math.floor(total / 60) % 60, total % 60)
    end
    return nil
end

function log(...)
    -- fully pcall-guarded: log() must NEVER throw at its caller. It is called at
    -- module load, in Osiris listeners and timers; one throwing log once killed
    -- the entire mod (v3.23-25 incident). NB: the varargs are passed EXPLICITLY to
    -- the inner function - nested `...` is Lua 5.2+ syntax, and the SE runtime is
    -- not guaranteed to accept it (compile-checked offline under LuaJIT).
    local ok, joined = pcall(function (...)
        local parts = {}
        for i = 1, select("#", ...) do
            parts[#parts + 1] = tostring(select(i, ...))
        end
        local stamp = clockStr()
        return "[CHAOS" .. (stamp and (" " .. stamp) or "") .. "] "
            .. table.concat(parts, " ")
    end, ...)
    if ok and joined then
        LINES[#LINES + 1] = joined
        flush()
    end
end

-- Push an announcement to every client (client side shows an IMGUI toast, Client/
-- AnnounceClient.lua). Safe no-op if the channel is missing. Always mirrors to the log.
-- v3.83: optional ms = how long the toast stays up. Combat toasts are short-lived
-- (owner: 2-3 s) so they do not cover the combat UI; load-time summaries stay long.
-- A duration turns the payload into a table - the documented channel shape
-- (vendor doc "Net Channels": Broadcast({ Settings = ... })), and the client accepts
-- either a bare string (old behaviour) or { text = ..., ms = ... }.
function Announce(text, ms)
    local payload = tostring(text)
    if ms then
        local msNum = tonumber(ms)
        if msNum then payload = { text = tostring(text), ms = msNum } end
    end
    if Channels and Channels.Announce then
        local ok, err = pcall(function () Channels.Announce:Broadcast(payload) end)
        if not ok then log("announce broadcast failed:", tostring(err)) end
    end
    log("announce:", text)
end

-- !chaos_toast [ms] [text...] - fire a toast on demand (v3.83): checks the channel, the
-- wording width AND the requested stay without needing a fight. `!chaos_toast` alone sends a
-- sample line at the combat-toast duration.
Ext.RegisterConsoleCommand("chaos_toast", function (cmd, ms, ...)
    local parts = {}
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    local text = table.concat(parts, " ")
    if text == "" then text = "Toast probe - " .. cmd .. " [ms] [text]" end
    Announce(text, ms)
end)

-- The E8b-proven hostile faction pair (verbatim; GetFaction(host) returns per-player
-- factions and the Evil_fb046e51 pair is inert - see docs/spawn-chains.md sec.3.1.2).
EVIL = "Evil_4be9261a-e481-8d9d-3528-f36956a19b17"
HERO = "Hero_a1542c81-6895-929e-4522-10ce218bb360"

-- Level-design constants shared between engine and equipment:
SOFT_CAP_LEVEL = 2   -- host level <= this: mob levels never exceed the player's
HEAVY_LEVEL = 5      -- heavy types (below) and heavy armor need this player level
HEAVY_TYPES = { Dragon = true, Giant = true, Celestial = true }
LEVEL_JITTER = 2     -- SetLevel target = hostLevel + rand(-J, +J) above the soft cap

-- Difficulty profiles (v3.74, owner: scale the chaos levers by game difficulty instead of
-- a flat baseline). Detection uses vanilla facts only, no custom stats:
--   honour    = `DB_HonorMode_Enabled` has a row (arity 1 - the same fact our story goals
--               gate on). NB it is NOT engine-written: the vanilla goal
--               `SharedDev/.../Goals/GLO_HonorMode.txt` writes it from a rule that fires on
--               `LevelLoaded`, so it does not exist until the level is up (v3.103).
--   tactician = "hard or above" = `HEALTHBOOST_HARDCORE` is active on a MOB. Vanilla
--               `Character.txt _Base` maps `DifficultyStatuses "STATUS_HARD:
--               HEALTHBOOST_HARDCORE"`, but `_Hero` (every player character) REPLACES that
--               field with `STATUS_EASY:PLAYER_BONUSES_EASYMODE` - players never carry it,
--               so the probe reads it off the characters in the live fight (v3.103).
--   baseline  = neither of the above, positively observed.
DIFF_PROFILES = {
    baseline = { label = "baseline",
                 wild = 25, wildStackMin = 2, wildStackMax = 8, heartbeatMs = 90000,
                 budgetMul = 1.0, maxSpawns = 8, leader = 10,
                 tier1 = 80, tier2 = 98, extraDice = 0,
                 chaosType = 0,
                 -- v3.114 per-round trigger model (obs #017 redesign):
                 ceiling = 10, ramp = 0.8, minRound = 2, cooldownBudget = 30, diffMul = 1.0 },
    tactician = { label = "tactician",
                  wild = 35, wildStackMin = 3, wildStackMax = 9, heartbeatMs = 75000,
                  budgetMul = 1.25, maxSpawns = 10, leader = 15,
                  tier1 = 70, tier2 = 94, extraDice = 1,
                  chaosType = 15,
                  ceiling = 20, ramp = 0.8, minRound = 2, cooldownBudget = 30, diffMul = 1.5 },
    honour = { label = "honour",
               wild = 45, wildStackMin = 4, wildStackMax = 10, heartbeatMs = 60000,
               budgetMul = 1.5, maxSpawns = 12, leader = 25,
               tier1 = 60, tier2 = 90, extraDice = 2,
               chaosType = 30,
               ceiling = 30, ramp = 0.8, minRound = 2, cooldownBudget = 30, diffMul = 2.0 },
}
-- knob meanings:
--   wild           base % chance per exploration heartbeat
--   wildStackMin/Max  +rand per heartbeat that produced no group
--   heartbeatMs    exploration roll interval
--   budgetMul      multiplier on the reinforcement budget (hostLevel x 2-4 x party knob)
--   maxSpawns      cap on one wave (leader included)
--   leader         % of packs (>= 2 mobs) that get a leader (outside the budget)
--   tier1/tier2    wild tier roll thresholds: roll <= tier1 -> tier 1, <= tier2 -> tier 2,
--                  else tier 3 (lower = higher tiers more likely)
--   extraDice      extra rolls at the wave chance when a wave triggers; each success adds
--                  more budget (extra mobs join the same wave)
--   chaosType      % chance a triggered wave ignores the fight's type and rolls a fully
--                  random type instead (the honour "true chaos" lever)
--   --- v3.114 per-round trigger model (obs #017, owner-approved 2026-12-18) ---
--   ceiling        max % chance any single round's roll can reach (10/20/30). Safety net
--                  for long fights; rarely hit in normal-length fights (2-4 rounds).
--   ramp           quadratic pressure gain coefficient. Each round survived without a wave:
--                  pressure += ramp * (rounds_in)^2 * (party/4) * diffMul
--                  Resets to 0 at the start of each fight and after each wave.
--   minRound       grace period: no reinforcement rolls before this round (2 = round 1 clean).
--   cooldownBudget total cooldown ROUNDS after a wave lands, divided by party size.
--                  30/party: solo = 30 rounds (~10 fights), 8-party = ~4 rounds (~1 fight).
--                  Persists across fights; ticks down only during combat.
--   diffMul        difficulty multiplier on the ramp gain (1.0/1.5/2.0).
local cachedTier = nil        -- set ONLY by a positive (honour/tactician) read: sticky per save
local hardSeen = false        -- sticky latch: HEALTHBOOST_HARDCORE seen on a mob
local forcedTier = nil        -- !chaos_diff override, memory-only (console-commands.md §1)
local tierEvidence = "not probed yet"
local lastLoggedTier = nil
local lastProbeMs = nil
local PROBE_RETRY_MS = 15000  -- a provisional "baseline" is re-probed at most this often
local HARD_STATUS = "HEALTHBOOST_HARDCORE"
local HP_GUARD_STATUS = "CHAOS_HUMANOID_HP_GUARD"
local RULESET_CHARACTER_STATS = "CHARACTER_STATS_DIFFICULTY_7d788f28-1df5-474b-b106-4f8d0b6de928"
local RULESET_HONOUR = "HONOUR_STATS_ef0506df-da9f-40e2-903a-1349523c1ae4"
local PROBE_SUBJECTS = 8      -- status checks per probe (any fight fits, no per-frame cost)

local function statusOn(value)
    return value == 1 or value == true
end

-- v3.103 (obs #013): the old probe ran INSIDE the SessionLoaded handler (+4 s) and cached its
-- answer for the whole session. Two things made that always read "baseline", so every honour
-- playtest in every captured log ran the baseline profile (second wave band 0-10, reinforce 30):
--   1. Osiris DB reads at SessionLoaded time are refused ("Attempted to read Osiris database in
--      restricted context" - already recorded in Probe.lua from v2), and even when a read is
--      allowed the honour fact does not exist yet: the vanilla GLO_HonorMode goal writes it from
--      a `LevelLoaded` rule, i.e. ~10 s after SessionLoaded.
--   2. The "hard or above" half tested the HOST, and players never carry HEALTHBOOST_HARDCORE
--      (`_Hero` replaces `_Base`'s DifficultyStatuses - see GOTCHAS §4).
-- The probe therefore runs at roll points and once the level is up, never from SessionLoaded,
-- and keeps its raw evidence so a future report settles itself from the log.
local function honourEvidence()
    local db = Osi.DB_HonorMode_Enabled
    if db == nil then
        return false, "DB_HonorMode_Enabled = nil (Osiris story not loaded yet)"
    end
    local ok, rows = pcall(function () return db:Get(nil) end)
    if not ok then
        return false, "DB_HonorMode_Enabled:Get refused - " .. tostring(rows)
    end
    local n = 0
    if type(rows) == "table" then
        for _ in pairs(rows) do n = n + 1 end
    end
    if n > 0 then return true, "DB_HonorMode_Enabled has " .. n .. " row(s)" end
    return false, "DB_HonorMode_Enabled empty (fact is written on LevelLoaded)"
end

-- The hard check needs a subject that CAN carry the status: mobs of the live fight.
-- DB_Is_InCombat (arity 2) is already populated when the CombatStarted "after" listener runs -
-- Rounds.lua prints its participant count in that very moment.
local function hardEvidence()
    local skip, tested, hit = {}, 0, nil
    for _, g in ipairs(factGuids("DB_Players", 1)) do skip[tostring(g)] = true end
    for _, g in ipairs(factGuids("DB_Is_InCombat", 2)) do
        local key = tostring(g)
        if not skip[key] and tested < PROBE_SUBJECTS then
            tested = tested + 1
            local ok, has = pcall(Osi.HasActiveStatus, g, HARD_STATUS)
            if ok and (has == 1 or has == true) then hit = key break end
        end
    end
    if hit then return true, HARD_STATUS .. " active on mob " .. hit end
    if tested == 0 then return false, HARD_STATUS .. ": no mob in reach to test" end
    return false, HARD_STATUS .. " absent on " .. tested .. " mob(s) tested"
end

-- v4.4 obs 027-10: the ruleset itself is the independent difficulty witness. The old
-- hard-status probe stops working when every mob in an all-CHAOST fight carries the new
-- humanoid immunity guard. Live Honour readback: GetRulesetModifierString -> STATUS_HARD,
-- CheckRulesetModifierString(..., "STATUS_HARD") -> 1, CheckRulesetModifierBool(HONOUR, 1) -> 1.
-- Returns available, honour, hard, honourEvidence, hardEvidence. Unavailable means the
-- caller should use the legacy DB/mob fallback below (including restricted-context reads).
local function rulesetEvidence()
    local okRaw, raw = pcall(Osi.GetRulesetModifierString, RULESET_CHARACTER_STATS)
    local okHard, hard = pcall(Osi.CheckRulesetModifierString, RULESET_CHARACTER_STATS, "STATUS_HARD")
    local okHon, hon = pcall(Osi.CheckRulesetModifierBool, RULESET_HONOUR, 1)
    if not okHard or not okHon or type(hard) == "nil" or type(hon) == "nil" then
        local why = "ruleset queries unavailable (hard " .. tostring(okHard) .. "/" .. tostring(hard) ..
                    ", honour " .. tostring(okHon) .. "/" .. tostring(hon) .. ")"
        return false, false, false, why, why
    end
    local rawText = okRaw and tostring(raw) or "raw query unavailable"
    return true, statusOn(hon), statusOn(hard),
        "ruleset HONOUR=" .. tostring(hon),
        "ruleset CHARACTER_STATS=" .. rawText .. " / STATUS_HARD=" .. tostring(hard)
end

function difficultyEvidence() return tierEvidence end

-- Runs a probe. A positive tier is cached for the session (difficulty is fixed per savegame);
-- "baseline" is kept PROVISIONAL so the next roll point tries again. Logs on change or when
-- forced from a hook / the console.
function ProbeDifficulty(origin)
    local rsOk, rsHon, rsHard, rsEvH, rsEvHard = rulesetEvidence()
    local hon, hard, evH, evHard
    if rsOk then
        hon, hard, evH, evHard = rsHon, rsHard, rsEvH, rsEvHard
    else
        hon, evH = honourEvidence()
        hard, evHard = hardEvidence()
        evH = evH .. " | " .. rsEvH
        evHard = evHard .. " | " .. rsEvHard
    end
    if hard then hardSeen = true end
    local tier, how = forcedTier, "override"
    if not tier then
        if hon then tier = "honour"
        elseif hardSeen then tier = "tactician"
        else tier = "baseline" end
        how = tostring(origin or "probe")
    end
    lastProbeMs = MonotonicMs()
    tierEvidence = forcedTier and ("FORCED " .. forcedTier .. " | honour: " .. evH ..
                                   " | hard: " .. evHard)
                         or ("honour: " .. evH .. " | hard: " .. evHard)
    if tier ~= "baseline" and not forcedTier then cachedTier = tier end
    if forcedTier or tier ~= lastLoggedTier then
        log("difficulty:", tier, "(" .. how .. ")", "-", tierEvidence)
        lastLoggedTier = tier
    end
    return tier
end

function difficultyTier()
    if forcedTier then return forcedTier end
    if cachedTier then return cachedTier end
    local now = MonotonicMs()
    if not lastProbeMs or not now or (now - lastProbeMs) >= PROBE_RETRY_MS then
        ProbeDifficulty("lazy")
    end
    return cachedTier or "baseline"
end

function diffProfile()
    return DIFF_PROFILES[difficultyTier()] or DIFF_PROFILES.baseline
end

function ResetDifficultyProbe(reason)
    cachedTier, hardSeen, forcedTier, lastProbeMs, lastLoggedTier = nil, false, nil, nil, nil
    tierEvidence = "not probed yet"
    log("difficulty: reset (" .. tostring(reason) .. ") - probe deferred to the level-up hook" ..
        " / the first roll (DB reads at SessionLoaded are refused)")
end

pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        ResetDifficultyProbe("SessionLoaded")   -- a load can be a different save
    end)
end)

-- v4.1 HP guardrails (owner 2026-12-27, beta-tester TPK: party lvl 3 vs 5x lvl5 mobs with
-- Extra Attack). Three levers, all single-point so waves + wild patrols + Nemesis (which
-- share these functions) are covered together:
--   B) humanoids do NOT get CHAOS_HONOUR_BOOST (applyHonourBoost skips them);
--   gate) no mob of level >= 5 until the host (player) is level >= 5 — lvl 5 is where
--         UCL class tables grant ExtraAttack, which doubles a mob's damage output;
--   budget) wave budget scales with the TOTAL LEVELS of the party (no lower boundary,
--         so 1-2 player and 8-10 player parties both stay playable).

-- Races whose creature type is Humanoid (mirrors Chaos.lua RACE_TO_TYPE; unknown races
-- fail OPEN — they keep the honour boost, preserving current behavior for unmapped mobs).
HUMANOID_RACES = {
    Goblinoid = true, Goblin = true, Hobgoblin = true, Duergar = true, DwarfHill = true,
    Dwarf = true, Human = true, HalfOrc = true, Githyanki = true, Gith = true,
    Tiefling = true, DrowElf = true, ElfHigh = true, Elf = true, HalfElf = true,
    Halfling = true, Bugbear = true, Gnoll = true, Meazel = true,
    -- Live Osi.GetRace subrace strings (obs 027 + earlier discovery logs). These
    -- must stay aligned with RACE_TO_TYPE and RACE_TO_DONOR below: without them
    -- wild humanoids miss both the HP guardrails and their garment pack.
    Elf_WoodElf = true, Drow_LolthSworn = true,
    HalfElf_High = true, HalfElf_Drow = true,
    Gnome_Deep = true, Gnome_Rock = true, Dragonborn_Gold = true,
    Tiefling_Asmodeus = true, Tiefling_Mephistopeles = true,
    -- Obs031 natural neutral-pool aliases (live Osi.GetRace strings).
    Dwarf_GoldHill = true, Elf_HighElf = true, Halfling_Lightfoot = true,
}
function isHumanoidRace(race)
    return race ~= nil and HUMANOID_RACES[tostring(race)] == true
end

-- Level gate: no mob of level >= 5 while the host is below level 5. Returns the capped
-- level. Applies to team levels, pool target levels and leader rolls; the spawn-time
-- backstops in Chaos.lua/Wild.lua catch fixed-level templates that ignore the variable.
function levelGateCap(base, lvl)
    if base and lvl and base < 5 and lvl > 4 then return 4 end
    return lvl
end

-- Shared spawn-location gate (owner 2026-12-30: the wild rules adopted as ONE common
-- pipeline for every dynamic spawn channel - wild groups AND the nemesis party). Stopgap
-- for the open P1 (backlog: the nemesis party spawned in towns/safe places, the reason
-- it was dev-only'd in v4.4); finer carve-outs (level templates, area tags, Osiris DBs)
-- remain the P1 follow-up. ADD NEW SAFE HAVENS TO THE PATTERN LISTS HERE as the
-- discovery logs map them - every channel picks them up.
-- Level allowlist: only ^WLD_ levels. That covers surface wilderness AND the goblin camp
-- (WLD_GoblinCamp_D) AND the underdark (WLD_Underdark_*) - the real level names,
-- docs/levels.md; the old ^GOB_/^UND_ theme gates never fired on real names.
-- ⚠️ TEMPORARY discovery gate (2027-01-01, branch feat-scl-discovery-gate, NEVER release
-- without owner decision): ^SCL_ added so the owner can walk the Shadow-Cursed Lands
-- sub-areas (Haven/Moontower/Temple of Shar/Gauntlet of Shar/inn) and harvest live
-- region + crime-region strings via the heartbeat transition logging (obs 046 proved
-- cross-root-level warps DO fire LevelLoaded; the whole SCL save is one root level).
CHAOS_LEVEL_PATTERNS = { "^WLD_", "^SCL_" } -- TEMP: ^SCL_ discovery only, revert before release
-- Safe havens, matched against the host's LIVE region, the crime region, and the level
-- name: grove interior (WLD_DruidSubs_B), grove gate (WLD_BlockerDruidGrove_A), camp
-- (WLD_Campfire_E / WLD_CAMP_*), cinematics (_CIN_), vistas (Vista). The grove ENTRANCE
-- courtyard (tieflings, Zevlor) sits on WLD_Main_A itself and can only be carved out by
-- crime region (below).
CHAOS_SAFE_PATTERNS = { "DruidGrove", "DruidSubs", "Campfire", "_CIN_", "^WLD_CAMP_", "Vista" }
-- Safe crime regions: _DEN$ = the grove entrance courtyard (WLD_Main_A_DEN, "DEN" = the
-- tiefling den in story naming), CAMP = the campsite's own crime region (state-based camp
-- detector: camp is not a level, no LevelLoaded fires, the crime region switches to the
-- camp values), d8a5e451 = the Myconid Colony / Ebonlake Grotto hub (the Underdark shares
-- WLD_Main_A with the surface; the colony's crime trigger has an EMPTY TriggerRegion so
-- the engine falls back to naming the region <LevelName>_<trigger MapKey>).
CHAOS_SAFE_CRIME_PATTERNS = { "_DEN$", "CAMP", "d8a5e451" }

-- Region + crime-region safe probe only (no level allowlist). Returns a human-readable
-- reason string when the host stands in a safe haven, nil otherwise. pcall-guarded:
-- dead-actor reads answer true, nil rather than throwing (GetPosition landmine).
function ChaosRegionSafe(host)
    if not host or host == "" then return nil end
    -- type guards: a wrapper answering (true, nil) through pcall yields rg = true,
    -- which must not pass through as a region string (check-values-first landmine).
    local okRg, rg = pcall(Osi.GetRegion, host)
    if okRg and type(rg) == "string" and rg ~= "" then
        local r = rg
        for _, p in ipairs(CHAOS_SAFE_PATTERNS) do
            if r:find(p) then return "region " .. r end
        end
    end
    local okCR, cr = pcall(Osi.CharacterGetCrimeRegion, host)
    if okCR and type(cr) == "string" and cr ~= "" then
        local c = cr
        for _, p in ipairs(CHAOS_SAFE_CRIME_PATTERNS) do
            if c:find(p) then return "crime region " .. c end
        end
    end
    return nil
end

-- Crime-region-only gate for reinforcement anchors. Unlike ChaosLocationGate this
-- deliberately does NOT impose the level allowlist or the old safe-pattern lists:
-- reinforcement waves need a host + enemy-anchor check, not a wilderness-only gate.
-- A non-empty string is a confirmed crime region. Nil, empty, boolean, or thrown
-- reads are unconfirmed (nil is also the documented outside-trigger answer), so they
-- do not invent a block; the existing region/camp gates still apply. This is a
-- host/anchor signal, not a radius or arbitrary-spawn-point safety proof.
function ChaosCrimeRegionGate(host, anchors)
    if not host or host == "" then return false, "no host character" end
    local function crimeFor(guid)
        if not guid or guid == "" then return nil end
        local ok, crime = pcall(Osi.CharacterGetCrimeRegion, guid)
        if ok and type(crime) == "string" and crime ~= "" then return crime end
        return nil
    end
    local hostCrime = crimeFor(host)
    if hostCrime then return false, "host crime region " .. hostCrime end
    for _, anchor in ipairs(anchors or {}) do
        if anchor and anchor ~= "" and anchor ~= host then
            local crime = crimeFor(anchor)
            if crime then
                return false, "spawn anchor " .. tostring(anchor)
                    .. " crime region " .. crime
            end
        end
    end
    return true, ""
end

-- Candidate-position crime gate (obs #053). A character is a capsule, not a point:
-- #052 proved that an exact ground-level PositionIsInTrigger can miss a trigger while
-- CharacterGetCrimeRegion still reports it. The live TriggerArea dump supplies the
-- missing geometry. We use a deliberately conservative capsule AABB (1 m horizontally,
-- 3 m upward from the requested feet position), transform its corners into each
-- trigger's local space, and test box/polygon/sphere overlap. The transform is accepted
-- only when it reproduces the engine's own world Bounds; otherwise the read is
-- unconfirmed. Automatic callers fail closed on incomplete geometry. Explicit console
-- force routes may pass allowUnconfirmed=true, but confirmed hits still refuse.
local CRIME_SPAWN_RADIUS = 1.0
local CRIME_SPAWN_HEIGHT = 3.0
local CRIME_SPAWN_EPS = 0.1

local function crimeSpawnVec(value, n)
    if type(value) == "nil" then return nil end
    local ok, a, b, c, d = pcall(function ()
        if n == 4 then return value[1], value[2], value[3], value[4] end
        return value[1], value[2], value[3]
    end)
    if ok then
        if n == 4 and type(a) == "number" and type(b) == "number"
           and type(c) == "number" and type(d) == "number" then
            return { a, b, c, d }
        elseif n == 3 and type(a) == "number" and type(b) == "number"
               and type(c) == "number" then
            return { a, b, c }
        end
    end
    local okN, x, y, z, w = pcall(function ()
        if n == 4 then return value.x, value.y, value.z, value.w end
        return value.x, value.y, value.z
    end)
    if okN then
        if n == 4 and type(x) == "number" and type(y) == "number"
           and type(z) == "number" and type(w) == "number" then
            return { x, y, z, w }
        elseif n == 3 and type(x) == "number" and type(y) == "number"
               and type(z) == "number" then
            return { x, y, z }
        end
    end
    return nil
end

local function crimeSpawnPoint(value)
    if type(value) == "nil" then return nil end
    local ok, a, b = pcall(function () return value[1], value[2] end)
    if ok and type(a) == "number" and type(b) == "number" then return { a, b } end
    local okN, x, z = pcall(function () return value.x, value.z end)
    if okN and type(x) == "number" and type(z) == "number" then return { x, z } end
    local okY, xx, yy = pcall(function () return value.x, value.y end)
    if okY and type(xx) == "number" and type(yy) == "number" then return { xx, yy } end
    return nil
end

-- SE arrays may be light-C++ proxies rather than plain Lua tables. Use guarded
-- length and numeric indexing (with an ipairs fallback) instead of requiring
-- type(value) == "table"; this is what lets the live Polygon Points proxy work.
local function crimeSpawnArrayLength(value)
    if type(value) == "nil" then return nil end
    local n
    local okN, length = pcall(function () return #value end)
    if okN and type(length) == "number" and length >= 0 then n = math.floor(length) end
    local okI, count = pcall(function ()
        local count = 0
        for _ in ipairs(value) do count = count + 1 end
        return count
    end)
    if okI and type(count) == "number" and (not n or count > n) then n = count end
    return n
end

local function crimeSpawnQRot(q, v)
    local x, y, z, w = q[1], q[2], q[3], q[4]
    local vx, vy, vz = v[1], v[2], v[3]
    local tx = 2 * (y * vz - z * vy)
    local ty = 2 * (z * vx - x * vz)
    local tz = 2 * (x * vy - y * vx)
    return {
        vx + w * tx + (y * tz - z * ty),
        vy + w * ty + (z * tx - x * tz),
        vz + w * tz + (x * ty - y * tx),
    }
end

local function crimeSpawnQConj(q)
    return { -q[1], -q[2], -q[3], q[4] }
end

local function crimeSpawnNormalizeQ(q)
    local len = math.sqrt(q[1] * q[1] + q[2] * q[2] + q[3] * q[3] + q[4] * q[4])
    if not len or len <= 0 then error("invalid RotationInv quaternion") end
    for i = 1, 4 do q[i] = q[i] / len end
    return q
end

-- Read one live AreaComponent into plain Lua data. No SE object is retained after
-- this call. field_40/field_4C are the engine's world AABB; checking our reconstructed
-- bounds against them catches a wrong coordinate-space or scale assumption.
local function crimeSpawnReadArea(handle)
    local okArea, area = pcall(function () return handle.TriggerArea end)
    if not okArea then return nil, "TriggerArea read failed: " .. tostring(area) end
    if type(area) == "nil" then return nil, "TriggerArea absent" end
    local ok, data = pcall(function ()
        local bounds = area.Bounds
        local physics = area.Physics
        if type(bounds) == "nil" or type(physics) == "nil" then
            error("TriggerArea Bounds/Physics absent")
        end
        local center = crimeSpawnVec(bounds.Position, 3)
        local min = crimeSpawnVec(bounds.BoundsMin, 3)
        local max = crimeSpawnVec(bounds.BoundsMax, 3)
        local worldMin = crimeSpawnVec(bounds["field_40"], 3)
        local worldMax = crimeSpawnVec(bounds["field_4C"], 3)
        local inv = crimeSpawnVec(area.RotationInv, 4)
        if not center or not min or not max or not worldMin or not worldMax or not inv then
            error("incomplete TriggerArea bounds/rotation")
        end
        inv = crimeSpawnNormalizeQ(inv)

        local okPoints, pointsValue = pcall(function () return physics.Points end)
        local okExtents, extentsValue = pcall(function () return physics.Extents end)
        local okRadius, radiusValue = pcall(function () return physics.Radius end)
        local shape, points, radius, height = "aabb", nil, nil, nil
        if okPoints and type(pointsValue) ~= "nil" then
            local pointCount = crimeSpawnArrayLength(pointsValue)
            if not pointCount then error("polygon points unreadable") end
            if pointCount < 3 then error("polygon has fewer than three points") end
            points = {}
            for i = 1, pointCount do
                local point = crimeSpawnPoint(pointsValue[i])
                if not point then error("invalid polygon point") end
                points[#points + 1] = point
            end
            height = tonumber(physics.Height)
            if not height or height <= 0 then error("invalid polygon Height") end
            shape = "polygon"
        elseif okExtents and crimeSpawnVec(extentsValue, 3) then
            shape = "box"
        elseif okRadius and tonumber(radiusValue) then
            shape = "sphere"
            radius = tonumber(radiusValue)
            if radius <= 0 then error("invalid sphere Radius") end
        end

        -- For a polygon, Bounds.Position is the transformed average-point centre,
        -- not the transform origin. offset converts back to the local point space.
        local offset = { 0, 0, 0 }
        if shape == "polygon" then
            local sx, sz = 0, 0
            for _, point in ipairs(points) do sx = sx + point[1]; sz = sz + point[2] end
            offset = { sx / #points, height / 2, sz / #points }
        end
        local result = {
            kind = shape, center = center, min = min, max = max,
            worldMin = worldMin, worldMax = worldMax, inv = inv,
            offset = offset, points = points, radius = radius,
        }

        -- Reconstruct the world AABB from local bounds and the inverse rotation.
        -- RotationInv is R^-1, so its conjugate is R. This also verifies scale=1;
        -- a scaled trigger will not match and will be treated as unconfirmed.
        local forward = crimeSpawnQConj(inv)
        local calcMin = { math.huge, math.huge, math.huge }
        local calcMax = { -math.huge, -math.huge, -math.huge }
        for _, x in ipairs({ min[1], max[1] }) do
            for _, y in ipairs({ min[2], max[2] }) do
                for _, z in ipairs({ min[3], max[3] }) do
                    local relative = { x - offset[1], y - offset[2], z - offset[3] }
                    local delta = crimeSpawnQRot(forward, relative)
                    for i = 1, 3 do
                        local world = center[i] + delta[i]
                        if world < calcMin[i] then calcMin[i] = world end
                        if world > calcMax[i] then calcMax[i] = world end
                    end
                end
            end
        end
        for i = 1, 3 do
            if math.abs(calcMin[i] - worldMin[i]) > CRIME_SPAWN_EPS
               or math.abs(calcMax[i] - worldMax[i]) > CRIME_SPAWN_EPS then
                error("TriggerArea world-bounds transform mismatch")
            end
        end
        return result
    end)
    if not ok then return nil, tostring(data) end
    return data, nil
end

local function crimeSpawnAabbOverlap(minA, maxA, minB, maxB)
    return not (maxA[1] < minB[1] or minA[1] > maxB[1]
             or maxA[2] < minB[2] or minA[2] > maxB[2]
             or maxA[3] < minB[3] or minA[3] > maxB[3])
end

local function crimeSpawnWorldCandidate(x, y, z, radius, height)
    return { x - radius, y, z - radius }, { x + radius, y + height, z + radius }
end

local function crimeSpawnLocalCandidate(area, x, y, z, radius, height)
    local worldMin, worldMax = crimeSpawnWorldCandidate(x, y, z, radius, height)
    local localMin = { math.huge, math.huge, math.huge }
    local localMax = { -math.huge, -math.huge, -math.huge }
    for _, x in ipairs({ worldMin[1], worldMax[1] }) do
        for _, y in ipairs({ worldMin[2], worldMax[2] }) do
            for _, z in ipairs({ worldMin[3], worldMax[3] }) do
                local delta = crimeSpawnQRot(area.inv,
                    { x - area.center[1], y - area.center[2], z - area.center[3] })
                for i = 1, 3 do
                    local value = delta[i] + area.offset[i]
                    if value < localMin[i] then localMin[i] = value end
                    if value > localMax[i] then localMax[i] = value end
                end
            end
        end
    end
    return localMin, localMax
end

-- Liang-Barsky segment/AABB clip in the X/Z plane. Touching counts as overlap.
local function crimeSpawnSegmentAabb(a, b, min, max)
    local t0, t1 = 0, 1
    local dx, dz = b[1] - a[1], b[2] - a[2]
    local function clip(p, q)
        if math.abs(p) < 1e-9 then return q >= 0 end
        local t = q / p
        if p < 0 then
            if t > t1 then return false end
            if t > t0 then t0 = t end
        else
            if t < t0 then return false end
            if t < t1 then t1 = t end
        end
        return true
    end
    return clip(-dx, a[1] - min[1]) and clip(dx, max[1] - a[1])
        and clip(-dz, a[2] - min[3]) and clip(dz, max[3] - a[2])
end

local function crimeSpawnPointInPolygon(points, x, z)
    local inside = false
    local j = #points
    for i = 1, #points do
        local a, b = points[i], points[j]
        if (a[2] > z) ~= (b[2] > z)
           and x < (b[1] - a[1]) * (z - a[2]) / (b[2] - a[2]) + a[1] then
            inside = not inside
        end
        j = i
    end
    return inside
end

local function crimeSpawnAreaOverlap(area, x, y, z, radius, height)
    local worldMin, worldMax = crimeSpawnWorldCandidate(x, y, z, radius, height)
    if not crimeSpawnAabbOverlap(worldMin, worldMax, area.worldMin, area.worldMax) then
        return false
    end
    if area.kind == "sphere" then
        -- Exact sphere versus the conservative world capsule AABB.
        local closest = {
            math.max(worldMin[1], math.min(area.center[1], worldMax[1])),
            math.max(worldMin[2], math.min(area.center[2], worldMax[2])),
            math.max(worldMin[3], math.min(area.center[3], worldMax[3])),
        }
        local dx, dy, dz = area.center[1] - closest[1], area.center[2] - closest[2],
                           area.center[3] - closest[3]
        return dx * dx + dy * dy + dz * dz <= area.radius * area.radius
    end

    local localMin, localMax = crimeSpawnLocalCandidate(area, x, y, z, radius, height)
    if localMax[2] < area.min[2] or localMin[2] > area.max[2] then return false end
    if area.kind == "box" or area.kind == "aabb" then
        return crimeSpawnAabbOverlap(localMin, localMax, area.min, area.max)
    end

    -- Polygon versus the transformed candidate AABB. This covers a polygon inside
    -- the AABB, the AABB inside the polygon, and every edge crossing either.
    for _, point in ipairs(area.points) do
        if point[1] >= localMin[1] and point[1] <= localMax[1]
           and point[2] >= localMin[3] and point[2] <= localMax[3] then
            return true
        end
    end
    local cx, cz = (localMin[1] + localMax[1]) / 2, (localMin[3] + localMax[3]) / 2
    if crimeSpawnPointInPolygon(area.points, cx, cz) then return true end
    for i = 1, #area.points do
        local a = area.points[i]
        local b = area.points[i == #area.points and 1 or i + 1]
        if crimeSpawnSegmentAabb(a, b, localMin, localMax) then return true end
    end
    return false
end

-- Returns allowed, reason. `allowUnconfirmed` is only for explicit console force
-- routes; it never hides a confirmed trigger hit. The default automatic policy is
-- fail-closed: no triggers, missing components, malformed values, or transform
-- mismatches are not evidence that a candidate is safe.
function ChaosCrimeSpawnGate(x, y, z, opts)
    opts = opts or {}
    x, y, z = tonumber(x), tonumber(y), tonumber(z)
    if not x or not y or not z then return false, "candidate position unreadable" end
    local radius = tonumber(opts.radius) or CRIME_SPAWN_RADIUS
    local height = tonumber(opts.height) or CRIME_SPAWN_HEIGHT
    if radius < 0 or height < 0 then return false, "invalid capsule dimensions" end
    local allowUnconfirmed = opts.allowUnconfirmed == true
    local function unknown(reason)
        if allowUnconfirmed then return true, "unconfirmed: " .. reason end
        return false, "unconfirmed: " .. reason
    end

    local okHandles, handles = pcall(function ()
        if type(Ext) == "nil" or type(Ext.Entity) == "nil" then error("entity API unavailable") end
        return Ext.Entity.GetAllEntitiesWithComponent("ServerCrimeRegionTrigger")
    end)
    if not okHandles then
        return unknown("trigger enumeration failed: " .. tostring(handles))
    end
    local handleCount = crimeSpawnArrayLength(handles)
    if not handleCount then
        return unknown("trigger enumeration returned a non-array: " .. type(handles))
    end
    if handleCount == 0 then return unknown("no crime triggers enumerated") end

    local count = 0
    local unknownReason = nil
    for index = 1, handleCount do
        local okEntry, entry = pcall(function ()
            local handle = handles[index]
            if type(handle) == "nil" then error("empty trigger handle") end
            local okId, id = pcall(function () return Ext.Entity.HandleToUuid(handle) end)
            if not okId or type(id) ~= "string" or id == "" then
                local okFallback, fallback = pcall(function () return handle.Uuid.EntityUuid end)
                if okFallback and type(fallback) == "string" and fallback ~= "" then id = fallback end
            end
            if type(id) ~= "string" or id == "" then error("no trigger GUID") end
            local okRegion, region = pcall(function ()
                return handle.ServerCrimeRegionTrigger.Region
            end)
            if not okRegion or type(region) ~= "string" then region = "" end
            local area, areaError = crimeSpawnReadArea(handle)
            if not area then error(areaError or "unreadable TriggerArea") end
            return { id = id, region = region, area = area }
        end)
        if not okEntry then
            -- Do not return yet: a forced route must still refuse a confirmed hit in
            -- a later readable trigger. Remember the first uncertainty and finish
            -- scanning all readable triggers.
            if not unknownReason then
                unknownReason = "trigger " .. tostring(index) .. " unreadable: " .. tostring(entry)
            end
        else
            count = count + 1
            local okOverlap, hit = pcall(crimeSpawnAreaOverlap,
                entry.area, x, y, z, radius, height)
            if not okOverlap then
                if not unknownReason then
                    unknownReason = "trigger " .. tostring(index) .. " overlap failed: " .. tostring(hit)
                end
            elseif hit then
                local region = entry.region ~= "" and entry.region or "<empty>"
                return false, "candidate crime region " .. region .. " (" .. entry.id .. ")"
            end
        end
    end
    if unknownReason then return unknown(unknownReason) end
    if count == 0 then return unknown("no readable crime triggers") end
    return true, ""
end

-- Uniform caller wrapper. Existing explicit console force routes deliberately bypass
-- this candidate gate (see docs/chaos-engine.md); automatic callers must not set force.
-- Keeping the wrapper in Common.lua makes a missing gate fail closed in every channel.
function ChaosCrimeSpawnAllowed(x, y, z, opts)
    opts = opts or {}
    if opts.force == true then return true, "forced route" end
    if type(ChaosCrimeSpawnGate) ~= "function" then
        return false, "crime geometry gate unavailable"
    end
    local ok, allowed, reason = pcall(ChaosCrimeSpawnGate, x, y, z, opts)
    if not ok then return false, "crime geometry read failed: " .. tostring(allowed) end
    if allowed ~= true then return false, reason or "crime geometry refused" end
    return true, ""
end

local function crimePlacementReject(guid, reason)
    log("crime placement: reject", guid, reason)
    -- A corpse is loot, not a live unsafe spawn. Delete only after a successful
    -- not-dead read; an IsDead fault or an explicit delete refusal leaves the actor
    -- registered so the normal despawn/cleanup paths can still see it.
    local cleanup = "unknown"
    local okD, dead = pcall(Osi.IsDead, guid)
    if not okD then
        log("crime placement: liveness unreadable - leaving registered", guid, dead)
    elseif dead == 1 or dead == true then
        cleanup = "corpse"
        log("crime placement: corpse left for loot", guid)
    else
        local okDel, delResult = pcall(Osi.RequestDeleteTemporary, guid)
        if okDel and delResult ~= false then
            cleanup = "deleted"
        else
            log("crime placement: delete refused/failed - leaving registered", guid, delResult)
        end
    end
    if cleanup ~= "unknown" and type(ForgetSpawned) == "function" then
        pcall(ForgetSpawned, guid)
    end
    return false, reason, cleanup
end

-- Read the engine's actual post-AppearAtPosition position and apply the same gate.
-- This is the backstop for engine correction/fallback; the requested-coordinate check
-- alone cannot prove where the actor ended up. Force routes retain their old behavior.
-- The third return is cleanup state: deleted / corpse / unknown (and allowed/forced
-- for the corresponding non-rejection paths).
function ChaosCrimePlacementCheck(guid, opts)
    opts = opts or {}
    if opts.force == true then return true, "forced route", "forced" end
    local okD, dead = pcall(Osi.IsDead, guid)
    if not okD then return crimePlacementReject(guid, "actor liveness unreadable") end
    if dead == 1 or dead == true then
        if type(ForgetSpawned) == "function" then pcall(ForgetSpawned, guid) end
        return false, "dead", "corpse"
    end
    local okP, x, y, z = pcall(Osi.GetPosition, guid)
    if not okP or type(x) ~= "number" or type(y) ~= "number" or type(z) ~= "number" then
        return crimePlacementReject(guid, "final position unreadable")
    end
    local okGate, allowed, reason = pcall(ChaosCrimeSpawnAllowed, x, y, z, opts)
    if not okGate then
        return crimePlacementReject(guid, "crime geometry read failed: " .. tostring(allowed))
    end
    if not allowed then return crimePlacementReject(guid, reason) end
    return true, "", "allowed"
end

-- Bounded asynchronous final-position verification. A single early GetPosition can
-- still be the host-adjacent create spot (GOTCHAS §3), so automatic callers must not
-- treat one numeric read as proof of settlement. The watcher retries unreadable or
-- implausible reads, normally requires two credible reads, and optionally requires a stable
-- position near the requested target before allowing the spawn. The first attempt is
-- deliberately >=3s (fresh-delete lesson); callers can use a longer wild settle ladder.
-- Movement/settlement uncertainty alone never deletes: at the last rung the latest readable
-- position is still geometry-gated and the uncertainty is logged. Persistent unreadable
-- positions or uncertain geometry fail closed. onReject(guid, reason, cleanup) receives
-- deleted/corpse/unknown; unknown means the
-- actor was left registered for the ordinary cleanup paths. onDead is a separate
-- non-crime exit: the spawn registry is forgotten, but the corpse is not deleted or
-- mislabeled as a crime rejection.
function ChaosCrimePlacementWatch(guid, opts)
    opts = opts or {}
    if opts.force == true then return true, "forced route", "forced" end
    local ladder = opts.ladder or { 3000, 1000, 1000, 1000 }
    if type(ladder) ~= "table" or #ladder == 0 then
        ladder = { 3000, 1000, 1000, 1000 }
    end
    local minReads = math.max(1, tonumber(opts.minReads) or 2)
    local stableEps = tonumber(opts.stableEps) or 0.25
    local targetSlack = tonumber(opts.targetSlack) or 25
    local requireStable = opts.requireStable == true
    local attempt, reads = 0, 0
    local previous = nil
    local finished = false
    local verify

    local function callback(name, ...)
        if type(opts[name]) == "function" then pcall(opts[name], ...) end
    end
    local function reject(reason)
        if finished then return end
        finished = true
        local _, out, cleanup = crimePlacementReject(guid, reason)
        callback("onReject", guid, out, cleanup)
    end
    local function timerFailed(err)
        if finished then return end
        finished = true
        log("crime placement: verification timer unavailable - leaving registered", guid, err)
        callback("onReject", guid, "placement timer unavailable: " .. tostring(err), "unknown")
    end
    local function schedule(ms)
        if finished then return end
        local ok, err
        if opts.realtime then
            ok, err = pcall(Ext.Timer.WaitForRealtime, ms, verify)
        else
            ok, err = pcall(Ext.Timer.WaitFor, ms, verify)
        end
        if not ok then timerFailed(err) end
    end

    local function gateReadable(x, y, z, settlementUnconfirmed)
        if finished then return end
        local okGate, allowed, reason = pcall(ChaosCrimeSpawnAllowed, x, y, z, opts)
        if not okGate then
            if settlementUnconfirmed or attempt >= #ladder then
                reject("crime geometry read failed: " .. tostring(allowed))
            else
                schedule(ladder[attempt + 1])
            end
            return
        end
        if not allowed then
            -- Confirmed hits reject immediately. Unconfirmed geometry gets the
            -- remaining bounded reads, then fails closed rather than becoming safe.
            local confirmed = tostring(reason or ""):find("^candidate crime region") ~= nil
            if not confirmed and not settlementUnconfirmed and attempt < #ladder then
                schedule(ladder[attempt + 1])
                return
            end
            reject(reason or "crime geometry refused")
            return
        end
        finished = true
        if settlementUnconfirmed then
            -- Movement or an incomplete settle window is not, by itself, a reason
            -- to kill a healthy actor. The last readable position still had to pass
            -- the same fail-closed geometry gate; make the residual uncertainty visible.
            log("crime placement: settlement unconfirmed; geometry allowed last readable position", guid)
        end
        callback("onAllowed", guid, x, y, z, settlementUnconfirmed == true)
    end

    verify = function ()
        if finished then return end
        attempt = attempt + 1
        local last = attempt >= #ladder
        local okD, dead = pcall(Osi.IsDead, guid)
        if not okD then
            if last then reject("actor liveness unreadable")
            else schedule(ladder[attempt + 1]) end
            return
        end
        if dead == 1 or dead == true then
            finished = true
            if type(ForgetSpawned) == "function" then pcall(ForgetSpawned, guid) end
            callback("onDead", guid)
            return
        end
        local okP, x, y, z = pcall(Osi.GetPosition, guid)
        if not okP or type(x) ~= "number" or type(y) ~= "number" or type(z) ~= "number" then
            if last then reject("final position unreadable")
            else schedule(ladder[attempt + 1]) end
            return
        end

        local drift = nil
        if opts.target then
            local tx = tonumber(opts.target.x or opts.target[1])
            local ty = tonumber(opts.target.y or opts.target[2])
            local tz = tonumber(opts.target.z or opts.target[3])
            if not tx or not ty or not tz then
                reject("requested final-position target unreadable")
                return
            end
            drift = math.sqrt((x - tx) ^ 2 + (y - ty) ^ 2 + (z - tz) ^ 2)
            if drift > targetSlack then
                if last then gateReadable(x, y, z, true)
                else schedule(ladder[attempt + 1]) end
                return
            end
        end

        reads = reads + 1
        local changed = previous ~= nil and (
            math.abs(x - previous[1]) > stableEps
            or math.abs(y - previous[2]) > stableEps
            or math.abs(z - previous[3]) > stableEps)
        previous = { x, y, z }
        if requireStable and changed then
            if last then gateReadable(x, y, z, true)
            else schedule(ladder[attempt + 1]) end
            return
        end
        if reads < minReads then
            if last then gateReadable(x, y, z, true)
            else schedule(ladder[attempt + 1]) end
            return
        end

        gateReadable(x, y, z, false)
    end

    schedule(ladder[1])
    return true, "pending"
end

-- Full location gate for one spawn decision. Returns allowed, reason, region, crime -
-- region/crime are the live reads so callers keep their transition/discovery logging.
-- Order: level allowlist -> live region -> crime region -> level-name safe -> tutorial.
-- opts.anyCrime = true is the automatic wild/nemesis policy: ANY confirmed host crime
-- region refuses, not just the old safe-pattern subset. The default two-argument form
-- retains the legacy pattern behavior for existing callers and tests.
function ChaosLocationGate(host, levelName, opts)
    levelName = tostring(levelName or "")
    local allowed = false
    for _, p in ipairs(CHAOS_LEVEL_PATTERNS) do
        if levelName:find(p) then allowed = true break end
    end
    if not allowed then
        return false, "level " .. (levelName ~= "" and levelName or "?") .. " not in allowlist", "", ""
    end
    if not host or host == "" then return false, "no host character", "", "" end
    local region, crime = "", ""
    local okRg, rg = pcall(Osi.GetRegion, host)
    if okRg and type(rg) == "string" then region = rg end
    local okCR, cr = pcall(Osi.CharacterGetCrimeRegion, host)
    if okCR and type(cr) == "string" then crime = cr end
    for _, p in ipairs(CHAOS_SAFE_PATTERNS) do
        if region:find(p) then return false, "safe haven (region " .. region .. ")", region, crime end
    end
    for _, p in ipairs(CHAOS_SAFE_CRIME_PATTERNS) do
        if crime:find(p) then return false, "safe haven (crime region " .. crime .. ")", region, crime end
    end
    if opts and opts.anyCrime and crime ~= "" then
        return false, "crime region " .. crime, region, crime
    end
    for _, p in ipairs(CHAOS_SAFE_PATTERNS) do
        if levelName:find(p) then return false, "safe haven (level " .. levelName .. ")", region, crime end
    end
    if levelName:find("^TUT_") then return false, "tutorial level " .. levelName, region, crime end
    return true, "", region, crime
end

-- Total levels of the party (DB_Players rows), with the count. Falls back to
-- fallbackBase x max(1, partyCount) when the DB read fails or yields no levels.
function partyLevelTotal(fallbackBase)
    local guids = factGuids("DB_Players", 1)
    local total, n = 0, 0
    for _, g in ipairs(guids) do
        local okL, l = pcall(Osi.GetLevel, g)
        if okL and tonumber(l) then total = total + tonumber(l); n = n + 1 end
    end
    if n == 0 then
        local party = #guids
        return (fallbackBase or 1) * math.max(1, party), math.max(1, party)
    end
    return total, n
end

-- Party-size scale factor for head-count rolls (wild group size): 1.0 for a 4-person
-- party at the host's level, <1 for smaller parties, >1 for larger ones. No lower
-- boundary — small parties simply get smaller groups. PARTY_REF = 4 is the reference
-- party size (also the wave-budget normalizer below).
PARTY_REF = 4
function partyScale(base)
    local total = partyLevelTotal(base)
    return total / math.max(1, PARTY_REF * math.max(1, base or 1))
end

-- Wave budget from the party's TOTAL levels: floor(total x roll x budgetMul / PARTY_REF).
-- PARTY_REF = 4 keeps a 4-person same-level party exactly on the old formula
-- (hostLevel x rand(2-4) x budgetMul); smaller parties scale down freely (no floor).
function waveBudgetFor(totalLevels, roll, budgetMul)
    return math.floor(totalLevels * roll * (budgetMul or 1) / PARTY_REF)
end

-- v4.4 beta feedback (owner 2026-12-28: "11 reinforcements in one fight" at lvl4):
-- level-band budget overlay ON TOP of the v4.1 total-levels budget. v4.4 shipped TWO
-- multiplicative -25% overlays (host<5 -> x0.5625, host 5-7 -> x0.75, host 8+ -> x1.0);
-- v4.7 beta feedback (owner 2026-12-30: too easy after the v4.5 threat re-curation made
-- dangerous mobs cost more) removed the <lvl8 overlay and kept the <lvl5 one at -25%:
-- host<5 -> x0.75, host 5+ -> x1.0. That is exactly +33% budget on both previously
-- limited bands (0.5625 x 4/3 = 0.75, 0.75 x 4/3 = 1.0 — the tester's ask); 8+ untouched.
-- Keys off the host level (base) - the same signal the no-lvl>=5 mob gate uses. Applied at
-- the waveBudget call site (Chaos.lua), not inside waveBudgetFor, so the v4.1 formula and
-- its sims stay untouched.
function levelBudgetFactor(base)
    local f = 1.0
    if base and base < 5 then f = f * 0.75 end   -- single overlay: until lvl5 (pre-power-spike)
    return f
end

-- v3.75 honour-only random stat boost. The stats layer cannot split Tactician vs Honour
-- (DifficultyStatuses keys are only EASY/MEDIUM/NORMAL/HARD), so HEALTHBOOST_HARDCORE carries
-- the tactician random roll for both; on Honour this adds CHAOS_HONOUR_BOOST (pak stats) on
-- top. Dice/range boosts roll once per character at application and the rolled status instance
-- is saved with the character, so a mob's roll is stable across saves. Guarded by
-- HasActiveStatus so re-application never re-rolls an existing instance.
-- Shared humanoid test (v4.1 guardrail B / v4.4 HP strip): an explicit hint wins
-- (CHAOST_ prefix at team spawn sites, t == "Humanoid" for typed world enemies),
-- otherwise the race is read live. Unknown or unreadable races fail OPEN (treated
-- as NOT humanoid) to preserve current behavior for unmapped mobs.
local function mobHumanoidState(guid, hint)
    if hint == true then return "humanoid" end
    local okR, race = pcall(Osi.GetRace, guid, 0)
    if not okR or type(race) == "nil" or tostring(race) == "" then return "unknown" end
    if isHumanoidRace(race) then return "humanoid" end
    return "other"   -- readable non-humanoid OR unmapped race: preserve fail-open, no retry
end

function mobIsHumanoid(guid, hint)
    return mobHumanoidState(guid, hint) == "humanoid"
end

-- ===================== probe gate (owner 2026-12-31) =====================
-- Single CODE-ONLY switch for all probe console commands (!chaos_scaleprobe,
-- !chaos_despawnprobe, !chaos_identityprobe, !chaos_tagprobe, !chaos_tagprobe2,
-- !chaos_xpprobe).
-- NOT console-/in-game-overridable by design: flip this one line and repack.
-- Working branches keep it true; the released pak ships with false (flipped in
-- the release-prep commit) so official bytes carry no live probe surface.
-- v5.0 release: false. For probe sessions flip this one line to true and repack.
-- feat-xp-probe (2026-12-31/2026-01-01): TRUE for the XP-reward probe + feature
-- verification sessions (!chaos_xpprobe, obs044 rounds 1-4); release prep flipped
-- back to false for v5.3 (this commit) - probe files stay in the pak, gated.
-- v5.3 release: false.
PROBES_ENABLED = false
function probesEnabled() return PROBES_ENABLED end

-- ===================== OBS042 non-humanoid level scaling (2026-12-31) =============
-- Owner direction: universal stat-anchored scaling for ALL non-humanoids (humanoids
-- already scale via CHAOST teams). Levers live-confirmed by the OBS042 probe
-- (docs/GOTCHAS.md sec.20): Ability(Stat,N) statuses move live monster ability scores
-- and same-stat boosts from different statuses STACK additively; monster attack =
-- d20 + Proficiency + ability mod; Ability(Con) does NOT move baked HP (HP lever =
-- IncreaseMaxHP); Osi.AddPassive(guid,"ExtraAttack") works at runtime and double-attacks.
-- Knobs below are OWNER-TUNABLE; sim: tools/sim_scale.py (parses this file + the
-- generated statuses, fails on drift). Ladders generated into CHAOS_Boosts.txt by
-- tools/gen_scale_statuses.py (marked block; stats categories are file-name keyed).
SCALE_POINTS_MAX = 20          -- stat points cap; points = clamp(host-2, 0, MAX)
SCALE_EA_MIN_HOST = 5          -- ExtraAttack grant floor (SENSITIVE knob: native ea is
                               -- banned below host 5 by GATES ("TPK fuel") - keep aligned)
SCALE_EA_CHANCE_BASE = 0.5     -- owner groundrule 2026-12-31: per-mob EA roll chance at
SCALE_EA_CHANCE_STEP = 0.1     -- the floor host (50% at lvl5), +10% per level above it,
                               -- guaranteed from host 10+. Casters never get EA (below).
SCALE_HP_BANDS = {             -- descending host floors -> generated status (host 1-4: none)
  { 40, "CHAOS_SCALE_HP_6" },   -- host 40+ (level cap is 50; added beyond the accepted
  { 25, "CHAOS_SCALE_HP_5" },   -- 25+ top band so scaling does not flatline - owner review)
  { 15, "CHAOS_SCALE_HP_4" },
  { 9,  "CHAOS_SCALE_HP_3" },
  { 5,  "CHAOS_SCALE_HP_2" },
}
SCALE_COST_BANDS = {           -- descending host floors -> spent-cost multiplier for
  { 40, 3.0 },                 -- non-humanoid picks (budget coupling). Pick-fitting stays
  { 25, 2.5 },                 -- uncoupled -> bounded overshoot of at most one mob per wave.
  { 15, 2.0 },
  { 9,  1.5 },
  { 5,  1.25 },
}
SCALE_PRIO_W = { 0.6, 0.3, 0.1 }   -- per-point primary/secondary/tertiary weights
local SCALE_TOKEN = { str = "Strength", dex = "Dexterity", con = "Constitution",
                      int = "Intelligence", wis = "Wisdom", cha = "Charisma" }
local SCALE_TIERS = { 16, 8, 4, 2, 1 }   -- binary ladder tiers (stacking confirmed)

local function scaleBandRow(rows, base)
  for _, row in ipairs(rows) do if base >= row[1] then return row[2] end end
  return nil
end

-- effective_cost multiplier for scaled (non-humanoid) picks; 1 = uncoupled.
-- Wired into the spent accumulators (Chaos.lua pack loop, Wild.lua pool mode);
-- pick-fitting intentionally stays uncoupled (bounded overshoot, see SCALE_COST_BANDS).
function scaleCostFactor(base, typeName)
  if not base or typeName == "Humanoid" then return 1 end
  return scaleBandRow(SCALE_COST_BANDS, base) or 1
end

-- primary = highest of str/dex/wis/cha (casters emerge naturally: wis/cha dominate
-- their stat blocks); secondary = con (saves - con never drives monster offense since
-- HP is baked); tertiary = next highest of str/dex/wis/cha. A CSV scale_prio override
-- (builder-emitted sp/ss/st short tokens) wins when present.
local function scalePriority(e)
  if e and e.sp and e.ss then
    return e.sp, e.ss, e.st or e.ss
  end
  local function val(k) return tonumber(e and e[k]) or 0 end
  local off = { str = val("str"), dex = val("dex"), wis = val("wis"), cha = val("cha") }
  local order = { "str", "dex", "wis", "cha" }
  table.sort(order, function (a, b) return off[a] > off[b] end)
  return order[1], "con", order[2]
end

local function applyScaleStatus(guid, name)
  local okHas, has = pcall(Osi.HasActiveStatus, guid, name)
  if okHas and (has == 1 or has == true) then return false end  -- never re-apply
  return pcall(Osi.ApplyStatus, guid, name, -1, 1, guid)
end

-- Call at our 3 spawn sites (Chaos.lua spawnCreature, Wild.lua spawnWildMob,
-- Nemesis.lua spawnParty) right after applyHumanoidHpGuard; hint = the same CHAOST_
-- prefix expression passed to applyHonourBoost. Only OUR spawns are ever passed here
-- (vanilla world mobs and the combat-discovery honour-boost path are NOT scaled).
function applyLevelScale(guid, entry, base, hint)
  if not guid or guid == "" or not base then return end
  if mobIsHumanoid(guid, hint) then
    log("scale skipped (humanoid):", guid)
    return
  end
  entry = entry or {}
  local points = math.max(0, math.min(SCALE_POINTS_MAX, base - 2))
  local p, s, t = scalePriority(entry)
  local amounts = {}
  local function bump(code) amounts[code] = (amounts[code] or 0) + 1 end
  for _ = 1, points do
    local r = math.random()
    if r < SCALE_PRIO_W[1] then bump(p)
    elseif r < SCALE_PRIO_W[1] + SCALE_PRIO_W[2] then bump(s)
    else bump(t) end
  end
  local applied = {}
  for code, amt in pairs(amounts) do
    if SCALE_TOKEN[code] then
      for _, tier in ipairs(SCALE_TIERS) do
        while amt >= tier do
          if applyScaleStatus(guid, "CHAOS_SCALE_" .. code:upper() .. "_" .. tier) then
            applied[#applied + 1] = code .. "+" .. tier
          end
          amt = amt - tier
        end
      end
    end
  end
  local hpStatus = scaleBandRow(SCALE_HP_BANDS, base)
  if hpStatus then applyScaleStatus(guid, hpStatus) end
  local ea = "no"
  if entry.ea then
    ea = "native"
  elseif base >= SCALE_EA_MIN_HOST and (p == "str" or p == "dex") then
    -- owner groundrule 2026-12-31: casters (wis/cha/int primary) NEVER get EA;
    -- physical attackers roll a per-mob chance rising with host level.
    local okHas, has = pcall(Osi.HasPassive, guid, "ExtraAttack")
    if okHas and (has == 1 or has == true) then
      ea = "present"
    else
      local chance = math.min(1, SCALE_EA_CHANCE_BASE
                              + SCALE_EA_CHANCE_STEP * (base - SCALE_EA_MIN_HOST))
      if math.random() < chance then
        local okEA = pcall(Osi.AddPassive, guid, "ExtraAttack")
        ea = okEA and "granted" or "failed"
      else
        ea = "rolled-no"
      end
    end
  elseif base >= SCALE_EA_MIN_HOST then
    ea = "caster-skip"
  end
  log("scale: host", base, "pts", points, "->",
      (#applied > 0) and table.concat(applied, ",") or "none",
      "| hp", hpStatus or "none", "| ea", ea)
end

function applyHonourBoost(guid, skipHumanoid)
    if difficultyTier() ~= "honour" then return end
    if not guid or guid == "" then return end
    -- v4.1 guardrail B (owner 2026-12-27): humanoids do NOT get the honour HP boost.
    if mobIsHumanoid(guid, skipHumanoid) then
        log("honour boost skipped (humanoid guardrail):", guid)
        return
    end
    pcall(function ()
        local okH, has = pcall(Osi.HasActiveStatus, guid, "CHAOS_HONOUR_BOOST")
        if okH and (has == 1 or has == true) then return end
        local ok, err = pcall(Osi.ApplyStatus, guid, "CHAOS_HONOUR_BOOST", -1, 1, guid)
        if ok then
            log("honour boost applied (CHAOS_HONOUR_BOOST):", guid)
        else
            log("honour boost threw for", guid, "-", tostring(err))
        end
    end)
end

-- v4.4 obs 027-9/027-10: removing HEALTHBOOST_HARDCORE cannot work on its own. A live
-- explicit-null removal immediately read count/active/applied = 0/0/0, then the difficulty
-- route created a NEW handle, sync entity and boost entities within 500 ms and rerolled HP.
-- The proven fix is a permanent hidden CHAOS_HUMANOID_HP_GUARD status whose only boost is
-- StatusImmunity(HEALTHBOOST_HARDCORE). In the live A/B its application cleared the existing
-- instance without any RemoveStatus call and kept hardcore absent through +10 s (MaxHP
-- 112 -> 99, hardcore's HP/attack/DC boost entities gone). Monsters and players are untouched;
-- unknown races keep the existing fail-OPEN policy, with two bounded retries only for a
-- transient GetRace error/empty read. Apply on every tier: the guard is cheap, and waiting
-- for a difficulty reading previously missed late application.
--
-- Returns true only when ApplyStatus was SENT, never when removal/verification succeeded.
-- Verification is read-only and bounded to two readbacks; there is deliberately no removal loop.
local HP_GUARD_PENDING = {}
local HP_GUARD_RETRY_LEASE_MS = 10000
local function retryHumanoidRaceRead(guid)
    local pending = HP_GUARD_PENDING[guid]
    if pending then
        local now = MonotonicMs()
        if now and now - pending.at < HP_GUARD_RETRY_LEASE_MS then return false end
        -- A lost callback must not suppress this guid for the rest of the session.
        HP_GUARD_PENDING[guid] = nil
        log("humanoid HP guard: race-retry lease expired; re-arming:", guid)
    end
    local token = { at = MonotonicMs() or 0 }
    HP_GUARD_PENDING[guid] = token
    local function clearPending()
        if HP_GUARD_PENDING[guid] == token then HP_GUARD_PENDING[guid] = nil end
    end
    log("humanoid HP guard: race unreadable; bounded retry armed:", guid)
    local attempts = 0
    local function retry()
        if HP_GUARD_PENDING[guid] ~= token then return end   -- stale callback after lease re-arm
        attempts = attempts + 1
        local okD, dead = pcall(Osi.IsDead, guid)
        if okD and statusOn(dead) then
            clearPending()
            return
        end
        local state = mobHumanoidState(guid)
        if state == "humanoid" then
            clearPending()
            applyHumanoidHpGuard(guid, true)   -- race is now proven; use the explicit hint
            return
        end
        if state == "other" or attempts >= 2 then
            clearPending()
            if state == "unknown" then
                log("humanoid HP guard: race still unreadable after two retries;",
                    "fail open without guard:", guid)
            end
            return
        end
        pcall(Ext.Timer.WaitForRealtime, 2000, retry)
    end
    local okT, errT = pcall(Ext.Timer.WaitForRealtime, 500, retry)
    if not okT then
        clearPending()
        log("humanoid HP guard race-retry timer threw for", guid, "-", tostring(errT))
    end
    return true
end

function applyHumanoidHpGuard(guid, humanoidHint)
    if not guid or guid == "" then return false end
    local state = mobHumanoidState(guid, humanoidHint)
    if state == "other" then return false end
    if state == "unknown" then
        retryHumanoidRaceRead(guid)
        return false   -- no ApplyStatus sent yet; the bounded retry may still prove humanoid
    end
    local okG, applied = pcall(Osi.HasAppliedStatus, guid, HP_GUARD_STATUS)
    if not okG then
        okG, applied = pcall(Osi.HasActiveStatus, guid, HP_GUARD_STATUS)
    end
    if okG and statusOn(applied) then return false end   -- already active or settling

    local okA, err = pcall(Osi.ApplyStatus, guid, HP_GUARD_STATUS, -1, 1, guid)
    if not okA then
        log("humanoid HP guard apply threw for", guid, "-", tostring(err))
        return false
    end
    log("humanoid HP guard apply sent (", HP_GUARD_STATUS, "):", guid)

    local attempts = 0
    local function verify()
        attempts = attempts + 1
        local okD, dead = pcall(Osi.IsDead, guid)
        if okD and statusOn(dead) then return end
        local okGA, guardActive = pcall(Osi.HasActiveStatus, guid, HP_GUARD_STATUS)
        local okGP, guardApplied = pcall(Osi.HasAppliedStatus, guid, HP_GUARD_STATUS)
        local okHA, hardActive = pcall(Osi.HasActiveStatus, guid, HARD_STATUS)
        local okHP, hardApplied = pcall(Osi.HasAppliedStatus, guid, HARD_STATUS)
        local guardOn = okGA and statusOn(guardActive)
        if not okGA then guardOn = okGP and statusOn(guardApplied) end
        local hardOn = (okHA and statusOn(hardActive)) or (okHP and statusOn(hardApplied))
        if guardOn and not hardOn then
            log("humanoid HP guard verified:", guid,
                "guard active/applied", tostring(guardActive), "/", tostring(guardApplied),
                "hardcore active/applied", tostring(hardActive), "/", tostring(hardApplied))
            return
        end
        if attempts < 2 then
            pcall(Ext.Timer.WaitForRealtime, 2000, verify)
        else
            log("humanoid HP guard WARNING: not verified after two readbacks:", guid,
                "guard active/applied", tostring(guardActive), "/", tostring(guardApplied),
                "hardcore active/applied", tostring(hardActive), "/", tostring(hardApplied))
        end
    end
    local okT, errT = pcall(Ext.Timer.WaitForRealtime, 500, verify)
    if not okT then log("humanoid HP guard verify timer threw for", guid, "-", tostring(errT)) end
    return true
end

-- Act 2 Shadow Curse (obs047 follow-up, owner 2027-01-02). SCL_AREA applies
-- SCL_SHADOW_CURSE; removing the base can immediately apply _1 while the area is
-- present, and _1/_2/_3 tick onward to the 16d4 _4 stack. A plain RemoveStatus is
-- therefore insufficient. CHAOS_SCL_CURSE_GUARD instead carries StatusImmunity for
-- all five damaging statuses, using the same clear-and-block mechanism proven for
-- HEALTHBOOST_HARDCORE in obs027-10. Curse-specific clearance still needs live proof.
-- Apply sent is not claimed as success: bounded 500 ms/2 s readbacks verify the guard
-- and all five curse statuses, with at most one repair apply and a final WARNING.
-- Apply on EVERY SCL_ gameplay spawn, not only when a fresh read happens to show the
-- curse: area statuses can arrive as the new actor settles. The earliest call site is
-- immediately after CreateAtObject succeeds. Non-SCL levels and direct diagnostic
-- probe spawns are untouched. SCL_AREA, travel, Moonshield and the separate UNDEAD
-- status are deliberately not changed; no runtime SetTag or RemoveStatus is used.
local SCL_CURSE_GUARD_STATUS = "CHAOS_SCL_CURSE_GUARD"
local SCL_CURSE_STATUSES = {
    "SCL_SHADOW_CURSE", "SCL_SHADOW_CURSE_1", "SCL_SHADOW_CURSE_2",
    "SCL_SHADOW_CURSE_3", "SCL_SHADOW_CURSE_4",
}
local function sclStatusOn(value)
    return value == 1 or value == true
end

-- Returns readable, present, applied, active. A positive read proves presence even
-- if the other route fails; confirmed absence requires BOTH routes to answer negative.
local function sclReadStatus(guid, status)
    local okP, applied = pcall(Osi.HasAppliedStatus, guid, status)
    if okP and sclStatusOn(applied) then return true, true, applied, nil end
    local okA, active = pcall(Osi.HasActiveStatus, guid, status)
    if okA and sclStatusOn(active) then return true, true, applied, active end
    if okP and okA then return true, false, applied, active end
    return false, false, applied, active
end

local function sclGuardPresent(guid)
    local _, present = sclReadStatus(guid, SCL_CURSE_GUARD_STATUS)
    return present == true
end

local function sclList(items)
    return #items > 0 and table.concat(items, ",") or "none"
end

local function sclCurseSnapshot(guid)
    local present, unreadable = {}, {}
    for _, status in ipairs(SCL_CURSE_STATUSES) do
        local readable, has = sclReadStatus(guid, status)
        if not readable then
            unreadable[#unreadable + 1] = status
        elseif has then
            present[#present + 1] = status
        end
    end
    return present, unreadable
end

-- Bounded verification: 500 ms first read, at most ONE repair apply, then one final
-- read 2 s later. Confirmed absence/presence drives repair; uncertain reads never
-- cause a blind duplicate. There is no RemoveStatus or retry loop.
local function sclVerifyCurseGuard(guid, attempt)
    local okD, dead = pcall(Osi.IsDead, guid)
    if okD and sclStatusOn(dead) then return end
    local guardReadable, guardPresent, guardApplied, guardActive =
        sclReadStatus(guid, SCL_CURSE_GUARD_STATUS)
    local present, unreadable = sclCurseSnapshot(guid)
    if guardReadable and guardPresent and #present == 0 and #unreadable == 0 then
        log("scl curse guard verified:", guid,
            "guard active/applied", tostring(guardActive) .. "/" .. tostring(guardApplied),
            "curse present", sclList(present), "unreadable", sclList(unreadable))
        return
    end
    if attempt >= 2 then
        log("scl curse guard WARNING: not verified after two readbacks:", guid,
            "guard readable/present", tostring(guardReadable) .. "/" .. tostring(guardPresent),
            "guard active/applied", tostring(guardActive) .. "/" .. tostring(guardApplied),
            "curse present", sclList(present), "unreadable", sclList(unreadable))
        return
    end
    if guardReadable and (not guardPresent or #present > 0) then
        local ok, err = pcall(Osi.ApplyStatus, guid, SCL_CURSE_GUARD_STATUS, -1, 1, guid)
        log("scl curse guard repair apply", ok and "sent" or ("threw: " .. tostring(err)), guid)
    end
    local okT, errT = pcall(Ext.Timer.WaitForRealtime, 2000, function ()
        sclVerifyCurseGuard(guid, 2)
    end)
    if not okT then
        log("scl curse guard WARNING: final verify timer threw for", guid, "-", tostring(errT))
    end
end

function applyShadowCurseGuard(guid, levelName)
    if not guid or guid == "" then return false end
    if not tostring(levelName or ""):find("^SCL_") then return false end
    if sclGuardPresent(guid) then return false end   -- active or still settling
    local ok, err = pcall(Osi.ApplyStatus, guid, SCL_CURSE_GUARD_STATUS, -1, 1, guid)
    if not ok then
        log("scl curse guard apply threw for", guid, "-", tostring(err))
        return false
    end
    log("scl curse guard apply sent (", SCL_CURSE_GUARD_STATUS, "):", guid,
        "level", tostring(levelName))
    local okT, errT = pcall(Ext.Timer.WaitForRealtime, 500, function ()
        sclVerifyCurseGuard(guid, 1)
    end)
    if not okT then
        log("scl curse guard WARNING: first verify timer threw for", guid, "-", tostring(errT))
    end
    return true
end

-- registry of every character THIS MOD spawned (wave reinforcements + wild groups):
-- lets the reinforcement engine recognize "this fight is against our own patrol"
-- and skip stacking a second wave on top of it (owner request 2026-10-31, in-game:
-- leftovers of an earlier wave became a patrol and triggered a fresh wave)
local SPAWNED = {}
-- Osiris GUIDSTRINGs come in two shapes ("Name_<guid>" vs raw "<guid>"), and events
-- may use either; normalize to the raw 36-char guid so matches never silently fail
local function rawGuid(g)
    return tostring(g):match("([0-9a-fA-F][0-9a-fA-F%-]+)$")
end
function markSpawned(guid)
    local raw = rawGuid(guid)
    if raw then
        SPAWNED[guid] = true
        SPAWNED[raw] = true
    end
end
function isSpawned(guid)
    if guid == nil then return false end
    if SPAWNED[guid] then return true end
    local raw = rawGuid(guid)
    return raw ~= nil and SPAWNED[raw] == true
end

-- Persistent "this is ours" signature. BG3 SAVES temporary characters (in-game
-- 2026-10-31: a wild pack survived a save/load and became an orphan - not in any
-- Lua table, so it had no TTL/monitoring and the reinforcement engine waved onto
-- it). Tags persist in saves, so every spawn gets tagged and discovery checks the
-- tag. ⚠️ The faction is NOT an identity marker (v3.104, obs #014): WILD_EVIL_FACTION is
-- vanilla's GENERIC evil-NPC faction (`SetFaction(_Druid,
-- (FACTION)Evil_NPC_64321d50-…)` at Gustav/.../Act1_DEN_DruidAttack.txt:2072), and whole
-- vanilla encounters are baked into it - the owner's Underdark fight (Duergar squad, drow
-- Absolute Guard) carried it on every mob, so a faction hit cancelled two rolled waves as
-- "our own patrol". It stays only as the faction we SPAWN packs into (Wild.lua).
-- OBS037 (2026-12-30): the MINTED full form (Name_UUID). The bare "CHAOS_Spawn" name was
-- refused by the engine (OBS034/036: IsTagged nil, SetTag a silent no-op) until the tag was
-- minted via Public/ChaosReinforcements/Tags/7dbec34c-….lsf (tools/gen_spawn_tag.py,
-- commit edb9e68, install-4). Proven live OBS037-4: IsTagged full/raw = 1 after a runtime
-- write; OBS037-1: template-borne tags are not runtime-clearable. Our CHAOST/CHAOSDRESSED
-- templates carry the same UUID from creation, so isOurs also sees template-borne tags on
-- reloaded actors; tagAsOurs (called at every spawn) covers pool-mode spawns whose vanilla
-- templates cannot carry it. Frozen identity — do not reword (tools/gen_spawn_tag.py).
CHAOS_TAG = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
WILD_EVIL_FACTION = "Evil NPC_64321d50-d516-b1b2-cfac-2eb773de1ff6"

function tagAsOurs(guid)
    if guid and guid ~= "" then
        local ok, err = pcall(Osi.SetTag, guid, CHAOS_TAG)
        if not ok then log("SetTag threw for", guid, "-", tostring(err)) end
    end
end

-- Returns (bool, channel) so a cancel can name WHICH channel matched - obs #014 was
-- un-debuggable because the log said only "our own patrol" without saying on what evidence.
function isOurs(guid)
    if guid == nil then return false end
    if isSpawned(guid) then return true, "registry" end
    local ok, tagged = pcall(Osi.IsTagged, guid, CHAOS_TAG)
    if ok and tonumber(tagged) == 1 then
        markSpawned(guid)
        return true, "tag"
    end
    return false
end

-- Is the Osiris object a CHARACTER? A fight roster also carries items, decoders and
-- surfaces (obs #014: a stolen-goods brawl had potions, torches, bombs, mushroom piles and
-- toxic walls as "enemies" - 19 participants of which ~9 were mobs, and CHAOS_HONOUR_BOOST
-- went onto the lot). `IsCharacter(_Object, _Result)` is a vanilla query (used by
-- SharedDev/.../GLO_DifficultyModes.txt), so SE answers it; no usable answer = keep the
-- actor, because dropping a real mob is worse than keeping a torch.
local characterQueryOk = nil
function isCharacterGuid(guid)
    local ok, res = pcall(Osi.IsCharacter, guid)
    if not ok then
        -- say once that the filter is inert, so a log full of potions has a reason attached
        if characterQueryOk ~= false then
            characterQueryOk = false
            log("isCharacter: Osi.IsCharacter unavailable -", tostring(res),
                "- roster filter OFF, items stay in the enemy list")
        end
        return true
    end
    if characterQueryOk == nil then characterQueryOk = true end
    if type(res) == "boolean" then return res end
    local n = tonumber(res)
    return n == nil or n ~= 0
end


-- v3.48.4 (obs #004 "Not Found" humanoids): spawn names are remembered in a savegame-
-- persistent ModVar so a SessionLoaded sweep can re-apply them to mobs that survived a
-- save (their tag persists, but the spawn-time namefix never re-runs on load).
CHAOS_MODULE_UUID = "d5afd252-101b-449b-ae74-c792a73d64ff"
pcall(Ext.Vars.RegisterModVariable, CHAOS_MODULE_UUID, "SpawnNames",
      { Server = true, Client = false, SyncToClient = false })

-- Display-only native-level label (owner-selected after the lvl-1 monster report).
-- This reads the actor's POST-SPAWN Osi.GetLevel and changes only the story display
-- string.  It never writes LevelOverride, EocLevel, stats, HP, AC, progressions, or
-- budget values; in particular Osi.SetLevel is a known bg3.exe hard-crash landmine.
-- The second return value says whether a real level was read, so callers can retry an
-- unsettled spawn instead of inventing a placeholder such as [L?].
function NativeLevelBase(name)
    local text = tostring(name or "")
    local base = text:match("^(.-)%s+%[L%d+%]$")
    if not base or base == "" then return text end
    return base
end

function NativeLevelName(guid, name)
    if not name then return name, false end
    local original = tostring(name)
    if original == "" then return original, false end
    local ok, raw = pcall(Osi.GetLevel, guid)
    local level = ok and tonumber(raw) or nil
    if not level or level < 1 then return original, false end
    local okFmt, labeled = pcall(string.format, "%s [L%d]",
                                 NativeLevelBase(original), math.floor(level))
    if not okFmt then return original, false end
    return labeled, true
end

function RememberSpawnName(guid, nm)
    if not guid or guid == "" or not nm or nm == "" then return end
    pcall(function ()
        local vars = Ext.Vars.GetModVariables(CHAOS_MODULE_UUID)
        if not vars then return end
        local t = vars.SpawnNames
        if type(t) ~= "table" then t = {} end
        local n = 0
        for _ in pairs(t) do n = n + 1 end
        if n > 500 then t = {} end   -- cap: guids of long-deleted mobs would pile up
        t[guid] = nm
        vars.SpawnNames = t
    end)
end

-- Read-only SpawnNames snapshot for !chaos_log. SpawnNames is deliberately modvar-only
-- (unlike the fallback ledgers below), so read that store directly and never call the
-- backend probe: a diagnostic command must not write a marker or migrate a ledger.
-- Returns an array of { guid, name } rows, or nil + a reason when the store is unreadable.
function SpawnNameEntries()
    local ok, vars = pcall(function ()
        return Ext.Vars.GetModVariables(CHAOS_MODULE_UUID)
    end)
    if not ok then return nil, tostring(vars) end
    if type(vars) == "nil" then return nil, "mod variables unavailable" end
    local okN, names = pcall(function () return vars.SpawnNames end)
    if not okN then return nil, tostring(names) end
    if type(names) == "nil" then
        return {}, "SpawnNames absent (empty or not registered)"
    end
    local out = {}
    local okPairs, err = pcall(function ()
        for guid, name in pairs(names) do
            out[#out + 1] = { guid = tostring(guid), name = tostring(name) }
        end
    end)
    if not okPairs then return nil, tostring(err) end
    table.sort(out, function (a, b)
        if a.guid == b.guid then return a.name < b.name end
        return a.guid < b.guid
    end)
    return out
end

local function nameIsBlank(txt)
    return txt == "" or txt == "Not Found" or txt == "nil" or txt:find("^ResStr_") ~= nil
end

-- re-apply remembered names to persisted spawned mobs whose rendered name is blank
-- (template loca handle not resolving shows as "Not Found" in the UI).  A nonblank
-- name with the same base also gets its native-level suffix added/refreshed; a
-- distinct leader/villain name is left for RestoreLeaderNames instead of being
-- overwritten by this ordinary-spawn sweep.
function SweepSpawnNames(tag)
    tag = tag or "sweep"
    pcall(function ()
        local vars = Ext.Vars.GetModVariables(CHAOS_MODULE_UUID)
        local names = type(vars) == "table" and vars.SpawnNames or nil
        if type(names) ~= "table" then return end
        for guid, nm in pairs(names) do
            pcall(function ()
                if type(nm) ~= "string" or nm == "" then return end
                local okE, ent = pcall(Ext.Entity.Get, guid)
                if not okE or not ent then return end   -- deleted mob - leave it
                local okD, dn = pcall(function () return ent.DisplayName end)
                if not okD or not dn then return end
                local okT, txt = pcall(function () return tostring(dn.Name:Get()) end)
                if not okT then return end
                local desired, labeled = NativeLevelName(guid, nm)
                local sameBase = NativeLevelBase(txt) == NativeLevelBase(nm)
                local needsLabel = labeled and sameBase and txt ~= desired
                if nameIsBlank(txt) or needsLabel then
                    pcall(Osi.SetStoryDisplayName, guid, desired)
                    log(tag .. " namefix:", guid, "(" .. txt .. ") ->", desired)
                end
            end)
        end
    end)
end

-- v3.104: the SpawnNames ledger (guid -> name, savegame-persistent) is a second registry
-- source: every named spawn from a previous session is "ours" again on load, without
-- waiting for a tag hit. (The wild adopt pass covers group members; this covers wave
-- leftovers, which is what the patrol guard needs.)
function RebuildSpawnRegistry()
    pcall(function ()
        local vars = Ext.Vars.GetModVariables(CHAOS_MODULE_UUID)
        local names = type(vars) == "table" and vars.SpawnNames or nil
        if type(names) ~= "table" then return end
        local n = 0
        for guid in pairs(names) do
            markSpawned(guid)
            n = n + 1
        end
        if n > 0 then log("registry:", n, "spawn(s) re-registered from the SpawnNames ledger") end
    end)
end

-- Migrate humanoids restored from an older save. SpawnNames is modvar-only, so union it with
-- the PROBED ledger backend (gear owners, leader names and wild-group members) instead of
-- assuming that one store worked. Every source is already mod-written; vanilla actors are not
-- enumerated. Combat discovery is the final safety net for a tagged spawn missing from all
-- ledgers. Returns the number of ApplyStatus calls sent (race retries are not counted).
function SweepHumanoidHpGuards(tag, attempt)
    attempt = tonumber(attempt) or 1
    local sent, candidates = 0, 0
    local backendPending = false
    local seen = {}
    local function add(guid)
        if not guid or guid == "" then return end
        guid = tostring(guid)
        if seen[guid] then return end
        seen[guid] = true
        -- Missing/stale ledger rows must not arm per-guid race retries or spam the log.
        local okE, ent = pcall(Ext.Entity.Get, guid)
        if not okE or not ent then return end
        candidates = candidates + 1
        local okD, dead = pcall(Osi.IsDead, guid)
        if okD and not statusOn(dead) then
            if applyHumanoidHpGuard(guid) then sent = sent + 1 end
        end
    end
    pcall(function ()
        local vars = Ext.Vars.GetModVariables(CHAOS_MODULE_UUID)
        local names = type(vars) == "table" and vars.SpawnNames or nil
        if type(names) == "table" then
            for guid in pairs(names) do add(guid) end
        end
        if LedgerBackend then
            local backend = LedgerBackend()
            if type(backend) == "nil" then backendPending = true end
        end
        if not backendPending and type(LedgerRead) == "function" then
            local function entries(name)
                local ok, available, list = pcall(LedgerRead, name)
                if ok and available and type(list) == "table" then return list end
                return {}
            end
            for _, entry in ipairs(entries("ChaosLeakedGear")) do
                local owner = tostring(entry):match("^[^|]+|(.+)$")
                if owner then add(owner) end
            end
            for _, entry in ipairs(entries("ChaosLeaderNames")) do
                local guid = tostring(entry):match("^([^|]+)|")
                if guid then add(guid) end
            end
            for _, entry in ipairs(entries("ChaosGroups")) do
                local members = tostring(entry):match("^%d+|%d+|%d+|[^|]*|(.+)$")
                if members then
                    for guid in members:gmatch("[^,]+") do add(guid) end
                end
            end
        end
    end)
    if candidates > 0 then
        log(tostring(tag or "sweep") .. ": humanoid HP guard scanned", candidates,
            "remembered spawn(s); apply sent", sent)
    end
    if backendPending then
        if attempt <= 3 then
            log(tostring(tag or "sweep") .. ": ledger backend not ready - HP guard sweep retry",
                attempt, "of 3 in 3s")
            local okT, errT = pcall(Ext.Timer.WaitForRealtime, 3000, function ()
                pcall(SweepHumanoidHpGuards, tag, attempt + 1)
            end)
            if not okT then
                log(tostring(tag or "sweep") .. ": HP guard sweep retry timer threw -",
                    tostring(errT), "; combat discovery remains the fallback")
            end
        else
            log(tostring(tag or "sweep") ..
                ": ledger backend still undecided; probed ledgers skipped - combat discovery remains")
        end
    end
    return sent
end

-- "is this ours?" used to live here; v3.104 moved it next to the tag constant above so the
-- faction landmine and the ownership channels sit in one place.

-- over-level tolerance: SetLevel is refused by some templates (in-game: a native
-- lvl-10 Flaming Fist caster kept its lvl-10 spell list while "hp 7" passed every
-- pick gate); after spawning we read the real level and despawn above this line
OVERLEVEL_TOLERANCE = 1   -- despawn if native lvl > base + LEVEL_JITTER + this

-- Shared engine helpers (used by Chaos.lua AND Wild.lua):
DEFAULT_TYPES = { "Beast", "Monstrosity", "Humanoid", "Undead", "Fiend" }

-- native-stat gates: at low levels pick creatures that are NATIVELY harmless
GATES = {
    [1] = { stat = 12, ac = 14, hp = 20 },
    [2] = { stat = 14, ac = 15, hp = 35 },
    -- act-progression proxy (owner: act1 mobs in act1, act2+1 in act2, all in act3):
    -- act info is NOT systematically encoded in template names, so we approximate by
    -- native power - blocks act-3-flavored stat blocks (e.g. Wyrmsway str-20 skeletons)
    -- until the party is act-2 strength; lvl5+ (act 3) stays fully open
    [3] = { stat = 16, ac = 16, hp = 60 },
    [4] = { stat = 20, ac = 18, hp = 100 },
}

function rowGuid(row)
    if type(row) ~= "table" then return row end
    for _, k in ipairs({ "Object", "Character", "Player", "PartyMember", "Target" }) do
        if row[k] ~= nil and row[k] ~= "" then return row[k] end
    end
    for _, v in ipairs(row) do
        if type(v) == "string" and v ~= "" then return v end
    end
    return nil
end

-- ncols MUST match the database's column count (SE names DBs by arity)
function factGuids(dbName, ncols)
    local db = Osi[dbName]
    if not db then return {} end
    local ok, rows = pcall(function () return db:Get(table.unpack({}, 1, ncols or 1)) end)
    if not ok then log(dbName .. ":Get threw:", rows); return {} end
    local out = {}
    if type(rows) == "table" then
        for _, row in pairs(rows) do
            local g = rowGuid(row)
            if g then out[#out + 1] = g end
        end
    end
    return out
end

-- native-stat gate for the player's level: nil = entry is fine
-- typeName (optional 3rd arg) enables the heavy-type floor check HERE so a curated
-- min_host entry can override it per-entry (gatedPool passes it; 2-arg callers keep
-- the old behavior - the floor used to live only in gatedPool).
function passesGate(e, base, typeName)
    -- v3.48.3 (obs #003): never spawn from *_Player_* root templates - they create
    -- player-flagged characters (a lvl1 "Dwarf Commoner" joined the party mid
    -- recruit-dialog) and carry LevelOverride 1 regardless of party level.
    if e.id and e.id:find("_Player_", 1, true) then return false end
    -- v4.5 P1 #3 curation (owner 2026-12-28/29): min_host = curated FIRST HOST from
    -- tools/db_hosts.txt (CSV first_host intent where it differs from the native
    -- gates). Owner intent REPLACES the native-stat GATES table (incl. the v4.4
    -- untagged ceiling and the ea ban) and the heavy-type floor for this entry, in
    -- BOTH directions (earlier or later). NOT replaced: the tagged-level rules
    -- below (the v4.1 "no lvl>=5 before host 5" beta fix stays absolute - a tagged
    -- lvl>=5 entry can never be curated below host 5) and the post-spawn backstops
    -- (Chaos.lua spawnCreature / Wild.lua spawnWildMob / Nemesis.lua spawnParty),
    -- which remain the only real-level enforcement for UNTAGGED entries.
    if e.min_host then
        if not base or base < e.min_host then return false end
        if e.lvl and e.lvl > base + LEVEL_JITTER then return false end
        if e.lvl and e.lvl >= 5 and base < 5 then return false end
        return true
    end
    if typeName and HEAVY_TYPES[typeName] and base < HEAVY_LEVEL then return false end
    -- native level gate: a stat block that is natively several levels above the party
    -- (Floating_Head etc.) is out-of-depth even when its hp/ac pass (lvl-7 vs lvl-2 party)
    if e.lvl and e.lvl > base + LEVEL_JITTER then return false end
    -- v4.1 level gate (owner 2026-12-27): no native lvl>=5 mob until the host is lvl5
    if e.lvl and e.lvl >= 5 and base < 5 then return false end
    local g = GATES[base]
    -- v4.4 (owner 2026-12-28, beta report: a "lvl6" Shadow Mastiff Alpha vs a lvl4
    -- party): 394/526 CreatureDB entries carry NO lvl tag (the builder computed native
    -- level 1 for them), so both level checks above skip them and their real level is
    -- only knowable after spawn. Hold untagged entries to the lvl-3 native-power
    -- ceiling while the host is below lvl5: at base 1-3 GATES[base] is already stricter
    -- (no change there), at base 4 this drops the beefy unknowns (Minotaur 84hp, Green
    -- Hag 82, Cambion 82) while keeping ~299 untagged picks. Tagged entries keep the
    -- exact GATES[base] row. The post-spawn real-level backstop (Chaos.lua spawnCreature,
    -- Wild.lua spawnWildMob, Nemesis.lua spawnParty) remains the enforcement for true
    -- lvl>=5 - pick time cannot know an untagged entry's real level.
    if not e.lvl and base and base < 5 then g = GATES[math.min(base, 3)] end
    if g then
        if e.hp > g.hp then return false end
        if e.ac and e.ac > g.ac then return false end
        local best = math.max(e.str or 0, e.dex or 0)
        if best > g.stat then return false end
        if e.ea then return false end  -- ExtraAttack at lvl 1-2 = TPK fuel
    end
    return true
end

function gatedPool(typeName, base)
    local pool = CHAOS_DB and CHAOS_DB[typeName]
    if not pool or #pool == 0 then return nil end
    local out = {}
    for _, e in ipairs(pool) do
        if passesGate(e, base, typeName) then out[#out + 1] = e end
    end
    -- keep the old nil contract for heavy types below HEAVY_LEVEL when no curated
    -- min_host entry passes (callers test truthiness, e.g. Wild.lua theme options)
    if #out == 0 and HEAVY_TYPES[typeName] and base < HEAVY_LEVEL then return nil end
    return out
end

-- deferred delete with RETRY LADDER for over-level spawns (v3.30, owner log 2026-11-01:
-- two lvl-10 Orthons survived into a lvl-5 fight because the single deferred delete
-- found them already in combat (SetFaction(EVIL) had dragged them in) and skipped
-- forever - they also rendered nameless, the name-fix path never ran for them).
-- Deleting a fresh char can crash (2026-11-02 lesson), and deleting a combatant is
-- worse, so retry OUTSIDE combat at 3s / +10s / +30s / +90s; log a STUCK survivor.
function ScheduleOverlevelDelete(guid, id, tag)
    tag = tag or ""
    local ladder = { 3000, 10000, 30000, 90000 }
    local n = 0
    local attempt
    attempt = function ()
        n = n + 1
        local wait = ladder[n]
        pcall(Ext.Timer.WaitFor, wait, function ()
            local okI, ic = pcall(Osi.IsInCombat, guid)
            if okI and ic == 1 then
                if n >= #ladder then
                    log(tag, "over-level despawn STUCK (still in combat):", id)
                else
                    log(tag, "over-level despawn deferred (in combat):", id)
                    attempt()
                end
            else
                pcall(Osi.RequestDeleteTemporary, guid)
                log(tag, "over-level despawn done:", id)
            end
        end)
    end
    attempt()
end

-- v4.5 P1 #3 (owner design 2026-12-28, SEPARATE factors): per-monster THREAT multiplier
-- on budget cost - composition parity (beta: 1x lvl5 harpy != 1x lvl5 owlbear). Curated
-- in tools/db_threat.txt; the builder emits `threat = X` into CreatureDB.lua (omitted =
-- 1.0 fail-open, neutral at EVERY band - a missing row is never cheap). Band overlays
-- stay budget-side (levelBudgetFactor above); do NOT fold band into threat. This is the
-- ONE number all spending compares against the remaining budget (waves: pickFrom below
-- + Chaos.lua spent bookkeeping; leaders sort by it but stay outside the budget; wild
-- ambushes convert to the same spending in P1 #3 step 2). Humanoids stay 1.0 (CHAOST
-- team cost is the separate TEAM_COST formula). No rounding: fractional costs accumulate
-- in `spent` and compare against the integer budget directly.
function effective_cost(e)
    local t = e and e.threat
    if not t or t == 1 then return e.cost end
    return e.cost * t
end

-- pick one entry from an arbitrary pool ARRAY within the remaining budget
-- (effective_cost = cost x threat). D5 (owner 2026-12-31, docs/loot-redesign.md):
-- BEST-OF-K tournament — sample K random candidates, take the most expensive that
-- fits the remaining budget, so cheap lvl1-2 units become FILLER only when nothing
-- pricier fits (beta report: a lvl6 fight fielded 8x lvl1 humanoids). If no sample
-- fits, fall back to the cheapest entry that does. K is tunable below.
local PICK_BEST_OF_K = 4
function pickFromPool(pool, maxCost)
    if not pool or #pool == 0 then return nil end
    local best = nil
    for _ = 1, PICK_BEST_OF_K do
        local e = pool[math.random(1, #pool)]
        if effective_cost(e) <= maxCost
           and (not best or effective_cost(e) > effective_cost(best)) then
            best = e
        end
    end
    if best then return best end
    local cheapest = nil
    for _, e in ipairs(pool) do
        if effective_cost(e) <= maxCost
           and (not cheapest or effective_cost(e) < effective_cost(cheapest)) then
            cheapest = e
        end
    end
    return cheapest
end

function pickFrom(typeName, maxCost, base)
    return pickFromPool(gatedPool(typeName, base), maxCost)
end

-- leaders are deliberately OUTSIDE the budget: pick from the beefier half of the gated
-- pool. v4.5 P1 #3: "beefier" = highest EFFECTIVE cost (threat-aware), so a high-threat
-- monster leads its pack even when its hp/10 base cost is modest. Still budget-free.
function pickLeaderFrom(typeName, base)
    local pool = gatedPool(typeName, base)
    if not pool or #pool == 0 then return nil end
    local sorted = {}
    for _, e in ipairs(pool) do sorted[#sorted + 1] = e end
    table.sort(sorted, function (a, b) return effective_cost(a) < effective_cost(b) end)
    local from = math.max(1, math.floor(#sorted / 2) + 1)
    return sorted[math.random(from, #sorted)]
end

-- level math: never above the player's level while they are SOFT_CAP_LEVEL or lower
function targetLevelFor(base)
    local lvl
    if base <= SOFT_CAP_LEVEL then
        lvl = math.max(1, base + math.random(-2, 0))
    else
        lvl = math.max(1, base + math.random(-LEVEL_JITTER, LEVEL_JITTER))
    end
    return levelGateCap(base, lvl)   -- v4.1: no lvl>=5 mobs until the host is lvl5
end

-- team composer pieces (v3.29; v3.44 class-build variants) ---------------------
-- Shared between Wild (out-of-combat teams) and Chaos (reinforcement teams).
-- CHAOS_TEAMS (TeamTemplates.lua, required AFTER this file) maps CLASS BUILD ->
-- level -> donor-race template ids. TEAM_SLOTS maps a wave slot to weighted build
-- variants; BUILD_MIN/BUILD_PROFS/BUILD_LABEL/BUILD_WP describe the builds
-- (all generated by tools/gen_teams.py, touched only at call time here).

-- v3.44 (owner): slots roll CLASS builds. Builds gated by BUILD_MIN (monk/rogue/
-- sorcerer/paladin/warlock/hexblade only at lvl5+ - below party lvl ~4 they
-- one-shot the players). Weights renormalize over eligible builds.
function pickBuild(slot, lvl)
    local opts = TEAM_SLOTS and TEAM_SLOTS[slot]
    if not opts then return nil end
    local avail, tot = {}, 0
    for _, o in ipairs(opts) do
        if (BUILD_MIN[o.build] or 1) <= lvl then
            avail[#avail + 1] = o
            tot = tot + o.w
        end
    end
    if #avail == 0 then return nil end
    local r = math.random(1, tot)
    for _, o in ipairs(avail) do
        r = r - o.w
        if r <= 0 then return o.build end
    end
    return avail[#avail].build
end

TEAM_FILL = { "melee_dps", "ranged", "caster", "healer", "wildcard" }

-- slot layout per the owner spec: guaranteed frontliner + dps + ranged, healer from
-- size 4, then random fill (the chaos: bard/warlock wildcards included)
function teamSlots(count)
    local slots = { "tank", "melee_dps", "ranged" }
    if count >= 4 then slots[#slots + 1] = "healer" end
    while #slots < count do slots[#slots + 1] = TEAM_FILL[math.random(1, #TEAM_FILL)] end
    while #slots > count do table.remove(slots) end   -- tiny waves: drop ranged first
    return slots
end

-- levels are BAKED into the CHAOST templates; pick close to the party's. Low-level
-- ceiling (same principle as the pool GATES): host at/below SOFT_CAP_LEVEL never
-- faces team members ABOVE their level, explicit bumps are clamped too.
function teamLevelFor(base, bump)
    if base <= SOFT_CAP_LEVEL then
        return levelGateCap(base, math.max(1, base + math.min(0, bump or math.random(-1, 0))))
    end
    return levelGateCap(base, math.max(1, math.min(12, base + (bump or math.random(-1, 2)))))
end

-- donor races: parsed once from the template names CHAOST_<role>_L<n>_<race>_<sex>
TEAM_RACES = nil
function donorRaces()
    if TEAM_RACES then return TEAM_RACES end
    local seen, out = {}, {}
    for _, byLevel in pairs(CHAOS_TEAMS or {}) do
        for _, ids in pairs(byLevel) do
            for _, id in ipairs(ids) do
                local race = id:match("^CHAOST_[%w_]+_L%d+_(%a+)_[mf]_")
                if race and not seen[race] then seen[race] = true; out[#out + 1] = race end
            end
        end
    end
    TEAM_RACES = out
    return out
end

RACE_LABEL = {
    human = "Human", elf = "Elf", halfelf = "Half-Elf", halfling = "Halfling",
    dwarf = "Dwarf", tiefling = "Tiefling", gith = "Githyanki",
    goblin = "Goblin", halforc = "Half-Orc",
}
-- (v3.44: class labels moved to the generated BUILD_LABEL table)

-- enemy race (Osiris GetRace, keys verified live in RACE_TO_TYPE) -> donor race key.
-- Hobgoblin/Duergar/Goblinoid borrow the closest donor (goblin/dwarf) - owner accepts
-- goblin-ish for goblinoid fights, the sin is the MIX, not the exact species.
RACE_TO_DONOR = {
    Human = "human", ElfHigh = "elf", DrowElf = "elf", HalfElf = "halfelf",
    Halfling = "halfling", DwarfHill = "dwarf", Dwarf = "dwarf", Duergar = "dwarf",
    Tiefling = "tiefling", Githyanki = "gith",
    Goblin = "goblin", Goblinoid = "goblin", Hobgoblin = "goblin",
    HalfOrc = "halforc",
    -- Same live subrace strings as HUMANOID_RACES (obs 027). Donor packs are
    -- existing vanilla sets; unknown monster races still get no outfit.
    Elf_WoodElf = "elf", Drow_LolthSworn = "elf",
    HalfElf_High = "halfelf", HalfElf_Drow = "halfelf",
    Gnome_Deep = "gnome", Gnome_Rock = "gnome", Dragonborn_Gold = "dragonborn",
    Tiefling_Asmodeus = "tiefling", Tiefling_Mephistopeles = "tiefling",
    -- Obs031: use the existing team/donor races; do not invent coherence-breaking keys.
    Dwarf_GoldHill = "dwarf", Elf_HighElf = "elf", Halfling_Lightfoot = "halfling",
}

function dominantRaceKey(enemies)
    local counts = {}
    for _, e in ipairs(enemies) do
        local k = RACE_TO_DONOR[e.race]
        -- Clothing donors can be finer than the CHAOST team roster (gnome and
        -- dragonborn have underwear packs but no team templates). Do not let
        -- those keys win here: teamEntry would then fall back to ALL races and
        -- break the existing race-coherence behavior.
        if k and RACE_LABEL[k] then counts[k] = (counts[k] or 0) + 1 end
    end
    local best, n = nil, 0
    for k, c in pairs(counts) do if c > n then best, n = k, c end end
    return best
end

-- v3.44: `slot` is a wave slot (tank/melee_dps/...); the CLASS BUILD is rolled per
-- slot (TEAM_SLOTS weights + BUILD_MIN gate). entry.build/wp feed Equip.lua's
-- class kit (two-handed / dual / javelins / 1h+shield / staff / unarmed).
function teamEntry(slot, lvl, raceKey)
    local build = pickBuild(slot, lvl)
    if not build then return nil end
    local list = CHAOS_TEAMS and CHAOS_TEAMS[build] and CHAOS_TEAMS[build][lvl]
    if not list or #list == 0 then return nil end
    local picks = list
    if raceKey then
        local sub = {}
        for _, id in ipairs(list) do
            if id:find("_L" .. lvl .. "_" .. raceKey .. "_", 1, true) then sub[#sub + 1] = id end
        end
        if #sub > 0 then picks = sub end
    end
    local nm = (RACE_LABEL[raceKey] or "Chaos") .. " " .. (BUILD_LABEL[build] or "Mercenary")
    return { id = picks[math.random(1, #picks)], fixedLevel = lvl,
             build = build, wp = (BUILD_WP and BUILD_WP[build]) or "table",
             prof = (BUILD_PROFS and BUILD_PROFS[build]) or "",
             role = slot, nm = nm }
end

-- race-coherent fallback: pool mobs whose stats name carries the squad's race word
-- ("Goblin Ranger" for a goblin squad; "Half Orc Caster" matches Half-Orc)
function poolForRace(pool, raceKey)
    local word = RACE_LABEL[raceKey]
    if not word or not pool then return nil end
    local w1 = word:gsub("%-", " ")   -- "Half Orc Caster" nm style
    local w2 = word:gsub("%-", "")    -- "HalfOrc" template-id style
    local out = {}
    for _, e in ipairs(pool) do
        local nm, id = e.nm or "", e.id or ""
        if nm:find(w1, 1, true) or nm:find(w2, 1, true)
           or id:find(w1, 1, true) or id:find(w2, 1, true) then
            out[#out + 1] = e
        end
    end
    return #out > 0 and out or nil
end

-- leaked-gear ledger and load-time sweep (v3.53) ------------------------------
-- Problem (owner playtest 2026-11-29, mechanism synthesised from six probe runs): a
-- TEMPORARY actor that is still ALIVE when the game is saved does NOT come back on load -
-- but the items in its inventory DO, as ordinary world entities at the actor's exact
-- position. Three wild groups (the WILD_MAX_GROUPS cap) became three neat piles of gear
-- with no bodies at all, laid out the way the mobs stood. Deleting an actor or a corpse is
-- clean, so this is the one leaky path.
-- Fix: remember every item guid we hand to a spawn (Equip.lua) together with its owner, in
-- a savegame-persistent mod variable; on load, delete the recorded items whose OWNER IS
-- GONE and that no longer sit in any inventory. Only items this mod created are touched, and
-- only when their owner has vanished, so a surviving pack (or anything the player looted
-- into a container) is left alone.
local GEAR_LEDGER_VAR = "ChaosLeakedGear"

-- v3.58 ⚠️ ONE PRIMITIVE PER MOD VARIABLE. A mod/user variable holds a single bool / number /
-- string (a typed value union), NOT a Lua table: assigning a table stores nothing and reads
-- back nil, with no error. That is why the v3.53 gear ledger always looked empty on load and
-- the sweep never logged a single line, and why v3.57's names never restored. Ledgers are
-- therefore ONE "\n"-joined STRING per variable, capped by both entry count and byte size.
local LEDGER_SEP = "\n"
local GEAR_LEDGER_LIMIT = 2000   -- entries (~5-8 per spawn, ~74 B each); oldest dropped first
local GEAR_LEDGER_BYTES = 96 * 1024

-- v3.61 TWO STORAGE BACKENDS, one interface. Owner log 2026-11-30 (v3.60) ended with
--     vars: UNAVAILABLE | gear 0 | leader names 0 | probes 0 | groups 0 entry(ies)
--     wild: adopt SKIPPED - group ledger unavailable (vars = ...Common.lua:453: attempt to call
--                                                           a nil value )
-- i.e. the mod-variable path itself fails in this runtime - and it fails BEFORE the
-- `vars: GetModVariables ->` state line can be written, which is why v3.60 still reported
-- nothing. Two other SE mods on this install (Goon's Library, EncountersOverhaul) call
-- GetModVariables the same way and work, so this is not a missing API; we could not pin it
-- down from source either (line 453 of our Common.lua is a comparison, not a call).
-- So the ledgers stop depending on ONE api: if the mod-variable table cannot be written AND
-- read back, the same blobs live in a USER VARIABLE on the host character
-- (`Ext.Vars.RegisterUserVariable`, Persistent -> restored with the savegame; vendor doc
-- "Persistence"). Which backend is live is decided ONCE per session by a write/read round
-- trip and logged, so every load says `backend = modvar` or `backend = host-entity`.
local STORE_PROBE = "ChaosStoreProbe"   -- registered MOD var: only ever used for the probe
-- v3.65 the fallback store is ONE USER VARIABLE PER LEDGER, holding a plain string. A user
-- variable holding a Lua TABLE reads back as an SE proxy, not a table, so nesting all four
-- ledgers in one variable would have to mutate a proxy - strings are the type that provably
-- round-trips ("ONE primitive per variable", GOTCHAS 2).
local USER_VAR = {
    ChaosLeakedGear = "ChaosUL_Gear",
    ChaosLeaderNames = "ChaosUL_Names",
    ChaosProbeSpawns = "ChaosUL_Probes",
    ChaosGroups = "ChaosUL_Groups",
    ChaosNemesis = "ChaosUL_Nemesis",
    ChaosNemesisTrigger = "ChaosUL_NemesisTrigger",
    _probe = "ChaosUL_Probe",   -- the round-trip marker / persistence proof
}
local function userVarName(name)
    return USER_VAR[name] or ("ChaosUL_" .. tostring(name))
end

-- debug.traceback may be missing in a stripped runtime: never assume it
local function tracebackText()
    local ok, tb = pcall(function ()
        return debug and debug.traceback and debug.traceback("", 2)
    end)
    if ok and type(tb) == "string" and tb ~= "" then return tb end
    return "(no traceback available)"
end

-- last seen state of the mod-variable table; log whenever it CHANGES, not on every call
local varsState = nil
-- ⚠️ v3.65 THE BUG BEHIND FOUR VERSIONS OF "storage is broken": comparing an SE object with
-- `nil` (or `~= nil`) throws "attempt to call a nil value". SE gives its Lua objects a metatable
-- whose `__eq` is a C closure that faults here, so `elseif vars == nil then` - the most innocent
-- line in the file - aborted EVERY ledger access (owner traceback 2026-11-30, +00:00:16:
-- `Common.lua:474: attempt to call a nil value`, frame list showing `in metamethod '__eq'`).
-- Use type() and plain truthiness for anything that came out of Ext/Osi: both are safe.
local function modVars()
    local ok, vars = xpcall(function ()
        return Ext.Vars and Ext.Vars.GetModVariables and Ext.Vars.GetModVariables(ModuleUUID)
    end, function (e) return tostring(e) .. "\n" .. tracebackText() end)
    local kind = type(vars)
    local state
    if not ok then
        state = "THREW: " .. tostring(vars)
    elseif kind == "nil" then
        state = "nil (ModuleUUID = " .. tostring(ModuleUUID) .. ")"
    else
        local okS, shown = pcall(function () return tostring(vars) end)
        state = "ok (" .. kind .. " " .. (okS and tostring(shown) or "<unprintable>") .. ")"
    end
    if state ~= varsState then
        varsState = state
        log("vars: GetModVariables ->", state)
    end
    if not ok then return nil end
    if kind == "nil" then return nil end
    return vars   -- proxies are not always `type(vars) == "table"`; index it anyway
end

-- nil = undecided (retry later), "modvar", "host", or false = nothing works this session
local backend = nil
local probeSeen = nil   -- the marker the PREVIOUS session left behind (persistence proof)
local hostErr = nil     -- why the host anchor failed last time
local probeNotes = {}   -- reason signatures already logged (no spam, but no silence either)
local probeTries = 0

-- the other backend: a user variable on the host character. One variable holding a table
-- keyed by ledger name, because user variables are per-entity and this keeps the number of
-- registered names at one.
-- v3.64 ⚠️ `Osi.GetHostCharacter` is not always callable: the owner's log at MODULE LOAD says
-- "GetHostCharacter threw: attempt to call a nil value", and Toggle.lua already carries the
-- warning that Osiris DB reads are restricted inside the SessionLoaded handler. The anchor
-- therefore has three routes and reports WHICH one answered, because "no host" and "no variables"
-- must never look the same again.
local function hostGuid()
    local get = Osi and Osi.GetHostCharacter
    -- SE exposes Osiris functions as callable USERDATA, so `type(get) == "function"` is wrong
    -- (owner api dump 2026-11-30: GetHostCharacter=userdata). Anything non-nil gets pcall'd.
    if type(get) ~= "nil" then
        local ok, host = pcall(get)
        if ok and type(host) == "string" and host ~= "" then return host, "Osi.GetHostCharacter" end
        if not ok then hostErr = "GetHostCharacter threw: " .. tostring(host) end
    else
        hostErr = "Osi.GetHostCharacter is nil"
    end
    -- DB_Players is the proven route at runtime (Toggle.lua grants shouts from it every session)
    if type(factGuids) == "function" then
        local okP, players = pcall(factGuids, "DB_Players", 1)
        if okP and type(players) == "table" and #players > 0 then
            return players[1], "DB_Players[1]"
        end
        if not okP then hostErr = (hostErr and (hostErr .. "; ") or "") .. "factGuids threw: " .. tostring(players) end
    end
    return nil, hostErr or "no route to a player character"
end

local function hostVars()
    local host, route = hostGuid()
    if not host then return nil, tostring(route) end
    local getEnt = Ext and Ext.Entity and Ext.Entity.Get
    if type(getEnt) == "nil" then
        return nil, "Ext.Entity.Get is nil (host from " .. route .. ")"
    end
    local okE, ent = pcall(getEnt, host)
    if not okE then return nil, "Ext.Entity.Get threw: " .. tostring(ent) end
    if not ent then return nil, "host entity " .. host .. " not found (from " .. route .. ")" end
    local okV, vars = pcall(function () return ent.Vars end)
    if not okV then return nil, "ent.Vars threw: " .. tostring(vars) end
    if not vars then return nil, "host entity has no Vars (from " .. route .. ")" end
    return vars, nil, host, route
end

local function hostRead(vars, name)
    local key = userVarName(name)
    local ok, raw = pcall(function () return vars[key] end)
    if not ok then return nil, tostring(raw) end
    return raw, nil
end

local function hostWrite(vars, name, value)
    local key = userVarName(name)
    local okW, err = pcall(function () vars[key] = value end)
    if not okW then return false, tostring(err) end
    return true
end

-- v3.66 ⚠️ a mod/user variable stores a STRING as a FixedString, and anything past ~254 chars is
-- refused with "Tried to create FixedString of length 2145 - this will crash!" (owner console,
-- during a spawn: the gear-ledger blob). Ledgers are therefore stored as a TABLE - an array of
-- entry strings - which SE serializes to JSON (vendor doc, "Caching behavior"); a legacy
-- newline-joined STRING value still reads, so nothing is lost on transition. Tables read back as
-- a Lua table or a proxy: `#v` + `v[i]` under pcall covers both.
local function listFromStored(value)
    local kind = type(value)
    if kind == "nil" then return nil, nil end
    if kind == "string" then
        local out = {}
        if value ~= "" then
            for line in value:gmatch("[^\n]+") do out[#out + 1] = line end
        end
        return out, nil
    end
    if kind == "table" or kind == "userdata" then
        local ok, out = pcall(function ()
            local t = {}
            for i = 1, #value do t[i] = tostring(value[i]) end
            return t
        end)
        if ok then return out, nil end
        return nil, "stored value unreadable (" .. kind .. "): " .. tostring(out)
    end
    return nil, "stored value is a " .. kind .. " (expected table or string)"
end

-- one line that says what this VM actually offers - the question the last four versions kept
-- guessing at ("is the API missing, the module unregistered, or the entity gone?")
local function apiDump()
    local function t(fn)
        local ok, v = pcall(fn)
        if not ok then return "THREW(" .. tostring(v) .. ")" end
        return type(v)
    end
    local parts = {
        "Osi=" .. type(Osi),
        "GetHostCharacter=" .. t(function () return Osi.GetHostCharacter end),
        "Entity.Get=" .. t(function () return Ext.Entity.Get end),
        "Vars=" .. t(function () return Ext.Vars end),
        "GetModVariables=" .. t(function () return Ext.Vars.GetModVariables end),
        "RegisterModVariable=" .. t(function () return Ext.Vars.RegisterModVariable end),
        "RegisterUserVariable=" .. t(function () return Ext.Vars.RegisterUserVariable end),
    }
    local okMod, loaded = pcall(function () return Ext.Mod.IsModLoaded(ModuleUUID) end)
    parts[#parts + 1] = "IsModLoaded=" .. (okMod and tostring(loaded) or ("THREW(" .. tostring(loaded) .. ")"))
    return table.concat(parts, " ")
end


local function noteOnce(sig, ...)
    if probeNotes[sig] then return end
    probeNotes[sig] = true
    log(...)
end

-- the actual probing; may throw (the caller xpcall's it and logs the traceback)
local function probeBackends()
    local stamp = "probe " .. tostring(MonotonicMs() or 0)
    -- v3.64: SE's own registry answers "is this module known to the variable manager?" - a false
    -- here means GetModVariables would only print "Module '...' is not loaded!" to the console, so
    -- we skip it instead of generating noise we then have to explain.
    local registered
    local okM, loaded = pcall(function () return Ext.Mod.IsModLoaded(ModuleUUID) end)
    if okM and loaded ~= nil then registered = (loaded == true) end
    local vars
    if registered == false then
        noteOnce("modvar-unregistered",
            "vars: SE does not know this module (IsModLoaded = false) - mod vars unusable, skipping")
    else
        vars = modVars()
    end
    if vars then
        -- read the PREVIOUS session's marker before overwriting it: "stored and restored" and
        -- "stored and lost" look identical otherwise
        local okP, prevRaw = pcall(function () return vars[STORE_PROBE] end)
        local prev, prevErr = listFromStored(okP and prevRaw or nil)
        if prev and prev[1] then probeSeen = tostring(prev[1]) end
        -- the marker is stored as a TABLE on purpose: that is the shape every ledger uses, so the
        -- probe proves the JSON path, not just the FixedString path
        local okW, errW = pcall(function () vars[STORE_PROBE] = { stamp } end)
        local okR, backRaw = pcall(function () return vars[STORE_PROBE] end)
        local back, backErr = listFromStored(okR and backRaw or nil)
        if okW and okR and back and back[1] == stamp then
            log("vars: backend = modvar (mod variable table round trip works)")
            return "modvar"
        end
        noteOnce("modvar-unusable:" .. tostring(okW) .. tostring(back),
            "vars: modvar store unusable - write", okW and "ok" or ("threw: " .. tostring(errW)),
            "| read", okR
                and ("returned " .. tostring(backRaw) .. (backErr and (" (" .. backErr .. ")") or ""))
                or "threw",
            "(wanted", stamp .. ")", "|", apiDump())
    end
    local hvars, why, host, route = hostVars()
    if not hvars then
        -- early (module load, before the host character exists) is NOT a verdict: retry later
        noteOnce("host-unreachable:" .. tostring(why),
            "vars: host-entity store not reachable -", tostring(why))
        return nil
    end
    local prevRaw = hostRead(hvars, "_probe")
    local prev = listFromStored(prevRaw)
    if prev and prev[1] then probeSeen = tostring(prev[1]) end
    local okW, errW = hostWrite(hvars, "_probe", { stamp })
    local back = listFromStored(hostRead(hvars, "_probe"))
    if okW and back and back[1] == stamp then
        log("vars: backend = host-entity user var '" .. userVarName("ChaosLedgerProbe") .. "' family on", host,
            "(via " .. route .. ")")
        return "host"
    end
    noteOnce("host-unusable:" .. tostring(okW),
        "vars: host-entity store unusable - write", okW and "ok" or ("threw: " .. tostring(errW)),
        "| read returned", (back and table.concat(back, " / ")) or "nothing", "|", apiDump())
    return false
end

local function resolveBackend()
    if backend ~= nil then return backend end
    probeTries = probeTries + 1
    local ok, verdict = xpcall(probeBackends, function (e)
        return tostring(e) .. "\n" .. tracebackText()
    end)
    if not ok then
        -- v3.64: this used to be an invisible throw (every caller sits inside a pcall), which is
        -- what made "storage unavailable" untraceable for four versions
        log("vars: backend probe THREW (try " .. probeTries .. "):", tostring(verdict))
        noteOnce("probe-threw", "vars: api at the time of the failed probe -", apiDump())
        if probeTries >= 3 then backend = false end
        return backend
    end
    backend = verdict
    if backend == false then
        log("vars: NO WORKING STORAGE - ledgers are memory-only this session (gear leak sweep,",
            "leader names and group adoption will not survive a save)")
        noteOnce("api-dump", "vars: api -", apiDump())
    elseif backend == nil and probeTries >= 3 then
        -- no host character after three attempts: park the decision so the ledgers are not
        -- re-probed on every access (module load, level start and the load pass are the three
        -- moments a host character can legitimately be missing)
        backend = false
        log("vars: no host character after", probeTries, "probe(s) - parking the ledger decision")
        noteOnce("api-dump", "vars: api -", apiDump())
    end
    return backend
end

-- read/write ONE named blob; returns the raw string (or nil) plus an error string
-- returns the ledger's ENTRY LIST (or nil when nothing is stored) plus an error string
local function storeRead(name)
    local b = resolveBackend()
    local raw
    if b == "modvar" then
        local vars = modVars()
        if not vars then return nil, "mod variables vanished" end
        local ok, value = pcall(function () return vars[name] end)
        if not ok then return nil, tostring(value) end
        raw = value
    elseif b == "host" then
        local hvars, why = hostVars()
        if not hvars then return nil, why end
        raw = hostRead(hvars, name)
    else
        return nil, nil
    end
    return listFromStored(raw)
end

local function storeWrite(name, value)
    local b = resolveBackend()
    if b == "modvar" then
        local vars = modVars()
        if not vars then return false, "mod variables vanished" end
        local ok, err = pcall(function () vars[name] = value end)
        return ok, err
    elseif b == "host" then
        local hvars, why = hostVars()
        if not hvars then return false, why end
        return hostWrite(hvars, name, value)
    end
    return false, "no working storage"
end

local function readLedger(varName)
    local entries, err = storeRead(varName)
    if err then
        log("vars: read FAILED for", varName, "-", tostring(err))
        return nil, nil
    end
    if entries then return true, entries end
    -- nothing stored: an EMPTY ledger, unless no backend exists at all
    if resolveBackend() then return true, {} end
    return nil, nil
end

-- Read-only ledger view for diagnostics. Unlike readLedger/storeRead, this NEVER calls
-- resolveBackend: that function proves a backend with a write/read marker and can therefore
-- mutate a mod/user variable merely because somebody asked for a log. If the backend is
-- already selected, read only that view. While it is undecided (or previously failed), read
-- both existing views without writing and merge exact duplicate entries; the returned note
-- says when the view is merged or partial. Returns (available, entries, note).
local function readLedgerSnapshot(varName)
    local views, problems = {}, {}
    local function addView(label, ok, raw, err)
        if not ok then
            problems[#problems + 1] = label .. " read threw: " .. tostring(err)
            return
        end
        local entries, readErr = listFromStored(raw)
        if readErr then
            problems[#problems + 1] = label .. " " .. tostring(readErr)
            return
        end
        views[#views + 1] = { label = label, entries = entries or {} }
    end

    if backend == "modvar" or type(backend) == "nil" or backend == false then
        local vars = modVars()
        if vars then
            local ok, raw = pcall(function () return vars[varName] end)
            addView("modvar", ok, raw, raw)
        else
            problems[#problems + 1] = "modvar unavailable"
        end
    end
    if backend == "host" or type(backend) == "nil" or backend == false then
        local hvars, why = hostVars()
        if hvars then
            local raw, err = hostRead(hvars, varName)
            addView("host", type(err) == "nil", raw, err)
        else
            problems[#problems + 1] = "host " .. tostring(why)
        end
    end
    if #views == 0 then
        return nil, nil, table.concat(problems, "; ")
    end

    local seen, out, labels = {}, {}, {}
    for _, view in ipairs(views) do
        labels[#labels + 1] = view.label
        for _, entry in ipairs(view.entries) do
            local text = tostring(entry)
            if not seen[text] then
                seen[text] = true
                out[#out + 1] = text
            end
        end
    end
    local note = "read-only view=" .. table.concat(labels, "+")
    if type(backend) == "nil" or backend == false then
        note = note .. " (backend undecided/failed; no probe write)"
    end
    if #problems > 0 then
        note = note .. "; PARTIAL: " .. table.concat(problems, "; ")
    end
    return true, out, note
end

-- drop the oldest entries until the caps fit (count + estimated bytes); stores the LIST as a
-- table value (a joined string would hit the FixedString length limit, v3.66)
local function writeLedger(varName, entries, maxCount, maxBytes)
    if not resolveBackend() then return 0 end
    local first, dropped = 1, 0
    while (maxCount and #entries - first + 1 > maxCount) do first = first + 1; dropped = dropped + 1 end
    local est = table.concat(entries, LEDGER_SEP, first)
    while maxBytes and #est > maxBytes and first < #entries do
        first = first + 1
        dropped = dropped + 1
        est = table.concat(entries, LEDGER_SEP, first)
    end
    local capped = {}
    for i = first, #entries do capped[#capped + 1] = tostring(entries[i]) end
    local ok, err = storeWrite(varName, capped)
    if not ok then log("vars: write FAILED for", varName, "-", tostring(err)) end
    return dropped
end

-- the previous session's probe marker, if the backend really persists: one cheap line that
-- separates "stored and restored" from "stored and lost" on the very next load
function ReportStorePersistence()
    local b = resolveBackend()
    if not b then return end
    log("vars: backend", b, "| previous-session probe marker:", tostring(probeSeen))
end

-- Wild.lua's group ledger uses the same storage (v3.59): expose the helpers.
LedgerRead = readLedger
LedgerReadOnly = readLedgerSnapshot   -- diagnostics only: never probes/writes a backend
LedgerWrite = writeLedger
LedgerBackend = function () return resolveBackend() end

-- v3.62: probe storage AT MODULE LOAD, not 5 s into the session. The mod-variable half needs no
-- entity, so the first lines of every log now say which store is live (or why neither is); the
-- owner's 2026-11-30 log was grabbed at +00:00:14, before the load-time report runs, and looked
-- completely empty as a result.
pcall(resolveBackend)

-- called by Equip.lua once the gear has landed: `itemGuids` is a list of item guids
function RememberGear(ownerGuid, itemGuids)
    if not ownerGuid or ownerGuid == "" or type(itemGuids) ~= "table" then return end
    local vars, ledger = readLedger(GEAR_LEDGER_VAR)
    if not vars then return end
    for _, item in ipairs(itemGuids) do
        if item and item ~= "" then ledger[#ledger + 1] = tostring(item) .. "|" .. tostring(ownerGuid) end
    end
    writeLedger(GEAR_LEDGER_VAR, ledger, GEAR_LEDGER_LIMIT, GEAR_LEDGER_BYTES)
end

-- load-time sweep: delete our gear that lost its owner and is lying loose in the world
function SweepLeakedGear()
    local vars, ledger = readLedger(GEAR_LEDGER_VAR)
    if not vars or #ledger == 0 then return end
    local kept, swept, freed = {}, 0, 0
    for _, entry in ipairs(ledger) do
        local item, owner = tostring(entry):match("^([^|]+)|(.+)$")
        if item and owner then
            local okP, ax = pcall(Osi.GetPosition, owner)
            local ownerAlive = okP and tonumber(ax) ~= nil
            local okD, destroyed = pcall(Osi.IsDestroyed, item)
            if (okD and tonumber(destroyed) == 1) then
                -- already gone with its actor: nothing to do, stop tracking it
            elseif not okP then
                kept[#kept + 1] = entry      -- unknown state: never delete on a guess
            elseif ownerAlive then
                kept[#kept + 1] = entry      -- pack survived / still standing: its gear stays
            else
                local okI, inInv = pcall(Osi.IsInInventory, item)
                if okI and tonumber(inInv) == 1 then
                    kept[#kept + 1] = entry  -- inside some container (corpse, player, chest)
                else
                    pcall(Osi.RequestDelete, item)
                    swept = swept + 1
                end
            end
        else
            freed = freed + 1
        end
    end
    writeLedger(GEAR_LEDGER_VAR, kept, GEAR_LEDGER_LIMIT, GEAR_LEDGER_BYTES)
    log("gear: swept", swept, "leaked item(s) from vanished spawns (", #kept, "still tracked",
        freed > 0 and (", " .. freed .. " malformed dropped") or "", ")")
end

-- v3.59: delete the recorded gear of ONE actor (used when we delete a whole wild group on
-- purpose, so its kit does not become the next load's "gear on the floor"). Only items this
-- mod created are touched; anything carried or already destroyed is left alone.
function ReapOwnedGear(ownerGuid)
    if not ownerGuid or ownerGuid == "" then return 0 end
    local vars, ledger = readLedger(GEAR_LEDGER_VAR)
    if not vars or #ledger == 0 then return 0 end
    local kept, removed = {}, 0
    for _, entry in ipairs(ledger) do
        local item, owner = tostring(entry):match("^([^|]+)|(.+)$")
        if not item then
            -- malformed: drop it
        elseif owner ~= ownerGuid then
            kept[#kept + 1] = entry
        else
            local okD, destroyed = pcall(Osi.IsDestroyed, item)
            if okD and tonumber(destroyed) == 1 then
                -- went with its actor: nothing to delete
            else
                local okI, inInv = pcall(Osi.IsInInventory, item)
                if okI and tonumber(inInv) == 1 then
                    kept[#kept + 1] = entry      -- still carried (live actor or corpse)
                else
                    pcall(Osi.RequestDelete, item)
                    removed = removed + 1
                end
            end
        end
    end
    writeLedger(GEAR_LEDGER_VAR, kept, GEAR_LEDGER_LIMIT, GEAR_LEDGER_BYTES)
    return removed
end

-- (v3.63: SweepLeakedGear no longer owns a timer of its own - it runs from RunLoadWork, the one
-- place that arms the load-time pass over every ledger; see the bottom of this file.)

-- v3.57 LEADER NAME LEDGER (v3.77: any renamed spawn, not just leaders - FlavorNameFix
-- pool-mob fallbacks included). Osi.SetStoryDisplayName writes into the SESSION's
-- TranslatedStringRepository (the log's DisplayName dump shows a freshly minted h... handle),
-- so a spawn saved with a session-local name reloads as "Unknown" (see GOTCHAS 5 - the v3.56
-- template DisplayName gives it its class name back, but a fallback name cannot be baked
-- into a template). Keep the applied name next to the guid in a savegame-persistent variable
-- and re-apply it on load, same pattern as the gear ledger.
local NAME_LEDGER_VAR = "ChaosLeaderNames"
local NAME_LEDGER_LIMIT = 400   -- leaders are rare (one per wave); oldest dropped first
local NAME_LEDGER_BYTES = 24 * 1024

-- called by Flavor.lua whenever a leader was renamed: `guid|name` per entry
function RememberLeaderName(guid, name)
    if not guid or guid == "" or not name or name == "" then return end
    local vars, ledger = readLedger(NAME_LEDGER_VAR)
    if not vars then return end
    local out = {}
    for _, entry in ipairs(ledger) do
        local g = tostring(entry):match("^([^|]+)|")
        if g ~= guid then out[#out + 1] = entry end   -- re-rename replaces, never duplicates
    end
    out[#out + 1] = tostring(guid) .. "|" .. tostring(name)
    writeLedger(NAME_LEDGER_VAR, out, NAME_LEDGER_LIMIT, NAME_LEDGER_BYTES)
end

-- Read-only name-ledger snapshot for !chaos_log. This ledger contains EVERY renamed spawn
-- (including ordinary FlavorNameFix fallbacks), not just leaders; callers must label it as
-- name evidence, never as proof of a leader/boss role. Malformed rows are retained as
-- { malformed = <entry> } so the report can show them instead of silently dropping evidence.
function LeaderNameEntries()
    local available, ledger, note = readLedgerSnapshot(NAME_LEDGER_VAR)
    if not available then return nil, note end
    local out = {}
    for _, entry in ipairs(ledger) do
        local guid, name = tostring(entry):match("^([^|]+)|(.+)$")
        if guid then
            out[#out + 1] = { guid = guid, name = name }
        else
            out[#out + 1] = { malformed = tostring(entry) }
        end
    end
    table.sort(out, function (a, b)
        local ag = a.guid or ("malformed:" .. (a.malformed or ""))
        local bg = b.guid or ("malformed:" .. (b.malformed or ""))
        if ag == bg then return tostring(a.name or a.malformed) < tostring(b.name or b.malformed) end
        return ag < bg
    end)
    return out, note
end

-- load-time restore: put the villain names back on the leaders that came back with the save
function RestoreLeaderNames()
    local vars, ledger = readLedger(NAME_LEDGER_VAR)
    if not vars or #ledger == 0 then return end
    local kept, restored, forgotten, failed = {}, 0, 0, 0
    for _, entry in ipairs(ledger) do
        local guid, name = tostring(entry):match("^([^|]+)|(.+)$")
        if not guid then
            forgotten = forgotten + 1                 -- malformed: drop it
        else
            -- Ext.Entity.Get is nil for actors that are gone and still returns the entity for
            -- a corpse (a dead leader keeps its name on the body). Osi.GetPosition would hide
            -- that difference: it returns true, nil for dead actors too (v3.48).
            local okE, ent = pcall(Ext.Entity.Get, guid)
            if not okE then
                kept[#kept + 1] = entry               -- unknown state: never guess
            elseif not ent then
                forgotten = forgotten + 1             -- leader really gone (despawned/removed)
            else
                -- Recompute from the live actor so old unsuffixed ledger entries migrate
                -- and an already suffixed entry is replaced, never duplicated.
                local desired = NativeLevelName(guid, name)
                local okR = pcall(Osi.SetStoryDisplayName, guid, desired)
                if okR then restored = restored + 1 else failed = failed + 1 end
                kept[#kept + 1] = entry
            end
        end
    end
    writeLedger(NAME_LEDGER_VAR, kept, NAME_LEDGER_LIMIT, NAME_LEDGER_BYTES)
    log("names: restored", restored, "leader name(s) (", #kept, "tracked",
        forgotten > 0 and (", " .. forgotten .. " forgotten") or "",
        failed > 0 and (", " .. failed .. " failed") or "", ")")
end

-- v4.2 DESPAWN-ALL SWITCH exports (docs/despawn-all-switch.md section 8) ------------------
-- Server/DespawnAll.lua enumerates every "this is ours" source through these; the
-- registries are file-local upvalues, so the sweep cannot reach them directly.
-- RawGuid exposes the normalizer (Osiris GUIDSTRINGs come in "Name_<guid>" and raw shapes).
function RawGuid(g)
    if g == nil then return nil end
    return rawGuid(g)
end

-- every guid in the spawned registry, deduped by raw guid; original shape kept for the
-- delete call (Osiris accepts both shapes, ReapOwnedGear matches the owner verbatim)
function SpawnedRegistryGuids()
    local seen, out = {}, {}
    for key in pairs(SPAWNED) do
        local raw = rawGuid(key) or tostring(key)
        if raw and not seen[raw] then
            seen[raw] = true
            out[#out + 1] = key
        end
    end
    return out
end

function ForgetSpawned(guid)
    if guid == nil then return end
    SPAWNED[guid] = nil
    local raw = rawGuid(guid)
    if raw then SPAWNED[raw] = nil end
end

-- owners recorded in the gear ledger (`item|owner` per entry): mobs whose dropped loose
-- items may still lie in the world. Owner strings returned as recorded - ReapOwnedGear
-- matches the owner string verbatim, so the shape must not be normalized here.
local function gearOwnersFromLedger(ledger)
    local seen, out = {}, {}
    for _, entry in ipairs(ledger) do
        local owner = tostring(entry):match("|([^|]+)$")
        if owner and owner ~= "" then
            local raw = rawGuid(owner) or owner
            if not seen[raw] then
                seen[raw] = true
                out[#out + 1] = owner
            end
        end
    end
    return out
end

function GearLedgerOwners()
    local vars, ledger = readLedger(GEAR_LEDGER_VAR)
    if not vars then return {} end
    return gearOwnersFromLedger(ledger)
end

-- Same parser as GearLedgerOwners, but with the no-write snapshot backend for !chaos_log.
-- Returns nil + a reason when no existing store can be read; the caller reports that as
-- unavailable rather than mistaking it for an empty ledger.
function GearLedgerOwnersReadOnly()
    local available, ledger, note = readLedgerSnapshot(GEAR_LEDGER_VAR)
    if not available then return nil, note end
    return gearOwnersFromLedger(ledger), note
end

-- drop one leader's `guid|name` entry (the sweep despawns the leader; RestoreLeaderNames
-- would also forget it on the next load, but the ledger should not carry dead weight)
function ForgetLeaderName(guid)
    if not guid or guid == "" then return end
    local raw = rawGuid(guid) or tostring(guid)
    local vars, ledger = readLedger(NAME_LEDGER_VAR)
    if not vars then return end
    local out = {}
    for _, entry in ipairs(ledger) do
        local g = tostring(entry):match("^([^|]+)|")
        if not g or (rawGuid(g) or g) ~= raw then out[#out + 1] = entry end
    end
    if #out ~= #ledger then
        writeLedger(NAME_LEDGER_VAR, out, NAME_LEDGER_LIMIT, NAME_LEDGER_BYTES)
    end
end

-- v3.58 PERSISTENCE PROBE (`!chaos_persist [spawn|status|clear]`) ------------------
-- Question it answers in ONE save/load cycle: does an actor created by
-- Osi.CreateAtObject(..., Temporary=1) come back with the save? The v3.55 "stable MapKey"
-- theory said yes; the 2026-11-30 load lost three packs whose template ids had NOT changed
-- (all 1958 mapkeys identical v3.55 -> v3.57), so that prediction failed and the question is
-- open again. The probe records `guid|templateId`, and after a load reports ALIVE/GONE (with
-- position) per recorded actor - and, because it goes through readLedger/writeLedger, it also
-- proves whether a mod variable survives a session at all.
local PROBE_VAR = "ChaosProbeSpawns"
local PROBE_BYTES = 8 * 1024

-- Read-only persistence-probe spawn snapshot for !chaos_log. These are diagnostic actors,
-- not proof of a product wave/leader role; keep the source label explicit. Entries are
-- `guid|templateId`, and malformed rows remain visible to the caller.
function ProbeSpawnEntries()
    local available, entries, note = readLedgerSnapshot(PROBE_VAR)
    if not available then return nil, note end
    local out = {}
    for _, entry in ipairs(entries) do
        local guid, template = tostring(entry):match("^([^|]+)|(.+)$")
        if guid then
            out[#out + 1] = { guid = guid, template = template }
        else
            out[#out + 1] = { malformed = tostring(entry) }
        end
    end
    table.sort(out, function (a, b)
        local ag = a.guid or ("malformed:" .. (a.malformed or ""))
        local bg = b.guid or ("malformed:" .. (b.malformed or ""))
        if ag == bg then return tostring(a.template or a.malformed) < tostring(b.template or b.malformed) end
        return ag < bg
    end)
    return out, note
end

-- unconditional on every load: are the ledgers actually there? (an empty ledger = the
-- variable did not persist, which is exactly how the v3.53/v3.57 bugs hid)
function ReportLedgerSizes()
    local function size(varName)
        local okL, vars, entries = pcall(readLedger, varName)
        if not okL or not vars then return 0, false end
        return #entries, true
    end
    local gear, gearOk = size(GEAR_LEDGER_VAR)
    local names = size(NAME_LEDGER_VAR)
    local probes = size(PROBE_VAR)
    local groups = size("ChaosGroups")
    local b = LedgerBackend and LedgerBackend()   -- v3.61: WHICH store answered
    log("vars:", gearOk and "OK" or "UNAVAILABLE", "| backend", tostring(b),
        "| gear", gear, "| leader names", names, "| probes", probes, "| groups", groups,
        "entry(ies)")
    return gear, names, probes, groups
end

function ReportProbeSpawns()
    local vars, entries = readLedger(PROBE_VAR)
    if not vars or #entries == 0 then return end
    local kept = {}
    for _, entry in ipairs(entries) do
        local guid, tpl = tostring(entry):match("^([^|]+)|(.+)$")
        if guid then
            local okE, ent = pcall(Ext.Entity.Get, guid)
            local okP, px, py, pz = pcall(Osi.GetPosition, guid)
            local present = (okE and ent) and true or false
            -- "still there" is not the same as "still alive": the owner's playtest shows
            -- killed spawns keep ordinary corpses for 1-2 long rests, so a DEAD verdict means
            -- the save kept the actor and something reaped it, while GONE means the actor
            -- itself was purged (the leading suspect for the vanishing packs: _Temporary
            -- actors may be cleared on a long rest - the same cycle that removes corpses).
            local dead = 0
            if present then pcall(function () dead = tonumber(Osi.IsDead(guid)) or 0 end) end
            local verdict = not present and "GONE" or (dead == 1 and "DEAD (corpse)" or "ALIVE")
            local pos = (okP and tonumber(px))
                and string.format("at %.1f %.1f %.1f", px, py, pz) or "no position"
            -- the rendered name is the second half of the question: a returned actor shows
            -- the template's static DisplayName ("Human Hunter") if v3.56's loca handles work,
            -- "Unknown" if they do not (runtime renames do not survive a session)
            local nm = "?"
            if present then
                pcall(function () nm = tostring(ent.DisplayName.Name:Get()) end)
            end
            log("probe:", verdict, tpl, guid, pos, "name:", nm)
            if present then kept[#kept + 1] = entry end
        end
    end
    writeLedger(PROBE_VAR, kept, nil, PROBE_BYTES)
end

pcall(function ()
    Ext.RegisterConsoleCommand("chaos_persist", function (arg)
        arg = tostring(arg or ""):lower()
        if arg == "clear" then
            writeLedger(PROBE_VAR, {}, nil, PROBE_BYTES)
            log("probe: ledger cleared")
            return
        end
        if arg == "status" or arg == "list" then
            ReportLedgerSizes()
            ReportProbeSpawns()
            return
        end
        local host = Osi.GetHostCharacter()
        if not host or host == "" then log("probe: no host character") return end
        local entry = teamEntry and teamEntry("melee_dps", 5, nil)
        if not entry then log("probe: teamEntry returned no template") return end
        local okC, mob = pcall(Osi.CreateAtObject, entry.id, host, 1, 0, "", 1)
        if not okC or not mob or mob == "" then
            log("probe: CreateAtObject FAILED -", tostring(mob))
            return
        end
        local vars, entries = readLedger(PROBE_VAR)
        if vars then
            entries[#entries + 1] = tostring(mob) .. "|" .. tostring(entry.id)
            writeLedger(PROBE_VAR, entries, nil, PROBE_BYTES)
        end
        log("probe: spawned", entry.id, "->", mob,
            "| now SAVE, QUIT the game, restart, LOAD: the next load reports ALIVE/GONE for it")
        ReportLedgerSizes()
    end)
end)

-- v3.103 (obs #013): a probe FOR the difficulty probe. It prints the raw evidence behind the
-- tier (which of the two checks answered, and what each one actually saw), plus the ladder the
-- engine is playing with right now - so "the honour levers never fired" is a one-line question.
-- Forcing a tier is memory-only, like every other console override.
pcall(function ()
    Ext.RegisterConsoleCommand("chaos_diff", function (arg)
        arg = tostring(arg or ""):lower()
        if arg == "honour" or arg == "honor" then
            forcedTier = "honour"; log("difficulty: override set -> honour (memory-only)")
        elseif arg == "tactician" then
            forcedTier = "tactician"; log("difficulty: override set -> tactician (memory-only)")
        elseif arg == "baseline" then
            forcedTier = "baseline"; log("difficulty: override set -> baseline (memory-only)")
        elseif arg == "auto" or arg == "clear" then
            forcedTier = nil; log("difficulty: override cleared, probing again")
        end
        ProbeDifficulty("console")
        local P = diffProfile()
        log("difficulty now:", difficultyTier(),
            "| ceiling", (P.ceiling or 30) .. "%", "| ramp", P.ramp or 0.8,
            "| minRound", P.minRound or 2, "| cooldownBudget", P.cooldownBudget or 30,
            "| diffMul", P.diffMul or 1.0,
            "| extra dice", P.extraDice, "| chaos type", P.chaosType .. "%",
            "| wild chance", P.wild .. "%", "| budget x" .. P.budgetMul)
    end)
end)

-- v3.63 ONE load-time pass, TWO triggers. ⚠️ Owner session 2026-11-30 (v3.61/62, 3 min in the
-- game): NONE of the `SessionLoaded`+`WaitFor(5000)` callbacks ever ran - no `vars:` line, no
-- `gear: swept`, no adopt - while the Osiris-driven wild monitor ticked happily ("wild: no spawn"
-- every 81 s). Same code produced those lines under v3.60 (they appeared 12 s after SessionLoaded,
-- i.e. right after the level finished loading), so a game-clock timer armed during SessionLoaded is
-- simply LOST in the level transition. The load work therefore hangs off two triggers and runs
-- ONCE, whichever fires first:
--   1. SessionLoaded + 5 s realtime (WaitForRealtime = OS clock, not the pausable game clock),
--   2. Osiris `LevelGameplayStarted` (2 args) + 3 s realtime - fires AFTER the level is up, which
--      is what other mods on this install use (EncountersOverhaul, Goon's Library).
local loadWorkDone = false
function RunLoadWork(origin)
    if loadWorkDone then return end
    loadWorkDone = true
    log("load: running the load-time ledger pass (triggered by", tostring(origin) .. ")")
    pcall(ReportStorePersistence)   -- v3.61: did the backend survive the save at all?
    pcall(ReportLedgerSizes)
    pcall(RebuildSpawnRegistry)     -- v3.104: survivors of a save are "ours" again before any sweep
    pcall(SweepHumanoidHpGuards, "load")  -- v4.4 obs 027-10: migrate restored humanoids
    pcall(SweepLeakedGear)          -- delete OUR gear whose owner vanished
    pcall(ReportProbeSpawns)
    if type(XPApplyChaosEntries) == "function" then
        -- obs044 XP tier: re-apply the CHAOST session swap at the persisted tier
        -- (stats reload from the paks on every load; Tune.lua's restore() has already
        -- run at SessionLoaded, before this +5s/+3s timer fires)
        pcall(XPApplyChaosEntries, "load")
    end
end

local okSub, errSub = pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        pcall(Ext.Timer.WaitForRealtime, 5000, function () pcall(RunLoadWork, "SessionLoaded+5s") end)
    end)
end)
if not okSub then log("hooks: SessionLoaded subscribe FAILED -", tostring(errSub)) end

local okEvt, errEvt = pcall(function ()
    Ext.Osiris.RegisterListener("LevelGameplayStarted", 2, "after", function ()
        pcall(Ext.Timer.WaitForRealtime, 3000, function ()
            pcall(RunLoadWork, "LevelGameplayStarted+3s")
            -- v3.103: this is also the first moment the honour fact EXISTS (the vanilla
            -- GLO_HonorMode goal writes DB_HonorMode_Enabled off LevelLoaded), so the
            -- difficulty probe hangs here too - on every level, not run-once, until it lands
            -- on a positive tier (after that the tier is sticky for the save).
            if cachedTier == nil then pcall(ProbeDifficulty, "LevelGameplayStarted+3s") end
        end)
    end)
end)
if not okEvt then log("hooks: LevelGameplayStarted listener FAILED -", tostring(errEvt)) end
log("hooks: load-time ledger pass armed (SessionLoaded+5s override, LevelGameplayStarted+3s" ..
    ", difficulty probe on the level-up trigger)")
