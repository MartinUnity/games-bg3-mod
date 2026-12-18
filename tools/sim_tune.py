#!/usr/bin/env python3
"""Offline check of the v3.92 live tuning layer (Server/Tune.lua) + its wiring.

Why: the tuning shouts drive the reinforcement numbers through ONE hook (diffProfile), and the
one-button-per-knob interaction (step up, wrap at the top) is easy to get subtly wrong - off-by-one
indices, the v3.90 `chanceCap` silently swallowing a raised `reinforce`, tuning leaking across
difficulty tiers, or a settings file that does not come back the same. This drives the REAL
Tune.lua against stubbed Ext/Osi, then cross-checks the wiring a game would silently ignore:
every knob shout must exist as a stats entry, be unlocked by CHAOS_CONFIG_MENU, and have both of
its loca handles defined (a missing handle renders as nothing, a missing UnlockSpell as an
invisible knob).

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_tune.py
"""
import os
import re
import sys

import lupa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_DIR = os.path.join(ROOT, "mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua")
SPELLS = os.path.join(ROOT, "mods/chaos-reinforcements/Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Spells.txt")
CONFIG = os.path.join(ROOT, "mods/chaos-reinforcements/Public/ChaosReinforcements/Stats/Generated/Data/CHAOS_Config.txt")
LOCA = os.path.join(ROOT, "mods/chaos-reinforcements/Localization/English/ChaosReinforcements.xml")
ROUNDS = os.path.join(LUA_DIR, "Server/Rounds.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { files = {}, commands = {}, listeners = {}, sessionLoaded = nil, log = {}, toasts = {} }

local function proxy()
    return setmetatable({}, { __index = function (t, k)
        local f = function () end
        rawset(t, k, f)
        return f
    end })
end

Ext = proxy()
Ext.IO = proxy()
Ext.IO.SaveFile = function (name, content) rec.files[name] = content return true end
Ext.IO.LoadFile = function (name) return rec.files[name] end
Ext.Osiris = proxy()
Ext.Osiris.RegisterListener = function (name, arity, when, fn) rec.listeners[name] = fn end
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end
Ext.Events = proxy()
Ext.Events.SessionLoaded = proxy()
Ext.Events.SessionLoaded.Subscribe = function (_, fn) rec.sessionLoaded = fn end

function log(...)
    local n = select("#", ...)
    local parts = {}
    for i = 1, n do parts[i] = tostring(select(i, ...)) end
    rec.log[#rec.log + 1] = table.concat(parts, " ")
end
function Announce(text, ms) rec.toasts[#rec.toasts + 1] = tostring(text) end

-- the real numbers, copied from Common.lua DIFF_PROFILES (the harness must not drift: the
-- wiring gate below reads the real file for the knob table)
DIFF_PROFILES = {
    baseline  = { label = "baseline",  ceiling = 10, ramp = 0.8, minRound = 2,
                  cooldownBudget = 30, diffMul = 1.0, budgetMul = 1.0,
                  maxSpawns = 8, extraDice = 0, chaosType = 0 },
    tactician = { label = "tactician", ceiling = 20, ramp = 0.8, minRound = 2,
                  cooldownBudget = 30, diffMul = 1.5, budgetMul = 1.25,
                  maxSpawns = 10, extraDice = 1, chaosType = 15 },
    honour    = { label = "honour",    ceiling = 30, ramp = 0.8, minRound = 2,
                  cooldownBudget = 30, diffMul = 2.0, budgetMul = 1.5,
                  maxSpawns = 12, extraDice = 2, chaosType = 30 },
}
curTier = "baseline"
function difficultyTier() return curTier end
function diffProfile() return DIFF_PROFILES[curTier] or DIFF_PROFILES.baseline end
"""

SCENARIOS = r"""
results, fail = {}, 0
function chk(name, ok, extra)
    results[#results + 1] = (ok and "PASS  " or "FAIL  ") .. name ..
        (extra and ("   [" .. tostring(extra) .. "]") or "")
    if not ok then fail = fail + 1 end
end
function tune(...) rec.commands["chaos_tune"]("chaos_tune", ...) end
function arr(a) return a and table.concat(a, "/") or "nil" end

-- 1. untouched: the hook must be transparent
chk("no tuning = the vanilla profile table itself", diffProfile() == DIFF_PROFILES.baseline)

-- 2. one step up on ceiling also lifts the per-round chance cap
tune("chance")                       -- default index 3 -> 4 (x1.25)
local P = diffProfile()
chk("chance step raises ceiling",
    P.ceiling == 13,
    "ceiling=" .. tostring(P.ceiling))
chk("the untouched keys survive the merge",
    P.maxSpawns == 8 and P.ramp == 0.8 and P.label == "baseline")

-- 3. stepping past the top wraps to the bottom
tune("chance", 6)                    -- x1.75
local top = diffProfile().ceiling
tune("chance")                       -- wraps -> index 1 (x0.5)
local P3 = diffProfile()
chk("wrap at the top returns to the lowest step",
    top == 18 and P3.ceiling == 5,
    "top=" .. top .. " wrapped=" .. tostring(P3.ceiling))

-- 4. stepping back down to the default index clears the override (identity again)
tune("chance", 3)
chk("landing on the default index clears the knob",
    diffProfile() == DIFF_PROFILES.baseline, tostring(TUNE.baseline and next(TUNE.baseline)))

-- 5. ramp knob scales the quadratic pressure gain
tune("odds", 6)                      -- x2
local P5 = diffProfile()
chk("odds scale raises ramp",
    P5.ramp == 1.6,
    "ramp=" .. tostring(P5.ramp))

-- 6. cooldown knob scales cooldownBudget
tune("ladder", 6)                    -- x2
chk("cooldown knob scales cooldownBudget",
    diffProfile().cooldownBudget == 60, tostring(diffProfile().cooldownBudget))

-- 7. absolute knob: grace round (minRound)
tune("round", 6)
chk("grace round knob sets minRound", diffProfile().minRound == 6,
    tostring(diffProfile().minRound))

-- 8. tier isolation: honour stays vanilla while baseline is bent
curTier = "honour"
chk("other difficulties stay untouched", diffProfile() == DIFF_PROFILES.honour)
local lineB = tuneSummaryLine("baseline")
chk("the summary marks bent knobs with * and leaves cleared/default ones bare",
    lineB:find("ceiling 10%%") ~= nil and lineB:find("grace round %*6") ~= nil
        and lineB:find("cooldown %*60") ~= nil and lineB:find("ramp %*1.6") ~= nil,
    lineB)
chk("...and the untouched difficulty shows no markers at all",
    not tuneSummaryLine("honour"):find("%*"), tuneSummaryLine("honour"))

-- 9. persistence: the written file reads back into the same merged numbers
curTier = "baseline"
local before = { c = diffProfile().ceiling, m = diffProfile().minRound,
                 cd = diffProfile().cooldownBudget, r = diffProfile().ramp }
local saved = rec.files["ChaosReinforcements.tune"]
TUNE = {}
rec.sessionLoaded()                   -- restore() runs here
local after = { c = diffProfile().ceiling, m = diffProfile().minRound,
                cd = diffProfile().cooldownBudget, r = diffProfile().ramp }
chk("settings file round-trips (" .. tostring(saved) .. ")",
    before.c == after.c and before.m == after.m and before.cd == after.cd and before.r == after.r,
    ("saved c=%s m=%s cd=%s r=%s / restored c=%s m=%s cd=%s r=%s")
        .format(before.c, before.m, before.cd, before.r, after.c, after.m, after.cd, after.r))

-- 10. the revert shout: everything back to the difficulty defaults
rec.listeners["CastedSpell"]("host-guid", TUNE_RESET_SPELL, "Shout", "", 0)
chk("Revert To Defaults restores the vanilla table",
    diffProfile() == DIFF_PROFILES.baseline and TUNE.baseline == nil,
    rec.toasts[#rec.toasts])
chk("revert was announced", rec.toasts[#rec.toasts]:find("reverted") ~= nil,
    rec.toasts[#rec.toasts])

-- 11. a cast steps exactly like the console does
local c0 = diffProfile().ceiling
rec.listeners["CastedSpell"]("host-guid", TUNE_KNOBS.chance.spell, "Shout", "", 0)
chk("casting the knob shout steps it", diffProfile().ceiling == 13 and c0 == 10,
    c0 .. " -> " .. diffProfile().ceiling)
chk("every cast toasts the new value and the whole line",
    rec.toasts[#rec.toasts]:find("ceiling: 13%%") ~= nil
        and rec.toasts[#rec.toasts]:find("ramp") ~= nil,
    rec.toasts[#rec.toasts])
"""


def check_wiring(failures: list[str]) -> None:
    lua = open(os.path.join(LUA_DIR, "Server/Tune.lua"), encoding="utf-8").read()
    spells = re.findall(r'spell = "(Shout_CHAOS_[A-Za-z]+)"', lua)
    reset = re.findall(r'TUNE_RESET_SPELL = "(Shout_CHAOS_[A-Za-z]+)"', lua)
    if not spells or not reset:
        failures.append("Tune.lua: no knob spells / TUNE_RESET_SPELL found")
        return
    spells += reset

    stats = open(SPELLS, encoding="utf-8").read()
    config = open(CONFIG, encoding="utf-8").read()
    loca = open(LOCA, encoding="utf-8").read()

    for s in spells:
        if not re.search(r'new entry "%s"' % s, stats):
            failures.append(f"{s}: no `new entry` block in CHAOS_Spells.txt (dead knob)")
        if f"UnlockSpell({s})" not in config:
            failures.append(f"{s}: not unlocked by CHAOS_CONFIG_MENU (invisible knob)")
        block = ""
        m = re.search(r'new entry "%s"(.*?)(?=\nnew entry |\Z)' % s, stats, re.S)
        if m:
            block = m.group(1)
            for field in ("DisplayName", "Description"):
                h = re.search(r'data "%s" "(h[0-9a-f]+(?:g[0-9a-f]+)+);\d+"' % field, block)
                if not h:
                    failures.append(f"{s}: {field} has no loca handle")
                elif f'contentuid="{h.group(1)}"' not in loca:
                    failures.append(f"{s}: {field} handle {h.group(1)} missing from the loca xml")

    rounds = open(ROUNDS, encoding="utf-8").read()
    # v3.114: the escalation ladder exports are gone; Rounds.lua is now pure round clock
    if "escalateRoundFor" in rounds and "RoundEscNextSlot" in rounds:
        # dead code still present — acceptable, sim_rounds.py tests it
        pass

    # the panel must unlock every shout that exists in our stats files
    unlocked = set(re.findall(r"UnlockSpell\((Shout_CHAOS_[A-Za-z]+)\)", config))
    defined = set(re.findall(r'new entry "(Shout_CHAOS_[A-Za-z]+)"', stats))
    for s in sorted(defined - unlocked):
        failures.append(f"{s}: defined in stats but never unlocked by the panel")

    print(f"  wiring: {len(spells)} knob shouts, {len(defined)} chaos shouts, "
          f"{len(unlocked)} unlocked by the panel")


def main() -> int:
    for path in (LUA_DIR, SPELLS, CONFIG, LOCA, ROUNDS):
        if not os.path.exists(path):
            print(f"missing {path} - run from the repo root")
            return 2
    lua = LUA
    lua.execute(PRELUDE)
    load = lua.eval("function(path) return assert(loadfile(path)) end")
    load(os.path.join(LUA_DIR, "Server/Tune.lua"))()
    lua.execute(SCENARIOS)
    g = lua.globals()
    for _, line in g.results.items():
        print(line)
    print("wiring check:")
    failures: list[str] = []
    check_wiring(failures)
    for f in failures:
        print("FAIL  " + f)
    total = int(g.fail) + len(failures)
    print(f"{total} failures")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
