#!/usr/bin/env python3
"""Exact scope and append-only checks for the obs057 H4 paired-portrait probes."""
import contextlib
import importlib.util
import io
import os
import re
import sys
import tempfile
import unittest
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
MODULE_PATH = os.environ.get("GEN_LOOK_TEMPLATES_PATH")
if MODULE_PATH:
    SPEC = importlib.util.spec_from_file_location("gen_look_portrait_probes_under_test", MODULE_PATH)
    G = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(G)
    if os.environ.get("GEN_LOOK_TEMPLATES_WS"):
        G.WS = os.environ["GEN_LOOK_TEMPLATES_WS"]
else:
    import gen_look_templates as G

CITYWATCH_ICON = "c352110b-1462-c45e-5697-dc244e948a91-EQP_END_CityWatch_Melee_(Icon_HalfElf_Male)"
HARPER_ICON = "a682a222-2d89-ccd5-569a-6c20fc482565-_(Icon_Halfling_Male)"
HIGHCIV_ICON = "6070ef4e-d7ae-2f7c-c248-fab45ec2536a-_(Icon_HalfElf_Female)"
DROW_ICON = "c88abef0-86fa-904f-36cd-8985151318b4-_(Icon_Drow_Female)"

# H4 nm: (H3 source filter, [(H4 label, frozen short, H3 source label, Icon, GeneratePortrait)])
EXPECTED = {
    "H4HalfElfMCasterPortrait": ("H3HalfElfMCaster", [
        ("CITYWATCH-PORTRAIT", "H4HalfElfMCasterCitywatchPortrait", "CITYWATCH",
         CITYWATCH_ICON, "Icon_HalfElf_Male"),
    ]),
    "H4HalflingMRangedPortrait": ("H3HalflingMRanged", [
        ("HARPER-PORTRAIT", "H4HalflingMRangedHarperPortrait", "HARPER",
         HARPER_ICON, "Icon_Halfling_Male"),
    ]),
    "H4HalflingMCasterPortrait": ("H3HalflingMCaster", [
        ("HARPER-PORTRAIT", "H4HalflingMCasterHarperPortrait", "HARPER",
         HARPER_ICON, "Icon_Halfling_Male"),
    ]),
    "H4HalfElfFMeleePortrait": ("H3HalfElfFMelee", [
        ("HIGHCIV-PORTRAIT", "H4HalfElfFMeleeHighcivPortrait", "HIGHCIV",
         HIGHCIV_ICON, "Icon_HalfElf_Female"),
        ("HIGHCIV-CLEAR-PORTRAIT", "H4HalfElfFMeleeHighcivClearPortrait", "HIGHCIV-CLEAR",
         HIGHCIV_ICON, "Icon_HalfElf_Female"),
        ("DROW-CONTROL-PORTRAIT", "H4HalfElfFMeleeDrowControlPortrait", "DROW-CONTROL",
         DROW_ICON, "Icon_Drow_Female"),
    ]),
}


def attributes(node):
    return {a.attrib["id"]: a.attrib.get("value", "") for a in node.findall("attribute")}


def generated_nodes(path):
    return {attributes(n)["Name"]: attributes(n) for n in ET.parse(path).getroot().iter("node")
            if n.attrib.get("id") == "GameObjects"}


def look_blocks(lua):
    return re.findall(r"^  \{ idx = \d+, nm = .*?^    \} \},", lua, re.M | re.S)


def source_variant(h3, filter_nm, label):
    entry = h3[filter_nm][1]
    return next(v for v in entry["variants"] if v["label"] == label)


class PortraitProbeTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(hasattr(G, "APPEND_PORTRAIT_DRESSED"),
                        "pre-fix generator has no obs057 paired-portrait probe list")
        self.assertTrue(hasattr(G, "ALL_APPEND_DRESSED"),
                        "pre-fix generator has no combined append-only probe list")

    def test_exact_scope_changes_only_name_and_paired_portrait_from_h3(self):
        h3 = {entry["nm"]: (base, entry) for base, entry in G.APPEND_DRESSED}
        actual = {entry["nm"]: (base, entry) for base, entry in G.APPEND_PORTRAIT_DRESSED}
        self.assertEqual(set(actual), set(EXPECTED))
        self.assertEqual(len(G.APPEND_PORTRAIT_DRESSED), 4)
        self.assertEqual(sum(len(entry["variants"]) for _, entry in G.APPEND_PORTRAIT_DRESSED), 6)
        self.assertEqual(G.ALL_APPEND_DRESSED,
                         G.APPEND_DRESSED + G.APPEND_PORTRAIT_DRESSED
                         + G.APPEND_EXACT_ROOT_DRESSED)
        self.assertEqual(len(G.APPEND_DRESSED), 7)
        self.assertEqual(sum(len(entry["variants"]) for _, entry in G.APPEND_DRESSED), 27)

        for nm, (source_nm, expected_variants) in EXPECTED.items():
            base, entry = actual[nm]
            source_base, _ = h3[source_nm]
            self.assertEqual(base, source_base, nm)
            self.assertNotIn("pool", entry, nm)
            self.assertEqual([v["label"] for v in entry["variants"]],
                             [v[0] for v in expected_variants], nm)
            self.assertEqual([v["short"] for v in entry["variants"]],
                             [v[1] for v in expected_variants], nm)
            for variant, (_, _, source_label, icon, generate) in zip(entry["variants"], expected_variants):
                source = source_variant(h3, source_nm, source_label)
                self.assertEqual(variant["stats"], source["stats"], nm)
                self.assertEqual(variant["cvrid"], source["cvrid"], nm)
                self.assertEqual("visual" in variant, "visual" in source, nm)
                if "visual" in source:
                    self.assertEqual(variant["visual"], source["visual"], nm)
                self.assertEqual(variant["icon"], icon, nm)
                self.assertEqual(variant["generate_portrait"], generate, nm)
                self.assertEqual(re.search(r"_\(([^)]+)\)$", icon).group(1), generate, nm)
                for field in ("parent", "look", "equipment"):
                    self.assertNotIn(field, variant, nm)

        # The CITYWATCH pair is not newly invented: it is the exact obs043 owner-proven pair.
        proven = next(v for e in G.DRESSED.values() for v in e["variants"]
                      if v["short"] == "HalfElfMCommonerCityWatch")
        self.assertEqual(proven["icon"], CITYWATCH_ICON)
        self.assertEqual(proven["generate_portrait"], "Icon_HalfElf_Male")
        all_shorts = [v["short"] for e in list(G.DRESSED.values()) + [e for _, e in G.ALL_APPEND_DRESSED]
                      for v in e["variants"]]
        self.assertEqual(len(all_shorts), len(set(all_shorts)))

    def test_generation_appends_h4_and_preserves_every_h3_node_and_filter(self):
        old_out_tpl, old_out_lua = G.OUT_TPL, G.OUT_LUA
        with tempfile.TemporaryDirectory() as tmp:
            G.OUT_TPL = str(Path(tmp) / "ChaosDressed.lsx")
            G.OUT_LUA = str(Path(tmp) / "LookTemplates.lua")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(G.main(), 0)
                nodes = generated_nodes(G.OUT_TPL)
                self.assertEqual(len(nodes), 218)
                h3 = {entry["nm"]: (base, entry) for base, entry in G.APPEND_DRESSED}
                actual = {entry["nm"]: (base, entry) for base, entry in G.APPEND_PORTRAIT_DRESSED}
                expected_names = set()
                for nm, (source_nm, expected_variants) in EXPECTED.items():
                    base, entry = actual[nm]
                    for variant, (_, short, source_label, icon, generate) in zip(entry["variants"], expected_variants):
                        name = f"CHAOSDRESSED_{short}"
                        expected_names.add(name)
                        source = source_variant(h3, source_nm, source_label)
                        node = nodes[name]
                        self.assertEqual(node["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, name)), name)
                        self.assertEqual(node["ParentTemplateId"], base.rsplit("_", 1)[1], name)
                        self.assertEqual(node["Stats"], source["stats"], name)
                        self.assertEqual(node["CharacterVisualResourceID"], source["cvrid"], name)
                        self.assertEqual(node["Icon"], icon, name)
                        self.assertEqual(node["GeneratePortrait"], generate, name)
                        self.assertEqual("VisualTemplate" in node, "visual" in source, name)
                        if "visual" in source:
                            self.assertEqual(node["VisualTemplate"], source["visual"], name)
                        for field in ("LevelOverride", "Equipment"):
                            self.assertNotIn(field, node, name)

                # H3 remains the no-explicit-portrait control ladder.
                for _, entry in G.APPEND_DRESSED:
                    for variant in entry["variants"]:
                        node = nodes[f"CHAOSDRESSED_{variant['short']}"]
                        self.assertNotIn("Icon", node)
                        self.assertNotIn("GeneratePortrait", node)
                for _, entry in G.APPEND_EXACT_ROOT_DRESSED:
                    for variant in entry["variants"]:
                        expected_names.add(f"CHAOSDRESSED_{variant['short']}")

                lua = Path(G.OUT_LUA).read_text()
                live = lua.split("CHAOS_LOOK = {", 1)[0]
                mappings = [line for line in live.splitlines() if line.lstrip().startswith('["')]
                self.assertEqual(len(mappings), 115)
                for base, _ in G.ALL_APPEND_DRESSED:
                    self.assertNotIn(base, live)
                rows = re.findall(r'^  \{ idx = (\d+), nm = "([^"]+)", base = "([^"]+)", dressed = "([^"]*)"', lua, re.M)
                self.assertEqual(len(rows), 139)
                self.assertEqual([int(row[0]) for row in rows], list(range(1, 140)))
                self.assertEqual([row[1] for row in rows[132:136]], sorted(EXPECTED))
                self.assertTrue(all(row[3] == "" for row in rows[132:136]))
                for nm, (_, expected_variants) in EXPECTED.items():
                    block = lua.split(f'nm = "{nm}"', 1)[1].split("} },", 1)[0]
                    for label, _, _, icon, generate in expected_variants:
                        self.assertIn(f'label = "{label}"', block)
                        self.assertIn(f'icon = "{icon}"', block)
                        self.assertIn(f'generatePortrait = "{generate}"', block)

                baseline_lua = os.environ.get("H4_BASELINE_LUA")
                baseline_lsx = os.environ.get("H4_BASELINE_LSX")
                if baseline_lua or baseline_lsx:
                    self.assertTrue(baseline_lua and baseline_lsx)
                    old_lua = Path(baseline_lua).read_text()
                    old_nodes = generated_nodes(baseline_lsx)
                    self.assertEqual(len(old_nodes), 206)
                    self.assertEqual(len(look_blocks(old_lua)), 132)
                    self.assertEqual({name for name in old_nodes if old_nodes[name] != nodes.get(name)}, set())
                    self.assertEqual(set(nodes) - set(old_nodes), expected_names)
                    self.assertEqual(look_blocks(lua)[:132], look_blocks(old_lua))
                    self.assertEqual(live, old_lua.split("CHAOS_LOOK = {", 1)[0])
            finally:
                G.OUT_TPL, G.OUT_LUA = old_out_tpl, old_out_lua


if __name__ == "__main__":
    unittest.main()
