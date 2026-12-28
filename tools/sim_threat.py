#!/usr/bin/env python3
"""Offline check of the v4.5 P1 #3 threat lever (owner design 2026-12-28, step 1: waves).

Drives the REAL Server/Common.lua (via sim_hp_gates' stubbed Ext/Osi harness) and checks:
  - effective_cost: fail-open 1.0 (no field / explicit 1), fractional multipliers,
    no rounding
  - pickFrom: the 20-random-pick budget gate AND the cheapest-fallback both compare
    EFFECTIVE cost (discriminating pools where base-cost order != effective-cost order)
  - pickLeaderFrom: sorts by effective cost (threat-aware) but stays budget-free;
    uniform-1.0 pools behave exactly like the old base-cost sort
  - Chaos.lua integration: both `spent` bookkeeping sites use effective_cost(e), no
    raw `e.cost` spending remains, pickFrom call signature unchanged, file parses
  - tools/build_creature_db.py: load_threat parsing (comments, case-insensitivity,
    malformed/<=0 lines skipped with warnings), threat_extra emission fragments
    (fail-open '', explicit 1.0 '', :g formatting), unmatched_threat warning list,
    main() wiring, and the SHIPPED tools/db_threat.txt being empty (zero behavior
    change until the owner curates)

Usage: /tmp/opencode/luachk/bin/python3 tools/sim_threat.py
"""
import contextlib
import io
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_hp_gates as H   # stubbed Ext/Osi world + LuaRuntime + boot() (loads Common.lua)
import build_creature_db as B

ROOT = Path(__file__).resolve().parent.parent
LUA_DIR = ROOT / "mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/Lua/Server"

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name +
          (("  [" + str(detail) + "]") if detail and not cond else ""))


def lua(expr):
    return H.LUA.eval(expr)


POOLS = r"""
-- base 8 in all pick tests: GATES[8] is nil, so only the _Player_ filter applies
CHAOS_DB = {
  Beast = {
    { id = "Harpy_1", hp = 30, cost = 3 },
    { id = "Owlbear_1", hp = 90, cost = 9, threat = 2.5 },
    { id = "Wolf_1", hp = 11, cost = 1 },
  },
  Fey = {
    { id = "Imp_1", hp = 20, cost = 2, threat = 4 },
    { id = "Cat_1", hp = 30, cost = 3 },
  },
  Monstrosity = {
    { id = "M1_1", hp = 40, cost = 4 },
    { id = "M2_1", hp = 30, cost = 3 },
    { id = "M3_1", hp = 20, cost = 2, threat = 6 },
    { id = "M4_1", hp = 10, cost = 1 },
  },
  Undead = {
    { id = "U1_1", hp = 10, cost = 1 },
    { id = "U2_1", hp = 20, cost = 2 },
    { id = "U3_1", hp = 30, cost = 3 },
    { id = "U4_1", hp = 40, cost = 4 },
  },
}
simRandomPick = 1
math.random = function (a, b)
    local v = simRandomPick
    if b == nil then b = a; a = 1 end
    if v < a then v = a end
    if v > b then v = b end
    return v
end
function simPick(n) simRandomPick = n end
function pickId(t, maxCost, base)
    local e = pickFrom(t, maxCost, base)
    return e and e.id or nil
end
function leaderId(t, base)
    local e = pickLeaderFrom(t, base)
    return e and e.id or nil
end
"""


def main():
    H.boot()
    H.LUA.execute(POOLS)

    # ---- effective_cost ------------------------------------------------------
    check("effective_cost: no threat field -> base cost (fail-open)",
          lua("effective_cost({cost=3})") == 3)
    check("effective_cost: explicit threat=1 -> base cost",
          lua("effective_cost({cost=3, threat=1})") == 3)
    check("effective_cost: 9 x 2.5 = 22.5 (fractional, unrounded)",
          lua("effective_cost({cost=9, threat=2.5})") == 22.5)
    check("effective_cost: 9 x 0.5 = 4.5",
          lua("effective_cost({cost=9, threat=0.5})") == 4.5)
    check("effective_cost: 2 x 4 = 8",
          lua("effective_cost({cost=2, threat=4})") == 8)

    # ---- pickFrom: budget gate uses effective cost ---------------------------
    lua("simPick(2)")   # every random pick lands on the owlbear (eff 22.5)
    check("pickFrom: high-threat entry rejected when only base cost would fit",
          lua("pickId('Beast', 10, 8)") == "Wolf_1",
          f"got {lua("pickId('Beast', 10, 8)")} (base-cost gate would return Owlbear_1)")
    check("pickFrom: high-threat entry picked when budget truly allows",
          lua("pickId('Beast', 30, 8)") == "Owlbear_1")
    lua("simPick(1)")
    check("pickFrom: unthreatened entry still picked normally",
          lua("pickId('Beast', 5, 8)") == "Harpy_1")
    lua("simPick(3)")
    check("pickFrom: nothing fits -> nil",
          lua("pickId('Beast', 0.5, 8)") is None)

    # ---- pickFrom: cheapest fallback is by EFFECTIVE cost --------------------
    lua("simPick(1)")   # every random pick lands on the imp (eff 8, base 2)
    check("pickFrom: fallback picks effective-cheapest, not base-cheapest",
          lua("pickId('Fey', 5, 8)") == "Cat_1",
          f"got {lua("pickId('Fey', 5, 8)")} (base-cost fallback would return Imp_1)")
    check("pickFrom: fallback final check also uses effective cost",
          lua("pickId('Fey', 2, 8)") is None,
          "base-cost logic would return Imp_1 (cost 2 <= 2)")

    # ---- pickLeaderFrom: threat-aware sort, still budget-free -----------------
    lua("simPick(999)")   # math.random(from, n) -> n (last of the beefier half)
    check("pickLeaderFrom: leader sorted by effective cost (threat-aware)",
          lua("leaderId('Monstrosity', 8)") == "M3_1",
          f"got {lua("leaderId('Monstrosity', 8)")} (base-cost sort would return M1_1)")
    check("pickLeaderFrom: uniform 1.0 pool keeps old base-cost behavior",
          lua("leaderId('Undead', 8)") == "U4_1")
    lua("simPick(3)")
    check("pickLeaderFrom: upper-half lower bound unchanged",
          lua("leaderId('Undead', 8)") == "U3_1")

    # ---- Chaos.lua integration (source asserts + parse) -----------------------
    src = (LUA_DIR / "Chaos.lua").read_text(encoding="utf-8")
    check("Chaos.lua: team-fallback spending uses effective_cost",
          "spent = spent + effective_cost(e)" in src)
    check("Chaos.lua: main-loop spending uses effective_cost",
          "spawned, spent = spawned + 1, spent + effective_cost(e)" in src)
    check("Chaos.lua: no raw e.cost spending remains",
          "spent + e.cost" not in src and "spent = spent + e.cost" not in src)
    check("Chaos.lua: exactly the two spending sites converted",
          src.count("effective_cost(e)") == 2, f"n={src.count('effective_cost(e)')}")
    check("Chaos.lua: pickFrom call signature unchanged",
          "pickFrom(etype, budget - spent, base)" in src)
    check("Chaos.lua parses", H.LOAD(src, "Chaos.lua") is not None)

    # ---- builder: shipped tables carry the applied curation (2026-12-29) ------
    # (non-empty = curation applied; exact counts are verified at regen time by
    # the converter output + the programmatic DB diff, not here — the owner
    # re-runs the converter during playtest curation and counts change)
    shipped_threat = B.load_threat()
    check("shipped tools/db_threat.txt has active rows (curation applied)",
          len(shipped_threat) > 0, f"got {len(shipped_threat)}")
    check("shipped threat values in the curated range 0.5..4.0",
          all(0.5 <= v <= 4.0 for v in shipped_threat.values()))
    shipped_hosts = B.load_hosts()
    check("shipped tools/db_hosts.txt has active first-host overrides",
          len(shipped_hosts) > 0, f"got {len(shipped_hosts)}")
    check("shipped min_host values in 1..12",
          all(1 <= v <= 12 for v in shipped_hosts.values()))

    # ---- builder: load_threat parsing ----------------------------------------
    tmp = Path(tempfile.mkdtemp(prefix="sim-threat-"))
    B.THREAT_FILE = tmp / "missing.txt"
    check("load_threat: missing file -> {}", B.load_threat() == {})
    B.THREAT_FILE = tmp / "db_threat.txt"
    B.THREAT_FILE.write_text(
        "# comment\n"
        "\n"
        "OwlBear 2.5\n"
        "wolf 2\n"
        "V 0.5\n"
        "X 1 2\n"                     # name with an internal space (last-space split)
        "Djinni_PlanarAlly  4\n"      # trailing-space name round-trips exactly
        "BadLine\n"                   # no separator -> malformed
        "NoValue \n"                  # empty value -> malformed
        "Y abc\n"                     # bad multiplier
        "Z 0\n"                       # <= 0
        "W -1\n", encoding="utf-8")   # <= 0
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        got = B.load_threat()
    check("load_threat: parses valid rows, case-insensitive keys, space names",
          got == {"owlbear": 2.5, "wolf": 2.0, "v": 0.5, "x 1": 2.0,
                  "djinni_planarally ": 4.0}, f"got {got}")
    check("load_threat: 5 malformed/<=0 lines skipped with warnings",
          buf.getvalue().count("skipped") == 5, f"got {buf.getvalue()!r}")

    # ---- builder: load_hosts parsing (db_hosts.txt) ---------------------------
    B.HOSTS_FILE = tmp / "missing.txt"
    check("load_hosts: missing file -> {}", B.load_hosts() == {})
    B.HOSTS_FILE = tmp / "db_hosts.txt"
    B.HOSTS_FILE.write_text(
        "# comment\n"
        "Owlbear 4\n"
        "beholder 6\n"
        "Djinni_PlanarAlly  2\n"      # trailing-space name round-trips
        "BadLine\n"
        "X abc\n"
        "Y 0\n"
        "Z 13\n", encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        got = B.load_hosts()
    check("load_hosts: parses valid rows, case-insensitive, space names",
          got == {"owlbear": 4, "beholder": 6, "djinni_planarally ": 2}, f"got {got}")
    check("load_hosts: 4 malformed/out-of-range lines skipped with warnings",
          buf.getvalue().count("skipped") == 4, f"got {buf.getvalue()!r}")
    check("host_extra: min_host emitted",
          B.host_extra("Owlbear", {"owlbear": 4}) == ", min_host = 4")
    check("host_extra: missing row -> '' (native gates apply)",
          B.host_extra("Harpy", {"owlbear": 4}) == "")
    check("unmatched_hosts: lists rows matching no DB creature",
          B.unmatched_hosts({"owlbear": 4, "nosuch": 3}, ["Owlbear", "Wolf"]) == ["nosuch"])

    # ---- builder: threat_extra emission fragments -----------------------------
    check("threat_extra: multiplier emitted (:g formatting)",
          B.threat_extra("Owlbear", {"owlbear": 2.5}) == ", threat = 2.5")
    check("threat_extra: lookup case-insensitive",
          B.threat_extra("owlbear", {"owlbear": 2.5}) == ", threat = 2.5")
    check("threat_extra: integral multiplier formats without decimal",
          B.threat_extra("Wolf", {"wolf": 2.0}) == ", threat = 2")
    check("threat_extra: fractional multiplier",
          B.threat_extra("Imp", {"imp": 0.5}) == ", threat = 0.5")
    check("threat_extra: missing row -> '' (fail-open)",
          B.threat_extra("Harpy", {"owlbear": 2.5}) == "")
    check("threat_extra: explicit 1.0 -> '' (no field)",
          B.threat_extra("Harpy", {"harpy": 1.0}) == "")

    # ---- builder: unmatched warning + main() wiring ---------------------------
    check("unmatched_threat: lists rows matching no DB creature",
          B.unmatched_threat({"owlbear": 2.5, "nosuch": 3.0}, ["Owlbear", "Wolf"]) == ["nosuch"])
    bsrc = (ROOT / "tools/build_creature_db.py").read_text(encoding="utf-8")
    check("builder main(): loads the threat table",
          "threat = load_threat()" in bsrc)
    check("builder main(): emission wired into entry lines",
          "extra += threat_extra(name, threat)" in bsrc)
    check("builder main(): unmatched-row warning wired",
          "unmatched = unmatched_threat(threat, rows)" in bsrc)
    check("builder: generated-file header documents threat",
          "threat = budget-cost multiplier from tools/db_threat.txt" in bsrc)

    # ---- summary ---------------------------------------------------------------
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("FAILED:", [f[0] for f in failed])
        sys.exit(1)


if __name__ == "__main__":
    main()
