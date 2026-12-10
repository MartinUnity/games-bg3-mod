#!/usr/bin/env python3
"""Offline syntax check for every .lua file in the mod workspace.

Nothing in the repo loads the Server VM, so a typo in Chaos.lua used to surface as a
dead engine in-game. Run with the lupa venv:

    /tmp/opencode/luachk/bin/python tools/lint_lua.py [mods/chaos-reinforcements]

This only PARSES (load() never runs the chunk), so it cannot tell you about runtime
problems - the sim_*.py harnesses do that for the logic they cover.
"""
import glob
import os
import sys

import lupa

LUA_GLOB = "Mods/ChaosReinforcements/ScriptExtender/Lua/**/*.lua"


def main() -> int:
    root = sys.argv[1] if len(sys.argv) > 1 else "mods/chaos-reinforcements"
    files = sorted(glob.glob(os.path.join(root, LUA_GLOB), recursive=True))
    if not files:
        print(f"lint_lua: no .lua files under {root}/{LUA_GLOB}", file=sys.stderr)
        return 2

    rt = lupa.LuaRuntime(unpack_returned_tuples=True)
    # load() as a Lua-side helper: the Python side cannot unpack Lua's
    # (function|nil, err) return reliably across lupa versions.
    rt.execute("""
        function chaos_lint(src, name)
          local f, e = load(src, name)
          if f == nil then return false, tostring(e) end
          return true, ''
        end
    """)
    lint = rt.eval("chaos_lint")

    bad = 0
    for path in files:
        ok, msg = lint(open(path, encoding="utf-8").read(), path)
        if not ok:
            bad += 1
            print(f"FAIL {path}: {msg}")
    print(f"lint_lua: {len(files)} files, {bad} syntax error(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
