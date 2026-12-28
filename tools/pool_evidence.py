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

--draft also fills the CSV `threat` column with a FIRST-PASS proxy model
(quarter-step values, factor breakdown in `notes`, eff_cost + budget-reach
warning). The model prices only what cost (hp/10) does NOT: damage (str/dex
modifier, EA, caster DC), survivability (ac, immunities) and a native-level
ability proxy. It is a draft for owner review, not a balance verdict —
multiattack/legendary actions/spell lists/equipment are NOT in the DB.

Run from the repo root:  /tmp/opencode/luachk/bin/python3 tools/pool_evidence.py [--draft]
"""
import csv
import os
import sys
from collections import Counter, defaultdict

DRAFT = "--draft" in sys.argv
sys.argv = [sys.argv[0]]   # sim_hp_gates reads argv[1] as a Lua path at import time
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


def draft_threat(r, budget_at_first_host):
    """First-pass threat multiplier + factor breakdown note.

    threat = damage x survivability x ability, rounded to 0.25, clamped
    [0.75, 4.0]. Only what cost (hp/10) does not already price is modeled.
    """
    try:
        best = max(int(r["str"]) if r["str"] != "" else 10,
                   int(r["dex"]) if r["dex"] != "" else 10)
    except (TypeError, ValueError):
        best = 10
    mod = max(0, (best - 10) // 2)
    dmg = 1.0 + 0.15 * mod
    dnote = f"dmg {dmg:.2f} (best stat {best})"
    if r["ea"]:
        dmg *= 1.8
        dnote += " x1.8 EA"
    if r["unarmed"]:
        dmg *= 1.1
        dnote += " x1.1 una"
    if r["caster"]:
        dc = 1.5
        try:
            wc = max(int(r["wis"]) if r["wis"] != "" else 10,
                     int(r["cha"]) if r["cha"] != "" else 10)
        except (TypeError, ValueError):
            wc = 10
        if wc >= 16:
            dc += 0.25
        if wc >= 18:
            dc += 0.25
        if dc > dmg:
            dmg = dc
            dnote = f"dmg {dmg:.2f} (caster DC wis/cha {wc})"
        else:
            dnote += f" (caster DC {dc:.2f} lower)"
    extra = ""
    if not r["ea"] and not r["unarmed"] and not r["caster"]:
        extra = " | no attack flags in DB - verify damage in-game"

    ac = r["ac"]
    try:
        acf = min(1.5, max(0.85, 1.0 + 0.05 * (int(ac) - 12))) if ac != "" else 1.0
    except (TypeError, ValueError):
        acf = 1.0
    imf = 1.0 + 0.15 * r["imm"]
    surv = acf * imf
    snote = f"surv {surv:.2f} (ac {ac or '?'} x{acf:.2f}, imm {r['imm']} x{imf:.2f})"

    lvl = r["native_lvl"]
    abil = 1.0 if lvl <= 2 else 1.1 if lvl <= 4 else 1.25 if lvl <= 6 else 1.4 if lvl <= 8 else 1.6
    anote = f"abil {abil:.2f} (native lvl {lvl})"

    raw = dmg * surv * abil
    threat = min(4.0, max(0.75, round(raw * 4) / 4))
    note = f"{dnote} | {snote} | {anote} | raw {raw:.2f} -> {threat:.2f}" + extra
    eff = r["cost"] * threat
    if r["first_host"] != "" and budget_at_first_host and eff > budget_at_first_host:
        note += (f" | REACH: eff cost {eff:.1f} > MAX-roll wave budget "
                 f"{budget_at_first_host} at host {r['first_host']} - cannot spawn there at all; "
                 f"practical first host is higher")
    if r["name"] == "ZOM_OGRE_F":
        note += " | blocklist candidate (Flesh Golem stats duplicate)"
    if r["name"].endswith(" "):
        note += " | template name has trailing space - key must match exactly"
    return threat, note, eff


def main():
    draft = DRAFT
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
                "passives": e["passives"] or "",
            })

    nonhum = [r for r in rows if r["type"] != "Humanoid"]
    hum = [r for r in rows if r["type"] == "Humanoid"]
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)

    budget_cache = {}
    def budget_at(base, roll):
        """Wave budget at a host level: real waveBudgetFor x band, 4-person
        same-level party. roll 4 = the MAX of the 2-4 wave roll (used for the
        REACH flag: above this, an entry cannot spawn at that host at all)."""
        key = (base, roll)
        if key not in budget_cache:
            budget_cache[key] = int(lua(
                f"math.floor(waveBudgetFor(4*{base}, {roll}, 1.0) * levelBudgetFactor({base}))"))
        return budget_cache[key]

    if draft:
        for r in nonhum:
            b = budget_at(r["first_host"], 4) if r["first_host"] != "" else None
            r["threat"], r["notes"], r["eff_cost"] = draft_threat(r, b)

    # ---- CSV (curation input: fill the blank `threat` column) ------------------
    cols = ["name", "type", "route", "heavy", "first_host", "native_lvl", "hp", "cost",
            "ac", "str", "dex", "con", "wis", "cha", "ea", "imm", "unarmed", "caster",
            "pr", "prof", "nm", "passives", "threat", "eff_cost", "notes"]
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
            out["threat"] = r.get("threat", "")
            out["eff_cost"] = f"{r['eff_cost']:.2f}" if "eff_cost" in r else ""
            out["notes"] = r.get("notes", "")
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

    if draft:
        A("## First-pass draft model (--draft)\n")
        A("threat = damage x survivability x ability, rounded to 0.25, clamped "
          "[0.75, 4.0]. **damage**: 1.0 + 0.15 x ability modifier of the best "
          "str/dex (x1.8 EA, x1.1 unarmed; casters use max(melee, 1.5 + 0.25 per "
          "wis/cha tier >=16/>=18)). **survivability**: ac factor 1.0 + 0.05 x "
          "(ac-12) clamped [0.85, 1.5], x (1.0 + 0.15 x imm). **ability**: native "
          "lvl proxy 1.0 (<=2) / 1.1 (3-4) / 1.25 (5-6) / 1.4 (7-8) / 1.6 (9+). "
          "Every row's `notes` column carries the full factor breakdown; "
          "`eff_cost` = cost x threat; REACH flags rows whose eff_cost exceeds the "
          "MAX-roll (4) wave budget at their first host level (4-person party, "
          "real waveBudgetFor x levelBudgetFactor) — those cannot spawn at that "
          "host level at all, so their practical first host is higher.\n")
        A("**Caveats:** multiattack, legendary actions, spell lists and equipment "
          "are NOT in the DB — the native-lvl and flag proxies only approximate "
          "them. Rows flagged 'no attack flags in DB' need in-game verification. "
          "This is a draft for owner review, not a balance verdict.\n")
        top = sorted(nonhum, key=lambda r: -r.get("threat", 0))[:10]
        A("Highest draft threats: " + "; ".join(
            f"{r['name']} {r['threat']:.2f} (eff {r['eff_cost']:.1f})" for r in top) + "\n")
        low = sorted(nonhum, key=lambda r: r.get("threat", 0))[:5]
        A("Lowest draft threats: " + "; ".join(
            f"{r['name']} {r['threat']:.2f}" for r in low) + "\n")
        reach = [r for r in nonhum if "REACH:" in r.get("notes", "")]
        A(f"REACH-flagged rows (eff cost beyond typical budget at first host): "
          f"{len(reach)} — " + "; ".join(f"{r['name']} {r['threat']:.2f}" for r in reach[:12]) +
          (" ..." if len(reach) > 12 else "") + "\n")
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
