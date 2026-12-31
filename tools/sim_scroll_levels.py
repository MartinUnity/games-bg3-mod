#!/usr/bin/env python3
"""Offline harness for the scroll holder cast-cap in Server/Equip.lua (curated-pools era).

History: owner bug report 2026-12-30 (beta tester) — a lvl-5 fight dropped a "Scroll of
Sunbeam" (BG3 lvl-6 spell). Owner ruling: a caster's scrolls are capped by the HOLDER's
max spell-slot level, ROUNDUP(mlvl/2) capped at 6. 2026-12-31 the loot pools became
curated data (tools/db_loot.csv -> LootPools.lua): the lvl-6 scrolls (Sunbeam, Chain
Lightning, Disintegrate) are keep=no, so the pool cannot drop them at all — this sim now
pins (a) the cap formula, (b) cap compliance across mlvl 1..12 against the generated
LOOT_SCROLL_LEVELS, (c) D3 (at most one scroll per caster), (d) low-mlvl casters in
top-tier groups still GET scrolls (band clamp + fail-closed reroll, not silence),
(e) non-caster roles untouched, and (f) in python, an independent cross-check of every
emitted scroll level against tools/spell_registry.py (pak-verified source).

Loads the REAL Server/LootPools.lua then the REAL Server/Equip.lua (stub pattern of
tools/sim_support_arrows.py). Run:
    /tmp/opencode/luachk/bin/python tools/sim_scroll_levels.py
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                   "ScriptExtender", "Lua", "Server")
EQUIP = os.path.join(LUA, "Equip.lua")
POOLS = os.path.join(LUA, "LootPools.lua")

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
RACE_TO_DONOR = { Human = "human", ElfHigh = "elf", DrowElf = "elf", HalfElf = "halfelf",
                  Dwarf = "dwarf", DwarfHill = "dwarf", Duergar = "dwarf", Halfling = "halfling",
                  Tiefling = "tiefling", Githyanki = "gith", Goblin = "goblin",
                  Goblinoid = "goblin", Hobgoblin = "goblin", HalfOrc = "halforc" }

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

EXPORT = ("return { supportSlot = supportSlot, maxScrollSpellLevel = maxScrollSpellLevel, "
          "memberBand = memberBand }")

TESTS = r"""
math.randomseed(20261231)

assert(load(__POOLS))()                       -- generated LOOT_POOLS / LOOT_SCROLL_LEVELS
local mod = assert(load(__SRC .. "\n" .. __EXPORT))()
local SL = LOOT_SCROLL_LEVELS

-- INDEPENDENT SPEC (owner rule 2026-12-30): max scroll spell level = ROUNDUP(mlvl/2), cap 6
local function specCap(mlvl) return math.min(6, math.ceil((mlvl or 1) / 2)) end
local expect = { [1]=1, [2]=1, [3]=2, [4]=2, [5]=3, [6]=3, [7]=4, [8]=4, [9]=5, [10]=5, [11]=6, [12]=6 }
for lvl, want in pairs(expect) do
    check("spec cap mlvl " .. lvl .. " == " .. want, specCap(lvl) == want, specCap(lvl))
    check("impl maxScrollSpellLevel(" .. lvl .. ") == " .. want,
        mod.maxScrollSpellLevel(lvl) == want, mod.maxScrollSpellLevel(lvl))
end
check("impl maxScrollSpellLevel(nil) == 1 (fail closed)", mod.maxScrollSpellLevel(nil) == 1)

local CASTER = { role = "caster", nm = "Caster" }
local HUNTER = { role = "ranged", nm = "Hunter" }

-- pool property: the retired lvl-6 scrolls (Sunbeam / Chain Lightning / Disintegrate,
-- keep=no in tools/db_loot.csv) cannot drop at all; highest curated scroll is lvl 5
local maxLvl = 0
for _, lvl in pairs(SL) do maxLvl = math.max(maxLvl, lvl) end
check("curated pools carry no scroll above spell level 5", maxLvl <= 5, maxLvl)

-- cap compliance sweep: every granted scroll <= holder cap, at most one per mob (D3)
for mlvl = 1, 12 do
    local cap = specCap(mlvl)
    local bad, overN, sawAny = 0, 0, false
    for _ = 1, 1500 do
        local role, band, picked = mod.supportSlot(CASTER, 3, 4, mlvl)
        check("mlvl " .. mlvl .. ": role is caster", role == "caster", tostring(role))
        local n = picked and #picked or 0
        if n > 1 then overN = overN + 1 end
        if n > 0 then sawAny = true end
        if picked then
            for _, s in ipairs(picked) do
                local lvl = SL[s[1]]
                if not lvl or lvl > cap then bad = bad + 1 end
            end
        end
    end
    check("mlvl " .. mlvl .. ": no over-cap or level-less scroll (cap " .. cap .. ")", bad == 0, bad)
    check("mlvl " .. mlvl .. ": D3 at most one scroll per mob", overN == 0, overN)
    if mlvl <= 2 then
        check("mlvl " .. mlvl .. ": low-mlvl caster in top-tier group still GETS scrolls", sawAny)
    end
end

-- non-caster roles untouched: ranged picks are arrows, never scrolls
local scrollLeak = 0
for _ = 1, 2000 do
    local role, band, picked = mod.supportSlot(HUNTER, 3, 4, 5)
    if picked then
        for _, s in ipairs(picked) do
            if tostring(s[1]):find("LOOT_SCROLL", 1, true) then scrollLeak = scrollLeak + 1 end
        end
    end
end
check("non-caster roles never draw scrolls", scrollLeak == 0, scrollLeak)
"""


def parse_generated_levels(path):
    """template id -> level, parsed from the generated LootPools.lua."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for m in re.finditer(r'\["(LOOT_SCROLL_[^"]+)"\] = (\d+)', f.read()):
            out[m.group(1)] = int(m.group(2))
    return out


def registry_levels():
    """display name (lower) -> level from tools/spell_registry.py (pak-verified)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "spell_registry", os.path.join(REPO, "tools", "spell_registry.py"))
    sr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sr)
    out = {}
    for _sid, (disp, lvl, _classes) in sr.REGISTRY.items():
        out.setdefault(disp.lower(), lvl)
    return out


def run_lua(pool_src, equip_src):
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute(STUBS)
    g = rt.globals()
    g["__POOLS"] = pool_src
    g["__SRC"] = equip_src
    g["__EXPORT"] = EXPORT
    rt.execute(TESTS)
    msgs_raw = str(rt.eval("table.concat(FAILS, '|')") or "")
    return int(g["PASSED"]), int(g["FAILED"]), [m for m in msgs_raw.split("|") if m]


def main():
    pool_src = open(POOLS, encoding="utf-8").read()
    equip_src = open(EQUIP, encoding="utf-8").read()
    passed, failed, msgs = run_lua(pool_src, equip_src)

    # independent python-side cross-check: generated levels vs the pak-verified registry.
    # Name mapping comes from the curated CSV (template_id -> row name), not from
    # CamelCase template names, which do not map reliably to display names.
    import csv as _csv
    reg = registry_levels()
    levels = parse_generated_levels(POOLS)
    tid2name = {}
    with open(os.path.join(REPO, "tools", "db_loot.csv"), newline="", encoding="utf-8") as f:
        for r in _csv.DictReader(f):
            if r["template_id"].strip():
                tid2name[r["template_id"].strip()] = r["name"].strip()
    checked = skipped = 0
    for tid, lvl in sorted(levels.items()):
        name = tid2name.get(tid, "")
        spell = re.sub(r"^Scroll of\s+", "", name, flags=re.I).strip().lower()
        if spell in reg:
            checked += 1
            if reg[spell] != lvl:
                failed += 1
                msgs.append(f"registry mismatch {tid} ({name}): generated {lvl} vs registry {reg[spell]}")
        else:
            skipped += 1
    print(f"registry cross-check: {checked} scroll levels verified against spell_registry.py, "
          f"{skipped} wiki-sourced (no registry entry)")

    for m in msgs:
        print("   FAIL:", m)
    print(f"scroll cast-cap sim: {passed - failed}/{passed} checks passed")
    print("PASS" if failed == 0 else "FAIL")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
