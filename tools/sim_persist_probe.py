"""Offline check of the persistence probe (`!chaos_persist`) and the ledger-size report
(Common.lua, v3.58).

Why: the 2026-11-30 load lost three mob packs whose template MapKeys had NOT changed, and the
mod log showed no `gear: swept` line, i.e. the persistent ledgers were empty. Prime suspect:
SE mod variables hold ONE primitive value, so the ledgers' Lua-table values never persisted.
`!chaos_persist spawn` records `guid|templateId` as a plain string and the next load reports
ALIVE/GONE per recorded actor - one save/load cycle settles both questions. This drives that
code path with stubbed Ext/Osi.

Usage: /tmp/luachk/bin/python tools/sim_persist_probe.py
"""
import sys
import lupa

TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
          "ScriptExtender/Lua/Server/Common.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { vars = {}, files = {}, commands = {}, created = {}, position = {} }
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
Ext.IO.LoadFile = function () return nil end
Ext.IO.GetCurrentDateTime = function () return "00:00:00" end
Ext.Timer = proxy()
Ext.Timer.MonotonicTime = function () return 0 end
Ext.Timer.WaitFor = function () end
Ext.Events = proxy()
Ext.Events.SessionLoaded = proxy()
Ext.Events.SessionLoaded.Subscribe = function () end
Ext.Vars = proxy()
Ext.Vars.GetModVariables = function (uuid)
    if uuid ~= ModuleUUID then return nil end
    return rec.vars
end
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end
Ext.Entity = proxy()
Ext.Entity.Get = function (guid)
    if not present[guid] then return nil end
    return { DisplayName = { Name = { Get = function () return "Human Hunter" end } } }
end

present = {}
dead = {}
host = "host-guid"

Osi = proxy()
Osi.GetHostCharacter = function () return host end
Osi.GetPosition = function (guid)
    local p = rec.position[guid]
    if p then return p[1], p[2], p[3] end
    return nil
end
Osi.IsDead = function (guid) return dead[guid] and 1 or 0 end
Osi.CreateAtObject = function (templateId, anchor, temporary, playSpawn, spawnName, arg)
    local guid = "mob-" .. tostring(#rec.created + 1)
    rec.created[#rec.created + 1] = { templateId, anchor, temporary, guid }
    return guid
end

-- minimal generated tables so teamEntry()/pickBuild() can resolve a real CHAOST id
CHAOS_TEAMS = { ranger = { [5] = { "CHAOST_ranger_L5_human_m" } } }
TEAM_SLOTS = { melee_dps = { { build = "ranger", w = 1 } } }
BUILD_MIN = { ranger = 1 }
BUILD_LABEL = { ranger = "Hunter" }
BUILD_WP = { ranger = "table" }
BUILD_PROFS = { ranger = "" }

log = function (...) end   -- Common.lua installs its own log(); safety net only
"""

NEW = LUA.eval("function () return {} end")
CLEAR = LUA.eval("function (t) for k in pairs(t) do t[k] = nil end end")
LOAD = LUA.eval("function (src, name) return load(src, name) end")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def reset():
    g = LUA.globals()
    CLEAR(g.rec.vars)
    CLEAR(g.rec.files)
    CLEAR(g.rec.created)
    CLEAR(g.rec.position)
    CLEAR(g.present)
    CLEAR(g.dead)


def var(name):
    return LUA.globals().rec.vars[name]


def set_var(name, value):
    LUA.globals().rec.vars[name] = value


def logtext():
    v = LUA.globals().rec.files["ChaosReinforcements.log"]
    return "" if v is None else str(v)


def run(cmd, arg=""):
    g = LUA.globals()
    fn = g.rec.commands[cmd]
    assert fn is not None, "console command %r not registered" % cmd
    fn(arg)


def main():
    src = open(TARGET, encoding="utf-8").read()
    LUA.execute(PRELUDE)
    fn = LOAD(src, "@Common.lua")
    assert fn is not None, "Common.lua does not parse"
    fn()
    check("Common.lua loads under the stubs", True)
    check("!chaos_persist is registered", "chaos_persist" in LUA.globals().rec.commands)

    print("\n== spawn records a string ledger entry ==")
    reset()
    run("chaos_persist", "spawn")
    created = LUA.globals().rec.created
    check("spawned exactly one temporary actor", len(created) == 1, created)
    info = created[1] if created else None
    # lupa maps the Lua array to 1-based keys: [1]=templateId [2]=anchor [3]=temporary [4]=guid
    check("actor is temporary (CreateAtObject arg 3 == 1)",
          info is not None and info[3] == 1, info)
    check("template is a CHAOST id", info is not None and str(info[1]).startswith("CHAOST_"), info)
    stored = var("ChaosProbeSpawns")
    check("ledger stored as a TABLE of entries (FixedString limit, v3.66)",
          stored is not None and not isinstance(stored, str) and len(stored) == 1, stored)
    check("entry is guid|templateId",
          info is not None and [str(stored[i]) for i in range(1, len(stored) + 1)] ==
          [str(info[4]) + "|" + str(info[1])], stored)

    print("\n== next load reports ALIVE/GONE ==")
    reset()
    set_var("ChaosProbeSpawns",
            "mob-alive|CHAOST_ranger_L5_human_m\nmob-corpse|CHAOST_ranger_L5_human_m\n"
            "mob-gone|CHAOST_ranger_L5_human_m")
    LUA.globals().present["mob-alive"] = True
    LUA.globals().present["mob-corpse"] = True
    LUA.globals().dead["mob-corpse"] = True
    LUA.globals().rec.position["mob-alive"] = LUA.eval("{ 12.5, 3.0, -44.25 }")
    LUA.globals().ReportProbeSpawns()
    text = logtext()
    check("reports the surviving actor ALIVE with its position",
          "probe: ALIVE CHAOST_ranger_L5_human_m mob-alive at 12.5 3.0 -44.3" in text
          or ("probe: ALIVE CHAOST_ranger_L5_human_m mob-alive at 12.5 3.0 -44.2" in text), text)
    check("reports the rendered name (validates the v3.56 static DisplayName)",
          "name: Human Hunter" in text, text)
    check("reports the vanished actor GONE", "probe: GONE CHAOST_ranger_L5_human_m mob-gone" in text,
          text)
    check("tells a corpse from a live actor (owner: corpses last 1-2 long rests)",
          "probe: DEAD (corpse) CHAOST_ranger_L5_human_m mob-corpse" in text, text)
    kept = var("ChaosProbeSpawns")
    check("keeps the surviving and corpse entries, drops the purged one",
          (kept is not None and [str(kept[i]) for i in range(1, len(kept) + 1)]) ==
          ["mob-alive|CHAOST_ranger_L5_human_m", "mob-corpse|CHAOST_ranger_L5_human_m"],
          var("ChaosProbeSpawns"))

    print("\n== ledger size report ==")
    reset()
    set_var("ChaosLeakedGear", "item-a|mob-1\nitem-b|mob-1")
    set_var("ChaosLeaderNames", "mob-2|Vex the Unmourned")
    counts = LUA.globals().ReportLedgerSizes()
    got = list(counts.values()) if hasattr(counts, "values") else list(counts)
    check("reports 2 gear / 1 name / 0 probe / 0 group entries", got == [2, 1, 0, 0], got)
    check("the load-time line is logged",
          "vars: OK | backend modvar | gear 2 | leader names 1 | probes 0 | groups 0 entry(ies)" in logtext(),
          logtext())

    print("\n== unavailable variable manager (the v3.59 silent no-op) ==")
    reset()
    saved = LUA.globals().Ext.Vars.GetModVariables
    LUA.execute("Ext.Vars.GetModVariables = function () return nil end")
    before = logtext()
    counts = LUA.globals().ReportLedgerSizes()
    got = list(counts.values()) if hasattr(counts, "values") else list(counts)
    text = logtext()
    check("no throw, all sizes zero", got == [0, 0, 0, 0], got)
    check("says the variables are UNAVAILABLE",
          "vars: UNAVAILABLE | backend modvar | gear 0" in text, text)
    check("names the cause when the manager goes away",
          "vars: GetModVariables -> nil" in text, text)
    LUA.execute("Ext.Vars.GetModVariables = function (uuid) return rec.vars end")

    print("\n== empty / clear ==")
    reset()
    LUA.globals().ReportProbeSpawns()
    LUA.globals().ReportLedgerSizes()
    # Common.lua re-flushes its whole line buffer on every log(), so compare the LAST line:
    # with an empty ledger the size report must be the final line, with no verdict after it.
    lines = [ln for ln in logtext().splitlines() if ln.strip()]
    check("no probe entries -> no verdict line logged last",
          bool(lines) and "vars: OK | backend modvar | gear 0 | leader names 0 | probes 0 | groups 0" in lines[-1],
          lines[-1] if lines else "<empty log>")
    set_var("ChaosProbeSpawns", "mob-x|CHAOST_ranger_L5_human_m")
    run("chaos_persist", "clear")
    cleared = var("ChaosProbeSpawns")
    check("clear empties the ledger",
          cleared is None or (not isinstance(cleared, str) and len(cleared) == 0), repr(cleared))

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
