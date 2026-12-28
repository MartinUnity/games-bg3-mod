#!/usr/bin/env python3
"""Convert the curation CSV (source of truth) into tools/db_threat.txt entries.

The owner curates ABSOLUTE budget cost in `eff_cost_adjusted`; production
computes eff = cost x threat, so the emitted multiplier is derived:

  multiplier = eff_cost_adjusted / cost   (when eff_cost_adjusted is present)
  multiplier = threat                     (else, when the threat column is set)
  omitted                                  (else — fail-open 1.0)

Rows marked in `add_to_db_blocklist.txt` are skipped (they belong to
tools/db_blocklist.txt and must not get threat rows). Names are emitted
exactly as in the CSV (trailing spaces matter — the builder matches template
names case-insensitively but exactly otherwise).

--check-gates additionally boots the REAL Common.lua + CreatureDB.lua via lupa
and reports rows whose CSV `first_host` differs from the production gate
result. The CSV column is owner intent; production gates today compute their
own first host and ignore the CSV (a min_host/max_host curation feature would
change that — design open, see docs/backlog.md).

--sync-blocklist rewrites the "Curation CSV" section of tools/db_blocklist.txt
so it mirrors the CSV's `add_to_db_blocklist.txt` column exactly (the CSV stays
the single source of truth for both threat values and blocklist membership;
entries blocklisted outside the CSV — earlier manual sections — are kept).

Usage:
  python3 tools/csv_to_threat.py [--csv PATH] [--write] [--check-gates]
                                 [--sync-blocklist]
Default (dry-run): prints a summary + writes build/db_threat.from-csv.txt.
--write: replaces the entry lines of tools/db_threat.txt (comment header kept).
--check-gates needs the lupa venv: /tmp/opencode/luachk/bin/python3 ...
"""
import argparse
import csv
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "curation" / "pool-evidence.csv"
DEFAULT_OUT = ROOT / "tools" / "db_threat.txt"
DRY_OUT = ROOT / "build" / "db_threat.from-csv.txt"


def fmt(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s else "0"


def convert(csv_path):
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    emitted, skipped_bl, skipped_empty, derived = [], 0, 0, []
    for r in rows:
        name = r["name"]
        if r.get("add_to_db_blocklist.txt", "").strip():
            skipped_bl += 1
            continue
        mult = None
        if r.get("eff_cost_adjusted", "").strip():
            cost = float(r["cost"])
            mult = float(r["eff_cost_adjusted"]) / cost
            derived.append((name, mult, "eff_cost_adjusted"))
        elif r.get("threat", "").strip():
            mult = float(r["threat"])
            derived.append((name, mult, "threat"))
        else:
            skipped_empty += 1
            continue
        emitted.append((name, mult))
    return rows, emitted, skipped_bl, skipped_empty, derived


def render_lines(emitted):
    return [f"{name} {fmt(mult)}" for name, mult in emitted]


def check_gates(csv_path, rows):
    """Compare CSV first_host intent against the REAL production gates."""
    argv_backup = sys.argv[:]
    sys.argv = [sys.argv[0]]          # sim_hp_gates reads argv[1] at import
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import sim_hp_gates as H
    finally:
        sys.argv = argv_backup
    H.boot()
    db_path = (ROOT / "mods/chaos-reinforcements/Mods/ChaosReinforcements/"
               "ScriptExtender/Lua/Server/CreatureDB.lua")
    fn = H.LOAD(open(db_path, encoding="utf-8").read(), "CreatureDB.lua")
    assert fn is not None
    fn()
    H.LUA.execute(r"""
function firstHostByName(typeName, name)
    for base = 1, 12 do
        local pool = gatedPool(typeName, base)
        if pool then
            for _, e in ipairs(pool) do
                if e.id:sub(1, #name) == name and e.id:sub(#name + 1, #name + 1) == "_" then
                    return base
                end
            end
        end
    end
    return nil
end
""")
    diffs = []
    for r in rows:
        if r.get("add_to_db_blocklist.txt", "").strip():
            continue
        real = H.LUA.eval(f"firstHostByName('{r['type']}', '{r['name'].replace(chr(39), chr(39)+chr(39))}')")
        real = int(real) if real else None
        try:
            intent = int(r["first_host"]) if r["first_host"].strip() else None
        except ValueError:
            intent = r["first_host"]
        if intent != real:
            diffs.append((r["name"], r["type"], intent, real))
    return diffs


BLOCKLIST = ROOT / "tools" / "db_blocklist.txt"
BL_SECTION = "# Curation CSV"


def sync_blocklist(csv_path):
    """Mirror the CSV blocklist column into the Curation CSV section of
    tools/db_blocklist.txt; all other sections (manual entries) are kept."""
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
    marked = [r["name"] for r in rows if r.get("add_to_db_blocklist.txt", "").strip()]
    text = BLOCKLIST.read_text(encoding="utf-8") if BLOCKLIST.exists() else ""
    head, sep, _ = text.partition(BL_SECTION)
    if not sep:
        head = text.rstrip("\n") + "\n\n"
    section = (BL_SECTION + " 2026-12-28 (owner row-by-row review; mirrors the\n"
               "# `add_to_db_blocklist.txt` column in curation/pool-evidence.csv —\n"
               "# edit the CSV and re-run --sync-blocklist, not this section):\n"
               + "\n".join(marked) + "\n")
    BLOCKLIST.write_text(head.rstrip("\n") + "\n\n" + section, encoding="utf-8")
    print(f"synced blocklist section: {len(marked)} entries from {csv_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(DEFAULT_CSV))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check-gates", action="store_true")
    ap.add_argument("--sync-blocklist", action="store_true")
    args = ap.parse_args()

    if args.sync_blocklist:
        sync_blocklist(args.csv)

    rows, emitted, skipped_bl, skipped_empty, derived = convert(args.csv)
    lines = render_lines(emitted)
    print(f"rows={len(rows)} emitted={len(emitted)} skipped_blocklisted={skipped_bl} "
          f"skipped_no_value={skipped_empty}")
    if derived:
        vals = [m for _, m, _ in derived]
        print(f"multiplier range: {min(vals):.3f} .. {max(vals):.3f}")
        print("top 10 derived:")
        for name, mult, src in sorted(derived, key=lambda x: -x[1])[:10]:
            print(f"  {name:<34} {fmt(mult):>6}  (from {src})")

    DRY_OUT.parent.mkdir(parents=True, exist_ok=True)
    DRY_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"dry-run output: {DRY_OUT}")

    if args.check_gates:
        diffs = check_gates(args.csv, rows)
        print(f"\nfirst_host intent vs production gates: {len(diffs)} rows differ")
        for name, t, intent, real in diffs:
            print(f"  {name:<34} ({t}) csv={intent} gates={real}")

    if args.write:
        existing = DEFAULT_OUT.read_text(encoding="utf-8") if DEFAULT_OUT.exists() else ""
        header = []
        for line in existing.splitlines():
            if line.startswith("#") or not line.strip():
                header.append(line)
            else:
                break
        while header and not header[-1].strip():
            header.pop()
        header.append("# Entries below generated by tools/csv_to_threat.py from")
        header.append(f"# {os.path.relpath(args.csv, ROOT)} — edit the CSV, not this file.")
        DEFAULT_OUT.write_text("\n".join(header) + "\n" + "\n".join(lines) + "\n",
                               encoding="utf-8")
        print(f"wrote {DEFAULT_OUT} ({len(lines)} entries)")
        print("next: python3 tools/build_creature_db.py  (owner-triggered regeneration)")


if __name__ == "__main__":
    main()
