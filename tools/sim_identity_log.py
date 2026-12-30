#!/usr/bin/env python3
"""Offline harness for !chaos_log and its read-only registry exporters.

The main scenario loads the REAL Server/IdentityLog.lua with stubbed engine/export
boundaries.  It checks deterministic GUID union/deduplication, host skipping, honest
source labels, live HP/ability/status/gear/spell/stat reads, nil/dead position handling,
failure isolation, spell caps, and file output.  A second scenario loads the REAL
Common.lua storage code and proves LedgerReadOnly does not perform the backend probe write.

Usage:
    /tmp/opencode/luachk/bin/python3 tools/sim_identity_log.py
    /tmp/opencode/luachk/bin/python3 tools/sim_identity_log.py /path/to/IdentityLog.lua
"""
import os
import re
import sys

import lupa

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_ROOT = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods",
                        "ChaosReinforcements", "ScriptExtender", "Lua")
DEFAULT_LOG = os.path.join(LUA_ROOT, "Server", "IdentityLog.lua")
BOOTSTRAP = os.path.join(LUA_ROOT, "BootstrapServer.lua")
COMMON = os.path.join(LUA_ROOT, "Server", "Common.lua")
NEMESIS = os.path.join(LUA_ROOT, "Server", "Nemesis.lua")

PRELUDE = r"""
rec = { files = {}, logs = {}, calls = {}, commands = {} }
SIM = {}
ModuleUUID = "d5afd252-101b-449b-ae74-c792a73d64ff"
-- Mirrors Server/Common.lua, which BootstrapServer loads first: the minted ownership tag
-- (OBS037). The pycheck in main() cross-checks this against Common.lua's actual constant.
CHAOS_TAG = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"

local function stringify(value)
    local ok, text = pcall(tostring, value)
    return ok and text or ("<" .. type(value) .. ">")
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
local function mapped(map, key, default)
    local value = map[key]
    if value == "__nil__" then return nil end
    if value == nil then return default end
    return value
end

Ext = { Entity = {}, Stats = {}, IO = {}, Vars = {} }
function Ext.RegisterConsoleCommand(name, fn) rec.commands[name] = fn end
function Ext.IO.SaveFile(name, content)
    record("Ext.IO.SaveFile", name)
    if SIM.saveError then error("save boom") end
    rec.files[name] = content
    return SIM.saveResult
end

local function makeEntity(guid)
    local ent = {}
    ent.DisplayName = { Name = { Get = function ()
        return mapped(SIM.displayNames, guid, "Live_" .. guid)
    end } }
    function ent:GetComponent(component)
        record("Ext.Entity.GetComponent", guid, component)
        if SIM.componentErrors[guid .. "|" .. component] then error("component boom") end
        if component == "OriginalTemplate" then
            return { OriginalTemplate = mapped(SIM.roots, guid, "root-" .. guid),
                     TemplateType = "RootTemplate" }
        end
        if component == "Data" then
            return { StatsId = mapped(SIM.entityStats, guid, "EntityStat_" .. guid) }
        end
        if component == "EocLevel" then
            return { Level = mapped(SIM.entityLevels, guid, 1) }
        end
        if component == "SpellBook" then
            return { Spells = SIM.spells[guid] or {} }
        end
        return nil
    end
    return ent
end
function Ext.Entity.Get(guid)
    record("Ext.Entity.Get", guid)
    if SIM.entityErrors[guid] then error("entity boom") end
    if SIM.entityMissing[guid] then return nil end
    local ent = SIM.entities[guid]
    if ent == nil then ent = makeEntity(guid); SIM.entities[guid] = ent end
    return ent
end
function Ext.Stats.Get(stat)
    record("Ext.Stats.Get", stat)
    if SIM.statsError then error("stats boom") end
    return SIM.statEntries[stat]
end

Osi = {}
function Osi.GetHostCharacter() record("Osi.GetHostCharacter") return SIM.host end
function Osi.GetStatString(guid)
    record("Osi.GetStatString", guid)
    if SIM.statErrors[guid] then error("stat read boom") end
    return mapped(SIM.stats, guid, "STAT_" .. guid)
end
function Osi.GetLevel(guid) record("Osi.GetLevel", guid) return mapped(SIM.levels, guid, 1) end
function Osi.GetRace(guid, which)
    record("Osi.GetRace", guid, which)
    return mapped(SIM.races, guid, "Human")
end
function Osi.IsDead(guid)
    record("Osi.IsDead", guid)
    if SIM.deadErrors[guid] then error("dead boom") end
    return mapped(SIM.dead, guid, 0)
end
function Osi.GetHitpoints(guid) record("Osi.GetHitpoints", guid) return mapped(SIM.hp, guid, 10) end
function Osi.GetMaxHitpoints(guid) record("Osi.GetMaxHitpoints", guid) return mapped(SIM.maxhp, guid, 20) end
function Osi.GetAbility(guid, ability)
    record("Osi.GetAbility", guid, ability)
    if SIM.abilityErrors[guid .. "|" .. ability] then error("ability boom") end
    local values = SIM.abilities[guid] or {}
    return mapped(values, ability, 10)
end
function Osi.GetPosition(guid)
    record("Osi.GetPosition", guid)
    if SIM.positionErrors[guid] then error("position boom") end
    if SIM.positionNil[guid] then return true, nil end
    local p = SIM.positions[guid] or { 1, 2, 3 }
    return p[1], p[2], p[3]
end
function Osi.IsTagged(guid, tag)
    record("Osi.IsTagged", guid, tag)
    return mapped(SIM.tags, guid, 0)
end
function Osi.HasActiveStatus(guid, status)
    record("Osi.HasActiveStatus", guid, status)
    if SIM.statusErrors[guid .. "|" .. status] then error("active status boom") end
    return mapped(SIM.active, guid .. "|" .. status, 0)
end
function Osi.HasAppliedStatus(guid, status)
    record("Osi.HasAppliedStatus", guid, status)
    return mapped(SIM.applied, guid .. "|" .. status, 0)
end

-- Mutation tripwires: any attempted write fails loudly even inside production pcall.
for _, name in ipairs({
    "CreateAtObject", "CreateAt", "RequestDelete", "RequestDeleteTemporary", "SetTag",
    "AddPassive", "RemovePassive", "ApplyStatus", "RemoveStatus", "SetLevel",
    "CharacterGiveEquipmentSet", "SetStoryDisplayName", "SetFaction", "SetOnStage",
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

function RawGuid(value)
    if type(value) == "nil" then return nil end
    return tostring(value):match("([0-9a-fA-F][0-9a-fA-F%-]+)$")
end

function SpawnedRegistryGuids()
    record("export.registry")
    if SIM.exportErrors.registry then error("registry export boom") end
    return SIM.registry
end
function NemesisGuidsSnapshot()
    record("export.nemesis")
    if SIM.exportErrors.nemesis then error("nemesis export boom") end
    return SIM.nemesis
end
function GearLedgerOwnersReadOnly()
    record("export.gear")
    if SIM.exportErrors.gear then error("gear export boom") end
    return SIM.gearOwners, SIM.gearNote
end
function SpawnNameEntries()
    record("export.spawnNames")
    if SIM.exportErrors.spawnNames then error("spawn names export boom") end
    return SIM.spawnNames, SIM.spawnNote
end
function LeaderNameEntries()
    record("export.leaderNames")
    if SIM.exportErrors.leaderNames then error("leader names export boom") end
    return SIM.leaderNames, SIM.leaderNote
end
function ProbeSpawnEntries()
    record("export.probeSpawns")
    if SIM.exportErrors.probeSpawns then error("probe spawns export boom") end
    return SIM.probeSpawns, SIM.probeNote
end
function WildGroupsSnapshot()
    record("export.wildGroups")
    if SIM.exportErrors.wildGroups then error("wild groups export boom") end
    return SIM.wildGroups
end
function LedgerReadOnly(name)
    record("LedgerReadOnly", name)
    if SIM.exportErrors.groupLedger then error("group ledger boom") end
    return SIM.groupAvailable, SIM.groupLedger, SIM.groupNote
end
function GearSnapshot(guid)
    record("GearSnapshot", guid)
    if SIM.gearErrors[guid] then error("gear boom") end
    return SIM.gear[guid] or {}
end

function reset()
    SIM.host = "host-guid"
    SIM.registry = {}
    SIM.nemesis = {}
    SIM.gearOwners = {}
    SIM.gearNote = nil
    SIM.spawnNames = {}
    SIM.spawnNote = nil
    SIM.leaderNames = {}
    SIM.leaderNote = nil
    SIM.probeSpawns = {}
    SIM.probeNote = nil
    SIM.wildGroups = {}
    SIM.groupAvailable = true
    SIM.groupLedger = {}
    SIM.groupNote = "stub-read-only"
    SIM.exportErrors = {}
    SIM.entities = {}
    SIM.entityMissing = {}
    SIM.entityErrors = {}
    SIM.componentErrors = {}
    SIM.displayNames = {}
    SIM.roots = {}
    SIM.entityStats = {}
    SIM.entityLevels = {}
    SIM.spells = {}
    SIM.stats = {}
    SIM.statErrors = {}
    SIM.statEntries = {}
    SIM.statsError = false
    SIM.levels = {}
    SIM.races = {}
    SIM.dead = {}
    SIM.deadErrors = {}
    SIM.hp = {}
    SIM.maxhp = {}
    SIM.abilities = {}
    SIM.abilityErrors = {}
    SIM.positions = {}
    SIM.positionErrors = {}
    SIM.positionNil = {}
    SIM.tags = {}
    SIM.active = {}
    SIM.applied = {}
    SIM.statusErrors = {}
    SIM.gear = {}
    SIM.gearErrors = {}
    SIM.saveResult = true
    SIM.saveError = false
    rec.files = {}
    rec.logs = {}
    rec.calls = {}
    REPORT_LINES = {}
    REPORT_TEXT = nil
end

function report()
    REPORT_LINES = IdentityLogReport()
    REPORT_TEXT = table.concat(REPORT_LINES, "\n")
    return REPORT_TEXT
end
function command(arg)
    rec.commands.chaos_log("chaos_log", arg)
    REPORT_TEXT = rec.files["Chaos_spawn_log.txt"]
    REPORT_LINES = {}
    if REPORT_TEXT then
        for line in (REPORT_TEXT .. "\n"):gmatch("(.-)\n") do
            REPORT_LINES[#REPORT_LINES + 1] = line
        end
    end
    return REPORT_TEXT
end
function rows(kind)
    local out = {}
    for _, line in ipairs(REPORT_LINES) do
        if string.sub(line, 1, #kind + 1) == kind .. "\t" then out[#out + 1] = line end
    end
    return out
end
function fields(line)
    local out = {}
    for part in (line .. "\t"):gmatch("(.-)\t") do out[#out + 1] = part end
    return out
end
function recordRow(guid)
    for _, line in ipairs(rows("record")) do
        local f = fields(line)
        if f[2] == guid then return line end
    end
    return nil
end
function has(text, needle) return string.find(text or "", needle, 1, true) ~= nil end
function allCalls() return table.concat(rec.calls, "\n") end
function allLogs() return table.concat(rec.logs, "\n") end
function spellCount(text)
    local n = 0
    for _ in string.gmatch(text or "", "S%d+") do n = n + 1 end
    return n
end
function endsWith(text, suffix) return string.sub(text or "", -#suffix) == suffix end

PASSED, FAILED, FAILS = 0, 0, {}
function check(name, condition, detail)
    if condition then PASSED = PASSED + 1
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
local A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
local B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
local C = "cccccccc-cccc-cccc-cccc-cccccccccccc"
local D = "dddddddd-dddd-dddd-dddd-dddddddddddd"
local F = "ffffffff-ffff-ffff-ffff-ffffffffffff"
local HOST = "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"
local AN = "Mob_" .. A
local HN = "Host_" .. HOST

run("registration", function ()
    check("chaos_log command registered", type(rec.commands.chaos_log) == "function")
    check("report function exported", type(IdentityLogReport) == "function")
end)

run("empty registry is explicit", function ()
    reset()
    local text = report()
    check("no records", #rows("record") == 0, text)
    check("all eight sources reported", #rows("source") == 8, #rows("source"))
    check("empty summary", has(text, "records=0") and has(text, "names=0")
          and has(text, "gearRows=0"), text)
    check("scope limitation stated", has(text, "tag-only world actors require !chaos_identityprobe"), text)
    check("name ledger is not role proof", has(text, "NOT leader/boss role proof"), text)
    check("empty report is read-only", not has(allCalls(), "FORBIDDEN"), allCalls())
end)

run("union dedup aliases groups names and host skip", function ()
    reset()
    SIM.host = HOST
    SIM.registry = { AN, A, B, HN }
    SIM.nemesis = { B, C }
    SIM.gearOwners = { C, D }
    SIM.spawnNames = { { guid = A, name = "Ordinary" }, { guid = F, name = "Persistent" } }
    SIM.leaderNames = { { guid = A, name = "Ordinary" }, { guid = B, name = "Vex" },
                        { malformed = "bad-name-row" } }
    SIM.probeSpawns = { { guid = F, template = "ProbeTemplate" }, { malformed = "bad\tprobe\nrow" } }
    SIM.wildGroups = { { id = 7, members = { AN, B } }, { id = 8, members = { D } } }
    SIM.groupLedger = {
        "7|1|1|0,0,0|" .. A .. "," .. C,
        "8|1|0|0,0,0|" .. F,
        "malformed-group",
    }
    local text = report()
    check("five canonical records", #rows("record") == 5, #rows("record"))
    check("host excluded in both shapes", recordRow(HOST) == nil, text)
    local a = recordRow(A)
    check("A retained", a ~= nil, text)
    local af = fields(a or "")
    check("raw and named aliases retained", has(af[4], A) and has(af[4], AN), af[4])
    check("all A sources labelled", has(af[3], "registry") and has(af[3], "spawn-names")
          and has(af[3], "name-ledger") and has(af[3], "wild-groups")
          and has(af[3], "wild-group-ledger"), af[3])
    check("wild group IDs retained", af[5] == "wild:7", af[5])
    check("B has nemesis and name evidence", has(fields(recordRow(B) or "")[3], "nemesis")
          and has(fields(recordRow(B) or "")[3], "name-ledger"))
    check("C has gear and persisted group evidence", has(fields(recordRow(C) or "")[3], "gear-ledger")
          and has(fields(recordRow(C) or "")[3], "wild-group-ledger"))
    check("F persistent ledger record retained", recordRow(F) ~= nil
          and has(fields(recordRow(F) or "")[3], "persistence-probe"), text)
    check("four remembered name rows", #rows("name") == 4, #rows("name"))
    check("creation template stays labelled as ledger metadata", #rows("creation-template") == 1
          and fields(rows("creation-template")[1])[2] == F
          and fields(rows("creation-template")[1])[3] == "persistence-probe"
          and fields(rows("creation-template")[1])[4] == "ProbeTemplate", text)
    check("malformed rows are warnings", #rows("warning") == 3
          and has(text, "bad-name-row") and has(text, "malformed-group")
          and has(text, "bad\\tprobe\\nrow"), text)
    check("summary counts", has(text, "records=5") and has(text, "names=4")
          and has(text, "templates=1") and has(text, "warnings=3"), text)
    check("records sorted by canonical GUID", fields(rows("record")[1])[2] == A
          and fields(rows("record")[2])[2] == B and fields(rows("record")[3])[2] == C
          and fields(rows("record")[4])[2] == D and fields(rows("record")[5])[2] == F, text)
    local first = text
    local second = report()
    check("deterministic repeated report", first == second)
    check("union remains read-only", not has(allCalls(), "FORBIDDEN"), allCalls())
end)

run("live fields gear stats spells and raw nil", function ()
    reset()
    SIM.registry = { A }
    SIM.stats[A] = "CHAOST_test"
    SIM.levels[A] = 6
    SIM.entityLevels[A] = 4
    SIM.races[A] = "Duergar"
    SIM.dead[A] = 0
    SIM.hp[A] = 77
    SIM.maxhp[A] = 99
    SIM.positions[A] = { 1.25, 2.5, 3.75 }
    SIM.roots[A] = "root-A"
    SIM.entityStats[A] = "EntityStat-A"
    SIM.displayNames[A] = "Live\tName\nX"
    SIM.abilities[A] = { Strength = 11, Dexterity = 12, Constitution = 13,
                         Intelligence = 14, Wisdom = 15, Charisma = 16 }
    SIM.tags[A] = "__nil__"
    SIM.active[A .. "|CHAOS_HUMANOID_HP_GUARD"] = 1
    SIM.applied[A .. "|CHAOS_HUMANOID_HP_GUARD"] = 0
    SIM.active[A .. "|HEALTHBOOST_HARDCORE"] = 0
    SIM.applied[A .. "|HEALTHBOOST_HARDCORE"] = 1
    SIM.active[A .. "|CHAOS_HONOUR_BOOST"] = "__nil__"
    SIM.applied[A .. "|CHAOS_HONOUR_BOOST"] = 1
    local statEntry = {
        DefaultBoosts = "IncreaseMaxHP(10);UnlockSpell(X)",
        Passives = "Passive_X",
    }
    setmetatable(statEntry, { __index = function (_, key)
        if key == "Boosts" then
            record("INVALID_STATS_Boosts", key)
            error("Property does not exist: stats::Object::Boosts")
        end
        return nil
    end })
    SIM.statEntries["CHAOST_test"] = statEntry
    SIM.spells[A] = {
        { SpellUUID = "S02", Id = { Prototype = "P02" } },
        { SpellUUID = "S01", Id = { Prototype = "P01" } },
    }
    SIM.gear[A] = {}
    for i = 1, 17 do
        SIM.gear[A][i] = { slot = "slot" .. i, item = "item" .. i, template = "tpl" .. i }
    end
    local text = report()
    local line = recordRow(A)
    local f = fields(line or "")
    check("record has all 31 fields", #f == 31, #f)
    check("live identity and HP", f[6] == "CHAOST_test" and f[7] == "6" and f[8] == "4"
          and f[9] == "Duergar" and f[10] == "0" and f[11] == "77" and f[12] == "99", line)
    check("entity template and stats reads", f[13] == "root-A" and f[14] == "RootTemplate"
          and f[15] == "EntityStat-A", line)
    check("display name escapes tabs/newlines", f[16] == "Live\\tName\\nX", f[16])
    check("guarded position read", f[17] == "1.250,2.500,3.750", f[17])
    check("all six abilities retained", f[18] == "11" and f[19] == "12" and f[20] == "13"
          and f[21] == "14" and f[22] == "15" and f[23] == "16", line)
    check("nil tag preserved", f[24] == "nil", f[24])
    check("all six status values retained", f[25] == "1" and f[26] == "0"
          and f[27] == "0" and f[28] == "1" and f[29] == "nil" and f[30] == "1", line)
    check("entity read status", f[31] == "ok", f[31])
    local spell = fields(rows("spells")[1] or "")
    check("spellbook sorted and complete", spell[3] == "S01:P01,S02:P02", spell[3])
    local stat = fields(rows("stats")[1] or "")
    check("supported character stat fields read live", stat[4] == "IncreaseMaxHP(10);UnlockSpell(X)"
          and stat[5] == "NOT_APPLICABLE:character-stat" and stat[6] == "Passive_X", rows("stats")[1])
    check("invalid character Boosts property is never read",
          not has(allCalls(), "INVALID_STATS_Boosts"), allCalls())
    check("successful stat reads summarized separately", has(text, "statReadErrors=0"), text)
    check("all seventeen gear rows emitted", #rows("gear") == 17, #rows("gear"))
    check("gear row shape", fields(rows("gear")[1])[3] == "slot1"
          and fields(rows("gear")[17])[3] == "slot17")
    check("gear summary", has(text, "gearRows=17"), text)
    check("live report is read-only", not has(allCalls(), "FORBIDDEN"), allCalls())
end)

run("dead and nil position guards", function ()
    reset()
    SIM.registry = { A, B }
    SIM.dead[A] = 1
    SIM.positionErrors[A] = true   -- must not be called after positive IsDead
    SIM.positionNil[B] = true
    local text = report()
    local af = fields(recordRow(A) or "")
    local bf = fields(recordRow(B) or "")
    check("dead actor position skipped", af[17] == "SKIPPED:dead", af[17])
    check("nil out-params preserved", has(bf[17], "INVALID:x=true,y=nil,z=nil"), bf[17])
    check("position failures do not abort report", has(text, "records=2")
          and has(text, "# chaos spawn log v1"), text)
end)

run("source and live-read failures are isolated", function ()
    reset()
    SIM.exportErrors.registry = true
    SIM.nemesis = { B }
    SIM.gearOwners = { C }
    SIM.spawnNames = nil
    SIM.spawnNote = "modvars down"
    SIM.wildGroups = { { id = 1, members = { D } } }
    SIM.groupAvailable = false
    SIM.groupNote = "groups down"
    SIM.entityMissing[B] = true
    SIM.gearErrors[C] = true
    SIM.abilityErrors[D .. "|Strength"] = true
    SIM.statsError = true
    local text = report()
    check("remaining records survive source failures", #rows("record") == 3
          and recordRow(B) ~= nil and recordRow(C) ~= nil and recordRow(D) ~= nil, text)
    check("failed source labelled ERROR", has(text, "source\tregistry\tERROR"), text)
    check("unavailable source labelled UNAVAILABLE", has(text, "source\tspawn-names\tUNAVAILABLE")
          and has(text, "source\twild-group-ledger\tUNAVAILABLE"), text)
    check("missing entity is explicit", has(fields(recordRow(B) or "")[13], "UNAVAILABLE:entity")
          and fields(recordRow(B) or "")[31] == "ERR:nil")
    check("gear failure is explicit", has(text, "gear\t" .. C .. "\t<snapshot>"), text)
    check("ability failure is explicit", has(fields(recordRow(D) or "")[18], "ERR:"), text)
    check("stats failure is explicit", has(text, "ERR:") and has(text, "stats boom"), text)
    check("stat read failure counted separately from source warnings",
          has(text, "statReadErrors=3"), text)
    check("failure report terminates", has(text, "records=3"), text)
    check("failures remain read-only", not has(allCalls(), "FORBIDDEN"), allCalls())
end)

run("spell cap marks only real truncation", function ()
    reset()
    SIM.registry = { A }
    SIM.spells[A] = {}
    for i = 1, 45 do
        SIM.spells[A][i] = { SpellUUID = string.format("S%02d", i),
                             Id = { Prototype = string.format("P%02d", i) } }
    end
    report()
    local capped = fields(rows("spells")[1] or "")[3]
    check("45 spells capped to 40", spellCount(capped) == 40, spellCount(capped))
    check("45 spells marked truncated", endsWith(capped, ",..."), capped)
    reset()
    SIM.registry = { A }
    SIM.spells[A] = {}
    for i = 1, 40 do
        SIM.spells[A][i] = { SpellUUID = string.format("S%02d", i),
                             Id = { Prototype = string.format("P%02d", i) } }
    end
    report()
    local exact = fields(rows("spells")[1] or "")[3]
    check("exactly 40 spells not falsely truncated", spellCount(exact) == 40
          and not endsWith(exact, ",..."), exact)
end)

run("command writes file and reports save failure", function ()
    reset()
    SIM.registry = { A }
    local text = command()
    check("command writes report file", text ~= nil and has(text, "record\t" .. A), text)
    check("command log names file", has(allLogs(), "wrote Script Extender/Chaos_spawn_log.txt"), allLogs())
    check("command log includes summary", has(allLogs(), "records=1"), allLogs())
    reset()
    SIM.registry = { A }
    local rejected = command("leaders")
    check("unsupported leaders filter is rejected", rejected == nil
          and has(allLogs(), "no leaders filter is inferred from name-ledger"), allLogs())
    local all = command("all")
    check("explicit all is accepted", all ~= nil and has(all, "record\t" .. A), all)
    reset()
    SIM.saveResult = false
    command()
    check("false save result reported", has(allLogs(), "chaos_log: write FAILED"), allLogs())
    reset()
    SIM.saveError = true
    command()
    check("throwing save reported", has(allLogs(), "chaos_log: write FAILED"), allLogs())
end)
"""


def lua_list(value):
    if value is None:
        return []
    return [value[i] for i in range(1, len(value) + 1)]


def run_common_checks():
    """Exercise the real Common.lua no-write snapshot and new exporters."""
    # Reuse the storage backend's robust SE proxy/host-variable fixtures, but do not run
    # its main scenario.  The initial boot has no store, leaving backend undecided.
    import sim_storage_backend as S
    S.LUA.execute(S.PRELUDE)
    g = S.LUA.globals()
    g.rec.modLoaded = False
    g.rec.useMod = False
    g.rec.useHost = False
    S.boot()
    # Populate both existing views AFTER boot, without resolving the backend.  The
    # read-only snapshot must merge them and must not create either probe marker.
    g.rec.modLoaded = True
    g.rec.useMod = True
    g.rec.useHost = True
    g.rec.hostVarsThrowsWrite = False
    g.rec.modvars = S.LUA.eval("{}")
    S.LUA.execute("rawset(hostStore, 'ChaosUL_Probe', nil); rawset(hostStore, 'ChaosUL_Names', nil); rawset(hostStore, 'ChaosUL_Gear', nil)")
    g.rec.modvars["SpawnNames"] = S.LUA.eval(
        '{ ["bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"] = "Zed",'
        '  ["aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"] = "Alpha" }')
    g.rec.modvars["ChaosLeaderNames"] = S.LUA.eval(
        '{ "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa|Alpha", "malformed" }')
    g.rec.modvars["ChaosLeakedGear"] = S.LUA.eval(
        '{ "item-a|Mob_aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",'
        '  "item-b|aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa" }')
    g.rec.modvars["ChaosProbeSpawns"] = S.LUA.eval(
        '{ "dddddddd-dddd-dddd-dddd-dddddddddddd|ProbeTemplate" }')
    g.hostStore["ChaosUL_Names"] = S.LUA.eval(
        '{ "cccccccc-cccc-cccc-cccc-cccccccccccc|HostName" }')
    g.hostStore["ChaosUL_Gear"] = S.LUA.eval(
        '{ "item-c|cccccccc-cccc-cccc-cccc-cccccccccccc" }')

    failures = []
    checks = 0
    def check(name, condition, detail=""):
        nonlocal checks
        checks += 1
        if not condition:
            failures.append(name + ((": " + str(detail)) if detail else ""))

    spawn_result = g.SpawnNameEntries()
    spawn_rows = lua_list(spawn_result[0] if isinstance(spawn_result, tuple) else spawn_result)
    check("SpawnNameEntries returns two rows", len(spawn_rows) == 2, spawn_result)
    if len(spawn_rows) == 2:
        check("SpawnNameEntries sorted and parsed",
              str(spawn_rows[0]["guid"]).startswith("aaaaaaaa") and
              str(spawn_rows[0]["name"]) == "Alpha" and
              str(spawn_rows[1]["name"]) == "Zed", spawn_result)

    leader_result = g.LeaderNameEntries()
    leader_rows = lua_list(leader_result[0]) if isinstance(leader_result, tuple) else []
    check("LeaderNameEntries merges both existing views", len(leader_rows) == 3, leader_result)
    check("LeaderNameEntries retains malformed evidence",
          any(str(row["malformed"]) == "malformed" for row in leader_rows
              if row["malformed"] is not None), leader_result)
    gear_result = g.GearLedgerOwnersReadOnly()
    gear_rows = lua_list(gear_result[0]) if isinstance(gear_result, tuple) else []
    check("GearLedgerOwnersReadOnly dedups raw/named owner", len(gear_rows) == 2, gear_result)
    probe_result = g.ProbeSpawnEntries()
    probe_rows = lua_list(probe_result[0]) if isinstance(probe_result, tuple) else []
    check("ProbeSpawnEntries parses guid and template", len(probe_rows) == 1
          and str(probe_rows[0]["guid"]).startswith("dddddddd")
          and str(probe_rows[0]["template"]) == "ProbeTemplate", probe_result)
    snapshot = g.LedgerReadOnly("ChaosGroups")
    check("LedgerReadOnly reports available merged view", bool(snapshot[0]), snapshot)
    check("LedgerReadOnly note says no probe write", "no probe write" in str(snapshot[2]), snapshot)
    check("no modvar probe marker written", g.rec.modvars["ChaosStoreProbe"] is None,
          g.rec.modvars["ChaosStoreProbe"])
    check("no host probe marker written", g.hostStore["ChaosUL_Probe"] is None,
          g.hostStore["ChaosUL_Probe"])
    return failures, checks


def main():
    path = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_LOG
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    with open(BOOTSTRAP, encoding="utf-8") as handle:
        bootstrap = handle.read()
    with open(COMMON, encoding="utf-8") as handle:
        common = handle.read()
    with open(NEMESIS, encoding="utf-8") as handle:
        nemesis = handle.read()

    python_failures = []
    def pycheck(name, condition, detail=""):
        if not condition:
            python_failures.append(name + ((": " + str(detail)) if detail else ""))

    pycheck("BootstrapServer requires IdentityLog.lua",
            'Ext.Require("Server/IdentityLog.lua")' in bootstrap)
    pycheck("log registers chaos_log", 'Ext.RegisterConsoleCommand("chaos_log"' in source)
    pycheck("log uses documented report file", 'REPORT_FILE = "Chaos_spawn_log.txt"' in source)
    pycheck("log has no SE nil equality", not re.search(r"==\s*nil|~\s*=\s*nil", source))
    pycheck("log never reads the invalid character-stat Boosts property",
            "entry.Boosts" not in source)
    mutation = re.compile(
        r"\b(?:Osi\.(?:CreateAtObject|CreateAt|RequestDelete|RequestDeleteTemporary|SetTag|"
        r"AddPassive|RemovePassive|ApplyStatus|RemoveStatus|SetLevel|CharacterGiveEquipmentSet|"
        r"SetStoryDisplayName|SetFaction|SetOnStage)|Ext\.Entity\.Destroy|"
        r"Ext\.Vars\.Register(?:Mod|User)Variable)\s*\(")
    match = mutation.search(source)
    pycheck("log source contains no mutation calls", match is None,
            match.group(0) if match else "")
    for needle in ("function SpawnNameEntries", "function LeaderNameEntries",
                   "function ProbeSpawnEntries", "function GearLedgerOwnersReadOnly",
                   "LedgerReadOnly = readLedgerSnapshot"):
        pycheck("Common.lua exports " + needle, needle in common)
    pycheck("IdentityLog reads the minted CHAOS_TAG global",
            "Osi.IsTagged(guid, CHAOS_TAG)" in source)
    pycheck("prelude CHAOS_TAG matches Common.lua's frozen constant",
            'CHAOS_TAG = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"' in common)
    pycheck("Nemesis.lua exports shared snapshot", "function NemesisGuidsSnapshot" in nemesis)
    pycheck("Nemesis sweep uses shared snapshot", "local out = NemesisGuidsSnapshot()" in nemesis)

    rt = lupa.LuaRuntime(unpack_returned_tuples=True)
    rt.execute(PRELUDE)
    rt.globals()["__LOG_SOURCE"] = source
    try:
        rt.execute("assert(load(__LOG_SOURCE, '@IdentityLog.lua'))()")
        rt.execute(TESTS)
    except Exception as exc:
        python_failures.append("Lua harness execution: " + str(exc))
    passed = int(rt.globals()["PASSED"])
    failed = int(rt.globals()["FAILED"])
    lua_failures = [str(rt.globals()["FAILS"][i]) for i in range(1, len(rt.globals()["FAILS"]) + 1)]
    try:
        common_failures, common_checks = run_common_checks()
    except Exception as exc:
        common_failures, common_checks = ["Common.lua harness execution: " + str(exc)], 1
    for failure in lua_failures + python_failures + common_failures:
        print("FAIL:", failure)
    total = passed + failed + len(python_failures) + len(common_failures)
    print(f"identity log: {passed}/{total} checks passed ({os.path.basename(path)})")
    print(f"common read-only exporters: {common_checks - len(common_failures)}/{common_checks} checks passed")
    ok = failed == 0 and not python_failures and not common_failures
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
