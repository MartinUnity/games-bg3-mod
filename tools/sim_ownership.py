"""Offline check of the ownership channels (Common.lua isOurs / isCharacterGuid).

Why (obs #014, owner log 2026-12-11): a rolled honour wave was cancelled at delivery with
`fight vs our own patrol - no reinforcements` in a fight that was 100% vanilla - a Duergar squad
plus a drow Absolute Guard in the Underdark. The patrol guard tested
`e.fac == WILD_EVIL_FACTION`, but that faction is vanilla's GENERIC evil-NPC faction
(`SetFaction(_Druid, (FACTION)Evil_NPC_64321d50-…)` at Gustav/.../Act1_DEN_DruidAttack.txt:2072,
and whole encounters are baked into it), so the very first enemy matched and both the opening wave
and the escalation wave were cancelled. Same fight, second bug: the roster also carried the stolen
goods the brawl started over (potions, torches, bombs, mushroom piles, toxic walls, decoder
fireflies) - 19 "enemies" of which ~9 were mobs, each getting a CHAOS_HONOUR_BOOST.

Ownership is therefore registry/tag only (both persist), and the roster is filtered to characters.
This drives the real Common.lua, plus a source-level guard that the faction clause stays out.
OBS037: the IsTagged/SetTag mocks model engine-known names (unknown name -> nil / refused), so
reverting CHAOS_TAG to an un-minted name fails the tag-channel checks below.

Usage: /tmp/luachk/bin/python tools/sim_ownership.py
"""
import os
import re
import sys
import lupa

LUA_DIR = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua")
COMMON = os.path.join(LUA_DIR, "Server/Common.lua")
CHAOS = os.path.join(LUA_DIR, "Server/Chaos.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, timers = {}, events = { all = {} }, osiris = {}, modvars = {},
        deleted = {}, commands = {}, tagged = {}, chars = {} }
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
Ext.Vars.RegisterModVariable = function () end
Ext.Entity = proxy()
Ext.Entity.Get = function () return nil end
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end

Osi = proxy()
Osi.GetHostCharacter = function () return "host-guid" end
Osi.GetPosition = function () return nil end
Osi.IsDestroyed = function () return 0 end
Osi.IsInInventory = function () return 0 end
Osi.RequestDelete = function (guid) rec.deleted[#rec.deleted + 1] = guid end
-- OBS036 semantics: UNKNOWN tag names answer nil (not 0) and SetTag silently refuses them.
-- The known set is the FROZEN minted full form plus engine-proven vanilla names — NOT the
-- live CHAOS_TAG global — so reverting CHAOS_TAG to an un-minted name kills the tag channel
-- and fails sections B/B2 below (the guard that would have caught the bare-name bug).
local MINTED_FULL = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
local KNOWN_VANILLA = {
  ["GUARD_0b52f35e-fb1f-4865-bcd2-5d21ef7343cd"] = true,
  ["0b52f35e-fb1f-4865-bcd2-5d21ef7343cd"] = true,
  ["AVATAR_306b9b05-1057-4770-aa17-01af21acd650"] = true,
  ["306b9b05-1057-4770-aa17-01af21acd650"] = true,
}
local function tagKnown(tag) return tag == MINTED_FULL or KNOWN_VANILLA[tag] end
Osi.IsTagged = function (guid, tag)
  if not tagKnown(tag) then return nil end
  return rec.tagged[guid] and 1 or 0
end
Osi.SetTag = function (guid, tag)
  if not tagKnown(tag) then return nil end   -- engine refuses unknown names silently
  rec.tagged[guid] = tag return 1
end
-- CHARS slot: name -> 1/0, or "throw" to simulate the query being unavailable
Osi.IsCharacter = function (guid)
    local v = CHARS[guid]
    if v == "throw" then error("no such query") end
    if v == nil then return 0 end
    return v          -- 1 or 0 straight through (0 is TRUTHY in Lua: no `and/or` here)
end
CHARS = {}

function simTag(guid) rec.tagged[guid] = CHAOS_TAG end
function simChar(guid, v) CHARS[guid] = v end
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
    g.rec.modvars = LUA.eval("{}")
    g.rec.tagged = LUA.eval("{}")
    g.rec.commands = LUA.eval("{}")
    src = open(COMMON, encoding="utf-8").read()
    fn = LOAD(src)
    assert fn is not None, "Common.lua does not parse"
    fn()
    LUA.execute("CHARS = {}")


def g():
    return LUA.globals()


def logtext():
    v = g().rec.files["ChaosReinforcements.log"]
    return "" if v is None else str(v)


def ours(guid):
    """returns (bool, channel or None)"""
    r = LUA.eval("function (g) local a, b = isOurs(g) return { a, b } end")(guid)
    return bool(r[1]), (str(r[2]) if r[2] is not None else None)


def ischar(guid):
    return bool(LUA.eval("function (g) return isCharacterGuid(g) end")(guid))


def main():
    LUA.execute(PRELUDE)
    check("Common.lua parses", LOAD(open(COMMON, encoding="utf-8").read()) is not None)
    FULL_FORM = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
    common_src = open(COMMON, encoding="utf-8").read()
    check("CHAOS_TAG is the frozen minted full form (OBS037)",
          'CHAOS_TAG = "' + FULL_FORM + '"' in common_src)

    print("\n== A. obs #014: a vanilla 'Evil NPC' faction mob is NOT ours ==")
    boot()
    vanilla = "S_UND_DuergarLoyalNervous_000_2f718b5e-deb5-4224-9ee8-3b1e30acb439"
    check("untagged, unregistered vanilla mob -> not ours", ours(vanilla) == (False, None),
          ours(vanilla))
    check("the patrol guard never compares factions (source guard)",
          "fac == WILD_EVIL_FACTION" not in open(CHAOS, encoding="utf-8").read(),
          "Chaos.lua still identifies ownership by faction")
    check("the cancel says which channel matched (source guard)",
          'is ours by' in open(CHAOS, encoding="utf-8").read(),
          "the log line names no evidence")

    print("\n== B. the two real channels ==")
    boot()
    ours_ = ours
    simTag = g().simTag
    our_mob = "CHAOST_Fighter_Brute_550e8400-e29b-41d4-a716-446655440000"
    g().markSpawned(our_mob)
    check("registry hit", ours_(our_mob) == (True, "registry"), ours_(our_mob))
    check("the other guid shape matches too",
          ours_("550e8400-e29b-41d4-a716-446655440000") == (True, "registry"),
          ours_("550e8400-e29b-41d4-a716-446655440000"))
    orphan = "WildPack_770e8400-e29b-41d4-a716-446655440999"
    simTag(orphan)                      # tagged in a previous session, survives the save
    check("tag hit (orphan from an earlier save)", ours_(orphan) == (True, "tag"), ours_(orphan))
    check("a tag hit re-registers the guid", ours_(orphan) == (True, "registry"), ours_(orphan))

    print("\n== B2. OBS037: tagAsOurs writes the minted name; isOurs reads it ==")
    boot()
    pool_spawn = "Pool_Worg_880e8400-e29b-41d4-a716-446655440777"
    g().tagAsOurs(pool_spawn)      # what every production spawn path already calls
    check("tagAsOurs stores the minted full name on a pool-mode spawn",
          str(g().rec.tagged[pool_spawn]) == FULL_FORM, str(g().rec.tagged[pool_spawn]))
    check("isOurs sees the runtime-tagged pool spawn via the tag channel",
          ours(pool_spawn) == (True, "tag"), ours(pool_spawn))
    check("the tag hit re-registers the pool spawn",
          ours(pool_spawn) == (True, "registry"), ours(pool_spawn))

    print("\n== C. survivors are re-registered from the ledger at load ==")
    boot()
    g().rec.modvars["SpawnNames"] = LUA.eval(
        '{ ["Old_Guard_aaaaaaaa-1111-2222-3333-444455556666"] = "Gruff",'
        '  ["Old_Imp_bbbbbbbb-1111-2222-3333-444455556667"] = "Soot" }')
    g().RebuildSpawnRegistry()
    check("ledger guid recognised without a tag",
          ours("Old_Guard_aaaaaaaa-1111-2222-3333-444455556666") == (True, "registry"),
          ours("Old_Guard_aaaaaaaa-1111-2222-3333-444455556666"))
    check("the re-registration is reported", "spawn(s) re-registered" in logtext(), logtext())
    check("a stranger with a similar name is not ours",
          ours("Other_Guard_aaaaaaaa-1111-2222-3333-444455556667") == (False, None),
          ours("Other_Guard_aaaaaaaa-1111-2222-3333-444455556667"))

    print("\n== D. the roster is characters only (the stolen-goods brawl) ==")
    boot()
    simChar = g().simChar
    simChar("S_UND_DuergarLoyalNervous_000", 1)
    simChar("CONS_Potion_Healing_A_005", 0)
    simChar("GRN_Bomb_A_70ada2c8", 0)
    simChar("LTS_Underdark_Bubbly_Fireflies_B_012", "throw")   # query unavailable
    check("a mob passes", ischar("S_UND_DuergarLoyalNervous_000"), "")
    check("a potion is filtered out", not ischar("CONS_Potion_Healing_A_005"), "")
    check("a bomb is filtered out", not ischar("GRN_Bomb_A_70ada2c8"), "")
    check("an unanswered query keeps the actor (never drop a real mob)",
          ischar("LTS_Underdark_Bubbly_Fireflies_B_012"), "")
    check("and says once that the filter is inert", logtext().count("roster filter OFF") == 1,
          logtext())

    print("\n== E. the load pass wires the registry rebuild in ==")
    boot()
    g().rec.modvars["SpawnNames"] = LUA.eval(
        '{ ["Load_Guard_cccccccc-1111-2222-3333-444455556666"] = "Gruff" }')
    for i in range(1, len(g().rec.events.all) + 1):
        g().rec.events.all[i]()
    timers = g().rec.timers
    for i in range(1, len(timers) + 1):
        timers[i]["fn"]()
    check("RunLoadWork re-registers ledger spawns",
          "spawn(s) re-registered" in logtext(), logtext())
    check("and they are ours before any gear sweep matters",
          ours("Load_Guard_cccccccc-1111-2222-3333-444455556666") == (True, "registry"),
          ours("Load_Guard_cccccccc-1111-2222-3333-444455556666"))

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
