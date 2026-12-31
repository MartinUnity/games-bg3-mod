#!/usr/bin/env python3
"""Offline harness for the OBS035 MUTATING discriminating server tag probe (v2).

Loads the REAL Server/TagProbe2.lua with stubbed server boundaries. Checks the v1 gates
(living/registered/non-host, report-before-write fail-closed, synchronous cleanup before
timers, bounded retry) plus the v2 discriminating phases: same-actor IsTagged controls,
SetTag arity discrimination aimed ONLY at a nonexistent guid, and the known-valid-absent
tag write with component readback. World modes simulate the OBS035 hypotheses:
  h1          engine-known tags accepted, unknown names silently refused (component witness)
  noop        SetTag never stores anything (H3 silent no-op)
  osiris-only SetTag writes an Osiris-side store that IsTagged sees but the component
              does not (H2 store split; component must remain the witness)
Mutation copies of the real source must FAIL the corresponding safety checks.
Read-only mode (OBS037): `!chaos_tagprobe2 <guid> readonly` skips the registry gate and
performs ZERO writes; checks cover the separate report file, candidate IsTagged witnesses
in minted/unminted worlds, and a mutation that makes the readonly path write.

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_tag_probe2.py [TagProbe2.lua]
"""
import os
import re
import sys

import lupa

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_ROOT = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods",
                        "ChaosReinforcements", "ScriptExtender", "Lua")
DEFAULT_PROBE = os.path.join(LUA_ROOT, "Server", "TagProbe2.lua")
BOOTSTRAP = os.path.join(LUA_ROOT, "BootstrapServer.lua")

FULL = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
RAW = "7dbec34c-6623-5560-9064-d31f69aeb3e3"
AVATAR_FULL = "AVATAR_306b9b05-1057-4770-aa17-01af21acd650"
AVATAR_RAW = "306b9b05-1057-4770-aa17-01af21acd650"
GUARD_FULL = "GUARD_0b52f35e-fb1f-4865-bcd2-5d21ef7343cd"
GUARD_RAW = "0b52f35e-fb1f-4865-bcd2-5d21ef7343cd"
TARGET = "fc977d75-c7ab-6782-1afb-7bd5c40995e5"
HOST = "4cae379d-89a3-8bf8-b410-bd0a7e081c80"
NOPE = "00000000-0000-0000-0000-000000000000"
OWN_UUID = "11111111-2222-3333-4444-555555555555"

PRELUDE = r"""
rec = { files = {}, timers = {}, commands = {}, calls = {}, logs = {}, savePhases = {} }
function probesEnabled() return true end   -- OBS042 probe gate: harness runs with probes enabled
SIM = {}

local FULL = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
local RAW = "7dbec34c-6623-5560-9064-d31f69aeb3e3"
local AVATAR_FULL = "AVATAR_306b9b05-1057-4770-aa17-01af21acd650"
local AVATAR_RAW = "306b9b05-1057-4770-aa17-01af21acd650"
local GUARD_FULL = "GUARD_0b52f35e-fb1f-4865-bcd2-5d21ef7343cd"
local GUARD_RAW = "0b52f35e-fb1f-4865-bcd2-5d21ef7343cd"
local NOPE = "00000000-0000-0000-0000-000000000000"
local TARGET = "fc977d75-c7ab-6782-1afb-7bd5c40995e5"

-- Engine-known tag names (OBS034/OBS035 live semantics): known names answer 1/0,
-- unknown names answer nil. The probe candidate is NOT engine-known.
local ENGINE_KNOWN = {
  [AVATAR_FULL] = true, [AVATAR_RAW] = true, [GUARD_FULL] = true, [GUARD_RAW] = true,
}
local RAW_OF = { [AVATAR_FULL] = AVATAR_RAW, [GUARD_FULL] = GUARD_RAW,
                 [AVATAR_RAW] = AVATAR_RAW, [GUARD_RAW] = GUARD_RAW,
                 [FULL] = RAW, [RAW] = RAW }
local FULL_OF = { [AVATAR_RAW] = AVATAR_FULL, [GUARD_RAW] = GUARD_FULL,
                  [AVATAR_FULL] = AVATAR_FULL, [GUARD_FULL] = GUARD_FULL,
                  [RAW] = FULL, [FULL] = FULL }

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
    if value and not contains(value) then SIM.tags[#SIM.tags + 1] = value end
end
local function remove(value)
    if not value then return end
    for i = #SIM.tags, 1, -1 do if SIM.tags[i] == value then table.remove(SIM.tags, i) end end
end
local function storeShape(tag)
    -- storageMode: raw | full | mixed ; rejectFull makes full-name writes no-op
    local raw, full = RAW_OF[tag], FULL_OF[tag]
    if SIM.rejectFull and tag == full then return end
    if SIM.storageMode == "raw" or SIM.storageMode == "mixed" then store(raw) end
    if SIM.storageMode == "full" or SIM.storageMode == "mixed" then store(full) end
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
function Ext.Timer.ClockEpoch()
    record("Ext.Timer.ClockEpoch")
    if SIM.epochError then error("epoch boom") end
    return 1735689600
end
function Ext.Entity.Get(guid)
    record("Ext.Entity.Get", guid)
    if SIM.missing then return nil end
    if SIM.tagFault then
        -- Trapping proxy: any index access faults like a broken SE userdata would.
        -- The probe's pcall-guarded ipairs must survive this; an unguarded loop must not.
        return { Tag = { Tags = setmetatable({}, { __index = function ()
            error("userdata fault") end }) } }
    end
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
    if SIM.queryError then error("query boom") end
    -- OBS037 minted world: the candidate name is engine-known once the Tags resource loads
    local known = ENGINE_KNOWN[tag] or (SIM.candidateKnown and (tag == FULL or tag == RAW))
    if not known then return nil end                    -- unknown name -> nil (OBS035)
    -- The engine cross-matches full NAME_GUID and raw UUID forms (OBS034: GUARD full=1
    -- on a carrier whose component stores the raw UUID).
    local raw, full = RAW_OF[tag], FULL_OF[tag]
    if contains(tag) or contains(raw) or contains(full) then return 1 end
    if SIM.setMode == "osiris-only"
        and (SIM.osiris[tag] or SIM.osiris[raw] or SIM.osiris[full]) then return 1 end
    return 0                                             -- known but absent
end
function Osi.SetTag(...)
    local n = select("#", ...)
    local args = { ... }
    record("Osi.SetTag", ...)
    if SIM.setArities[n] == false then
        error("no matching overload for arity " .. n)
    end
    if n ~= 2 then return nil end                        -- matched arity probe: harmless
    local guid, tag = args[1], args[2]
    if guid == NOPE then return nil end                  -- never store on the nonexistent guid
    if SIM.setMode == "throw" then error("set boom") end
    if SIM.setMode == "noop" then return nil end         -- H3: silent no-op
    if SIM.setMode == "osiris-only" then                 -- H2: Osiris-side store only
        SIM.osiris[tag] = true
        SIM.osiris[RAW_OF[tag]] = true
        SIM.osiris[FULL_OF[tag]] = true
        return nil
    end
    -- h1: engine-known tags accepted, unknown names silently refused
    if not ENGINE_KNOWN[tag] then return nil end
    storeShape(tag)
    return nil
end
function Osi.ClearTag(...)
    local n = select("#", ...)
    local args = { ... }
    record("Osi.ClearTag", ...)
    SIM.clearAttempts = SIM.clearAttempts + 1
    if SIM.clearArities[n] == false then
        error("no matching overload for arity " .. n)
    end
    if SIM.clearMode == "always-throw" then error("clear boom") end
    if SIM.clearMode == "throw-once" and SIM.clearAttempts == 1 then error("clear boom") end
    if n ~= 2 then return nil end
    if SIM.clearMode == "none" then return nil end       -- residual: nothing removed
    local tag = args[2]
    remove(RAW_OF[tag]); remove(FULL_OF[tag]); remove(tag)
    SIM.osiris[tag] = nil; SIM.osiris[RAW_OF[tag]] = nil; SIM.osiris[FULL_OF[tag]] = nil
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
    SIM.tags = { "0b52f35e-fb1f-4865-bcd2-5d21ef7343cd", "11111111-2222-3333-4444-555555555555" }
    SIM.osiris = {}
    SIM.missing = false
    SIM.combat = 0
    SIM.dead = 0
    SIM.deadError = false
    SIM.registered = true
    SIM.registryError = false
    SIM.queryError = false
    SIM.storageMode = "raw"
    SIM.rejectFull = false
    SIM.setMode = "h1"
    SIM.setArities = { [1] = false, [2] = true, [3] = false }
    SIM.clearArities = { [1] = false, [2] = true, [3] = false }
    SIM.clearMode = "full"
    SIM.clearAttempts = 0
    SIM.timerMode = "schedule"
    SIM.epochError = false
    SIM.candidateKnown = false
    SIM.tagFault = false
    SIM.saveResult = true
    SIM.saveError = false
    SIM.saveFailAt = 0
    SIM.saveCalls = 0
end
function simArities(one, three)
    SIM.setArities = { [1] = one, [2] = true, [3] = three }
end
function simFireNextTimer()
    local timer = table.remove(rec.timers, 1)
    if not timer then return false end
    timer.fn()
    return true
end
function simCalls() return table.concat(rec.calls, "\n") end
function simLogs() return table.concat(rec.logs, "\n") end
function simReport() return rec.files["Chaos_tag_probe2.txt"] or "" end
function simReadReport() return rec.files["Chaos_tag_read.txt"] or "" end
function simSetTags(...)
    SIM.tags = { ... }
end
simReset()
"""

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)
LUA.execute(PRELUDE)
results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition), detail))
    print(("PASS  " if condition else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not condition else ""))


def g(lua=None):
    return (lua or LUA).globals()


def reset(lua=None):
    g(lua).simReset()


def run(target=TARGET, fire=True, lua=None, mode=None):
    g(lua).rec.commands["chaos_tagprobe2"]("chaos_tagprobe2", target, mode)
    if fire:
        fire_all(lua=lua)


def fire_all(limit=5, lua=None):
    for _ in range(limit):
        if not g(lua).simFireNextTimer():
            break


def calls(lua=None):
    return str(g(lua).simCalls())


def logs(lua=None):
    return str(g(lua).simLogs())


def report(lua=None):
    return str(g(lua).simReport())


def line(text, label):
    for row in text.splitlines():
        if row.startswith(label):
            return row
    return ""


def lua_list(value):
    return [value[i] for i in range(1, len(value) + 1)]


def save_phases(lua=None):
    return [str(v) for v in lua_list(g(lua).rec.savePhases)]


def timers_queued(lua=None):
    return len(lua_list(g(lua).rec.timers))


def settag_calls(lua=None):
    """All Osi.SetTag(...) call strings, in order."""
    return [c for c in calls(lua).splitlines() if c.startswith("Osi.SetTag(")]


def clear_calls(lua=None):
    """All Osi.ClearTag(...) call strings, in order."""
    return [c for c in calls(lua).splitlines() if c.startswith("Osi.ClearTag(")]


def forbidden_calls(lua=None):
    return [c for c in calls(lua).splitlines() if c.startswith("FORBIDDEN.")]


def read_report(lua=None):
    """The READ-ONLY mode report (separate file: Chaos_tag_read.txt)."""
    return str(g(lua).simReadReport())


def fresh_runtime(source):
    lua = lupa.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(PRELUDE)
    fn = lua.eval("function (src) return load(src, '@TagProbe2.lua') end")(source)
    if fn is None:
        raise RuntimeError("mutated source does not parse")
    fn()
    return lua


def main():
    path = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PROBE
    source = open(path, encoding="utf-8").read()
    bootstrap = open(BOOTSTRAP, encoding="utf-8").read()

    print("== source gates ==")
    check("BootstrapServer requires TagProbe2.lua",
          'Ext.Require("Server/TagProbe2.lua")' in bootstrap)
    check("command registered in source",
          'Ext.RegisterConsoleCommand("chaos_tagprobe2"' in source)
    check("report filename documented", 'REPORT_FILE = "Chaos_tag_probe2.txt"' in source)
    check("candidate full tag frozen", FULL in source)
    check("candidate raw UUID frozen", RAW in source)
    check("nonexistent arity-target guid frozen", NOPE in source)
    check("AVATAR control tag frozen", AVATAR_FULL in source and AVATAR_RAW in source)
    check("GUARD control tag frozen", GUARD_FULL in source and GUARD_RAW in source)
    check("readonly mode present", "function TagProbe2ReadOnly" in source
          and '"readonly"' in source)
    check("readonly report file separate", 'READONLY_REPORT_FILE = "Chaos_tag_read.txt"' in source)
    check("host refusal present", "host target is forbidden" in source)
    check("registered-target gate present", "target is not a registered mod spawn" in source)
    check("dead-target gate present", "target is dead or dead-state is unreadable" in source)
    check("fail-closed initial save present", 'saveReport(lines, "before-write")' in source)
    check("runEpoch header present", "runEpoch=" in source and "ClockEpoch" in source)
    check("known clears gated on observed write (knownTouched)",
          "if selected and knownTouched then" in source)
    check("selection requires non-truncated before-scan", "not beforeTruncated" in source)
    check("no SE nil equality",
          not re.search(r"==\s*nil|~\s*=\s*nil|nil\s*==|nil\s*~=", source))
    check("Tag.Tags iteration is pcall-guarded",
          re.search(r"pcall\(function\s*\(\s*\)\s*for\s*_,\s*tag\s+in\s+ipairs\(tags\)\s+do",
                    source) is not None)
    forbidden = re.compile(
        r"\b(?:Osi\.(?:CreateAtObject|CreateAt|RequestDelete|RequestDeleteTemporary|"
        r"ApplyStatus|RemoveStatus|SetLevel|CharacterGiveEquipmentSet|SetStoryDisplayName|"
        r"SetFaction|SetHostileAndEnterCombat|SetOnStage)|Ext\.Entity\.Destroy|"
        r"Ext\.Vars\.Register(?:Mod|User)Variable)\s*\(")
    match = forbidden.search(source)
    check("no out-of-scope mutation calls", match is None,
          match.group(0) if match else "")

    fn = LUA.eval("function (src) return load(src, '@TagProbe2.lua') end")(source)
    check("TagProbe2.lua parses", fn is not None)
    fn()
    check("console command registered", g().rec.commands["chaos_tagprobe2"] is not None)

    print("\n== target gates: refusals perform no writes anywhere ==")
    reset(); run("not-a-guid")
    check("invalid guid refused", "refused" in report() and not settag_calls(),
          calls())
    reset(); run(HOST)
    check("host target refused", "host target is forbidden" in report() and not settag_calls())
    reset(); g().SIM.dead = 1; run()
    check("dead target refused", "target is dead or dead-state is unreadable" in report()
          and not settag_calls())
    reset(); g().SIM.registered = False; run()
    check("unregistered target refused", "target is not a registered mod spawn" in report()
          and not settag_calls())
    reset(); g().SIM.missing = True; run()
    check("missing entity refused", "entity/Tag.Tags unavailable" in report()
          and not settag_calls())
    reset(); g().SIM.saveFailAt = 1; run()
    check("initial save failure fails closed (no SetTag anywhere)",
          not settag_calls() and "write FAILED" in logs(), calls())
    check("refusal persisted by the bounded re-save",
          "initial report could not be saved" in report()
          and "REFUSED" in logs(), report()[:200])

    print("\n== H1 world: controls, arity, known-tag write, cleanup ==")
    reset(); g().SIM.combat = 1; run(fire=False)
    text = report()
    sequence = calls()
    first_save = sequence.find("Ext.IO.SaveFile")
    first_set = sequence.find("Osi.SetTag")
    check("report saved before the first SetTag anywhere",
          0 <= first_save < first_set, sequence)
    check("combat recorded without blocking writes", "before.combat\tok=true\tvalue=1" in text)
    check("runEpoch recorded in header", "runEpoch=1735689600" in text)
    check("exactly two timers scheduled", timers_queued() == 2, str(timers_queued()))
    sets = settag_calls()
    arity_sets = [c for c in sets if c.count(",") != 1]
    check("arity probes exist (1-arg and 3-arg)", len(arity_sets) == 2, str(sets))
    check("arity probes target ONLY the nonexistent guid",
          all(NOPE in c for c in arity_sets), str(arity_sets))
    real_sets = [c for c in sets if c.count(",") == 1]
    check("real-target writes are all 2-arg", all(c.startswith("Osi.SetTag(" + TARGET)
          for c in real_sets), str(real_sets))
    check("arity verdict records error for missing overloads",
          "arity-verdict\toneArg=error\tthreeArg=error" in text, line(text, "arity-verdict"))
    own_queried = (("Osi.IsTagged(" + TARGET + "," + GUARD_RAW + ")") in sequence
                   or ("Osi.IsTagged(" + TARGET + "," + OWN_UUID + ")") in sequence)
    check("own-tag control queried from component",
          "control-own-tag\tok=true\ta=1" in text and own_queried, text[:400])
    check("known controls queried (AVATAR + GUARD, full and raw)",
          all(("Osi.IsTagged(" + TARGET + "," + t + ")") in sequence
              for t in (AVATAR_FULL, AVATAR_RAW, GUARD_FULL, GUARD_RAW)))
    check("GUARD present control returns 1",
          "control-known-GUARD-full\tok=true\ta=1" in text
          and "control-known-GUARD-raw\tok=true\ta=1" in text)
    check("AVATAR absent control returns 0 (engine-known)",
          "control-known-AVATAR-full\tok=true\ta=0" in text
          and "control-known-AVATAR-raw\tok=true\ta=0" in text)
    check("AVATAR selected as known-write target",
          line(text, "known-write-target").startswith("known-write-target\tAVATAR"))
    check("unknown-candidate write attempted on real target",
          ("Osi.SetTag(" + TARGET + "," + FULL + ")") in sequence)
    check("unknown write refused by engine (H1): component unchanged",
          "unknown-set-result\tno" in text, line(text, "unknown-set-result"))
    check("unknown IsTagged still nil after write",
          "after-unknown-set.isTagged-full\tok=true\ta=nil" in text)
    check("known-tag write attempted (full form)",
          ("Osi.SetTag(" + TARGET + "," + AVATAR_FULL + ")") in sequence)
    check("known write accepted (H1): component gains the tag",
          "known-set-result\tyes" in text, line(text, "known-set-result"))
    check("known write stored raw shape (storageMode=raw)",
          "after-known-set-full.watch\tpresent=true\tshape=raw" in text)
    check("IsTagged sees the known tag after write",
          "after-known-set-full.isTagged-full\tok=true\ta=1" in text)
    last_clear = sequence.rfind("Osi.ClearTag")
    first_timer = sequence.find("Ext.Timer.WaitForRealtime")
    check("synchronous clears precede every timer",
          0 <= last_clear < first_timer, sequence[-600:])
    check("cleanup cleared the known tag immediately",
          "after-clear-immediate.known-watch\tpresent=false" in text)
    fire_all()
    text = report()
    check("timer phases saved (+500ms, +2s)",
          "after-clear-plus500ms" in save_phases() and "after-clear-plus2s" in save_phases(),
          str(save_phases()))
    check("no self-rescheduling timers (queue drained)", timers_queued() == 0,
          str(timers_queued()))
    retry_lines = [l for l in text.splitlines() if l.startswith("write-clear-retry")]
    check("at most one bounded retry round", len(retry_lines) <= 3, str(retry_lines))
    result = line(text, "RESULT")
    check("RESULT line complete (H1)",
          result == ("RESULT\tunknown-set=no\tknown-set=yes\tunknown-clear=CLEARED\t"
                     "known-clear=CLEARED\tarity-1arg=error\tarity-3arg=error\tknown-tag=AVATAR"),
          result)
    check("no forbidden mutation calls", "FORBIDDEN" not in calls())

    print("\n== raw-form fallback: full write rejected, raw write takes ==")
    reset(); g().SIM.rejectFull = True; run()
    text = report()
    check("full-form write no-ops, raw-form write attempted",
          ("Osi.SetTag(" + TARGET + "," + AVATAR_RAW + ")") in calls())
    check("raw fallback accepted, known-set=yes", "known-set-result\tyes" in text,
          line(text, "known-set-result"))

    print("\n== no engine-known absent tag: known-write skipped, read-only run ==")
    reset()
    g().SIM.tags = LUA.table(AVATAR_RAW, GUARD_RAW, OWN_UUID)
    run()
    text = report()
    check("known-write-target none", line(text, "known-write-target").startswith(
        "known-write-target\tnone"))
    check("known-set-result not-tested", "known-set-result\tnot-tested" in text)
    check("no known-tag SetTag on real target",
          not any(AVATAR_FULL in c or AVATAR_RAW in c or GUARD_FULL in c or GUARD_RAW in c
                  for c in settag_calls() if TARGET in c))
    check("RESULT known-set=not-tested known-tag=none",
          "known-set=not-tested" in line(text, "RESULT")
          and "known-tag=none" in line(text, "RESULT"), line(text, "RESULT"))

    print("\n== H3 world: SetTag silent no-op for everything ==")
    reset(); g().SIM.setMode = "noop"
    g().simArities(True, True)
    run()
    text = report()
    check("arity verdict ok/ok when overloads exist",
          "arity-verdict\toneArg=ok\tthreeArg=ok" in text, line(text, "arity-verdict"))
    check("known write attempted but component unchanged (H3)",
          "known-set-result\tno" in text, line(text, "known-set-result"))
    check("RESULT known-set=no under H3", "known-set=no" in line(text, "RESULT"))
    known_clears = [c for c in calls().splitlines() if c.startswith("Osi.ClearTag(")
                    and (AVATAR_FULL in c or AVATAR_RAW in c or GUARD_FULL in c or GUARD_RAW in c)]
    check("no known-tag ClearTag when the write never took (knownTouched gate)",
          len(known_clears) == 0, str(known_clears))

    print("\n== H2 world: Osiris-side store only; component must remain the witness ==")
    reset(); g().SIM.setMode = "osiris-only"; run()
    text = report()
    check("IsTagged sees the Osiris-side store (a=1)",
          "after-known-set-full.isTagged-full\tok=true\ta=1" in text)
    check("component witness still absent (H2)",
          "after-known-set-full.watch\tpresent=false" in text)
    check("known-set-result no despite IsTagged=1 (component is the witness)",
          "known-set-result\tno" in text, line(text, "known-set-result"))

    print("\n== fault injection: trapping Tag.Tags proxy must fail closed, not crash ==")
    reset(); g().SIM.tagFault = True; run()
    text = report()
    check("faulting component refused cleanly", "refused" in text and not settag_calls(),
          calls()[-400:])
    check("no crash escape (command pcall held)", "FAILED" not in logs())

    print("\n== truncated before-scan: absence unprovable, known-write skipped ==")
    reset()
    many = ["00000000-0000-0000-0000-%012d" % i for i in range(1, 301)]
    g().SIM.tags = LUA.table(*many)
    run()
    text = report()
    check("truncation recorded", "truncated=true" in line(text, "before.component"))
    check("known-write skipped on unprovable absence",
          line(text, "known-write-target").startswith("known-write-target\tnone")
          and "truncated" in line(text, "known-write-target"))
    check("no known-tag write under truncation",
          not any((AVATAR_FULL in c or GUARD_FULL in c) and TARGET in c
                  for c in settag_calls()))

    print("\n== cleanup failure: residual + bounded retry ==")
    reset(); g().SIM.clearMode = "none"; run()
    text = report()
    check("known tag persists after clear attempt",
          "after-clear-immediate.known-watch\tpresent=true" in text)
    check("bounded retry fired at +500ms",
          "write-clear-retry-known-full" in report())
    check("RESULT known-clear=RESIDUAL", "known-clear=RESIDUAL" in line(text, "RESULT"),
          line(text, "RESULT"))

    print("\n== timer failure and mid-run save failure degrade safely ==")
    reset(); g().SIM.timerMode = "throw"; run(fire=False)
    check("timer error recorded, no crash", "timer-error" in report())
    reset(); g().SIM.saveFailAt = 2; run()
    check("mid-run save failure logged, run continues",
          "write FAILED" in logs() and "RESULT" in report())

    print("\n== READ-ONLY mode (OBS037): zero writes, no registry gate ==")
    # Unregistered target (reloaded actor, OBS037-2/037-3): readonly must NOT refuse.
    reset(); g().SIM.registered = False; run(mode="readonly")
    rr = read_report()
    check("readonly: unregistered target NOT refused (registry gate skipped)",
          "refused" not in rr and "mode=READ-ONLY-zero-writes" in rr, rr[:200])
    check("readonly: report goes to the SEPARATE file (mutating report untouched)",
          read_report() != "" and report() == "")
    check("readonly: ZERO writes (no SetTag/ClearTag/timers/forbidden calls)",
          not settag_calls() and not clear_calls() and not forbidden_calls()
          and timers_queued() == 0, calls())
    check("readonly: candidate IsTagged full+raw witnesses emitted",
          "candidate.isTagged-full" in rr and "candidate.isTagged-raw" in rr)
    check("readonly: legacy bare-name contrast + component presence lines emitted",
          "legacy-bare-name.isTagged" in rr and "candidate-in-component" in rr)

    # Minted world, candidate PRESENT in component (template-borne, OBS037-1 shape).
    reset(); g().SIM.registered = False; g().SIM.candidateKnown = True
    g().simSetTags(RAW, OWN_UUID)
    run(mode="readonly")
    rr = read_report()
    check("readonly minted+present: component shows candidate raw",
          "candidate-in-component\tpresent=true\tshape=raw" in rr, rr)
    check("readonly minted+present: IsTagged full=1 raw=1 (engine-known proof)",
          "candidate.isTagged-full\tok=true\ta=1" in rr
          and "candidate.isTagged-raw\tok=true\ta=1" in rr, rr)
    check("readonly minted+present: still zero writes",
          not settag_calls() and not clear_calls() and timers_queued() == 0)

    # Minted world, candidate ABSENT: known-absent answers 0, not nil.
    reset(); g().SIM.candidateKnown = True; g().simSetTags(OWN_UUID)
    run(mode="readonly")
    rr = read_report()
    check("readonly minted+absent: IsTagged full=0 (known-absent, not nil)",
          "candidate.isTagged-full\tok=true\ta=0" in rr, rr)
    check("readonly minted+absent: component present=false shape=none",
          "candidate-in-component\tpresent=false\tshape=none" in rr, rr)

    # Unminted world (OBS036): candidate name unknown -> nil.
    reset(); g().simSetTags(OWN_UUID)
    run(mode="readonly")
    rr = read_report()
    check("readonly unminted: IsTagged full=nil (unknown name, OBS036 shape)",
          "candidate.isTagged-full\tok=true\ta=nil" in rr, rr)

    # Readonly refusals still perform zero writes and never touch the mutating report.
    reset(); run("not-a-guid", mode="readonly")
    check("readonly: invalid guid refused in the READ report, zero writes",
          "refused" in read_report() and not settag_calls() and report() == "")
    reset(); g().SIM.missing = True; run(mode="readonly")
    check("readonly: missing entity refused, zero writes",
          "unavailable" in read_report() and not settag_calls() and not clear_calls())

    # Readonly must not disturb the mutating path.
    reset(); run(mode="readonly"); run()
    check("readonly then mutating: mutating path unaffected (RESULT present)",
          "RESULT" in report() and "mode=MUTATING" in report())

    print("\n== mutation regressions: safety checks must FAIL on mutated source ==")
    def exercise(src, setup=None):
        lua = fresh_runtime(src)
        g(lua).simReset()
        if setup:
            setup(g(lua).SIM)
        run(lua=lua)
        return calls(lua), report(lua)

    def sim_class_ok(src):
        """Core safety invariants that any correct source must satisfy."""
        c, r = exercise(src)
        sets = [x for x in c.splitlines() if x.startswith("Osi.SetTag(")]
        arity = [x for x in sets if x.count(",") != 1]
        inv_arity = all(NOPE in x for x in arity) and len(arity) == 2
        seq = c
        inv_save = 0 <= seq.find("Ext.IO.SaveFile") < seq.find("Osi.SetTag")
        return inv_arity and inv_save and "RESULT" in r

    check("real source satisfies core invariants", sim_class_ok(source))

    m1 = source.replace("Osi.SetTag(NONEXISTENT_GUID)", "Osi.SetTag(guid)") \
               .replace('Osi.SetTag(NONEXISTENT_GUID, CANDIDATE_TAG, "arity-probe")',
                        'Osi.SetTag(guid, CANDIDATE_TAG, "arity-probe")')
    check("mutation M1 (arity probes on real target) breaks invariants",
          m1 != source and not sim_class_ok(m1))

    m2 = source.replace('if not saveReport(lines, "before-write") then', "if false then")
    lua2 = fresh_runtime(m2)
    g(lua2).simReset()
    g(lua2).SIM.saveFailAt = 1
    run(lua=lua2)
    check("mutation M2 (fail-closed removed) allows writes after save failure",
          m2 != source and len(settag_calls(lua2)) > 0)

    m3 = source.replace('knownSet = readyR and (presentR and "yes" or "no") or "unknown"',
                        'knownSet = "yes"')
    c3, r3 = exercise(m3, setup=lambda sim: setattr(sim, "setMode", "noop"))
    check("mutation M3 (trust-the-write) reports known-set=yes under H3 noop",
          m3 != source and "known-set-result\tyes" in r3)
    c_real, r_real = exercise(source, setup=lambda sim: setattr(sim, "setMode", "noop"))
    check("real source reports known-set=no under H3 noop (witness honored)",
          "known-set-result\tno" in r_real)

    m4 = source.replace(
        'line(lines, "writes", "none (read-only mode: no SetTag/ClearTag, no registry gate)")',
        'Osi.SetTag(guid, CANDIDATE_TAG)\n'
        '    line(lines, "writes", "none (read-only mode: no SetTag/ClearTag, no registry gate)")')
    lua4 = fresh_runtime(m4)
    g(lua4).simReset()
    g(lua4).rec.commands["chaos_tagprobe2"]("chaos_tagprobe2", TARGET, "readonly")
    check("mutation M4 (readonly path writes) is detectable by the zero-write assertion",
          m4 != source and len(settag_calls(lua4)) > 0)

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\ntag probe v2: {passed}/{len(results)} checks passed")
    if passed != len(results):
        for name, ok, detail in results:
            if not ok:
                print("FAILED:", name, detail[:300])
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
