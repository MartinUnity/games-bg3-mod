#!/usr/bin/env python3
"""Fixtures for the donor-template Treasures/TradeTreasures scan."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scan_donor_treasures as S

UUID_A = "11111111-1111-1111-1111-111111111111"
UUID_B = "22222222-2222-2222-2222-222222222222"
UUID_C = "33333333-3333-3333-3333-333333333333"
UUID_D = "44444444-4444-4444-4444-444444444444"
UUID_TPL = "55555555-5555-5555-5555-555555555555"


def lsx_template(mapkey, name, ttype, treasures=(), trade=(), parent=None):
    """One top-level GameObjects template in Divine convert-resource shape."""
    lines = [
        '\t\t\t\t<node id="GameObjects">',
        f'\t\t\t\t\t<attribute id="MapKey" type="FixedString" value="{mapkey}" />',
        f'\t\t\t\t\t<attribute id="Name" type="LSString" value="{name}" />',
        f'\t\t\t\t\t<attribute id="Type" type="FixedString" value="{ttype}" />',
    ]
    if parent:
        lines.append(f'\t\t\t\t\t<attribute id="ParentTemplateId" type="FixedString" value="{parent}" />')
    lines.append('\t\t\t\t\t<children>')
    for node, values in (("Treasures", treasures), ("TradeTreasures", trade)):
        if values is None:
            continue
        lines.append(f'\t\t\t\t\t\t<node id="{node}">')
        lines.append('\t\t\t\t\t\t\t<children>')
        for v in values:
            lines.append('\t\t\t\t\t\t\t\t<node id="TreasureItem">')
            lines.append(f'\t\t\t\t\t\t\t\t\t<attribute id="Object" type="FixedString" value="{v}" />')
            lines.append('\t\t\t\t\t\t\t\t</node>')
        lines.append('\t\t\t\t\t\t\t</children>')
        lines.append('\t\t\t\t\t\t</node>')
    lines.append('\t\t\t\t\t</children>')
    lines.append('\t\t\t\t</node>')
    return "\n".join(lines)


def lsx_doc(*templates):
    return ("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<save>\n"
            "\t<region id=\"Templates\">\n\t\t<node id=\"Templates\">\n\t\t\t<children>\n"
            + "\n".join(templates) +
            "\n\t\t\t</children>\n\t\t</node>\n\t</region>\n</save>\n")


class ParseRootTemplatesFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def test_parse_extracts_treasures_and_trade(self):
        doc = lsx_doc(
            lsx_template(UUID_A, "Test_Donor_A", "character",
                         treasures=["Monster_Test", "Empty"], trade=["Empty"]),
            lsx_template(UUID_B, "Test_Donor_B", "character",
                         treasures=[], trade=["CRE_Test_Generic"]),
            lsx_template(UUID_C, "Test_Plain", "character", treasures=["Empty"]),
            lsx_template(UUID_D, "Test_Item", "item"),
        )
        p = self.write("Gustav.lsx", doc)
        templates = S.parse_root_templates(p)
        self.assertEqual(set(templates), {UUID_A, UUID_B, UUID_C, UUID_D})
        a = templates[UUID_A]
        self.assertEqual(a["name"], "Test_Donor_A")
        self.assertEqual(a["type"], "character")
        self.assertEqual(a["treasures"], ["Monster_Test", "Empty"])
        self.assertEqual(a["trade"], ["Empty"])
        self.assertEqual(templates[UUID_B]["trade"], ["CRE_Test_Generic"])
        self.assertEqual(templates[UUID_C]["treasures"], ["Empty"])
        self.assertEqual(templates[UUID_D]["type"], "item")

    def test_parse_survives_empty_node_ids(self):
        # regression: <node id="">...</node> pairs desynced the stack (open regex
        # required a non-empty id but the close matched) and swallowed templates
        doc = lsx_doc(
            '\t\t\t\t<node id="GameObjects">\n'
            f'\t\t\t\t\t<attribute id="MapKey" type="FixedString" value="{UUID_A}" />\n'
            f'\t\t\t\t\t<attribute id="Name" type="LSString" value="Test_Donor_A" />\n'
            '\t\t\t\t\t<attribute id="Type" type="FixedString" value="character" />\n'
            '\t\t\t\t\t<children>\n'
            '\t\t\t\t\t\t<node id="">\n'
            '\t\t\t\t\t\t\t<children>\n'
            '\t\t\t\t\t\t\t\t<node id="TreasureItem">\n'
            '\t\t\t\t\t\t\t\t\t<attribute id="Object" type="FixedString" value="Ignored_NotDirect" />\n'
            '\t\t\t\t\t\t\t\t</node>\n'
            '\t\t\t\t\t\t\t</children>\n'
            '\t\t\t\t\t\t</node>\n'
            '\t\t\t\t\t\t<node id="Treasures">\n\t\t\t\t\t\t\t<children>\n'
            '\t\t\t\t\t\t\t\t<node id="TreasureItem">\n'
            '\t\t\t\t\t\t\t\t\t<attribute id="Object" type="FixedString" value="Monster_Test" />\n'
            '\t\t\t\t\t\t\t\t</node>\n'
            '\t\t\t\t\t\t\t</children>\n\t\t\t\t\t\t</node>\n'
            '\t\t\t\t\t</children>\n\t\t\t\t</node>\n'
            + lsx_template(UUID_B, "Test_Donor_B", "character", trade=["CRE_Test_Generic"]))
        p = self.write("Gustav.lsx", doc)
        templates = S.parse_root_templates(p)
        self.assertEqual(set(templates), {UUID_A, UUID_B})
        self.assertEqual(templates[UUID_A]["treasures"], ["Monster_Test"])
        self.assertEqual(templates[UUID_B]["trade"], ["CRE_Test_Generic"])

    def test_parse_ignores_nested_gameobjects(self):
        # a child GameObjects inside a template must not reset or close the parent
        inner = ('\t\t\t\t\t\t<node id="GameObjects">\n'
                 '\t\t\t\t\t\t\t<attribute id="MapKey" type="FixedString" value="' + UUID_D + '" />\n'
                 '\t\t\t\t\t\t\t<attribute id="Type" type="FixedString" value="item" />\n'
                 '\t\t\t\t\t\t</node>\n')
        doc = lsx_doc(
            '\t\t\t\t<node id="GameObjects">\n'
            f'\t\t\t\t\t<attribute id="MapKey" type="FixedString" value="{UUID_A}" />\n'
            f'\t\t\t\t\t<attribute id="Name" type="LSString" value="Test_Donor_A" />\n'
            '\t\t\t\t\t<attribute id="Type" type="FixedString" value="character" />\n'
            '\t\t\t\t\t<children>\n' + inner +
            '\t\t\t\t\t\t<node id="Treasures">\n\t\t\t\t\t\t\t<children>\n'
            '\t\t\t\t\t\t\t\t<node id="TreasureItem">\n'
            '\t\t\t\t\t\t\t\t\t<attribute id="Object" type="FixedString" value="Monster_Test" />\n'
            '\t\t\t\t\t\t\t\t</node>\n'
            '\t\t\t\t\t\t\t</children>\n\t\t\t\t\t\t</node>\n'
            '\t\t\t\t\t</children>\n\t\t\t\t</node>')
        p = self.write("Shared.lsx", doc)
        templates = S.parse_root_templates(p)
        self.assertEqual(set(templates), {UUID_A})
        self.assertEqual(templates[UUID_A]["treasures"], ["Monster_Test"])


class ScanFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.lua = self.root / "Lua"
        self.lua.mkdir()
        self.tpl = self.root / "RootTemplates"
        self.tpl.mkdir()
        self.dumps = self.root / "dumps"
        self.dumps.mkdir()
        # donor A: rolled via a Lua Name_UUID ref; donor B: parent of a mod template
        (self.lua / "CreatureDB.lua").write_text(
            'CHAOS_DB = {\n  Beast = {\n'
            f'    {{ id = "Test_Donor_A_{UUID_A}", hp = 13 }},\n'
            '  },\n}\n', encoding="utf-8")
        (self.tpl / "ChaosTeams.lsx").write_text(
            lsx_doc(lsx_template(UUID_TPL, "CHAOST_test_human_m", "character",
                                 parent=UUID_B)), encoding="utf-8")
        (self.dumps / "Gustav.lsx").write_text(lsx_doc(
            lsx_template(UUID_A, "Test_Donor_A", "character",
                         treasures=["Monster_Test"], trade=["Empty"]),
            lsx_template(UUID_B, "Test_Donor_B", "character",
                         treasures=[], trade=["CRE_Test_Generic"]),
            lsx_template(UUID_C, "Test_Plain", "character", treasures=["Empty"]),
        ), encoding="utf-8")
        self.manifest = self.root / "variant-manifest.txt"
        self.manifest.write_text(
            "Shared/Stats/Generated/TreasureTable.txt :: treasuretable Monster_Test :: extended\n"
            "Shared/Stats/Generated/TreasureTable.txt :: treasuretable CRE_Test_Generic :: skip\n"
            "Shared/Stats/Generated/TreasureTable.txt :: treasuretable Other_Table :: both\n",
            encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def run_scan(self, *extra):
        refs = S.collect_spawn_refs(self.lua, self.tpl)
        decisions = S.load_manifest_table_decisions(self.manifest)
        templates = {}
        for d in sorted(self.dumps.glob("*.lsx")):
            templates.update(S.parse_root_templates(d))
        return S.build_report(templates, refs, decisions), refs, decisions, templates

    def test_collect_spawn_refs_finds_lua_and_mod_parent(self):
        refs = S.collect_spawn_refs(self.lua, self.tpl)
        self.assertIn(UUID_A, refs)
        self.assertIn(UUID_B, refs)          # via mod-template ParentTemplateId
        self.assertIn(UUID_TPL, refs)        # via mod-template MapKey
        self.assertIn("lua:CreatureDB.lua", refs[UUID_A])
        self.assertIn("mod-parent:ChaosTeams.lsx", refs[UUID_B])

    def test_manifest_decisions(self):
        decisions = S.load_manifest_table_decisions(self.manifest)
        self.assertEqual(decisions["Monster_Test"], "extended")
        self.assertEqual(decisions["CRE_Test_Generic"], "skip")
        self.assertEqual(decisions["Other_Table"], "both")

    def test_build_report_rows_and_override_flag(self):
        rows, refs, decisions, templates = self.run_scan()
        by_uuid = {r["uuid"]: r for r in rows}
        # donor A rolls Monster_Test (treasures), which we override -> flagged
        self.assertIn(UUID_A, by_uuid)
        self.assertEqual(by_uuid[UUID_A]["treasures"], ["Monster_Test"])
        self.assertEqual(by_uuid[UUID_A]["overridden"], ["Monster_Test"])
        # donor B rolls CRE_Test_Generic via trade; manifest says skip -> not flagged
        self.assertIn(UUID_B, by_uuid)
        self.assertEqual(by_uuid[UUID_B]["trade"], ["CRE_Test_Generic"])
        self.assertEqual(by_uuid[UUID_B]["overridden"], [])
        # plain donor with only Empty is not reported
        self.assertNotIn(UUID_C, by_uuid)
        # the mod's own template (no treasures) is not reported either
        self.assertNotIn(UUID_TPL, by_uuid)

    def test_render_markdown_mentions_counts(self):
        rows, refs, decisions, templates = self.run_scan()
        md = S.render_markdown(rows, decisions, len(templates), len(refs))
        self.assertIn("character donors with non-Empty treasure tables: 2", md)
        self.assertIn("`Monster_Test`", md)
        self.assertIn("Donor tables we also override", md)

    def test_main_strict_exit_codes(self):
        refs = S.collect_spawn_refs(self.lua, self.tpl)
        decisions = S.load_manifest_table_decisions(self.manifest)
        md = self.root / "out.md"
        rc = S.main(["--lsx-dir", str(self.dumps), "--md", str(md)],
                    refs=refs, decisions=decisions)
        self.assertEqual(rc, 0)          # report-only mode never fails
        self.assertTrue(md.exists())
        rc = S.main(["--lsx-dir", str(self.dumps), "--strict"],
                    refs=refs, decisions=decisions)
        self.assertEqual(rc, 1)          # donors carry loot -> strict fails

    def test_main_strict_passes_when_no_donor_rolls(self):
        # a dump where the only referenced character has Empty treasures
        empty_dumps = self.root / "empty_dumps"
        empty_dumps.mkdir()
        (empty_dumps / "Gustav.lsx").write_text(lsx_doc(
            lsx_template(UUID_C, "Test_Plain", "character", treasures=["Empty"]),
        ), encoding="utf-8")
        (self.lua / "CreatureDB.lua").write_text(
            f'CHAOS_DB = {{ x = {{ {{ id = "Test_Plain_{UUID_C}" }} }} }}\n',
            encoding="utf-8")
        (self.tpl / "ChaosTeams.lsx").write_text(lsx_doc(), encoding="utf-8")
        refs = S.collect_spawn_refs(self.lua, self.tpl)
        decisions = S.load_manifest_table_decisions(self.manifest)
        rc = S.main(["--lsx-dir", str(empty_dumps), "--strict"],
                    refs=refs, decisions=decisions)
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
