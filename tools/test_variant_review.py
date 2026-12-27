#!/usr/bin/env python3
"""Fixtures for variant review and atomic treasure curation tooling."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_variant_stats as B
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
            "VAN_ROOT": getattr(V, "VAN_ROOT", None),
            "repo_files": V.repo_files,
            "vanilla_path": V.vanilla_path,
            "src_path": C.src_path,
            "baseline_text": C.baseline_text,
        }
        V.REVIEW_DIR = self.root / "review"
        V.FLAGS = self.root / "v3-flags.txt"
        V.MANIFEST = self.root / "variant-manifest.txt"
        if hasattr(V, "VAN_ROOT"):
            V.VAN_ROOT = self.vanilla_root
        V.repo_files = lambda: [self.rel]
        V.vanilla_path = lambda rel: self.vanilla_root / rel
        C.src_path = lambda rel: self.repo_root / rel
        C.baseline_text = lambda rel: None

    def tearDown(self):
        for name, value in self.originals.items():
            if name in {"repo_files", "vanilla_path", "VAN_ROOT"}:
                setattr(V, name, value)
            else:
                setattr(
                    V if name in {"REVIEW_DIR", "FLAGS", "MANIFEST"} else C,
                    name,
                    value,
                )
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

    def test_treasure_split_is_atomic_and_verbatim(self):
        rel = Path("Shared/Stats/Generated/TreasureTable.txt")
        text = (
            'treasure itemtypes "Common"\r\n'
            'new treasuretable "Empty"\r\n'
            '// header-only\r\n'
            'new treasuretable "T_One"\r\n'
            'new subtable "1,1"\r\n'
            'object category "I_A",1,0,0,0,0,0,0,0\r\n'
            'new subtable "1,1"\r\n'
            'object category "I_B",1,0,0,0,0,0,0,0\r\n'
            'new treasuretable "T_Two"\r\n'
            'new subtable "1,1"\r\n'
            'object category "I_C",1,0,0,0,0,0,0,0\r\n'
        )

        preamble, tables = C.split_treasure_tables(text)

        self.assertEqual(preamble, ['treasure itemtypes "Common"\r\n'])
        self.assertEqual([table["name"] for table in tables], ["Empty", "T_One", "T_Two"])
        self.assertEqual(
            tables[0]["lines"],
            ['new treasuretable "Empty"\r\n', '// header-only\r\n'],
        )
        self.assertEqual(
            sum(line.strip() == 'new subtable "1,1"' for line in tables[1]["lines"]),
            2,
        )
        blocks = C.parse_file_blocks(rel, text)
        self.assertEqual(set(blocks), {"Empty", "T_One", "T_Two"})
        self.assertTrue(all(kind == "treasuretable" for kind, _payload in blocks.values()))
        self.assertIn('object category "I_A",1,0,0,0,0,0,0,0', blocks["T_One"][1])
        self.assertIn('object category "I_B",1,0,0,0,0,0,0,0', blocks["T_One"][1])
        b_preamble, b_tables = B.split_tables(text)
        self.assertEqual(b_preamble, ['treasure itemtypes "Common"\r\n'])
        self.assertEqual([table["name"] for table in b_tables], ["Empty", "T_One", "T_Two"])
        self.assertEqual(
            b_tables[0]["lines"],
            ['new treasuretable "Empty"\r\n', '// header-only\r\n'],
        )

    def test_treasure_diff_surfaces_comment_only_set_hidden_and_absent_tables(self):
        rel = Path("SharedDev/Stats/Generated/TreasureTable.txt")
        repo = (
            '// repo preamble\n'
            'new treasuretable "T_Comment"\n'
            'new subtable "1,1"\n'
            'object category "I_A",1,0,0,0,0,0,0,0 // owner note\n'
            'new treasuretable "T_Repeat"\n'
            'new subtable "-1"\n'
            'object category "I_B",1,0,0,0,0,0,0,0\n'
            'new subtable "-1"\n'
            'new subtable "1,1"\n'
            'object category "I_C",1,0,0,0,0,0,0,0\n'
            'new treasuretable "T_New"\n'
            'new subtable "1,1"\n'
            'object category "I_D",1,0,0,0,0,0,0,0\n'
            'new treasuretable "T_Same"\n'
            'new subtable "1,1"\n'
            'object category "I_E",1,0,0,0,0,0,0,0\n'
        )
        vanilla = (
            '// vanilla preamble\n'
            'new treasuretable "T_Comment"\n'
            'new subtable "1,1"\n'
            'object category "I_A",1,0,0,0,0,0,0,0\n'
            'new treasuretable "T_Repeat"\n'
            'new subtable "-1"\n'
            'object category "I_B",1,0,0,0,0,0,0,0\n'
            'new subtable "1,1"\n'
            'new subtable "1,1"\n'
            'object category "I_C",1,0,0,0,0,0,0,0\n'
            'new treasuretable "T_Same"\n'
            'new subtable "1,1"\n'
            'object category "I_E",1,0,0,0,0,0,0,0\n'
        )
        self.write(self.repo_root / rel, repo)
        self.write(self.vanilla_root / rel, vanilla)
        C.baseline_text = lambda _rel: repo

        _safe, text, blocks, _note = V.review_file(rel)

        categories = {name: cat for _kind, name, cat in blocks}
        self.assertEqual(categories["T_Comment"], "vanilla-drift")
        self.assertEqual(categories["T_Repeat"], "review-set-hidden")
        self.assertEqual(categories["T_New"], "review-vanilla-absent")
        self.assertTrue(all(kind == "treasuretable" for kind, _name, _cat in blocks))
        self.assertIn("# Preamble", text)
        self.assertIn("# generator: highest-precedence non-empty preamble is emitted", text)
        self.assertIn("-// vanilla preamble", text)
        self.assertIn("+// repo preamble", text)
        self.assertEqual(text.count("# Table:"), 3)
        self.assertIn("# Table: T_Comment", text)
        self.assertIn("# note: comment/format-only; ordered active lines are identical", text)
        self.assertIn("# Table: T_Repeat", text)
        self.assertIn("# note: generator line-set comparison hides this ordered/duplicate difference", text)
        self.assertIn("# Table: T_New", text)
        self.assertIn("# vanilla: absent; full repo table shown as an addition", text)
        self.assertNotIn("# Table: T_Same", text)

    def test_treasure_marks_lower_layer_provider_masked(self):
        shared = Path("Shared/Stats/Generated/TreasureTable.txt")
        shared_dev = Path("SharedDev/Stats/Generated/TreasureTable.txt")
        shared_text = (
            'new treasuretable "T_Shared"\n'
            'new subtable "-1"\n'
            'object category "I_A",1,0,0,0,0,0,0,0\n'
        )
        dev_text = shared_text.replace('"-1"', '"1,1"')
        self.write(self.repo_root / shared, shared_text)
        self.write(self.repo_root / shared_dev, dev_text)
        V.repo_files = lambda: [shared, shared_dev]

        _safe, text, blocks, _note = V.review_file(shared)

        categories = {name: cat for _kind, name, cat in blocks}
        self.assertEqual(categories["T_Shared"], "review-masked")
        self.assertNotIn("review-masked", V.LISTED)
        self.assertIn(f"# masked: winning provider is {shared_dev}; this copy is not emitted", text)

        _safe, dev_review, dev_blocks, _note = V.review_file(shared_dev)
        dev_categories = {name: cat for _kind, name, cat in dev_blocks}
        self.assertNotEqual(dev_categories["T_Shared"], "review-masked")
        self.assertIn(f"# winner: {shared_dev}; put any flag decision on this row", dev_review)

        other = Path("Shared/Stats/Generated/Loot/TreasureTable.txt")
        self.write(self.repo_root / other, shared_text)
        V.repo_files = lambda: [shared, shared_dev, other]
        _safe, other_review, other_blocks, _note = V.review_file(other)
        other_categories = {name: cat for _kind, name, cat in other_blocks}
        self.assertNotEqual(other_categories["T_Shared"], "review-masked")
        self.assertIn(f"# winner: {other}; put any flag decision on this row", other_review)

    def test_treasure_diff_includes_global_vanilla_context(self):
        rel = Path("SharedDev/Stats/Generated/TreasureTable.txt")
        other = Path("Shared/Stats/Generated/TreasureTable.txt")
        repo = (
            'new treasuretable "T_GlobalIdentical"\n'
            'new subtable "1,1"\n'
            'object category "I_A",1,0,0,0,0,0,0,0\n'
            'new treasuretable "T_Ambiguous"\n'
            'new subtable "1,1"\n'
            'object category "I_REPO",1,0,0,0,0,0,0,0\n'
        )
        own_vanilla = (
            'new treasuretable "T_Ambiguous"\n'
            'new subtable "1,1"\n'
            'object category "I_OWN",1,0,0,0,0,0,0,0\n'
        )
        other_vanilla = (
            'new treasuretable "T_GlobalIdentical"\n'
            'new subtable "1,1"\n'
            'object category "I_A",1,0,0,0,0,0,0,0\n'
            'new treasuretable "T_Ambiguous"\n'
            'new subtable "1,1"\n'
            'object category "I_OTHER",1,0,0,0,0,0,0,0\n'
        )
        self.write(self.repo_root / rel, repo)
        self.write(self.vanilla_root / rel, own_vanilla)
        self.write(self.vanilla_root / other, other_vanilla)
        V.repo_files = lambda: [rel]

        _safe, text, _blocks, _note = V.review_file(rel)

        self.assertIn("# global-vanilla: identical copy of", text)
        self.assertIn("review fallback + staged refs before skip", text)
        self.assertIn("# global-vanilla: AMBIGUOUS;", text)
        self.assertIn("definitions:", text)
        self.assertIn(str(other), text)
        self.assertIn(str(rel), text)

    def test_treasure_review_categories_round_trip_through_collect(self):
        rel = Path("SharedDev/Stats/Generated/TreasureTable.txt")
        repo = (
            'new treasuretable "T_SetHidden"\n'
            'new subtable "-1"\n'
            'object category "I_A",1,0,0,0,0,0,0,0\n'
            'new subtable "-1"\n'
            'new subtable "1,1"\n'
            'object category "I_B",1,0,0,0,0,0,0,0\n'
            'new treasuretable "T_Absent"\n'
            'new subtable "1,1"\n'
            'object category "I_C",1,0,0,0,0,0,0,0\n'
        )
        vanilla = (
            'new treasuretable "T_SetHidden"\n'
            'new subtable "-1"\n'
            'object category "I_A",1,0,0,0,0,0,0,0\n'
            'new subtable "1,1"\n'
            'new subtable "1,1"\n'
            'object category "I_B",1,0,0,0,0,0,0,0\n'
        )
        self.write(self.repo_root / rel, repo)
        self.write(self.vanilla_root / rel, vanilla)
        C.baseline_text = lambda _rel: repo
        V.repo_files = lambda: [rel]
        old_manifest = B.MANIFEST
        B.MANIFEST = V.MANIFEST
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                V.generate()
            flags = V.FLAGS.read_text()
            self.assertIn("treasuretable T_SetHidden :: review-set-hidden", flags)
            self.assertIn("treasuretable T_Absent :: review-vanilla-absent", flags)
            self.assertEqual(flags.count(" :: treasuretable "), 2)

            curated = []
            for line in flags.splitlines():
                if " T_SetHidden " in line:
                    line = line.replace("flag=both,1", "flag=extended")
                if " T_Absent " in line:
                    line = line.replace("flag=both,1", "flag=skip")
                curated.append(line)
            V.FLAGS.write_text("\n".join(curated) + "\n")
            with contextlib.redirect_stdout(io.StringIO()):
                V.collect(strict=True)
            decisions = B.load_decisions()
        finally:
            B.MANIFEST = old_manifest

        self.assertEqual(decisions, {
            (str(rel), "treasuretable", "T_SetHidden"): "extended",
            (str(rel), "treasuretable", "T_Absent"): "skip",
        })


if __name__ == "__main__":
    unittest.main()
