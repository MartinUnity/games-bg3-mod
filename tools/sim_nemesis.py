#!/usr/bin/env python3
"""Offline harness for the nemesis-party MVP in Server/Nemesis.lua (2026-12-18).

Covers the pure/logic surface the MVP adds:
  - the owner size table (party 1..10 -> (low,high), clamping outside 1..10),
  - ledger entry parse/roundtrip (name|build|race|gender|role),
  - first generation fills the core team; growth APPENDS and never re-orders or
    re-rolls existing members (identity continuity); the 12-member cap,
  - template picking from CHAOS_TEAMS: race_gender filter, closest-level pick with
    ties going lower, L5+-only builds resolving to their lowest rung (not vanishing),
  - the ^TUT_ tutorial gate refusing spawns,
  - party-size-driven rolls (#DB_Players) and first-N spawn order,
  - SessionLoaded dropping the roster cache so a load re-reads the ledger,
  - malformed ledger lines skipped without crashing the load,
  - the !chaos_nemesis console command (status / probe / force / fleetest)
    running clean,
  - fleetest: the neutral 1-HP body (damage to hp-1 via the proven ApplyDamage
    route) and the full MMM Died->Resurrect->Invulnerable->flee-sprint->
    despawn chain, manual-kill and hands-free 'kill' variants (realtime timers
    stubbed to run immediately),
  - obs #018/#018-2 regressions: the IsDead-POLL-driven flee chain (realtime
    timers queued and fired manually; the Died event path kept as backup and
    tested for no double-run), armed-registry SessionLoaded clear, actor-gone
    disarm, HP = -1 while unsettled meaning "no damage", generated members
    ALWAYS resolving an exact template (the fixture mirrors the matrix's
    fixed-sex donor combos), pre-fix ledger members spawning via template
    substitution, and !chaos_nemesis reset clearing roster+ledger.
  - phase-2 triggers (budget / XP gates / exploration aggro / crash / camp and
    tutorial gates / forced console routes), including the owner 2027-01-02
    d100 split (20% hidden ambush / 80% visible exploration), shared out-of-combat
    spending, no hidden statuses/detect on visible spawns, stale-detect disarm,
    and visible engaged-by-others behavior; plus the obs #018-8 disengage
    cleanup: a player combat true->false transition despawns LIVING members
    (SetOnStage 0 + both registries drained), skips dead members (their flee
    chain owns them), skips a waiting ambush party, never fires on a
    false->true edge or with no transition (the `force` route survives), and
    SessionLoaded restarts the poll from the CURRENT combat state without a
    fake transition. After the despawn the trigger gate opens again.
  - obs #018-9 engaged-by-others: a waiting ambush party with any member
    IsInCombat (engine- or player-provoked) counts as ENGAGED - spends the
    budget (automatic channel only), clears the waiting state, and the
    disengage despawn then applies when the player next leaves combat;
    proximity aggro keeps precedence when the host is close.

Loads the REAL Nemesis.lua with stubbed Ext/Osi/ledger/team globals.
Needs the lupa venv AGENTS.md documents (see tools/sim_rounds.py).
Run:
    /tmp/opencode/luachk/bin/python tools/sim_nemesis.py
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEMESIS = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                       "ScriptExtender", "Lua", "Server", "Nemesis.lua")

STUBS = r"""
PASSED, FAILED, FAILS = 0, 0, {}
function check(name, cond, detail)
    if cond then
        PASSED = PASSED + 1
    else
        FAILED = FAILED + 1
        FAILS[#FAILS + 1] = name .. (detail and (" [got " .. tostring(detail) .. "]") or "")
    end
end
function log(...) return nil end

LISTENERS, SUBSCRIBERS, COMMANDS = {}, {}, {}
TIMER_Q = {}        -- queued realtime timers (the tests fire them manually)
IS_DEAD = false     -- stubbed Osi.IsDead state: false | true | "throw"
DEAD_GUIDS = {}     -- per-guid death override (obs #018-8 disengage tests)
COMBAT_GUIDS = {}   -- per-guid combat override (obs #018-9 engaged-by-others)
COMBAT_DB_ROWS = {}  -- raw arity-2 DB_Is_InCombat rows for the read-only probe
COMBAT_DB_CALLS = 0
MONOTONIC_MS = 1000000   -- controllable clock for the trigger gates
FORCE_CHANNEL_ROLL = 20  -- deterministic exploration variant; new tests override it
CHANNEL_ROLL_RANGE = nil -- records the automatic roll's upper bound when consumed
IN_COMBAT = false        -- stubbed Osi.IsInCombat state
LEVEL_NOW = 5            -- stubbed host level
MOB_LEVELS = {}          -- per-guid level overrides (v4.4 backstop test)
HOST_X, HOST_Y, HOST_Z = 100, 5, 200
XP_CUR, XP_NEXT, XP_TOTAL, XP_REQ = 0, 0, 0, 100
XP_AUTO_TOTAL = true       -- model live Total and Next from level curve + current XP
XP_STATS_MODE = "ok"      -- ok | missing | throw
XP_FALLBACK_MODE = "ok"   -- documented Ext.Stats.ExtraData alias: ok | missing | throw
XP_MISSING_LEVEL = nil    -- optionally omit one effective LevelN key
local function xpRequirement(level)
    if type(XP_REQ) == "table" then return XP_REQ[level] end
    return XP_REQ
end
local function xpTotal()
    if not XP_AUTO_TOTAL then return XP_TOTAL end
    local total = XP_CUR
    for i = 1, LEVEL_NOW - 1 do
        total = total + (xpRequirement(i) or 0)
    end
    return total
end
local function xpExtraDataStub()
    local extra = { MaxXPLevel = 50 }
    if XP_STATS_MODE ~= "missing" then
        for i = 1, 50 do
            if i ~= XP_MISSING_LEVEL then extra["Level" .. i] = xpRequirement(i) end
        end
    end
    return extra
end
function MonotonicMs() return MONOTONIC_MS end
Ext = {
    Osiris = { RegisterListener = function (name, arity, when, fn) LISTENERS[name] = fn end },
    Timer = { WaitFor = function (ms, fn) return true end,
              WaitForRealtime = function (ms, fn)
                  TIMER_Q[#TIMER_Q + 1] = { ms = ms, fn = fn }
                  return true
              end },
    Events = { SessionLoaded = { Subscribe = function (self, fn)
        SUBSCRIBERS[#SUBSCRIBERS + 1] = fn end } },
    Entity = { Get = function (guid)
        if guid == "host-guid" then
            local total = xpTotal()
            return { Experience = { CurrentLevelExperience = XP_CUR,
                                    NextLevelExperience = XP_AUTO_TOTAL and total or XP_NEXT,
                                    TotalExperience = total } }
        end
        return nil
    end },
    Stats = {
        GetStatsManager = function ()
            if XP_STATS_MODE == "throw" then error("stub StatsManager failure") end
            return { ExtraData = xpExtraDataStub() }
        end,
        ExtraData = setmetatable({}, { __index = function (_, key)
            if XP_FALLBACK_MODE == "throw" then error("stub ExtraData fallback failure") end
            if XP_FALLBACK_MODE == "missing" then return nil end
            return xpExtraDataStub()[key]
        end }),
    },
    IO = { SaveFile = function () return true end },
}
function Ext.RegisterConsoleCommand(name, fn) COMMANDS[name] = fn end

SPAWNED, TAGGED, MARKED, EQUIPPED, NAMEFIXED = {}, {}, {}, {}, {}
DELETED, FORGOTTEN, PLACEMENT_CHECKS = {}, {}, {}
CALLS = {}          -- generic Osi call recorder for the fleetest chain
HP_VALUE = 22       -- stubbed live HP returned by Osi.GetHitPoints
local function rec(name, ...)
    local a = { ... }
    a.n = select("#", ...)
    CALLS[#CALLS + 1] = { name = name, args = a }
    return true
end
Osi = {
    GetHostCharacter = function () return "host-guid" end,
    GetPosition = function () return HOST_X, HOST_Y, HOST_Z end,
    GetLevel = function (guid) return (MOB_LEVELS and MOB_LEVELS[guid]) or LEVEL_NOW end,
    -- IN_COMBAT models the PLAYER party's combat state (host-guid and
    -- PLAYERS entries); COMBAT_GUIDS models per-member combat (obs #018-9
    -- engaged-by-others tests) so the two never get conflated.
    IsInCombat = function (guid)
        if COMBAT_GUIDS[guid] then return 1 end
        if guid == "host-guid" then return IN_COMBAT and 1 or 0 end
        for _, p in ipairs(PLAYERS) do
            if p == guid then return IN_COMBAT and 1 or 0 end
        end
        return 0
    end,
    CreateAtObject = function (tpl, anchor)
        SPAWNED[#SPAWNED + 1] = tpl
        return "mob-" .. #SPAWNED
    end,
    RequestDeleteTemporary = function (guid)
        DELETED[#DELETED + 1] = guid
        return true
    end,
    AppearAtPosition = function (...) return rec("AppearAtPosition", ...) end,
    IsDead = function (guid)
        if IS_DEAD == "throw" then error("actor gone") end
        if DEAD_GUIDS[guid] then return 1 end
        return IS_DEAD and 1 or 0
    end,
    SetStoryDisplayName = function () return true end,
    SetCanFight = function (...) return rec("SetCanFight", ...) end,
    SetFaction = function (...) return rec("SetFaction", ...) end,
    SetHostileAndEnterCombat = function (...) return rec("SetHostileAndEnterCombat", ...) end,
    SetCanJoinCombat = function (...) return rec("SetCanJoinCombat", ...) end,
    EnterCombat = function (...) return rec("EnterCombat", ...) end,
    SetCombatGroupID = function (...) return rec("SetCombatGroupID", ...) end,
    SetCombatGroupAndEnterCombat = function (...) return rec("SetCombatGroupAndEnterCombat", ...) end,
    CanJoinCombat = function (guid) return 1 end,
    CombatGetGuidFor = function (guid) return "combat-1" end,
    GetCombatGroupID = function (guid) return "group-1" end,
    GetEnterCombatRange = function () return 20 end,
    GetPerformGroupJoinRadius = function () return 30 end,
    GetDistanceTo = function () return 10 end,
    CombatIsActive = function () return 1 end,
    CombatGetInvolvedPlayersCount = function () return 1 end,
    CombatGetInvolvedPartyMembersCount = function () return 0 end,
    CombatGetActiveEntity = function () return "active-1" end,
    CombatGetInvolvedPartyMember = function (...) return rec("CombatGetInvolvedPartyMember", ...) end,
    Resurrect = function (...) return rec("Resurrect", ...) end,
    AddBoosts = function (...) return rec("AddBoosts", ...) end,
    CharacterMoveToPosition = function (...) return rec("CharacterMoveToPosition", ...) end,
    SetOnStage = function (...) return rec("SetOnStage", ...) end,
    ApplyStatus = function (...) return rec("ApplyStatus", ...) end,
    RemoveStatus = function (...) return rec("RemoveStatus", ...) end,
    RequestPassiveRoll = function (...) return rec("RequestPassiveRoll", ...) end,
    ApplyDamage = function (...) return rec("ApplyDamage", ...) end,
    GetHitPoints = function () return HP_VALUE end,
    DB_Is_InCombat = { Get = function (...)
        COMBAT_DB_CALLS = COMBAT_DB_CALLS + 1
        return COMBAT_DB_ROWS
    end },
}

PLAYERS = {}
function factGuids(db, n)
    if db == "DB_Players" then return PLAYERS end
    return {}
end

-- Wild.lua's exported pathable-spot picker (nemesis ambush centres). The sim
-- controls it: "ok" returns a deterministic corrected centre, "none" finds no
-- spot (automatic channel must skip; forced must fail open). Tests can also
-- set WildFindSpot = nil to simulate the gate being unavailable entirely.
WILD_SPOT_MODE = "ok"
WildFindSpot = function (px, py, pz, host, minR, maxR, tries)
    if WILD_SPOT_MODE == "none" then return nil end
    return px + 33, py, pz + 12, 35   -- deterministic corrected centre
end

-- Exact-point validator used by the placement regression tests. The default
-- is a transparent accept; tests can reject the first target or a raw centre.
VALIDATE_MODE = "ok"
VALIDATE_CALLS = 0
WildValidateSpot = function (x, y, z, host)
    VALIDATE_CALLS = VALIDATE_CALLS + 1
    if VALIDATE_MODE == "reject-first" and VALIDATE_CALLS == 1 then return nil end
    if VALIDATE_MODE == "reject-1000" and x == 1000 then return nil end
    if VALIDATE_MODE == "reject-all" then return nil end
    return x, y, z
end

-- The standalone harness normally exercises Nemesis.lua without Common.lua.
-- Keep the shared location layer explicitly allow-by-default; crime-specific
-- scenarios below replace the candidate helpers with their own controls.
function ChaosLocationGate(host, level, opts) return true, "", "", "" end

-- Common.lua's candidate-crime helpers are stubbed in this standalone Nemesis
-- harness. The default is a confirmed-safe geometry read; individual regression
-- scenarios can set CRIME_ALLOW/CRIME_PLACEMENT_ALLOW to false or "throw" to
-- exercise the real call sites' fail-closed and forced-route branches.
CRIME_ALLOW = true
CRIME_PLACEMENT_ALLOW = true
function ChaosCrimeSpawnAllowed(x, y, z, opts)
    if opts and opts.force then return true, "forced route" end
    if CRIME_ALLOW == "throw" then error("crime geometry fault") end
    if CRIME_ALLOW then return true, "" end
    return false, "test crime region"
end
function ChaosCrimePlacementCheck(guid, opts)
    PLACEMENT_CHECKS[#PLACEMENT_CHECKS + 1] = guid
    if opts and opts.force then return true, "forced route", "forced" end
    if CRIME_PLACEMENT_ALLOW == "throw" then error("placement geometry fault") end
    if CRIME_PLACEMENT_ALLOW then return true, "", "allowed" end
    -- Mirror Common.lua's real rejection side effects so the call-site test can
    -- verify both cleanup and registry removal, not just a returned false.
    Osi.RequestDeleteTemporary(guid)
    ForgetSpawned(guid)
    return false, "test placement crime region", "deleted"
end
function ForgetSpawned(guid)
    FORGOTTEN[#FORGOTTEN + 1] = guid
end
-- Standalone Nemesis.lua does not load Common.lua. Model the watcher boundary
-- with one queued callback here; tools/sim_crime_area_gate.py exercises the real
-- bounded retry/stability implementation separately.
function ChaosCrimePlacementWatch(guid, opts)
    opts = opts or {}
    if opts.force then return true, "forced route", "forced" end
    local ms = opts.ladder and opts.ladder[1] or 2000
    TIMER_Q[#TIMER_Q + 1] = { ms = ms, fn = function ()
        local okD, dead = pcall(Osi.IsDead, guid)
        if okD and (dead == 1 or dead == true) then
            ForgetSpawned(guid)
            if opts.onDead then opts.onDead(guid) end
            return
        end
        local ok, reason, cleanup = ChaosCrimePlacementCheck(guid, opts)
        if not ok then
            if opts.onReject then opts.onReject(guid, reason, cleanup) end
        elseif opts.onAllowed then
            local x, y, z = Osi.GetPosition(guid)
            opts.onAllowed(guid, x, y, z)
        end
    end }
    return true, "pending"
end

LEDGER_STORE, LEDGER_WRITES, LEDGER_READS = {}, {}, 0
function LedgerRead(name)
    LEDGER_READS = LEDGER_READS + 1
    local v = LEDGER_STORE[name]
    if v then return true, v end
    return true, {}
end
function LedgerWrite(name, entries, maxCount, maxBytes)
    LEDGER_STORE[name] = entries
    LEDGER_WRITES[#LEDGER_WRITES + 1] = { name = name, n = #entries }
    return 0
end
function LedgerBackend() return "modvar" end

-- team/composer fixtures (Common.lua + TeamTemplates.lua supply these in game)
TEAM_FILL = { "melee_dps", "ranged", "caster", "healer", "wildcard" }
function donorRaces() return { "human", "dwarf", "elf" } end
function teamLevelFor(base, bump) return math.max(1, base + (bump or 0)) end
LEVEL_JITTER = 2          -- Common.lua globals read by the v4.4 spawnParty backstop
OVERLEVEL_TOLERANCE = 1
SCHEDULE_DELETES = {}
function ScheduleOverlevelDelete(guid, id, tag)
    SCHEDULE_DELETES[#SCHEDULE_DELETES + 1] = { guid = guid, id = id, tag = tag }
end
function pickBuild(slot, lvl)
    local m = { tank = "fighter_brute", melee_dps = "fighter_dual",
                ranged = "hunter", healer = "cleric" }
    return m[slot] or "fighter_brute"
end
NAME_COUNTER = 0
function VillainName()
    NAME_COUNTER = NAME_COUNTER + 1
    return "TestName " .. NAME_COUNTER
end
-- the real CHAOS_TEAMS matrix assigns each donor a FIXED sex per list (obs
-- #018: elf is always _f, tiefling always _m) — NOT a race x gender cross
-- product. The fixture mirrors that, so independent race/gender rolls would
-- produce combos no ladder has (the obs #018 bug class).
CHAOS_TEAMS = {}
local function fillTeam(build, levels)
    CHAOS_TEAMS[build] = {}
    for _, lvl in ipairs(levels) do
        local list = {}
        for _, rg in ipairs({ "human_m", "elf_f", "halfelf_m", "halfling_m",
                "dwarf_f", "tiefling_m", "gith_m", "goblin_m", "goblin_f",
                "halforc_m", "halforc_f" }) do
            list[#list + 1] = "CHAOST_" .. build .. "_L" .. lvl .. "_" .. rg .. "_x"
        end
        CHAOS_TEAMS[build][lvl] = list
    end
end
fillTeam("fighter_brute", { 1, 3, 5 })
fillTeam("fighter_dual", { 1 })
fillTeam("hunter", { 1 })
fillTeam("cleric", { 1 })
fillTeam("paladin", { 5, 7 })   -- L5+-only ladder: must resolve, never vanish
BUILD_WP = { fighter_brute = "twohand" }
BUILD_PROFS = { fighter_brute = "SimpleWeapons" }

function teamEntry(slot, lvl, raceKey)
    return { id = "CHAOST_fighter_dual_L1_human_m_x", nm = "TestBody" }
end
function markSpawned(g) MARKED[#MARKED + 1] = g end
function tagAsOurs(g) TAGGED[#TAGGED + 1] = g end
function applyHonourBoost(g) end
function applyHumanoidHpGuard(g, h) end   -- v4.4 obs 027-10: Common.lua global, stubbed here
function applyLevelScale(g, e, b, h) end   -- OBS042: Common.lua global, stubbed here
function applyShadowCurseGuard(g, level) end   -- obs047: standalone Common.lua stub
function EquipMob(mob, base, entry)
    EQUIPPED[#EQUIPPED + 1] = { mob = mob, id = entry.id, nm = entry.nm }
end
function FlavorNameFix(mob, nm) NAMEFIXED[#NAMEFIXED + 1] = { mob = mob, nm = nm } end
"""

# Nemesis.lua's helpers are file-locals; the appended return hands them to the tests,
# plus two hooks for the roster cache (a plain Lua upvalue, safe to poke).
EXPORT = r"""
return {
    sizeRangeFor = sizeRangeFor, parseEntry = parseEntry, entryLine = entryLine,
    ensureRoster = ensureRoster, entryForMember = entryForMember,
    spawnParty = spawnParty, partySizeNow = partySizeNow,
    _nemCombatDbProbe = nemCombatDbProbe,
    fleetest = fleetest, armFleeOnDeath = armFleeOnDeath, readHp = readHp,
    _getRoster = function () return roster end,
    _resetRoster = function () roster = nil end,
    _setRoster = function (t) roster = t end,
    _fleeArmed = function ()
        local n = 0
        for _ in pairs(FLEE_ARMED) do n = n + 1 end
        return n
    end,
    _reptestGuids = function () return REPTEST_GUIDS end,
    _nemActive = function ()
        local n = 0
        for _ in pairs(NEM_ACTIVE) do n = n + 1 end
        return n
    end,
    _nemTrig = function () return NEM_TRIG end,
    _xpProgress = xpProgress,
    _nemAmbush = function () return nemAmbush end,
    _nemDetectEvent = function () return NEM_DETECT_EVENT end,
    _nemDetectState = function ()
        return { polling = nemDetectPolling, gen = nemDetectGen }
    end,
    _nemTier = function () return nemTier() end,
    _nemTierSpec = function () return nemTierSpec() end,
    _pityOwed = function () return pityOwed() end,
    _setNemesisState = function (active, ambush, flee)
        NEM_ACTIVE = active or {}
        nemAmbush = ambush
        FLEE_ARMED = flee or {}
    end,
    _nemDisState = function ()
        return { was = nemWasInCombat, polling = nemDisPolling }
    end,
}
"""

TESTS = r"""
math.randomseed(20261218)
-- Preserve every pre-existing ambush scenario by default (roll 20), while new
-- visible-exploration scenarios force 21+. Record the range so a missing or
-- changed channel roll cannot silently pass the boundary tests.
local nativeRandom = math.random
math.random = function (...)
    local argc = select("#", ...)
    local a, b = ...
    if argc == 2 and a == 1 and (b == 100 or b == 99)
       and FORCE_CHANNEL_ROLL ~= nil then
        CHANNEL_ROLL_RANGE = b
        return FORCE_CHANNEL_ROLL
    end
    return nativeRandom(...)
end

local function resetGlobals()
    LEDGER_STORE, LEDGER_WRITES, LEDGER_READS = {}, {}, 0
    SPAWNED, TAGGED, MARKED, EQUIPPED, NAMEFIXED = {}, {}, {}, {}, {}
    DELETED, FORGOTTEN, PLACEMENT_CHECKS = {}, {}, {}
    CALLS, HP_VALUE = {}, 22
    TIMER_Q, IS_DEAD = {}, false
    DEAD_GUIDS = {}
    COMBAT_GUIDS = {}
    COMBAT_DB_ROWS, COMBAT_DB_CALLS = {}, 0
    WILD_SPOT_MODE = "ok"
    VALIDATE_MODE, VALIDATE_CALLS = "ok", 0
    CRIME_ALLOW, CRIME_PLACEMENT_ALLOW = true, true
    PLAYERS, NAME_COUNTER = {}, 0
    XP_CUR, XP_NEXT, XP_TOTAL, XP_REQ = 0, 0, 0, 100
    XP_AUTO_TOTAL, XP_STATS_MODE, XP_FALLBACK_MODE, XP_MISSING_LEVEL = true, "ok", "ok", nil
    IN_COMBAT, LEVEL_NOW = false, 5
    MOB_LEVELS, SCHEDULE_DELETES = {}, {}
    HOST_X, HOST_Y, HOST_Z = 100, 5, 200
    MONOTONIC_MS = 1000000
    FORCE_CHANNEL_ROLL, CHANNEL_ROLL_RANGE = 20, nil
    LISTENERS, SUBSCRIBERS, COMMANDS = {}, {}, {}   -- fresh() reload re-registers
end
-- a fresh chunk per scenario: the module's roster cache starts nil again
local function fresh()
    resetGlobals()
    return assert(load(__SRC .. "\n" .. __EXPORT))()
end

-- 1. the owner size table, including clamping outside 1..10
local mod = fresh()
local EXPECT = { [1] = { 1, 1 }, [2] = { 2, 2 }, [3] = { 2, 4 }, [4] = { 3, 5 },
                 [5] = { 4, 7 }, [6] = { 5, 8 }, [7] = { 6, 9 }, [8] = { 6, 10 },
                 [9] = { 7, 11 }, [10] = { 8, 12 } }
for n = 1, 10 do
    local lo, hi = mod.sizeRangeFor(n)
    check("size row " .. n .. " low", lo == EXPECT[n][1], tostring(lo))
    check("size row " .. n .. " high", hi == EXPECT[n][2], tostring(hi))
end
local lo, hi = mod.sizeRangeFor(0)
check("clamp 0 -> row 1", lo == 1 and hi == 1, tostring(lo) .. "-" .. tostring(hi))
lo, hi = mod.sizeRangeFor(99)
check("clamp 99 -> row 10", lo == 8 and hi == 12, tostring(lo) .. "-" .. tostring(hi))
lo, hi = mod.sizeRangeFor(nil)
check("nil -> row 1", lo == 1 and hi == 1)
lo, hi = mod.sizeRangeFor("4")
check("string '4' -> row 4", lo == 3 and hi == 5, tostring(lo) .. "-" .. tostring(hi))
for n = 1, 12 do
    for _ = 1, 50 do
        local l2, h2 = mod.sizeRangeFor(n)
        local roll = math.random(l2, h2)
        check("roll in range party " .. n, roll >= l2 and roll <= h2, tostring(roll))
    end
end

-- 2. ledger entry parse + roundtrip
local m = mod.parseEntry("Vex the Cruel|fighter_brute|dwarf|f|tank")
check("parse valid entry", m and m.name == "Vex the Cruel" and m.build == "fighter_brute"
      and m.race == "dwarf" and m.gender == "f" and m.role == "tank")
check("malformed entry -> nil", mod.parseEntry("bad|line") == nil)
check("empty entry -> nil", mod.parseEntry("") == nil)
check("entry roundtrip", mod.entryLine(m) == "Vex the Cruel|fighter_brute|dwarf|f|tank")

-- 3. first generation on an empty ledger fills the core team (desired 3 -> 4 core)
mod = fresh()
local r = mod.ensureRoster(3, 5)
check("core team size 4", #r == 4, tostring(#r))
local names = {}
for i, mem in ipairs(r) do
    check("member " .. i .. " wellformed",
          mem.name and mem.build and mem.race and mem.gender and mem.role)
    check("member " .. i .. " unique name", not names[mem.name])
    names[mem.name] = true
end
check("core builds by slot", r[1].build == "fighter_brute" and r[2].build == "fighter_dual"
      and r[3].build == "hunter" and r[4].build == "cleric")
check("core persisted once", #LEDGER_WRITES == 1 and LEDGER_WRITES[1].n == 4)
check("ledger holds 4 lines", #LEDGER_STORE.ChaosNemesis == 4)

-- 4. growth APPENDS: the first 4 identities are unchanged, recruits join at the end
local before = {}
for i, mem in ipairs(r) do before[i] = mod.entryLine(mem) end
r = mod.ensureRoster(7, 5)
check("grown to 7", #r == 7, tostring(#r))
local same = true
for i = 1, 4 do
    if mod.entryLine(r[i]) ~= before[i] then same = false end
end
check("first 4 identities unchanged", same)
check("growth persisted again", #LEDGER_WRITES == 2 and LEDGER_WRITES[2].n == 7)

-- 5. the roster never exceeds the cap
r = mod.ensureRoster(20, 5)
check("roster capped at 12", #r == 12, tostring(#r))

-- 6. template picking from CHAOS_TEAMS
mod = fresh()
local dwarf = { name = "X", build = "fighter_brute", race = "dwarf", gender = "f", role = "tank" }
local e = mod.entryForMember(dwarf, 5)
check("exact level pick", e and e.id == "CHAOST_fighter_brute_L5_dwarf_f_x"
      and not e.subst, e and e.id)
e = mod.entryForMember(dwarf, 4)
check("level tie goes lower (L3 over L5)", e and e.id == "CHAOST_fighter_brute_L3_dwarf_f_x"
      and not e.subst, e and e.id)
local pal = { name = "P", build = "paladin", race = "dwarf", gender = "f", role = "tank" }
e = mod.entryForMember(pal, 2)
check("v4.4: L5+-only build SKIPPED vs host<5 (rung above the level cap)", e == nil,
      e and e.id)
e = mod.entryForMember(pal, 6)
check("L5+-only build resolves to its lowest rung at host>=5, not nil",
      e and e.id == "CHAOST_paladin_L5_dwarf_f_x" and not e.subst, e and e.id)
-- obs #018: a race_gender combo no ladder has now SUBSTITUTES any same-build
-- template (pre-fix ledger entries must not vanish from spawns)
local gob = { name = "G", build = "fighter_brute", race = "human", gender = "f", role = "tank" }
e = mod.entryForMember(gob, 5)
check("race_gender mismatch -> substituted entry, not nil",
      e and e.subst == true and e.id ~= nil, e and e.id)
check("unknown build -> nil", mod.entryForMember({ build = "nope" }, 5) == nil)

-- 7. the ^TUT_ tutorial gate refuses spawns; the next level allows them
mod = fresh()
LISTENERS.LevelLoaded("TUT_Nautiloid")
local res = mod.spawnParty("host-guid", 5, 2)
check("tutorial spawn refused", #res == 0 and #SPAWNED == 0, tostring(#SPAWNED))
LISTENERS.LevelLoaded("WLD_Test")
res = mod.spawnParty("host-guid", 5, 2)
check("post-tutorial spawn works", #res == 2 and #SPAWNED == 2, tostring(#SPAWNED))
check("every spawn tagged CHAOS_Spawn (patrol-guard suppression)", #TAGGED == 2)
check("every spawn marked in the registry", #MARKED == 2)
check("every spawn equipped", #EQUIPPED == 2)
check("every spawn named via FlavorNameFix", #NAMEFIXED == 2)

-- force = the deliberate console bypass of the tutorial gate (fresh-save testing)
LISTENERS.LevelLoaded("TUT_Nautiloid")
res = mod.spawnParty("host-guid", 5, 2, true)
check("force bypasses the tutorial gate", #res == 2 and #SPAWNED == 4,
      tostring(#SPAWNED))

-- 8. party-size-driven roll + first-N spawn order (identity continuity in play)
mod = fresh()
PLAYERS = { 1, 2, 3 }   -- party of 3 -> size range 2-4
res = mod.spawnParty("host-guid", 5, nil)
check("rolled count within 2-4", #res >= 2 and #res <= 4, tostring(#res))
check("partySizeNow reads DB_Players", mod.partySizeNow() == 3)
local r = mod._getRoster()
local namedInOrder = true
for i, nf in ipairs(NAMEFIXED) do
    if nf.nm ~= r[i].name then namedInOrder = false end
end
check("spawns are the FIRST N roster members in order", namedInOrder)

-- 9. explicit count spawns exactly that many; the core roster still fills to 4
mod = fresh()
res = mod.spawnParty("host-guid", 5, 2)
check("explicit 2 spawns 2", #res == 2, tostring(#res))
check("core roster 4 after ensure", #mod._getRoster() == 4)

-- 10. a later bigger spawn grows the roster WITHOUT renaming the core
local beforeNames = {}
for i, mem in ipairs(mod._getRoster()) do beforeNames[i] = mem.name end
res = mod.spawnParty("host-guid", 5, 7)
check("big spawn lands 7", #res == 7, tostring(#res))
local r2 = mod._getRoster()
local kept = true
for i = 1, 4 do
    if r2[i].name ~= beforeNames[i] then kept = false end
end
check("earlier core names kept after growth", kept)

-- 11. an oversized request caps at the roster maximum
res = mod.spawnParty("host-guid", 5, 20)
check("spawn capped at roster 12", #res == 12 and #mod._getRoster() == 12, tostring(#res))

-- 11b. v4.4: spawnParty real-level backstop (this path previously had NONE) - a mob
-- reading back lvl>=5 vs a host < 5 is ladder-deleted BEFORE any registry write, so
-- it can never linger as an unregistered spawn the despawn switch cannot see.
mod = fresh()
LISTENERS.LevelLoaded("WLD_Test")
LEVEL_NOW = 4                        -- host base 4
MOB_LEVELS = { ["mob-1"] = 6 }       -- the first spawned mob reads back as lvl6
res = mod.spawnParty("host-guid", 4, 1, true)
check("v4.4 backstop: lvl6 mob vs base4 ladder-deleted, not registered",
      #res == 0 and #SCHEDULE_DELETES == 1 and #MARKED == 0 and #TAGGED == 0,
      string.format("res=%d dels=%d marked=%d tagged=%d",
        #res, #SCHEDULE_DELETES, #MARKED, #TAGGED))
MOB_LEVELS = {}
LEVEL_NOW = 5
res = mod.spawnParty("host-guid", 5, 1, true)
check("v4.4 backstop: same situation at base5 spawns normally",
      #res == 1 and #SCHEDULE_DELETES == 1,
      string.format("res=%d dels=%d", #res, #SCHEDULE_DELETES))

-- 12. SessionLoaded drops the roster cache so a load re-reads the ledger
mod = fresh()
mod.ensureRoster(3, 5)
local readsBefore = LEDGER_READS
for _, fn in ipairs(SUBSCRIBERS) do fn() end
mod.ensureRoster(3, 5)
check("SessionLoaded reset -> ledger re-read", LEDGER_READS > readsBefore,
      tostring(LEDGER_READS) .. " vs " .. tostring(readsBefore))

-- 13. malformed ledger lines are skipped; valid ones still load
mod = fresh()
LEDGER_STORE.ChaosNemesis = { "bad|line", "Vex|fighter_brute|dwarf|f|tank" }
local r = mod.ensureRoster(1, 5)
check("malformed skipped, valid loaded", #r == 1 and r[1].name == "Vex", tostring(#r))

-- 14. the console command is registered and all three subcommands run clean
check("console command registered", COMMANDS.chaos_nemesis ~= nil)
check("status subcommand runs", pcall(COMMANDS.chaos_nemesis, "chaos_nemesis", "status"))
check("probe subcommand runs", pcall(COMMANDS.chaos_nemesis, "chaos_nemesis", "probe"))
check("force subcommand runs", pcall(COMMANDS.chaos_nemesis, "chaos_nemesis", "force", "2"))

-- 15. fleetest: neutral 1-HP body + the MMM chain via the IsDead POLL
-- (the Died event never fires for our spawns — obs #018-2)
local function callsNamed(nm)
    local out = {}
    for _, c in ipairs(CALLS) do if c.name == nm then out[#out + 1] = c end end
    return out
end
-- SetCanJoinCombat enables only (value 1): the ambush-state hide sends value 0
-- at spawn (vanilla _Global_Ambush idiom), which must not count as a join
-- enable in the probe / 018-24 checks below.
local function canJoinEnables()
    local out = {}
    for _, c in ipairs(callsNamed("SetCanJoinCombat")) do
        if c.args[2] == 1 then out[#out + 1] = c end
    end
    return out
end
local function fireTimers(cap)
    cap = cap or 100
    local n = 0
    while #TIMER_Q > 0 and n < cap do
        n = n + 1
        local t = table.remove(TIMER_Q, 1)
        t.fn()
    end
    return n
end
local function fireTimerMs(ms)
    for i, t in ipairs(TIMER_Q) do
        if t.ms == ms then
            table.remove(TIMER_Q, i)
            t.fn()
            return true
        end
    end
    return false
end
mod = fresh()
check("load-time Died listener registered", LISTENERS.Died ~= nil)
mod.fleetest(nil)
check("fleetest spawned one body", #SPAWNED == 1, tostring(#SPAWNED))
check("flee armed + poll running", mod._fleeArmed() == 1)
fireTimers()   -- 1 s HP setup + poll ticks (alive -> reschedules)
check("readHp reads the GetHitPoints candidate", mod.readHp("mob-1") == 22)
local dmg1 = callsNamed("ApplyDamage")
check("damaged to 1 HP (22 -> 21 damage)", #dmg1 == 1 and dmg1[1].args[2] == 21,
      tostring(#dmg1) .. " calls")
local can0 = callsNamed("SetCanFight")
check("body neutral at spawn (SetCanFight 0)",
      #can0 == 1 and can0[1].args[2] == 0)
check("still armed while alive", mod._fleeArmed() == 1)
local unarmedBefore = #callsNamed("Resurrect")
LISTENERS.Died("unrelated-guid")
check("unarmed Died does nothing", #callsNamed("Resurrect") == unarmedBefore)
-- the kill: IsDead flips -> the poll catches it -> full MMM chain
IS_DEAD = true
fireTimers()
local rres = callsNamed("Resurrect")
check("poll caught the death -> Resurrect (\"\",0)",
      #rres == 1 and rres[1].args[2] == "" and rres[1].args[3] == 0)
local boosts = callsNamed("AddBoosts")
check("Invulnerable boost attempted",
      #boosts == 1 and boosts[1].args[2] == "Invulnerable")
local moves = callsNamed("CharacterMoveToPosition")
check("flee sprint ordered TWICE +25m on X (100 -> 125)",
      #moves == 2 and moves[1].args[2] == 125 and moves[2].args[2] == 125
      and moves[1].args[5] == "Sprint" and moves[2].args[5] == "Sprint",
      tostring(#moves) .. " moves")
local speaks = callsNamed("ApplyStatus")
check("overhead corny line sent (CHAOS_FLEELINE_*)",
      #speaks == 1 and speaks[1].args[2]:find("^CHAOS_FLEELINE_") ~= nil,
      tostring(#speaks) .. " speaks")
local stage = callsNamed("SetOnStage")
check("despawn SetOnStage(0)", #stage == 1 and stage[1].args[2] == 0)
check("disarmed after the chain", mod._fleeArmed() == 0)
fireTimers()   -- poll chain stopped; the Died listener must not double-run
check("no double chain", #callsNamed("Resurrect") == 1)

-- the Died event path also works when it does fire (belt-and-suspenders)
mod = fresh()
mod.fleetest(nil)
LISTENERS.Died("mob-1")
check("Died event path -> Resurrect", #callsNamed("Resurrect") == 1)
fireTimers()
check("Died path chain completes (move x2 + despawn)",
      #callsNamed("CharacterMoveToPosition") == 2 and #callsNamed("SetOnStage") == 1)
check("no double chain from the poll", #callsNamed("Resurrect") == 1)

-- hands-free variant through the console command: fleetest kill
mod = fresh()
COMMANDS.chaos_nemesis("chaos_nemesis", "fleetest", "kill")
fireTimers()   -- 1 s setup + 3 s auto-kill + poll ticks (alive)
local dmg2 = callsNamed("ApplyDamage")
check("fleetest kill: 1HP chip + auto-kill 9999",
      #dmg2 == 2 and dmg2[1].args[2] == 21 and dmg2[2].args[2] == 9999,
      tostring(#dmg2) .. " calls")
IS_DEAD = true
fireTimers()
check("auto-kill run still resurrects + flees + despawns",
      #callsNamed("Resurrect") == 1 and #callsNamed("CharacterMoveToPosition") == 2
      and #callsNamed("SetOnStage") == 1)

-- obs #018: SessionLoaded clears the armed registry and stops the poll
mod = fresh()
mod.fleetest(nil)
for _, fn in ipairs(SUBSCRIBERS) do fn() end
check("SessionLoaded clears FLEE_ARMED", mod._fleeArmed() == 0)
LISTENERS.Died("mob-1")
fireTimers()
check("no chain after SessionLoaded", #callsNamed("Resurrect") == 0)

-- obs #018: a fresh actor reads HP = -1 until settled -> no damage sent
mod = fresh()
HP_VALUE = -1
mod.fleetest(nil)
fireTimers()
check("HP -1 (unsettled) -> no damage sent", #callsNamed("ApplyDamage") == 0)
check("readHp returns raw -1 (caller judges validity)", mod.readHp("mob-1") == -1)

-- poll: actor gone entirely (IsDead throws) -> disarm, no chain
mod = fresh()
mod.fleetest(nil)
IS_DEAD = "throw"
fireTimers()
check("actor gone -> disarmed without chain",
      mod._fleeArmed() == 0 and #callsNamed("Resurrect") == 0)

-- 16. obs #018 regression: every generated member resolves an EXACT template
mod = fresh()
local r = mod.ensureRoster(12, 5)
check("roster at cap", #r == 12, tostring(#r))
for i, mem in ipairs(r) do
    local e = mod.entryForMember(mem, 5)
    check("member " .. i .. " exact template exists (no substitution)",
          e ~= nil and not e.subst, e and (e.subst and "subst" or "nil") or "nil")
end

-- 17. a pre-fix ledger member (bad race_gender combo) still spawns, substituted
mod = fresh()
mod._setRoster({ { name = "Bad", build = "fighter_brute", race = "human",
                   gender = "f", role = "tank" } })
res = mod.spawnParty("host-guid", 5, 1)
check("pre-fix member spawns (substituted template)", #res == 1 and #SPAWNED == 1,
      tostring(#res))

-- 18. reset clears the roster + ledger (obs #018 test saves)
mod = fresh()
mod.ensureRoster(3, 5)
check("roster filled before reset", #mod._getRoster() == 4)
COMMANDS.chaos_nemesis("chaos_nemesis", "reset")
check("reset clears roster + ledger",
      #mod._getRoster() == 0 and #LEDGER_STORE.ChaosNemesis == 0)

-- 19. reptest: CHAOST body + pool Guard + wolf negative control, API probe
mod = fresh()
COMMANDS.chaos_nemesis("chaos_nemesis", "reptest")
check("reptest spawned 3 bodies", #SPAWNED == 3, tostring(#SPAWNED))
check("reptest first spawn is the CHAOST template",
      SPAWNED[1] == "CHAOST_fighter_dual_L1_human_m_x", tostring(SPAWNED[1]))
check("reptest second spawn is the pool Duergar Guard",
      SPAWNED[2] == "Dwarves_Female_Duergar_Guard_Melee_94f7da13-e289-494b-9889-166614e3fc6f",
      tostring(SPAWNED[2]))
check("reptest third spawn is the wolf control",
      SPAWNED[3] == "BASE_Quadruped_Beast_Wolf_c0397a46-1a13-4672-950a-f41956866e27",
      tostring(SPAWNED[3]))
local rg = mod._reptestGuids()
check("reptest tracked all three guids",
      rg.chaost ~= nil and rg.poolguard ~= nil and rg.wolf ~= nil)
check("reptest (neutral mode) sent no SetFaction",
      #callsNamed("SetFaction") == 0)
check("reptest probe subcommand runs",
      pcall(COMMANDS.chaos_nemesis, "chaos_nemesis", "reptest", "probe"))

-- 20. reptest evil: SetFaction(EVIL) on chaost + poolguard, wolf = control
mod = fresh()
COMMANDS.chaos_nemesis("chaos_nemesis", "reptest", "evil")
check("reptest evil spawned 3 bodies", #SPAWNED == 3, tostring(#SPAWNED))
local sf = callsNamed("SetFaction")
check("reptest evil sent SetFaction twice (chaost + poolguard)",
      #sf == 2, tostring(#sf))
check("reptest evil used the EVIL faction id",
      #sf == 2 and sf[1].args[2] == "Evil_4be9261a-e481-8d9d-3528-f36956a19b17"
      and sf[2].args[2] == "Evil_4be9261a-e481-8d9d-3528-f36956a19b17")
check("reptest evil delayed 2s re-probe runs clean", pcall(fireTimers))

-- 21. phase 3: real roster members carry the death->resurrect->flee chain
mod = fresh()
local res = mod.spawnParty("host-guid", 5, 2, true)
check("force spawned 2 roster members", #res == 2, tostring(#res))
check("every spawned member armed in FLEE_ARMED", mod._fleeArmed() == 2,
      tostring(mod._fleeArmed()))
check("NEM_ACTIVE tracks 2 spawned members", mod._nemActive() == 2,
      tostring(mod._nemActive()))
IS_DEAD = true
fireTimers()
check("member deaths -> Resurrect x2", #callsNamed("Resurrect") == 2,
      tostring(#callsNamed("Resurrect")))
check("member deaths -> flee sprint x2 (double order each)",
      #callsNamed("CharacterMoveToPosition") == 4,
      tostring(#callsNamed("CharacterMoveToPosition")))
check("member deaths -> overhead line x2", #callsNamed("ApplyStatus") == 2,
      tostring(#callsNamed("ApplyStatus")))
check("member deaths -> despawn x2", #callsNamed("SetOnStage") == 2)
check("registry drained after the chain", mod._fleeArmed() == 0)
check("NEM_ACTIVE drained after despawn (no ghost alive)", mod._nemActive() == 0,
      tostring(mod._nemActive()))

-- 22. trigger core: per-level budget + XP gates + ambush heartbeat
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end   -- SessionLoaded: heartbeat armed
MONOTONIC_MS = 1061000                          -- past the 60 s load grace
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger")   -- state dump: upkeep rolls budget
local st = mod._nemTrig()
check("budget rolled within 1-2", st.budget >= 1 and st.budget <= 2, tostring(st.budget))
check("level tracked from host", st.level == 5, tostring(st.level))
fireTimers()   -- heartbeat at 0% XP -> gated, no spawn
check("no ambush at 0% XP", #SPAWNED == 0, tostring(#SPAWNED))
XP_CUR = 33  -- below the 34% first gate
fireTimers()
check("no ambush below 34% XP", #SPAWNED == 0, tostring(#SPAWNED))
XP_CUR = 34  -- 34% -> first trigger gate open
fireTimers()
check("ambush spawned at 34% XP", #SPAWNED == 1, tostring(#SPAWNED))
check("ambush does NOT spend at spawn (owner: spend on aggro)",
      mod._nemTrig().spent == 0 and mod._nemTrig().ambushUsed == false)
fireTimers()   -- further heartbeats: party active -> no second spawn
check("one active party blocks further ambushes", #SPAWNED == 1, tostring(#SPAWNED))

-- 22b. obs #054 live XP semantics: Next mirrors Total; effective LevelN is the
-- requirement. The owner's level-10 dump was Current=14702, Total=Next=59228,
-- with 1298 XP remaining, so Level10=16000 and real progress=91.8875%.
mod = fresh()
LEVEL_NOW = 10
XP_REQ = { 26, 380, 1440, 3080, 5200, 6400, 7200, 9600, 11200, 16000, 19200 }
XP_CUR = 14702
XP_AUTO_TOTAL = false       -- independent literal from the owner's live dump, not curve-derived
XP_TOTAL, XP_NEXT = 59228, 59228
local liveExp = Ext.Entity.Get("host-guid").Experience
check("live-shaped fixture has Next=Total=59228",
      liveExp.NextLevelExperience == 59228 and liveExp.TotalExperience == 59228)
check("old denominator would wrongly block the live 91.9% case",
      liveExp.CurrentLevelExperience / liveExp.NextLevelExperience < 0.34)
local prog, cur, requirement, total, err = mod._xpProgress("host-guid")
check("obs054 progress uses effective Level10=16000",
      prog and math.abs(prog - (14702 / 16000)) < 0.0000001, tostring(prog))
check("obs054 raw values preserved",
      cur == 14702 and requirement == 16000 and total == 59228 and err == nil,
      tostring(cur) .. "/" .. tostring(requirement) .. " total=" .. tostring(total) ..
      " err=" .. tostring(err))
local capturedLogs = {}
local originalLog = log
log = function (...) capturedLogs[#capturedLogs + 1] = { ... } end
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger")
log = originalLog
local dumpFound = false
for _, parts in ipairs(capturedLogs) do
    for i, value in ipairs(parts) do parts[i] = tostring(value) end
    if table.concat(parts, " "):find("14702/16000 (91.9%, total 59228)", 1, true) then
        dumpFound = true
    end
end
check("trigger dump shows effective requirement and real progress", dumpFound)
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
fireTimers()
check("obs054 live-shaped 91.9% opens the automatic ambush gate", #SPAWNED == 1,
      tostring(#SPAWNED))

mod = fresh()
LEVEL_NOW = 11
XP_REQ = { 26, 380, 1440, 3080, 5200, 6400, 7200, 9600, 11200, 16000, 19200 }
XP_CUR = 14702
XP_AUTO_TOTAL = false
XP_TOTAL, XP_NEXT = 59228, 59228
local mismatchProg, _, _, _, mismatchErr = mod._xpProgress("host-guid")
check("level/total transition mismatch fails closed",
      not mismatchProg and mismatchErr and mismatchErr:find("mismatch", 1, true) ~= nil,
      tostring(mismatchErr))
XP_TOTAL, XP_NEXT = 75228, 75228   -- matching level-11 base 60526 + current 14702
local recoveredProg, _, recoveredReq, _, recoveredErr = mod._xpProgress("host-guid")
check("matching retry recovers after a transient mismatch",
      recoveredProg and math.abs(recoveredProg - (14702 / 19200)) < 0.0000001
      and recoveredReq == 19200 and recoveredErr == nil,
      tostring(recoveredProg) .. " err=" .. tostring(recoveredErr))

mod = fresh()
LEVEL_NOW = 10
XP_REQ = { 26, 380, 1440, 3080, 5200, 6400, 7200, 9600, 11200, 16000, 19200 }
XP_CUR = 14702
XP_MISSING_LEVEL = 10
local missingProg, _, _, _, missingErr = mod._xpProgress("host-guid")
check("missing effective LevelN fails closed",
      not missingProg and missingErr and missingErr:find("Level10", 1, true) ~= nil,
      tostring(missingErr))

mod = fresh()
XP_STATS_MODE = "throw"   -- primary route fails; documented alias remains available
local fallbackProg, _, fallbackReq, _, fallbackErr = mod._xpProgress("host-guid")
check("documented ExtraData fallback preserves the reading",
      fallbackProg == 0 and fallbackReq == 100 and fallbackErr == nil,
      tostring(fallbackProg) .. " req=" .. tostring(fallbackReq) ..
      " err=" .. tostring(fallbackErr))

mod = fresh()
XP_STATS_MODE = "throw"
XP_FALLBACK_MODE = "throw"
local statsProg, _, _, _, statsErr = mod._xpProgress("host-guid")
check("both stats routes unavailable fail closed",
      not statsProg and statsErr ~= nil, tostring(statsErr))

mod = fresh()
LEVEL_NOW = 1
XP_REQ = { 26 }
XP_CUR = 20
XP_AUTO_TOTAL = false
XP_TOTAL, XP_NEXT = 20, 20
local level1Prog, _, level1Req, _, level1Err = mod._xpProgress("host-guid")
check("level-1 UI 20/26 maps to 76.9 percent",
      level1Prog and math.abs(level1Prog - (20 / 26)) < 0.0000001
      and level1Req == 26 and level1Err == nil,
      tostring(level1Prog) .. " err=" .. tostring(level1Err))

mod = fresh()
LEVEL_NOW = 50             -- synthetic curve read only; engine cap behavior needs live proof
XP_CUR = 50
XP_AUTO_TOTAL = false
XP_TOTAL, XP_NEXT = 4950, 4950   -- 49 * 100 base + 50 current
local capProg, _, capReq, _, capErr = mod._xpProgress("host-guid")
check("synthetic level-50 curve read remains consistent",
      capProg == 0.5 and capReq == 100 and capErr == nil,
      tostring(capProg) .. " req=" .. tostring(capReq) .. " err=" .. tostring(capErr))

-- 22c. exploration variant roll (owner 2027-01-02): one shared out-of-combat
-- slot rolls d100 AFTER the shared gates; 1-20 = hidden ambush, 21-100 = visible.
-- Both variants use the same placement/aggro path and spend only on engagement.
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
FORCE_CHANNEL_ROLL = 20
check("ambush boundary heartbeat fires", fireTimerMs(15000))
local hiddenBoundary = mod._nemAmbush()
check("roll 20 consumes d100 and spawns hidden ambush",
      CHANNEL_ROLL_RANGE == 100 and #SPAWNED == 1 and hiddenBoundary ~= nil
      and hiddenBoundary.kind == "ambush" and hiddenBoundary.revealed == false,
      tostring(CHANNEL_ROLL_RANGE) .. "/" .. tostring(#SPAWNED))
check("roll 20 keeps AMBUSHING + INVISIBLE hide",
      #callsNamed("ApplyStatus") == 2, tostring(#callsNamed("ApplyStatus")))
local hiddenJoin = callsNamed("SetCanJoinCombat")
check("roll 20 keeps CanJoinCombat 0",
      #hiddenJoin == 1 and hiddenJoin[1].args[2] == 0, tostring(#hiddenJoin))
check("roll 20 does not spend at placement",
      mod._nemTrig().spent == 0 and mod._nemTrig().ambushUsed == false)

mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
FORCE_CHANNEL_ROLL = 21
check("visible boundary heartbeat fires", fireTimerMs(15000))
local visibleBoundary = mod._nemAmbush()
check("roll 21 consumes d100 and spawns visible exploration",
      CHANNEL_ROLL_RANGE == 100 and #SPAWNED == 1 and visibleBoundary ~= nil
      and visibleBoundary.kind == "explore" and visibleBoundary.revealed == true,
      tostring(CHANNEL_ROLL_RANGE) .. "/" .. tostring(#SPAWNED))
check("visible spawn applies no ambush statuses",
      #callsNamed("ApplyStatus") == 0, tostring(#callsNamed("ApplyStatus")))
check("visible spawn requests no Perception roll",
      #callsNamed("RequestPassiveRoll") == 0,
      tostring(#callsNamed("RequestPassiveRoll")))
check("visible spawn does not disable combat joining",
      #callsNamed("SetCanJoinCombat") == 0,
      tostring(#callsNamed("SetCanJoinCombat")))
check("visible spawn does not spend at placement",
      mod._nemTrig().spent == 0 and mod._nemTrig().ambushUsed == false)
mod._nemTrig().budget = 2   -- ensure the second-gate/shared-slot check is reachable
HOST_X, HOST_Z = visibleBoundary.cx, visibleBoundary.cz
fireTimerMs(15000)
check("visible proximity aggro uses the proven hostile path",
      #callsNamed("SetHostileAndEnterCombat") == 1,
      tostring(#callsNamed("SetHostileAndEnterCombat")))
check("visible aggro spends the shared out-of-combat slot",
      mod._nemAmbush() == nil and mod._nemTrig().spent == 1
      and mod._nemTrig().ambushUsed == true and mod._nemTrig().crashUsed == false)
check("visible aggro removes no ambush statuses",
      #callsNamed("RemoveStatus") == 0, tostring(#callsNamed("RemoveStatus")))
-- Simulate ordinary post-combat cleanup, then prove the shared slot blocks another
-- out-of-combat variant without consuming a fresh roll (crash keeps its own slot).
mod._setNemesisState({}, nil, {})
HOST_X, HOST_Z = 100, 200
XP_CUR = 70
FORCE_CHANNEL_ROLL = 21
CHANNEL_ROLL_RANGE = nil
fireTimerMs(15000)
check("shared out-of-combat slot blocks a second variant before reroll",
      #SPAWNED == 1 and CHANNEL_ROLL_RANGE == nil,
      tostring(#SPAWNED) .. "/range=" .. tostring(CHANNEL_ROLL_RANGE))

-- Shared location refusal happens before the variant roll, so safe-haven gates do
-- not consume or alter the 80/20 odds.
mod = fresh()
local savedLocationGate = ChaosLocationGate
ChaosLocationGate = function () return false, "safe haven (region TEST)", "TEST", "" end
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
FORCE_CHANNEL_ROLL = 21
fireTimerMs(15000)
check("location refusal consumes no exploration variant roll",
      #SPAWNED == 0 and CHANNEL_ROLL_RANGE == nil,
      tostring(#SPAWNED) .. "/range=" .. tostring(CHANNEL_ROLL_RANGE))
ChaosLocationGate = savedLocationGate

-- Explicit visible test route bypasses the tutorial like the existing forced
-- ambush/crash routes, but never spends budget and never applies hidden state.
mod = fresh()
LISTENERS.LevelLoaded("TUT_Test")
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "explore")
local forcedVisible = mod._nemAmbush()
check("forced explore bypasses tutorial and stays visible",
      #SPAWNED == 1 and forcedVisible ~= nil and forcedVisible.kind == "explore"
      and forcedVisible.forced == true, tostring(#SPAWNED))
check("forced explore has no hidden statuses or detect roll",
      #callsNamed("ApplyStatus") == 0 and #callsNamed("RequestPassiveRoll") == 0)
check("forced explore does not spend budget",
      mod._nemTrig().spent == 0 and mod._nemTrig().ambushUsed == false)

-- Off cancels a waiting visible party through the same registry path, without
-- pretending it had ambush statuses to remove or spending an unengaged budget.
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
FORCE_CHANNEL_ROLL = 21
fireTimerMs(15000)
check("Off setup has a waiting visible party",
      mod._nemAmbush() ~= nil and mod._nemAmbush().kind == "explore")
TuneNemesisTier = function () return 4 end
fireTimerMs(15000)
check("Off cancels visible waiting party without budget spend",
      mod._nemAmbush() == nil and mod._nemActive() == 0
      and mod._nemTrig().spent == 0 and #callsNamed("SetOnStage") == 1)
check("Off visible cancellation removes no ambush statuses",
      #callsNamed("RemoveStatus") == 0, tostring(#callsNamed("RemoveStatus")))
TuneNemesisTier = nil

-- Review follow-up: a detect chain armed by a hidden ambush can still be queued
-- when Off clears that party and a visible variant spawns before the old 1 s tick.
-- The cross-variant guard must disarm the stale chain without rolls/status changes.
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
FORCE_CHANNEL_ROLL = 20
fireTimerMs(15000)
check("stale-detect setup arms a hidden detect chain",
      mod._nemAmbush() ~= nil and mod._nemAmbush().kind == "ambush"
      and mod._nemDetectState().polling == true)
TuneNemesisTier = function () return 4 end
fireTimerMs(15000)   -- Off clears hidden members but does not invalidate the queued tick
TuneNemesisTier = nil
FORCE_CHANNEL_ROLL = 21
fireTimerMs(15000)
local staleVisible = mod._nemAmbush()
check("stale-detect setup spawns visible before the old tick",
      staleVisible ~= nil and staleVisible.kind == "explore"
      and mod._nemDetectState().polling == true)
HOST_X, HOST_Z = staleVisible.cx, staleVisible.cz   -- inside any hypothetical detect band
local applyBeforeStale = #callsNamed("ApplyStatus")
local removeBeforeStale = #callsNamed("RemoveStatus")
local rollBeforeStale = #callsNamed("RequestPassiveRoll")
check("stale-detect queue first fires disengage ensure", fireTimerMs(1000))
check("stale-detect queue then fires the old detect tick", fireTimerMs(1000))
check("stale detect tick disarms on a visible waiting party",
      mod._nemDetectState().polling == false)
check("stale detect tick causes no rolls or status changes",
      #callsNamed("ApplyStatus") == applyBeforeStale
      and #callsNamed("RemoveStatus") == removeBeforeStale
      and #callsNamed("RequestPassiveRoll") == rollBeforeStale)

-- Review follow-up: engaged-by-others is shared, but visible must not drop statuses.
-- With the host OUT of combat, another group's fight spends once and is left alone.
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
FORCE_CHANNEL_ROLL = 21
fireTimerMs(15000)
COMBAT_GUIDS["mob-1"] = true
IN_COMBAT = false   -- host is far away and not in the other group's fight
fireTimerMs(15000)
check("visible engaged-by-others spends once and clears waiting",
      mod._nemAmbush() == nil and mod._nemTrig().spent == 1
      and mod._nemTrig().ambushUsed == true)
check("visible other-group fight is left alone when host is not in combat",
      #callsNamed("SetHostileAndEnterCombat") == 0 and #callsNamed("SetFaction") == 0)
check("visible engaged-by-others removes no ambush statuses",
      #callsNamed("RemoveStatus") == 0, tostring(#callsNamed("RemoveStatus")))
fireTimerMs(15000)
check("visible engaged-by-others does not spend twice", mod._nemTrig().spent == 1,
      tostring(mod._nemTrig().spent))

-- Same engagement path with the host IN combat: whole-party aggro is allowed,
-- but the visible variant still has no hidden statuses to remove.
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
FORCE_CHANNEL_ROLL = 21
fireTimerMs(15000)
COMBAT_GUIDS["mob-1"] = true
IN_COMBAT = true
fireTimerMs(15000)
check("visible engaged-by-others aggros when host is in combat",
      #callsNamed("SetHostileAndEnterCombat") == 1 and #callsNamed("SetFaction") == 1,
      tostring(#callsNamed("SetHostileAndEnterCombat")))
check("visible host-in-combat engagement spends once without status removal",
      mod._nemTrig().spent == 1 and mod._nemAmbush() == nil
      and #callsNamed("RemoveStatus") == 0)

-- 23. ambush aggro: host within 12 m -> EVIL + hostile (Wild.lua pattern)
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()
check("ambush spawned and tracked", #SPAWNED == 1 and mod._nemAmbush() ~= nil)
check("no aggro while far", #callsNamed("SetHostileAndEnterCombat") == 0)
local amb = mod._nemAmbush()
HOST_X, HOST_Z = amb.cx, amb.cz   -- walk the host onto the ambush centre
fireTimers()
check("aggro on proximity",
      #callsNamed("SetHostileAndEnterCombat") >= 1,
      tostring(#callsNamed("SetHostileAndEnterCombat")))
check("aggro sets EVIL faction", #callsNamed("SetFaction") >= 1)
check("ambush group cleared after aggro", mod._nemAmbush() == nil)
check("aggro spends the ambush budget (engagement)",
      mod._nemTrig().spent == 1 and mod._nemTrig().ambushUsed == true,
      tostring(mod._nemTrig().spent))

-- 24. crash channel: CombatStarted + host in combat -> round-1 spawn
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
IN_COMBAT = true
LISTENERS.CombatStarted("combat-1")
check("crash spawned on CombatStarted", #SPAWNED == 1, tostring(#SPAWNED))
check("crashUsed flag set", mod._nemTrig().crashUsed == true)
check("budget spent once", mod._nemTrig().spent == 1)
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
IN_COMBAT = false
LISTENERS.CombatStarted("combat-2")
check("no crash when host not in combat", #SPAWNED == 0)
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1000500   -- within 60 s of SessionLoaded (nemSessionMs = 1000000)
XP_CUR = 50
IN_COMBAT = true
LISTENERS.CombatStarted("combat-3")
check("load grace blocks crash", #SPAWNED == 0)
MONOTONIC_MS = 1061000
LISTENERS.CombatStarted("combat-4")
check("crash after grace", #SPAWNED == 1, tostring(#SPAWNED))

-- 25. tutorial and camp gates
mod = fresh()
LISTENERS.LevelLoaded("TUT_Test")
XP_CUR = 100
IN_COMBAT = true
LISTENERS.CombatStarted("combat-tut")
check("tutorial blocks crash", #SPAWNED == 0)
mod = fresh()
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 100
LISTENERS.TeleportedToCamp("someone")   -- quiet window 30 s from now
fireTimers()
check("camp quiet blocks ambush", #SPAWNED == 0, tostring(#SPAWNED))
MONOTONIC_MS = 1091001   -- quiet window expired (1061000 + 30000)
fireTimers()
check("ambush after camp quiet expires", #SPAWNED == 1, tostring(#SPAWNED))

-- 26. console forced triggers bypass gates (like `force`), no budget spent
mod = fresh()
LISTENERS.LevelLoaded("TUT_Test")
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "ambush")
check("forced ambush bypasses tutorial gate", #SPAWNED == 1, tostring(#SPAWNED))
check("forced ambush does not spend budget", mod._nemTrig().spent == 0)
mod = fresh()
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "crash")
check("forced crash bypasses gates", #SPAWNED == 1, tostring(#SPAWNED))
check("forced crash does not spend budget", mod._nemTrig().spent == 0)

-- 27. obs #018-8 disengage cleanup: the player leaves combat -> every LIVING
-- member despawns (SetOnStage 0) and both registries are drained
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = true
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()   -- the disengage poll starts from the CURRENT state (was = true)
check("disengage poll started", mod._nemDisState().polling == true)
res = mod.spawnParty("host-guid", 5, 2, true)
check("party active before disengage", mod._nemActive() == 2,
      tostring(mod._nemActive()))
IN_COMBAT = false
fireTimers()
local stage = callsNamed("SetOnStage")
check("player left combat -> both living members despawned",
      #stage == 2 and stage[1].args[2] == 0 and stage[2].args[2] == 0,
      tostring(#stage))
check("NEM_ACTIVE drained by the disengage", mod._nemActive() == 0,
      tostring(mod._nemActive()))
check("FLEE_ARMED drained by the disengage", mod._fleeArmed() == 0,
      tostring(mod._fleeArmed()))

-- 28. a DEAD member is NOT instant-despawned: the resurrect+flee chain owns it
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = true
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
res = mod.spawnParty("host-guid", 5, 2, true)   -- mob-1, mob-2
DEAD_GUIDS["mob-1"] = true                       -- mob-1 died in the fight
IN_COMBAT = false
fireTimers()
local rres = callsNamed("Resurrect")
check("dead member still runs the resurrect+flee chain",
      #rres == 1 and rres[1].args[1] == "mob-1", tostring(#rres))
stage = callsNamed("SetOnStage")
check("living member despawned by the disengage, dead one by its chain",
      #stage == 2 and stage[1].args[2] == 0 and stage[2].args[2] == 0,
      tostring(#stage))
check("NEM_ACTIVE fully drained at the end", mod._nemActive() == 0)
check("FLEE_ARMED fully drained at the end", mod._fleeArmed() == 0)

-- 29. a WAITING ambush party (never aggroed) is not cancelled by an
-- unrelated fight ending: the player was never engaged by it
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "ambush")
check("forced ambush is waiting", mod._nemAmbush() ~= nil and mod._nemActive() == 1)
IN_COMBAT = true
fireTimers()   -- player fights something else; the host stays far -> no aggro
check("no aggro while the host stays away",
      #callsNamed("SetHostileAndEnterCombat") == 0)
IN_COMBAT = false
fireTimers()   -- true->false transition, but the ambush is still waiting
check("waiting ambush survives the combat end (no despawn)",
      #callsNamed("SetOnStage") == 0 and mod._nemActive() == 1
      and mod._nemAmbush() ~= nil)

-- 30. no combat transition at all -> a force-spawned party is untouched
-- (the console test route must keep working)
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
res = mod.spawnParty("host-guid", 5, 2, true)
fireTimers()
check("player always out of combat -> no despawn",
      #callsNamed("SetOnStage") == 0 and mod._nemActive() == 2,
      tostring(mod._nemActive()))

-- 31. the false->true edge (combat START) never despawns
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
res = mod.spawnParty("host-guid", 5, 2, true)
IN_COMBAT = true
fireTimers()
check("combat start -> no despawn",
      #callsNamed("SetOnStage") == 0 and mod._nemActive() == 2)

-- 32. SessionLoaded mid-disengage: registries cleared, the poll restarts from
-- the CURRENT state - no fake true->false transition, no despawn
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = true
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()   -- was = true
res = mod.spawnParty("host-guid", 5, 2, true)
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end   -- reload
fireTimers()   -- ensure re-reads: was = false now
check("reload mid-disengage -> no despawn, registries cleared",
      #callsNamed("SetOnStage") == 0 and mod._nemActive() == 0
      and mod._nemDisState().polling == true)

-- 33. after the disengage despawn the one-party gate is open again: a new
-- ambush can spawn once the XP gate and the load grace allow
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = true
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
res = mod.spawnParty("host-guid", 5, 2, true)   -- 2 active
IN_COMBAT = false
fireTimers()   -- disengage despawn
check("party cleared by the disengage", mod._nemActive() == 0)
MONOTONIC_MS = 1061000   -- past the 60 s load grace
XP_CUR = 50              -- 50% -> first XP gate open
local before = #SPAWNED
fireTimers()
check("trigger gate open again -> new ambush spawned",
      #SPAWNED == before + 1, tostring(#SPAWNED) .. " vs " .. tostring(before))

-- 34. per-level trigger state persists in the ledger: save+load restores
-- (never re-rolls or refunds); a level-up rolls a fresh budget
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic ambush spawns (WildFindSpot "ok")
check("ambush spawned for persistence setup", #SPAWNED == 1, tostring(#SPAWNED))
local amb = mod._nemAmbush()
check("ambush waiting", amb ~= nil)
HOST_X, HOST_Z = amb.cx, amb.cz
fireTimers()   -- aggro -> spend + persist
local st = mod._nemTrig()
check("aggro spent the budget", st.spent == 1 and st.ambushUsed == true)
check("trigger ledger written",
      #LEDGER_STORE.ChaosNemesisTrigger == 1
      and LEDGER_STORE.ChaosNemesisTrigger[1]:find("5|", 1, true) == 1,
      LEDGER_STORE.ChaosNemesisTrigger[1])
local keptBudget = st.budget
-- simulate save+load: a fresh module, but the ledger store survives
local kept = LEDGER_STORE
mod = fresh()
LEDGER_STORE = kept
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()
st = mod._nemTrig()
check("reload restores spent/flags (no re-roll, no refund)",
      st.spent == 1 and st.ambushUsed == true and st.budget == keptBudget,
      tostring(st.spent) .. "/" .. tostring(st.budget))
check("reload: ambush channel stays used (gate closed)",
      #SPAWNED == 0, tostring(#SPAWNED))
-- level up -> fresh budget for the new level
LEVEL_NOW = 6
fireTimers()
st = mod._nemTrig()
check("level-up rolls a fresh budget", st.level == 6 and st.spent == 0
      and st.ambushUsed == false and st.budget >= 1 and st.budget <= 2)
check("level-up ledger line rewritten",
      LEDGER_STORE.ChaosNemesisTrigger[1]:find("6|", 1, true) == 1,
      LEDGER_STORE.ChaosNemesisTrigger[1])

-- 35. TTL sweeper: a party left out of combat is cleared after the TTL;
-- an active player fight is never swept
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()   -- poll starts
res = mod.spawnParty("host-guid", 5, 2, true)   -- force party, anchor = now
check("party active", mod._nemActive() == 2)
MONOTONIC_MS = MONOTONIC_MS + 21 * 60 * 1000   -- 21 min > 20 min TTL
fireTimers()
check("TTL swept the out-of-combat party",
      #callsNamed("SetOnStage") == 2 and mod._nemActive() == 0,
      tostring(#callsNamed("SetOnStage")) .. "/" .. tostring(mod._nemActive()))
-- active fight: TTL must not sweep
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = true
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
res = mod.spawnParty("host-guid", 5, 2, true)
MONOTONIC_MS = MONOTONIC_MS + 21 * 60 * 1000
fireTimers()
check("player in combat -> TTL does not sweep",
      #callsNamed("SetOnStage") == 0 and mod._nemActive() == 2)

-- 36. spending semantics: automatic ambush spends ON AGGRO; forced never;
-- an unengaged party swept by the TTL leaves the budget intact -> retry
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic ambush spawns
check("automatic ambush waiting", mod._nemAmbush() ~= nil)
check("no spend at spawn", mod._nemTrig().spent == 0)
local amb = mod._nemAmbush()
HOST_X, HOST_Z = amb.cx, amb.cz
fireTimers()   -- aggro
check("aggro spends once", mod._nemTrig().spent == 1
      and mod._nemTrig().ambushUsed == true)
-- forced ambush: aggro must not spend
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "ambush")
check("forced ambush waiting", mod._nemAmbush() ~= nil
      and mod._nemAmbush().forced == true)
local amb2 = mod._nemAmbush()
HOST_X, HOST_Z = amb2.cx, amb2.cz
fireTimers()
check("forced aggro does not spend", mod._nemTrig().spent == 0
      and mod._nemTrig().ambushUsed == false)
-- unengaged automatic ambush swept by TTL -> budget intact -> retry possible
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic ambush spawns, unengaged
check("unengaged ambush waiting", mod._nemAmbush() ~= nil
      and mod._nemTrig().spent == 0)
XP_CUR = 0     -- close the XP gate so no instant retry during the sweep
MONOTONIC_MS = MONOTONIC_MS + 21 * 60 * 1000
fireTimers()   -- TTL sweep; heartbeat stays XP-blocked
check("TTL cleared the waiting ambush", mod._nemAmbush() == nil
      and mod._nemActive() == 0)
check("unengaged sweep did NOT spend", mod._nemTrig().spent == 0)
XP_CUR = 50    -- reopen the XP gate
fireTimers()
check("retry ambush spawned after the sweep (budget intact)", #SPAWNED == 2,
      tostring(#SPAWNED))

-- 37. ambush centre comes from WildFindSpot (pathable gate); failure modes
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- WildFindSpot "ok" -> corrected centre host+(33,12)
local amb = mod._nemAmbush()
check("ambush centre from WildFindSpot",
      amb ~= nil and amb.cx == 133 and amb.cz == 212,
      amb and (amb.cx .. "," .. amb.cz) or "nil")
-- no spot found, automatic -> skip the heartbeat entirely
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
WILD_SPOT_MODE = "none"
fireTimers()
check("no pathable spot -> automatic ambush skipped", #SPAWNED == 0
      and mod._nemAmbush() == nil, tostring(#SPAWNED))
check("skipped ambush did not spend", mod._nemTrig().spent == 0)
-- no spot found, forced -> raw-bearing candidate; the default validator accepts it
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "ambush")
check("forced ambush raw-bearing fallback spawns", #SPAWNED == 1
      and mod._nemAmbush() ~= nil, tostring(#SPAWNED))
-- gate unavailable entirely -> raw bearing fallback also spawns
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
WILD_SPOT_MODE = "ok"
local savedSpot = WildFindSpot
WildFindSpot = nil
fireTimers()
check("WildFindSpot absent -> raw-bearing fallback spawns", #SPAWNED == 1,
      tostring(#SPAWNED))
WildFindSpot = savedSpot

-- 38. reset clears the trigger ledger too (fresh budget for test saves)
mod = fresh()
PLAYERS = { "host-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- budget rolled + ledger written
check("ledger written before reset", #LEDGER_STORE.ChaosNemesisTrigger == 1)
COMMANDS.chaos_nemesis("chaos_nemesis", "reset")
check("reset cleared the trigger ledger",
      #LEDGER_STORE.ChaosNemesisTrigger == 0,
      tostring(#LEDGER_STORE.ChaosNemesisTrigger))
check("reset reset the trig state", mod._nemTrig().level == 0
      and mod._nemTrig().spent == 0)

-- 39. obs #018-9 engaged-by-others: a waiting party with any member in
-- combat (engine- or player-provoked) counts as ENGAGED - spends (automatic
-- only), clears the waiting state, and the disengage despawn applies on flee
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic ambush spawns, waiting
check("ambush waiting", mod._nemAmbush() ~= nil)
check("no spend while waiting", mod._nemTrig().spent == 0)
local amb = mod._nemAmbush()
local member = amb.members[1]
COMBAT_GUIDS[member] = true   -- engine/player provoked the member into combat
fireTimers()   -- heartbeat: member in combat -> engaged-by-others
check("engaged-by-others clears the waiting state", mod._nemAmbush() == nil)
check("engaged-by-others spends the budget (automatic)",
      mod._nemTrig().spent == 1 and mod._nemTrig().ambushUsed == true,
      tostring(mod._nemTrig().spent))
check("party still active (no player transition yet)", mod._nemActive() == 1)
-- the player fights and flees: the true->false transition now despawns
IN_COMBAT = true
fireTimers()
IN_COMBAT = false
fireTimers()
check("flee after engagement -> living members despawn",
      #callsNamed("SetOnStage") == 1 and mod._nemActive() == 0,
      tostring(#callsNamed("SetOnStage")))
-- forced ambush: engagement clears the waiting state but never spends
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
fireTimers()
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "ambush")
local amb2 = mod._nemAmbush()
check("forced ambush waiting", amb2 ~= nil and amb2.forced == true)
COMBAT_GUIDS[amb2.members[1]] = true
fireTimers()
check("forced: waiting state cleared by engagement", mod._nemAmbush() == nil)
check("forced: engaged-by-others does NOT spend", mod._nemTrig().spent == 0
      and mod._nemTrig().ambushUsed == false)

-- 40. obs #018-18: player-provoked engagement must aggro the whole party,
-- not only the member the engine retaliated against.
mod = fresh()
PLAYERS = { "host-guid", "companion-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic two-member ambush spawns, waiting
local amb = mod._nemAmbush()
check("two-player ambush has two members", amb ~= nil and #amb.members == 2,
      amb and tostring(#amb.members) or "nil")
COMBAT_GUIDS[amb.members[1]] = true   -- only this member is engine-provoked
IN_COMBAT = true                       -- the player is in that combat
fireTimers()
local hostile = callsNamed("SetHostileAndEnterCombat")
local aggroed = {}
for _, c in ipairs(hostile) do aggroed[c.args[3]] = true end
check("player-provoked engagement aggros every living member",
      #hostile == 2 and aggroed[amb.members[1]] and aggroed[amb.members[2]],
      tostring(#hostile))
check("player-provoked engagement still spends once",
      mod._nemTrig().spent == 1 and mod._nemTrig().ambushUsed == true)

-- 41. an unrelated nemesis/wild brawl must not turn the waiting party onto
-- the player: the host is out of combat, so only the engagement bookkeeping
-- runs and the existing other-group fight is left alone.
mod = fresh()
PLAYERS = { "host-guid" }
IN_COMBAT = false
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic two-member ambush spawns, waiting
local amb3 = mod._nemAmbush()
COMBAT_GUIDS[amb3.members[1]] = true   -- member fighting another NPC group
fireTimers()
check("unrelated group fight does not force player aggro",
      #callsNamed("SetHostileAndEnterCombat") == 0,
      tostring(#callsNamed("SetHostileAndEnterCombat")))
check("unrelated group fight still spends the automatic ambush once",
      mod._nemTrig().spent == 1 and mod._nemTrig().ambushUsed == true)

-- 42. probe join is an explicit console-only alternative; the read-only probe
-- must not change combat, and the join route must address every active member.
mod = fresh()
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic two-member ambush spawns, waiting
local amb4 = mod._nemAmbush()
check("join probe has two active members", amb4 ~= nil and #amb4.members == 2)
local beforeJoin = #callsNamed("EnterCombat")
COMMANDS.chaos_nemesis("chaos_nemesis", "probe")
check("read-only probe does not force joins", #callsNamed("EnterCombat") == beforeJoin)
COMMANDS.chaos_nemesis("chaos_nemesis", "probe", "join")
local joins = callsNamed("EnterCombat")
local canJoins = canJoinEnables()
check("join probe addresses every active member",
      #joins == 2 and #canJoins == 2, tostring(#joins) .. "/" .. tostring(#canJoins))
local joined, targetsHost = {}, true
for _, c in ipairs(joins) do
    joined[c.args[1]] = true
    if c.args[2] ~= "host-guid" then targetsHost = false end
end
check("join probe targets the host for every member",
      joined[amb4.members[1]] and joined[amb4.members[2]] and targetsHost)
check("join probe leaves the automatic waiting state intact", mod._nemAmbush() ~= nil)

-- 43. the vanilla shared-group route is a separate console-only probe. It must
-- address every active member and leave the automatic waiting state untouched.
mod = fresh()
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()
local amb5 = mod._nemAmbush()
check("group probe has two active members", amb5 ~= nil and #amb5.members == 2)
local beforeGroup = #callsNamed("SetCombatGroupAndEnterCombat")
COMMANDS.chaos_nemesis("chaos_nemesis", "probe")
check("read-only probe does not force group joins",
      #callsNamed("SetCombatGroupAndEnterCombat") == beforeGroup)
COMMANDS.chaos_nemesis("chaos_nemesis", "probe", "group")
local groupJoins = callsNamed("SetCombatGroupAndEnterCombat")
check("group probe addresses every active member",
      #groupJoins == 2, tostring(#groupJoins))
local grouped, groupTargetsHost = {}, true
for _, c in ipairs(groupJoins) do
    grouped[c.args[1]] = true
    if c.args[2] ~= "CHAOS_NEMESIS_PROBE" or c.args[3] ~= "host-guid" then
        groupTargetsHost = false
    end
end
check("group probe uses the shared group and host target",
      grouped[amb5.members[1]] and grouped[amb5.members[2]] and groupTargetsHost)
check("group probe leaves the automatic waiting state intact", mod._nemAmbush() ~= nil)

-- 44. the regular probe also dumps the authoritative raw arity-2 combat rows;
-- this is read-only and must not be confused with the player-party enumeration.
mod = fresh()
PLAYERS = { "host-guid" }
COMBAT_DB_ROWS = {
    { Character = "host-guid", CombatGuid = "combat-1" },
    { Character = "mob-1", CombatGuid = "combat-1" },
}
local beforeDbJoins = #callsNamed("EnterCombat")
local dbRows = mod._nemCombatDbProbe()
check("raw combat DB probe reads every row", dbRows == 2, tostring(dbRows))
check("raw combat DB probe issues one read", COMBAT_DB_CALLS == 1, tostring(COMBAT_DB_CALLS))
check("raw combat DB probe does not force joins",
      #callsNamed("EnterCombat") == beforeDbJoins)
COMMANDS.chaos_nemesis("chaos_nemesis", "probe")
check("regular probe includes the raw combat DB read", COMBAT_DB_CALLS == 2,
      tostring(COMBAT_DB_CALLS))

-- 45. per-member placement: a rejected jitter uses the safe base, an invalid
-- automatic centre skips, and a forced invalid centre falls back to the host.
mod = fresh()
PLAYERS = { "host-guid" }
VALIDATE_MODE = "reject-first"
local placed, placeX, placeY, placeZ = mod.spawnParty("host-guid", 5, 1, true)
local placeCalls = callsNamed("AppearAtPosition")
check("rejected jitter still spawns one member", #placed == 1, tostring(#placed))
check("rejected jitter uses the host/centre fallback",
      #placeCalls == 1 and placeCalls[1].args[2] == HOST_X
      and placeCalls[1].args[3] == HOST_Y and placeCalls[1].args[4] == HOST_Z,
      #placeCalls > 0 and tostring(placeCalls[1].args[2]) or "no call")

mod = fresh()
PLAYERS = { "host-guid" }
VALIDATE_MODE = "reject-all"
local beforeRejected = #SPAWNED
local skipped = mod.spawnParty("host-guid", 5, 1, false, 1000, 5, 1000)
check("automatic invalid centre skips without spawning",
      #skipped == 0 and #SPAWNED == beforeRejected,
      tostring(#skipped) .. "/" .. tostring(#SPAWNED))

mod = fresh()
PLAYERS = { "host-guid" }
WILD_SPOT_MODE = "none"
VALIDATE_MODE = "reject-all"
COMMANDS.chaos_nemesis("chaos_nemesis", "trigger", "ambush")
local fallbackAmbush = mod._nemAmbush()
check("forced invalid centre still spawns for testing",
      fallbackAmbush ~= nil and #fallbackAmbush.members == 1)
check("forced ambush tracks the actual host fallback centre",
      fallbackAmbush ~= nil and fallbackAmbush.cx == HOST_X
      and fallbackAmbush.cz == HOST_Z,
      fallbackAmbush and (tostring(fallbackAmbush.cx) .. "," .. tostring(fallbackAmbush.cz)) or "nil")

-- 46. 018-24: automatic aggro must explicitly enable and request a join for
-- a member outside combat. An already-engaged member keeps its existing fight;
-- the pre-existing hostile-order calls still cover the whole party.
mod = fresh()
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic two-member ambush spawns, waiting
local amb6 = mod._nemAmbush()
COMBAT_GUIDS[amb6.members[1]] = true   -- only this member is already engaged
IN_COMBAT = true                       -- the player is in that combat
fireTimers()
local automaticCanJoins = canJoinEnables()
local automaticJoins = callsNamed("EnterCombat")
check("automatic aggro enables joining for the outside member",
      #automaticCanJoins == 1 and automaticCanJoins[1].args[1] == amb6.members[2],
      tostring(#automaticCanJoins))
check("automatic aggro explicitly enters the host combat for the outside member",
      #automaticJoins == 1 and automaticJoins[1].args[1] == amb6.members[2]
      and automaticJoins[1].args[2] == "host-guid",
      tostring(#automaticJoins))
check("automatic aggro preserves the existing hostile orders",
      #callsNamed("SetHostileAndEnterCombat") == 2,
      tostring(#callsNamed("SetHostileAndEnterCombat")))

-- 47. the read-only nemesis snapshot is the exact collection used by the sweep:
-- active + waiting ambush + armed flee, with no state mutation until the sweep itself.
mod = fresh()
mod._setNemesisState(
    { ["active-guid"] = "Active" },
    { members = { "waiting-guid" } },
    { ["flee-guid"] = {} })
local function guidSet(list)
    local out = {}
    for _, guid in ipairs(list) do out[guid] = true end
    return out
end
local expectedNem = guidSet({ "active-guid", "waiting-guid", "flee-guid" })
local snapshotNem = NemesisGuidsSnapshot()
local snapshotSet = guidSet(snapshotNem)
local sameNem = true
for guid in pairs(expectedNem) do if not snapshotSet[guid] then sameNem = false end end
check("nemesis snapshot collects all three registries", #snapshotNem == 3 and sameNem,
      table.concat(snapshotNem, ","))
check("nemesis snapshot does not mutate state", mod._nemActive() == 1
      and mod._fleeArmed() == 1 and mod._nemAmbush() ~= nil)
local sweptNem = NemesisSweepReset()
local sweptSet = guidSet(sweptNem)
sameNem = true
for guid in pairs(expectedNem) do if not sweptSet[guid] then sameNem = false end end
check("nemesis sweep uses the same collection", #sweptNem == 3 and sameNem,
      table.concat(sweptNem, ","))
check("nemesis sweep still clears state", mod._nemActive() == 0
      and mod._fleeArmed() == 0 and mod._nemAmbush() == nil)

-- 48. ambush state (owner 2026-12-30): waiting ambushers carry AMBUSHING +
-- INVISIBLE + CanJoinCombat 0 (vanilla _Global_Ambush.txt idiom); a passive
-- Perception roll inside the detect band reveals on success (INVISIBLE off,
-- AMBUSHING kept); launch drops both. RollResult arity 6, ResultType 1 = success.
mod = fresh()
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()   -- automatic two-member ambush spawns, waiting
local amb8 = mod._nemAmbush()
check("ambush-state setup: two members waiting", amb8 ~= nil and #amb8.members == 2)

local function statusCalls(nm, status)
    local out = {}
    for _, c in ipairs(callsNamed(nm)) do
        if c.args[2] == status then out[#out + 1] = c end
    end
    return out
end
check("spawn hide applies AMBUSHING to every member",
      #statusCalls("ApplyStatus", "AMBUSHING") == 2,
      tostring(#statusCalls("ApplyStatus", "AMBUSHING")))
check("spawn hide applies INVISIBLE to every member",
      #statusCalls("ApplyStatus", "INVISIBLE") == 2,
      tostring(#statusCalls("ApplyStatus", "INVISIBLE")))
local hideCanJoins = 0
for _, c in ipairs(callsNamed("SetCanJoinCombat")) do
    if c.args[2] == 0 then hideCanJoins = hideCanJoins + 1 end
end
check("spawn hide disables joining for every member", hideCanJoins == 2,
      tostring(hideCanJoins))

-- detect band: 15 m from the centre is inside NEM_DETECT_RANGE (20) but
-- outside NEM_AGGRO_RANGE (12) - the roll must be requested, no aggro yet
HOST_X, HOST_Z = amb8.cx - 15, amb8.cz
fireTimers()
local rolls = callsNamed("RequestPassiveRoll")
check("detect band requests one passive Perception roll", #rolls == 1
      and rolls[1].args[3] == "SkillCheck" and rolls[1].args[4] == "Perception"
      and rolls[1].args[7] == mod._nemDetectEvent(),
      tostring(#rolls))
check("detect roll does not aggro", #callsNamed("SetHostileAndEnterCombat") == 0
      and mod._nemAmbush() ~= nil)
check("detect band entry latched", mod._nemAmbush().inDetect == true)

-- failed roll: stays hidden, nothing removed
LISTENERS.RollResult(mod._nemDetectEvent(), "host-guid", "host-guid", 0, 0, 0)
check("failed detect roll keeps the ambush hidden",
      mod._nemAmbush().revealed == false and #callsNamed("RemoveStatus") == 0)

-- leaving the band re-arms the roll (vanilla trigger re-entry idiom)
HOST_X, HOST_Z = amb8.cx - 40, amb8.cz
fireTimers()
check("leaving the detect band re-arms", mod._nemAmbush().inDetect == false)
HOST_X, HOST_Z = amb8.cx - 15, amb8.cz
fireTimers()
check("re-entry requests a fresh roll", #callsNamed("RequestPassiveRoll") == 2,
      tostring(#callsNamed("RequestPassiveRoll")))

-- successful roll: INVISIBLE off, AMBUSHING kept, still waiting
LISTENERS.RollResult(mod._nemDetectEvent(), "host-guid", "host-guid", 1, 0, 0)
check("successful detect roll reveals (INVISIBLE off)",
      #statusCalls("RemoveStatus", "INVISIBLE") == 2,
      tostring(#statusCalls("RemoveStatus", "INVISIBLE")))
check("reveal keeps AMBUSHING (still waiting)",
      #statusCalls("RemoveStatus", "AMBUSHING") == 0 and mod._nemAmbush() ~= nil
      and mod._nemAmbush().revealed == true)
check("reveal does not aggro", #callsNamed("SetHostileAndEnterCombat") == 0)

-- launch at the centre drops both statuses and aggros
HOST_X, HOST_Z = amb8.cx, amb8.cz
fireTimers()
check("launch drops AMBUSHING from every member",
      #statusCalls("RemoveStatus", "AMBUSHING") == 2,
      tostring(#statusCalls("RemoveStatus", "AMBUSHING")))
check("launch aggros and clears the waiting state",
      #callsNamed("SetHostileAndEnterCombat") == 2 and mod._nemAmbush() == nil
      and mod._nemTrig().spent == 1)

-- 49. party tiers (owner 2026-12-30): TuneNemesisTier() 1 = Easy, 2 = Normal (default,
-- absent knob), 3 = Hard. Easy: bump -2, budget rand(0,1) + pity counter, BOTH
-- out-of-combat variants disabled. Hard: bump +2, otherwise Normal. The shared location
-- gate (ChaosLocationGate) refuses both channel slots when it says no.
TuneNemesisTier = nil   -- default: Normal
mod = fresh()
check("default tier is Normal (sweet spot)", mod._nemTier() == 2
      and mod._nemTierSpec().bump == nil and mod._nemTierSpec().ambush == true
      and mod._nemTierSpec().budget[1] == 1 and mod._nemTierSpec().budget[2] == 2)

TuneNemesisTier = function() return 1 end   -- Easy
mod = fresh()
local easySpec = mod._nemTierSpec()
check("Easy spec: bump -2, budget 0-1, exploration off, pity on", mod._nemTier() == 1
      and easySpec.bump == -2 and easySpec.budget[1] == 0 and easySpec.budget[2] == 1
      and easySpec.ambush == false and easySpec.pity == true)
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
LEVEL_NOW = 5
FORCE_CHANNEL_ROLL = 21   -- would be visible on Normal; Easy must refuse before rolling
fireTimers()   -- upkeep rolls the level-5 Easy budget; exploration gate refuses
check("Easy: visible out-of-combat variant disabled (no spawn at 50% XP)", #SPAWNED == 0
      and mod._nemAmbush() == nil and CHANNEL_ROLL_RANGE == nil, tostring(#SPAWNED))
local b5 = mod._nemTrig().budget
check("Easy budget rolls 0-1", b5 == 0 or b5 == 1, tostring(b5))
LEVEL_NOW = 6
fireTimers()   -- level 5 passed with spent 0 -> pity owed; level 6 budget forced up
check("pity counter increments on a zero-spawn level", mod._pityOwed() >= 1,
      tostring(mod._pityOwed()))
check("pity forces the next Easy budget to >= 1", mod._nemTrig().budget >= 1,
      tostring(mod._nemTrig().budget))
LEVEL_NOW = 7
fireTimers()
check("pity keeps stacking while unspawned", mod._pityOwed() >= 2
      and mod._nemTrig().budget >= 1,
      tostring(mod._pityOwed()) .. "/" .. tostring(mod._nemTrig().budget))
check("pity debt persisted to its own ledger", LEDGER_STORE.ChaosNemesisPity ~= nil
      and tonumber(LEDGER_STORE.ChaosNemesisPity[1]) == mod._pityOwed(),
      tostring(LEDGER_STORE.ChaosNemesisPity and LEDGER_STORE.ChaosNemesisPity[1]))
-- a real spawn pays the debt: force a crash spawn on Easy (host in combat)
IN_COMBAT = true
LISTENERS.CombatStarted("combat-easy")
check("Easy crash channel still spawns (exploration off, crash on)", #SPAWNED >= 1,
      tostring(#SPAWNED))
check("a real spawn pays the pity debt", mod._pityOwed() == 0, tostring(mod._pityOwed()))
IN_COMBAT = false

TuneNemesisTier = function() return 3 end   -- Hard
mod = fresh()
local hardSpec = mod._nemTierSpec()
check("Hard spec: bump +2, budget 1-2, ambush on, no pity", mod._nemTier() == 3
      and hardSpec.bump == 2 and hardSpec.budget[1] == 1 and hardSpec.budget[2] == 2
      and hardSpec.ambush == true and hardSpec.pity == false)
TuneNemesisTier = nil

-- location gate: the shared pipeline refuses both channels when it says no
ChaosLocationGate = function(host, lvl) return false, "safe haven (region TEST)", "TEST", "" end
mod = fresh()
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
fireTimers()
check("location gate refusal blocks the ambush channel", #SPAWNED == 0
      and mod._nemAmbush() == nil, tostring(#SPAWNED))
IN_COMBAT = true
LISTENERS.CombatStarted("combat-loc")
check("location gate refusal blocks the crash channel too", #SPAWNED == 0,
      tostring(#SPAWNED))
IN_COMBAT = false
ChaosLocationGate = nil

-- 50. v4.8.1 OFF tier (owner 2026-12-30): knob position 4 makes the team fully inert -
-- no automatic triggers, no console force spawns, no budget rolls and NO pity accrual
-- while off; a waiting (unengaged) ambush is cancelled on the next heartbeat without
-- spending budget; re-enabling at a new level rolls fresh with no pity debt from the
-- disabled levels, and re-enabling on the SAME level restores the ledger line.
TuneNemesisTier = function() return 4 end   -- Off
mod = fresh()
local offSpec = mod._nemTierSpec()
check("Off spec: name Off + off flag + benign budget", mod._nemTier() == 4
      and offSpec.name == "Off" and offSpec.off == true
      and offSpec.budget[1] == 0 and offSpec.budget[2] == 0)
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 50
LEVEL_NOW = 5
-- the console state dump must not run the upkeep while Off (it would roll a budget)
COMMANDS["chaos_nemesis"]("chaos_nemesis", "trigger")
check("Off: console trigger dump runs no upkeep", mod._nemTrig().level == 0
      and mod._nemTrig().budget == 0,
      tostring(mod._nemTrig().level) .. "/" .. tostring(mod._nemTrig().budget))
fireTimers()   -- the heartbeat refuses at the Off check, before the upkeep
check("Off: ambush heartbeat spawns nothing", #SPAWNED == 0 and mod._nemAmbush() == nil,
      tostring(#SPAWNED))
check("Off: no budget roll ran", mod._nemTrig().level == 0 and mod._nemTrig().budget == 0,
      tostring(mod._nemTrig().level) .. "/" .. tostring(mod._nemTrig().budget))
IN_COMBAT = true
LISTENERS.CombatStarted("combat-off")
check("Off: crash channel refuses too", #SPAWNED == 0, tostring(#SPAWNED))
IN_COMBAT = false
local forcedOff = mod.spawnParty("host-guid", 5, nil, true)
check("Off: console force spawn refused", #forcedOff == 0 and #SPAWNED == 0,
      tostring(#forcedOff))

-- a waiting ambush is cancelled on the next heartbeat while Off (never engaged: no spend)
mod._setNemesisState({ ["m1"] = "Alpha", ["m2"] = "Beta" },
    { members = { "m1", "m2" }, cx = 130, cy = 5, cz = 200, forced = false,
      revealed = false, inDetect = false }, {})
fireTimers()
check("Off: waiting ambush cancelled", mod._nemAmbush() == nil and mod._nemActive() == 0)
check("Off: cancelled members despawned + ambush statuses dropped",
      #callsNamed("SetOnStage") == 2 and #statusCalls("RemoveStatus", "INVISIBLE") == 2
      and #statusCalls("RemoveStatus", "AMBUSHING") == 2,
      tostring(#callsNamed("SetOnStage")))
check("Off: cancelling spends no budget", mod._nemTrig().spent == 0,
      tostring(mod._nemTrig().spent))

-- disabled levels accrue NO pity debt; re-enabling at a new level rolls fresh
TuneNemesisTier = nil   -- Normal
mod = fresh()
PLAYERS = { "host-guid", "companion-guid" }
for _, fn in ipairs(SUBSCRIBERS) do fn() end
MONOTONIC_MS = 1061000
XP_CUR = 0               -- keep the XP gate closed so only the upkeep runs
LEVEL_NOW = 5
fireTimers()             -- upkeep rolls the level-5 Normal budget; the gate refuses at XP
local b5 = mod._nemTrig().budget
check("Normal: level-5 budget rolled before going Off", mod._nemTrig().level == 5
      and b5 >= 1 and b5 <= 2, tostring(b5))
TuneNemesisTier = function() return 4 end   -- Off (read dynamically: no reload needed)
LEVEL_NOW = 6
fireTimers()
check("Off: level zeroed, no pity transition", mod._nemTrig().level == 0
      and mod._pityOwed() == 0, tostring(mod._pityOwed()))
LEVEL_NOW = 7
fireTimers()
check("Off: a second disabled level still accrues no pity", mod._pityOwed() == 0
      and mod._nemTrig().level == 0, tostring(mod._pityOwed()))
TuneNemesisTier = nil   -- re-enable at the NEW level 7
fireTimers()
check("re-enable at a new level rolls fresh without pity debt",
      mod._nemTrig().level == 7 and mod._nemTrig().budget >= 1 and mod._pityOwed() == 0,
      tostring(mod._nemTrig().level) .. "/" .. tostring(mod._nemTrig().budget)
      .. "/pity " .. tostring(mod._pityOwed()))
local b7 = mod._nemTrig().budget
-- same-level re-enable restores the ledger line (budget/spent survive the Off flip)
TuneNemesisTier = function() return 4 end
fireTimers()             -- Off zeroes the in-memory level; the ledger line for 7 survives
TuneNemesisTier = nil
fireTimers()             -- the upkeep restores level 7 from the ledger
check("same-level re-enable restores the ledger budget",
      mod._nemTrig().level == 7 and mod._nemTrig().budget == b7,
      tostring(mod._nemTrig().level) .. "/" .. tostring(mod._nemTrig().budget)
      .. " vs " .. tostring(b7))
TuneNemesisTier = nil

-- 49. crime geometry is enforced at the real nemesis spawn call site. Automatic
-- spawns refuse a confirmed unsafe centre; the explicit console route retains its
-- bypass, including the delayed final-position check.
mod = fresh()
PLAYERS = { "host-guid" }
CRIME_ALLOW, CRIME_PLACEMENT_ALLOW = false, false
local crimeBlocked = mod.spawnParty("host-guid", 5, 1, false)
check("nemesis automatic spawn refuses confirmed crime geometry",
      #crimeBlocked == 0 and #SPAWNED == 0,
      tostring(#crimeBlocked) .. "/" .. tostring(#SPAWNED))

mod = fresh()
PLAYERS = { "host-guid" }
CRIME_ALLOW, CRIME_PLACEMENT_ALLOW = false, false
local crimeForced = mod.spawnParty("host-guid", 5, 1, true)
check("nemesis forced spawn retains the explicit geometry bypass",
      #crimeForced == 1 and #SPAWNED == 1 and #DELETED == 0,
      tostring(#crimeForced) .. "/" .. tostring(#SPAWNED) .. "/" .. tostring(#DELETED))
check("nemesis forced spawn schedules no automatic placement rejection",
      fireTimerMs(2000) and #PLACEMENT_CHECKS == 0 and #DELETED == 0,
      tostring(#PLACEMENT_CHECKS) .. "/" .. tostring(#DELETED))

-- The delayed callback must clean up both the temporary actor and every nemesis
-- registry/group reference when the final position is confirmed unsafe.
mod = fresh()
PLAYERS = { "host-guid" }
CRIME_ALLOW, CRIME_PLACEMENT_ALLOW = true, false
local crimePlaced = mod.spawnParty("host-guid", 5, 1, false)
check("nemesis automatic spawn reaches final placement verification",
      #crimePlaced == 1 and mod._nemActive() == 1,
      tostring(#crimePlaced) .. "/" .. tostring(mod._nemActive()))
-- Attach the returned member table to a waiting ambush as the real ambush channel
-- does; rejection must clear both references without deleting the roster identity.
mod._setNemesisState({ ["mob-1"] = "TestName" },
    { members = crimePlaced, cx = HOST_X, cy = HOST_Y, cz = HOST_Z,
      forced = false, revealed = false, inDetect = false }, {})
check("nemesis final crime rejection fires the delayed witness",
      fireTimerMs(3000) and #PLACEMENT_CHECKS == 1,
      tostring(#PLACEMENT_CHECKS))
check("nemesis final crime rejection deletes and forgets the temporary actor",
      #DELETED == 1 and #FORGOTTEN == 1 and DELETED[1] == "mob-1"
      and FORGOTTEN[1] == "mob-1",
      tostring(#DELETED) .. "/" .. tostring(#FORGOTTEN))
check("nemesis final crime rejection removes active and returned-member state",
      mod._nemActive() == 0 and #crimePlaced == 0,
      tostring(mod._nemActive()) .. "/" .. tostring(#crimePlaced))
check("nemesis final crime rejection clears waiting ambush state",
      mod._nemAmbush() == nil and mod._getRoster() ~= nil,
      tostring(mod._nemAmbush()))
"""


def run_lua(src):
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute(STUBS)
    g = rt.globals()
    g["__SRC"] = src
    g["__EXPORT"] = EXPORT
    rt.execute(TESTS)
    msgs_raw = str(rt.eval("table.concat(FAILS, '|')") or "")
    return int(g["PASSED"]), int(g["FAILED"]), [m for m in msgs_raw.split("|") if m]


def main():
    with open(NEMESIS, encoding="utf-8") as f:
        src = f.read()
    passed, failed, fails = run_lua(src)
    for m in fails:
        print("   FAIL:", m)
    print(f"nemesis logic: {passed - failed}/{passed} checks passed")
    ok = failed == 0
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
