#!/usr/bin/env python3
"""Fixture tests for tools/audit_content.py (standard-library unittest)."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_content as A


VANILLA_WEAPON = """new entry "WPN_Greataxe"
type "Weapon"
using "_BaseWeapon"
data "RootTemplate" "d5712e24-ce9e-42ce-8fad-6e049b62c28c"
data "Damage Type" "Slashing"
data "Damage" "1d12"
data "Weight" "3.15"
data "BoostsOnEquipMainHand" "UnlockSpell(Zone_Cleave);UnlockSpell(Target_Slash_New)"
data "Weapon Properties" "Heavy;Twohanded;Melee;Dippable"
"""

MINIMAL_OVERRIDE = """new entry "WPN_Greataxe"
type "Weapon"
using "_BaseWeapon"
data "RootTemplate" "d5712e24-ce9e-42ce-8fad-6e049b62c28c"
data "Damage" "2d12"
"""

COMPLETE_OVERRIDE = VANILLA_WEAPON.replace('data "Damage" "1d12"', 'data "Damage" "2d12"')


class AuditContentFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.vanilla = self.root / "vanilla"
        self.mod = self.root / "mod" / "Public"
        self.write(
            self.vanilla / "Shared/Public/Shared/Stats/Generated/Data/Weapon.txt",
            VANILLA_WEAPON,
        )

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def write_mod(self, text, name="ZZ_Invented.txt"):
        self.write(self.mod / "ChaosReinforcements/Stats/Generated/Data" / name, text)

    def write_max_xp_pair(self):
        self.write(
            self.vanilla / "Shared/Public/Shared/Stats/Generated/Data/XPData.txt",
            'key "MaxXPLevel","5"\n',
        )
        self.write(
            self.vanilla / "Shared/Public/SharedDev/Stats/Generated/Data/XPData.txt",
            'key "MaxXPLevel","12"\n',
        )

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return A.main([str(self.mod), "--vanilla", str(self.vanilla), *args])

    def test_invented_filename_minimal_override_fails_strict(self):
        self.write_mod(MINIMAL_OVERRIDE)
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.dispositions["override"], 1)
        self.assertEqual(report.dispositions["addition"], 0)
        self.assertEqual(report.counts["Weapon"]["override"], 1)
        finding = next(f for f in report.findings if f.code == "incomplete-override")
        self.assertIn("Damage Type", finding.message)
        self.assertIn("Weight", finding.message)
        self.assertIn("BoostsOnEquipMainHand", finding.message)
        self.assertEqual(self.run_main("--strict"), 1)

    def test_complete_override_passes_strict(self):
        self.write_mod(COMPLETE_OVERRIDE)
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.findings, [])
        self.assertEqual(report.dispositions["override"], 1)
        self.assertEqual(self.run_main("--strict"), 0)

    def test_missing_root_template_is_called_out(self):
        self.write_mod(COMPLETE_OVERRIDE.replace(
            'data "RootTemplate" "d5712e24-ce9e-42ce-8fad-6e049b62c28c"\n', ""
        ))
        report = A.audit(self.mod, self.vanilla)
        finding = next(f for f in report.findings if f.code == "incomplete-override")
        self.assertIn("RootTemplate", finding.message)
        self.assertEqual(self.run_main("--strict"), 1)

    def test_identical_copy_and_addition_are_distinguished(self):
        addition = """new entry "WPN_Custom"
type "Weapon"
using "_BaseWeapon"
data "Damage" "1d8"
"""
        self.write_mod(VANILLA_WEAPON + "\n" + addition)
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.dispositions["identical"], 1)
        self.assertEqual(report.dispositions["addition"], 1)
        self.assertEqual(report.dispositions["override"], 0)
        # Additions do not inherit the override completeness requirement.
        self.assertEqual(report.findings, [])

    def test_explicit_empty_value_is_an_intentional_clear(self):
        cleared = COMPLETE_OVERRIDE.replace('data "Weight" "3.15"', 'data "Weight" ""')
        self.write_mod(cleared)
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.dispositions["override"], 1)
        self.assertFalse(any(f.code == "incomplete-override" for f in report.findings))

    def test_duplicate_staged_names_are_not_double_counted(self):
        self.write_mod(COMPLETE_OVERRIDE, "A.txt")
        self.write_mod(MINIMAL_OVERRIDE, "B.txt")
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.total, 1)
        self.assertEqual(report.duplicate_inputs, 1)
        self.assertTrue(any(f.code == "duplicate-input" for f in report.findings))
        self.assertEqual(self.run_main("--strict"), 1)

    def test_trailing_comment_does_not_create_an_override(self):
        commented = VANILLA_WEAPON.replace(
            'data "Damage" "1d12"', 'data "Damage" "1d12" // unchanged'
        )
        self.write_mod(commented)
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.dispositions["identical"], 1)
        self.assertEqual(report.dispositions["override"], 0)
        self.assertEqual(report.findings, [])

    def test_backslash_before_closing_quote_does_not_hide_comment(self):
        path_line = 'data "Path" "C:\\" // comment\n'
        self.write(
            self.vanilla / "Shared/Public/Shared/Stats/Generated/Data/Weapon.txt",
            VANILLA_WEAPON + path_line,
        )
        self.write_mod(VANILLA_WEAPON + path_line)
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.dispositions["identical"], 1)
        self.assertEqual(report.findings, [])

    def test_malformed_staged_data_fails_strict(self):
        malformed = COMPLETE_OVERRIDE.replace('data "Weight" "3.15"', 'data "Weight"')
        self.write_mod(malformed)
        report = A.audit(self.mod, self.vanilla)
        self.assertTrue(any(f.code == "malformed-statement" for f in report.findings))
        self.assertEqual(self.run_main("--strict"), 1)

    def test_unsupported_block_kind_is_not_silently_ignored(self):
        self.write_mod('new ItemCombination "X"\ndata "Type 1" "Object"\n', "ItemCombos.txt")
        report = A.audit(self.mod, self.vanilla)
        self.assertTrue(any(f.code == "unsupported-block" for f in report.findings))
        self.assertEqual(self.run_main("--strict"), 1)

    def test_treasure_subtables_fold_and_directive_is_compared(self):
        directive = 'treasure itemtypes "Common","Uncommon"\n'
        vanilla_table = (
            directive
            + 'new treasuretable "T_Test"\nnew subtable "1,1"\n'
            + 'object category "I_OLD",1,0,0,0,0,0,0,0\n'
        )
        mod_table = vanilla_table.replace("I_OLD", "I_NEW")
        self.write(
            self.vanilla / "Shared/Public/Shared/Stats/Generated/TreasureTable.txt",
            vanilla_table,
        )
        self.write(
            self.mod / "ChaosReinforcements/Stats/Generated/TreasureTable.txt",
            mod_table,
        )
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.counts["Treasure table"]["override"], 1)
        self.assertEqual(report.counts["Directive"]["identical"], 1)
        self.assertNotIn("Subtable", report.counts)
        self.assertEqual(report.findings, [])

    def test_key_and_equipment_blocks_are_counted(self):
        self.write(
            self.vanilla / "Shared/Public/Shared/Stats/Generated/Data/Data.txt",
            'key "MaxShortRestPoints","2"\n',
        )
        self.write(
            self.mod / "ChaosReinforcements/Stats/Generated/Data/Data.txt",
            'key "MaxShortRestPoints","3"\n',
        )
        self.write(
            self.vanilla / "Shared/Public/Shared/Stats/Generated/Equipment.txt",
            'new equipment "EQP_Test"\nadd equipment entry "WPN_Greataxe"\n',
        )
        self.write(
            self.mod / "ChaosReinforcements/Stats/Generated/Equipment.txt",
            'new equipment "EQP_Test"\nadd equipment entry "WPN_Other"\n',
        )
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.counts["Global key"]["override"], 1)
        self.assertEqual(report.counts["Equipment pack"]["override"], 1)
        self.assertEqual(report.findings, [])

    def test_ambiguous_vanilla_definition_fails_strict(self):
        self.write(
            self.vanilla / "Gustav/Public/GustavDev/Stats/Generated/Data/Weapon.txt",
            VANILLA_WEAPON + 'data "ExtraVanillaField" "x"\n',
        )
        self.write_mod(COMPLETE_OVERRIDE)
        report = A.audit(self.mod, self.vanilla)
        self.assertTrue(any(f.code == "ambiguous-vanilla" for f in report.findings))
        self.assertEqual(self.run_main("--strict"), 1)

    def test_proven_shared_dev_precedence_selects_vanilla_12(self):
        self.write_max_xp_pair()
        self.write_mod('key "MaxXPLevel","12"\n', "XPData.txt")
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.dispositions["identical"], 1)
        self.assertEqual(report.dispositions["override"], 0)
        self.assertEqual(report.ambiguous_vanilla, 0)
        self.assertEqual(report.findings, [])
        self.assertEqual(self.run_main("--strict"), 0)

    def test_proven_shared_dev_precedence_marks_vanilla_5_as_override(self):
        self.write_max_xp_pair()
        self.write_mod('key "MaxXPLevel","5"\n', "XPData.txt")
        report = A.audit(self.mod, self.vanilla)
        self.assertEqual(report.dispositions["identical"], 0)
        self.assertEqual(report.dispositions["override"], 1)
        self.assertEqual(report.ambiguous_vanilla, 0)
        self.assertEqual(report.findings, [])
        self.assertEqual(self.run_main("--strict"), 0)

    def test_same_layer_across_different_paks_remains_ambiguous(self):
        self.write(
            self.vanilla / "Gustav/Public/Shared/Stats/Generated/Data/Weapon.txt",
            VANILLA_WEAPON + 'data "ExtraVanillaField" "x"\n',
        )
        self.write_mod(COMPLETE_OVERRIDE)
        report = A.audit(self.mod, self.vanilla)
        self.assertTrue(any(f.code == "ambiguous-vanilla" for f in report.findings))
        self.assertEqual(self.run_main("--strict"), 1)

    def test_active_file_without_supported_blocks_fails_closed(self):
        self.write(
            self.mod / "ChaosReinforcements/Stats/Generated/Structure/Modifiers.txt",
            'modifier type "Armor"\n',
        )
        report = A.audit(self.mod, self.vanilla)
        self.assertTrue(any(f.code.startswith("unsupported") for f in report.findings))
        self.assertEqual(self.run_main("--strict"), 1)

    def test_readme_marker_update_contains_quick_counts(self):
        self.write_mod(COMPLETE_OVERRIDE)
        report = A.audit(self.mod, self.vanilla, label="Extended")
        readme = self.root / "README.md"
        self.write(readme, "# Fixture\n\n" + A.BEGIN_MARKER + "\nold\n" + A.END_MARKER + "\n")
        A.update_readme(readme, report)
        text = readme.read_text()
        self.assertIn("| Items (Weapon + Armor) | 0 | 1 | 0 |", text)
        self.assertNotIn("old", text)
        self.assertEqual(text.count(A.BEGIN_MARKER), 1)
        self.assertEqual(text.count(A.END_MARKER), 1)


if __name__ == "__main__":
    unittest.main()
