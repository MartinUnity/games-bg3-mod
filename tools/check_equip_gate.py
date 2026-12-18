#!/usr/bin/env python3
"""Gate for the v3.110 equipment-gate consistency rule (owner request 2026-12-18).

Rule: WHO gets equipment is decided by the creature's OWN proficiency group
(`entry.prof`), everywhere - never by the fight's creature type. The wild path already
worked this way (Wild.lua:699/710); v3.110 aligned the reinforcement spawn sites in
Chaos.lua (pack members, team-pool fallback, leaders). CHAOST team entries carry no
prof field and keep their explicit always-equip (true / teamLeader).

Checks:
  1) static: Chaos.lua has exactly one canEquip helper; no coarse type gate remains as
     a spawnCreature doEquip argument; the CHAOST always-equip path is preserved;
     Wild.lua keeps its two prof gates.
  2) logic: the REAL canEquip helper (extracted from Chaos.lua) is run against the REAL
     CreatureDB.lua in lupa - every equipped entry must carry a non-empty prof and vice
     versa, plus semantic spot checks (minotaur/mind flayer equipped; wolf/imp/werewolf
     not). Prints the census and the newly-equipped non-humanoid list.

Run:
    /tmp/opencode/luachk/bin/python tools/check_equip_gate.py
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                   "ScriptExtender", "Lua", "Server")
CHAOS = os.path.join(LUA, "Chaos.lua")
WILD = os.path.join(LUA, "Wild.lua")
DB = os.path.join(LUA, "CreatureDB.lua")

FAIL = []


def check(name, cond, detail=""):
    print(("  ok   " if cond else "  FAIL ") + name + (f"  [{detail}]" if detail and not cond else ""))
    if not cond:
        FAIL.append(name)


def main():
    chaos = open(CHAOS, encoding="utf-8").read()
    wild = open(WILD, encoding="utf-8").read()

    # 1) static call-site assertions
    helpers = re.findall(r"local function canEquip\(entry\)\n.*?\nend", chaos, re.S)
    check("exactly one canEquip helper in Chaos.lua", len(helpers) == 1, str(len(helpers)))
    if len(helpers) != 1:
        print("FAIL: cannot run the logic census without the helper")
        return 1
    check("no coarse etype gate left as doEquip arg",
          'etype == "Humanoid", base)' not in chaos)
    check("no coarse ltype gate left as doEquip arg",
          'ltype == "Humanoid", base)' not in chaos)
    check("pack + team-fallback sites use canEquip(e)",
          chaos.count("canEquip(e), base)") == 2, str(chaos.count("canEquip(e), base)")))
    check("leader site uses teamLeader or canEquip(leader)",
          chaos.count("teamLeader or canEquip(leader), base)") == 1)
    check("CHAOST team path keeps explicit always-equip",
          "teamLevel, true, base)" in chaos)
    check("Wild.lua keeps its two prof gates",
          wild.count("entry.prof ~= nil and entry.prof ~= \"\"") == 2,
          str(wild.count("entry.prof ~= nil and entry.prof ~= \"\"")))

    # 2) logic census: real helper x real DB
    from lupa import LuaRuntime
    rt = LuaRuntime(unpack_returned_tuples=True)
    rt.execute(open(DB, encoding="utf-8").read())          # pure data: CHAOS_DB = {...}
    g = rt.globals()
    g["__HELPER"] = helpers[0] + "\nreturn canEquip"
    rt.execute("""
canEquip = assert(load(__HELPER))()
CENSUS = {}
NEWLY = {}
for t, list_ in pairs(CHAOS_DB) do
    local eq, tot = 0, 0
    for _, e in ipairs(list_) do
        tot = tot + 1
        local prof = e.prof ~= nil and e.prof ~= ""
        if canEquip(e) ~= prof then
            error("canEquip disagrees with prof on " .. tostring(e.id))
        end
        if canEquip(e) then
            eq = eq + 1
            if t ~= "Humanoid" then NEWLY[#NEWLY + 1] = t .. ": " .. (e.nm or e.id) end
        end
    end
    CENSUS[t] = { eq = eq, tot = tot }
end
-- semantic spot checks
local function find(nm)
    for t, list_ in pairs(CHAOS_DB) do
        for _, e in ipairs(list_) do
            if e.nm == nm then return e, t end
        end
    end
end
SPOT = {}
for _, nm in ipairs({ "Minotaur", "Mind Flayer", "Azer", "Skeleton", "Wolf", "Imp",
                      "Werewolf", "Owlbear", "Hook Horror", "Ogre", "Displacer Beast" }) do
    local e, t = find(nm)
    SPOT[nm] = e and { equip = canEquip(e), type = t } or nil
end
""")
    census = g["CENSUS"]
    newly = list(g["NEWLY"].values()) if g["NEWLY"] else []
    spot = g["SPOT"]

    print("census (equipped / total per type):")
    for t in sorted(census.keys()):
        c = census[t]
        print(f"  {t:14} {int(c['eq']):>4} / {int(c['tot']):<4}")
    check("non-humanoid prof-carriers now equipable (the power-gap lever)",
          len(newly) > 0, str(len(newly)))
    print(f"newly-equipped non-humanoid entries ({len(newly)}):")
    for n in sorted(newly):
        print("  " + n)

    def spot_eq(nm):
        s = spot[nm]  # lupa Lua table: absent key reads as None
        return bool(s and s["equip"])

    for nm, want in [("Minotaur", True), ("Mind Flayer", True), ("Azer", True),
                     ("Skeleton", True), ("Ogre", True), ("Wolf", False),
                     ("Imp", False), ("Werewolf", False), ("Owlbear", False),
                     ("Hook Horror", False), ("Displacer Beast", False)]:
        s = spot[nm]
        check(f"spot: {nm} equip={want}", s is not None and bool(s["equip"]) == want,
              "not in DB" if s is None else str(s["equip"]))

    print("PASS" if not FAIL else f"FAIL ({len(FAIL)}): {FAIL}")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
