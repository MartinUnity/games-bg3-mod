-- Chaos announcement receiver (CLIENT side). Ext.Require'd from BootstrapClient.lua.
-- Listens on the shared net channel (Shared/Channels.lua) and shows a small Dear-ImGui
-- toast near the top of the screen: "leader joined", "wild group formed", etc.
-- API vocabulary cribbed from the working ManyMoreMonsters pak on this install:
--   Ext.IMGUI.NewWindow(title) / win:AddText(str) / obj:SetColor("Text", {r,g,b,a})
--   Ext.IMGUI.GetViewportSize() -> {w, h}; everything below is pcall-guarded and the
-- outcome logged to ChaosReinforcements_client.log (profile "Script Extender" folder).

local LINES = {}
local function clog(...)
    local parts = {}
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    LINES[#LINES + 1] = "[CHAOS-c] " .. table.concat(parts, " ")
    pcall(function () Ext.IO.SaveFile("ChaosReinforcements_client.log", table.concat(LINES, "\n")) end)
end

-- v3.67 owner request: the load-time announcements (stray-pack adoption etc.) fire while the
-- CLIENT is still behind the black loading screen, so a 5 s toast was gone before the screen
-- unblacked. Two measures: toasts that arrive before the client session is ready are QUEUED and
-- shown once the level is up (joined into one), and the display time is longer.
local TOAST_MS = 10000  -- how long a toast stays on screen (unless the server says otherwise)
local current = nil     -- only one toast at a time; a new one replaces the old
local sessionReady = false
local pending = {}      -- announcements received during the loading screen

-- v3.83: the server can now ask for a shorter stay (combat toasts are 2-3 s by owner
-- request, so they do not sit over the combat UI). Clamped: a typo in ms must never make
-- the window immortal or invisible.
local function toast(text, ms)
    local msNum = tonumber(ms)
    if not msNum or msNum < 500 or msNum > 30000 then msNum = TOAST_MS end

    -- out with the old
    if current then pcall(function () current:Destroy() end) current = nil end

    local ok, err = pcall(function ()
        local win = Ext.IMGUI.NewWindow("ChaosReinforcements_toast")
        current = win
        -- minimal chrome (flag fields: probe assumptions, logged if refused)
        for _, k in ipairs({ "NoTitleBar", "NoResize", "NoMove", "NoScrollbar",
                             "NoCollapse", "NoSavedSettings", "AlwaysAutoResize" }) do
            local okF = pcall(function () win[k] = true end)
            if not okF then clog("toast: flag refused:", k) end
        end
        local t = win:AddText(text)
        t:SetColor("Text", { 1.0, 0.82, 0.36, 1.0 })   -- warm gold, like combat log highlights
        -- top-center placement (approximate: ImGui can't auto-center).
        -- win.Position = {x,y} is REFUSED by this IMGUI build (logged for weeks);
        -- the supported call is win:SetPos(vec2) per ExtIdeHelpers ExtuiWindowBase.
        local okV, vp = pcall(Ext.IMGUI.GetViewportSize)
        if okV and type(vp) == "table" and vp[1] then
            local w = math.min(600, #text * 9)   -- crude width estimate, capped
            local okP = pcall(function () win:SetPos({ vp[1] / 2 - w / 2, vp[2] * 0.10 }) end)
            if not okP then
                clog("toast: SetPos refused")
            else
                -- after one rendered frame the window knows its real size; re-center
                pcall(Ext.Timer.WaitFor, 100, function ()
                    local okS, size = pcall(function () return win.Size end)
                    if okS and type(size) == "table" and size[1] and size[1] > 0 then
                        pcall(function () win:SetPos({ vp[1] / 2 - size[1] / 2, vp[2] * 0.10 }) end)
                        clog("toast recentered, real width", tostring(size[1]))
                    end
                end)
            end
        end
    end)
    if not ok then
        clog("toast FAILED:", tostring(err))
        return
    end
    clog("toast shown:", text)

    -- auto-hide; Ext.Timer.WaitFor client-side is assumed (server-proven) - pcall'd
    local okT = pcall(Ext.Timer.WaitFor, msNum, function ()
        if current then pcall(function () current:Destroy() end) current = nil end
    end)
    if not okT then clog("toast: client timer refused - window stays until closed manually") end
end

-- flush what piled up behind the loading screen, a beat after the level is up
pcall(function ()
    Ext.Events.SessionLoaded:Subscribe(function ()
        pcall(Ext.Timer.WaitFor, 2000, function ()
            if not sessionReady then
                sessionReady = true
                if #pending > 0 then
                    toast(table.concat(pending, "\n"))
                    pending = {}
                end
            end
        end)
    end)
end)

if Channels and Channels.Announce then
    Channels.Announce:SetHandler(function (payload, user)
        -- v3.83: the payload is a bare string, or a table { text, ms } when the server asked
        -- for a specific stay (tables are the documented channel payload shape)
        local text, ms
        if type(payload) == "table" then
            text = payload.text and tostring(payload.text) or ""
            ms = payload.ms
        else
            text = tostring(payload)
        end
        if not sessionReady then
            pending[#pending + 1] = text
            clog("toast queued (client session not ready):", text)
            if #pending > 5 then table.remove(pending, 1) end   -- never grow unbounded
            return
        end
        toast(text, ms)
    end)
    clog("AnnounceClient.lua loaded, listening on ChaoSAnnounce channel")
else
    clog("AnnounceClient.lua loaded but NO CHANNEL (Shared/Channels.lua required first?)")
end
