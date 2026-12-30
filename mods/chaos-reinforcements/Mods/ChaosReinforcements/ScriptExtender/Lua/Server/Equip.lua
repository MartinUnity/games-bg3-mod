-- ChaosReinforcements equipment module (server side). Ext.Require'd AFTER Common.lua.
-- Random gear + consumables for spawned humanoid mobs, driven by the creature's OWN stat
-- sheet (CreatureDB `prof` = Proficiency Group, `unarmed` = UnarmedAttackAbility) and the
-- player level, so low-level fights never roll expensive loot:
--   - innate attackers (unarmed, no prof) get NOTHING (never replace innate attacks)
--   - host level 1: always cheapest (simple weapon + light armor), no matter the profile
--   - tier keeps the chaos: tier >= 2 unlocks martial weapons if proficient,
--     tier 3 unlocks medium armor, tier 4 (jackpot) unlocks heavy armor (HEAVY_LEVEL+)
--     and the magic/level-scaled weapon tables ("weapon cost x2" proxy)
--   - WILD groups pass their GROUP tier (core/squad/warband) as the baseline instead of
--     the old per-member re-roll: squad bumps to 2 (20% -> 3), warband to 3 (20% -> 4),
--     boss slot +2; combat reinforcements keep the legacy self-roll (groupTier = nil)
--   - consumables: healing potion is BASELINE (guaranteed from level 3 up, all tiers) so
--     even dps can bail out a teammate with a throw; one extra roll per member from the
--     member-level-band pool (owner spec: low=1-3, mid=4-8, top=9-12) - poisons are the
--     lowest extras, speed the highest (top pool crown jewel, never mid/low)
--   - support slot (class-appropriate, owner spec 2026-11-01): caster = 0-X scrolls,
--     ranged = bow + 0-X special arrow stacks, melee = 0-X strong poisons/grenades;
--     pool band (low/mid/top) follows encounter rank (group tier), count rides the
--     equip tier - ⚠️ NPC scroll/arrow AI use needs in-game confirmation (logged)
--   - role parity (v3.28, owner: reinforcements must LOOK class-appropriate): role =
--     team slot, or template-name guess for pool mobs (Ranger/Hunter... -> ranged;
--     Caster/Cleric/Wizard/Necro... -> caster). Casters get a QUARTERSTAFF (+scrolls),
--     not a rapier lottery; ranged get bows as the PRIMARY weapon (martial tables at
--     tier 2+, level-scaled at tier 4); Shields-proficient melees carry shields
--     (tank slot 100%, other melee ~55%) - finesse/weirdness gated to melee only
-- Gear rolls in via Osi.GenerateTreasure (vanilla random tables, level-segmented); the
-- TemplateAddedTo listener auto-equips it; potions stay in inventory (mob AI drinks them).

local EQUIP_MOBS = true

-- v3.53 leaked-gear tracking: every template we hand a spawn is noted here and resolved to
-- item guids a moment later (Common.lua RememberGear), so the load-time sweep can delete the
-- gear of a temporary actor that did not survive the savegame. Details in Common.lua.
local GEAR_ADDED = {}   -- mob guid -> { templateId, ... }
local function noteGear(mob, template)
    if not mob or not template then return end
    local t = GEAR_ADDED[mob]
    if not t then t = {}; GEAR_ADDED[mob] = t end
    t[#t + 1] = template
end

-- vanilla random treasure tables (Shared TreasureTable.txt)
local T_SIMPLE = "ST_SimpleMeleeWeapons"          -- club/dagger/mace/spear/...
local T_SIMPLE_1 = "ST_SimpleMeleeWeapons_1"      -- level-scaled variant
local T_MARTIAL = "ST_MartialMeleeWeapons"        -- battleaxe/longsword/...
local T_MARTIAL_1 = "ST_MartialMeleeWeapons_1"    -- level-scaled variant
local T_FINESSE = "ST_Finesse_MeleeWeapons"       -- dagger/rapier/scimitar/shortsword
local T_FINESSE_MAGIC = "ST_Finesse_MeleeWeapons_Magic"
-- v3.37 ARMOR FIX (owner: half-elf squad spawned "underwear only" despite AC math
-- proving armor stats): the ST_Light/Medium/HeavyArmor treasure tables reference
-- I_ARM_*_Body loot stats-ids that have NO root template in the live dump
-- (ARM_Leather exists, ARM_Leather_Body does not) -> GenerateTreasure produced
-- ZERO items from them, silently inside pcall. Armor now comes like staff/shields
-- already did: direct TemplateAddTo of real ARM_* root templates (Name_GUID from
-- Chaos_root_templates.txt) -> TemplateAddedTo listener auto-equips -> VISIBLE.
-- Band choice keeps the old proficiency/tier gating.
local ARMOR_BANDS = {
    light  = { "ARM_Padded_63cc7723-245d-4b62-b9e6-5a47283cf777",
               "ARM_Leather_02ae5d88-8044-43df-8363-02a2900776db",
               "ARM_StuddedLeather_19451420-13f6-444c-a15b-7abb6dde3f91" },
    medium = { "ARM_Hide_b78fabcc-d2df-4c74-b5d4-1eda6dc4c071",
               "ARM_ChainShirt_921cd1e1-c39c-44c3-a090-b667322af7f8",
               "ARM_ScaleMail_ca0aafad-0f1e-4d76-8e3b-925397bb436b",
               "ARM_Breastplate_4814825e-23ee-41ed-9784-d9963434150d" },
    heavy  = { "ARM_RingMail_e3a5099a-397a-4bbc-932c-cd0a00043b79",
               "ARM_Splint_8ed82f7e-fdd4-4a9f-94b6-f256c599bfdd",
               "ARM_Plate_95b4e2c4-759a-4d33-a2d1-4e0ee6ed4f29" },
}
-- v3.80 obs #007 FIX (bare legs/feet under armour on humanoid CHAOST spawns): body/leg
-- art is composed ONLY from an equipment PACK at application time - post-spawn
-- TemplateAddTo+auto-equip never recomposes the body. A/B 2026-12-05: our dwarf_f CVRID
-- renders fully clothed with an EQP pack and bare without; Osi.CharacterGiveEquipmentSet
-- applied POST-spawn does compose (live !chaos_packtest dwarf: fully clothed). So the
-- body-armor roll becomes a pack GIVE for CHAOST humanoids (vanilla armor-only packs, no
-- weapon entries -> our weapon kits untouched); no-armor humanoids get the race
-- UNDERWEAR pack (leg layer, doesn't disturb robe/clothes looks). BASE_* monster ids carry
-- no `<race>_<m|f>_` token -> old TemplateAddTo route unchanged for creatures.
-- v3.81: per-spawn RANDOM pack from the band list (owner: whole squads looked identical -
-- same body AND same clothes). Every ARM_* id below appears in vanilla packs (Shared
-- Equipment.txt), i.e. proven to resolve per race. No weapon entries -> kit routes untouched.
-- ⚠️ v3.89 obs #009 (owner: a half-elf wave arrived with no pants and no boots): the v3.81
-- packs shipped as `Stats/Generated/Data/CHAOS_Equipment.txt` and were NEVER REGISTERED -
-- the Data/ channel parses `new entry` blocks only; equipment packs are a FILE-NAME-keyed
-- category (`Stats/Generated/Equipment.txt`, one per vanilla layer; ManyMoreMonsters and
-- FlareCommonerClass on this install both do exactly that). The give then did nothing and
-- the log could not tell us, because an Osiris CALL returns nil for an UNKNOWN set just
-- like it does on success (GOTCHAS 2) - so "equip: PACK CHAOS_EQ_HalfPlate" was zero
-- evidence. Packs moved to the right channel here, and every pick is now checked against
-- the loaded EquipmentSet table before it is handed over, vanilla packs as the net.
local EQUIP_PACKS = {
    light  = { "CHAOS_EQ_Leather", "CHAOS_EQ_Studded" },
    medium = { "CHAOS_EQ_Scale", "CHAOS_EQ_Chain", "CHAOS_EQ_Breastplate",
               "CHAOS_EQ_HalfPlate", "CHAOS_EQ_Studded" },
    heavy  = { "CHAOS_EQ_Ring", "CHAOS_EQ_Splint", "CHAOS_EQ_HalfPlate", "CHAOS_EQ_Plate" },
}
-- vanilla armour-only packs (Shared/Equipment.txt) - last-resort candidates so a stats
-- channel mistake can never strip a squad's legs again; no weapon entries either.
local EQUIP_PACKS_VANILLA = { light = "EQP_Leather", medium = "EQP_ScaleMail", heavy = "EQP_Splint" }
local ROBE_PACK = "CHAOS_EQ_Robe"       -- 40% of no-armor humanoids wear a robe instead of underwear only
local ROBE_PACK_VANILLA = "EQP_Robe"
local UNDERWEAR_PACKS = {
    human = "EQ_Underwear_Humans",   elf = "EQ_Underwear_Elves",
    halfelf = "EQ_Underwear_HalfElves", halfling = "EQ_Underwear_Halflings",
    dwarf = "EQ_Underwear_Duergar",  tiefling = "EQ_Underwear_Tieflings",
    gith = "EQ_Underwear_Githyanki", halforc = "EQ_Underwear_HalfOrcs",
    gnome = "EQ_Underwear_Gnomes",   dragonborn = "EQ_Underwear_Dragonborn",
}

-- v3.93 obs #010 (owner: "my first vampire was completely naked except for the weapon"):
-- the pack route above only ever fired for ids carrying a `<race>_<m|f>_<guid>` token, i.e. our
-- own CHAOST humanoids. Creature spawns from CreatureDB (BASE_Undead_Vampire and friends) have no
-- such token, so they took the armour-ITEM fallback - which cannot compose a body (obs #007) and
-- only overwrites whatever the template was born with. Ground truth from merged.lsx:
-- BASE_Undead_Vampire (stats entry `Vampire`) has NO `Equipment` attribute at all - vanilla's
-- clothed vampires are separate story templates (Vampire_Spawn_Human_Male, Cazador's court) that
-- build_creature_db.py filters out. A BASE_* spawn is a bare body, and the only post-spawn route
-- that composes art is a pack give.
-- So creatures get a GARMENT pack instead of an armour item. Two properties matter:
--   1. no Breast-slot entry -> the creature keeps its NATIVE AC (stats data "Armor"; the Vampire
--      sheet itself says data "ArmorType" "Cloth" - monsters are designed to wear clothes), and
--   2. race-agnostic entries (ARM_Camp_* / ARM_Vanity_Body_*), because a creature's race string is
--      "Vampire"/"Ghoul" and there is no `ARM_Underwear_Vampire` to resolve.
-- Packs live in our Stats/Generated/Equipment.txt (CHAOS_EQ_Outfit_*); the Camp set is first
-- because ARM_Camp_Body/ARM_Camp_Shoes are the garments vanilla itself ships inside packs.
local OUTFIT_PACKS = {
    "CHAOS_EQ_Outfit_Camp", "CHAOS_EQ_Outfit_Traveller", "CHAOS_EQ_Outfit_Shirt",
    "CHAOS_EQ_Outfit_Leathers", "CHAOS_EQ_Outfit_Rags", "CHAOS_EQ_Outfit_Rich",
    "CHAOS_EQ_Outfit_Noble",
}
-- Live race strings (Osiris GetRace) we know are humanoid-shaped and worth dressing. Grown from
-- playtest logs exactly like RACE_TO_TYPE: anything missing logs `equip: LOOK-SKIPPED <race>` and
-- keeps the vanilla look, because a tunic on a spider is worse than a bare vampire.
local CLOTHED_RACES = {
    Vampire = true, Ghoul = true, Ghast = true, Zombie = true, Mummy = true, Wight = true,
    Banshee = true, Specter = true, Lich = true, DarkJusticiar = true, Doppleganger = true,
    Cambion = true, ArchCambion = true, Deva = true, Meenlock = true, Redcap = true,
    Dryad = true, Hag = true, Grell = true, IntellectDevourer = true,
}

-- EquipmentSet entries the running game actually parsed (memoized). Returns nil when the
-- Ext.Stats probe is unavailable/failed, in which case the name is trusted as before.
-- No SE value is ever compared with `nil` (GOTCHAS 2) - truthiness and type() only.
-- v3.93.1 (obs #010 follow-up, live console): `Ext.Stats.GetStats("EquipmentSet")` is NOT a
-- known type name on this SE build - the C++ side prints "Unknown stats entry type:
-- EquipmentSet" and the Lua call returns an EMPTY table, so the gate read 0/17 packs and
-- every give silently fell back / was rejected.
-- v3.94 makes the probe tell us WHY it failed, because a C++ warning line proves nothing about
-- what Lua received: every attempt logs its own shape (threw / entry count / first names), a
-- control type the docs promise (SpellSet, Character) shows whether GetStats works at all on
-- this build or only the equipment-set type is missing, and when no type name yields a census
-- the gate falls back to a per-name witness: `Ext.Stats.Get(name)` hands back a stat object
-- ONLY for an entry the game parsed. That witness calibrates itself first against vanilla pack
-- names that MUST exist - if those read NO, the witness cannot see equipment sets either, and
-- then its verdict on our packs is reported as UNCHECKED instead of pretending to be a NO.
-- LIVE VERDICT (obs #011, v3.95): both routes are dead on this SE build. GetStats knows only the
-- stats-OBJECT types (GetStats("Character") returns a real table - read it BY INDEX, pairs() throws
-- on it; SpellSet and every Equipment* name are rejected), and Ext.Stats.Get cannot see ANY
-- EquipmentSet, vanilla packs included. Equipment-set registration is therefore UNKNOWABLE from
-- Lua here: this probe stays as an honest reporter and a future-SE safety net, while the witnesses
-- that matter are the player's eyes and `divine -a list-package` on the built pak (GOTCHAS §5).
local EQUIPMENT_SETS
local EQUIP_SET_SOURCE
local EQUIP_SET_PROBED
local EQUIP_SET_TYPE_CANDIDATES = { "Equipment", "EquipmentSet", "EquipmentSets" }
local EQUIP_SET_CONTROL_TYPES = { "SpellSet", "Character" }
local EQUIP_SET_CONTROL_PACKS = { "EQP_Robe", "EQ_Underwear_Humans", "EQP_Splint" }
local WITNESS_PROBED, WITNESS_OK

local function packNameish(s)
    return s:find("^CHAOS_EQ_") ~= nil or s:find("^EQP_") ~= nil or s:find("^EQ_Underwear_") ~= nil
end

-- One line describing whatever a native call handed back. Live finding (obs #011):
-- GetStats("Character") returns a table that pairs() CANNOT walk, so the sequence part is read by
-- index FIRST and pairs() is only the fallback - and its error is logged, because "an empty table"
-- and "a table we cannot read" are different diagnoses (that difference is the whole obs #009 lesson).
local function readSeq(res)
    local n, sample = 0, {}
    local ok = pcall(function ()
        while res[n + 1] ~= nil do
            n = n + 1
            if #sample < 10 then sample[#sample + 1] = tostring(res[n]) end
        end
    end)
    return n, sample, ok
end

local function countEntries(res)
    if type(res) ~= "table" then return 0 end
    local n = readSeq(res)
    if n > 0 then return n end
    local m = 0
    pcall(function () for _ in pairs(res) do m = m + 1 end end)
    return m
end

local function shapeOf(res)
    local t = type(res)
    if t ~= "table" then return t .. "(" .. tostring(res) .. ")" end
    local n, sample = readSeq(res)
    local how = "indexed"
    if n == 0 then
        local m = 0
        local okP, perr = pcall(function () for _, v in pairs(res) do m = m + 1 end end)
        n, how = m, okP and "via pairs" or ("pairs unreadable: " .. tostring(perr))
    end
    return "table, " .. n .. " entries " .. how .. " [" .. table.concat(sample, ", ")
        .. (n > #sample and ", ..." or "") .. "]"
end

local function probeEquipmentSets()
    if not (Ext.Stats and Ext.Stats.GetStats) then return nil, "no Ext.Stats.GetStats" end
    for _, t in ipairs(EQUIP_SET_TYPE_CANDIDATES) do
        local ok, res = pcall(Ext.Stats.GetStats, t)
        log('equip: GetStats("' .. t .. '") ->', ok and shapeOf(res) or ("threw: " .. tostring(res)))
        if ok and countEntries(res) > 0 then return res, 'type "' .. t .. '"' end
    end
    for _, t in ipairs(EQUIP_SET_CONTROL_TYPES) do
        local ok, res = pcall(Ext.Stats.GetStats, t)
        log('equip: control GetStats("' .. t .. '") ->',
            ok and shapeOf(res) or ("threw: " .. tostring(res)))
    end
    local ok, res = pcall(Ext.Stats.GetStats)
    log("equip: control GetStats() no-arg ->", ok and shapeOf(res) or ("threw: " .. tostring(res)))
    if ok then
        local out, seen = {}, {}
        local n = readSeq(res)
        pcall(function ()
            for i = 1, n do
                local s = tostring(res[i])
                if packNameish(s) and not seen[s] then seen[s] = true; out[#out + 1] = s end
            end
        end)
        if #out == 0 then
            pcall(function ()
                for _, v in pairs(res) do
                    local s = tostring(v)
                    if packNameish(s) and not seen[s] then seen[s] = true; out[#out + 1] = s end
                end
            end)
        end
        if #out > 0 then return out, "no-arg GetStats + prefix filter" end
    end
    return nil, "no candidate returned entries"
end

-- The per-name witness (see the note above). Returns true/false when calibrated, nil when the
-- route cannot see equipment sets at all - nil means UNCHECKED, and pickPack keeps the old
-- trust-the-name behaviour in that case.
local function calibrateWitness()
    if WITNESS_PROBED then return WITNESS_OK end
    if not (Ext.Stats and Ext.Stats.Get) then return nil end
    WITNESS_PROBED = true
    local seen = 0
    for _, ctrl in ipairs(EQUIP_SET_CONTROL_PACKS) do
        local ok, obj = pcall(Ext.Stats.Get, ctrl, nil, false)
        local shape = (not ok) and ("threw: " .. tostring(obj)) or (obj and "OBJECT" or "nil")
        log("equip: witness control Ext.Stats.Get", ctrl, "->", shape)
        if ok and obj then seen = seen + 1 end
    end
    WITNESS_OK = seen > 0
    log("equip: witness", WITNESS_OK and "CALIBRATED - per-name checks are DECISIVE"
        or "BLIND (no vanilla pack visible) - pack names stay UNCHECKED")
    return WITNESS_OK
end

local function statEntryExists(name)
    if not calibrateWitness() then return nil end
    local ok, obj = pcall(Ext.Stats.Get, name, nil, false)
    if not ok then
        log("equip: witness threw on", name, tostring(obj))
        return nil
    end
    return obj and true or false
end
local OUR_PACK_NAMES = {}
for _, pool in pairs(EQUIP_PACKS) do for _, n in ipairs(pool) do OUR_PACK_NAMES[n] = true end end
OUR_PACK_NAMES[ROBE_PACK] = true
for _, n in ipairs(OUTFIT_PACKS) do OUR_PACK_NAMES[n] = true end

-- Run the probe once, on the first thing that asks - including !chaos_packs, which used to read
-- the memo table before any probe had happened and printed "probe failed" as if it had tried.
-- v3.99 (owner's console paste): the GetStats census prints four C++ "FetchStatEntries(): Unknown
-- stats entry type" lines on this SE build, which look like a failure under every give/
-- !chaos_packtest. On this build the per-name witness route exists (Ext.Stats.Get) and calibrates
-- itself blind, so the census adds noise and nothing else - it is skipped. Where the witness route
-- does NOT exist at all (older/other SE, and the sim's census scenarios) the census stays as the
-- only way to learn what registered. !chaos_packs always forces the full census.
local function ensureProbed(force)
    if EQUIP_SET_PROBED then return end
    if not force then
        if Ext.Stats and Ext.Stats.Get then
            -- the witness can answer (or can not): either way no GetStats call is needed here
            if calibrateWitness() then EQUIP_SET_SOURCE = "Ext.Stats.Get witness" end
            return
        end
    end
    EQUIP_SET_PROBED = true
    local names, source = probeEquipmentSets()
    if not names then
        log("equip: EquipmentSet census FAILED -", source, "- trying the per-name witness")
        if calibrateWitness() then EQUIP_SET_SOURCE = "Ext.Stats.Get witness" end
        return
    end
    EQUIP_SET_SOURCE = source
    local set, count, mine = {}, 0, 0
    local okIter = pcall(function ()
        for _, v in ipairs(names) do
            local s = tostring(v)
            count = count + 1
            set[s] = true
            if OUR_PACK_NAMES[s] then mine = mine + 1 end
        end
    end)
    if not okIter then
        log("equip: EquipmentSet census unreadable -", shapeOf(names), "- pack names UNCHECKED")
        return
    end
    EQUIPMENT_SETS = set
    local want = 0
    for _ in pairs(OUR_PACK_NAMES) do want = want + 1 end
    log("equip: EquipmentSets loaded", count, "via", source,
        "| our packs visible", mine .. "/" .. want,
        mine == want and "" or "- MISSING ONES FALL BACK TO VANILLA EQP_*")
end

function EquipmentSetTable(force)
    ensureProbed(force)
    return EQUIPMENT_SETS
end

-- true = the game parsed this pack, false = it did NOT (never hand it to Osiris),
-- nil = no witness available, so the name stays trusted.
function EquipmentSetLoaded(name)
    ensureProbed()
    if EQUIPMENT_SETS ~= nil then return EQUIPMENT_SETS[name] and true or false end
    return statEntryExists(name)
end

-- !chaos_packs (Chaos.lua): what the game really parsed - the obs #009 lesson is that the
-- give call cannot tell us, so the stats table is the only honest witness.
function DumpEquipmentSets(filterPattern)
    -- v3.93.1: read the raw probed table, not EquipmentSetLoaded("") - that returns a BOOLEAN
    -- (true/false) for a name, and pairs() on it threw "table expected, got boolean"
    -- v3.99: this is THE on-demand path, so it forces the census (the noisy GetStats ladder) that
    -- the passive give/packtest route no longer triggers.
    local sets = EquipmentSetTable(true)
    if sets == nil then
        -- v3.94: no census on this SE build. The witness route still answers the question the
        -- owner actually has ("did OUR packs register?"), one name at a time; the vanilla
        -- controls in the same list keep the verdict honest - they can only read YES if the
        -- witness sees equipment sets at all.
        local names = {}
        for n in pairs(OUR_PACK_NAMES) do names[#names + 1] = n end
        for _, n in ipairs(EQUIP_SET_CONTROL_PACKS) do names[#names + 1] = n end
        table.sort(names)
        local lines, yes, want = {}, 0, 0
        for _, n in ipairs(names) do
            local v = EquipmentSetLoaded(n)
            lines[#lines + 1] = ((v == true and "YES ") or (v == false and "NO  ") or "?  ") .. n
            if OUR_PACK_NAMES[n] then
                want = want + 1
                if v == true then yes = yes + 1 end
            end
        end
        log("chaos_packs: no census - witness verdicts", yes .. "/" .. want,
            "of our packs confirmed",
            WITNESS_OK and "- see file Chaos_equipment_sets.txt"
                or "(witness BLIND too: every name stays UNCHECKED)")
        pcall(function ()
            Ext.IO.SaveFile("Chaos_equipment_sets.txt",
                "-- no EquipmentSet census on this build; per-name Ext.Stats.Get witness\n"
                    .. "-- our packs confirmed " .. yes .. "/" .. want .. "\n"
                    .. table.concat(lines, "\n"))
            log("chaos_packs: verdicts written to profile file Chaos_equipment_sets.txt")
        end)
        return
    end
    local names = {}
    for n in pairs(sets) do names[#names + 1] = n end
    table.sort(names)
    local keep, mine = {}, 0
    local pat = (filterPattern and filterPattern ~= "") and filterPattern or "^CHAOS_EQ_"
    for _, n in ipairs(names) do
        if n:find(pat) then keep[#keep + 1] = n end
        if OUR_PACK_NAMES[n] then mine = mine + 1 end
    end
    local want = 0
    for _ in pairs(OUR_PACK_NAMES) do want = want + 1 end
    log("chaos_packs:", #names, "EquipmentSets loaded via", EQUIP_SET_SOURCE or "?",
        "| our packs", mine .. "/" .. want, "| pattern", pat, "->", #keep, "match(es)")
    pcall(function ()
        Ext.IO.SaveFile("Chaos_equipment_sets.txt",
            "-- loaded EquipmentSet entries: " .. #names .. ", our packs " .. mine .. "/" .. want
                .. ", filter " .. pat .. "\n" .. table.concat(keep, "\n"))
        log("chaos_packs: matching names written to profile file Chaos_equipment_sets.txt")
    end)
end

-- First candidate the game knows about (random rotation inside our pool, vanilla last).
-- Logs the honest verdict instead of the old blind "PACK" line.
local function pickPack(candidates, what)
    for _, name in ipairs(candidates) do
        local known = name and EquipmentSetLoaded(name)
        if known ~= false then return name end
        log("equip: pack NOT IN STATS", name, "(" .. what .. ")")
    end
    return nil
end

local function bandCandidates(band)
    local pool = EQUIP_PACKS[band]
    if not pool or #pool == 0 then return { EQUIP_PACKS_VANILLA[band] } end
    local start = math.random(1, #pool)
    local out = {}
    for i = 1, #pool do out[#out + 1] = pool[((start + i - 2) % #pool) + 1] end
    out[#out + 1] = EQUIP_PACKS_VANILLA[band]
    return out
end

-- Random rotation over our garment packs (same "no two mobs in a squad look identical" rule as
-- the armour bands). No vanilla net on purpose: for a creature, "give nothing" IS the safe net -
-- it keeps exactly the look vanilla gave the template.
local function outfitCandidates()
    local start = math.random(1, #OUTFIT_PACKS)
    local out = {}
    for i = 1, #OUTFIT_PACKS do out[#out + 1] = OUTFIT_PACKS[((start + i - 2) % #OUTFIT_PACKS) + 1] end
    return out
end

-- The creature's own race as the engine knows it ("Vampire", "Ghoul", "Skeleton"...). The enemy
-- probe in Chaos.lua reads the same call, so the value shape is live-verified.
local function creatureRace(created)
    local okR, r = pcall(Osi.GetRace, created, 0)
    if not okR or not r or r == "" or r == "nil" then return nil end
    return tostring(r)
end

-- Garment candidates for a creature spawn, returned as (candidates, label); candidates is nil when
-- the race is unknown - then the creature keeps exactly the look vanilla gave its template:
--   race resolves to one of our donor races -> that race's vanilla underwear pack (the pack that
--     already composes legs for our CHAOST humanoids),
--   race in CLOTHED_RACES -> our OUTFIT ladder,
--   anything else -> nil (leave the creature exactly as vanilla dressed it).
local function creatureOutfit(raceStr, entry)
    -- Obs032: cambions report Osi.GetRace = "Fiend" (the broad creature type), so
    -- CLOTHED_RACES.Cambion was never reached and EquipMob fell back to an ARM item.
    -- The selected CreatureDB entry still carries the exact template family. Use it
    -- ONLY for these known aliases: mapping all Fiend would dress imps/Orthon too.
    local id = tostring(entry and entry.id or ""):lower()
    local nm = tostring(entry and entry.nm or ""):lower()
    if id:find("archcambion", 1, true) or nm:find("archcambion", 1, true) then
        raceStr = "ArchCambion"
    elseif id:find("cambion", 1, true) or nm:find("cambion", 1, true) then
        raceStr = "Cambion"
    end
    if not raceStr then return nil, "race unknown" end
    local donor = RACE_TO_DONOR and RACE_TO_DONOR[raceStr]
    if donor and UNDERWEAR_PACKS[donor] then
        return { UNDERWEAR_PACKS[donor] }, "underwear/" .. raceStr
    end
    if CLOTHED_RACES[raceStr] then return outfitCandidates(), "outfit/" .. raceStr end
    return nil, raceStr
end

local T_RANGED = "ST_SimpleRangedWeapons"           -- longbow/shortbow/light crossbow (all simple)
local T_RANGED_1 = "ST_SimpleRangedWeapons_1"       -- level-scaled variant
local T_RANGED_M = "ST_MartialRangedWeapons"        -- hand crossbow (martial)
local T_RANGED_M1 = "ST_MartialRangedWeapons_1"
-- v3.28 role-parity kit (owner: reinforcements must LOOK class-appropriate):
-- casters get a quarterstaff, Shields-proficient melees get shields (shields are
-- off-hand WPN_* templates; the TemplateAddedTo auto-equip listener places them).
-- ids verified against the live root-template dump (no DONOTUSE/NOT_APPROVED).
local STAFF_0 = "WPN_HUM_Quarterstaff_A_0_96e2abaf-78ff-4dcb-a6a3-a5f0c348bd9f"
local STAFF_1 = "WPN_HUM_Quarterstaff_A_1_2fa18ee4-92df-486f-97d2-dd0a720b6fad"
local SHIELD_BASIC = {
    "WPN_HUM_Shield_B_0_24fa28d4-f679-44bf-865e-c7e70dcb9588",
    "WPN_HUM_Shield_C_0_4491fcaf-03bf-4087-baf3-b638657080f6",
}
local SHIELD_1 = "WPN_HUM_Shield_D_1_26b81847-b0dd-4150-aef7-602fcbb72eca"

-- v3.42 CLERIC KIT: healers always fight one-handed + shield (owner: a healer swinging
-- a 2h weapon is off-class). Direct templates (validated in the live root-template
-- dump), same channel as staff/shields; _A_1 = level-scaled variants at tier 4.
local HEAL_1H = {
    "WPN_HUM_Mace_A_0_3186796d-3ab3-4d49-bfc2-cba1aff0cf5a",
    "WPN_HUM_Warhammer_A_0_6b17998d-2e79-405d-8b1f-beb53658312f",
    "WPN_HUM_Battleaxe_A_0_a086b825-8f17-4f0e-855b-178f8cdc515a",
    "WPN_HUM_Morningstar_A_0_26a9fba6-1a60-4691-84ea-da7ffcb304e0",
}
local HEAL_1H_1 = {
    "WPN_HUM_Mace_A_1_5a948b12-ca43-4256-9821-0d151036dbd1",
    "WPN_HUM_Warhammer_A_1_3e1b3db9-036e-4931-ab92-c3730a1c3d5f",
    "WPN_HUM_Battleaxe_A_1_c17ee133-cbb5-418f-88be-5ef27991cf50",
    "WPN_HUM_Morningstar_A_1_deea755b-5335-49d9-bd0e-dbaab9eaf94c",
}
-- v3.44 CLASS-KIT weapon pools (all ids validated in the live root-template dump).
-- twohanded brute kit (GreatWeaponFighting builds):
local WP_2H = {
    "WPN_HUM_Greatsword_A_0_ecfb9f69-5bc3-402e-acd8-c91d57e28403",
    "WPN_HUM_Greataxe_A_0_d5712e24-ce9e-42ce-8fad-6e049b62c28c",
    "WPN_HUM_Maul_A_0_5487ceb4-b009-46ae-8ed6-cd3baaf0a18d",
    "WPN_HUM_Halberd_A_0_f928a70d-5b23-4605-9cae-5342f9ed206e",
}
local WP_2H_1 = {
    "WPN_HUM_Greatsword_A_1_1a2a58b7-4bd5-44d5-b1fe-8cd7e5b53def",
    "WPN_HUM_Greataxe_A_1_afbfaee7-e2cd-48e7-8c46-d2377c7320e3",
    "WPN_HUM_Maul_A_1_7e8ef269-0e7b-4352-8828-89c5fced943c",
    "WPN_HUM_Halberd_A_1_d1019d9d-e5ae-4601-8a63-1b33421926e1",
}
-- dex dual-wielder: LIGHT + FINESSE one-hands only (TwoWeaponFighting needs Light;
-- the duelist is DEX-based, so non-finesse weapons would swing with his 10 STR = +0).
-- v3.78: Handaxe/LightHammer REMOVED - vanilla Weapon.txt gives them "Light" WITHOUT
-- "Finesse" (STR-based); the finesse light set is Shortsword/Scimitar/Dagger/Rapier
-- (all "Finesse;Light" in vanilla). Rapier ids = WPN_Rapier(_1) RootTemplate guids.
local WP_DUAL = {
    "WPN_HUM_Shortsword_A_0_467ddb4f-6791-41fa-99f7-ee8620d63bbe",
    "WPN_HUM_Scimitar_A_0_868217db-9dcb-414c-bb88-e321ab3e0349",
    "WPN_HUM_Dagger_A_0_569b0f3d-abcd-4b01-aaf0-979091288163",
    "WPN_HUM_Rapier_A_0_7d88b2ff-c055-872a-f7ae-32026d229a9d",
}
local WP_DUAL_1 = {
    "WPN_HUM_Shortsword_A_1_261b946f-154b-4f75-8985-cab6531034a2",
    "WPN_HUM_Scimitar_A_1_7cc7a0e1-d0b8-4569-afb2-d538e8941894",
    "WPN_HUM_Dagger_A_1_1eab180b-5bf9-48ea-aece-7ba20d1deb78",
    "WPN_HUM_Rapier_A_1_5a6cea10-b3f6-4370-8eed-0b69b4ba531a",
}
-- javelin thrower barbarian (3-8 rolled per member, owner spec)
local WP_JAVELIN = {
    "WPN_HUM_Javelin_A_0_0a7adc8d-b561-4f81-a8f2-ec07b5d54955",
    "WPN_HUM_Javelin_A_1_b908f109-b379-4a49-8f41-5b7f154d9b76",
}
-- cosmetic decency fallback (owner 2026-10-31: casters without armor prof spawned
-- weaponless-looking AND naked); vanilla vanity tables, random common/rich garment,
-- sells for nothing, no proficiency requirement, does not block spellcasting
local T_CLOTHES_COMMON = "Clothes_Vanity_Body_Common"
local T_CLOTHES_RICH = "Clothes_Vanity_Body_Rich"

-- potion root templates (Name_GUID from the live root-template dump)
local POTION_HEAL = {
    "CONS_Potion_Healing_A_d47006e9-8a51-453d-b200-9e0d42e9bbab",
    "CONS_Potion_Healing_A_Greater_e3b95c96-dc26-40fe-bfc0-baa05e1abd20",
    "CONS_Potion_Healing_A_Superior_df4f3495-abaf-4732-b82f-55bcccd561db",
    "CONS_Potion_Healing_A_Supreme_7d78f227-e8d4-486d-8121-25cf0bee751d",
}
local POTION_SPEED = "CONS_Potion_Speed_ad9f3f24-d755-48b6-aa7b-c34da068209f"

-- "extra" consumable ladder (owner spec 2026-11-01): pool gated by the MEMBER's level
-- band - low = lvl 1-3, mid = 4-8, top = 9-12 - most members sit in mid. Poisons are
-- the lowest extras (applied with the free "use" action; NPC AI handles it), speed is
-- the crown jewel and lives ONLY in the top pool. DONOTUSE variants excluded; ids from
-- the live root-template dump (profile Script Extender/Chaos_root_templates.txt).
-- entries: { template, weight }
local POTION_POOLS = {
    low = {   -- lvl 1-3
        { "CONS_Poison_Basic_28645376-e6e8-436a-8e9a-c62877fae07d", 45 },
        { "CONS_Potion_Antitoxin_f0c7d8bb-85e9-4937-96bb-49ba69d28631", 15 },
        { "CONS_Potion_Fire_Resistance_2608c096-a0f5-4172-ad04-c1b170e10d95", 12 },
        { "CONS_Potion_Lightning_Resistance_05257244-ab59-4eab-9745-d1fea7b8cd10", 12 },
        { "CONS_Poison_Crawler_Mucus_5865caed-4a5d-45b7-b365-1113334a8e7b", 16 },
    },
    mid = {   -- lvl 4-8
        { "CONS_Potion_Heroism_A_bb27cc17-5af9-4d53-818b-3e620f3f59f2", 30 },
        { "CONS_Potion_Poison_Resistance_ae28b14c-0881-45fe-8237-9fcb1c951d3d", 15 },
        { "CONS_Potion_Psychic_Resistance_164ac6f3-8f93-4d74-9f72-e7c49723dedb", 15 },
        { "CONS_Potion_Necrotic_Resistance_f3c0aefb-a399-42c6-8d85-7fdceb6d18f5", 15 },
        { "CONS_Poison_Drow_f528a334-bdb3-4cf1-b74c-0e08942daeb1", 15 },
        { "CONS_Poison_Malice_d990fefe-e0f3-46ba-915e-35aebc6c6599", 10 },
    },
    top = {   -- lvl 9-12 - speed last: highest tier, weight = crown-jewel share
        { "CONS_Potion_Heroism_A_bb27cc17-5af9-4d53-818b-3e620f3f59f2", 20 },
        { "CONS_Potion_Hill_Giant_Strength_c69fb092-2f4f-4688-82b6-7d92405626b1", 20 },
        { "CONS_Potion_Invisible_A_809d5026-4896-4b3a-986e-95da58da77e2", 18 },
        { "CONS_Poison_Wyvern_eca393b0-3f8e-4862-814b-9e236a0d4129", 15 },
        { "CONS_Poison_Purple_Worm_56e531e9-78e4-430b-bc98-611c1b1ccd08", 12 },
        { POTION_SPEED, 15 },
    },
}
local POTION_BANDS = { { 3, "low" }, { 8, "mid" }, { 99, "top" } }

local pending = {}   -- guid of freshly spawned humanoid -> true (auto-equip guard)

local function rand(lo, hi) return math.random(lo, hi) end

-- v3.28 role guess (equip parity): team slots carry an explicit role; CreatureDB
-- pool mobs get a name-pattern read (verified against the live DB's nm strings:
-- "Goblin Ranger", "Elf Druid", "Human Cultist Bhaal Invoker", "Sahuagin Hunter"...).
-- Order matters: "Ranger Stone Guard" -> ranged (frontline read is secondary).
local RANGED_WORDS = { "Ranger", "Hunter", "Archer", "Scout", "Sniper", "Marksman", "Crossbow", "Bowman" }
local CASTER_WORDS = { "Caster", "Cleric", "Druid", "Warlock", "Wizard", "Mage", "Priest", "Acolyte",
                       "Shaman", "Necro", "Invoker", "Conjurer", "Sorcerer", "Healer", "Bard" }
local function nameHas(hay, words)
    for _, w in ipairs(words) do
        if hay:find(w, 1, true) then return true end
    end
    return false
end
local function weaponRoleFor(entry)
    if entry.role == "ranged" or entry.role == "caster" then return entry.role end
    if entry.role then return "melee" end          -- tank / dps / healer / wildcard slots
    local hay = (entry.nm or "") .. " " .. tostring(entry.id or "")
    if nameHas(hay, RANGED_WORDS) then return "ranged" end
    if nameHas(hay, CASTER_WORDS) then return "caster" end
    return "melee"
end

local function healPotionFor(base)
    if base >= 11 then return POTION_HEAL[3] end
    if base >= 6 then return POTION_HEAL[2] end
    return POTION_HEAL[1]
end

local function potionPoolFor(lvl)
    for _, b in ipairs(POTION_BANDS) do
        if lvl <= b[1] then return POTION_POOLS[b[2]] end
    end
    return POTION_POOLS.top
end

local function rollPotion(pool)
    local total = 0
    for _, e in ipairs(pool) do total = total + e[2] end
    local r = rand(1, total)
    for _, e in ipairs(pool) do
        r = r - e[2]
        if r <= 0 then return e[1] end
    end
    return pool[1][1]
end

-- equipment tier baseline: WILD groups pass their group tier (owner: gear richness
-- follows the encounter rank, not an independent per-member lottery); a small bump
-- keeps the chaos (80% baseline, 20% one band up). Combat reinforcements (groupTier
-- = nil) keep the legacy owner bands <=80/<=95/<=98/jackpot.
-- v3.43: boss +2 REMOVED - leaders/bosses get the SAME baseline as the encounter and
-- express their edge through the capped magic-gear rolls instead (owner spec).
local function tierBaseline(groupTier, isBoss)
    if not groupTier then
        local roll = rand(1, 100)
        return roll <= 80 and 1 or (roll <= 95 and 2 or (roll <= 98 and 3 or 4))
    end
    local t = groupTier
    if rand(1, 100) <= 20 then t = t + 1 end
    return math.min(t, 4)
end

-- class-appropriate "support" slot (owner spec 2026-11-01): casters get 0-X spell
-- scrolls, ranged get 0-X special arrows (BG3 ammo is shared arrows/bolts) + a bow so
-- the arrows are usable, melee gets stronger poisons + alchemist grenades. POOL BAND
-- (low/mid/top) follows the encounter rank (group tier, equip tier 3+ pushes up one);
-- COUNT is 0-X binomial on the equip tier (X = groupTier + equip bonuses, cap 4).
-- ⚠️ playtest: scrolls may need the spell known by the caster kit, and NPC AI may
-- ignore arrows/scrolls - the log lines mark who got what for that follow-up.
-- ids = Name_<guid> from the live root-template dump.
-- v3.48: Smokepowder arrows are the one arrow with a LEVEL GATE (see supportSlot).
-- v3.109 (owner ruling 2026-12-18): SPIKY arrows (Smokepowder + Detonation) are qty 1 and
-- at most ONE spiky pick per mob - never both, never a 3-5 stack; extra spiky rolls reroll
-- to a plain arrow of the same pool. Detonation has no level gate today (flagged; its
-- band-3 pool is already top-tier only). The two live in different band pools, so they
-- cannot co-occur on one mob today - the guard makes that structural.
local SMOKEPOWDER = "ARR_Arrow_Of_Smokepowder_0788a2bb-c732-4ebb-abf9-2ef150f509be"
local SMOKEPOWDER_MIN_MLVL = 11
local DETONATION = "ARR_Arrow_Of_Detonation_a0985797-4ec7-475c-8e11-0361e387f39a"
local SPIKY_ARROWS = { [SMOKEPOWDER] = true, [DETONATION] = true }
local SUPPORT_POOLS = {
    caster = {
        { "LOOT_SCROLL_MagicMissile_945cd4f0-991b-4663-b72e-790d49fee27e",
          "LOOT_SCROLL_BurningHands_bc00df72-3c98-4bf2-9650-28e08f79b57c",
          "LOOT_SCROLL_ChromaticOrb_c6aef37e-bc4d-46e7-a963-15b4cd8163bd",
          "LOOT_SCROLL_WitchBolt_e69f52a4-3d86-4f08-a9b4-c70ba4cc3070",
          "LOOT_SCROLL_Thunderwave_94caa680-50b8-46b1-b775-19150d783b2f" },
        -- v3.48.5 (obs #005): band 2 = mid (party lvl 4-8) holds only lvl<=2 scrolls;
        -- Fireball/ChainLightning (lvl 3, 8d6/10d8) and Confusion (lvl 4) moved to the
        -- top band - a lvl-4 reinforcement lobbing Fireball is the same TPK curve as
        -- the smokepowder arrows in obs #001
        { "LOOT_SCROLL_Web_2eedb4ac-47fa-4039-9684-8b4bb0923a26",
          "LOOT_SCROLL_Shatter_2ad118cb-b11f-45ca-a206-7575bbbaccc6" },
        { "LOOT_SCROLL_Fireball_79d2bb95-53fc-4e41-a004-5e1b83db8de7",
          "LOOT_SCROLL_ChainLightning_13105f7d-55fa-4292-abfe-b9d80054b48e",
          "LOOT_SCROLL_Confusion_7634cc33-d16b-4640-ba7c-8c6a26653591",
          "LOOT_SCROLL_Sunbeam_049d70c4-7ea3-4b6c-af6f-44dab7813a89",
          "LOOT_SCROLL_WallOfFire_0f3c7369-d0bd-4b97-960d-1407f4c8eebf",
          "LOOT_SCROLL_Cloudkill_0e793d2d-1cd7-4b90-a71b-821423e50969",
          "LOOT_SCROLL_Disintegrate_3f737706-57ca-45e6-b0d1-45238da76329",
          "LOOT_SCROLL_Fly_1df15994-c860-4930-beed-3135b74025fa" },
    },
    ranged = {
        { "ARR_Arrow_Of_Fire_9a142fae-bcea-4e88-a407-16d3b27468b9",
          "ARR_Arrow_Of_Ice_2e297d80-823b-4200-926e-6ca23f488090",
          "ARR_Arrow_Of_Lightning_1b0f095b-cb22-4bf9-aecf-4e5a26504ec8",
          "ARR_Arrow_Of_Acid_0bfb72d2-0e8e-4d16-aeae-3159b0d4b195" },
        { "ARR_Arrow_Of_Ricochet_b11b3f7f-d8ec-41db-93b9-24474aea31e3",
          "ARR_Arrow_Of_Piercing_eee2f284-1a42-462a-8b38-50bd2e3885c5",
          "ARR_Arrow_Of_Smokepowder_0788a2bb-c732-4ebb-abf9-2ef150f509be",
          "ARR_Arrow_Of_Fire_9a142fae-bcea-4e88-a407-16d3b27468b9" },
        { "ARR_Arrow_Of_Detonation_a0985797-4ec7-475c-8e11-0361e387f39a",
          "ARR_Arrow_Of_Lightning_1b0f095b-cb22-4bf9-aecf-4e5a26504ec8",
          "ARR_Arrow_Of_Ice_2e297d80-823b-4200-926e-6ca23f488090" },
    },
    melee = {
        { "CONS_Poison_Serpent_Venom_b0385b93-f525-4740-8126-471a76fa31a2",
          "ALCH_Solution_Grenade_Light_c3236e6e-21e4-4e39-a5b4-fda105d8ce3f" },
        { "CONS_Poison_Drow_f528a334-bdb3-4cf1-b74c-0e08942daeb1",
          "CONS_Poison_Malice_d990fefe-e0f3-46ba-915e-35aebc6c6599",
          "ALCH_Solution_Grenade_Web_a4d98266-948b-4467-96cd-6a316f37ceda",
          "ALCH_Solution_Grenade_SporesConfusion_cbc47f2b-b88a-4bd8-99cd-aacc2dc2ea44" },
        { "CONS_Poison_Wyvern_eca393b0-3f8e-4862-814b-9e236a0d4129",
          "CONS_Poison_Purple_Worm_56e531e9-78e4-430b-bc98-611c1b1ccd08",
          "ALCH_Solution_Grenade_SporesToxic_9320005f-18c6-4c2b-be7f-e168d3b15573" },
    },
}

-- owner ruling 2026-12-30 (beta report: a lvl-5 fight dropped a lvl-6 Sunbeam
-- scroll): BG3 spell level per scroll, cross-checked against tools/spell_registry.py
-- (vanilla pak census) and docs/wiki-dumps (bg3.wiki). BG3 deviates from 5e -
-- Fly is lvl 3 here, not 5.
local SCROLL_SPELL_LEVEL = {
    ["LOOT_SCROLL_MagicMissile_945cd4f0-991b-4663-b72e-790d49fee27e"] = 1,
    ["LOOT_SCROLL_BurningHands_bc00df72-3c98-4bf2-9650-28e08f79b57c"] = 1,
    ["LOOT_SCROLL_ChromaticOrb_c6aef37e-bc4d-46e7-a963-15b4cd8163bd"] = 1,
    ["LOOT_SCROLL_WitchBolt_e69f52a4-3d86-4f08-a9b4-c70ba4cc3070"] = 1,
    ["LOOT_SCROLL_Thunderwave_94caa680-50b8-46b1-b775-19150d783b2f"] = 1,
    ["LOOT_SCROLL_Web_2eedb4ac-47fa-4039-9684-8b4bb0923a26"] = 2,
    ["LOOT_SCROLL_Shatter_2ad118cb-b11f-45ca-a206-7575bbbaccc6"] = 2,
    ["LOOT_SCROLL_Fireball_79d2bb95-53fc-4e41-a004-5e1b83db8de7"] = 3,
    ["LOOT_SCROLL_Fly_1df15994-c860-4930-beed-3135b74025fa"] = 3,
    ["LOOT_SCROLL_Confusion_7634cc33-d16b-4640-ba7c-8c6a26653591"] = 4,
    ["LOOT_SCROLL_WallOfFire_0f3c7369-d0bd-4b97-960d-1407f4c8eebf"] = 4,
    ["LOOT_SCROLL_Cloudkill_0e793d2d-1cd7-4b90-a71b-821423e50969"] = 5,
    ["LOOT_SCROLL_ChainLightning_13105f7d-55fa-4292-abfe-b9d80054b48e"] = 6,
    ["LOOT_SCROLL_Sunbeam_049d70c4-7ea3-4b6c-af6f-44dab7813a89"] = 6,
    ["LOOT_SCROLL_Disintegrate_3f737706-57ca-45e6-b0d1-45238da76329"] = 6,
}

-- holder's max spell-slot level = ROUNDUP(mlvl/2), cap 6 (owner rule 2026-12-30:
-- lvl2 spells from char lvl 3, lvl3 from 5, lvl4 from 7, lvl5 from 9, lvl6 from 11).
-- mlvl = entry.fixedLevel or the encounter base level (EquipMob), so pool mobs are
-- capped by the fight's level and team templates by their baked rung.
local function maxScrollSpellLevel(mlvl)
    return math.min(6, math.ceil((mlvl or 1) / 2))
end

-- highest pool band a holder of this level can draw from without the pick filter
-- emptying the pool: cap 1 -> band 1, cap 2 -> band 2, cap 3+ -> band 3 (band 3
-- still mixes levels 3-6, so the pick filter in supportSlot stays the enforcement).
local function scrollBandForLevel(mlvl)
    local c = maxScrollSpellLevel(mlvl)
    return c <= 1 and 1 or (c == 2 and 2 or 3)
end

local function supportRoleFor(entry)
    -- v3.28: same name/role read as the weapon side (pool mobs now get caster scrolls
    -- and ranged arrow stacks too); team healers keep the melee kit (poisons/grenades,
    -- they heal with potions - playtest-confirmed AI behaviour).
    if entry.role == "healer" then return "melee" end
    return weaponRoleFor(entry)
end

local function supportSlot(entry, groupTier, tier, mlvl)
    local gt = groupTier or 1
    local band = gt + (tier >= 3 and 1 or 0)
    band = math.max(1, math.min(band, 3))
    local role = supportRoleFor(entry)
    -- owner ruling 2026-12-30 (beta report: a lvl-5 fight dropped a lvl-6 Sunbeam
    -- scroll): a caster's scrolls are capped by the HOLDER's max spell-slot level
    -- (maxScrollSpellLevel). The band clamp keeps low-mlvl casters in high-tier
    -- groups equipped from a lower pool instead of getting nothing; the pick filter
    -- below enforces the cap inside band 3, which mixes spell levels 3-6.
    if role == "caster" then
        band = math.min(band, scrollBandForLevel(mlvl))
    end
    local cap = math.min(gt + (tier >= 3 and 1 or 0) + (tier == 4 and 1 or 0), 4)
    local p = (tier == 1 and 30) or (tier == 2 and 60) or (tier == 3 and 80) or 100
    local n = 0
    for _ = 1, cap do
        if rand(1, 100) <= p then n = n + 1 end
    end
    if n == 0 then return role, band, nil end
    local pool = SUPPORT_POOLS[role][band]
    local picked = {}
    local spikyPicked = false
    for _ = 1, n do
        local t = pool[rand(1, #pool)]
        if t == SMOKEPOWDER and (mlvl or 0) < SMOKEPOWDER_MIN_MLVL then
            -- v3.48 owner ruling (2026-11-29): keep the arrow, gate it. Two lvl-8 hunters
            -- put 2x Smokepowder per round into a lvl-7 party and wiped it in two rounds
            -- (8-48 damage each). From mlvl 11 the party is 9+ and can absorb/disable it.
            local alt = {}
            for _, cand in ipairs(pool) do
                if cand ~= SMOKEPOWDER then alt[#alt + 1] = cand end
            end
            if #alt > 0 then t = alt[rand(1, #alt)] end
        end
        if SPIKY_ARROWS[t] then
            if spikyPicked then
                -- v3.109 owner ruling (2026-12-18): one spiky arrow per mob at most -
                -- a lvl-11 hunter rolled a 5-arrow Smokepowder stack and fired 2/round.
                local alt = {}
                for _, cand in ipairs(pool) do
                    if not SPIKY_ARROWS[cand] then alt[#alt + 1] = cand end
                end
                if #alt > 0 then t = alt[rand(1, #alt)] end
            else
                spikyPicked = true
            end
        end
        if role == "caster" and (SCROLL_SPELL_LEVEL[t] or 1) > maxScrollSpellLevel(mlvl) then
            -- over the holder's slot level: reroll within the pool, fail closed
            -- (skip the pick) rather than grant a scroll the holder could never cast
            local alt = {}
            for _, cand in ipairs(pool) do
                if (SCROLL_SPELL_LEVEL[cand] or 1) <= maxScrollSpellLevel(mlvl) then
                    alt[#alt + 1] = cand
                end
            end
            if #alt > 0 then t = alt[rand(1, #alt)] else t = nil end
        end
        if t then
            local qty = 1
            if role == "ranged" and not SPIKY_ARROWS[t] then
                qty = rand(3, 5) + (tier >= 3 and 1 or 0)   -- plain arrows come in stacks
            end
            picked[#picked + 1] = { t, qty }
        end
    end
    return role, band, picked
end

-- weapon + armor table for this creature/tier, or nil for "designed without".
-- v3.28 role parity (owner: reinforcements must look class-appropriate):
--   caster -> quarterstaff TEMPLATE (not a rapier lottery); needs weapon proficiency,
--             tier 4 gets the level-scaled staff
--   ranged -> bow/crossbow table as the PRIMARY weapon (was an ad-hoc bow in support)
--   melee/tank -> shield when Shields-proficient: tank always, other melee ~55%
-- third return = extra root templates (staff/shield) added directly; the
-- TemplateAddedTo auto-equip listener places them (shields are off-hand weapons).
local function equipmentFor(entry, base, tier)
    local prof = entry.prof or ""
    if entry.unarmed and prof == "" then return nil, nil end   -- innate attacker
    local wp = entry.wp or "table"     -- v3.44 class-kit directive (BUILD_WP)
    if wp == "unarmed" then return nil, nil end  -- monk: fists + table passives
    local role = weaponRoleFor(entry)
    local kit1h = entry.role == "healer" or wp == "1h_shield"  -- 1h+shield builds
    local martial = prof:find("MartialWeapons", 1, true) ~= nil
    local staffed = wp == "staff"
        or (role == "caster"
            and (prof:find("SimpleWeapons", 1, true) or prof:find("Quarterstaffs", 1, true)) ~= nil)
    local finesse = (entry.dex or 10) > (entry.str or 10)
                    and role ~= "caster" and role ~= "ranged" and not kit1h
                    and wp ~= "twohanded"            -- high-dex casters/ranged keep their kit
    local weapon
    if staffed or kit1h or wp == "twohanded" or wp == "dual" then
        weapon = nil                        -- the kit IS the weapon (extras below)
    elseif role == "ranged" then
        if base <= 1 then weapon = T_RANGED
        elseif tier >= 2 and martial then weapon = T_RANGED_M
        else weapon = T_RANGED end
    elseif base <= 1 then
        weapon = T_SIMPLE                                      -- lvl 1: cheapest, period
    elseif tier >= 2 and martial then
        weapon = T_MARTIAL
    else
        weapon = T_SIMPLE
    end
    if finesse then
        weapon = T_FINESSE   -- covers simple (dagger/shortsword) and martial (rapier/scimitar)
    end
    -- jackpot: magic / level-scaled weapon tables (never at lvl 1)
    if tier == 4 and base >= 4 then
        if finesse then weapon = T_FINESSE_MAGIC
        elseif weapon == T_MARTIAL then weapon = T_MARTIAL_1
        elseif weapon == T_RANGED then weapon = T_RANGED_1
        elseif weapon == T_RANGED_M then weapon = T_RANGED_M1
        elseif weapon == T_SIMPLE then weapon = T_SIMPLE_1 end
    end

    -- armor: ceiling = prof, actual tier decides how far up; lvl 1 always light;
    -- tier 3 unlocks medium, heavy stays tier-4-only (HEAVY_LEVEL+).
    -- v3.44: dual-wield fighters wear LIGHT armor at ANY level (owner spec).
    local armor
    if base <= 1 or wp == "dual" then
        armor = "light"
    elseif tier >= 3 then
        if tier == 4 and prof:find("HeavyArmor", 1, true) and base >= HEAVY_LEVEL then armor = "heavy"
        elseif prof:find("MediumArmor", 1, true) then armor = "medium"
        else armor = "light" end
    else
        armor = "light"
    end
    if not (prof:find("Armor", 1, true) or base <= 1) then
        armor = nil                                                  -- no armor prof: native AC
    end
    -- class kit extras (v3.28 staff/shields + v3.44 two-handed/dual/javelin kits).
    local extras
    if staffed then
        extras = { (tier == 4 and base >= 4) and STAFF_1 or STAFF_0 }
    elseif kit1h then
        -- v3.42: healers (and paladin/hexblade kits) ALWAYS fight 1h, and always carry
        -- a shield when proficient (owner: more AC, proper cleric fantasy).
        extras = { (tier == 4) and HEAL_1H_1[rand(1, #HEAL_1H_1)] or HEAL_1H[rand(1, #HEAL_1H)] }
        if prof:find("Shields", 1, true) then
            extras[#extras + 1] = (tier == 4) and SHIELD_1 or SHIELD_BASIC[rand(1, #SHIELD_BASIC)]
        end
    elseif wp == "twohanded" then
        -- v3.44 brute: guaranteed 2h martial (no shield - two hands on the steel)
        extras = { (tier == 4) and WP_2H_1[rand(1, #WP_2H_1)] or WP_2H[rand(1, #WP_2H)] }
    elseif wp == "dual" then
        -- v3.44 duelist: two LIGHT weapons (main + off-hand), no shield
        local pool = (tier == 4) and WP_DUAL_1 or WP_DUAL
        local a = rand(1, #pool)
        local b = rand(1, #pool)
        if b == a then b = b % #pool + 1 end
        extras = { pool[a], pool[b] }
    elseif role == "melee" and prof:find("Shields", 1, true)
           and rand(1, 100) <= (entry.role == "tank" and 100 or 55) then
        extras = { (tier == 4) and SHIELD_1 or SHIELD_BASIC[rand(1, #SHIELD_BASIC)] }
    end
    -- v3.44 javelin thrower (barbarian 25% variant): 3-8 javelins on top (owner).
    if wp == "javelins" then
        extras = extras or {}
        local n = rand(3, 8)
        local jid = (tier >= 3) and WP_JAVELIN[2] or WP_JAVELIN[1]
        for _ = 1, n do extras[#extras + 1] = jid end
    end
    return weapon, armor, extras
end

-- public ------------------------------------------------------------------------

EquipPlanFor = equipmentFor   -- exposed for offline testing/debugging

function EquipResetPending()
    pending = {}
end

-- v3.43 MAGIC GEAR on leaders/bosses (owner spec, lvl5+): same baseline kit as the
-- encounter, but each gear SLOT gets an independent roll to receive a +1 item instead:
-- leaders 10/20/30% and bosses 15/30/45% by level band (5-6 / 7-8 / 9+); item COUNT is
-- capped per band (1/2/3 - a 2h+armor mob naturally caps at 2). Slots roll in random
-- order. Items = vanilla quality-1 templates (WeaponEnchantment(1) / AC+1 / Rare-ish
-- loot) - all ids validated against the live root-template dump. +1 ceiling on purpose
-- (owner: don't flood the player's loot economy).
local MAGIC_CHANCE_LEADER = { 10, 20, 30 }
local MAGIC_CHANCE_BOSS   = { 15, 30, 45 }
local MAGIC_WEAPON = {  -- melee 1h by level band (safe under shields)
    { "WPN_HUM_Mace_A_1_5a948b12-ca43-4256-9821-0d151036dbd1",
      "WPN_HUM_Warhammer_A_1_3e1b3db9-036e-4931-ab92-c3730a1c3d5f" },
    { "WPN_HUM_Battleaxe_A_1_c17ee133-cbb5-418f-88be-5ef27991cf50",
      "WPN_HUM_Morningstar_A_1_deea755b-5335-49d9-bd0e-dbaab9eaf94c" },
    { "WPN_HUM_Morningstar_A_1_deea755b-5335-49d9-bd0e-dbaab9eaf94c",
      "WPN_HUM_Warhammer_A_1_3e1b3db9-036e-4931-ab92-c3730a1c3d5f" },
}
local MAGIC_RANGED = {
    { "WPN_HUM_Shortbow_A_1_a46173b7-afd6-48e0-9c76-817acd027574" },
    { "WPN_HUM_Longbow_A_1_049173ec-636a-487e-a9ed-bfafeadf6bb7" },
    { "WPN_HUM_Longbow_A_1_049173ec-636a-487e-a9ed-bfafeadf6bb7",
      "WPN_HUM_HeavyCrossbow_A_1_6af59cba-cc38-4511-9c3b-75caac4b96b5" },
}
local MAGIC_ARMOR = {
    light  = { "ARM_Padded_1_f5faa6c5-a43c-4edd-a77f-6e7536a7e683",
               "ARM_Leather_1_90a79e46-e327-41f4-a349-8e4dd70b1892",
               "ARM_StuddedLeather_1_58d7927f-c6eb-4635-85b6-70265c621b3d",
               "ARM_Hide_1_94ed8ec8-93a4-4a8c-bc47-55cb3faae7c0" },
    medium = { "ARM_ChainShirt_1_eac652ed-ecf7-4505-bf64-0fec29e7d677",
               "ARM_ScaleMail_1_dc748177-8590-4a99-a446-feccbd8d8eb4" },
    heavy  = { "ARM_Splint_1_ecfb1364-b1a0-4d0e-b82a-0becd8c291fd",
               "ARM_Plate_1_dd905194-9a67-4c61-b26d-5b4da4725cde" },
}
local MAGIC_SHIELD = "WPN_HUM_Shield_A_1_cb2d6c27-ec29-4555-adf2-41e8c1952439"

function magicGear(mob, mlvl, entry, weapon, armor, extras, isBoss, isLeader)
    if not (isBoss or isLeader) or mlvl < 5 then return end
    local band = mlvl >= 9 and 3 or (mlvl >= 7 and 2 or 1)
    local p = (isBoss and MAGIC_CHANCE_BOSS or MAGIC_CHANCE_LEADER)[band]
    local cap = band   -- 1/2/3 items by band
    local role = weaponRoleFor(entry)
    local slots = {}
    local hasWeapon = weapon ~= nil
    local hasShield = false
    if extras then
        for _, e in ipairs(extras) do
            local s = tostring(e)
            if s:find("Shield") then hasShield = true
            elseif s:find("WPN_") or s:find("STAFF") then hasWeapon = true end
        end
    end
    -- v3.45 (owner: BOSS Duelist got a magic WARHAMMER - wrong kit, wielded 2h so dex
    -- was dead): the weapon roll must follow the build's wp kit, not the generic 1h pool.
    if hasWeapon then
        local pool
        if role == "ranged" then pool = MAGIC_RANGED[band]
        elseif entry.wp == "dual" then pool = WP_DUAL_1        -- light weapons (TWF pair)
        elseif entry.wp == "twohanded" then pool = WP_2H_1     -- greatsword/greataxe/maul/halberd
        else pool = MAGIC_WEAPON[band] end                     -- 1h_shield/table/javelins
        slots[#slots + 1] = pool
    end
    if armor then slots[#slots + 1] = MAGIC_ARMOR[armor] end
    if hasShield then slots[#slots + 1] = { MAGIC_SHIELD } end
    for i = #slots, 2, -1 do local j = rand(1, i); slots[i], slots[j] = slots[j], slots[i] end
    local given, rolled, names = 0, 0, {}
    for si = 1, math.min(#slots, cap) do
        rolled = rolled + 1
        if rand(1, 100) <= p then
            local pool = slots[si]
            local pick = pool[rand(1, #pool)]
            local okM, errM = pcall(Osi.TemplateAddTo, pick, mob, 1, 0)
            if okM then
                noteGear(mob, pick)
                given = given + 1
                names[#names + 1] = tostring(pick):match("^([%w_]+)_") or pick
            else
                log("magic: TemplateAddTo FAILED", pick, "-", tostring(errM))
            end
        end
    end
    log("magic:", isBoss and "BOSS" or "leader", "lvl", mlvl, p .. "%", rolled, "roll(s)",
        given > 0 and ("got " .. table.concat(names, ",")) or "none", "on", tostring(mob):sub(1, 8))
end

function EquipMob(created, base, entry, groupTier, isBoss, isLeader)
    if not EQUIP_MOBS then return end
    pending[created] = true
    local tier = tierBaseline(groupTier, isBoss)
    -- member level (team templates bake their own) decides the potion band:
    -- low 1-3 / mid 4-8 / top 9-12 (owner spec)
    local mlvl = entry.fixedLevel or base
    if base <= 1 then tier = 1 end                                  -- lvl 1: cheapest gear only
    -- v3.43 ARMOR-TIER BANDS per level (owner: lvl7+ wore heavy too consistently;
    -- 8+ SHOULD be plate when proficient): lvl 3-4 floor2, lvl 5 coin-flip floor2/3,
    -- lvl 6-7 floor3 (medium), lvl 8+ floor4 (heavy unlock). Group rolls/20% bump
    -- still stack above the floor.
    if base >= 8 then tier = math.max(tier, 4)
    elseif base >= 6 then tier = math.max(tier, 3)
    elseif base == 5 then tier = math.max(tier, rand(1, 100) <= 50 and 2 or 3)
    elseif base >= 3 then tier = math.max(tier, 2) end
    if tier > 4 then tier = 4 end
    local weapon, armor, extras = equipmentFor(entry, base, tier)
    -- v3.80 obs #007: humanoid CHAOST ids carry a `<race>_<m|f>_<mapkey>` tail; for those,
    -- body art comes from PACK composition (see EQUIP_PACKS note above). Osiris CALLs
    -- return nil even on success -> only an explicit false is a refusal (GOTCHAS 2) - and
    -- v3.89: they ALSO return nil for a pack name the stats never registered, so the pack
    -- name is checked against the loaded EquipmentSet table first (obs #009).
    local race = tostring(entry.id or ""):match("_([%a]+)_[mf]_[a-f%d%-]+$")
    -- v3.93 obs #010: no token -> a CreatureDB creature (BASE_Undead_Vampire and friends), whose
    -- root templates carry no Equipment attribute at all - bare bodies. Ask the engine for the
    -- creature's own race and dress it in GARMENTS (see OUTFIT_PACKS above) instead of armour
    -- items: armour=nil keeps the creature's NATIVE AC, which is what its stats sheet designed.
    local lookRace = race
    local outfit, outfitLabel = nil, nil
    if not race then
        lookRace = creatureRace(created)
        outfit, outfitLabel = creatureOutfit(lookRace, entry)
        if outfit then armor = nil end
    end
    local packApplied = false
    if race and (armor or UNDERWEAR_PACKS[race]) then
        local pack, what
        if armor then
            what = armor
            pack = pickPack(bandCandidates(what), what)
        elseif math.random(1, 100) <= 40 then
            pack, what = pickPack({ ROBE_PACK, ROBE_PACK_VANILLA }, "robe"), "robe"
        else
            pack, what = pickPack({ UNDERWEAR_PACKS[race] }, "underwear"), "underwear"
        end
        if pack then
            local okP, pr = pcall(Osi.CharacterGiveEquipmentSet, created, pack)
            packApplied = okP and pr ~= false
            log("equip:", packApplied and "PACK" or "PACK-FAILED", pack,
                okP and "" or tostring(pr))
        else
            log("equip: PACK-UNAVAILABLE", armor or race,
                "- no EquipmentSet matched, gear roll takes the old route")
        end
    elseif outfit then
        local pack = pickPack(outfit, outfitLabel)
        if pack then
            local okP, pr = pcall(Osi.CharacterGiveEquipmentSet, created, pack)
            packApplied = okP and pr ~= false
            log("equip:", packApplied and "LOOK" or "LOOK-FAILED", pack, outfitLabel,
                okP and "" or tostring(pr))
        else
            log("equip: LOOK-UNAVAILABLE", outfitLabel,
                "- no EquipmentSet matched, creature keeps its vanilla look")
        end
    elseif not race then
        log("equip: LOOK-SKIPPED", tostring(lookRace),
            "- race not in CLOTHED_RACES (add it if the mob looks naked)")
    end
    -- no armor (innate/native AC) -> still give a random garment so the mob isn't
    -- naked; jackpot tier gets the rich wardrobe (owner: "make it interesting").
    -- v3.93: a creature already dressed via the LOOK pack above skips this roll - one garment
    -- route is enough, and GenerateTreasure garments never compose body art anyway (obs #007).
    local clothes = nil
    if not armor and not outfit then
        clothes = (tier == 4) and T_CLOTHES_RICH or T_CLOTHES_COMMON
    end
    local tag = groupTier and ("(group " .. groupTier .. (isBoss and " boss" or "") .. ")") or "(roll)"
    log("equip: tier", tier, tag, "role", weaponRoleFor(entry),
        weapon or (extras and "kit-only") or "innate",
        "+", armor and (armor .. "-armor") or (outfit and "garments") or (clothes and "clothes" or "native-armor"),
        "+", extras and (#extras .. " extra") or "no extra",
        "prof", entry.prof or (entry.unarmed and "innate" or "-"))
    -- v3.37: GenerateTreasure failures must be LOUD (the armor tables failed silently
    -- for dozens of versions - bare pcalls hid it)
    if weapon then
        local okT, errT = pcall(Osi.GenerateTreasure, created, weapon, base, created)
        if not okT then log("equip: GenerateTreasure FAILED", weapon, "-", tostring(errT)) end
    end
    if armor and not packApplied then
        -- v3.80: only the FALLBACK route now (BASE_* creatures, or a failed pack give) -
        -- CHAOST humanoids get the Breast item (and leg art) from the equipment pack.
        local band = ARMOR_BANDS[armor]
        local pick = band[rand(1, #band)]
        local okA, errA = pcall(Osi.TemplateAddTo, pick, created, 1, 0)
        if okA then
            noteGear(created, pick)
            log("equip: armor", pick:match("^[%w_]+") .. " (" .. armor .. ")")
        else log("equip: armor TemplateAddTo FAILED", pick, "-", tostring(errA)) end
    end
    if clothes then
        local okT, errT = pcall(Osi.GenerateTreasure, created, clothes, base, created)
        if not okT then log("equip: GenerateTreasure FAILED", clothes, "-", tostring(errT)) end
    end
    if extras then
        for _, t in ipairs(extras) do
            pcall(Osi.TemplateAddTo, t, created, 1, 0)
            noteGear(created, t)
        end
        log("equip: class kit", #extras, "template(s) on", created)
    end
    -- class-appropriate support slot (v3.28: the ranged bow is now the PRIMARY weapon
    -- via equipmentFor, no separate bow roll here - the special arrows need it)
    local role, band, support = supportSlot(entry, groupTier, tier, mlvl)
    if support then
        for _, s in ipairs(support) do
            pcall(Osi.TemplateAddTo, s[1], created, s[2], 0)
            noteGear(created, s[1])
        end
        log("support:", role, "band", band, #support, "item rolls on", created)
    end
    -- consumables: healing potion is the BASELINE from lvl 3 up, one per member at
    -- every group tier (owner: even dps can bail a teammate out with a throw);
    -- below lvl 3 the old rare-roll odds stay (10%/25%, tier 3+ = grown playtest odds).
    -- Then ONE "extra" roll from the member's band pool (poisons low, speed top);
    -- equip tier 4 doubles the healing and guarantees the extra.
    local potions = {}
    local heal = healPotionFor(math.max(base, mlvl))
    if mlvl >= 3 then
        potions[#potions + 1] = heal
    elseif tier >= 3 or rand(1, 100) <= (tier == 2 and 25 or 10) then
        potions[#potions + 1] = heal
    end
    if tier == 4 then
        potions[#potions + 1] = heal
        potions[#potions + 1] = rollPotion(potionPoolFor(mlvl))
    elseif rand(1, 100) <= (tier == 3 and 50 or (tier == 2 and 25 or 10)) then
        potions[#potions + 1] = rollPotion(potionPoolFor(mlvl))
    end
    for _, p in ipairs(potions) do
        pcall(Osi.TemplateAddTo, p, created, 1, 0)
        noteGear(created, p)
    end
    if #potions > 0 then log("equip: potions", #potions) end
    -- deferred ground-truth probe: did the weapon actually reach the slot?
    -- (works even if the TemplateAddedTo route is dead - in-game logs showed gear
    -- rolls but no visible weapons/armor on the mobs); staff counts as the weapon
    local probe = weapon or (extras and (extras[1] == STAFF_0 or extras[1] == STAFF_1))
    if probe then
        pcall(Ext.Timer.WaitFor, 1500, function ()
            local okW, w = pcall(Osi.GetEquippedWeapon, created)
            log("arm check:", (okW and w and w ~= "") and tostring(w) or "NO WEAPON EQUIPPED",
                "on", created)
        end)
    end
    magicGear(created, mlvl, entry, weapon, armor, extras, isBoss, isLeader)
    -- v3.53 ledger: resolve the templates noted above into ITEM guids and remember them with
    -- their owner, so a later load can delete gear whose owner (a temporary actor standing
    -- there at save time) did not survive - the "gear piles with no bodies" bug. Deferred:
    -- the TemplateAddedTo auto-equip is asynchronous, and a template may be added twice
    -- (identical potions), where the query returns one instance - the equipped slots cover
    -- the weapon/body-armor case that matters most.
    pcall(Ext.Timer.WaitFor, 1500, function ()
        local templates = GEAR_ADDED[created]
        GEAR_ADDED[created] = nil
        local guids, seen = {}, {}
        local function add(g)
            if g and g ~= "" and not seen[g] then seen[g] = true; guids[#guids + 1] = g end
        end
        for _, t in ipairs(templates or {}) do
            local okI, item = pcall(Osi.GetItemByTemplateInInventory, t, created)
            if okI then add(item) end
        end
        local okW, w = pcall(Osi.GetEquippedWeapon, created)
        if okW then add(w) end
        local okB, b = pcall(Osi.GetEquippedItem, created, "Breast")
        if okB then add(b) end
        if #guids > 0 then RememberGear(created, guids) end
    end)
    probeGear(created, armor ~= nil)
end

-- v3.39 ONE-SHOT DIAGNOSTIC, v3 in-place (v1/v2 ECS dumps were blind: Equipment/
-- Inventory are CLIENT-side components, NIL server-side; ServerCharacter holds no item
-- lists). Ask OSIRIS instead - it owns the equip DB. Vanilla slot names from goals:
-- "Breast" (body armor), "Melee Main Weapon". One compact log line per mob for the
-- first 4 armored spawns; EquipFailed listener (arity 2, from story_header) capped at 6.
-- Flip PROBE_GEAR=false once the naked/robe mystery is solved.
-- v3.40 VERDICT (owner: AC 16 hunter / AC 15 tank visible in combat, weapons held from
-- round 0): equip mechanics CONFIRMED working (Breast=OK probes + AC math). Remaining
-- "naked" is RENDER-only: NPC body art is baked into CharacterVisualResourceID per
-- template (armored vanilla NPCs like AbsoluteGuard carry armored CVRID bodies; our
-- BASE_* donors are civilian bodies) - body-armor ATTACHMENTS do not render on NPCs.
-- Fix path = per-race CVRID overrides on CHAOST templates, not equip changes.
local PROBE_GEAR = false
local gearProbes = 0
function probeGear(mob, armored)
    if not PROBE_GEAR or not armored or gearProbes >= 4 then return end
    gearProbes = gearProbes + 1
    pcall(Ext.Timer.WaitFor, 1500, function ()
        local okB, breast = pcall(Osi.GetEquippedItem, mob, "Breast")
        local okW, wep = pcall(Osi.GetEquippedWeapon, mob)
        local b = (okB and breast and breast ~= "") and ("Breast=" .. tostring(breast):sub(1, 13)) or "Breast=EMPTY"
        local w = (okW and wep and wep ~= "") and "main=OK" or "main=EMPTY"
        log("gear probe:", b, w, "on", tostring(mob):sub(1, 8))
    end)
end
if PROBE_GEAR then
    local fails = 0
    pcall(function ()
        Ext.Osiris.RegisterListener("EquipFailed", 2, "after", function (item, who)
            if fails < 6 then
                fails = fails + 1
                log("EquipFailed:", tostring(item), "->", tostring(who):sub(1, 8),
                    fails >= 6 and "(cap)" or "")
            end
        end)
    end)
end

-- level-appropriate pocket gold for leaders (owner spec 2026-10-31): leader gets a
-- small gold drop, boss the next tier. Vanilla pocket tables scale with the level
-- param of GenerateTreasure (subtable counts: Poor = 1-2x meager, Modest = 2x gold).
local LEADER_GOLD_TABLE = "Gold_Pocket_Poor"
local BOSS_GOLD_TABLE = "Gold_Pocket_Modest"
function GiveLeaderGold(mob, isBoss)
    local okL, lvl = pcall(Osi.GetLevel, mob)
    local level = (okL and tonumber(lvl)) or 1
    local table = isBoss and BOSS_GOLD_TABLE or LEADER_GOLD_TABLE
    local okG = pcall(Osi.GenerateTreasure, mob, table, level, mob)
    if okG then log("gold:", table, "lvl", level, "on", mob) end
end

-- auto-equip gear that GenerateTreasure rolls into our spawned mobs.
-- DIAGNOSTIC HISTORY: matched on the `pending` table keyed by CreateAtObject's
-- "Name_<guid>" string, but no "equipped" line EVER appeared in playtest logs -
-- either TemplateAddedTo's holder guid uses the raw shape, or Equip fails silently
-- inside the pcall (old code only logged success). Now matches via the shared
-- SPAWNED registry (normalized guids, works for Chaos AND Wild mobs) and logs
-- failures too, so the next log pinpoints the real cause.
-- weapons/armor equip into their slot; potions/gold fail into inventory (param 3).
-- v3.40 EQUIP ARGS FIX: trailing (1,0,1) on Osi.Equip are HAND args (vanilla goals:
-- Equip(char, weapon, 1, 0, 1) main-hand / Equip(char, offhand, 1, 0, 0)). Forcing
-- MAIN HAND on a breastplate fails at Osiris level - weapons rendered (owner: "totally
-- naked, weapons in hand") because they happened to want the main hand, body gear never
-- equipped. The old log only checked pcall() success, so the failure was invisible.
-- Bare Equip(char, item) = engine auto-slots via GetEquipmentSlotForItem (vanilla
-- precedent: Equip(Ketheric, ApostleScythe) bare).
local ok, err = pcall(function ()
    Ext.Osiris.RegisterListener("TemplateAddedTo", 4, "after", function (tmpl, object, holder, addType)
        if isSpawned(holder) then
            -- NB: Osi.Equip CALLS return nil even on success (only the Breast/AC probes
            -- and EquipFailed prove landings) - so "REFUSED" is only logged on an
            -- explicit false; nil just means "call executed".
            local okE, eE = pcall(Osi.Equip, holder, object)
            if not okE then
                log("equip THREW:", object, "on", holder, "-", tostring(eE))
            elseif eE == false then
                log("equip REFUSED:", object, "(", tostring(tmpl), ") on", holder)
            end
        end
    end)
end)
if ok then log("Equip.lua loaded") else log("Equip listener threw:", err) end

-- !chaos_gear [guid] -- obs028 read-only equipment witness (2026-12-29).
-- CharacterGiveEquipmentSet and the EquipmentSet stats census cannot prove what a mob
-- actually wears. These are the same Osi.GetEquippedItem queries that passed the live
-- host/NPC controls in obs028. No arg inspects the host; pass a mob guid to inspect it.
-- Every row distinguishes EMPTY from a query ERROR, and resolves the item's template with
-- Osi.GetTemplate when available. This function is exposed for the offline command sim.
local GEAR_SLOTS = {
    "Melee Main Weapon", "Melee Offhand Weapon",
    "Ranged Main Weapon", "Ranged Offhand Weapon",
    "Breast", "Underwear", "Boots", "VanityBody", "VanityBoots",
    "Helmet", "Cloak", "Gloves", "Amulet", "Ring", "Ring2",
}

local function gearRow(target, label, reader, slotArg)
    local row = { slot = label }
    local ok, item
    if slotArg then
        ok, item = pcall(reader, target, slotArg)
    else
        ok, item = pcall(reader, target)
    end
    if not ok then
        row.error = tostring(item)
        return row
    end
    if not item or tostring(item) == "" then
        row.empty = true
        return row
    end
    row.item = tostring(item)
    local okT, template = pcall(Osi.GetTemplate, item)
    if okT and template and tostring(template) ~= "" then
        row.template = tostring(template)
    else
        row.templateError = tostring(template)
    end
    return row
end

function GearSnapshot(target)
    local rows = {}
    for _, slot in ipairs(GEAR_SLOTS) do
        rows[#rows + 1] = gearRow(target, slot, Osi.GetEquippedItem, slot)
    end
    -- Independent API cross-checks: the dual-wield/ranged slot names above are the primary
    -- witness; these two catch a shield or main weapon that a slot-name mismatch would hide.
    rows[#rows + 1] = gearRow(target, "api weapon", Osi.GetEquippedWeapon)
    rows[#rows + 1] = gearRow(target, "api shield", Osi.GetEquippedShield)
    return rows
end

Ext.RegisterConsoleCommand("chaos_gear", function (_, arg)
    local target = tostring(arg or "")
    if target == "" then
        local okH, host = pcall(Osi.GetHostCharacter)
        if not okH or not host or tostring(host) == "" then
            log("chaos_gear: no host character")
            return
        end
        target = tostring(host)
    end
    local okS, stat = pcall(Osi.GetStatString, target)
    local okL, level = pcall(Osi.GetLevel, target)
    local okR, race = pcall(Osi.GetRace, target, 0)
    log("chaos_gear:", target, "| stat", (okS and tostring(stat) or ("ERROR " .. tostring(stat))),
        "| level", (okL and tostring(level) or ("ERROR " .. tostring(level))),
        "| race", (okR and tostring(race) or ("ERROR " .. tostring(race))))
    local okD, defaultSet = pcall(Osi.GetDefaultEquipmentSet, target)
    log("chaos_gear: default set", okD and tostring(defaultSet) or ("ERROR " .. tostring(defaultSet)))
    local ok, rows = pcall(GearSnapshot, target)
    if not ok then
        log("chaos_gear: snapshot FAILED -", tostring(rows))
        return
    end
    for _, row in ipairs(rows) do
        if row.error then
            log("chaos_gear:", row.slot, "ERROR", row.error)
        elseif row.empty then
            log("chaos_gear:", row.slot, "empty")
        else
            log("chaos_gear:", row.slot, "item", row.item, "template", row.template or "?")
            if row.templateError then
                log("chaos_gear:", row.slot, "template readback ERROR", row.templateError)
            end
        end
    end
    log("chaos_gear: done")
end)
