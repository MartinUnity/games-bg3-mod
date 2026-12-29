"""Offline check of the v3.103 difficulty probe (Common.lua difficultyTier/ProbeDifficulty).

Why: obs #013 — an Honour-mode session printed `encounter draw: second wave 10% (band 0-10%,
difficulty baseline)`. Every captured log since v3.74 says `difficulty probe: baseline`: the probe
ran INSIDE the SessionLoaded handler (+4 s), where Osiris DB reads are refused ("Attempted to read
Osiris database in restricted context", Probe.lua), and `DB_HonorMode_Enabled` is not written until
the vanilla GLO_HonorMode goal reacts to `LevelLoaded` (~10 s later) — the answer was then cached
for the whole session. The fallback half was wrong too: it tested HEALTHBOOST_HARDCORE on the HOST,
and `_Hero` (every player character) replaces `_Base`'s DifficultyStatuses, so players never carry it.

This drives the real Common.lua against a mock world: a refused read, an honour fact that only
appears with the level, a hard status that only sits on mobs, a host that carries the status
anyway (must NOT read as tactician), and (obs 027-10) authoritative ruleset evidence when every
CHAOST humanoid is immunity-guarded and no mob carries the hard status. Legacy fallback sections
remain unchanged.

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_difficulty_probe.py [Common.lua path]
"""
import sys
import lupa

TARGET = (sys.argv[1] if len(sys.argv) > 1 else
          "mods/chaos-reinforcements/Mods/ChaosReinforcements/"
          "ScriptExtender/Lua/Server/Common.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, timers = {}, events = { all = {} }, osiris = {}, modvars = {}, deleted = {},
        commands = {}, reads = 0, clock = 1000 }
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

-- mock world: SIM drives what the engine reports; `rec.reads` counts Osiris DB reads so the
-- "never read at SessionLoaded" rule is checkable, not just asserted in a comment.
SIM = { honour = "throw", players = {}, combat = {}, hard = {},
        ruleset = { available = false, raw = "STATUS_EASY", hard = 0, honour = 0 } }

Osi = proxy()
Osi.GetHostCharacter = function () return "host-guid" end
Osi.GetPosition = function () return nil end
Osi.IsDestroyed = function () return 0 end
Osi.IsInInventory = function () return 0 end
Osi.RequestDelete = function (guid) rec.deleted[#rec.deleted + 1] = guid end
Osi.DB_HonorMode_Enabled = {
    Get = function ()
        rec.reads = rec.reads + 1
        if SIM.honour == "throw" then
            error("Attempted to read Osiris database in restricted context")
        elseif SIM.honour == "row" then
            return { [1] = { Enabled = 1 } }
        end
        return {}
    end,
}
Osi.GetRulesetModifierString = function ()
    if not SIM.ruleset.available then return nil end
    return SIM.ruleset.raw
end
Osi.CheckRulesetModifierString = function (_, value)
    if not SIM.ruleset.available then return nil end
    if value == "STATUS_HARD" and SIM.ruleset.hard == 1 then return 1 end
    return 0
end
Osi.CheckRulesetModifierBool = function (_, value)
    if not SIM.ruleset.available then return nil end
    if value == 1 and SIM.ruleset.honour == 1 then return 1 end
    return 0
end
Osi.DB_Players = { Get = function () return SIM.players end }
Osi.DB_Is_InCombat = { Get = function () return SIM.combat end }
Osi.HasActiveStatus = function (guid, status)
    rec.statusreads = (rec.statusreads or 0) + 1
    if status ~= "HEALTHBOOST_HARDCORE" then return 0 end
    for _, g in ipairs(SIM.hard) do if g == guid then return 1 end end
    return 0
end

-- helpers the python side drives
function simHonour(v) SIM.honour = v end
function simRuleset(available, raw, hard, honour)
    SIM.ruleset.available = available
    SIM.ruleset.raw = raw
    SIM.ruleset.hard = hard
    SIM.ruleset.honour = honour
end
function simList(slot, ...) SIM[slot] = { ... } end
function simTick(ms) rec.clock = rec.clock + ms end
function simFireSessionLoaded()
    for _, fn in ipairs(rec.events.all) do fn() end
end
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
    g.rec.deleted = LUA.eval("{}")
    g.rec.commands = LUA.eval("{}")
    g.rec.events = LUA.eval("{ all = {} }")
    g.rec.reads = 0
    src = open(TARGET, encoding="utf-8").read()
    fn = LOAD(src)
    assert fn is not None, "Common.lua does not parse"
    fn()


def g():
    return LUA.globals()


def logtext():
    v = g().rec.files["ChaosReinforcements.log"]
    return "" if v is None else str(v)


def session_loaded():
    g().simFireSessionLoaded()


def reset():
    """emulate a save load: the tier belongs to the save, so the probe forgets it"""
    g().ResetDifficultyProbe("sim")


def tier():
    return str(LUA.eval("difficultyTier()"))


def profile(field):
    return LUA.eval("diffProfile()." + field)


def evidence():
    return str(LUA.eval("difficultyEvidence()"))


def timers():
    t = g().rec.timers
    return [t[i] for i in range(1, len(t) + 1)]


def fire_last_timer():
    timers()[-1]["fn"]()


def cmd(name, arg=""):
    g().rec.commands[name](arg)


def main():
    LUA.execute(PRELUDE)
    check("Common.lua parses", LOAD(open(TARGET, encoding="utf-8").read()) is not None)

    print("\n== A. what the load wires up ==")
    boot()
    check("SessionLoaded subscriber registered", g().rec.events["SessionLoaded"] is not None)
    lgs = g().rec.osiris["LevelGameplayStarted"]
    check("LevelGameplayStarted listener registered (arity 2)",
          lgs is not None and lgs["arity"] == 2, lgs)
    check("the probe command is registered", "chaos_diff" in g().rec.commands,
          list(g().rec.commands.keys()))
    check("nothing probes at module load", "difficulty:" not in logtext(), logtext())

    print("\n== B. SessionLoaded must not touch Osiris (the obs #013 bug) ==")
    simHonour = g().simHonour
    simList = g().simList
    simRuleset = g().simRuleset
    simTick = g().simTick
    g().rec.reads = 0
    session_loaded()
    check("the load handler performs zero DB reads", g().rec.reads == 0, g().rec.reads)
    check("the ledger pass still hangs off it (timer armed, not run)",
          len(timers()) == 1 and timers()[0]["kind"] == "realtime", timers())
    check("it says the probe is deferred", "probe deferred" in logtext(), logtext())
    check("a restricted-context read reads as baseline + names the cause",
          tier() == "baseline" and "refused" in evidence(), evidence())

    print("\n== C. the honour fact arrives with the level ==")
    simHonour("row")
    g().rec.osiris["LevelGameplayStarted"]["fn"]("level", "guid")
    fire_last_timer()
    check("the level-up trigger finds honour", "difficulty: honour (LevelGameplayStarted+3s)"
          in logtext(), logtext())
    check("the honour ladder is live: ceiling 30", profile("ceiling") == 30,
          profile("ceiling"))
    check("the honour ladder is live: cooldownBudget 30", profile("cooldownBudget") == 30,
          profile("cooldownBudget"))
    check("the honour ladder is live: extra dice 2", profile("extraDice") == 2,
          profile("extraDice"))
    reads_before = g().rec.reads
    g().rec.osiris["LevelGameplayStarted"]["fn"]("level2", "guid2")
    fire_last_timer()
    check("a positive tier is sticky: later level starts do not re-probe",
          tier() == "honour" and g().rec.reads == reads_before, g().rec.reads)
    check("the evidence line names the honour row", "DB_HonorMode_Enabled has 1 row(s)"
          in evidence(), evidence())

    print("\n== D. tactician = the hard status on a MOB ==")
    reset()
    simHonour("empty")
    simList("combat", "mob-goblin", "mob-ogre")
    simList("hard", "mob-ogre")
    check("a hard-status mob reads tactician", tier() == "tactician", tier())
    check("the tactician ladder is live: ceiling 20", profile("ceiling") == 20,
          profile("ceiling"))
    simList("combat")                      # fight over: no subject in reach any more
    check("the hard latch survives a moment with no mobs in reach",
          tier() == "tactician", tier())

    print("\n== E. players never count (the old probe's mistake) ==")
    reset()
    simList("combat")
    simList("hard")
    simList("players", "host-guid")
    simList("combat", "host-guid")         # deliberately impossible in the real game
    simList("hard", "host-guid")
    check("a host carrying HEALTHBOOST_HARDCORE does NOT read as tactician",
          tier() == "baseline", tier() + " | " + evidence())
    check("the host is not even status-checked", "no mob in reach" in evidence(), evidence())

    print("\n== F. a provisional baseline keeps trying (cheaply) ==")
    reset()
    simList("combat")
    simList("hard")
    check("true baseline is reported as baseline", tier() == "baseline", tier())
    reads = g().rec.reads
    tier()
    tier()
    check("the retry is throttled (no probe storm per roll)",
          g().rec.reads == reads, g().rec.reads - reads)
    simTick(20000)
    simList("combat", "mob-wolf")
    simList("hard", "mob-wolf")
    check("after the throttle window a fresh fight heals it", tier() == "tactician", tier())
    check("and the tier change is logged", "difficulty: tactician" in logtext(), logtext())

    print("\n== G. !chaos_diff: force, then back to the probe ==")
    reset()
    simHonour("empty")
    simList("combat")
    simList("hard")
    check("starting clean: baseline", tier() == "baseline", tier())
    cmd("chaos_diff", "honour")
    check("a forced tier wins", tier() == "honour" and profile("ceiling") == 30,
          tier())
    check("the override says so in the evidence", "FORCED honour" in evidence(), evidence())
    cmd("chaos_diff", "auto")
    check("clearing the override does NOT leave the forced tier cached",
          tier() == "baseline", tier() + " | " + evidence())
    simHonour("row")
    simTick(20000)
    check("and the probe then answers for itself", tier() == "honour", tier())

    print("\n== H. ruleset evidence survives an all-guarded CHAOST fight ==")
    simRuleset(False, "STATUS_EASY", 0, 0)   # legacy sections above use the fallback
    reset()
    simHonour("throw")                        # any fallback DB read would be refused
    simList("combat", "chaos-humanoid-1", "chaos-humanoid-2")
    simList("hard")                           # every CHAOST humanoid is immunity-guarded
    simRuleset(True, "STATUS_HARD", 1, 0)
    g().rec.reads = 0
    check("STATUS_HARD ruleset reads tactician with ZERO hard-status mobs",
          tier() == "tactician", tier() + " | " + evidence())
    check("the tactical evidence names the ruleset, not a mob",
          "ruleset CHARACTER_STATS=STATUS_HARD" in evidence(), evidence())
    check("the authoritative ruleset path performs no fallback DB read",
          g().rec.reads == 0, g().rec.reads)

    reset()
    simRuleset(True, "STATUS_HARD", 1, 1)
    check("HONOUR ruleset wins even when the legacy honour DB read is refused",
          tier() == "honour", tier() + " | " + evidence())

    reset()
    simRuleset(True, "STATUS_EASY", 0, 0)
    simList("hard", "chaos-humanoid-1")       # stale/foreign status must not override ruleset
    check("available ruleset is authoritative for a baseline reading too",
          tier() == "baseline", tier() + " | " + evidence())
    simRuleset(False, "STATUS_EASY", 0, 0)

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
