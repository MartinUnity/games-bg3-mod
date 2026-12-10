-- Chaos config panel (server side). Ext.Require'd AFTER Common.lua (log/factGuids/Announce).
--
-- Owner wishlist #1-3: in-game buttons to enable/disable the chaos features without restarting.
-- v3.90 shipped that as two always-visible self-shouts. v3.91 puts them behind a panel toggle
-- modelled on the installed "Configurable Party Limit" mod: one toggled passive
-- (Passive_CHAOS_Config) sits on the host's action bar; toggling it ON applies
-- CHAOS_CONFIG_MENU, and that status' UnlockSpell boosts make the option shouts show up.
-- Toggle OFF -> status gone -> buttons gone. The STATUS does the showing/hiding, so there is no
-- AddSpell/RemoveSpell dance (CPL does that from Osiris and documents the "spells missing after
-- loading a save" wart that comes with it) - and it costs no code on our side either.
-- Everything is vanilla stats (Stats/Generated/Data/CHAOS_Config.txt); the mod ships no UI code.
--
-- Scope decided with the owner 2026-12-08: HOST CHARACTER ONLY gets the button (not one per
-- avatar), and this pass only moves the two existing switches under the panel.
-- State persists via Ext.IO.SaveFile (survives restarts); the panel-open flag is replayed after
-- a load so a toggle that was ON when saved is open again.
--
-- Feedback channels: Announce() toast (Client/AnnounceClient.lua) + the shout tooltip
-- (state-swapped Description, verified in-game 2026-10-31) + the shout's combat-log entry.
-- DebugText is a no-op here, so it is not used.

TOGGLE_SPELL_WILDS = "Shout_CHAOS_Wilds"
TOGGLE_SPELL_REINFORCE = "Shout_CHAOS_Reinforce"
CONFIG_PASSIVE = "Passive_CHAOS_Config"
MENU_STATUS = "CHAOS_CONFIG_MENU"
TOGGLE_SETTINGS_FILE = "ChaosReinforcements.settings"

-- the state the engines read (Chaos.lua: reinforcements, Wild.lua: wild groups).
-- Defaults ON; overwritten by the persisted setting at SessionLoaded. `menu` is not read by any
-- engine - it is only the panel-open flag, kept so the panel can be re-opened after a load.
CHAOS_STATE = { wilds = true, reinforce = true, menu = false }

-- Per-state description handles (Localization/English/ChaosReinforcements.loca):
-- the spell TOOLTIP carries the current state ("Currently ENABLED/DISABLED...") -
-- owner request 2026-10-31 after the cast gave no visible feedback.
local DESC_ON = {
    wilds = "h7b2e9d4ag1c58g4f6ega3d2g8e1f0b9c4a57;1",
    reinforce = "h4c8b1e6fg2d93g4a7eg9f5cg6a1b7d3e9c24;1",
}
local DESC_OFF = {
    wilds = "h9d4f2a8bg3e71g4c5agb8f6g2a9d0e5c1b83;1",
    reinforce = "h6f3a7c5dg8e42g4b19ga2d7g4f8c1e6b9a35;1",
}

-- reflect state into the spell tooltip; Sync() is required for post-load edits
-- (docs/vendor/bg3se-Lua-API.md "Writing stat attributes")
local function describeSpell(key)
    local spell = key == "wilds" and TOGGLE_SPELL_WILDS or TOGGLE_SPELL_REINFORCE
    local ok, err = pcall(function ()
        local stat = Ext.Stats.Get(spell)
        stat.Description = CHAOS_STATE[key] and DESC_ON[key] or DESC_OFF[key]
        stat:Sync()
    end)
    if not ok then log("toggle: description swap failed for", spell, "-", tostring(err)) end
end

-- "w r m": wilds, reinforce, panel-open. v3.90 wrote two fields; the third is optional there.
local function persist()
    local ok, err = pcall(Ext.IO.SaveFile, TOGGLE_SETTINGS_FILE,
        (CHAOS_STATE.wilds and 1 or 0) .. " " .. (CHAOS_STATE.reinforce and 1 or 0) ..
        " " .. (CHAOS_STATE.menu and 1 or 0))
    if not ok then log("toggle: SaveFile threw:", tostring(err)) end
end

local function restore()
    local ok, text = pcall(Ext.IO.LoadFile, TOGGLE_SETTINGS_FILE)
    if not ok then
        log("toggle: LoadFile threw:", tostring(text))
        return
    end
    if type(text) == "string" then
        local w, r, m = text:match("^(%d+)%s+(%d+)%s*(%d*)")
        if w then CHAOS_STATE.wilds = w == "1" end
        if r then CHAOS_STATE.reinforce = r == "1" end
        CHAOS_STATE.menu = m == "1"
    end
    describeSpell("wilds")     -- tooltip matches persisted state from the start
    describeSpell("reinforce")
    log("toggle: restored state wilds =", CHAOS_STATE.wilds and "ON" or "OFF",
        "reinforce =", CHAOS_STATE.reinforce and "ON" or "OFF",
        "| panel", CHAOS_STATE.menu and "was open" or "was closed")
end

local function flip(key, caster)
    CHAOS_STATE[key] = not CHAOS_STATE[key]
    persist()
    describeSpell(key)
    local what = key == "wilds" and "Wild groups" or "Reinforcements"
    local msg = what .. ": " .. (CHAOS_STATE[key] and "ON" or "OFF")
    log("toggle:", msg, caster and ("(cast by " .. tostring(caster) .. ")") or "(console)")
    -- player feedback: in-game toast (IMGUI, Client/AnnounceClient.lua) + the tooltip
    -- (state-swapped Description, verified in-game 2026-10-31) + the shout's own
    -- combat-log entry. No DebugText: confirmed no-op.
    Announce("Chaos: " .. msg)
end

local function statusActive(guid, status)
    if not guid or guid == "" then return false end
    local ok, has = pcall(Osi.HasActiveStatus, guid, status)
    return ok and (has == 1 or has == true)
end

-- Opening/closing from Lua (console path + the after-load replay). The hotbar toggle is the
-- intended control; the passive's ToggleOn/OffFunctors call the same two Osiris primitives.
-- Signatures: story_header.div:850 ApplyStatus(obj,status,duration,force,source) and
-- :851 RemoveStatus(target,status,cause). State/persist/toast happen in the status listener,
-- so both routes report the same way.
local function openMenu(host)
    if not host or host == "" then return false end
    local ok, err = pcall(Osi.ApplyStatus, host, MENU_STATUS, -1, 1, host)
    if not ok then log("menu: ApplyStatus threw -", tostring(err)); return false end
    return true
end

local function closeMenu(host)
    if not host or host == "" then return false end
    local ok, err = pcall(Osi.RemoveStatus, host, MENU_STATUS, host)
    if not ok then log("menu: RemoveStatus threw -", tostring(err)); return false end
    return true
end

local function hostCharacter()
    local host = nil
    pcall(function ()
        local okH, h = pcall(Osi.GetHostCharacter)
        if okH and h and h ~= "" then host = h end
    end)
    return host
end

local granted = {}   -- per-character, so the retry paths don't spam the log

local function grant(char)
    if not char or char == "" or granted[char] then return end
    if not pcall(Osi.AddPassive, char, CONFIG_PASSIVE) then return end  -- retry later
    granted[char] = true
    log("panel: passive granted to", char)
end

-- v3.91 migration: pre-panel builds taught the two option shouts permanently with AddSpell, so
-- older saves carry them next to the panel's UnlockSpell copies. Un-learn them everywhere; the
-- panel supplies the buttons from the status now.
local function unlearnLegacy(chars)
    for _, char in ipairs(chars) do
        if char and char ~= "" then
            pcall(Osi.RemoveSpell, char, TOGGLE_SPELL_WILDS, 0)
            pcall(Osi.RemoveSpell, char, TOGGLE_SPELL_REINFORCE, 0)
        end
    end
end

local menuToastArmed = false   -- a status that comes back with the save must not toast

-- Grant the panel passive to the HOST only. MUST NOT run inside the SessionLoaded handler:
-- Osiris DB reads are restricted there (in-game 2026-10-31: "DB_Players:Get threw: ... restricted
-- context", and the follow-up GetHostCharacter kill aborted the whole callback, so nothing was
-- granted). Call this from a timer.
local function grantAll(attempt)
    local ok, err = pcall(function ()
        -- pre-v3.91 builds taught the shouts to every avatar in DB_Players, so the cleanup runs
        -- over the whole party (its own pcall: a DB throw must not stop the passive grant)
        pcall(function () unlearnLegacy(factGuids("DB_Players", 1)) end)
        local host = hostCharacter()
        if host then
            grant(host)
            -- replay a panel that was open when the game was saved (the passive button can
            -- come back toggled-ON while the status did not survive the transition)
            if granted[host] and CHAOS_STATE.menu and not statusActive(host, MENU_STATUS) then
                if openMenu(host) then log("panel: re-opened after load for", host) end
            end
        end
        menuToastArmed = true
        if not host or not granted[host] then
            -- host still unknown / AddPassive refused (a save can load straight into combat):
            -- try again in 2s, give up after ~20s
            if (attempt or 1) < 10 then
                pcall(Ext.Timer.WaitFor, 2000, function () grantAll((attempt or 1) + 1) end)
            end
        end
    end)
    if not ok then log("panel: grantAll failed:", tostring(err)) end
end

-- listeners --------------------------------------------------------------------
pcall(function ()
    -- CastedSpell((GUIDSTRING)_Caster, (STRING)_Spell, (STRING)_SpellType,
    --             (STRING)_SpellElement, (INTEGER)_StoryActionID) - story_header.div:1263
    Ext.Osiris.RegisterListener("CastedSpell", 5, "after", function (caster, spell, a, b, c)
        spell = tostring(spell)
        if spell == TOGGLE_SPELL_WILDS then
            flip("wilds", caster)
        elseif spell == TOGGLE_SPELL_REINFORCE then
            flip("reinforce", caster)
        end
    end)

    -- StatusApplied(_Object,_Status,_Causee,_StoryActionID) / StatusRemoved(same) -
    -- story_header.div:1169/1170. The only place that learns the panel opened or closed,
    -- whoever caused it: the hotbar toggle, the console command, or a right-click that clears
    -- the status icon. Only the host ever carries CHAOS_CONFIG_MENU, so no host filter needed.
    Ext.Osiris.RegisterListener("StatusApplied", 4, "after", function (obj, status)
        if tostring(status) ~= MENU_STATUS then return end
        if CHAOS_STATE.menu then return end
        CHAOS_STATE.menu = true
        persist()
        log("panel: OPEN on", tostring(obj))
        if menuToastArmed then
            -- opening the panel is the moment to show the live numbers: the tuning shouts
            -- (Tune.lua) step-and-wrap, so the toast is how you see where you are
            local line = "Chaos: settings panel open"
            if type(tuneSummaryLine) == "function" then
                line = line .. " - " .. tuneSummaryLine()
            end
            Announce(line)
        end
    end)

    Ext.Osiris.RegisterListener("StatusRemoved", 4, "after", function (obj, status)
        if tostring(status) ~= MENU_STATUS then return end
        if not CHAOS_STATE.menu then return end
        CHAOS_STATE.menu = false
        persist()
        log("panel: CLOSED on", tostring(obj))
        if menuToastArmed then Announce("Chaos: settings panel closed") end
    end)

    -- a save can load STRAIGHT INTO combat (owner's test save does), where AddPassive may be
    -- refused; retry whenever a fight anywhere ends (the granted table no-ops the repeat)
    Ext.Osiris.RegisterListener("CombatEnded", 1, "after", function (combatGuid)
        grantAll(nil)
    end)

    Ext.Events.SessionLoaded:Subscribe(function ()
        restore()
        menuToastArmed = false
        log("Toggle.lua loaded (panel passive:", CONFIG_PASSIVE, "-> status", MENU_STATUS .. ")")
        -- deferred: DB reads are restricted until the story is actually running
        pcall(Ext.Timer.WaitFor, 2000, function () grantAll(1) end)
    end)
end)

-- console fallback (works without the UI): !chaos_toggle wilds | reinforce
Ext.RegisterConsoleCommand("chaos_toggle", function (cmd, arg)
    if arg == "wilds" then
        flip("wilds", nil)
    elseif arg == "reinforce" then
        flip("reinforce", nil)
    else
        log("usage: !chaos_toggle wilds|reinforce")
    end
end)

-- !chaos_menu [on|off] - open/close the panel from the console: the recovery path if the
-- passive grant ever fails, since the switches come from the status, not from a learned spell.
Ext.RegisterConsoleCommand("chaos_menu", function (cmd, arg)
    local host = hostCharacter()
    if not host then log("panel: no host character yet"); return end
    if arg == "on" then
        openMenu(host)
    elseif arg == "off" then
        closeMenu(host)
    else
        log("panel:", statusActive(host, MENU_STATUS) and "OPEN" or "CLOSED",
            "(host", host, ") - usage: !chaos_menu on|off")
    end
end)
