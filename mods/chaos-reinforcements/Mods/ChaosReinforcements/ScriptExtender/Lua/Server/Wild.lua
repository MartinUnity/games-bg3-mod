-- "Chaos Reinforcements" wild encounters module (server side). Ext.Require'd AFTER
-- Common.lua, CreatureDB.lua, Equip.lua, Flavor.lua.
--
-- Owner spec (2026-10-31): random mob groups standing in the world, NOT ambushing:
-- spawned out of sight of the player, they stay put and stay neutral until the player
-- walks close - vigilant players can avoid them entirely. No wandering (backlog).
-- Group sizes: <=80%: 2-6 mobs, no leader; <=98%: +1-4 mobs + 1 leader;
-- >98%: +2-8 mobs + 2 leaders + 1 BOSS (placeholder: a leader with "BOSS " name prefix).
-- While testing this runs ONLY in TUT_* levels (level gate via the LevelLoaded event);
-- safe havens/towns are deferred until we know it works in TUT.

-- Tunables ------------------------------------------------------------------
-- Level gate (owner 2026-10-31): TUT_ EXEMPT (lvl-1 chars too squishy), CRE grove /
-- CMP generic interiors stay exempt (no wilds in towns), WLD_ = anything (player lvl
-- is the only limiter), GOB_ + UND_ enabled but THEMED below. Lua patterns have NO
-- alternation, hence a list.
local WILD_LEVEL_PATTERNS = { "^WLD_" }
-- ^GOB_ and ^UND_ REMOVED 2026-11-02: the real level names (enumerated from Gustav.pak,
-- docs/levels.md) have no such prefixes - goblin camp is WLD_GoblinCamp_D and the
-- underdark levels are WLD_Underdark_*; the old theme gates never fired. Themes below
-- now pattern-match the real names (plain substring find, patterns are NOT anchors).

-- Safe havens (owner 2026-11-02, "no wilds in the Druid Grove / towns"): checked
-- BEFORE WILD_LEVEL_PATTERNS. Grove interior = WLD_DruidSubs_B, grove gate =
-- WLD_BlockerDruidGrove_A, camp = WLD_Campfire_E / WLD_CAMP_*, cinematics = _CIN_,
-- vistas = Vista. NOTE: the grove ENTRANCE courtyard (tieflings, Zevlor) is on
-- WLD_Main_A itself and cannot be carved out by level name - the region discovery
-- logging in the LevelLoaded listener exists to fix that by crime-region next.
local WILD_SAFE_PATTERNS = { "DruidGrove", "DruidSubs", "Campfire", "_CIN_", "^WLD_CAMP_", "Vista" }
-- Safe crime regions (Lua patterns, matched against the host's CharacterGetCrimeRegion):
-- WLD_Main_A_DEN = the grove entrance courtyard on WLD_Main_A itself (tiefling den).
-- CAMP (v3.48, obs #002) = the campsite's own crime region - making camp changes the
-- host's crime region even though no LevelLoaded fires (camp is not a level), so this
-- is the STATE-based camp detector the event latch alone couldn't provide. The exact
-- value is logged on every transition (heartbeat probe) - if it ever stops matching,
-- adjust here.
-- d8a5e451 (v3.107, obs #016) = the Myconid Colony / Ebonlake Grotto hub. The Underdark
-- shares WLD_Main_A with the surface (no level swap entering it), and the colony's crime
-- trigger S_UND_MyconidCircle_CrimeRegion has an EMPTY TriggerRegion, so the engine falls
-- back to naming the region <LevelName>_<trigger MapKey> = WLD_Main_A_d8a5e451-… - which
-- matched no safe pattern and let wild packs spawn inside the hub. The trigger is a
-- ~90x76m polygon around (79, -100); the colony outskirts outside it still roll (same
-- granularity as the DEN carve-out) - owner to verify the edges in play.
-- More subregions can be added as the discovery log maps them.
local WILD_SAFE_CRIME_PATTERNS = { "_DEN$", "CAMP", "d8a5e451" }

-- Region themes: when the current level matches a pattern, groups draw from a
-- themed pool instead of the default type mix (owner: GOB = wandering goblin
-- warbands; UND = underdark natives - duergar/kuotoa/minotaur/spiders/bats plus
-- the whole Monstrosity type, driders etc.)
local WILD_THEMES = {
    { pat = "GoblinCamp", name = "goblin warband",
      terms = { "goblin" } },   -- matches Goblins_*/BASE_Goblins/Hobgoblins
    { pat = "Underdark", name = "underdark",
      terms = { "duergar", "kuotoa", "minotaur", "spider", "bat" },
      types = { Monstrosity = true } },
    { pat = "SharTemple", name = "underdark",
      terms = { "duergar", "kuotoa", "minotaur", "spider", "bat", "shar", "justiciar" },
      types = { Monstrosity = true, Humanoid = true } },
}
local WILD_HEARTBEAT_MS = 90000      -- spawn roll interval while exploring (owner: 1-2 min);
-- v3.74: actual interval/chance/stack come from the difficulty profile (Common.lua
-- diffProfile()) - this is the BASELINE value; tactician/honour roll more often
local WILD_CHANCE = 25               -- % per heartbeat, BASELINE (see stacking below)
local WILD_STACK_MIN, WILD_STACK_MAX = 2, 8
-- v4.5 P1 #3 step 2 (owner 2026-12-28): wild groups spend a rolled BUDGET like
-- reinforcement waves instead of a head-count roll - same wave roll range (mirrored
-- from Chaos.lua BUDGET_LO/BUDGET_HI, keep in sync), same total-party-levels formula
-- (waveBudgetFor), same difficulty budgetMul, same v4.4/v4.7 band overlay
-- (levelBudgetFactor), same per-monster threat costs (effective_cost/pickFromPool).
-- Group size EMERGES from spending; the old rand(2-6)+tier head-count x partyScale is
-- gone (partyScale was redundant - the budget already scales with total party levels).
local WILD_BUDGET_LO, WILD_BUDGET_HI = 2, 4   -- mirrors Chaos.lua BUDGET_LO/BUDGET_HI
local WILD_TIER_BUDGET = { 1.0, 1.5, 2.0 }    -- tier 1/2/3 budget multipliers (tunable)
local WILD_GROUP_CAP = 12                     -- member cap (was the head-count cap)
local WILD_TEAM_COST = 0.7                    -- mirrors Chaos.lua TEAM_COST (CHAOST slots)
-- current profile values, resolved per heartbeat (difficulty is fixed per save, so the
-- probe caches; cheap either way)
local function wildHeartbeatMs() return diffProfile().heartbeatMs or WILD_HEARTBEAT_MS end
-- v3.31 stacking (owner 2026-11-01: "10+ rolls in a row without any spawns - add ~2-8%
-- per miss"): the flat roll was memoryless, dry spells read as broken. Like the
-- reinforcement stack: +rand(2-8)% per heartbeat that produces NO group (failed roll
-- OR a trigger that could not spawn: no spot/no pool), reset when a group lands.
-- Gates that merely skip the roll (camped, backoff, max groups, in combat) do NOT
-- stack - same "not a real encounter, don't touch the stack" rule as Chaos.lua.
-- (WILD_TEST knob removed v3.33 - see Chaos.lua test-knob note.)
-- humanoid evil packs become role-composed CLASS TEAMS (iteration 3): tank/dps/
-- ranged/caster/healer/wildcard with real progression kits (CHAOST_* stat entries +
-- derived templates, generated by tools/gen_teams.py; UCL progression tables).
-- Neutral travelers, themed pools (GOB/UND) and non-humanoids keep the old rolls.
local WILD_TEAMS = true
local WILD_BACKOFF_MIN, WILD_BACKOFF_MAX = 8, 10   -- minutes: no new groups after an encounter
local WILD_EXPIRE_MIN, WILD_EXPIRE_MAX = 20, 30   -- minutes: group lifespan ("wanders on")
local WILD_WATCHED_M = 15             -- closer than this, a group's expiry clock holds
-- v3.35 console-driven test overrides (owner: humanoid TEAM content rarely rolls on
-- its own, and controlled iteration wants targeted forcing, e.g.
-- `!chaos_force spawn on` + `!chaos_force type humanoid`). Sticky until
-- `!chaos_force off`; gates (camp/combat/safe/backoff/maxgroups) still apply.
-- Replaces the old one-shot WILD_FORCE_TIER, which had NO setter - dead code.
local WILD_FORCE = { roll = false, type = nil, tier = nil }
local WILD_EVIL_CHANCE = 50         -- % of groups that spawn as (red) Evil NPC; the rest
-- keep their template-default faction (observed: generic "Neutral NPC" = harmless
-- yellow "resting mercenaries" the player can run through - owner likes the mix).
-- Evil NPC is a CHILD of our proven Evil 4be9261a pair (vanilla Factions.lsx), so
-- red groups are crime/approval-free to attack and no template can inherit a story
-- settlement faction when the override applies. Evil groups may attack on sight.
local WILD_COUNTDOWN_EVERY = 60       -- monitor ticks between "time to despawn" logs (60 x 2s = 2min)

local nextGroupId = 0
local WILD_MAX_GROUPS = 3            -- concurrent wild groups
local WILD_SPAWN_MIN, WILD_SPAWN_MAX = 50, 75   -- meters from the player (owner: keep
-- groups far enough out that a new pack can't lock onto an existing one and chain
-- the player into their fight - observed in-game when an evil pack spawned near a
-- neutral traveler group and the two went to war next to the player)
local WILD_GROUP_GAP = 25            -- min meters between two wild group centers
local WILD_SPOT_SLACK = 5        -- FindValidPosition correction allowance around the target
local WILD_SPOT_TRIES = 6       -- angle attempts before giving up on a spot
local WILD_CLUSTER = 4               -- max meters between group members
local WILD_AGGRO_RANGE = 12          -- meters: player this close -> the group attacks
local WILD_MONITOR_MS = 2000        -- proximity check interval
-- v3.59 GROUP PERSISTENCE (owner 2026-11-30). Saved packs survive a load, but `groups` did
-- not: the concurrency cap reset every session, so every load could add 3 more packs (and the
-- ones that were eventually lost are what left the gear piles). Groups are now stored in a
-- savegame-persistent table (Common.lua ledger helpers), ADOPTED back into `groups` on load -
-- so they count against WILD_MAX_GROUPS again - and an idle reaper hands the slot back,
-- deleting the group's mobs AND their recorded gear, once no fight has touched them for
-- WILD_IDLE_MS. That way nothing is left behind and the player is never slot-locked by packs
-- parked in an old area.
-- v3.69: the idle budget belongs to ADOPTED packs ONLY (the owner's "restored strays fade in
-- 5 min" rule). A freshly spawned pack keeps its ordinary WILD_EXPIRE 20-30 min out-of-sight
-- TTL - 5 minutes was never meant for content the player has not even found yet (owner log
-- 2026-11-30: "shouldn't this be 20min reaps?" for a fresh group).
local GROUP_LEDGER_VAR = "ChaosGroups"
local GROUP_LEDGER_BYTES = 8 * 1024
local WILD_IDLE_MS = 5 * 60 * 1000   -- idle budget per tracked group (holds during any fight)

local currentLevel = ""
local groups = {}   -- { { members = { guid, ... }, type = "..." } }
local backoffMs = 0 -- remaining encounter cooldown; ticked down by the monitor
local wildMisses = 0 -- v3.31 roll-streak: heartbeats since the last wild spawn,
                     -- each adds +rand(2-8)% to the next roll (capped 100)
-- Fizzle-aware backoff (owner 2026-11-01): aggroGroup used to arm the 8-10 min
-- backoff INSTANTLY, but the fizzled camp brief-initiative cost ~10 min of spawn
-- chances for a fight that never really happened - "anomaly, should not count".
-- Backoff now arms only after the aggroed party has actually been in combat for
-- WILD_REAL_COMBAT_MS. pendingEngage tracks that verdict after the group itself
-- leaves `groups` (aggroed groups are dropped from proximity tracking).
-- grace = how long we wait out-of-combat before declaring "never engaged" /
-- "fight over" (SetHostileAndEnterCombat may take a tick or two to show).
local WILD_REAL_COMBAT_MS = 15000
local WILD_ENGAGE_GRACE_MS = 6000
local pendingEngage = nil   -- { id, members, combatMs, goneMs, group }
-- v3.34 settle guard (owner 2026-11-02: three groups in a row "aggroed" at spawn,
-- 58-72m from a standing-still player, then fizzled): heartbeat (90s) and monitor
-- (2s) both start at SessionLoaded and 90 % 2 == 0, so they are PHASE-LOCKED - the
-- monitor tick always fires right after the heartbeat's spawn block, while the
-- members' AppearAtPosition teleports are still unsettled and GetPosition still
-- reads the host-adjacent CreateAtObject spot. No group may aggro (or expire)
-- during its first WILD_SETTLE_MS; additionally a member's position must be
-- within WILD_MEMBER_SANITY_M of the recorded group center to count for aggro
-- (kills stale reads deterministically, and also ignores 900m+ fallback placements).
local WILD_SETTLE_MS = 5000
local WILD_MEMBER_SANITY_M = 25

-- Camp guard (owner 2026-11-01, campsite spawn incident): making camp teleports the
-- party to the campsite WITHOUT an Osiris level change (confirmed: entering camp
-- fired no LevelLoaded, gate stayed OPEN on WLD_Main_A, and a warband spawned
-- around the campfire -> brief interrupted combat + despawns). The only signal the
-- engine emits is the Osiris camp-teleport event pair (story_header.div 1218-1219:
-- TeleportedToCamp / TeleportedFromCamp, arity 1). Track per-character; gate on the
-- HOST being camped (a single follower sent to camp via SendToCamp must not stop
-- world spawns for the rest of the party). ⚠️ playtest: if "wild: at CAMP" never
-- logs on camping, the events don't fire for the camp UI and we need the fallback
-- (camp crime-region value is logged by the heartbeat's crime-region probe).
-- v3.35 wake loophole (owner 2026-11-02: sleep->wake re-fires the camp pair at
-- +00:31:28, yet a warband spawned 19 s later while the party was still at the
-- campsite): the wake sequence FIRES CAMP EVENTS AT EVERY CHARACTER (party, summons,
-- even the courier dog) and releases the HOST's latch - silently, because the
-- "camp done" log only fires when `campers` empties fully and summons/pets never
-- get a TeleportedFromCamp. Fix: either camp event from ANY character refreshes a
-- quiet window - while the camp machinery keeps firing (sleep, wake, gathering,
-- pets milling around the fire) the party is at/near camp, so no spawns/aggro.
local WILD_CAMP_QUIET_MS = 30000
-- v3.48 obs #002: a save made AT CAMP loads with the level gate OPEN (camp is not a
-- level) and the TeleportedToCamp events only arrive ~3 min after SessionLoaded
-- (observed 2026-12-03: LevelLoaded +0s, first wild heartbeat rolled at +90s, camp
-- events at +186s). No wild rolls until the camp events had their chance to arrive;
-- world saves simply wait out the grace.
local WILD_LOAD_QUIET_MS = 210000
local sessionLoadedMs = 0
-- v3.48.2 (obs #002, load-into-camp log 2026-12-03): loading a save made IN CAMP fires
-- NO TeleportedToCamp at all (the pair only fires on real enter/leave transitions), so
-- the event latch cannot engage on load and wilds resume after the load grace. Fix:
-- persist the host's camped flag in a ModVar (saved with the savegame) and restore the
-- latch from it on SessionLoaded.
local MODULE_UUID = CHAOS_MODULE_UUID   -- shared constant lives in Common.lua (v3.48.4)
pcall(Ext.Vars.RegisterModVariable, MODULE_UUID, "WildAtCamp",
      { Server = true, Client = false, SyncToClient = false })
local function setAtCampVar(v)
    pcall(function ()
        local vars = Ext.Vars.GetModVariables(MODULE_UUID)
        if vars then vars.WildAtCamp = v end
    end)
end
local function atCampVar()
    local ok, vars = pcall(Ext.Vars.GetModVariables, MODULE_UUID)
    return ok and vars and vars.WildAtCamp == true
end
-- v3.48 (obs #002 live log 2026-12-03): Osiris camp EVENT params stringify as
-- "<TemplateName>_<GUID>" (e.g. S_Player_ShadowHeart_3ed74f06-...) while
-- Osi.GetHostCharacter() returns the BARE guid - keying `campers` on raw tostring
-- made the latch NEVER match the host (only the 30s flap window ever worked, which
-- is why camp "sometimes" leaked). Normalize every character reference to its
-- trailing GUID before using it as a key.
local function charKey(c)
    local s = tostring(c)
    return s:match("([0-9a-fA-F][0-9a-fA-F%-]*)$") or s
end
local campers = {}
local campFlapUntil = 0
local function hostAtCamp()
    if MonotonicMs() < campFlapUntil then return true end
    local host = Osi.GetHostCharacter()
    return host ~= nil and host ~= "" and campers[charKey(host)] == true
end

-- State-based safe-area/camp probe (v3.48, obs #002: "warbands still spawn in camp").
-- The camp screen is NOT a level (no LevelLoaded fires), so the event latch + 30s flap
-- window is the only camp signal so far - and it reopens whenever the party idles at
-- camp longer than the window after the last camp event (wake re-fires the pair for
-- every character, releases the host latch, then silence). The host's LIVE region and
-- crime region are checked directly instead: at the campsite the crime region switches
-- to the camp region (matches CAMP) and the region may read the camp level. Returns a
-- human-readable reason string when safe, nil otherwise.
local function hostRegionSafe(host)
    if not host or host == "" then return nil end
    local okRg, rg = pcall(Osi.GetRegion, host)
    if okRg and rg and rg ~= "" then
        local r = tostring(rg)
        for _, p in ipairs(WILD_SAFE_PATTERNS) do
            if r:find(p) then return "region " .. r end
        end
    end
    local okCR, cr = pcall(Osi.CharacterGetCrimeRegion, host)
    if okCR and cr and cr ~= "" then
        local c = tostring(cr)
        for _, p in ipairs(WILD_SAFE_CRIME_PATTERNS) do
            if c:find(p) then return "crime region " .. c end
        end
    end
    return nil
end

local function rand(lo, hi) return math.random(lo, hi) end

-- region theme for the current level (nil = default mix)
local function themeFor(level)
    for _, th in ipairs(WILD_THEMES) do
        if level:find(th.pat) then return th end
    end
    return nil
end

-- does a DB entry fit the theme? (terms = case-insensitive substrings of the id)
local function themeMatch(th, e, typeName)
    if th.types and th.types[typeName] then return true end
    if th.terms then
        local id = e.id:lower()
        for _, term in ipairs(th.terms) do
            if id:find(term, 1, true) then return true end
        end
    end
    return false
end

-- combined, level-gated pool of every DB entry matching the theme
local function themedPoolFor(th, base)
    local out = {}
    for t, _ in pairs(CHAOS_DB) do
        local gated = gatedPool(t, base)
        if gated then
            for _, e in ipairs(gated) do
                if themeMatch(th, e, t) then out[#out + 1] = e end
            end
        end
    end
    return out
end

-- pick a mob type that has entries for this level (no fight to classify - demographic
-- targeting by region is deferred per owner; for now a random pool type)
local function wildType(base)
    local opts = {}
    for _, t in ipairs(DEFAULT_TYPES) do
        if gatedPool(t, base) then opts[#opts + 1] = t end
    end
    if #opts == 0 then return nil end
    return opts[rand(1, #opts)]
end

-- v3.113 reachability gate (owner report 2026-12-18: a wild pack half-spawned inside a
-- sealed mountain pocket behind the Underdark sigil). FindValidPosition guarantees
-- WALKABLE, not REACHABLE ground - an isolated navmesh island passes it (GOTCHAS 3).
-- Witness proven live via !chaos_pathprobe (v3.112, GOTCHAS 2): BeginPathfindingImmediate
-- only allocates the AiPath; Ext.Level.FindPath(path) runs the search and returns
-- GoalFound (the ONLY honest field - ErrorCause/DestinationReached are not). Immediate
-- paths auto-release on the next engine tick, so begin+find+release must be ONE Lua
-- execution - this helper is synchronous, exactly like findGroupSpot itself.
-- FAIL-OPEN by design: any API trouble returns nil ("unknown") and the spot is accepted
-- as before, with a one-time log line so a silent disable cannot fake "working".
local reachGateWarned = false
local function reachGateWarn(msg)
    if not reachGateWarned then
        log("wild: reachability gate inactive (", msg, ") - failing open")
        reachGateWarned = true
    end
end
-- returns true (path found) / false (no path -> reject) / nil (unknown -> accept)
local function spotReachable(handle, x, y, z)
    local ok, res = pcall(function ()
        local path = Ext.Level.BeginPathfindingImmediate(handle, { x, y, z })
        if type(path) == "nil" then
            reachGateWarn("no AiGrid on this level")
            return nil
        end
        local found = Ext.Level.FindPath(path)   -- the search; returns GoalFound
        pcall(Ext.Level.ReleasePath, path)
        return found == true
    end)
    if not ok then
        reachGateWarn(tostring(res))
        return nil
    end
    return res
end

-- pick a valid, out-of-sight group spot: random angle/radius, then FindValidPosition
-- corrects the raw point to the nearest walkable ground within WILD_SPOT_SLACK; if the
-- correction is bigger than that (target was inside a wall / off the map - common in
-- cramped TUT interiors), try another angle. v3.113: a spot that passes walkability must
-- also be REACHABLE from the host (pocket guard), else the next angle is tried.
-- parameterized spot picker: random angle/radius, FindValidPosition correction
-- within WILD_SPOT_SLACK (3D drift checked), optional wild-group clash check,
-- v3.113 reachability gate (nil = unknown, accept). Returns x, y, z, radius.
local function pickSpot(px, py, pz, host, minR, maxR, tries, avoidGroups)
    -- resolve the host entity handle once per call; unresolvable = gate off (fail-open)
    local reachHandle = nil
    local okH, h = pcall(function ()
        if type(Ext.Level) == "nil" or type(Ext.Entity) == "nil" then return nil end
        return Ext.Entity.Get(host)
    end)
    if okH and type(h) ~= "nil" then
        reachHandle = h
    elseif not okH then
        reachGateWarn("handle: " .. tostring(h))
    end
    for _ = 1, tries do
        local angle = math.random() * 2 * math.pi
        local radius = rand(minR, maxR)
        local tx, tz = px + math.cos(angle) * radius, pz + math.sin(angle) * radius
        local ok, vx, vy, vz = pcall(Osi.FindValidPosition, tx, py, tz, WILD_SPOT_SLACK, host, 1)
        if ok and type(vx) == "number" then
            -- 3D drift: FindValidPosition can snap DOWN a floor through a ceiling -
            -- in-game 2026-10-31 a patrol spawned in the disk-puzzle room BELOW the
            -- Sanctum (GOB_) and the old x/z-only drift read it as "0m away"
            local drift = math.sqrt((vx - tx) ^ 2 + (vy - py) ^ 2 + (vz - tz) ^ 2)
            if drift <= WILD_SPOT_SLACK then
                -- keep new groups away from existing ones (no pack-on-pack chain aggro)
                local clash = false
                if avoidGroups then
                    for _, g in ipairs(groups) do
                        if g.cx then
                            local dy = (g.cy or py) - vy
                            local d3 = math.sqrt((vx - g.cx) ^ 2 + dy * dy + (vz - g.cz) ^ 2)
                            if d3 < WILD_GROUP_GAP then
                                clash = true break
                            end
                        end
                    end
                end
                if not clash then
                    -- v3.113 pocket guard: walkable is not reachable - reject spots with
                    -- no path from the host and try the next angle (nil = unknown, accept)
                    if reachHandle then
                        local reach = spotReachable(reachHandle, vx, vy, vz)
                        if reach == false then
                            log("wild: spot rejected - no path from host (pocket guard)",
                                string.format("(%.0f, %.0f, %.0f)", vx, vy, vz))
                        else
                            return vx, vy, vz, radius
                        end
                    else
                        return vx, vy, vz, radius
                    end
                end
            end
        end
    end
    return nil
end

local function findGroupSpot(px, py, pz, host)
    return pickSpot(px, py, pz, host, WILD_SPAWN_MIN, WILD_SPAWN_MAX,
                    WILD_SPOT_TRIES, true)
end

-- Exported for Nemesis.lua (required after Wild.lua): the same walkable +
-- reachable spot picker with a caller-chosen radius range and NO wild-group
-- clash check (owner 2026-12-20: a nemesis ambush landing near a wild pack is
-- acceptable - the two fights can merge). Returns x, y, z, radius or nil;
-- the reachability gate fails open on API trouble exactly like findGroupSpot.
function WildFindSpot(px, py, pz, host, minR, maxR, tries)
    return pickSpot(px, py, pz, host, minR, maxR, tries or WILD_SPOT_TRIES, false)
end

-- Validate one exact point for a caller that already has a target (unlike
-- WildFindSpot, which picks a random point). Returns the corrected x, y, z, or
-- nil when walkability/drift or a definitive no-path result rejects it. API
-- trouble remains fail-open, matching the centre gate: return the requested
-- point and let the caller decide whether it is safe to use.
function WildValidateSpot(x, y, z, host)
    local reachHandle = nil
    local okH, h = pcall(function ()
        if type(Ext.Level) == "nil" or type(Ext.Entity) == "nil" then return nil end
        return Ext.Entity.Get(host)
    end)
    if okH and type(h) ~= "nil" then reachHandle = h end

    local ok, vx, vy, vz = pcall(Osi.FindValidPosition, x, y, z,
                                 WILD_SPOT_SLACK, host, 1)
    if not ok or type(vx) ~= "number" or type(vy) ~= "number" or type(vz) ~= "number" then
        reachGateWarn("FindValidPosition: " .. tostring(vx))
        return x, y, z
    end
    local drift = math.sqrt((vx - x) ^ 2 + (vy - y) ^ 2 + (vz - z) ^ 2)
    if drift > WILD_SPOT_SLACK then return nil end
    if reachHandle then
        local reach = spotReachable(reachHandle, vx, vy, vz)
        if reach == false then return nil end
    end
    return vx, vy, vz
end

-- spawn one mob at a position; returns the created guid (or nil).
-- Raw CreateAt refuses even FindValidPosition-validated spots in cramped interiors
-- (in-game v3.15: every member spawn failed on walkable ground), so instead we use
-- the PROVEN anchor route (CreateAtObject: engine solves placement at the host) and
-- then AppearAtPosition to move the mob out to the target spot - with
-- PreventTeleportOnFailure=0 the engine falls back to the nearest valid position on
-- its own if the exact spot is bad. A delayed verify pass logs the final position so
-- playtests can confirm the mob actually left the host's feet.
local function spawnWildMob(entry, host, x, y, z, base, doEquip, faction, groupTier, isBoss, isLeader)
    local ok, created = pcall(function ()
        local mob = Osi.CreateAtObject(entry.id, host, 1, 0, "", 1)
        if not mob or mob == "" then
            log("wild: CreateAtObject failed for", entry.id)
            return nil
        end
        local okA = pcall(Osi.AppearAtPosition, mob, x, y, z, 0, "", "", 0)
        if not okA then
            log("wild: AppearAtPosition errored for", mob, "- it stays near the host!")
        end
        if faction then
            -- NOTE: GetFaction right after SetFaction returns the STALE template
            -- default (verified in-game: spawn lines showed old factions while the
            -- combat discovery later showed Evil NPC) - verified in the 500ms check
            pcall(Osi.SetFaction, mob, faction)
        end
        -- NO Osi.SetLevel here (game hard-crash 2026-11-01: pcall(Osi.SetLevel) faulted
        -- inside OsirisWrappers::CallWrapper -> bg3.exe from THIS line; pcall cannot
        -- survive engine faults - and per v3.3 SetLevel only sets the level NUMBER, it
        -- does NOT rescale fixed monster stat blocks; difficulty is controlled at PICK
        -- time via gatedPool's native-stat gates, so the call was decorative).
        -- self-correction on the template's NATIVE level: a native lvl-10 caster with
        -- "hp 7" passes every pick gate, so verify and despawn (team templates keep
        -- their baked LevelOverride and are exempt, as before)
        if entry.nm then FlavorNameFix(mob, entry.nm) end   -- blank-name fallback (Flavor.lua); moved BEFORE the despawn branch (v3.30) so even STUCK survivors get named
        if not entry.fixedLevel then
            local okLv, lvlNow = pcall(Osi.GetLevel, mob)
            local n = okLv and tonumber(lvlNow) or nil
            if n and n > base + LEVEL_JITTER + OVERLEVEL_TOLERANCE then
                log("wild: over-level despawn:", entry.id, "lvl", n, "> base", base)
                -- v3.30: retry-ladder delete (Common.lua) - 3s settle, then retry at
                -- +10/30/90s if the mob somehow got into combat (a single skip used to
                -- leave the mob alive forever, nameless, in the fight - owner report).
                ScheduleOverlevelDelete(mob, entry.id, "wild:")
                return nil
            end
        end
        -- v4.1 level gate backstop (owner 2026-12-27): no lvl>=5 mob while the host is
        -- below lvl5 — applies to fixedLevel templates too (they bypass the check above)
        do
            local okG, lvlNowG = pcall(Osi.GetLevel, mob)
            local nG = okG and tonumber(lvlNowG) or nil
            if nG and base and nG >= 5 and base < 5 then
                log("wild: lvl>=5 gate despawn:", entry.id, "lvl", nG, "vs base", base)
                ScheduleOverlevelDelete(mob, entry.id, "wild:")
                return nil
            end
        end
        markSpawned(mob)
        tagAsOurs(mob)
        applyHonourBoost(mob, entry and tostring(entry.id):find("CHAOST_", 1, true) ~= nil)
        -- v3.75: honour-only random buff on our wild spawns too; v4.1: CHAOST team
        -- spawns are humanoids and skip it (guardrail B), pool spawns read race live
        -- v4.4 obs 027-10: humanoids get the immunity guard, not a removal call
        applyHumanoidHpGuard(mob, entry and tostring(entry.id):find("CHAOST_", 1, true) ~= nil)
        if doEquip then EquipMob(mob, base, entry, groupTier, isBoss, isLeader) end
        -- NOTE: no SetFaction / no SetHostileAndEnterCombat here - the group stays put
        -- and neutral until the player walks into WILD_AGGRO_RANGE (monitor below)
        -- verify (deferred: appear + faction change resolve next frame)
        pcall(Ext.Timer.WaitFor, 500, function ()
            local okP, mx, my, mz = pcall(Osi.GetPosition, mob)
            if okP and type(mx) == "number" then
                local drift = math.sqrt((mx - x) ^ 2 + (my - y) ^ 2 + (mz - z) ^ 2)
                local fac = "-"
                if faction then
                    local okF, f = pcall(Osi.GetFaction, mob)
                    if okF then fac = tostring(f) end
                end
                log("wild: member placed, drift", string.format("%.1fm", drift), fac)
            end
        end)
        return mob
    end)
    return ok and created or nil
end

-- role-composed teams (iteration 3; v3.29 composer pieces moved to Common.lua so
-- Chaos.lua's reinforce() can run the same engine) --------------------------------
-- TEAM_PROFS/TEAM_FILL/teamSlots/teamLevelFor/teamEntry are shared globals now.
-- v3.29: one donor race per group (raceKey) so a squad LOOKS like a squad.

-- v3.48: a spawned mob can be DEAD (its corpse stays lootable) or GONE (a temporary
-- actor the engine already reaped). Both are invisible to the old guards: IsDead is
-- never asked for, and GetPosition returns `true, nil` (no error!) for them - so
-- pcall() alone let a nil X flow into the distance math (owner log 2026-11-29,
-- Wild.lua:647 "attempt to perform arithmetic on a nil value (local 'mx')"), and a
-- corpse could still "aggro", which is what produced the 6s aggro/fizzle ping-pong
-- in that same log (group 2: aggroed -> never engaged -> re-tracked -> aggroed ...).
local function isDeadGuid(guid)
    local ok, d = pcall(Osi.IsDead, guid)
    return ok and (d == 1 or d == true)
end

-- live/dead tally for a group; `live` counts members with a readable position that
-- are not dead (the only ones that may aggro, hold the expiry clock or be expired)
local function tallyGroup(group)
    local live, dead = 0, 0
    for _, guid in ipairs(group.members) do
        if isDeadGuid(guid) then
            dead = dead + 1
        else
            local okM, mx = pcall(Osi.GetPosition, guid)
            if okM and tonumber(mx) then live = live + 1 end
        end
    end
    return live, dead
end

local function aggroGroup(group, player)
    for _, guid in ipairs(group.members) do
        -- v3.48: never re-arm a corpse (SetHostileAndEnterCombat on a dead member is a
        -- no-op that then reads as "fizzled" - the dead-member leg of the 2026-11-29
        -- aggro/fizzle loop)
        if not isDeadGuid(guid) then
            pcall(Osi.SetFaction, guid, EVIL)
            pcall(Osi.SetHostileAndEnterCombat, EVIL, HERO, guid, player)
        end
    end
    -- no instant backoff (owner 2026-11-01): arm only if the monitor later
    -- confirms a REAL fight (see pendingEngage note at the constants)
    if group.adopted then group.idleMs = WILD_IDLE_MS end   -- a fight counts: budget starts over
    pendingEngage = { id = group.id, members = group.members, combatMs = 0, goneMs = 0,
                      group = group }
    log("wild: group", group.id, "aggroed by", player, "(", #group.members,
        "mobs ); backoff arms only after a real fight")
end

-- one line per group: id|tier|faction|centre|members
local function groupLine(g)
    if not g.members or #g.members == 0 then return nil end
    local ids = {}
    for _, guid in ipairs(g.members) do ids[#ids + 1] = tostring(guid) end
    return table.concat({ tostring(g.id or 0), tostring(g.tier or 0), g.faction and "1" or "0",
        string.format("%.0f,%.0f,%.0f", g.cx or 0, g.cy or 0, g.cz or 0),
        table.concat(ids, ",") }, "|")
end

-- v3.105 "how many packs are up right now?" (owner): a number badge over the config hotbar
-- icon is NOT reachable from Lua - BG3 draws that badge from a spell's CHARGES and neither
-- Osiris nor SE can set charges (no `Charge*` call in story_header.div, none in the SE API),
-- and a shout's hover text is a static loca handle. So the live count rides the world-flavour
-- toasts the wilds already fire: the last toast seen is the current state. Console read of the
-- same number: `!chaos_up` (per-pack detail) and `!chaos_status` (`groups N/3`).
local function wildUpNote()
    return " (" .. #groups .. "/" .. WILD_MAX_GROUPS .. " up)"
end

local function persistGroups()
    if not LedgerWrite then return end
    local out = {}
    for _, g in ipairs(groups) do
        local line = groupLine(g)
        if line then out[#out + 1] = line end
    end
    pcall(LedgerWrite, GROUP_LEDGER_VAR, out, nil, GROUP_LEDGER_BYTES)
end

-- delete a whole group on purpose: live members go, their recorded gear is cleaned up with
-- them, corpses stay (they are loot). Caller marks the ledger dirty.
local function reapGroup(group, why)
    local mobs, gear, kept = 0, 0, 0
    for _, guid in ipairs(group.members) do
        if isDeadGuid(guid) then
            kept = kept + 1
        else
            pcall(Osi.RequestDeleteTemporary, guid)
            mobs = mobs + 1
            if ReapOwnedGear then
                local okG, n = pcall(ReapOwnedGear, guid)
                if okG and tonumber(n) then gear = gear + n end
            end
        end
    end
    log("wild: group", group.id, "reaped (", why, ") at",
        math.floor(group.cx or 0), math.floor(group.cy or 0), "-", mobs, "mob(s) gone,",
        gear, "loose item(s) deleted,", kept, "corpse(s) left")
    return true
end

-- rebuild `groups` from the save so the cap counts what the world really holds
local function adoptPersistedGroups(attempt)
    attempt = tonumber(attempt) or 1
    if not LedgerRead then
        log("wild: adopt SKIPPED - no ledger helper (Common.lua not loaded?)")
        return
    end
    -- v3.61: the storage backend is a write/read probe, and the fallback store lives on the
    -- HOST CHARACTER - which may simply not be there 5 s after SessionLoaded. "Not decided
    -- yet" is not "no ledger": retry a couple of times before giving up on this load.
    if LedgerBackend and LedgerBackend() == nil and attempt <= 3 then
        log("wild: ledger storage not reachable yet - adopt retry", attempt, "of 3 in 3 s")
        pcall(Ext.Timer.WaitFor, 3000, function () pcall(adoptPersistedGroups, attempt + 1) end)
        return
    end
    local ok, vars, lines = pcall(LedgerRead, GROUP_LEDGER_VAR)
    if not ok or not vars or type(lines) ~= "table" then
        -- says so out loud: silence here is what made the v3.53-v3.59 ledgers look "empty"
        log("wild: adopt SKIPPED - group ledger unavailable (vars =", tostring(vars), ")")
        return
    end
    if #lines == 0 then
        log("wild: no persisted groups in this save (ledger empty) - nothing to adopt")
        return
    end
    local adopted, dropped, corpses, maxId = 0, 0, 0, nextGroupId
    for _, line in ipairs(lines) do
        local id, tier, fac, centre, members = tostring(line):match(
            "^(%d+)|(%d+)|(%d+)|([^|]*)|(.+)$")
        local live = {}
        if id then
            for guid in tostring(members):gmatch("[^,]+") do
                local okE, ent = pcall(Ext.Entity.Get, guid)
                if okE and ent then
                    if isDeadGuid(guid) then
                        corpses = corpses + 1   -- a corpse is loot, not a governed group
                    else
                        live[#live + 1] = guid
                    end
                end
            end
        end
        -- ⚠️ parse into locals FIRST: `cond and f()` keeps only f's FIRST return value, which
        -- silently lost cy/cz here (caught by tools/sim_wild_monitor.py)
        local cx, cy, cz = tostring(centre or ""):match("^(-?[%d%.]+),(-?[%d%.]+),(-?[%d%.]+)")
        if not id or #live == 0 then
            dropped = dropped + 1
        else
            local n = tonumber(id) or 0
            if n > maxId then maxId = n end
            groups[#groups + 1] = { id = n, tier = tonumber(tier) or 0,
                faction = tonumber(fac) == 1, members = live, adopted = true,
                cx = tonumber(cx), cy = tonumber(cy), cz = tonumber(cz),
                ttlMs = WILD_EXPIRE_MIN * 60000,   -- the ordinary out-of-sight expiry too
                idleMs = WILD_IDLE_MS,             -- v3.59 idle budget, restarted on load
                settleMs = WILD_SETTLE_MS }
            adopted = adopted + 1
        end
    end
    nextGroupId = maxId
    persistGroups()   -- rewrite: stale / corpse-only lines are gone for good
    log("wild: adopted", adopted, "persisted group(s) from the save (", #groups, "/",
        WILD_MAX_GROUPS, "slots now used,", corpses, "corpse(s) left as loot,",
        dropped, "stale line(s) dropped )")
    if adopted > 0 then
        -- v3.105: wording shortened so the count suffix stays inside the 82-char toast width
        -- the join-toast sim holds (the old line alone was 76).
        Announce((adopted == 1
            and "A stray pack still roams - 5 min without a fight and it fades."
            or (tostring(adopted) .. " stray packs still roam - 5 min without a fight "
                .. "and they fade.")) .. wildUpNote())
    end
    return adopted
end

local function spawnWildGroup(host, base)
    local theme = themeFor(currentLevel)
    if WILD_FORCE.type then theme = nil end   -- forced flavor beats the region theme
    local themedPool = nil
    if theme then
        themedPool = themedPoolFor(theme, base)
        if #themedPool == 0 then
            log("wild: no themed pool for", theme.name, "at lvl", base, "- skipping")
            return
        end
    end
    local etype = theme and theme.name or wildType(base)
    if not etype then log("wild: no viable pool at level", base); return end
    if WILD_FORCE.type then
        local hit
        for _, t in ipairs(DEFAULT_TYPES) do
            if t:lower() == tostring(WILD_FORCE.type):lower() then hit = t break end
        end
        if hit then
            etype = hit
            log("wild: forced type", hit, "(!chaos_force)")
        else
            log("wild: forced type", tostring(WILD_FORCE.type), "not in",
                table.concat(DEFAULT_TYPES, "/"), "- rolling normally")
        end
    end

    -- tier roll (owner spec)
    local roll
    if WILD_FORCE.tier then
        roll = (WILD_FORCE.tier == 1) and 50 or (WILD_FORCE.tier == 2 and 90 or 99)
        log("wild: forced tier", WILD_FORCE.tier, "(!chaos_force)")
    else
        roll = rand(1, 100)
    end
    -- v3.74: tier thresholds shift down on higher difficulties -> higher tiers (bigger
    -- groups, leaders, bosses) become more likely (baseline keeps the historical 80/98)
    local P = diffProfile()
    local tier = roll <= P.tier1 and 1 or (roll <= P.tier2 and 2 or 3)

    -- per-group faction roll (owner spec: neutral "travelers" ONLY as an
    -- all-player-race Humanoid group - every other type/theme is a red enemy pack;
    -- a neutral roll restricts members to pr = true entries so the group is FULL of
    -- player races, never mixed)
    local groupFaction = WILD_EVIL_FACTION
    local neutralPool = nil
    if not theme and etype == "Humanoid" and not WILD_FORCE.type
       and rand(1, 100) <= WILD_EVIL_CHANCE then
        neutralPool = {}
        for _, e in ipairs(gatedPool("Humanoid", base) or {}) do
            if e.pr then neutralPool[#neutralPool + 1] = e end
        end
        if #neutralPool > 0 then
            groupFaction = nil   -- template default = harmless yellow travelers
        else
            neutralPool = nil   -- no player races available at this level - stay evil
        end
    end
    local leaderSlots = {}
    local boss = false   -- ⚠️ must stay local + reset per group: a leaked global kept
                         -- the "+3 lvl bump / BOSS prefix" alive for every later group
    if tier == 2 then leaderSlots = { 2 } end
    if tier == 3 then leaderSlots = { 2, 3 }; boss = true end
    -- v4.5 P1 #3 step 2 (owner 2026-12-28): BUDGET, not head-count. Same pipeline as
    -- reinforcement waves: wave roll x total party levels x difficulty budgetMul
    -- (waveBudgetFor) x v4.4/v4.7 band overlay (levelBudgetFactor) x tier multiplier;
    -- members are then bought with effective_cost until the budget is spent. Floor of
    -- 1 keeps solo/duo parties getting a small group instead of none (the old
    -- partyScale floor); the cap stays as a safety bound.
    local total = partyLevelTotal(base)
    local budget = math.floor(waveBudgetFor(total, rand(WILD_BUDGET_LO, WILD_BUDGET_HI), P.budgetMul)
                              * levelBudgetFactor(base) * WILD_TIER_BUDGET[tier])
    budget = math.max(1, budget)
    local slotMap = {}
    for _, s in ipairs(leaderSlots) do slotMap[s] = true end

    -- spawn position: valid ground in an out-of-sight ring around the player
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then
        log("wild: GetPosition failed, skipping")
        return
    end
    local x, y, z, radius = findGroupSpot(px, py, pz, host)
    if not x then
        log("wild: no valid spot found within", WILD_SPAWN_MIN .. "-" .. WILD_SPAWN_MAX ..
            "m (cramped interiors?), skipping this heartbeat")
        return
    end

    nextGroupId = nextGroupId + 1
    local group = { id = nextGroupId, members = {}, type = etype, tier = tier,
                    faction = groupFaction, cx = x, cy = y, cz = z,
                    ttlMs = rand(WILD_EXPIRE_MIN, WILD_EXPIRE_MAX) * 60000,
                    settleMs = WILD_SETTLE_MS }   -- v3.34: no aggro/expiry until placed
    -- team mode: compose class-teams for humanoid evil packs (iteration 3).
    -- v4.5: the slot count derives from the BUDGET (same flat-slot-cost approximation
    -- as Chaos.lua wave team mode); too small a budget -> pool spending loop.
    local teamMode = WILD_TEAMS and etype == "Humanoid" and groupFaction
                     and not themedPool and not neutralPool
                     and CHAOS_TEAMS ~= nil
    local teamSlotList
    local teamRaceKey   -- v3.29 race coherence: ONE donor race for the whole squad
    local teamCost = 0
    if teamMode then
        teamCost = math.max(2, math.ceil(teamLevelFor(base) * WILD_TEAM_COST))
        local size = math.min(WILD_GROUP_CAP, math.floor(budget / teamCost))
        if size >= 2 then
            teamSlotList = teamSlots(size)
            local races = donorRaces()
            teamRaceKey = #races > 0 and races[rand(1, #races)] or nil
            log("wild: team mode -", table.concat(teamSlotList, "/"),
                "race", teamRaceKey or "?", "budget", budget, "slot cost", teamCost)
        else
            teamMode = false
            log("wild: team budget", budget, "buys < 2 slots at", teamCost, "- pool mode")
        end
    end

    local spawned, spent, fails = 0, 0, 0
    local bossPending, leadersPending = boss, #leaderSlots

    -- one member spawn + registration (jitter/equip/flags shared by both modes)
    local function spawnMember(entry, isBoss, isLeader)
        -- per-member jitter around the validated group center (WILD_CLUSTER/2 each way)
        local jitter = rand(-WILD_CLUSTER, WILD_CLUSTER) * 0.5
        local jitterZ = rand(-WILD_CLUSTER, WILD_CLUSTER) * 0.5
        -- equipment goes to anyone with a proficiency group (innate attackers get
        -- nothing from EquipMob anyway)
        local doEquip = (entry.prof ~= nil and entry.prof ~= "")
        local guid = spawnWildMob(entry, host, x + jitter, y, z + jitterZ, base, doEquip,
                                  groupFaction, tier, isBoss, isLeader)
        if guid then
            group.members[#group.members + 1] = guid
            spawned = spawned + 1
            if isBoss then
                log("wild: boss spawned:", FlavorLeaderCommon(guid, true))
            elseif isLeader then
                log("wild: leader", FlavorLeaderCommon(guid, false))
            end
        end
        return guid
    end

    if teamMode then
        for i = 1, #teamSlotList do
            local role = teamSlotList[i]
            -- leader/boss slots are rolled a couple of levels up (still baked templates)
            local bump = (boss and i == 1) and 3 or (slotMap[i] and 2 or nil)
            local entry = teamEntry(role, teamLevelFor(base, bump), teamRaceKey)
            if not entry then
                log("wild: team template missing for", role, "- falling back to pool")
                local pool = gatedPool(etype, base)
                            or gatedPool(DEFAULT_TYPES[rand(1, #DEFAULT_TYPES)], base)
                if not pool then log("wild: no pool for slot", role); break end
                entry = pool[rand(1, #pool)]
            end
            local isBoss = boss and i == 1
            local isLeader = slotMap[i] ~= nil
            local guid = spawnMember(entry, isBoss, isLeader)
            -- failed team slot (CHAOST template unregistered/broken) must never leave an
            -- empty group (owner 2026-11-01) - retry the slot with a plain pool mob.
            if not guid and entry.fixedLevel then
                local pool = gatedPool(etype, base)
                if pool then
                    pool = poolForRace(pool, teamRaceKey) or pool   -- keep the squad coherent
                    entry = pool[rand(1, #pool)]
                    log("wild: team slot failed - pool retry:", entry.id)
                    guid = spawnMember(entry, isBoss, isLeader)
                end
            end
        end
        spent = spawned * teamCost   -- flat slot cost (same approximation as waves)
    else
        -- pool mode: BUY members with effective_cost until the budget is spent.
        -- Boss/leader roles attach to the first successful spawns (old slot indices
        -- 1/2/3); a role carries over a failed spawn instead of vanishing with it.
        while spawned < WILD_GROUP_CAP and budget - spent > 0 do
            local entry
            if neutralPool then
                entry = pickFromPool(neutralPool, budget - spent)
            elseif themedPool then
                entry = pickFromPool(themedPool, budget - spent)
            else
                local pool = gatedPool(etype, base)
                            or gatedPool(DEFAULT_TYPES[rand(1, #DEFAULT_TYPES)], base)
                entry = pickFromPool(pool, budget - spent)
            end
            if not entry then
                log("wild: nothing fits budget", budget - spent, "at level", base)
                break
            end
            local isBoss = bossPending
            local isLeader = (not isBoss) and leadersPending > 0 and spawned >= 1
            local guid = spawnMember(entry, isBoss, isLeader)
            if guid then
                spent = spent + effective_cost(entry)
                if isBoss then bossPending = false
                elseif isLeader then leadersPending = leadersPending - 1 end
            else
                fails = fails + 1   -- spawn failure: re-pick (waves use the same guard)
                if fails >= 3 then log("wild: giving up after 3 failed spawns"); break end
            end
        end
    end

    if #group.members == 0 then
        log("wild: group spawn FAILED (no members)")
        return
    end
    groups[#groups + 1] = group
    -- v3.35 map coords (owner: spawned groups can be surprisingly hard to find):
    -- BG3's horizontal plane is x/z (y = height); the minimap readout uses the same
    -- x/z pair, so "(mapX, mapZ)" can be compared to the player's own readout directly.
    log("wild: spawned group", nextGroupId, "tier", tier, "(roll", roll .. ")", #group.members, "mobs,",
        "budget", budget, "spent", spent,
        groupFaction and "(evil pack)" or "(neutral travelers)",
        "type", etype, "at ~", radius .. "m",
        string.format("map (%.0f, %.0f) h %.0f", x, z, y))
    persistGroups()   -- v3.59: the save must know which packs exist
    -- subtle world-flavor announcement (client toast); tier 3 earns the scary wording
    if tier == 3 then
        Announce("The wilds stir - a dangerous horde gathers nearby..." .. wildUpNote())
    elseif groupFaction then
        Announce("A hostile warband prowls nearby..." .. wildUpNote())
    else
        Announce("Travelers pass through the area..." .. wildUpNote())
    end
    return true
end

-- heartbeat: try to spawn a wild group while exploring
local lastCrimeRegion = ""
local lastRegion = ""
-- heartbeat self-diagnosis (owner 2026-11-01: a 10-min dry spell was unreadable -
-- every gate was a silent return). Reason lines on gate-reason changes, re-stated
-- every 8 ticks (~12 min) if still blocked by the same gate.
local idleReason, idleTicks = "", 0
local function wildIdle(reason)
    if reason ~= idleReason then
        idleReason, idleTicks = reason, 1
        log("wild: no spawn -", reason)
    else
        idleTicks = idleTicks + 1
        if idleTicks % 8 == 0 then
            log("wild: still blocked -", idleReason, "(~" .. math.floor(idleTicks * wildHeartbeatMs() / 60000) .. "min)")
        end
    end
end
local function heartbeat()
    pcall(Ext.Timer.WaitFor, wildHeartbeatMs(), heartbeat)
    local allowed = false
    for _, p in ipairs(WILD_LEVEL_PATTERNS) do
        if currentLevel:find(p) then allowed = true break end
    end
    if not allowed then return end
    if not CHAOS_STATE.wilds then return end   -- in-game toggle (Toggle.lua shout): no new groups
    if MonotonicMs() < sessionLoadedMs + WILD_LOAD_QUIET_MS then
        wildIdle("load grace ~" .. math.ceil((sessionLoadedMs + WILD_LOAD_QUIET_MS - MonotonicMs()) / 1000) ..
            "s left (camp events may still arrive - save could be at camp)")
        return
    end
    if hostAtCamp() then
        wildIdle(MonotonicMs() < campFlapUntil
            and "CAMP quiet window (camp events flapping - sleep/wake/gathering)"
            or "host CAMPED (TeleportedToCamp latched)")
        return
    end
    local host = Osi.GetHostCharacter()
    if not host or host == "" then wildIdle("no host character") return end
    -- v3.48 state-based safe-area probe (obs #002): the host's live REGION is checked
    -- every heartbeat in addition to level name + crime region - at the campsite the
    -- region/crime region switch to camp values even though no LevelLoaded fires.
    -- Transitions are logged so the exact camp strings land in the log (discovery).
    local region = ""
    local okRg, rg = pcall(Osi.GetRegion, host)
    if okRg and rg then region = tostring(rg) end
    if region ~= lastRegion then
        log("wild: region ->", region ~= "" and region or "(nil)")
        lastRegion = region
    end
    for _, p in ipairs(WILD_SAFE_PATTERNS) do
        if region:find(p) then
            wildIdle("safe haven (region " .. region .. ")")
            return
        end
    end
    -- crime-region sub-gate (owner 2026-11-02): the grove ENTRANCE courtyard (Wyll,
    -- tieflings) is ON WLD_Main_A - the level gate cannot exempt it, but vanilla
    -- gives it its own crime region (WLD_Main_A_DEN, "DEN" = the tiefling den in
    -- story naming). While the host's crime region matches a safe pattern, no
    -- spawns. Transitions are logged to map more subregions (e.g. _SHED).
    local crime = ""
    local okCR, cr = pcall(Osi.CharacterGetCrimeRegion, host)
    if okCR and cr then crime = tostring(cr) end
    if crime ~= lastCrimeRegion then
        log("wild: crime-region ->", crime ~= "" and crime or "(nil)")
        lastCrimeRegion = crime
    end
    for _, p in ipairs(WILD_SAFE_CRIME_PATTERNS) do
        if crime:find(p) then
            wildIdle("safe haven (crime region " .. crime .. ")")
            return
        end
    end
    -- safe havens first (grove/camp/cinematics beat the ^WLD_ allowance)
    for _, p in ipairs(WILD_SAFE_PATTERNS) do
        if currentLevel:find(p) then
            wildIdle("safe haven (level " .. currentLevel .. ")")
            return
        end
    end
    -- v3.76 tutorial gate: belt-and-braces on top of the ^WLD_ allowlist (which already
    -- closes TUT levels) - never spawn wild groups on ^TUT_ (lvl 1-2 party, squishy)
    if currentLevel:find("^TUT_") then
        wildIdle("tutorial level " .. currentLevel)
        return
    end
    if #groups >= WILD_MAX_GROUPS then wildIdle("max groups (" .. #groups .. ")") return end
    if backoffMs > 0 then                       -- encounter cooldown (owner: no back-to-back combat)
        wildIdle("encounter backoff ~" .. math.ceil(backoffMs / 60000) .. "min left")
        return
    end
    local okC, inCombat = pcall(Osi.IsInCombat, host)
    if okC and inCombat == 1 then wildIdle("host in combat") return end
    local P = diffProfile()
    local chance = WILD_FORCE.roll and 100
        or math.min(100, P.wild + wildMisses * rand(P.wildStackMin, P.wildStackMax))
    local r = rand(1, 100)
    if r > chance then
        wildMisses = wildMisses + 1
        wildIdle("chance roll " .. r .. " (need <=" .. chance .. ", miss " .. wildMisses .. ")")
        return
    end
    idleReason = ""   -- passed every gate: this heartbeat rolls for real
    local okL, hostLevel = pcall(Osi.GetLevel, host)
    local base = (okL and tonumber(hostLevel)) or 3
    if spawnWildGroup(host, base) then
        if wildMisses > 0 then
            log("wild: stack reset (spawned after", wildMisses, "misses)")
        end
        wildMisses = 0
    else
        -- roll passed but NOTHING landed (no pool / no valid spot / empty group):
        -- still a miss for the stack - the owner's complaint was dry spells with
        -- zero groups, not zero rolls
        wildMisses = wildMisses + 1
        wildIdle("triggered but no group - stack +1 (miss " .. wildMisses .. ")")
    end
end

-- proximity monitor: the group turns hostile only when the player gets close
local function monitor()
    pcall(Ext.Timer.WaitFor, WILD_MONITOR_MS, monitor)
    if backoffMs > 0 then backoffMs = backoffMs - WILD_MONITOR_MS end
    -- pending verdict on the last aggroed group (it left `groups` when aggroed,
    -- so this runs even with no tracked groups; frozen while camped - combat
    -- cannot happen at camp, it resolves once the party is back in the world)
    if pendingEngage then
        local anyCombat = false
        for _, guid in ipairs(pendingEngage.members) do
            local okI, ic = pcall(Osi.IsInCombat, guid)
            if okI and ic == 1 then anyCombat = true break end
        end
        if anyCombat then
            pendingEngage.combatMs = pendingEngage.combatMs + WILD_MONITOR_MS
            pendingEngage.goneMs = 0
            if pendingEngage.combatMs >= WILD_REAL_COMBAT_MS then
                backoffMs = rand(WILD_BACKOFF_MIN, WILD_BACKOFF_MAX) * 60000
                log("wild: real fight confirmed (group", pendingEngage.id ..
                    ") - backoff", math.floor(backoffMs / 60000) .. "min")
                pendingEngage = nil
            end
        else
            pendingEngage.goneMs = pendingEngage.goneMs + WILD_MONITOR_MS
            if pendingEngage.goneMs >= WILD_ENGAGE_GRACE_MS then
                if pendingEngage.combatMs > 0 then
                    log("wild: group", pendingEngage.id, "fight lasted ~",
                        math.floor(pendingEngage.combatMs / 1000) ..
                        "s - fizzle (anomaly), no backoff")
                    -- brief-but-real fight: members may be dead or alive; NOT
                    -- re-tracked (a TTL delete could strip lootable corpses)
                else
                    -- v3.34 de-orphan: put the group back under TTL tracking instead of
                    -- leaving a hostile pack nobody governs (2026-11-02: 3 orphans in
                    -- 8 min) - but v3.48 fixes what that re-track got wrong:
                    --  * a group whose members are all DEAD is a pile of lootable
                    --    corpses, not an orphan - never re-tracked (a TTL delete would
                    --    strip the corpses, and aggro on corpses is what produced the
                    --    endless "aggroed -> never engaged -> re-tracked" loop in the
                    --    2026-11-29 log: 10+ rounds at 6s each, zero gameplay effect)
                    --  * a LIVE group that fails to engage once is not retried for
                    --    aggro (aggroBlocked): it stays red and fights natively, we just
                    --    stop re-arming it every grace period. TTL expiry still applies.
                    local g = pendingEngage.group
                    local live, dead = 0, 0
                    if g then live, dead = tallyGroup(g) end
                    if g and dead > 0 and live == 0 then
                        log("wild: group", pendingEngage.id, "never engaged (aggro fizzled)",
                            "- all", dead, "members are dead, corpses left to loot")
                    elseif g then
                        log("wild: group", pendingEngage.id, "never engaged (aggro fizzled)",
                            "- anomaly, no backoff; re-tracked for expiry only",
                            live, "/", #g.members, "alive")
                        g.settleMs = WILD_SETTLE_MS
                        g.aggroBlocked = true
                        groups[#groups + 1] = g
                        persistGroups()   -- v3.59: back under governance, so re-record it
                    else
                        log("wild: group", pendingEngage.id, "never engaged (aggro fizzled)",
                            "- anomaly, no backoff")
                    end
                end
                pendingEngage = nil
            end
        end
    end
    if #groups == 0 then return end
    -- camp guard: groups idle (no aggro, no expiry) while camped - v3.48 (obs #002):
    -- event latch OR the host's live region/crime region matching a safe/camp pattern
    -- (the latch alone reopens when the party idles at camp past the flap window)
    if hostAtCamp() or hostRegionSafe(Osi.GetHostCharacter()) then return end
    local players = factGuids("DB_Players", 1)
    local host = Osi.GetHostCharacter()
    if host and host ~= "" then players[#players + 1] = host end
    if #players == 0 then return end

    local remaining = {}
    local changed = false
    local dropped = 0   -- v3.105: packs that left the list on their own (see the tail below)
    for _, group in ipairs(groups) do
        local nearest, nearDist = nil, math.huge
        local sanity2 = WILD_MEMBER_SANITY_M * WILD_MEMBER_SANITY_M
        local deadCount = 0
        for _, guid in ipairs(group.members) do
            local dead = isDeadGuid(guid)
            local okM, mx, my, mz = pcall(Osi.GetPosition, guid)
            -- v3.48: `pcall` only catches THROWS - GetPosition answers `true, nil` for a
            -- dead/reaped actor, so `mx` reached the math below as nil (the 2026-11-29
            -- crash). Dead members are skipped entirely: a corpse cannot aggro, cannot
            -- hold the expiry clock and must not be TTL-deleted (it is the loot).
            if dead then deadCount = deadCount + 1 end
            if not dead and okM and tonumber(mx) and tonumber(my) and tonumber(mz) then
                -- v3.34: stale/fallback positions (freshly created at the host's
                -- feet, or an AppearAtPosition fallback ~900m off) must not count
                -- for aggro - only members near the RECORDED group center do
                local settled = true
                if group.cx then
                    settled = (mx - group.cx) ^ 2 + (my - group.cy) ^ 2 +
                              (mz - group.cz) ^ 2 <= sanity2
                end
                if settled then
                    for _, p in ipairs(players) do
                        local okP, px, py, pz = pcall(Osi.GetPosition, p)
                        if okP and tonumber(px) and tonumber(py) and tonumber(pz) then
                            -- 3D distance: a group on the floor below (the GOB_ Sanctum
                            -- disk-puzzle room) must NOT aggro through the ceiling
                            local d2 = (mx - px) ^ 2 + (my - py) ^ 2 + (mz - pz) ^ 2
                            if d2 < nearDist then nearest, nearDist = p, d2 end
                        end
                    end
                end
            end
        end
        -- v3.59 idle budget (see the constants): the clock only runs while no member and no
        -- party member is fighting, so a group in an ongoing battle is never reaped; an aggro
        -- resets it. This is what hands the slot back and keeps old areas from hoarding it.
        local anyFight = false
        for _, guid in ipairs(group.members) do
            local okI, ic = pcall(Osi.IsInCombat, guid)
            if okI and ic == 1 then anyFight = true break end
        end
        if not anyFight then
            for _, p in ipairs(players) do
                local okI, ic = pcall(Osi.IsInCombat, p)
                if okI and ic == 1 then anyFight = true break end
            end
        end
        if group.idleMs == nil and group.adopted then group.idleMs = WILD_IDLE_MS end
        if group.idleMs and not anyFight and not (group.settleMs and group.settleMs > 0) then
            local before = group.idleMs
            group.idleMs = before - WILD_MONITOR_MS
            if math.floor(math.max(before, 0) / 60000)
               ~= math.floor(math.max(group.idleMs, 0) / 60000) then
                log("wild: group", group.id, "idle - fades in ~",
                    math.max(1, math.ceil(group.idleMs / 60000)), "min unless a fight starts")
            end
        end
        if group.idleMs and group.idleMs <= 0 and not anyFight then
            reapGroup(group, "idle timeout")
            changed = true
            dropped = dropped + 1
        elseif deadCount > 0 and deadCount >= #group.members then
            -- 2026-11-29 log: a fully-dead group kept re-aggroing for minutes (corpses
            -- read as "5 mobs" and answered no combat). Untrack: corpses stay where
            -- they fell, with their gear inside them.
            log("wild: group", group.id, "wiped (", deadCount,
                "corpses ) - untracked, loot left in place")
            changed = true
            dropped = dropped + 1
        elseif group.settleMs and group.settleMs > 0 then
            group.settleMs = group.settleMs - WILD_MONITOR_MS
            remaining[#remaining + 1] = group   -- settling: no aggro, expiry holds
        elseif nearDist <= WILD_AGGRO_RANGE * WILD_AGGRO_RANGE and group.faction
               and not group.aggroBlocked then
            -- v3.48 aggroBlocked: a group that already fizzled one aggro is never
            -- re-armed (the 2026-11-29 log re-hit the player every 6s forever). It
            -- stays red and fights natively; it just falls through to the plain
            -- watched/expiry path below so its TTL keeps running.
            aggroGroup(group, nearest)   -- neutral travelers never auto-aggro
            changed = true              -- v3.59: it left `groups`; the ledger follows
        elseif nearDist <= WILD_WATCHED_M * WILD_WATCHED_M then
            remaining[#remaining + 1] = group   -- watched: expiry clock holds
        else
            -- expire quietly out of sight ("they wandered on"); never mid-combat
            group.ttlMs = group.ttlMs - WILD_MONITOR_MS
            group.ticks = (group.ticks or 0) + 1
            -- v3.68: only log the TTL countdown when it is the clock that will actually fire.
            -- The idle budget (5 min, v3.59) always runs down first whenever it is active, so
            -- "despawns in ~ 18 min" next to "fades in ~ 3 min" was contradictory noise (owner
            -- log 2026-11-30). The expiry itself stays: it is the safety net for a pack that
            -- keeps resetting its idle budget through fight after fight.
            if group.ticks % WILD_COUNTDOWN_EVERY == 0
               and (not group.idleMs or group.idleMs > group.ttlMs) then
                log("wild: group", group.id, "despawns in ~",
                    math.max(1, math.ceil(group.ttlMs / 60000)), "min")
            end
            local inCombat = false
            for _, guid in ipairs(group.members) do
                local okI, ic = pcall(Osi.IsInCombat, guid)
                if okI and ic == 1 then inCombat = true break end
            end
            if group.ttlMs <= 0 and not inCombat then
                local deleted, kept = 0, 0
                for _, guid in ipairs(group.members) do
                    -- v3.48: corpses are NOT deleted here (v3.34 rule: a TTL delete must
                    -- never strip lootable corpses) - only the live members walk on
                    if isDeadGuid(guid) then
                        kept = kept + 1
                    else
                        pcall(Osi.RequestDeleteTemporary, guid)
                        deleted = deleted + 1
                        -- v3.69: same belt-and-braces as the idle reaper - the ledger's
                        -- loose-item cleanup for this member, so the expiry cannot leave our
                        -- kit on the floor either
                        if ReapOwnedGear then pcall(ReapOwnedGear, guid) end
                    end
                end
                -- v3.48: log the spot. The owner reports gear lying about with no mobs;
                -- deleting a temporary actor is the prime suspect for "gear left on the
                -- ground" (its worn/carried items are real templates, not temporary),
                -- so this line lets a playtest check the exact spot afterwards.
                log("wild: group", group.id, "expired (", deleted, "mobs wandered on,",
                    kept, "corpses left ) at", math.floor(group.cx or 0), math.floor(group.cy or 0))
                changed = true
                dropped = dropped + 1
            else
                remaining[#remaining + 1] = group
            end
        end
    end
    groups = remaining
    if changed then persistGroups() end
    -- v3.105: the count in the arrival toast is only trustworthy if the leaving side says so
    -- too. Aggro is deliberately NOT counted: there the pack is attacking, which the party
    -- notices on its own.
    if dropped > 0 then Announce("The wilds quiet down" .. wildUpNote()) end
end

-- one-line wild-pipeline snapshot for the !chaos_status console command (Chaos.lua):
-- gate verdict without waiting for the next heartbeat, backoff/campers live values.
WILD_STATUS = function ()
    local n = 0
    for _ in pairs(campers) do n = n + 1 end
    local P = diffProfile()
    local lo = math.min(100, P.wild + wildMisses * P.wildStackMin)
    local hi = math.min(100, P.wild + wildMisses * P.wildStackMax)
    local f = {}
    if WILD_FORCE.roll then f[#f + 1] = "roll" end
    if WILD_FORCE.type then f[#f + 1] = "type:" .. WILD_FORCE.type end
    if WILD_FORCE.tier then f[#f + 1] = "tier:" .. WILD_FORCE.tier end
    local quiet = MonotonicMs() < campFlapUntil
        and ("camp-quiet " .. math.ceil((campFlapUntil - MonotonicMs()) / 1000) .. "s") or "-"
    return string.format(
        "wild: diff %s | lvl %s | groups %d/%d | backoff %dmin | campers %d %s | region %s | crime %s | fight %s | misses %d (next %d-%d%%) | heartbeat %ds | tiers %d/%d | force %s | gate %s",
        P.label, currentLevel, #groups, WILD_MAX_GROUPS, math.ceil(backoffMs / 60000), n, quiet,
        lastRegion ~= "" and lastRegion or "-",
        lastCrimeRegion ~= "" and lastCrimeRegion or "-",
        pendingEngage and (pendingEngage.combatMs > 0
            and ("~" .. math.floor(pendingEngage.combatMs / 1000) .. "s, arming?")
            or "pending") or "-",
        wildMisses, lo, hi, math.floor(wildHeartbeatMs() / 1000), P.tier1, P.tier2,
        #f > 0 and table.concat(f, ",") or "-",
        idleReason ~= "" and ("blocked: " .. idleReason) or "clear")
end

-- listeners -------------------------------------------------------------------
pcall(function ()
    Ext.Osiris.RegisterListener("LevelLoaded", 1, "after", function (level)
        currentLevel = tostring(level)
        groups = {}   -- old level's wilds are gone after a level swap
        -- fast-travel can swap levels without TeleportedFromCamp; BUT a LevelLoaded
        -- that fires DURING camp-event flapping (load-into-camp save, re-enter camp)
        -- must not wipe a fresh latch - v3.48 obs #002 ("second camp entry resets it")
        if MonotonicMs() >= campFlapUntil then campers = {} end
        -- explicit gate verdict on EVERY level entry (owner 2026-11-02): definite
        -- proof the safe/theme patterns matched - a silently-missed pattern (like the
        -- old GOB_/UND_ that never matched any real level) shows up here immediately.
        local safeHit, openHit
        for _, p in ipairs(WILD_SAFE_PATTERNS) do
            if currentLevel:find(p) then safeHit = p break end
        end
        if safeHit then
            log("wild: gate SAFE", currentLevel, "(matched", safeHit .. ")")
        else
            for _, p in ipairs(WILD_LEVEL_PATTERNS) do
                if currentLevel:find(p) then openHit = p break end
            end
            if openHit then
                local th = themeFor(currentLevel)
                log("wild: gate OPEN", currentLevel,
                    "(matched", openHit .. ", theme:", th and th.name or "default mix", ")")
            else
                log("wild: gate CLOSED", currentLevel, "(no pattern matched)")
            end
        end
        -- region discovery (owner 2026-11-02): the grove entrance courtyard is on
        -- WLD_Main_A and can't be exempted by level name; log the Osiris region and
        -- crime-region strings per level so safe havens can be carved out next.
        local host = Osi.GetHostCharacter()
        if host and host ~= "" then
            local okR, region = pcall(Osi.GetRegion, host)
            if okR and region and region ~= "" then
                log("wild: region", currentLevel, "=", tostring(region))
            end
            local okCR, crime = pcall(Osi.CharacterGetCrimeRegion, host)
            if okCR and crime and crime ~= "" then
                log("wild: crime-region", currentLevel, "=", tostring(crime))
            end
        end
    end)
    -- camp-teleport pair = the only "we are camping" signal (see campers note above);
    -- the logs double as the playtest probe that these events fire for the camp UI
    Ext.Osiris.RegisterListener("TeleportedToCamp", 1, "after", function (char)
        campers[charKey(char)] = true
        campFlapUntil = MonotonicMs() + WILD_CAMP_QUIET_MS
        setAtCampVar(true)   -- v3.48.2: persist so a save made at camp restores camped
        log("wild: at CAMP (", tostring(char) .. ") - spawns + aggro paused")
    end)
    Ext.Osiris.RegisterListener("TeleportedFromCamp", 1, "after", function (char)
        campers[charKey(char)] = nil
        campFlapUntil = MonotonicMs() + WILD_CAMP_QUIET_MS
        -- v3.35: the host's release used to be silent (summons/pets keep `campers`
        -- non-empty forever, so "camp done" never fired) - make it visible: the
        -- quiet window is what now keeps wake-time spawning out.
        local host = Osi.GetHostCharacter()
        if host ~= nil and charKey(char) == charKey(host) then
            setAtCampVar(false)   -- v3.48.2: clear the persisted flag when the host leaves
            log("wild: host LEFT CAMP - quiet ~", WILD_CAMP_QUIET_MS / 1000 ..
                "s (wake/transition grace)")
        end
        if next(campers) == nil then log("wild: camp done - world active again") end
    end)
    Ext.Events.SessionLoaded:Subscribe(function ()
        sessionLoadedMs = MonotonicMs()
        -- v3.48.2: a save made AT CAMP loads without any camp events - restore the
        -- latch from the persisted modvar. The flap window also protects the latch
        -- from the LevelLoaded reset that follows SessionLoaded.
        if atCampVar() then
            -- the host store may not be reachable yet at SessionLoaded - retry a few
            -- times so the restored latch always lands
            for _, delay in ipairs({ 0, 10000, 30000, 60000 }) do
                pcall(Ext.Timer.WaitFor, delay, function ()
                    if atCampVar() and not campers[charKey(Osi.GetHostCharacter() or "")] then
                        local host = Osi.GetHostCharacter()
                        if host ~= nil and host ~= "" then
                            campers[charKey(host)] = true
                            campFlapUntil = MonotonicMs() + WILD_CAMP_QUIET_MS
                            log("wild: restored AT CAMP from save (modvar WildAtCamp, +",
                                delay / 1000 .. "s) - spawns + aggro paused")
                        end
                    end
                end)
            end
        end
        -- v3.48.4 (obs #004): mobs persisted in the save keep their tag but the spawn-time
        -- namefix never re-runs on load - sweep remembered spawn names (a few retries:
        -- the host/entity store is not fully reachable right at SessionLoaded)
        for _, delay in ipairs({ 2000, 10000, 30000, 60000 }) do
            pcall(Ext.Timer.WaitFor, delay, function () SweepSpawnNames("sweep") end)
        end
        log("Wild.lua loaded (level gate:", table.concat(WILD_LEVEL_PATTERNS, " / "), ")")
        pcall(Ext.Timer.WaitFor, wildHeartbeatMs(), heartbeat)
        pcall(Ext.Timer.WaitFor, WILD_MONITOR_MS, monitor)
    end)
end)

-- !chaos_force - targeted test overrides (console callback gets cmd + space-split
-- args, numbers arrive as numbers per the SE console API):
--   !chaos_force                -> show current force state
--   !chaos_force off            -> clear everything
--   !chaos_force spawn on|off   -> every heartbeat passes the chance roll (camp/
--                                  combat/safe-haven/backoff gates STILL apply)
--   !chaos_force type Humanoid  -> force the group flavor (Beast/Monstrosity/
--                                  Humanoid/Undead/Fiend; overrides region theme,
--                                  forces evil packs -> Humanoid = TEAM-mode squads)
--   !chaos_force tier 2         -> force the squad tier (1/2/3)
-- v3.105 the convenience readout the owner asked for: "how many are up, and where?" One line
-- per tracked pack (alive/total, type, faction, map coords, distance from the host, which
-- clock will end it). The same total sits in `!chaos_status` as `groups N/3`.
Ext.RegisterConsoleCommand("chaos_up", function ()
    log("wild packs up:", #groups .. "/" .. WILD_MAX_GROUPS)
    if #groups == 0 then log("  none - the wilds are quiet") return end
    local hx, hz
    local okH, hxx, _, hzz = pcall(Osi.GetPosition, Osi.GetHostCharacter())
    if okH and tonumber(hxx) and tonumber(hzz) then hx, hz = tonumber(hxx), tonumber(hzz) end
    for _, g in ipairs(groups) do
        local live = 0
        for _, guid in ipairs(g.members or {}) do
            if not isDeadGuid(guid) then live = live + 1 end
        end
        local clock = g.idleMs or g.ttlMs
        log("  pack", g.id, "-", live .. "/" .. #(g.members or {}), "alive,",
            tostring(g.type or "?"), g.faction and "(evil)" or "(neutral)",
            string.format("map %.0f, %.0f", g.cx or 0, g.cz or 0),
            hx and g.cx and string.format("%.0fm away",
                math.sqrt((g.cx - hx) ^ 2 + (g.cz - hz) ^ 2)) or "",
            clock and string.format("- fades in ~%dmin",
                math.max(1, math.ceil(clock / 60000))) or "")
    end
end)

Ext.RegisterConsoleCommand("chaos_force", function (_, a1, a2)
    local function show()
        local f = {}
        if WILD_FORCE.roll then f[#f + 1] = "spawn=on" end
        if WILD_FORCE.type then f[#f + 1] = "type=" .. WILD_FORCE.type end
        if WILD_FORCE.tier then f[#f + 1] = "tier=" .. WILD_FORCE.tier end
        log("chaos_force:", #f > 0 and table.concat(f, " ") or "(nothing forced)",
            "| usage: !chaos_force spawn on|off | type <Type>|off | tier 1-3|off | off")
    end
    if a1 == nil then show() return end
    local key = tostring(a1):lower()
    if key == "off" then
        WILD_FORCE.roll, WILD_FORCE.type, WILD_FORCE.tier = false, nil, nil
        log("chaos_force: all overrides cleared")
    elseif key == "spawn" then
        WILD_FORCE.roll = tostring(a2):lower() == "on"
        log("chaos_force: forced spawn =", WILD_FORCE.roll and "ON (every heartbeat)" or "off")
    elseif key == "type" then
        if a2 == nil or tostring(a2):lower() == "off" then
            WILD_FORCE.type = nil
            log("chaos_force: type override cleared")
        else
            local v = tostring(a2)
            WILD_FORCE.type = v
            log("chaos_force: type forced to", v,
                "(valid:", table.concat(DEFAULT_TYPES, "/"), "- evil packs, no theme)")
        end
    elseif key == "tier" then
        local t = tonumber(a2)
        if not t or t < 1 or t > 3 then
            WILD_FORCE.tier = nil
            log("chaos_force: tier override cleared (give 1-3 to force)")
        else
            WILD_FORCE.tier = math.floor(t)
            log("chaos_force: tier forced to", WILD_FORCE.tier)
        end
    else
        show()
    end
end)

-- !chaos_leak - "where do the gear piles come from?" probe (owner reports 2026-11-29).
-- Findings so far (owner ran it in-game): deleting a TEMPORARY actor (what both engines
-- spawn) leaves NOTHING behind, deleting a NON-temporary one leaves its equipment on the
-- ground. So our delete paths are exonerated and the piles must come from the DEATH path -
-- a killed spawn leaves a corpse, and when that body is reaped its gear stays. The owner
-- could not eyeball whether the temp mob was even equipped, so this version reports ITEM
-- FATES in the log instead (IsDestroyed + GetPosition per tracked item): no inspection
-- window needed, just read ChaosReinforcements.log.
--   !chaos_leak         -> temporary actor, delete it            (control: expect clean)
--   !chaos_leak perm    -> non-temporary actor, delete it        (predictably refused: the
--                          call does not remove a non-temporary actor - verified in-game)
--   !chaos_leak kill    -> temporary actor, KILL it, then reap the body
--                          (verified in-game: corpse + loot are both gone - CLEAN)
--   !chaos_leak persist -> the SAVE/LOAD arm (see LEAK_PERSIST below): two temporary
--                          spawns left behind on purpose (one alive, one corpse), guids
--                          written to the profile; the next SessionLoaded reports what
--                          survived. This is the only reaper left that has not been
--                          cleared and it matches the owner's "earlier save" spot.
Ext.RegisterConsoleCommand("chaos_leak", function (_, arg, arg2)
    local mode = tostring(arg or "temp"):lower()
    if mode == "persist" then
        -- optional second word: `perm` leaves NON-temporary actors behind instead, which is
        -- the other candidate fix (a saved, permanent pack would survive the load)
        local temporary = (tostring(arg2 or ""):lower() == "perm") and 0 or 1
        if LEAK_PERSIST_START then
            LEAK_PERSIST_START(temporary)
        else
            log("chaos_leak: persist arm missing")
        end
        return
    end
    if mode == "clear" then
        pcall(Ext.IO.SaveFile, LEAK_PERSIST_FILE or "Chaos_leak_persist.txt", "")
        log("chaos_leak: persist reports stopped")
        return
    end
    if mode ~= "perm" and mode ~= "kill" then mode = "temp" end
    local host = Osi.GetHostCharacter()
    if not host or host == "" then log("chaos_leak: no host character") return end
    local okHP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okHP or not tonumber(px) then log("chaos_leak: host position unreadable") return end
    local base = 5
    local entry = teamEntry("melee_dps", base, nil)
    if not entry then log("chaos_leak: no melee_dps template at level", base) return end
    local temporary = (mode == "perm") and 0 or 1
    local okC, mob = pcall(Osi.CreateAtObject, entry.id, host, temporary, 0, "", 1)
    if not okC or not mob or mob == "" then
        log("chaos_leak: CreateAtObject FAILED -", tostring(mob))
        return
    end
    pcall(Osi.AppearAtPosition, mob, px + 2, py, pz, 0, "", "", 0)
    markSpawned(mob)
    tagAsOurs(mob)
    EquipMob(mob, base, entry, 1, false, false)   -- groupTier 1, no boss/leader
    log("chaos_leak: [" .. mode .. "] spawned", entry.nm, "_Temporary =", temporary, "->", mob)

    local tracked, seenItem = {}, {}
    local function track(label, guid)
        if guid and guid ~= "" and not seenItem[guid] then
            seenItem[guid] = true
            tracked[#tracked + 1] = { label = label, guid = guid }
        end
    end
    -- what does it actually carry? (weapon + body armor are the two gear slots the
    -- equip pipeline reports on; potions/arrows sit in the inventory and are not
    -- visible to the server at all - GOTCHAS 5)
    local function snapshot()
        local okW, w = pcall(Osi.GetEquippedWeapon, mob)
        if okW then track("weapon", w) end
        local okB, b = pcall(Osi.GetEquippedItem, mob, "Breast")
        if okB then track("breast", b) end
        if #tracked == 0 then
            log("chaos_leak: WARNING - no weapon/armor on the mob, equip never landed;",
                "this run cannot judge the gear question")
        else
            for _, it in ipairs(tracked) do
                log("chaos_leak: carries", it.label, it.guid)
            end
        end
    end
    local function itemFates(tag)
        for _, it in ipairs(tracked) do
            local okD, destroyed = pcall(Osi.IsDestroyed, it.guid)
            local okP, ix, iy, iz = pcall(Osi.GetPosition, it.guid)
            local where = (okP and tonumber(ix)) and
                string.format("IN WORLD at %.0f,%.0f,%.0f", ix, iy, iz) or "not in world"
            log("chaos_leak: [" .. tag .. "]", it.label, it.guid,
                "destroyed =", tostring(okD and destroyed or "?"), "|", where)
        end
    end
    local function actorState(tag)
        local okA, ax = pcall(Osi.GetPosition, mob)
        log("chaos_leak: [" .. tag .. "] actor still in world:",
            tostring(okA and tonumber(ax) ~= nil))
    end

    pcall(Ext.Timer.WaitFor, 2000, function ()   -- let TemplateAddedTo auto-equip settle
        snapshot()
        if mode == "kill" then
            local okK, errK = pcall(Osi.ApplyDamage, mob, 9999, "Bludgeoning", host)
            log("chaos_leak: killed it (corpse test):", okK and "sent" or tostring(errK))
            pcall(Ext.Timer.WaitFor, 3000, function ()
                actorState("corpse")
                itemFates("corpse")            -- loot should still exist, in the body
                pcall(Osi.RequestDeleteTemporary, mob)   -- stand-in for the engine's cleanup
                log("chaos_leak: body reaped - checking what the loot did")
                pcall(Ext.Timer.WaitFor, 3000, function ()
                    actorState("body reaped")
                    itemFates("body reaped")   -- IN WORLD = the gear piles, explained
                end)
            end)
        else
            pcall(Osi.RequestDeleteTemporary, mob)
            pcall(Ext.Timer.WaitFor, 3000, function ()
                actorState("after delete")
                itemFates("after delete")
            end)
        end
    end)
end)

-- !chaos_leak persist - the SAVE/LOAD + LEVEL-CHANGE arm (owner rounds 2026-11-29/30).
-- Cleared in-game so far, every one of them: deleting a temporary actor takes its gear
-- with it (`!chaos_leak`); the same call is simply refused on a non-temporary actor
-- (`perm`); deleting a corpse takes its loot with it (`kill`); and after a SAVE/RELOAD our
-- actors are still there as ordinary corpses WITH their gear inside them (owner run
-- 2026-11-29: both actors `present: true dead: 1`, all four items at their actors' exact
-- position, i.e. nothing spilled). So the piles are almost certainly NOT our dead mobs -
-- our bodies stay put. What is still untested is the LEVEL/area change.
-- This arm therefore KEEPS REPORTING on every session load and every level entry until you
-- clear it, and it distinguishes "inside a corpse" from "lying loose on the ground"
-- (IsInInventory / GetInventoryOwner - the first version could not, which made one clean
-- result look alarming):
--   !chaos_leak persist  -> two temporary spawns ~10 m apart (one left alive, one killed
--                           with no player attribution so they do not start a fight), gear
--                           guids written to profile Script Extender/Chaos_leak_persist.txt
--   ...play on (save/load, travel between areas) - each load/level entry logs a report...
--   !chaos_leak clear    -> stop reporting
-- Verdict line to look for: `LOOSE ON THE GROUND` with its actor gone = the piles, explained.
LEAK_PERSIST_FILE = "Chaos_leak_persist.txt"
local leakReportedAt = -100000   -- MonotonicMs of the last report (dedupes the +3s timers)

LEAK_PERSIST_START = function (temporary)
    temporary = temporary or 1
    local host = Osi.GetHostCharacter()
    if not host or host == "" then log("chaos_leak: persist - no host character") return end
    local okHP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okHP or not tonumber(px) then log("chaos_leak: persist - host position unreadable") return end
    local base = 5
    local entry = teamEntry("melee_dps", base, nil)
    if not entry then log("chaos_leak: persist - no melee_dps template at level", base) return end

    local actors = {}
    -- two LIVE spawns 10 m apart, nothing is killed: the owner's failing case is a wild
    -- group that was standing there when the game was saved (a dead pack survives - that is
    -- already proven - so only a live one can produce "gear with no bodies")
    local function spawnOne(label, offX, offY)
        local okC, m = pcall(Osi.CreateAtObject, entry.id, host, temporary, 0, "", 1)
        if not okC or not m or m == "" then
            log("chaos_leak: persist - CreateAtObject FAILED for", label)
            return nil
        end
        pcall(Osi.AppearAtPosition, m, px + offX, py + offY, pz, 0, "", "", 0)
        markSpawned(m)
        tagAsOurs(m)
        EquipMob(m, base, entry, 1, false, false)
        actors[#actors + 1] = { label = label, guid = m, items = {} }
        return m
    end
    spawnOne("liveA", 10, 0)
    spawnOne("liveB", -10, 3)

    pcall(Ext.Timer.WaitFor, 2000, function ()   -- let the auto-equip settle first
        local lines = {}
        lines[#lines + 1] = string.format("mode|temporary=%d", temporary)
        lines[#lines + 1] = string.format("placed|%.1f|%.1f|%.1f", px, py, pz)
        for _, a in ipairs(actors) do
            local okW, w = pcall(Osi.GetEquippedWeapon, a.guid)
            if okW and w and w ~= "" then a.items[#a.items + 1] = { label = "weapon", guid = w } end
            local okB, b = pcall(Osi.GetEquippedItem, a.guid, "Breast")
            if okB and b and b ~= "" then a.items[#a.items + 1] = { label = "breast", guid = b } end
            local okP, ax, ay, az = pcall(Osi.GetPosition, a.guid)
            lines[#lines + 1] = string.format("actor|%s|%s|%.1f|%.1f|%.1f", a.label, a.guid,
                okP and tonumber(ax) or 0, okP and tonumber(ay) or 0, okP and tonumber(az) or 0)
            log("chaos_leak: persist - left", a.label, "actor", a.guid, "carrying",
                #a.items, "tracked item(s)")
            for _, it in ipairs(a.items) do
                lines[#lines + 1] = string.format("item|%s|%s|%s", a.label, it.label, it.guid)
            end
        end
        local okS, errS = pcall(Ext.IO.SaveFile, LEAK_PERSIST_FILE, table.concat(lines, "\n"))
        if okS then
            log("chaos_leak: persist - recorded", #actors, "actor(s) to", LEAK_PERSIST_FILE,
                "- reports on every load / level change until !chaos_leak clear")
        else
            log("chaos_leak: persist - SaveFile FAILED:", tostring(errS))
        end
    end)
end

-- report arm: runs after a session load AND after every level entry, deduped so the two
-- timers cannot double-log the same event
local function checkLeakPersist(origin)
    local now = MonotonicMs()
    if now - leakReportedAt < 10000 then return end
    local ok, text = pcall(Ext.IO.LoadFile, LEAK_PERSIST_FILE)
    if not ok or type(text) ~= "string" or text == "" then return end
    leakReportedAt = now
    log("chaos_leak: [reload] probe report (", origin or "?", ") - actor/item fates:")
    for line in text:gmatch("[^\r\n]+") do
        local kind, a, b, c = line:match("^(%w+)|([^|]*)|?([^|]*)|?(.*)$")
        if kind == "actor" then
            local okP, ax, ay, az = pcall(Osi.GetPosition, a and b)
            local okD, dead = pcall(Osi.IsDead, b)
            log("chaos_leak: [reload] actor", a, b, "present:",
                tostring(okP and tonumber(ax) ~= nil), "dead:", tostring(okD and dead or "?"),
                (okP and tonumber(ax)) and string.format("at %.0f,%.0f,%.0f", ax, ay, az) or "")
        elseif kind == "item" then
            local owner, label, guid = a, b, c
            local okD, destroyed = pcall(Osi.IsDestroyed, guid)
            local okI, inInv = pcall(Osi.IsInInventory, guid)
            local okO, holder = pcall(Osi.GetInventoryOwner, guid)
            local state
            if okD and tonumber(destroyed) == 1 then
                state = "destroyed - went with its actor"
            elseif okI and tonumber(inInv) == 1 then
                state = "inside holder " .. tostring(okO and holder or "?")
            else
                local okP, ix, iy, iz = pcall(Osi.GetPosition, guid)
                state = (okP and tonumber(ix)) and
                    string.format("LOOSE ON THE GROUND at %.0f,%.0f,%.0f", ix, iy, iz)
                    or "no position and not destroyed (?)"
            end
            log("chaos_leak: [reload] item of the", owner, "actor -", label, guid, "->", state)
        elseif kind == "placed" then
            log("chaos_leak: [reload] probe spot was", a, b, c, "- walk there and look")
        elseif kind == "mode" then
            log("chaos_leak: [reload] probe was written with", a,
                "- both actors LIVE, so a live pack's fate is what this report shows")
        end
    end
    log("chaos_leak: [reload] LOOSE ON THE GROUND while its actor is gone = the gear piles")
end

pcall(function ()
    local function delayed(origin)
        pcall(Ext.Timer.WaitFor, 3000, function () pcall(checkLeakPersist, origin) end)
    end
    Ext.Events.SessionLoaded:Subscribe(function () delayed("session load") end)
    -- a level change is the one reaper we have not observed yet (actors of an earlier area)
    Ext.Osiris.RegisterListener("LevelLoaded", 1, "after", function ()
        delayed("level entry")
    end)
end)

-- v3.59: adopt the packs that came back with the save, so the concurrency cap sees them and
-- the idle reaper governs them.
-- v3.63 ⚠️ a game-clock timer armed inside the SessionLoaded handler is LOST in the level
-- transition: the owner's 3-minute session showed no adopt line at all, while the Osiris monitor
-- ticked away. Two triggers, ONCE each, whichever comes first - SessionLoaded + 5 s realtime, and
-- Osiris LevelGameplayStarted (2 args) + 3 s realtime, i.e. after the level is actually up. The
-- +3 s also keeps adopt from mistaking "entities not restored yet" for "pack is gone".
local adoptDone = false
local function adoptOnce(origin)
    if adoptDone then return end
    adoptDone = true
    log("wild: adopt pass (triggered by", tostring(origin) .. ")")
    adoptPersistedGroups()
end

local okSub, errSub = pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        pcall(Ext.Timer.WaitForRealtime, 5000, function () pcall(adoptOnce, "SessionLoaded+5s") end)
    end)
end)
if not okSub then log("wild: SessionLoaded subscribe FAILED -", tostring(errSub)) end

local okEvt, errEvt = pcall(function ()
    Ext.Osiris.RegisterListener("LevelGameplayStarted", 2, "after", function ()
        pcall(Ext.Timer.WaitForRealtime, 3000, function () pcall(adoptOnce, "LevelGameplayStarted+3s") end)
    end)
end)
if not okEvt then log("wild: LevelGameplayStarted listener FAILED -", tostring(errEvt)) end


-- v3.73 KIT INSPECTOR (`!chaos_kit [guid]`) ---------------------------------------
-- Offline the kit is readable from CHAOS_Teams.txt (DefaultBoosts of the CHAOST_ entry),
-- but during a playtest the interesting half is what the ENGINE made of it: how many
-- slots does the live entity have, what abilities after the UCL progressions, which
-- spells actually landed in the spellbook. This dumps both sides for one mob:
--   !chaos_kit          -> the live group member nearest to the host (adopted packs count)
--   !chaos_kit <guid>   -> that specific character
-- Identity/ability/HP lines use Osi queries only (GetStatString/GetLevel/GetAbility/
-- GetHitpoints - all proven in this codebase); the spellbook + action-resource lines
-- read entity components defensively (shapes per docs/vendor/bg3se-Lua-API.md: pairs
-- iteration is supported on engine objects; every read is pcall-wrapped so a shape
-- surprise logs a hint instead of killing the command).
Ext.RegisterConsoleCommand("chaos_kit", function (_, arg)
    local target = tostring(arg or "")
    if target == "" then
        local host = Osi.GetHostCharacter()
        if not host or host == "" then log("chaos_kit: no host character") return end
        local okHP, hx, hy, hz = pcall(Osi.GetPosition, host)
        if not okHP or not tonumber(hx) then log("chaos_kit: host position unreadable") return end
        local best, bestD
        for _, g in ipairs(groups) do
            for _, guid in ipairs(g.members or {}) do
                local okP, mx, my, mz = pcall(Osi.GetPosition, guid)
                if okP and tonumber(mx) then
                    local d = math.sqrt((mx - hx)^2 + (my - hy)^2 + (mz - hz)^2)
                    if not bestD or d < bestD then best, bestD = guid, d end
                end
            end
        end
        if not best then
            log("chaos_kit: no live group members to inspect -",
                "spawn one first (!chaos_force spawn on + wait for the next heartbeat),",
                "or pass a guid: !chaos_kit <guid>")
            return
        end
        target = best
        log("chaos_kit: nearest member", target,
            string.format("(%.0f m from host)", bestD or 0))
    end

    -- identity: Osi queries only
    local okS, stat = pcall(Osi.GetStatString, target)
    stat = (okS and stat) and tostring(stat) or nil
    local okL, lvl = pcall(Osi.GetLevel, target)
    local okH, hp = pcall(Osi.GetHitpoints, target)
    local okM, mhp = pcall(Osi.GetMaxHitpoints, target)
    log("chaos_kit:", stat or "?", "| level", tostring(okL and lvl or "?"),
        "| HP", tostring(okH and hp or "?") .. "/" .. tostring(okM and mhp or "?"))
    pcall(function ()
        log("chaos_kit: name:", tostring(Ext.Entity.Get(target).DisplayName.Name:Get()))
    end)
    local ab = {}
    for _, a in ipairs({"Strength","Dexterity","Constitution","Intelligence","Wisdom","Charisma"}) do
        local okA, v = pcall(Osi.GetAbility, target, a)
        ab[#ab + 1] = a:sub(1, 3) .. " " .. (okA and tostring(v) or "?")
    end
    log("chaos_kit: abilities:", table.concat(ab, ", "))

    -- kit side: the shipped DefaultBoosts of the CHAOST stat entry
    if stat and stat:match("^CHAOST_") then
        local okSt, entry = pcall(Ext.Stats.Get, stat)
        local okB, boosts = pcall(function ()
            return okSt and entry and tostring(entry.DefaultBoosts) or ""
        end)
        if okB and boosts and boosts ~= "" then
            local spells, passives, res, other = {}, {}, {}, {}
            for t in boosts:gmatch("[^;]+") do
                local tok = t:match("^%s*(.-)%s*$") or t
                local sp = tok:match("^UnlockSpell%(([^,;]+)")
                local pa = tok:match("^UnlockPassive%(([^,;)]+)")
                local re = tok:match("^ActionResource%((.+)")
                if sp then spells[#spells + 1] = sp
                elseif pa then passives[#passives + 1] = pa
                elseif re then res[#res + 1] = re
                else other[#other + 1] = tok end
            end
            if #spells > 0 then
                log("chaos_kit: kit spells (" .. #spells .. "):", table.concat(spells, ", "))
            end
            if #passives > 0 then
                log("chaos_kit: kit passives (" .. #passives .. "):", table.concat(passives, ", "))
            end
            if #res > 0 then
                log("chaos_kit: kit slot/resource boosts:", table.concat(res, "; "))
            end
            if #other > 0 then
                log("chaos_kit: kit other boosts:", table.concat(other, "; "))
            end
        end
    end

    -- live side: entity components (defensive; shapes documented only partially)
    local function try(tag, fn)
        local ok, err = pcall(fn)
        if not ok then log("chaos_kit:", tag, "FAILED -", tostring(err)) end
    end
    try("live spellbook", function ()
        local ent = Ext.Entity.Get(target)
        local list, i = {}, 0
        for _, s in pairs(ent.SpellBook.Spells) do
            i = i + 1
            if i > 40 then break end
            list[#list + 1] = tostring(s.SpellUUID)
        end
        log("chaos_kit: live spellbook (" .. #list .. "):", table.concat(list, ", "))
    end)
    try("live resources", function ()
        local ent = Ext.Entity.Get(target)
        local comp = ent.ActionResources
        local shown = 0
        local okR = pcall(function ()
            for k, v in pairs(comp.Resources) do
                if shown >= 12 then return end
                local s = tostring(v)
                if #s > 80 then s = s:sub(1, 80) .. "..." end
                log("chaos_kit: live resource", tostring(k), "=", s)
                shown = shown + 1
            end
        end)
        if not okR or shown == 0 then
            local names = {}
            pcall(function () for k in pairs(comp) do names[#names + 1] = tostring(k) end end)
            log("chaos_kit: ActionResources shape not dumpable (properties:",
                #names > 0 and table.concat(names, ", ") or "unreadable", ")")
        end
    end)
    log("chaos_kit: done")
end)

-- v4.2 DESPAWN-ALL SWITCH exports (docs/despawn-all-switch.md section 8) ------------------
-- Server/DespawnAll.lua enumerates and clears the group registry through these; the table
-- is a file-local upvalue. Deletion itself stays in the orchestrator so every source
-- (wild / registry / nemesis / gear) goes through ONE delete path.
function WildGroupsSnapshot()
    local out = {}
    for _, g in ipairs(groups) do
        local members = {}
        for _, guid in ipairs(g.members or {}) do members[#members + 1] = tostring(guid) end
        out[#out + 1] = { id = g.id, members = members }
    end
    return out
end

function WildClearGroups()
    local n = #groups
    groups = {}
    pendingEngage = nil   -- its members are being deleted by the orchestrator right now
    persistGroups()       -- writes the now-empty ChaosGroups ledger (established clear pattern)
    log("wild: group registry cleared by despawn-all (", n, " group(s))")
    return n
end
