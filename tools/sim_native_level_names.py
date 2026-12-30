"""Offline regression for the display-only native-level name suffix.

Loads the REAL Server/Common.lua and Server/Flavor.lua against the stubbed Ext/Osi
world from sim_hp_gates.py.  The label is derived from Osi.GetLevel after spawn; it
must never call Osi.SetLevel or change stats, HP, AC, progressions, or budgets.

Usage:
    /tmp/opencode/luachk/bin/python3 tools/sim_native_level_names.py
    /tmp/opencode/luachk/bin/python3 tools/sim_native_level_names.py \
        /path/to/pre-fix/Common.lua /path/to/pre-fix/Flavor.lua

The optional paths are for mutation testing: the preserved pre-fix files must fail
this harness, while the fixed working-tree files must pass.
"""
import os
import sys

import lupa

import sim_hp_gates as H

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
                      "ScriptExtender", "Lua", "Server")
DEFAULT_COMMON = os.path.join(SERVER, "Common.lua")
DEFAULT_FLAVOR = os.path.join(SERVER, "Flavor.lua")
COMMON = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_COMMON
FLAVOR = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_FLAVOR

# sim_hp_gates owns the robust real-Common stubs (including throwing level reads).
H.TARGET = COMMON

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def lua(expr):
    return H.LUA.eval(expr)


def execute(src):
    H.LUA.execute(src)


def reset_world():
    execute(r"""
SIM.levels = {}
SIM.entities = {}
SIM.races = {}
SIM.has = {}
SIM.appliedStatus = {}
SIM.dead = {}
SIM.players = {}
rec.modvars = {}
rec.timers = {}
rec.renames = {}
rec.renameErrors = {}
rec.applied = {}
rec.removed = {}
rec.setLevelCalls = 0
""")


def set_entity(guid, name):
    # Use Lua string literals through %q-style escaping; all test values are ASCII.
    def q(s):
        return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
    execute("simNamedEntity(%s, %s)" % (q(guid), q(name)))


def set_level(guid, level):
    execute("SIM.levels[%s] = %s" % ('"' + guid + '"', str(level)))


def clear_level(guid):
    execute("SIM.levels[%s] = nil" % ('"' + guid + '"'))


def run_timer():
    return bool(lua("simRunTimer()"))


def run_all_timers(limit=20):
    return int(lua("simRunAllTimers(%d)" % limit))


def rename_count():
    return int(lua("#rec.renames"))


def last_rename():
    if rename_count() == 0:
        return None
    return lua("rec.renames[#rec.renames].name")


def display_name(guid):
    return lua("simDisplayName(%s)" % ('"' + guid + '"'))


def spawn_name(guid):
    return lua("rec.modvars.SpawnNames and rec.modvars.SpawnNames[%s]" % ('"' + guid + '"'))


def leader_entries():
    value = lua("rec.modvars.ChaosLeaderNames")
    if value is None:
        return []
    return [str(value[i]) for i in range(1, len(value) + 1)]


TEST_STUBS = r"""
-- Test-only recorders and entity names.  No production function is replaced here
-- except the engine boundary calls, which are the points under test.
rec.renames = {}
rec.renameErrors = {}
Osi.SetStoryDisplayName = function (guid, name)
    if rec.renameErrors[guid] then error("rename fault") end
    local text = tostring(name)
    rec.renames[#rec.renames + 1] = { guid = guid, name = text }
    local ent = SIM.entities[guid]
    if ent and ent.DisplayName and ent.DisplayName.Name then
        ent.DisplayName.Name.Get = function () return text end
    end
    return nil                         -- Osiris CALLs return nil even on success
end
Osi.SetLevel = function ()
    rec.setLevelCalls = rec.setLevelCalls + 1
    error("FORBIDDEN: native-level name patch called Osi.SetLevel")
end
Announce = function (...) end
GiveLeaderGold = function (...) end

function simNamedEntity(guid, name)
    local ent = { guid = guid, DisplayName = { Name = {} } }
    ent.DisplayName.Name.Get = function () return name end
    SIM.entities[guid] = ent
end
function simDisplayName(guid)
    local ent = SIM.entities[guid]
    if not ent or not ent.DisplayName or not ent.DisplayName.Name then return nil end
    return ent.DisplayName.Name:Get()
end
function simRunTimer()
    local t = table.remove(rec.timers, 1)
    if not t then return false end
    t.fn()
    return true
end
function simRunAllTimers(limit)
    local n = 0
    while #rec.timers > 0 and n < (limit or 20) do
        simRunTimer()
        n = n + 1
    end
    return n
end
function simCaptureNative(guid, name)
    if type(NativeLevelName) ~= "function" then
        SIM.capturedName = name
        SIM.capturedLabeled = false
        return
    end
    local text, labeled = NativeLevelName(guid, name)
    SIM.capturedName = text
    SIM.capturedLabeled = labeled
end
"""


def boot():
    H.boot()
    src = open(FLAVOR, encoding="utf-8").read()
    fn = H.LOAD(src, "Flavor.lua")
    assert fn is not None, "Flavor.lua does not parse: " + FLAVOR
    fn()
    execute(TEST_STUBS)
    reset_world()


def helper_available():
    return lua("type(NativeLevelName)") == "function"


def capture_native(guid, name):
    def q(s):
        return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
    execute("simCaptureNative(%s, %s)" % (q(guid), q(name)))
    return lua("SIM.capturedName"), bool(lua("SIM.capturedLabeled"))


def main():
    boot()
    check("real Common.lua and Flavor.lua load", True)
    check("native-level helper is present", helper_available(),
          "pre-fix source has no NativeLevelName helper")

    print("\n== A. formatting is read-only, honest, and idempotent ==")
    reset_world()
    set_entity("mob", "Minotaur")
    set_level("mob", 1)
    if helper_available():
        text, labeled = capture_native("mob", "Minotaur")
        check("level 1 becomes Minotaur [L1]", text == "Minotaur [L1]" and labeled, text)
        text2, labeled2 = capture_native("mob", text)
        check("reapplying does not duplicate the suffix",
              text2 == "Minotaur [L1]" and labeled2, text2)
        set_level("mob", 6)
        text3, labeled3 = capture_native("mob", text2)
        check("a changed real level replaces rather than stacks",
              text3 == "Minotaur [L6]" and labeled3, text3)
        check("base-name stripping removes one native suffix",
              lua("NativeLevelBase('Minotaur [L6]')") == "Minotaur")
    else:
        for name in ("level 1 becomes Minotaur [L1]",
                     "reapplying does not duplicate the suffix",
                     "a changed real level replaces rather than stacks",
                     "base-name stripping removes one native suffix"):
            check(name, False, "helper absent")

    print("\n== B. failed level reads never invent a label ==")
    reset_world()
    set_entity("mob", "Minotaur [L4]")
    clear_level("mob")
    if helper_available():
        text, labeled = capture_native("mob", "Minotaur [L4]")
        check("throwing level read preserves the existing text",
              text == "Minotaur [L4]" and not labeled, text)
        check("failed read never produces [L?]", "[L?]" not in str(text), text)
    else:
        check("throwing level read preserves the existing text", False, "helper absent")
        check("failed read never produces [L?]", False, "helper absent")

    print("\n== C. real FlavorNameFix names a settled production spawn ==")
    reset_world()
    set_entity("mob", "Minotaur")
    set_level("mob", 1)
    execute("FlavorNameFix('mob', 'Minotaur')")
    check("name fix uses the existing timer ladder", run_timer())
    check("ordinary spawn receives the post-spawn level suffix",
          display_name("mob") == "Minotaur [L1]" and last_rename() == "Minotaur [L1]",
          display_name("mob"))
    check("the SpawnNames ledger stores the applied label",
          spawn_name("mob") == "Minotaur [L1]", spawn_name("mob"))

    execute("FlavorNameFix('mob', 'Minotaur')")
    before = rename_count()
    run_timer()
    check("re-running name fix is idempotent", rename_count() == before,
          "rename count %d -> %d" % (before, rename_count()))
    set_level("mob", 6)
    execute("FlavorNameFix('mob', 'Minotaur')")
    run_timer()
    check("a later real level replaces the old suffix",
          display_name("mob") == "Minotaur [L6]", display_name("mob"))

    print("\n== D. an unsettled level read retries, then succeeds ==")
    reset_world()
    set_entity("mob", "Minotaur")
    clear_level("mob")
    execute("FlavorNameFix('mob', 'Minotaur')")
    run_timer()
    check("failed first level read does not rename or invent [L?]",
          rename_count() == 0 and display_name("mob") == "Minotaur",
          display_name("mob"))
    check("failed first level read arms the existing retry path", lua("#rec.timers") > 0)
    # Install the level before the next attempt.  If the implementation retired the
    # retry, this check below still fails honestly.
    set_level("mob", 3)
    if lua("#rec.timers") > 0:
        run_timer()
    check("a later successful retry adds the suffix",
          display_name("mob") == "Minotaur [L3]", display_name("mob"))

    print("\n== E. permanent read failure preserves a nonblank existing name ==")
    reset_world()
    set_entity("mob", "Minotaur [L4]")
    clear_level("mob")
    execute("FlavorNameFix('mob', 'Minotaur')")
    run_all_timers()
    check("permanent failure never strips an existing suffix",
          display_name("mob") == "Minotaur [L4]", display_name("mob"))
    check("permanent failure never emits a placeholder",
          "[L?]" not in str(display_name("mob")), display_name("mob"))

    reset_world()
    set_entity("mob", "Not Found")
    clear_level("mob")
    execute("FlavorNameFix('mob', 'Minotaur')")
    run_all_timers()
    check("blank-name fallback remains usable without a level read",
          display_name("mob") == "Minotaur", display_name("mob"))

    print("\n== F. leader rename uses the same helper, not the toast text ==")
    reset_world()
    set_entity("leader", "Minotaur")
    set_level("leader", 7)
    execute("VillainName = function () return 'Vex the Cruel' end")
    execute("SIM.leaderReturn = FlavorLeaderCommon('leader', false, true)")
    check("leader display name receives the native suffix",
          display_name("leader") == "Vex the Cruel [L7]", display_name("leader"))
    check("leader toast/return wording remains the unlabelled villain name",
          lua("SIM.leaderReturn") == "Vex the Cruel", lua("SIM.leaderReturn"))
    check("leader ledger stores the applied label",
          any(entry == "leader|Vex the Cruel [L7]" for entry in leader_entries()),
          leader_entries())

    print("\n== F2. delayed ordinary naming cannot overwrite a leader ==")
    reset_world()
    set_entity("leader", "Dwarf Duelist")
    set_level("leader", 12)
    execute("VillainName = function () return 'Ygrul the Unforgiving' end")
    execute("FlavorNameFix('leader', 'Dwarf Duelist')")
    execute("SIM.leaderReturn = FlavorLeaderCommon('leader', false, true)")
    run_all_timers()
    check("a successful leader rename cancels the older ordinary namefix",
          display_name("leader") == "Ygrul the Unforgiving [L12]", display_name("leader"))
    check("the delayed ordinary attempt cannot replace the leader ledger entry",
          leader_entries() == ["leader|Ygrul the Unforgiving [L12]"], leader_entries())

    reset_world()
    set_entity("leader", "Dwarf Duelist")
    set_level("leader", 12)
    execute("VillainName = function () return 'Ygrul the Unforgiving' end")
    execute("FlavorNameFix('leader', 'Dwarf Duelist')")
    run_timer()
    execute("SIM.leaderReturn = FlavorLeaderCommon('leader', false, true)")
    run_all_timers()
    check("ordinary-first ordering still ends with the leader name",
          display_name("leader") == "Ygrul the Unforgiving [L12]", display_name("leader"))

    reset_world()
    set_entity("leader", "Dwarf Duelist")
    set_level("leader", 12)
    execute("VillainName = function () return 'Ygrul the Unforgiving' end")
    execute("rec.renameErrors.leader = true")
    execute("FlavorNameFix('leader', 'Dwarf Duelist')")
    execute("SIM.leaderReturn = FlavorLeaderCommon('leader', false, true)")
    execute("rec.renameErrors.leader = nil")
    run_all_timers()
    check("a failed leader rename does not cancel the ordinary fallback",
          display_name("leader") == "Dwarf Duelist [L12]", display_name("leader"))

    print("\n== G. save restore is suffix-aware and protects distinct leaders ==")
    reset_world()
    set_entity("mob", "Not Found")
    set_level("mob", 2)
    execute("rec.modvars.SpawnNames = { mob = 'Minotaur' }")
    execute("SweepSpawnNames('test')")
    check("ordinary save restore adds the current native suffix",
          display_name("mob") == "Minotaur [L2]", display_name("mob"))

    reset_world()
    set_entity("mob", "Minotaur [L1]")
    set_level("mob", 5)
    execute("rec.modvars.SpawnNames = { mob = 'Minotaur' }")
    execute("SweepSpawnNames('test')")
    check("ordinary save restore replaces a stale suffix",
          display_name("mob") == "Minotaur [L5]", display_name("mob"))

    reset_world()
    set_entity("mob", "Vex the Cruel")
    set_level("mob", 2)
    execute("rec.modvars.SpawnNames = { mob = 'Minotaur' }")
    before = rename_count()
    execute("SweepSpawnNames('test')")
    check("ordinary sweep does not overwrite a distinct leader name",
          display_name("mob") == "Vex the Cruel" and rename_count() == before,
          display_name("mob"))

    reset_world()
    set_entity("leader", "Unknown")
    set_level("leader", 8)
    execute("rec.modvars.ChaosLeaderNames = { 'leader|Vex the Cruel' }")
    execute("RestoreLeaderNames()")
    check("leader save restore migrates an old unsuffixed ledger entry",
          display_name("leader") == "Vex the Cruel [L8]", display_name("leader"))
    execute("rec.modvars.ChaosLeaderNames = { 'leader|Vex the Cruel [L8]' }")
    execute("RestoreLeaderNames()")
    check("leader restore does not duplicate an existing suffix",
          display_name("leader") == "Vex the Cruel [L8]", display_name("leader"))
    check("leader restore keeps one ledger entry per actor", len(leader_entries()) == 1,
          leader_entries())

    print("\n== H. production routes converge on the tested naming functions ==")
    chaos_src = open(os.path.join(SERVER, "Chaos.lua"), encoding="utf-8").read()
    wild_src = open(os.path.join(SERVER, "Wild.lua"), encoding="utf-8").read()
    nemesis_src = open(os.path.join(SERVER, "Nemesis.lua"), encoding="utf-8").read()
    check("wave members use FlavorNameFix", "FlavorNameFix(created, entry.nm)" in chaos_src)
    check("wave leaders use FlavorLeader", "FlavorLeader, created, host, true" in chaos_src)
    check("wild members use FlavorNameFix", "FlavorNameFix(mob, entry.nm)" in wild_src)
    check("wild leaders use FlavorLeaderCommon", "FlavorLeaderCommon(guid," in wild_src)
    check("nemesis members use FlavorNameFix", "FlavorNameFix(mob, m.name)" in nemesis_src)

    print("\n== I. mechanics boundary ==")
    common_src = open(COMMON, encoding="utf-8").read()
    flavor_src = open(FLAVOR, encoding="utf-8").read()
    # Comments may document the landmine; only executable Lua is relevant here.
    common_code = "\n".join(line.split("--", 1)[0] for line in common_src.splitlines())
    flavor_code = "\n".join(line.split("--", 1)[0] for line in flavor_src.splitlines())
    check("neither changed naming file calls Osi.SetLevel",
          "Osi.SetLevel" not in common_code and "Osi.SetLevel" not in flavor_code)
    check("the exercised paths never called the forbidden SetLevel stub",
          int(lua("rec.setLevelCalls")) == 0, lua("rec.setLevelCalls"))

    failed = [name for name, ok in results if not ok]
    print("\n%d/%d checks passed" % (len(results) - len(failed), len(results)))
    if failed:
        print("FAILURES:")
        for name in failed:
            print(" - " + name)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
