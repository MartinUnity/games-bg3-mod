#!/usr/bin/env python3
"""gen_loot_curation_csv.py — build tools/db_loot.csv, the loot curation sheet.

Joins three sources into one spreadsheet-ready CSV (owner curates in Excel/LibreOffice):
  1. docs/wiki-dumps/consumables_*.txt (owner's captures of bg3.wiki
     Coatings/Arrows/Elixirs/Grenades/Potions/Scrolls) — candidate items, wiki
     Value/Trade Level, section tags (unavailable/unobtainable/limited/...).
  2. bg3-vanilla-data Object.txt/Weapon.txt — vanilla ValueLevel/Rarity per root
     template GUID (the reliable price axis; wiki "Trade Level" is the buyer-level
     requirement, NOT a price).
  3. mods/.../Server/Equip.lua — current SUPPORT_POOLS/POTION_POOLS placement
     (pre-fills the curation columns with the factual current state).

Name join: lynx-style dumps do not delimit link text, so row names are resolved
by LONGEST-PREFIX match of the normalized row text against known in-game display
names (english.loca via tools/gen_item_name_index.py's extraction machinery,
live paks cached in /tmp/opencode/rt). Unmatched rows keep a heuristic name and
join_status="unmatched" for the owner to review. template_id = "<Name>_<GUID>",
the exact string Osi.TemplateAddTo takes.

CURATION COLUMNS (owner fills): keep, band, overriden_valuelevel, slot.
Regeneration PRESERVES these four columns (keyed by category+name) and any rows
the owner added by hand; delete tools/db_loot.csv to regenerate from scratch.

Usage:
    python3 tools/gen_loot_curation_csv.py              # full build -> tools/db_loot.csv
    python3 tools/gen_loot_curation_csv.py --wiki-only  # heuristic names, no template join
    python3 tools/gen_loot_curation_csv.py --verify N   # print N sample rows per category
"""
import argparse
import csv
import html
import importlib.util
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DUMPS = ROOT / "docs" / "wiki-dumps"
OUT = ROOT / "tools" / "db_loot.csv"
EQUIP = (ROOT / "mods" / "chaos-reinforcements" / "Mods" / "ChaosReinforcements"
         / "ScriptExtender" / "Lua" / "Server" / "Equip.lua")
VANILLA = ROOT / "bg3-vanilla-data"
GIN = ROOT / "tools" / "gen_item_name_index.py"

# live load order, later file wins (docs/overview.md §3)
LAYER_ORDER = ["Shared", "SharedDev", "Gustav", "GustavDev", "GustavX", "Honour"]
STAT_FILES = ["Stats/Generated/Data/Object.txt", "Stats/Generated/Data/Weapon.txt"]

COLUMNS = ["category", "section", "name", "template_id", "stats_entry", "guid",
           "join_status", "wiki_value", "wiki_trade_level", "wiki_rarity",
           "wiki_throwable", "wiki_spell_level", "vanilla_valuelevel",
           "vanilla_rarity", "current_placement", "parse_note",
           "keep", "band", "overriden_valuelevel", "slot"]
CURATION_COLS = ["keep", "band", "overriden_valuelevel", "slot"]

# heuristic/wiki name -> in-game display name, only where the wiki genuinely
# uses different words than the game (extend from the unmatched report)
ALIASES = {
    "wyvern poison": "wyvern toxin",     # 'Unobtainable' section word vs loca
}

WIKI_FILES = {
    "coatings": "consumables_coatings.txt",
    "arrows": "consumables_arrows.txt",
    "elixirs": "consumables_elixirs.txt",
    "grenades": "consumables_grenades.txt",
    "potions": "consumables_potions.txt",
    "scrolls": "consumables_scrolls.txt",
}

# sections whose bullet lists are ITEM lists (None = no bullet item lists);
# everything else is prose or the v/t/e navbox
BULLET_SECTIONS = {
    "coatings": re.compile(r"unavailable|unobtainable", re.I),
    "arrows": re.compile(r"unusable|unobtainable", re.I),
    "grenades": re.compile(r"^other$", re.I),
    "potions": re.compile(r"legacy", re.I),
    "elixirs": None,
    "scrolls": re.compile(r"utility|peculiar|cantrip|level \d|sold by only one|^limited$|^unique$", re.I),
}
COLUMN_WORDS = re.compile(r"\b(Value|Effect|Trade|Throwable|Rarity|Condition|Heal|Damage|"
                          r"Crafting|Ingredient|Duration|DC|Type|Radius|AOE|Race|Amount|Other|Area|Level)\b")
RARITY_RE = r"(Very rare|Uncommon|Common|Rare|Legendary|Epic)"

# top-level (indent-0) sections whose entire subtree is NOT items
EXCLUSION_TOP = {
    "scrolls": re.compile(r"without scrolls", re.I),
}

# ---------------------------------------------------------------- wiki parsing

def _clean(s):
    """Strip lynx link/footnote marks and unicode spacing oddities."""
    s = re.sub(r"\^\[\d+\]", "", s)          # superscript footnote open
    s = re.sub(r"\[\d+\]", "", s)            # link refs / footnote numbers
    s = s.replace("^", "")
    for ch in ("⁠", " ", " ", " ", " "):
        s = s.replace(ch, " ")
    return re.sub(r"\s+", " ", s).strip()


def _norm_line(line):
    """Normalize unicode spacing for CONTENT cleaning only. Structural detection
    must run on the RAW line: wrapped-cell continuations carry a U+202F/U+2060
    before their link marker, which \\s would mistake for a row start."""
    return line.replace(" ", " ").replace("⁠", "")


ROW_START = re.compile(r"^[ \t]*\[\d+\]")          # raw line: spaces then marker
BULLET_START = re.compile(r"^[ \t]*\*[ \t]*\[\d+\]")


def _first_link_text(raw):
    m = re.search(r"\[\d+\]([^\[\]]+)", raw)
    return _clean(m.group(1)) if m else ""


def wiki_rows(path, category):
    """Yield dicts: {lineno, kind, section, header, cleaned, heur_name}.

    State machine over the dump: PROSE -> (line starting with 'Name' + column
    words) -> HEADER/TABLE -> blank line, footnote or next section ends the
    table. Inside a table only a line starting with [n] (no '*') opens a new
    row; '* [n]' lines are wrapped-cell continuations. Bullets are item rows
    only in BULLET_SECTIONS[category] sections with a non-empty section.
    """
    allow = BULLET_SECTIONS.get(category)
    excl_top = EXCLUSION_TOP.get(category)
    section, top_section, header = "", "", ""
    state = "prose"          # prose | header | table
    navbox = False           # v/t/e toggle seen: page-bottom link farm follows
    cur = None

    def flush():
        nonlocal cur
        if cur is not None:
            out = dict(cur)
            out["cleaned"] = _clean(_norm_line(out["raw"]))
            out["heur_name"] = _heur_name(out["raw"])
            cur = None
            return out
        return None

    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    n_lines = len(lines)
    for lineno, raw_line in enumerate(lines, 1):
        line = _norm_line(raw_line)
        if "edit section" in line:
            done = flush()
            if done:
                yield done
            indent = len(raw_line) - len(raw_line.lstrip())
            section = _clean(line.split("[[")[0])
            if indent == 0:
                top_section = section
            header, state, navbox = "", "prose", False
            continue
        if state == "table":
            if not line.strip():
                # blank line: end the table only if the next non-blank line is
                # not a row (some wiki tables blank-separate their rows)
                nxt = lineno  # 0-based index of next line
                while nxt < n_lines and not lines[nxt].strip():
                    nxt += 1
                if nxt < n_lines and ROW_START.match(lines[nxt]):
                    continue          # blank between rows: stay in the table
                done = flush()
                if done:
                    yield done
                state = "prose"
                continue
            if re.match(r"^\s*\d+\.\s", line):      # footnote block ends the table
                done = flush()
                if done:
                    yield done
                state = "prose"
                continue
            if ROW_START.match(raw_line):
                done = flush()
                if done:
                    yield done
                cur = {"lineno": lineno, "kind": "row", "section": section,
                       "header": header, "raw": raw_line.strip()}
            elif cur is not None:
                cur["raw"] += " " + line.strip()     # wrapped cell continuation
            else:
                header += " " + _clean(line)         # wrapped header tail
            continue
        if state == "header":
            if not line.strip():
                state = "prose"                      # false positive
                continue
            if ROW_START.match(raw_line):
                state = "table"
                cur = {"lineno": lineno, "kind": "row", "section": section,
                       "header": header, "raw": raw_line.strip()}
                continue
            header += " " + _clean(line)
            if len(COLUMN_WORDS.findall(header)) >= 2:
                state = "table"
            continue
        # prose
        c = _clean(line)
        if re.match(r"^Name\b", c) and COLUMN_WORDS.search(c):
            header, state = c, "header"
            if len(COLUMN_WORDS.findall(header)) >= 2:
                state = "table"
            continue
        if (BULLET_START.match(line) and section and allow and allow.search(section)
                and not navbox
                and not (excl_top and excl_top.search(top_section))):
            name = _first_link_text(raw_line)
            if name.lower() in ("v", "t", "e") and len(name) == 1:
                navbox = True          # wiki navbox toggle: link farm follows
                continue
            if name and len(name) > 2:
                yield {"lineno": lineno, "kind": "bullet", "section": section,
                       "header": "", "raw": raw_line.strip(),
                       "cleaned": _clean(line), "heur_name": name}
    done = flush()
    if done:
        yield done


def _heur_name(cleaned):
    """Fallback name: first link text with leading echo duplicates removed."""
    name = _first_link_text(cleaned)
    if not name:
        m = re.match(r"(.+?)(?:\s+\d|\s+-)", cleaned)
        return m.group(1) if m else cleaned[:40]
    rest, nl = cleaned, name.lower()
    while rest.lower().startswith(nl):
        rest = rest[len(name):].lstrip(" :–-")
    return name


def parse_wiki():
    """Parse all six dumps -> structural row dicts (no name resolution yet)."""
    rows = []
    for category, fname in WIKI_FILES.items():
        path = DUMPS / fname
        if not path.exists():
            print(f"WARNING: missing dump {path}", file=sys.stderr)
            continue
        for row in wiki_rows(path, category):
            row["category"] = category
            rows.append(row)
    # dedupe identical (category, cleaned, section) keeping the first
    seen, out = set(), []
    for r in rows:
        key = (r["category"], r["cleaned"].lower(), r["section"])
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out

# ------------------------------------------------------- numeric extraction

def extract_numerics(category, header, section, rest):
    """Pull wiki Value/Trade Level/Rarity/Throwable off the text after the name."""
    out = {"wiki_value": "", "wiki_trade_level": "", "wiki_rarity": "",
           "wiki_throwable": "", "wiki_spell_level": "", "parse_note": ""}
    h = header.lower()
    if category == "scrolls":
        m = re.search(r"level (\d)", section.lower())
        if m:
            out["wiki_spell_level"] = m.group(1)
        elif "cantrip" in section.lower():
            out["wiki_spell_level"] = "0"
    if "rarity" in h:                                   # arrows tables
        m = re.match(rf"\s*{RARITY_RE}\s+(\d+|-|–)(?:\s+(\d+|-|–))?(?=\s|$)", rest, re.I)
        if m:
            out["wiki_rarity"] = m.group(1)
            out["wiki_value"] = m.group(2)
            out["wiki_trade_level"] = m.group(3) or ""   # some tables lack the column
        else:
            out["parse_note"] = "rarity-row-unparsed"
    elif "trade level" in h and "throwable" in h:       # coatings/potions/elixirs
        m = re.search(r"\b(Yes|No)\b", rest)
        if m:
            out["wiki_throwable"] = m.group(1)
            nums = [t for t in rest[:m.start()].split()
                    if re.fullmatch(r"\d+|-|–", t)]
            if len(nums) >= 2:
                out["wiki_value"], out["wiki_trade_level"] = nums[-2], nums[-1]
            else:
                out["parse_note"] = "value-tl-not-found"
        else:
            out["parse_note"] = "no-throwable-anchor"
    elif "value" in h:                                  # e.g. sanguine elixirs
        m = re.search(r"\b(\d+)\b", rest)
        if m:
            out["wiki_value"] = m.group(1)
        else:
            out["parse_note"] = "value-not-found"
    return out

# ------------------------------------------------------------- vanilla stats

def parse_vanilla_stats():
    """guid -> list of {entry, valuelevel, rarity, layer} from Object.txt/Weapon.txt."""
    by_guid = {}
    for layer in LAYER_ORDER:
        for rel in STAT_FILES:
            for p in sorted(VANILLA.glob(f"{layer}/Public/*/{rel}")):
                entry, guid, vl, rar = None, None, "", ""

                def flush():
                    if entry and guid:
                        by_guid.setdefault(guid, []).append(
                            {"entry": entry, "valuelevel": vl, "rarity": rar, "layer": layer})

                for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                    m = re.match(r'new entry "([^"]+)"', line)
                    if m:
                        flush()
                        entry, guid, vl, rar = m.group(1), None, "", ""
                        continue
                    if not entry:
                        continue
                    g = re.search(r'data "RootTemplate" "([0-9a-f-]{36})"', line)
                    if g:
                        guid = g.group(1).lower()
                    v = re.match(r'data "ValueLevel" "([^"]+)"', line)
                    if v:
                        vl = v.group(1)
                    r = re.match(r'data "Rarity" "([^"]+)"', line)
                    if r:
                        rar = r.group(1)
                flush()
    return by_guid

# ------------------------------------------------------------- Equip.lua pools

ID_RE = re.compile(r'"([A-Za-z][A-Za-z0-9_]*_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"')


def parse_equip_pools(text=None):
    """guid -> {"placements": [...], "bands": set, "slots": set, "template_id"} .
    Pass text= to parse a fixture instead of the real Equip.lua."""
    if text is None:
        text = EQUIP.read_text(encoding="utf-8")
    result = {}

    def add(tid, placement, band, slot):
        guid = tid.rsplit("_", 1)[-1].lower()
        e = result.setdefault(guid, {"placements": [], "bands": set(), "slots": set(),
                                     "template_id": tid})
        if placement not in e["placements"]:
            e["placements"].append(placement)
        if band:
            e["bands"].add(str(band))
        e["slots"].add(slot)

    region, role, band, depth = None, None, 0, 0
    for line in text.splitlines():
        if re.match(r"^local (SUPPORT_POOLS|POTION_POOLS) = \{", line):
            region = line.split()[1]
            depth, role, band = 1, None, 0
            continue
        if region:
            depth += line.count("{") - line.count("}")
            if depth <= 0:
                region, role = None, None
                continue
            m = re.match(r"^    (caster|ranged|melee|low|mid|top) = \{", line)
            if m:
                role, band = m.group(1), 0
                continue
            if re.match(r"^        \{", line):     # band group opens
                band += 1
            for tid in ID_RE.findall(line):
                if region == "SUPPORT_POOLS" and role in ("caster", "ranged", "melee"):
                    add(tid, f"support:{role}:b{band}", band, "Support")
                elif region == "POTION_POOLS" and role in ("low", "mid", "top"):
                    add(tid, f"potions:{role}", {"low": 1, "mid": 2, "top": 3}[role],
                        "Consumables")
    for name in ("POTION_HEAL", "POTION_SPEED"):
        m = re.search(rf"local {name} = \{{(.*?)\}}", text, re.S)
        if m:
            for tid in ID_RE.findall(m.group(1)):
                add(tid, f"{name.lower()}-baseline", None, "Consumables")
    return result

# ------------------------------------------------------------------ template join

def load_templates_and_loca():
    spec = importlib.util.spec_from_file_location("gin", GIN)
    gin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gin)
    tpls = gin.templates()
    loca = {}
    xml = gin.ensure_loca_xml()
    for m in re.finditer(r'<content contentuid="(h[0-9a-fg]+)" version="\d+">(.*?)</content>',
                         xml.read_text(encoding="utf-8", errors="replace"), re.S):
        loca[m.group(1)] = html.unescape(m.group(2))
    return tpls, loca


def norm(s):
    s = s.lower().replace("&", "and")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def build_name_index(tpls, loca, stat_guids):
    """first-word -> [(norm_name, display_name, [guids])] longest first, plus
    exact norm_name -> [guids]. Only templates referenced by vanilla stats."""
    by_name = {}
    for guid, t in tpls.items():
        if guid not in stat_guids:
            continue
        dn = loca.get(t.get("dn", ""), "")
        if not dn:
            continue
        by_name.setdefault(norm(dn), {"display": dn, "guids": []})["guids"].append(guid)
    fw = {}
    for nn, e in by_name.items():
        first = nn.split(" ")[0] if nn else ""
        fw.setdefault(first, []).append((nn, e["display"], e["guids"]))
    for v in fw.values():
        v.sort(key=lambda t: -len(t[0]))
    return by_name, fw


def resolve_name(row, by_name, fw):
    """Longest-prefix match of the normalized row text against known display
    names. Returns (display_name, guids, rest_after_name, status)."""
    text = norm(row["cleaned"])
    if not text:
        return row["heur_name"], [], "", "empty"
    first = text.split(" ")[0]
    for nn, display, guids in fw.get(first, []):
        if text == nn or text.startswith(nn + " "):
            rest = row["cleaned"][len(display):] if row["cleaned"].lower().startswith(display.lower()) \
                else row["cleaned"]
            # rest for numeric extraction: strip leading echoes of the name
            r = row["cleaned"]
            dl = display.lower()
            while r.lower().startswith(dl):
                r = r[len(display):].lstrip(" :–-")
            return display, guids, r, "ok"
    # fall back: heuristic name + alias, exact lookup
    heur = row["heur_name"]
    aliased = ALIASES.get(norm(heur), heur)
    e = by_name.get(norm(aliased))
    if e:
        return e["display"], e["guids"], "", "alias" if aliased != heur else "heuristic"
    return heur, [], "", "unmatched"

def preserve_curation(rows, out_path):
    """Merge generated rows with the existing CSV: the four curation columns and
    owner-added rows survive regeneration. Returns (merged, kept_manual)."""
    existing = {}
    if out_path.exists():
        with out_path.open(newline="", encoding="utf-8") as f:
            for old in csv.DictReader(f):
                existing[(old["category"], old["name"])] = old
    merged, kept_manual = [], 0
    for row in rows:
        old = existing.get((row["category"], row["name"]))
        if old:
            for c in CURATION_COLS:
                if old.get(c):
                    row[c] = old[c]
        merged.append(row)
    new_keys = {(r["category"], r["name"]) for r in merged}
    for key, old in existing.items():
        if key not in new_keys:
            merged.append(old)          # owner-added row: preserve verbatim
            kept_manual += 1
    return merged, kept_manual


# ------------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wiki-only", action="store_true", help="heuristic names, no template join")
    ap.add_argument("--verify", type=int, default=0, metavar="N",
                    help="print N sample rows per category and exit")
    args = ap.parse_args()

    rows = parse_wiki()
    print(f"wiki rows parsed: {len(rows)}")

    pools = parse_equip_pools()
    print(f"equip pool items: {len(pools)}")

    if args.wiki_only:
        by_cat = {}
        for r in rows:
            r["name"] = r["heur_name"]
            rest = r["cleaned"]
            nl = r["heur_name"].lower()
            while rest.lower().startswith(nl):
                rest = rest[len(r["heur_name"]):].lstrip(" :–-")
            r.update(extract_numerics(r["category"], r["header"], r["section"], rest))
            by_cat.setdefault(r["category"], []).append(r)
        if args.verify:
            for cat, rs in sorted(by_cat.items()):
                print(f"\n== {cat} ({len(rs)})")
                for r in rs[:args.verify]:
                    print("  ", {k: r[k] for k in ("section", "name", "wiki_value",
                          "wiki_trade_level", "wiki_rarity", "wiki_throwable",
                          "wiki_spell_level", "parse_note")})
        return 0

    stats = parse_vanilla_stats()
    tpls, loca = load_templates_and_loca()
    by_name, fw = build_name_index(tpls, loca, set(stats))
    print(f"stats guids: {len(stats)}, display names: {len(by_name)}, templates: {len(tpls)}")

    def resolve(guid):
        t = tpls.get(guid)
        entries = stats.get(guid, [])
        entry = next((e for e in entries if e["valuelevel"]), entries[0] if entries else None)
        vl = entry["valuelevel"] if entry else ""
        rar = entry["rarity"] if entry else ""
        if not t or not t.get("name"):
            return "", (entry["entry"] if entry else ""), vl, rar, "no-template"
        return f"{t['name']}_{guid}", (entry["entry"] if entry else ""), vl, rar, "ok"

    out_rows, attention, dropped = [], [], []

    def anchored(header):
        h = header.lower()
        return ("trade level" in h and "throwable" in h) or "rarity" in h or "value" in h

    for r in rows:
        name, guids, rest, status = resolve_name(r, by_name, fw)
        row = {c: "" for c in COLUMNS}
        row.update({"category": r["category"], "section": r["section"], "name": name})
        row.update(extract_numerics(r["category"], r["header"], r["section"], rest))
        if len(guids) == 1:
            guid = guids[0]
            tid, entry, vl, rar, st = resolve(guid)
            row.update({"template_id": tid, "stats_entry": entry, "guid": guid,
                        "vanilla_valuelevel": vl, "vanilla_rarity": rar,
                        "join_status": st if st != "ok" else status})
        elif len(guids) > 1:
            row["join_status"] = "ambiguous:" + "|".join(guids)
            attention.append((name, "ambiguous", guids))
        else:
            row["join_status"] = "unmatched"
            # wrapped-cell junk in anchor-less tables (grenades, condition
            # tables) never name-matches and carries no numbers: drop from the
            # sheet, report instead. Digit-bearing rows are kept for review
            # (real items whose wiki name differs from loca).
            if (r["kind"] == "row" and not anchored(r["header"])
                    and not re.search(r"\d", r["cleaned"])):
                dropped.append((r["category"], name, r["section"]))
                continue
            attention.append((name, "unmatched", []))
        out_rows.append(row)

    # pool items missing from the wiki rows -> append so curation covers everything in use
    wiki_guids = {r["guid"] for r in out_rows if r["guid"]}
    for guid, p in sorted(pools.items()):
        if guid in wiki_guids:
            continue
        tid, entry, vl, rar, status = resolve(guid)
        t = tpls.get(guid, {})
        row = {c: "" for c in COLUMNS}
        row.update({"category": "pool-only", "section": "in Equip.lua, not on wiki pages",
                    "name": loca.get(t.get("dn", ""), "") or t.get("name", ""),
                    "template_id": tid or p["template_id"], "stats_entry": entry,
                    "guid": guid, "vanilla_valuelevel": vl, "vanilla_rarity": rar,
                    "join_status": "pool-item" if tid else "pool-item-no-template"})
        out_rows.append(row)

    # dedupe rows that joined the same template within a category (e.g. an item
    # listed in both the main table and a how-to table): keep the first
    seen_guid, deduped, dupes = set(), [], []
    for row in out_rows:
        key = (row["category"], row["guid"]) if row["guid"] else None
        if key and key in seen_guid:
            dupes.append((row["category"], row["name"], row["section"]))
            continue
        if key:
            seen_guid.add(key)
        deduped.append(row)
    out_rows = deduped

    # pre-fill curation columns from current placement (factual state)
    for row in out_rows:
        p = pools.get(row["guid"])
        if not p:
            continue
        row["current_placement"] = ";".join(p["placements"])
        row["keep"] = "yes"
        row["band"] = ";".join(sorted(p["bands"], key=int)) if p["bands"] else ""
        row["slot"] = "+".join(sorted(p["slots"]))

    # merge with existing curation (owner edits survive regeneration)
    merged, kept_manual = preserve_curation(out_rows, OUT)

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(merged)

    status = Counter(r["join_status"].split(":")[0] for r in merged)
    print(f"\nwrote {len(merged)} rows -> {OUT} (manual rows preserved: {kept_manual})")
    print("join status:", dict(status))
    pool_only = [r["name"] for r in merged if r["category"] == "pool-only"]
    if pool_only:
        print(f"\n{len(pool_only)} pool items not matched to any wiki row "
              f"(need alias or genuinely not on the wiki pages):")
        for n in pool_only:
            print("  ", n)
    if dropped:
        print(f"\n{len(dropped)} wrapped-cell junk rows dropped from anchor-less tables:")
        for cat, name, sec in dropped[:15]:
            print(f"   [{cat}/{sec}] {name}")
    if dupes:
        print(f"\n{len(dupes)} duplicate template rows dropped (kept first):")
        for cat, name, sec in dupes[:15]:
            print(f"   [{cat}/{sec}] {name}")
    if attention:
        print(f"\n{len(attention)} rows need attention:")
        for name, kind, guids in attention[:50]:
            print(f"  [{kind}] {name}" + (f" -> {guids}" if guids else ""))
    if args.verify:
        by_cat = {}
        for r in merged:
            by_cat.setdefault(r["category"], []).append(r)
        for cat, rs in sorted(by_cat.items()):
            print(f"\n== {cat} ({len(rs)})")
            for r in rs[:args.verify]:
                print("  ", {k: r[k] for k in ("section", "name", "template_id",
                      "join_status", "wiki_value", "wiki_trade_level",
                      "vanilla_valuelevel", "keep", "band", "slot")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
