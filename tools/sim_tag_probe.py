#!/usr/bin/env python3
"""Offline harness for the OBS034 MUTATING single-target server tag probe.

Loads the REAL Server/TagProbe.lua with stubbed server boundaries. Checks registered,
living, non-host target gates; report-before-write; raw AND full candidate storage shapes;
SetTag -> immediate read -> synchronous ClearTag -> immediate read; delayed post-clear
verification/retry; no-op/throwing writes; timer failure; target loss; and report output.
Plain-table stubs cannot prove live SE collection semantics; live acceptance remains required.

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_tag_probe.py [TagProbe.lua]
"""
import os
import re
import sys

import lupa

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_ROOT = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods",
                        "ChaosReinforcements", "ScriptExtender", "Lua")
DEFAULT_PROBE = os.path.join(LUA_ROOT, "Server", "TagProbe.lua")
BOOTSTRAP = os.path.join(LUA_ROOT, "BootstrapServer.lua")
TARGET = "1940071d-22eb-f611-71e0-f6a4692d6ae1"
HOST = "4cae379d-89a3-8bf8-b410-bd0a7e081c80"
FULL = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
RAW = "7dbec34c-6623-5560-9064-d31f69aeb3e3"

PRELUDE = r"""
rec = { files = {}, timers = {}, commands = {}, calls = {}, logs = {}, savePhases = {} }
function probesEnabled() return true end   -- OBS042 probe gate: harness runs with probes enabled
SIM = {}
local FULL = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
local RAW = "7dbec34c-6623-5560-9064-d31f69aeb3e3"
local TARGET = "1940071d-22eb-f611-71e0-f6a4692d6ae1"

local function stringify(value)
    local ok, text = pcall(tostring, value)
    return ok and text or ("<" .. type(value) .. ">")
end
local function record(name, ...)
    local parts = {}
    for i = 1, select("#", ...) do parts[i] = stringify(select(i, ...)) end
    rec.calls[#rec.calls + 1] = name .. "(" .. table.concat(parts, ",") .. ")"
end
function log(...)
    local parts = {}
    for i = 1, select("#", ...) do parts[i] = stringify(select(i, ...)) end
    rec.logs[#rec.logs + 1] = table.concat(parts, " ")
end
local function contains(value)
    for _, existing in ipairs(SIM.tags) do if existing == value then return true end end
    return false
end
local function store(value)
    if not contains(value) then SIM.tags[#SIM.tags + 1] = value end
end
local function remove(value)
    for i = #SIM.tags, 1, -1 do if SIM.tags[i] == value then table.remove(SIM.tags, i) end end
end

Ext = { Entity = {}, IO = {}, Timer = {} }
function Ext.RegisterConsoleCommand(name, fn) rec.commands[name] = fn end
function Ext.IO.SaveFile(name, content)
    record("Ext.IO.SaveFile", name)
    SIM.saveCalls = SIM.saveCalls + 1
    if SIM.saveFailAt == SIM.saveCalls or SIM.saveError then error("save boom") end
    rec.files[name] = content
    rec.savePhases[#rec.savePhases + 1] = content:match("reportPhase\t([^\n]+)") or "unknown"
    return SIM.saveResult
end
function Ext.Timer.WaitForRealtime(ms, fn)
    record("Ext.Timer.WaitForRealtime", ms)
    if SIM.timerMode == "throw" then error("timer boom") end
    rec.timers[#rec.timers + 1] = { ms = ms, fn = fn }
    return true
end
function Ext.Entity.Get(guid)
    record("Ext.Entity.Get", guid)
    if SIM.missing then return nil end
    return { Tag = { Tags = SIM.tags } }
end

Osi = {}
function Osi.GetHostCharacter() record("Osi.GetHostCharacter") return SIM.host end
function Osi.IsInCombat(guid) record("Osi.IsInCombat", guid) return SIM.combat end
function Osi.IsDead(guid)
    record("Osi.IsDead", guid)
    if SIM.deadError then error("dead boom") end
    return SIM.dead
end
function Osi.IsTagged(guid, tag)
    record("Osi.IsTagged", guid, tag)
    if tag ~= FULL and tag ~= RAW then return nil end
    if SIM.queryMode == "none" then return 0 end
    local present = contains(RAW) or contains(FULL)
    if not present then return 0 end
    if SIM.queryMode == "full-only" and tag ~= FULL then return 0 end
    return 1
end
function Osi.SetTag(guid, tag)
    record("Osi.SetTag", guid, tag)
    if SIM.setMode == "throw" then error("set boom") end
    if SIM.setMode == "full" and tag == FULL then
        if SIM.storageMode == "raw" or SIM.storageMode == "mixed" then store(RAW) end
        if SIM.storageMode == "full" or SIM.storageMode == "mixed" then store(FULL) end
    end
    return nil
end
function Osi.ClearTag(guid, tag)
    record("Osi.ClearTag", guid, tag)
    SIM.clearAttempts = SIM.clearAttempts + 1
    if SIM.clearMode == "always-throw" then error("clear boom") end
    if SIM.clearMode == "throw-once" and SIM.clearAttempts == 1 then error("clear boom") end
    if SIM.clearMode ~= "none" then remove(RAW); remove(FULL) end
    return nil
end
function RawGuid(value)
    if value == nil then return nil end
    return tostring(value):match("([0-9a-fA-F][0-9a-fA-F%-]+)$")
end
function SpawnedRegistryGuids()
    record("SpawnedRegistryGuids")
    if SIM.registryError then error("registry boom") end
    if SIM.registered then return { TARGET, "Named_" .. TARGET } end
    return {}
end

for _, name in ipairs({
    "CreateAtObject", "CreateAt", "RequestDelete", "RequestDeleteTemporary", "ApplyStatus",
    "RemoveStatus", "SetLevel", "CharacterGiveEquipmentSet", "SetStoryDisplayName",
    "SetFaction", "SetHostileAndEnterCombat", "SetOnStage",
}) do
    Osi[name] = function (...)
        record("FORBIDDEN.Osi." .. name, ...)
        error("FORBIDDEN mutation: " .. name)
    end
end
function Ext.Entity.Destroy(...)
    record("FORBIDDEN.Ext.Entity.Destroy", ...)
    error("FORBIDDEN mutation: Ext.Entity.Destroy")
end

function simReset()
    rec.files = {}
    rec.timers = {}
    rec.calls = {}
    rec.logs = {}
    rec.savePhases = {}
    SIM.host = "4cae379d-89a3-8bf8-b410-bd0a7e081c80"
    SIM.tags = { "existing-tag" }
    SIM.missing = false
    SIM.combat = 0
    SIM.dead = 0
    SIM.deadError = false
    SIM.registered = true
    SIM.registryError = false
    SIM.storageMode = "raw"
    SIM.queryMode = "both"
    SIM.setMode = "full"
    SIM.clearMode = "full"
    SIM.clearAttempts = 0
    SIM.timerMode = "schedule"
    SIM.saveResult = true
    SIM.saveError = false
    SIM.saveFailAt = 0
    SIM.saveCalls = 0
end
function simFireNextTimer()
    local timer = table.remove(rec.timers, 1)
    if not timer then return false end
    timer.fn()
    return true
end
function simCalls() return table.concat(rec.calls, "\n") end
function simLogs() return table.concat(rec.logs, "\n") end
function simReport() return rec.files["Chaos_tag_probe.txt"] or "" end
simReset()
"""

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)
LUA.execute(PRELUDE)
results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition), detail))
    print(("PASS  " if condition else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not condition else ""))


def g():
    return LUA.globals()


def reset():
    g().simReset()


def run(target=TARGET, fire=True):
    g().rec.commands["chaos_tagprobe"]("chaos_tagprobe", target)
    if fire:
        fire_all()


def fire_all(limit=5):
    for _ in range(limit):
        if not g().simFireNextTimer():
            break


def calls():
    return str(g().simCalls())


def logs():
    return str(g().simLogs())


def report():
    return str(g().simReport())


def count(needle):
    return calls().count(needle)


def line(text, label):
    for row in text.splitlines():
        if row.startswith(label):
            return row
    return ""


def lua_list(value):
    return [value[i] for i in range(1, len(value) + 1)]


def save_phases():
    return [str(v) for v in lua_list(g().rec.savePhases)]


def main():
    path = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PROBE
    source = open(path, encoding="utf-8").read()
    bootstrap = open(BOOTSTRAP, encoding="utf-8").read()
    check("BootstrapServer requires TagProbe.lua",
          'Ext.Require("Server/TagProbe.lua")' in bootstrap)
    check("command registered in source",
          'Ext.RegisterConsoleCommand("chaos_tagprobe"' in source)
    check("report filename documented", 'REPORT_FILE = "Chaos_tag_probe.txt"' in source)
    check("candidate full tag frozen", FULL in source)
    check("candidate raw UUID frozen", RAW in source)
    check("host refusal present", "host target is forbidden" in source)
    check("registered-target gate present", "target is not a registered mod spawn" in source)
    check("dead-target gate present", "target is dead or dead-state is unreadable" in source)
    check("raw and full storage shapes recognized",
          "text == CANDIDATE_UUID" in source and "text == CANDIDATE_TAG" in source)
    check("no SE nil equality", not re.search(r"==\s*nil|~\s*=\s*nil", source))
    forbidden = re.compile(
        r"\b(?:Osi\.(?:CreateAtObject|CreateAt|RequestDelete|RequestDeleteTemporary|"
        r"ApplyStatus|RemoveStatus|SetLevel|CharacterGiveEquipmentSet|SetStoryDisplayName|"
        r"SetFaction|SetHostileAndEnterCombat|SetOnStage)|Ext\.Entity\.Destroy|"
        r"Ext\.Vars\.Register(?:Mod|User)Variable)\s*\(")
    match = forbidden.search(source)
    check("no out-of-scope mutation calls", match is None,
          match.group(0) if match else "")

    fn = LUA.eval("function (src) return load(src, '@TagProbe.lua') end")(source)
    check("TagProbe.lua parses", fn is not None)
    fn()
    check("console command registered", g().rec.commands["chaos_tagprobe"] is not None)

    print("\n== raw storage: report-before-write and synchronous cleanup ==")
    reset()
    g().SIM.combat = 1
    run(fire=False)
    text = report()
    sequence = calls()
    check("initial report saved before SetTag", sequence.find("Ext.IO.SaveFile") >= 0 and
          sequence.find("Ext.IO.SaveFile") < sequence.find("Osi.SetTag"), sequence)
    check("combat recorded without blocking write", "before.combat\tok=true\tvalue=1" in text
          and count("Osi.SetTag") == 1, text)
    check("raw candidate observed immediately", "candidatePresent=true" in line(text, "after-set-immediate.component")
          and "candidateShape=raw" in line(text, "after-set-immediate.component"), text)
    check("clear happens before any timer", sequence.find("Osi.ClearTag") < sequence.find("Ext.Timer.WaitForRealtime"),
          sequence)
    check("immediate cleanup read saved", "after-clear-immediate.component" in text and
          "candidatePresent=false" in line(text, "after-clear-immediate.component") and
          "reportPhase\tafter-clear-immediate" in text, text)
    check("one SetTag and one ClearTag before timers", count("Osi.SetTag") == 1
          and count("Osi.ClearTag") == 1, calls())
    fire_all()
    text = report()
    check("delayed final result is cleared", "RESULT\tset=yes\tclear=CLEARED" in text, text)
    check("report terminates after final readback", "# end tag probe" in text
          and "reportPhase\tafter-clear-plus2s" in text, text)
    check("all evidence phases persisted", save_phases() == [
          "before-write", "after-set-immediate", "after-clear-immediate",
          "after-clear-plus500ms", "after-clear-plus2s"], save_phases())
    check("sequence has no forbidden mutation", "FORBIDDEN" not in calls(), calls())

    print("\n== full/mixed storage and query answers do not bake in the hypothesis ==")
    for mode, shape in (("full", "full"), ("mixed", "mixed")):
        reset()
        g().SIM.storageMode = mode
        g().SIM.queryMode = "none"       # component, not IsTagged, is the success witness
        run()
        text = report()
        check(mode + " storage observed by component", "candidatePresent=true" in line(text, "after-set-immediate.component")
              and ("candidateShape=" + shape) in line(text, "after-set-immediate.component"), text)
        check(mode + " storage clears despite query zero", "RESULT\tset=yes\tclear=CLEARED" in text
              and "after-set-immediate.isTagged-full\tok=true\ta=0" in text, text)

    print("\n== no-op and throwing writes remain honest ==")
    reset()
    g().SIM.setMode = "none"
    run()
    check("no-op write reports set=no, not success", "RESULT\tset=no\tclear=CLEARED" in report(), report())
    check("no-op still attempts cleanup", count("Osi.ClearTag") >= 1, calls())
    reset()
    g().SIM.setMode = "throw"
    run()
    check("SetTag throw captured", "write-set\tok=false" in report(), report())
    check("SetTag throw still attempts ClearTag", count("Osi.ClearTag") >= 1, calls())

    print("\n== bounded cleanup retry and residual reporting ==")
    reset()
    g().SIM.clearMode = "throw-once"
    run()
    text = report()
    check("first ClearTag failure captured", "write-clear\tok=false" in text, text)
    check("one bounded retry succeeds", count("Osi.ClearTag") == 2
          and "write-clear-retry\tok=true" in text and "RESULT\tset=yes\tclear=CLEARED" in text,
          calls())
    reset()
    g().SIM.clearMode = "always-throw"
    run()
    text = report()
    check("persistent cleanup failure is RESIDUAL", "RESULT\tset=yes\tclear=RESIDUAL" in text, text)
    check("persistent failure has only one retry", count("Osi.ClearTag") == 2, calls())
    check("residual report exists even before timers", "after-clear-immediate" in text
          and "reportPhase\tafter-clear-plus2s" in text, text)

    print("\n== timer failure cannot precede cleanup ==")
    reset()
    g().SIM.timerMode = "throw"
    run(fire=False)
    text = report()
    sequence = calls()
    check("cleanup precedes failed timers", sequence.find("Osi.ClearTag") < sequence.find("Ext.Timer.WaitForRealtime"),
          sequence)
    check("timer errors are reported after immediate cleanup", "timer-error" in text
          and "after-clear-immediate.component" in text and "candidatePresent=false" in line(text, "after-clear-immediate.component"),
          text)

    print("\n== refusal and target-loss guards ==")
    for name, setup, target, needle in (
        ("invalid GUID", lambda: None, "not-a-guid", "usage="),
        ("host target", lambda: None, HOST, "host target is forbidden"),
        ("dead target", lambda: setattr(g().SIM, "dead", 1), TARGET, "target is dead or dead-state is unreadable"),
        ("dead read error", lambda: setattr(g().SIM, "deadError", True), TARGET, "target is dead or dead-state is unreadable"),
        ("unregistered target", lambda: setattr(g().SIM, "registered", False), TARGET, "target is not a registered mod spawn"),
        ("registry error", lambda: setattr(g().SIM, "registryError", True), TARGET, "target is not a registered mod spawn"),
        ("missing entity", lambda: setattr(g().SIM, "missing", True), TARGET, "target entity/Tag.Tags unavailable"),
    ):
        reset()
        setup()
        run(target, fire=False)
        check(name + " refused", needle in report(), report())
        check(name + " causes no writes", count("Osi.SetTag") == 0 and count("Osi.ClearTag") == 0,
              calls())
    reset()
    g().SIM.host = None
    run(fire=False)
    check("unavailable host refuses mutation", "host unavailable; refusing mutation" in report(), report())
    check("unavailable host causes no writes", count("Osi.SetTag") == 0 and count("Osi.ClearTag") == 0,
          calls())

    print("\n== existing candidate is cleanup-only ==")
    reset()
    g().SIM.tags = LUA.eval("{ \"" + RAW + "\" }")
    run()
    text = report()
    check("existing candidate skips SetTag", "set skipped; this run is cleanup-only" in text
          and count("Osi.SetTag") == 0, text)
    check("existing candidate is cleared", count("Osi.ClearTag") >= 1
          and "RESULT\tset=not-applicable\tclear=CLEARED" in text, text)

    print("\n== target loss and report failures ==")
    reset()
    run(fire=False)
    g().SIM.missing = True
    fire_all()
    text = report()
    check("target loss produces UNKNOWN, not false CLEARED", "RESULT\tset=yes\tclear=UNKNOWN" in text
          and "RESULT\tset=yes\tclear=CLEARED" not in text, text)
    reset()
    g().SIM.saveError = True
    run(fire=False)
    check("initial report failure fails closed before write", "write FAILED" in logs()
          and count("Osi.SetTag") == 0 and count("Osi.ClearTag") == 0, logs())
    reset()
    g().SIM.saveFailAt = 2                   # after-set report fails; cleanup must continue
    run()
    check("later report failure does not skip cleanup", count("Osi.ClearTag") >= 1
          and "write FAILED" in logs() and "# end tag probe" in report(), logs())
    reset()
    g().SIM.saveResult = False
    run(fire=False)
    check("false initial save result fails closed", "write FAILED" in logs()
          and count("Osi.SetTag") == 0 and count("Osi.ClearTag") == 0, logs())

    failed = [row for row in results if not row[1]]
    print(f"\ntag probe: {len(results) - len(failed)}/{len(results)} checks passed")
    print("PASS" if not failed else "FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
