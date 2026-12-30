-- v4.8.1 (owner 2026-12-30): Nemesis Tier shout title receiver (CLIENT side).
-- Ext.Require'd from BootstrapClient.lua after Shared/Channels.lua.
--
-- The server (Tune.lua pushNemesisTitle) broadcasts the shout's current-setting title
-- text - "Chaos Tune: Nemesis Tier (current: Normal)" - over the ChaosTuneText channel;
-- this file overrides the shout's DisplayName loca handle with it via
-- Ext.Loca.UpdateTranslatedString (vendor doc "Localization - Ext.Loca"). The override
-- happens CLIENT-side because spellbook tooltips render in the client state; the server
-- also writes its own loca copy (belt and braces - whether a server-side write alone
-- reaches the client tooltip is unverified, both sides log their result).
--
-- Runtime-only, NOT persisted: a load resets loca to the pak strings, so the last
-- received text is cached here and re-applied on every client SessionLoaded (the server
-- also re-pushes on its own SessionLoaded after restore()).
-- Everything is pcall-guarded and logged to ChaosReinforcements_client.log (profile
-- "Script Extender" folder) - same pattern as AnnounceClient.lua.

local LINES = {}
local function clog(...)
    local parts = {}
    for i = 1, select("#", ...) do parts[i] = tostring(select(i, ...)) end
    LINES[#LINES + 1] = "[CHAOS-c] " .. table.concat(parts, " ")
    pcall(function () Ext.IO.SaveFile("ChaosReinforcements_client.log", table.concat(LINES, "\n")) end)
end

local HANDLE = (Channels and Channels.NemesisTierNameHandle)
    or "h72108e3ag6aa5g4e7dg84eagb77f958730da"   -- Shout_CHAOS_TuneNemesis DisplayName
local lastText = nil

local function apply(text)
    if not (Ext.Loca and Ext.Loca.UpdateTranslatedString) then
        clog("tune title: Ext.Loca.UpdateTranslatedString absent - cannot apply")
        return
    end
    local ok, err = pcall(Ext.Loca.UpdateTranslatedString, HANDLE, text)
    clog("tune title loca write (client):", ok and "ok" or ("threw: " .. tostring(err)),
        "-", text)
end

if Channels and Channels.TuneText then
    Channels.TuneText:SetHandler(function (payload, user)
        local text
        if type(payload) == "table" then
            text = payload.text and tostring(payload.text) or ""
        else
            text = tostring(payload)
        end
        if text == "" then return end
        lastText = text
        apply(text)
    end)
    clog("TuneTextClient.lua loaded, listening on ChaosTuneText channel, handle", HANDLE)
else
    clog("TuneTextClient.lua loaded but NO CHANNEL (Shared/Channels.lua required first?)")
end

-- a load resets loca to the pak strings: re-apply the cached title once the level is up
pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        pcall(Ext.Timer.WaitFor, 2000, function ()
            if lastText then
                apply(lastText)
            else
                clog("tune title: SessionLoaded but no server text cached yet")
            end
        end)
    end)
end)
