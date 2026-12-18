-- ChaosReinforcements chaos/reinforcement engine (server side). Ext.Require'd AFTER
-- Common.lua (log + constants), CreatureDB.lua (CHAOS_DB) and Equip.lua (EquipMob).
--
-- Owner spec: stacking trigger (base 30%, +10..30% per miss);
-- budget = hostLevel x rand(2-4) x party knob; reinforcements match the ENCOUNTER's creature
-- family; leader rolls only when a pack of >= 2 spawned, ~90% in-type / ~10% cross-type via
-- the AFFINITY map, spawned OUTSIDE the budget (jackpot escalation); at host level <= 2 mobs
-- never exceed the player's level.
--
-- Learnings baked in (see docs/HANDOVER.md):
--   - NO Osi.SetLevel calls anywhere (game hard-crash 2026-11-01: it faults inside
--     OsirisWrappers::CallWrapper -> bg3.exe; pcall cannot survive native crashes -
--     and it only sets the level NUMBER, never rescales fixed monster stat blocks);
--     difficulty control happens at PICK time (CreatureDB native stats + GATES below).
--   - SE databases are keyed by ARITY: DB_Is_InCombat has 2 columns -> Get(nil, nil) via
--     table.unpack({}, 1, ncols). Appending nils to a table does not grow it.
--   - Companions ("Companion..." factions) are friendly; party size via
--     CombatGetInvolvedPartyMembersCount when in a combat.
--   - Anchors: spawn next to the fight's own enemies ("near their allies"); the host char is
--     only a fallback when the fight could not be classified.

-- Tunables ------------------------------------------------------------------
-- (test knobs TEST_MODE/LEADER_TEST removed v3.33 - controlled iteration on
--  specifics replaced blanket force-triggers; console: !chaos_wolf probes spawns)
-- v3.74: chance/stack/budget/cap/leader knobs come from the DIFFICULTY PROFILE
-- (Common.lua diffProfile()) - baseline keeps the historical values exactly; Tactician
-- and Honour scale them up (extra dice, second waves and full-random wave types).
local BUDGET_LO, BUDGET_HI = 2, 4   -- budget = hostLevel * rand(LO,HI) * profileMul, costs hp/10
local PARTY_KNOB = 0.15             -- +15% budget per party member beyond 4
local SAME_TYPE_LEADER = 90         -- % of leaders drawn from the pack's own type
local WAVE_DELAY_MS = 1500         -- let enemies enter combat before we classify the fight
local SECOND_WAVE_DELAY_MS = 12000  -- honour: gap before a second wave lands
-- v3.83 arrival timing + long-fight pressure (owner spec, knobs live in DIFF_PROFILES):
-- a triggered wave ARRIVES on round P.waveRound instead of at CombatStarted, announced up
-- front so a fast finish turns them back; and the long-fight LADDER (v3.84, re-timed in
-- v3.85) gets a handful of fixed roll windows around a party-aware anchor instead of an
-- every-round accumulator, so a stalled fight faces real pressure that it can still escape.
-- ESC_WAVE_PENALTY keeps a ladder wave fair when this combat already got a wave (owner:
-- "unfair to bring this in at full strength").
local ESC_WAVE_PENALTY = 15       -- ladder strength -15% when a wave already landed here
local ESC_STRENGTH_FLOOR = 20     -- never shrink the tier-1 wave below the light band
local ESC_BUDGET_FLOOR = 3        -- never shrink an escalation to a token single mob
-- v3.84 escalation LADDER (owner: "later intervals at increasingly higher budgets, to put a
-- real timer on fight duration" + wave 3 "is likely a party wipe if it spawns"). Tier N's
-- budget multiplies the strength of the escalation that landed FIRST, so the ladder scales
-- with how big the first one rolled instead of being a flat table.
local ESC_TIER_MUL = { 1, 2, 3 }        -- tier 1 as rolled, tier 2 double, tier 3 triple
local ESC_CAP_MUL = { [2] = 1.5, [3] = 2 }  -- the per-combat spawn cap would otherwise clip
local ESC_SPAWN_CEILING = 16            -- a 3x wave must not turn into a lag spike either
-- v3.84 nudge toasts: the round after a wave landed, vague on purpose (the next wave is a
-- roll, not a promise). The last tier's nudge is the long one.
local NUDGE_TOAST_MS = 3000
local NUDGE_ELITE_TOAST_MS = 10000
-- Save-load quiet window (owner 2026-11-01: loading a save into an ONGOING fight
-- re-fires CombatStarted ~12 s after SessionLoaded -> a second reinforcement wave
-- spawned around a restored goblin fight). Rolls are suppressed this long after
-- every session load; live log showed CombatStarted at +16 s vs SessionLoaded +4 s.
local LOAD_QUIET_MS = 20000

-- v3.29 team-mode reinforcements (option 2, owner: "humans among goblins is too odd" -
-- combat reinforcements get the same CHAOST class-team composer as wild squads, with
-- ONE donor race per wave matching the fight's dominant enemy race).
local TEAM_MIN_LEVEL = 3        -- below this, CHAOST baked levels bypass the calibrated
                                -- low-level pool GATES (a lvl-3 team vs a lvl-2 party is
                                -- a TPK) -> legacy gated-pool path instead
local TEAM_CHAOS_CHANCE = 20    -- % of waves that ignore the enemy race for a random one
local TEAM_COST = 0.7           -- member cost ~= lvl * this (baked CHAOST hp ~ 11/lvl but
                                -- class chars are squishier per HP than fixed monsters)

-- HP boost formerly in GustavDev Status_BOOST.txt (HEALTHBOOST_HARDCORE, disabled there
-- 2026-10-31 for calibration). Lua-side reimplementation will use a custom stats file;
-- "" = off. Do not enable while calibrating native mob stats.
local MOB_HP_BOOST = ""

-- native-stat gates: at low levels pick creatures that are NATIVELY harmless:
-- hp/AC/ability caps per host level, plus an ExtraAttack ban (the Merregon's 2x hits were
-- the actual killer). From level 3 anything goes except heavy types (HEAVY_TYPES/HEAVY_LEVEL).

-- race string (Osiris GetRace) -> creature type; grow from discovery logs.
-- v3.33 additions verified against vanilla stats _Type chains (Bugbear/Gnoll ->
-- _Humanoid, Raven -> _Critter -> _Beast, Ogre -> _Giants = the DB's own Giant typing;
-- Bugbear was a live "type ?" in the owner's log). HalfElf/Halfling mirror the
-- RACE_TO_DONOR keys (Common.lua). Meazel = name seen in owner reports, race string
-- unverified - an entry that never matches is harmless.)
local RACE_TO_TYPE = {
    Wolf = "Beast", Bear = "Beast", Bat = "Beast", Hyena = "Beast", Panther = "Beast",
    Spider = "Beast", Rat = "Beast", Crocodile = "Beast", Raven = "Beast",
    Goblinoid = "Humanoid", Goblin = "Humanoid", Hobgoblin = "Humanoid", Duergar = "Humanoid",
    DwarfHill = "Humanoid", Human = "Humanoid", HalfOrc = "Humanoid", Githyanki = "Humanoid",
    Tiefling = "Humanoid", DrowElf = "Humanoid", ElfHigh = "Humanoid", HalfElf = "Humanoid",
    Halfling = "Humanoid", Bugbear = "Humanoid", Gnoll = "Humanoid", Meazel = "Humanoid",
    Imp = "Fiend", Devil = "Fiend", Demon = "Fiend",
    Skeleton = "Undead", Zombie = "Undead", Ghoul = "Undead",
    -- v3.93: live-verified in the owner's log ("enemy: BASE_Undead_Vampire_… lvl 1 race Vampire
    -- type ?"), which also left our wild-pack typing blind for vampires (type "?")
    Vampire = "Undead", Ghast = "Undead", Mummy = "Undead", Wight = "Undead",
    Banshee = "Undead", Specter = "Undead", Lich = "Undead", DarkJusticiar = "Undead",
    Owlbear = "Monstrosity", Bulette = "Monstrosity", HookHorror = "Monstrosity",
    Worg = "Monstrosity", DisplacerBeast = "Monstrosity",
    Ogre = "Giant",
}

-- valid leader types per pack type: same type first, then plausible "in charge of" types.
-- (An undead leading wolves would be weird; a humanoid beastmaster or an owlbear pack alpha
-- would not. Humanoid packs are the most permissive - monsters enslave goblins all the time.)
local AFFINITY = {
    Aberration = { "Aberration", "Humanoid" },
    Beast = { "Beast", "Monstrosity", "Humanoid" },
    Celestial = { "Celestial", "Humanoid" },
    Construct = { "Construct", "Humanoid" },
    Dragon = { "Dragon", "Humanoid" },
    Elemental = { "Elemental", "Humanoid" },
    Fey = { "Fey", "Humanoid" },
    Fiend = { "Fiend", "Humanoid" },
    Giant = { "Giant", "Humanoid", "Monstrosity" },
    Humanoid = { "Humanoid", "Giant", "Monstrosity", "Fiend" },
    Monstrosity = { "Monstrosity", "Beast", "Humanoid" },
    Ooze = { "Ooze", "Humanoid" },
    Plant = { "Plant", "Fey", "Humanoid" },
    Undead = { "Undead", "Humanoid" },
}

local misses = 0
local seen = {}
local currentLevel = ""       -- v3.76: tutorial gate - no reinforcement rolls on ^TUT_
local loadQuietUntil = 0     -- MonotonicMs() deadline: no reinforcement rolls after a session load
local combatRoster = {}   -- combatGuid -> { participant guids, via EnteredCombat }
local rosterPlayers = {}  -- guid -> true (skip list), refreshed per wave
local raceDumped = false

-- v3.83 per-combat bookkeeping for the round clock (Rounds.lua). A combat gets armed when it
-- passes the GATES, not when the opening roll wins: the long-fight escalation is its own lever
-- and must also punish fights the opening roll skipped.
--   pending  = a warned-about wave that is waiting for its arrival round
--   waves    = waves this combat already got (escalation fairness)
--   escWaves = ladder waves this combat already got (P.escMaxWaves cap = ladder length)
--   escTier  = the tier currently being attempted (1..P.escMaxWaves; > max = ladder spent)
--   escSlotDone[t] = this tier's roll window t already happened (v3.85 windows)
--   escBaseRound   = what the tier's window offsets count from: the party-aware anchor for
--                    tier 1, the end of the free timeslot for later tiers
--   escalateFrom    = the party-aware anchor for this combat
--   escBaseStrength = strength % of this combat's FIRST ladder wave: the ruler the
--                     later tiers multiply (v3.84)
--   escLastRound    = round the last ladder wave landed; the free timeslot counts from it
--   escQuietUntil   = the ladder pauses through this round (v3.84 free timeslot)
--   nudgeAt         = round to fire the vague long-fight nudge toast (v3.84)
--   secondWavePct   = this encounter's drawn second-wave chance (v3.85, 0-band = never)
local armed = {}
local function armCombat(combatId)
    if not combatId or combatId == "" then return nil end
    local cs = armed[combatId]
    if not cs then
        local n = 0
        for _ in pairs(armed) do n = n + 1 end
        if n >= 40 then armed = {} end   -- old combats are long dead (same cap as combatRoster)
        cs = { pending = false, waves = 0, escWaves = 0,
               escTier = 1, escSlotDone = {}, escBaseRound = nil,
               escBaseStrength = nil, escLastRound = nil, escQuietUntil = nil,
               nudgeAt = nil, secondWavePct = nil }
        armed[combatId] = cs
    end
    return cs
end

-- v3.84 (owner): the round after ANY wave lands, put up one vague nudge toast - "you are
-- making a lot of noise; wrap it up" - without promising a wave or a round. Armed after the
-- opening wave and after each escalation wave, skipped when the ladder is spent.
local function armNudge(cs, P, round)
    if not (P.escalate and P.escalate > 0) then return end
    if (cs.escWaves or 0) >= (P.escMaxWaves or 1) then return end
    cs.nudgeAt = round + 1
end

-- v3.83: what the engine is doing with the round clock, for !chaos_rounds (owner playtest).
-- Joined into ONE line because the log is line-based.
function ChaosRoundsDebug()
    local P = diffProfile()
    local parts = {}
    for id, cs in pairs(armed) do
        local wave
        if cs.pending then wave = "warned, arrives round " .. (P.waveRound or 2)
        elseif cs.waves > 0 then wave = cs.waves .. " landed"
        else wave = "not rolled" end
        local anchor = cs.escBaseRound or escalateRoundFor(P, PARTY_BASELINE) or 0
        -- v3.85: the ladder is a handful of fixed windows, so show them and which are spent
        local tier = math.min(cs.escTier or 1, P.escMaxWaves or 1)
        local spent = (cs.escTier or 1) > (P.escMaxWaves or 1)
        local wins, txt = RoundEscWindowRounds(P, tier, anchor), {}
        for i, r in ipairs(wins) do
            txt[i] = ("r%d%s"):format(r, cs.escSlotDone[i] and " (rolled)" or "")
        end
        local ladder = ("ladder tier %d/%d: %s"):format(tier, (P.escMaxWaves or 1),
            spent and "SPENT (all tiers rolled or missed)" or table.concat(txt, " "))
        if cs.escBaseStrength then
            ladder = ladder .. (", tier-1 wave %d%% -> tiers x1/x2/x3"):format(cs.escBaseStrength)
        end
        if cs.escQuietUntil then ladder = ladder .. (", quiet through round %d"):format(cs.escQuietUntil) end
        if cs.nudgeAt then ladder = ladder .. (", nudge round %d"):format(cs.nudgeAt) end
        if cs.secondWavePct then ladder = ladder .. (", second-wave draw %d%%"):format(cs.secondWavePct) end
        parts[#parts + 1] = ("%s: wave %s | ladder waves %d/%d, anchor round %d%s, %s"):format(
            tostring(id), wave, cs.escWaves, (P.escMaxWaves or 1), anchor,
            cs.escalateFrom and "" or " (party-4 estimate)", ladder)
    end
    if #parts == 0 then
        return "round policy: no armed combat (gates skipped it, toggle off, or it was cleaned up)"
    end
    return "round policy: " .. table.concat(parts, " ;; ")
end

local function rand(lo, hi) return math.random(lo, hi) end

-- v3.110 (owner request 2026-12-18): equipment gate = the creature's OWN proficiency
-- group - the same generic rule the wild path uses (Wild.lua:699/710) - replacing the
-- coarse fight-type check (etype/ltype == "Humanoid") on the reinforcement spawn sites.
-- Innate attackers (unarmed, no prof: wolves, bulettes, imps) still get nothing;
-- prof-carrying monsters (minotaur, azer, mind flayer, skeletons, cambions - 40
-- non-humanoid DB entries) now carry weapons/armor/potions/support in reinforcement
-- waves too: a lever for the non-humanoid power gap. CHAOST team entries carry no prof
-- field and keep their explicit always-equip (true / teamLeader).
local function canEquip(entry)
    return entry ~= nil and entry.prof ~= nil and entry.prof ~= ""
end

-- spawn ----------------------------------------------------------------------
local function spawnCreature(anchor, entry, targetLevel, doEquip, base)
    local ok, created = pcall(function ()
        -- v3.49 arg FIX: CreateAtObject is (TemplateId, Anchor, Temporary, PlaySpawn,
        -- SpawnFinishEvent, MatchOrientation) - this call used to pass rand(1,3) dx/dy
        -- (the pre-2026-11-01 belief that args 3/4 were offsets), so every reinforcement
        -- spawn got _Temporary = 1..3 and PlaySpawn = 1..3 instead of flags. Now matches
        -- the wild engine: temporary actor, no play-spawn animation.
        local created = Osi.CreateAtObject(entry.id, anchor, 1, 0, "", 1)
        if created and created ~= "" then
            -- NO Osi.SetLevel here (game hard-crash 2026-11-01: SetLevel faulted inside
            -- bg3se OsirisWrappers::CallWrapper -> bg3.exe; pcall cannot survive engine
            -- crashes - and v3.3 proved SetLevel only sets the level NUMBER, it never
            -- rescales fixed monster stat blocks, i.e. cosmetic next to the crash risk).
            -- v3.30 ORDER FIX (owner Orthon log 2026-11-01): check the NATIVE level
            -- BEFORE SetFaction(EVIL)/hostility. Flipping the faction of an over-level
            -- mob dragged it into combat, and the deferred delete then refused to
            -- delete a combatant - lvl-10 devils survived in a lvl-5 fight (nameless,
            -- because the name-fix path never ran for despawned mobs). While neutral,
            -- the mob never engages and the ladder-delete outside combat succeeds.
            local okG, lvlNow2 = pcall(Osi.GetLevel, created)
            local lvlNow = tonumber(okG and lvlNow2 or nil)
            if entry.nm then FlavorNameFix(created, entry.nm) end   -- blank-name fallback (Flavor.lua); before the despawn branch so even STUCK survivors get named
            if lvlNow and base and lvlNow > base + LEVEL_JITTER + OVERLEVEL_TOLERANCE then
                log("over-level despawn:", entry.id, "lvl", lvlNow,
                    "> base", base, "+ tolerance - re-picking")
                ScheduleOverlevelDelete(created, entry.id, "")
                return nil
            end
            pcall(Osi.SetFaction, created, EVIL)
            local okX, eX = pcall(Osi.SetHostileAndEnterCombat, EVIL, HERO, created, anchor)
            log("spawn", entry.id, "hp", entry.hp, "ac", entry.ac or "?",
                "str", entry.str or entry.dex or "?",
                (entry.ea and "ExtraAttack " or ""), "lvl", entry.lvl or lvlNow or "?",
                (okX and "hostile" or ("hostility threw: " .. tostring(eX))))
            markSpawned(created)
            tagAsOurs(created)
            applyHonourBoost(created)   -- v3.75: honour-only random buff on our spawns too
            if doEquip then EquipMob(created, base or 1, entry) end
            return created
        else
            log("spawn FAILED", entry.id)
            return nil
        end
    end)
    if not ok then log("spawn threw for", entry.id) end
    return ok and created or nil
end

-- discovery: enemy intel + types ----------------------------------------------
local function isFriendly(guid)
    if rosterPlayers[guid] then return true end
    local okF, fac = pcall(Osi.GetFaction, guid)
    if okF and type(fac) == "string" then
        return fac:sub(1, 4) == "Hero"          -- player chars: "Hero Player1_<guid>"
            or fac:sub(1, 9) == "Companion"    -- NPC-keeper/hired companions (Laezel etc.)
    end
    return false
end

local function discover(combatId, players)
    if not raceDumped then
        raceDumped = true
        -- v3.36 log-hygiene: Ext.DumpExport of a Race resource is HUNDREDS of lines
        -- (Description blob etc.) and made the main log unreadable (owner). It was a
        -- one-off race-format probe; the race work now runs on GetRace discovery
        -- lines + tools/grow_race_to_type.py, so the dump goes to its own file in
        -- the profile "Script Extender/" folder (Ext.IO.SaveFile, proven route)
        -- and stays out of the combat log entirely.
        pcall(function ()
            local all = Ext.StaticData.GetAll("Race")
            local first = all and all[1]
            local res = first and Ext.StaticData.Get(first, "Race")
            if res then
                Ext.IO.SaveFile("Chaos_race_dump.txt", Ext.DumpExport(res))
                log("Race static sample written to profile file Chaos_race_dump.txt")
            else
                log("Race static sample: none")
            end
        end)
    end

    rosterPlayers = {}
    for _, g in ipairs(players) do rosterPlayers[g] = true end

    -- union of the combat DB (2 columns) and the EnteredCombat roster for this combat
    local candidates = {}
    for _, g in ipairs(factGuids("DB_Is_InCombat", 2)) do
        candidates[#candidates + 1] = g
    end
    for _, g in ipairs(combatRoster[combatId] or {}) do
        candidates[#candidates + 1] = g
    end

    local enemies, dedup, skipped = {}, {}, {}
    for _, g in ipairs(candidates) do
        if g and g ~= "" and not dedup[g] and not isFriendly(g) then
            dedup[g] = true
            if not isCharacterGuid(g) then
                -- v3.104 (obs #014): a stolen-goods brawl rosters the goods too - potions,
                -- torches, bombs, mushroom piles, toxic walls, decoder fireflies. They are not
                -- mobs: they used to inflate the enemy count (19 "enemies", ~9 mobs), skew the
                -- dominant-type pick, hand out CHAOS_HONOUR_BOOST to a potion and let the
                -- patrol guard match on an item's faction.
                skipped[#skipped + 1] = tostring(g)
            else
                local lvl = select(2, pcall(Osi.GetLevel, g))
                local race = select(2, pcall(Osi.GetRace, g, 0))
                local fac = select(2, pcall(Osi.GetFaction, g))
                local t = RACE_TO_TYPE[tostring(race)] or "?"
                log("enemy:", g, "lvl", lvl, "race", race, "type", t, "faction", fac)
                applyHonourBoost(g)   -- v3.75: honour random buff on world enemies in the fight
                enemies[#enemies + 1] = { guid = g, level = tonumber(lvl), race = tostring(race),
                                           type = t, fac = tostring(fac) }
            end
        end
    end
    if #skipped > 0 then
        local shown = {}
        for i = 1, math.min(3, #skipped) do shown[#shown + 1] = skipped[i] end
        log("discovery: skipped", #skipped, "non-character participant(s):",
            table.concat(shown, ", ") .. (#skipped > 3 and " ..." or ""))
    end
    return enemies
end

local function dominantType(enemies)
    local counts = {}
    for _, e in ipairs(enemies) do
        if e.type ~= "?" then counts[e.type] = (counts[e.type] or 0) + 1 end
    end
    local best, n = nil, 0
    for t, c in pairs(counts) do if c > n then best, n = t, c end end
    return best
end

-- How many player characters this combat is really up against. Never below the DB_Players
-- count: the involved-count read can lag (v3.30 owner log: party 6 seen, involved said 1,
-- players were still trickling into the fight 1.5 s after CombatStarted).
local function partyInCombat(combatId)
    local party = #factGuids("DB_Players", 1)
    local okN, n = pcall(Osi.CombatGetInvolvedPartyMembersCount, combatId)
    if combatId and okN and tonumber(n) and tonumber(n) > party then party = tonumber(n) end
    return party
end

-- main wave -------------------------------------------------------------------
-- The budget of ONE normal wave (owner's "can we call a function to get the budget of a
-- group" ask, v3.83): hostLevel x rand(BUDGET_LO,BUDGET_HI) x difficulty x party knob, plus
-- the profile's extra dice. Split out so the long-fight escalation can size itself as a
-- share of it.
local function waveBudget(base, combatId, P)
    local party = partyInCombat(combatId)
    local budget = math.floor(base * rand(BUDGET_LO, BUDGET_HI) * P.budgetMul
                              * (1 + PARTY_KNOB * math.max(0, party - 4)))
    -- v3.74 difficulty lever: extra dice - each successful roll at the wave chance adds
    -- more budget, i.e. additional mobs join the SAME wave (tactician +1 die, honour +2)
    for i = 1, P.extraDice do
        if rand(1, 100) <= P.reinforce then
            local bonus = math.max(1, math.floor(base * rand(1, 2)))
            budget = budget + bonus
            log("wave: extra die", i, "won - +" .. bonus .. " budget (difficulty " .. P.label .. ")")
        end
    end
    return budget, party
end

-- depth > 0 = an extra wave (honour second wave / escalation): never chains into another
-- opts (v3.83): { kind = "wave"|"second"|"escalation", strengthPct = share of a normal budget,
--                 spawnCap = mob-count override for the big ladder tiers (v3.84) }
local function reinforce(host, enemies, combatId, depth, opts)
    depth = depth or 0
    opts = opts or {}
    local P = diffProfile()
    -- v3.84: a ladder tier's crowd is allowed past the difficulty's per-combat cap - a 3x
    -- budget clipped to cap-1 mobs would make the elite warband a lie.
    local spawnCap = opts.spawnCap or (P.maxSpawns - 1)
    -- never stack reinforcements on top of our own patrols/leftovers (owner request:
    -- wave survivors became a roving pack, and the engine waved again onto them).
    -- Ownership = our registry or our own tag (both persist), NEVER the faction:
    -- WILD_EVIL_FACTION is vanilla's generic evil-NPC faction and vanilla mobs wear it too
    -- (obs #014: a Duergar-squad fight in the Underdark had it on every mob, and two rolled
    -- waves were cancelled as "our own patrol"). The guard names what it matched.
    for _, e in ipairs(enemies) do
        local ours, channel = isOurs(e.guid)
        if ours then
            markSpawned(e.guid)
            log("fight vs our own patrol - no reinforcements (", e.guid,
                "is ours by " .. tostring(channel) .. ")")
            return 0
        end
    end
    local okL, hostLevel = pcall(Osi.GetLevel, host)
    local base = (okL and tonumber(hostLevel)) or 3
    local budget, party = waveBudget(base, combatId, P)
    if opts.strengthPct then
        budget = math.max(ESC_BUDGET_FLOOR, math.floor(budget * opts.strengthPct / 100))
        log("wave: escalation strength", opts.strengthPct .. "% -> budget", budget)
    end
    -- anchor at the fight's own enemies when we know them ("reinforcements arrive near their
    -- allies"); the host is only a fallback for fights we could not classify
    local anchors = {}
    for _, e in ipairs(enemies) do anchors[#anchors + 1] = e.guid end
    if #anchors == 0 then anchors = { host } end

    local etype = dominantType(enemies)
    -- no heavy types (dragons, giants...) below HEAVY_LEVEL even if the encounter is one
    if not etype or (HEAVY_TYPES[etype] and base < HEAVY_LEVEL) then
        etype = DEFAULT_TYPES[rand(1, #DEFAULT_TYPES)]
    end
    if not gatedPool(etype, base) then etype = DEFAULT_TYPES[rand(1, #DEFAULT_TYPES)] end
    -- v3.74 honour chaos lever: a share of waves ignores the fight's type entirely and
    -- rolls a fully random one - the "anything can join this fight" roll
    if rand(1, 100) <= P.chaosType then
        local chaos = DEFAULT_TYPES[rand(1, #DEFAULT_TYPES)]
        if gatedPool(chaos, base) then
            log("wave: CHAOS type override -", chaos, "instead of the fight's", etype,
                "(" .. P.chaosType .. "% roll, difficulty " .. P.label .. ")")
            etype = chaos
        end
    end
    local targetLevel = targetLevelFor(base)
    log("wave: type", etype, "budget", budget, "(base", base, "x2-4 x" .. P.budgetMul,
        "difficulty " .. P.label .. ", party", party .. ")",
        "spawnlevel", targetLevel, "anchors", #anchors,
        base <= SOFT_CAP_LEVEL and "gate " .. base or "")

    -- v3.29 TEAM MODE (option 2, owner spec): Humanoid fights with enough budget run
    -- the CHAOST class-team composer (slots/roles/level like wild squads) instead of
    -- the bag-of-pool-mobs pick, and ONE donor race for the whole wave matching the
    -- fight's dominant enemy race (goblin fight -> goblin squad, not human mobs).
    -- Gated to base >= TEAM_MIN_LEVEL: below that, baked CHAOST levels bypass the
    -- calibrated low-level pool GATES. TEAM_CHAOS_CHANCE keeps a random race mix.
    local teamMode, teamSlotList, teamRaceKey, teamLevel, teamCost = false, nil, nil, nil, 0
    if etype == "Humanoid" and base >= TEAM_MIN_LEVEL and CHAOS_TEAMS ~= nil then
        teamRaceKey = dominantRaceKey(enemies)
        local races = donorRaces()
        if #races > 0 and (not teamRaceKey or rand(1, 100) <= TEAM_CHAOS_CHANCE) then
            teamRaceKey = races[rand(1, #races)]
        end
        teamLevel = teamLevelFor(base)
        teamCost = math.max(2, math.ceil(teamLevel * TEAM_COST))
        local size = math.min(spawnCap, math.floor(budget / teamCost))  -- leader slot free
        if size >= 2 then
            teamMode = true
            teamSlotList = teamSlots(size)
            log("wave: TEAM mode -", table.concat(teamSlotList, "/"),
                "race", teamRaceKey or "?", "lvl", teamLevel, "cost", teamCost, "size", size)
        end
    end

    -- pack first (leader gets a separate allowance, and only rolls for packs >= 2)
    local spawned, spent = 0, 0
    local leaderName = nil   -- v3.83: rolled name folded into the one wave toast
    EquipResetPending()
    local fails = 0
    if teamMode then
        for i = 1, #teamSlotList do
            local role = teamSlotList[i]
            local entry = teamEntry(role, teamLevel, teamRaceKey)
            if not entry then
                log("team: no CHAOST template for", role, "- pool fallback")
            end
            local created = entry and spawnCreature(anchors[rand(1, #anchors)], entry,
                                                    teamLevel, true, base)
            if entry and not created then
                log("team: slot", role, "spawn failed - pool retry")
                entry = nil
            end
            if not entry then
                local pool = gatedPool("Humanoid", base)
                if pool then
                    pool = poolForRace(pool, teamRaceKey) or pool   -- keep the squad coherent
                    local e = pool[rand(1, #pool)]
                    if e then
                        created = spawnCreature(anchors[rand(1, #anchors)], e, targetLevel, canEquip(e), base)
                        if created then spent = spent + e.cost end
                    end
                end
            end
            if created then spawned = spawned + 1 end
        end
        if spent == 0 then spent = spawned * teamCost end   -- log bookkeeping only
    else
    while spawned < spawnCap and budget - spent > 0 do
        local e = pickFrom(etype, budget - spent, base)
        if not e then
            e = pickFrom(DEFAULT_TYPES[rand(1, #DEFAULT_TYPES)], budget - spent, base)
        end
        if not e then
            log("pack: nothing fits budget", budget - spent, "at level", base)
            break
        end
        local created = spawnCreature(anchors[rand(1, #anchors)], e, targetLevel, canEquip(e), base)
        if created then
            spawned, spent = spawned + 1, spent + e.cost
        else
            fails = fails + 1   -- over-level despawn or spawn failure: re-pick
            if fails >= 3 then log("pack: giving up after 3 failed spawns"); break end
        end
    end
    end   -- if teamMode / else legacy pack

    -- leader: roll once per pack (>= 2 mobs); same type ~90%, cross-type from the AFFINITY map.
    -- Spawned OUTSIDE the budget - the 10% roll is the "fight just got serious" jackpot.
    if spawned >= 2 then
        local chance = P.leader
        if rand(1, 100) <= chance then
            local ltype = etype
            -- no cross-type surprises while the low-level ceiling is active (lvl-1 owlbear = TPK)
            if base > SOFT_CAP_LEVEL and rand(1, 100) > SAME_TYPE_LEADER then
                local opts = {}
                for _, t in ipairs(AFFINITY[etype] or {}) do
                    if t ~= etype then opts[#opts + 1] = t end
                end
                if #opts > 0 then ltype = opts[rand(1, #opts)] end
            end
            -- v3.33 race-coherent leader (B2): in TEAM mode the jackpot boss comes from
            -- the SAME donor race's CHAOST roster (a "Goblin Warlord" beats a random
            -- stranger leading goblins). tank first (beefy = bossly), wildcard backup;
            -- the baked LevelOverride is capped to what spawnCreature's over-level guard
            -- tolerates (base + LEVEL_JITTER + OVERLEVEL_TOLERANCE) so a boss can never
            -- leak or despawn. Cross-type chaos rolls still draw pool mobs on purpose.
            local leader, teamLeader = nil, false
            if teamMode and ltype == etype then
                local llvl = math.min(base + LEVEL_JITTER + OVERLEVEL_TOLERANCE,
                                      math.min(12, teamLevel + rand(0, 2)))
                leader = teamEntry("tank", llvl, teamRaceKey)
                      or teamEntry("wildcard", llvl, teamRaceKey)
                teamLeader = leader ~= nil
                if not leader then
                    log("leader: no CHAOST tank/wildcard for race", teamRaceKey, "lvl", llvl, "- pool fallback")
                end
            end
            if not leader then leader = pickLeaderFrom(ltype, base) end
            if leader then
                local lvl = leader.fixedLevel
                    or (base <= SOFT_CAP_LEVEL and base or targetLevel + rand(0, 2))
                log("leader:", teamLeader and ("TEAM race " .. (teamRaceKey or "?"))
                                              or ("type " .. ltype),
                    "(pack", etype .. ")", leader.id,
                    "hp", leader.hp or "baked", "lvl", lvl, "(outside budget)")
                local created = spawnCreature(anchors[rand(1, #anchors)], leader, lvl, teamLeader or canEquip(leader), base)
                if created then
                    spawned = spawned + 1
                    -- v3.83: silent - the rolled villain name is folded into the single wave
                    -- toast below (two toasts back to back only replace each other)
                    local okF, nm = pcall(FlavorLeader, created, host, true)
                    if okF and type(nm) == "string" and nm ~= "" then leaderName = nm end
                end
            else
                log("leader: no", ltype, "entries in DB")
            end
        end
    end
    log("wave done:", spawned, "spawned, pack", spent, "/", budget, "spent (leader outside budget)")

    -- v3.83 (owner idea 1): a wave joining a live fight used to be invisible - only the wild
    -- packs said anything. One short toast per wave (the client shows one at a time), wording
    -- rolled in Flavor.lua with the fight's creature family substituted in. Suppressed when
    -- nothing actually spawned, so a toast never lies about the battlefield.
    if spawned > 0 then
        Announce(JoinToast(opts.kind or "wave", etype, opts.strengthPct, leaderName),
                 JOIN_TOAST_MS)
    end

    -- v3.74 honour lever: a triggered wave can be followed by a SECOND wave ~12 s later
    -- v3.85 (owner): the second-wave chance is drawn PER ENCOUNTER from P.secondWaveMin..Max
    -- and carried on the combat, so most encounters draw near zero and a real cascade stays
    -- rare. Now available on every difficulty, unlike the flat honour-only 35% of v3.74.
    -- (depth guard: the second wave never chains into a third)
    local sw = opts.secondWavePct or 0
    if depth == 0 and sw > 0 and rand(1, 100) <= sw then
        log("wave: SECOND WAVE incoming in", SECOND_WAVE_DELAY_MS / 1000, "s (",
            sw .. "% encounter draw, difficulty " .. P.label .. ")")
        pcall(Ext.Timer.WaitFor, SECOND_WAVE_DELAY_MS, function ()
            local okH, host2 = pcall(Osi.GetHostCharacter)
            if okH and host2 and host2 ~= "" then
                reinforce(host2, discover(combatId, factGuids("DB_Players", 1)), combatId, 1,
                          { kind = "second" })
            end
        end)
    end
    return spawned   -- v3.104: the caller counts ONLY waves that actually landed (obs #014:
                     -- two cancelled waves still drove the ladder's size penalty)
end

-- send a scheduled wave into the fight it was armed for (v3.83). kind drives the toast
-- wording; strengthPct (escalation only) sizes the wave as a share of a normal budget;
-- warned = the party got the "inbound" toast for THIS wave, so a stand-down must close that
-- loop with feedback (owner log 2026-12-06: the engine fired `CombatRoundStarted raw 3` one
-- second before `CombatEnded`, so the wave armed, stood down, and the player heard nothing
-- after being warned).
-- The small settle delay is kept for every path: at CombatStarted it lets the enemies finish
-- entering the fight, at a round boundary it lets the round-transition animations settle.
-- opts (v3.85, a table because the positional version had six args): { kind = "wave" |
-- "second" | "escalation", round, strengthPct, warned, tier, secondWavePct }
local function deliverWave(combatId, opts)
    opts = opts or {}
    local kind, tier = opts.kind or "wave", opts.tier
    log("wave scheduled:", kind, "for combat", combatId or "(current fight)",
        "at round", opts.round or "?",
        opts.strengthPct and (", strength " .. opts.strengthPct .. "%") or "",
        (tier and tier > 1) and ("(ladder tier " .. tier .. ")") or "")
    pcall(Ext.Timer.WaitFor, WAVE_DELAY_MS, function ()
        -- the settle delay is a window the fight can close in: never drop a wave into a
        -- battle that finished while it was on its way
        if RoundsEnded and RoundsEnded(combatId) then
            log("wave stood down:", kind, "- the fight ended before it landed")
            if warned then Announce(JoinToast("turned"), JOIN_TOAST_MS) end
            return
        end
        local okH, host = pcall(Osi.GetHostCharacter)
        if not okH then log("GetHostCharacter threw:", host); return end
        if not host or host == "" then log("no host anchor, giving up"); return end
        local players = factGuids("DB_Players", 1)
        local enemies = discover(combatId, players)
        log("party:", #players, "enemies:", #enemies)
        local cs = combatId and armed[combatId] or nil
        -- depth: the on-schedule wave can still chain the honour second wave; an escalation
        -- wave never chains anything (depth 1) - the round clock is the only thing that
        -- gets to add waves after it
        -- v3.84: the ladder's big tiers outgrow the difficulty's per-combat cap, and a 3x
        -- budget clipped to cap-1 mobs would not read as an elite warband. ESC_SPAWN_CEILING
        -- keeps the crowd this side of a lag spike.
        local spawnCap = nil
        if tier and tier >= 2 then
            local Pd = diffProfile()
            spawnCap = math.min(ESC_SPAWN_CEILING,
                                math.floor((Pd.maxSpawns - 1) * (ESC_CAP_MUL[tier] or tier)))
            log("wave: ladder tier", tier, "- spawn cap", Pd.maxSpawns - 1, "->", spawnCap)
        end
        local landed = reinforce(host, enemies, combatId, kind == "wave" and 0 or 1,
                  { kind = kind, strengthPct = opts.strengthPct, spawnCap = spawnCap,
                    secondWavePct = opts.secondWavePct })
        -- v3.104 (obs #014): a wave that got cancelled at delivery time used to count as one
        -- that landed, so a silent cancel still cost the next wave 15% of its size.
        if cs and landed and landed > 0 then cs.waves = cs.waves + 1 end
    end)
end

-- listeners --------------------------------------------------------------------
local ok, err = pcall(function ()
    -- save-load quiet window: loading a save into an ONGOING fight makes the game
    -- re-fire CombatStarted (live log 2026-11-01: SessionLoaded +04 s, CombatStarted
    -- +16 s -> a second wave spawned around the restored fight). Suppress rolls for
    -- LOAD_QUIET_MS after every session load; a fresh fight inside that window is
    -- rare and only costs one roll.
    Ext.Events.SessionLoaded:Subscribe(function ()
        local now = MonotonicMs()
        if now then
            loadQuietUntil = now + LOAD_QUIET_MS
            log("SessionLoaded: reinforcement rolls quiet for", LOAD_QUIET_MS / 1000, "s (save-load restore guard)")
        else
            loadQuietUntil = 0   -- clock unavailable: no window, behave like before
        end
    end)

    -- v3.76 tutorial gate: track the level so CombatStarted can skip ^TUT_ (lvl 1-2 party,
    -- ultra-squishy - owner: no reinforcements on the Nautiloid). The wild engine already
    -- gates TUT out via its ^WLD_ allowlist; this closes the reinforcement side.
    Ext.Osiris.RegisterListener("LevelLoaded", 1, "after", function (level)
        currentLevel = tostring(level)
        if currentLevel:find("^TUT_") then
            log("tutorial level", currentLevel, "- reinforcement rolls DISABLED")
        end
    end)

    -- roster: track who actually entered each combat (backup for the DB read)
    Ext.Osiris.RegisterListener("EnteredCombat", 2, "after", function (object, combatGuid)
        local roster = combatRoster[combatGuid]
        if not roster then
            local n = 0
            for _ in pairs(combatRoster) do n = n + 1 end
            if n >= 40 then combatRoster = {} end   -- old combats are long dead
            roster = {}; combatRoster[combatGuid] = roster
        end
        roster[#roster + 1] = object
    end)

    -- fight bookends (v3.36, owner: spawned-group fights are a single line, hard to
    -- spot when scrolling): a loud separator per combat START/END, unconditional
    -- (toggles/quiet windows don't suppress them - pure readability). Wild-group
    -- aggros fire CombatStarted too, so spawned fights get bookended as well.
    Ext.Osiris.RegisterListener("CombatEnded", 1, "after", function (combatId)
        log("================ COMBAT", combatId, "ENDED =================")
    end)

    Ext.Osiris.RegisterListener("CombatStarted", 1, "after", function (combatId)
        if seen[combatId] then return end
        seen[combatId] = true
        log("================ COMBAT", combatId, "STARTED ================")

        -- in-game toggle (Toggle.lua shout): no rolls, stack untouched
        if not CHAOS_STATE.reinforce then
            log("CombatStarted", combatId, "skipped (reinforcements toggled OFF)")
            return
        end

        -- save-load quiet window (see SessionLoaded subscription above): the game
        -- re-fires CombatStarted when it restores an in-progress fight on load.
        -- Don't roll AND don't touch the miss stack - this isn't a real encounter.
        local nowMs = MonotonicMs()
        if loadQuietUntil > 0 and nowMs and nowMs < loadQuietUntil then
            log("CombatStarted", combatId, "skipped: save-load quiet window (restored combat?)")
            return
        end

        -- v3.76 tutorial gate: no reinforcement rolls on ^TUT_ levels (lvl 1-2 party).
        -- Like the quiet window: skip the roll AND leave the miss stack untouched.
        if currentLevel:find("^TUT_") then
            log("CombatStarted", combatId, "skipped: tutorial level", currentLevel)
            return
        end

        local P = diffProfile()

        -- v3.83: arm this combat's round bookkeeping as soon as it passes the gates - the
        -- long-fight escalation is its own lever and must also cover fights whose opening
        -- roll missed (owner: a drawn-out fight needs its own danger)
        local cs0 = armCombat(combatId)
        if cs0 then
            -- v3.85 (owner): draw this encounter's second-wave chance up front, from
            -- P.secondWaveMin..Max. Most draws land near zero, so the "a second group lands
            -- on top of the first" cascade stays rare instead of being a difficulty constant.
            cs0.secondWavePct = rand(P.secondWaveMin or 0, P.secondWaveMax or 0)
            if (P.secondWaveMax or 0) > 0 then
                log("encounter draw: second wave", cs0.secondWavePct .. "%",
                    "(band 0-" .. P.secondWaveMax .. "%, difficulty " .. P.label .. ")")
            end
        end

        -- v3.85 (owner): the miss stack can now only lift a profile up to its own ceiling
        -- (chanceCap 33/45/60), so "reinforcements in every fight" stops being the norm:
        -- at its highest the opening roll fires one time in three on baseline.
        local chance = math.min(P.chanceCap or 100, P.reinforce + misses * rand(P.stackMin, P.stackMax))
        local roll = rand(1, 100)
        if roll > chance then
            misses = misses + 1
            log("CombatStarted", combatId, "no reinforcements (roll", roll, ">", chance, "stack", misses .. ")")
            return
        end
        misses = 0
        log("CombatStarted", combatId, "TRIGGERED (chance", chance .. "%, difficulty", P.label
            .. ") - the wave lands on round", P.waveRound or 2)

        -- v3.83 (owner idea 2): the wave does not land on the spot any more. Warn the party
        -- up front, so "finish this fast and they never show" is a real choice, and let the
        -- round clock deliver it on P.waveRound (CombatEnded before that cancels it).
        Announce(JoinToast("incoming"), JOIN_TOAST_MS)
        local cs = armed[combatId]
        if cs then cs.pending = true end
    end)
end)
if ok then log("Chaos.lua loaded; DB types:", CHAOS_DB and "ok" or "MISSING") else log("registration threw:", err) end

-- v3.83: the round clock (Rounds.lua) drives arrival timing and the long-fight escalation.
-- Its own pcall on purpose: a missing Rounds.lua must not take the listeners above with it.
pcall(function ()
    RoundsSubscribe(function (combatId, round, ended)
        local cs = armed[combatId]
        if not cs then return end   -- combat never armed: toggle off, tutorial, load-quiet
        local P = diffProfile()

        if ended then
            if cs.pending then
                cs.pending = false
                log("COMBAT", combatId, "over in round", round,
                    "- warned reinforcements turned back")
                Announce(JoinToast("turned"), JOIN_TOAST_MS)
            end
            armed[combatId] = nil
            return
        end

        -- the in-game shout / !chaos_toggle stops everything round-driven too
        if not CHAOS_STATE.reinforce then return end

        -- v3.84 nudge: the round after a wave landed. Deliberately vague (owner: "a gentle
        -- nudge - you might regret it, or you might not, you don't know"): the next wave is
        -- still a dice roll, so the toast only says the noise is carrying.
        if cs.nudgeAt and round >= cs.nudgeAt then
            cs.nudgeAt = nil
            local nextTier = (cs.escWaves or 0) + 1
            local kind = nextTier >= 3 and "nudgeElite" or "nudge"
            log("escalation nudge: combat", combatId, "round", round, "-", kind,
                "(wave", nextTier .. " of", (P.escMaxWaves or 1), "still possible)")
            Announce(JoinToast(kind),
                     kind == "nudgeElite" and NUDGE_ELITE_TOAST_MS or NUDGE_TOAST_MS)
        end

        if cs.pending and round >= (P.waveRound or 2) then
            cs.pending = false
            deliverWave(combatId, { kind = "wave", round = round, warned = true,
                                    secondWavePct = cs.secondWavePct })
            armNudge(cs, P, round)   -- the opening wave counts too: same nudge next round
        end

        -- owner idea 3 + the v3.85 ladder WINDOWS: a fight that will not end must become
        -- dangerous, but never inevitably so (owner: "there should always be a chance it will
        -- [not] happen"). Tier 1 gets THREE rolls around the party-aware anchor
        -- (anchor-2 / anchor / anchor+2 at 8/30/50%), tiers 2-3 get TWO rolls after the free
        -- timeslot (25/50%), all clamped by P.escChanceCap. Miss every window of a tier and
        -- the ladder is spent for this fight, because a tier only exists if the one before it
        -- landed - so a long fight really can stay escalation-free. Size: tier 1 = 20% + 5% a
        -- round (later means worse, cap escCap), tier N = ESC_TIER_MUL[N] x that.
        -- The anchor resolves on the first round tick, not at CombatStarted: the involved
        -- party count is not settled that early (v3.30). Note: save/loading mid-fight clears
        -- `armed` (the Lua state resets), so a restored fight restarts its ladder.
        if P.escalate and P.escalate > 0
           and (cs.escTier or 1) <= (P.escMaxWaves or 1) then
            if not cs.escBaseRound then
                local party = partyInCombat(combatId)
                cs.escalateFrom = escalateRoundFor(P, party)
                cs.escBaseRound, cs.escTier, cs.escSlotDone = cs.escalateFrom, 1, {}
                log("round policy: combat", combatId, "- party", party .. " -> escalation anchor round",
                    cs.escBaseRound, "(party-4", P.escalate .. ", floor", (P.escalateFloor or 4) .. ")",
                    "- tier 1 windows in rounds",
                    table.concat(RoundEscWindowRounds(P, 1, cs.escBaseRound), "/"))
            end
            if not (cs.escQuietUntil and round <= cs.escQuietUntil) then
                local slot, chance = RoundEscNextSlot(P, cs.escTier, round, cs.escBaseRound, cs.escSlotDone)
                if slot then
                    cs.escSlotDone[slot] = true
                    local roll, wins = rand(1, 100), RoundEscWindowRounds(P, cs.escTier, cs.escBaseRound)
                    log("escalation window: combat", combatId, "tier", cs.escTier,
                        "window", slot .. "/" .. #wins, "round", round, chance .. "%", "rolled", roll,
                        (roll <= chance) and " HIT" or (" miss (" .. (#wins - slot) ..
                            " window(s) left this tier, waves so far " .. cs.escWaves .. ")"))
                    if roll <= chance then
                        local tier = cs.escTier
                        local strength
                        if tier == 1 then
                            strength = RoundEscSizeFor(P, round)
                            if cs.waves > 0 then
                                strength = math.max(ESC_STRENGTH_FLOOR, strength - ESC_WAVE_PENALTY)
                                log("escalation: this combat already had", cs.waves,
                                    "wave(s) - strength -" .. ESC_WAVE_PENALTY .. "% ->", strength .. "%")
                            end
                            cs.escBaseStrength = strength   -- the ruler for the tiers above
                        else
                            strength = RoundEscStrength(cs.escBaseStrength, tier, ESC_TIER_MUL)
                            log("escalation ladder: tier", tier, "=",
                                (ESC_TIER_MUL[tier] or tier) .. "x the tier-1 wave",
                                "(" .. (cs.escBaseStrength or 0) .. "%) ->", strength .. "%")
                        end
                        cs.escWaves = tier
                        local grace = RoundEscGrace(P, round, cs.escLastRound)
                        cs.escLastRound = round
                        cs.escQuietUntil = round + grace
                        cs.escTier, cs.escSlotDone = tier + 1, {}
                        cs.escBaseRound = cs.escQuietUntil   -- next tier's windows: +2 and +5
                        if cs.escTier <= (P.escMaxWaves or 1) then
                            cs.nudgeAt = round + 1
                            log("escalation: wave", tier, "lands in round", round, "(strength",
                                strength .. "%) - quiet through round", cs.escQuietUntil, "(grace",
                                grace .. " rounds), tier", cs.escTier, "windows in rounds",
                                table.concat(RoundEscWindowRounds(P, cs.escTier, cs.escBaseRound), "/"),
                                "- nudge in round " .. cs.nudgeAt)
                        else
                            cs.nudgeAt = nil
                            log("escalation: wave", tier, "lands in round", round, "(strength",
                                strength .. "%) - ladder spent - quiet through round",
                                cs.escQuietUntil)
                        end
                        deliverWave(combatId, { kind = "escalation", round = round,
                                                strengthPct = strength, tier = tier })
                    elseif slot >= #wins then
                        -- the tier's LAST window missed: windows are spent, and a later tier
                        -- only exists if this one landed, so the ladder is over for this fight
                        log("escalation: tier", cs.escTier, "last window missed in round", round,
                            "- no ladder wave this fight (a later tier needs this one to land)")
                        cs.escTier = (P.escMaxWaves or 1) + 1   -- spent: the outer guard stops here
                    end
                end
            end
        end
    end)
    log("round clock subscribed (arrival round + long-fight escalation armed)")
end)

-- console: !chaos force wave, !chaos_status, !chaos_wolf
Ext.RegisterConsoleCommand("chaos", function ()
    -- force a wave into the current fight NOW: skips the opening roll and the arrival round
    -- (the round clock still keeps running for whatever this combat is armed for)
    log("chaos: forced wave (roll + arrival round skipped)")
    deliverWave(nil, { kind = "wave" })
end)
Ext.RegisterConsoleCommand("chaos_status", function ()
    local n = 0
    for _ in pairs(seen) do n = n + 1 end
    local armedN, pendingN = 0, 0
    for _, cs in pairs(armed) do
        armedN = armedN + 1
        if cs.pending then pendingN = pendingN + 1 end
    end
    local P = diffProfile()
    log("status: difficulty", difficultyTier(), "| level", currentLevel ~= "" and currentLevel or "?",
        currentLevel:find("^TUT_") and "(TUTORIAL: rolls off)" or "",
        "| misses", misses, "combats seen", n, "armed", armedN, "waves pending", pendingN,
        "| wave chance", P.reinforce .. "% +stack " .. P.stackMin .. "-" .. P.stackMax ..
            " capped at " .. (P.chanceCap or 100) .. "%",
        "budget x" .. P.budgetMul, "cap", P.maxSpawns, "leader", P.leader .. "%",
        "extraDice", P.extraDice, "secondWave draw 0-" .. (P.secondWaveMax or 0) .. "% per fight",
        "chaosType", P.chaosType .. "%",
        "| arrival round", P.waveRound or 2,
        "| ladder anchor", P.escalate or "off", "(party-4, floor", (P.escalateFloor or 4) .. ")",
        "tier1 windows", table.concat(P.escW1 or { 8, 30, 50 }, "/") .. "%",
        "tier2+", table.concat(P.escWN or { 25, 50 }, "/") .. "%",
        "each roll capped", (P.escChanceCap or 75) .. "%",
        "ladder waves", P.escMaxWaves or 1, "size cap", (P.escCap or 60) .. "%",
        "| toggles: wilds", CHAOS_STATE.wilds and "ON" or "OFF",
        "reinforce", CHAOS_STATE.reinforce and "ON" or "OFF")
    if type(difficultyEvidence) == "function" then
        -- v3.103: the tier alone could not be trusted (obs #013) - this line says WHICH probe
        -- answered and what each of them actually saw, so a wrong tier names its own cause.
        log("difficulty probe:", difficultyTier(), "-", difficultyEvidence())
    end
    if type(tuneSummaryLine) == "function" then
        -- the numbers above are the LIVE ones (Tune.lua wraps diffProfile); this line names the
        -- knobs the owner bent, so a tuned session can never read as vanilla
        log("tuning (" .. difficultyTier() .. "):", tuneSummaryLine())
    end
    if RoundsStatus then log(RoundsStatus()) end   -- round clock (Rounds.lua)
    if WILD_STATUS then log(WILD_STATUS()) end   -- wild pipeline snapshot (Wild.lua)
end)
Ext.RegisterConsoleCommand("chaos_wolf", function ()
    local host = Osi.GetHostCharacter()
    if host and host ~= "" then
        spawnCreature(host, { id = "Wolf_41da0eff-b533-43cc-a014-218f7d23fa11", hp = 11, cost = 1 }, 1)
    end
end)
-- !chaos_root: are our CHAOST_* root templates registered in the live game?
-- (2026-11-01: every CreateAtObject for CHAOST_* failed - root templates only load
-- as BINARY .lsf from paks; the lsx-only pak registered nothing.)
Ext.RegisterConsoleCommand("chaos_root", function ()
    -- v3.40: newer SE returns a host Map<FixedString, GameObjectTemplate> object, NOT a
    -- Lua table (guard used to reject it as "failed"). pairs() iterates it fine
    -- (Probe.lua's dump proves it); keys are template GUIDs, so match CHAOST on the
    -- value's .Name too.
    local ok, all = pcall(Ext.Template.GetAllRootTemplates)
    if not ok or all == nil then
        log("chaos_root: GetAllRootTemplates failed:", tostring(all))
        return
    end
    local total, found = 0, 0
    local okIt, errIt = pcall(function ()
        for k, v in pairs(all) do
            total = total + 1
            local nm = ""
            pcall(function () nm = tostring(v.Name) end)
            if tostring(k):find("CHAOST") or nm:find("CHAOST") then found = found + 1 end
        end
    end)
    if not okIt then
        log("chaos_root: iteration failed:", tostring(errIt), "obj:", tostring(all))
        return
    end
    log("chaos_root:", found, "CHAOST templates among", total, "root templates",
        found > 0 and "- REGISTERED" or "- NOT LOADED (check pak .lsf!)")
end)

-- !chaos_packs [LUA_PATTERN] -- obs #009 probe (v3.89): the pack give CANNOT report failure
-- (an Osiris CALL returns nil for an unregistered EquipmentSet exactly like it does on
-- success), so the loaded stats table is the only honest witness. Prints how many
-- EquipmentSet entries the game parsed, how many of OUR packs are among them, and writes the
-- matching names (default: our own CHAOS_EQ_* set; pass e.g. "^EQ" for the vanilla underwear
-- and EQP packs) to profile file Chaos_equipment_sets.txt.
-- v3.94: the census type name is rejected by this SE build, so the command arms the probe itself
-- and, with no census, prints per-name witness verdicts (YES/NO/?) for our packs plus the vanilla
-- controls - "NO" only ever appears when those controls read YES (Equip.lua: calibrateWitness).
Ext.RegisterConsoleCommand("chaos_packs", function (_, pattern)
    local ok, err = pcall(DumpEquipmentSets, pattern)
    if not ok then log("chaos_packs threw:", err) end
end)

-- !chaos_packtest [EQP_NAME] [TARGET] -- obs #007 A/B #2 (v3.79) + look-set probe (v3.81) +
-- obs #009 re-test (v3.89): spawn one CHAOST fighter_brute L4 (id from OUR OWN CHAOS_TEAMS
-- table -- hand-typed ids are a trap), TARGET = token like halfelf_m / tiefling_m / halfling_m
-- (default dwarf_f), then apply the pack POST-spawn (default EQP_Duergar_ScaleMail; pass e.g.
-- CHAOS_EQ_Plate to eyeball one of our packs on a specific race before whole-squad testing).
-- v3.89: the command now says up front whether that pack name exists in the loaded stats --
-- that is the line that would have caught obs #009 days earlier.
-- v3.93 obs #010: TARGET may also be a CREATURE - a CreatureDB stats name or id substring
-- ("vampire", "BASE_Undead_Vampire", "ghast"...) or a full template id - so a garment pack can
-- be A/B-ed on a bare monster body in one command, e.g. !chaos_packtest CHAOS_EQ_Outfit_Rich vampire.
-- The log then also prints the spawned creature's race and its default equipment set, which
-- settles what the template is born with vs what the pack adds.
-- v3.94: "in loaded stats" now has three honest answers - YES, NO, and UNCHECKED (no census and
-- a blind witness). Use the ladder in docs/console-commands.md 3.10: our vanity-slot pack, then a
-- vanilla Breast-slot one (EQP_Leather / EQP_Robe), because "nothing appeared" can mean the pack
-- is unregistered, the slot does not exist on that body, or the body cannot compose garments.
-- A full template id as TARGET is passed straight to CreateAtObject - the control for "what a
-- dressed vampire spawn looks like" is vanilla's own Vampire_Spawn_A:
--   !chaos_packtest EQP_Robe c8bdda43-03ed-4e01-a596-bf67d0b8f6d0
-- Lives HERE (not Probe.lua) because Probe.lua is not bootstrapped (reference-only).
local function packtestCreatureId(who)
    if who:find("[a-f%d][a-f%d][a-f%d][a-f%d]%-", 1) then return who end   -- full template id
    local needle = who:lower()
    -- rank matches so a short needle picks the creature it names, not a longer name that merely
    -- contains it ("vampire" must be the Undead Vampire, not BASE_Aberration_VampireSquid):
    --   1 exact id, 2 exact nm, 3 id contains, 4 nm contains (shortest nm wins)
    local best, bestTier, bestLen = nil, 99, 0
    for _, group in pairs(CHAOS_DB or {}) do
        for _, e in ipairs(group) do
            local idl, nml = e.id:lower(), (e.nm or ""):lower()
            local tier, len = nil, math.huge
            if idl == needle then tier, len = 1, #idl
            elseif nml == needle then tier, len = 2, #nml
            elseif idl:find(needle, 1, true) then tier, len = 3, #idl
            elseif nml:find(needle, 1, true) then tier, len = 4, #nml end
            if tier and (tier < bestTier or (tier == bestTier and len < bestLen)) then
                best, bestTier, bestLen = e.id, tier, len
            end
        end
    end
    return best
end
Ext.RegisterConsoleCommand("chaos_packtest", function (_, packName, target)
    local pack = (packName and packName ~= "") and packName or "EQP_Duergar_ScaleMail"
    local who = (target and target ~= "") and target or "dwarf_f"
    local host = Osi.GetHostCharacter()
    if not host or host == "" then log("chaos_packtest: no host"); return end
    local known = EquipmentSetLoaded(pack)
    log("chaos_packtest:", pack, "in loaded stats:",
        known == true and "YES" or (known == false and "NO - give will do nothing" or "UNCHECKED"))
    local id = nil
    if who:match("^[a-z]+_[mf]$") then
        local list = CHAOS_TEAMS and CHAOS_TEAMS["fighter_brute"] and CHAOS_TEAMS["fighter_brute"][4]
        if list then
            for _, s in ipairs(list) do if s:find("_" .. who) then id = s end end
        end
        if not id then log("chaos_packtest: fighter_brute L4 '" .. who .. "' not in CHAOS_TEAMS"); return end
    else
        id = packtestCreatureId(who)
        if not id then log("chaos_packtest: no creature in CHAOS_DB matches '" .. who .. "'"); return end
    end
    local ok, res = pcall(function ()
        local created = Osi.CreateAtObject(id, host, 1, 0, "", 1)
        log("chaos_packtest: spawn", id, "->", created)
        if created and created ~= "" then
            local okR, r = pcall(Osi.GetRace, created, 0)
            log("chaos_packtest: race:", (okR and tostring(r)) or ("threw: " .. tostring(r)))
            local okD, def = pcall(Osi.GetDefaultEquipmentSet, created)
            log("chaos_packtest: default set:", okD and tostring(def) or ("threw: " .. tostring(def)))
            local okP, pr = pcall(Osi.CharacterGiveEquipmentSet, created, pack)
            log("chaos_packtest: GiveEquipmentSet", pack, "->", okP and tostring(pr) or ("threw: " .. tostring(pr)))
            log("chaos_packtest: inspect the mob -- garments visible yes/no (the log cannot tell, GOTCHAS 2)")
        end
    end)
    if not ok then log("chaos_packtest threw:", res) end
end)

-- !chaos_look [n|name-fragment] [PACK] -- obs #011 dress test, v3.96 version.
-- First: dress the pool. Entries whose root template rides the generic BASE_Bipedal body resource
-- compose NOTHING from an equipment pack (obs #011: our packs AND vanilla EQP_Leather/EQP_Robe left
-- the vampire naked), so tools/gen_look_templates.py mints child templates that carry a real
-- CharacterVisualResourceID (the way vanilla dresses its own vampires). Rewriting the pool ids HERE
-- means no spawn call site has to change; the stat block, race and name are untouched.
local function dressPool()
    if not CHAOS_DRESSED or not CHAOS_DB then
        log("chaos: CHAOS_DRESSED/CHAOS_DB missing - pool dressing skipped")
        return
    end
    local n = 0
    for _, group in pairs(CHAOS_DB) do
        for _, e in ipairs(group) do
            local dressed = CHAOS_DRESSED[e.id]
            if dressed then e.id = dressed; n = n + 1 end
        end
    end
    log("chaos: pool dressed -", n, "entr", n == 1 and "y" or "ies", "swapped to a CHAOSDRESSED template")
end
dressPool()

-- The command spawns the bare pool template and EVERY minted variant, each labelled above its head
-- (SetStoryDisplayName is session-local - exactly what a throwaway probe wants). v3.96 spawned only
-- bare+dressed and both landed on the host tile (CreateAtObject has no offset parameter, v3.49 note),
-- which made the report unreadable: "a floating head and then a fully naked vampire", in unknown
-- order. The optional PACK argument re-tests the garment route on each body.
Ext.RegisterConsoleCommand("chaos_look", function (_, which, pack)
    if not CHAOS_LOOK or #CHAOS_LOOK == 0 then
        log("chaos_look: CHAOS_LOOK is empty - run tools/gen_look_templates.py")
        return
    end
    local host = Osi.GetHostCharacter()
    if not host or host == "" then log("chaos_look: no host"); return end
    local needle = (which and which ~= "") and which:lower() or ""
    local picked = {}
    for _, e in ipairs(CHAOS_LOOK) do
        if needle == "" or tostring(e.idx) == needle or e.nm:lower() == needle
           or e.nm:lower():find(needle, 1, true) then
            picked[#picked + 1] = e
        end
    end
    if #picked == 0 then
        log("chaos_look: no match for '" .. needle .. "', known entries:")
        for _, e in ipairs(CHAOS_LOOK) do log("   " .. tostring(e.idx) .. " " .. e.nm) end
        return
    end
    -- v3.101: thirteen ladders means an unfiltered call drops ~27 actors on the host tile, and
    -- overlapping actors make the report unreadable (obs #011). Say so instead of spawning them.
    if needle == "" and #picked > 3 then
        log("chaos_look:", #picked, "entries - too many actors on one tile to judge anything.")
        log("chaos_look: pass a fragment (commoner / guard / harper / stonecursed ...) or an index.")
        for _, e in ipairs(CHAOS_LOOK) do log("   " .. tostring(e.idx) .. " " .. e.nm) end
        return
    end
    for _, e in ipairs(picked) do
        -- v3.100: an entry may be probe-only (minted, not in CHAOS_DRESSED) - say so, or the
        -- owner reads a winning variant as "now live in the pool" when it is not.
        local live = CHAOS_DRESSED and CHAOS_DRESSED[e.base]
        if live then
            log("chaos_look:", e.nm, "- the pool spawns", live)
        else
            log("chaos_look:", e.nm, "- PROBE ONLY: not live yet - promote the winning variant")
            log("chaos_look:   (a \"pool\" label in tools/gen_look_templates.py for pool entries;")
            log("chaos_look:    RACE_VISUALS in tools/gen_teams.py for CHAOST team templates)")
        end
        local lineup = { { label = "BARE", id = e.base, cvrid = "(the pool template's own)",
                          visual = "-", note = "what the engine spawns today" } }
        for _, v in ipairs(e.variants or {}) do lineup[#lineup + 1] = v end
        for _, v in ipairs(lineup) do
            local ok, res = pcall(function ()
                local created = Osi.CreateAtObject(v.id, host, 1, 0, "", 1)
                log("chaos_look:", e.nm, v.label, "->", created, "|", v.id)
                log("chaos_look:   ", v.label, "cvrid", v.cvrid, "| VisualTemplate", v.visual,
                    "|", v.note or "")
                if created and created ~= "" then
                    -- the label is the whole point: without it the owner cannot say which actor
                    -- is which, and every previous answer had to be guessed.
                    local okN = pcall(Osi.SetStoryDisplayName, created, "LOOK " .. v.label)
                    if not okN then log("chaos_look:   " .. v.label .. " label refused") end
                    if pack and pack ~= "" then
                        local okP, pr = pcall(Osi.CharacterGiveEquipmentSet, created, pack)
                        log("chaos_look:   ", v.label, "pack", pack, "->",
                            okP and tostring(pr) or ("threw: " .. tostring(pr)))
                    end
                end
            end)
            if not ok then log("chaos_look threw:", res) end
        end
    end
    log("chaos_look: labels are above the heads (LOOK BARE / LOOK <variant>). The ladder holds the")
    log("chaos_look: PROVEN shape (body resource of a clothed vanilla NPC + VisualTemplate=\"\").")
    log("chaos_look: obs #012 settled the garment route: BARE + pack stays NAKED on every one of")
    log("chaos_look: these bodies, so a PACK argument is only a regression check now.")
    log("chaos_look: Filter to one entry (commoner / guard / harper / vampire / stonecursed ...) -")
    log("chaos_look: a bare !chaos_look spawns every entry's whole lineup on the host tile.")
end)

-- !chaos_pathprobe [distance] -- v3.112: FULL reachability witness, source-proven pattern.
-- v3.111 ran (owner, at the sigil ~(-47, -138)) and proved Ext.Level exists on the server
-- + the call shape (entity handle via Ext.Entity.Get + vec3 table), but the SE console
-- warned "no pathfinding was performed". Source dive (Norbyte/bg3se,
-- BG3Extender/Lua/Libs/Level.inl) explains it: BeginPathfindingImmediate() only ALLOCATES
-- the AiPath and sets source/target -- it does NOT search. The search is
-- Ext.Level.FindPath(path), which runs the engine's AiGrid::FindPathImmediate and RETURNS
-- path->GoalFound (boolean). Immediate paths are auto-released on the next engine tick
-- (that is what the warning was about), so begin + find + release must happen in ONE Lua
-- execution -- exactly what a synchronous findGroupSpot gate would do. AiPath also exposes
-- SearchComplete, DestinationReached, ErrorCause and Nodes (waypoints); Begin* returns nil
-- when the level has no AiGrid. This probe runs the full pattern with a positive control
-- (N m east, default 30 = the wild ring) and a negative control (300 m straight up,
-- unreachable by construction). Read-only; nothing spawns, nothing persists.
Ext.RegisterConsoleCommand("chaos_pathprobe", function (_, distArg)
    local d = tonumber(distArg) or 30
    local host = Osi.GetHostCharacter()
    if not host or host == "" then log("chaos_pathprobe: no host"); return end
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then
        log("chaos_pathprobe: host position unreadable")
        return
    end
    log("chaos_pathprobe: host at", string.format("(%.1f, %.1f, %.1f)", px, py, pz))
    log("chaos_pathprobe: type(Ext.Level) =", type(Ext.Level))
    -- type() only - NEVER == nil on an SE object (GOTCHAS 2: the __eq metatable faults)
    local okE, handle = pcall(Ext.Entity.Get, host)
    if not okE or type(handle) == "nil" then
        log("chaos_pathprobe: Ext.Entity.Get(host) failed:", tostring(handle))
        return
    end
    -- property read that cannot take the whole probe down with it
    local function prop(obj, name)
        local ok, v = pcall(function () return obj[name] end)
        return ok and tostring(v) or ("<" .. name .. " unreadable>")
    end
    local function probe(label, tx, ty, tz)
        local ok, res = pcall(function ()
            local path = Ext.Level.BeginPathfindingImmediate(handle, { tx, ty, tz })
            if type(path) == "nil" then
                return "Begin returned nil - no AiGrid on this level?"
            end
            local found = Ext.Level.FindPath(path)   -- THE search; returns GoalFound
            local n = -1
            local okN, cnt = pcall(function () return #path.Nodes end)
            if okN then n = cnt end
            local line = string.format(
                "%s: FindPath=%s GoalFound=%s SearchComplete=%s DestinationReached=%s ErrorCause=%s waypoints=%d",
                label, tostring(found), prop(path, "GoalFound"), prop(path, "SearchComplete"),
                prop(path, "DestinationReached"), prop(path, "ErrorCause"), n)
            local okR = pcall(Ext.Level.ReleasePath, path)
            if not okR then line = line .. " [ReleasePath threw]" end
            return line
        end)
        log("chaos_pathprobe:", ok and res or ("THREW: " .. tostring(res)))
    end
    probe("positive control, " .. d .. "m east", px + d, py, pz)
    probe("negative control, 300m up", px, py + 300, pz)
    log("chaos_pathprobe: want positive FindPath=true / negative FindPath=false - that pair is")
    log("chaos_pathprobe: the reachability witness a findGroupSpot gate would use (backlog.md).")
end)
