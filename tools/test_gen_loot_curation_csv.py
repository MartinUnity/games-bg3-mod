#!/usr/bin/env python3
"""Tests for tools/gen_loot_curation_csv.py — fixture-based, no game data needed.

Run: python3 -m pytest tools/test_gen_loot_curation_csv.py -q
"""
import csv
import importlib.util
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parent / "gen_loot_curation_csv.py"
spec = importlib.util.spec_from_file_location("gen_loot_curation_csv", TOOL)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def write_dump(tmp_path, text, name="consumables_coatings.txt"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


DUMP = """Title

List of coatings[[29]edit section | [30]visual editor]

   CAPTION: [32px-Icon.png.webp] List of Coatings

   Name Condition Duration DC Value Trade Level^[31][1] Throwable
   Ingredient
   [32]Arsonist's Oil [33]Arsonist's Oil \u202f[34]Arsonist's Oil 2 - 25 1 No
   \u202f[35]Frosted Ear
   [36]Basic Poison [37]Poisoned \u202f[38]Poisoned 3 11 (CON) 20 1 Yes
   \u202f[39]Bonecap

   [40]Crawler Mucus [41]Stricken 50 9 Yes \u202f[43]Carrion Crawler
   [44]Diluted Oil - - - 25 1 No \u202f[45]Viridian Crystal
    1. [102]\u2191 Trade level means here the level requirement.

How poisons work[[108]edit section | [109]visual editor]

   Prose with [50]a link and more prose.

Unobtainable coatings[[175]edit section | [176]visual editor]

   Coatings that cannot be obtained.
     * [177]Wyvern Poison

   Gameplay
     * [178]v
     * [179]t
     * [180]e

   [181]Gameplay mechanics
     * [183]Actions \u202f[184]Actions
     * [185]Initiative \u202f[186]Initiative
"""


def test_table_rows_and_wrapped_continuations(tmp_path):
    rows = list(g.wiki_rows(write_dump(tmp_path, DUMP), "coatings"))
    table = [r for r in rows if r["kind"] == "row" and r["section"] == "List of coatings"]
    # Arsonist's Oil row must have absorbed its U+202F continuation (Frosted Ear)
    arson = next(r for r in table if "Arsonist" in r["raw"])
    assert "Frosted Ear" in arson["raw"]
    # Basic Poison row absorbed Bonecap; Crawer Mucus and Diluted Oil are rows
    names = [r["heur_name"] for r in table]
    assert any("Basic Poison" in n for n in names)
    assert any("Crawler Mucus" in n for n in names)
    assert any("Diluted Oil" in n for n in names)
    # the footnote line ended the table: no row contains 'Trade level means'
    assert not any("Trade level means" in r["raw"] for r in table)


def test_blank_line_between_rows_keeps_table(tmp_path):
    text = ("List[[1]edit section | [2]visual editor]\n\n"
            "   Name Effect Value Trade Level Throwable Effect\n"
            "   [10]Elixir of Barkskin [11]Wood Bark 30 1 No\n"
            "     * Increases your Armour Class\n"
            "\n"
            "   [12]Elixir of Bloodlust [13]Worg Fang 25 1 No\n"
            "     * Gain temporary hit points\n"
            "\n"
            "   Prose after the table.\n")
    rows = list(g.wiki_rows(write_dump(tmp_path, text), "elixirs"))
    table = [r for r in rows if r["kind"] == "row"]
    assert len(table) == 2
    assert "Barkskin" in table[0]["raw"] and "Bloodlust" in table[1]["raw"]
    # the sub-bullet effect line rode along as continuation
    assert "Armour Class" in table[0]["raw"]


def test_navbox_cutoff_and_bullet_allowlist(tmp_path):
    rows = list(g.wiki_rows(write_dump(tmp_path, DUMP), "coatings"))
    bullets = [r for r in rows if r["kind"] == "bullet"]
    # the real item bullet is captured...
    assert any(r["heur_name"] == "Wyvern Poison" for r in bullets)
    # ...but the v/t/e navbox toggle stops the link farm (Actions, Initiative)
    assert not any(r["heur_name"] in ("Actions", "Initiative", "v", "t", "e")
                   for r in bullets)
    # prose-section bullets are not items
    assert not any("link" in r["heur_name"] for r in bullets)


def test_top_section_exclusion(tmp_path):
    text = ("Spells without scrolls[[288]edit section | [289]visual editor]\n\n"
            "  Cantrips[[291]edit section | [292]visual editor]\n\n"
            "     * [293]Acid Splash \u202f[294]Acid Splash\n"
            "\n"
            "List of scrolls[[131]edit section | [132]visual editor]\n\n"
            "  Cantrips[[149]edit section | [150]visual editor]\n\n"
            "     * [151]Scroll of Bone Chill\n")
    rows = list(g.wiki_rows(write_dump(tmp_path, text, "consumables_scrolls.txt"), "scrolls"))
    names = [r["heur_name"] for r in rows if r["kind"] == "bullet"]
    assert "Scroll of Bone Chill" in names
    assert "Acid Splash" not in names


def test_extract_numerics_throwable_anchor():
    out = g.extract_numerics("coatings", "Name Condition Duration DC Value Trade Level Throwable",
                             "List of coatings",
                             " Poisoned Poisoned 3 11 (CON) 20 1 Yes Bonecap")
    assert out["wiki_throwable"] == "Yes"
    assert out["wiki_value"] == "20"
    assert out["wiki_trade_level"] == "1"


def test_extract_numerics_rarity_with_and_without_trade_level():
    h = "Name Rarity Value Trade Level Type Effect"
    out = g.extract_numerics("arrows", h, "Regular arrows", " Common 10 1 Damage/Utility Deals")
    assert (out["wiki_rarity"], out["wiki_value"], out["wiki_trade_level"]) == ("Common", "10", "1")
    h2 = "Name Rarity Value Type Effect"          # Special arrows: no Trade Level column
    out2 = g.extract_numerics("arrows", h2, "Special arrows", " Common 10 Damage Deals weapon")
    assert (out2["wiki_rarity"], out2["wiki_value"], out2["wiki_trade_level"]) == ("Common", "10", "")


def test_extract_numerics_scroll_spell_level():
    out = g.extract_numerics("scrolls", "", "Level 3 spells", "")
    assert out["wiki_spell_level"] == "3"
    out = g.extract_numerics("scrolls", "", "Cantrips", "")
    assert out["wiki_spell_level"] == "0"


def test_resolve_name_prefix_and_alias():
    by_name = {
        "arrow of acid": {"display": "Arrow of Acid", "guids": ["aaaa"]},
        "wyvern toxin": {"display": "Wyvern Toxin", "guids": ["bbbb"]},
    }
    fw = {}
    for nn, e in by_name.items():
        fw.setdefault(nn.split(" ")[0], []).append((nn, e["display"], e["guids"]))
    for v in fw.values():
        v.sort(key=lambda t: -len(t[0]))
    # longest-prefix match against row text with trailing cell data
    row = {"cleaned": "Arrow of Acid Common 10 1 Damage/Utility", "heur_name": "Arrow of Acid Common 10 1"}
    name, guids, rest, status = g.resolve_name(row, by_name, fw)
    assert name == "Arrow of Acid" and guids == ["aaaa"] and status == "ok"
    assert rest.strip().startswith("Common")
    # alias path: heuristic name mapped through ALIASES
    row2 = {"cleaned": "Wyvern Poison", "heur_name": "Wyvern Poison"}
    name2, guids2, _, status2 = g.resolve_name(row2, by_name, fw)
    assert name2 == "Wyvern Toxin" and guids2 == ["bbbb"] and status2 == "alias"
    # no match at all
    row3 = {"cleaned": "Nonexistent Item 5", "heur_name": "Nonexistent Item"}
    _, guids3, _, status3 = g.resolve_name(row3, by_name, fw)
    assert guids3 == [] and status3 == "unmatched"


EQUIP_FIXTURE = '''
local SUPPORT_POOLS = {
    caster = {
        { "LOOT_SCROLL_MagicMissile_945cd4f0-991b-4663-b72e-790d49fee27e",
          "LOOT_SCROLL_BurningHands_bc00df72-3c98-4bf2-9650-28e08f79b57c" },
        { "LOOT_SCROLL_Web_2eedb4ac-47fa-4039-9684-8b4bb0923a26" },
    },
    ranged = {
        { "ARR_Arrow_Of_Fire_9a142fae-bcea-4e88-a407-16d3b27468b9",
          "ARR_Arrow_Of_Lightning_1b0f095b-cb22-4bf9-aecf-4e5a26504ec8" },
        { "ARR_Arrow_Of_Piercing_eee2f284-1a42-462a-8b38-50bd2e3885c5" },
        { "ARR_Arrow_Of_Lightning_1b0f095b-cb22-4bf9-aecf-4e5a26504ec8" },
    },
    melee = {
        { "CONS_Poison_Serpent_Venom_b0385b93-f525-4740-8126-471a76fa31a2" },
    },
}
local POTION_POOLS = {
    low = {
        { "CONS_Poison_Basic_28645376-e6e8-436a-8e9a-c62877fae07d", 45 },
    },
    top = {
        { "CONS_Poison_Wyvern_eca393b0-3f8e-4862-814b-9e236a0d4129", 15 },
    },
}
local POTION_HEAL = {
    "CONS_Potion_Healing_A_d47006e9-8a51-453d-b200-9e0d42e9bbab",
}
'''


def test_parse_equip_pools():
    pools = g.parse_equip_pools(EQUIP_FIXTURE)
    fire = pools["9a142fae-bcea-4e88-a407-16d3b27468b9"]
    assert fire["placements"] == ["support:ranged:b1"] and fire["bands"] == {"1"}
    assert fire["slots"] == {"Support"}
    # lightning appears in ranged bands 1 AND 3 (fixture has it twice)
    lightning = pools["1b0f095b-cb22-4bf9-aecf-4e5a26504ec8"]
    assert lightning["bands"] == {"1", "3"}
    assert "support:ranged:b1" in lightning["placements"]
    assert "support:ranged:b3" in lightning["placements"]
    # potion pools map low/top to bands 1/3 with Consumables slot
    basic = pools["28645376-e6e8-436a-8e9a-c62877fae07d"]
    assert basic["bands"] == {"1"} and basic["slots"] == {"Consumables"}
    wyvern = pools["eca393b0-3f8e-4862-814b-9e236a0d4129"]
    assert wyvern["bands"] == {"3"} and wyvern["placements"] == ["potions:top"]
    # flat POTION_HEAL list
    heal = pools["d47006e9-8a51-453d-b200-9e0d42e9bbab"]
    assert heal["placements"] == ["potion_heal-baseline"]
    # caster band indexing
    web = pools["2eedb4ac-47fa-4039-9684-8b4bb0923a26"]
    assert web["placements"] == ["support:caster:b2"]


def test_preserve_curation(tmp_path):
    out = tmp_path / "db_loot.csv"
    cols = g.COLUMNS
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerow({c: "" for c in cols} | {"category": "coatings", "name": "Malice",
                                            "keep": "yes", "band": "3", "slot": "Support",
                                            "overriden_valuelevel": "5"})
        w.writerow({c: "" for c in cols} | {"category": "potions", "name": "Owner Added Row",
                                            "keep": "no"})
    fresh = [{c: "" for c in cols} | {"category": "coatings", "name": "Malice",
                                      "keep": "yes", "band": "2", "slot": "Consumables+Support"},
             {c: "" for c in cols} | {"category": "coatings", "name": "Basic Poison"}]
    merged, kept = g.preserve_curation([dict(r) for r in fresh], out)
    malice = next(r for r in merged if r["name"] == "Malice")
    # owner's curation wins over the freshly generated factual state
    assert malice["band"] == "3" and malice["slot"] == "Support"
    assert malice["overriden_valuelevel"] == "5"
    # owner-added row preserved verbatim
    assert kept == 1
    assert any(r["name"] == "Owner Added Row" for r in merged)
    # untouched rows keep generated values
    basic = next(r for r in merged if r["name"] == "Basic Poison")
    assert basic["band"] == ""
