#!/usr/bin/env python3
"""Exact-scope checks for obs061 H5 probes and their obs062 production promotion."""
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
    SPEC = importlib.util.spec_from_file_location("gen_look_exact_root_probes_under_test", MODULE_PATH)
    G = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(G)
    if os.environ.get("GEN_LOOK_TEMPLATES_WS"):
        G.WS = os.environ["GEN_LOOK_TEMPLATES_WS"]
else:
    import gen_look_templates as G

REFUGEE = "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e"
HARPER = "a682a222-2d89-ccd5-569a-6c20fc482565"
OLD_GUARD_ICON = "e682cca7-3c57-475a-66a2-e7e4d1726afe-_(Icon_Halfling_Male)"
HALFLING_PARENT = "0fc1e8e9-18e2-407f-8ee2-4de350f15b5f"

# filter: (exact production composite id, stats, level)
EXPECTED = {
    "H5DruidShifterL11": (
        "CHAOST_druid_shifter_L11_halfling_m_d74818c9-93e4-5360-9eef-fca52516630c",
        "CHAOST_druid_shifter_L11", "11"),
    "H5FighterDualL11": (
        "CHAOST_fighter_dual_L11_halfling_m_39a0ed84-eb81-502f-934c-ea3b0cf0c955",
        "CHAOST_fighter_dual_L11", "11"),
    "H5FighterBruteL8": (
        "CHAOST_fighter_brute_L8_halfling_m_c83435e8-a800-56ee-838c-6eb096413ad6",
        "CHAOST_fighter_brute_L8", "8"),
}


def attributes(node):
    return {a.attrib["id"]: a.attrib.get("value", a.attrib.get("handle", ""))
            for a in node.findall("attribute")}


def generated_nodes(path):
    return {attributes(n)["Name"]: attributes(n) for n in ET.parse(path).getroot().iter("node")
            if n.attrib.get("id") == "GameObjects"}


def look_blocks(lua):
    return re.findall(r"^  \{ idx = \d+, nm = .*?^    \} \},", lua, re.M | re.S)


class ExactRootProbeTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(hasattr(G, "APPEND_EXACT_ROOT_DRESSED"),
                        "pre-fix generator has no obs061 exact-root probe list")
        self.assertEqual(G.ALL_APPEND_DRESSED,
                         G.APPEND_DRESSED + G.APPEND_PORTRAIT_DRESSED
                         + G.APPEND_EXACT_ROOT_DRESSED)

    def test_exact_scope_and_real_production_roots(self):
        actual = {entry["nm"]: (base, entry) for base, entry in G.APPEND_EXACT_ROOT_DRESSED}
        self.assertEqual(set(actual), set(EXPECTED))
        self.assertEqual(len(G.APPEND_EXACT_ROOT_DRESSED), 3)
        self.assertEqual(sum(len(entry["variants"]) for _, entry in G.APPEND_EXACT_ROOT_DRESSED), 6)
        teams_path = Path(G.WS) / "Public/ChaosReinforcements/RootTemplates/ChaosTeams.lsx"
        teams = generated_nodes(teams_path)
        for nm, (expected_base, stats, level) in EXPECTED.items():
            base, entry = actual[nm]
            self.assertEqual(base, expected_base, nm)
            self.assertNotIn("pool", entry, nm)
            base_name, mapkey = base.rsplit("_", 1)
            root = teams[base_name]
            self.assertEqual(root["MapKey"], mapkey, nm)
            self.assertEqual(root["Stats"], stats, nm)
            self.assertEqual(root["LevelOverride"], level, nm)
            self.assertEqual(root["ParentTemplateId"], HALFLING_PARENT, nm)
            # obs062 promoted only these three production bases to HARPER. The
            # minted REFUGEE-CONTROL below still preserves the old-donor comparison.
            self.assertEqual(root["CharacterVisualResourceID"], HARPER, nm)
            self.assertEqual(root["Icon"], OLD_GUARD_ICON, nm)
            self.assertNotIn("VisualTemplate", root, nm)
            self.assertNotIn("Equipment", root, nm)
            self.assertNotIn("GeneratePortrait", root, nm)
            variants = entry["variants"]
            self.assertEqual([v["label"] for v in variants], ["REFUGEE-CONTROL", "HARPER"], nm)
            self.assertEqual([v["short"] for v in variants],
                             [nm + "RefugeeControl", nm + "Harper"], nm)
            self.assertEqual([v["cvrid"] for v in variants], [REFUGEE, HARPER], nm)
            for variant in variants:
                self.assertEqual(variant["stats"], stats, nm)
                for field in ("parent", "visual", "equipment", "icon", "generate_portrait", "look"):
                    self.assertNotIn(field, variant, (nm, field))
        brute_base = EXPECTED["H5FighterBruteL8"][0]
        self.assertIn(brute_base, G.DRESSED)  # intentional second ladder on frozen H2Brute
        self.assertEqual(G.DRESSED[brute_base]["nm"], "H2Brute")
        self.assertNotIn("Halflings_Male_Harper_Melee_d2254595-972e-4286-bd5e-ba4bed78b9fd",
                         {base for base, _ in G.APPEND_EXACT_ROOT_DRESSED})

    def test_generation_is_exact_ab_and_append_only(self):
        old_out_tpl, old_out_lua = G.OUT_TPL, G.OUT_LUA
        teams_path = Path(G.WS) / "Public/ChaosReinforcements/RootTemplates/ChaosTeams.lsx"
        teams_before = teams_path.read_bytes()
        actual = {entry["nm"]: (base, entry) for base, entry in G.APPEND_EXACT_ROOT_DRESSED}
        with tempfile.TemporaryDirectory() as tmp:
            G.OUT_TPL = str(Path(tmp) / "ChaosDressed.lsx")
            G.OUT_LUA = str(Path(tmp) / "LookTemplates.lua")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(G.main(), 0)
                self.assertEqual(teams_path.read_bytes(), teams_before)
                raw = Path(G.OUT_TPL).read_bytes()
                self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))
                nodes = generated_nodes(G.OUT_TPL)
                self.assertEqual(len(nodes), 218)  # 212 pre-H5 + six exact-root probes
                expected_names = set()
                for nm, (base, entry) in actual.items():
                    mapkey = base.rsplit("_", 1)[1]
                    pair = {}
                    for variant in entry["variants"]:
                        name = f"CHAOSDRESSED_{variant['short']}"
                        expected_names.add(name)
                        node = nodes[name]
                        pair[variant["label"]] = node
                        self.assertEqual(node["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, name)), name)
                        self.assertEqual(node["ParentTemplateId"], mapkey, name)
                        self.assertEqual(node["Stats"], variant["stats"], name)
                        self.assertEqual(node["CharacterVisualResourceID"], variant["cvrid"], name)
                        for field in ("VisualTemplate", "Equipment", "LevelOverride", "Icon",
                                      "GeneratePortrait", "DisplayName"):
                            self.assertNotIn(field, node, (name, field))
                    control = pair["REFUGEE-CONTROL"]
                    harper = pair["HARPER"]
                    changed = {key for key in set(control) | set(harper)
                               if control.get(key) != harper.get(key)}
                    self.assertEqual(changed, {"Name", "MapKey", "CharacterVisualResourceID"}, nm)
                    self.assertEqual(control["CharacterVisualResourceID"], REFUGEE, nm)
                    self.assertEqual(harper["CharacterVisualResourceID"], HARPER, nm)

                lua = Path(G.OUT_LUA).read_text()
                live = lua.split("CHAOS_LOOK = {", 1)[0]
                mappings = [line for line in live.splitlines() if line.lstrip().startswith('["')]
                self.assertEqual(len(mappings), 115)
                for base, _ in G.APPEND_EXACT_ROOT_DRESSED:
                    self.assertNotIn(base, live)
                rows = re.findall(r'^  \{ idx = (\d+), nm = "([^"]+)", base = "([^"]+)", dressed = "([^"]*)"', lua, re.M)
                self.assertEqual(len(rows), 139)
                self.assertEqual([int(row[0]) for row in rows], list(range(1, 140)))
                self.assertEqual([row[1] for row in rows[-3:]], sorted(EXPECTED))
                self.assertTrue(all(row[3] == "" for row in rows[-3:]))

                baseline_lua = os.environ.get("H5_BASELINE_LUA")
                baseline_lsx = os.environ.get("H5_BASELINE_LSX")
                if baseline_lua or baseline_lsx:
                    self.assertTrue(baseline_lua and baseline_lsx)
                    old_lua = Path(baseline_lua).read_text()
                    old_nodes = generated_nodes(baseline_lsx)
                    self.assertEqual(len(old_nodes), 212)
                    self.assertEqual({name for name in old_nodes if old_nodes[name] != nodes.get(name)}, set())
                    self.assertEqual(set(nodes) - set(old_nodes), expected_names)
                    old_blocks = look_blocks(old_lua)
                    self.assertEqual(len(old_blocks), 136)
                    self.assertEqual(look_blocks(lua)[:136], old_blocks)
                    self.assertEqual(live, old_lua.split("CHAOS_LOOK = {", 1)[0])
            finally:
                G.OUT_TPL, G.OUT_LUA = old_out_tpl, old_out_lua


if __name__ == "__main__":
    unittest.main()
