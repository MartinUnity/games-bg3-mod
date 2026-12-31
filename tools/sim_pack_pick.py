#!/usr/bin/env python3
"""Offline harness for the equipment-PACK pick in Server/Equip.lua (v3.89, obs #009).

Obs #009: our CHAOS_EQ_* packs shipped in Stats/Generated/Data/CHAOS_Equipment.txt, which is
the wrong channel - equipment packs are keyed on the file NAME Stats/Generated/Equipment.txt -
so the names never registered, Osi.CharacterGiveEquipmentSet silently did nothing (an Osiris
CALL returns nil for an unknown set too), and a reinforcement wave walked in bare-legged.

This harness loads the REAL Equip.lua and drives its real pick helpers against a stubbed
Ext.Stats.GetStats:
  - with our packs loaded  -> a CHAOS_EQ_* pack of the right band is handed out,
  - with our packs MISSING -> the vanilla EQP_* safety net is handed out instead,
  - with no Ext.Stats at all -> the old trust-the-name behaviour, no crash,
  - and every pack name the Lua can name must actually be DEFINED somewhere: our staged
    Equipment.txt, or vanilla Shared/Equipment.txt (extracted with tools/divine.sh).
  - obs032: real CreatureDB cambion entries override the broad live GetRace="Fiend" in
    both creatureOutfit and the full EquipMob path; Imp/Orthon negative controls prove
    that a global Fiend clothing mapping does not satisfy the regression.

Needs the lupa venv AGENTS.md documents (see tools/sim_rounds.py) and the game Data
dir (BG3_DATA override; default: this install). A missing vanilla Shared.pak is a FAIL,
never a silent skip. Run:
    /tmp/opencode/luachk/bin/python tools/sim_pack_pick.py
"""
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.environ.get(
    "BG3_DATA",
    "/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data",
)
EQUIP = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                     "ScriptExtender", "Lua", "Server", "Equip.lua")
POOLS = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                     "ScriptExtender", "Lua", "Server", "LootPools.lua")  # generated; Equip.lua needs LOOT_POOLS
COMMON = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                      "ScriptExtender", "Lua", "Server", "Common.lua")
DB = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                  "ScriptExtender", "Lua", "Server", "CreatureDB.lua")
OUR_PACKS = os.path.join(REPO, "mods", "chaos-reinforcements", "Public", "ChaosReinforcements",
                         "Stats", "Generated", "Equipment.txt")
VANILLA_PAK = os.path.join(GAME, "Shared.pak")
DIVINE = os.path.join(REPO, "tools", "divine.sh")
VANILLA_TXT = "/tmp/opencode/EQ_Shared_vanilla.txt"

STUBS = r"""
function log(...) return nil end
Ext = {
    Osiris = { RegisterListener = function (name, arity, when, fn) end },
    Timer = { WaitFor = function (ms, fn) return true end },
    Events = { SessionLoaded = { Subscribe = function (self, fn) end } },
    IO = { SaveFile = function () return true end },
}
function Ext.RegisterConsoleCommand(name, fn) end
Osi = setmetatable({}, { __index = function () return function () return nil end end })
ModuleUUID = "test-uuid"
-- RACE_TO_DONOR is loaded from the real Common.lua by run_lua() below;
-- do not maintain a second, drifting copy of the production race map here.

PASSED, FAILED, FAILS = 0, 0, {}
function check(name, cond, detail)
    if cond then
        PASSED = PASSED + 1
    else
        FAILED = FAILED + 1
        FAILS[#FAILS + 1] = name .. (detail and (" [got " .. tostring(detail) .. "]") or "")
    end
end
"""

# Equip.lua's helpers are file-locals; the appended return hands them to the test chunk.
EXPORT = ("return { pickPack = pickPack, bandCandidates = bandCandidates, "
          "EquipmentSetLoaded = EquipmentSetLoaded, EQUIP_PACKS = EQUIP_PACKS, "
          "EQUIP_PACKS_VANILLA = EQUIP_PACKS_VANILLA, ROBE_PACK = ROBE_PACK, "
          "ROBE_PACK_VANILLA = ROBE_PACK_VANILLA, UNDERWEAR_PACKS = UNDERWEAR_PACKS, "
          "OUTFIT_PACKS = OUTFIT_PACKS, CLOTHED_RACES = CLOTHED_RACES, OUR_PACK_NAMES = OUR_PACK_NAMES, "
          "creatureOutfit = creatureOutfit, outfitCandidates = outfitCandidates, "
          "EquipmentSetTable = EquipmentSetTable }")

TESTS = r"""
math.randomseed(20261207)

local function dbEntry(prefix)
    for _, group in pairs(CHAOS_DB or {}) do
        for _, entry in ipairs(group) do
            if entry.id:find(prefix, 1, true) == 1 then return entry end
        end
    end
    return nil
end

local OURS = { "CHAOS_EQ_Leather", "CHAOS_EQ_Studded", "CHAOS_EQ_Scale", "CHAOS_EQ_Chain",
               "CHAOS_EQ_Breastplate", "CHAOS_EQ_HalfPlate", "CHAOS_EQ_Ring", "CHAOS_EQ_Splint",
               "CHAOS_EQ_Plate", "CHAOS_EQ_Robe",
               "CHAOS_EQ_Outfit_Camp", "CHAOS_EQ_Outfit_Traveller", "CHAOS_EQ_Outfit_Shirt",
               "CHAOS_EQ_Outfit_Leathers", "CHAOS_EQ_Outfit_Rags", "CHAOS_EQ_Outfit_Rich",
               "CHAOS_EQ_Outfit_Noble" }
local VANILLA = { "EQP_Leather", "EQP_ScaleMail", "EQP_Splint", "EQP_Robe",
                  "EQ_Underwear_HalfElves" }
local NET = { light = "EQP_Leather", medium = "EQP_ScaleMail", heavy = "EQP_Splint" }

-- what the game's stats table reports, per scenario
local function statsReport(list)
    Ext.Stats = { GetStats = function (kind)
        local t = {}
        for _, n in ipairs(list) do t[#t + 1] = n end
        return t
    end }
end

local function union(a, b)
    local t = {}
    for _, n in ipairs(a) do t[#t + 1] = n end
    for _, n in ipairs(b) do t[#t + 1] = n end
    return t
end

for _, scenario in ipairs({ { name = "packs loaded", ours = true },
                            { name = "packs missing (obs #009 state)", ours = false },
                            { name = "named type unknown (live SE v33), no-arg fallback", ours = true,
                              brokenTypes = true } }) do
    local loaded = scenario.ours and union(OURS, VANILLA) or VANILLA
    if scenario.brokenTypes then
        -- live behaviour seen in the owner's console: GetStats("EquipmentSet") prints
        -- "Unknown stats entry type" on the C++ side and returns an EMPTY table; the no-arg
        -- call returns everything and has to be prefix-filtered
        Ext.Stats = { GetStats = function (kind)
            if kind == nil then
                local t = {}
                for _, n in ipairs(loaded) do t[#t + 1] = n end
                return t
            end
            return {}
        end }
    else
        statsReport(loaded)
    end
    -- fresh chunk per scenario: the loaded-set table is memoized inside the chunk
    local mod = assert(load(__SRC .. "\n" .. __EXPORT))()

    for _, n in ipairs(OURS) do
        check(scenario.name .. ": " .. n .. " reported " .. (scenario.ours and "loaded" or "missing"),
            mod.EquipmentSetLoaded(n) == (scenario.ours and true or false),
            tostring(mod.EquipmentSetLoaded(n)))
    end

    -- the band must always hand out a set the game knows
    for _, band in ipairs({ "light", "medium", "heavy" }) do
        for _ = 1, 25 do
            local got = mod.pickPack(mod.bandCandidates(band), band)
            check(scenario.name .. "/" .. band .. " yields a pack", got ~= nil)
            if got then
                check(scenario.name .. "/" .. band .. " pack is loaded",
                    mod.EquipmentSetLoaded(got) == true, got)
                if not scenario.ours then
                    check(scenario.name .. "/" .. band .. " falls back to the vanilla net",
                        got == NET[band], got)
                end
            end
        end
    end

    -- our own variety survives when the packs are there: a band shows more than one look
    if scenario.ours then
        local seen = {}
        for _ = 1, 60 do
            local got = mod.pickPack(mod.bandCandidates("medium"), "medium")
            if got then seen[got] = (seen[got] or 0) + 1 end
        end
        local kinds = 0
        for _ in pairs(seen) do kinds = kinds + 1 end
        check("medium band shows several looks", kinds >= 3, kinds)
    end

    -- no-armor routes: robe net + race underwear (vanilla name always resolvable)
    local robe = mod.pickPack({ mod.ROBE_PACK, mod.ROBE_PACK_VANILLA }, "robe")
    check(scenario.name .. " robe route resolves",
        robe == (scenario.ours and mod.ROBE_PACK or "EQP_Robe"), tostring(robe))
    local und = mod.pickPack({ mod.UNDERWEAR_PACKS.halfelf }, "underwear")
    check(scenario.name .. " halfelf underwear resolves",
        und == "EQ_Underwear_HalfElves", tostring(und))

    -- the obs #009 blind spot: an unloaded name is REJECTED, never handed to Osiris
    check(scenario.name .. " unknown pack rejected",
        mod.pickPack({ "CHAOS_EQ_DoesNotExist" }, "probe") == nil)
    -- the probe must have produced a real table (not nil) in every scenario, and the census
    -- must read it without crashing (v3.93.1: pairs() on the boolean from EquipmentSetLoaded("")).
    -- v3.99 keeps that census on the passive path HERE, because these scenarios define no
    -- Ext.Stats.Get - with no witness route the census is the only way to learn what registered.
    check(scenario.name .. ": probe produced a table", type(mod.EquipmentSetTable()) == "table",
        tostring(mod.EquipmentSetTable()))
    local okC, errC = pcall(DumpEquipmentSets, "^CHAOS_EQ_")
    check(scenario.name .. ": chaos_packs census does not crash", okC, tostring(errC))
    -- and in the fallback scenario the packs are still recognised as loaded
    if scenario.brokenTypes then
        check("fallback: our pack reported loaded", mod.EquipmentSetLoaded("CHAOS_EQ_Outfit_Camp") == true)
    end

    -- v3.93 obs #010: the creature (garment) route. Every outfit pack must be in OUR_PACK_NAMES
    -- (that is what the stats gate in EquipmentSetLoaded checks at runtime).
    for _, n in ipairs(mod.OUTFIT_PACKS) do
        check(scenario.name .. ": outfit pack " .. n .. " registered as ours",
            mod.OUR_PACK_NAMES[n] == true)
    end
    -- humanoid race resolves to that race's vanilla underwear pack (RACE_TO_DONOR -> UNDERWEAR)
    local cand, label = mod.creatureOutfit("Human")
    check(scenario.name .. ": Human -> underwear route",
        cand ~= nil and cand[1] == "EQ_Underwear_Humans", tostring(label))
    -- Live subrace aliases from obs 027 + earlier logs. This exercises the
    -- real Common.lua map loaded by run_lua(), not a test-only copy.
    local aliasCases = {
        { "Elf_WoodElf", "EQ_Underwear_Elves" },
        { "Drow_LolthSworn", "EQ_Underwear_Elves" },
        { "HalfElf_High", "EQ_Underwear_HalfElves" },
        { "HalfElf_Drow", "EQ_Underwear_HalfElves" },
        { "Gnome_Deep", "EQ_Underwear_Gnomes" },
        { "Gnome_Rock", "EQ_Underwear_Gnomes" },
        { "Dragonborn_Gold", "EQ_Underwear_Dragonborn" },
        { "Tiefling_Asmodeus", "EQ_Underwear_Tieflings" },
        { "Tiefling_Mephistopeles", "EQ_Underwear_Tieflings" },
        -- Obs031 natural neutral-pool aliases; dwarf follows the existing donor convention.
        { "Dwarf_GoldHill", "EQ_Underwear_Duergar" },
        { "Elf_HighElf", "EQ_Underwear_Elves" },
        { "Halfling_Lightfoot", "EQ_Underwear_Halflings" },
    }
    for _, case in ipairs(aliasCases) do
        cand, label = mod.creatureOutfit(case[1])
        check(scenario.name .. ": " .. case[1] .. " -> " .. case[2],
            cand ~= nil and cand[1] == case[2], tostring(label))
    end
    -- a clothed creature race gets our outfit ladder; every candidate must be a known pack
    cand, label = mod.creatureOutfit("Vampire")
    check(scenario.name .. ": Vampire -> outfit ladder", cand ~= nil and #cand == #mod.OUTFIT_PACKS,
        tostring(label))
    if cand then
        for _, n in ipairs(cand) do
            check(scenario.name .. ": outfit candidate " .. n .. " is one of ours",
                mod.OUR_PACK_NAMES[n] == true, n)
        end
        local got = mod.pickPack(cand, label or "outfit")
        if scenario.ours then
            check(scenario.name .. ": outfit pick resolves to a loaded pack",
                got ~= nil and mod.EquipmentSetLoaded(got) == true, tostring(got))
        else
            -- obs #009 state: an unregistered outfit pack is REJECTED, and the creature then
            -- keeps its vanilla look (the safe net for a creature is "give nothing")
            check(scenario.name .. ": outfit pick rejected when packs unregistered", got == nil, tostring(got))
        end
    end
    -- unknown race and missing race -> nil (the creature keeps exactly its vanilla look)
    check(scenario.name .. ": unknown race -> no outfit", mod.creatureOutfit("Spider") == nil)
    check(scenario.name .. ": no race -> no outfit", mod.creatureOutfit(nil) == nil)

    -- Obs032: live cambions report GetRace = "Fiend", so the exact pool entry must
    -- identify the template family instead of relying on that broad race string.
    -- obs040: BASE_Cambion_Male_ was blocklisted (dangling body CVRID -> invisible
    -- spawn, live-proven); it is no longer in the DB, so it is not asserted here.
    for _, prefix in ipairs({ "BASE_Cambion_Female_",
                              "Cambion_Male_PlanarAlly_", "Cambion_Male_WildMagic_" }) do
        local entry = dbEntry(prefix)
        check(scenario.name .. ": real DB entry " .. prefix, entry ~= nil, prefix)
        cand, label = mod.creatureOutfit("Fiend", entry)
        check(scenario.name .. ": cambion entry overrides broad Fiend race " .. prefix,
            entry ~= nil and cand ~= nil and #cand == #mod.OUTFIT_PACKS
                and label == "outfit/Cambion", tostring(label))
    end
    -- Negative controls: a broad Fiend = true fix would incorrectly dress these.
    for _, prefix in ipairs({ "Imp_", "Orthon_A_" }) do
        local entry = dbEntry(prefix)
        check(scenario.name .. ": real negative-control entry " .. prefix, entry ~= nil, prefix)
        check(scenario.name .. ": non-cambion Fiend keeps vanilla look " .. prefix,
            mod.creatureOutfit("Fiend", entry) == nil, prefix)
    end
    check(scenario.name .. ": Fiend without a template entry stays unmapped",
        mod.creatureOutfit("Fiend") == nil)

    -- the ladder rotates so a squad is not one costume
    local seen = {}
    for _ = 1, 60 do local c = mod.creatureOutfit("Ghoul") if c then seen[c[1]] = true end end
    local kinds = 0
    for _ in pairs(seen) do kinds = kinds + 1 end
    check(scenario.name .. ": outfit ladder varies", kinds >= 3, kinds)
end


-- no Ext.Stats at all (older SE): trust the name, never crash
Ext.Stats = nil
local mod = assert(load(__SRC .. "\n" .. __EXPORT))()
check("no Ext.Stats: name trusted", mod.pickPack({ "CHAOS_EQ_Plate" }, "heavy") == "CHAOS_EQ_Plate")

-- v3.94: the live SE v33 state - NO type name yields a census (C++ "Unknown stats entry type",
-- Lua gets an empty table). The gate then falls back to the per-name Ext.Stats.Get witness, and
-- the witness calibrates itself on vanilla pack names. Two outcomes must behave differently:
--   calibrated (vanilla controls visible)  -> our packs get an honest NO, never handed to Osiris,
--                                            the band falls back to the vanilla EQP_* net,
--   blind (vanilla controls invisible too) -> the witness says nothing: names stay trusted, and
--                                            !chaos_packs still has to run without crashing.
for _, witness in ipairs({ "calibrated", "blind" }) do
    local censusCalls = 0
    Ext.Stats = {
        GetStats = function (kind) censusCalls = censusCalls + 1 return {} end,
        Get = function (name, level, warnOnError)
            if witness == "blind" then return nil end
            for _, v in ipairs(VANILLA) do if v == name then return { probe = true } end end
            return nil
        end,
    }
    local mod = assert(load(__SRC .. "\n" .. __EXPORT))()
    -- v3.99 (owner's console paste): a passive verdict must NOT wake the GetStats census - its
    -- four "FetchStatEntries(): Unknown stats entry type" C++ lines are what the owner saw under
    -- !chaos_packtest and they read like a failure. The witness answers on its own here.
    local controlVerdict = mod.EquipmentSetLoaded("EQP_Robe")
    check(witness .. ": passive verdict does not wake the census", censusCalls == 0, censusCalls)
    -- forcing it (what !chaos_packs does) must still work, and still report nil on this build
    check(witness .. ": census stays nil when forced", mod.EquipmentSetTable(true) == nil,
        tostring(mod.EquipmentSetTable(true)))
    check(witness .. ": census CAN be forced", censusCalls > 0, censusCalls)
    -- the vanilla controls are what makes the witness's answer mean something
    local wantControl = (witness == "calibrated") and true or nil
    check(witness .. ": control EQP_Robe", controlVerdict == wantControl, tostring(controlVerdict))
    local wantOurs = nil          -- blind: UNCHECKED (nil); calibrated: honest NO (false)
    if witness == "calibrated" then wantOurs = false end
    for _, n in ipairs(OURS) do
        check(witness .. ": " .. n .. " verdict", mod.EquipmentSetLoaded(n) == wantOurs,
            tostring(mod.EquipmentSetLoaded(n)))
    end
    for _, band in ipairs({ "light", "medium", "heavy" }) do
        local got = mod.pickPack(mod.bandCandidates(band), band)
        check(witness .. "/" .. band .. " still resolves a pack", got ~= nil, tostring(got))
        if witness == "calibrated" then
            check(witness .. "/" .. band .. " falls back to the vanilla net", got == NET[band], tostring(got))
        end
    end
    local cand = mod.creatureOutfit("Vampire")
    local got = mod.pickPack(cand, "outfit/vampire")
    if witness == "calibrated" then
        check(witness .. ": unregistered outfit pack NOT handed to Osiris", got == nil, tostring(got))
    else
        check(witness .. ": blind witness keeps trusting the name", got ~= nil, tostring(got))
    end
    local okC, errC = pcall(DumpEquipmentSets, "^CHAOS_EQ_")
    check(witness .. ": chaos_packs verdict dump does not crash", okC, tostring(errC))
end

-- the !chaos_packs census must survive both states (it is what the owner reads in game)
for _, ours in ipairs({ true, false }) do
    statsReport(ours and union(OURS, VANILLA) or VANILLA)
    local ok, err = pcall(DumpEquipmentSets, "^CHAOS_EQ_")
    check("chaos_packs census runs (ours " .. tostring(ours) .. ")", ok, tostring(err))
end

-- Obs032 full-path regression: drive the REAL global EquipMob, not only its local
-- helpers. This proves the production call site passes the selected DB entry through.
local function captureEquipMob(entry)
    local calls = { packs = {}, armor = {}, logs = {} }
    Osi.GetRace = function () return "Fiend" end
    Osi.CharacterGiveEquipmentSet = function (target, pack)
        calls.packs[#calls.packs + 1] = tostring(pack)
        return nil             -- Osiris CALL: nil is success, not a refusal
    end
    Osi.TemplateAddTo = function (template, ...)
        if tostring(template):find("^ARM_") then
            calls.armor[#calls.armor + 1] = tostring(template)
        end
        return nil
    end
    Osi.GenerateTreasure = function (...) return nil end
    log = function (...)
        local parts = {}
        for i = 1, select("#", ...) do parts[i] = tostring(select(i, ...)) end
        calls.logs[#calls.logs + 1] = table.concat(parts, " ")
    end
    EquipMob("obs032-" .. tostring(entry.id):sub(1, 16), 10, entry, 1, false, false)
    calls.logText = table.concat(calls.logs, "\n")
    return calls
end

-- obs040: BASE_Cambion_Male_ blocklisted (dangling body CVRID); the female covers
-- the same cambion EquipMob path.
for _, prefix in ipairs({ "BASE_Cambion_Female_", "Cambion_Male_WildMagic_" }) do
    local entry = dbEntry(prefix)
    Ext.Stats = nil          -- trust pack names; the call capture is the witness here
    local mod = assert(load(__SRC .. "\n" .. __EXPORT))()
    local calls = captureEquipMob(entry)
    check("full EquipMob cambion gives one outfit pack " .. prefix,
        #calls.packs == 1, #calls.packs)
    check("full EquipMob cambion pack is from the outfit ladder " .. prefix,
        calls.packs[1] ~= nil and mod.OUR_PACK_NAMES[calls.packs[1]] == true,
        tostring(calls.packs[1]))
    check("full EquipMob cambion has no ARM-item fallback " .. prefix,
        #calls.armor == 0, table.concat(calls.armor, ","))
    check("full EquipMob cambion logs LOOK, not LOOK-SKIPPED Fiend " .. prefix,
        calls.logText:find("equip: LOOK ", 1, true) ~= nil
            and calls.logText:find("LOOK-SKIPPED Fiend", 1, true) == nil)
end

for _, prefix in ipairs({ "Imp_", "Orthon_A_" }) do
    local entry = dbEntry(prefix)
    Ext.Stats = nil
    assert(load(__SRC .. "\n" .. __EXPORT))()
    local calls = captureEquipMob(entry)
    check("full EquipMob non-cambion Fiend gets no outfit pack " .. prefix,
        #calls.packs == 0, table.concat(calls.packs, ","))
    check("full EquipMob non-cambion Fiend keeps the skip path " .. prefix,
        calls.logText:find("LOOK-SKIPPED Fiend", 1, true) ~= nil)
end
"""


def real_race_donor():
    """Load the production map, so alias regressions cannot hide in a stub."""
    src = open(COMMON, encoding="utf-8").read()
    match = re.search(r"RACE_TO_DONOR = \{(.*?)\n\}", src, re.S)
    if not match:
        raise RuntimeError(f"RACE_TO_DONOR not found in {COMMON}")
    return "RACE_TO_DONOR = {" + match.group(1) + "\n}"


def real_heavy_level():
    """Load the production armor threshold used by the full EquipMob path."""
    src = open(COMMON, encoding="utf-8").read()
    match = re.search(r"^HEAVY_LEVEL\s*=\s*\d+.*$", src, re.M)
    if not match:
        raise RuntimeError(f"HEAVY_LEVEL not found in {COMMON}")
    return match.group(0)


def run_lua(src):
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute(STUBS)
    rt.execute(real_heavy_level())
    rt.execute(real_race_donor())
    rt.execute(open(DB, encoding="utf-8").read())  # real pool entries for the obs032 regressions
    rt.execute(open(POOLS, encoding="utf-8").read())  # generated LOOT_POOLS/LOOT_SCROLL_LEVELS (Equip.lua draw data)
    g = rt.globals()
    g["__SRC"] = src
    g["__EXPORT"] = EXPORT
    rt.execute(TESTS)
    msgs_raw = str(rt.eval("table.concat(FAILS, '|')") or "")
    return int(g["PASSED"]), int(g["FAILED"]), [m for m in msgs_raw.split("|") if m]


def vanilla_pack_names():
    """Pack names vanilla defines (Shared/Equipment.txt) - divine-extracted, cached."""
    if not os.path.exists(VANILLA_PAK):
        return None
    if not os.path.exists(VANILLA_TXT):
        subprocess.run([DIVINE, "-g", "bg3", "-a", "extract-single-file",
                        "-s", VANILLA_PAK, "-f", "Public/Shared/Stats/Generated/Equipment.txt",
                        "-d", VANILLA_TXT], check=True, capture_output=True)
    txt = open(VANILLA_TXT, encoding="utf-8", errors="replace").read()
    return set(re.findall(r'^new equipment "([^"]+)"', txt, re.M))


def main():
    src = open(EQUIP, encoding="utf-8").read()

    # 1) the pack file must be in the channel the game reads (obs #009)
    wrong = os.path.join(os.path.dirname(OUR_PACKS), "Data", "CHAOS_Equipment.txt")
    if os.path.exists(wrong):
        print("FAIL: packs back in Stats/Generated/Data/ - that channel is 'new entry' only")
        return 1
    ours = re.findall(r'^new equipment "([^"]+)"',
                      open(OUR_PACKS, encoding="utf-8", errors="replace").read(), re.M)
    print(f"our Stats/Generated/Equipment.txt defines {len(ours)} packs")

    # 2) every pack name Equip.lua can hand out must be defined: ours or vanilla's
    lua_names = set(re.findall(r'"(CHAOS_EQ_[A-Za-z0-9_]+|EQP_[A-Za-z0-9_]+|EQ_Underwear_[A-Za-z0-9_]+)"', src))
    defined = set(ours)
    van = vanilla_pack_names()
    if van is None:
        print(f"FAIL: {VANILLA_PAK} not found - vanilla cross-check unavailable")
        return 1
    defined |= van
    print(f"vanilla Shared/Equipment.txt defines {len(van)} packs")
    missing = sorted(n for n in lua_names if n not in defined)
    for n in missing:
        print(f"  MISSING-DEFINITION: {n} is named by Equip.lua but defined in no stats file")
    print(f"pack-name gate: {len(lua_names) - len(missing)}/{len(lua_names)} defined")

    # 3) the real pick logic
    passed, failed, msgs = run_lua(src)
    for m in msgs:
        print("   FAIL:", m)
    print(f"pick logic: {passed}/{passed + failed} checks passed")

    ok = not missing and failed == 0
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
