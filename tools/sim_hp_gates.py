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
  - obs 027-10 applyHumanoidHpGuard: permanent StatusImmunity guard on humanoids only,
    HasApplied settling dedup, leased transient race-read retries with stale-callback
    rejection, bounded read-only verification (never RemoveStatus), and the SpawnNames +
    probed-ledger load sweep with realtime backend retries and stale-entity filtering;
    packed guard wiring and ownership-gated discovery checks
  - obs047 applyShadowCurseGuard: exact SCL_ matching, permanent five-status immunity,
    active/applied dedup, no RemoveStatus, bounded 500 ms/2 s verification with at most
    one repair apply, read/apply failure handling, packed boost coverage and all three
    gameplay spawn-site wirings
  - parse check of the modified Chaos.lua / Wild.lua / Nemesis.lua (load() only)

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_hp_gates.py [Common.lua path] [CHAOS_Boosts.txt path]
       (defaults: repo working-tree copies; pass paths to test branch/mutation copies)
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
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOSTS_TARGET = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO_ROOT,
    "mods/chaos-reinforcements/Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Boosts.txt")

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
Ext.Entity.Get = function (guid) return SIM.entities[guid] end
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end

-- mock world: SIM drives what the engine reports
SIM = { honour = "row", players = {}, levels = {}, races = {}, has = {},
        appliedStatus = {}, dead = {}, entities = {}, backend = "modvar" }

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
Osi.HasAppliedStatus = function (guid, status)
    return SIM.appliedStatus[guid .. "|" .. status] and 1 or 0
end
Osi.IsDead = function (guid)
    return SIM.dead[guid] and 1 or 0
end
Osi.ApplyStatus = function (guid, status, duration, force, cause)
    rec.applied[#rec.applied + 1] = { guid = guid, status = status,
        duration = duration, force = force, cause = cause }
    -- Live 027-10b: HasAppliedStatus becomes 1 before HasActiveStatus settles.
    SIM.appliedStatus[guid .. "|" .. status] = true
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
function simApplied(guid, status, v) SIM.appliedStatus[guid .. "|" .. status] = v end
function simDead(guid, v) SIM.dead[guid] = v end
function simEntity(guid, present) SIM.entities[guid] = present and { guid = guid } or nil end
function simBackend(v) SIM.backend = v end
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


def logtext():
    value = g().rec.files["ChaosReinforcements.log"]
    return "" if value is None else str(value)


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
    # Obs031 adds three natural neutral-pool aliases that previously missed both.
    race_aliases = (
        "Elf_WoodElf", "Drow_LolthSworn", "HalfElf_High", "HalfElf_Drow",
        "Gnome_Deep", "Gnome_Rock", "Dragonborn_Gold",
        "Tiefling_Asmodeus", "Tiefling_Mephistopeles",
        "Dwarf_GoldHill", "Elf_HighElf", "Halfling_Lightfoot",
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
    for race, donor in (("Dwarf_GoldHill", "dwarf"), ("Elf_HighElf", "elf"),
                        ("Halfling_Lightfoot", "halfling")):
        check(f"dominantRaceKey keeps {race} on the existing {donor} team race",
              lua("dominantRaceKey({{race='" + race + "'},{race='" + race +
                  "'},{race='Human'}})") == donor)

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

    # ---- v4.4/v4.7: levelBudgetFactor overlay (host<5 x0.75, 5+ x1; v4.4's second -----
    # ---- <lvl8 overlay removed in v4.7) ----------------------------------------------
    for base, want in ((1, 0.75), (4, 0.75), (5, 1.0), (7, 1.0), (8, 1.0), (12, 1.0)):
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

    for race in ("Dwarf_GoldHill", "Elf_HighElf", "Halfling_Lightfoot"):
        guid = "honour-" + race
        gg.simRace(guid, race)
        gg.simHas(guid, "CHAOS_HONOUR_BOOST", False)
        gg.simResetApplied()
        lua(f"applyHonourBoost('{guid}')")
        check(f"{race} skips the honour boost instead of failing open",
              gg.simAppliedCount() == 0, f"applied {gg.simAppliedCount()}")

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

    # ---- v4.4 obs 027-10: mobIsHumanoid / permanent immunity guard -------------------
    check("mobIsHumanoid hint=true", lua("mobIsHumanoid('x', true)") is True)
    gg.simRace("h1", "Human")
    check("mobIsHumanoid race Human", lua("mobIsHumanoid('h1')") is True)
    gg.simRace("w1", "Wolf")
    check("mobIsHumanoid race Wolf = false", lua("mobIsHumanoid('w1')") is not True)
    check("mobIsHumanoid unknown race fails open = false",
          lua("mobIsHumanoid('nobody')") is not True)

    guard_available = lua("type(applyHumanoidHpGuard)") == "function"
    sweep_available = lua("type(SweepHumanoidHpGuards)") == "function"
    check("applyHumanoidHpGuard exists (pre-fix discriminator)", guard_available)
    check("SweepHumanoidHpGuards exists (pre-fix discriminator)", sweep_available)
    common_src = open(TARGET, encoding="utf-8").read()
    check("load work migrates remembered humanoids",
          "pcall(SweepHumanoidHpGuards, \"load\")" in common_src)
    check("combat discovery guards ONLY our tagged spawns",
          "if isOurs(g) then applyHumanoidHpGuard(g, t == \"Humanoid\") end" in chaos_src)
    boosts_path = BOOSTS_TARGET
    boosts_src = open(boosts_path, encoding="utf-8").read()
    check("packed guard uses the proven StatusImmunity boost",
          re.search(r'new entry "CHAOS_HUMANOID_HP_GUARD".*?using "DIFFICULTY".*?'
                    r'data "Boosts" "StatusImmunity\(HEALTHBOOST_HARDCORE\)"',
                    boosts_src, re.S) is not None)

    if not guard_available:
        check("pre-fix discriminator: humanoid receives guard instead of RemoveStatus", False)
        check("pre-fix discriminator: bounded readback verification exists", False)
    else:
        # Humanoid with hardcore present: one permanent guard application, no removal,
        # and one realtime readback. The stub models live HasApplied before HasActive.
        gg.simRace("guardhum", "Human")
        gg.simHas("guardhum", "HEALTHBOOST_HARDCORE", True)
        gg.simResetApplied()
        gg.simResetRemoved()
        t0 = lua("simTimerCount()")
        lua("applyHumanoidHpGuard('guardhum')")
        check("humanoid receives CHAOS_HUMANOID_HP_GUARD",
              gg.simAppliedCount() == 1
              and gg.simLastAppliedStatus() == "CHAOS_HUMANOID_HP_GUARD",
              f"applied={gg.simAppliedCount()} status={gg.simLastAppliedStatus()}")
        check("guard application is permanent and self-caused",
              lua("rec.applied[#rec.applied].duration") == -1
              and lua("rec.applied[#rec.applied].force") == 1
              and lua("rec.applied[#rec.applied].cause") == "guardhum")
        check("guard never calls RemoveStatus and arms one +500ms readback",
              lua("simRemovedCount()") == 0 and lua("simTimerCount()") == t0 + 1
              and lua("rec.timers[#rec.timers].kind") == "realtime"
              and lua("rec.timers[#rec.timers].ms") == 500)

        # A second call while the first is settling must not stack another guard.
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardhum')")
        check("HasAppliedStatus prevents duplicate application while settling",
              gg.simAppliedCount() == 0)
        gg.simHas("guardhum", "CHAOS_HUMANOID_HP_GUARD", True)
        gg.simHas("guardhum", "HEALTHBOOST_HARDCORE", False)
        gg.simApplied("guardhum", "HEALTHBOOST_HARDCORE", False)
        lua("rec.timers[#rec.timers].fn()")
        check("readback verifies guard active + hardcore absent",
              "humanoid HP guard verified:" in logtext()
              and "guardhum" in logtext())
        check("successful verification still performs zero removals",
              lua("simRemovedCount()") == 0)

        # Live race alias and explicit CHAOST hint both route through the same guard.
        gg.simRace("guardhalfelf", "HalfElf_High")
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardhalfelf')")
        check("HalfElf_High alias receives the guard",
              gg.simAppliedCount() == 1
              and gg.simLastAppliedStatus() == "CHAOS_HUMANOID_HP_GUARD")
        for race in ("Dwarf_GoldHill", "Elf_HighElf", "Halfling_Lightfoot"):
            guid = "guard-" + race
            gg.simRace(guid, race)
            gg.simResetApplied()
            lua(f"applyHumanoidHpGuard('{guid}')")
            check(f"{race} alias receives the humanoid HP guard",
                  gg.simAppliedCount() == 1
                  and gg.simLastAppliedStatus() == "CHAOS_HUMANOID_HP_GUARD",
                  f"applied={gg.simAppliedCount()} status={gg.simLastAppliedStatus()}")
        gg.simRace("guardhint", "Wolf")
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardhint', true)")
        check("explicit CHAOST humanoid hint wins over race read",
              gg.simAppliedCount() == 1)

        # Monsters and unknown races retain the old fail-open behavior.
        gg.simRace("guardwolf", "Wolf")
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardwolf')")
        check("monster receives no guard", gg.simAppliedCount() == 0)
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardunknown')")
        check("unknown race fails open without an immediate guard", gg.simAppliedCount() == 0)

        # A transient fresh-spawn GetRace failure gets two bounded retries; a readable
        # non-humanoid/unmapped race does not enter the retry path at all.
        gg.simRace("guardunmapped", "UnmappedRace")
        gg.simResetApplied()
        t_unmapped = lua("simTimerCount()")
        lua("applyHumanoidHpGuard('guardunmapped')")
        check("readable unmapped race fails open without retry",
              gg.simAppliedCount() == 0 and lua("simTimerCount()") == t_unmapped)
        gg.simResetApplied()
        t_transient = lua("simTimerCount()")
        lua("applyHumanoidHpGuard('guardtransient')")   # GetRace throws: unknown
        check("transient race failure arms +500ms retry without ApplyStatus",
              gg.simAppliedCount() == 0 and lua("simTimerCount()") == t_transient + 1
              and lua("rec.timers[#rec.timers].ms") == 500)
        gg.simRace("guardtransient", "Human")
        lua("rec.timers[#rec.timers].fn()")
        check("transient race failure applies the guard once race becomes readable",
              gg.simAppliedCount() == 1
              and gg.simLastAppliedStatus() == "CHAOS_HUMANOID_HP_GUARD")
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardnever')")
        lua("rec.timers[#rec.timers].fn()")           # first retry, still unknown
        t_never = lua("simTimerCount()")
        check("persistent race failure arms exactly one +2s second retry",
              gg.simAppliedCount() == 0
              and lua("rec.timers[#rec.timers].ms") == 2000)
        lua("rec.timers[#rec.timers].fn()")           # second retry, still unknown
        check("persistent race failure stops and logs fail-open",
              gg.simAppliedCount() == 0 and lua("simTimerCount()") == t_never
              and "race still unreadable after two retries" in logtext())

        # A lost callback must not suppress the guid forever. The lease also rejects the
        # stale callback after a newer retry has been armed (no extra +2s timer).
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardlease')")
        old_retry = lua("rec.timers[#rec.timers].fn")
        t_lease = lua("simTimerCount()")
        lua("applyHumanoidHpGuard('guardlease')")   # same lease: no duplicate timer
        check("pending race retry dedupes within its lease",
              lua("simTimerCount()") == t_lease)
        gg.simTick(11000)
        lua("applyHumanoidHpGuard('guardlease')")   # expired lease: re-arm
        check("lost race callback gets a fresh lease after 10s",
              lua("simTimerCount()") == t_lease + 1
              and "race-retry lease expired; re-arming" in logtext())
        t_stale = lua("simTimerCount()")
        old_retry()                                   # stale token: must be a no-op
        check("stale race callback cannot arm another retry",
              lua("simTimerCount()") == t_stale)
        gg.simRace("guardlease", "Human")
        lua("rec.timers[#rec.timers].fn()")           # current token: apply now
        check("current race retry applies after lease recovery",
              gg.simAppliedCount() == 1
              and gg.simLastAppliedStatus() == "CHAOS_HUMANOID_HP_GUARD")

        # Difficulty is irrelevant: baseline/absent still gets the cheap permanent guard.
        gg.simHonour("empty")
        lua("ResetDifficultyProbe('sim')")
        gg.simTick(20000)
        gg.simRace("guardbaseline", "Human")
        gg.simHas("guardbaseline", "HEALTHBOOST_HARDCORE", False)
        gg.simResetApplied()
        lua("applyHumanoidHpGuard('guardbaseline')")
        check("baseline + absent still receives the guard",
              gg.simAppliedCount() == 1
              and gg.simLastAppliedStatus() == "CHAOS_HUMANOID_HP_GUARD")

        # Failed readbacks retry once only, then warn. No removal loop is hidden here.
        gg.simRace("guardlate", "Human")
        gg.simResetApplied()
        gg.simResetRemoved()
        lua("applyHumanoidHpGuard('guardlate')")
        gg.simHas("guardlate", "CHAOS_HUMANOID_HP_GUARD", True)
        gg.simHas("guardlate", "HEALTHBOOST_HARDCORE", True)
        gg.simApplied("guardlate", "HEALTHBOOST_HARDCORE", True)
        t1 = lua("simTimerCount()")
        lua("rec.timers[#rec.timers].fn()")
        check("failed first readback arms exactly one +2s retry",
              lua("simTimerCount()") == t1 + 1
              and lua("rec.timers[#rec.timers].ms") == 2000)
        t2 = lua("simTimerCount()")
        lua("rec.timers[#rec.timers].fn()")
        check("second failed readback warns and stops",
              lua("simTimerCount()") == t2
              and "humanoid HP guard WARNING: not verified after two readbacks:" in logtext())
        check("bounded verification never removes the status",
              lua("simRemovedCount()") == 0)

    if sweep_available:
        LUA.execute("""rec.modvars.SpawnNames = {
            sweephum = 'Human Fighter', sweepwolf = 'Wolf', sweepdead = 'Dead Human' }
        LedgerBackend = function () return SIM.backend end
        LedgerRead = function (name)
            if name == "ChaosLeakedGear" then
                return true, { "item-1|sweephum", "item-2|gearhum", "item-3|sweepwolf",
                    "item-stale|staleguid" }
            elseif name == "ChaosLeaderNames" then
                return true, { "leaderhum|Leader Name" }
            elseif name == "ChaosGroups" then
                return true, { "1|1|0|0,0,0|grouphum,sweephum,sweepwolf" }
            end
            return true, {}
        end""")
        for guid in ("sweephum", "gearhum", "leaderhum", "grouphum", "sweepdead", "staleguid"):
            gg.simRace(guid, "Human")
        gg.simRace("sweepwolf", "Wolf")
        for guid in ("sweephum", "gearhum", "leaderhum", "grouphum", "sweepwolf", "sweepdead"):
            gg.simEntity(guid, True)   # staleguid deliberately has no entity
        gg.simDead("sweepdead", True)
        gg.simResetApplied()
        t_sweep = lua("simTimerCount()")
        lua("SweepHumanoidHpGuards('sim')")
        applied_guids = {lua(f"rec.applied[{i}].guid")
                         for i in range(1, gg.simAppliedCount() + 1)}
        check("load sweep unions all ledgers and guards each live humanoid once",
              applied_guids == {"sweephum", "gearhum", "leaderhum", "grouphum"}
              and gg.simAppliedCount() == 4, f"guids={sorted(applied_guids)}")
        check("load sweep excludes monsters, corpses, stale rows and duplicates",
              "sweepwolf" not in applied_guids and "sweepdead" not in applied_guids
              and "staleguid" not in applied_guids
              and lua("simTimerCount()") == t_sweep + 4   # only four verification timers
              and lua("simRemovedCount()") == 0)

        # Backend recovery happens on a REALTIME retry, not a lost game-clock timer.
        LUA.execute("""rec.modvars.SpawnNames = {}
        SIM.backend = nil
        LedgerRead = function (name)
            if name == "ChaosLeakedGear" then return true, { "item|recoveryhum" } end
            return true, {}
        end""")
        gg.simRace("recoveryhum", "Human")
        gg.simEntity("recoveryhum", True)
        gg.simResetApplied()
        lua("SweepHumanoidHpGuards('backend-recovery', 1)")
        check("undecided backend arms a 3s realtime sweep retry",
              lua("rec.timers[#rec.timers].kind") == "realtime"
              and lua("rec.timers[#rec.timers].ms") == 3000
              and gg.simAppliedCount() == 0)
        gg.simBackend("modvar")
        lua("rec.timers[#rec.timers].fn()")
        check("backend recovery applies the guard on the retry",
              gg.simAppliedCount() == 1
              and lua("rec.applied[#rec.applied].guid") == "recoveryhum")

        # Persistent undecided backend: three retries, then an explicit fallback log.
        LUA.execute("""SIM.backend = nil
        LedgerRead = function () return true, {} end""")
        t_backend = lua("simTimerCount()")
        lua("SweepHumanoidHpGuards('backend-stuck', 1)")
        lua("rec.timers[#rec.timers].fn()")   # attempt 2 -> retry 2
        lua("rec.timers[#rec.timers].fn()")   # attempt 3 -> retry 3
        lua("rec.timers[#rec.timers].fn()")   # attempt 4 -> stop
        check("persistent backend failure stops after three realtime retries",
              lua("simTimerCount()") == t_backend + 3
              and "ledger backend still undecided; probed ledgers skipped" in logtext()
              and gg.simAppliedCount() == 1)   # only the earlier recovery application
    else:
        check("pre-fix discriminator: load sweep behavior", False)

    # ---- obs047: Act 2 Shadow Curse immunity guard -----------------------------
    # Offline proof covers the real helper's decisions and the packed immunity list.
    # Engine clearance/reapplication prevention remains an explicit live-test item.
    scl_guard_available = lua("type(applyShadowCurseGuard)") == "function"
    check("applyShadowCurseGuard exists (pre-fix discriminator)", scl_guard_available)
    curse_statuses = ("SCL_SHADOW_CURSE", "SCL_SHADOW_CURSE_1", "SCL_SHADOW_CURSE_2",
                      "SCL_SHADOW_CURSE_3", "SCL_SHADOW_CURSE_4")
    guard_match = re.search(r'new entry "CHAOS_SCL_CURSE_GUARD"(.*?)(?=\r?\nnew entry |\Z)',
                            boosts_src, re.S)
    check("packed CHAOS_SCL_CURSE_GUARD status exists", guard_match is not None)
    guard_block = guard_match.group(1) if guard_match else ""
    boost_lines = re.findall(r'data "Boosts" "([^"]*)"', guard_block)
    check("SCL guard has exactly one Boosts row", len(boost_lines) == 1,
          f"rows={len(boost_lines)}")
    curse_boosts = boost_lines[0] if boost_lines else ""
    for status in curse_statuses:
        check(f"packed SCL guard immunizes {status}",
              f"StatusImmunity({status})" in curse_boosts)
    check("packed SCL guard has exactly the five targeted immunities",
          curse_boosts.count("StatusImmunity(") == 5,
          f"count={curse_boosts.count('StatusImmunity(')}")
    check("packed SCL guard leaves area/undead/moonshield/tag mechanics untouched",
          all(token not in curse_boosts for token in
              ("SCL_AREA", "UNDEAD", "MOONSHIELD", "ACT2_SHADOW_CURSE_IMMUNE")))
    check("packed SCL guard preserves proven hidden-flag inheritance",
          'using "DIFFICULTY"' in guard_block
          and 'data "StatusPropertyFlags"' not in guard_block)

    wiring = {"Chaos.lua": ("created", chaos_src)}
    for name in ("Wild.lua", "Nemesis.lua"):
        path = os.path.join(os.path.dirname(TARGET) if os.path.isabs(TARGET) else LUA_DIR, name)
        src = open(path, encoding="utf-8").read() if os.path.isfile(path) else ""
        wiring[name] = ("mob", src)
    for name, (var, src) in wiring.items():
        needle = f"applyShadowCurseGuard({var}, currentLevel)"
        check(f"{name} gameplay spawn applies the SCL guard exactly once",
              src.count(needle) == 1, f"count={src.count(needle)}")
        pos = src.find(needle)
        if name == "Chaos.lua":
            later = src.find("Osi.SetHostileAndEnterCombat", pos) if pos >= 0 else -1
            check("Chaos.lua applies the guard before hostility", pos >= 0 and later > pos)
        else:
            later = src.find("Osi.AppearAtPosition", pos) if pos >= 0 else -1
            check(f"{name} applies the guard before placement", pos >= 0 and later > pos)

    if not scl_guard_available:
        check("pre-fix discriminator: SCL spawn receives the immunity guard", False)
        check("pre-fix discriminator: non-SCL spawn remains untouched", False)
    else:
        # Level matching is exact and case-sensitive; near-misses must not leak the guard.
        for index, (label, literal) in enumerate((
                ("WLD", "'WLD_Main_A'"), ("tutorial", "'TUT_Test'"),
                ("missing underscore", "'SCL'"), ("prefixed", "'XSCL_Main_A'"),
                ("lowercase", "'scl_main_a'"), ("nil", "nil"))):
            gg.simResetApplied()
            gg.simResetRemoved()
            result = lua(f"applyShadowCurseGuard('scl-off-{index}', {literal})")
            check(f"non-SCL {label} is a no-op",
                  result is False and gg.simAppliedCount() == 0
                  and lua("simRemovedCount()") == 0)

        # Existing active/applied curse rows must not suppress protection. The stub does
        # not pretend to prove engine clearance; it verifies the real helper still applies
        # the packed immunity guard and never takes the unsafe RemoveStatus route.
        gg.simHas("sclmob", "SCL_SHADOW_CURSE_4", True)
        gg.simApplied("sclmob", "SCL_SHADOW_CURSE", True)
        gg.simResetApplied()
        gg.simResetRemoved()
        t_scl = lua("simTimerCount()")
        result = lua("applyShadowCurseGuard('sclmob', 'SCL_Main_A')")
        check("SCL spawn with existing curse receives one guard",
              result is True and gg.simAppliedCount() == 1
              and gg.simLastAppliedStatus() == "CHAOS_SCL_CURSE_GUARD",
              f"result={result} applied={gg.simAppliedCount()}")
        check("SCL guard is permanent and self-caused",
              lua("rec.applied[#rec.applied].duration") == -1
              and lua("rec.applied[#rec.applied].force") == 1
              and lua("rec.applied[#rec.applied].cause") == "sclmob")
        check("SCL guard uses no RemoveStatus and arms one +500ms readback",
              lua("simRemovedCount()") == 0 and lua("simTimerCount()") == t_scl + 1
              and lua("rec.timers[#rec.timers].kind") == "realtime"
              and lua("rec.timers[#rec.timers].ms") == 500)
        result = lua("applyShadowCurseGuard('sclmob', 'SCL_Main_A')")
        check("HasAppliedStatus suppresses a duplicate settling guard",
              result is False and gg.simAppliedCount() == 1)
        gg.simApplied("sclmob", "CHAOS_SCL_CURSE_GUARD", False)
        gg.simHas("sclmob", "CHAOS_SCL_CURSE_GUARD", True)
        result = lua("applyShadowCurseGuard('sclmob', 'SCL_Main_A')")
        check("HasActiveStatus suppresses a duplicate active guard",
              result is False and gg.simAppliedCount() == 1)

        # Successful first readback: guard active/applied and every curse route absent.
        gg.simHas("sclmob", "SCL_SHADOW_CURSE_4", False)
        gg.simApplied("sclmob", "SCL_SHADOW_CURSE", False)
        gg.simApplied("sclmob", "CHAOS_SCL_CURSE_GUARD", True)
        gg.simHas("sclmob", "CHAOS_SCL_CURSE_GUARD", True)
        log_mark = len(logtext())
        t_verified = lua("simTimerCount()")
        lua("rec.timers[#rec.timers].fn()")
        check("first readback verifies guard and all five curse statuses absent",
              "scl curse guard verified:" in logtext()[log_mark:]
              and "sclmob" in logtext()[log_mark:]
              and lua("simTimerCount()") == t_verified
              and lua("simRemovedCount()") == 0)

        gg.simResetApplied()
        nil_result = lua("applyShadowCurseGuard(nil, 'SCL_Main_A')")
        empty_result = lua("applyShadowCurseGuard('', 'SCL_Main_A')")
        check("missing GUIDs never apply the guard",
              nil_result is False and empty_result is False and gg.simAppliedCount() == 0)

        # Status-read failures must not disable a beneficial guard; apply failures are
        # contained and logged rather than escaping into the spawn path.
        LUA.execute("""originalSclHasApplied = Osi.HasAppliedStatus
        originalSclHasActive = Osi.HasActiveStatus
        Osi.HasAppliedStatus = function () error('sim applied-read failure') end
        Osi.HasActiveStatus = function () error('sim active-read failure') end""")
        gg.simResetApplied()
        result = lua("applyShadowCurseGuard('scl-read-fail', 'SCL_Main_A')")
        LUA.execute("""Osi.HasAppliedStatus = originalSclHasApplied
        Osi.HasActiveStatus = originalSclHasActive""")
        check("status-read failures still allow the protective guard",
              result is True and gg.simAppliedCount() == 1
              and gg.simLastAppliedStatus() == "CHAOS_SCL_CURSE_GUARD")
        t_apply_fail = lua("simTimerCount()")
        LUA.execute("""originalSclApply = Osi.ApplyStatus
        Osi.ApplyStatus = function () error('sim apply failure') end""")
        gg.simResetApplied()
        result = lua("applyShadowCurseGuard('scl-apply-fail', 'SCL_Main_A')")
        LUA.execute("Osi.ApplyStatus = originalSclApply")
        check("apply failure is contained, logged, and arms no timer",
              result is False and gg.simAppliedCount() == 0
              and lua("simTimerCount()") == t_apply_fail
              and "scl curse guard apply threw" in logtext())

        # Confirmed absent guard: one repair apply, then a successful final read.
        gg.simResetApplied()
        lua("applyShadowCurseGuard('scl-repair', 'SCL_Main_A')")
        gg.simApplied("scl-repair", "CHAOS_SCL_CURSE_GUARD", False)
        gg.simHas("scl-repair", "CHAOS_SCL_CURSE_GUARD", False)
        log_mark = len(logtext())
        lua("rec.timers[#rec.timers].fn()")
        check("confirmed missing guard gets exactly one repair apply",
              gg.simAppliedCount() == 2
              and lua("rec.timers[#rec.timers].ms") == 2000
              and "scl curse guard repair apply sent" in logtext()[log_mark:])
        gg.simHas("scl-repair", "CHAOS_SCL_CURSE_GUARD", True)
        log_mark = len(logtext())
        t_repair_final = lua("simTimerCount()")
        lua("rec.timers[#rec.timers].fn()")
        check("repair final read verifies and stops without another apply",
              gg.simAppliedCount() == 2 and lua("simTimerCount()") == t_repair_final
              and "scl curse guard verified:" in logtext()[log_mark:])

        # Guard active but a damaging stack is still present: one repair is allowed.
        gg.simResetApplied()
        lua("applyShadowCurseGuard('scl-curse-repair', 'SCL_Main_A')")
        gg.simHas("scl-curse-repair", "CHAOS_SCL_CURSE_GUARD", True)
        gg.simHas("scl-curse-repair", "SCL_SHADOW_CURSE_4", True)
        lua("rec.timers[#rec.timers].fn()")
        check("confirmed curse presence triggers one repair despite active guard",
              gg.simAppliedCount() == 2 and lua("rec.timers[#rec.timers].ms") == 2000)
        gg.simHas("scl-curse-repair", "SCL_SHADOW_CURSE_4", False)
        lua("rec.timers[#rec.timers].fn()")
        check("curse repair final read stops at two total applies",
              gg.simAppliedCount() == 2)

        # Uncertain reads schedule another read but never a blind duplicate apply.
        gg.simResetApplied()
        lua("applyShadowCurseGuard('scl-uncertain', 'SCL_Main_A')")
        LUA.execute("""originalSclHasApplied = Osi.HasAppliedStatus
        originalSclHasActive = Osi.HasActiveStatus
        Osi.HasAppliedStatus = function () error('sim applied-read failure') end
        Osi.HasActiveStatus = function () error('sim active-read failure') end""")
        lua("rec.timers[#rec.timers].fn()")
        LUA.execute("""Osi.HasAppliedStatus = originalSclHasApplied
        Osi.HasActiveStatus = originalSclHasActive""")
        check("uncertain first read does not blindly reapply",
              gg.simAppliedCount() == 1 and lua("rec.timers[#rec.timers].ms") == 2000)
        gg.simHas("scl-uncertain", "CHAOS_SCL_CURSE_GUARD", True)
        log_mark = len(logtext())
        lua("rec.timers[#rec.timers].fn()")
        check("uncertain read recovers on the final read without repair",
              gg.simAppliedCount() == 1
              and "scl curse guard verified:" in logtext()[log_mark:])

        # Persistent absence warns on the second read and stops: two applies maximum.
        gg.simResetApplied()
        lua("applyShadowCurseGuard('scl-warn', 'SCL_Main_A')")
        gg.simApplied("scl-warn", "CHAOS_SCL_CURSE_GUARD", False)
        gg.simHas("scl-warn", "CHAOS_SCL_CURSE_GUARD", False)
        lua("rec.timers[#rec.timers].fn()")   # first read -> one repair
        gg.simApplied("scl-warn", "CHAOS_SCL_CURSE_GUARD", False)
        gg.simHas("scl-warn", "CHAOS_SCL_CURSE_GUARD", False)
        log_mark = len(logtext())
        t_warning = lua("simTimerCount()")
        lua("rec.timers[#rec.timers].fn()")   # final read -> WARNING, no third apply/timer
        check("persistent failure warns and stops after two reads/applies",
              gg.simAppliedCount() == 2 and lua("simTimerCount()") == t_warning
              and "scl curse guard WARNING: not verified after two readbacks:" in logtext()[log_mark:])

        # Dead actors are left to ordinary corpse/cleanup handling.
        gg.simResetApplied()
        lua("applyShadowCurseGuard('scl-dead', 'SCL_Main_A')")
        gg.simDead("scl-dead", True)
        t_dead = lua("simTimerCount()")
        lua("rec.timers[#rec.timers].fn()")
        check("dead actor verification stops without repair or another timer",
              gg.simAppliedCount() == 1 and lua("simTimerCount()") == t_dead)

    # ---- summary ---------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", [f[0] for f in failed])
        sys.exit(1)


if __name__ == "__main__":
    main()
