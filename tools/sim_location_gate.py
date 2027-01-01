#!/usr/bin/env python3
"""Offline harness for the shared spawn-location gate (owner 2026-12-30):
Common.lua ChaosLocationGate / ChaosRegionSafe - the wild rules adopted as the ONE
common pipeline for wild groups AND the nemesis party (stopgap for the P1
town/safe-place spawns that dev-only'd nemesis in v4.4).

Loads the REAL Common.lua via the sim_hp_gates harness (H.boot) and drives the gate
with stubbed Osi.GetRegion / Osi.CharacterGetCrimeRegion reads.

Checks:
  - level allowlist: ^WLD_ passes; towns/interiors (CTY_, GOB_) refuse
  - live region safe patterns refuse (grove, camp, cinematics, vista, WLD_CAMP_)
  - crime-region safe patterns refuse (_DEN$ grove courtyard, CAMP, d8a5e451 colony)
  - level-name safe patterns refuse (WLD_CAMP_*, DruidGrove levels)
  - allowed case returns the live region/crime reads (caller discovery logging)
  - dead-actor reads (true, nil - the GetPosition landmine shape) do not throw
  - no-host refusal; ChaosRegionSafe probe reason/nil semantics
  - the pattern lists are the shared ones (single source of truth)

Note: the ^TUT_ branch inside ChaosLocationGate is unreachable while the allowlist is
^WLD_ (anchors never overlap) - it is defense-in-depth for a future allowlist widening.

Usage: /tmp/opencode/luachk/bin/python tools/sim_location_gate.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_hp_gates as H

H.boot()


def set_reads(region, crime):
    """region/crime: string to return, or 'THROW' for the dead-actor (true, nil) shape."""
    H.LUA.execute(f'''
        Osi.GetRegion = function (host)
            if "{region}" == "THROW" then return true, nil end
            return "{region}"
        end
        Osi.CharacterGetCrimeRegion = function (host)
            if "{crime}" == "THROW" then return true, nil end
            return "{crime}"
        end
    ''')


def gate(level, region="", crime="", host='"host-guid"'):
    """Returns 'ok|reason|region|crime' from the real ChaosLocationGate."""
    set_reads(region, crime)
    return H.lua(f'''(function ()
        local ok, reason, r, c = ChaosLocationGate({host}, "{level}")
        return tostring(ok) .. "|" .. tostring(reason) .. "|" .. tostring(r) .. "|" .. tostring(c)
    end)()''')


def probe(host='"host-guid"', region="", crime=""):
    set_reads(region, crime)
    v = H.lua(f"ChaosRegionSafe({host})")
    return "nil" if v is None else str(v)


# --- pattern lists are the shared single source of truth
# TEMP (2027-01-01, feat-scl-discovery-gate): allowlist temporarily includes ^SCL_
# for the Shadow-Cursed Lands discovery run - revert BOTH this check and Common.lua
# before any release.
H.check("allowlist is the shared ^WLD_ list (+ TEMP ^SCL_ discovery)",
        H.lua('table.concat(CHAOS_LEVEL_PATTERNS, ",")') == "^WLD_,^SCL_")
H.check("safe patterns list is shared",
        H.lua('table.concat(CHAOS_SAFE_PATTERNS, ",")')
        == "DruidGrove,DruidSubs,Campfire,_CIN_,^WLD_CAMP_,Vista")
H.check("crime patterns list is shared",
        H.lua('table.concat(CHAOS_SAFE_CRIME_PATTERNS, ",")') == "_DEN$,CAMP,d8a5e451")

# --- allowlist
r = gate("WLD_Main_A", region="WLD_Main_A", crime="WLD_Main_A")
H.check("wilderness level allowed, reads passed through for discovery logging",
        r == "true||WLD_Main_A|WLD_Main_A", r)
r = gate("CTY_Main_A")
H.check("town level refused by the allowlist",
        r.startswith("false|level CTY_Main_A not in allowlist"), r)
r = gate("GOB_GoblinCamp_A")
H.check("non-WLD prefix refused (real camp levels are WLD_GoblinCamp_D)",
        r.startswith("false|level GOB_GoblinCamp_A not in allowlist"), r)
r = gate("WLD_Main_A", host="nil")
H.check("no host refused", r.startswith("false|no host character"), r)

# --- live region safe patterns
for region, why in [("WLD_DruidSubs_B", "grove interior"),
                    ("WLD_BlockerDruidGrove_A", "grove gate"),
                    ("WLD_Campfire_E", "campfire"),
                    ("WLD_CAMP_Main", "camp level"),
                    ("_CIN_Intro", "cinematic"),
                    ("WLD_Vista_Page", "vista")]:
    r = gate("WLD_Main_A", region=region)
    H.check(f"region safe pattern refuses ({why})",
            r == f"false|safe haven (region {region})|{region}|", r)

# --- crime-region safe patterns
for crime, why in [("WLD_Main_A_DEN", "grove entrance courtyard"),
                   ("CAMP", "campsite crime region"),
                   ("WLD_Main_A_d8a5e451-0000", "Myconid colony hub")]:
    r = gate("WLD_Main_A", crime=crime)
    H.check(f"crime-region safe pattern refuses ({why})",
            r == f"false|safe haven (crime region {crime})||{crime}", r)

# --- level-name safe patterns (region/crime clear)
r = gate("WLD_CAMP_Main")
H.check("level-name safe pattern refuses (WLD_CAMP_*)",
        r == "false|safe haven (level WLD_CAMP_Main)||", r)
r = gate("WLD_BlockerDruidGrove_A")
H.check("level-name safe pattern refuses (DruidGrove level)",
        r == "false|safe haven (level WLD_BlockerDruidGrove_A)||", r)

# --- dead-actor reads must not throw (GetPosition landmine shape: true, nil)
r = gate("WLD_Main_A", region="THROW", crime="THROW")
H.check("dead-actor region/crime reads do not throw", r == "true|||", r)

# --- ChaosRegionSafe probe semantics
H.check("probe returns the reason on a safe region",
        probe(region="WLD_DruidSubs_B") == "region WLD_DruidSubs_B")
H.check("probe returns the reason on a safe crime region",
        probe(crime="WLD_Main_A_DEN") == "crime region WLD_Main_A_DEN")
H.check("probe returns nil when clear", probe(region="WLD_Main_A", crime="WLD_Main_A") == "nil")
H.check("probe returns nil for a nil host", probe(host="nil") == "nil")
H.check("probe returns nil for an empty host", probe(host='""') == "nil")
H.check("probe survives dead-actor reads", probe(region="THROW", crime="THROW") == "nil")

failed = [r for r in H.results if not r[1]]
print(f"\nlocation gate: {len(H.results) - len(failed)}/{len(H.results)} checks passed")
if failed:
    print("FAILED:", [f[0] for f in failed])
sys.exit(1 if failed else 0)
