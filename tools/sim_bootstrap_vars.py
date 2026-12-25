"""Regression gate for the persistent nemesis-trigger variable registration.

The trigger ledger is written by Server/Nemesis.lua, but SE only restores a mod
variable if its prototype was registered before save deserialization. Execute
both real bootstrap files with recording stubs and check the mod-variable and
fallback user-variable names on both sides.

Run with the lupa venv:
    /tmp/opencode/luachk/bin/python tools/sim_bootstrap_vars.py
"""
import os
import sys

import lupa

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_ROOT = os.path.join(
    REPO, "mods", "chaos-reinforcements", "Mods", "ChaosReinforcements",
    "ScriptExtender", "Lua"
)
BOOTSTRAPS = ("BootstrapServer.lua", "BootstrapClient.lua")
TRIGGER_MOD_VAR = "ChaosNemesisTrigger"
TRIGGER_USER_VAR = "ChaosUL_NemesisTrigger"

PRELUDE = r"""
ModuleUUID = "d5afd252-101b-449b-ae74-c792a73d64ff"
registeredMod, registeredUser = {}, {}
Ext = {
    Vars = {
        RegisterModVariable = function(uuid, name, opts)
            registeredMod[name] = { uuid = uuid, opts = opts }
            return true
        end,
        RegisterUserVariable = function(name, opts)
            registeredUser[name] = { opts = opts }
            return true
        end,
    },
    Require = function(name) return true end,
    Print = function(...) return true end,
}
function log(...) return nil end
"""

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def main():
    for filename in BOOTSTRAPS:
        path = os.path.join(LUA_ROOT, filename)
        lua = lupa.LuaRuntime(unpack_returned_tuples=True)
        lua.execute(PRELUDE)
        with open(path, encoding="utf-8") as handle:
            lua.execute(handle.read())
        mod = lua.globals().registeredMod
        user = lua.globals().registeredUser
        side = "server" if filename == "BootstrapServer.lua" else "client"

        # Controls prove that the real bootstrap executed and recorded calls.
        check(side + ": existing mod var control", mod["ChaosGroups"] is not None)
        check(side + ": existing user var control", user["ChaosUL_Groups"] is not None)

        trigger = mod[TRIGGER_MOD_VAR]
        check(side + ": trigger mod var registered", trigger is not None,
              TRIGGER_MOD_VAR)
        if trigger is not None:
            opts = trigger["opts"]
            check(side + ": trigger mod var is persistent",
                  opts["Server"] == True and opts["Client"] == True
                  and opts["Persistent"] == True, opts)
        else:
            check(side + ": trigger mod var is persistent", False, "not registered")

        fallback = user[TRIGGER_USER_VAR]
        check(side + ": trigger fallback user var registered", fallback is not None,
              TRIGGER_USER_VAR)
        if fallback is not None:
            opts = fallback["opts"]
            check(side + ": trigger fallback user var is persistent",
                  opts["Server"] == True and opts["Client"] == True
                  and opts["Persistent"] == True, opts)
        else:
            check(side + ": trigger fallback user var is persistent", False,
                  "not registered")

    failed = [result for result in results if not result[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
