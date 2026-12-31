#!/usr/bin/env python3
"""Convert the curation CSV (source of truth) into tools/db_threat.txt + tools/db_hosts.txt.

The owner curates ABSOLUTE budget cost in `eff_cost_adjusted`; production
computes eff = cost x threat, so the emitted multiplier is derived:

  multiplier = eff_cost_adjusted / cost   (when eff_cost_adjusted is present)
  multiplier = threat                     (else, when the threat column is set)
  omitted                                  (else — fail-open 1.0)

First-host curation: the CSV `first_host` column is owner INTENT. Where it
differs from the NATIVE production gates (computed by booting the real
Common.lua + current CreatureDB.lua via lupa, with min_host stripped so
re-runs are idempotent), a `min_host` row is emitted into tools/db_hosts.txt.
Common.lua passesGate then replaces the stat GATES table + heavy-type floor
for that entry (both directions); the tagged-level rules (v4.1 no-lvl>=5
before host 5) and the post-spawn backstops stay absolute. Rows whose intent
matches the native gates get NO row (they keep following the live gates).

Stat-scaling curation: the CSV `scale_prio` column is an optional OWNER OVERRIDE
for non-humanoid stat-scaling priority — "str>con>dex" style, 2 or 3 ability
tokens (str dex con int wis cha) separated by ">" meaning primary>secondary>
tertiary stat for level-scaling point distribution. Empty/missing = auto-derive
(no override, no row). Valid rows are emitted into tools/db_scale_prio.txt as
"<TemplateName> <prio>" (same last-space name rules as db_hosts.txt); the
builder turns them into sp/ss/st fields on the matched CreatureDB.lua entries.
Invalid values warn + skip the row. Pure CSV parsing — no lupa needed.

Rows marked in `add_to_db_blocklist.txt` are skipped (they belong to
tools/db_blocklist.txt and must not get threat/host/scale-prio rows). Names are
emitted exactly as in the CSV (trailing spaces matter — the builder splits name
from value on the LAST space, so trailing-space names round-trip).

--check-gates boots the same real gates and reports rows whose CSV `first_host`
intent differs from CURRENT production (i.e. after overrides are applied —
remaining diffs are intents the hard rules still refuse, e.g. tagged lvl>=5
entries curated below host 5).

--sync-blocklist rewrites the "Curation CSV" section of tools/db_blocklist.txt
so it mirrors the CSV's `add_to_db_blocklist.txt` column exactly (the CSV stays
the single source of truth for both threat values and blocklist membership;
entries blocklisted outside the CSV — earlier manual sections — are kept).

Usage:
  python3 tools/csv_to_threat.py [--csv PATH] [--write] [--check-gates]
                                 [--sync-blocklist]
Default (dry-run): prints a summary + writes build/db_threat.from-csv.txt,
build/db_hosts.from-csv.txt and build/db_scale_prio.from-csv.txt.
--write: replaces the entry lines of tools/db_threat.txt, tools/db_hosts.txt
AND tools/db_scale_prio.txt (comment headers kept, idempotent re-runs). REQUIRES the lupa venv (native-gate computation):
  /tmp/opencode/luachk/bin/python3 tools/csv_to_threat.py --sync-blocklist --write
--check-gates needs the lupa venv too.
"""
import argparse
import csv
import os
import pathlib
import re
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_CSV = ROOT / "curation" / "pool-evidence.csv"
DEFAULT_OUT = ROOT / "tools" / "db_threat.txt"
HOSTS_OUT = ROOT / "tools" / "db_hosts.txt"
SCALE_PRIO_OUT = ROOT / "tools" / "db_scale_prio.txt"
DRY_OUT = ROOT / "build" / "db_threat.from-csv.txt"
DRY_HOSTS_OUT = ROOT / "build" / "db_hosts.from-csv.txt"
DRY_SCALE_PRIO_OUT = ROOT / "build" / "db_scale_prio.from-csv.txt"
DB_PATH = (ROOT / "mods/chaos-reinforcements/Mods/ChaosReinforcements/"
           "ScriptExtender/Lua/Server/CreatureDB.lua")
HEAVY_TYPES = {"Dragon", "Giant", "Celestial"}   # mirrors Common.lua

LUA_HELPERS = r"""
-- exact pre-GUID name match (case-insensitive), mirroring the builder:
-- the id is '<name>_<guid>' and the guid is 36 hex/dash chars with no underscore
function _preGuid(id)
    return id:match("^(.*)_[0-9a-fA-F%-]+$")
end

function _firstHostForName(name, stripMh)
    local want = name:lower()
    local best = nil
    for t, pool in pairs(CHAOS_DB) do
        for _, e in ipairs(pool) do
            local pre = _preGuid(e.id)
            if pre and pre:lower() == want then
                local mh = e.min_host
                if stripMh then e.min_host = nil end   -- NATIVE gates (idempotent re-runs)
                for base = 1, 12 do
                    if passesGate(e, base, t) then
                        if not best or base < best then best = base end
                        break
                    end
                end
                if stripMh then e.min_host = mh end
            end
        end
    end
    return best
end

function nativeFirstHost(name) return _firstHostForName(name, true) end
function prodFirstHost(name)   return _firstHostForName(name, false) end
"""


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


def boot_gates():
    """Boot the REAL Common.lua + current CreatureDB.lua via lupa; return globals
    with nativeFirstHost / prodFirstHost installed. Raises ImportError without lupa."""
    argv_backup = sys.argv[:]
    sys.argv = [sys.argv[0]]          # sim_hp_gates reads argv[1] at import
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import sim_hp_gates as H
    finally:
        sys.argv = argv_backup
    H.boot()
    fn = H.LOAD(open(DB_PATH, encoding="utf-8").read(), "CreatureDB.lua")
    assert fn is not None, "CreatureDB.lua does not parse"
    fn()
    H.LUA.execute(LUA_HELPERS)
    return H.LUA.globals()


def db_info():
    """pre-GUID name (lower) -> [(type, lvl_or_None, ea)] from the current
    CreatureDB.lua text (for warning classification only — gates stay in Lua)."""
    info = defaultdict(list)
    cur_type = None
    for line in open(DB_PATH, encoding="utf-8"):
        m = re.match(r"^  (\w+) = \{$", line)
        if m:
            cur_type = m.group(1)
            continue
        m = re.search(r'\{ id = "([^"]+)"(.*)\},\s*$', line)
        if m and cur_type:
            eid, body = m.group(1), m.group(2)
            pre, _, tail = eid.rpartition("_")
            if not re.fullmatch(r"[0-9a-fA-F-]{36}", tail):
                pre = eid
            lvl = re.search(r"\blvl = (\d+)", body)
            info[pre.lower()].append((cur_type,
                                      int(lvl.group(1)) if lvl else None,
                                      "ea = true" in body))
    return info


def intent_of(r):
    """CSV first_host as int, or None (blank / non-integer)."""
    raw = (r.get("first_host") or "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def compute_hosts(rows, g, info):
    """Emit min_host rows where CSV intent differs from the NATIVE gates.
    Returns (host_rows, warnings, notes)."""
    host_rows, warnings, notes = [], [], []
    for r in rows:
        if r.get("add_to_db_blocklist.txt", "").strip():
            continue
        intent = intent_of(r)
        if intent is None:
            continue
        name = r["name"]
        native = g.nativeFirstHost(name)
        native = int(native) if native else None
        entries = info.get(name.lower(), [])
        if native is None and not entries:
            warnings.append(f"{name}: intent {intent} but matches no DB entry - NO effect")
            continue
        if native is not None and intent == native:
            continue                      # gates already honor the intent - no row
        host_rows.append((name, intent, native))
        direction = "earlier" if (native is None or intent < native) else "delay"
        tagged5 = [lvl for _, lvl, _ in entries if lvl and lvl >= 5]
        ineffective = bool(tagged5) and intent < 5
        if ineffective:
            warnings.append(
                f"{name}: intent {intent} (native {native}) but tagged lvl>={max(tagged5)} - "
                f"the v4.1 gate keeps it at host >=5; override INEFFECTIVE below host 5")
        elif entries and all(lvl is None for _, lvl, _ in entries) and intent < 5:
            notes.append(
                f"{name}: intent {intent} (native {native}, {direction}) - UNTAGGED: real "
                f"level is enforced only by the post-spawn backstop; watch the spawn log")
        if not ineffective and any(ea for _, _, ea in entries) and intent < 5:
            notes.append(f"{name}: ExtraAttack below host 5 (stat ea ban replaced by intent)")
        if not ineffective and any(t in HEAVY_TYPES for t, _, _ in entries) and intent < 5:
            notes.append(f"{name}: heavy-type floor bypassed by the override (intended)")
    return host_rows, warnings, notes


SCALE_TOKENS = ("str", "dex", "con", "int", "wis", "cha")


def parse_scale_prio(raw):
    """'a>b>c' -> tuple of lowercased valid tokens. Raises ValueError when the
    value has a bad format (not 2 or 3 '>'-separated tokens) or an invalid
    token. Caller warns + skips the row."""
    parts = tuple(p.strip().lower() for p in raw.split(">"))
    if len(parts) not in (2, 3):
        raise ValueError(f"expected 2 or 3 '>'-separated tokens, got {len(parts)}")
    bad = [p for p in parts if p not in SCALE_TOKENS]
    if bad:
        raise ValueError(f"invalid token(s) {bad} - valid tokens: "
                         f"{' '.join(SCALE_TOKENS)}")
    return parts


def compute_scale_prio(rows):
    """Emit scale-priority override rows from the CSV `scale_prio` column.
    Pure CSV parsing (no gates/lupa). Empty/missing value = auto-derive, no
    row. Blocklisted rows are skipped (same rule as threat/host rows).
    Returns (scale_rows, warnings); scale_rows = [(name, tokens_tuple)]."""
    out, warnings = [], []
    for r in rows:
        if r.get("add_to_db_blocklist.txt", "").strip():
            continue
        raw = (r.get("scale_prio") or "").strip()
        if not raw:
            continue                      # auto-derive: no override row
        try:
            tokens = parse_scale_prio(raw)
        except ValueError as e:
            warnings.append(f"{r['name']}: bad scale_prio {raw!r} - {e} "
                            f"(row skipped)")
            continue
        out.append((r["name"], tokens))
    return out, warnings


def check_gates(rows, g):
    """Compare CSV first_host intent against CURRENT production gates (exact
    pre-GUID name matching; overrides already applied count as honored)."""
    diffs = []
    for r in rows:
        if r.get("add_to_db_blocklist.txt", "").strip():
            continue
        intent = intent_of(r)
        if intent is None:
            continue
        real = g.prodFirstHost(r["name"])
        real = int(real) if real else None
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


def write_generated(path, lines, csv_path, label):
    """Replace the entry lines of a hand-maintained file, keeping its comment
    header, and mark the generated section. Idempotent: a previously written
    marker pair is dropped before the new one is appended (otherwise markers
    would accumulate on every re-run)."""
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    header = []
    for line in existing.splitlines():
        if line.startswith("#") or not line.strip():
            header.append(line)
        else:
            break
    while header and not header[-1].strip():
        header.pop()
    # drop the marker pair this function wrote on a previous run (the second
    # line carries the --csv relpath, so match on the fixed first line only)
    for i, line in enumerate(header):
        if line.strip() == "# Entries below generated by tools/csv_to_threat.py from":
            del header[i:i + 2]
            break
    header.append(f"# Entries below generated by tools/csv_to_threat.py from")
    header.append(f"# {os.path.relpath(csv_path, ROOT)} — edit the CSV, not this file.")
    path.write_text("\n".join(header) + "\n" + "\n".join(lines) + "\n",
                    encoding="utf-8")
    print(f"wrote {path} ({len(lines)} {label})")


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

    # ---- stat-scaling priority overrides (pure CSV parsing, no lupa) -----------
    scale_rows, scale_warnings = compute_scale_prio(rows)
    scale_lines = [f"{name} {'>'.join(tokens)}" for name, tokens in scale_rows]
    print(f"\nscale-priority overrides: {len(scale_rows)} rows "
          f"(CSV scale_prio non-empty and valid)")
    for name, tokens in scale_rows:
        print(f"  {name:<34} {'>'.join(tokens)}")
    for w in scale_warnings:
        print(f"  WARNING: {w}")

    # ---- first-host overrides (needs the real gates via lupa) -------------------
    g = None
    try:
        g = boot_gates()
    except ImportError as e:
        if args.write or args.check_gates:
            print(f"ERROR: {e}\n--write/--check-gates need the lupa venv: "
                  f"/tmp/opencode/luachk/bin/python3 tools/csv_to_threat.py ...",
                  file=sys.stderr)
            sys.exit(2)
        print("WARNING: lupa unavailable - first-host overrides NOT computed "
              "(dry-run threat output only)")
    host_lines = []
    if g is not None:
        info = db_info()
        host_rows, warnings, notes = compute_hosts(rows, g, info)
        host_lines = [f"{name} {intent}" for name, intent, _ in host_rows]
        print(f"\nfirst-host overrides: {len(host_rows)} rows "
              f"(CSV intent differs from native gates)")
        for name, intent, native in host_rows:
            print(f"  {name:<34} native={native} -> intent={intent}")
        for w in warnings:
            print(f"  WARNING: {w}")
        for n in notes:
            print(f"  note: {n}")

    DRY_OUT.parent.mkdir(parents=True, exist_ok=True)
    DRY_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"dry-run output: {DRY_OUT}")
    DRY_SCALE_PRIO_OUT.write_text("\n".join(scale_lines) + "\n", encoding="utf-8")
    print(f"dry-run output: {DRY_SCALE_PRIO_OUT}")
    if g is not None:
        DRY_HOSTS_OUT.write_text("\n".join(host_lines) + "\n", encoding="utf-8")
        print(f"dry-run output: {DRY_HOSTS_OUT}")

    if args.check_gates:
        diffs = check_gates(rows, g)
        print(f"\nfirst_host intent vs CURRENT production gates: {len(diffs)} rows differ")
        for name, t, intent, real in diffs:
            print(f"  {name:<34} ({t}) csv={intent} gates={real}")

    if args.write:
        write_generated(DEFAULT_OUT, lines, args.csv, "entries")
        write_generated(HOSTS_OUT, host_lines, args.csv, "host overrides")
        write_generated(SCALE_PRIO_OUT, scale_lines, args.csv,
                        "scale-priority overrides")
        print("next: python3 tools/build_creature_db.py  (owner-triggered regeneration)")


if __name__ == "__main__":
    main()
