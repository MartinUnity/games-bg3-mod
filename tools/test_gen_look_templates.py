#!/usr/bin/env python3
"""Regression fixtures for tools/gen_look_templates.py, including the obs028 CHAOST probe.

Hermetic: generation is redirected to a temporary directory; repo outputs are never touched.
Run directly or through pytest:
    python3 tools/test_gen_look_templates.py -v
    python3 -m pytest tools/test_gen_look_templates.py -v
"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

MODULE_PATH = os.environ.get("GEN_LOOK_TEMPLATES_PATH")
if MODULE_PATH:
    SPEC = importlib.util.spec_from_file_location("gen_look_templates_under_test", MODULE_PATH)
    G = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(G)
    if os.environ.get("GEN_LOOK_TEMPLATES_WS"):
        G.WS = os.environ["GEN_LOOK_TEMPLATES_WS"]
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_look_templates as G

BASE_ID = "CHAOST_fighter_dual_L8_halfling_m_7c8aaae0-2ebd-5096-9029-8010a34b7522"
BASE_MAPKEY = "7c8aaae0-2ebd-5096-9029-8010a34b7522"
CURRENT_CVRID = "e682cca7-3c57-475a-66a2-e7e4d1726afe"
PARENT_CVRID = "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e"


def attributes(node):
    return {a.attrib["id"]: a.attrib.get("value", "") for a in node.findall("attribute")}


def generated_nodes(path):
    root = ET.parse(path).getroot()
    return {
        attributes(node)["Name"]: attributes(node)
        for node in root.iter("node")
        if node.attrib.get("id") == "GameObjects"
    }


class LookTemplateTests(unittest.TestCase):
    def test_mint_supports_spawn_time_equipment(self):
        name = "CHAOSDRESSED_EquipmentFixture"
        node, dressed_id, mapkey = G.mint(name, BASE_MAPKEY, {
            "stats": "CHAOST_fighter_dual_L8",
            "cvrid": CURRENT_CVRID,
            "equipment": "EQ_Underwear_Halflings",
        })
        self.assertIn('<attribute id="Equipment" type="FixedString" value="EQ_Underwear_Halflings" />', node)
        self.assertIn(f'<attribute id="CharacterVisualResourceID" type="FixedString" value="{CURRENT_CVRID}" />', node)
        self.assertNotIn('id="VisualTemplate"', node)
        self.assertEqual(mapkey, str(uuid.uuid5(G.TEMPLATE_NS, name)))
        self.assertEqual(dressed_id, f"{name}_{mapkey}")

    def test_obs028_entry_is_probe_only_with_exact_delta(self):
        self.assertIn(BASE_ID, G.DRESSED)
        entry = G.DRESSED[BASE_ID]
        self.assertNotIn("pool", entry)
        self.assertEqual(entry["nm"], "Halfling Team")
        self.assertEqual([v["label"] for v in entry["variants"]], ["EQ-UNDERWEAR", "PARENT-BODY"])
        eq, parent = entry["variants"]
        self.assertEqual(eq["stats"], "CHAOST_fighter_dual_L8")
        self.assertEqual(eq["cvrid"], CURRENT_CVRID)
        self.assertEqual(eq["equipment"], "EQ_Underwear_Halflings")
        self.assertEqual(parent["stats"], "CHAOST_fighter_dual_L8")
        self.assertEqual(parent["cvrid"], PARENT_CVRID)
        self.assertNotIn("equipment", parent)
        self.assertEqual(len(G.DRESSED), 14)
        self.assertEqual(sum(len(e["variants"]) for e in G.DRESSED.values()), 19)
        self.assertEqual(sum(1 for e in G.DRESSED.values() if e.get("pool")), 13)
        self.assertEqual(sum(1 for e in G.DRESSED.values() if not e.get("pool")), 1)

    def test_base_id_matches_the_real_chaost_parent(self):
        source = Path(G.WS) / "Public" / "ChaosReinforcements" / "RootTemplates" / "ChaosTeams.lsx"
        nodes = generated_nodes(source)
        base_name = "CHAOST_fighter_dual_L8_halfling_m"
        self.assertIn(base_name, nodes)
        self.assertEqual(nodes[base_name]["MapKey"], BASE_MAPKEY)
        self.assertEqual(nodes[base_name]["Stats"], "CHAOST_fighter_dual_L8")
        self.assertEqual(nodes[base_name]["CharacterVisualResourceID"], CURRENT_CVRID)
        self.assertTrue(BASE_ID.endswith(BASE_MAPKEY))

    def test_generation_is_deterministic_and_never_promotes_the_probe(self):
        old_out_tpl, old_out_lua = G.OUT_TPL, G.OUT_LUA
        with tempfile.TemporaryDirectory() as tmp:
            G.OUT_TPL = str(Path(tmp) / "ChaosDressed.lsx")
            G.OUT_LUA = str(Path(tmp) / "LookTemplates.lua")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(G.main(), 0)
                first_lsx = Path(G.OUT_TPL).read_bytes()
                first_lua = Path(G.OUT_LUA).read_bytes()
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(G.main(), 0)
                self.assertEqual(first_lsx, Path(G.OUT_TPL).read_bytes())
                self.assertEqual(first_lua, Path(G.OUT_LUA).read_bytes())

                nodes = generated_nodes(G.OUT_TPL)
                self.assertEqual(len(nodes), 19)
                eq_name = "CHAOSDRESSED_HalflingTeamEqUnderwear"
                parent_name = "CHAOSDRESSED_HalflingTeamParentBody"
                self.assertIn(eq_name, nodes)
                self.assertIn(parent_name, nodes)
                eq = nodes[eq_name]
                self.assertEqual(eq["ParentTemplateId"], BASE_MAPKEY)
                self.assertEqual(eq["Stats"], "CHAOST_fighter_dual_L8")
                self.assertEqual(eq["CharacterVisualResourceID"], CURRENT_CVRID)
                self.assertEqual(eq["Equipment"], "EQ_Underwear_Halflings")
                self.assertNotIn("VisualTemplate", eq)
                self.assertEqual(eq["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, eq_name)))
                parent = nodes[parent_name]
                self.assertEqual(parent["ParentTemplateId"], BASE_MAPKEY)
                self.assertEqual(parent["Stats"], "CHAOST_fighter_dual_L8")
                self.assertEqual(parent["CharacterVisualResourceID"], PARENT_CVRID)
                self.assertNotIn("Equipment", parent)
                self.assertEqual(parent["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, parent_name)))

                lua = first_lua.decode("utf-8")
                live_section = lua.split("CHAOS_LOOK = {", 1)[0]
                self.assertNotIn(BASE_ID, live_section)
                mapping_lines = [line for line in live_section.splitlines() if line.lstrip().startswith('["')]
                self.assertEqual(len(mapping_lines), 13)
                for pool_id, entry in G.DRESSED.items():
                    if entry.get("pool"):
                        self.assertIn(f'["{pool_id}"]', live_section)
                self.assertIn('nm = "Halfling Team"', lua)
                self.assertIn(f'base = "{BASE_ID}"', lua)
                self.assertIn('label = "EQ-UNDERWEAR"', lua)
                self.assertIn('equipment = "EQ_Underwear_Halflings"', lua)
                self.assertIn('label = "PARENT-BODY"', lua)
                self.assertIn(f'cvrid = "{PARENT_CVRID}"', lua)
            finally:
                G.OUT_TPL, G.OUT_LUA = old_out_tpl, old_out_lua


if __name__ == "__main__":
    unittest.main()
