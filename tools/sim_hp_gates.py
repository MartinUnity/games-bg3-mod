#!/usr/bin/env python3
"""Offline check of the v4.1 HP guardrails (owner 2026-12-27, beta-tester TPK).

Drives the REAL Server/Common.lua against a stubbed Ext/Osi world and checks:
  - isHumanoidRace / levelGateCap (the no-lvl>=5-until-host-lvl5 gate)
  - teamLevelFor / targetLevelFor caps (incl. bump rolls and the soft-cap branch)
  - passesGate native lvl>=5 rule (plus the pre-existing jitter/GATES/ea rules)
  - partyLevelTotal / partyScale / waveBudgetFor (budget from TOTAL party levels,
    no lower boundary; PARTY_REF=4 keeps a 4-person same-level party on the old formula)
  - applyHonourBoost guardrail B: humanoids skip CHAOS_HONOUR_BOOST, monsters keep it,
    non-honour tiers never apply, HasActiveStatus guard still prevents re-rolls
  - parse check of the modified Chaos.lua / Wild.lua / Nemesis.lua (load() only)

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_hp_gates.py [Common.lua path]
       (default: the repo working-tree copy; pass a path to test a branch copy)
"""
import os
import re
import sys

import lupa

DEFAULT_TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                  "ScriptExtender/Lua/Server/Common.lua")
TARGET = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TARGET
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(TARGET))) if os.path.isabs(TARGET) \
    else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_DIR = os.path.join(ROOT, "mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                             "ScriptExtender/Lua/Server") if not os.path.isabs(TARGET) \
    else os.path.dirname(TARGET)

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, timers = {}, events = { all = {} }, osiris = {}, modvars = {}, deleted = {},
        commands = {}, reads = 0, clock = 1000, applied = {}, statusreads = 0, removed = {} }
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

-- mock world: SIM drives what the engine reports
SIM = { honour = "row", players = {}, levels = {}, races = {}, has = {} }

Osi = proxy()
Osi.GetHostCharacter = function () return "host-guid" end
Osi.GetPosition = function () return nil end
Osi.IsDestroyed = function () return 0 end
Osi.RequestDelete = function (guid) rec.deleted[#rec.deleted + 1] = guid end
Osi.DB_HonorMode_Enabled = {
    Get = function ()
        rec.reads = rec.reads + 1
        if SIM.honour == "row" then return { [1] = { Enabled = 1 } } end
        return {}
    end,
}
Osi.DB_Players = { Get = function () return SIM.players end }
Osi.GetLevel = function (guid)
    local l = SIM.levels[guid]
    if l == nil then error("no level for " .. tostring(guid)) end
    return l
end
Osi.GetRace = function (guid, _)
    local r = SIM.races[guid]
    if r == nil then error("no race for " .. tostring(guid)) end
    return r
end
Osi.HasActiveStatus = function (guid, status)
    rec.statusreads = rec.statusreads + 1
    return SIM.has[guid .. "|" .. status] and 1 or 0
end
Osi.ApplyStatus = function (guid, status, ...)
    rec.applied[#rec.applied + 1] = { guid = guid, status = status }
    return true
end
Osi.RemoveStatus = function (guid, status, cause)
    rec.removed[#rec.removed + 1] = { guid = guid, status = status }
    return true
end

function simPlayers(...) SIM.players = { ... } end
function simHonour(v) SIM.honour = v end
function simLevel(guid, l) SIM.levels[guid] = l end
function simRace(guid, r) SIM.races[guid] = r end
function simHas(guid, status, v) SIM.has[guid .. "|" .. status] = v end
function simTick(ms) rec.clock = rec.clock + ms end
function simResetApplied() rec.applied = {} end
function simAppliedCount() return #rec.applied end
function simLastAppliedStatus()
    local a = rec.applied[#rec.applied]
    return a and a.status or nil
end
function simRemovedCount() return #rec.removed end
function simLastRemovedStatus()
    local r = rec.removed[#rec.removed]
    return r and r.status or nil
end
function simResetRemoved() rec.removed = {} end
function simTimerCount() return #rec.timers end
"""

LUA.execute(PRELUDE)

LOAD = LUA.eval("function (src, name) return load(src, '@' .. name) end")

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
    g.rec.commands = LUA.eval("{}")
    g.rec.events = LUA.eval("{ all = {} }")
    g.rec.applied = LUA.eval("{}")
    g.rec.removed = LUA.eval("{}")
    g.rec.reads = 0
    src = open(TARGET, encoding="utf-8").read()
    fn = LOAD(src, "Common.lua")
    assert fn is not None, "Common.lua does not parse: " + TARGET
    fn()


def g():
    return LUA.globals()


def lua(expr):
    return LUA.eval(expr)


def main():
    boot()
    gg = g()

    # ---- parse check of the other modified files (load() = parse only) --------
    for name in ("Chaos.lua", "Wild.lua", "Nemesis.lua"):
        path = os.path.join(LUA_DIR, name)
        if os.path.isabs(TARGET):
            path = os.path.join(os.path.dirname(TARGET), name)
        if not os.path.isfile(path):
            check(f"parse {name}", False, "missing " + path)
            continue
        fn = LOAD(open(path, encoding="utf-8").read(), name)
        check(f"parse {name}", fn is not None)

    # ---- isHumanoidRace --------------------------------------------------------
    check("isHumanoidRace Goblin", lua("isHumanoidRace('Goblin')") is True)
    check("isHumanoidRace Human", lua("isHumanoidRace('Human')") is True)
    check("isHumanoidRace Elf (generic)", lua("isHumanoidRace('Elf')") is True)
    check("isHumanoidRace Wolf = false", lua("isHumanoidRace('Wolf')") is not True)
    check("isHumanoidRace Ogre = false", lua("isHumanoidRace('Ogre')") is not True)
    check("isHumanoidRace Vampire = false", lua("isHumanoidRace('Vampire')") is not True)
    check("isHumanoidRace nil = false", lua("isHumanoidRace(nil)") is not True)

    # Live subrace strings from obs 027 + earlier discovery logs. Besides the
    # clothing donor map, these keys control the v4.4 humanoid HP strip.
    race_aliases = (
        "Elf_WoodElf", "Drow_LolthSworn", "HalfElf_High", "HalfElf_Drow",
        "Gnome_Deep", "Gnome_Rock", "Dragonborn_Gold",
        "Tiefling_Asmodeus", "Tiefling_Mephistopeles",
    )
    for race in race_aliases:
        check(f"isHumanoidRace {race}", lua(f"isHumanoidRace('{race}')") is True)
    # RACE_TO_TYPE is file-local in Chaos.lua, so guard its keys textually;
    # the corresponding Common.lua behavior is exercised above and below.
    chaos_path = os.path.join(os.path.dirname(TARGET) if os.path.isabs(TARGET) else LUA_DIR,
                              "Chaos.lua")
    chaos_src = open(chaos_path, encoding="utf-8").read() if os.path.isfile(chaos_path) else ""
    for race in race_aliases:
        check(f"RACE_TO_TYPE {race} = Humanoid",
              re.search(r"\b" + re.escape(race) + r'\s*=\s*"Humanoid"', chaos_src) is not None)

    # Clothing-only donors must not change the existing CHAOST team-race choice.
    check("dominantRaceKey keeps Human over clothing-only Gnome_Rock",
          lua("dominantRaceKey({{race='Gnome_Rock'},{race='Gnome_Rock'},{race='Human'}})") == "human")
    check("dominantRaceKey uses HalfElf_High but not clothing-only Dragonborn_Gold",
          lua("dominantRaceKey({{race='Dragonborn_Gold'},{race='HalfElf_High'}})") == "halfelf")

    # ---- levelGateCap ----------------------------------------------------------
    for base, lvl, want in ((3, 5, 4), (3, 6, 4), (4, 7, 4), (5, 7, 7), (2, 3, 3),
                            (12, 12, 12), (3, 4, 4)):
        got = lua(f"levelGateCap({base}, {lvl})")
        check(f"levelGateCap({base},{lvl})={want}", got == want, f"got {got}")

    # ---- teamLevelFor / targetLevelFor over many rolls -------------------------
    lua("math.randomseed(42)")
    rolls = [lua("teamLevelFor(3)") for _ in range(300)]
    check("teamLevelFor(3) never exceeds 4", max(rolls) <= 4, f"max {max(rolls)}")
    check("teamLevelFor(3) reaches 4", 4 in rolls)
    check("teamLevelFor(3) min >= 2", min(rolls) >= 2, f"min {min(rolls)}")
    rolls4 = [lua("teamLevelFor(4)") for _ in range(300)]
    check("teamLevelFor(4) in 3..4", min(rolls4) >= 3 and max(rolls4) <= 4,
          f"{min(rolls4)}..{max(rolls4)}")
    rolls5 = [lua("teamLevelFor(5)") for _ in range(300)]
    check("teamLevelFor(5) can reach 7 (gate lifts at host 5)", max(rolls5) == 7,
          f"max {max(rolls5)}")
    rolls2 = [lua("teamLevelFor(2)") for _ in range(300)]
    check("teamLevelFor(2) never above host (soft cap)", max(rolls2) <= 2)
    check("teamLevelFor(3, bump=3) capped to 4", lua("teamLevelFor(3, 3)") == 4,
          f"got {lua('teamLevelFor(3, 3)')}")
    check("teamLevelFor(6, bump=2) = 8 (no cap at host>=5)", lua("teamLevelFor(6, 2)") == 8)

    t3 = [lua("targetLevelFor(3)") for _ in range(300)]
    check("targetLevelFor(3) never exceeds 4", max(t3) <= 4, f"max {max(t3)}")
    t6 = [lua("targetLevelFor(6)") for _ in range(300)]
    check("targetLevelFor(6) in 4..8", min(t6) >= 4 and max(t6) <= 8,
          f"{min(t6)}..{max(t6)}")
    t2 = [lua("targetLevelFor(2)") for _ in range(300)]
    check("targetLevelFor(2) never above host", max(t2) <= 2)

    # ---- passesGate ------------------------------------------------------------
    def gate(entry_lvl, base, hp=10, ea=False):
        ea_s = "true" if ea else "false"
        return lua(f"passesGate({{ id='T', lvl={entry_lvl}, hp={hp}, ea={ea_s} }}, {base})")
    check("passesGate lvl5 @base3 = false (v4.1 gate)", gate(5, 3) is not True)
    check("passesGate lvl5 @base5 = true (gate lifts)", gate(5, 5) is True)
    check("passesGate lvl4 @base3 = true (within jitter)", gate(4, 3) is True)
    check("passesGate lvl6 @base3 = false (pre-existing jitter rule)", gate(6, 3) is not True)
    check("passesGate lvl5 hp500 @base5 = true (no GATES row at 5)", gate(5, 5, hp=500) is True)
    check("passesGate ea @base3 = false (GATES ea ban)", gate(3, 3, ea=True) is not True)
    check("passesGate ea @base5 = true (ea ban only host 1-4)", gate(5, 5, ea=True) is True)
    check("passesGate _Player_ template = false",
          lua("passesGate({ id='X_Player_Y', lvl=1, hp=1 }, 3)") is not True)

    # ---- v4.4: untagged entries held to the lvl-3 ceiling while host < 5 --------
    def gate_untagged(base, hp=10, ea=False, ac=None, str_=None):
        ea_s = "true" if ea else "false"
        ac_s = f", ac={ac}" if ac is not None else ""
        st_s = f", str={str_}" if str_ is not None else ""
        return lua(f"passesGate({{ id='T', hp={hp}, ea={ea_s}{ac_s}{st_s} }}, {base})")
    check("v4.4 untagged hp84 @base4 = false (lvl-3 ceiling hp60)",
          gate_untagged(4, hp=84) is not True)
    check("v4.4 untagged hp44 @base4 = true (within lvl-3 ceiling)",
          gate_untagged(4, hp=44) is True)
    check("v4.4 untagged hp84 @base3 = false (GATES[3] either way)",
          gate_untagged(3, hp=84) is not True)
    check("v4.4 untagged hp500 @base5 = true (no GATES row at 5, unchanged)",
          gate_untagged(5, hp=500) is True)
    check("v4.4 untagged ea @base4 = false (ea ban still applies)",
          gate_untagged(4, hp=10, ea=True) is not True)
    check("v4.4 untagged ac17 @base4 = false (lvl-3 ceiling ac16)",
          gate_untagged(4, hp=44, ac=17) is not True)
    check("v4.4 untagged str18 @base4 = false (lvl-3 ceiling stat16)",
          gate_untagged(4, hp=10, str_=18) is not True)
    check("v4.4 tagged lvl4 hp84 @base4 = true (tagged keep GATES[4] hp100)",
          gate(4, 4, hp=84) is True)

    # ---- v4.5 P1 #3: min_host curated first-host overrides ---------------------
    def gate_mh(min_host, base, lvl=None, hp=10, ea=False, str_=None, type_name=None):
        fields = f"id='T', hp={hp}, ea={'true' if ea else 'false'}, min_host={min_host}"
        if lvl is not None:
            fields += f", lvl={lvl}"
        if str_ is not None:
            fields += f", str={str_}"
        t = f", '{type_name}'" if type_name else ""
        return lua(f"passesGate({{{fields}}}, {base}{t})")
    check("min_host=4 blocks base3 (curated delay)",
          gate_mh(4, 3) is not True)
    check("min_host=4 allows base4 despite str20 (stat gate replaced)",
          gate_mh(4, 4, str_=20) is True)
    check("min_host=2 allows base2 despite hp500 (curated earlier)",
          gate_mh(2, 2, hp=500) is True)
    check("min_host=4 + ea @base4 = true (stat ea ban replaced by intent)",
          gate_mh(4, 4, ea=True) is True)
    check("min_host=4 + tagged lvl5 @base4 = false (v4.1 stays absolute)",
          gate_mh(4, 4, lvl=5) is not True)
    check("min_host=4 + tagged lvl5 @base5 = true",
          gate_mh(4, 5, lvl=5) is True)
    check("min_host=4 + tagged lvl6 @base4 = false (jitter rule stays)",
          gate_mh(4, 4, lvl=6) is not True)
    check("min_host=3 bypasses heavy floor (Giant @base3)",
          gate_mh(3, 3, type_name="Giant") is True)
    check("min_host entry still refused for _Player_ ids",
          lua("passesGate({ id='X_Player_Y', hp=1, min_host=1 }, 1)") is not True)
    check("no min_host: heavy floor holds in passesGate (Giant @base3)",
          lua("passesGate({ id='T', hp=10 }, 3, 'Giant')") is not True)
    check("no min_host: heavy floor lifts at host5 (Giant @base5)",
          lua("passesGate({ id='T', hp=10 }, 5, 'Giant')") is True)
    check("no min_host: 2-arg callers unaffected (no heavy check)",
          lua("passesGate({ id='T', hp=10 }, 3)") is True)
    # gatedPool nil contract for heavy types below HEAVY_LEVEL
    LUA.execute("CHAOS_DB = { Giant = { { id='G_00000000-0000-0000-0000-000000000000', hp=10 } } }")
    check("gatedPool Giant @base3 = nil (heavy floor, no curated entry)",
          lua("gatedPool('Giant', 3)") is None)
    LUA.execute("CHAOS_DB.Giant[2] = { id='G2_00000000-0000-0000-0000-000000000000', hp=10, min_host=4 }")
    check("gatedPool Giant @base3 = nil (curated min_host=4 not reached)",
          lua("gatedPool('Giant', 3)") is None)
    check("gatedPool Giant @base4 lists only the curated entry",
          lua("#gatedPool('Giant', 4)") == 1)
    check("gatedPool Giant @base5 lists both (floor lifts at HEAVY_LEVEL)",
          lua("#gatedPool('Giant', 5)") == 2)
    LUA.execute("CHAOS_DB = nil")

    # ---- partyLevelTotal / partyScale / waveBudgetFor --------------------------
    gg.simPlayers("p1", "p2", "p3", "p4")
    for p in ("p1", "p2", "p3", "p4"):
        gg.simLevel(p, 3)
    total, n = lua("partyLevelTotal(3)")
    check("partyLevelTotal 4x lvl3 = (12, 4)", total == 12 and n == 4, f"{total},{n}")
    check("partyScale 4x lvl3 @base3 = 1.0", abs(lua("partyScale(3)") - 1.0) < 1e-9,
          f"{lua('partyScale(3)')}")

    gg.simPlayers("p1")
    gg.simLevel("p1", 3)
    total, n = lua("partyLevelTotal(3)")
    check("partyLevelTotal solo lvl3 = (3, 1)", total == 3 and n == 1, f"{total},{n}")
    check("partyScale solo @base3 = 0.25", abs(lua("partyScale(3)") - 0.25) < 1e-9)

    gg.simPlayers("p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8")
    for i in range(1, 9):
        gg.simLevel(f"p{i}", 3)
    check("partyScale 8x lvl3 @base3 = 2.0", abs(lua("partyScale(3)") - 2.0) < 1e-9)

    gg.simPlayers()   # empty DB -> fallback
    total, n = lua("partyLevelTotal(5)")
    check("partyLevelTotal empty DB falls back to base*1", total == 5 and n == 1,
          f"{total},{n}")

    check("waveBudgetFor(12, 3, 1.5) = 13 (4x lvl3 honour)",
          lua("waveBudgetFor(12, 3, 1.5)") == 13, f"{lua('waveBudgetFor(12, 3, 1.5)')}")
    check("waveBudgetFor(12, 3, 1.5) matches old formula base3 x3 x1.5 = 13",
          lua("waveBudgetFor(12, 3, 1.5)") == int(3 * 3 * 1.5))
    check("waveBudgetFor(3, 3, 1.5) = 3 (solo lvl3 honour)",
          lua("waveBudgetFor(3, 3, 1.5)") == 3)
    check("waveBudgetFor(1, 2, 1.5) = 0 (NO lower boundary)",
          lua("waveBudgetFor(1, 2, 1.5)") == 0, f"{lua('waveBudgetFor(1, 2, 1.5)')}")
    check("waveBudgetFor(24, 4, 1.5) = 36 (8x lvl3 honour)",
          lua("waveBudgetFor(24, 4, 1.5)") == 36)

    # ---- v4.4: levelBudgetFactor overlays (host<5 x0.5625, 5-7 x0.75, 8+ x1) -----
    for base, want in ((1, 0.5625), (4, 0.5625), (5, 0.75), (7, 0.75), (8, 1.0), (12, 1.0)):
        got = lua(f"levelBudgetFactor({base})")
        check(f"levelBudgetFactor({base})={want}", abs(got - want) < 1e-9, f"got {got}")
    check("levelBudgetFactor(nil)=1.0", abs(lua("levelBudgetFactor(nil)") - 1.0) < 1e-9)

    # ---- applyHonourBoost guardrail B ------------------------------------------
    # drive the probe to honour: DB row present + clock past the retry window
    gg.simTick(20000)
    tier = lua("difficultyTier()")
    check("difficultyTier probes to honour", tier == "honour", f"got {tier}")

    gg.simRace("wolf1", "Wolf")
    gg.simRace("gob1", "Goblin")
    gg.simHas("wolf1", "CHAOS_HONOUR_BOOST", False)
    gg.simHas("gob1", "CHAOS_HONOUR_BOOST", False)

    gg.simResetApplied()
    lua("applyHonourBoost('wolf1')")
    check("monster race keeps the honour boost",
          gg.simAppliedCount() == 1 and gg.simLastAppliedStatus() == "CHAOS_HONOUR_BOOST",
          f"applied {gg.simAppliedCount()} status={gg.simLastAppliedStatus()}")

    gg.simResetApplied()
    lua("applyHonourBoost('gob1')")
    check("humanoid race skips the honour boost (race read)", gg.simAppliedCount() == 0,
          f"applied {gg.simAppliedCount()}")

    gg.simResetApplied()
    lua("applyHonourBoost('wolf1', true)")
    check("explicit skipHumanoid=true skips even a monster race", gg.simAppliedCount() == 0)

    gg.simResetApplied()
    gg.simHas("wolf1", "CHAOS_HONOUR_BOOST", True)
    lua("applyHonourBoost('wolf1')")
    check("HasActiveStatus guard still prevents re-roll", gg.simAppliedCount() == 0)
    gg.simHas("wolf1", "CHAOS_HONOUR_BOOST", False)

    # non-honour tier: reset the probe via the SessionLoaded handler, no DB row
    gg.simHonour("empty")
    lua("ResetDifficultyProbe('sim')")
    gg.simTick(20000)
    check("tier back to baseline without the honour row", lua("difficultyTier()") == "baseline")
    gg.simResetApplied()
    lua("applyHonourBoost('wolf1')")
    check("baseline tier never applies the honour boost", gg.simAppliedCount() == 0)

    # ---- v4.4: mobIsHumanoid / stripHardcoreHealthBoost (humanoids: NO HEALTHBOOST) ----
    check("mobIsHumanoid hint=true", lua("mobIsHumanoid('x', true)") is True)
    gg.simRace("h1", "Human")
    check("mobIsHumanoid race Human", lua("mobIsHumanoid('h1')") is True)
    gg.simRace("w1", "Wolf")
    check("mobIsHumanoid race Wolf = false", lua("mobIsHumanoid('w1')") is not True)
    check("mobIsHumanoid unknown race fails open = false",
          lua("mobIsHumanoid('nobody')") is not True)

    # back to honour tier for the strip tests
    gg.simHonour("row")
    lua("ResetDifficultyProbe('sim')")
    gg.simTick(20000)
    check("tier honour again for strip tests", lua("difficultyTier()") == "honour")

    gg.simRace("hum1", "Human")
    gg.simRace("wolf9", "Wolf")
    gg.simHas("hum1", "HEALTHBOOST_HARDCORE", True)
    gg.simHas("wolf9", "HEALTHBOOST_HARDCORE", True)
    gg.simResetRemoved()
    lua("stripHardcoreHealthBoost('hum1')")
    check("v4.4 strip: humanoid with status -> RemoveStatus",
          lua("simRemovedCount()") == 1
          and lua("simLastRemovedStatus()") == "HEALTHBOOST_HARDCORE",
          f"n={lua('simRemovedCount()')}")
    gg.simResetRemoved()
    gg.simRace("he1", "HalfElf_High")
    gg.simHas("he1", "HEALTHBOOST_HARDCORE", True)
    lua("stripHardcoreHealthBoost('he1')")
    check("v4.4 strip: live HalfElf_High alias is humanoid",
          lua("simRemovedCount()") == 1
          and lua("simLastRemovedStatus()") == "HEALTHBOOST_HARDCORE",
          f"n={lua('simRemovedCount()')}")
    gg.simResetRemoved()
    lua("stripHardcoreHealthBoost('wolf9')")
    check("v4.4 strip: monster keeps the boost", lua("simRemovedCount()") == 0)
    gg.simResetRemoved()
    lua("stripHardcoreHealthBoost('wolf9', true)")
    check("v4.4 strip: explicit hint strips even a monster race",
          lua("simRemovedCount()") == 1)
    gg.simResetRemoved()
    lua("stripHardcoreHealthBoost('nobody')")   # GetRace throws -> fail open
    check("v4.4 strip: unknown race fails open (kept)", lua("simRemovedCount()") == 0)

    # status absent at spawn on a hard tier -> deferred +500ms re-check armed,
    # and it strips when the status lands late
    gg.simHas("hum1", "HEALTHBOOST_HARDCORE", False)
    gg.simResetRemoved()
    t0 = lua("simTimerCount()")
    lua("stripHardcoreHealthBoost('hum1')")
    check("v4.4 strip: absent at spawn arms the +500ms re-check",
          lua("simRemovedCount()") == 0 and lua("simTimerCount()") == t0 + 1,
          f"n={lua('simRemovedCount()')} timers={lua('simTimerCount()') - t0}")
    gg.simHas("hum1", "HEALTHBOOST_HARDCORE", True)   # status lands late
    lua("rec.timers[#rec.timers].fn()")
    check("v4.4 strip: late-applied status removed by the re-check",
          lua("simRemovedCount()") == 1)

    # baseline tier: a PRESENT status is still stripped (HasActiveStatus is ground
    # truth); absent + baseline = silent no-op (no timer armed)
    gg.simHonour("empty")
    lua("ResetDifficultyProbe('sim')")
    gg.simTick(20000)
    check("tier baseline for strip tests", lua("difficultyTier()") == "baseline")
    gg.simHas("hum1", "HEALTHBOOST_HARDCORE", True)
    gg.simResetRemoved()
    lua("stripHardcoreHealthBoost('hum1')")
    check("v4.4 strip: present status stripped even on a baseline reading",
          lua("simRemovedCount()") == 1)
    gg.simHas("hum1", "HEALTHBOOST_HARDCORE", False)
    gg.simResetRemoved()
    t1 = lua("simTimerCount()")
    lua("stripHardcoreHealthBoost('hum1')")
    check("v4.4 strip: baseline + absent = silent no-op (no timer)",
          lua("simRemovedCount()") == 0 and lua("simTimerCount()") == t1)

    # ---- summary ---------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", [f[0] for f in failed])
        sys.exit(1)


if __name__ == "__main__":
    main()
