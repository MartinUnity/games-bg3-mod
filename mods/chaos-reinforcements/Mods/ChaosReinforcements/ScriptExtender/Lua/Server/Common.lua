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
function Announce(text)
    if Channels and Channels.Announce then
        local ok, err = pcall(function () Channels.Announce:Broadcast(tostring(text)) end)
        if not ok then log("announce broadcast failed:", tostring(err)) end
    end
    log("announce:", text)
end

-- The E8b-proven hostile faction pair (verbatim; GetFaction(host) returns per-player
-- factions and the Evil_fb046e51 pair is inert - see docs/spawn-chains.md sec.3.1.2).
EVIL = "Evil_4be9261a-e481-8d9d-3528-f36956a19b17"
HERO = "Hero_a1542c81-6895-929e-4522-10ce218bb360"

-- Level-design constants shared between engine and equipment:
SOFT_CAP_LEVEL = 2   -- host level <= this: mob levels never exceed the player's
HEAVY_LEVEL = 5      -- heavy types (below) and heavy armor need this player level
HEAVY_TYPES = { Dragon = true, Giant = true, Celestial = true }
LEVEL_JITTER = 2     -- SetLevel target = hostLevel + rand(-J, +J) above the soft cap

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
-- tag; the wild evil-pack faction is a second, proven channel.
CHAOS_TAG = "CHAOS_Spawn"
WILD_EVIL_FACTION = "Evil NPC_64321d50-d516-b1b2-cfac-2eb773de1ff6"

function tagAsOurs(guid)
    if guid and guid ~= "" then
        local ok, err = pcall(Osi.SetTag, guid, CHAOS_TAG)
        if not ok then log("SetTag threw for", guid, "-", tostring(err)) end
    end
end

-- v3.48.4 (obs #004 "Not Found" humanoids): spawn names are remembered in a savegame-
-- persistent ModVar so a SessionLoaded sweep can re-apply them to mobs that survived a
-- save (their tag persists, but the spawn-time namefix never re-runs on load).
CHAOS_MODULE_UUID = "d5afd252-101b-449b-ae74-c792a73d64ff"
pcall(Ext.Vars.RegisterModVariable, CHAOS_MODULE_UUID, "SpawnNames",
      { Server = true, Client = false, SyncToClient = false })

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

local function nameIsBlank(txt)
    return txt == "" or txt == "Not Found" or txt == "nil" or txt:find("^ResStr_") ~= nil
end

-- re-apply remembered names to persisted spawned mobs whose rendered name is blank
-- (template loca handle not resolving shows as "Not Found" in the UI)
function SweepSpawnNames(tag)
    tag = tag or "sweep"
    pcall(function ()
        local vars = Ext.Vars.GetModVariables(CHAOS_MODULE_UUID)
        local names = type(vars) == "table" and vars.SpawnNames or nil
        if type(names) ~= "table" then return end
        for guid, nm in pairs(names) do
            pcall(function ()
                local okE, ent = pcall(Ext.Entity.Get, guid)
                if not okE or not ent then return end   -- deleted mob - leave it
                local okD, dn = pcall(function () return ent.DisplayName end)
                if not okD or not dn then return end
                local okT, txt = pcall(function () return tostring(dn.Name:Get()) end)
                if not okT then return end
                if nameIsBlank(txt) and type(nm) == "string" and nm ~= "" then
                    pcall(Osi.SetStoryDisplayName, guid, nm)
                    log(tag .. " namefix:", guid, "(" .. txt .. ") ->", nm)
                end
            end)
        end
    end)
end

-- "is this ours?", session-independent: registry first (cheap), then the
-- persistent tag query; a tag hit re-registers the guid so later checks are cheap
function isOurs(guid)
    if guid == nil then return false end
    if isSpawned(guid) then return true end
    local ok, tagged = pcall(Osi.IsTagged, guid, CHAOS_TAG)
    if ok and tonumber(tagged) == 1 then
        markSpawned(guid)
        return true
    end
    return false
end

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
function passesGate(e, base)
    -- v3.48.3 (obs #003): never spawn from *_Player_* root templates - they create
    -- player-flagged characters (a lvl1 "Dwarf Commoner" joined the party mid
    -- recruit-dialog) and carry LevelOverride 1 regardless of party level.
    if e.id and e.id:find("_Player_", 1, true) then return false end
    -- native level gate: a stat block that is natively several levels above the party
    -- (Floating_Head etc.) is out-of-depth even when its hp/ac pass (lvl-7 vs lvl-2 party)
    if e.lvl and e.lvl > base + LEVEL_JITTER then return false end
    local g = GATES[base]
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
    if HEAVY_TYPES[typeName] and base < HEAVY_LEVEL then return nil end
    local out = {}
    for _, e in ipairs(pool) do
        if passesGate(e, base) then out[#out + 1] = e end
    end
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

function pickFrom(typeName, maxCost, base)
    local pool = gatedPool(typeName, base)
    if not pool or #pool == 0 then return nil end
    -- try 20 random picks for one within budget; fall back to cheapest entry
    for _ = 1, 20 do
        local e = pool[math.random(1, #pool)]
        if e.cost <= maxCost then return e end
    end
    local cheapest = pool[1]
    for _, e in ipairs(pool) do if e.cost < cheapest.cost then cheapest = e end end
    return cheapest.cost <= maxCost and cheapest or nil
end

-- leaders are deliberately OUTSIDE the budget: pick from the beefier half of the gated pool
function pickLeaderFrom(typeName, base)
    local pool = gatedPool(typeName, base)
    if not pool or #pool == 0 then return nil end
    local sorted = {}
    for _, e in ipairs(pool) do sorted[#sorted + 1] = e end
    table.sort(sorted, function (a, b) return a.cost < b.cost end)
    local from = math.max(1, math.floor(#sorted / 2) + 1)
    return sorted[math.random(from, #sorted)]
end

-- level math: never above the player's level while they are SOFT_CAP_LEVEL or lower
function targetLevelFor(base)
    if base <= SOFT_CAP_LEVEL then
        return math.max(1, base + math.random(-2, 0))
    end
    return math.max(1, base + math.random(-LEVEL_JITTER, LEVEL_JITTER))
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
        return math.max(1, base + math.min(0, bump or math.random(-1, 0)))
    end
    return math.max(1, math.min(12, base + (bump or math.random(-1, 2))))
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
}

function dominantRaceKey(enemies)
    local counts = {}
    for _, e in ipairs(enemies) do
        local k = RACE_TO_DONOR[e.race]
        if k then counts[k] = (counts[k] or 0) + 1 end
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
