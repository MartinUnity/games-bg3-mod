#!/usr/bin/env python3
"""Regression fixtures for tools/lift_ucl_progressions.py.

The fixtures are deliberately tiny and hermetic: they exercise the applied
(old -> new UUID) state, not just the initial clone.  Run with:
    python3 tools/test_lift_ucl_progressions.py -v
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lift_ucl_progressions as L


OLD_TABLE = "11111111-1111-4111-8111-111111111111"
OLD_NODE_1 = "22222222-2222-4222-8222-222222222222"
OLD_NODE_2 = "33333333-3333-4333-8333-333333333333"

UCL_FIXTURE = f'''<?xml version="1.0" encoding="UTF-8"?>
<save>
  <region id="Progressions"><node id="root"><children>
    <node id="Progression">
      <attribute id="Name" type="LSString" value="UCL_Fighter"/>
      <attribute id="Level" type="uint8" value="1"/>
      <attribute id="Boosts" type="LSString" value="IncreaseMaxHP(10)"/>
      <attribute id="TableUUID" type="guid" value="{OLD_TABLE}"/>
      <attribute id="UUID" type="guid" value="{OLD_NODE_1}"/>
      <attribute id="ProgressionType" type="uint8" value="0"/>
    </node>
    <node id="Progression">
      <attribute id="Boosts" type="LSString" value="IncreaseMaxHP(20)"/>
      <attribute id="UUID" type="guid" value="{OLD_NODE_2}"/>
      <attribute id="TableUUID" type="guid" value="{OLD_TABLE}"/>
      <attribute id="ProgressionType" type="uint8" value="0"/>
      <attribute id="Level" type="uint8" value="2"/>
      <attribute id="Name" type="LSString" value="UCL_Fighter"/>
    </node>
  </children></node></region>
</save>
'''


class LiftProgressionsFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.globals = {name: getattr(L, name) for name in (
            "UCL_LSX", "OUT_LSX", "MAP_JSON", "SCALE_FILE", "GEN_TEAMS", "TEAMS_TXT"
        )}
        L.UCL_LSX = self.root / "ucl" / "Progressions.lsx"
        L.OUT_LSX = self.root / "out" / "Progressions.lsx"
        L.MAP_JSON = self.root / "ucl_lift_map.json"
        L.SCALE_FILE = self.root / "ucl_hp_scale.txt"
        L.GEN_TEAMS = self.root / "gen_teams.py"
        L.TEAMS_TXT = self.root / "CHAOS_Teams.txt"
        self.write(L.UCL_LSX, UCL_FIXTURE)
        self.write(L.GEN_TEAMS, f'UCL = {{\n    "Fighter": "{OLD_TABLE}",\n}}\n')
        self.write(L.TEAMS_TXT,
                   f'new entry "CHAOST_fighter_brute_L1"\r\n'
                   f'data "Progressions" "{OLD_TABLE}"\r\n')
        self.write(L.SCALE_FILE, "1 1.0\n2 1.0\n")

    def tearDown(self):
        for name, value in self.globals.items():
            setattr(L, name, value)
        self.temp.cleanup()

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, newline="")

    def run_main(self, *args):
        old_argv = sys.argv
        sys.argv = ["lift_ucl_progressions.py", *args]
        output = io.StringIO()
        code = 0
        try:
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                try:
                    L.main()
                except SystemExit as exc:
                    code = exc.code if isinstance(exc.code, int) else 1
        finally:
            sys.argv = old_argv
        return code, output.getvalue()

    def test_engine_fixed_resource_filename(self):
        # setUp saved the real module constant before replacing it with the
        # fixture path; the pre-fix name is intentionally rejected here.
        self.assertEqual(self.globals["OUT_LSX"].name, "Progressions.lsx")
        self.assertEqual(self.globals["OUT_LSX"].parent.name, "Progressions")

    def test_repeat_apply_scales_existing_clone(self):
        code, output = self.run_main("--apply")
        self.assertEqual(code, 0, output)
        first_map = json.loads(L.MAP_JSON.read_text())
        new_table = first_map["tables"]["Fighter"]["new_uuid"]
        self.assertIn(new_table, L.GEN_TEAMS.read_text())
        self.assertIn(new_table, L.TEAMS_TXT.read_text())
        self.assertIn("IncreaseMaxHP(10)", L.OUT_LSX.read_text())

        # A later calibration must start at UCL's source nodes, not at the
        # already-repointed clone UUIDs.
        self.write(L.SCALE_FILE, "1 0.5\n2 0.5\n")
        code, output = self.run_main("--apply")
        self.assertEqual(code, 0, output)
        self.assertIn("cloned: 1", output)
        scaled = L.OUT_LSX.read_text()
        self.assertIn("IncreaseMaxHP(5)", scaled)
        self.assertIn("IncreaseMaxHP(10)", scaled)
        second_map = json.loads(L.MAP_JSON.read_text())
        self.assertEqual(second_map["tables"]["Fighter"]["old_uuid"], OLD_TABLE)
        self.assertEqual(second_map["tables"]["Fighter"]["new_uuid"], new_table)

        code, output = self.run_main("--check")
        self.assertEqual(code, 0, output)
        self.assertIn("cloned: 1", output)
        self.assertIn("emitted file vs fresh build: OK", output)

    def test_check_rejects_stale_emitted_nodes(self):
        code, output = self.run_main("--apply")
        self.assertEqual(code, 0, output)
        stale = L.OUT_LSX.read_text().replace("IncreaseMaxHP(10)", "IncreaseMaxHP(999)", 1)
        self.write(L.OUT_LSX, stale)
        code, output = self.run_main("--check")
        self.assertEqual(code, 1, output)
        self.assertIn("EMITTED MISMATCH", output)


if __name__ == "__main__":
    unittest.main()
