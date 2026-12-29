"""Offline check of the v3.63 load-time trigger wiring (Common.lua RunLoadWork).

Why: the owner's 2026-11-30 session ran 3 minutes with NO `vars:` report, NO `gear: swept` and NO
adopt line, while the Osiris-driven wild monitor ticked normally - i.e. every `Ext.Timer.WaitFor`
armed inside a `SessionLoaded` handler was lost in the level transition. The load pass now hangs off
two triggers (SessionLoaded + 5 s realtime, Osiris LevelGameplayStarted + 3 s realtime) and runs
EXACTLY once, whichever fires first. This drives both orders, the run-once guard, the sweep being
part of the pass, and the failure logging when a hook cannot be registered.

Usage: /tmp/luachk/bin/python tools/sim_load_work.py
"""
import sys
import lupa

TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
          "ScriptExtender/Lua/Server/Common.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, timers = {}, events = {}, osiris = {}, modvars = {}, deleted = {} }
ModuleUUID = "d5afd252-101b-449b-ae74-c792a73d64ff"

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
Ext.IO.GetCurrentDateTime = function () return "00:00:00" end
Ext.Timer = proxy()
Ext.Timer.MonotonicTime = function () return 1000 end
Ext.Timer.WaitFor = function (ms, fn) rec.timers[#rec.timers + 1] = { kind = "game", ms = ms, fn = fn } end
Ext.Timer.WaitForRealtime = function (ms, fn)
    rec.timers[#rec.timers + 1] = { kind = "realtime", ms = ms, fn = fn }
end
Ext.Events = proxy()
Ext.Events.SessionLoaded = proxy()
-- NB: the mod subscribes with `:Subscribe(fn)`, so the mock takes self first
Ext.Events.SessionLoaded.Subscribe = function (self, fn) rec.events.SessionLoaded = fn end
Ext.Osiris = proxy()
Ext.Osiris.RegisterListener = function (ev, arity, timing, fn)
    rec.osiris[ev] = { arity = arity, timing = timing, fn = fn }
end
Ext.Vars = proxy()
Ext.Vars.GetModVariables = function () return rec.modvars end
Ext.Entity = proxy()
Ext.Entity.Get = function () return nil end   -- no host entity: the modvar backend answers
Ext.RegisterConsoleCommand = function () end

Osi = proxy()
Osi.GetHostCharacter = function () return "host-guid" end
Osi.GetPosition = function () return nil end
Osi.IsDestroyed = function () return 0 end
Osi.IsInInventory = function () return 0 end
Osi.RequestDelete = function (guid) rec.deleted[#rec.deleted + 1] = guid end

log = function (...) end
"""

LOAD = LUA.eval("function (src) return load(src, '@Common.lua') end")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def boot():
    g = LUA.globals()
    g.rec.files["ChaosReinforcements.log"] = ""
    g.rec.timers = LUA.eval("{}")
    g.rec.deleted = LUA.eval("{}")
    src = open(TARGET, encoding="utf-8").read()
    fn = LOAD(src)
    assert fn is not None, "Common.lua does not parse"
    fn()
    # This suite tests trigger wiring, not backend timing (covered in sim_hp_gates).
    LUA.execute('LedgerBackend = function () return "modvar" end')


def g():
    return LUA.globals()


def logtext():
    v = g().rec.files["ChaosReinforcements.log"]
    return "" if v is None else str(v)


def timers():
    t = g().rec.timers
    return [t[i] for i in range(1, len(t) + 1)]


def fire_timer(index):
    timers()[index]["fn"]()


def count(text, needle):
    return text.count(needle)


def main():
    LUA.execute(PRELUDE)
    check("Common.lua parses", LOAD(open(TARGET, encoding="utf-8").read()) is not None)

    print("\n== A. both triggers are armed at module load ==")
    boot()
    check("SessionLoaded subscriber registered", g().rec.events["SessionLoaded"] is not None)
    check("LevelGameplayStarted listener registered (arity 2)",
          g().rec.osiris["LevelGameplayStarted"] is not None
          and g().rec.osiris["LevelGameplayStarted"]["arity"] == 2,
          g().rec.osiris["LevelGameplayStarted"])
    check("registration is announced in the log",
          "hooks: load-time ledger pass armed" in logtext(), logtext())
    check("no registration failure is reported",
          "FAILED" not in logtext(), logtext())

    print("\n== B. the sweep is part of the pass (not a timer of its own) ==")
    boot()
    g().rec.modvars["ChaosLeakedGear"] = "item-loose|mob-gone"
    check("no timer is armed at module load (nothing can be lost in the transition)",
          len(timers()) == 0, timers())
    check("the sweep has not run yet", "gear: swept" not in logtext(), logtext())

    print("\n== C. trigger 1: SessionLoaded + 5 s realtime ==")
    g().rec.events["SessionLoaded"]()
    armed = timers()
    check("one REALTIME timer replaces the pausable game timer",
          len(armed) == 1 and armed[0]["ms"] == 5000 and armed[0]["kind"] == "realtime", armed)
    fire_timer(0)
    text = logtext()
    check("the pass names its trigger",
          "load: running the load-time ledger pass (triggered by SessionLoaded+5s)" in text, text)
    check("the gear sweep ran inside the pass", "gear: swept 1" in text, text)
    deleted = g().rec.deleted
    check("the vanished owner's item was deleted",
          len(deleted) == 1 and deleted[1] == "item-loose", [deleted[i] for i in range(1, len(deleted) + 1)])
    check("the ledger report ran", "vars: OK | backend modvar" in text, text)

    print("\n== D. trigger 2 is then a no-op (runs once) ==")
    g().rec.osiris["LevelGameplayStarted"]["fn"]("WLD_Main_A", 0)
    fire_timer(1)
    check("only one load pass in the whole session",
          count(logtext(), "load: running the load-time ledger pass") == 1, logtext())

    print("\n== E. reverse order: LevelGameplayStarted first ==")
    boot()
    g().rec.modvars["ChaosLeakedGear"] = "item-loose|mob-gone"
    g().rec.osiris["LevelGameplayStarted"]["fn"]("WLD_Main_A", 0)
    armed = timers()
    check("a 3 s realtime settle window is used",
          len(armed) == 1 and armed[0]["ms"] == 3000 and armed[0]["kind"] == "realtime", armed)
    fire_timer(0)
    text = logtext()
    check("the pass runs from the Osiris trigger",
          "triggered by LevelGameplayStarted+3s" in text, text)
    check("the sweep still happened", "gear: swept 1" in text, text)
    g().rec.events["SessionLoaded"]()
    fire_timer(1)
    check("SessionLoaded afterwards does not re-run it",
          count(logtext(), "load: running the load-time ledger pass") == 1, logtext())

    print("\n== F. a hook that cannot be registered says so ==")
    LUA.execute("Ext.Osiris.RegisterListener = function () error('no osiris here') end")
    boot()
    text = logtext()
    check("the failure is named", "hooks: LevelGameplayStarted listener FAILED" in text, text)
    check("the SessionLoaded path is still armed",
          g().rec.events["SessionLoaded"] is not None, "subscriber missing")
    g().rec.events["SessionLoaded"]()
    fire_timer(0)
    check("and still runs the pass", "load: running the load-time ledger pass" in logtext(), logtext())

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
