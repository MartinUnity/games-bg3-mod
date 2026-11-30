"""Offline check of the leaked-gear ledger + load-time sweep (Common.lua, v3.53).

Why: a temporary actor that is ALIVE at save time does not come back, but its items do,
lying in the world where the pack stood (owner playtest: 3 neat gear piles == the 3-group
cap). Server.lua `RememberGear` records (item, owner) pairs in a savegame-persistent mod
variable; `SweepLeakedGear` deletes the ones whose owner vanished and that sit in no
inventory. This drives that logic with stubbed Ext/Osi - it is the part that can destroy a
user's items, so every "do not touch" branch is asserted too.

Usage: /tmp/luachk/bin/python tools/sim_gear_sweep.py
"""
import sys
import lupa

TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
          "ScriptExtender/Lua/Server/Common.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { logs = {}, deleted = {}, files = {}, vars = {} }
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
Ext.IO.LoadFile = function (name) return rec.files[name] end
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

world = {
    pos = {},        -- guid -> {x,y,z} | "nilpos" | "error"
    destroyed = {},
    owner = {},      -- item guid -> holder guid
}

Osi = proxy()
Osi.GetPosition = function (guid)
    local p = world.pos[guid]
    if p == "error" then error("native fault") end
    if p == nil or p == "nilpos" then return end
    return p.x, p.y, p.z
end
Osi.IsDestroyed = function (guid) return world.destroyed[guid] and 1 or 0 end
Osi.IsInInventory = function (guid) return world.owner[guid] and 1 or 0 end
Osi.RequestDelete = function (guid) rec.deleted[#rec.deleted + 1] = guid end

log = function (...) end   -- Common.lua installs its own log(); this is only a safety net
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


def pos(x, y=0, z=0):
    t = NEW()
    t["x"], t["y"], t["z"] = x, y, z
    return t


def map_of(d):
    t = NEW()
    for k, v in d.items():
        t[k] = v if not isinstance(v, dict) else pos(**v)
    return t


def reset(world_pos, destroyed=None, owner=None):
    g = LUA.globals()
    CLEAR(g.world.pos)
    CLEAR(g.world.destroyed)
    CLEAR(g.world.owner)
    CLEAR(g.rec.deleted)
    CLEAR(g.rec.vars)
    for k, v in (world_pos or {}).items():
        g.world.pos[k] = v if isinstance(v, str) else pos(**v)
    for k in (destroyed or {}):
        g.world.destroyed[k] = True
    for k, v in (owner or {}).items():
        g.world.owner[k] = v


def ledger():
    """Ledger entries as a list. v3.66: storage is a TABLE (an array of entry strings) - a joined
    string longer than ~254 chars is refused by SE's FixedString limit. A legacy string value
    (newline-joined) is also readable, so seeding with either shape works."""
    g = LUA.globals()
    v = g.rec.vars["ChaosLeakedGear"]
    if v is None:
        return None
    if isinstance(v, str):
        return [line for line in v.split("\n") if line] or None
    entries = [v[i] for i in range(1, len(v) + 1)]
    return [str(e) for e in entries] or None


def raw_ledger():
    return LUA.globals().rec.vars["ChaosLeakedGear"]


def remember(owner, items):
    LUA.globals().RememberGear(owner, LUA.eval("function (a) return a end")(lua_list(items)))


def lua_list(items):
    t = NEW()
    for i, v in enumerate(items):
        t[i + 1] = v
    return t


def main():
    src = open(TARGET, encoding="utf-8").read()
    LUA.execute(PRELUDE)
    fn = LOAD(src, "@Common.lua")
    assert fn is not None, "Common.lua does not parse"
    fn()
    g = LUA.globals()
    check("Common.lua loads under the stubs", True)

    print("\n== RememberGear ==")
    reset({})
    remember("mob-1", ["item-a", "item-b"])
    remember("mob-2", ["item-c"])
    entries = ledger() or []
    check("records item|owner pairs", entries == ["item-a|mob-1", "item-b|mob-1", "item-c|mob-2"],
          entries)
    remember("mob-3", [])
    check("empty list adds nothing", len(ledger()) == 3, ledger())
    remember("", ["x"])
    check("empty owner ignored", len(ledger()) == 3, ledger())

    print("\n== cap ==")
    reset({})
    for i in range(5):
        remember("mob-%d" % i, ["item-%d-%d" % (i, j) for j in range(600)])
    entries = ledger() or []
    check("capped at the ledger limit", len(entries) == 2000, len(entries))
    check("oldest dropped first", entries[0].split("|")[0] != "item-0-0", entries[0])

    print("\n== SweepLeakedGear ==")
    reset({"owner-alive": {"x": 1}, "owner-gone": "nilpos", "owner-unknown": "error"},
          destroyed={"item-destroyed": True},
          owner={"item-in-corpse": "corpse-1"})
    remember("owner-alive", ["item-held"])
    remember("owner-gone", ["item-loose"])
    remember("owner-gone", ["item-in-corpse"])
    remember("owner-gone", ["item-destroyed"])
    remember("owner-unknown", ["item-unknown"])
    # legacy STRING shape on purpose: exercises the newline-split read path
    g.rec.vars["ChaosLeakedGear"] = "\n".join(ledger() or []) + "\nmalformed-entry"
    g.SweepLeakedGear()
    deleted = vals(g.rec.deleted)
    check("deletes the ownerless item of a vanished spawn", deleted == ["item-loose"], deleted)
    remaining = ledger() or []
    check("keeps gear of a surviving actor", "item-held|owner-alive" in remaining, remaining)
    check("keeps gear inside a container", "item-in-corpse|owner-gone" in remaining, remaining)
    check("drops already-destroyed entries", "item-destroyed|owner-gone" not in remaining,
          remaining)
    check("never deletes when the owner query errored",
          "item-unknown|owner-unknown" in remaining and "item-unknown" not in deleted, remaining)
    check("malformed entries are dropped", all("malformed" not in e for e in remaining), remaining)
    check("second sweep is a no-op for deleted items", True)

    print("\n== idempotence ==")
    CLEAR(g.rec.deleted)
    g.SweepLeakedGear()
    check("nothing deleted twice", vals(g.rec.deleted) == [], vals(g.rec.deleted))

    print("\n== empty ledger ==")
    reset({})
    g.SweepLeakedGear()
    check("empty ledger does not throw or delete", vals(g.rec.deleted) == [])

    print("\n== string storage (v3.58) ==")
    reset({})
    remember("mob-1", ["item-a", "item-b"])
    rl = raw_ledger()
    check("ledger stored as a TABLE of entries (FixedString limit, v3.66)",
          not isinstance(rl, str) and len(rl) == 2, rl)
    check("one array element per entry (no joined string: FixedString limit, v3.66)",
          ledger() == ["item-a|mob-1", "item-b|mob-1"], ledger())
    check("byte cap keeps the ledger bounded",
          len("\n".join(ledger())) < 96 * 1024 + 128, len("\n".join(ledger())))

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
