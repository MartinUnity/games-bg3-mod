#!/usr/bin/env python3
"""Regression sim for the candidate-position crime geometry gate (obs #053).

Loads the REAL Server/Common.lua through the sim_hp_gates stub world. The fixtures
are the TriggerArea values captured in observation #053, reduced to the fields used
by the gate; they cover the checkpoint box, the Festivities polygon, and a rotated
box. Additional synthetic cases cover spheres, generic AABBs, bad transforms, and
unreadable components.

The important distinction is capsule overlap, not a point test:
  * #051's (-102.9, 9.9, 379.7) was called outside by an exact-point probe, but its
    1 m radius / 3 m high capsule overlaps the checkpoint box;
  * low and high points around the checkpoint are both refused;
  * the Festivities polygon refuses the two points from the offline reference.

Automatic calls fail closed on missing/unreadable geometry. Explicit forced calls
may use allowUnconfirmed=true, but a confirmed hit in any readable trigger still
wins over an earlier unreadable trigger.

Usage: /tmp/opencode/luachk/bin/python tools/sim_crime_area_gate.py
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_hp_gates as H  # noqa: E402

H.boot()
LUA = H.LUA

CHECKPOINT_ID = "556b9e9f-99c9-45a1-9d85-5833775af521"
FESTIVITIES_ID = "1a01368e-d98e-43d2-8dec-4e997f367490"
ROTATED_ID = "6389224c-1d67-4702-beb5-a22db99cf03a"

# Values copied from the #053 read-only live dump. Only geometry fields are needed;
# the extra engine bookkeeping fields are deliberately omitted from this fixture.
CHECKPOINT = {
    "Bounds": {
        "Position": [-110.68955993652344, 21.144817352294922, 346.4444885253906],
        "BoundsMin": [-54.2499885559082, -10.050000190734863, -34.0],
        "BoundsMax": [54.2499885559082, 10.050000190734863, 34.0],
        "field_40": [-164.93954467773438, 11.094817161560059, 312.4444885253906],
        "field_4C": [-56.439571380615234, 31.19481658935547, 380.4444885253906],
    },
    "Physics": {"Extents": [54.2499885559082, 10.050000190734863, 34.0]},
    "RotationInv": [0.0, 0.0, 0.0, 1.0],
}

FESTIVITIES = {
    "Bounds": {
        "Position": [-103.64067840576172, 17.540298461914062, 419.8624267578125],
        "BoundsMin": [-39.9688720703125, 0.0, -19.140228271484375],
        "BoundsMax": [56.36833190917969, 24.054723739624023, 55.37786865234375],
        "field_40": [-155.77479553222656, 5.512936115264893, 390.1676330566406],
        "field_4C": [-59.437591552734375, 29.567659378051758, 464.68572998046875],
    },
    "Physics": {
        "Height": 24.054723739624023,
        "Points": [
            [6.311866760253906, -19.140228271484375],
            [16.507102966308594, -18.989288330078125],
            [16.005325317382812, -2.186981201171875],
            [30.25688934326172, 3.07568359375],
            [50.590782165527344, 12.19390869140625],
            [56.36833190917969, 40.440093994140625],
            [31.85980987548828, 55.37786865234375],
            [-21.562210083007812, 54.912261962890625],
            [-39.9688720703125, 10.973052978515625],
            [-17.180526733398438, -16.61199951171875],
            [4.629188537597656, -3.94427490234375],
        ],
    },
    "RotationInv": [0.0, 0.0, 0.0, 1.0],
}

ROTATED_BOX = {
    "Bounds": {
        "Position": [210.01837158203125, 26.188800811767578, 579.83154296875],
        "BoundsMin": [-5.08463191986084, -3.399998188018799, -7.044855117797852],
        "BoundsMax": [5.08463191986084, 3.399998188018799, 7.044855117797852],
        "field_40": [201.33456420898438, 22.788803100585938, 571.5035400390625],
        "field_4C": [218.70217895507812, 29.58879852294922, 588.1595458984375],
    },
    "Physics": {"Extents": [5.08463191986084, 3.399998188018799, 7.044855117797852]},
    "RotationInv": [0.0, 0.4413011372089386, 0.0, 0.897359311580658],
}

SPHERE = {
    "Bounds": {
        "Position": [0.0, 0.0, 0.0],
        "BoundsMin": [-2.0, -2.0, -2.0],
        "BoundsMax": [2.0, 2.0, 2.0],
        "field_40": [-2.0, -2.0, -2.0],
        "field_4C": [2.0, 2.0, 2.0],
    },
    "Physics": {"Radius": 2.0},
    "RotationInv": [0.0, 0.0, 0.0, 1.0],
}

results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition)))
    print(("PASS  " if condition else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not condition else ""))


def lua_literal(value):
    if isinstance(value, dict):
        return "{" + ",".join(
            "[" + lua_literal(str(key)) + "]=" + lua_literal(item)
            for key, item in value.items()
        ) + "}"
    if isinstance(value, (list, tuple)):
        return "{" + ",".join(lua_literal(item) for item in value) + "}"
    if isinstance(value, str):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    return repr(value)


def handle(guid, area, region="TEST"):
    value = {
        "id": guid,
        "Uuid": {"EntityUuid": guid},
        "ServerCrimeRegionTrigger": {"Region": region},
    }
    if area is not None:
        value["TriggerArea"] = area
    return value


def use_handles(handles):
    LUA.execute("CRIME_TEST_HANDLES = " + lua_literal(handles) +
                "; CRIME_TEST_ENUM_ERROR = false")


def gate(x, y, z, forced=False):
    opts = ",{allowUnconfirmed=true}" if forced else ""
    expression = (
        "(function() local ok, reason = ChaosCrimeSpawnGate(" +
        ",".join(lua_literal(v) for v in (x, y, z)) + opts + "); " +
        "return tostring(ok) .. '|' .. tostring(reason) end)()"
    )
    return H.lua(expression)


def expect(name, result, allowed, text=None):
    check(name, result.startswith("true|" if allowed else "false|") and
          (text is None or text in result), result)


# Install the same small API surface the real server exposes. The rest of Common.lua
# remains the real implementation; these functions only supply live-like handles.
LUA.execute(r"""
CRIME_TEST_HANDLES = {}
CRIME_TEST_ENUM_ERROR = false
Ext.Entity.GetAllEntitiesWithComponent = function (name)
    if CRIME_TEST_ENUM_ERROR then error("enumeration fault") end
    return CRIME_TEST_HANDLES
end
Ext.Entity.HandleToUuid = function (handle)
    if handle.guidError then error("GUID fault") end
    return handle.id
end
function proxyArray(source)
    return setmetatable({}, {
        __len = function () return #source end,
        __index = function (_, key) return source[key] end,
    })
end
""")

print("== #053 checkpoint capsule cases ==")
use_handles([handle(CHECKPOINT_ID, CHECKPOINT)])
expect("ground-level reference outside point is allowed",
       gate(-105.1, 10.0, 382.1), True)
expect("low checkpoint capsule is refused",
       gate(-104.8, 10.6, 376.3), False, CHECKPOINT_ID)
expect("high checkpoint capsule is refused",
       gate(-104.8, 21.1, 376.3), False, CHECKPOINT_ID)
expect("checkpoint corner/high capsule is refused",
       gate(-110.7, 21.1, 346.4), False, CHECKPOINT_ID)
expect("#051 supposedly outside point is refused",
       gate(-102.9, 9.9, 379.7), False, CHECKPOINT_ID)
expect("far point is allowed", gate(100000, 100000, 100000), True)

print("\n== #053 Festivities polygon cases ==")
use_handles([handle(FESTIVITIES_ID, FESTIVITIES)])
expect("Festivities reference point one is refused",
       gate(-74, 11, 427), False, FESTIVITIES_ID)
expect("Festivities reference point two is refused",
       gate(-105, 10, 440), False, FESTIVITIES_ID)
expect("polygon far point is allowed", gate(100000, 100000, 100000), True)

# SE arrays can be proxies with __len/__index rather than plain tables. Wrap both
# the entity list and the polygon Points array to exercise that representation.
use_handles([handle(FESTIVITIES_ID, FESTIVITIES)])
LUA.execute(r"""
    local h = CRIME_TEST_HANDLES[1]
    h.TriggerArea.Physics.Points = proxyArray(h.TriggerArea.Physics.Points)
    CRIME_TEST_HANDLES = proxyArray(CRIME_TEST_HANDLES)
""")
expect("SE proxy entity list and polygon points are readable",
       gate(-74, 11, 427), False, FESTIVITIES_ID)
expect("SE proxy polygon far point is allowed", gate(100000, 100000, 100000), True)

print("\n== rotated box and transform validation ==")
use_handles([handle(ROTATED_ID, ROTATED_BOX)])
expect("rotated box centre is refused", gate(210.018, 26.189, 579.832), False,
       ROTATED_ID)
# Forward rotation is the conjugate of RotationInv. These are local (4,0,0)
# and (20,0,0), transformed into world space by the same quaternion formula.
LUA.execute(r"""
local q = { 0, -0.4413011372089386, 0, 0.897359311580658 }
local function rot(v)
    local x, y, z, w = q[1], q[2], q[3], q[4]
    local tx = 2 * (y * v[3] - z * v[2])
    local ty = 2 * (z * v[1] - x * v[3])
    local tz = 2 * (x * v[2] - y * v[1])
    return { v[1] + w * tx + (y * tz - z * ty),
             v[2] + w * ty + (z * tx - x * tz),
             v[3] + w * tz + (x * ty - y * tx) }
end
local c = { 210.01837158203125, 26.188800811767578, 579.83154296875 }
local function world(v)
    local r = rot(v)
    return { c[1] + r[1], c[2] + r[2], c[3] + r[3] }
end
ROTATED_INSIDE = world({ 4, 0, 0 })
ROTATED_OUTSIDE = world({ 20, 0, 0 })
""")
inside = H.lua("ROTATED_INSIDE")
outside = H.lua("ROTATED_OUTSIDE")
expect("rotated local interior point is refused",
       gate(inside[1], inside[2], inside[3]), False, ROTATED_ID)
expect("rotated local exterior point is allowed",
       gate(outside[1], outside[2], outside[3]), True)

bad_transform = copy.deepcopy(ROTATED_BOX)
bad_transform["Bounds"]["field_40"][0] += 10
use_handles([handle(ROTATED_ID, bad_transform)])
expect("transform mismatch fails closed automatically",
       gate(100000, 100000, 100000), False, "unconfirmed")
expect("transform mismatch is explicit forced only",
       gate(100000, 100000, 100000, forced=True), True, "unconfirmed")

print("\n== sphere and generic AABB ==")
use_handles([handle("sphere-id", SPHERE)])
expect("sphere centre is refused", gate(0, 0, 0), False, "sphere-id")
expect("sphere near vertical overlap is refused", gate(0, 1.5, 0), False,
       "sphere-id")
expect("sphere far horizontal point is allowed", gate(4, 0, 0), True)
GENERIC_AABB = copy.deepcopy(SPHERE)
GENERIC_AABB["Physics"] = {}
use_handles([handle("aabb-id", GENERIC_AABB)])
expect("generic AABB fallback is conservative", gate(0, 0, 0), False, "aabb-id")

print("\n== unreadable and forced-route behavior ==")
use_handles([])
expect("empty trigger list fails closed", gate(0, 0, 0), False, "unconfirmed")
expect("empty trigger list forced route is explicit",
       gate(0, 0, 0, forced=True), True, "unconfirmed")
LUA.execute("CRIME_TEST_ENUM_ERROR = true")
expect("enumeration fault fails closed", gate(0, 0, 0), False, "unconfirmed")
expect("enumeration fault forced route is explicit",
       gate(0, 0, 0, forced=True), True, "unconfirmed")
LUA.execute("CRIME_TEST_ENUM_ERROR = false")
use_handles([handle("missing-area", None)])
expect("missing TriggerArea fails closed", gate(0, 0, 0), False, "unconfirmed")
expect("missing TriggerArea forced route is explicit",
       gate(0, 0, 0, forced=True), True, "unconfirmed")

# An unreadable first trigger must not conceal a confirmed hit in the second one,
# even when the caller explicitly allows unconfirmed geometry.
use_handles([handle("missing-area", None), handle(CHECKPOINT_ID, CHECKPOINT)])
expect("confirmed later hit beats earlier unreadable trigger",
       gate(-104.8, 10.6, 376.3, forced=True), False, CHECKPOINT_ID)

# GUID fallback remains usable when HandleToUuid fails.
fallback = handle(CHECKPOINT_ID, CHECKPOINT)
fallback["id"] = ""
fallback["guidError"] = True
use_handles([fallback])
expect("GUID fallback still enforces a confirmed hit",
       gate(-104.8, 10.6, 376.3), False, CHECKPOINT_ID)

# Empty region names are still confirmed crime geometry, not an unknown region.
empty_region = handle(CHECKPOINT_ID, CHECKPOINT, region="")
use_handles([empty_region])
expect("empty region name does not disable the hit",
       gate(-104.8, 10.6, 376.3), False, "<empty>")

expect("invalid coordinates refuse even a forced route",
       gate("not-a-number", 0, 0, forced=True), False, "unreadable")

print("\n== caller wrappers and final placement ==")
use_handles([])
expect("wrapper preserves explicit force bypass",
       H.lua("(function() local ok, reason = ChaosCrimeSpawnAllowed(0,0,0,{force=true}); "
             "return tostring(ok) .. '|' .. tostring(reason) end)()"), True, "forced")
expect("wrapper fails closed with no triggers",
       H.lua("(function() local ok, reason = ChaosCrimeSpawnAllowed(0,0,0); "
             "return tostring(ok) .. '|' .. tostring(reason) end)()"), False, "unconfirmed")

LUA.execute("REAL_CRIME_GATE = ChaosCrimeSpawnGate; ChaosCrimeSpawnGate = nil")
expect("wrapper reports a missing geometry gate",
       H.lua("(function() local ok, reason = ChaosCrimeSpawnAllowed(0,0,0); "
             "return tostring(ok) .. '|' .. tostring(reason) end)()"), False,
       "unavailable")
expect("missing gate does not block an explicit force route",
       H.lua("(function() local ok, reason = ChaosCrimeSpawnAllowed(0,0,0,{force=true}); "
             "return tostring(ok) .. '|' .. tostring(reason) end)()"), True, "forced")
LUA.execute("ChaosCrimeSpawnGate = REAL_CRIME_GATE")

use_handles([handle(CHECKPOINT_ID, CHECKPOINT)])
LUA.execute(r"""
    PLACEMENT_DELETED = {}
    PLACEMENT_FORGOT = {}
    DEAD_TEST = false
    POSITION_TEST = "crime"
    Osi.IsDead = function (guid) return DEAD_TEST and 1 or 0 end
    Osi.GetPosition = function (guid)
        if POSITION_TEST == "unreadable" then return nil end
        if POSITION_TEST == "safe" then return 100000, 100000, 100000 end
        return -104.8, 10.6, 376.3
    end
    Osi.RequestDeleteTemporary = function (guid)
        PLACEMENT_DELETED[#PLACEMENT_DELETED + 1] = guid
    end
    ForgetSpawned = function (guid)
        PLACEMENT_FORGOT[#PLACEMENT_FORGOT + 1] = guid
    end
""")


def placement(forced=False):
    opts = ",{force=true}" if forced else ""
    return H.lua(
        "(function() local ok, reason = ChaosCrimePlacementCheck('mob-1'" + opts + "); "
        "return tostring(ok) .. '|' .. tostring(reason) end)()"
    )


expect("final crime position rejects the temporary spawn", placement(), False,
       "candidate crime region")
check("rejection deletes the temporary actor and forgets its registry entry",
      H.lua("#PLACEMENT_DELETED") == 1 and H.lua("#PLACEMENT_FORGOT") == 1)
LUA.execute("POSITION_TEST = 'safe'")
expect("safe final position is allowed", placement(), True)
check("safe placement does not delete or forget",
      H.lua("#PLACEMENT_DELETED") == 1 and H.lua("#PLACEMENT_FORGOT") == 1)
LUA.execute("POSITION_TEST = 'unreadable'")
expect("unreadable final position fails closed", placement(), False,
       "final position unreadable")
check("unreadable placement is cleaned up", H.lua("#PLACEMENT_DELETED") == 2)
LUA.execute("DEAD_TEST = true")
expect("dead actor is not treated as a live unsafe spawn", placement(), False, "dead")
check("dead corpse is not deleted", H.lua("#PLACEMENT_DELETED") == 2)
LUA.execute("DEAD_TEST = false; POSITION_TEST = 'crime'")
expect("forced placement retains the explicit bypass", placement(forced=True), True,
       "forced")
check("forced placement performs no cleanup", H.lua("#PLACEMENT_DELETED") == 2)

print("\n== bounded final-position watcher ==")
LUA.execute(r"""
    WATCH_ALLOWED, WATCH_REJECTED, WATCH_DEAD = {}, {}, {}
    WATCH_POSITION_SEQUENCE = {}
    WATCH_DEAD_MODE = "alive"
    Osi.IsDead = function (guid)
        if WATCH_DEAD_MODE == "throw" then error("liveness read failed") end
        if WATCH_DEAD_MODE == "dead" then return 1 end
        return 0
    end
    Osi.GetPosition = function (guid)
        local sequence = WATCH_POSITION_SEQUENCE[guid]
        if not sequence or #sequence == 0 then return nil end
        local p = table.remove(sequence, 1)
        if p == "nil" then return nil end
        return p[1], p[2], p[3]
    end
    function resetWatch()
        rec.timers = {}
        rec.files["ChaosReinforcements.log"] = ""
        PLACEMENT_DELETED, PLACEMENT_FORGOT = {}, {}
        WATCH_ALLOWED, WATCH_REJECTED, WATCH_DEAD = {}, {}, {}
        WATCH_POSITION_SEQUENCE = {}
        WATCH_DEAD_MODE = "alive"
    end
    function watchOpts(extra)
        local opts = {
            ladder = { 100, 100, 100, 100 }, minReads = 2,
            onAllowed = function (guid, x, y, z)
                WATCH_ALLOWED[#WATCH_ALLOWED + 1] = { guid = guid, x = x, y = y, z = z }
            end,
            onReject = function (guid, reason, cleanup)
                WATCH_REJECTED[#WATCH_REJECTED + 1] = {
                    guid = guid, reason = reason, cleanup = cleanup,
                }
            end,
            onDead = function (guid) WATCH_DEAD[#WATCH_DEAD + 1] = guid end,
        }
        for k, v in pairs(extra or {}) do opts[k] = v end
        return opts
    end
    function runWatchTimers()
        local n = 0
        while #rec.timers > 0 and n < 20 do
            n = n + 1
            local t = table.remove(rec.timers, 1)
            local ok, err = pcall(t.fn)
            if not ok then return "error: " .. tostring(err) end
        end
        return n
    end
""")

SAFE = "{ 100000, 100000, 100000 }"
SAFE_B = "{ 100001, 100000, 100000 }"
CRIME = "{ -104.8, 10.6, 376.3 }"


def reset_watch():
    LUA.execute("resetWatch()")
    use_handles([handle(CHECKPOINT_ID, CHECKPOINT)])


def start_watch(extra=""):
    LUA.execute("ChaosCrimePlacementWatch('mob-watch', watchOpts(" + extra + "))")


def set_watch_sequence(value):
    LUA.execute("WATCH_POSITION_SEQUENCE['mob-watch'] = " + value)


def run_watch():
    return H.lua("runWatchTimers()")


reset_watch()
start_watch("{ ladder = false }")
check("watcher waits at least three seconds before its first read",
      H.lua("rec.timers[1].ms") == 3000, H.lua("rec.timers[1].ms"))

reset_watch()
set_watch_sequence("{ 'nil', " + SAFE + ", " + SAFE + " }")
start_watch()
check("transient nil is retried without deleting the fresh actor",
      H.lua("#PLACEMENT_DELETED") == 0 and H.lua("#rec.timers") == 1)
run_watch()
check("transient nil followed by safe reads is allowed",
      H.lua("#WATCH_ALLOWED") == 1 and H.lua("#WATCH_REJECTED") == 0
      and H.lua("#PLACEMENT_DELETED") == 0,
      f"allowed={H.lua('#WATCH_ALLOWED')}, rejected={H.lua('#WATCH_REJECTED')}, "
      f"deleted={H.lua('#PLACEMENT_DELETED')}")

reset_watch()
set_watch_sequence("{ 'nil', 'nil', 'nil', 'nil' }")
start_watch()
check("persistent nil does not reject on the first read",
      H.lua("#WATCH_REJECTED") == 0 and H.lua("#PLACEMENT_DELETED") == 0)
run_watch()
check("persistent nil fails closed after the bounded ladder",
      H.lua("#WATCH_REJECTED") == 1 and H.lua("#PLACEMENT_DELETED") == 1
      and H.lua("#PLACEMENT_FORGOT") == 1
      and str(H.lua("WATCH_REJECTED[1].reason")).find("final position unreadable") >= 0,
      f"rejected={H.lua('#WATCH_REJECTED')}, deleted={H.lua('#PLACEMENT_DELETED')}")

reset_watch()
set_watch_sequence("{ " + CRIME + ", " + SAFE + ", " + SAFE + " }")
start_watch("{ requireStable = true, target = { x = 100000, y = 100000, z = 100000 } }")
run_watch()
check("stale off-target create spot is retried before a later stable target read",
      H.lua("#WATCH_ALLOWED") == 1 and H.lua("#PLACEMENT_DELETED") == 0,
      f"allowed={H.lua('#WATCH_ALLOWED')}, deleted={H.lua('#PLACEMENT_DELETED')}")

reset_watch()
set_watch_sequence("{ " + SAFE + ", " + SAFE_B + " }")
start_watch("{ ladder = { 100, 100 }, requireStable = true }")
run_watch()
check("movement alone does not delete a healthy actor; uncertainty is logged",
      H.lua("#WATCH_ALLOWED") == 1 and H.lua("#WATCH_REJECTED") == 0
      and H.lua("#PLACEMENT_DELETED") == 0 and H.lua("WATCH_ALLOWED[1].x") == 100001
      and "settlement unconfirmed" in H.logtext(),
      f"allowed={H.lua('#WATCH_ALLOWED')}, rejected={H.lua('#WATCH_REJECTED')}, "
      f"deleted={H.lua('#PLACEMENT_DELETED')}")

reset_watch()
set_watch_sequence("{ " + SAFE + ", " + CRIME + " }")
start_watch("{ ladder = { 100, 100 }, requireStable = true }")
run_watch()
check("movement into confirmed crime is still rejected at the last rung",
      H.lua("#WATCH_ALLOWED") == 0 and H.lua("#WATCH_REJECTED") == 1
      and H.lua("#PLACEMENT_DELETED") == 1
      and str(H.lua("WATCH_REJECTED[1].reason")).find("candidate crime region") >= 0,
      H.lua("WATCH_REJECTED[1].reason"))

reset_watch()
set_watch_sequence("{ 'nil', " + SAFE + " }")
start_watch("{ ladder = { 100, 100 } }")
run_watch()
check("incomplete settle window still requires a geometry pass on the last readable position",
      H.lua("#WATCH_ALLOWED") == 1 and H.lua("#WATCH_REJECTED") == 0
      and H.lua("#PLACEMENT_DELETED") == 0
      and "settlement unconfirmed" in H.logtext(),
      f"allowed={H.lua('#WATCH_ALLOWED')}, rejected={H.lua('#WATCH_REJECTED')}")

reset_watch()
set_watch_sequence("{ " + CRIME + ", " + CRIME + " }")
start_watch("{ ladder = { 100, 100 } }")
run_watch()
check("stable confirmed crime position is rejected and cleaned up",
      H.lua("#WATCH_ALLOWED") == 0 and H.lua("#WATCH_REJECTED") == 1
      and H.lua("#PLACEMENT_DELETED") == 1 and H.lua("#PLACEMENT_FORGOT") == 1
      and str(H.lua("WATCH_REJECTED[1].reason")).find("candidate crime region") >= 0,
      H.lua("WATCH_REJECTED[1].reason"))

reset_watch()
LUA.execute("WATCH_DEAD_MODE = 'dead'")
start_watch()
run_watch()
check("dead actor exits through onDead without crime deletion",
      H.lua("#WATCH_DEAD") == 1 and H.lua("#WATCH_REJECTED") == 0
      and H.lua("#PLACEMENT_DELETED") == 0 and H.lua("#PLACEMENT_FORGOT") == 1)

reset_watch()
LUA.execute("WATCH_DEAD_MODE = 'throw'")
set_watch_sequence("{ " + SAFE + ", " + SAFE + " }")
start_watch("{ ladder = { 100, 100 } }")
run_watch()
check("liveness fault fails closed without deleting or forgetting a possible corpse",
      H.lua("#WATCH_REJECTED") == 1 and H.lua("#PLACEMENT_DELETED") == 0
      and H.lua("#PLACEMENT_FORGOT") == 0
      and H.lua("WATCH_REJECTED[1].cleanup") == "unknown",
      f"rejected={H.lua('#WATCH_REJECTED')}, deleted={H.lua('#PLACEMENT_DELETED')}, "
      f"forgot={H.lua('#PLACEMENT_FORGOT')}, cleanup={H.lua('WATCH_REJECTED[1].cleanup')}")

failed = [name for name, ok in results if not ok]
print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
if failed:
    print("FAILED:", failed)
    sys.exit(1)
