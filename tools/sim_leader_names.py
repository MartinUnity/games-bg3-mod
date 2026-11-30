"""Offline check of the leader-name ledger + load-time restore (Common.lua, v3.57).

Why: `Osi.SetStoryDisplayName` writes into the SESSION's TranslatedStringRepository, so a
leader saved with its rolled villain name comes back as "Unknown" (or its class name once the
v3.56 template DisplayName exists). The name cannot be baked into a template (it is rolled per
spawn), so `RememberLeaderName` stores `guid|name` in a savegame-persistent mod variable and
`RestoreLeaderNames` re-applies it on load. This drives that logic with stubbed Ext/Osi -
the interesting failure modes are a stale guid, an entity query that errors and a rename that
throws, none of which may drop a still-valid name.

Usage: /tmp/luachk/bin/python tools/sim_leader_names.py
"""
import sys
import lupa

TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
          "ScriptExtender/Lua/Server/Common.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { logs = {}, renamed = {}, vars = {}, entityErrors = {}, renameErrors = {} }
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
Ext.IO.SaveFile = function () return true end
Ext.IO.LoadFile = function () end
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

-- present = { guid = true } for actors that exist; everything else is gone
present = {}
Ext.Entity = proxy()
Ext.Entity.Get = function (guid)
    if rec.entityErrors[guid] then error("entity query fault") end
    if present[guid] then return {} end
    return nil
end

Osi = proxy()
Osi.SetStoryDisplayName = function (guid, name)
    if rec.renameErrors[guid] then error("rename fault") end
    rec.renamed[#rec.renamed + 1] = tostring(guid) .. "=" .. tostring(name)
    return nil   -- Osiris CALLs return nil even on success
end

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


def vals(t):
    return [t[i] for i in range(1, len(t) + 1)]


def reset(present_guids=(), entity_errors=(), rename_errors=()):
    g = LUA.globals()
    CLEAR(g.rec.renamed)
    CLEAR(g.rec.vars)
    CLEAR(g.present)
    CLEAR(g.rec.entityErrors)
    CLEAR(g.rec.renameErrors)
    for guid in present_guids:
        g.present[guid] = True
    for guid in entity_errors:
        g.rec.entityErrors[guid] = True
    for guid in rename_errors:
        g.rec.renameErrors[guid] = True


def ledger(var="ChaosLeaderNames"):
    """Entries as a list. v3.66: storage is a TABLE (array of strings) - a joined string past
    ~254 chars hits SE's FixedString limit; a legacy string value still reads."""
    return entries(LUA.globals().rec.vars[var])


def entries(v):
    """Decode a stored ledger value: a Lua list-table (v3.66) or a legacy joined string."""
    if v is None:
        return None
    if isinstance(v, str):
        return [line for line in v.split("\n") if line] or None
    return [str(v[i]) for i in range(1, len(v) + 1)] or None


def raw_ledger(var="ChaosLeaderNames"):
    return LUA.globals().rec.vars[var]


def set_ledger(entries, var="ChaosLeaderNames"):
    LUA.globals().rec.vars[var] = "\n".join(entries)


def remember(guid, name):
    LUA.globals().RememberLeaderName(guid, name)


def restore():
    LUA.globals().RestoreLeaderNames()


def renamed():
    return vals(LUA.globals().rec.renamed)


def main():
    src = open(TARGET, encoding="utf-8").read()
    LUA.execute(PRELUDE)
    fn = LOAD(src, "@Common.lua")
    assert fn is not None, "Common.lua does not parse"
    fn()
    check("Common.lua loads under the stubs", True)

    print("\n== RememberLeaderName ==")
    reset()
    remember("leader-1", "Vex the Devil-Debt Collector")
    remember("leader-2", "BOSS Vorhax the Skull-Taker")
    check("records guid|name pairs",
          ledger() == ["leader-1|Vex the Devil-Debt Collector",
                       "leader-2|BOSS Vorhax the Skull-Taker"], ledger())
    remember("leader-1", "Vex the Unmourned")
    check("re-rename replaces instead of duplicating",
          ledger() == ["leader-2|BOSS Vorhax the Skull-Taker",
                       "leader-1|Vex the Unmourned"], ledger())
    remember("", "Nameless")
    remember("leader-3", "")
    remember(None, "Nothing")
    check("empty guid / empty name ignored", len(ledger()) == 2, ledger())

    print("\n== cap ==")
    reset()
    for i in range(450):
        remember("leader-%d" % i, "Name %d" % i)
    entries = ledger()
    check("capped at the ledger limit", len(entries) == 400, len(entries))
    check("oldest dropped first", entries[0] != "leader-0|Name 0", entries[0])
    check("newest kept", entries[-1] == "leader-449|Name 449", entries[-1])

    print("\n== RestoreLeaderNames ==")
    reset(present_guids=("leader-alive", "leader-dead"))
    set_ledger([
        "leader-alive|Vex the Devil-Debt Collector",
        "leader-dead|BOSS Grimjaw the Worm-King",
        "leader-gone|Zarvok the Unburied",
        "malformed-entry",
    ])
    restore()
    names = renamed()
    check("re-applies the name of a surviving leader",
          "leader-alive=Vex the Devil-Debt Collector" in names, names)
    check("re-applies the name of a corpse (entity still exists)",
          "leader-dead=BOSS Grimjaw the Worm-King" in names, names)
    check("does not touch a guid that no longer exists",
          all(not n.startswith("leader-gone=") for n in names), names)
    check("keeps the entries it restored",
          "leader-alive|Vex the Devil-Debt Collector" in (ledger() or []), ledger())
    check("forgets the vanished leader", all("leader-gone" not in e for e in (ledger() or [])),
          ledger())
    check("drops malformed entries", all("malformed" not in e for e in (ledger() or [])),
          ledger())

    print("\n== never guess on a failed query ==")
    reset(present_guids=("leader-fault",), entity_errors=("leader-fault",))
    set_ledger(["leader-fault|Uzzak the Flayer"])
    restore()
    check("entity query error -> no rename", renamed() == [], renamed())
    check("entity query error -> entry kept", ledger() == ["leader-fault|Uzzak the Flayer"],
          ledger())

    reset(present_guids=("leader-throws",), rename_errors=("leader-throws",))
    set_ledger(["leader-throws|Krevv the Gravewalker"])
    restore()
    check("rename that throws does not lose the name",
          ledger() == ["leader-throws|Krevv the Gravewalker"], ledger())

    print("\n== empty ledger / second load ==")
    reset()
    restore()
    check("empty ledger does not throw or rename", renamed() == [], renamed())
    reset(present_guids=("leader-alive",))
    set_ledger(["leader-alive|Vex the Devil-Debt Collector"])
    restore()
    restore()
    check("re-running on the next load re-applies (session loca handles are fresh each time)",
          len(renamed()) == 2, renamed())

    print("\n== string storage (v3.58) ==")
    reset()
    remember("leader-1", "Vex the Devil-Debt Collector")
    rl = raw_ledger()
    check("ledger stored as a TABLE of entries (FixedString limit, v3.66)",
          not isinstance(rl, str) and len(rl) == 1, rl)
    check("one line per leader", ledger() == ["leader-1|Vex the Devil-Debt Collector"],
          ledger())
    check("names with '|' in the text survive the split",
          (remember("leader-9", "Odd|Name"), (ledger() or [])[-1] == "leader-9|Odd|Name")[1],
          ledger())

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
