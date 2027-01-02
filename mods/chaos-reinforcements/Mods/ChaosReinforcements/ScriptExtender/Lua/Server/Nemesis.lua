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
--  * Auto-triggers (phase 2, shipped v3.115): per-level budget + XP-paced
--    channels (visible/ambush exploration heartbeat / round-1 crash);
--    !chaos_nemesis force remains the console test route and never spends budget.
--  * Phase-3 probe (below): !chaos_nemesis fleetest [kill] lifts the MMM
--    death->resurrect->flee->despawn chain onto one neutral body. Owner
--    2026-12-18: post-death resurrect is ONE-SHOT-PROOF, unlike an HP
--    intercept — a killing crit never gives a HP poll a chance, but Died
--    always fires. The sequence is reused for real members once verified.
--  * obs #018/#018-2 (in-game, tutorial save) fixed the MVP bugs:
--    (a) a Died listener — runtime OR load-time — never fired for our
--        spawns (deaths and +XP WERE registered by the game, but no
--        chain) -> the chain is now driven by a shared IsDead POLL
--        (500 ms realtime) over the FLEE_ARMED registry; the load-time
--        Died listener is kept as belt-and-suspenders;
--    (b) fresh actors read HP = -1 until settled -> fleetest's 1-HP setup
--        waits 1 s and rejects non-positive readings (PROVEN: 32 -> 1);
--    (c) race+gender rolled independently produced combos no CHAOST ladder
--        has -> newMember rolls a combo parsed from the build's OWN
--        templates, and entryForMember substitutes any same-build template
--        for pre-fix ledger entries (subst flag, logged at spawn).
--  * !chaos_nemesis reset clears the roster ledger (obs #018 test saves).
--  * obs #018-2 XP probe SOLVED: all Osiris XP getters are absent, but
--    Ext.Entity.Get(host).Experience is readable — fields
--    TotalExperience / CurrentLevelExperience / NextLevelExperience (a
--    mob kill granted +20 XP and TotalExperience showed it at once).
--    Phase-2 pacing reads Current/Total plus the effective XPData LevelN keys
--    through Ext.Stats.GetStatsManager().ExtraData; no file parsing is needed.
--    NextLevelExperience mirrors TotalExperience on the live engine (obs #054)
--    and is NOT a valid level-requirement denominator.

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

-- Party tiers (owner 2026-12-30, in-game knob "Chaos Tune: Nemesis Tier" -> Tune.lua
-- TuneNemesisTier(): 1 = Easy, 2 = Normal (default), 3 = Hard, 4 = Off (v4.8.1).
-- Easy's legacy ambush=false flag now disables BOTH out-of-combat variants; Normal
-- and Hard use the 80% visible / 20% hidden exploration roll.
-- NORMAL IS THE PLAYTESTED SWEET SPOT (owner playtest 2026-12-30: "just about right for
-- difficulty") - keep it the default so future tuning starts from it.
--   bump   - team-level offset passed to teamLevelFor(base, bump); nil = the current
--            random roll (host + rand(-1..+2)). Easy -2 / Hard +2 are fixed offsets.
--   budget - per-level encounter budget roll range {lo, hi}.
--   ambush - false disables both out-of-combat variants (crash-into-combat only);
--            the legacy field name is kept so existing tier/sim callers stay compatible.
--   pity   - true arms the pity counter: a level that passed with no spawn forces the
--            next level's budget roll to >= 1 (at most one full level without an
--            encounter OPPORTUNITY - the 34% XP gate and channel conditions still
--            apply, so this guarantees the budget roll, not the encounter itself).
--   off    - v4.8.1 (owner 2026-12-30): the beta tester must be able to switch the team
--            OFF in-game without leaving the newest release. Off = fully inert, like
--            the old dev-only variant gate: no automatic triggers, no console force
--            spawns, no budget rolls and NO pity accrual while off (the trigger gate
--            zeroes NEM_TRIG.level so the disabled levels never count as zero-spawn
--            pity debt; the ledger line is kept, so re-enabling on the SAME level
--            restores the old budget/spent). A waiting (unengaged) ambush is cancelled
--            on the next heartbeat; an ACTIVE party is left to finish the fight (a
--            mid-combat despawn would break it) and cleans up via the usual
--            disengage/TTL paths.
local NEM_TIERS = {
    [1] = { name = "Easy",   bump = -2,  budget = { 0, 1 }, ambush = false, pity = true  },
    [2] = { name = "Normal", bump = nil, budget = { 1, 2 }, ambush = true,  pity = false },
    [3] = { name = "Hard",   bump = 2,   budget = { 1, 2 }, ambush = true,  pity = false },
    [4] = { name = "Off",    bump = nil, budget = { 0, 0 }, ambush = false, pity = false,
            off = true },
}
local function nemTier()
    local t = TuneNemesisTier and TuneNemesisTier() or 2   -- guarded: sim harnesses
    return NEM_TIERS[t] and t or 2
end
local function nemTierSpec() return NEM_TIERS[nemTier()] end

-- v4.8.1: is the team switched off via the tier knob's 4th position?
local function nemTierOff()
    return nemTierSpec().off == true
end

-- Pity counter: consecutive levels that ended with no nemesis spawn. Persisted in its
-- own ledger (per-save mod var) so save+load keeps the debt; read lazily because the
-- first upkeep runs outside the SessionLoaded restricted context (GOTCHAS section 3).
local NEM_PITY_LEDGER = "ChaosNemesisPity"
local nemPityOwed = nil
local function pityLedgerRead()
    if not LedgerRead then return 0 end
    local ok, okRead, lines = pcall(LedgerRead, NEM_PITY_LEDGER)
    if not ok or not okRead or type(lines) ~= "table" then return 0 end
    for _, line in ipairs(lines) do
        local n = tonumber(tostring(line):match("^(%d+)$"))
        if n then return n end
    end
    return 0
end
local function pityLedgerWrite()
    if not LedgerWrite or nemPityOwed == nil then return end
    LedgerWrite(NEM_PITY_LEDGER, { tostring(nemPityOwed) }, 1, 32)
end
local function pityOwed()
    if nemPityOwed == nil then nemPityOwed = pityLedgerRead() end
    return nemPityOwed
end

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

-- donor race_gender combos actually present in ONE build's ladder (parsed from
-- template ids). obs #018: the matrix assigns each donor a FIXED sex (elf is
-- always _f, tiefling always _m in these lists) — rolling race and gender
-- INDEPENDENTLY produced combinations no ladder contains (barb_brute elf_m,
-- ranger tiefling_f), and those members could never spawn. Roll the combo as
-- a pair, straight from the build's own templates.
local function buildCombos(build)
    local byLevel = CHAOS_TEAMS and CHAOS_TEAMS[build]
    if not byLevel then return {} end
    local seen, out = {}, {}
    for _, ids in pairs(byLevel) do
        for _, id in ipairs(ids) do
            local race, gender = id:match("^CHAOST_[%w_]+_L%d+_(%a+)_([mf])_")
            if race then
                local key = race .. "_" .. gender
                if not seen[key] then
                    seen[key] = true
                    out[#out + 1] = { race = race, gender = gender }
                end
            end
        end
    end
    return out
end

-- one new member: build by roster slot (core slots first, then random fill), gated
-- by BUILD_MIN at the CURRENT host level via pickBuild; race_gender rolled as a
-- combo that EXISTS in that build's ladder (see buildCombos).
local function newMember(base)
    local idx = #roster + 1
    local slot = idx <= #CORE_SLOTS and CORE_SLOTS[idx]
                 or TEAM_FILL[rand(1, #TEAM_FILL)]
    -- Build gating follows the TIER-adjusted team level when the tier carries a fixed
    -- bump (Easy -2 / Hard +2), so an Easy party at host lvl 6 does not roll lvl5+
    -- builds (monk/rogue/paladin/...) at a reduced rung. Normal (bump nil) keeps the
    -- current host-level gating exactly.
    local gateBase = base
    local bump = nemTierSpec().bump
    if bump and teamLevelFor then gateBase = teamLevelFor(base, bump) end
    local build = pickBuild and pickBuild(slot, gateBase) or nil
    if not build then build = "fighter_brute" end   -- always present from L1
    local combos = buildCombos(build)
    if #combos == 0 then
        -- the rolled build has no ladder at all: fall back to any build that does
        for b in pairs(CHAOS_TEAMS or {}) do
            local c2 = buildCombos(b)
            if #c2 > 0 then build, combos = b, c2; break end
        end
    end
    local combo = #combos > 0 and combos[rand(1, #combos)] or nil
    local m = { name = freshName(), build = build,
                race = combo and combo.race or "human",
                gender = combo and combo.gender or "m", role = slot }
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
-- lowest available rung instead of vanishing from the roster — v4.4: but never above
-- the level cap while the host is below lvl5 (such members are skipped, logged).
local function entryForMember(m, base)
    local byLevel = CHAOS_TEAMS and CHAOS_TEAMS[m.build]
    if not byLevel then return nil end
    local desired = teamLevelFor and teamLevelFor(base, nemTierSpec().bump) or base
    -- v4.4 (owner 2026-12-28, beta report: lvl6 humanoids with Extra Attack vs a party
    -- < lvl5): the old closest-rung pick could land ABOVE the capped desired level when
    -- no lower rung exists (paladin/monk ladders start at L5+) — and lvl5 is where UCL
    -- grants ExtraAttack, the exact thing the v4.1 gate exists to prevent.
    local capLvl = nil
    if base and base < 5 then
        capLvl = levelGateCap and levelGateCap(base, desired) or desired
    end
    local bestLvl, bestId, subst = nil, nil, false
    local function consider(lvl, id)
        if capLvl and lvl > capLvl then return end   -- v4.4: rung above the host<5 cap
        local dNew = math.abs(lvl - desired)
        local dBest = bestLvl and math.abs(bestLvl - desired) or 999
        if not bestLvl or dNew < dBest or (dNew == dBest and lvl < bestLvl) then
            bestLvl, bestId = lvl, id
        end
    end
    for lvl = 1, 12 do
        local list = byLevel[lvl]
        if list then
            for _, id in ipairs(list) do
                if id:find("_" .. m.race .. "_" .. m.gender .. "_", 1, true) then
                    consider(lvl, id)
                end
            end
        end
    end
    if not bestId then
        -- obs #018 fallback: the ledger may hold members generated BEFORE the
        -- combo fix (a race_gender combination no ladder has). Substitute ANY
        -- template of the same build — identity (name/build/role) survives,
        -- only the body changes — instead of silently skipping the member.
        for lvl = 1, 12 do
            local list = byLevel[lvl]
            if list then
                for _, id in ipairs(list) do consider(lvl, id) end
            end
        end
        subst = bestId ~= nil
    end
    if not bestId then return nil end
    return { id = bestId, fixedLevel = bestLvl, build = m.build,
             wp = (BUILD_WP and BUILD_WP[m.build]) or "table",
             prof = (BUILD_PROFS and BUILD_PROFS[m.build]) or "",
             role = m.role, nm = m.name, subst = subst }
end

local currentLevel = ""   -- v3.76 tutorial gate pattern (LevelLoaded, as in Chaos.lua)
local NEM_ACTIVE = {}     -- guid -> name, spawns of this session (status readout)
local nemAmbush = nil     -- forward declaration for delayed placement rejection

local function tutorialBlocked()
    if currentLevel:find("^TUT_") then
        log("nemesis: tutorial level", currentLevel, "- spawn DISABLED")
        return true
    end
    return false
end

-- v4.4 (owner 2026-12-28, beta feedback: the nemesis party spawned in towns and safe
-- places) dev-only'd the party as a hotfix; 2026-12-30 the shared location gate
-- (Common.lua ChaosLocationGate, the wild rules adopted as the common pipeline) is the
-- stopgap for that P1, so EXTENDED is enabled too (owner: beta feedback) - CORE stays
-- nemesis-free. CHAOS_VARIANT comes from Shared/ChaosVariant.lua - stamped per variant
-- by tools/pack_mod.sh --variant into the staged tree; the workspace master defaults to
-- "dev" so legacy/unstamped installs keep their old behavior. Gate lives here so every
-- spawn route (automatic channels, console force, trigger tests) is covered through
-- spawnParty + nemTriggerGate.
local function nemesisEnabled()
    -- nil (marker file absent/unreadable, e.g. a sim harness) fails OPEN to the legacy
    -- default "dev": better a surprise nemesis on an unstamped build than a silently
    -- dead feature. Real paks always carry the stamp (pack_mod.sh errors without it).
    return CHAOS_VARIANT == nil or CHAOS_VARIANT ~= "core"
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

-- 018-19 combat-join probe. SetHostileAndEnterCombat can leave a distant
-- member out of an existing fight (the old spawn-placement edge in backlog);
-- read the engine's own join state before trying a different primitive.
local COMBAT_READ_PROBES = { "IsInCombat", "CanJoinCombat", "CombatGetGuidFor", "GetCombatGroupID" }

-- GetHostCharacter can be non-callable at module load (Common.lua's hostGuid
-- landmine). The console probes must not take down the command dispatcher.
local function nemHostGuid()
    local get = Osi.GetHostCharacter
    if type(get) ~= "nil" then
        local ok, host = pcall(get)
        if ok and type(host) == "string" and host ~= "" then return host end
    end
    if type(factGuids) == "function" then
        local players = factGuids("DB_Players", 1)
        return players[1]
    end
    return nil
end

local function combatRead(tag, nm, ...)
    local fn = Osi[nm]
    if type(fn) == "nil" then
        log("nemesis combat probe:", tag, "Osi." .. nm, "absent")
        return nil
    end
    local ok, a, b = pcall(fn, ...)
    local value = ok and (tostring(a) .. (b ~= nil and (" / " .. tostring(b)) or ""))
        or ("threw: " .. tostring(a))
    log("nemesis combat probe:", tag, "Osi." .. nm, "->", value)
    if ok then return a end
    return nil
end

-- IsInCombat is only a flag. Enumerate the engine's actual combat party once
-- per combat GUID so a distant actor cannot be mistaken for a participant.
local function combatSummary(combat)
    local tag = "combat " .. combat
    for _, nm in ipairs({ "CombatIsActive", "CombatGetInvolvedPlayersCount",
                          "CombatGetActiveEntity" }) do
        combatRead(tag, nm, combat)
    end
    local count = combatRead(tag, "CombatGetInvolvedPartyMembersCount", combat)
    if type(count) == "number" then
        for i = 1, math.min(count, 32) do
            combatRead(tag, "CombatGetInvolvedPartyMember", combat, i)
        end
    end
end

local function combatProbeOne(tag, guid, host, seenCombat)
    if not guid or guid == "" then
        log("nemesis combat probe:", tag, "no guid")
        return
    end
    log("nemesis combat probe:", tag, guid)
    local combat
    for _, nm in ipairs(COMBAT_READ_PROBES) do
        local value = combatRead(tag, nm, guid)
        if nm == "CombatGetGuidFor" and type(value) == "string" and value ~= "" then
            combat = value
        end
    end
    local getPos = Osi.GetPosition
    if type(getPos) == "nil" then
        log("nemesis combat probe:", tag, "Osi.GetPosition absent")
    else
        local okP, px, py, pz = pcall(getPos, guid)
        if okP and type(px) == "number" and type(py) == "number" and type(pz) == "number" then
            log("nemesis combat probe:", tag, "Osi.GetPosition ->",
                string.format("(%.1f, %.1f, %.1f)", px, py, pz))
        else
            log("nemesis combat probe:", tag, "Osi.GetPosition unavailable",
                okP and "nil position" or tostring(px))
        end
    end
    if host and host ~= "" then combatRead(tag, "GetDistanceTo", guid, host) end
    if combat and seenCombat and not seenCombat[combat] then
        seenCombat[combat] = true
        combatSummary(combat)
    end
end

local function nemCombatProbe()
    for _, nm in ipairs({ "GetEnterCombatRange", "GetPerformGroupJoinRadius" }) do
        local fn = Osi[nm]
        if type(fn) == "nil" then
            log("nemesis combat probe: Osi." .. nm, "absent")
        else
            local ok, res = pcall(fn)
            log("nemesis combat probe: Osi." .. nm, "->",
                ok and tostring(res) or ("threw: " .. tostring(res)))
        end
    end
    local host = nemHostGuid()
    local seenCombat = {}
    combatProbeOne("host", host, host, seenCombat)
    for guid, name in pairs(NEM_ACTIVE) do
        combatProbeOne(tostring(name), guid, host, seenCombat)
    end
    log("nemesis combat probe: EnterCombat",
        type(Osi.EnterCombat) ~= "nil" and "present" or "absent",
        "| SetCanJoinCombat", type(Osi.SetCanJoinCombat) ~= "nil" and "present" or "absent")
end

-- The per-character IsInCombat flag and CombatGetGuidFor can settle after the
-- engine has actually changed its mind. Dump the raw arity-2 database rows too:
-- CombatGetInvolvedPartyMember may enumerate only the player party on this build,
-- so it cannot answer whether the distant nemesis members are real participants.
local function nemCombatDbProbe()
    local db = Osi.DB_Is_InCombat
    if not db then
        log("nemesis combat DB: absent")
        return 0
    end
    local ok, rows = pcall(function () return db:Get(nil, nil) end)
    if not ok then
        log("nemesis combat DB: Get threw:", rows)
        return 0
    end
    if type(rows) ~= "table" then
        log("nemesis combat DB: unexpected Get result", type(rows))
        return 0
    end
    local n = 0
    for key, row in pairs(rows) do
        n = n + 1
        if type(row) == "table" then
            local fields = {}
            for k, v in pairs(row) do
                fields[#fields + 1] = tostring(k) .. "=" .. tostring(v)
            end
            table.sort(fields)
            log("nemesis combat DB row", tostring(key), table.concat(fields, " | "))
        else
            log("nemesis combat DB row", tostring(key), tostring(row))
        end
    end
    log("nemesis combat DB rows:", n)
    return n
end

-- Console-only alternative to the faction one-liner: try to join every living
-- active member to the host's existing combat. This is deliberately not used
-- by the automatic heartbeat until the live readback proves it works.
local function nemJoinProbe()
    local host = nemHostGuid()
    if not host or host == "" then log("nemesis join probe: no host") return end
    log("nemesis join probe: explicit EnterCombat test for host", host)
    local seenCombat = {}
    for guid, name in pairs(NEM_ACTIVE) do
        local okD, dead = pcall(Osi.IsDead, guid)
        if not (okD and (dead == 1 or dead == true)) then
            pcall(Osi.SetFaction, guid, EVIL)
            if type(Osi.SetCanJoinCombat) == "nil" then
                log("nemesis join probe:", name, "SetCanJoinCombat absent")
            else
                local okJ, errJ = pcall(Osi.SetCanJoinCombat, guid, 1)
                log("nemesis join probe:", name, "SetCanJoinCombat",
                    okJ and "sent" or ("threw: " .. tostring(errJ)))
            end
            if type(Osi.EnterCombat) == "nil" then
                log("nemesis join probe:", name, "EnterCombat absent")
            else
                local okE, errE = pcall(Osi.EnterCombat, guid, host)
                log("nemesis join probe:", name, "EnterCombat",
                    okE and "sent" or ("threw: " .. tostring(errE)))
            end
            combatProbeOne(tostring(name) .. "-after-join", guid, host, seenCombat)
        end
    end
    log("nemesis join probe: re-run !chaos_nemesis probe after ~2s for settled readback")
end

-- 018-20: plain EnterCombat eventually changed the combat GUID, but did not
-- explain the physical pathing. Vanilla late joins use a shared combat group;
-- test that route separately. The host is deliberately NOT assigned a group.
local NEM_PROBE_GROUP = "CHAOS_NEMESIS_PROBE"
local function nemGroupProbe()
    local host = nemHostGuid()
    if not host or host == "" then log("nemesis group probe: no host") return end
    log("nemesis group probe: shared group", NEM_PROBE_GROUP,
        "| host group left unchanged")
    local seenCombat = {}
    for guid, name in pairs(NEM_ACTIVE) do
        local okD, dead = pcall(Osi.IsDead, guid)
        if not (okD and (dead == 1 or dead == true)) then
            pcall(Osi.SetFaction, guid, EVIL)
            if type(Osi.SetCanJoinCombat) ~= "nil" then
                pcall(Osi.SetCanJoinCombat, guid, 1)
            end
            if type(Osi.SetCombatGroupID) == "nil" then
                log("nemesis group probe:", name, "SetCombatGroupID absent")
            else
                local okG, errG = pcall(Osi.SetCombatGroupID, guid, NEM_PROBE_GROUP)
                log("nemesis group probe:", name, "SetCombatGroupID",
                    okG and "sent" or ("threw: " .. tostring(errG)))
            end
            if type(Osi.SetCombatGroupAndEnterCombat) == "nil" then
                log("nemesis group probe:", name, "SetCombatGroupAndEnterCombat absent")
            else
                local okE, errE = pcall(Osi.SetCombatGroupAndEnterCombat,
                    guid, NEM_PROBE_GROUP, host)
                log("nemesis group probe:", name, "SetCombatGroupAndEnterCombat",
                    okE and "sent" or ("threw: " .. tostring(errE)))
            end
            combatProbeOne(tostring(name) .. "-after-group", guid, host, seenCombat)
        end
    end
    log("nemesis group probe: re-run !chaos_nemesis probe after ~2s for settled readback")
end

-- phase-3 forward declarations: the flee chain + its distance constant are
-- defined in the fleetest section below; spawnParty arms every real member.
local armFleeOnDeath
local FLEE_DIST
-- phase-2 TTL sweeper anchor: MonotonicMs of the current party's first spawn
-- (0 = no party). Forward-declared because spawnParty (above) sets it and the
-- sweeper (below) reads it.
local nemPartySince = 0

-- AppearAtPosition is asynchronous and GetPosition can briefly read the old
-- create spot. Keep a bounded verification witness; the pre-spawn validation
-- above is the guard, and the watcher catches an engine fallback only after
-- repeated stable reads near the requested member position.
local function nemVerifyPlacement(mob, name, x, y, z, force, onCrimeReject)
    local function logPlacement(guid, mx, my, mz, settlementUnconfirmed)
        if settlementUnconfirmed then
            log("nemesis: placement settlement unconfirmed; geometry allowed last readable position", guid)
        end
        local drift = math.sqrt((mx - x) ^ 2 + (my - y) ^ 2 + (mz - z) ^ 2)
        log("nemesis: placement check", name, guid,
            "drift", string.format("%.1f", drift),
            drift > 25 and "WARNING" or "ok")
    end
    if not force then
        ChaosCrimePlacementWatch(mob, {
            ladder = { 3000, 1000, 1000, 1000 },
            realtime = true,
            target = { x = x, y = y, z = z },
            targetSlack = 25,
            requireStable = true,
            onReject = function (guid, reason, cleanup)
                log("nemesis: final crime placement rejected", name, guid, reason, cleanup)
                if cleanup ~= "unknown" and onCrimeReject then
                    pcall(onCrimeReject, guid)
                else
                    log("nemesis: rejected member left tracked for ordinary cleanup", guid)
                end
            end,
            onAllowed = function (guid, mx, my, mz, settlementUnconfirmed)
                logPlacement(guid, mx, my, mz, settlementUnconfirmed)
            end,
        })
    else
        -- Explicit force keeps its old diagnostic read, without automatic rejection.
        pcall(Ext.Timer.WaitForRealtime, 2000, function ()
            local okD, dead = pcall(Osi.IsDead, mob)
            if okD and (dead == 1 or dead == true) then return end
            local okP, mx, my, mz = pcall(Osi.GetPosition, mob)
            if okP and type(mx) == "number" and type(my) == "number" and type(mz) == "number" then
                logPlacement(mob, mx, my, mz)
            end
        end)
    end
end

-- spawn `count` nemesis members (default: rolled from the owner size table for the
-- CURRENT party size) around the host. Force-spawn shape: anchored CreateAtObject
-- (the proven route in cramped interiors) + AppearAtPosition with a small jitter.
-- `force` = the console test route: it deliberately bypasses the tutorial gate.
-- Optional centre (cx, cy, cz): exploration channels spawn 30-40 m out instead
-- of on top of the host. Returns the spawned guids plus the actual centre used.
local function spawnParty(host, base, count, force, cx, cy, cz)
    if not nemesisEnabled() then   -- v4.4: dev-only (see nemesisEnabled)
        log("nemesis: spawn refused - dev-only build (variant", tostring(CHAOS_VARIANT) .. ")")
        return {}
    end
    if nemTierOff() then   -- v4.8.1: the Off tier covers the console force route too
        log("nemesis: spawn refused - team disabled (tier Off);",
            "flip Chaos Tune: Nemesis Tier to re-enable")
        return {}
    end
    if not force and tutorialBlocked() then return {} end
    if force and currentLevel:find("^TUT_") then
        log("nemesis: FORCE spawn on tutorial level", currentLevel,
            "- gate bypassed by console command")
    end
    if not host or host == "" then
        log("nemesis: no host - spawn skipped")
        return {}
    end
    if not force and type(ChaosCrimePlacementWatch) ~= "function" then
        log("nemesis: spawn refused - final placement watch unavailable")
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
    local hasCentre = cx ~= nil
    if cx then px, py, pz = cx, cy, cz end   -- exploration channel: fixed centre
    -- A raw forced-bearing fallback can be off the navmesh even when the host
    -- itself is valid. Validate an explicit centre once; automatic ambushes
    -- still skip, while a forced test spawn falls back to the host and returns
    -- that centre. A host-anchored crash/force spawn needs no host-to-host path.
    if hasCentre and type(WildValidateSpot) == "function" then
        local vx, vy, vz = WildValidateSpot(px, py, pz, host)
        if vx then
            px, py, pz = vx, vy, vz
        elseif not force then
            log("nemesis: spawn centre rejected - spawn skipped")
            return {}
        else
            local okH, hx, hy, hz = pcall(Osi.GetPosition, host)
            if okH and type(hx) == "number" then
                log("nemesis: spawn centre rejected - forced spawn uses host position")
                px, py, pz = hx, hy, hz
            else
                log("nemesis: no valid spawn centre - spawn skipped")
                return {}
            end
        end
    end
    -- The centre itself is also a spawn location (crash parties use the host centre).
    -- Automatic channels refuse an unreadable or confirmed crime-region centre; forced
    -- console routes keep their established bypass.
    if not force then
        local centreOk, centreReason = false, "crime geometry gate unavailable"
        if type(ChaosCrimeSpawnAllowed) == "function" then
            centreOk, centreReason = ChaosCrimeSpawnAllowed(px, py, pz)
        end
        if not centreOk then
            log("nemesis: spawn centre rejected - crime geometry:", centreReason)
            return {}
        end
    end
    local spawned = {}
    local function rejectPlacedMember(mob)
        NEM_ACTIVE[mob] = nil
        for i = #spawned, 1, -1 do
            if spawned[i] == mob then table.remove(spawned, i) end
        end
        if nemAmbush then
            for i = #nemAmbush.members, 1, -1 do
                if nemAmbush.members[i] == mob then table.remove(nemAmbush.members, i) end
            end
            if #nemAmbush.members == 0 then nemAmbush = nil end
        end
        if next(NEM_ACTIVE) == nil then nemPartySince = 0 end
        log("nemesis: member removed after crime placement rejection:", mob)
    end
    for i = 1, math.min(count, #roster) do
        local m = roster[i]
        local entry = entryForMember(m, base)
        if not entry then
            log("nemesis: no template for", m.name, "(", m.build, m.race, m.gender,
                ") - member skipped")
        else
            if entry.subst then
                log("nemesis: SUBSTITUTED template for", m.name, "(",
                    m.race .. "_" .. m.gender, "not in ladder) ->", entry.id)
            end
            local jx, jz = rand(-40, 40) / 10, rand(-40, 40) / 10   -- +-4m
            local tx, ty, tz = px + jx, py, pz + jz
            local ax, ay, az = tx, ty, tz
            if type(WildValidateSpot) == "function" then
                local vx, vy, vz = WildValidateSpot(tx, ty, tz, host)
                if vx then
                    ax, ay, az = vx, vy, vz
                else
                    -- Jitter can cross a navmesh edge even when the centre is
                    -- valid. Use the already validated centre rather than let
                    -- AppearAtPosition choose an independent fallback island.
                    -- The base is either the validated ambush centre or the
                    -- host position, so it is a safe zero-jitter fallback.
                    ax, ay, az = px, py, pz
                    log("nemesis: member jitter rejected - using centre", m.name)
                end
            end
            local crimeOk, crimeReason = true, ""
            if not force then
                if type(ChaosCrimeSpawnAllowed) == "function" then
                    crimeOk, crimeReason = ChaosCrimeSpawnAllowed(ax, ay, az)
                else
                    crimeOk, crimeReason = false, "crime geometry gate unavailable"
                end
            end
            if not ax then
                log("nemesis: no valid position for", m.name, "- member skipped")
            elseif not crimeOk then
                log("nemesis: member rejected - crime geometry:", m.name, crimeReason)
            else
                local okC, mob = pcall(Osi.CreateAtObject, entry.id, host, 1, 0, "", 1)
                if not okC or not mob or mob == "" then
                    log("nemesis: CreateAtObject failed for", entry.id, "-",
                        okC and "empty guid" or tostring(mob))
                else
                    -- Clear/block Act 2's Shadow Curse before placement and aggro.
                    applyShadowCurseGuard(mob, currentLevel)
                    local okA, errA = pcall(Osi.AppearAtPosition, mob, ax, ay, az, 0, "", "", 0)
                    log("nemesis: placement", m.name, mob,
                        "target", string.format("(%.1f, %.1f, %.1f)", ax, ay, az),
                        "appear", okA and "sent" or ("threw: " .. tostring(errA)))
                    FlavorNameFix(mob, m.name)   -- retry-ladder name + both name ledgers
                    -- v4.4: real-level backstop - this spawn path had NONE (mirror of
                    -- the Wild.lua spawnWildMob / Chaos.lua spawnCreature checks). A
                    -- fixedLevel template above the cap (e.g. a L5+ ladder rung vs a
                    -- host < 5) used to stay alive here; now read the REAL level and
                    -- ladder-delete before anything registers the mob as ours.
                    local blocked = false
                    do
                        local okG, lvlNowG = pcall(Osi.GetLevel, mob)
                        local nG = okG and tonumber(lvlNowG) or nil
                        if nG and base and ((nG >= 5 and base < 5)
                                or nG > base + LEVEL_JITTER + OVERLEVEL_TOLERANCE) then
                            log("nemesis: level gate despawn:", entry.id, "lvl", nG, "vs base", base)
                            ScheduleOverlevelDelete(mob, entry.id, "nemesis:")
                            blocked = true
                        end
                    end
                    if not blocked then
                        markSpawned(mob)
                        tagAsOurs(mob)           -- CHAOS_Spawn: patrol guard suppresses waves
                        -- v4.1 guardrail B: CHAOST members are humanoids and skip the
                        -- honour boost (explicit flag - the live race read can fail on
                        -- fresh spawns); this call used to pass no flag at all.
                        applyHonourBoost(mob, tostring(entry.id):find("CHAOST_", 1, true) ~= nil)
                        -- v4.4 obs 027-10: humanoids get the immunity guard, not a removal call
                        applyHumanoidHpGuard(mob, tostring(entry.id):find("CHAOST_", 1, true) ~= nil)
                        applyLevelScale(mob, entry, base, tostring(entry.id):find("CHAOST_", 1, true) ~= nil)   -- OBS042 non-humanoid scaling
                        if EquipMob then pcall(EquipMob, mob, base, entry) end
                        NEM_ACTIVE[mob] = m.name
                        -- phase 3: every real member carries the MMM death chain
                        -- (IsDead poll -> Resurrect -> Invulnerable -> flee sprint
                        -- -> despawn). Flee point fixed at arm time from the host
                        -- position (never GetPosition on a dead/reaped actor).
                        if armFleeOnDeath then
                            armFleeOnDeath(mob, m.name, px + FLEE_DIST, py, pz)
                        end
                        spawned[#spawned + 1] = mob
                        log("nemesis: spawned", i .. "/" .. count, m.name, "(", m.build, " ",
                            m.race, "_", m.gender, ") ->", entry.id, "@", mob)
                        nemVerifyPlacement(mob, m.name, ax, ay, az, force, rejectPlacedMember)
                    end
                end
            end
        end
    end
    if #spawned > 0 and nemPartySince == 0 then
        nemPartySince = MonotonicMs()   -- TTL sweeper anchor: first member
    end
    log("nemesis: party spawned -", #spawned, "of", count, "requested")
    return spawned, px, py, pz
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
    local host = nemHostGuid()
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
            if okC and type(v) ~= "nil" then
                -- obs #018-2: entity.Experience EXISTS (userdata) while every
                -- Osiris XP getter is absent — fields TotalExperience /
                -- CurrentLevelExperience / NextLevelExperience are the
                -- phase-2 XP reads (a kill's +20 XP showed up at once)
                for _, fld in ipairs({ "TotalExperience", "CurrentLevelExperience",
                        "NextLevelExperience", "ExperiencePoints", "Experience", "XP",
                        "Points", "CurrentExperience" }) do
                    local okF, fv = pcall(function () return v[fld] end)
                    if okF and type(fv) ~= "nil" then
                        log("nemesis probe: entity." .. comp .. "." .. fld,
                            "->", tostring(fv))
                    end
                end
                local okK, keys = pcall(function ()
                    local out = {}
                    for k in pairs(v) do out[#out + 1] = tostring(k) end
                    return table.concat(out, ",")
                end)
                if okK and type(keys) == "string" and keys ~= "" then
                    log("nemesis probe: entity." .. comp .. " keys: ", keys)
                end
            end
        end
    else
        log("nemesis probe: Ext.Entity.Get(host) ->",
            okE and "no entity" or tostring(ent))
    end
    nemCombatProbe()
    nemCombatDbProbe()
end

-- ---------------------------------------------------------------------------
-- Phase-3 probe: death -> resurrect -> flee -> despawn (ManyMoreMonsters lift,
-- MonsterJam/Wildlands.lua ~1291 Team Trajectory). !chaos_nemesis fleetest [kill]
--   spawns ONE neutral body on top of the host (SetCanFight 0 = never fights
--   back), tries to leave it at 1 HP when a live HP getter exists (damage via
--   the !chaos_leak-proven Osi.ApplyDamage), and arms the MMM chain:
--     Died -> SetCanFight(0) -> Resurrect -> AddBoosts(Invulnerable)
--          -> WaitForRealtime(2s) -> overhead corny line + sprint #1
--          -> WaitForRealtime(2.5s) -> sprint #2 (MMM re-issues the order)
--          -> WaitForRealtime(4s) -> SetOnStage(0) despawn (~8.5s total)
--   obs #018-6: a single sprint order + 3 s window despawned the members ON
--   THE SPOT (no visible run) - MMM's Team Trajectory issues the sprint
--   TWICE and gives ~6.5 s of running before the despawn; we now mirror it.
--   Every Osiris call logs its pcall result, and sprint #1/#2 log the
--   actor's position before the order, so the log shows whether they move.
--   Every step is logged; post-resurrect HP is re-read to answer "does
--   Resurrect restore full HP?". 'kill' auto-kills after 3 s (hands-free run).
--   Notes: the body is a probe, not a roster member — no markSpawned/tagAsOurs/
--   EquipMob, and no tutorial gate (console test, same as force). The
--   Invulnerable boost is MMM's own (MMM Utility.txt): present on installs
--   with MMM; without it the boost call is pcall-guarded and the flee window
--   simply is not invulnerable.

local FLEE_WAIT_MS = 2000       -- MMM: pause before the first flee sprint
local FLEE_RESPRINT_MS = 2500   -- MMM: re-issue the sprint order
local FLEE_DESPAWN_MS = 4000    -- MMM: despawn after the second sprint
FLEE_DIST = 25                  -- metres from the host (forward-declared above)

-- corny flee lines: one overhead-text STATUS per line (CHAOS_FLEELINE_N).
-- Pattern lifted from MMM (MMM Utility.txt): a BOOST StatusData with an Icon
-- (overhead text will NOT display without one), FormatColor, and
-- StatusPropertyFlags ...;ForceOverhead; the visible text is the status'
-- DisplayName loca handle (hand-written entries in ChaosReinforcements.xml).
local FLEELINES = { "CHAOS_FLEELINE_1", "CHAOS_FLEELINE_2", "CHAOS_FLEELINE_3",
                    "CHAOS_FLEELINE_4", "CHAOS_FLEELINE_5", "CHAOS_FLEELINE_6" }

local function fleeSpeak(guid)
    local st = FLEELINES[rand(1, #FLEELINES)]
    local okS, errS = pcall(Osi.ApplyStatus, guid, st, -1, 1, "")
    log("fleetest: overhead speak", st, "-", okS and "sent" or tostring(errS))
end

local function fleeSprint(guid, fx, fy, fz, tag)
    -- position diagnostic: sprint #2's "before" reading shows whether #1 moved
    local okP, px0, py0, pz0 = pcall(Osi.GetPosition, guid)
    if okP and type(px0) == "number" then
        log("fleetest:", tag, "position before order ->", px0, py0, pz0)
    else
        log("fleetest:", tag, "position before order -> unreadable")
    end
    local okM, errM = pcall(Osi.CharacterMoveToPosition, guid, fx, fy, fz,
                            "Sprint", "", 0)
    log("fleetest:", tag, "sprint ordered ->", fx, fy, fz, "-",
        okM and "sent" or ("THREW: " .. tostring(errM)))
end

-- candidate live-HP getters. obs #018-2 PROVES GetHitPoints resolves inside
-- the mod and returns real HP ~1 s after CreateAtObject (32 -> 1 damage
-- logged); before the settle it returns -1. (The SE lua console's symbol
-- check is case-sensitive — 'GetHitpoints' — but that does not affect
-- in-mod lookups; both casings are listed anyway.)
local HP_PROBES = { "GetHitpoints", "GetHitPoints", "GetHp", "GetHealth" }

local function readHp(guid)
    for _, nm in ipairs(HP_PROBES) do
        local fn = Osi[nm]
        if type(fn) ~= "nil" then
            local ok, res = pcall(fn, guid)
            if ok and tonumber(res) then return tonumber(res), nm end
        end
    end
    local okE, ent = pcall(Ext.Entity.Get, guid)
    if okE and ent then
        local okC, v = pcall(function () return ent.StatsComponent.HitPoints end)
        if okC and tonumber(v) then
            return tonumber(v), "entity.StatsComponent.HitPoints"
        end
    end
    return nil, nil
end

-- obs #018: a Died listener registered at RUNTIME (from the console command)
-- never fired — the bodies died at 0 HP with no chain at all. MMM registers
-- its Died listeners at FILE LOAD time (Wildlands.lua ~1291 et al.), and that
-- is the pattern that works there. One load-time listener + an armed registry
-- below. If this still does not fire for our _Temporary spawns, the fallback
-- is an IsDead poll (catches one-shots too, while the corpse is not reaped).
local FLEE_ARMED = {}   -- guid -> { nm=..., fx=..., fy=..., fz=... }

-- MMM Team-Trajectory lift, per guid. The flee point is fixed at arm time
-- (host position + FLEE_DIST on X) so the sequence never needs GetPosition on
-- a dead/reaped actor (the true,nil landmine).
local function fleeSequence(guid, spec)
    local nm, fx, fy, fz = spec.nm, spec.fx, spec.fy, spec.fz
    log("fleetest: Died ->", nm, "- resurrect+flee sequence start")
    pcall(Osi.SetCanFight, guid, 0)
    local okR, errR = pcall(Osi.Resurrect, guid, "", 0)
    log("fleetest: Resurrect sent -", okR and "ok" or tostring(errR))
    local okB, errB = pcall(Osi.AddBoosts, guid, "Invulnerable", "", guid)
    log("fleetest: Invulnerable boost -", okB and "sent" or tostring(errB))
    local hpNow, hpSrc = readHp(guid)
    log("fleetest: post-resurrect HP",
        hpNow and tostring(hpNow) or "unreadable",
        hpSrc and ("(" .. hpSrc .. ")") or "")
    pcall(Ext.Timer.WaitForRealtime, FLEE_WAIT_MS, function ()
        fleeSpeak(guid)
        fleeSprint(guid, fx, fy, fz, "sprint#1")
        pcall(Ext.Timer.WaitForRealtime, FLEE_RESPRINT_MS, function ()
            fleeSprint(guid, fx, fy, fz, "sprint#2")
            pcall(Ext.Timer.WaitForRealtime, FLEE_DESPAWN_MS, function ()
                local okX, errX = pcall(Osi.SetOnStage, guid, 0)
                log("fleetest: SetOnStage(0) - despawned", nm, "-",
                    okX and "ok" or tostring(errX))
                NEM_ACTIVE[guid] = nil   -- no more ghost "alive" in status
            end)
        end)
    end)
end

-- disarm first, then run the chain — whichever path (Died event or poll) gets
-- there first wins; the other finds an empty registry and does nothing.
local function disarmAndFlee(guid)
    local spec = FLEE_ARMED[guid]
    if not spec then return end
    FLEE_ARMED[guid] = nil
    fleeSequence(guid, spec)
end

-- obs #018-2: even the LOAD-TIME Died listener did not fire for our spawns
-- (the bodies died and +20 XP was awarded, but no chain). The game clearly
-- registers the death — so poll IsDead on a realtime timer instead. One
-- shared poll chain runs while the registry is non-empty; the generation
-- counter invalidates stale timers on stop/session change.
local FLEE_POLL_MS = 500
local fleePolling, fleePollGen = false, 0

local function fleePollTick(gen)
    if gen ~= fleePollGen then return end   -- stale timer
    for guid in pairs(FLEE_ARMED) do
        local okD, dead = pcall(Osi.IsDead, guid)
        if not okD then
            FLEE_ARMED[guid] = nil           -- actor gone entirely
            log("fleetest: poll - actor gone, disarmed", guid)
        elseif dead == 1 or dead == true then
            disarmAndFlee(guid)
        end
    end
    if next(FLEE_ARMED) == nil then
        fleePolling = false
        fleePollGen = fleePollGen + 1        -- stop the chain
        return
    end
    pcall(Ext.Timer.WaitForRealtime, FLEE_POLL_MS, function () fleePollTick(gen) end)
end

local function fleePollEnsure()
    if fleePolling then return end
    fleePolling = true
    fleePollGen = fleePollGen + 1
    local gen = fleePollGen
    pcall(Ext.Timer.WaitForRealtime, FLEE_POLL_MS, function () fleePollTick(gen) end)
end

-- arms the chain for one guid (fleetest probes + every phase-3 roster member)
armFleeOnDeath = function (guid, nm, fx, fy, fz)
    FLEE_ARMED[guid] = { nm = nm, fx = fx, fy = fy, fz = fz }
    fleePollEnsure()
end

local function fleetest(arg)
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if not host or host == "" then log("fleetest: no host character") return end
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then
        log("fleetest: host position unreadable") return
    end
    local base = hostLevel(host)
    local entry = teamEntry and teamEntry("melee_dps", base, nil) or nil
    if not entry then log("fleetest: no melee_dps template at level", base) return end
    local okC, mob = pcall(Osi.CreateAtObject, entry.id, host, 1, 0, "", 1)
    if not okC or not mob or mob == "" then
        log("fleetest: CreateAtObject FAILED -", tostring(mob)) return
    end
    pcall(Osi.AppearAtPosition, mob, px, py, pz, 0, "", "", 0)   -- on top of the host
    pcall(Osi.SetCanFight, mob, 0)   -- neutral: never fights back
    -- obs #018: a freshly created actor reads HP = -1 until it settles, so the
    -- 1-HP setup waits 1 s and only damages on a real reading (> 1). Anything
    -- <= 0 is "not ready", never "already at that HP".
    pcall(Ext.Timer.WaitForRealtime, 1000, function ()
        local hp, hpSrc = readHp(mob)
        if hp and hp > 1 then
            pcall(Osi.ApplyDamage, mob, hp - 1, "Bludgeoning", host)
            log("fleetest: damaged to 1 HP (", hp, "->1 via ", hpSrc, ")")
        else
            log("fleetest: HP not ready (", tostring(hp), " via ", tostring(hpSrc),
                ") - leaving full HP; kill at leisure or 'fleetest kill'")
        end
    end)
    armFleeOnDeath(mob, entry.nm or "fleetest-body", px + FLEE_DIST, py, pz)
    log("fleetest: armed ->", mob,
        "| kill it yourself, or '!chaos_nemesis fleetest kill' for a hands-free run")
    if arg == "kill" then
        pcall(Ext.Timer.WaitForRealtime, 3000, function ()
            pcall(Osi.ApplyDamage, mob, 9999, "Bludgeoning", host)
            log("fleetest: auto-kill sent (9999 bludgeoning)")
        end)
    end
end

-- ---------------------------------------------------------------------------
-- Phase-2 trigger channels (owner 2026-12-20; visible/ambush split 2027-01-02)
-- Per player level a budget of rand(1,2) nemesis encounters, spent by two
-- channel slots and paced by XP progress toward the next level:
--   crash       - CombatStarted: the party crashes into the ongoing fight in
--                 round 1 (boss fights included - no safe zones). Members are
--                 tagged CHAOS_Spawn, so Chaos.lua's reinforce() guard no-ops
--                 any further wave for that fight ("fight vs our own patrol").
--   exploration - heartbeat, OUT of combat, not at camp: the party spawns 30-40 m
--                 out and aggros when the host comes within 12 m (Wild.lua
--                 aggroGroup pattern). One shared usage slot rolls 80% VISIBLE
--                 exploration / 20% hidden AMBUSH (owner 2027-01-02). Visible
--                 spawns have no AMBUSHING/INVISIBLE status and no Perception
--                 reveal roll; hidden ambushes keep the vanilla detect behavior.
--                 Both variants spend this slot ON AGGRO, never at placement.
-- Gates: ^TUT_ tutorial block, one active party at a time (NEM_ACTIVE),
-- load grace, camp quiet window (any camp event refreshes it - v3.35
-- pattern), channel-used flags, budget, XP progress (trigger 1 at >= 34%,
-- trigger 2 at >= 67% of CurrentLevelExperience / effective XPData LevelN).
-- Console test routes bypass the gates like `force` does:
--   !chaos_nemesis trigger          - state dump (budget, flags, XP %)
--   !chaos_nemesis trigger explore  - force a visible exploration spawn now
--   !chaos_nemesis trigger ambush   - force a hidden ambush spawn now
--   !chaos_nemesis trigger crash    - force a crash spawn now
-- Spending + persistence (owner 2026-12-20): crash spends at spawn (= engagement,
-- the host is already in combat), either exploration variant spends ON AGGRO into
-- the shared out-of-combat slot; forced console routes never spend. Per-level state
-- persists in the ChaosNemesisTrigger ledger so
-- save+load cannot re-roll or refund it. A party left out of combat is swept
-- after NEM_PARTY_TTL_MS (last-resort gate cleanup). Obs #054 proved the live
-- XP semantics: CurrentLevelExperience is progress inside the level, Total is
-- cumulative, and Next mirrors Total; effective LevelN comes from StatsManager
-- ExtraData. Level/total mismatches fail closed for one heartbeat.
--
-- Ambush state (owner 2026-12-30: vanilla "Ambushing", Shared/.../_Global_Ambush.txt):
-- waiting ambushers carry the AMBUSHING status (Status_BOOST.txt:448, StackId AMBUSH -
-- hides minimap icon/outline, sneaking still) + INVISIBLE (the ManageInvisibility=1
-- idiom) and SetCanJoinCombat 0, so the party must spot them. Detection mirrors
-- vanilla's DB_KnowledgeCheckTrigger: a passive Perception SkillCheck vs DC_Legacy_15
-- (the Act1_FOR_Boosters goblin-ambush DC) requested via RequestPassiveRoll when the
-- host enters NEM_DETECT_RANGE of the centre; the RollResult event (arity 6,
-- ResultType 1 = success) reveals on success - INVISIBLE dropped, AMBUSHING kept
-- (vanilla PROC_RequestRevealAmbush). Launch (proximity aggro or engagement by
-- others) drops BOTH statuses (vanilla PROC_RequestLaunchAmbush); the CanJoinCombat
-- re-enable stays in nemAggroMembers (018-24: never re-issue join requests for a
-- member already fighting). Host-only roll (the mod is host-centric); leaving the
-- detect band re-arms the roll (vanilla trigger re-entry idiom). Live-proven 2026-12-30
-- (owner playtest, INSTALL-9 Dev pak): RequestPassiveRoll + RollResult delivery work
-- from SE Lua.
--
-- Party tiers (owner 2026-12-30, in-game knob "Chaos Tune: Nemesis Tier" -> Tune.lua
-- TuneNemesisTier(), table NEM_TIERS above): Easy = -2 team levels, budget rand(0,1)
-- with the pity counter, BOTH out-of-combat variants DISABLED (crash only). Normal =
-- current behavior = the PLAYTESTED SWEET SPOT - keep it the default. Hard = +2 team levels,
-- everything else as Normal. Off (v4.8.1) = the team fully inert (see NEM_TIERS note).
-- Both channel slots also pass the shared location gate
-- (Common.lua ChaosLocationGate - the wild rules; stopgap for the P1 town spawns).

local NEM_XP_GATE_1, NEM_XP_GATE_2 = 0.34, 0.67
local NEM_AMBUSH_CHANCE_PERCENT = 20   -- owner 2027-01-02: 80% visible / 20% hidden
local NEM_AMBUSH_MIN_M, NEM_AMBUSH_MAX_M = 30, 40
local NEM_AMBUSH_SPOT_TRIES = 8   -- WildFindSpot angle attempts for the centre
local NEM_AGGRO_RANGE = 12
-- ambush detect band (see header note): passive Perception roll inside this radius
local NEM_DETECT_RANGE = 20
local NEM_DETECT_REARM_M = 5      -- leave the band by this much to re-arm the roll
local NEM_DETECT_POLL_MS = 1000   -- 1 s poll: the 15 s heartbeat is too coarse for a walk-through
local NEM_DETECT_DC = "bddbb9b8-a242-4c3e-a2eb-3fd274c0c539"  -- DC_Legacy_15 (Act1_FOR_Boosters.txt:23)
local NEM_DETECT_EVENT = "CHAOS_NEM_AMBUSH_DETECT"            -- RollResult _EventName filter
local NEM_AMBUSH_STATUS = "AMBUSHING"   -- Status_BOOST.txt:448
local NEM_AMBUSH_INVIS = "INVISIBLE"     -- _Global_Ambush.txt ManageInvisibility=1 idiom
local NEM_HEARTBEAT_MS = 15000
local NEM_CAMP_QUIET_MS = 30000
local NEM_LOAD_QUIET_MS = 60000
-- owner 2026-12-20: last-resort party sweeper (10-20/30 min discussed; 20 min
-- chosen - one constant to tune). Only while the PLAYER is out of combat.
local NEM_PARTY_TTL_MS = 20 * 60 * 1000

local NEM_TRIG = { level = 0, budget = 0, spent = 0,
                   ambushUsed = false, crashUsed = false }
-- ambushUsed is the legacy name for the shared OUT-OF-COMBAT usage slot: either
-- visible exploration or hidden ambush spends it. Crash has its own slot. Keeping
-- one shared slot preserves the old per-level behavior and the 80/20 distribution.
nemAmbush = nil                -- legacy name: waiting exploration party; kind = explore|ambush
local nemDetectPolling, nemDetectGen = false, 0   -- 1 s detect-poll chain (generation-guarded)
local nemCampQuietUntil = 0
local nemSessionMs = 0
local nemRawBearingWarned = false

-- owner 2026-12-20: the per-level trigger state MUST survive save+load (the
-- player reloads often) - one ledger line for the current level:
--   level|budget|spent|explorationUsed|crashUsed   (flags 1/0; fourth field is
--   the legacy ambushUsed Lua key and covers BOTH out-of-combat variants)
-- Mod vars are per-save, so a different save starts with its own state.
local NEM_TRIG_LEDGER = "ChaosNemesisTrigger"

local function trigLedgerRead(lvl)
    if not LedgerRead then return nil end
    local ok, okRead, lines = pcall(LedgerRead, NEM_TRIG_LEDGER)
    if not ok or not okRead or type(lines) ~= "table" then return nil end
    for _, line in ipairs(lines) do
        local l, budget, spent, au, cu =
            tostring(line):match("^([%d]+)|([%d]+)|([%d]+)|([01])|([01])$")
        if l and tonumber(l) == lvl then
            return { level = lvl, budget = tonumber(budget), spent = tonumber(spent),
                     ambushUsed = au == "1", crashUsed = cu == "1" }
        end
    end
    return nil
end

local function trigLedgerWrite()
    if not LedgerWrite then return end
    local st = NEM_TRIG
    local line = table.concat({ st.level, st.budget, st.spent,
                                st.ambushUsed and "1" or "0",
                                st.crashUsed and "1" or "0" }, "|")
    LedgerWrite(NEM_TRIG_LEDGER, { line }, 4, 256)
end

-- Read the EFFECTIVE per-level XP requirement and the cumulative XP base from
-- the live stats manager. XPData's LevelN values are exposed as ExtraData keys;
-- reading them here respects the active override curve and mod load order.
-- GetStatsManager is the live-proven obs #054 route; the documented
-- Ext.Stats.ExtraData alias is a guarded fallback, not a live-proven one.
local function xpExtraData()
    local okS, extra = pcall(function ()
        return Ext.Stats.GetStatsManager().ExtraData
    end)
    if okS and type(extra) ~= "nil" then return extra, nil end
    local okF, fallback = pcall(function () return Ext.Stats.ExtraData end)
    if okF and type(fallback) ~= "nil" then return fallback, nil end
    return nil, "stats ExtraData unavailable"
end

local function xpLevelCurve(level)
    local extra, err = xpExtraData()
    if type(extra) == "nil" then return nil, nil, err end
    local base = 0
    for i = 1, level - 1 do
        local okV, value = pcall(function () return extra["Level" .. i] end)
        local requirement = okV and tonumber(value) or nil
        if not requirement or requirement <= 0 then
            return nil, nil, "Level" .. i .. " requirement unreadable"
        end
        base = base + requirement
    end
    local okR, value = pcall(function () return extra["Level" .. level] end)
    local requirement = okR and tonumber(value) or nil
    if not requirement or requirement <= 0 then
        return nil, nil, "Level" .. level .. " requirement unreadable"
    end
    return requirement, base, nil
end

-- obs #054 live proof: at level 10 the owner had Current=14702, Total=59228,
-- Next=59228 and 1298 XP remaining in the GUI. Effective Level10=16000, so the
-- real progress was 14702/16000 = 91.8875%, NOT 14702/59228. Total-Current was
-- 44526, exactly cumulative Level1..Level9. NextLevelExperience mirrors
-- TotalExperience on this engine and is deliberately NOT used as a denominator.
-- Returns progress, current, requirement, total, error. A level/total mismatch
-- fails closed for this heartbeat rather than guessing during a level transition.
-- Replacing the effective XP curve mid-save is unsupported: the gate stays closed
-- until the save, host level, and effective curve agree again.
local function xpProgress(host)
    local okE, ent = pcall(Ext.Entity.Get, host)
    if not okE or type(ent) == "nil" then
        return nil, nil, nil, nil, "entity unavailable"
    end
    local okC, exp = pcall(function () return ent.Experience end)
    if not okC or type(exp) == "nil" then
        return nil, nil, nil, nil, "Experience component unavailable"
    end
    local function num(name)
        local okF, v = pcall(function () return exp[name] end)
        if okF and tonumber(v) then return tonumber(v) end
        return nil
    end
    local cur, total = num("CurrentLevelExperience"), num("TotalExperience")
    if not cur or not total or cur < 0 or total < 0 then
        return nil, nil, nil, nil, "current/total XP unreadable"
    end
    local level = math.floor(hostLevel(host))
    local requirement, base, err = xpLevelCurve(level)
    if not requirement then return nil, nil, nil, nil, err end
    local expected = total - base
    if expected ~= cur then
        return nil, nil, nil, nil, string.format(
            "level/total mismatch (level %d, total %.0f, base %.0f, current %.0f)",
            level, total, base, cur)
    end
    return cur / requirement, cur, requirement, total, nil
end

local function nemTrigUpkeep(host)
    local lvl = hostLevel(host)
    if lvl ~= NEM_TRIG.level then
        -- Pity transition (owner 2026-12-30): count the levels that just passed with no
        -- spawn (gap-aware: a fast level skip counts each skipped level); a level that
        -- DID spawn clears the debt. Runs on every level change, restored or rolled.
        if NEM_TRIG.level > 0 then
            if NEM_TRIG.spent == 0 then
                nemPityOwed = pityOwed() + math.max(1, lvl - NEM_TRIG.level)
            else
                nemPityOwed = 0
            end
            pityLedgerWrite()
        end
        local saved = trigLedgerRead(lvl)
        if saved then
            -- save+load (or a level re-entry): restore, never re-roll
            NEM_TRIG.level, NEM_TRIG.budget, NEM_TRIG.spent =
                saved.level, saved.budget, saved.spent
            NEM_TRIG.ambushUsed, NEM_TRIG.crashUsed =
                saved.ambushUsed, saved.crashUsed
            log("nemesis: level", lvl, "- trigger state restored from ledger (budget",
                NEM_TRIG.budget, "spent", NEM_TRIG.spent, ")")
        else
            NEM_TRIG.level = lvl
            local spec = nemTierSpec()
            local lo, hi = spec.budget[1], spec.budget[2]
            NEM_TRIG.budget = rand(lo, hi)
            if spec.pity and pityOwed() > 0 and NEM_TRIG.budget < 1 then
                NEM_TRIG.budget = 1   -- pity: a zero-spawn level forces the next roll up
            end
            NEM_TRIG.spent = 0
            NEM_TRIG.ambushUsed, NEM_TRIG.crashUsed = false, false
            log("nemesis: level", lvl, "-> encounter budget", NEM_TRIG.budget,
                "(tier", spec.name .. ", rand", lo .. "-" .. hi, "per level; pity owed",
                pityOwed() .. ")")
            trigLedgerWrite()
        end
    end
end

-- gate for one channel; returns true, host on success. Logs the reason.
local function nemTriggerGate(channel)
    if not nemesisEnabled() then   -- v4.4: dev-only (see nemesisEnabled)
        log("nemesis:", channel, "gate: dev-only build (variant", tostring(CHAOS_VARIANT) .. ")")
        return false
    end
    if nemTierOff() then   -- v4.8.1: in-game OFF switch - BEFORE the upkeep on purpose
        -- Zeroing the level freezes the per-level state: no budget roll and no pity
        -- transition run while off (the disabled levels must NOT accrue pity debt),
        -- and the next upkeep after re-enabling starts fresh (or restores the ledger
        -- line when re-enabling on the same level). The ledger itself is untouched.
        NEM_TRIG.level = 0
        log("nemesis:", channel, "gate: team DISABLED (tier Off) -",
            "flip Chaos Tune: Nemesis Tier to re-enable")
        return false
    end
    if currentLevel:find("^TUT_") then
        log("nemesis:", channel, "gate: tutorial level", currentLevel) return false
    end
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if not host or host == "" then return false end
    -- Upkeep runs on EVERY attempt (before the tier/location/active checks): the
    -- per-level budget roll and the pity transition must happen even on tiers/channels
    -- that refuse here (Easy disables exploration - without this the pity counter would
    -- never see a combat-free level).
    nemTrigUpkeep(host)
    local spec = nemTierSpec()
    if (channel == "ambush" or channel == "exploration") and not spec.ambush then
        log("nemesis:", channel, "gate: out-of-combat channels disabled on tier", spec.name)
        return false
    end
    -- Shared wild-rules pipeline (Common.lua); P1 stopgap. Missing helper is a
    -- fail-closed automatic gate, not permission to skip location safety.
    if type(ChaosLocationGate) ~= "function" then
        log("nemesis:", channel, "gate: location helper unavailable")
        return false
    end
    local okLoc, locReason = ChaosLocationGate(host, currentLevel, { anyCrime = true })
    if not okLoc then
        log("nemesis:", channel, "gate: location -", locReason)
        return false
    end
    if next(NEM_ACTIVE) ~= nil then
        log("nemesis:", channel, "gate: a nemesis party is already active")
        return false
    end
    if NEM_TRIG.spent >= NEM_TRIG.budget then
        log("nemesis:", channel, "gate: level budget spent (", NEM_TRIG.spent,
            "/", NEM_TRIG.budget, ")") return false
    end
    if (channel == "ambush" or channel == "exploration") and NEM_TRIG.ambushUsed then
        log("nemesis:", channel, "gate: out-of-combat slot already used")
        return false
    end
    if channel == "crash" and NEM_TRIG.crashUsed then return false end
    local prog, _, _, _, err = xpProgress(host)
    if not prog then
        log("nemesis:", channel, "gate: XP progress unreadable", err or "unknown reason")
        return false
    end
    local need = NEM_TRIG.spent == 0 and NEM_XP_GATE_1 or NEM_XP_GATE_2
    if prog < need then
        log("nemesis:", channel, "gate: XP progress below", need,
            string.format("(actual %.1f%%)", prog * 100))
        return false
    end
    return true, host
end

local function nemTriggerSpend(channel)
    if channel ~= "ambush" and channel ~= "exploration" and channel ~= "crash" then
        log("nemesis: unknown trigger channel refused:", tostring(channel))
        return
    end
    NEM_TRIG.spent = NEM_TRIG.spent + 1
    if pityOwed() > 0 then   -- a real spawn pays the pity debt
        nemPityOwed = 0
        pityLedgerWrite()
    end
    if channel == "crash" then
        NEM_TRIG.crashUsed = true
    else
        NEM_TRIG.ambushUsed = true   -- shared out-of-combat slot (legacy ledger field)
    end
    trigLedgerWrite()   -- persist at once: save+load must not refund the spend
    log("nemesis:", channel, "trigger spent (", NEM_TRIG.spent, "/",
        NEM_TRIG.budget, " this level )")
end

local function nemCrash(combatId, forced)
    if forced then
        local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
        if not host or host == "" then log("nemesis: crash: no host") return end
        log("nemesis: CRASH (console force) into", combatId)
        spawnParty(host, hostLevel(host), nil, true)
        return
    end
    local ok, host = nemTriggerGate("crash")
    if not ok then return end
    if MonotonicMs() < nemSessionMs + NEM_LOAD_QUIET_MS then
        log("nemesis: crash gate: load grace (restored fight?)") return
    end
    local okI, inC = pcall(Osi.IsInCombat, host)
    if not okI or inC ~= 1 then
        log("nemesis: crash gate: host not in combat") return
    end
    nemTriggerSpend("crash")
    log("nemesis: CRASH into combat", combatId,
        "- party joins in round 1; CHAOS_Spawn tag suppresses further waves")
    spawnParty(host, hostLevel(host), nil, false)
end

-- nemAmbush is the legacy waiting-party variable for BOTH exploration variants.
-- Old sim/save fixtures have no kind field; default them to the original ambush.
local function nemWaitingKind()
    if not nemAmbush then return nil end
    return nemAmbush.kind or "ambush"
end

local function nemWaitingIsAmbush()
    return nemWaitingKind() == "ambush"
end

local function nemWaitingSpendChannel()
    return nemWaitingIsAmbush() and "ambush" or "exploration"
end

-- Ambush state helpers (vanilla _Global_Ambush.txt idiom, ported to SE Lua) ------
-- Hide: AMBUSHING + INVISIBLE statuses (duration -1 = permanent, force 1) and
-- CanJoinCombat 0, so a waiting party is unseeable and cannot be dragged into
-- unrelated fights. Applied at spawn to every living member.
local function nemAmbushHide(members)
    for _, guid in ipairs(members) do
        local okD, dead = pcall(Osi.IsDead, guid)
        if not (okD and (dead == 1 or dead == true)) then
            local okA, errA = pcall(Osi.ApplyStatus, guid, NEM_AMBUSH_STATUS, -1, 1, guid)
            local okI, errI = pcall(Osi.ApplyStatus, guid, NEM_AMBUSH_INVIS, -1, 1, guid)
            local okC, errC = pcall(Osi.SetCanJoinCombat, guid, 0)
            log("nemesis: ambush hide", guid, "AMBUSHING", okA and "sent" or ("threw: " .. tostring(errA)),
                "INVISIBLE", okI and "sent" or ("threw: " .. tostring(errI)),
                "canJoin0", okC and "sent" or ("threw: " .. tostring(errC)))
        end
    end
end

-- Drop the ambush statuses. keepAmbushing=true mirrors vanilla's perception
-- reveal (PROC_RequestRevealAmbush): INVISIBLE off, AMBUSHING kept - spotted but
-- still waiting. false mirrors launch/cancel (PROC_RequestLaunchAmbush /
-- scene-interrupt): both off. CanJoinCombat is NOT touched here: the re-enable
-- belongs to nemAggroMembers (018-24: never re-issue join requests for a member
-- already fighting), and a blown ambush whose host is not in combat keeps the
-- survivors out of unrelated fights.
local function nemAmbushDrop(members, keepAmbushing)
    for _, guid in ipairs(members) do
        pcall(Osi.RemoveStatus, guid, NEM_AMBUSH_INVIS, guid)
        if not keepAmbushing then
            pcall(Osi.RemoveStatus, guid, NEM_AMBUSH_STATUS, guid)
        end
    end
end

-- RollResult handler (registered at the bottom): passive Perception detect roll.
local function nemRollResult(eventName, roller, subject, resultType, isActiveRoll, criticality)
    if tostring(eventName) ~= NEM_DETECT_EVENT then return end
    if not nemAmbush or not nemWaitingIsAmbush() then
        log("nemesis: detect RollResult with no waiting hidden ambush - ignored")
        return
    end
    if nemAmbush.revealed then return end   -- a second in-flight roll result: already spotted
    local success = tonumber(resultType) == 1   -- vanilla handlers all branch _Result != 1 = failure
    log("nemesis: ambush detect roll", success and "SUCCESS" or "FAILED",
        "(resultType", tostring(resultType) .. ")", "roller", tostring(roller))
    if success then
        nemAmbush.revealed = true
        nemAmbushDrop(nemAmbush.members, true)
        log("nemesis: ambush SPOTTED - perception success; ambushers visible, still waiting")
    end
end

-- 1 s detect poll: the 15 s heartbeat is too coarse - a walking host crosses the
-- whole detect band between ticks. Requests the passive Perception roll once per
-- band entry (vanilla trigger-enter idiom); leaving the band by NEM_DETECT_REARM_M
-- re-arms it. No rolls mid-combat. Self-disarms when no ambush is waiting.
local function nemDetectTick(gen)
    if gen ~= nemDetectGen then return end   -- stale chain
    -- A stale detect timer must never turn a visible exploration party into an ambush.
    if not nemAmbush or not nemWaitingIsAmbush() then nemDetectPolling = false return end
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if host and host ~= "" and not nemAmbush.revealed then
        local okP, hx, hy, hz = pcall(Osi.GetPosition, host)
        if okP and type(hx) == "number" then
            local dx, dz = hx - nemAmbush.cx, hz - nemAmbush.cz
            local d2 = dx * dx + dz * dz
            if d2 <= NEM_DETECT_RANGE * NEM_DETECT_RANGE then
                if not nemAmbush.inDetect then
                    local okI, inC = pcall(Osi.IsInCombat, host)
                    if not (okI and (inC == 1 or inC == true)) then
                        nemAmbush.inDetect = true
                        -- vanilla idiom: RequestPassiveRoll(roller, subject, "SkillCheck",
                        -- "Perception", DC, advantage, event) - Act3b_LOW_PhilgravesMansion.txt:838
                        local okR, errR = pcall(Osi.RequestPassiveRoll, host, host,
                            "SkillCheck", "Perception", NEM_DETECT_DC, 0, NEM_DETECT_EVENT)
                        log("nemesis: ambush detect roll requested (host within",
                            NEM_DETECT_RANGE, "m)", okR and "sent" or ("threw: " .. tostring(errR)))
                    end
                end
            elseif d2 > (NEM_DETECT_RANGE + NEM_DETECT_REARM_M) * (NEM_DETECT_RANGE + NEM_DETECT_REARM_M) then
                nemAmbush.inDetect = false   -- left the band: re-entry rolls again
            end
        end
    end
    pcall(Ext.Timer.WaitForRealtime, NEM_DETECT_POLL_MS, function () nemDetectTick(gen) end)
end

local function nemDetectEnsure()
    if nemDetectPolling then return end
    nemDetectPolling = true
    nemDetectGen = nemDetectGen + 1
    local gen = nemDetectGen
    pcall(Ext.Timer.WaitForRealtime, NEM_DETECT_POLL_MS, function () nemDetectTick(gen) end)
end

-- Spawn either exploration variant 30-40 m out; both stay put until the host
-- comes within NEM_AGGRO_RANGE (aggro handled by the heartbeat). The centre comes
-- from Wild.lua's exported WildFindSpot: WALKABLE *and* REACHABLE from the host
-- (the v3.113 pocket guard) - the obs #018-8 Grimjaw fix at the source. Automatic
-- channel: no pathable spot -> skip this heartbeat (budget is NOT spent before
-- aggro). Forced console route: the raw bearing is still an exact-validation
-- candidate; if rejected, spawnParty uses the host as a safe test-spawn fallback.
local function nemExplorationSpawnAt(host, forced, channel)
    if channel ~= "explore" and channel ~= "ambush" then
        log("nemesis: exploration: unknown variant refused:", tostring(channel))
        return
    end
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then
        log("nemesis:", channel, "host position unreadable") return
    end
    local cx, cy, cz
    if type(WildFindSpot) == "function" then
        local vx, vy, vz = WildFindSpot(px, py, pz, host,
                                        NEM_AMBUSH_MIN_M, NEM_AMBUSH_MAX_M,
                                        NEM_AMBUSH_SPOT_TRIES,
                                        { crime = true, force = forced, label = "nemesis" })
        if vx then
            cx, cy, cz = vx, vy, vz
        elseif forced then
            log("nemesis:", channel, "no pathable spot - FORCED raw-bearing candidate")
            local ang = math.random() * 2 * math.pi
            local dist = rand(NEM_AMBUSH_MIN_M, NEM_AMBUSH_MAX_M)
            cx, cy, cz = px + math.cos(ang) * dist, py, pz + math.sin(ang) * dist
        else
            log("nemesis:", channel, "no pathable spot - skip heartbeat, retry later")
            return
        end
    else
        -- WildFindSpot unavailable: raw bearing candidate (exact validation,
        -- when present, still applies; one-time log)
        if not nemRawBearingWarned then
            nemRawBearingWarned = true
            log("nemesis:", channel, "WildFindSpot unavailable - raw bearing candidate")
        end
        local ang = math.random() * 2 * math.pi
        local dist = rand(NEM_AMBUSH_MIN_M, NEM_AMBUSH_MAX_M)
        cx, cy, cz = px + math.cos(ang) * dist, py, pz + math.sin(ang) * dist
    end
    local spawned, actualX, actualY, actualZ =
        spawnParty(host, hostLevel(host), nil, forced, cx, cy, cz)
    if #spawned > 0 then
        nemAmbush = { members = spawned, cx = actualX or cx,
                      cy = actualY or cy, cz = actualZ or cz, forced = forced,
                      kind = channel, revealed = channel ~= "ambush", inDetect = false }
        if channel == "ambush" then
            nemAmbushHide(spawned)   -- AMBUSHING + INVISIBLE + CanJoinCombat 0
            nemDetectEnsure()
            log("nemesis: AMBUSH spawned", #spawned, "at (",
                string.format("%.0f", actualX or cx), ",", string.format("%.0f", actualZ or cz),
                ") - hidden; detect roll at", NEM_DETECT_RANGE, "m, aggro at", NEM_AGGRO_RANGE,
                "m; budget spends on aggro")
        else
            -- Visible exploration deliberately has no hide statuses, CanJoinCombat 0,
            -- detect timer or Perception roll. Proximity aggro is shared with ambush.
            log("nemesis: EXPLORE spawned", #spawned, "at (",
                string.format("%.0f", actualX or cx), ",", string.format("%.0f", actualZ or cz),
                ") - visible; aggro at", NEM_AGGRO_RANGE,
                "m; budget spends on aggro")
        end
    end
end

local function nemExplorationSpawn(forced, forcedChannel)
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if not host or host == "" then log("nemesis: exploration: no host") return end
    local channel = forcedChannel
    if not forced then
        -- Shared gates run BEFORE the variant roll: crime/location, active party,
        -- budget, XP, load grace, camp quiet and combat state do not consume odds.
        local ok, h = nemTriggerGate("exploration")
        if not ok then return end
        host = h
        if MonotonicMs() < nemSessionMs + NEM_LOAD_QUIET_MS then
            log("nemesis: exploration gate: load grace") return
        end
        if MonotonicMs() < nemCampQuietUntil then
            log("nemesis: exploration gate: camp quiet window") return
        end
        local okI, inC = pcall(Osi.IsInCombat, host)
        if okI and inC == 1 then
            log("nemesis: exploration gate: host in combat") return
        end
        local roll = rand(1, 100)
        channel = roll <= NEM_AMBUSH_CHANCE_PERCENT and "ambush" or "explore"
        log("nemesis: exploration roll", roll, "->", channel,
            "(ambush chance", NEM_AMBUSH_CHANCE_PERCENT .. "%)")
    end
    nemExplorationSpawnAt(host, forced, channel or "explore")
end

-- 018-18: engine retaliation can leave only the attacked member (or a nearby
-- subset) in combat. Use one helper for both engagement paths so the whole
-- living nemesis party enters the fight, not just the provoked member.
-- 018-24: SetHostileAndEnterCombat alone can leave distant members out. For a
-- member outside combat, explicitly enable joining and issue the proven
-- EnterCombat request too. Do not add a new join request for a member already
-- fighting: an unrelated nemesis/wild brawl must not be pulled onto the player.
local function nemAggroMembers(host, members)
    for _, guid in ipairs(members) do
        local okD, dead = pcall(Osi.IsDead, guid)
        if not (okD and (dead == 1 or dead == true)) then
            local okI, inC = pcall(Osi.IsInCombat, guid)
            local alreadyInCombat = okI and (inC == 1 or inC == true)
            local okF, errF = pcall(Osi.SetFaction, guid, EVIL)
            local okJ, errJ = false, "skipped (already in combat)"
            if not alreadyInCombat then
                if type(Osi.SetCanJoinCombat) ~= "nil" then
                    okJ, errJ = pcall(Osi.SetCanJoinCombat, guid, 1)
                else
                    errJ = "absent"
                end
            end
            local okH, errH = pcall(Osi.SetHostileAndEnterCombat, EVIL, HERO, guid, host)
            local okE, errE = false, "skipped (already in combat)"
            if not alreadyInCombat then
                if type(Osi.EnterCombat) ~= "nil" then
                    okE, errE = pcall(Osi.EnterCombat, guid, host)
                else
                    errE = "absent"
                end
            end
            log("nemesis: aggro order", guid,
                "faction", okF and "sent" or ("threw: " .. tostring(errF)),
                "combat", okH and "sent" or ("threw: " .. tostring(errH)),
                "canJoin", okJ and "sent" or tostring(errJ),
                "enter", okE and "sent" or tostring(errE))
        end
    end
end

local function nemAmbushHeartbeat()
    -- Legacy function name: this heartbeat owns BOTH waiting exploration variants.
    -- v4.8.1: flipping the tier knob to Off cancels a WAITING (unengaged) party on the
    -- next heartbeat - it was never engaged, so it despawns cleanly and no budget is
    -- spent (exploration budget spends on aggro). An ACTIVE party (already fighting)
    -- is deliberately left alone: a mid-combat despawn would break the fight, and the
    -- usual disengage/TTL cleanup owns it once the player leaves combat.
    if nemTierOff() and nemAmbush then
        local members = nemAmbush.members
        local kind = nemWaitingKind()
        if kind == "ambush" then
            nemAmbushDrop(members, false)   -- hidden variant: drop both statuses
        end
        local n = 0
        for _, guid in ipairs(members) do
            FLEE_ARMED[guid] = nil
            NEM_ACTIVE[guid] = nil
            local okD, dead = pcall(Osi.IsDead, guid)
            if not (okD and (dead == 1 or dead == true)) then
                pcall(Osi.SetOnStage, guid, 0)
                n = n + 1
            end
        end
        nemAmbush = nil
        if next(NEM_ACTIVE) == nil then nemPartySince = 0 end
        log("nemesis: tier Off - waiting", kind, "party cancelled,", n,
            "living member(s) despawned (no budget spent)")
    end
    -- Shared proximity aggro for visible exploration and hidden ambush.
    if nemAmbush then
        local aggroed = false
        local kind = nemWaitingKind()
        local spendChannel = nemWaitingSpendChannel()
        local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
        if host and host ~= "" then
            local okP, hx, hy, hz = pcall(Osi.GetPosition, host)
            if okP and type(hx) == "number" then
                local dx, dz = hx - nemAmbush.cx, hz - nemAmbush.cz
                if dx * dx + dz * dz <= NEM_AGGRO_RANGE * NEM_AGGRO_RANGE then
                    -- Owner spending rule: either exploration variant counts when
                    -- ENGAGED, not at spawn; an unengaged timeout leaves budget intact.
                    if not nemAmbush.forced then nemTriggerSpend(spendChannel) end
                    if kind == "ambush" then
                        nemAmbushDrop(nemAmbush.members, false)   -- launch: drop both statuses
                    end
                    nemAggroMembers(host, nemAmbush.members)
                    log("nemesis:", kind, "AGGRO - host within", NEM_AGGRO_RANGE, "m")
                    nemAmbush = nil
                    aggroed = true
                end
            end
        end
        if not aggroed then
            -- owner 2026-12-20 (obs #018-9, owner chose "implement the
            -- check"): a waiting party can become ENGAGED without our aggro
            -- code firing - dragged into another group's fight, or provoked
            -- by the player attacking a member (the engine's retaliation
            -- turns them hostile on the player). Such a party must not stay
            -- "waiting": spend the budget (automatic channel only; forced
            -- console routes never spend) and clear the waiting state so the
            -- disengage cleanup can despawn the living members when the
            -- player next leaves combat. One IsInCombat check covers both
            -- engagement sources; our proximity aggro above keeps precedence
            -- when the host is close. 018-18 adds explicit whole-party aggro
            -- on this player-provoked path as well, but only while the host is
            -- itself in combat: a nemesis/wild brawl must stay a brawl.
            for _, guid in ipairs(nemAmbush.members) do
                local okI, inC = pcall(Osi.IsInCombat, guid)
                if okI and (inC == 1 or inC == true) then
                    if not nemAmbush.forced then nemTriggerSpend(spendChannel) end
                    -- Hidden ambush blown: vanilla scene-interrupt makes everyone
                    -- visible. Visible exploration needs no status removal.
                    if kind == "ambush" then nemAmbushDrop(nemAmbush.members, false) end
                    if host and host ~= "" then
                        local okH, hostInC = pcall(Osi.IsInCombat, host)
                        if okH and (hostInC == 1 or hostInC == true) then
                            nemAggroMembers(host, nemAmbush.members)
                        else
                            log("nemesis:", kind, "engagement host not in combat - leaving other-group fight alone")
                        end
                    else
                        log("nemesis:", kind, "engagement host unavailable - group aggro skipped")
                    end
                    log("nemesis:", kind, "party engaged by others/player (member in combat) - treating as engaged")
                    nemAmbush = nil
                    break
                end
            end
        end
    end
    nemExplorationSpawn(false)
    pcall(Ext.Timer.WaitForRealtime, NEM_HEARTBEAT_MS, nemAmbushHeartbeat)
end

-- ---------------------------------------------------------------------------
-- Player-disengage cleanup (owner 2026-12-20, obs #018-8 playtest):
-- when the player party gets OUT of combat (fleeing etc.), any LIVING nemesis
-- members vanish on the spot. Playtest rationale: the last survivor can end up
-- somewhere the player can never reach (obs #018-8: Grimjaw spawned outside
-- the walkable area during an ambush - "No path" forever), and while any
-- member is in NEM_ACTIVE the one-party-at-a-time gate blocks EVERY future
-- trigger (the log shows the ambush gate still blocked after COMBAT ENDED).
-- The per-level budget already accounts for future appearances, so fleeing is
-- a valid strategy (owner decision: despawn is fine, no budget refund).
-- Dead members are SKIPPED: their resurrect->flee->despawn chain owns them
-- (FLEE_ARMED still holds them until the chain starts). A waiting exploration
-- party (nemAmbush set, not yet aggroed) is also skipped: the player was
-- never engaged by it, and an unrelated fight ending must not cancel it.
-- Detection is a dedicated 1 s poll on the player party's combat state (any
-- DB_Players in combat), not an Osiris CombatEnded listener - obs #018
-- proved load-time Died listeners never fire for our spawns, and crash's
-- CombatStarted delivery is not yet verified in-game either. The poll starts
-- from the CURRENT state, so a load mid-fight cannot fake a transition.
-- SessionLoaded only invalidates the chain and schedules the restart through
-- WaitForRealtime: the first DB_Players read must happen OUTSIDE the
-- SessionLoaded restricted context (GOTCHAS §3).

local NEM_DISENGAGE_POLL_MS = 1000
local nemWasInCombat = false
local nemDisPolling, nemDisPollGen = false, 0

local function playerAnyInCombat()
    for _, player in ipairs(factGuids("DB_Players", 1)) do
        local okI, inC = pcall(Osi.IsInCombat, player)
        if okI and (inC == 1 or inC == true) then return true end
    end
    return false
end

local function nemDisengageTick(gen)
    if gen ~= nemDisPollGen then return end   -- stale timer
    local nowIn = playerAnyInCombat()
    if nemWasInCombat and not nowIn then
        if not nemAmbush then   -- a waiting exploration party was never engaged
            local n = 0
            for guid in pairs(NEM_ACTIVE) do
                local okD, dead = pcall(Osi.IsDead, guid)
                if not (okD and (dead == 1 or dead == true)) then
                    -- alive (or gone): vanish + drop from both registries;
                    -- dead ones are left to their own flee chain
                    FLEE_ARMED[guid] = nil
                    NEM_ACTIVE[guid] = nil
                    pcall(Osi.SetOnStage, guid, 0)
                    n = n + 1
                end
            end
            if n > 0 then
                log("nemesis: player left combat -", n,
                    "living member(s) despawned (dead ones finish their flee chain)")
            end
        end
    end
    if next(NEM_ACTIVE) == nil then nemPartySince = 0 end
    -- last-resort sweeper (owner 2026-12-20): a party stuck in ANY blocked
    -- state while the PLAYER is out of combat is cleared after the TTL, so
    -- the one-party gate reopens. A long ACTIVE fight is never swept. Dead
    -- members keep their bodies to the flee chain / engine reap; the
    -- registries are cleared for ALL so the gate cannot stay blocked.
    if nemPartySince > 0 and not nowIn
       and MonotonicMs() - nemPartySince > NEM_PARTY_TTL_MS then
        nemAmbush = nil   -- a waiting exploration party also times out (unengaged: no spend)
        local n = 0
        for guid in pairs(NEM_ACTIVE) do
            local okD, dead = pcall(Osi.IsDead, guid)
            FLEE_ARMED[guid] = nil
            NEM_ACTIVE[guid] = nil
            if not (okD and (dead == 1 or dead == true)) then
                pcall(Osi.SetOnStage, guid, 0)
            end
            n = n + 1
        end
        nemPartySince = 0
        log("nemesis: party TTL (", NEM_PARTY_TTL_MS / 60000,
            "min) expired out of combat - cleared ", n, " member(s); gate reopened")
    end
    nemWasInCombat = nowIn
    pcall(Ext.Timer.WaitForRealtime, NEM_DISENGAGE_POLL_MS,
          function () nemDisengageTick(gen) end)
end

local function nemDisengageEnsure()
    if nemDisPolling then return end
    nemDisPolling = true
    nemDisPollGen = nemDisPollGen + 1
    nemWasInCombat = playerAnyInCombat()   -- start from CURRENT state
    local gen = nemDisPollGen
    pcall(Ext.Timer.WaitForRealtime, NEM_DISENGAGE_POLL_MS,
          function () nemDisengageTick(gen) end)
end

-- ---------------------------------------------------------------------------
-- Reputation probe (owner 2026-12-18): a dead CHAOST body cost -20 faction
-- reputation, while dozens of wild/reinforcement humanoid kills showed none.
-- Sources: the CHAOST race_gender DONORS include Guard templates (Duergar
-- Guard, Asmodeus Guard, Githyanki Guard, HalfOrc Guard — faction-bearing),
-- and the CHAOS_DB Humanoid pool (365 entries) shares the very same templates,
-- so the cost is a template/faction + context effect, NOT a spawn-path effect.
-- !chaos_nemesis reptest [probe|evil]
--   spawns THREE bodies around the host and probes faction/reputation reads:
--     chaost    - a CHAOST class-build body (the nemesis/fleetest route)
--     poolguard - the vanilla Duergar Guard Melee template straight from the
--                 pool (the same template CHAOST uses as its dwarf_f donor)
--     wolf      - negative control: a beast, expected to cost NO reputation
--   obs #018-4 RESULT: Osi.GetFaction WORKS (returns "Name guid"); every
--   CreateAtObject spawn WITHOUT SetFaction reads Neutral NPC_cfb709b3-...,
--   whatever the template; entity.Faction exists (SummonOwner, field_0,
--   field_18, field_8); no reputation getter/component among candidates.
--   'evil' mode A/B tests whether SetFaction(EVIL) changes the kill's
--   reputation outcome (the mod's own runtime route - no new templates).
--   All Osiris faction/reputation calls are pcall-guarded CANDIDATES — their
--   existence and signatures are unknown on this build, which is what the
--   probe maps. Owner kills the bodies, watches for floating reputation
--   text, then runs 'reptest probe' to re-read host + all guids.

local REPTEST_POOL_GUARD = "Dwarves_Female_Duergar_Guard_Melee_94f7da13-e289-494b-9889-166614e3fc6f"
local REPTEST_WOLF = "BASE_Quadruped_Beast_Wolf_c0397a46-1a13-4672-950a-f41956866e27"
local REPTEST_GUIDS = {}   -- label -> guid, for 'reptest probe' re-reads

local FACTION_FNS = { "GetFaction", "GetCharacterFaction", "GetFactionFromCharacter",
                      "GetFactionReputation", "GetReputation" }
local FACTION_COMPS = { "Faction", "FactionComponent", "Reputation",
                        "ReputationComponent" }

local function repProbe(tag, guid)
    if not guid or guid == "" then log("reptest probe:", tag, "no guid") return end
    log("reptest probe:", tag, guid)
    -- obs #018-5: the post-kill probe still read every body fine (no [DEAD]
    -- tag in entity.Faction.field_0) - death was UNCONFIRMED. IsDead is now
    -- logged every round so the log itself settles "did the kill register".
    local okD, dead = pcall(Osi.IsDead, guid)
    log("reptest probe:", tag, "Osi.IsDead ->",
        okD and tostring(dead) or ("threw: " .. tostring(dead)))
    for _, nm in ipairs(FACTION_FNS) do
        local fn = Osi[nm]
        if type(fn) ~= "nil" then
            local ok, res = pcall(fn, guid)
            log("reptest probe:", tag, "Osi." .. nm,
                ok and ("-> " .. tostring(res)) or ("threw: " .. tostring(res)))
        else
            log("reptest probe:", tag, "Osi." .. nm, "absent")
        end
    end
    local okE, ent = pcall(Ext.Entity.Get, guid)
    if okE and ent then
        for _, comp in ipairs(FACTION_COMPS) do
            local okC, v = pcall(function () return ent[comp] end)
            log("reptest probe:", tag, "entity." .. comp,
                okC and type(v) or ("threw: " .. tostring(v)))
            if okC and type(v) ~= "nil" then
                -- obs #018-4: the keys-only dump told us the SHAPE
                -- (SummonOwner, field_0, field_18, field_8) - the VALUES are
                -- the authoritative runtime read (GetFaction can be stale
                -- after SetFaction, Wild.lua note), so dump key=value pairs.
                local okK, dump = pcall(function ()
                    local out = {}
                    for k, val in pairs(v) do
                        out[#out + 1] = tostring(k) .. "=" .. tostring(val)
                    end
                    return table.concat(out, " ")
                end)
                if okK and type(dump) == "string" and dump ~= "" then
                    log("reptest probe:", tag, "entity." .. comp .. " fields: ", dump)
                end
            end
        end
    end
end

local function reptestSpawn(host, tpl, ox, oy, label)
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then return nil end
    local okC, mob = pcall(Osi.CreateAtObject, tpl, host, 1, 0, "", 1)
    if not okC or not mob or mob == "" then
        log("reptest: CreateAtObject FAILED for", label, "-", tostring(mob))
        return nil
    end
    pcall(Osi.AppearAtPosition, mob, px + ox, py + oy, pz, 0, "", "", 0)
    pcall(Osi.SetCanFight, mob, 0)   -- passive: the owner does the killing
    REPTEST_GUIDS[label] = mob
    log("reptest: spawned", label, tpl, "->", mob)
    return mob
end

local function reptest(arg)
    if arg == "probe" then
        local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
        if host and host ~= "" then repProbe("host", host) end
        for tag, guid in pairs(REPTEST_GUIDS) do repProbe(tag, guid) end
        return
    end
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if not host or host == "" then log("reptest: no host character") return end
    local base = hostLevel(host)
    local entry = teamEntry and teamEntry("melee_dps", base, nil) or nil
    if not entry then log("reptest: no melee_dps template at level", base) return end
    reptestSpawn(host, entry.id, 2, 0, "chaost")
    reptestSpawn(host, REPTEST_POOL_GUARD, -2, 0, "poolguard")
    reptestSpawn(host, REPTEST_WOLF, 0, 2, "wolf")
    -- 'reptest evil': assign the proven EVIL faction to chaost + poolguard
    -- (wolf stays the neutral control). SetFaction is the mod's own runtime
    -- route (Wild.lua/Chaos.lua) - this tests whether faction assignment
    -- changes the kill's reputation outcome, with NO new templates.
    if arg == "evil" then
        local evilFac = (type(EVIL) == "string" and EVIL)
            or "Evil_4be9261a-e481-8d9d-3528-f36956a19b17"
        pcall(Osi.SetFaction, REPTEST_GUIDS.chaost, evilFac)
        pcall(Osi.SetFaction, REPTEST_GUIDS.poolguard, evilFac)
        log("reptest: SetFaction(EVIL) sent for chaost + poolguard; wolf = neutral control")
    end
    repProbe("host", host)
    for tag, guid in pairs(REPTEST_GUIDS) do repProbe(tag, guid) end
    -- obs #018-4 / Wild.lua note: GetFaction can be STALE right after
    -- SetFaction - re-probe after 2 s so the log shows both readings plus
    -- the entity.Faction field VALUES.
    pcall(Ext.Timer.WaitForRealtime, 2000, function ()
        for tag, guid in pairs(REPTEST_GUIDS) do repProbe(tag .. "-2s", guid) end
    end)
    log("reptest: kill all three and watch for floating reputation text,",
        "then '!chaos_nemesis reptest probe' to re-read host + guids")
end

-- obs #018 test saves can hold pre-fix members; reset gives a clean roster.
local function nemesisReset()
    loadRoster()
    roster = {}
    saveRoster()
    NEM_ACTIVE = {}
    FLEE_ARMED = {}
    nemPartySince = 0
    -- also clear the per-level trigger state so test saves get a fresh budget
    if LedgerWrite then LedgerWrite(NEM_TRIG_LEDGER, {}, 4, 256) end
    NEM_TRIG.level, NEM_TRIG.budget, NEM_TRIG.spent = 0, 0, 0
    NEM_TRIG.ambushUsed, NEM_TRIG.crashUsed = false, false
    log("nemesis: roster + trigger state RESET - ledgers cleared (fresh core + budget)")
end

Ext.RegisterConsoleCommand("chaos_nemesis", function (cmd, sub, arg)
    sub = tostring(sub or "status"):lower()
    if sub == "probe" then
        if arg == "join" then nemJoinProbe()
        elseif arg == "group" then nemGroupProbe()
        else nemesisProbe() end
        return
    end
    if sub == "fleetest" then fleetest(arg) return end
    if sub == "reptest" then reptest(arg) return end
    if sub == "trigger" then
        if arg == "explore" then nemExplorationSpawn(true, "explore") return end
        if arg == "ambush" then nemExplorationSpawn(true, "ambush") return end
        if arg == "crash" then nemCrash("console", true) return end
        local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
        if nemTierOff() then   -- v4.8.1: no upkeep while the team is switched off
            log("nemesis: team DISABLED (tier Off) - trigger state frozen (no upkeep);",
                "flip Chaos Tune: Nemesis Tier to re-enable")
        elseif host and host ~= "" then nemTrigUpkeep(host) end
        local prog, cur, requirement, total, err = xpProgress(host)
        local xp = "unreadable"
        if prog then
            xp = string.format("%.0f/%.0f (%.1f%%, total %.0f)",
                cur, requirement, prog * 100, total)
        elseif err then
            xp = xp .. " (" .. err .. ")"
        end
        log("nemesis trigger state: level", NEM_TRIG.level, "budget", NEM_TRIG.budget,
            "spent", NEM_TRIG.spent, "explorationUsed", tostring(NEM_TRIG.ambushUsed),
            "crashUsed", tostring(NEM_TRIG.crashUsed), "xp", xp)
        if nemAmbush then
            log("nemesis: waiting", nemWaitingKind(), "party -", #nemAmbush.members,
                "member(s), revealed", tostring(nemAmbush.revealed),
                "inDetect", tostring(nemAmbush.inDetect),
                "forced", tostring(nemAmbush.forced))
        else
            log("nemesis: no waiting exploration party")
        end
        local spec = nemTierSpec()
        log("nemesis: tier", spec.name, "(knob index", nemTier() .. ")",
            "bump", tostring(spec.bump), "budget", spec.budget[1] .. "-" .. spec.budget[2],
            "ambush", tostring(spec.ambush), "pity owed", pityOwed())
        return
    end
    if sub == "reset" then nemesisReset() return end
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
    -- load-time Died listener kept as belt-and-suspenders (obs #018-2: it did
    -- not fire for our spawns either — the IsDead poll is the working path)
    Ext.Osiris.RegisterListener("Died", 1, "after", disarmAndFlee)
    -- phase-2 trigger channels: crash on CombatStarted; any camp event
    -- refreshes the ambush quiet window (v3.35 pattern, any character)
    Ext.Osiris.RegisterListener("CombatStarted", 1, "after", function (combatId)
        nemCrash(combatId, false)
    end)
    Ext.Osiris.RegisterListener("TeleportedToCamp", 1, "after", function ()
        nemCampQuietUntil = MonotonicMs() + NEM_CAMP_QUIET_MS
    end)
    Ext.Osiris.RegisterListener("TeleportedFromCamp", 1, "after", function ()
        nemCampQuietUntil = MonotonicMs() + NEM_CAMP_QUIET_MS
    end)
    Ext.Events.SessionLoaded:Subscribe(function ()
        roster = nil        -- a load can be a different save: drop the cached roster
        NEM_ACTIVE = {}
        FLEE_ARMED = {}     -- guids of the previous session are invalid
        nemPartySince = 0   -- TTL anchor of the previous session
        NEM_TRIG.level = 0  -- force the next upkeep to restore from the ledger
        fleePolling = false
        fleePollGen = fleePollGen + 1   -- invalidate any pending poll timer
        nemAmbush = nil     -- previous session's exploration guids are invalid
        nemDetectPolling = false   -- invalidate the detect-poll chain with it
        nemDetectGen = nemDetectGen + 1
        nemPityOwed = nil   -- pity ledger is per-save: re-read lazily on next upkeep
        nemSessionMs = MonotonicMs()
        -- disengage poll: invalidate the old chain; restart through a short
        -- realtime timer so the first DB_Players read happens OUTSIDE the
        -- SessionLoaded restricted context (GOTCHAS §3)
        nemDisPolling = false
        nemDisPollGen = nemDisPollGen + 1
        pcall(Ext.Timer.WaitForRealtime, 1000, nemDisengageEnsure)
        pcall(Ext.Timer.WaitForRealtime, NEM_HEARTBEAT_MS, nemAmbushHeartbeat)
    end)
end)

-- 018-19: Osiris reports failed combat joins as a separate event. Keep this
-- registration isolated so an unsupported event cannot disable the other listeners.
local okEnterFailed, errEnterFailed = pcall(Ext.Osiris.RegisterListener,
    "EnterCombatFailed", 2, "after", function (left, right)
        log("nemesis: EnterCombatFailed", left, right)
    end)
log("nemesis: EnterCombatFailed listener",
    okEnterFailed and "registered" or ("threw: " .. tostring(errEnterFailed)))

-- Ambush detect: passive Perception roll results. RollResult arity 6
-- (story_header.div:1191): (EventName, Roller, RollSubject, ResultType,
-- IsActiveRoll, Criticality). Isolated pcall like EnterCombatFailed above.
local okRollResult, errRollResult = pcall(Ext.Osiris.RegisterListener, "RollResult", 6, "after",
    function (eventName, roller, subject, resultType, isActiveRoll, criticality)
        nemRollResult(eventName, roller, subject, resultType, isActiveRoll, criticality)
    end)
log("nemesis: RollResult listener",
    okRollResult and "registered" or ("threw: " .. tostring(errRollResult)))

log("Nemesis.lua loaded (roster + forced spawn + XP-paced explore/ambush/crash triggers + disengage cleanup)")

-- v4.2 DESPAWN-ALL SWITCH export (docs/despawn-all-switch.md section 8) -------------------
-- Read-only collection shared by the despawn sweep and !chaos_log. Keep this as the ONE
-- collection of active roster + waiting exploration + armed flee GUIDs; the sweep must collect
-- BEFORE resetting (the reset clears the tables), and disarm before any deletion so the
-- death->resurrect->flee chain cannot resurrect a member the orchestrator just deleted.
function NemesisGuidsSnapshot()
    local out = {}
    for guid in pairs(NEM_ACTIVE) do out[#out + 1] = tostring(guid) end
    if nemAmbush and type(nemAmbush.members) == "table" then
        for _, guid in ipairs(nemAmbush.members) do out[#out + 1] = tostring(guid) end
    end
    for guid in pairs(FLEE_ARMED) do out[#out + 1] = tostring(guid) end
    return out
end

-- Sweep + FULL reset. After the reset the nemesis system re-arms fresh on its next trigger
-- roll (budget and ledgers cleared) - this switch RESETS the nemesis, it does not disable it.
function NemesisSweepReset()
    local out = NemesisGuidsSnapshot()
    nemAmbush = nil           -- nemesisReset does not clear the waiting exploration party
    nemesisReset()            -- disarms FLEE_ARMED/NEM_ACTIVE/nemPartySince + clears ledgers
    log("nemesis: despawn-all disarmed", #out, "member guid(s); roster + trigger reset")
    return out
end
