#!/usr/bin/env python3
"""Offline check of the XP-reward probe (Server/XPProbe.lua, feat-xp-probe).

Round 1 (obs044) proved post-spawn swaps do NOT change kill XP (spawn-time
snapshot); round 2 adds the pre-spawn swap mode and the vanilla-template mode.
Drives the REAL XPProbe.lua (loaded after the real Common.lua for log()/
factGuids/probesEnabled and the real TeamTemplates.lua for CHAOS_TEAMS)
against stubbed Osi/Ext and asserts the run sequences:
  gate OFF -> refusal log, no spawn; bad reward/rung -> refusal, no spawn;
  run zero 1 (post) -> CreateAtObject -> settle -> GetStatString -> swap ->
    1-HP -> auto-kill -> XP polls -> RESTORE -> cleanup;
  run zero 1 pre -> swap Sync BEFORE CreateAtObject -> verify -> kill -> restore;
  van zero -> Boar entry swapped before a BOAR_A spawn -> restore to Pack;
  busy guard refuses a second in-flight run; watchdog no-ops after completion.
Also cross-checks the custom reward Guid in XPProbe.lua against the shipped
Public/ChaosReinforcements/Levelmaps/ExperienceRewards.lsx node UUID, and
parse-checks BootstrapServer.lua (the require list that loads the probe).

Timers fire in ascending-ms order (a virtual clock), NOT FIFO: the probe
schedules its 30 s watchdog before the 1 s settle timer, and real
WaitForRealtime fires by delay, not by schedule order.

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_xpprobe.py [lua dir]
       (default: the repo working-tree Server dir; pass a dir to test a branch copy)
"""
import os
import re
import sys

import lupa

DEFAULT_DIR = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
               "ScriptExtender/Lua/Server")
LUA_DIR = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DIR
_cand = [os.path.join(LUA_DIR, "BootstrapServer.lua"),          # flat test dir
         os.path.join(os.path.dirname(LUA_DIR.rstrip("/")), "BootstrapServer.lua")]  # repo layout
BOOTSTRAP = next((c for c in _cand if os.path.isfile(c)), _cand[0])
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LSX = os.path.join(REPO, "mods/chaos-reinforcements/Public/ChaosReinforcements/"
                         "Levelmaps/ExperienceRewards.lsx")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, timers = {}, events = { all = {} }, osiris = {}, modvars = {}, deleted = {},
        commands = {}, reads = 0, clock = 1000, calls = {} }
ModuleUUID = "d5afd252-101b-449b-ae74-c792a73d64ff"

local function proxy()
    return setmetatable({}, { __index = function (t, k)
        local f = function () end
        rawset(t, k, f)
        return f
    end })
end

local function record(name, ...)
    local args = { ... }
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
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end

SIM = { xp = {}, levels = {}, dead = {}, stats = {}, grantOnKill = 20,
        statName = "CHAOST_fighter_brute_L1", entityLive = false }

-- entity stub: Experience component readable for the two known guids only,
-- and only once the sim goes live (Common.lua must load against nil reads,
-- exactly like the despawn-probe prelude)
Ext.Entity = proxy()
Ext.Entity.Get = function (guid)
    record("Entity.Get", guid)
    if not SIM.entityLive then return nil end
    if guid ~= "player-guid" and guid ~= "host-guid" then return nil end
    return { Experience = {
        TotalExperience = SIM.xp[guid] or 0,
        CurrentLevelExperience = 0,
        NextLevelExperience = 100,
    } }
end

-- stats stub: StatEntry tables with a writable XPReward + Sync method
Ext.Stats = proxy()
Ext.Stats.Get = function (name, lvl)
    record("Stats.Get", name)
    return SIM.stats[name]
end

Osi = proxy()
Osi.GetHostCharacter = function () record("GetHostCharacter") return "host-guid" end
Osi.GetPosition = function (guid) record("GetPosition", guid) return 1.0, 2.0, 3.0 end
Osi.GetLevel = function (guid) record("GetLevel", guid) return SIM.levels[guid] or 1 end
Osi.GetStatString = function (guid) record("GetStatString", guid) return SIM.statName end
Osi.GetHitPoints = function (guid) record("GetHitPoints", guid) return 32 end
Osi.IsDead = function (guid) record("IsDead", guid) return SIM.dead[guid] and 1 or 0 end
Osi.CreateAtObject = function (tpl, anchor, a, b, c, d)
    record("CreateAtObject", tpl, anchor, a, b, c, d)
    return "mob-guid"
end
Osi.AppearAtPosition = function (guid, x, y, z, a, b, c, d)
    record("AppearAtPosition", guid, x, y, z) return true
end
Osi.SetCanFight = function (guid, v) record("SetCanFight", guid, v) return true end
Osi.ApplyDamage = function (guid, amount, dtype, src)
    record("ApplyDamage", guid, amount, dtype, src)
    if amount >= 999999 then
        SIM.dead[guid] = true
        -- simulate the engine's kill-XP grant landing on the death tick
        SIM.xp["player-guid"] = (SIM.xp["player-guid"] or 0) + SIM.grantOnKill
    end
    return true
end
Osi.RequestDeleteTemporary = function (guid)
    record("RequestDeleteTemporary", guid)
    SIM.deleted[guid] = true
    return true
end
Osi.DB_HonorMode_Enabled = { Get = function () return {} end }
Osi.DB_Players = { Get = function () return { "player-guid" } end }

MINIBOSS = "206b753f-bc3b-46af-98b9-0c711d98c678"
ZERO = "40806669-8c6b-4068-8bc4-07e4981bb020"
PACK = "c1d87aaa-7548-44da-b9dd-d17b027a3885"

function simResetStats()
    SIM.stats = {
        ["CHAOST_fighter_brute_L1"] = {
            XPReward = MINIBOSS,
            Sync = function (self) record("Stats.Sync", self.XPReward) end,
        },
        ["CHAOST_fighter_brute_L6"] = {
            XPReward = MINIBOSS,
            Sync = function (self) record("Stats.Sync", self.XPReward) end,
        },
        ["Boar"] = {
            XPReward = PACK,
            Sync = function (self) record("Stats.Sync", self.XPReward) end,
        },
    }
end
simResetStats()

-- fire the pending timer with the smallest ms (virtual clock: WaitForRealtime
-- fires by delay, not by schedule order)
function simFireNextTimer()
    if #rec.timers == 0 then return false end
    local bi, bms = 1, rec.timers[1].ms
    for i = 2, #rec.timers do
        if rec.timers[i].ms < bms then bi, bms = i, rec.timers[i].ms end
    end
    local t = table.remove(rec.timers, bi)
    t.fn()
    return true
end
function simHasTimer(ms)
    for _, t in ipairs(rec.timers) do if t.ms == ms then return true end end
    return false
end
-- fire every pending timer EXCEPT the 30 s watchdogs, in ascending-ms order
-- (leaves earlier runs' watchdogs pending to test the generation guard)
function simFireAllButWatchdog()
    while true do
        local bi, bms = nil, nil
        for i, t in ipairs(rec.timers) do
            if t.ms ~= 30000 and (bms == nil or t.ms < bms) then bi, bms = i, t.ms end
        end
        if not bi then return end
        local t = table.remove(rec.timers, bi)
        t.fn()
    end
end
-- fire the FIRST pending timer with the given ms (true if one existed)
function simFireWhere(ms)
    for i, t in ipairs(rec.timers) do
        if t.ms == ms then
            local t2 = table.remove(rec.timers, i)
            t2.fn()
            return true
        end
    end
    return false
end
function simCalls() return table.concat(rec.calls, " | ") end
function simResetCalls() rec.calls = {} end
function simLog() return rec.files["ChaosReinforcements.log"] or "" end
function simResetWorld()
    SIM.xp = { ["player-guid"] = 0, ["host-guid"] = 0 }
    SIM.levels = { ["host-guid"] = 4, ["mob-guid"] = 1 }
    SIM.dead = {}
    SIM.deleted = {}
    SIM.grantOnKill = 20
    SIM.statName = "CHAOST_fighter_brute_L1"
    simResetStats()
    rec.files["ChaosReinforcements.log"] = ""
    rec.timers = {}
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


def load_file(path, name):
    fn = LOAD(open(path, encoding="utf-8").read(), name)
    assert fn is not None, f"{name} does not parse: {path}"
    fn()


def fire_all_timers(limit=100):
    gg = g()
    for _ in range(limit):
        if not gg.simFireNextTimer():
            break


def main():
    # parse-check BootstrapServer.lua (the require list that must load the probe)
    fn = LOAD(open(BOOTSTRAP, encoding="utf-8").read(), "BootstrapServer.lua")
    check("parse BootstrapServer.lua", fn is not None, BOOTSTRAP)
    boot_src = open(BOOTSTRAP, encoding="utf-8").read()
    check("BootstrapServer requires XPProbe.lua",
          'Ext.Require("Server/XPProbe.lua")' in boot_src)

    # cross-check: the custom reward Guid in XPProbe.lua == the shipped .lsx node UUID
    probe_src = open(os.path.join(LUA_DIR, "XPProbe.lua"), encoding="utf-8").read()
    lsx_src = open(LSX, encoding="utf-8").read()
    m = re.search(r'attribute id="UUID" type="guid" value="([0-9a-f-]{36})"', lsx_src)
    check("lsx probe node UUID present", m is not None, LSX)
    if m:
        check("XPProbe.lua custom Guid matches the shipped lsx node",
              m.group(1) in probe_src, m.group(1))
    check("lsx node is a kill reward (RewardType 0) with LevelSource 1",
          'id="RewardType" type="uint8" value="0"' in lsx_src
          and 'id="LevelSource" type="uint8" value="1"' in lsx_src)

    # load the real Common.lua (log/factGuids/probesEnabled), the real
    # TeamTemplates.lua (CHAOS_TEAMS data) then the probe
    load_file(os.path.join(LUA_DIR, "Common.lua"), "Common.lua")
    load_file(os.path.join(LUA_DIR, "TeamTemplates.lua"), "TeamTemplates.lua")
    load_file(os.path.join(LUA_DIR, "XPProbe.lua"), "XPProbe.lua")
    gg = g()
    gg.SIM.entityLive = True   # entity reads go live only after all files loaded
    check("console command registered", gg.rec.commands["chaos_xpprobe"] is not None)
    check("CHAOS_TEAMS loaded (fighter_brute rung 1 present)",
          lua("CHAOS_TEAMS and CHAOS_TEAMS.fighter_brute and CHAOS_TEAMS.fighter_brute[1] "
              "and #CHAOS_TEAMS.fighter_brute[1]") > 0)

    # ---- gate OFF: command refuses, nothing spawns ----------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.PROBES_ENABLED = False
    lua('rec.commands["chaos_xpprobe"]("chaos_xpprobe", "run", "miniboss", "1")')
    check("gate OFF: refusal logged", "probes disabled" in gg.simLog(), gg.simLog()[-120:])
    check("gate OFF: no CreateAtObject", "CreateAtObject" not in gg.simCalls())
    gg.PROBES_ENABLED = True

    # ---- bad reward / bad rung: refused before any spawn ----------------------
    gg.simResetWorld()
    gg.simResetCalls()
    lua("XPProbeRun('nope', '1')")
    check("bad reward: refused with log", "unknown reward" in gg.simLog())
    check("bad reward: no CreateAtObject", "CreateAtObject" not in gg.simCalls())
    gg.simResetCalls()
    lua("XPProbeRun('miniboss', '13')")
    check("bad rung: refused with log", "rung must be an integer 1..12" in gg.simLog())
    check("bad rung: no CreateAtObject", "CreateAtObject" not in gg.simCalls())

    # ---- happy path: run zero 1 ------------------------------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    lua("XPProbeRun('zero', '1')")
    calls = gg.simCalls()
    check("run: CreateAtObject with the real fighter_brute L1 template",
          "CreateAtObject(CHAOST_fighter_brute_L1_" in calls, calls[:160])
    check("run: _Temporary spawn (arg pattern ...,1,0,,1)",
          "CreateAtObject(CHAOST_fighter_brute_L1_human_m_c7f950c8-cfbe-55fb-bbf2-55443ebf3427,host-guid,1,0,,1)" in calls,
          calls[:200])
    check("run: neutral body (SetCanFight 0)", "SetCanFight(mob-guid,0)" in calls)
    check("run: party XP snapshot before spawn (Entity.Get player-guid)",
          "Entity.Get(player-guid)" in calls)
    check("run: settle timer armed (1000ms)", lua("simHasTimer(1000)"))
    check("run: watchdog timer armed (30000ms)", lua("simHasTimer(30000)"))

    fire_all_timers()
    calls = gg.simCalls()
    log = gg.simLog()
    check("run: GetStatString read on the mob", "GetStatString(mob-guid)" in calls)
    check("run: Ext.Stats.Get on the mob's stats entry",
          "Stats.Get(CHAOST_fighter_brute_L1)" in calls)
    check("run: swap write landed (zero guid) then Sync",
          "Stats.Sync(40806669-8c6b-4068-8bc4-07e4981bb020)" in calls, calls[-260:])
    check("run: swap read-back logged",
          "read-back: 40806669-8c6b-4068-8bc4-07e4981bb020" in log, log[-300:])
    check("run: 1-HP setup via ApplyDamage(31)", "ApplyDamage(mob-guid,31,Bludgeoning,host-guid)" in calls)
    check("run: auto-kill ApplyDamage(999999)", "ApplyDamage(mob-guid,999999,Bludgeoning,host-guid)" in calls)
    check("run: XP poll logged the simulated +20 grant",
          "player-guid:0->20(+20)" in log, log[-400:])
    check("run: IsDead polled after kill", "IsDead(mob-guid)" in calls)
    check("run: RESTORE logged with the original Miniboss guid",
          "RESTORE" in log and "206b753f-bc3b-46af-98b9-0c711d98c678" in log)
    check("run: entry restored to Miniboss after the run",
          lua("SIM.stats['CHAOST_fighter_brute_L1'].XPReward") == "206b753f-bc3b-46af-98b9-0c711d98c678")
    check("run: corpse cleanup RequestDeleteTemporary",
          "RequestDeleteTemporary(mob-guid)" in calls)
    check("run: RUN COMPLETE logged", "RUN COMPLETE" in log)
    check("run: watchdog no-op after completion (no WATCHDOG log)",
          "WATCHDOG" not in log)

    # ---- busy guard: second in-flight run refused ------------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    lua("XPProbeRun('miniboss', '1')")
    gg.simResetCalls()
    lua("XPProbeRun('zero', '1')")
    check("busy: second in-flight run refused", "BUSY" in gg.simLog(), gg.simLog()[-120:])
    check("busy: refused run spawned nothing", "CreateAtObject" not in gg.simCalls())
    fire_all_timers()
    check("busy: first run still completes", "RUN COMPLETE" in gg.simLog())
    # NB: Common.lua flush() rewrites the FULL log history on every line, so
    # compare only the log tail appended by the new run (offset approach)
    log_len = len(gg.simLog())
    gg.simResetCalls()
    lua("XPProbeRun('miniboss', '1')")
    new_log = gg.simLog()[log_len:]
    check("busy: cleared after completion (new run accepted)",
          "BUSY" not in new_log and "CreateAtObject" in gg.simCalls(),
          new_log[-160:])
    fire_all_timers()

    # ---- rung 6 pick (P3 shape) -------------------------------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.statName = "CHAOST_fighter_brute_L6"
    gg.SIM.levels["mob-guid"] = 6
    lua("XPProbeRun('miniboss', '6')")
    calls = gg.simCalls()
    check("rung 6: CreateAtObject with the real L6 template",
          "CreateAtObject(CHAOST_fighter_brute_L6_" in calls, calls[:160])
    fire_all_timers()
    check("rung 6: swap targeted the L6 stats entry",
          "Stats.Get(CHAOST_fighter_brute_L6)" in gg.simCalls())
    check("rung 6: L6 entry restored to Miniboss",
          lua("SIM.stats['CHAOST_fighter_brute_L6'].XPReward") == "206b753f-bc3b-46af-98b9-0c711d98c678")

    # ---- status ------------------------------------------------------------------
    gg.simResetWorld()
    gg.simResetCalls()
    lua("XPProbeStatus()")
    log = gg.simLog()
    check("status: host level + party XP + reference entry logged",
          "hostLevel=" in log and "party XP:" in log and "reference entry" in log,
          log[-200:])

    # ---- pre mode: swap BEFORE spawn (round-2 decisive path) -------------------
    gg.simResetWorld()
    gg.simResetCalls()
    lua("XPProbeRun('zero', '1', 'pre')")
    calls = gg.simCalls()
    sync_idx = calls.find("Stats.Sync(40806669-8c6b-4068-8bc4-07e4981bb020)")
    spawn_idx = calls.find("CreateAtObject(")
    check("pre: swap Sync lands BEFORE CreateAtObject",
          0 <= sync_idx < spawn_idx, calls[:220])
    check("pre: deterministic entry name swapped (CHAOST_fighter_brute_L1)",
          "Stats.Get(CHAOST_fighter_brute_L1)" in calls)
    fire_all_timers()
    log = gg.simLog()
    check("pre: pre-swap verified log line", "pre-swap verified" in log, log[-300:])
    check("pre: kill still measured the simulated +20 grant",
          "player-guid:0->20(+20)" in log)
    check("pre: entry restored to Miniboss after the run",
          lua("SIM.stats['CHAOST_fighter_brute_L1'].XPReward") == "206b753f-bc3b-46af-98b9-0c711d98c678")
    check("pre: RUN COMPLETE logged", "RUN COMPLETE" in log)

    # ---- van mode: vanilla Boar entry pre-swap (full-coverage route) -----------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.statName = "Boar"   # GetStatString stub: the boar reports its vanilla entry
    lua("XPProbeVan('zero')")
    calls = gg.simCalls()
    check("van: CreateAtObject with the BOAR_A template",
          "CreateAtObject(BOAR_A_b9186958-8507-4076-ade5-0a3b43763997" in calls,
          calls[:180])
    check("van: Boar entry swapped BEFORE spawn",
          0 <= calls.find("Stats.Sync(40806669-8c6b-4068-8bc4-07e4981bb020)")
          < calls.find("CreateAtObject("), calls[:220])
    fire_all_timers()
    log = gg.simLog()
    check("van: Boar entry restored to Pack after the run",
          lua("SIM.stats['Boar'].XPReward") == "c1d87aaa-7548-44da-b9dd-d17b027a3885")
    check("van: RUN COMPLETE logged", "RUN COMPLETE" in log)
    check("van: pre-swap verified against GetStatString",
          "pre-swap verified" in log or "WARNING pre-swapped" in log)

    # ---- stale watchdog from an earlier run must not cross into a new run -----
    # (obs044-2 live finding: the old global-busy watchdog fired during the next
    # run and crossed the restore chain; the generation guard must prevent it.
    # The stale watchdog must fire while run B is MID-FLIGHT — in the real log
    # the owner started run B ~20-30 s after run A, so A's 30 s watchdog landed
    # inside B's ~10 s chain. Firing everything in ms order would let B finish
    # first and never exercise the bug.)
    # NB: flush() rewrites the FULL log history each line — use offset tails.
    gg.simResetWorld()
    gg.simResetCalls()
    log_len = len(gg.simLog())
    lua("XPProbeRun('miniboss', '1', 'pre')")   # run A
    gg.simFireAllButWatchdog()                   # A completes; A's watchdog stays pending
    check("stale: run A completed with its watchdog still pending",
          "RUN COMPLETE" in gg.simLog()[log_len:] and lua("simHasTimer(30000)"))
    lua("XPProbeRun('zero', '1', 'pre')")       # run B starts (busy=true, gen bumped)
    check("stale: run B settle timer pending", lua("simFireWhere(1000)"))  # B mid-flight now
    check("stale: run B kill timer armed (mid-flight)", lua("simHasTimer(1500)"))
    check("stale: firing the earlier run's stale watchdog now", lua("simFireWhere(30000)"))
    tail = gg.simLog()[log_len:]
    check("stale: earlier run's watchdog did NOT fire into run B",
          "WATCHDOG" not in tail, tail[-300:])
    fire_all_timers()                            # drain B's remaining chain + watchdogs
    tail = gg.simLog()[log_len:]
    check("stale: run B completed normally",
          "RUN COMPLETE - run zero rung 1 pre" in tail, tail[-200:])
    check("stale: entry restored to Miniboss after run B",
          lua("SIM.stats['CHAOST_fighter_brute_L1'].XPReward") == "206b753f-bc3b-46af-98b9-0c711d98c678")

    # ---- fast mode: IMMEDIATE restore after CreateAtObject (round 3) -------------
    gg.simResetWorld()
    gg.simResetCalls()
    gg.SIM.statName = "Boar"
    lua("XPProbeVan('zero', 'fast')")
    calls = gg.simCalls()
    i_swap = calls.find("Stats.Sync(40806669-8c6b-4068-8bc4-07e4981bb020)")
    i_spawn = calls.find("CreateAtObject(")
    i_restore = calls.find("Stats.Sync(c1d87aaa-7548-44da-b9dd-d17b027a3885)")
    check("fast: swap before spawn, restore immediately after (before any timer)",
          0 <= i_swap < i_spawn < i_restore
          and "GetStatString(" not in calls,   # no timer has fired yet
          f"swap={i_swap} spawn={i_spawn} restore={i_restore}")
    fire_all_timers()
    log = gg.simLog()
    check("fast: fast-post-spawn RESTORE logged", "fast-post-spawn RESTORE sent" in log)
    check("fast: end-of-run restore skipped (already restored)",
          "end-of-run RESTORE skipped" in log)
    check("fast: Boar entry ends at Pack",
          lua("SIM.stats['Boar'].XPReward") == "c1d87aaa-7548-44da-b9dd-d17b027a3885")
    check("fast: RUN COMPLETE logged", "RUN COMPLETE - van zero fast" in log)

    # ---- summary -----------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", [f[0] for f in failed])
        sys.exit(1)


if __name__ == "__main__":
    main()
