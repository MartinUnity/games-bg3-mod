#!/usr/bin/env python3
"""Regression fixtures for tools/gen_look_templates.py, including obs028/029 CHAOST probes.

Hermetic: generation is redirected to a temporary directory; repo outputs are never touched.
Run directly or through pytest:
    python3 tools/test_gen_look_templates.py -v
    python3 -m pytest tools/test_gen_look_templates.py -v
"""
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
FEMALE_BASE_MAPKEY = "5cf6b0ec-c576-5a29-8885-eb4f5a9a8834"
REFUGEE_CVRID = "e9363efc-422b-0db2-ef1c-ba9aa20e448a"
CIVILIAN_CVRID = "8d56822f-32da-9857-548d-fa4ffa8054ba"
REFUGEE_ICON = "91dc8f67-13fe-10da-6bd4-597675e63cf0-_(Icon_Halfling_Female)"
CIVILIAN_ICON = "8d56822f-32da-9857-548d-fa4ffa8054ba-_(Icon_Halfling_Female)"
FEMALE_PORTRAIT = "Icon_Halfling_Female"
ICON_FILTER = "H2IconFemale"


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
        self.assertEqual(len(G.DRESSED), 36)          # 22 pre-obs043 + 14 obs043 systemic ladders
        self.assertEqual(sum(len(e["variants"]) for e in G.DRESSED.values()), 83)  # 40 + 43 obs043
        self.assertEqual(sum(1 for e in G.DRESSED.values() if e.get("pool")), 13)
        self.assertEqual(sum(1 for e in G.DRESSED.values() if not e.get("pool")), 23)

    def test_base_id_matches_the_real_chaost_parent(self):
        source = Path(G.WS) / "Public" / "ChaosReinforcements" / "RootTemplates" / "ChaosTeams.lsx"
        nodes = generated_nodes(source)
        base_name = "CHAOST_fighter_dual_L8_halfling_m"
        self.assertIn(base_name, nodes)
        self.assertEqual(nodes[base_name]["MapKey"], BASE_MAPKEY)
        self.assertEqual(nodes[base_name]["Stats"], "CHAOST_fighter_dual_L8")
        self.assertEqual(nodes[base_name]["CharacterVisualResourceID"], CURRENT_CVRID)
        self.assertTrue(BASE_ID.endswith(BASE_MAPKEY))

    def test_obs029_matrix_has_exact_scope_and_real_chaost_parents(self):
        expected = {
            "H2Brute": ("CHAOST_fighter_brute_L8_halfling_m_c83435e8-a800-56ee-838c-6eb096413ad6",
                        "CHAOST_fighter_brute_L8", ["REFUGEE", "ROBE", "LIGHT", "MEDIUM", "HEAVY"]),
            "H2Barb": ("CHAOST_barb_brute_L8_halfling_m_9e07c02a-adb4-5c72-ac8f-3621465f59bb",
                       "CHAOST_barb_brute_L8", ["REFUGEE"]),
            "H2Rogue": ("CHAOST_rogue_L8_halfling_m_0ce98f0b-7ee4-539c-b048-579b6f298e86",
                        "CHAOST_rogue_L8", ["REFUGEE"]),
            "H2Monk": ("CHAOST_monk_L8_halfling_m_f1f89f37-83b0-5f65-89ce-60f80d26cde9",
                       "CHAOST_monk_L8", ["REFUGEE"]),
            "H2Ranger": ("CHAOST_ranger_L8_halfling_m_0fab5e35-6135-5734-b468-c369860a3ff2",
                         "CHAOST_ranger_L8", ["REFUGEE"]),
            "H2Wizard": ("CHAOST_wizard_L8_halfling_m_fe3af2e1-a72b-529d-8749-ccf7888379b3",
                         "CHAOST_wizard_L8", ["REFUGEE"]),
            "H2Male": ("CHAOST_bard_L8_halfling_m_21d55332-d161-5e0f-a9a1-1aa2ca942f34",
                       "CHAOST_bard_L8", ["REFUGEE", "M-CIVILIAN", "M-HARPER", "M-PATTERN-A", "M-PATTERN-D"]),
            "H2Female": ("CHAOST_cleric_L8_halfling_m_5cf6b0ec-c576-5a29-8885-eb4f5a9a8834",
                         "CHAOST_cleric_L8",
                         ["F-REFUGEE", "F-CIVILIAN", "F-REFUGEE-CVRID", "F-CIVILIAN-CVRID",
                          "F-REFUGEE-ICON", "F-CIVILIAN-ICON"]),
        }
        entries = {entry["nm"]: (pool_id, entry) for pool_id, entry in G.DRESSED.items()
                   if entry["nm"].startswith("H2")}
        self.assertEqual(set(entries), set(expected))
        self.assertEqual(sum(len(entry["variants"]) for _, entry in entries.values()), 21)
        source = Path(G.WS) / "Public" / "ChaosReinforcements" / "RootTemplates" / "ChaosTeams.lsx"
        nodes = generated_nodes(source)
        for nm, (base_id, stats, labels) in expected.items():
            pool_id, entry = entries[nm]
            self.assertEqual(pool_id, base_id)
            self.assertNotIn("pool", entry)
            self.assertEqual([v["label"] for v in entry["variants"]], labels)
            self.assertTrue(all(v["stats"] == stats for v in entry["variants"]))
            base_name, mapkey = base_id.rsplit("_", 1)
            self.assertIn(base_name, nodes)
            self.assertEqual(nodes[base_name]["MapKey"], mapkey)
            self.assertEqual(nodes[base_name]["Stats"], stats)

        brute = entries["H2Brute"][1]["variants"]
        self.assertEqual([v.get("equipment") for v in brute],
                         [None, "EQP_Robe", "EQP_Leather", "EQP_ScaleMail", "EQP_Splint"])
        self.assertTrue(all(v["cvrid"] == PARENT_CVRID for v in brute))
        for nm in ("H2Barb", "H2Rogue", "H2Monk", "H2Ranger", "H2Wizard"):
            variant = entries[nm][1]["variants"][0]
            self.assertEqual(variant["cvrid"], PARENT_CVRID)
            self.assertNotIn("equipment", variant)
        male = entries["H2Male"][1]["variants"]
        self.assertEqual([v["cvrid"] for v in male], [
            PARENT_CVRID,
            "c202056e-b640-2de7-7a0d-208fa6ff7512",
            "a682a222-2d89-ccd5-569a-6c20fc482565",
            "809d492d-a13e-4841-da73-47890fbdcf4c",
            "2f70975f-7e69-0dab-e6ad-ba056e513de7",
        ])
        female = entries["H2Female"][1]["variants"]
        parented, cvrid_only, icon_only = female[:2], female[2:4], female[4:]
        self.assertEqual([(v["parent"], v["cvrid"]) for v in parented], [
            ("770d7241-6cd1-47c2-940f-d2066aef4d49", REFUGEE_CVRID),
            ("0b7e7718-c1f4-4df8-8685-a770fe6e3de1", CIVILIAN_CVRID),
        ])
        self.assertEqual([v["label"] for v in cvrid_only], ["F-REFUGEE-CVRID", "F-CIVILIAN-CVRID"])
        self.assertEqual([v["cvrid"] for v in cvrid_only], [REFUGEE_CVRID, CIVILIAN_CVRID])
        self.assertTrue(all("parent" not in v for v in cvrid_only))
        self.assertEqual([v["label"] for v in icon_only], ["F-REFUGEE-ICON", "F-CIVILIAN-ICON"])
        self.assertTrue(all(v.get("look") == ICON_FILTER for v in icon_only))
        self.assertTrue(all("equipment" not in v for v in female))

    def test_obs030_icon_probes_have_exact_isolated_donors(self):
        female = next(e for e in G.DRESSED.values() if e["nm"] == "H2Female")
        variants = [v for v in female["variants"] if v.get("look") == ICON_FILTER]
        self.assertEqual(len(variants), 2)
        self.assertEqual([v["cvrid"] for v in variants], [REFUGEE_CVRID, CIVILIAN_CVRID])
        self.assertEqual([v["icon"] for v in variants], [REFUGEE_ICON, CIVILIAN_ICON])
        self.assertTrue(all(v["generate_portrait"] == FEMALE_PORTRAIT for v in variants))
        self.assertTrue(all(v["stats"] == "CHAOST_cleric_L8" for v in variants))
        for variant in variants:
            self.assertNotIn("parent", variant)
            self.assertNotIn("equipment", variant)
            self.assertNotIn("visual", variant)
        tagged = [(e["nm"], v["label"]) for e in G.DRESSED.values() for v in e["variants"] if "look" in v]
        self.assertEqual(tagged, [("H2Female", "F-REFUGEE-ICON"), ("H2Female", "F-CIVILIAN-ICON")])
        self.assertNotIn("h2female", ICON_FILTER.lower())  # existing !chaos_look H2Female fragment stays unique

    def test_obs043_systemic_ladders_are_probe_only_with_exact_scope(self):
        """obs043: 14 body-family ladders over the ~80 naked/torso-only pool roots.

        Every entry is probe-only (no `pool` key -> never joins CHAOS_DRESSED), keyed by a real
        CreatureDB pool id, CVRID-only donor swaps with VisualTemplate cleared, plus two
        SPAWNEQP no-EquipMob diagnostics (spawn-time EQP_Leather, VisualTemplate inherited).
        """
        expected = {
            "GithM": ("Githyanki_Male_Guard_Ranger_4feb6c99-2f09-4f80-bff1-0833a2fb58ea",
                      "Githyanki_Ranger", ["GUARDMELEE", "WARRIOR", "GISH", "SPAWNEQP"]),
            "GithF": ("Githyanki_Female_Guard_Ranger_dc2edbd2-e404-43bf-8279-6d42ecc727e0",
                      "Githyanki_Ranger", ["GUARDMELEE", "WARRIOR", "GISH"]),
            "HalflingF": ("Halflings_Female_Guard_Melee_1884c536-0594-4747-90be-ba16a20cbc9b",
                          "Halfling_Melee", ["CIVILIAN", "REFUGEE", "FEMCIV"]),
            "HalflingMGuild": ("Halflings_Male_Guild_Melee_00eb30d7-79cd-46fc-bcf7-265347630efc",
                               "Halfling_Melee", ["REFUGEE", "CIVILIAN", "HARPER"]),
            "HalfElfM": ("HalfElves_Male_High_Guard_Melee_a5f66d31-82d5-4bb2-910b-f197a4a612e0",
                         "HalfElf_Melee", ["HIGHCIV", "WOODCIV", "CITYWATCH", "SPAWNEQP"]),
            "HalfElfMDrow": ("HalfElves_Male_Drow_Guard_Melee_88e00187-94ae-45aa-9ced-8cdfa3a8bb8a",
                             "HalfElf_Melee", ["HIGHCIV", "CITYWATCH"]),
            "DwarfM": ("Dwarves_Male_Hill_Guard_Melee_056c36f8-eaa6-4d85-926a-41ca66dde1b8",
                       "Dwarf_Melee", ["DEFENDER", "RANGERB", "CIVILIAN"]),
            "HumanF": ("Humans_Female_Zhentarim_Ranger_7201328a-c191-4347-a00e-b909ca32e270",
                       "Human_Ranger", ["DEFENDER", "RANGERB", "GUILD", "CIVILIAN"]),
            "TieflingM": ("Tieflings_Male_Asmodeus_Guard_Melee_80fa035d-5248-45c3-a9c2-1c74749833dc",
                          "Tiefling_Melee", ["CIVILIAN", "GUARD_F", "CINEGEN"]),
            "TieflingF": ("Tieflings_Female_Asmodeus_Zhentarim_Ranger_2032e492-461b-43c0-843f-af46edb3b76b",
                          "Tiefling_Ranger", ["GUARD_RANGER", "CIVILIAN", "CINEGEN"]),
            "ElfMCommoner": ("BASE_Elves_0bbd332f-747c-406c-b397-d2f607a49900",
                             "Elf_Commoner", ["CITYWATCH", "PRIEST", "CINEGEN"]),
            "HalfOrcCommoner": ("BASE_HalfOrcs_18d1c8fb-dafe-47b6-8001-246a067451f4",
                                "HalfOrc_Melee", ["MELEE_M", "MELEE_F"]),
            "GnomeCommoner": ("BASE_Gnomes_3906a481-1ea0-40ea-9d7c-404b8ff28218",
                              "Gnome_Commoner", ["CIVILIAN", "REGCIV", "DEEPCIV"]),
            "GoblinCommoner": ("BASE_Goblins_1a1415cd-0e96-4e9f-961e-480dc29bc008",
                               "Goblin", ["GUARD", "TIER2", "CIVILIAN"]),
        }
        entries = {e["nm"]: (pid, e) for pid, e in G.DRESSED.items() if e["nm"] in expected}
        self.assertEqual(set(entries), set(expected))
        creature_db = (Path(G.WS) / "Mods" / "ChaosReinforcements" / "ScriptExtender" / "Lua" /
                       "Server" / "CreatureDB.lua").read_text()
        for nm, (pool_id, stats, labels) in expected.items():
            pid, entry = entries[nm]
            self.assertEqual(pid, pool_id)
            self.assertIn(f'id = "{pool_id}"', creature_db)   # host is a real pool root
            self.assertNotIn("pool", entry)                   # probe-only: never live
            self.assertEqual([v["label"] for v in entry["variants"]], labels)
            for v in entry["variants"]:
                self.assertEqual(v["stats"], stats)
                self.assertNotIn(v["cvrid"], G.BAD_DONORS)
                self.assertNotIn("parent", v)                 # CVRID-only: no parent override
                self.assertNotIn("look", v)
                if v["label"] == "SPAWNEQP":
                    self.assertEqual(v.get("equipment"), "EQP_Leather")
                    self.assertNotIn("visual", v)             # inherited VisualTemplate
                else:
                    self.assertEqual(v.get("visual"), "")      # cleared (proven obs011/012 shape)
                    self.assertNotIn("equipment", v)
        # the two diagnostics sit on the families that need the no-EquipMob answer
        self.assertEqual([e["nm"] for e in G.DRESSED.values()
                          if any(v["label"] == "SPAWNEQP" for v in e["variants"])],
                         ["GithM", "HalfElfM"])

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
                self.assertEqual(len(nodes), 83)
                heavy = nodes["CHAOSDRESSED_H2BruteHeavy"]
                self.assertEqual(heavy["Equipment"], "EQP_Splint")
                self.assertEqual(heavy["CharacterVisualResourceID"], PARENT_CVRID)
                female = nodes["CHAOSDRESSED_H2FemaleRefugee"]
                self.assertEqual(female["ParentTemplateId"], "770d7241-6cd1-47c2-940f-d2066aef4d49")
                self.assertEqual(female["CharacterVisualResourceID"], REFUGEE_CVRID)
                for name, cvrid in (
                    ("CHAOSDRESSED_H2FemaleCvridRefugee", REFUGEE_CVRID),
                    ("CHAOSDRESSED_H2FemaleCvridCivilian", CIVILIAN_CVRID),
                ):
                    node = nodes[name]
                    self.assertEqual(node["ParentTemplateId"], FEMALE_BASE_MAPKEY)
                    self.assertEqual(node["Stats"], "CHAOST_cleric_L8")
                    self.assertEqual(node["CharacterVisualResourceID"], cvrid)
                    self.assertNotIn("Equipment", node)
                    self.assertNotIn("VisualTemplate", node)
                    self.assertNotIn("LevelOverride", node)
                    self.assertNotIn("Icon", node)
                    self.assertNotIn("GeneratePortrait", node)
                    self.assertEqual(node["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, name)))
                for name, cvrid, icon in (
                    ("CHAOSDRESSED_H2IconFemaleRefugee", REFUGEE_CVRID, REFUGEE_ICON),
                    ("CHAOSDRESSED_H2IconFemaleCivilian", CIVILIAN_CVRID, CIVILIAN_ICON),
                ):
                    node = nodes[name]
                    self.assertEqual(node["ParentTemplateId"], FEMALE_BASE_MAPKEY)
                    self.assertEqual(node["Stats"], "CHAOST_cleric_L8")
                    self.assertEqual(node["CharacterVisualResourceID"], cvrid)
                    self.assertEqual(node["Icon"], icon)
                    self.assertEqual(node["GeneratePortrait"], FEMALE_PORTRAIT)
                    self.assertNotIn("Equipment", node)
                    self.assertNotIn("VisualTemplate", node)
                    self.assertNotIn("LevelOverride", node)
                    self.assertEqual(node["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, name)))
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
                probe_ids = {pool_id for pool_id, entry in G.DRESSED.items() if "pool" not in entry}
                self.assertEqual(len(probe_ids), 23)
                for probe_id in sorted(probe_ids):
                    self.assertNotIn(probe_id, live_section)
                for pool_id, entry in G.DRESSED.items():
                    if entry.get("pool"):
                        self.assertIn(f'["{pool_id}"]', live_section)
                look_entries = re.findall(r'^  \{ idx = (\d+), nm = "([^"]+)", base = "([^"]+)", dressed = "', lua, re.M)
                self.assertEqual(len(look_entries), 37)   # 23 pre-obs043 + 14 obs043 family ladders
                self.assertEqual([int(row[0]) for row in look_entries], list(range(1, 38)))
                self.assertEqual(sum(row[1].startswith("H2") for row in look_entries), 9)
                self.assertEqual(look_entries[-1][1], ICON_FILTER)
                self.assertEqual(look_entries[-1][2], "CHAOST_cleric_L8_halfling_m_5cf6b0ec-c576-5a29-8885-eb4f5a9a8834")
                female_block = lua.split('nm = "H2Female"', 1)[1].split("} },", 1)[0]
                self.assertEqual(len(re.findall(r"\{ label = ", female_block)), 4)
                icon_block = lua.split(f'nm = "{ICON_FILTER}"', 1)[1].split("} },", 1)[0]
                self.assertEqual(len(re.findall(r"\{ label = ", icon_block)), 2)
                self.assertIn('label = "F-REFUGEE-ICON"', icon_block)
                self.assertIn('label = "F-CIVILIAN-ICON"', icon_block)
                self.assertIn(f'icon = "{REFUGEE_ICON}"', icon_block)
                self.assertIn(f'icon = "{CIVILIAN_ICON}"', icon_block)
                self.assertEqual(icon_block.count(f'generatePortrait = "{FEMALE_PORTRAIT}"'), 2)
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
