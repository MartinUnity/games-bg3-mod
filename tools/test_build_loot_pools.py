#!/usr/bin/env python3
"""Tests for tools/build_loot_pools.py — fixture CSVs plus a smoke test on the
real curated tools/db_loot.csv. Run: python3 -m pytest tools/test_build_loot_pools.py -q
"""
import csv
import importlib.util
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parent / "build_loot_pools.py"
spec = importlib.util.spec_from_file_location("build_loot_pools", TOOL)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

COLS = ["category", "section", "name", "template_id", "stats_entry", "guid",
        "join_status", "wiki_value", "wiki_trade_level", "wiki_rarity",
        "wiki_throwable", "wiki_spell_level", "vanilla_valuelevel",
        "vanilla_rarity", "current_placement", "parse_note",
        "keep", "band", "overriden_valuelevel", "slot"]

TID_SCROLL = "LOOT_SCROLL_Fireball_79d2bb95-53fc-4e41-a004-5e1b83db8de7"
TID_POISON = "CONS_Poison_Wyvern_eca393b0-3f8e-4862-814b-9e236a0d4129"
TID_ARROW = "ARR_Arrow_Of_Fire_9a142fae-bcea-4e88-a407-16d3b27468b9"
TID_POTION = "CONS_Potion_Healing_A_d47006e9-8a51-453d-b200-9e0d42e9bbab"
TID_GRENADE = "ALCH_Solution_Grenade_Web_a4d98266-948b-4467-96cd-6a316f37ceda"


def write_csv(tmp_path, rows):
    p = tmp_path / "db_loot.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({c: "" for c in COLS} | r)
    return p


def row(**kw):
    return kw


def test_pool_membership_and_multiband(tmp_path):
    csv_path = write_csv(tmp_path, [
        row(category="scrolls", name="Scroll of Fireball", template_id=TID_SCROLL,
            keep="yes", band="3", slot="Support", wiki_spell_level="3"),
        row(category="coatings", name="Wyvern Toxin", template_id=TID_POISON,
            keep="yes", band="2;3", slot="Consumables+Support"),
        row(category="arrows", name="Arrow of Fire", template_id=TID_ARROW,
            keep="yes", band="1;2;3", slot="Support"),
        row(category="potions", name="Potion of Healing", template_id=TID_POTION,
            keep="yes", band="1", slot="Consumables"),
        row(category="grenades", name="Web Grenade", template_id=TID_GRENADE,
            keep="yes", band="2", slot="Support"),
        row(category="arrows", name="Arrow of Ice", template_id="ARR_Arrow_Of_Ice_2e297d80-823b-4200-926e-6ca23f488090",
            keep="no", band="1", slot="Support"),                      # excluded
    ])
    pools, levels, warnings, skipped = g.build(csv_path)
    assert not skipped
    # multi-band tags put the item in every tagged pool
    assert TID_POISON in pools["support"]["melee"][2] and TID_POISON in pools["support"]["melee"][3]
    assert TID_POISON not in pools["support"]["melee"][1]
    assert TID_POISON in pools["consumables"][2] and TID_POISON in pools["consumables"][3]
    assert TID_ARROW in pools["support"][ranged := "ranged"][1] and TID_ARROW in pools["support"]["ranged"][3]
    assert TID_SCROLL in pools["support"]["caster"][3] and TID_SCROLL not in pools["support"]["caster"][1]
    assert TID_POTION in pools["consumables"][1] and TID_POTION not in pools["consumables"][2]
    assert TID_GRENADE in pools["support"]["melee"][2]
    # keep=no row excluded everywhere
    assert all("2e297d80" not in t for role in pools["support"].values() for b in role.values() for t in b)
    # scroll level: registry knows Fireball (lvl 3)
    assert levels[TID_SCROLL] == 3


def test_blank_slot_defaults_warn(tmp_path):
    csv_path = write_csv(tmp_path, [
        row(category="scrolls", name="Scroll of Cone of Cold",
            template_id="LOOT_SCROLL_ConeOfCold_e81e7b31-8e7a-4fc1-977a-2f2b3c4d5e6f",
            keep="yes", band="3", slot="", wiki_spell_level="5"),
        row(category="potions", name="Potion of Healing", template_id=TID_POTION,
            keep="yes", band="1", slot=""),
    ])
    pools, levels, warnings, skipped = g.build(csv_path)
    assert not skipped
    assert any("Cone of Cold" in w and "caster" in w for w in warnings)
    assert any("Potion of Healing" in w and "consumables" in w for w in warnings)
    assert any("ConeOfCold" in t for t in pools["support"]["caster"][3])
    assert TID_POTION in pools["consumables"][1]


def test_skips_and_fail_closed(tmp_path):
    csv_path = write_csv(tmp_path, [
        row(category="scrolls", name="No Template Row", template_id="",
            keep="yes", band="1", slot="Support"),
        row(category="arrows", name="Bad Band Row", template_id=TID_ARROW,
            keep="yes", band="4", slot="Support"),
        row(category="arrows", name="Empty Band Row", template_id=TID_ARROW,
            keep="yes", band="", slot="Support"),
        # scroll with no registry entry and no wiki level -> excluded from caster pool
        row(category="scrolls", name="Scroll of Unregistryable Spell",
            template_id="LOOT_SCROLL_Unregistryable_11111111-2222-3333-4444-555555555555",
            keep="yes", band="1", slot="Support", wiki_spell_level=""),
    ])
    pools, levels, warnings, skipped = g.build(csv_path)
    assert len(skipped) == 3
    assert any("template_id" in why for _, why in skipped)
    assert any("band" in why for _, why in skipped)
    # fail-closed scroll landed in a warning and is NOT in the caster pool
    assert any("EXCLUDED" in w for w in warnings)
    assert all("Unregistryable" not in t for b in pools["support"]["caster"].values() for t in b)


def test_emit_lua_shape(tmp_path):
    csv_path = write_csv(tmp_path, [
        row(category="scrolls", name="Scroll of Fireball", template_id=TID_SCROLL,
            keep="yes", band="3", slot="Support", wiki_spell_level="3"),
    ])
    pools, levels, _, _ = g.build(csv_path)
    lua = g.emit_lua(pools, levels)
    assert lua.startswith("-- Auto-generated by tools/build_loot_pools.py")
    assert "LOOT_POOLS = {" in lua and "LOOT_SCROLL_LEVELS = {" in lua
    assert f'"{TID_SCROLL}"' in lua
    assert f'["{TID_SCROLL}"] = 3' in lua


def test_real_curated_csv_smoke():
    """The real curated sheet must build cleanly and pin key memberships."""
    pools, levels, warnings, skipped = g.build()
    assert skipped == [], f"kept rows skipped: {skipped}"
    # only the three known blank-slot defaults warn
    assert len(warnings) == 3, warnings
    wyvern = "CONS_Poison_Wyvern_eca393b0-3f8e-4862-814b-9e236a0d4129"
    smoke = "ARR_Arrow_Of_Smokepowder_0788a2bb-c732-4ebb-abf9-2ef150f509be"
    basic = "CONS_Poison_Basic_28645376-e6e8-436a-8e9a-c62877fae07d"
    assert wyvern in pools["consumables"][3] and wyvern in pools["support"]["melee"][3]
    assert wyvern not in pools["consumables"][1]
    assert smoke in pools["support"]["ranged"][3] and smoke not in pools["support"]["ranged"][1]
    assert basic in pools["consumables"][1] and basic in pools["consumables"][2]
    # every emitted scroll level is a sane BG3 level
    assert all(0 <= lv <= 6 for lv in levels.values())
    assert len(levels) == 41          # pinned to the current curation (41 kept scrolls)
