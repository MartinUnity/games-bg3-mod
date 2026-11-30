"""Offline check of the v3.61 ledger STORAGE BACKENDS (Common.lua).

Why: the owner's 2026-11-30 (v3.60) load logged
    vars: UNAVAILABLE | gear 0 | ... | groups 0 entry(ies)
    wild: adopt SKIPPED - group ledger unavailable (vars = ...Common.lua:453: attempt to call a nil value)
i.e. `Ext.Vars.GetModVariables` is unusable in that runtime even though two other mods on the
same install use it. The ledgers therefore have two backends: the mod variable (preferred) and a
USER variable on the host character (fallback), chosen once per session by a write/read round
trip. This drives all three outcomes with stubbed Ext/Osi.

Usage: /tmp/luachk/bin/python tools/sim_storage_backend.py
"""
import sys
import lupa

TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
          "ScriptExtender/Lua/Server/Common.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, modvars = {}, hostvars = {}, useMod = true, useHost = true,
        hostVarsThrowsWrite = false, modLoaded = true, hostCharCallable = true,
        players = { "player-from-db" } }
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
Ext.Timer.WaitFor = function () end
Ext.Events = proxy()
Ext.Events.SessionLoaded = proxy()
Ext.Events.SessionLoaded.Subscribe = function () end
Ext.RegisterConsoleCommand = function () end
Ext.Osiris = proxy()
Ext.Osiris.RegisterListener = function () end
Ext.Mod = proxy()
Ext.Mod.IsModLoaded = function (uuid) return rec.modLoaded end
Ext.Vars = proxy()
Ext.Vars.GetModVariables = function (uuid)
    if not rec.useMod then return nil end
    return rec.modvars
end

-- the host character, with the ledger blob in a USER variable. When
-- rec.hostVarsThrowsWrite is set the __newindex metamethod throws, which is how a broken
-- variable manager would look from Lua.
hostStore = setmetatable({}, {
    __index = function (t, k) return rawget(t, k) end,
    __newindex = function (t, k, v)
        if rec.hostVarsThrowsWrite then error("variable manager is not available") end
        rawset(t, k, v)
    end,
})

-- clearing must bypass __newindex (which throws in scenario D)
clearHost = function (k) rawset(hostStore, k, nil) end

Ext.Entity = proxy()
Ext.Entity.Get = function (guid)
    if not rec.useHost then return nil end
    if guid ~= "host-guid" and guid ~= "player-from-db" then return nil end
    return { Vars = hostStore }
end

Osi = proxy()
-- the owner's log: "GetHostCharacter threw: attempt to call a nil value" - Osiris calls are not
-- always available (restricted context), so the fallback anchor can also be DB_Players
Osi.GetHostCharacter = function ()
    if not rec.hostCharCallable then return nil end
    return "host-guid"
end
Osi.DB_Players = { Get = function () return { rec.players } end }
Osi.GetPosition = function () return nil end
Osi.IsDead = function () return 0 end
Osi.IsDestroyed = function () return 0 end
Osi.IsInInventory = function () return 0 end
Osi.RequestDelete = function () end

log = function (...) end
"""

LOAD = LUA.eval("function (src) return load(src, '@Common.lua') end")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def boot():
    """One 'session': fresh chunk (fresh backend state), fresh log file."""
    g = LUA.globals()
    g.rec.files["ChaosReinforcements.log"] = ""
    src = open(TARGET, encoding="utf-8").read()
    fn = LOAD(src)
    assert fn is not None, "Common.lua does not parse"
    fn()


def logtext():
    v = LUA.globals().rec.files["ChaosReinforcements.log"]
    return "" if v is None else str(v)


def g():
    return LUA.globals()


def main():
    LUA.execute(PRELUDE)
    src = open(TARGET, encoding="utf-8").read()
    check("Common.lua parses", LOAD(src) is not None)

    print("\n== A. mod variables work (the happy path) ==")
    boot()
    check("backend resolves to modvar", str(g().LedgerBackend()) == "modvar", g().LedgerBackend())
    # v3.62: decided at MODULE LOAD, so the first log lines say it (no report needed)
    check("decision is logged at module load, not 5 s later",
          "backend = modvar" in logtext(), logtext())
    g().RememberGear("mob-1", LUA.eval("{ 'item-a', 'item-b' }"))
    stored = g().rec.modvars["ChaosLeakedGear"]
    check("gear ledger written to the mod variable",
          [str(stored[i]) for i in range(1, len(stored) + 1)] ==
          ["item-a|mob-1", "item-b|mob-1"], stored)
    check("nothing written to the host character",
          g().hostStore["ChaosUL_Gear"] is None, g().hostStore["ChaosUL_Gear"])
    counts = list(g().ReportLedgerSizes())
    check("size report counts 2 gear entries", counts[0] == 2, counts)
    check("size report names the backend",
          "backend modvar" in logtext(), logtext())

    print("\n== B. mod variables dead -> host-character user variable ==")
    g().rec.useMod = False
    LUA.execute("for k in pairs(rec.modvars) do rec.modvars[k] = nil end")
    g().clearHost("ChaosUL_Gear")
    boot()
    check("backend falls back to the host entity", str(g().LedgerBackend()) == "host",
          g().LedgerBackend())
    check("log says why", "backend = host-entity user var" in logtext(), logtext())
    g().RememberGear("mob-9", LUA.eval("{ 'item-x' }"))
    blob = g().hostStore["ChaosUL_Gear"]
    check("gear ledger lands as one entry in its own user variable",
          blob is not None and [str(blob[i]) for i in range(1, len(blob) + 1)] == ["item-x|mob-9"],
          blob)
    counts = list(g().ReportLedgerSizes())
    check("size report reads the blob back", counts[0] == 1, counts)
    # the same save/reload cycle: a fresh chunk must see the blob the previous session wrote
    boot()
    counts = list(g().ReportLedgerSizes())
    check("next session still sees the gear entry", counts[0] == 1, counts)
    g().ReportStorePersistence()
    check("persistence marker from the previous session is reported",
          "previous-session probe marker: probe 1000" in logtext(), logtext())

    print("\n== C. no storage at all: must never throw ==")
    g().rec.useMod = False
    g().rec.useHost = False
    boot()
    check("no backend is claimed", g().LedgerBackend() is None, g().LedgerBackend())
    check("ledger read returns nothing", g().LedgerRead("ChaosGroups")[0] is None,
          g().LedgerRead("ChaosGroups"))
    check("write is a silent no-op (returns 0)", int(g().LedgerWrite("ChaosGroups",
          LUA.eval("{ '1|1|1|1 2 3|a' }"))) == 0)
    counts = list(g().ReportLedgerSizes())
    check("size report degrades to zeros", counts == [0, 0, 0, 0], counts)
    check("log says the store is not reachable yet",
          "host-entity store not reachable -" in logtext(), logtext())

    print("\n== D. host store exists but cannot be written ==")
    g().rec.useHost = True
    g().rec.hostVarsThrowsWrite = True
    # __newindex only fires for a MISSING key, so clear every name the probe may touch
    for k in ("ChaosUL_Gear", "ChaosUL_Names", "ChaosUL_Probes", "ChaosUL_Groups", "ChaosUL_Probe"):
        g().clearHost(k)
    boot()
    check("backend is a hard false, not a maybe", g().LedgerBackend() is False, g().LedgerBackend())
    check("says the ledgers will not survive the save",
          "NO WORKING STORAGE" in logtext(), logtext())
    check("reads stay empty instead of throwing", g().LedgerRead("ChaosGroups")[0] is None,
          g().LedgerRead("ChaosGroups"))

    print("\n== E. SE does not know the module -> mod vars are skipped, host store answers ==")
    g().rec.modLoaded = False
    g().rec.useMod = True          # the API exists, SE still refuses it
    g().rec.useHost = True
    g().rec.hostCharCallable = True
    g().rec.hostVarsThrowsWrite = False
    g().clearHost("ChaosUL_Gear")
    boot()
    text = logtext()
    check("the refusal is named, not guessed",
          "SE does not know this module (IsModLoaded = false)" in text, text)
    check("GetModVariables is not even called (no console noise)",
          "GetModVariables ->" not in text, text)
    check("the host store is used instead", str(g().LedgerBackend()) == "host", g().LedgerBackend())
    g().rec.modLoaded = True

    print("\n== F. Osi.GetHostCharacter unavailable -> DB_Players anchors the store ==")
    g().rec.useMod = False
    g().rec.hostCharCallable = False
    g().clearHost("ChaosUL_Gear")
    boot()
    check("the DB_Players route is used and named",
          "via DB_Players[1]" in logtext(), logtext())
    g().RememberGear("mob-db", LUA.eval("{ 'item-db' }"))
    blob = g().hostStore["ChaosUL_Gear"]
    check("the ledger still lands in the host user var",
          blob is not None and [str(blob[i]) for i in range(1, len(blob) + 1)] == ["item-db|mob-db"],
          blob)

    print("\n== G. a throwing probe is reported with its traceback, then parked ==")
    g().rec.hostCharCallable = True
    LUA.execute("""Ext.Entity.Get = function () error('native fault in Ext.Entity.Get') end""")
    boot()
    text = logtext()
    check("the native fault is named in the reason line, not swallowed",
          "host-entity store not reachable - Ext.Entity.Get threw" in text, text)
    check("the traceback names the failing frame",
          "native fault in Ext.Entity.Get" in text, text)
    for _ in range(3):
        g().LedgerBackend()
    check("after 3 tries the decision is parked as 'nothing works'",
          g().LedgerBackend() is False, g().LedgerBackend())

    print("\n== H. REGRESSION: an SE-style object whose __eq throws must not break the probe ==")
    LUA.execute("""
        -- SE gives its Lua objects a metatable whose __eq faults, so `vars == nil` raises
        -- "attempt to call a nil value". The store must survive exactly that.
        voteq = setmetatable({ store = {} }, {
            __index = function (t, k) return rawget(t, "store")[k] end,
            __newindex = function (t, k, v) rawget(t, "store")[k] = v end,
            __eq = function () error("attempt to call a nil value") end,
        })
        rec.modLoaded = true
        Ext.Vars.GetModVariables = function () return voteq end
    """)
    g().rec.useMod = True
    boot()
    text = logtext()
    check("the probe survives an SE object with a faulting __eq",
          "backend probe THREW" not in text, text)
    check("GetModVariables is reported as ok", "GetModVariables -> ok (" in text, text)
    check("the mod variable is used", str(g().LedgerBackend()) == "modvar", g().LedgerBackend())
    g().RememberGear("mob-eq", LUA.eval("{ 'item-eq' }"))
    vs = g().voteq.store["ChaosLeakedGear"]
    check("and it round-trips through the faulting object",
          [str(vs[i]) for i in range(1, len(vs) + 1)] == ["item-eq|mob-eq"], vs)

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
