#!/usr/bin/env python3
"""Offline check of the v3.91 settings panel (Server/Toggle.lua).

Why: the panel is new UI surface (toggled passive -> CHAOS_CONFIG_MENU status -> UnlockSpell),
and its state machine only shows up in game. This drives the REAL Toggle.lua with stubbed
Ext/Osi and settles, without booting BG3: the passive (not the shouts) is what gets granted, the
pre-panel shouts are un-learned across DB_Players, the open/closed state persists in the third
settings field, a 2-field v3.90 settings file still loads, a panel that was open when saved is
re-opened after load WITHOUT toasting, and the shout tooltip swap still happens.

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_panel_toggle.py
"""
import os
import sys

import lupa

TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
          "ScriptExtender/Lua/Server/Toggle.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, commands = {}, listeners = {}, timers = {}, sessionLoaded = nil,
        passives = {}, removedSpells = {}, statusOn = {}, statusOff = {}, stats = {},
        log = {}, toasts = {} }

local function proxy()
    return setmetatable({}, { __index = function (t, k)
        local f = function () end
        rawset(t, k, f)
        return f
    end })
end

Ext = proxy()
Ext.IO = proxy()
Ext.IO.SaveFile = function (name, content) rec.files[name] = content return true end
Ext.IO.LoadFile = function (name) return rec.files[name] end
Ext.Timer = proxy()
Ext.Timer.WaitFor = function (ms, fn) rec.timers[#rec.timers + 1] = fn end
Ext.Events = proxy()
Ext.Events.SessionLoaded = proxy()
Ext.Events.SessionLoaded.Subscribe = function (_, fn) rec.sessionLoaded = fn end
Ext.Osiris = proxy()
Ext.Osiris.RegisterListener = function (name, arity, when, fn)
    rec.listeners[name] = { fn = fn, arity = arity }
end
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end
Ext.Stats = proxy()
Ext.Stats.Get = function (name)
    -- Sync must exist BEFORE the metatable is attached: __newindex only fires for
    -- absent keys, so a Sync written afterwards would be recorded instead of stored.
    local t = { Sync = function () rec.stats[#rec.stats + 1] = { spell = name, field = "SYNC" } end }
    return setmetatable(t, { __newindex = function (o, k, v)
        rawset(o, k, v)
        rec.stats[#rec.stats + 1] = { spell = name, field = k, value = v }
    end })
end

host = "host-guid"
party = { host, "companion-1", "companion-2" }

Osi = proxy()
Osi.GetHostCharacter = function () return host end
Osi.AddPassive = function (guid, passive)
    rec.passives[#rec.passives + 1] = { guid, passive }
    return nil   -- Osiris CALLs return nil even on success
end
Osi.RemoveSpell = function (guid, spell, container)
    rec.removedSpells[#rec.removedSpells + 1] = { guid, spell, container }
end
Osi.HasActiveStatus = function (guid, status)
    return rec.statusOn[guid .. "/" .. status] and 1 or 0
end
Osi.ApplyStatus = function (guid, status, dur, force, source)
    rec.statusOn[guid .. "/" .. status] = true
    rec.statusOff[guid .. "/" .. status] = nil
    if rec.listeners["StatusApplied"] then
        rec.listeners["StatusApplied"].fn(guid, status, source, 0)
    end
end
Osi.RemoveStatus = function (guid, status, cause)
    rec.statusOn[guid .. "/" .. status] = nil
    rec.statusOff[guid .. "/" .. status] = true
    if rec.listeners["StatusRemoved"] then
        rec.listeners["StatusRemoved"].fn(guid, status, cause, 0)
    end
end

-- Common.lua globals Toggle.lua relies on
function log(...)
    local n = select("#", ...)
    local parts = {}
    for i = 1, n do parts[i] = tostring(select(i, ...)) end
    rec.log[#rec.log + 1] = table.concat(parts, " ")
end
function Announce(text, ms) rec.toasts[#rec.toasts + 1] = tostring(text) end
function factGuids(name, ncols)
    if name == "DB_Players" then return party end
    return {}
end

function drainTimers()
    local guard = 0
    while #rec.timers > 0 and guard < 50 do
        guard = guard + 1
        local fn = table.remove(rec.timers, 1)
        fn()
    end
end

function settings() return rec.files["ChaosReinforcements.settings"] end
function fires(name)
    local l = rec.listeners[name]
    return l ~= nil and l.arity or -1
end
"""

SCENARIOS = r"""
results = {}
fail = 0
function chk(name, ok, extra)
    results[#results + 1] = (ok and "PASS  " or "FAIL  ") .. name ..
        (extra and ("   [" .. tostring(extra) .. "]") or "")
    if not ok then fail = fail + 1 end
end

-- ---- 1. fresh session: no saved settings, panel never opened -------------------------
rec.sessionLoaded()
drainTimers()
chk("listeners registered: StatusApplied(4)/StatusRemoved(4)",
    fires("StatusApplied") == 4 and fires("StatusRemoved") == 4,
    fires("StatusApplied") .. "/" .. fires("StatusRemoved"))
local p = rec.passives[1]
chk("grant = the PANEL PASSIVE, host only",
    #rec.passives == 1 and p[1] == host and p[2] == "Passive_CHAOS_Config",
    #rec.passives .. " grants: " .. (p and (p[1] .. "=" .. p[2]) or "none"))
local removed = {}
for _, r in ipairs(rec.removedSpells) do removed[r[1] .. "/" .. r[2]] = true end
chk("legacy shouts un-learned on host AND companions",
    removed[host .. "/Shout_CHAOS_Wilds"] and removed["companion-2/Shout_CHAOS_Reinforce"],
    #rec.removedSpells .. " RemoveSpell calls")
chk("fresh session: no panel, nothing toast (file written on first change)",
    CHAOS_STATE.menu == false and (settings() == nil or settings() == "1 1 0")
        and #rec.toasts == 0,
    tostring(settings()) .. " toasts=" .. #rec.toasts)

-- ---- 2. !chaos_menu on / off --------------------------------------------------------
rec.commands["chaos_menu"]("chaos_menu", "on")
chk("!chaos_menu on -> status live + persisted + toast",
    rec.statusOn[host .. "/CHAOS_CONFIG_MENU"] and CHAOS_STATE.menu == true
        and settings() == "1 1 1" and #rec.toasts == 1,
    tostring(settings()) .. " toasts=" .. table.concat(rec.toasts, " | "))
rec.commands["chaos_menu"]("chaos_menu", "off")
chk("!chaos_menu off -> status gone + persisted + toast",
    rec.statusOff[host .. "/CHAOS_CONFIG_MENU"] and CHAOS_STATE.menu == false
        and settings() == "1 1 0" and #rec.toasts == 2,
    tostring(settings()))

-- ---- 3. the shouts still flip the engines and rewrite their tooltip ------------------
rec.commands["chaos_toggle"]("chaos_toggle", "wilds")
local swapped, synced = nil, false
for _, s in ipairs(rec.stats) do
    if s.spell == "Shout_CHAOS_Wilds" then
        if s.field == "Description" then swapped = s.value end
        if s.field == "SYNC" then synced = true end
    end
end
-- after the flip the tooltip must carry the DISABLED handle (ChaosReinforcements.xml)
chk("wilds shout flips engine, swaps tooltip to the OFF text, Syncs",
    CHAOS_STATE.wilds == false and settings() == "0 1 0"
        and swapped == "h9d4f2a8bg3e71g4c5agb8f6g2a9d0e5c1b83;1" and synced,
    tostring(settings()) .. " tooltip=" .. tostring(swapped) .. " sync=" .. tostring(synced))
chk("panel state survives an option cast", CHAOS_STATE.menu == false)

-- ---- 4. a load replays a panel that was open when saved, silently --------------------
rec.files["ChaosReinforcements.settings"] = "1 1 1"      -- v3.91 format, panel open
rec.statusOn = {}                                        -- status did not survive the load
rec.passives, rec.removedSpells, rec.toasts, rec.log = {}, {}, {}, {}
CHAOS_STATE.wilds, CHAOS_STATE.reinforce, CHAOS_STATE.menu = true, true, false
rec.sessionLoaded()
drainTimers()
chk("saved-open panel is re-applied to the host after load",
    rec.statusOn[host .. "/CHAOS_CONFIG_MENU"] and CHAOS_STATE.menu == true,
    tostring(CHAOS_STATE.menu))
chk("...and that replay does NOT toast", #rec.toasts == 0, table.concat(rec.toasts, " | "))

-- ---- 5. v3.90 two-field settings file still loads ------------------------------------
rec.files["ChaosReinforcements.settings"] = "0 1"        -- legacy: wilds off, reinforce on
rec.statusOn = {}
rec.toasts = {}
CHAOS_STATE.wilds, CHAOS_STATE.reinforce, CHAOS_STATE.menu = true, true, false
rec.sessionLoaded()
drainTimers()
chk("2-field v3.90 file: wilds=false reinforce=true panel closed",
    CHAOS_STATE.wilds == false and CHAOS_STATE.reinforce == true
        and CHAOS_STATE.menu == false and rec.statusOn[host .. "/CHAOS_CONFIG_MENU"] == nil,
    "w=" .. tostring(CHAOS_STATE.wilds) .. " r=" .. tostring(CHAOS_STATE.reinforce))
"""


def main() -> int:
    if not os.path.exists(TARGET):
        print(f"missing {TARGET} - run from the repo root")
        return 2
    lua = LUA
    lua.execute(PRELUDE)
    load = lua.eval("function(path) return assert(loadfile(path)) end")
    load(TARGET)()
    lua.execute(SCENARIOS)
    g = lua.globals()
    for _, line in g.results.items():
        print(line)
    print(f"{g.fail} failures")
    return 1 if int(g.fail) else 0


if __name__ == "__main__":
    sys.exit(main())
