#!/usr/bin/env python3
"""Offline check of the v4.2 despawn-all switch (Server/DespawnAll.lua + exports).

Drives the REAL Common.lua + DespawnAll.lua against stubbed Osi/Ext and recorder
overrides for the exporter globals (NemesisSweepReset / WildGroupsSnapshot /
WildClearGroups / SpawnedRegistryGuids / GearLedgerOwners / ReapOwnedGear /
ForgetSpawned / ForgetLeaderName), and asserts:
  - nemesis disarm+reset happens BEFORE the first delete (the flee chain resurrects)
  - union of all four sources, deduped by raw guid across guid shapes, host skipped
  - alive -> RequestDeleteTemporary; dead -> corpse reap only when opts.corpses
  - refused delete -> SetOnStage fallback -> refused count when both fail
  - ReapOwnedGear (every alias shape) + ForgetSpawned + ForgetLeaderName per guid
  - WildClearGroups after the deletes; Announce toast with the summary
  - console command + CastedSpell panel listener registered and wired
  - the REAL Common.lua exporters round-trip (SpawnedRegistryGuids/ForgetSpawned/
    GearLedgerOwners/ForgetLeaderName/RawGuid against the real ledger backend)
  - parse + grep checks: Wild.lua/Nemesis.lua exports exist, BootstrapServer
    requires DespawnAll, the panel shout + UnlockSpell + loca handles exist

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_despawn_all.py [lua Server dir]
       (default: the repo working-tree Server dir; pass a dir to test a branch copy)
"""
import os
import sys

import lupa

DEFAULT_DIR = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
               "ScriptExtender/Lua/Server")
LUA_DIR = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DIR
_l = LUA_DIR.rstrip("/")
_cand = [os.path.join(_l, "BootstrapServer.lua"),
         os.path.join(os.path.dirname(_l), "BootstrapServer.lua")]
BOOTSTRAP = next((c for c in _cand if os.path.isfile(c)), _cand[0])
# workspace root = 5 levels up from .../ScriptExtender/Lua/Server
WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(_l)))))
STATS = os.path.join(WORKSPACE, "Public/ChaosReinforcements/Stats/Generated/Data")
LOCA = os.path.join(WORKSPACE, "Localization/English/ChaosReinforcements.xml")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, timers = {}, events = { all = {} }, osiris = {}, modvars = {},
        commands = {}, calls = {}, clock = 1000 }
ModuleUUID = "d5afd252-101b-449b-ae74-c792a73d64ff"

local function proxy()
    return setmetatable({}, { __index = function (t, k)
        local f = function () end
        rawset(t, k, f)
        return f
    end })
end

local function record(name, ...)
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

SIM = { dead = {}, refuse = {}, stage_fail = {}, nemesis_guids = {},
        wild_groups = {}, registry_guids = {}, gear_owners = {} }

Osi = proxy()
Osi.GetHostCharacter = function () record("GetHostCharacter") return SIM.host end
Osi.GetPosition = function (guid) record("GetPosition", guid) return 1.0, 2.0, 3.0 end
Osi.IsDestroyed = function (guid) record("IsDestroyed", guid) return 0 end
Osi.IsInCombat = function (guid) record("IsInCombat", guid) return 0 end
Osi.GetHitPoints = function (guid) record("GetHitPoints", guid) return 11 end
Osi.IsDead = function (guid)
    record("IsDead", guid)
    return SIM.dead[guid] and 1 or 0
end
Osi.RequestDeleteTemporary = function (guid)
    record("RequestDeleteTemporary", guid)
    if SIM.refuse[guid] then return false end   -- explicit refusal (Osiris convention)
    return true
end
Osi.SetOnStage = function (guid, stage)
    record("SetOnStage", guid, stage)
    if SIM.stage_fail[guid] then return false end
    return true
end
Osi.IsInInventory = function (item) record("IsInInventory", item) return 0 end
Osi.RequestDelete = function (item) record("RequestDelete", item) return true end
Osi.CreateAtObject = function (tpl, anchor, temp, play, ev, orient)
    record("CreateAtObject", tpl, anchor, temp, play, ev, orient)
    return "mob-guid"
end
Osi.SetFaction = function (guid, fac) record("SetFaction", guid, fac) return true end
Osi.SetHostileAndEnterCombat = function (f1, f2, mob, anchor)
    record("SetHostileAndEnterCombat", f1, f2, mob, anchor)
    return true
end
Osi.DB_HonorMode_Enabled = { Get = function () return {} end }
Osi.DB_Players = { Get = function () return {} end }

function simCalls() return table.concat(rec.calls, " | ") end
function simResetCalls() rec.calls = {} end
function simLog() return rec.files["ChaosReinforcements.log"] or "" end
function simResetWorld()
    SIM.dead = {}
    SIM.refuse = {}
    SIM.stage_fail = {}
    SIM.nemesis_guids = {}
    SIM.wild_groups = {}
    SIM.registry_guids = {}
    SIM.gear_owners = {}
    rec.files["ChaosReinforcements.log"] = ""
    rec.modvars = {}
end
-- raw ledger content for assertions (string backend or table/proxy backend)
function simLedgerRaw(name)
    local v = rec.modvars[name]
    if type(v) == "string" then return v end
    if type(v) == "table" then
        local t = {}
        for _, e in ipairs(v) do t[#t + 1] = tostring(e) end
        return table.concat(t, "\n")
    end
    return tostring(v)
end
function simCallIndex(substr)
    for i, c in ipairs(rec.calls) do
        if string.find(c, substr, 1, true) then return i end
    end
    return -1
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


def lua_list(t):
    """Sequential Lua table -> python list of values (lupa iteration yields keys)."""
    if t is None:
        return None
    return [t[i] for i in range(1, len(t) + 1)]


def load_file(path, name):
    fn = LOAD(open(path, encoding="utf-8").read(), name)
    assert fn is not None, f"{name} does not parse: {path}"
    fn()


# realistic hex guids (rawGuid must extract/dedup them like real Osiris GUIDSTRINGs)
N1 = "11111111-1111-1111-1111-111111111111"
N2 = "22222222-2222-2222-2222-222222222222"
W1 = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
W1_NAMED = "Mob_" + W1           # same mob, Osiris "Name_<guid>" shape
W2 = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"   # the dead one
R1 = "cccccccc-cccc-cccc-cccc-cccccccccccc"
G1 = "dddddddd-dddd-dddd-dddd-dddddddddddd"
HOST = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
HOST_NAMED = "Host_" + HOST


def install_recorders():
    """Override the exporter globals with recorders returning SIM test data."""
    gg = g()
    gg.NemesisSweepReset = lua(
        "function () rec.calls[#rec.calls+1] = 'NemesisSweepReset()' return SIM.nemesis_guids end")
    gg.WildGroupsSnapshot = lua(
        "function () rec.calls[#rec.calls+1] = 'WildGroupsSnapshot()' return SIM.wild_groups end")
    gg.WildClearGroups = lua(
        "function () rec.calls[#rec.calls+1] = 'WildClearGroups()' return SIM.wild_cleared or 0 end")
    gg.SpawnedRegistryGuids = lua(
        "function () rec.calls[#rec.calls+1] = 'SpawnedRegistryGuids()' return SIM.registry_guids end")
    gg.GearLedgerOwners = lua(
        "function () rec.calls[#rec.calls+1] = 'GearLedgerOwners()' return SIM.gear_owners end")
    gg.ReapOwnedGear = lua(
        "function (g) rec.calls[#rec.calls+1] = 'ReapOwnedGear(' .. tostring(g) .. ')' return 0 end")
    gg.ForgetSpawned = lua(
        "function (g) rec.calls[#rec.calls+1] = 'ForgetSpawned(' .. tostring(g) .. ')' end")
    gg.ForgetLeaderName = lua(
        "function (g) rec.calls[#rec.calls+1] = 'ForgetLeaderName(' .. tostring(g) .. ')' end")


def set_sources(nemesis=(), wild=(), registry=(), gear=()):
    """wild: list of member-lists (one per group)."""
    gg = g()
    gg.SIM.nemesis_guids = LUA.table(*nemesis)
    groups = LUA.table()
    for i, members in enumerate(wild, start=1):
        groups[i] = LUA.table(id=i, members=LUA.table(*members))
    gg.SIM.wild_groups = groups
    gg.SIM.registry_guids = LUA.table(*registry)
    gg.SIM.gear_owners = LUA.table(*gear)


def main():
    # ---- parse + wiring checks (python side) ----------------------------------
    boot_src = open(BOOTSTRAP, encoding="utf-8").read()
    check("parse BootstrapServer.lua",
          LOAD(boot_src, "BootstrapServer.lua") is not None)
    check("BootstrapServer requires DespawnAll.lua",
          'Ext.Require("Server/DespawnAll.lua")' in boot_src)
    for fname, needle in [("Wild.lua", "function WildGroupsSnapshot"),
                          ("Wild.lua", "function WildClearGroups"),
                          ("Nemesis.lua", "function NemesisSweepReset"),
                          ("Common.lua", "function SpawnedRegistryGuids"),
                          ("Common.lua", "function GearLedgerOwners"),
                          ("Common.lua", "function ForgetLeaderName"),
                          ("Common.lua", "function RawGuid")]:
        src = open(os.path.join(LUA_DIR, fname), encoding="utf-8").read()
        check(f"{fname} defines {needle}", needle in src)
        check(f"parse {fname}", LOAD(src, fname) is not None)
    spells = open(os.path.join(STATS, "CHAOS_Spells.txt"), encoding="utf-8").read()
    cfg = open(os.path.join(STATS, "CHAOS_Config.txt"), encoding="utf-8").read()
    loca = open(LOCA, encoding="utf-8").read()
    check("panel shout entry in CHAOS_Spells.txt", 'new entry "Shout_CHAOS_DespawnAll"' in spells)
    check("shout icon is a verified vanilla icon",
          'data "Icon" "Spell_Abjuration_DispelMagic"' in spells)
    check("UnlockSpell in CHAOS_CONFIG_MENU boosts",
          "UnlockSpell(Shout_CHAOS_DespawnAll);" in cfg)
    import re
    m = re.search(r'data "DisplayName" "(h[0-9a-g]+);1"', spells.split('Shout_CHAOS_DespawnAll')[1])
    check("shout DisplayName handle present in loca xml",
          m is not None and f'contentuid="{m.group(1)}"' in loca)

    # ---- load the real Common.lua + DespawnAll.lua -----------------------------
    load_file(os.path.join(LUA_DIR, "Common.lua"), "Common.lua")
    load_file(os.path.join(LUA_DIR, "DespawnAll.lua"), "DespawnAll.lua")
    gg = g()
    check("console command chaos_despawn registered",
          gg.rec.commands["chaos_despawn"] is not None)
    check("CastedSpell listener registered",
          gg.rec.osiris["CastedSpell"] is not None
          and gg.rec.osiris["CastedSpell"].arity == 5)
    install_recorders()

    # ---- scenario 1: union, dedup across shapes, host skip, corpse reap --------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.host = HOST
    set_sources(nemesis=[N1, N2],
                wild=[[W1, W1_NAMED, W2]],          # W1 twice: raw + named shape
                registry=[W1, R1],                   # W1 again via registry
                gear=[G1, R1, HOST, HOST_NAMED])     # R1 dup; host in both shapes
    gg.SIM.dead[W2] = True
    gg.SIM.wild_cleared = 1
    res = lua("DespawnAllSpawned({})")
    calls = gg.simCalls()
    # nemesis disarm BEFORE the first delete
    i_nem = gg.simCallIndex("NemesisSweepReset()")
    i_del = gg.simCallIndex("RequestDeleteTemporary(")
    check("nemesis sweep runs before the first delete", 0 < i_nem < i_del,
          f"nem={i_nem} del={i_del}")
    # dedup: 6 unique guids (N1,N2,W1,W2,R1,G1); host excluded in both shapes
    check("host skipped (raw + named shape)",
          "RequestDeleteTemporary(" + HOST + ")" not in calls
          and "RequestDeleteTemporary(" + HOST_NAMED + ")" not in calls)
    check("W1 deleted exactly once despite 3 source shapes",
          calls.count("RequestDeleteTemporary(" + W1 + ")")
          + calls.count("RequestDeleteTemporary(" + W1_NAMED + ")") == 1, calls[:200])
    for guid, label in [(N1, "N1"), (N2, "N2"), (W2, "W2"), (R1, "R1"), (G1, "G1")]:
        check(f"{label} delete attempted", f"RequestDeleteTemporary({guid})" in calls)
    check("dead W2 reaped as corpse (default corpses=true)",
          res is not None and res["corpses"] == 1 and res["mobs"] == 5
          and res["total"] == 6, str(res))
    check("ReapOwnedGear called for every guid (alias shapes too)",
          f"ReapOwnedGear({W1_NAMED})" in calls and f"ReapOwnedGear({G1})" in calls)
    check("ForgetSpawned + ForgetLeaderName per guid",
          f"ForgetSpawned({N1})" in calls and f"ForgetLeaderName({G1})" in calls)
    i_clear = gg.simCallIndex("WildClearGroups()")
    i_last_del = lua("""(function ()
        local last = -1
        for i, c in ipairs(rec.calls) do
            if string.find(c, "RequestDeleteTemporary(", 1, true)
               or string.find(c, "SetOnStage(", 1, true) then last = i end
        end
        return last
    end)()""")
    check("WildClearGroups after all deletes", 0 < i_last_del < i_clear,
          f"last_del={i_last_del} clear={i_clear}")
    check("summary toast announced",
          "announce: Chaos: despawned 5 mob(s) + 1 corpse(s)" in gg.simLog(),
          gg.simLog()[-200:])

    # ---- scenario 2: corpses=false keeps the body ------------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.host = HOST
    set_sources(wild=[[W2]])
    gg.SIM.dead[W2] = True
    res = lua("DespawnAllSpawned({ corpses = false })")
    calls = gg.simCalls()
    check("corpses=false: dead mob NOT deleted",
          "RequestDeleteTemporary(" + W2 + ")" not in calls
          and "SetOnStage(" + W2 + ",0)" not in calls)
    check("corpses=false: kept counted", res is not None and res["kept"] == 1
          and res["corpses"] == 0, str(res))
    check("corpses=false: gear/registries still cleaned",
          f"ReapOwnedGear({W2})" in calls and f"ForgetSpawned({W2})" in calls)

    # ---- scenario 3: nemesis=false leaves the nemesis alone --------------------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.host = HOST
    set_sources(nemesis=[N1], registry=[R1])
    res = lua("DespawnAllSpawned({ nemesis = false })")
    calls = gg.simCalls()
    check("nemesis=false: sweep not called", "NemesisSweepReset()" not in calls)
    check("nemesis=false: nemesis guid not deleted",
          "RequestDeleteTemporary(" + N1 + ")" not in calls)
    check("nemesis=false: other sources still swept",
          "RequestDeleteTemporary(" + R1 + ")" in calls)

    # ---- scenario 4: refused delete -> SetOnStage fallback -> refused ----------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.host = HOST
    set_sources(registry=[R1, G1])
    gg.SIM.refuse[R1] = True            # RequestDeleteTemporary refuses
    gg.SIM.refuse[G1] = True
    gg.SIM.stage_fail[G1] = True        # ...and the fallback fails too
    res = lua("DespawnAllSpawned({})")
    calls = gg.simCalls()
    check("refused R1 falls back to SetOnStage",
          "SetOnStage(" + R1 + ",0)" in calls)
    check("doubly-refused G1 counted as refused",
          res is not None and res["refused"] == 1, str(res))
    check("fallback success counted as mob",
          res is not None and res["mobs"] == 1, str(res))

    # ---- scenario 5: panel shout listener drives the sweep ---------------------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.host = HOST
    set_sources(registry=[R1])
    listener = gg.rec.osiris["CastedSpell"].fn
    listener("caster-guid", "Shout_CHAOS_TuneChance", "", "", "")   # other shout: no-op
    check("other shouts do not trigger the sweep",
          "RequestDeleteTemporary(" not in gg.simCalls())
    listener("caster-guid", "Shout_CHAOS_DespawnAll", "", "", "")
    check("panel shout triggers the sweep",
          "RequestDeleteTemporary(" + R1 + ")" in gg.simCalls())
    # console twin
    gg.simResetCalls()
    gg.rec.commands["chaos_despawn"]("chaos_despawn", "nocorpses", "nonemesis")
    check("console command runs the sweep",
          "RequestDeleteTemporary(" + R1 + ")" in gg.simCalls())

    # ---- scenario 6: REAL Common.lua exporters round-trip ----------------------
    # (recorders replaced the globals; restore the real ones from a fresh load)
    load_file(os.path.join(LUA_DIR, "Common.lua"), "Common.lua#real")
    gg = g()
    gg.simResetWorld()
    gg.simResetCalls()
    lua(f'markSpawned("{W1_NAMED}")')
    lua(f'markSpawned("{W1}")')
    lua(f'markSpawned("{R1}")')
    reg = gg.SpawnedRegistryGuids()
    check("real SpawnedRegistryGuids dedups shapes",
          reg is not None and len(reg) == 2, str(lua_list(reg)))
    lua(f'ForgetSpawned("{W1_NAMED}")')
    reg = gg.SpawnedRegistryGuids()
    check("real ForgetSpawned clears both shapes",
          reg is not None and len(reg) == 1, str(lua_list(reg)))
    lua(f'RememberGear("{G1}", {{"item-1", "item-2"}})')
    lua(f'RememberGear("{R1}", {{"item-3"}})')
    owners = gg.GearLedgerOwners()
    check("real GearLedgerOwners parses item|owner entries",
          owners is not None and len(owners) == 2
          and G1 in lua_list(owners) and R1 in lua_list(owners),
          str(lua_list(owners)))
    lua(f'RememberLeaderName("{N1}", "Vex")')
    lua(f'RememberLeaderName("{N2}", "Yara")')
    lua(f'ForgetLeaderName("{N1}")')
    raw = gg.simLedgerRaw("ChaosLeaderNames")
    check("real ForgetLeaderName drops only that guid",
          (N1 + "|") not in raw and (N2 + "|Yara") in raw, raw[:120])
    check("real RawGuid normalizes named shapes",
          gg.RawGuid(W1_NAMED) == W1 and gg.RawGuid(W1) == W1)

    # ---- summary ----------------------------------------------------------------
    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", *failed, sep="\n  - ")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
