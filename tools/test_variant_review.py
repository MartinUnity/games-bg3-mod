#!/usr/bin/env python3
"""Fixtures for non-destructive review diff regeneration."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classify_game_changes as C
import variant_review as V


REPO_BLOCK = """new entry "TestPassive"
type "PassiveData"
using "_PASSIVES"
data "Boosts" "Owner"
"""
VANILLA_BLOCK = REPO_BLOCK.replace("Owner", "Vanilla")


class VariantReviewDiffFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.rel = Path("GustavDev/Stats/Generated/Data/Passive.txt")
        self.repo_root = self.root / "repo"
        self.vanilla_root = self.root / "vanilla"
        self.write(self.repo_root / self.rel, REPO_BLOCK)
        self.write(self.vanilla_root / self.rel, VANILLA_BLOCK)

        self.originals = {
            "REVIEW_DIR": V.REVIEW_DIR,
            "FLAGS": V.FLAGS,
            "MANIFEST": V.MANIFEST,
            "repo_files": V.repo_files,
            "vanilla_path": V.vanilla_path,
            "src_path": C.src_path,
            "baseline_text": C.baseline_text,
        }
        V.REVIEW_DIR = self.root / "review"
        V.FLAGS = self.root / "v3-flags.txt"
        V.MANIFEST = self.root / "variant-manifest.txt"
        V.repo_files = lambda: [self.rel]
        V.vanilla_path = lambda rel: self.vanilla_root / rel
        C.src_path = lambda rel: self.repo_root / rel
        C.baseline_text = lambda rel: None

    def tearDown(self):
        for name, value in self.originals.items():
            if name in {"repo_files", "vanilla_path"}:
                setattr(V, name, value)
            else:
                setattr(V if name in {"REVIEW_DIR", "FLAGS", "MANIFEST"} else C, name, value)
        self.temp.cleanup()

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_diffs_preserve_curated_flags_and_manifest(self):
        flags = (
            f"{self.rel} :: entry TestPassive :: owner-edit-vanilla :: flag=extended\n"
        )
        self.write(V.FLAGS, flags)
        self.write(V.MANIFEST, "manifest sentinel\n")
        before = (V.FLAGS.read_bytes(), V.MANIFEST.read_bytes())

        with contextlib.redirect_stdout(io.StringIO()):
            selected = V.regenerate_diffs(["Passive.txt"])

        self.assertEqual(selected, [self.rel])
        self.assertEqual((V.FLAGS.read_bytes(), V.MANIFEST.read_bytes()), before)
        diff_path = V.REVIEW_DIR / "GustavDev__Stats__Generated__Data__Passive.txt.diff"
        text = diff_path.read_text()
        self.assertIn(f"# Review diff: {self.rel}", text)
        self.assertIn("# generator: entry/key review", text)
        self.assertIn('-data "Boosts" "Vanilla"', text)
        self.assertIn('+data "Boosts" "Owner"', text)
        self.assertEqual(list(V.REVIEW_DIR.glob("*.diff")), [diff_path])

    def test_all_files_regeneration_marks_skipped_xp_and_treasure(self):
        xp_rel = Path("Shared/Stats/Generated/Data/XPData-67.txt")
        treasure_rel = Path("Shared/Stats/Generated/TreasureTable.txt")
        for rel, repo_text, vanilla_text in (
            (xp_rel, 'key "Level1","2"\n', 'key "Level1","1"\n'),
            (
                treasure_rel,
                'new treasuretable "T_Test"\nnew subtable "1,1"\nobject category "I_NEW",1,0,0,0,0,0,0,0\n',
                'new treasuretable "T_Test"\nnew subtable "1,1"\nobject category "I_OLD",1,0,0,0,0,0,0,0\n',
            ),
        ):
            self.write(self.repo_root / rel, repo_text)
            self.write(self.vanilla_root / rel, vanilla_text)
        V.repo_files = lambda: [self.rel, xp_rel, treasure_rel]
        self.write(V.FLAGS, "curated sentinel\n")
        self.write(V.MANIFEST, "manifest sentinel\n")
        before = (V.FLAGS.read_bytes(), V.MANIFEST.read_bytes())

        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            selected = V.regenerate_diffs()

        self.assertEqual(selected, [self.rel, xp_rel, treasure_rel])
        self.assertEqual(len(list(V.REVIEW_DIR.glob("*.diff"))), 3)
        self.assertEqual((V.FLAGS.read_bytes(), V.MANIFEST.read_bytes()), before)
        self.assertIn("SKIPPED by generator", stdout.getvalue())
        self.assertIn("whole tables only", stdout.getvalue())

    def test_generate_still_refuses_to_overwrite_curated_flags(self):
        self.write(
            V.FLAGS,
            f"{self.rel} :: entry TestPassive :: owner-edit-vanilla :: flag=extended\n",
        )
        with self.assertRaises(SystemExit):
            V.generate()
        self.assertFalse(V.REVIEW_DIR.exists())

    def test_generate_still_writes_template_and_diff_without_curated_flags(self):
        with contextlib.redirect_stdout(io.StringIO()):
            V.generate()
        self.assertIn("flag=both,1", V.FLAGS.read_text())
        self.assertTrue(
            (V.REVIEW_DIR / "GustavDev__Stats__Generated__Data__Passive.txt.diff").is_file()
        )

    def test_selector_rejects_unknown_and_ambiguous_names(self):
        with self.assertRaises(SystemExit):
            V.select_repo_files(["DoesNotExist.txt"])
        diff_name = str(self.rel).replace("/", "__") + ".diff"
        self.assertEqual(V.select_repo_files([diff_name]), [self.rel])
        other = Path("Shared/Stats/Generated/Data/Passive.txt")
        V.repo_files = lambda: [self.rel, other]
        with self.assertRaises(SystemExit):
            V.select_repo_files(["Passive.txt"])
        self.assertEqual(V.select_repo_files([str(other)]), [other])

    def test_generator_scope_notes_cover_dead_review_rows(self):
        self.assertIn(
            "SKIPPED",
            V.generator_note(Path("Shared/Stats/Generated/Data/XPData-67.txt")),
        )
        self.assertIn(
            "whole tables only",
            V.generator_note(Path("Shared/Stats/Generated/TreasureTable.txt")),
        )


if __name__ == "__main__":
    unittest.main()
