-- Nemesis.lua — recurring named rival party (owner spec 2026-12-18, docs/backlog.md).
-- Required AFTER Wild.lua in the bootstrap. Fully separable: own ledger (ChaosNemesis),
-- own console commands (!chaos_nemesis), no new templates or stats files.
--
-- Model (owner decisions 2026-12-18):
--  * Roster = ORDERED GROWING list in the ChaosNemesis ledger. One entry per member:
--    name|build|race|gender|role (plain strings — naming rides FlavorNameFix, which
--    SetStoryDisplayName's with a retry ladder and remembers guid->name in BOTH the
--    SpawnNames and ChaosLeaderNames ledgers, so a reload re-applies the names).
--  * Party size is read at SPAWN time = #DB_Players (players only, pets excluded —
--    the same counter v3.114 partyInCombat uses). Never stored: the party changes
--    as companions join/leave, so the size is always current.
--  * Size table (owner): party 1..10 -> (low,high) nemesis member count; >10 clamps
--    to row 10 (owner: anyone past 10 lives with it).
--  * Spawn takes the FIRST N roster members; while #roster < N, APPEND new members
--    (fresh name/build/race/gender) and persist at once — core members keep their
--    identity when the team later grows, recruits join at the end. The roster only
--    grows, capped at NEM_MAX_ROSTER (12, the size table's highest roll).
--  * Templates are picked at spawn time from CHAOS_TEAMS[build][*] filtered to the
--    member's race_gender, at the level closest to teamLevelFor(hostLevel) — the
--    pre-minted ladder replaces runtime leveling (SetLevel crash landmine).
--  * Tutorial gate: no spawns on ^TUT_ levels (v3.76 pattern, same as Chaos/Wild).
--    The !chaos_nemesis force console command deliberately BYPASSES it (test route
--    for trying the roster/spawn in a fresh tutorial save); automatic channels
--    (phase 2+) must never bypass it.
--  * Every spawn is markSpawned + tagAsOurs (CHAOS_Spawn): the reinforcement patrol
--    guard then suppresses ordinary waves in nemesis fights (owner 2026-12-18:
--    nemesis fights are already at party parity and run long — no extra wave, not
--    even the big escalation one, may stack on top).
--  * MVP has NO auto-trigger: !chaos_nemesis force spawns on demand. The per-level
--    budget + XP-paced channels (ambush heartbeat / round-1 crash) come in phase 2,
--    once the probe below has found a readable current-XP query.

local NEM_LEDGER = "ChaosNemesis"
local NEM_MAX_ROSTER = 12        -- hard cap; the size table's highest roll is 12
local NEM_CORE_SIZE = 4          -- first generation fills a full core team
local NEM_LEDGER_BYTES = 8 * 1024
local NEM_LEDGER_COUNT = 64      -- safety cap only; the roster itself never exceeds 12

-- owner size table: party size -> {low, high} nemesis members; >10 clamps to row 10
local NEM_SIZE_RANGE = {
    [1] = { 1, 1 }, [2] = { 2, 2 }, [3] = { 2, 4 }, [4] = { 3, 5 }, [5] = { 4, 7 },
    [6] = { 5, 8 }, [7] = { 6, 9 }, [8] = { 6, 10 }, [9] = { 7, 11 }, [10] = { 8, 12 },
}

-- core team slot order = teamSlots(4); appended members beyond the core roll a fill
local CORE_SLOTS = { "tank", "melee_dps", "ranged", "healer" }

local function rand(lo, hi) return math.random(lo, hi) end

-- pure: clamped (low, high) for a party size (nil/0/negative -> row 1)
local function sizeRangeFor(partySize)
    local n = tonumber(partySize) or 1
    n = math.max(1, math.min(10, n))
    local range = NEM_SIZE_RANGE[n]
    return range[1], range[2]
end

-- pure: parse one ledger entry -> member table (nil when malformed)
local function parseEntry(line)
    local name, build, race, gender, role =
        tostring(line):match("^([^|]+)|([^|]+)|([^|]+)|([^|]+)|([^|]+)$")
    if not name then return nil end
    return { name = name, build = build, race = race, gender = gender, role = role }
end

local function entryLine(m)
    return table.concat({ m.name, m.build, m.race, m.gender, m.role }, "|")
end

-- roster cache: nil = not loaded this session. SessionLoaded resets it (a load can
-- be a different save with a different roster). Plain Lua table — safe to test.
local roster = nil

local function loadRoster()
    if roster then return roster end
    roster = {}
    if not LedgerRead then return roster end
    -- LedgerRead returns (ok, entries): pcall adds its own ok FIRST, so three
    -- locals are needed (the same shape Wild.lua's adoptPersistedGroups uses)
    local ok, okRead, lines = pcall(LedgerRead, NEM_LEDGER)
    if not ok or not okRead or type(lines) ~= "table" then
        log("nemesis: roster ledger unreadable - starting empty (",
            ok and tostring(okRead) or tostring(lines), ")")
        return roster
    end
    for _, line in ipairs(lines) do
        local m = parseEntry(line)
        if m then roster[#roster + 1] = m end
    end
    log("nemesis: roster loaded -", #roster, "member(s)")
    return roster
end

local function saveRoster()
    if not LedgerWrite then return end
    local lines = {}
    for _, m in ipairs(roster or {}) do lines[#lines + 1] = entryLine(m) end
    LedgerWrite(NEM_LEDGER, lines, NEM_LEDGER_COUNT, NEM_LEDGER_BYTES)
end

local function rosterHasName(name)
    for _, m in ipairs(roster or {}) do
        if m.name == name then return true end
    end
    return false
end

local function freshName()
    for _ = 1, 10 do
        local nm = VillainName and VillainName() or "Nameless"
        if not rosterHasName(nm) then return nm end
    end
    return "Nameless " .. tostring(#roster + 1)   -- pool collision fallback
end

-- one new member: build by roster slot (core slots first, then random fill), gated
-- by BUILD_MIN at the CURRENT host level via pickBuild; race/gender rolled from the
-- donor races so the CHAOST ladder always has a template for the member.
local function newMember(base)
    local idx = #roster + 1
    local slot = idx <= #CORE_SLOTS and CORE_SLOTS[idx]
                 or TEAM_FILL[rand(1, #TEAM_FILL)]
    local build = pickBuild and pickBuild(slot, base) or nil
    if not build then build = "fighter_brute" end   -- always present from L1
    local races = donorRaces and donorRaces() or {}
    local race = #races > 0 and races[rand(1, #races)] or "human"
    local gender = rand(1, 2) == 1 and "m" or "f"
    local m = { name = freshName(), build = build, race = race,
                gender = gender, role = slot }
    roster[#roster + 1] = m
    return m
end

-- grow the roster to at least `desired` members (never shrink, never exceed the cap);
-- the FIRST generation also fills the core team so identity exists from the start.
local function ensureRoster(desired, base)
    loadRoster()
    local target = tonumber(desired) or 0
    if #roster == 0 and target < NEM_CORE_SIZE then target = NEM_CORE_SIZE end
    local grew = false
    while #roster < target and #roster < NEM_MAX_ROSTER do
        newMember(base)
        grew = true
    end
    if grew then
        saveRoster()
        log("nemesis: roster grown to", #roster, "member(s)")
    end
    return roster
end

-- pick the member's template: CHAOS_TEAMS[build][*] filtered to race_gender, at the
-- level CLOSEST to the party-level pick (ties go lower — never over-level a small
-- party). Builds whose ladder starts higher (paladin/monk L5+) resolve to their
-- lowest available rung instead of vanishing from the roster.
local function entryForMember(m, base)
    local byLevel = CHAOS_TEAMS and CHAOS_TEAMS[m.build]
    if not byLevel then return nil end
    local desired = teamLevelFor and teamLevelFor(base) or base
    local bestLvl, bestId = nil, nil
    for lvl = 1, 12 do
        local list = byLevel[lvl]
        if list then
            for _, id in ipairs(list) do
                if id:find("_" .. m.race .. "_" .. m.gender .. "_", 1, true) then
                    local dNew = math.abs(lvl - desired)
                    local dBest = bestLvl and math.abs(bestLvl - desired) or 999
                    if not bestLvl or dNew < dBest or (dNew == dBest and lvl < bestLvl) then
                        bestLvl, bestId = lvl, id
                    end
                end
            end
        end
    end
    if not bestId then return nil end
    return { id = bestId, fixedLevel = bestLvl, build = m.build,
             wp = (BUILD_WP and BUILD_WP[m.build]) or "table",
             prof = (BUILD_PROFS and BUILD_PROFS[m.build]) or "",
             role = m.role, nm = m.name }
end

local currentLevel = ""   -- v3.76 tutorial gate pattern (LevelLoaded, as in Chaos.lua)
local NEM_ACTIVE = {}     -- guid -> name, spawns of this session (status readout)

local function tutorialBlocked()
    if currentLevel:find("^TUT_") then
        log("nemesis: tutorial level", currentLevel, "- spawn DISABLED")
        return true
    end
    return false
end

-- players only, pets excluded (DB_Players never contains summons)
local function partySizeNow()
    return #factGuids("DB_Players", 1)
end

local function hostLevel(host)
    if not host or host == "" then return 1 end
    local ok, lvl = pcall(Osi.GetLevel, host)
    return (ok and tonumber(lvl)) or 1
end

-- spawn `count` nemesis members (default: rolled from the owner size table for the
-- CURRENT party size) around the host. Force-spawn shape: anchored CreateAtObject
-- (the proven route in cramped interiors) + AppearAtPosition with a small jitter.
-- `force` = the console test route: it deliberately bypasses the tutorial gate.
-- Returns the spawned guids.
local function spawnParty(host, base, count, force)
    if not force and tutorialBlocked() then return {} end
    if force and currentLevel:find("^TUT_") then
        log("nemesis: FORCE spawn on tutorial level", currentLevel,
            "- gate bypassed by console command")
    end
    if not host or host == "" then
        log("nemesis: no host - spawn skipped")
        return {}
    end
    if count == nil then
        local lo, hi = sizeRangeFor(partySizeNow())
        count = rand(lo, hi)
        log("nemesis: party size", partySizeNow(), "-> size range", lo .. "-" .. hi,
            "-> rolled", count)
    end
    ensureRoster(count, base)
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then
        log("nemesis: GetPosition failed - spawn skipped")
        return {}
    end
    local spawned = {}
    for i = 1, math.min(count, #roster) do
        local m = roster[i]
        local entry = entryForMember(m, base)
        if not entry then
            log("nemesis: no template for", m.name, "(", m.build, m.race, m.gender,
                ") - member skipped")
        else
            local okC, mob = pcall(Osi.CreateAtObject, entry.id, host, 1, 0, "", 1)
            if not okC or not mob or mob == "" then
                log("nemesis: CreateAtObject failed for", entry.id, "-",
                    okC and "empty guid" or tostring(mob))
            else
                local jx, jz = rand(-40, 40) / 10, rand(-40, 40) / 10   -- +-4m
                pcall(Osi.AppearAtPosition, mob, px + jx, py, pz + jz, 0, "", "", 0)
                FlavorNameFix(mob, m.name)   -- retry-ladder name + both name ledgers
                markSpawned(mob)
                tagAsOurs(mob)               -- CHAOS_Spawn: patrol guard suppresses waves
                applyHonourBoost(mob)
                if EquipMob then pcall(EquipMob, mob, base, entry) end
                NEM_ACTIVE[mob] = m.name
                spawned[#spawned + 1] = mob
                log("nemesis: spawned", i .. "/" .. count, m.name, "(", m.build, " ",
                    m.race, "_", m.gender, ") ->", entry.id, "@", mob)
            end
        end
    end
    log("nemesis: party spawned -", #spawned, "of", count, "requested")
    return spawned
end

local function nemesisStatus()
    loadRoster()
    local alive, dead = 0, 0
    for guid in pairs(NEM_ACTIVE) do
        local okD, d = pcall(Osi.IsDead, guid)
        if okD and (d == 1 or d == true) then dead = dead + 1 else alive = alive + 1 end
    end
    log("nemesis: backend", LedgerBackend and LedgerBackend() or "?",
        "| roster", #roster, "/" .. NEM_MAX_ROSTER,
        "| active this session:", alive, "alive /", dead, "dead")
    for i, m in ipairs(roster) do
        log("nemesis: roster", i, m.name, "|", m.build, "|",
            m.race .. "_" .. m.gender, "|", m.role)
    end
end

-- candidate current-XP getters to try in-game (the vendor doc proves Osiris XP calls
-- exist, e.g. AddExplorationExperience; the readable getter's name is the open probe)
local XP_PROBES = { "GetExperience", "GetXP", "GetExplorationExperience",
                    "GetCurrentExperience", "GetExperiencePoints", "GetTotalExperience" }

local function nemesisProbe()
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    log("nemesis probe: party size (DB_Players)", partySizeNow(),
        "| host level", hostLevel(host),
        "| level", currentLevel ~= "" and currentLevel or "unknown",
        currentLevel:find("^TUT_") and "(TUTORIAL - spawns disabled)" or "")
    for _, nm in ipairs(XP_PROBES) do
        local fn = Osi[nm]
        if type(fn) == "nil" then
            log("nemesis probe: Osi." .. nm, "absent")
        else
            local ok, res = pcall(fn, host)
            log("nemesis probe: Osi." .. nm, ok and ("-> " .. tostring(res))
                or ("threw: " .. tostring(res)))
        end
    end
    local okE, ent = pcall(Ext.Entity.Get, host)
    if okE and ent then
        for _, comp in ipairs({ "ExperienceComponent", "Experience", "StatsComponent" }) do
            local okC, v = pcall(function () return ent[comp] end)
            log("nemesis probe: entity." .. comp,
                okC and type(v) or ("threw: " .. tostring(v)))
        end
    else
        log("nemesis probe: Ext.Entity.Get(host) ->",
            okE and "no entity" or tostring(ent))
    end
end

Ext.RegisterConsoleCommand("chaos_nemesis", function (cmd, sub, arg)
    sub = tostring(sub or "status"):lower()
    if sub == "probe" then nemesisProbe() return end
    if sub == "force" then
        local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
        spawnParty(host, hostLevel(host), tonumber(arg), true)
        return
    end
    nemesisStatus()
end)

pcall(function ()
    Ext.Osiris.RegisterListener("LevelLoaded", 1, "after", function (level)
        currentLevel = tostring(level)
        if currentLevel:find("^TUT_") then
            log("nemesis: tutorial level", currentLevel, "- spawns DISABLED")
        end
    end)
    Ext.Events.SessionLoaded:Subscribe(function ()
        roster = nil        -- a load can be a different save: drop the cached roster
        NEM_ACTIVE = {}
    end)
end)

log("Nemesis.lua loaded (roster + growing roster + forced spawn; no auto-trigger yet)")
