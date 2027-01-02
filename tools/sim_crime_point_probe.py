"""Read-only crime-trigger/point probe for Wild.lua (lupa; real server Lua).

Obs #049 proved the host gate is not spawn-point proof: both logged group centres are
inside the vanilla goblin crime polygon. This harness checks the proposed live witness
before any gameplay gate uses it:

  Ext.Entity.GetAllEntitiesWithComponent("ServerCrimeRegionTrigger")
  Ext.Entity.HandleToUuid(handle) / handle.Uuid.EntityUuid fallback
  handle.ServerCrimeRegionTrigger.Region (including an EMPTY region)
  Osi.PositionIsInTrigger(x, y, z, triggerGuid), including a callable non-function proxy

The command under test is read-only. Scenarios cover host/point reads, negative/comma
coordinates, callable proxies, empty regions, GUID fallback, skipped handles,
enumeration/point errors, malformed answers, unconfirmed empty trigger lists, and
the SE-object `== nil` guard regression in the TriggerArea witness.

Usage: /tmp/opencode/luachk/bin/python tools/sim_crime_point_probe.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_wild_monitor as wm  # noqa: E402  (import-safe; main() is guarded)

LUA = wm.LUA
LOAD = wm.LOAD

DEFAULT_TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                  "ScriptExtender/Lua/Server/Wild.lua")

results = []
target_path = DEFAULT_TARGET


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def load_module(path=DEFAULT_TARGET):
    src = open(path, encoding="utf-8").read()
    LUA.execute(wm.PRELUDE)
    LUA.execute(r"""
        function setupCrimeProbe(crime, enumError, callableProxy)
            world.host = "player-1"
            world.playerPos = { x = 10, y = 11, z = 20 }
            world.crime = crime
            world.enumError = enumError or false
            world.handles = {}
            world.defs = {}
            world.pointCalls = 0
            world.componentName = ""
            world.lastX, world.lastY, world.lastZ, world.lastId = nil, nil, nil, nil
            world.dumped = nil
            Ext.DumpExport = function (value)
                world.dumped = value
                return "AREA_DUMP:" .. tostring(value.marker or "unknown")
            end
            Ext.Entity.GetAllEntitiesWithComponent = function (name)
                world.componentName = name
                if world.enumError then error("enumeration fault") end
                return world.handles
            end
            Ext.Entity.HandleToUuid = function (handle)
                if handle.guidError then error("GUID fault") end
                return handle.id
            end
            Osi.CharacterGetCrimeRegion = function (guid) return world.crime end
            local function pointImpl(x, y, z, id)
                world.pointCalls = world.pointCalls + 1
                world.lastX, world.lastY, world.lastZ, world.lastId = x, y, z, id
                for _, d in ipairs(world.defs) do
                    if d.id == id then
                        if d.pointError then error("point fault") end
                        if d.unknown then return nil end
                        if d.inside then
                            if d.boolean then return true end
                            return 1
                        end
                        return 0
                    end
                end
                return 0
            end
            if callableProxy then
                -- SE can expose an Osiris symbol as a callable non-function value.
                Osi.PositionIsInTrigger = setmetatable({}, {
                    __call = function (_, x, y, z, id) return pointImpl(x, y, z, id) end,
                })
            else
                Osi.PositionIsInTrigger = pointImpl
            end
        end
        function addCrimeTrigger(id, region, inside, opts)
            opts = opts or {}
            local handle = {
                id = id,
                guidError = opts.guidError or false,
                Uuid = { EntityUuid = opts.fallback or "" },
                ServerCrimeRegionTrigger = { Region = region },
            }
            local defId = id
            if opts.guidError and opts.fallback then defId = opts.fallback end
            if opts.unresolved then
                handle = { ServerCrimeRegionTrigger = { Region = region } }
            end
            if opts.area then
                handle.TriggerArea = { marker = opts.area }
            end
            if opts.areaError then
                handle.TriggerArea = setmetatable({}, {
                    __index = function () error("area fault") end,
                })
            end
            world.handles[#world.handles + 1] = handle
            world.defs[#world.defs + 1] = {
                id = defId, inside = inside or false,
                pointError = opts.pointError or false,
                unknown = opts.unknown or false,
                boolean = opts.boolean or false,
            }
        end
    """)
    fn = LOAD(src, "@" + path)
    assert fn is not None, "load() returned nil - syntax error in " + path
    fn()


def g():
    return LUA.globals()


def logs():
    return [str(g().rec.logs[i]) for i in range(1, len(g().rec.logs) + 1)]


def joined_logs():
    return "\n".join(logs())


def command(*args):
    g().rec.commands["chaos_crimeprobe"]("chaos_crimeprobe", *args)


def add_trigger(id, region, inside, **opts):
    g().addCrimeTrigger(id, region, inside, LUA.table_from(opts))


def setup(crime=None, enum_error=False, callable_proxy=False):
    load_module(target_path)
    g().setupCrimeProbe(crime, enum_error, callable_proxy)


def main():
    global target_path
    target_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TARGET

    print("== host inside one crime trigger ==")
    setup("WLD_Main_A_GOB")
    add_trigger("gob-id", "GOB", True)
    add_trigger("hav-id", "HAV", False)
    add_trigger("empty-id", "", False)
    command()
    text = joined_logs()
    check("command is registered", g().rec.commands["chaos_crimeprobe"] is not None)
    check("enumerates the crime component", LUA.eval("world.componentName") ==
          "ServerCrimeRegionTrigger", LUA.eval("world.componentName"))
    check("reports one hit and no errors", "triggers=3 skipped=0 hits=1 errors=0" in text, text)
    check("names the matching trigger", "INSIDE gob-id" in text, text)
    check("host crime read is retained", "hostCrime=WLD_Main_A_GOB" in text, text)
    check("read-only: no deletion/aggro", len(g().world.deleted) == 0 and
          len(g().world.aggro) == 0)

    print("\n== host outside every trigger ==")
    setup(None)
    add_trigger("gob-id", "GOB", False)
    command()
    text = joined_logs()
    check("outside is reported only with clean reads", "hits=0 errors=0" in text and
          "OUTSIDE all crime triggers" in text, text)
    check("nil host crime is displayed", "hostCrime=(nil)" in text, text)

    print("\n== empty-region trigger still participates ==")
    setup("WLD_Main_A_d8a5e451-0000-0000-0000-000000000000")
    add_trigger("empty-id", "", True, boolean=True)
    command()
    text = joined_logs()
    check("boolean true is a hit", "hits=1 errors=0" in text, text)
    check("empty region is visible rather than dropped", "<empty>" in text, text)

    print("\n== explicit point uses exact coordinates ==")
    setup(None)
    add_trigger("gob-id", "GOB", True)
    command(-74, 11, 427)
    text = joined_logs()
    check("point mode is labelled", "crimeprobe: point pos=(-74.0, 11.0, 427.0)" in text, text)
    check("Osiris receives the exact point", LUA.eval("world.lastX") == -74 and
          LUA.eval("world.lastY") == 11 and LUA.eval("world.lastZ") == 427)
    check("explicit point can hit while host is elsewhere", "INSIDE gob-id" in text, text)

    print("\n== console string/comma coordinates and callable Osi proxy ==")
    setup(None)
    add_trigger("gob-id", "GOB", True)
    command("-74, 11, 427")
    text = joined_logs()
    check("comma-form point is parsed", "crimeprobe: point pos=(-74.0, 11.0, 427.0)" in text,
          text)
    check("comma-form point reaches Osiris", LUA.eval("world.lastX") == -74 and
          LUA.eval("world.lastZ") == 427 and "INSIDE gob-id" in text, text)

    setup(None, callable_proxy=True)
    add_trigger("gob-id", "GOB", True)
    command()
    text = joined_logs()
    check("callable non-function Osi symbol is invoked", "hits=1 errors=0" in text and
          "INSIDE gob-id" in text, text)
    check("callable proxy received the host point", LUA.eval("world.pointCalls") == 1 and
          LUA.eval("world.lastX") == 10 and LUA.eval("world.lastZ") == 20, text)

    print("\n== enumeration failure is explicit and makes no point calls ==")
    setup("", True)
    command()
    text = joined_logs()
    check("enumeration error is reported", "trigger enumeration unavailable" in text, text)
    check("no point calls after enumeration failure", LUA.eval("world.pointCalls") == 0)

    print("\n== GUID fallback and unresolved handles ==")
    setup("")
    add_trigger("guid-error", "GOB", False, guidError=True, fallback="fallback-id")
    add_trigger("unresolved", "HAV", False, unresolved=True)
    command()
    text = joined_logs()
    check("fallback GUID is usable", "triggers=1 skipped=1" in text, text)
    check("fallback id reaches PositionIsInTrigger", LUA.eval("world.lastId") == "fallback-id",
          LUA.eval("world.lastId"))

    print("\n== point errors and malformed answers are unconfirmed ==")
    setup("")
    add_trigger("bad-point", "GOB", True, pointError=True)
    add_trigger("unknown", "HAV", False, unknown=True)
    add_trigger("good", "DEN", False)
    command()
    text = joined_logs()
    check("two bad reads are counted", "hits=0 errors=2" in text, text)
    check("no false outside claim", "NO CONFIRMED HIT - point reads unconfirmed" in text and
          "OUTSIDE all crime triggers" not in text, text)

    print("\n== total call failure and empty trigger list are unconfirmed ==")
    setup("")
    add_trigger("bad-point", "GOB", True, pointError=True)
    command()
    text = joined_logs()
    check("actual Osiris call error is retained", "PositionIsInTrigger call failed" in text and
          "point fault" in text, text)
    check("total failure never claims outside", "OUTSIDE all crime triggers" not in text, text)

    setup("")
    command()
    check("empty trigger list is not proof of safety",
          "no crime triggers enumerated" in joined_logs(), joined_logs())

    print("\n== read-only TriggerArea geometry dump ==")
    setup("")
    add_trigger("area-id", "GOB", True, area="box")
    command()
    text = joined_logs()
    check("live area component is dumped", "crimeprobe: area area-id AREA_DUMP:box" in text, text)
    check("area dump does not mutate spawning", len(g().world.deleted) == 0 and
          len(g().world.aggro) == 0)

    print("\n== SE TriggerArea absent guard uses type(), never == nil ==")
    source = open(target_path, encoding="utf-8").read()
    check("TriggerArea absent guard cannot invoke the SE __eq landmine",
          'if type(area) == "nil" then return "TriggerArea absent" end' in source and
          'if area == nil then return "TriggerArea absent" end' not in source)

    setup("")
    add_trigger("plain-id", "GOB", False)
    command()
    check("missing area component is explicit", "crimeprobe: area plain-id TriggerArea absent" in
          joined_logs(), joined_logs())

    setup("")
    add_trigger("area-id", "GOB", True, areaError=True)
    command()
    text = joined_logs()
    check("area dump failure is contained", "TriggerArea dump failed:" in text and
          "area fault" in text and "hits=1 errors=0" in text, text)

    print("\n== partial coordinates are refused ==")
    setup("")
    command(1, 2)
    check("usage is printed", "usage - !chaos_crimeprobe [x y z]" in joined_logs(), joined_logs())
    check("no trigger enumeration on usage error", LUA.eval("world.componentName") == "")

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
