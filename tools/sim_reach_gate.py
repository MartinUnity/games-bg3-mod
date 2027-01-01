"""Offline gate for the v3.113 wild-spawn reachability gate ("pocket guard") in Wild.lua's
findGroupSpot (lupa; reuses sim_wild_monitor's PRELUDE/loader, which is import-safe).

Why: owner report 2026-12-18 - a wild pack half-spawned inside a sealed mountain pocket
behind the Underdark sigil. FindValidPosition guarantees WALKABLE, not REACHABLE ground;
the v3.112 probe (+ bg3se source dive, GOTCHAS 2) proved the witness:
Ext.Level.BeginPathfindingImmediate(handle, {x,y,z}) allocates the AiPath and
Ext.Level.FindPath(path) runs the search and returns GoalFound. The gate rejects a
walkable candidate when GoalFound is false and fails OPEN (accepts) on any API trouble.

Checks (each scenario reloads the REAL Wild.lua fresh, so the one-time warning flag and
all chunk locals reset):
  1. Reachable candidate (GoalFound=true): spot accepted, gate genuinely ON (Begin called).
  2. Unreachable candidate (GoalFound=false): all WILD_SPOT_TRIES angles rejected, nil
     returned, exactly 6 "spot rejected" log lines, Begin called 6 times.
  3. Begin THROWS (native fault): fail-open - spot accepted, and the "gate inactive"
     warning is logged exactly ONCE across two calls (no log spam).
  4. Begin returns nil (no AiGrid on the level): fail-open - accepted, one warning naming
     the AiGrid cause.
  5. Host entity handle unresolvable: gate silently off (pre-gate behaviour), accepted,
     no warning, no rejection lines.
  6. Exact-point validator: accept, definitive no-path rejection, excessive drift
     rejection, and fail-open on path API trouble.
  7. Pre-fix discrimination (optional second path arg, see Usage): the pre-gate Wild.lua
     never asks Ext.Level, so with GoalFound=false it still returns a spot - proving
     check 2's nil return comes from the gate, not the harness.

Usage:
  /tmp/opencode/luachk/bin/python tools/sim_reach_gate.py
  # pre-fix proof (run BEFORE committing the gate, HEAD = pre-gate):
  git show HEAD:mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/Wild.lua \
      > /tmp/Wild.prefix.lua
  /tmp/opencode/luachk/bin/python tools/sim_reach_gate.py \
      mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server/Wild.lua \
      /tmp/Wild.prefix.lua
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_wild_monitor as wm          # noqa: E402  (import-safe: main() is guarded)

LUA = wm.LUA
LOAD = wm.LOAD
NEW = wm.NEW

DEFAULT_TARGET = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                  "ScriptExtender/Lua/Server/Wild.lua")
WILD_SPOT_TRIES = 6                     # Wild.lua:106

INSTRUMENT = [
    ("local groups = {}", "groups = {}"),
    ("local function findGroupSpot(px, py, pz, host, opts)",
     "function findGroupSpot(px, py, pz, host, opts)"),
]

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def load_module(path):
    src = open(path, encoding="utf-8").read()
    for old, new in INSTRUMENT:
        if old not in src and old.startswith("local function findGroupSpot"):
            # Pre-gate source used the four-argument signature; keep the optional
            # pre-fix discrimination mode usable after the opts parameter was added.
            legacy = "local function findGroupSpot(px, py, pz, host)"
            if legacy in src:
                src = src.replace(legacy, "function findGroupSpot(px, py, pz, host)", 1)
                continue
        assert old in src, "instrumentation anchor missing: " + old
        src = src.replace(old, new, 1)
    LUA.execute(wm.PRELUDE)
    fn = LOAD(src, "@" + path)
    assert fn is not None, "load() returned nil - syntax error in " + path
    fn()


def logs():
    g = LUA.globals()
    return [str(g.rec.logs[i]) for i in range(1, len(g.rec.logs) + 1)]


def mock_world(mode, goal=True):
    """Install the Ext.Level / Ext.Entity / Osi.FindValidPosition mocks.

    mode: 'ok' (Begin returns a path, FindPath returns `goal`),
          'throw' (Begin raises a native-style fault),
          'nagrid' (Begin returns nil - no AiGrid on this level).
    Ext.Entity.Get always resolves the host to a handle here; scenario 5 skips this
    mock entirely and keeps the PRELUDE's nil-returning Get.
    """
    LUA.execute("""
        BeginCalls = 0
        GOAL = %s
        Ext.Level = {
            BeginPathfindingImmediate = function (handle, pos)
                BeginCalls = BeginCalls + 1
                %s
            end,
            FindPath = function (path) return GOAL end,
            ReleasePath = function (path) end,
        }
        Ext.Entity.Get = function (guid) return { guid = guid } end
        Osi.FindValidPosition = function (tx, ty, tz, slack, host, flag)
            return tx, ty, tz     -- echo: zero drift, always "walkable"
        end
    """ % ("true" if goal else "false",
           {"ok": "return { marker = true }",
            "throw": "error('native pathfinding fault')",
            "nagrid": "return nil"}[mode]))


def call_find_spot(crime=False, force=False):
    """Returns the Lua return values of findGroupSpot(0,0,0,'player-1') as a tuple,
    or None when it returns nil. Optional opts exercise the crime-aware caller."""
    g = LUA.globals()
    try:
        if crime or force:
            opts = NEW()
            opts["crime"] = crime
            opts["force"] = force
            opts["label"] = "reach-test"
            res = g.findGroupSpot(0, 0, 0, "player-1", opts)
        else:
            res = g.findGroupSpot(0, 0, 0, "player-1")
    except Exception as e:                      # report, don't crash the harness
        return ("THREW", str(e))
    return res


def call_validate_spot(crime=False, force=False):
    """Validate the fixed point (10, 0, 10), returning Lua's values or None."""
    try:
        if crime or force:
            opts = NEW()
            opts["crime"] = crime
            opts["force"] = force
            opts["label"] = "reach-test"
            return LUA.globals().WildValidateSpot(10, 0, 10, "player-1", opts)
        return LUA.globals().WildValidateSpot(10, 0, 10, "player-1")
    except Exception as e:
        return ("THREW", str(e))


def begin_calls():
    return int(LUA.globals().BeginCalls)


def count_logs(needle):
    return sum(1 for l in logs() if needle in l)


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TARGET
    prefix = sys.argv[2] if len(sys.argv) > 2 else None

    print("== 1. reachable candidate is accepted, gate genuinely on ==")
    load_module(target)
    mock_world("ok", goal=True)
    res = call_find_spot()
    check("spot accepted (4 return values)", isinstance(res, tuple) and len(res) == 4, res)
    check("gate ON: Begin called at least once", begin_calls() >= 1, begin_calls())
    check("no rejection lines", count_logs("spot rejected") == 0, logs())
    check("no fail-open warning", count_logs("gate inactive") == 0, logs())

    print("\n== 2. unreachable candidate: every angle rejected, nil returned ==")
    load_module(target)
    mock_world("ok", goal=False)
    res = call_find_spot()
    check("findGroupSpot returns nil", res is None, res)
    check("exactly %d rejection lines (one per try)" % WILD_SPOT_TRIES,
          count_logs("spot rejected") == WILD_SPOT_TRIES, count_logs("spot rejected"))
    check("Begin called once per try", begin_calls() == WILD_SPOT_TRIES, begin_calls())

    print("\n== 3. Begin throws: fail-open, warning logged exactly once ==")
    load_module(target)
    mock_world("throw")
    res1 = call_find_spot()
    res2 = call_find_spot()
    check("spot accepted despite the throw", isinstance(res1, tuple) and len(res1) == 4, res1)
    check("second call also accepted", isinstance(res2, tuple) and len(res2) == 4, res2)
    check("warning logged exactly once across two calls",
          count_logs("gate inactive") == 1, count_logs("gate inactive"))

    print("\n== 4. no AiGrid (Begin returns nil): fail-open with cause named ==")
    load_module(target)
    mock_world("nagrid")
    res = call_find_spot()
    check("spot accepted", isinstance(res, tuple) and len(res) == 4, res)
    check("one warning naming the AiGrid cause",
          count_logs("gate inactive") == 1 and count_logs("no AiGrid") == 1, logs())

    print("\n== 5. host handle unresolvable: gate silently off (pre-gate behaviour) ==")
    load_module(target)
    # NOTE: no Ext.Entity.Get override - the PRELUDE's Get returns nil for unknown guids.
    LUA.execute("""
        Ext.Level = {
            BeginPathfindingImmediate = function (handle, pos) return { marker = true } end,
            FindPath = function (path) return false end,   -- would reject if asked
            ReleasePath = function (path) end,
        }
        Osi.FindValidPosition = function (tx, ty, tz, slack, host, flag)
            return tx, ty, tz
        end
    """)
    res = call_find_spot()
    check("spot accepted (gate off)", isinstance(res, tuple) and len(res) == 4, res)
    check("no warning, no rejection lines",
          count_logs("gate inactive") == 0 and count_logs("spot rejected") == 0, logs())

    print("\n== 6. exact-point validator: accept, reject, drift and fail-open ==")
    load_module(target)
    mock_world("ok", goal=True)
    res = call_validate_spot()
    check("reachable exact point accepted", isinstance(res, tuple) and len(res) == 3, res)
    check("exact validator performs one path search", begin_calls() == 1, begin_calls())

    mock_world("ok", goal=False)
    res = call_validate_spot()
    check("unreachable exact point rejected", res is None, res)
    check("unreachable exact point performs one path search", begin_calls() == 1, begin_calls())

    mock_world("ok", goal=True)
    LUA.execute("Osi.FindValidPosition = function (...) return 99, 0, 99 end")
    res = call_validate_spot()
    check("excess correction drift rejected", res is None, res)
    check("drift rejection skips path search", begin_calls() == 0, begin_calls())

    mock_world("throw")
    res = call_validate_spot()
    check("path API trouble fails open", isinstance(res, tuple) and len(res) == 3, res)
    check("exact validator emits fail-open warning", count_logs("gate inactive") == 1, logs())

    print("\n== 7. crime-aware spot selection and exact validation ==")
    load_module(target)
    mock_world("ok", goal=True)
    LUA.globals().CRIME_ALLOW = False
    res = call_find_spot(crime=True)
    check("crime-aware group spot refuses every confirmed unsafe candidate",
          res is None and count_logs("spot rejected - crime geometry") == WILD_SPOT_TRIES,
          f"result={res}, rejections={count_logs('spot rejected - crime geometry')}")
    res = call_find_spot(crime=True, force=True)
    check("forced group spot retains the explicit crime bypass",
          isinstance(res, tuple) and len(res) == 4, res)
    res = call_validate_spot(crime=True)
    check("crime-aware exact validator refuses a confirmed unsafe point",
          res is None, res)
    res = call_validate_spot(crime=True, force=True)
    check("forced exact validator retains the explicit crime bypass",
          isinstance(res, tuple) and len(res) == 3, res)

    load_module(target)
    mock_world("ok", goal=True)
    LUA.globals().ChaosCrimeSpawnAllowed = None
    res = call_find_spot(crime=True)
    check("missing crime helper fails closed for automatic spot selection",
          res is None and count_logs("crime geometry gate unavailable") == WILD_SPOT_TRIES,
          f"result={res}, logs={count_logs('crime geometry gate unavailable')}")

    if prefix:
        print("\n== 8. pre-fix discrimination: pre-gate Wild.lua ignores reachability ==")
        load_module(prefix)
        mock_world("ok", goal=False)
        res = call_find_spot()
        check("pre-fix still returns a spot with GoalFound=false",
              isinstance(res, tuple) and len(res) == 4, res)
        check("pre-fix logs no rejections", count_logs("spot rejected") == 0, logs())

    failed = [n for n, ok in results if not ok]
    print("\n%d checks, %d failed" % (len(results), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
