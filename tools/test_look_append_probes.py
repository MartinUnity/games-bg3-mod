#!/usr/bin/env python3
"""Exact scope and append-only generation checks for the H3/H4 visual probes."""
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
    SPEC = importlib.util.spec_from_file_location("gen_look_append_probes_under_test", MODULE_PATH)
    G = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(G)
    if os.environ.get("GEN_LOOK_TEMPLATES_WS"):
        G.WS = os.environ["GEN_LOOK_TEMPLATES_WS"]
else:
    import gen_look_templates as G

CITYWATCH = "c352110b-1462-c45e-5697-dc244e948a91"
REFUGEE = "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e"
HARPER = "a682a222-2d89-ccd5-569a-6c20fc482565"
HIGHCIV = "6070ef4e-d7ae-2f7c-c248-fab45ec2536a"
DROW = "c88abef0-86fa-904f-36cd-8985151318b4"
DROWCIV = "28ba06b8-741e-349a-da9d-b0c130796b6e"

# nm: (real base template id, real stats, [(label, frozen short, CVRID, clear VisualTemplate)])
EXPECTED = {
    "H3HalfElfMCaster": (
        "CHAOST_wizard_L8_halfelf_m_a5269fa0-9cbc-5969-97cf-afb506f5fca0", "CHAOST_wizard_L8", [
            ("OLD", "H3HalfElfMCasterOld", "f87255bc-40a8-a7ec-efd4-a650181719d9", False),
            ("CITYWATCH", "H3HalfElfMCasterCitywatch", CITYWATCH, False),
            ("CITYWATCH-CLEAR", "H3HalfElfMCasterCitywatchClear", CITYWATCH, True),
        ]),
    "H3HalflingMRanged": (
        "CHAOST_ranger_L8_halfling_m_0fab5e35-6135-5734-b468-c369860a3ff2", "CHAOST_ranger_L8", [
            ("OLD", "H3HalflingMRangedOld", "9e36debd-d0de-08bc-dac8-884d75c8f078", False),
            ("REFUGEE", "H3HalflingMRangedRefugee", REFUGEE, False),
            ("REFUGEE-CLEAR", "H3HalflingMRangedRefugeeClear", REFUGEE, True),
            ("HARPER", "H3HalflingMRangedHarper", HARPER, False),
        ]),
    "H3HalflingMCaster": (
        "CHAOST_wizard_L8_halfling_m_fe3af2e1-a72b-529d-8749-ccf7888379b3", "CHAOST_wizard_L8", [
            ("OLD", "H3HalflingMCasterOld", "91d0c768-02d0-054d-ed11-231ddb33292e", False),
            ("REFUGEE", "H3HalflingMCasterRefugee", REFUGEE, False),
            ("REFUGEE-CLEAR", "H3HalflingMCasterRefugeeClear", REFUGEE, True),
            ("HARPER", "H3HalflingMCasterHarper", HARPER, False),
        ]),
    "H3HalfElfFMelee": (
        "HalfElves_Female_High_Guard_Melee_772eb5f4-f9a3-480e-90b1-25b0ba107a44", "HalfElf_Melee", [
            ("OLD", "H3HalfElfFMeleeOld", "80ef47f8-58e4-a6f0-e19a-45cd2895187f", False),
            ("HIGHCIV", "H3HalfElfFMeleeHighciv", HIGHCIV, False),
            ("HIGHCIV-CLEAR", "H3HalfElfFMeleeHighcivClear", HIGHCIV, True),
            ("DROWCIV", "H3HalfElfFMeleeDrowciv", DROWCIV, False),
            ("DROW-CONTROL", "H3HalfElfFMeleeDrowControl", DROW, False),
        ]),
    "H3HalfElfFCaster": (
        "HalfElves_Female_High_Guard_Caster_798ee8f7-358e-4664-89dd-38cba4743ea3", "HalfElf_Caster", [
            ("OLD", "H3HalfElfFCasterOld", "69eec15b-8b91-2b8f-4056-223ecf1bbd14", False),
            ("HIGHCIV", "H3HalfElfFCasterHighciv", HIGHCIV, False),
            ("DROW-CONTROL", "H3HalfElfFCasterDrowControl", DROW, False),
        ]),
    "H3HalflingBase": (
        "BASE_Halflings_4ee6c70a-510b-4b4f-915a-0218fa444f4d", "Halfling_Commoner", [
            ("OLD", "H3HalflingBaseOld", "13b8a6c9-8b6d-c374-a17f-96e801ef6b18", False),
            ("REFUGEE", "H3HalflingBaseRefugee", REFUGEE, False),
            ("REFUGEE-CLEAR", "H3HalflingBaseRefugeeClear", REFUGEE, True),
            ("HARPER", "H3HalflingBaseHarper", HARPER, False),
        ]),
    "H3HalflingMFlamingFistCaster": (
        "Halflings_Male_FlamingFist_Caster_c3bd4282-766d-401f-86d4-415182420ac1", "Halfling_Caster", [
            ("OLD", "H3HalflingMFlamingFistCasterOld", "9527c9d2-9c3c-278e-a236-bc88c7dae076", False),
            ("REFUGEE", "H3HalflingMFlamingFistCasterRefugee", REFUGEE, False),
            ("REFUGEE-CLEAR", "H3HalflingMFlamingFistCasterRefugeeClear", REFUGEE, True),
            ("HARPER", "H3HalflingMFlamingFistCasterHarper", HARPER, False),
        ]),
}


def attributes(node):
    return {a.attrib["id"]: a.attrib.get("value", "") for a in node.findall("attribute")}


def generated_nodes(path):
    return {attributes(n)["Name"]: attributes(n) for n in ET.parse(path).getroot().iter("node")
            if n.attrib.get("id") == "GameObjects"}


def look_blocks(lua):
    return re.findall(r"^  \{ idx = \d+, nm = .*?^    \} \},", lua, re.M | re.S)


class AppendProbeTests(unittest.TestCase):
    def test_exact_scope_and_real_parents(self):
        actual = {entry["nm"]: (base, entry) for base, entry in G.APPEND_DRESSED}
        self.assertEqual(set(actual), set(EXPECTED))
        self.assertEqual(len(G.APPEND_DRESSED), 7)
        self.assertEqual(sum(len(entry["variants"]) for _, entry in G.APPEND_DRESSED), 27)
        all_shorts = [v["short"] for e in list(G.DRESSED.values()) + [e for _, e in G.ALL_APPEND_DRESSED]
                      for v in e["variants"]]
        self.assertEqual(len(all_shorts), len(set(all_shorts)))
        teams_path = Path(G.WS) / "Public/ChaosReinforcements/RootTemplates/ChaosTeams.lsx"
        teams = generated_nodes(teams_path)
        creature_db = (Path(G.WS) / "Mods/ChaosReinforcements/ScriptExtender/Lua/Server/CreatureDB.lua").read_text()
        for nm, (expected_base, stats, variants) in EXPECTED.items():
            base, entry = actual[nm]
            self.assertEqual(base, expected_base, nm)
            self.assertNotIn("pool", entry, nm)
            self.assertEqual([v["label"] for v in entry["variants"]], [v[0] for v in variants], nm)
            self.assertEqual([v["short"] for v in entry["variants"]], [v[1] for v in variants], nm)
            self.assertEqual([v["cvrid"] for v in entry["variants"]], [v[2] for v in variants], nm)
            for variant, (_, _, _, clear) in zip(entry["variants"], variants):
                self.assertEqual(variant["stats"], stats, nm)
                self.assertNotIn("parent", variant, nm)
                self.assertNotIn("look", variant, nm)
                self.assertNotIn("equipment", variant, nm)
                self.assertNotIn("icon", variant, nm)
                self.assertNotIn("generate_portrait", variant, nm)
                if clear:
                    self.assertEqual(variant.get("visual"), "", nm)
                else:
                    self.assertNotIn("visual", variant, nm)
            if base.startswith("CHAOST_"):
                base_name, mapkey = base.rsplit("_", 1)
                self.assertIn(base_name, teams, nm)
                self.assertEqual(teams[base_name]["MapKey"], mapkey, nm)
                self.assertEqual(teams[base_name]["Stats"], stats, nm)
            else:
                line = next((line for line in creature_db.splitlines() if f'id = "{base}"' in line), "")
                self.assertTrue(line, nm)
                self.assertIn(f'stat = "{stats}"', line, nm)
        bases = {base for base, _ in G.ALL_APPEND_DRESSED}
        self.assertFalse(any("Player_Trailer" in base for base in bases))
        self.assertNotIn("Halflings_Male_Harper_Melee_d2254595-972e-4286-bd5e-ba4bed78b9fd", bases)

    def test_generation_is_probe_only_and_append_only(self):
        old_out_tpl, old_out_lua = G.OUT_TPL, G.OUT_LUA
        with tempfile.TemporaryDirectory() as tmp:
            G.OUT_TPL = str(Path(tmp) / "ChaosDressed.lsx")
            G.OUT_LUA = str(Path(tmp) / "LookTemplates.lua")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(G.main(), 0)
                raw = Path(G.OUT_TPL).read_bytes()
                self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))
                nodes = generated_nodes(G.OUT_TPL)
                self.assertEqual(len(nodes), 218)
                expected_names = set()
                for nm, (base, stats, variants) in EXPECTED.items():
                    for _, short, cvrid, clear in variants:
                        name = f"CHAOSDRESSED_{short}"
                        expected_names.add(name)
                        node = nodes[name]
                        self.assertEqual(node["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, name)), name)
                        self.assertEqual(node["ParentTemplateId"], base.rsplit("_", 1)[1], name)
                        self.assertEqual(node["Stats"], stats, name)
                        self.assertEqual(node["CharacterVisualResourceID"], cvrid, name)
                        self.assertEqual("VisualTemplate" in node, clear, name)
                        if clear:
                            self.assertEqual(node["VisualTemplate"], "", name)
                        for field in ("LevelOverride", "Equipment", "Icon", "GeneratePortrait"):
                            self.assertNotIn(field, node, name)
                for _, entry in G.APPEND_PORTRAIT_DRESSED:
                    for variant in entry["variants"]:
                        expected_names.add(f"CHAOSDRESSED_{variant['short']}")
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
                self.assertEqual([row[1] for row in rows[125:]],
                                 sorted(entry["nm"] for _, entry in G.ALL_APPEND_DRESSED))
                self.assertTrue(all(row[3] == "" for row in rows[125:]))

                baseline_lua = os.environ.get("LOOK_BASELINE_LUA")
                baseline_lsx = os.environ.get("LOOK_BASELINE_LSX")
                if baseline_lua or baseline_lsx:
                    self.assertTrue(baseline_lua and baseline_lsx)
                    old_lua = Path(baseline_lua).read_text()
                    self.assertEqual(live, old_lua.split("CHAOS_LOOK = {", 1)[0])
                    old_blocks = look_blocks(old_lua)
                    new_blocks = look_blocks(lua)
                    self.assertEqual(len(old_blocks), 125)
                    self.assertEqual(new_blocks[:125], old_blocks)
                    before = generated_nodes(baseline_lsx)
                    self.assertEqual(len(before), 179)
                    self.assertEqual({name for name in before if before[name] != nodes.get(name)}, set())
                    self.assertEqual(set(nodes) - set(before), expected_names)
            finally:
                G.OUT_TPL, G.OUT_LUA = old_out_tpl, old_out_lua


if __name__ == "__main__":
    unittest.main()
