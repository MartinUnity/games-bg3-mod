"""Offline simulation of Wild.lua's monitor() with stubbed Osiris/Ext (lupa + LuaJIT/Lua).

Why: the 2026-11-29 playtest log showed
  [string "ChaosReinforcements/Server/Wild.lua"]:647: attempt to perform arithmetic on a
  nil value (local 'mx')
and a group that re-aggroed / "never engaged" every 6 s for minutes. Both live in
monitor(), which only runs as a 2 s Osiris timer - so this harness loads the REAL Wild.lua
with stubbed Ext/Osi and drives monitor() directly.

Checks:
  1. GetPosition answering `true, nil` (no throw) - the crash shape - must not throw now
     (and DOES throw on the pre-fix source, proving the harness reproduces the log).
  2. A fully dead group is untracked instead of aggroing forever (no delete: corpses loot).
  3. A dead member never counts for aggro; live members still do.
  4. One fizzled aggro -> re-tracked once, then aggro-blocked (no 6 s ping-pong).
  5. A fizzle where the whole group is dead -> corpses left, never re-tracked.
  6. TTL expiry deletes live members only and logs the spot.
  7. Watched range / settle guard behave as before.

Usage:
  python3 -m venv /tmp/luachk && /tmp/luachk/bin/pip install lupa      # once
  /tmp/luachk/bin/python tools/sim_wild_monitor.py
  # optionally also prove the pre-fix crash:
  git show HEAD:mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/Wild.lua \
      > /tmp/Wild.prefix.lua
  /tmp/luachk/bin/python tools/sim_wild_monitor.py \
      mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/Wild.lua \
      /tmp/Wild.prefix.lua

The harness rewrites four `local` declarations to globals so it can inject a fake `groups`
list and a fake `pendingEngage`; everything else is the shipped code path.
"""
import sys
import lupa

DEFAULT_TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                  "ScriptExtender/Lua/Server/Wild.lua")

LUA = lupa.LuaRuntime(unpack_returned_tuples=True)

PRELUDE = r"""
rec = { logs = {}, commands = {}, osiris = {}, events = {}, timers = {}, files = {} }

local function proxy()
    return setmetatable({}, { __index = function (t, k)
        local f = function () end
        rawset(t, k, f)
        return f
    end })
end

Ext = proxy()
Ext.RegisterConsoleCommand = function (name, fn) rec.commands[name] = fn end
Ext.Osiris = proxy()
Ext.Osiris.RegisterListener = function (ev, arity, timing, fn) rec.osiris[ev] = fn end
Ext.Events = proxy()
Ext.Events.RegisterListener = function (ev, fn) rec.events[ev] = fn end
Ext.Timer = proxy()
Ext.Timer.WaitFor = function (ms, fn)
    rec.timers[#rec.timers + 1] = { ms = ms, fn = fn }
    return #rec.timers
end
Ext.IO = proxy()
Ext.IO.SaveFile = function (name, content) rec.files[name] = content return true end
Ext.IO.LoadFile = function (name) return rec.files[name] end

-- v3.48.2+ (obs #002): Wild.lua's MAIN CHUNK registers and reads the WildAtCamp ModVar at
-- load. `pcall(Ext.Vars.RegisterModVariable, ...)` indexes Ext.Vars BEFORE pcall runs, and
-- the proxy answers unknown keys with a no-op FUNCTION - indexing a function throws, which
-- killed this whole harness once Wild.lua gained the ModVar (pre-existing breakage found
-- 2026-12-17). Real shape: Ext.Vars is a table of functions; GetModVariables returns the
-- LIVE vars table (writes like vars.WildAtCamp = v must read back).
rec.modvars = {}       -- uuid -> live vars table
rec.modvarRegs = {}
Ext.Vars = proxy()
Ext.Vars.RegisterModVariable = function (uuid, name, opts)
    rec.modvarRegs[#rec.modvarRegs + 1] = { uuid = uuid, name = name, opts = opts }
end
Ext.Vars.GetModVariables = function (uuid)
    rec.modvars[uuid] = rec.modvars[uuid] or {}
    return rec.modvars[uuid]
end
-- the mod subscribes with `:Subscribe(fn)`, so the mock takes self first
Ext.Events.SessionLoaded = proxy()
Ext.Events.SessionLoaded.Subscribe = function (self, fn) rec.events.SessionLoaded = fn end
-- shared constant lives in Common.lua (not loaded here); real value from meta.lsx / the
-- live log's "ModuleUUID = ..." line
CHAOS_MODULE_UUID = "d5afd252-101b-449b-ae74-c792a73d64ff"

-- v3.59: group ledger + gear reaper (real ones live in Common.lua; here they are recorded so a
-- test can assert what Wild.lua asked for). Storage shape = one newline-joined string.
ledgers = {}
LedgerRead = function (varName)
    local raw = ledgers[varName]
    local out = {}
    if type(raw) == "string" and raw ~= "" then
        for line in raw:gmatch("[^\n]+") do out[#out + 1] = line end
    end
    return {}, out
end
LedgerWrite = function (varName, entries)
    ledgers[varName] = table.concat(entries or {}, "\n")
    return 0
end
-- v3.61: which storage backend Common.lua settled on; nil = not decided yet (still probing)
LedgerBackend = function () return "modvar" end
announced = {}
Announce = function (text) announced[#announced + 1] = tostring(text) end
gearReaped = {}
ReapOwnedGear = function (owner)
    gearReaped[#gearReaped + 1] = owner
    return 1
end

world = {
    pos = {},        -- guid -> {x=,y=,z=} | "nilpos" | "error"
    dead = {},       -- guid -> true
    combat = {},     -- guid -> true
    destroyed = {},  -- guid (usually an item) -> true
    owner = {},      -- item guid -> inventory holder guid (item is inside a container)
    now = 0,         -- MonotonicMs clock, harness-controlled
    players = { "player-1" },
    host = "player-1",
    playerPos = { x = 0, y = 0, z = 0 },
    deleted = {},
    created = {},
    aggro = {},
    entities = {},   -- guid -> true (actor restore: does the entity exist?)
}

Osi = proxy()
Osi.GetPosition = function (guid)
    -- NOTE: no leading `true` - the caller pcalls us, pcall adds the status itself.
    if guid == world.host then
        local p = world.playerPos
        return p.x, p.y, p.z
    end
    local p = world.pos[guid]
    if p == "error" then error("native getposition fault") end
    if p == nil or p == "nilpos" then return end          -- `true, nil` after pcall
    return p.x, p.y, p.z
end
Ext.Entity = proxy()
Ext.Entity.Get = function (guid) return world.entities[guid] and {} or nil end
Osi.IsDead = function (guid) return world.dead[guid] and 1 or 0 end
Osi.IsInCombat = function (guid) return world.combat[guid] and 1 or 0 end
Osi.IsInInventory = function (guid) return world.owner[guid] and 1 or 0 end
Osi.GetInventoryOwner = function (guid) return world.owner[guid] or "" end
Osi.IsDestroyed = function (guid) return world.destroyed[guid] and 1 or 0 end
Osi.RequestDeleteTemporary = function (guid) world.deleted[#world.deleted + 1] = guid end
Osi.GetHostCharacter = function () return world.host end
Osi.SetFaction = function () end
Osi.SetHostileAndEnterCombat = function (_, _, guid) world.aggro[#world.aggro + 1] = guid end
Osi.GetLevel = function () return 1 end
Osi.CreateAtObject = function (tpl, anchor)
    local guid = "mob-" .. tostring(#world.created + 1)
    world.created[#world.created + 1] = { guid = guid, tpl = tpl, anchor = anchor }
    world.pos[guid] = { x = 0, y = 0, z = 0 }
    return guid
end
Osi.AppearAtPosition = function (guid, x, y, z)
    world.pos[guid] = { x = x, y = y, z = z }
    return true
end

log = function (...)
    local parts = {}
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    rec.logs[#rec.logs + 1] = table.concat(parts, " ")
end
rand = function (a, b) return a end
hostAtCamp = function () return false end
factGuids = function () local t = {}; for i, g in ipairs(world.players) do t[i] = g end; return t end
MonotonicMs = function () return world.now end
EVIL = "Evil NPC_test"
HERO = "Hero"

-- Crime-gate boundaries for the real spawnWildMob path. The default allow keeps
-- all pre-existing monitor/reachability scenarios unchanged; focused scenarios
-- flip these switches and inspect the actual timer/cleanup behavior.
CRIME_ALLOW, CRIME_PLACEMENT_ALLOW = true, true
CRIME_CHECKS, PLACEMENT_CHECKS, FORGOTTEN, REJECTED = {}, {}, {}, {}
function ChaosCrimeSpawnAllowed(x, y, z, opts)
    CRIME_CHECKS[#CRIME_CHECKS + 1] = { x, y, z }
    if opts and opts.force then return true, "forced route" end
    if CRIME_ALLOW == "throw" then error("crime geometry fault") end
    if CRIME_ALLOW then return true, "" end
    return false, "test crime region"
end
function ChaosCrimePlacementCheck(guid, opts)
    PLACEMENT_CHECKS[#PLACEMENT_CHECKS + 1] = guid
    if opts and opts.force then return true, "forced route", "forced" end
    if CRIME_PLACEMENT_ALLOW == "throw" then error("placement geometry fault") end
    if CRIME_PLACEMENT_ALLOW then return true, "", "allowed" end
    Osi.RequestDeleteTemporary(guid)
    ForgetSpawned(guid)
    return false, "test placement crime region", "deleted"
end
function ForgetSpawned(guid) FORGOTTEN[#FORGOTTEN + 1] = guid end
-- Standalone Wild.lua does not load Common.lua. Model the watcher boundary with
-- one queued callback; the real retry/stability watcher is tested in
-- tools/sim_crime_area_gate.py.
function ChaosCrimePlacementWatch(guid, opts)
    opts = opts or {}
    if opts.force then return true, "forced route", "forced" end
    local ms = opts.ladder and opts.ladder[1] or 5000
    rec.timers[#rec.timers + 1] = { ms = ms, fn = function ()
        local okD, dead = pcall(Osi.IsDead, guid)
        if okD and (dead == 1 or dead == true) then
            ForgetSpawned(guid)
            if opts.onDead then opts.onDead(guid) end
            return
        end
        local ok, reason, cleanup = ChaosCrimePlacementCheck(guid, opts)
        if not ok then
            if opts.onReject then opts.onReject(guid, reason, cleanup) end
        elseif opts.onAllowed then
            local x, y, z = Osi.GetPosition(guid)
            opts.onAllowed(guid, x, y, z)
        end
    end }
    return true, "pending"
end
function recordCrimeReject(guid) REJECTED[#REJECTED + 1] = guid end
function markSpawned() end
function tagAsOurs() end
function applyHonourBoost() end
function applyHumanoidHpGuard() end
function applyLevelScale() end
function applyShadowCurseGuard() end
function EquipMob() end
function FlavorNameFix() end
function ScheduleOverlevelDelete() end
"""

INSTRUMENT = [
    ("local groups = {}", "groups = {}"),
    ("local nextGroupId = 0", "nextGroupId = 0"),
    ("local function persistGroups()", "function persistGroups()"),
    ("local function reapGroup(group, why)", "function reapGroup(group, why)"),
    ("local function adoptPersistedGroups(attempt)", "function adoptPersistedGroups(attempt)"),
    ("local backoffMs = 0", "backoffMs = 0"),
    ("local pendingEngage = nil", "pendingEngage = nil"),
    ("local function monitor()", "function monitor()"),
    ("local function checkLeakPersist(origin)", "function checkLeakPersist(origin)"),
    ("local function spawnWildMob(entry, host, x, y, z, base, doEquip, faction, groupTier, isBoss, isLeader, force, onCrimeReject)",
     "function spawnWildMob(entry, host, x, y, z, base, doEquip, faction, groupTier, isBoss, isLeader, force, onCrimeReject)"),
]

CLEAR = LUA.eval("function (t) for k in pairs(t) do t[k] = nil end end")
NEW = LUA.eval("function () return {} end")
LOAD = LUA.eval("function (src, chunkname) return load(src, chunkname) end")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def lua_map(d):
    t = NEW()
    for k, v in d.items():
        if isinstance(v, dict):
            sub = NEW()
            for k2, v2 in v.items():
                sub[k2] = v2
            t[k] = sub
        else:
            t[k] = v
    return t


def lua_obj(**kw):
    t = NEW()
    for k, v in kw.items():
        t[k] = v
    return t


def lua_list(items):
    t = NEW()
    for i, v in enumerate(items):
        t[i + 1] = v
    return t


def vals(t):
    """Sequence VALUES of a Lua table (lupa's __iter__ yields keys)."""
    return [t[i] for i in range(1, len(t) + 1)]


def load_module(path):
    src = open(path, encoding="utf-8").read()
    for old, new in INSTRUMENT:
        if old not in src and old.startswith("local function spawnWildMob"):
            # Optional pre-crime fixtures do not have the new callback signature;
            # they remain loadable for the existing monitor mutation proof.
            continue
        assert old in src, "instrumentation anchor missing: " + old
        src = src.replace(old, new, 1)
    LUA.execute(PRELUDE)
    fn = LOAD(src, "@" + path)
    assert fn is not None, "load() returned nil - syntax error in " + path
    fn()


def reset_world():
    g = LUA.globals()
    CLEAR(g.ledgers)
    CLEAR(g.gearReaped)
    CLEAR(g.announced)
    for name in ("pos", "dead", "combat", "deleted", "created", "aggro", "destroyed", "owner", "entities"):
        CLEAR(g.world[name])
    CLEAR(g.rec.logs)
    CLEAR(g.rec.timers)
    for name in ("CRIME_CHECKS", "PLACEMENT_CHECKS", "FORGOTTEN", "REJECTED"):
        CLEAR(g[name])
    g.CRIME_ALLOW = True
    g.CRIME_PLACEMENT_ALLOW = True
    g.groups = None
    g.pendingEngage = None
    g.backoffMs = 0


def set_world(**kw):
    g = LUA.globals()
    for k, v in kw.items():
        if isinstance(v, dict):
            if k == "pos":
                g.world[k] = lua_map(v)
            else:
                CLEAR(g.world[k])
                for kk, vv in v.items():
                    g.world[k][kk] = vv
        else:
            g.world[k] = v


def logs():
    g = LUA.globals()
    return [str(g.rec.logs[i]) for i in range(1, len(g.rec.logs) + 1)]


def call_monitor():
    try:
        LUA.globals().monitor()
        return None
    except lupa.LuaError as e:
        return str(e)


def make_group(members, **kw):
    grp = NEW()
    grp["id"] = kw.get("id", 2)
    grp["members"] = lua_list(members)
    grp["faction"] = kw.get("faction", "EVIL")
    grp["cx"] = kw.get("cx", 0)
    grp["cy"] = kw.get("cy", 0)
    grp["cz"] = kw.get("cz", 0)
    grp["ttlMs"] = kw.get("ttlMs", 600000)
    grp["settleMs"] = kw.get("settleMs", 0)
    grp["aggroBlocked"] = kw.get("aggroBlocked", False)
    return grp


def set_groups(groups):
    LUA.globals().groups = lua_list(groups)


def pos(x, y=0, z=0):
    return {"x": x, "y": y, "z": z}


def scenario_nil_position():
    reset_world()
    set_world(pos={"m1": "nilpos", "m2": pos(1)}, dead={}, combat={})
    set_groups([make_group(["m1", "m2"])])
    return call_monitor()


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TARGET
    prefix = sys.argv[2] if len(sys.argv) > 2 else None

    print("== load ==")
    load_module(target)
    check("Wild.lua loads under the stubs (syntax OK)", True)
    g = LUA.globals()
    check("!chaos_leak probe command registered", g.rec.commands["chaos_leak"] is not None)
    check("!chaos_force still registered", g.rec.commands["chaos_force"] is not None)

    print("\n== 1. GetPosition -> `true, nil` (the reported crash shape) ==")
    err = scenario_nil_position()
    check("fixed code does not throw", err is None, err)
    if prefix:
        load_module(prefix)
        err_old = scenario_nil_position()
        check("pre-fix source DOES throw arithmetic-on-nil (reproduces owner log)",
              err_old is not None and "nil value" in err_old, err_old)
        load_module(target)

    print("\n== 2. all members dead -> untracked, not re-aggroed ==")
    reset_world()
    set_world(pos={"m1": pos(1), "m2": pos(2)}, dead={"m1": True, "m2": True}, combat={})
    set_groups([make_group(["m1", "m2"])])
    err = call_monitor()
    g = LUA.globals()
    check("no throw", err is None, err)
    check("nothing aggroed", len(g.world.aggro) == 0, vals(g.world.aggro))
    check("nothing deleted (corpses keep their loot)", len(g.world.deleted) == 0,
          vals(g.world.deleted))
    check("group dropped from tracking", len(g.groups) == 0, len(g.groups))
    check("logged as wiped", any("wiped" in l for l in logs()), logs())

    print("\n== 3. mixed dead + live: dead member never aggroes, live one does ==")
    reset_world()
    set_world(pos={"m1": pos(1), "m2": pos(2)}, dead={"m1": True}, combat={})
    set_groups([make_group(["m1", "m2"])])
    err = call_monitor()
    g = LUA.globals()
    check("no throw", err is None, err)
    check("only the live member aggroed", vals(g.world.aggro) == ["m2"], vals(g.world.aggro))
    # an aggroed group leaves proximity tracking by design - pendingEngage owns the
    # verdict from then on (this is where the 6 s fizzle loop started)
    check("aggroed group handed to pendingEngage", len(g.groups) == 0 and g.pendingEngage is not None,
          (len(g.groups), g.pendingEngage))

    print("\n== 4. fizzle on a live group: re-tracked once, aggro blocked after ==")
    reset_world()
    set_world(pos={"m1": pos(1), "m2": pos(2)}, dead={}, combat={})
    grp = make_group(["m1", "m2"])
    set_groups([])
    LUA.globals().pendingEngage = lua_obj(id=2, members=grp["members"], combatMs=0,
                                          goneMs=5900, group=grp)
    err = call_monitor()
    g = LUA.globals()
    check("no throw", err is None, err)
    check("fizzled group re-tracked", len(g.groups) == 1, len(g.groups))
    check("group flagged aggroBlocked", g.groups[1]["aggroBlocked"] is True)
    check("no aggro on the re-track tick", len(g.world.aggro) == 0, vals(g.world.aggro))
    for _ in range(5):
        call_monitor()
    check("no re-aggro over 5 further ticks (ping-pong gone)",
          len(g.world.aggro) == 0, vals(g.world.aggro))
    check("group still tracked (TTL keeps running)", len(g.groups) == 1, len(g.groups))

    print("\n== 5. fizzle where the whole group is dead: corpses left, no re-track ==")
    reset_world()
    set_world(pos={"m1": pos(1), "m2": pos(2)}, dead={"m1": True, "m2": True}, combat={})
    grp = make_group(["m1", "m2"])
    set_groups([])
    LUA.globals().pendingEngage = lua_obj(id=2, members=grp["members"], combatMs=0,
                                          goneMs=5900, group=grp)
    err = call_monitor()
    g = LUA.globals()
    check("no throw", err is None, err)
    check("not re-tracked", len(g.groups) == 0, len(g.groups))
    check("nothing aggroed", len(g.world.aggro) == 0, vals(g.world.aggro))
    check("nothing deleted", len(g.world.deleted) == 0, vals(g.world.deleted))
    check("logged corpses left to loot",
          any("corpses left to loot" in l for l in logs()), logs())

    print("\n== 6. TTL expiry far from the player: live deleted, corpse kept ==")
    reset_world()
    set_world(pos={"m1": pos(500), "m2": pos(500), "m3": pos(500)},
              dead={"m2": True}, combat={})
    set_groups([make_group(["m1", "m2", "m3"], ttlMs=0, cx=12, cy=34)])
    err = call_monitor()
    g = LUA.globals()
    check("no throw", err is None, err)
    check("live members deleted, corpse skipped",
          sorted(vals(g.world.deleted)) == ["m1", "m3"], vals(g.world.deleted))
    check("group untracked after expiry", len(g.groups) == 0, len(g.groups))
    check("expiry log carries the spot",
          any("expired" in l and "12" in l and "34" in l for l in logs()), logs())

    print("\n== 7. watched range / settle guard unchanged ==")
    reset_world()
    set_world(pos={"m1": pos(13)}, dead={}, combat={})
    set_groups([make_group(["m1"], ttlMs=600000)])
    call_monitor()
    g = LUA.globals()
    check("group watched at 13m: not aggroed, kept",
          len(g.world.aggro) == 0 and len(g.groups) == 1)
    reset_world()
    set_world(pos={"m1": pos(1)}, dead={}, combat={})
    set_groups([make_group(["m1"], settleMs=5000)])
    call_monitor()
    g = LUA.globals()
    check("settling group: no aggro, kept",
          len(g.world.aggro) == 0 and len(g.groups) == 1)

    print("\n== 8. !chaos_leak persist - the cross-reload report ==")
    reset_world()
    g = LUA.globals()
    # what the persist arm writes: one actor gone after the load with a weapon destroyed
    # along with it, one corpse still there holding a breast item, and one item that has no
    # holder at all - the "loose on the ground" case we are hunting
    probe = "\n".join([
        "mode|temporary=1",
        "placed|100.0|200.0|5.0",
        "actor|alive|actor-gone|100.0|200.0|5.0",
        "item|alive|weapon|item-destroyed",
        "item|alive|breast|item-held",
        "item|alive|ring|item-loose",
        "actor|corpse|actor-body|106.0|200.0|5.0",
    ])
    g.rec.files["Chaos_leak_persist.txt"] = probe
    set_world(pos={"actor-gone": "nilpos", "actor-body": pos(106, 200, 5),
                   "item-destroyed": "nilpos", "item-held": pos(106, 200, 5),
                   "item-loose": pos(104, 201, 5)},
              dead={"actor-body": True}, destroyed={"item-destroyed": True},
              owner={"item-held": "actor-body"}, combat={})
    g.world.now = 1000
    err = None
    try:
        g.checkLeakPersist("session load")
    except lupa.LuaError as e:
        err = str(e)
    text = "\n".join(logs())
    check("no throw", err is None, err)
    check("names the trigger", "probe report ( session load )" in text, text)
    check("reports the vanished actor", "actor alive actor-gone present: false" in text, text)
    check("reports the surviving corpse", "actor corpse actor-body present: true" in text, text)
    check("reports the item destroyed with its actor",
          "weapon item-destroyed -> destroyed" in text, text)
    check("reports an item inside a container as such",
          "item-held -> inside holder actor-body" in text, text)
    check("reports the holder-less item as LOOSE ON THE GROUND",
          "item-loose -> LOOSE ON THE GROUND at 104,201,5" in text, text)
    check("logs the probe spot for a walk-over", "probe spot was" in text, text)
    check("states the probe mode (live actors)", "probe was written with temporary=1" in text, text)
    check("file kept for the next report (no self-empty)",
          g.rec.files["Chaos_leak_persist.txt"] == probe, repr(g.rec.files["Chaos_leak_persist.txt"]))
    # dedupe: a second trigger inside 10 s must stay silent (session + level timers)
    CLEAR(g.rec.logs)
    g.world.now = 5000
    g.checkLeakPersist("level entry")
    check("deduped within 10 s", logs() == [], logs())
    # ...but a later load must report again
    g.world.now = 30000
    g.checkLeakPersist("level entry")
    check("reports again after the dedupe window",
          any("level entry" in l for l in logs()), logs())

    group_ledger_tests()
    crime_spawn_tests()

    print("\n== summary ==")
    failed = [r for r in results if not r[1]]
    print("%d/%d checks passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


def ledger_lines():
    v = LUA.globals().ledgers["ChaosGroups"]
    return [] if v is None else [l for l in str(v).split("\n") if l]


def scenario_idle(idle_ms, combat=None, dead=None):
    reset_world()
    set_world(pos={"m1": pos(50)}, combat=combat or {}, dead=dead or {})
    grp = make_group(["m1"], ttlMs=600000)
    grp["adopted"] = True   # v3.69: only adopted packs carry the idle budget
    grp["idleMs"] = idle_ms
    set_groups([grp])
    return grp


def group_ledger_tests():
    g = LUA.globals()

    print("\n== 9. group ledger: serialization ==")
    reset_world()
    g1 = make_group(["m1", "m2"], id=2)
    g1["tier"] = 2
    g2 = make_group(["m3"], id=3, faction=None, cx=10, cz=5)
    g2["tier"] = 3
    set_groups([g1, g2])
    g.persistGroups()
    check("one line per group, id|tier|faction|centre|members",
          ledger_lines() == ["2|2|1|0,0,0|m1,m2", "3|3|0|10,0,5|m3"], ledger_lines())

    print("\n== 10. adoption after a load ==")
    reset_world()
    set_groups([])
    set_world(entities={"m1": True, "m2": True})
    g.ledgers["ChaosGroups"] = "2|2|1|10,0,5|m1,m2\n5|1|1|0,0,0|m9"
    adopted = g.adoptPersistedGroups()
    check("adopts the group whose actors came back", adopted == 1, adopted)
    groups = g.groups
    check("adopted group is tracked again (cap sees it)", len(groups) == 1, len(groups))
    grp = groups[1] if len(groups) == 1 else None
    check("id/tier/faction/centre restored",
          grp is not None and (grp["id"], grp["tier"], grp["faction"], grp["cx"]) == (2, 2, True, 10),
          grp and (grp["id"], grp["tier"], grp["faction"], grp["cx"]))
    check("idle budget restarted on load",
          grp is not None and grp["idleMs"] == 300000, grp and grp["idleMs"])
    check("nextGroupId continues after the adopted ids", g.nextGroupId >= 2, g.nextGroupId)
    check("stale line (actors gone) dropped from the ledger",
          ledger_lines() == ["2|2|1|10,0,5|m1,m2"], ledger_lines())
    check("player is told the stray pack will fade",
          any("5 min" in str(a) for a in vals(g.announced)), vals(g.announced))

    print("\n== 10b. storage not decided yet -> retry, do not drop the packs ==")
    reset_world()
    set_groups([])
    set_world(entities={"m1": True, "m2": True})
    g.ledgers["ChaosGroups"] = "2|2|1|10,0,5|m1,m2"
    LUA.execute("LedgerBackend = function () return nil end")
    adopted = g.adoptPersistedGroups()
    check("no adoption and no 'unavailable' verdict while the backend is undecided",
          adopted is None and not any("unavailable" in str(l) for l in logs()), logs()[-2:])
    check("says it will retry", "adopt retry 1 of 3" in " ".join(logs()), logs()[-1])
    check("ledger left untouched for the retry", ledger_lines() == ["2|2|1|10,0,5|m1,m2"],
          ledger_lines())
    timers = vals(g.rec.timers)
    check("a 3 s retry is scheduled", len(timers) == 1 and timers[0]["ms"] == 3000, timers)
    LUA.execute("LedgerBackend = function () return 'modvar' end")
    timers[0]["fn"]()   # the retry itself must now adopt
    check("the retry adopts once storage answers", len(g.groups) == 1, len(g.groups))

    print("\n== 11. adoption leaves corpses alone ==")
    reset_world()
    set_groups([])
    set_world(entities={"m1": True, "m2": True}, dead={"m2": True})
    g.ledgers["ChaosGroups"] = "7|2|1|0,0,0|m1,m2"
    adopted = g.adoptPersistedGroups()
    grp = g.groups[1] if len(g.groups) == 1 else None
    check("only live members are tracked", grp is not None and vals(grp["members"]) == ["m1"],
          grp and vals(grp["members"]))
    check("the corpse is reported, not deleted", "1 corpse(s) left as loot" in " ".join(logs()),
          logs()[-2:])
    check("corpse-only group is dropped entirely", adopted == 1, adopted)

    print("\n== 11b. FRESH pack: no idle budget, ordinary TTL only (v3.69 ==")
    reset_world()
    set_world(pos={"m1": pos(50)})          # out of sight: the expiry path runs
    grp = make_group(["m1"], ttlMs=600000)  # no `adopted`, no idleMs
    set_groups([grp])
    for _ in range(150):                    # 300 s: far past the 5-minute idle budget
        call_monitor()
    check("a fresh pack is never reaped by the idle timeout",
          not any("idle timeout" in str(l) for l in logs()), logs()[-3:])
    check("and never shows a 'fades in' countdown",
          not any("fades in" in str(l) for l in logs()), logs()[-3:])
    check("it is still tracked (only its TTL governs it)",
          len(g.groups) == 1, len(g.groups))
    for _ in range(160):                    # run the TTL out entirely (600 s of ticks)
        call_monitor()
        if len(g.groups) == 0: break
    check("it expires the ordinary way (wandered on)",
          any("expired (" in str(l) for l in logs()), logs()[-3:])

    print("\n== 12. idle reaper ==")
    grp = scenario_idle(2000)
    call_monitor()
    check("idle group reaped: mob deleted", vals(g.world.deleted) == ["m1"], vals(g.world.deleted))
    check("its gear is cleaned up with it", vals(g.gearReaped) == ["m1"], vals(g.gearReaped))
    check("group untracked", len(g.groups) == 0, len(g.groups))
    check("ledger emptied so the next load does not re-adopt",
          ledger_lines() == [], ledger_lines())
    check("reap is logged", "reaped ( idle timeout )" in " ".join(logs()), logs()[-1])

    print("\n== 13. idle clock holds during combat ==")
    grp = scenario_idle(2000, combat={"m1": True})
    call_monitor()
    check("member in combat: nothing deleted", vals(g.world.deleted) == [], vals(g.world.deleted))
    check("member in combat: idle budget untouched", grp["idleMs"] == 2000, grp["idleMs"])

    grp = scenario_idle(2000, combat={"player-1": True})
    call_monitor()
    check("party in combat: nothing deleted", vals(g.world.deleted) == [], vals(g.world.deleted))
    check("party in combat: idle budget untouched", grp["idleMs"] == 2000, grp["idleMs"])

    print("\n== 13b. TTL countdown stays quiet while the idle budget governs ==")
    # idle 5 min < ttl 20 min: the idle clock is the one that will fire, so its countdown is
    # the only countdown the log may show ("fades in ~ 3 min"), never "despawns in ~ 18 min"
    grp = scenario_idle(300000)
    grp["ttlMs"] = 1200000
    grp["ticks"] = 0
    for _ in range(120):        # 120 monitor calls = several countdown intervals
        call_monitor()
    check("no TTL countdown while the idle clock is shorter",
          not any("despawns in" in str(l) for l in logs()), logs()[-3:])
    check("the group survived the window (idle budget still had time left)",
          any(vals(g.groups) and gg["id"] == grp["id"] for gg in vals(g.groups)),
          len(g.groups))
    # idle LONGER than ttl (a pack that keeps fighting resets its idle budget): the TTL is the
    # clock that will fire, so its countdown must come back
    grp["idleMs"] = 3600000
    grp["ttlMs"] = 120000
    grp["ticks"] = 0
    for _ in range(61):
        call_monitor()
    check("TTL countdown returns once the TTL is the shorter clock",
          any("despawns in" in str(l) for l in logs()), logs()[-3:])

    print("\n== 14. ledger tracks groups leaving the list ==")
    reset_world()
    set_world(pos={"m1": pos(50)}, dead={"m1": True})
    set_groups([make_group(["m1"])])
    g.ledgers["ChaosGroups"] = "2|0|1|0,0,0|m1"
    call_monitor()
    check("wiped group removed from the ledger", ledger_lines() == [], ledger_lines())


def crime_spawn_tests():
    """Exercise the real Wild.lua member spawn gate and delayed final check."""
    print("\n== 15. crime-aware wild member spawning ==")
    g = LUA.globals()

    def call_spawn(force=False):
        entry = lua_obj(id="TestMob", hp=10, fixedLevel=True, lvl=1)
        return g.spawnWildMob(entry, "player-1", 10, 0, 10, 5, False, None,
                              1, False, False, force, g.recordCrimeReject)

    def fire_last_timer():
        timers = vals(g.rec.timers)
        if not timers:
            return "no timer"
        try:
            timers[-1]["fn"]()
            return "ok"
        except Exception as exc:
            return str(exc)

    reset_world()
    g.CRIME_ALLOW = False
    result = call_spawn()
    check("automatic wild member refuses a confirmed crime target",
          result is None and len(g.world.created) == 0,
          f"result={result}, created={len(g.world.created)}")

    reset_world()
    g.CRIME_ALLOW = False
    g.CRIME_PLACEMENT_ALLOW = False
    result = call_spawn(force=True)
    check("forced wild member retains the explicit crime bypass",
          result == "mob-1" and len(g.world.created) == 1,
          f"result={result}, created={len(g.world.created)}")
    timer = fire_last_timer()
    check("forced wild member does not run automatic final rejection",
          timer == "ok" and len(g.PLACEMENT_CHECKS) == 0
          and len(g.world.deleted) == 0,
          f"timer={timer}, checks={len(g.PLACEMENT_CHECKS)}, "
          f"deleted={len(g.world.deleted)}")

    reset_world()
    result = call_spawn()
    timer = fire_last_timer()
    check("safe wild member passes requested and final position checks",
          result == "mob-1" and timer == "ok"
          and len(g.PLACEMENT_CHECKS) == 1 and len(g.world.deleted) == 0
          and len(g.REJECTED) == 0,
          f"result={result}, timer={timer}, checks={len(g.PLACEMENT_CHECKS)}, "
          f"deleted={len(g.world.deleted)}")

    reset_world()
    g.CRIME_PLACEMENT_ALLOW = False
    result = call_spawn()
    timer = fire_last_timer()
    check("unsafe final wild position deletes and forgets the temporary member",
          result == "mob-1" and timer == "ok"
          and len(g.PLACEMENT_CHECKS) == 1 and len(g.world.deleted) == 1
          and len(g.FORGOTTEN) == 1 and len(g.REJECTED) == 1,
          f"result={result}, timer={timer}, checks={len(g.PLACEMENT_CHECKS)}, "
          f"deleted={len(g.world.deleted)}, forgot={len(g.FORGOTTEN)}, "
          f"rejected={len(g.REJECTED)}")


if __name__ == "__main__":
    sys.exit(main())
