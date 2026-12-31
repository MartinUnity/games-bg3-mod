#!/usr/bin/env python3
"""Offline check of the XP-tier feature (Server/XPTier.lua, obs044) + its wiring.

The feature scales the KILL XP of the mobs the chaos engine spawns via the victim
stats' XPReward Guid -> ExperienceRewards region (mechanism proven in-game,
obs044 rounds 1-3, docs/GOTCHAS.md §23): CHAOST_* entries get one session-wide
swap (XPApplyChaosEntries), vanilla-template spawns at the two gameplay spawn
sites get a refcounted swap window around CreateAtObject (XPSpawnWrapped).

Quarter semantics (owner decision 2026-01-01): TRUE 25%-of-current PER MOB.
CHAOST entries (Miniboss-native) swap to CHAOS_XP_QUARTER = floor(1/4 Miniboss);
a vanilla entry swaps to the quarter node of ITS OWN native category
(XP_QUARTER_MAP: Combatant/Pack/Elite/Miniboss -> minted nodes, Civilian/Zero ->
the Zero GUID). Unknown categories refuse the window (native rate, logged).

Drives the REAL XPTier.lua against stubbed Ext/Osi and asserts:
  - tier reader: absent/broken TuneXPTier -> Full (the safe native default);
  - Full tier / CHAOST_ template id / missing stat field / unreadable entry
    -> plain spawn, no swap, no timer (the skip matrix);
  - Quarter tier -> per-category window swap before the spawn (Pack-native Boar
    -> CHAOS_XP_QUARTER_PACK, Combatant-native -> _COMBATANT, Civilian -> Zero),
    delayed restore after; Zero-native entries need no swap at all;
  - unknown native category -> window REFUSED, plain spawn, nothing bent;
  - None tier -> every window swaps to the vanilla Zero GUID;
  - refcount: two overlapping opens share ONE swap; first close timer does not
    restore, second does;
  - stale-timer identity: force-close + reopen makes the OLD timer a no-op;
  - XPOnTierChanged force-closes windows and re-applies the CHAOST swap at the
    new tier; a stranded timer cannot touch the restored entry;
  - a throwing CreateAtObject still gets its window closed by the armed timer
    (the timer is armed BEFORE the spawn call);
  - a failed timer arm never strands a swapped entry (closed + restored at once);
  - the LevelGameplayStarted listener force-closes open windows;
  - XPApplyChaosEntries filters ^CHAOST_, skips entries already at the tier
    GUID, refuses unreadable ones, and never touches vanilla entries.
Python-side wiring cross-checks: every quarter node (name, UUID, L1-12 columns
= floor(1/4 of the vanilla category)) in the shipped Levelmaps lsx is referenced
in XPTier.lua, the XP_QUARTER_MAP keys are the vanilla category GUIDs,
BootstrapServer requires XPTier.lua after Tune.lua, both spawn sites guard with
type(XPSpawnWrapped), Common.lua's RunLoadWork hooks XPApplyChaosEntries, and
every CreatureDB entry carries the `stat` field the windows need.

Timers are fired BY INDEX in the order each test needs (not ms order) - the
stale-timer scenarios depend on firing an old timer while a new window lives.

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_xptier.py
"""
import os
import re
import sys

import lupa

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA_DIR = os.path.join(ROOT, "mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua")
XPTIER = os.path.join(LUA_DIR, "Server/XPTier.lua")
BOOTSTRAP = os.path.join(LUA_DIR, "BootstrapServer.lua")
CHAOS = os.path.join(LUA_DIR, "Server/Chaos.lua")
WILD = os.path.join(LUA_DIR, "Server/Wild.lua")
COMMON = os.path.join(LUA_DIR, "Server/Common.lua")
TUNE = os.path.join(LUA_DIR, "Server/Tune.lua")
CREATUREDB = os.path.join(LUA_DIR, "Server/CreatureDB.lua")
LSX = os.path.join(ROOT, "mods/chaos-reinforcements/Public/ChaosReinforcements/"
                         "Levelmaps/ExperienceRewards.lsx")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { timers = {}, log = {}, osiris = {}, spawns = {}, synced = {} }

local function proxy()
    return setmetatable({}, { __index = function (t, k)
        local f = function () end
        rawset(t, k, f)
        return f
    end })
end

Ext = proxy()
Ext.Timer = proxy()
Ext.Timer.WaitForRealtime = function (ms, fn)
    if SIM.timerThrows then error("WaitForRealtime boom") end
    rec.timers[#rec.timers + 1] = { ms = ms, fn = fn, fired = false }
    return true
end
Ext.Osiris = proxy()
Ext.Osiris.RegisterListener = function (ev, arity, timing, fn)
    rec.osiris[ev] = { arity = arity, timing = timing, fn = fn }
end

function log(...)
    local n = select("#", ...)
    local parts = {}
    for i = 1, n do parts[i] = tostring(select(i, ...)) end
    rec.log[#rec.log + 1] = table.concat(parts, " ")
end

SIM = { tier = 1, stats = {}, statNames = {}, spawnResult = "mob-1",
        spawnThrows = false, timerThrows = false }

-- the tier reader Tune.lua provides; scenarios nil it to test the absent case
function TuneXPTier() return SIM.tier end

-- stats stub: plain entries with a writable XPReward + Sync method
Ext.Stats = proxy()
Ext.Stats.Get = function (name) return SIM.stats[name] end
Ext.Stats.GetStats = function (kind) return SIM.statNames end

Osi = proxy()
Osi.CreateAtObject = function (tpl, anchor, a, b, c, d)
    rec.spawns[#rec.spawns + 1] = tostring(tpl)
    if SIM.spawnThrows then error("CreateAtObject boom") end
    return SIM.spawnResult
end
"""

SCENARIOS = r"""
results, fail = {}, 0
function chk(name, ok, extra)
    results[#results + 1] = (ok and "PASS  " or "FAIL  ") .. name ..
        (extra and ("   [" .. tostring(extra) .. "]") or "")
    if not ok then fail = fail + 1 end
end

-- tier targets
GUID_FULL    = "206b753f-bc3b-46af-98b9-0c711d98c678"   -- vanilla Miniboss (= Miniboss category)
GUID_QUARTER = "7a45e11f-7a43-4d45-bdfc-d2c0529916a3"   -- CHAOS_XP_QUARTER (Miniboss-derived)
GUID_ZERO    = "40806669-8c6b-4068-8bc4-07e4981bb020"   -- vanilla Zero (= Zero category)
-- per-category quarter nodes (this pak's Levelmaps)
GUID_Q_COMBATANT = "829816ca-71e1-426e-86e8-c51a3f34ff22"
GUID_Q_PACK      = "537270e4-3ec4-49b6-ad92-20fa5f425a97"
GUID_Q_ELITE     = "b2838b0c-95aa-44a2-b29a-542b37416887"
-- vanilla native category GUIDs (XP_QUARTER_MAP keys)
GUID_CAT_COMBATANT = "810b5510-6748-4c8e-bef0-d990880ed1dd"
GUID_CAT_PACK      = "c1d87aaa-7548-44da-b9dd-d17b027a3885"   -- Boar's native reward
GUID_CAT_ELITE     = "4ee02692-eb98-43a6-803f-2da645364568"
GUID_CAT_CIVILIAN  = "c83d6caa-c5c3-4356-b55c-8d634535976c"

local function mkStat(name, guid)
    local e = { XPReward = guid, _name = name }
    function e:Sync() rec.synced[#rec.synced + 1] = self._name end
    SIM.stats[name] = e
    return e
end
local function syncCount(name)
    local n = 0
    for _, s in ipairs(rec.synced) do if s == name then n = n + 1 end end
    return n
end
local function fireTimer(i)
    local t = rec.timers[i]
    if not t or t.fired then return false end
    t.fired = true
    t.fn()
    return true
end
local function pendingTimers()
    local n = 0
    for _, t in ipairs(rec.timers) do if not t.fired then n = n + 1 end end
    return n
end
local function resetSim()
    rec.timers, rec.spawns, rec.synced, rec.log = {}, {}, {}, {}
    SIM.stats, SIM.statNames = {}, {}
    SIM.tier, SIM.spawnThrows, SIM.timerThrows = 1, false, false
    SIM.spawnResult = "mob-1"
    TuneXPTier = function () return SIM.tier end
end
local BOAR = { id = "BOAR_A_b9186958-8507-4076-ade5-0a3b43763997", stat = "Boar" }

-- 0. load-time wiring: the LevelGameplayStarted force-close listener
chk("LevelGameplayStarted listener registered (arity 2, after)",
    rec.osiris.LevelGameplayStarted ~= nil
    and rec.osiris.LevelGameplayStarted.arity == 2
    and rec.osiris.LevelGameplayStarted.timing == "after")

-- 1. absent tier reader -> Full: plain spawn, no swap, no timer
resetSim()
TuneXPTier = nil
mkStat("Boar", GUID_CAT_PACK)
local r1 = XPSpawnWrapped(BOAR, "host")
chk("absent TuneXPTier = Full: plain spawn, entry untouched, no timer",
    r1 == "mob-1" and SIM.stats.Boar.XPReward == GUID_CAT_PACK
    and pendingTimers() == 0 and #rec.spawns == 1,
    "r=" .. tostring(r1) .. " xp=" .. tostring(SIM.stats.Boar.XPReward))

-- 2. Quarter tier, Pack-native entry: window swaps to the PACK quarter node
resetSim()
SIM.tier = 2
mkStat("Boar", GUID_CAT_PACK)
local r2 = XPSpawnWrapped(BOAR, "host")
chk("Quarter: Pack-native entry swapped to the PACK quarter node around the spawn",
    r2 == "mob-1" and SIM.stats.Boar.XPReward == GUID_Q_PACK
    and pendingTimers() == 1 and syncCount("Boar") == 1,
    "xp=" .. tostring(SIM.stats.Boar.XPReward) .. " timers=" .. pendingTimers())

-- 3. refcount: a second overlapping open shares the swap; closes in order
local r3 = XPSpawnWrapped(BOAR, "host")
chk("second open shares the ONE swap (no re-sync)",
    r3 == "mob-1" and SIM.stats.Boar.XPReward == GUID_Q_PACK
    and syncCount("Boar") == 1 and pendingTimers() == 2,
    "syncs=" .. syncCount("Boar") .. " timers=" .. pendingTimers())
fireTimer(1)
chk("first close timer does NOT restore while count > 0",
    SIM.stats.Boar.XPReward == GUID_Q_PACK and pendingTimers() == 1)
fireTimer(2)
chk("second close timer restores the original GUID",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK and pendingTimers() == 0,
    "xp=" .. tostring(SIM.stats.Boar.XPReward))

-- 4. Full tier: plain spawn even with a stat field present
resetSim()
SIM.tier = 1
mkStat("Boar", GUID_CAT_PACK)
XPSpawnWrapped(BOAR, "host")
chk("Full tier: plain spawn, no swap, no timer",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK and pendingTimers() == 0 and #rec.spawns == 1)

-- 5. CHAOST_ template id: covered by the session swap, never a window
resetSim()
SIM.tier = 2
mkStat("CHAOST_fighter_brute_L1", GUID_FULL)
XPSpawnWrapped({ id = "CHAOST_fighter_brute_L1_human_m_c7f950c8", stat = "CHAOST_fighter_brute_L1" }, "host")
chk("CHAOST_ id: plain spawn, no window (session swap covers it)",
    SIM.stats.CHAOST_fighter_brute_L1.XPReward == GUID_FULL
    and pendingTimers() == 0 and #rec.spawns == 1)

-- 6. entry without a stat field (inline console entries): plain spawn
resetSim()
SIM.tier = 2
XPSpawnWrapped({ id = "Wolf_41da0eff-b533-43cc-a014-218f7d23fa11" }, "host")
chk("missing stat field: plain spawn, no timer",
    pendingTimers() == 0 and #rec.spawns == 1)

-- 7. unreadable entry (no XPReward / unknown stat): swap REFUSED, plain spawn
resetSim()
SIM.tier = 2
mkStat("Ghost", nil)                      -- XPReward unreadable
XPSpawnWrapped({ id = "Ghost_x", stat = "Ghost" }, "host")
XPSpawnWrapped({ id = "Unknown_x", stat = "NoSuchStat" }, "host")   -- Get returns nil
chk("unreadable entries: swap refused, plain spawns, no timers, nothing bent",
    pendingTimers() == 0 and #rec.spawns == 2
    and SIM.stats.Ghost.XPReward == nil and syncCount("Ghost") == 0)

-- 7b. per-category Quarter targets
resetSim()
SIM.tier = 2
mkStat("Wolf", GUID_CAT_COMBATANT)
mkStat("Rat", GUID_CAT_CIVILIAN)
mkStat("Critter", GUID_ZERO)
mkStat("Mystery", "deedbeef-0000-4000-8000-000000000000")   -- unknown category
XPSpawnWrapped({ id = "Wolf_x", stat = "Wolf" }, "host")
XPSpawnWrapped({ id = "Rat_x", stat = "Rat" }, "host")
XPSpawnWrapped({ id = "Critter_x", stat = "Critter" }, "host")
XPSpawnWrapped({ id = "Mystery_x", stat = "Mystery" }, "host")
chk("Quarter per-category: Combatant -> _COMBATANT node, Civilian -> Zero",
    SIM.stats.Wolf.XPReward == GUID_Q_COMBATANT
    and SIM.stats.Rat.XPReward == GUID_ZERO,
    "wolf=" .. tostring(SIM.stats.Wolf.XPReward) .. " rat=" .. tostring(SIM.stats.Rat.XPReward))
chk("Zero-native entry needs no swap (orig == target): no timer, no sync",
    SIM.stats.Critter.XPReward == GUID_ZERO and syncCount("Critter") == 0)
chk("unknown native category: window REFUSED, entry untouched",
    SIM.stats.Mystery.XPReward == "deedbeef-0000-4000-8000-000000000000"
    and syncCount("Mystery") == 0)
chk("exactly two windows armed (Wolf + Rat), four plain spawns happened",
    pendingTimers() == 2 and #rec.spawns == 4, "timers=" .. pendingTimers())
fireTimer(1); fireTimer(2)
chk("both windows restore their own originals",
    SIM.stats.Wolf.XPReward == GUID_CAT_COMBATANT
    and SIM.stats.Rat.XPReward == GUID_CAT_CIVILIAN)

-- 7c. None tier: every window swaps to the vanilla Zero GUID
resetSim()
SIM.tier = 3
mkStat("Boar", GUID_CAT_PACK)
mkStat("Wolf", GUID_CAT_COMBATANT)
XPSpawnWrapped(BOAR, "host")
XPSpawnWrapped({ id = "Wolf_x", stat = "Wolf" }, "host")
chk("None tier: Pack-native and Combatant-native both swap to Zero",
    SIM.stats.Boar.XPReward == GUID_ZERO and SIM.stats.Wolf.XPReward == GUID_ZERO
    and pendingTimers() == 2)
fireTimer(1); fireTimer(2)
chk("None windows restore the native categories",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK
    and SIM.stats.Wolf.XPReward == GUID_CAT_COMBATANT)

-- 8. stale-timer identity: force-close + reopen -> the OLD timer is a no-op
resetSim()
SIM.tier = 2
mkStat("Boar", GUID_CAT_PACK)
XPSpawnWrapped(BOAR, "host")              -- timer 1
XPForceCloseAll("test")
chk("force-close restores the original and clears the window",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK and pendingTimers() == 1)   -- timer 1 still pending
XPSpawnWrapped(BOAR, "host")              -- timer 2, fresh window
fireTimer(1)                              -- the STALE timer
chk("stale timer no-ops against the reopened window",
    SIM.stats.Boar.XPReward == GUID_Q_PACK and pendingTimers() == 1,
    "xp=" .. tostring(SIM.stats.Boar.XPReward))
fireTimer(2)
chk("the new window's own timer still restores",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK and pendingTimers() == 0)

-- 9. XPOnTierChanged: windows force-close, CHAOST swap re-applies at the new tier
resetSim()
SIM.tier = 2
mkStat("Boar", GUID_CAT_PACK)
mkStat("CHAOST_a", GUID_FULL)
SIM.statNames = { "CHAOST_a", "Boar" }
XPSpawnWrapped(BOAR, "host")              -- window open (timer 1, Boar -> Q_PACK)
XPApplyChaosEntries("test")
chk("apply at Quarter swaps CHAOST entries to the Miniboss-derived node, leaves vanilla alone",
    SIM.stats.CHAOST_a.XPReward == GUID_QUARTER
    and SIM.stats.Boar.XPReward == GUID_Q_PACK   -- the window's doing, not the apply's
    and syncCount("Boar") == 1)
SIM.tier = 3
XPOnTierChanged("test")
chk("tier change force-closes the window and re-applies CHAOST at None",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK
    and SIM.stats.CHAOST_a.XPReward == GUID_ZERO,
    "boar=" .. tostring(SIM.stats.Boar.XPReward)
    .. " chaost=" .. tostring(SIM.stats.CHAOST_a.XPReward))
fireTimer(1)                              -- stranded window timer
chk("stranded timer cannot re-bend the restored entry",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK)

-- 10. a throwing CreateAtObject still gets its window closed (armed BEFORE spawn)
resetSim()
SIM.tier = 2
SIM.spawnThrows = true
mkStat("Boar", GUID_CAT_PACK)
local okJ = pcall(XPSpawnWrapped, BOAR, "host")
chk("spawn throw propagates (callers pcall as before)",
    okJ == false)
chk("the armed timer still closes the window after a throw",
    SIM.stats.Boar.XPReward == GUID_Q_PACK and pendingTimers() == 1)
fireTimer(1)
chk("...and restores the original",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK)

-- 11. failed timer arm never strands a swapped entry
resetSim()
SIM.tier = 2
SIM.timerThrows = true
mkStat("Boar", GUID_CAT_PACK)
local r11 = XPSpawnWrapped(BOAR, "host")
chk("timer-arm failure: window closed + restored at once, spawn still happens",
    r11 == "mob-1" and SIM.stats.Boar.XPReward == GUID_CAT_PACK
    and pendingTimers() == 0 and #rec.spawns == 1,
    "r=" .. tostring(r11) .. " xp=" .. tostring(SIM.stats.Boar.XPReward))

-- 12. LevelGameplayStarted force-closes open windows
resetSim()
SIM.tier = 2
mkStat("Boar", GUID_CAT_PACK)
XPSpawnWrapped(BOAR, "host")              -- timer 1
rec.osiris.LevelGameplayStarted.fn()
chk("LevelGameplayStarted force-closes the window",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK)
fireTimer(1)
chk("the stranded timer no-ops afterwards",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK)

-- 13. XPApplyChaosEntries filter/skip/refuse matrix
resetSim()
SIM.tier = 2
mkStat("CHAOST_a", GUID_FULL)
mkStat("CHAOST_b", GUID_FULL)
mkStat("CHAOST_c", GUID_QUARTER)          -- already at the tier GUID
mkStat("CHAOST_d", nil)                   -- unreadable -> refused
mkStat("Boar", GUID_CAT_PACK)             -- vanilla -> never touched
SIM.statNames = { "CHAOST_a", "CHAOST_b", "CHAOST_c", "CHAOST_d", "Boar" }
XPApplyChaosEntries("test")
chk("apply swaps only ^CHAOST_ entries not already at the tier GUID",
    SIM.stats.CHAOST_a.XPReward == GUID_QUARTER
    and SIM.stats.CHAOST_b.XPReward == GUID_QUARTER
    and SIM.stats.CHAOST_c.XPReward == GUID_QUARTER
    and syncCount("CHAOST_a") == 1 and syncCount("CHAOST_b") == 1
    and syncCount("CHAOST_c") == 0
    and SIM.stats.CHAOST_d.XPReward == nil and syncCount("CHAOST_d") == 0
    and SIM.stats.Boar.XPReward == GUID_CAT_PACK and syncCount("Boar") == 0)
SIM.tier = 1
XPApplyChaosEntries("test")
chk("apply at Full restores the Miniboss default on every CHAOST entry",
    SIM.stats.CHAOST_a.XPReward == GUID_FULL
    and SIM.stats.CHAOST_b.XPReward == GUID_FULL
    and SIM.stats.CHAOST_c.XPReward == GUID_FULL
    and SIM.stats.Boar.XPReward == GUID_CAT_PACK)

-- 14. broken tier reader (throws / bad value) -> Full, the safe default
resetSim()
TuneXPTier = function () error("reader boom") end
mkStat("Boar", GUID_CAT_PACK)
XPSpawnWrapped(BOAR, "host")
chk("throwing tier reader degrades to Full (plain spawn)",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK and pendingTimers() == 0 and #rec.spawns == 1)
TuneXPTier = function () return 99 end
XPSpawnWrapped(BOAR, "host")
chk("out-of-range tier index degrades to Full",
    SIM.stats.Boar.XPReward == GUID_CAT_PACK and pendingTimers() == 0)
"""


# expected quarter nodes: name -> (UUID, L1-12 columns = floor(1/4 x vanilla category))
QUARTER_NODES = {
    "CHAOS_XP_QUARTER": ("7a45e11f-7a43-4d45-bdfc-d2c0529916a3",
                         [5, 10, 12, 25, 37, 57, 70, 87, 125, 160, 200, 250]),
    "CHAOS_XP_QUARTER_COMBATANT": ("829816ca-71e1-426e-86e8-c51a3f34ff22",
                                   [2, 3, 5, 10, 18, 22, 27, 35, 50, 62, 80, 100]),
    "CHAOS_XP_QUARTER_PACK": ("537270e4-3ec4-49b6-ad92-20fa5f425a97",
                              [0, 1, 2, 5, 10, 12, 15, 18, 27, 33, 42, 52]),
    "CHAOS_XP_QUARTER_ELITE": ("b2838b0c-95aa-44a2-b29a-542b37416887",
                               [3, 6, 10, 18, 22, 37, 45, 55, 78, 100, 127, 160]),
}
# vanilla native category GUIDs that XP_QUARTER_MAP must key on
CATEGORY_GUIDS = [
    "810b5510-6748-4c8e-bef0-d990880ed1dd",   # Combatant
    "c1d87aaa-7548-44da-b9dd-d17b027a3885",   # Pack
    "4ee02692-eb98-43a6-803f-2da645364568",   # Elite
    "206b753f-bc3b-46af-98b9-0c711d98c678",   # Miniboss
    "c83d6caa-c5c3-4356-b55c-8d634535976c",   # Civilian
    "40806669-8c6b-4068-8bc4-07e4981bb020",   # Zero
]


def parse_lsx_nodes(lsx_text: str) -> dict:
    nodes = {}
    for m in re.finditer(r'<node id="ExperienceReward">(.*?)</node>', lsx_text, re.S):
        body = m.group(1)
        attrs = dict(re.findall(r'id="([^"]+)" type="[^"]+" value="([^"]*)"', body))
        name = attrs.get("Name", "")
        if name.startswith("CHAOS_XP"):
            nodes[name] = attrs
    return nodes


def check_wiring(failures: list[str]) -> None:
    xptier = open(XPTIER, encoding="utf-8").read()
    lsx = open(LSX, encoding="utf-8").read()
    nodes = parse_lsx_nodes(lsx)

    # every quarter node: present in the lsx with the exact floor(1/4) columns,
    # and its UUID referenced in XPTier.lua
    for name, (guid, cols) in QUARTER_NODES.items():
        if name not in nodes:
            failures.append(f"lsx: node {name} missing")
            continue
        attrs = nodes[name]
        if attrs.get("UUID") != guid:
            failures.append(f"lsx: {name} UUID {attrs.get('UUID')} != expected {guid}")
        got = [int(attrs.get(f"Level{i}", -1)) for i in range(1, 13)]
        if got != cols:
            failures.append(f"lsx: {name} columns {got} != floor(1/4) expected {cols}")
        if attrs.get("LevelSource") != "1" or attrs.get("RewardType") != "0":
            failures.append(f"lsx: {name} LevelSource/RewardType shape wrong")
        if guid not in xptier:
            failures.append(f"XPTier.lua: {name} UUID {guid} not referenced")

    # the map keys must be the vanilla category GUIDs
    for g in CATEGORY_GUIDS:
        if g not in xptier:
            failures.append(f"XPTier.lua: category GUID {g} missing from XP_QUARTER_MAP")

    # bootstrap: XPTier required, after Tune
    boot = open(BOOTSTRAP, encoding="utf-8").read()
    i_tune = boot.find('Ext.Require("Server/Tune.lua")')
    i_xp = boot.find('Ext.Require("Server/XPTier.lua")')
    if i_xp < 0:
        failures.append("BootstrapServer.lua: XPTier.lua not required")
    elif i_tune < 0 or i_xp < i_tune:
        failures.append("BootstrapServer.lua: XPTier.lua must be required AFTER Tune.lua")

    # spawn sites guard the wrapper
    for path, name in ((CHAOS, "Chaos.lua"), (WILD, "Wild.lua")):
        src = open(path, encoding="utf-8").read()
        if 'type(XPSpawnWrapped) == "function"' not in src:
            failures.append(f"{name}: spawn site does not guard XPSpawnWrapped")
        if "XPSpawnWrapped(entry" not in src:
            failures.append(f"{name}: spawn site does not call XPSpawnWrapped(entry, ...)")

    # Common.lua RunLoadWork hooks the session swap
    common = open(COMMON, encoding="utf-8").read()
    m = re.search(r"function RunLoadWork\(origin\)(.*?)\nend", common, re.S)
    if not m or "XPApplyChaosEntries" not in m.group(1):
        failures.append("Common.lua: RunLoadWork does not hook XPApplyChaosEntries")

    # Tune.lua: knob + reader + hooks
    tune = open(TUNE, encoding="utf-8").read()
    if 'spell = "Shout_CHAOS_TuneXP"' not in tune:
        failures.append("Tune.lua: xp knob spec (spell Shout_CHAOS_TuneXP) missing")
    if "function TuneXPTier()" not in tune:
        failures.append("Tune.lua: TuneXPTier() reader missing")
    if tune.count("XPOnTierChanged") < 3:
        failures.append("Tune.lua: XPOnTierChanged hooks missing (step/reset/console)")

    # CreatureDB: every entry carries the stat field the windows need
    db = open(CREATUREDB, encoding="utf-8").read()
    entries = [l for l in db.splitlines() if l.strip().startswith("{ id = ")]
    with_stat = [l for l in entries if 'stat = "' in l]
    if len(entries) != len(with_stat):
        failures.append(f"CreatureDB.lua: {len(entries) - len(with_stat)} entries lack the stat field")
    else:
        print(f"  creaturedb: {len(entries)} entries, all carry the stat field")
    print(f"  lsx: {len(nodes)} CHAOS_XP nodes, {len(QUARTER_NODES)} quarter nodes column-checked")


def main() -> int:
    for path in (XPTIER, BOOTSTRAP, CHAOS, WILD, COMMON, TUNE, CREATUREDB, LSX):
        if not os.path.exists(path):
            print(f"missing {path} - run from the repo root")
            return 2
    lua = LUA
    lua.execute(PRELUDE)
    load = lua.eval("function(path) return assert(loadfile(path)) end")
    load(XPTIER)()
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
