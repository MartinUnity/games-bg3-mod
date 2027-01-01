"""obs #048: read-only wild camp/load diagnostic (lupa; real Wild.lua).

The live log showed `restored AT CAMP from save` followed by the latched
`host CAMPED` heartbeat reason. This harness drives the real listeners and
restore timers with a stubbed host/entity store. It checks the diagnostic and
also guards the existing camp behaviour: GUID-normalized host keys, the flap
window, host-leave clearing, and no restore timers when WildAtCamp is false.

Usage:
  /tmp/opencode/luachk/bin/python tools/sim_camp_probe.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_wild_monitor as wm  # noqa: E402  (import-safe; main() is guarded)

LUA = wm.LUA
LOAD = wm.LOAD
NEW = wm.NEW

DEFAULT_TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                  "ScriptExtender/Lua/Server/Wild.lua")
UUID = "d5afd252-101b-449b-ae74-c792a73d64ff"
HOST = "4cae379d-89a3-8bf8-b410-bd0a7e081c80"
HOST_EVENT = "Elves_Female_High_Player_" + HOST

# Expose only the state needed by this diagnostic's executable spec. The
# production listeners and restore timers themselves are not rewritten.
INSTRUMENT = [
    ("local campers = {}", "campers = {}"),
    ("local campFlapUntil = 0", "campFlapUntil = 0"),
    ("local sessionLoadedMs = 0", "sessionLoadedMs = 0"),
    ("local campEventLog = {}", "campEventLog = {}"),
    ("local function atCampVar()", "function atCampVar()"),
    ("local function charKey(c)", "function charKey(c)"),
    ("local function hostAtCamp()", "function hostAtCamp()"),
    ("local function campSnapshot()", "function campSnapshot()"),
]

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def load_module(path=DEFAULT_TARGET):
    src = open(path, encoding="utf-8").read()
    for old, new in INSTRUMENT:
        assert old in src, "instrumentation anchor missing: " + old
        src = src.replace(old, new, 1)
    LUA.execute(wm.PRELUDE)
    LUA.execute(r"""
        -- Wild.lua has several subscribers for the same events. Keep every one;
        -- the shared monitor mock intentionally keeps only the last callback.
        rec.osirisSubs = {}
        rec.sessionLoadedSubs = {}
        Ext.Osiris.RegisterListener = function (ev, arity, timing, fn)
            rec.osirisSubs[ev] = rec.osirisSubs[ev] or {}
            rec.osirisSubs[ev][#rec.osirisSubs[ev] + 1] = fn
            rec.osiris[ev] = fn
        end
        Ext.Events.SessionLoaded.Subscribe = function (self, fn)
            rec.sessionLoadedSubs[#rec.sessionLoadedSubs + 1] = fn
            rec.events.SessionLoaded = fn
        end
        diffProfile = function ()
            return { label = "test", heartbeatMs = 90000, wild = 25,
                     wildStackMin = 2, wildStackMax = 8, tier1 = 80, tier2 = 98 }
        end
        CHAOS_STATE = { wilds = true, reinforce = true }
        CHAOS_LEVEL_PATTERNS = { "^WLD_" }
        CHAOS_SAFE_PATTERNS = {}
        CHAOS_SAFE_CRIME_PATTERNS = {}
        SweepSpawnNames = function () end
    """)
    fn = LOAD(src, "@" + path)
    assert fn is not None, "load() returned nil - syntax error in " + path
    fn()


def g():
    return LUA.globals()


def logs():
    return [str(g().rec.logs[i]) for i in range(1, len(g().rec.logs) + 1)]


def timers():
    return wm.vals(g().rec.timers)


def fire_timer(index):
    ts = timers()
    assert index < len(ts), "timer index out of range"
    ts[index]["fn"]()


def set_host(host=HOST, now=1000):
    g().world.host = host
    g().world.now = now


def set_saved(value):
    LUA.execute(
        "local v = Ext.Vars.GetModVariables(CHAOS_MODULE_UUID); "
        "v.WildAtCamp = " + ("true" if value else "false"))


def session_loaded():
    for fn in wm.vals(g().rec.sessionLoadedSubs):
        fn()


def fire_osiris(event, *args):
    for fn in wm.vals(g().rec.osirisSubs[event]):
        fn(*args)


def camp_command():
    g().rec.commands["chaos_camp"]()


def trail():
    return [str(g().campEventLog[i]) for i in range(1, len(g().campEventLog) + 1)]


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TARGET

    print("== load and read-only command ==")
    load_module(target)
    check("Wild.lua loads with camp instrumentation", True)
    check("!chaos_camp is registered", g().rec.commands["chaos_camp"] is not None)
    set_host()
    set_saved(False)
    camp_command()
    check("empty trail is reported", any("event trail empty" in l for l in logs()), logs())
    check("command does not invent a saved camp flag", g().atCampVar() is False)

    print("\n== 1. saved camp restores and is visible in status ==")
    load_module(target)
    set_host(now=1000)
    set_saved(True)
    session_loaded()
    check("SessionLoaded records the persisted flag",
          any("SessionLoaded" in e and "saved=true" in e for e in trail()), trail())
    check("restore timer zero was scheduled", len(timers()) >= 1 and timers()[0]["ms"] == 0,
          [t["ms"] for t in timers()])
    fire_timer(0)
    check("restore latch matches the bare host key", g().hostAtCamp() is True)
    snap = g().campSnapshot()
    check("snapshot exposes saved + host latch", snap["saved"] is True and snap["hostLatched"] is True,
          (snap["saved"], snap["hostLatched"]))
    check("restore event names the host and camper",
          any("Restore+0" in e and "host=" + HOST in e and HOST in e for e in trail()), trail())
    status = g().WILD_STATUS()
    check("status includes saved and host-latch state",
          "camp saved true host-latch true" in status, status)
    before = (g().atCampVar(), len(g().campers))
    camp_command()
    after = (g().atCampVar(), len(g().campers))
    check("!chaos_camp is read-only", before == after, (before, after))
    check("command prints current host/key/latch",
          any("hostLatched=true" in l and "hostKey=" + HOST in l for l in logs()), logs())

    print("\n== 2. level-load flap protection is unchanged ==")
    # The restore above armed a 30 s flap window at t=1000.
    fire_osiris("LevelLoaded", "WLD_Main_A")
    check("LevelLoaded inside flap keeps the host latch", g().hostAtCamp() is True)
    check("LevelLoaded event records flap=true",
          any("LevelLoaded" in e and "flap=true" in e for e in trail()), trail())
    g().world.now = 31001  # past the flap; no new camp event
    fire_osiris("LevelLoaded", "WLD_Main_A")
    check("LevelLoaded outside flap clears the in-memory latch", g().hostAtCamp() is False)
    check("level reset does not silently rewrite the saved flag", g().atCampVar() is True)

    print("\n== 3. template-suffixed camp events still match the host ==")
    load_module(target)
    set_host(now=5000)
    set_saved(False)
    fire_osiris("TeleportedToCamp", HOST_EVENT)
    check("ToCamp normalizes TemplateName_GUID to host GUID", HOST in g().campers)
    check("ToCamp persists the saved flag", g().atCampVar() is True)
    g().world.now = 35001  # flap expired; latch must still match
    check("normalized host latch survives the flap", g().hostAtCamp() is True)
    fire_osiris("TeleportedFromCamp", HOST_EVENT)
    check("host FromCamp clears the normalized latch", HOST not in g().campers)
    check("host FromCamp clears the persisted flag", g().atCampVar() is False)
    check("FromCamp event records saved=false",
          any("FromCamp" in e and "saved=false" in e for e in trail()), trail())
    g().world.now = 65002  # second flap expired
    check("host is no longer camped after both windows", g().hostAtCamp() is False)

    print("\n== 4. delayed host store: retry can restore later ==")
    load_module(target)
    set_host(host="", now=10000)
    set_saved(True)
    session_loaded()
    fire_timer(0)  # delay 0: host is not reachable yet
    check("unavailable host does not create a latch", g().hostAtCamp() is False)
    check("failed restore attempt is witnessed",
          any("Restore+0" in e and "host=-" in e for e in trail()), trail())
    set_host(host=HOST, now=20000)
    fire_timer(1)  # delay 10000: host is reachable now
    check("later restore attempt latches the host", g().hostAtCamp() is True)
    check("successful retry is witnessed",
          any("Restore+10000" in e and "host=" + HOST in e for e in trail()), trail())

    print("\n== 5. false saved flag schedules no restore and trail stays bounded ==")
    load_module(target)
    set_host(now=1000)
    set_saved(False)
    session_loaded()
    ms = [t["ms"] for t in timers()]
    check("false WildAtCamp schedules no restore ladder",
          ms.count(0) == 0 and ms.count(10000) == 1 and
          ms.count(30000) == 1 and ms.count(60000) == 1, ms)
    check("false load is visible in the trail",
          any("SessionLoaded" in e and "saved=false" in e for e in trail()), trail())
    for i in range(40):
        fire_osiris("TeleportedToCamp", "camper-" + str(i))
    check("event trail is bounded at 32 entries", len(trail()) == 32, len(trail()))
    check("bounded trail keeps the newest event", "camper-39" in trail()[-1], trail()[-1])

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
