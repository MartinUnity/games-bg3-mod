#!/usr/bin/env python3
"""Fixtures for variant-staged treasure reference validation."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_staged_treasure as S


class StagedTreasureFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.public = self.root / "stage" / "Public"
        self.generated = self.public / "ChaosReinforcements" / "Stats" / "Generated"
        self.vanilla = self.root / "vanilla"
        self.vanilla_generated = (
            self.vanilla / "Shared" / "Public" / "Shared" / "Stats" / "Generated"
        )
        self.write(
            self.vanilla_generated / "TreasureTable.txt",
            'new treasuretable "VanillaTable"\n'
            'new subtable "1,1"\n'
            'object category "I_VanillaItem",1,0,0,0,0,0,0,0\n',
        )
        self.write(
            self.vanilla_generated / "Data" / "Armor.txt",
            'new entry "VanillaItem"\ntype "Armor"\n',
        )

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def run_gate(self, public=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            rc = S.main([
                str(public or self.public),
                "--vanilla",
                str(self.vanilla),
            ])
        return rc, stdout.getvalue(), stderr.getvalue()

    def test_staged_and_vanilla_definitions_resolve(self):
        self.write(
            self.generated / "Data" / "Armor.txt",
            'new entry "StagedItem"\ntype "Armor"\n',
        )
        self.write(
            self.generated / "TreasureTable.txt",
            'new treasuretable "StagedTable"\n'
            'new subtable "1,1"\n'
            'object category "T_VanillaTable",1,0,0,0,0,0,0,0\n'
            'object category "T_StagedNested",1,0,0,0,0,0,0,0\n'
            'object category "I_VanillaItem",1,0,0,0,0,0,0,0\n'
            'object category "I_StagedItem",1,0,0,0,0,0,0,0\n'
            'new treasuretable "StagedNested"\n'
            'new subtable "1,1"\n'
            'object category "I_StagedItem",1,0,0,0,0,0,0,0\n',
        )

        rc, stdout, stderr = self.run_gate()

        self.assertEqual(rc, 0, stderr)
        self.assertIn("result: 0 error(s), 0 already-vanilla warning(s)", stdout)

    def test_source_only_definitions_do_not_resolve_staged_refs(self):
        source = self.root / "repo" / "Shared" / "Stats" / "Generated"
        self.write(source / "Data" / "Armor.txt", 'new entry "SourceOnlyItem"\n')
        self.write(source / "TreasureTable.txt", 'new treasuretable "SourceOnlyTable"\n')
        self.write(
            self.generated / "TreasureTable.txt",
            'new treasuretable "StagedTable"\n'
            'new subtable "1,1"\n'
            'object category "I_SourceOnlyItem",1,0,0,0,0,0,0,0\n'
            'object category "T_SourceOnlyTable",1,0,0,0,0,0,0,0\n',
        )

        rc, _stdout, stderr = self.run_gate()

        self.assertEqual(rc, 1)
        self.assertIn("undefined I_SourceOnlyItem", stderr)
        self.assertIn("undefined T_SourceOnlyTable", stderr)

    def test_already_vanilla_dangling_ref_is_warning_not_error(self):
        self.write(
            self.vanilla_generated / "TreasureTable.txt",
            'new treasuretable "VanillaTable"\n'
            'new subtable "1,1"\n'
            'object category "I_VanillaMissing",1,0,0,0,0,0,0,0\n',
        )
        self.write(
            self.generated / "TreasureTable.txt",
            'new treasuretable "VanillaTable"\n'
            'new subtable "1,1"\n'
            'object category "I_VanillaMissing",1,0,0,0,0,0,0,0\n',
        )

        rc, stdout, stderr = self.run_gate()

        self.assertEqual(rc, 0, stderr)
        self.assertIn("undefined I_VanillaMissing", stdout)
        self.assertIn("same table/ref already dangling in vanilla", stdout)
        self.assertIn("result: 0 error(s), 1 already-vanilla warning(s)", stdout)

    def test_same_ref_in_new_custom_table_is_variant_only_error(self):
        self.write(
            self.vanilla_generated / "TreasureTable.txt",
            'new treasuretable "VanillaTable"\n'
            'new subtable "1,1"\n'
            'object category "I_Ghost",1,0,0,0,0,0,0,0\n',
        )
        self.write(
            self.generated / "TreasureTable.txt",
            'new treasuretable "BrandNewTable"\n'
            'new subtable "1,1"\n'
            'object category "I_Ghost",1,0,0,0,0,0,0,0\n',
        )

        rc, stdout, stderr = self.run_gate()

        self.assertEqual(rc, 1)
        self.assertIn("table 'BrandNewTable'", stderr)
        self.assertIn("undefined I_Ghost", stderr)
        self.assertIn("variant-only", stderr)
        self.assertIn("result: 1 error(s), 0 already-vanilla warning(s)", stdout)

    def test_removing_referenced_custom_table_fails(self):
        parent = (
            'new treasuretable "EquipmentTrader_Shield_Melee"\n'
            'new subtable "1,1"\n'
            'object category "T_ST_ArmorShield",1,0,0,0,0,0,0,0\n'
        )
        child = (
            'new treasuretable "ST_ArmorShield"\n'
            'new subtable "1,1"\n'
            'object category "I_VanillaItem",1,0,0,0,0,0,0,0\n'
        )
        path = self.generated / "TreasureTable.txt"
        self.write(path, parent + child)
        self.assertEqual(self.run_gate()[0], 0)

        self.write(path, parent)
        rc, _stdout, stderr = self.run_gate()

        self.assertEqual(rc, 1)
        self.assertIn("undefined T_ST_ArmorShield", stderr)

    def test_missing_or_empty_roots_are_operational_errors(self):
        rc, _stdout, stderr = self.run_gate(self.root / "missing")
        self.assertEqual(rc, 2)
        self.assertIn("staged Public root absent", stderr)

        empty = self.root / "empty"
        empty.mkdir()
        rc, _stdout, stderr = self.run_gate(empty)
        self.assertEqual(rc, 2)
        self.assertIn("no staged stats files", stderr)


if __name__ == "__main__":
    unittest.main()
