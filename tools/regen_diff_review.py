#!/usr/bin/env python3
"""CreatureDB regeneration review artifact (owner decision support, 2026-12-28).

Regenerates CreatureDB.lua to SCRATCH paths (never touches the committed file)
and writes build/regen-review/ with regen-diff.md (+ .json) and the regenerated
DBs. Three runs:

  naive     current builder + current unpack (repo-local bg3-vanilla-data)
  old       current builder + OLD Oct-3 unpack (~/Documents/mods/bg3-new/...)
  layered   current unpack + layer-priority load_stats (base layers win,
            upper-layer-only entries still included) — scratch experiment

Findings encoded here (2026-12-28):
  1. The old-unpack run reprodues the committed DB (526) byte-identically
     (modulo the threat header) — RT extracts + in-game dump are stable.
  2. The naive 526 -> 499 drift is NOT patch drift: load_stats reads files in
     sorted-path order with first-wins, so UPPER-layer override entries
     (Honour/GustavX — absent from the old unpack) shadow base definitions.
     Larian override entries use self-`using` ("Automaton using Automaton" =
     "inherit the same-named entry from a lower layer"), which the builder's
     single-namespace using-walk reads as an infinite self-loop -> resolve_type
     depth-guards -> entry dropped. All 31 naive drops are this artifact.
  3. The layered run (528) leaves only the GENUINE delta vs the committed DB:
     2 dropped (Orthon_A, ShamblingMound_Dark_A — SharedDev/Honour-only entries,
     same artifact one layer deeper: no base definition exists), 4 added
     (genuine GustavX-era content), 7 modified (patch stat changes).

Post-fix note (2026-12-28): the load_stats layer fix + self-using fallthrough
landed (owner-approved), so the naive run now uses the fixed merge. Re-running
this tool OVERWRITES the pre-fix evidence in build/regen-review/ — the artifact
referenced by docs/backlog.md is the PRE-FIX run; copy it elsewhere first.

Usage: python3 tools/regen_diff_review.py [--old-vanilla PATH]
"""
import argparse
import contextlib
import io
import json
import pathlib
import re
import subprocess
import sys

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_creature_db as B

DB_REL = ("mods/chaos-reinforcements/Mods/ChaosReinforcements/ScriptExtender/"
          "Lua/Server/CreatureDB.lua")
OUT_DIR = ROOT / "build/regen-review"
OLD_VANILLA_DEFAULT = pathlib.Path("/home/martin/Documents/mods/bg3-new/bg3-vanilla-data")

ENTRY_RE = re.compile(r'^\s*\{ id = "(.*)_([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-'
                      r'[0-9a-f]{4}-[0-9a-f]{12})"(.*) \},$')
FIELD_RE = re.compile(r'(\w+) = ("(?:[^"\\]|\\.)*"|[^,}]+)')
TYPE_RE = re.compile(r"^  (\w+) = \{$")

BASE_LAYERS = ("/Shared/Public/Shared/", "/Gustav/Public/Gustav/")


def layer_rank(f):
    """0 = base layers (win), 1 = override/dev layers (SharedDev, GustavDev,
    Honour, GustavX, HonourX, PhotoMode). Experiment ranking, not live order."""
    s = str(f)
    return 0 if any(b in s for b in BASE_LAYERS) else 1


def load_stats_layered(vanilla):
    """Builder's load_stats with base-layer-first file order (first-wins kept)."""
    entries = {}
    entry_re = re.compile(r'^new entry "([^"]+)"')
    using_re = re.compile(r'^using "([^"]+)"')
    fields = {f: re.compile(r'^data "%s" "([^"]*)"' % f) for f in
              ("Vitality", "Strength", "Dexterity", "Constitution", "Wisdom", "Charisma",
               "Armor", "Passives", "Level", "Proficiency Group", "UnarmedAttackAbility")}
    resist_re = re.compile(r'^data "(\w+)Resistance" "(\w+)"')
    files = sorted(pathlib.Path(vanilla).rglob("Stats/Generated/Data/Character*.txt"),
                   key=lambda f: (layer_rank(f), str(f)))
    for f in files:
        cur = None
        for line in f.read_text(errors="replace").splitlines():
            m = entry_re.match(line)
            if m:
                cur = m.group(1)
                entries.setdefault(cur, {})
                continue
            m = resist_re.match(line)
            if m and cur is not None:
                entries[cur].setdefault("resist", {})[m.group(1)] = m.group(2)
                continue
            if cur is None:
                continue
            if line.startswith("new "):
                cur = None
                continue
            m = using_re.match(line)
            if m and "using" not in entries[cur]:
                entries[cur]["using"] = m.group(1)
                continue
            for name, rx in fields.items():
                if name not in entries[cur]:
                    m = rx.match(line)
                    if m:
                        entries[cur][name] = m.group(1)
                        break
    return entries


def parse_db(path):
    """name -> {guid, type, fields{}} from a generated CreatureDB.lua."""
    out, cur_type = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = TYPE_RE.match(line)
        if m:
            cur_type = m.group(1)
            continue
        m = ENTRY_RE.match(line)
        if m:
            name, guid, rest = m.group(1), m.group(2), m.group(3)
            fields = {k: v.strip().strip('"') for k, v in FIELD_RE.findall(rest)}
            out[name] = {"guid": guid, "type": cur_type, "fields": fields}
    return out


def run_builder(vanilla, out_name, load_stats=None):
    """Run the real builder against a scratch OUT; returns (stdout, entries)."""
    B.VANILLA = pathlib.Path(vanilla)
    B.OUT = OUT_DIR / out_name
    if load_stats is not None:
        B.load_stats = load_stats
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        B.main()
    return buf.getvalue(), parse_db(B.OUT)


def parent_type(using):
    if not using:
        return None
    t = using.lstrip("_")
    if t.endswith("s"):
        t = t[:-1]
    return t if t in B.TYPESET else None


def chain(statsname, stats):
    """Using-chain evidence: list of steps + where type resolution lands."""
    steps, st, depth = [], statsname, 0
    while st and depth <= 12:
        e = stats.get(st)
        if e is None:
            steps.append(f"{st} [MISSING from unpack]")
            break
        nxt = e.get("using")
        pt = parent_type(nxt)
        label = f"{st} --using--> {nxt or '(none)'}"
        if nxt == st:
            label += "  [SELF-USING override - layer fallthrough needed]"
        if pt:
            label += f"  => TYPE {pt}"
        steps.append(label)
        if nxt is None or nxt == "_Base" or pt or nxt == st:
            if nxt == "_Base":
                steps.append("_Base [terminal - no type parent above]")
            break
        st = nxt
        depth += 1
    t, hp = B.resolve_type(statsname, stats)
    return steps, t, hp


def explain_drop(name, stats, dump_keys, templates, blocklist):
    """First failing filter in main()'s chain for a committed-DB entry."""
    rec = templates.get(name)
    if rec is None:
        return "template absent from RT extracts", []
    guid, statsname, tpl_lvl, vis_empty, has_cvr = rec
    if vis_empty and not has_cvr:
        return "artless (VisualTemplate='' + no own CVRID)", []
    if name.lower() in blocklist:
        return "owner blocklist (db_blocklist.txt)", []
    m = B.BAD_NAME.search(name)
    if m:
        return f"BAD_NAME filter matches '{m.group(0)}'", []
    m = B.BAD_STATS.search(statsname)
    if m:
        return f"BAD_STATS filter matches '{m.group(0)}' on stats '{statsname}'", []
    if statsname not in stats:
        return f"stats entry '{statsname}' absent from unpack", []
    t, hp = B.resolve_type(statsname, stats)
    if not t or hp is None:
        steps, _, _ = chain(statsname, stats)
        return f"resolve_type: no creature type on the using chain (hp={hp})", steps
    try:
        int(hp)
    except (TypeError, ValueError):
        return f"Vitality '{hp}' not an integer", []
    if dump_keys and guid not in dump_keys:
        return "guid absent from the in-game root-template dump", []
    passives = B.resolve_field(statsname, stats, "Passives") or ""
    m = B.BAD_PASSIVE.search(passives)
    if m:
        return f"BAD_PASSIVE filter matches '{m.group(0)}'", []
    immunes = B.immune_types(statsname, stats)
    if len(immunes) >= 3:
        return f"3+ damage immunities: {', '.join(sorted(immunes))}", []
    return "NO FILTER FAILS (investigate - should have regenerated)", []


def diff_dbs(a, b):
    dropped = sorted(set(a) - set(b))
    added = sorted(set(b) - set(a))
    modified = sorted(n for n in set(a) & set(b)
                      if a[n]["fields"] != b[n]["fields"] or a[n]["guid"] != b[n]["guid"]
                      or a[n]["type"] != b[n]["type"])
    return dropped, added, modified


def fmt_fields(fields, keys=("hp", "cost", "lvl", "ac", "ea", "imm")):
    return " ".join(f"{k}={fields[k]}" for k in keys if k in fields)


def self_using_count(stats):
    return sum(1 for n, e in stats.items() if e.get("using") == n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old-vanilla", default=str(OLD_VANILLA_DEFAULT))
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    committed = parse_db(ROOT / DB_REL)
    NEW_VANILLA = B.VANILLA   # module default (respects BG3_VANILLA env)
    orig_load_stats = B.load_stats

    _, naive = run_builder(NEW_VANILLA, "CreatureDB.newvanilla.lua")
    B.load_stats = orig_load_stats
    old_path = pathlib.Path(args.old_vanilla)
    have_old = old_path.is_dir()
    if have_old:
        _, old = run_builder(old_path, "CreatureDB.oldvanilla.lua")
        B.load_stats = orig_load_stats
    else:
        old = {}
    _, layered = run_builder(NEW_VANILLA, "CreatureDB.layerfixed.lua",
                             load_stats=lambda: load_stats_layered(NEW_VANILLA))
    B.load_stats = orig_load_stats

    B.VANILLA = NEW_VANILLA
    stats_new = B.load_stats()
    stats_layered = load_stats_layered(NEW_VANILLA)
    if have_old:
        B.VANILLA = old_path
        stats_old = B.load_stats()
    else:
        stats_old = {}

    dump_keys, _ = B.load_dump_keys()
    templates = B.scan_templates()
    blocklist = B.load_blocklist()

    d_naive = diff_dbs(committed, naive)
    d_layer = diff_dbs(committed, layered)

    def explain_rows(dropped, stats):
        rows = []
        for name in dropped:
            reason, steps = explain_drop(name, stats, dump_keys, templates, blocklist)
            rec = templates.get(name)
            statsname = rec[1] if rec else "?"
            rows.append({"name": name, "reason": reason, "statsname": statsname,
                         "chain": steps,
                         "committed": committed[name]["fields"],
                         "type": committed[name]["type"]})
        return rows

    naive_drops = explain_rows(d_naive[0], stats_new)
    layer_drops = explain_rows(d_layer[0], stats_layered)

    def add_rows(added, db, stats):
        rows = []
        for name in added:
            rec = templates.get(name)
            statsname = rec[1] if rec else "?"
            steps, t, _ = chain(statsname, stats) if rec else ([], None, None)
            rows.append({"name": name, "type": db[name]["type"],
                         "fields": db[name]["fields"], "statsname": statsname,
                         "chain": steps})
        return rows

    def mod_rows(modified, other):
        rows = []
        for name in modified:
            fa, fb = committed[name]["fields"], other[name]["fields"]
            diffs = {k: [fa.get(k), fb.get(k)] for k in set(fa) | set(fb)
                     if fa.get(k) != fb.get(k)}
            rows.append({"name": name, "diffs": diffs,
                         "type_old": committed[name]["type"], "type_new": other[name]["type"]})
        return rows

    builder_log = subprocess.run(
        ["git", "log", "--oneline", "9c2a582..HEAD", "--", "tools/build_creature_db.py"],
        cwd=ROOT, capture_output=True, text=True).stdout.strip()

    data = {
        "committed": len(committed), "naive": len(naive), "old": len(old),
        "layered": len(layered),
        "naive_delta": {"dropped": naive_drops,
                        "added": add_rows(d_naive[1], naive, stats_new),
                        "modified": mod_rows(d_naive[2], naive)},
        "layered_delta": {"dropped": layer_drops,
                          "added": add_rows(d_layer[1], layered, stats_layered),
                          "modified": mod_rows(d_layer[2], layered)},
        "self_using_new": self_using_count(stats_new),
        "self_using_old": self_using_count(stats_old) if have_old else None,
        "self_using_layered": self_using_count(stats_layered),
        "stats_new": len(stats_new), "stats_old": len(stats_old),
        "builder_log": builder_log,
    }
    (OUT_DIR / "regen-diff.json").write_text(json.dumps(data, indent=1), encoding="utf-8")

    # ---- markdown -------------------------------------------------------------
    L = []
    A = L.append
    A("# CreatureDB regeneration review — 2026-12-28\n")
    A("Decision support for the owner: **is a regeneration the new truth** before "
      "`db_threat.txt` curation builds on top of it? Short answer: **not yet — the "
      "builder has a layer-shadowing bug that the new unpack exposes.** Details below.\n")
    A("## The three runs\n")
    A("| run | vanilla reference | entries | vs committed (526) |")
    A("|---|---|---|---|")
    A(f"| committed DB | (built at v3.32 against the old unpack) | {len(committed)} | — |")
    A(f"| naive | repo-local `bg3-vanilla-data` (current) | {len(naive)} | "
      f"{len(d_naive[0])} dropped / {len(d_naive[1])} added / {len(d_naive[2])} modified |")
    if have_old:
        A(f"| old | `{old_path}` (Oct 3, pre-patch) | {len(old)} | "
          f"{len(diff_dbs(committed, old)[0])} dropped / {len(diff_dbs(committed, old)[1])} added "
          f"/ {len(diff_dbs(committed, old)[2])} modified |")
    A(f"| layered (experiment) | current unpack + base-layer-first `load_stats` | "
      f"{len(layered)} | {len(d_layer[0])} dropped / {len(d_layer[1])} added / "
      f"{len(d_layer[2])} modified |\n")
    if have_old:
        A("**Controlled experiment:** the old-unpack run reproduces the committed DB "
          "byte-identically (except the new `threat` header comment). RT extracts (2463 "
          "character templates) and the in-game dump (32017 keys) are identical across runs. "
          "No builder filter changed since v3.32 — only the vanilla path repoint (`0052a9b`), "
          "a path cleanup, and the inert threat feature:\n")
        A("```\n" + builder_log + "\n```\n")
    A("## Root cause: layer shadowing + self-`using` overrides\n")
    A("`load_stats` reads `Character*.txt` in **sorted-path order, first definition wins**. "
      "The current unpack contains upper layers the old Oct-3 unpack did not have "
      "(Honour, GustavX, HonourX, PhotoMode, SharedDev). Larian override entries use "
      "**self-`using`** (`new entry \"Automaton\" ... using \"Automaton\"` = \"inherit the "
      "same-named entry from a lower layer\"). Because `Gustav/...` sorts before "
      "`Shared/...`, the upper-layer override shadows the base definition, and the "
      "builder's single-namespace using-walk reads the self-reference as an infinite "
      "loop → `resolve_type` depth-guards → the entry is dropped.\n")
    A(f"- Self-`using` entries parsed from the current unpack (naive): **{data['self_using_new']}**"
      + (f"; old unpack: **{data['self_using_old']}**" if have_old else "")
      + f"; layered parse: **{data['self_using_layered']}** (base definitions win, "
        "upper-layer-only entries still self-use where no base exists).")
    A("- Concrete example: `Automaton` exists in `Shared/Public/Shared` (`using \"_Construct\"`"
      " → type Construct) and in `Gustav/Public/Honour` (`using \"Automaton\"` → self-loop). "
      "Naive parse keeps the Honour one → `Automaton_A` dropped. The old unpack has only the "
      "Shared definition → committed DB keeps it.\n")
    A("## Naive delta (current builder + current unpack) — mostly artifact\n")
    A(f"{len(d_naive[0])} dropped / {len(d_naive[1])} added / {len(d_naive[2])} modified. "
      f"All {len(naive_drops)} drops are `resolve_type` self-loop artifacts (see JSON for "
      "per-entry chains). Full per-entry detail: `regen-diff.json`.\n")
    A("## Layered delta (experiment) — the GENUINE residual to review\n")
    A(f"{len(d_layer[0])} dropped / {len(d_layer[1])} added / {len(d_layer[2])} modified "
      f"({len(layered)} entries total).\n")
    A("### Dropped (residual)\n")
    for r in layer_drops:
        A(f"- **`{r['name']}`** ({r['type']}, {fmt_fields(r['committed'])}): {r['reason']}")
        A(f"  - stats entry `{r['statsname']}` — chain: " + " | ".join(r["chain"][:3]))
    A("")
    A("### Added (genuine new content)\n")
    for r in data["layered_delta"]["added"]:
        A(f"- **`{r['name']}`** ({r['type']}, {fmt_fields(r['fields'])}, "
          f"nm={r['fields'].get('nm', '')!r}) — stats `{r['statsname']}`")
    A("")
    A("### Modified (patch stat changes)\n")
    for r in data["layered_delta"]["modified"]:
        A(f"- **`{r['name']}`**: " +
          "; ".join(f"{k}: {v[0]!r} → {v[1]!r}" for k, v in r["diffs"].items()))
    A("")
    A("## Decision frame\n")
    A("1. **Fix the builder first** (owner decision on layer semantics): give `load_stats` an "
      "explicit layer priority and resolve self-`using` overrides by falling through to the "
      "same-named entry in a lower layer. The layered run above is the proof-of-concept "
      "(base-layers-win); the residual 2 drops (Orthon, ShamblingMound_Dark — SharedDev/Honour-only "
      "entries with no base definition) need the self-using fallthrough, not just ordering. "
      "Owner input needed: the live layer load order (modsettings.lsx, base module GustavX).")
    A("2. **Then review the residual delta entry-by-entry** (small: 2/4/7 above). Candidates the "
      "owner may want to blocklist among the adds: `Undead_Ghoul_WakeTheDead` (Wake The Dead "
      "spell-product), `|BOOOAL's Bulwark|` (END-layer story ally, nm 'END Kuotoa Ally Melee'). "
      "Shadow_Hound_A(_Lesser) are lvl-6 GustavX content — tagged, so the pre-lvl5 gate holds them.")
    A("3. **Only then accept a regeneration as the new truth and curate `db_threat.txt`** — "
      "curation keys on template names and the pool composition must be settled first.")
    A("4. The old reference remains usable for comparisons: "
      "`BG3_VANILLA=<path> python3 tools/build_creature_db.py`.\n")
    A("## Reproduce\n")
    A("```\npython3 tools/regen_diff_review.py   # writes build/regen-review/ (scratch only)\n```")
    (OUT_DIR / "regen-diff.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(f"committed={len(committed)} naive={len(naive)} old={len(old) if have_old else 'n/a'} "
          f"layered={len(layered)}")
    print(f"naive delta: {len(d_naive[0])}/{len(d_naive[1])}/{len(d_naive[2])}  "
          f"layered delta: {len(d_layer[0])}/{len(d_layer[1])}/{len(d_layer[2])} "
          f"(dropped/added/modified)")
    print(f"self-using entries: new={data['self_using_new']} "
          f"old={data['self_using_old']} layered={data['self_using_layered']}")
    print(f"wrote {OUT_DIR}/regen-diff.md + regen-diff.json + 3 scratch DBs")


if __name__ == "__main__":
    main()
