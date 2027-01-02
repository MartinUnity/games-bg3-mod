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
        self.assertEqual(len(G.DRESSED), 124)         # 111 + 3 cycle2 hosts + 10 cycle2 single-winner roots
        self.assertEqual(sum(len(e["variants"]) for e in G.DRESSED.values()), 179)  # 169 + 10 cycle2 single-winner variants
        self.assertEqual(sum(1 for e in G.DRESSED.values() if e.get("pool")), 115)  # 102 + 13 obs043 cycle2 promoted
        self.assertEqual(sum(1 for e in G.DRESSED.values() if not e.get("pool")), 9)  # 12 - 3 cycle2 hosts promoted

    def test_obs043_cycle2_winners_promoted(self):
        # obs043 cycle 2 (2026-12-31): DwarfF / Dragonborn / Kobold. Eye test DONE
        # (screenshots/043-4/); owner-confirmed winners: DwarfF Melee->DEFENDER /
        # Ranger->RANGERB / Caster->CASTERB, Dragonborn->CHAINMAIL-M, Kobold->MELEE.
        hosts = {
            "Dwarves_Female_Hill_Guard_Melee_5a03ee6c-fc5e-46b9-90c4-63021fce1420":
                ("DwarfF", "DEFENDER", "Dwarf_Melee",
                 [("DEFENDER", "DwarfFDefender", "5470ebb9-b1ab-1b6d-bbef-e0f2951f124c"),
                  ("RANGERB", "DwarfFRangerB", "f29cc99a-458b-a862-21b8-9d46b095d185"),
                  ("CIVILIAN", "DwarfFCivilian", "8cc9e7d9-781e-e573-5813-97b44828f8e1"),
                  ("CASTERB", "DwarfFCasterB", "cc8c1fda-ba55-a65e-bdea-7252e6f66661")]),
            "BASE_Dragonborn_58e12bc7-bdbd-4734-b47d-0ebd01b1f6cf":
                ("Dragonborn", "CHAINMAIL-M", "Dragonborn_Melee",
                 [("CIVILIAN-M", "DragonbornCivilianM", "14c28eb2-aa97-bdfe-fdc1-305182f68d53"),
                  ("CHAINMAIL-M", "DragonbornChainmailM", "69ef2157-e33c-98da-5794-a3db2bc745e9"),
                  ("PLATE-M", "DragonbornPlateM", "33c9f76c-247f-0b29-e6f2-afaab217fb1a"),
                  ("CIVILIAN-F", "DragonbornCivilianF", "8dfdaea0-b7a8-2d48-f687-09c2eb5ac8e7")]),
            "BASE_Kobolds_cfd89ae1-16dc-4bb9-b9cf-451fb224084d":
                ("Kobold", "MELEE", "Kobold",
                 [("MELEE", "KoboldMelee", "ee9ba200-9d3d-890a-ae00-e62bb9e80974"),
                  ("RANGER", "KoboldRanger", "56f87258-6053-6818-d4f5-64cf701eded3"),
                  ("INVENTOR", "KoboldInventor", "00c4641c-574f-3514-226d-ff47b2eb422e")]),
        }
        for pool_id, (nm, winner, stats, variants) in hosts.items():
            self.assertIn(pool_id, G.DRESSED)
            entry = G.DRESSED[pool_id]
            self.assertEqual(entry.get("pool"), winner)   # promoted: live CHAOS_DB rewrite
            self.assertEqual(entry["nm"], nm)
            self.assertEqual([v["label"] for v in entry["variants"]],
                             [label for label, _, _ in variants])
            for v, (label, short, cvrid) in zip(entry["variants"], variants):
                self.assertEqual(v["short"], short)
                self.assertEqual(v["stats"], stats)   # the host root's own vanilla stats
                self.assertEqual(v["cvrid"], cvrid)   # CVRID-verified complete donor body
                self.assertEqual(v.get("visual"), "")  # cleared VisualTemplate
                self.assertNotIn("equipment", v)       # clothes are baked into the donor body
                self.assertNotIn("icon", v)            # target chains carry real icons already
                self.assertNotIn("generate_portrait", v)

        # the 10 remaining DwarfF roots: one single-winner entry each, own stats,
        # role-mapped winner (Melee->DEFENDER, Ranger->RANGERB, Caster->CASTERB)
        DEF, RAN, CAS = ("5470ebb9-b1ab-1b6d-bbef-e0f2951f124c",
                         "f29cc99a-458b-a862-21b8-9d46b095d185",
                         "cc8c1fda-ba55-a65e-bdea-7252e6f66661")
        roots = {
            "Dwarves_Female_Hill_FlamingFist_Melee_26102b03-9e5c-400d-8174-1af60192ad31":
                ("DwarfFFlamingFistMelee", "DEFENDER", "Dwarf_Melee", DEF),
            "Dwarves_Female_Hill_Guard_Caster_23638530-bd4d-4b3a-b8ff-8094c4ad4f9b":
                ("DwarfFGuardCaster", "CASTERB", "Dwarf_Caster", CAS),
            "Dwarves_Female_Hill_Guard_Ranger_d7c250e0-95d1-456b-94a5-b641b719fd09":
                ("DwarfFGuardRanger", "RANGERB", "Dwarf_Ranger", RAN),
            "Dwarves_Female_Hill_Guild_Melee_aeae5751-315a-492c-af02-f89e91479978":
                ("DwarfFGuildMelee", "DEFENDER", "Dwarf_Melee", DEF),
            "Dwarves_Female_Hill_Harper_Caster_423a17fc-75e9-4a50-8967-cad670f6d6e8":
                ("DwarfFHarperCaster", "CASTERB", "Dwarf_Caster", CAS),
            "Dwarves_Female_Hill_Harper_Melee_2e5a928b-e6a6-43be-aecc-c59dc1202d2f":
                ("DwarfFHarperMelee", "DEFENDER", "Dwarf_Melee", DEF),
            "Dwarves_Female_Hill_Harper_Ranger_dc2909fb-1335-4b89-9042-b3a4aa5aa05a":
                ("DwarfFHarperRanger", "RANGERB", "Dwarf_Ranger", RAN),
            "Dwarves_Female_Hill_Zhentarim_Caster_ae65a281-41f2-4111-bf06-aef2afa4f8e6":
                ("DwarfFZhentarimCaster", "CASTERB", "Dwarf_Caster", CAS),
            "Dwarves_Female_Hill_Zhentarim_Melee_4d6586ad-7bf3-4170-add4-2025044ffd8f":
                ("DwarfFZhentarimMelee", "DEFENDER", "Dwarf_Melee", DEF),
            "Dwarves_Female_Hill_Zhentarim_Ranger_467c88c9-d38a-4781-be2c-d4e69e405546":
                ("DwarfFZhentarimRanger", "RANGERB", "Dwarf_Ranger", RAN),
        }
        for pool_id, (nm, winner, stats, cvrid) in roots.items():
            self.assertIn(pool_id, G.DRESSED)
            entry = G.DRESSED[pool_id]
            self.assertEqual(entry.get("pool"), winner)
            self.assertEqual(entry["nm"], nm)
            self.assertEqual(len(entry["variants"]), 1)   # single-winner entry
            v = entry["variants"][0]
            self.assertEqual(v["label"], winner)
            self.assertEqual(v["stats"], stats)           # the root's OWN vanilla stats
            self.assertEqual(v["cvrid"], cvrid)
            self.assertEqual(v.get("visual"), "")
            self.assertNotIn("equipment", v)
            self.assertTrue(v["note"].startswith("obs043 cycle2 promotion"))

    def test_base_id_matches_the_real_chaost_parent(self):
        source = Path(G.WS) / "Public" / "ChaosReinforcements" / "RootTemplates" / "ChaosTeams.lsx"
        nodes = generated_nodes(source)
        base_name = "CHAOST_fighter_dual_L8_halfling_m"
        self.assertIn(base_name, nodes)
        self.assertEqual(nodes[base_name]["MapKey"], BASE_MAPKEY)
        self.assertEqual(nodes[base_name]["Stats"], "CHAOST_fighter_dual_L8")
        # obs056 production donor is now the complete refugee body; CURRENT_CVRID
        # remains only in the historical obs028 EQ-UNDERWEAR probe assertions.
        self.assertEqual(nodes[base_name]["CharacterVisualResourceID"], PARENT_CVRID)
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

    def test_obs043_systemic_ladders_promoted_with_exact_scope(self):
        """obs043: 14 body-family ladders over the 89 naked/torso-only pool roots, PROMOTED
        after the round-3 eye test (owner-confirmed winners, 2026-12-31).

        Every ladder host carries a `pool` key (live winner) and 75 single-winner entries cover
        the remaining affected roots: one minted child per root carrying the root's OWN stats
        entry, the winning donor CVRID + VisualTemplate cleared, CVRID-only (no parent
        override). The ladders stay as !chaos_look probes; the two SPAWNEQP no-EquipMob
        diagnostics remain on GithM/HalfElfM. Second cycle (owner-decided, not built yet):
        DwarfF (11 roots), BASE_Dragonborn, BASE_Kobolds.
        """
        expected = {
            "GithM": ("Githyanki_Male_Guard_Ranger_4feb6c99-2f09-4f80-bff1-0833a2fb58ea",
                      "Githyanki_Ranger", "WARRIOR",
                      ["GUARDMELEE", "WARRIOR", "GISH", "SPAWNEQP"]),
            "GithF": ("Githyanki_Female_Guard_Ranger_dc2edbd2-e404-43bf-8279-6d42ecc727e0",
                      "Githyanki_Ranger", "GISH", ["GUARDMELEE", "WARRIOR", "GISH"]),
            "HalflingF": ("Halflings_Female_Guard_Melee_1884c536-0594-4747-90be-ba16a20cbc9b",
                          "Halfling_Melee", "FEMCIV", ["CIVILIAN", "REFUGEE", "FEMCIV"]),
            "HalflingMGuild": ("Halflings_Male_Guild_Melee_00eb30d7-79cd-46fc-bcf7-265347630efc",
                               "Halfling_Melee", "HARPER", ["REFUGEE", "CIVILIAN", "HARPER"]),
            "HalfElfM": ("HalfElves_Male_High_Guard_Melee_a5f66d31-82d5-4bb2-910b-f197a4a612e0",
                         "HalfElf_Melee", "CITYWATCH",
                         ["HIGHCIV", "WOODCIV", "CITYWATCH", "SPAWNEQP"]),
            "HalfElfMDrow": ("HalfElves_Male_Drow_Guard_Melee_88e00187-94ae-45aa-9ced-8cdfa3a8bb8a",
                             "HalfElf_Melee", "CITYWATCH", ["HIGHCIV", "CITYWATCH"]),
            "DwarfM": ("Dwarves_Male_Hill_Guard_Melee_056c36f8-eaa6-4d85-926a-41ca66dde1b8",
                       "Dwarf_Melee", "DEFENDER", ["DEFENDER", "RANGERB", "CIVILIAN"]),
            "HumanF": ("Humans_Female_Zhentarim_Ranger_7201328a-c191-4347-a00e-b909ca32e270",
                       "Human_Ranger", "RANGERB", ["DEFENDER", "RANGERB", "GUILD", "CIVILIAN"]),
            "TieflingM": ("Tieflings_Male_Asmodeus_Guard_Melee_80fa035d-5248-45c3-a9c2-1c74749833dc",
                          "Tiefling_Melee", "CIVILIAN", ["CIVILIAN", "GUARD_F", "CINEGEN"]),
            "TieflingF": ("Tieflings_Female_Asmodeus_Zhentarim_Ranger_2032e492-461b-43c0-843f-af46edb3b76b",
                          "Tiefling_Ranger", "CIVILIAN", ["GUARD_RANGER", "CIVILIAN", "CINEGEN"]),
            "ElfMCommoner": ("BASE_Elves_0bbd332f-747c-406c-b397-d2f607a49900",
                             "Elf_Commoner", "CINEGEN", ["CITYWATCH", "PRIEST", "CINEGEN"]),
            "HalfOrcCommoner": ("BASE_HalfOrcs_18d1c8fb-dafe-47b6-8001-246a067451f4",
                                "HalfOrc_Melee", "MELEE_M", ["MELEE_M", "MELEE_F"]),
            "GnomeCommoner": ("BASE_Gnomes_3906a481-1ea0-40ea-9d7c-404b8ff28218",
                              "Gnome_Commoner", "CIVILIAN", ["CIVILIAN", "REGCIV", "DEEPCIV"]),
            "GoblinCommoner": ("BASE_Goblins_1a1415cd-0e96-4e9f-961e-480dc29bc008",
                               "Goblin", "TIER2", ["GUARD", "TIER2", "CIVILIAN"]),
        }
        entries = {e["nm"]: (pid, e) for pid, e in G.DRESSED.items() if e["nm"] in expected}
        self.assertEqual(set(entries), set(expected))
        creature_db = (Path(G.WS) / "Mods" / "ChaosReinforcements" / "ScriptExtender" / "Lua" /
                       "Server" / "CreatureDB.lua").read_text()
        for nm, (pool_id, stats, winner, labels) in expected.items():
            pid, entry = entries[nm]
            self.assertEqual(pid, pool_id)
            self.assertIn(f'id = "{pool_id}"', creature_db)   # host is a real pool root
            self.assertEqual(entry.get("pool"), winner)       # PROMOTED: live winner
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
        # 75 single-winner promotion entries: one per remaining affected root (14 hosts + 75
        # = the 89 eye-tested roots; owner-confirmed winners, round-3 eye test 2026-12-31)
        promo = {pid: e for pid, e in G.DRESSED.items()
                 if e["variants"][0]["note"].startswith("obs043 promotion")}
        self.assertEqual(len(promo), 75)
        for pid, e in promo.items():
            self.assertEqual(len(e["variants"]), 1)
            v = e["variants"][0]
            self.assertEqual(e.get("pool"), v["label"])       # live
            self.assertEqual(v.get("visual"), "")             # cleared
            self.assertNotIn("parent", v)                     # CVRID-only
            self.assertNotIn("equipment", v)                  # native Equipment inherited
            self.assertNotIn(v["cvrid"], G.BAD_DONORS)
            self.assertIn(f'id = "{pid}"', creature_db)        # real pool root
        # spot-check family + role-matched winners carry the root's OWN stats entry
        WARRIOR = "b1e09345-43ff-f39e-aa5c-47a8500abca6"
        CITYWATCH = "c352110b-1462-c45e-5697-dc244e948a91"
        spots = {
            "BASE_Githyanki_9ab35976-3555-4ed7-9343-7e52d8facad5":
                ("GithMCommoner", "WARRIOR", "Githyanki_Commoner", WARRIOR),
            "Githyanki_Male_Guard_Caster_49567bbf-6d5c-4685-80ce-cde321572841":
                ("GithMGuardCaster", "WARRIOR", "Githyanki_Caster", WARRIOR),
            "Halflings_Female_Zhentarim_Caster_5ad2752b-538c-4cf7-8cd9-45edc6e4cb20":
                ("HalflingFZhentarimCaster", "FEMCIV", "Halfling_Caster",
                 "09b051a1-1a5e-78ca-2131-2aa9883960b5"),
            "Halflings_Male_Zhentarim_Ranger_b9bdf7b6-5539-42a0-ba97-a9c870e01252":
                ("HalflingMZhentarimRanger", "HARPER", "Halfling_Ranger",
                 "a682a222-2d89-ccd5-569a-6c20fc482565"),
            "BASE_HalfElves_2fbd8b06-7c21-4be8-8de7-78d8819a05ba":
                ("HalfElfMCommoner", "CITYWATCH", "HalfElf_Commoner", CITYWATCH),
            "HalfElves_Male_High_Harper_Ranger_76dd9a1f-ee43-45b1-b147-1957f231ac5d":
                ("HalfElfMHarperRanger", "CITYWATCH", "HalfElf_Ranger", CITYWATCH),
            "HalfElves_Male_Drow_Guard_Ranger_1070dc5a-7e1f-4385-97ab-4d16e3830b98":
                ("HalfElfMDrowGuardRanger", "CITYWATCH", "HalfElf_Ranger", CITYWATCH),
            "Dwarves_Male_Hill_Guard_Caster_e7ee1868-f82b-4a7e-9607-81c2d398c881":
                ("DwarfMGuardCaster", "CIVILIAN", "Dwarf_Caster",
                 "fa819f8b-5e46-e292-c1cb-4acabc5353b2"),
            "Dwarves_Male_Hill_Guard_Ranger_39880c24-9d0d-4c70-8ca0-571807fdff84":
                ("DwarfMGuardRanger", "RANGERB", "Dwarf_Ranger",
                 "fb4ef2bf-0900-14be-3043-71939d113723"),
            "Humans_Female_Guild_Melee_827aae38-7cb2-437d-9390-88297f3811aa":
                ("HumanFGuildMelee", "GUILD", "Human_Melee",
                 "19b3b125-b450-15e6-20f0-11830c150741"),
            "Humans_Female_Guard_Ranger_fd9a7b67-8f7d-40e3-a38d-3698e2c7d317":
                ("HumanFGuardRanger", "RANGERB", "Human_Ranger",
                 "3d114dfe-a60b-131d-15fc-702da2ad7cfe"),
            "BASE_Tieflings_67432cf5-52a4-4ca9-bba6-d6103869cc44":
                ("TieflingMCommoner", "CIVILIAN", "Tiefling_Commoner",
                 "be6f2283-b6e7-8298-4224-0d76b44f9161"),
            "Tieflings_Female_Asmodeus_Harper_Melee_9f14b510-297a-43db-b784-f7c784117013":
                ("TieflingFHarperMelee", "CIVILIAN", "Tiefling_Melee",
                 "c6077438-66ea-0737-36f6-b9f3e1f39382"),
        }
        for pid, (nm, label, stats, cvrid) in spots.items():
            self.assertIn(pid, promo)
            e = promo[pid]
            self.assertEqual(e["nm"], nm)
            self.assertEqual(e["pool"], label)
            self.assertEqual(e["variants"][0]["stats"], stats)
            self.assertEqual(e["variants"][0]["cvrid"], cvrid)
        # obs043 follow-up (2026-12-31): the seven BASE_* commoners inherit
        # Portrait_Unknown from BASE_Bipedal (shadowed-face portrait, owner-reported
        # on Tiefling/Goblin commoners); their live winner variants carry an explicit
        # paired Icon+GeneratePortrait (obs030-2 live-proven shape) so a real portrait
        # renders. Keys chosen per root: own-body key where one exists and is proven
        # rendering (Tiefling/Githyanki/HalfOrc), else the winner donor's key.
        portrait_fix = {
            "TieflingMCommonerCivilian": ("576a9e8f-88f2-fbdc-5103-4591553e6bef-_(Icon_Tiefling_Male)", "Icon_Tiefling_Male"),
            "GithMCommonerWarrior": ("f0656351-448d-1421-fde6-ba2e9ade0a7f-_(Icon_Githyanki_Male)", "Icon_Githyanki_Male"),
            "HalfOrcMeleeM": ("9ec94019-3f5c-3717-dc7d-92612431de15-_(Icon_HalfOrcs_Male)", "Icon_HalfOrcs_Male"),
            "GoblinTier2": ("fb5c6d24-df28-3719-abda-c7c3b46c1795-EQP_Goblin_Greataxe_(Icon_Goblin_Male)", "Icon_Goblin_Male"),
            "HalfElfMCommonerCityWatch": ("c352110b-1462-c45e-5697-dc244e948a91-EQP_END_CityWatch_Melee_(Icon_HalfElf_Male)", "Icon_HalfElf_Male"),
            "ElfMCineGen": ("7d4dc54b-d531-312b-fbb2-0ff3efadad95-_(Icon_Elf_Male)", "Icon_Elf_Male"),
            "GnomeCivilian": ("edd389a4-24b7-4658-78d3-b3609d3b85a9-_(Icon_Gnomes_Male)", "Icon_Gnomes_Male"),
        }
        by_short = {v["short"]: v for e in G.DRESSED.values() for v in e["variants"]}
        for short, (icon, gp) in portrait_fix.items():
            v = by_short[short]
            self.assertEqual(v.get("icon"), icon)
            self.assertEqual(v.get("generate_portrait"), gp)
        # exactly these 7 + the 2 pre-existing obs030 icon probes carry the pair
        self.assertEqual(sum(1 for e in G.DRESSED.values() for v in e["variants"]
                             if "icon" in v), 9)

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
                self.assertEqual(len(nodes), 218)   # 179 frozen + 27 H3 + 6 H4 + 6 obs061 exact-root probes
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
                self.assertEqual(len(mapping_lines), 115)  # 102 + 13 obs043 cycle2 promoted
                probe_ids = {pool_id for pool_id, entry in G.DRESSED.items() if "pool" not in entry}
                self.assertEqual(len(probe_ids), 9)   # 12 - 3 obs043 cycle2 hosts promoted to live
                for probe_id in sorted(probe_ids):
                    self.assertNotIn(probe_id, live_section)
                for pool_id, entry in G.DRESSED.items():
                    if entry.get("pool"):
                        self.assertIn(f'["{pool_id}"]', live_section)
                look_entries = re.findall(r'^  \{ idx = (\d+), nm = "([^"]+)", base = "([^"]+)", dressed = "', lua, re.M)
                self.assertEqual(len(look_entries), 139)  # 125 frozen + 7 H3 + 4 H4 + 3 obs061 exact-root filters
                self.assertEqual([int(row[0]) for row in look_entries], list(range(1, 140)))
                self.assertEqual(sum(row[1].startswith("H2") for row in look_entries), 9)
                self.assertEqual(look_entries[124][1], ICON_FILTER)  # old last filter keeps idx 125
                self.assertEqual(look_entries[124][2], "CHAOST_cleric_L8_halfling_m_5cf6b0ec-c576-5a29-8885-eb4f5a9a8834")
                self.assertEqual(look_entries[-4][1], "H4HalflingMRangedPortrait")  # H4 keeps idx 136
                self.assertEqual(look_entries[-4][2], "CHAOST_ranger_L8_halfling_m_0fab5e35-6135-5734-b468-c369860a3ff2")
                self.assertEqual(look_entries[-1][1], "H5FighterDualL11")
                self.assertEqual(look_entries[-1][2], "CHAOST_fighter_dual_L11_halfling_m_39a0ed84-eb81-502f-934c-ea3b0cf0c955")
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
