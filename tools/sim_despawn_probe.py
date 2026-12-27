#!/usr/bin/env python3
"""Offline check of the v4.1 in-combat despawn probe (Server/DespawnProbe.lua).

Drives the REAL DespawnProbe.lua (loaded after the real Common.lua for log()/
ScheduleOverlevelDelete) against stubbed Osi/Ext.Timer and asserts the call sequence:
  incombat mode: CreateAtObject(_Temporary=1) -> SetFaction(EVIL) ->
    SetHostileAndEnterCombat -> settle timer -> IsInCombat read -> RequestDeleteTemporary
    -> +1s/+3s readbacks -> RESULT line; cleanup ladder armed when the delete is refused.
  control mode:  no SetHostileAndEnterCombat, delete still attempted.
Also parse-checks BootstrapServer.lua (the require list that loads the probe).

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_despawn_probe.py [lua dir]
       (default: the repo working-tree Server dir; pass a dir to test a branch copy)
"""
import os
import sys

import lupa

DEFAULT_DIR = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
               "ScriptExtender/Lua/Server")
LUA_DIR = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DIR
_cand = [os.path.join(LUA_DIR, "BootstrapServer.lua"),          # flat test dir
         os.path.join(os.path.dirname(LUA_DIR.rstrip("/")), "BootstrapServer.lua")]  # repo layout
BOOTSTRAP = next((c for c in _cand if os.path.isfile(c)), _cand[0])

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, timers = {}, events = { all = {} }, osiris = {}, modvars = {}, deleted = {},
        commands = {}, reads = 0, clock = 1000, calls = {} }
ModuleUUID = "d5afd252-101b-449b-ae74-c792a73d64ff"

local function proxy()
    return setmetatable({}, { __index = function (t, k)
        local f = function () end
        rawset(t, k, f)
        return f
    end })
end

local function record(name, ...)
    local args = { ... }
    local parts = {}
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    rec.calls[#rec.calls + 1] = name .. "(" .. table.concat(parts, ",") .. ")"
end

Ext = proxy()
Ext.IO = proxy()
Ext.IO.SaveFile = function (name, content) rec.files[name] = content return true end
Ext.IO.GetCurrentDateTime = function () return "00:00:00" end
Ext.Timer = proxy()
Ext.Timer.MonotonicTime = function () return rec.clock end
Ext.Timer.WaitFor = function (ms, fn) rec.timers[#rec.timers + 1] = { kind = "game", ms = ms, fn = fn } end
Ext.Timer.WaitForRealtime = function (ms, fn)
    rec.timers[#rec.timers + 1] = { kind = "realtime", ms = ms, fn = fn }
end
Ext.Events = proxy()
Ext.Events.SessionLoaded = proxy()
Ext.Events.SessionLoaded.Subscribe = function (self, fn)
    rec.events.SessionLoaded = fn
    rec.events.all[#rec.events.all + 1] = fn
end
Ext.Osiris = proxy()
Ext.Osiris.RegisterListener = function (ev, arity, timing, fn)
    rec.osiris[ev] = { arity = arity, timing = timing, fn = fn }
end
Ext.Vars = proxy()
Ext.Vars.GetModVariables = function () return rec.modvars end
Ext.Entity = proxy()
Ext.Entity.Get = function () return nil end
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end

SIM = { destroyed = {}, incombat = {}, delete_refused = false }

Osi = proxy()
Osi.GetHostCharacter = function () record("GetHostCharacter") return "host-guid" end
Osi.GetPosition = function (guid) record("GetPosition", guid) return 1.0, 2.0, 3.0 end
Osi.IsDestroyed = function (guid)
    record("IsDestroyed", guid)
    return SIM.destroyed[guid] and 1 or 0
end
Osi.IsInCombat = function (guid)
    record("IsInCombat", guid)
    return SIM.incombat[guid] and 1 or 0
end
Osi.GetHitPoints = function (guid) record("GetHitPoints", guid) return 11 end
Osi.IsDead = function (guid) record("IsDead", guid) return 0 end
Osi.CreateAtObject = function (tpl, anchor, temp, play, ev, orient)
    record("CreateAtObject", tpl, anchor, temp, play, ev, orient)
    return "mob-guid"
end
Osi.SetFaction = function (guid, fac) record("SetFaction", guid, fac) return true end
Osi.SetHostileAndEnterCombat = function (f1, f2, mob, anchor)
    record("SetHostileAndEnterCombat", f1, f2, mob, anchor)
    SIM.incombat[mob] = true
    return true
end
Osi.RequestDeleteTemporary = function (guid)
    record("RequestDeleteTemporary", guid)
    if not SIM.delete_refused then SIM.destroyed[guid] = true end
    return true
end
Osi.DB_HonorMode_Enabled = { Get = function () return {} end }
Osi.DB_Players = { Get = function () return {} end }

function simFireNextTimer()
    local t = table.remove(rec.timers, 1)
    if not t then return false end
    t.fn()
    return true
end
function simCalls() return table.concat(rec.calls, " | ") end
function simResetCalls() rec.calls = {} end
function simLog() return rec.files["ChaosReinforcements.log"] or "" end
function simSetDeleteRefused(v) SIM.delete_refused = v end
function simResetWorld()
    SIM.destroyed = {}
    SIM.incombat = {}
    rec.files["ChaosReinforcements.log"] = ""
end
"""

LUA.execute(PRELUDE)
LOAD = LUA.eval("function (src, name) return load(src, '@' .. name) end")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def g():
    return LUA.globals()


def lua(expr):
    return LUA.eval(expr)


def load_file(path, name):
    fn = LOAD(open(path, encoding="utf-8").read(), name)
    assert fn is not None, f"{name} does not parse: {path}"
    fn()


def fire_all_timers(limit=10):
    gg = g()
    for _ in range(limit):
        if not gg.simFireNextTimer():
            break


def main():
    # parse-check BootstrapServer.lua (the require list that must load the probe)
    fn = LOAD(open(BOOTSTRAP, encoding="utf-8").read(), "BootstrapServer.lua")
    check("parse BootstrapServer.lua", fn is not None, BOOTSTRAP)
    boot_src = open(BOOTSTRAP, encoding="utf-8").read()
    check("BootstrapServer requires DespawnProbe.lua",
          'Ext.Require("Server/DespawnProbe.lua")' in boot_src)

    # load the real Common.lua (log + ScheduleOverlevelDelete) then the probe
    load_file(os.path.join(LUA_DIR, "Common.lua"), "Common.lua")
    load_file(os.path.join(LUA_DIR, "DespawnProbe.lua"), "DespawnProbe.lua")
    gg = g()
    check("console command registered", gg.rec.commands["chaos_despawnprobe"] is not None)

    # record ScheduleOverlevelDelete invocations instead of running the real ladder
    # (self-contained: only globals, prelude locals are not visible to eval'd functions)
    gg.ScheduleOverlevelDelete = lua(
        "function (guid, id, tag) rec.calls[#rec.calls + 1] = "
        "'ScheduleOverlevelDelete(' .. tostring(guid) .. ',' .. tostring(id) .. ',' .. tostring(tag) .. ')' end")

    # ---- incombat mode, delete works ------------------------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    lua("DespawnProbeRun('incombat')")
    calls = gg.simCalls()
    check("incombat: CreateAtObject with _Temporary=1",
          "CreateAtObject(Wolf_41da0eff-b533-43cc-a014-218f7d23fa11,host-guid,1,0,,1)" in calls,
          calls[:120])
    check("incombat: SetFaction(EVIL) before combat",
          "SetFaction(mob-guid,Evil_4be9261a-e481-8d9d-3528-f36956a19b17)" in calls)
    check("incombat: SetHostileAndEnterCombat called",
          "SetHostileAndEnterCombat" in calls)
    check("incombat: settle timer armed (2000ms realtime)",
          lua("rec.timers[1] and rec.timers[1].ms") == 2000)
    fire_all_timers()
    calls = gg.simCalls()
    check("incombat: IsInCombat read before delete", "IsInCombat(mob-guid)" in calls)
    check("incombat: RequestDeleteTemporary attempted",
          "RequestDeleteTemporary(mob-guid)" in calls)
    check("incombat: readbacks after delete (+1s/+3s)",
          calls.count("IsDestroyed(mob-guid)") >= 3, f"count={calls.count('IsDestroyed(mob-guid)')}")
    log = gg.simLog()
    check("incombat: RESULT DELETED logged", "RESULT: incombat - DELETED" in log,
          log[-200:])
    check("incombat: no cleanup ladder needed", "ScheduleOverlevelDelete" not in gg.simCalls())

    # ---- control mode ----------------------------------------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    lua("DespawnProbeRun('control')")
    calls = gg.simCalls()
    check("control: no SetHostileAndEnterCombat", "SetHostileAndEnterCombat" not in calls)
    fire_all_timers()
    check("control: delete attempted", "RequestDeleteTemporary(mob-guid)" in gg.simCalls())
    check("control: RESULT DELETED logged", "RESULT: control - DELETED" in gg.simLog())

    # ---- incombat mode, delete REFUSED -> cleanup ladder armed ------------------
    gg.simSetDeleteRefused(True)
    gg.simResetWorld()
    gg.simResetCalls()
    lua("DespawnProbeRun('incombat')")
    fire_all_timers()
    calls = gg.simCalls()
    log = gg.simLog()
    check("refused: RESULT STILL ALIVE logged", "STILL ALIVE" in log, log[-200:])
    check("refused: cleanup ladder armed",
          "ScheduleOverlevelDelete(mob-guid" in calls, calls[-160:])

    # ---- summary ---------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", [f[0] for f in failed])
        sys.exit(1)


if __name__ == "__main__":
    main()
