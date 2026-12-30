#!/usr/bin/env python3
"""Offline harness for the read-only !chaos_gear command in Server/Equip.lua (obs028).

Loads the REAL Equip.lua with stubbed Ext/Osi, then checks:
  - command registration and host/GUID target selection;
  - weapon/armor slot rows, empty slots, item GUIDs and Osi.GetTemplate names;
  - independent GetEquippedWeapon/GetEquippedShield cross-checks;
  - query/template errors are reported without aborting the remaining slots;
  - the command calls READ APIs ONLY (no equip/give/spawn/delete mutation).

Run with the lupa venv:
    /tmp/opencode/luachk/bin/python3 tools/sim_gear_command.py
An optional first argument loads another Equip.lua (used for pre-fix mutation evidence):
    /tmp/opencode/luachk/bin/python3 tools/sim_gear_command.py /path/to/prefix-Equip.lua
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_EQUIP = os.path.join(
    REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
    "ScriptExtender", "Lua", "Server", "Equip.lua",
)

STUBS = r"""
COMMANDS, LOG_LINES, CALLS = {}, {}, {}
function record(name) CALLS[name] = (CALLS[name] or 0) + 1 end
function log(...)
    local parts = {}
    for i = 1, select("#", ...) do
        local value = select(i, ...)
        parts[i] = tostring(value)
    end
    LOG_LINES[#LOG_LINES + 1] = table.concat(parts, " ")
end
Ext = {
    Osiris = { RegisterListener = function (name, arity, when, fn) end },
    Timer = {
        WaitFor = function (ms, fn) return true end,
        WaitForRealtime = function (ms, fn) return true end,
    },
    Events = { SessionLoaded = { Subscribe = function (self, fn) end } },
    IO = { SaveFile = function () return true end },
}
function Ext.RegisterConsoleCommand(name, fn) COMMANDS[name] = fn end
Osi = setmetatable({}, { __index = function (_, name)
    return function (...) record(name) return nil end
end })
ModuleUUID = "test-uuid"
RACE_TO_DONOR = {}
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

TESTS = r"""
check("chaos_gear console command registered", type(COMMANDS.chaos_gear) == "function",
      type(COMMANDS.chaos_gear))
check("GearSnapshot exported for the sim", type(GearSnapshot) == "function", type(GearSnapshot))

if type(COMMANDS.chaos_gear) == "function" and type(GearSnapshot) == "function" then
    local ITEMS = {
        ["Melee Main Weapon"] = "weapon-main",
        ["Melee Offhand Weapon"] = "weapon-off",
        ["Ranged Main Weapon"] = "weapon-ranged",
        ["Breast"] = "armor-guid",
        ["Underwear"] = "underwear-guid",
        ["Helmet"] = "helmet-guid",
    }
    local TEMPLATES = {
        ["weapon-main"] = "WPN_HUM_Shortsword_A_0_11111111-1111-1111-1111-111111111111",
        ["weapon-off"] = "WPN_HUM_Scimitar_A_0_22222222-2222-2222-2222-222222222222",
        ["weapon-ranged"] = "WPN_HUM_Longbow_A_0_33333333-3333-3333-3333-333333333333",
        ["armor-guid"] = "ARM_Leather_02ae5d88-8044-43df-8363-02a2900776db",
        ["underwear-guid"] = "ARM_Underwear_Halflings_78063154-288f-41aa-a99f-e56cbf601129",
        ["helmet-guid"] = "ARM_Helmet_Metal_44444444-4444-4444-4444-444444444444",
    }
    local ERROR_BREAST, ERROR_TEMPLATE = false, false
    local function readAPI(name, fn)
        Osi[name] = function (...)
            record(name)
            return fn(...)
        end
    end
    readAPI("GetHostCharacter", function () return "host-guid" end)
    readAPI("GetStatString", function (target) return "CHAOST_fighter_dual_L8" end)
    readAPI("GetLevel", function (target) return 8 end)
    readAPI("GetRace", function (target, which) return "Halfling" end)
    readAPI("GetDefaultEquipmentSet", function (target) return "EQP_Default" end)
    readAPI("GetEquippedItem", function (target, slot)
        if ERROR_BREAST and slot == "Breast" then error("breast read failed") end
        return ITEMS[slot]
    end)
    readAPI("GetTemplate", function (item)
        if ERROR_TEMPLATE and item == "armor-guid" then error("template read failed") end
        return TEMPLATES[item]
    end)
    readAPI("GetEquippedWeapon", function (target) return ITEMS["Melee Main Weapon"] end)
    readAPI("GetEquippedShield", function (target) return nil end)

    local rows = GearSnapshot("mob-guid")
    local bySlot = {}
    for _, row in ipairs(rows) do bySlot[row.slot] = row end
    check("snapshot has 15 slots + 2 API controls", #rows == 17, #rows)
    check("main melee weapon item", bySlot["Melee Main Weapon"].item == "weapon-main",
          bySlot["Melee Main Weapon"].item)
    check("main melee weapon template",
          bySlot["Melee Main Weapon"].template == TEMPLATES["weapon-main"],
          bySlot["Melee Main Weapon"].template)
    check("offhand melee weapon item", bySlot["Melee Offhand Weapon"].item == "weapon-off",
          bySlot["Melee Offhand Weapon"].item)
    check("ranged weapon item", bySlot["Ranged Main Weapon"].item == "weapon-ranged",
          bySlot["Ranged Main Weapon"].item)
    check("breast armor item", bySlot["Breast"].item == "armor-guid", bySlot["Breast"].item)
    check("breast armor template", bySlot["Breast"].template == TEMPLATES["armor-guid"],
          bySlot["Breast"].template)
    check("underwear item", bySlot["Underwear"].item == "underwear-guid",
          bySlot["Underwear"].item)
    check("empty boots stay empty", bySlot["Boots"].empty == true, bySlot["Boots"].empty)
    check("empty vanity body stays empty", bySlot["VanityBody"].empty == true,
          bySlot["VanityBody"].empty)
    check("weapon API cross-check", bySlot["api weapon"].item == "weapon-main",
          bySlot["api weapon"].item)
    check("shield API empty cross-check", bySlot["api shield"].empty == true,
          bySlot["api shield"].empty)

    CALLS = {}
    LOG_LINES = {}
    COMMANDS.chaos_gear("chaos_gear", "mob-guid")
    local text = table.concat(LOG_LINES, "\n")
    check("command logs target/stat/level/race",
          text:find("mob-guid", 1, true) and text:find("CHAOST_fighter_dual_L8", 1, true)
          and text:find("level 8", 1, true) and text:find("race Halfling", 1, true))
    check("command logs default equipment set", text:find("default set EQP_Default", 1, true))
    check("command logs main weapon and template",
          text:find("Melee Main Weapon item weapon-main template " .. TEMPLATES["weapon-main"], 1, true))
    check("command logs offhand weapon", text:find("Melee Offhand Weapon item weapon-off", 1, true))
    check("command logs breast template",
          text:find("Breast item armor-guid template " .. TEMPLATES["armor-guid"], 1, true))
    check("command logs empty boots", text:find("Boots empty", 1, true))
    check("command logs API controls", text:find("api weapon item weapon-main", 1, true)
          and text:find("api shield empty", 1, true))
    check("command reaches done", text:find("chaos_gear: done", 1, true))

    local ALLOWED = {
        GetHostCharacter = true, GetStatString = true, GetLevel = true, GetRace = true,
        GetDefaultEquipmentSet = true, GetEquippedItem = true, GetTemplate = true,
        GetEquippedWeapon = true, GetEquippedShield = true,
    }
    local unexpected = {}
    for name in pairs(CALLS) do
        if not ALLOWED[name] then unexpected[#unexpected + 1] = name end
    end
    check("command calls READ APIs ONLY", #unexpected == 0, table.concat(unexpected, ","))

    LOG_LINES = {}
    COMMANDS.chaos_gear("chaos_gear", "")
    text = table.concat(LOG_LINES, "\n")
    check("empty argument defaults to host", text:find("host-guid", 1, true))

    ERROR_BREAST = true
    LOG_LINES = {}
    COMMANDS.chaos_gear("chaos_gear", "mob-guid")
    text = table.concat(LOG_LINES, "\n")
    check("slot query error is explicit",
          text:find("Breast ERROR", 1, true) and text:find("breast read failed", 1, true), text)
    check("slot query error does not abort other rows",
          text:find("Melee Main Weapon item weapon-main", 1, true)
          and text:find("chaos_gear: done", 1, true))
    ERROR_BREAST = false

    ERROR_TEMPLATE = true
    LOG_LINES = {}
    COMMANDS.chaos_gear("chaos_gear", "mob-guid")
    text = table.concat(LOG_LINES, "\n")
    check("template error is explicit",
          text:find("Breast template readback ERROR", 1, true)
          and text:find("template read failed", 1, true), text)
    check("template error keeps item GUID visible", text:find("Breast item armor-guid template ?", 1, true))
    ERROR_TEMPLATE = false

    ITEMS["Boots"] = ""
    rows = GearSnapshot("mob-guid")
    bySlot = {}
    for _, row in ipairs(rows) do bySlot[row.slot] = row end
    check("empty-string item is EMPTY, not an item GUID", bySlot["Boots"].empty == true,
          bySlot["Boots"].item)
end
"""


def run_lua(src):
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute(STUBS)
    rt.globals()["__SRC"] = src
    rt.execute("assert(load(__SRC))()")
    rt.execute(TESTS)
    g = rt.globals()
    msgs_raw = str(rt.eval("table.concat(FAILS, '|')") or "")
    return int(g["PASSED"]), int(g["FAILED"]), [m for m in msgs_raw.split("|") if m]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_EQUIP
    with open(path, encoding="utf-8") as handle:
        src = handle.read()
    passed, failed, msgs = run_lua(src)
    for msg in msgs:
        print("   FAIL:", msg)
    total = passed + failed
    print(f"gear command: {passed}/{total} checks passed ({os.path.basename(path)})")
    print("PASS" if failed == 0 else "FAIL")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
