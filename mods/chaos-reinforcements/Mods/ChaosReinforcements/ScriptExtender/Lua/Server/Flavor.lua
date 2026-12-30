-- "Chaos Reinforcements" flavor module (server side). Ext.Require'd AFTER Common.lua.
-- Names, buffs and tells for LEADER spawns (pack mobs keep their template names by design).
--
-- v3.13: the display-name-swap tell is REMOVED at owner request (risk of save weirdness);
-- the tell is now Osiris DebugText (story_header.div:648 - the only floating-text call in
-- BG3; the DOS2 CombatLogText family does NOT exist here) over the player AND the leader.
-- ⚠️ CORRECTION (owner, 2026-10-31): DebugText's visible effect is UNVERIFIED - probably
-- NEVER rendered (the one "confirmation" was in a cinematic->combat scene, indistinguishable
-- from nothing; toggle casts show no floating text either). The call logs as "shown" but
-- is likely a release-build no-op - see the tell section below. There is NO Osiris
-- combat-log call in BG3 - a combat-log entry would need SE client-side Lua (Ext.UI), an
-- open experiment. The v3.10 restore-bug repair and the !chaos_rename escape hatch stay as
-- safety nets. Leader rename (SetStoryDisplayName with a raw string) and leader buffs
-- (CHAOS_Boosts.txt statuses) are proven working.

local LEADER_RENAME = true       -- rename the leader to a villain name
local LEADER_BUFFS = true        -- +vit% / +ability boost statuses (CHAOS_VIT_x / CHAOS_STAT_x)
-- (no TELL_* config anymore: every tell channel is dead - Osiris DebugText confirmed a
-- silent no-op in-game 2026-10-31, voice barks fire party-wide, display-name swap removed
-- at owner request. A leader-join combat-log/banner line needs SE client Lua, backlog.)

-- procedural villain names: FIRST x EPITHET = ~1600 combinations, no external DB needed
local FIRST = {
    "Vorhax", "Grimjaw", "Zarvok", "Skorrv", "Malreth", "Uzzak", "Dreadnought", "Karrgh",
    "Thulsa", "Bexley", "Morgrath", "Vex", "Snikrot", "Halazar", "Uroth", "Krevv",
    "Ashmaw", "Gorthok", "Vilrik", "Zhessa", "Rokka", "Belzior", "Draykk", "Nurv",
    "Skaldis", "Ygrul", "Morthos", "Pesthry", "Czolgar", "Rhazien", "Umbrath", "Kravok",
    "Slizzik", "Thanvur", "Ozrik", "Gnash", "Vhalder", "Skarn", "Moloth", "Zirgath",
}
local EPITHET = {
    "the Cruel", "the Twice-Dead", "the Unforgiving", "of the Howling Fen", "the Flayer",
    "Butcher of Blighted Village", "the Skull-Taker", "of the Black Dawn", "the Wretched",
    "the Iron-Fanged", "of the Rotting Choir", "the Nine-Fingered", "the Sorrow-Bringer",
    "of the Blood Moon", "the Gravewalker", "the Unmourned", "of the Sunken Court",
    "the Horned Shadow", "the Betrayer", "of the Screaming Wood", "the Flesh-Render",
    "the Hollow", "of the Pale Legion", "the Worm-King", "the Ashen Blade",
    "of the Whore of Bones", "the Devil-Debt Collector", "the Mad Prophet",
    "of the Underdeep", "the Gut-Stripper", "the Cursed", "of the Iron Slave-Pits",
    "the Dream-Eater", "the Red Handed", "of the Cold Waste", "the Soul-Broker",
    "the Banished", "of the Whispering Depths", "the Corpse-Marshal", "the Unburied",
}

-- overhead tell texts REMOVED 2026-10-31: DebugText is a confirmed silent no-op (the call
-- logs "shown", nothing renders) and barks fire party-wide - no live tell channel exists.

-- leader buff tiers (CHAOS_Boosts.txt in the pak; rolled per leader):
-- vitality +20/35/50% (owner spec: +20-50%), abilities +1/+2/+3 (owner spec: round(+10-20%,1))
local VIT_TIERS = { "CHAOS_VIT_1", "CHAOS_VIT_2", "CHAOS_VIT_3" }
local STAT_TIERS = { "CHAOS_STAT_1", "CHAOS_STAT_2", "CHAOS_STAT_3" }

local dnDumped = false

local function rand(lo, hi) return math.random(lo, hi) end
local function pick(t) return t[rand(1, #t)] end

function VillainName()
    return pick(FIRST) .. " " .. pick(EPITHET)
end

-- v3.83 JOIN announcements (owner: a reinforcement wave landing in a live fight was
-- invisible - only the wild packs ever said anything). Randomized wording the same way the
-- villain names are rolled, with the fight's creature family substituted into {t} when we
-- know it (pure nicety: an unknown family gets a generic word). Keep these ASCII-only and
-- short: the client renders them with the stock IMGUI font and estimates the toast width
-- from the string length.
JOIN_TOAST_MS = 3000   -- owner spec: combat toasts are short-lived (2-3 s), unlike the 10 s
                       -- load-time summaries, so they do not sit over the combat UI

local TYPE_LABEL = {
    Humanoid = "humanoids", Beast = "beasts", Monstrosity = "monsters", Undead = "undead",
    Fiend = "fiends", Giant = "giants", Dragon = "dragons", Aberration = "aberrations",
    Construct = "constructs", Ooze = "oozes", Plant = "plants", Fey = "fey",
    Elemental = "elementals", Celestial = "celestials",
}
local TYPE_FALLBACK = "newcomers"

local JOIN_LINES = {
    -- a wave arriving on schedule (the round-gated arrival, and !chaos forced waves)
    wave = {
        "The noise of battle draws {t} into the fight.",
        "Nearby reinforcements bolster the enemy.",
        "The warband caught up with its scouting party - {t} join in.",
        "More {t} crash into the fray.",
        "A horn sounds close by - {t} answer it.",
        "Something else heard the fight: {t} arrive.",
    },
    -- honour profile: the second wave ~12 s after the first
    second = {
        "And then there are more - a second group joins the fight.",
        "The first wave is barely engaged when the next one arrives.",
    },
    -- v3.83 long-fight clock: wording scaled by the wave's share of a normal budget
    escalation = {
        light = {
            "A slow tail end of the warband catches up and joins the fight.",
            "Stragglers catch up to the {t} already in the fray.",
            "A couple of latecomers stumble into the fight.",
        },
        medium = {
            "Regrouped {t} filter back into the fight.",
            "Word spread - more {t} join the fight.",
            "A support group caught up with the main party and joins in.",
        },
        heavy = {
            "Rear support caught up: reinforced {t} pile in.",
            "The enemy commits its reserve - {t} in numbers.",
            "Fresh {t} arrive at a run; this fight has their attention.",
        },
        full = {
            "The enemy's rear guard arrives in force - {t} everywhere.",
            "A full reserve column joins the fight, and the enemy doubles down.",
        },
        -- v3.84 ladder tiers 2-3 (>=100% of a normal wave's budget)
        elite = {
            "The {t} get their whole reserve - they arrive in force.",
            "A warband-sized column piles in behind the {t} already fighting.",
            "This is no longer reinforcement: the enemy comes with everything it has.",
        },
    },
    -- warning at combat start: a wave was rolled and lands on a later round
    incoming = {
        "Distant shouting - another group has heard this fight.",
        "Boots on the road: reinforcements are inbound.",
        "Something answers the noise of battle, not far off.",
        "A whistle carries from the treeline - help is coming.",
    },
    -- the fight ended before the warned-about wave could arrive
    turned = {
        "The distant shouting fades - the fight ended before reinforcements arrived.",
    },
    -- v3.84: the round after a wave landed. Vague ON PURPOSE (owner: "a gentle nudge...
    -- you might regret it, or you might not, you don't know") - it promises nothing, because
    -- the next wave is still a dice roll. No {t}: the party cannot know what is coming.
    nudge = {
        "The fighting carries down the road. Something is taking note.",
        "More noise joins from somewhere nearby - hard to place.",
        "This battle is loud enough to be heard beyond this field.",
        "Shouting, but not from this fight. Not yet.",
        "Footsteps on the far side of the treeline, moving the wrong way.",
    },
    -- previewing the ladder's last (biggest) tier: a real warning, shown for ~10 s
    nudgeElite = {
        "The noise is attracting a large warband - and it is not passing through.",
        "Something big has stopped moving away from this fight. End it soon.",
        "A column is forming on the road, and it is heading here.",
        "This is the last warning the road has for you: heavy numbers approaching.",
    },
}

-- public: build one toast's text for a wave. kind = "wave" | "second" | "escalation" |
-- "incoming" | "turned" | "nudge" | "nudgeElite"; etype = the fight's dominant creature
-- family (nil/"?" allowed, and the nudge pools never use it); strength = escalation share of
-- a normal budget (nil for the other kinds; >=100% = a ladder tier's multiplied wave);
-- leaderName is appended as a second line when the wave brought a named boss.
function JoinToast(kind, etype, strength, leaderName)
    local label = TYPE_LABEL[etype] or TYPE_FALLBACK
    local lines = JOIN_LINES[kind] or JOIN_LINES.wave
    if kind == "escalation" then
        local tier = "medium"
        if strength then
            if strength >= 100 then tier = "elite"
            elseif strength >= 60 then tier = "full"
            elseif strength >= 45 then tier = "heavy"
            elseif strength < 30 then tier = "light" end
        end
        lines = JOIN_LINES.escalation[tier]
    end
    local text = pick(lines):gsub("{t}", label)
    if leaderName and leaderName ~= "" then
        text = text .. "\n" .. leaderName .. " leads them!"
    end
    return text
end

-- Common.lua is bootstrapped before Flavor.lua.  The fallback keeps isolated Flavor
-- users (and older test stubs) on their previous unlabelled behavior if the shared
-- helper is not present; production always takes the NativeLevelName branch.
local function nativeName(mob, name)
    if type(NativeLevelName) == "function" then
        return NativeLevelName(mob, name)
    end
    return name, true
end

-- spawnCreature/spawnWildMob arm FlavorNameFix before their caller renames a leader.
-- A successful leader rename invalidates that older ordinary attempt; unique token
-- tables also make a newer FlavorNameFix cancel an older one without an ABA reuse.
local NAME_FIX_TOKENS = {}

-- rename via the story call, with a raw string as the "localized key"
local function renameViaStory(created, name)
    local desired = nativeName(created, name)
    local ok, err = pcall(Osi.SetStoryDisplayName, created, desired)
    log("rename(SetStoryDisplayName):", ok and "called" or ("threw: " .. tostring(err)),
        "->", desired)
    -- v3.57: the name lives in the SESSION's loca repository only, so remember the roll in
    -- the savegame-persistent ledger (Common.lua) and re-apply it on the next load.
    if ok then
        NAME_FIX_TOKENS[created] = nil   -- the villain name wins over the older fallback
        pcall(RememberLeaderName, created, desired)
    end
    -- once per session: dump the DisplayName component to learn its real fields
    if ok and not dnDumped then
        dnDumped = true
        pcall(function ()
            local dn = Ext.Entity.Get(created).DisplayName
            log("DisplayName component dump:", Ext.DumpExport(dn))
        end)
    end
    return ok
end

local function applyLeaderBuffs(created)
    local vit = pick(VIT_TIERS)
    local stats = pick(STAT_TIERS)
    local okV, eV = pcall(Osi.ApplyStatus, created, vit, -1, 1, created)
    local okS, eS = pcall(Osi.ApplyStatus, created, stats, -1, 1, created)
    log("leader buffs:", vit, okV and "ok" or tostring(eV), "|", stats, okS and "ok" or tostring(eS))
end

-- "name" tell: temporarily replace the player's overhead display name with the message.
-- v3.11: the restore MUST use the display TEXT (from DisplayName.Name:Get()), never the
-- GetDisplayName resource key (v3.10 "restored" a host to the literal string
-- "ResStr_1233106546" - raw text is exactly what SetStoryDisplayName writes).
local function displayNameText(char)
    local ok, text = pcall(function () return Ext.Entity.Get(char).DisplayName.Name:Get() end)
    if ok and type(text) == "string" and text ~= "" then return text end
    return nil
end

-- public: naming for spawns. v3.11 origin: fallback naming for BLANK-named spawn
-- templates (ettercap/hobgoblin rendered as nameless "lvl 2" mouse-overs) - check the
-- rendered name 500ms after spawn; if blank/"Not Found"/raw ResStr key, apply the DB's
-- pretty stats name (entry.nm) via SetStoryDisplayName (the proven leader-rename call).
-- v3.38 (owner: team cleric tooltip said "Drow Half-Elf" - donor's loca name, while
-- vanilla casters show "... Cleric"): CHAOST team mobs DO render a name - the donor
-- template's - so the blank-check never fired and entry.nm ("Half-Elf Cleric") never
-- applied. Team mobs (the only callers with entry.nm) now get relabeled UNCONDITIONALLY
-- (txt ~= fallback); pool mobs keep the old blank-only behavior.
-- v3.48.4 (obs #004): the single +500ms check raced entity creation - if the
-- DisplayName component wasn't there yet (settle window) the function returned
-- without retry and the mob kept an unresolved template loca ("Not Found").
-- Now a retry ladder; "nil" counts as blank too (tostring of a nil Get()).
-- The native-level suffix is recomputed INSIDE each attempt: a fresh actor can settle
-- its level after the first read.  If the level never becomes readable, a nonblank
-- existing name is preserved (never stripped or given a fake [L?]); a blank name still
-- gets the old fallback so the spawn does not remain nameless.
function FlavorNameFix(mob, fallback)
    if not fallback or fallback == "" then return end
    local token = {}
    NAME_FIX_TOKENS[mob] = token
    local function finish()
        if NAME_FIX_TOKENS[mob] == token then NAME_FIX_TOKENS[mob] = nil end
    end
    if RememberSpawnName then RememberSpawnName(mob, fallback) end
    local attempts = { 500, 2000, 5000, 15000, 30000 }
    local i = 0
    local function attempt()
        i = i + 1
        if i > #attempts then
            finish()
            log("namefix: gave up reading name for", mob, "after", #attempts, "tries")
            return
        end
        pcall(Ext.Timer.WaitFor, attempts[i], function ()
            if NAME_FIX_TOKENS[mob] ~= token then return end   -- cancelled/superseded
            local okE, ent = pcall(Ext.Entity.Get, mob)
            if not okE or not ent then return attempt() end
            local okD, dn = pcall(function () return ent.DisplayName end)
            if not okD or not dn then return attempt() end
            local okT, txt = pcall(function () return tostring(dn.Name:Get()) end)
            if not okT then return attempt() end
            local blank = txt == "" or txt == "Not Found" or txt == "nil"
                          or txt:find("^ResStr_")
            local desired, labeled = nativeName(mob, fallback)
            if not labeled and i < #attempts then return attempt() end
            if not labeled and not blank then
                log("namefix: level unavailable; keeping existing name for", mob, txt)
                finish()
                return
            end
            if blank or txt ~= desired then
                pcall(Osi.SetStoryDisplayName, mob, desired)
                if RememberSpawnName then RememberSpawnName(mob, desired) end
                if RememberLeaderName then pcall(RememberLeaderName, mob, desired) end
                log("namefix:", mob, "(" .. txt .. ") ->", desired)
            end
            finish()
        end)
    end
    attempt()
end

-- public: name + buff a leader (no tell). isBoss prefixes "BOSS " (placeholder until real
-- boss mechanics exist - owner decision 2026-10-31). Returns the name used.
-- v3.83: silent = true suppresses the standalone announcement, because the reinforcement
-- engine now composes ONE toast for the whole wave (join wording + this name), and two
-- toasts in a row would just replace each other on screen.
function FlavorLeaderCommon(created, isBoss, silent)
    local name = VillainName()
    if isBoss then name = "BOSS " .. name end
    if LEADER_RENAME and created then
        renameViaStory(created, name)
    end
    if LEADER_BUFFS and created then
        applyLeaderBuffs(created)
    end
    if created then
        pcall(GiveLeaderGold, created, isBoss)   -- defined in Equip.lua (loaded first)
    end
    if created and not silent then
        Announce(isBoss and (name .. " looms over the battlefield!")
                     or (name .. " joins the battle with reinforcements!"))
    end
    return name
end

-- public: call right after a reinforcement leader spawned (name + buffs).
-- The live player-facing tell is the client IMGUI toast (Channels.Announce ->
-- Client/AnnounceClient.lua, working since v3.66) - Osiris DebugText stays dead (logs
-- "shown", renders nothing) and voice barks fire for every char (owner rejected), so do not
-- reach for either; a real combat-log line would need SE client Lua (Ext.UI, backlog).
function FlavorLeader(created, host, silent)
    local name = FlavorLeaderCommon(created, false, silent)
    return name
end

-- bark outcome diagnostics (logged, not announced)
pcall(function ()
    Ext.Osiris.RegisterListener("VoiceBarkStarted", 2, "after", function (bark, instanceId)
        log("bark started:", bark)
    end)
    Ext.Osiris.RegisterListener("VoiceBarkFailed", 1, "after", function (bark)
        log("bark FAILED:", bark)
    end)
end)

-- repair for saves hit by the v3.10 restore bug (host stuck with literal "ResStr_<id>"
-- as its display name): at session load, known companion GUIDs whose displayed text
-- looks like a resource key get their proper name back.
local REPAIR_NAMES = {
    ["S_Player_Laezel_58a69333-40bf-8358-1d17-fff240d7fb12"] = "Lae'zel",
    -- other origin companions can be added by GUID if ever needed
}

pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        for guid, proper in pairs(REPAIR_NAMES) do
            local text = displayNameText(guid)
            if text and text:find("^ResStr_%d") then
                local okR, eR = pcall(Osi.SetStoryDisplayName, guid, proper)
                log("repair:", guid, "->", proper, okR and "ok" or ("threw: " .. tostring(eR)))
            end
        end
    end)
end)

-- v3.57: put the villain names back on the leaders that came back with the save. Their
-- rename was a runtime loca string (gone in a new session -> "Unknown"/class name); the
-- rolled name sits in Common.lua's persistent ledger, so re-apply it once the world is up
-- (6s: after the gear sweep, and entities are settled by then).
pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        pcall(Ext.Timer.WaitFor, 6000, function () pcall(RestoreLeaderNames) end)
    end)
end)

-- manual escape hatch: !chaos_rename <text> renames the host character
Ext.RegisterConsoleCommand("chaos_rename", function (...)
    local parts = {}
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    local text = table.concat(parts, " ")
    local host = Osi.GetHostCharacter()
    if host and host ~= "" and text ~= "" then
        local okR, eR = pcall(Osi.SetStoryDisplayName, host, text)
        log("chaos_rename:", host, "->", text, okR and "ok" or ("threw: " .. tostring(eR)))
    else
        log("chaos_rename: need a host and a non-empty name")
    end
end)

log("Flavor.lua loaded (leader flavor: rename + buffs; no tell channel)")
