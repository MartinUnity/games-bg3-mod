#!/usr/bin/env python3
"""Non-humanoid pool evidence dump for db_threat.txt curation (P1 #3 step 3,
owner 2026-12-28: "the only way to truly balance the encounters").

Reads the REAL CreatureDB.lua (528 entries after the layer fix) and drives the
REAL Common.lua gates through lupa, so "first host level" is computed by
production code (gatedPool/passesGate incl. the heavy-type rule), not a mirror
that can drift. Complements tools/mob_hp_ranges.py (HP stacks) — this dump is
about THREAT evidence: cost already prices HP (hp/10); the multiplier must
price damage/abilities, whose proxies are EA (ExtraAttack), str/dex, unarmed
innate attacks, prof groups (casters = the hidden damage multiplier) and imm.

Outputs (build/, gitignored):
  pool-evidence.csv — one row per non-humanoid entry, sortable/filterable,
                      with a blank `threat` column as the curation input
  pool-evidence.md  — human report: summary matrices, pool-size matrix
                      (type x host level), outlier callouts, native-lvl>=5
                      power-spike table (the harpy-vs-owlbear comparisons),
                      full per-type tables, curation workflow

Run from the repo root:  /tmp/opencode/luachk/bin/python3 tools/pool_evidence.py
"""
import csv
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_hp_gates as H   # stubbed Ext/Osi world + LuaRuntime + boot() (real Common.lua)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "mods/chaos-reinforcements/Mods/ChaosReinforcements/"
                        "ScriptExtender/Lua/Server/CreatureDB.lua")
OUT_CSV = os.path.join(ROOT, "build/pool-evidence.csv")
OUT_MD = os.path.join(ROOT, "build/pool-evidence.md")

DEFAULT_TYPES = {"Beast", "Monstrosity", "Humanoid", "Undead", "Fiend"}
HEAVY_TYPES = {"Dragon", "Giant", "Celestial"}
MAX_HOST = 12

HELPERS = r"""
function firstHostFor(typeName, id)
    for base = 1, 12 do
        local pool = gatedPool(typeName, base)
        if pool then
            for _, e in ipairs(pool) do
                if e.id == id then return base end
            end
        end
    end
    return nil
end
function poolSize(typeName, base)
    local p = gatedPool(typeName, base)
    return p and #p or 0
end
"""


def lua(expr):
    return H.LUA.eval(expr)


def main():
    H.boot()
    fn = H.LOAD(open(DB, encoding="utf-8").read(), "CreatureDB.lua")
    assert fn is not None, "CreatureDB.lua does not parse"
    fn()
    H.LUA.execute(HELPERS)
    g = H.LUA.globals()
    db = g.CHAOS_DB

    rows = []
    matrix = defaultdict(dict)          # type -> base -> pool size
    types = sorted(db.keys())
    for t in types:
        for base in range(1, MAX_HOST + 1):
            matrix[t][base] = int(lua(f"poolSize('{t}', {base})"))
        for e in db[t].values():
            f = {k: e[k] for k in ("hp", "cost", "lvl", "ac", "str", "dex", "con",
                                   "wis", "cha", "imm", "prof", "nm") if e[k] is not None}
            eid = e["id"]
            name = eid[: -37] if len(eid) > 37 else eid
            first_host = lua(f"firstHostFor('{t}', '{eid}')")
            rows.append({
                "name": name, "id": eid, "type": t,
                "route": "default" if t in DEFAULT_TYPES else "theme",
                "heavy": "yes" if t in HEAVY_TYPES else "",
                "first_host": int(first_host) if first_host else "",
                "native_lvl": int(f["lvl"]) if "lvl" in f else 1,
                "hp": int(f["hp"]), "cost": int(f["cost"]),
                "ac": f.get("ac", ""), "str": f.get("str", ""), "dex": f.get("dex", ""),
                "con": f.get("con", ""), "wis": f.get("wis", ""), "cha": f.get("cha", ""),
                "ea": bool(e["ea"]), "imm": int(f["imm"]) if "imm" in f else 0,
                "unarmed": bool(e["unarmed"]), "pr": bool(e["pr"]),
                "caster": bool(f.get("prof")) and f.get("prof") != "None",
                "prof": f.get("prof", ""), "nm": f.get("nm", ""),
            })

    nonhum = [r for r in rows if r["type"] != "Humanoid"]
    hum = [r for r in rows if r["type"] == "Humanoid"]
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)

    # ---- CSV (curation input: fill the blank `threat` column) ------------------
    cols = ["name", "type", "route", "heavy", "first_host", "native_lvl", "hp", "cost",
            "ac", "str", "dex", "con", "wis", "cha", "ea", "imm", "unarmed", "caster",
            "pr", "prof", "nm", "threat", "notes"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in sorted(nonhum, key=lambda r: (r["type"], r["first_host"] or 99,
                                               -r["cost"], r["name"])):
            out = {k: r[k] for k in cols if k in r}
            out["ea"] = "EA" if r["ea"] else ""
            out["unarmed"] = "una" if r["unarmed"] else ""
            out["caster"] = "CAS" if r["caster"] else ""
            out["pr"] = "pr" if r["pr"] else ""
            out["threat"] = ""
            out["notes"] = ""
            w.writerow(out)

    # ---- markdown report ---------------------------------------------------------
    L = []
    A = L.append
    A("# Non-humanoid pool evidence — 2026-12-28\n")
    A(f"Source: CreatureDB.lua at **{len(rows)} entries** (post layer-fix regeneration), "
      f"gates driven by the REAL Common.lua via lupa. **{len(nonhum)} non-humanoid** entries "
      f"({len(hum)} Humanoid excluded — CHAOST teams use the separate TEAM_COST formula, "
      "humanoids stay threat 1.0).\n")
    A("## How to read\n")
    A("- **cost = hp/10** — HP is already priced. The threat multiplier must price "
      "**damage/abilities**, whose proxies are: **EA** (ExtraAttack = double damage), "
      "**str/dex** (unarmed/weapon damage), **una** (innate attack), **CAS** (proficiency "
      "group = caster, the hidden damage multiplier), **imm** (damage immunities).")
    A("- **first host** = first party-host level where the entry passes the REAL gates "
      "(gatedPool: native-lvl rules, GATES stat ceilings, untagged lvl-3 ceiling pre-5, "
      "heavy types host 5+). Blank = never passes at host 1-12.")
    A("- **route**: `default` = in the DEFAULT_TYPES rotation (waves + wild); `theme` = "
      "only reachable via region-theme pools (Underdark/SharTemple/goblin terms).")
    A("- **native lvl** = the `lvl` tag (builder-computed native level; untagged = 1).\n")
    A("## Summary\n")
    cnt = Counter(r["type"] for r in nonhum)
    A("| type | entries | route | " + " ".join(f"h{b}" for b in (1, 3, 5, 8, 12)) + " |")
    A("|---|---|---|" + "---|" * 5)
    for t in sorted(cnt):
        route = "default" if t in DEFAULT_TYPES else "theme"
        A(f"| {t} | {cnt[t]} | {route} | " +
          " ".join(str(matrix[t][b]) for b in (1, 3, 5, 8, 12)) + " |")
    A("\nColumns h1/h3/h5/h8/h12 = pool size at that host level (real gatedPool counts, "
      "all types incl. Humanoid for context in the matrix only).\n")
    fh = Counter(r["first_host"] for r in nonhum)
    A("First-host distribution (non-humanoid): " +
      ", ".join(f"h{k}: {v}" for k, v in sorted(fh.items(), key=lambda kv: (kv[0] == "", kv[0]))) +
      "\n")
    A(f"Flags: EA={sum(r['ea'] for r in nonhum)}, casters={sum(r['caster'] for r in nonhum)}, "
      f"unarmed={sum(r['unarmed'] for r in nonhum)}, "
      f"imm>=2={sum(1 for r in nonhum if r['imm'] >= 2)}, "
      f"never-gated-in={sum(1 for r in nonhum if r['first_host'] == '')}.\n")

    A("## Outliers — top cost per first-host band (the 'what can actually show up' list)\n")
    bands = defaultdict(list)
    for r in nonhum:
        bands[r["first_host"]].append(r)
    for band in sorted(bands, key=lambda b: (b == "", b)):
        top = sorted(bands[band], key=lambda r: -r["cost"])[:5]
        A(f"- **host {band or 'never'}** (n={len(bands[band])}): " +
          "; ".join(f"{r['name']} ({r['type']}, cost {r['cost']}, hp {r['hp']}"
                    f"{', EA' if r['ea'] else ''}{', CAS' if r['caster'] else ''}"
                    f"{', imm' + str(r['imm']) if r['imm'] else ''})" for r in top))
    A("")

    A("## Native lvl >= 5 — the power-spike band (harpy-vs-owlbear comparisons)\n")
    spike = sorted((r for r in nonhum if r["native_lvl"] >= 5),
                   key=lambda r: (r["native_lvl"], -r["cost"]))
    A("| name | type | native lvl | first host | hp | cost | EA | CAS | str/dex | imm |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for r in spike:
        A(f"| {r['name']} | {r['type']} | {r['native_lvl']} | {r['first_host']} | "
          f"{r['hp']} | {r['cost']} | {'EA' if r['ea'] else ''} | "
          f"{'CAS' if r['caster'] else ''} | {r['str']}/{r['dex']} | {r['imm'] or ''} |")
    A("")

    A("## Full dump by type\n")
    for t in sorted(cnt):
        A(f"### {t} ({cnt[t]})\n")
        A("| name | first host | native lvl | hp | cost | ac | str | dex | EA | CAS | una | imm | nm |")
        A("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in sorted((r for r in nonhum if r["type"] == t),
                        key=lambda r: (r["first_host"] or 99, -r["cost"])):
            A(f"| {r['name']} | {r['first_host']} | {r['native_lvl']} | {r['hp']} | "
              f"{r['cost']} | {r['ac']} | {r['str']} | {r['dex']} | "
              f"{'EA' if r['ea'] else ''} | {'CAS' if r['caster'] else ''} | "
              f"{'una' if r['unarmed'] else ''} | {r['imm'] or ''} | {r['nm']} |")
        A("")

    A("## Curation workflow\n")
    A("1. Open `build/pool-evidence.csv` in a spreadsheet; sort/filter by type, first host, "
      "cost, flags. Fill the blank **threat** column (default 1.0 = leave blank; >1 = costs "
      "more budget per unit; <1 = cheaper). Price DAMAGE, not HP.")
    A("2. Send the filled column back (or edit `tools/db_threat.txt` directly: "
      "`<TemplateName> <multiplier>` per line, case-insensitive, `#` comments).")
    A("3. `python3 tools/build_creature_db.py` regenerates CreatureDB.lua (emits "
      "`threat = X`, warns on unmatched names), then rebuild the pak "
      "(`tools/pack_mod.sh mods/chaos-reinforcements --variant core --out build/paks`).")
    A("4. `tools/sim_threat.py` + `tools/sim_wild_budget.py` cover the spending math; "
      "in-game playtest for feel.\n")
    A("Fail-open reminder: any monster without a row stays 1.0 at EVERY band — a missing "
      "row is neutral, never cheap. Band overlays (<lvl5/<lvl8) stay budget-side and "
      "apply on top of threat for both waves and wild.")
    open(OUT_MD, "w", encoding="utf-8").write("\n".join(L) + "\n")

    print(f"rows: {len(rows)} total, {len(nonhum)} non-humanoid, {len(hum)} humanoid")
    print(f"wrote {OUT_CSV}")
    print(f"wrote {OUT_MD}")


if __name__ == "__main__":
    main()
