#!/usr/bin/env python3
"""Offline harness for the read-only server identity/enumeration probe.

Loads the REAL Server/IdentityProbe.lua with a small Ext/Osi world and checks the
server-command wiring, raw Osiris answer shapes, all handle->GUID fallback routes,
bounded scans, iterator/API failure isolation, variable reports, and report-file
output.  Forbidden mutation functions are tripwires: calling one fails the run.

Usage:
    /tmp/opencode/luachk/bin/python3 tools/sim_identity_probe.py
    /tmp/opencode/luachk/bin/python3 tools/sim_identity_probe.py /path/to/IdentityProbe.lua
"""
import os
import re
import sys

import lupa

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_ROOT = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods",
                        "ChaosReinforcements", "ScriptExtender", "Lua")
DEFAULT_PROBE = os.path.join(LUA_ROOT, "Server", "IdentityProbe.lua")
BOOTSTRAP = os.path.join(LUA_ROOT, "BootstrapServer.lua")
COMMON = os.path.join(LUA_ROOT, "Server", "Common.lua")

PRELUDE = r"""
rec = { files = {}, logs = {}, calls = {}, commands = {} }
function probesEnabled() return true end   -- OBS042 probe gate: harness runs with probes enabled
SIM = {}
ModuleUUID = "d5afd252-101b-449b-ae74-c792a73d64ff"
-- Mirrors Server/Common.lua, which BootstrapServer loads first: the minted ownership tag
-- (OBS037). The pycheck in main() cross-checks this against Common.lua's actual constant.
CHAOS_TAG = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"

local function stringify(v)
    local ok, text = pcall(tostring, v)
    return ok and text or ("<" .. type(v) .. ">")
end
function record(name, ...)
    local parts = {}
    for i = 1, select("#", ...) do parts[i] = stringify(select(i, ...)) end
    rec.calls[#rec.calls + 1] = name .. "(" .. table.concat(parts, ",") .. ")"
end
function log(...)
    local parts = {}
    for i = 1, select("#", ...) do parts[i] = stringify(select(i, ...)) end
    rec.logs[#rec.logs + 1] = table.concat(parts, " ")
end

Ext = { Entity = {}, Vars = {}, Timer = {}, IO = {} }
function Ext.RegisterConsoleCommand(name, fn) rec.commands[name] = fn end
function Ext.IO.SaveFile(name, content)
    record("Ext.IO.SaveFile", name)
    if SIM.saveError then error("save boom") end
    rec.files[name] = content
    return SIM.saveResult
end
function Ext.Timer.ClockEpoch()
    record("Ext.Timer.ClockEpoch")
    if SIM.clockError then error("clock boom") end
    return 123456
end
function Ext.Entity.GetAllEntities() record("Ext.Entity.GetAllEntities") return {} end
function Ext.Entity.UuidToHandle(guid) record("Ext.Entity.UuidToHandle", guid) return nil end
function Ext.Entity.HandleToUuid(handle)
    record("Ext.Entity.HandleToUuid", handle)
    if type(handle) == "table" and handle.directError then error("direct handle boom") end
    if type(handle) == "table" and handle.kind == "direct" then return handle.guid end
    return nil
end
function Ext.Entity.Get(handle)
    record("Ext.Entity.Get", handle)
    if type(handle) == "table" and handle.getError then error("entity get boom") end
    if type(handle) == "table" then return handle.entity end
    return nil
end
function Ext.Entity.GetAllEntitiesWithComponent(component)
    record("Ext.Entity.GetAllEntitiesWithComponent", component)
    if SIM.componentError then error("component scan boom") end
    return SIM.componentList
end
function Ext.Entity.GetEntitiesAroundPosition(position, radius)
    record("Ext.Entity.GetEntitiesAroundPosition", radius)
    if SIM.aroundError then error("around scan boom") end
    SIM.lastAround = { position = position, radius = radius }
    return SIM.aroundList
end
function Ext.Entity.GetAllEntitiesWithUuid()
    record("Ext.Entity.GetAllEntitiesWithUuid")
    if SIM.mapError then error("uuid map boom") end
    return SIM.uuidMap
end
function Ext.Vars.GetEntitiesWithVariable(name)
    record("Ext.Vars.GetEntitiesWithVariable", name)
    if SIM.varErrors[name] then error("variable boom: " .. name) end
    local value = SIM.vars[name]
    if value == nil then return {} end
    return value
end

Osi = {}
function Osi.GetHostCharacter()
    record("Osi.GetHostCharacter")
    if SIM.hostError then error("host boom") end
    return SIM.host
end
local function mapped(map, key, default)
    local value = map[key]
    if value == "__nil__" then return nil end
    if value == nil then return default end
    return value
end
function Osi.HasPassive(guid, passive)
    record("Osi.HasPassive", guid, passive)
    local key = guid .. "|" .. passive
    if SIM.passiveErrors[key] then error("passive boom") end
    return mapped(SIM.passives, key, 0)
end
function Osi.IsTagged(guid, tag)
    record("Osi.IsTagged", guid, tag)
    if SIM.tagErrors[guid] then error("tag boom: " .. tostring(guid)) end
    return mapped(SIM.tags, guid, 0)
end
function Osi.GetStatString(guid)
    record("Osi.GetStatString", guid)
    if SIM.statErrors[guid] then error("stat boom") end
    return mapped(SIM.stats, guid, "STAT_" .. tostring(guid))
end
function Osi.GetPosition(guid)
    record("Osi.GetPosition", guid)
    if SIM.positionError then error("position boom") end
    if SIM.positionNil then return true, nil end
    return SIM.position[1], SIM.position[2], SIM.position[3]
end
function SpawnedRegistryGuids()
    record("SpawnedRegistryGuids")
    if SIM.registryError then error("registry boom") end
    return SIM.registry
end

-- Any mutation attempt is loud and fails the scenario rather than being hidden by pcall.
for _, name in ipairs({
    "CreateAtObject", "CreateAt", "RequestDelete", "RequestDeleteTemporary",
    "SetTag", "AddPassive", "RemovePassive", "ApplyStatus", "RemoveStatus",
    "SetLevel", "CharacterGiveEquipmentSet", "SetStoryDisplayName", "SetFaction",
    "SetHostileAndEnterCombat", "SetOnStage",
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

function simHandle(kind, guid)
    local handle = { kind = kind }
    if kind == "direct" then handle.guid = guid end
    if kind == "uuid" then handle.Uuid = { EntityUuid = guid } end
    if kind == "entity" then handle.entity = { Uuid = { EntityUuid = guid } } end
    if kind == "throw" then
        handle.directError = true
        handle.getError = true
        setmetatable(handle, { __index = function (_, key)
            if key == "Uuid" then error("handle uuid boom") end
            return nil
        end })
    end
    return handle
end

function reset()
    SIM.host = "host-guid"
    SIM.registry = {}
    SIM.tags = {}
    SIM.tagErrors = {}
    SIM.passives = {}
    SIM.passiveErrors = {}
    SIM.stats = {}
    SIM.statErrors = {}
    SIM.componentList = {}
    SIM.componentError = false
    SIM.aroundList = {}
    SIM.aroundError = false
    SIM.uuidMap = {}
    SIM.mapError = false
    SIM.vars = {}
    SIM.varErrors = {}
    SIM.position = { 10.0, 20.0, 30.0 }
    SIM.positionNil = false
    SIM.positionError = false
    SIM.hostError = false
    SIM.registryError = false
    SIM.clockError = false
    SIM.saveResult = true
    SIM.saveError = false
    SIM.lastAround = nil
    rec.files = {}
    rec.logs = {}
    rec.calls = {}
    REPORT_TEXT = nil
end

function report(radius, cap)
    local lines = IdentityProbeReport(radius, cap)
    REPORT_TEXT = table.concat(lines, "\n")
    return REPORT_TEXT
end
function command(arg)
    rec.commands.chaos_identityprobe("chaos_identityprobe", arg)
    local content = rec.files["Chaos_identity_probe.txt"]
    REPORT_TEXT = content
    return content
end
function has(text, needle)
    return string.find(text or "", needle, 1, true) ~= nil
end
function callCount(name)
    local count = 0
    for _, call in ipairs(rec.calls) do
        if string.sub(call, 1, #name + 1) == name .. "(" then count = count + 1 end
    end
    return count
end
function allCalls() return table.concat(rec.calls, "\n") end
function allLogs() return table.concat(rec.logs, "\n") end

PASSED, FAILED, FAILS = 0, 0, {}
function check(name, condition, detail)
    if condition then
        PASSED = PASSED + 1
    else
        FAILED = FAILED + 1
        FAILS[#FAILS + 1] = name .. (detail and (" [" .. stringify(detail) .. "]") or "")
    end
end
function run(name, fn)
    local ok, err = pcall(fn)
    check(name .. ": no harness error", ok, err)
end
reset()
"""

TESTS = r"""
run("registration", function ()
    check("server command registered", type(rec.commands.chaos_identityprobe) == "function",
          type(rec.commands.chaos_identityprobe))
    check("report function exported", type(IdentityProbeReport) == "function",
          type(IdentityProbeReport))
end)

run("raw controls and defaults", function ()
    reset()
    SIM.passives["host-guid|Passive_CHAOS_Config"] = 1
    SIM.passives["host-guid|CHAOS_NOPE"] = 0
    SIM.tags["host-guid"] = "__nil__"
    SIM.registry = { "registry-guid" }
    SIM.tags["registry-guid"] = 1
    local text = report()
    check("default radius and cap", has(text, "radius=30") and has(text, "cap=5000"), text)
    check("positive HasPassive preserved", has(text, "passive-host-config ok=true a=1"), text)
    check("negative HasPassive preserved as zero", has(text, "passive-host-negative ok=true a=0"), text)
    check("host IsTagged nil is not normalized to zero",
          has(text, "tag-host ok=true a=nil") and not has(text, "tag-host ok=true a=0"), text)
    check("registry positive tag control", has(text, "tag-registry-positive ok=true a=1"), text)
    check("registry control guid included", has(text, "registry-control guid=registry-guid"), text)
    check("clock epoch read", has(text, "clock-epoch ok=true a=123456"), text)
    check("empty variable result explicitly inconclusive",
          has(text, "variable-note ChaosUL_Probe") and has(text, "INCONCLUSIVE"), text)
    check("report terminates", has(text, "# end read-only identity probe"), text)
end)

run("command argument and report file", function ()
    reset()
    local text = command("7")
    check("command uses arg after command name", has(text, "radius=7") and has(text, "cap=5000"), text)
    check("report file written", rec.files["Chaos_identity_probe.txt"] ~= nil)
    check("command logs report path", has(allLogs(), "wrote Script Extender/Chaos_identity_probe.txt"), allLogs())
    check("command remains read-only", not has(allCalls(), "FORBIDDEN"), allCalls())
end)

run("radius and cap clamps", function ()
    reset()
    local low = report(0, 0)
    check("low clamps", has(low, "radius=1") and has(low, "cap=1"), low)
    reset()
    local high = report(999, 99999)
    check("high clamps", has(high, "radius=200") and has(high, "cap=10000"), high)
end)

run("handle fallback routes and bad-handle isolation", function ()
    reset()
    SIM.componentList = {
        simHandle("direct", "direct-guid"),
        simHandle("uuid", "uuid-guid"),
        simHandle("entity", "entity-guid"),
        simHandle("unresolved", "unresolved-guid"),
        simHandle("throw", "throw-guid"),
        simHandle("direct", "after-guid"),
    }
    for _, guid in ipairs({ "direct-guid", "uuid-guid", "entity-guid", "after-guid" }) do
        SIM.tags[guid] = 1
        SIM.stats[guid] = "STAT_" .. guid
    end
    local text = report(30, 100)
    check("all scan handles visited", has(text, "server-characters summary scanned=6"), text)
    check("direct HandleToUuid route", has(text, "HandleToUuid=2"), text)
    check("handle.Uuid fallback route", has(text, "handle.Uuid=1"), text)
    check("entity.Uuid fallback route", has(text, "entity.Uuid=1"), text)
    check("unresolved routes counted", has(text, "unresolved=2"), text)
    check("bad handles isolated", has(text, "errors=2") and has(text, "guid=direct-guid")
          and has(text, "guid=after-guid"), text)
    check("tagged GUIDs and live stats sampled", has(text, "tagged-sample guid=direct-guid")
          and has(text, "stat=STAT_direct-guid") and has(text, "tagged-sample guid=after-guid"), text)
    check("tagged count", has(text, "tagged=4"), text)
end)

run("tag read failure does not stop later handles", function ()
    reset()
    SIM.componentList = { simHandle("direct", "bad-tag"), simHandle("direct", "good-tag") }
    SIM.tags["bad-tag"] = 1
    SIM.tags["good-tag"] = 1
    SIM.tagErrors["bad-tag"] = true
    local text = report(30, 100)
    check("tag error counted", has(text, "tag-error") and has(text, "errors=1"), text)
    check("later handle still read", has(text, "tagged-sample guid=good-tag")
          and has(text, "tagged=1"), text)
end)

run("around-position scan and radius forwarding", function ()
    reset()
    SIM.aroundList = { simHandle("direct", "around-guid") }
    SIM.tags["around-guid"] = 1
    local text = report(12, 100)
    check("around scan executed", has(text, "around-position summary scanned=1 tagged=1"), text)
    check("around radius forwarded", SIM.lastAround ~= nil and SIM.lastAround.radius == 12,
          SIM.lastAround and SIM.lastAround.radius)
    check("around position forwarded", SIM.lastAround ~= nil
          and SIM.lastAround.position[1] == 10 and SIM.lastAround.position[2] == 20
          and SIM.lastAround.position[3] == 30)
end)

run("scan cap truncates without reading beyond cap", function ()
    reset()
    SIM.componentList = {
        simHandle("direct", "cap-a"), simHandle("direct", "cap-b"), simHandle("direct", "cap-c"),
    }
    local text = report(30, 2)
    check("cap summary", has(text, "server-characters summary scanned=2")
          and has(text, "truncated=true"), text)
    check("cap stops handle conversion", callCount("Ext.Entity.HandleToUuid") == 2, allCalls())
end)

run("UUID map and variable enumeration", function ()
    reset()
    SIM.uuidMap = {
        ["map-key-guid"] = simHandle("direct", "map-handle-guid"),
        [42] = simHandle("unresolved", "map-bad"),
    }
    SIM.vars.ChaosUL_Gear = { "var-guid-a", "var-guid-b" }
    SIM.vars.ChaosUL_Names = {}
    SIM.varErrors.ChaosUL_Groups = true
    local text = report(30, 100)
    check("UUID map scanned", has(text, "uuid-map summary scanned=2"), text)
    check("UUID map key and handle GUID shown", has(text, "key=map-key-guid")
          and has(text, "handleGuid=map-handle-guid"), text)
    check("UUID map bad entry isolated", has(text, "uuid-map summary scanned=2 errors=1"), text)
    check("variable GUIDs reported", has(text, "variable-summary ChaosUL_Gear count=2")
          and has(text, "samples=var-guid-a,var-guid-b"), text)
    check("empty variable remains inconclusive", has(text, "variable-note ChaosUL_Names"), text)
    check("variable API failure isolated", has(text, "variable ChaosUL_Groups ok=false")
          and has(text, "# end read-only identity probe"), text)
end)

run("iterator and API failures are contained", function ()
    reset()
    SIM.componentList = function () end
    SIM.aroundList = function () end
    SIM.uuidMap = function () end
    SIM.vars.ChaosUL_Probe = function () end
    local text = report(30, 100)
    check("component iterator failure contained", has(text, "server-characters iterator-error"), text)
    check("around iterator failure contained", has(text, "around-position iterator-error"), text)
    check("UUID iterator failure contained", has(text, "uuid-map iterator-error"), text)
    check("variable iterator failure contained", has(text, "variable-summary ChaosUL_Probe")
          and has(text, "errors=1"), text)
    check("failures do not abort report", has(text, "# end read-only identity probe"), text)
end)

run("failed API calls and bad position are explicit", function ()
    reset()
    SIM.componentError = true
    SIM.aroundError = true
    SIM.mapError = true
    SIM.positionNil = true
    local text = report(30, 100)
    check("component failure marked skipped", has(text, "server-characters SKIPPED: call failed"), text)
    check("bad host position marked skipped", has(text, "around-position SKIPPED: bad host position"), text)
    check("UUID API failure marked skipped", has(text, "uuid-map SKIPPED: call failed"), text)
    check("API failures do not abort report", has(text, "# end read-only identity probe"), text)
end)

run("missing host skips host-only reads", function ()
    reset()
    SIM.host = nil
    local text = report()
    check("missing host reported", has(text, "host ok=true guid=nil"), text)
    check("host controls skipped", has(text, "host-controls SKIPPED: no valid host"), text)
    check("missing host does not abort report", has(text, "# end read-only identity probe"), text)
end)

run("save failure is reported", function ()
    reset()
    SIM.saveResult = false
    command()
    check("false SaveFile result is failure", has(allLogs(), "chaos_identityprobe: write FAILED"), allLogs())
    reset()
    SIM.saveError = true
    command()
    check("throwing SaveFile is failure", has(allLogs(), "chaos_identityprobe: write FAILED"), allLogs())
end)
"""


def main():
    path = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PROBE
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    with open(BOOTSTRAP, encoding="utf-8") as handle:
        bootstrap = handle.read()
    with open(COMMON, encoding="utf-8") as handle:
        common = handle.read()

    python_failures = []
    def pycheck(name, condition, detail=""):
        if not condition:
            python_failures.append(name + ((": " + str(detail)) if detail else ""))

    pycheck("BootstrapServer requires IdentityProbe.lua",
            'Ext.Require("Server/IdentityProbe.lua")' in bootstrap)
    pycheck("probe registers the documented command",
            'Ext.RegisterConsoleCommand("chaos_identityprobe"' in source)
    pycheck("probe uses the documented report filename",
            'REPORT_FILE = "Chaos_identity_probe.txt"' in source)
    pycheck("probe reads the minted CHAOS_TAG global (no bare-name literal)",
            "CHAOS_TAG" in source and '"CHAOS_Spawn"' not in source)
    pycheck("prelude CHAOS_TAG matches Common.lua's frozen constant",
            'CHAOS_TAG = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"' in common)
    pycheck("probe has no SE nil equality comparison",
            not re.search(r"==\s*nil|~\s*=\s*nil", source))
    mutation = re.compile(
        r"\b(?:Osi\.(?:CreateAtObject|CreateAt|RequestDelete|RequestDeleteTemporary|SetTag|"
        r"AddPassive|RemovePassive|ApplyStatus|RemoveStatus|SetLevel|CharacterGiveEquipmentSet|"
        r"SetStoryDisplayName|SetFaction|SetHostileAndEnterCombat|SetOnStage)|"
        r"Ext\.Entity\.Destroy|Ext\.Vars\.Register(?:Mod|User)Variable)\s*\(")
    pycheck("probe source contains no mutation calls", not mutation.search(source),
            mutation.search(source).group(0) if mutation.search(source) else "")

    rt = lupa.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(PRELUDE)
    rt.globals()["__PROBE_SOURCE"] = source
    try:
        rt.execute("assert(load(__PROBE_SOURCE, '@IdentityProbe.lua'))()")
        rt.execute(TESTS)
    except Exception as exc:  # keep the failure visible rather than losing all results
        python_failures.append("Lua harness execution: " + str(exc))
    passed = int(rt.globals()["PASSED"])
    failed = int(rt.globals()["FAILED"])
    lua_failures = [str(rt.globals()["FAILS"][i]) for i in range(1, len(rt.globals()["FAILS"]) + 1)]
    for failure in lua_failures + python_failures:
        print("FAIL:", failure)
    total = passed + failed + len(python_failures)
    print(f"identity probe: {passed}/{total} checks passed ({os.path.basename(path)})")
    print("PASS" if failed == 0 and not python_failures else "FAIL")
    return 0 if failed == 0 and not python_failures else 1


if __name__ == "__main__":
    sys.exit(main())
