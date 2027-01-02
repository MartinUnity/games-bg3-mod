#!/usr/bin/env python3
"""Regression checks for the obs056 selective CHAOST visual-donor patch.

Optional environment overrides support pre-fix mutation runs:
  GEN_TEAMS_PATH, CHAOS_TEAMS_PATH, CHAOS_TEAMS_BASELINE
"""
import importlib.util
import os
import re
import sys
import unittest
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GEN_PATH = Path(os.environ.get("GEN_TEAMS_PATH", REPO / "tools/gen_teams.py"))
TPL_PATH = Path(os.environ.get("CHAOS_TEAMS_PATH", REPO / "mods/chaos-reinforcements/Public/ChaosReinforcements/RootTemplates/ChaosTeams.lsx"))
BASELINE_PATH = os.environ.get("CHAOS_TEAMS_BASELINE")
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(GEN_PATH.parent))
SPEC = importlib.util.spec_from_file_location("gen_teams_visual_test", GEN_PATH)
G = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(G)

CITYWATCH = "c352110b-1462-c45e-5697-dc244e948a91"
REFUGEE = "41332b02-4b5a-6d4b-ccc7-d9109ce3b12e"
OLD = {
    ("halfelf_m", "melee"): "eaf54c93-b352-2b0d-4826-a8612b89b277",
    ("halfelf_m", "ranged"): "238c39bf-cc0b-0b4f-dae2-b9e1997243bf",
    ("halfelf_m", "caster"): "f87255bc-40a8-a7ec-efd4-a650181719d9",
    ("halfling_m", "melee"): "e682cca7-3c57-475a-66a2-e7e4d1726afe",
    ("halfling_m", "ranged"): "9e36debd-d0de-08bc-dac8-884d75c8f078",
    ("halfling_m", "caster"): "91d0c768-02d0-054d-ed11-231ddb33292e",
}
NEW = {
    ("halfelf_m", "melee"): CITYWATCH,
    ("halfelf_m", "ranged"): CITYWATCH,
    ("halfelf_m", "caster"): OLD[("halfelf_m", "caster")],
    ("halfling_m", "melee"): REFUGEE,
    ("halfling_m", "ranged"): OLD[("halfling_m", "ranged")],
    ("halfling_m", "caster"): OLD[("halfling_m", "caster")],
}


def nodes(path):
    result = {}
    for node in ET.parse(path).getroot().iter("node"):
        if node.attrib.get("id") != "GameObjects":
            continue
        attrs = {a.attrib["id"]: a.attrib.get("value", "") for a in node.findall("attribute")}
        result[attrs["Name"]] = attrs
    return result


def expected_changes():
    result = {}
    for (tag, vis), old in OLD.items():
        new = NEW[(tag, vis)]
        if new == old:
            continue
        for build, cfg in G.BUILDS.items():
            if cfg["vis"] != vis:
                continue
            for level in range(cfg["min"], G.MAX_LEVEL + 1):
                name = f"CHAOST_{build}_L{level}_{tag}"
                result[name] = (old, new)
    return result


class TeamVisualDonorTests(unittest.TestCase):
    def test_generator_scope_is_exact(self):
        for key, value in NEW.items():
            self.assertEqual(G.RACE_VISUALS[key[0]][key[1]], value, key)
        changes = expected_changes()
        self.assertEqual(len(changes), 218)
        self.assertEqual(sum(name.endswith("_halfelf_m") for name in changes), 115)
        self.assertEqual(sum(name.endswith("_halfling_m") for name in changes), 103)
        self.assertEqual(sum("_ranger_" in name and name.endswith("_halfelf_m") for name in changes), 12)
        self.assertNotIn("halfelf_f", G.RACE_VISUALS)
        self.assertNotIn("halfling_f", G.RACE_VISUALS)

    def test_every_template_matches_generator_and_frozen_identity(self):
        current = nodes(TPL_PATH)
        self.assertEqual(len(current), 1958)
        donors = dict(G.DONORS)
        for name, attrs in current.items():
            match = re.fullmatch(r"CHAOST_(.+)_L(\d+)_([a-z]+_[mf])", name)
            self.assertIsNotNone(match, name)
            build, level_text, tag = match.groups()
            level = int(level_text)
            cfg = G.BUILDS[build]
            self.assertGreaterEqual(level, cfg["min"])
            self.assertLessEqual(level, G.MAX_LEVEL)
            self.assertEqual(attrs["CharacterVisualResourceID"], G.RACE_VISUALS[tag][cfg["vis"]], name)
            self.assertEqual(attrs["MapKey"], str(uuid.uuid5(G.TEMPLATE_NS, name)), name)
            self.assertEqual(attrs["ParentTemplateId"], donors[tag].rsplit("_", 1)[1], name)
            self.assertEqual(attrs["Stats"], f"CHAOST_{build}_L{level}", name)
            self.assertEqual(attrs["LevelOverride"], str(level), name)
        for name, (old, new) in expected_changes().items():
            self.assertEqual(current[name]["CharacterVisualResourceID"], new, name)
        raw = TPL_PATH.read_bytes()
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"), "ChaosTeams.lsx must remain CRLF")

    @unittest.skipUnless(BASELINE_PATH, "set CHAOS_TEAMS_BASELINE for the full pre-fix delta check")
    def test_pre_fix_delta_is_cvrid_only_and_exact(self):
        before = nodes(BASELINE_PATH)
        after = nodes(TPL_PATH)
        self.assertEqual(set(before), set(after))
        changed = {name for name in before if before[name] != after[name]}
        self.assertEqual(changed, set(expected_changes()))
        for name in before:
            self.assertEqual(before[name]["MapKey"], after[name]["MapKey"], name)
            self.assertEqual(before[name].get("Icon"), after[name].get("Icon"), name)
            if name not in changed:
                self.assertEqual(before[name], after[name], name)
            else:
                old, new = expected_changes()[name]
                self.assertEqual(before[name]["CharacterVisualResourceID"], old, name)
                self.assertEqual(after[name]["CharacterVisualResourceID"], new, name)
                self.assertEqual(
                    {k: v for k, v in before[name].items() if k != "CharacterVisualResourceID"},
                    {k: v for k, v in after[name].items() if k != "CharacterVisualResourceID"},
                    name,
                )


if __name__ == "__main__":
    unittest.main()
