#!/usr/bin/env python3
"""Hermetic tests for tools/gen_spawn_tag.py (OBS036 Option A tag minting).

Covers the in-place template patcher (insert / merge / wrap / already cases,
idempotency, CRLF preservation, no duplicate wrappers), the Tags resource
format, and loca-handle consistency with tools/gen_teams.py. Never touches the
real workspace masters — all fixtures are inline strings or temp files.
"""
from __future__ import annotations

import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

import gen_spawn_tag as G  # noqa: E402
import gen_teams  # noqa: E402  (import-safe: main() is __main__-guarded)

T = "\t"
OTHER_UUID = "11111111-2222-3333-4444-555555555555"


def tpl(name: str, body: str = "") -> str:
    return (f"{T*5}<node id=\"GameObjects\">\r\n"
            f"{T*6}<attribute id=\"Name\" type=\"LSString\" value=\"{name}\" />\r\n"
            + body +
            f"{T*5}</node>\r\n")


def tags_body(uuid: str) -> str:
    return (f"{T*6}<children>\r\n{T*7}<node id=\"Tags\">\r\n{T*8}<children>\r\n"
            f"{T*9}<node id=\"Tag\">\r\n"
            f"{T*10}<attribute id=\"Object\" type=\"guid\" value=\"{uuid}\" />\r\n"
            f"{T*9}</node>\r\n{T*8}</children>\r\n{T*7}</node>\r\n{T*6}</children>\r\n")


def wrap(inner: str) -> str:
    return ('<?xml version="1.0" encoding="UTF-8"?>\r\n<save>\r\n\t<region id="Templates">\r\n'
            '\t\t<node id="Templates">\r\n\t\t\t<children>\r\n' + inner +
            '\t\t\t</children>\r\n\t\t</node>\r\n\t</region>\r\n</save>\r\n')


def tagged_values(node) -> list[str]:
    return [t.get("value") for t in node.findall(
        "./children/node[@id='Tags']/children/node[@id='Tag']/attribute[@id='Object']")]


class LocaAndResourceWriterFixtures(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.temp = tempfile.TemporaryDirectory(prefix="bg3-spawntag-")
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def _loca_xml(self) -> Path:
        p = self.root / "ChaosReinforcements.xml"
        p.write_text(
            '<?xml version="1.0" encoding="utf-8"?>\n<contentList>\n'
            '\t<content contentuid="hExistingEntry00000000000000000000000" version="1">Shout</content>\n'
            '<!-- BEGIN GENERATED team names (tools/gen_teams.py) -->\n'
            '\t<content contentuid="hGeneratedEntry0000000000000000000000" version="1">Halfling Hunter</content>\n'
            '\t<!-- END GENERATED team names -->\n</contentList>\n',
            encoding="utf-8")
        return p

    def test_loca_entries_inserted_above_marker_and_idempotent(self):
        p = self._loca_xml()
        r1 = G.ensure_loca_entries(path=p)
        self.assertEqual(r1["added"], 2)
        text = p.read_bytes().decode("utf-8")
        for handle, value in G.TAG_LOCA.values():
            self.assertIn(f'contentuid="{handle}"', text)
            self.assertIn(value, text)
        # placed in the hand-written section, above the generated block
        self.assertLess(text.find(G.TAG_LOCA["DisplayName"][0]), text.find("BEGIN GENERATED"))
        # existing entries untouched
        self.assertIn("hExistingEntry00000000000000000000000", text)
        self.assertIn("hGeneratedEntry0000000000000000000000", text)
        ET.parse(p)
        r2 = G.ensure_loca_entries(path=p)
        self.assertEqual(r2["added"], 0)
        self.assertEqual(p.read_bytes().decode("utf-8"), text, "second run must not change the file")

    def test_loca_check_mode_writes_nothing(self):
        p = self._loca_xml()
        before = p.read_bytes()
        r = G.ensure_loca_entries(check=True, path=p)
        self.assertEqual(r["added"], 2)
        self.assertEqual(p.read_bytes(), before)

    def test_loca_missing_marker_fails_loud(self):
        p = self.root / "nomarker.xml"
        p.write_text("<contentList>\n</contentList>\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            G.ensure_loca_entries(path=p)

    def test_tags_resource_write_idempotent_and_check_mode(self):
        p = self.root / "Tags" / f"{G.CHAOS_SPAWN_TAG_UUID}.lsx"
        r1 = G.write_tags_resource(path=p)
        self.assertEqual(r1["written"], 1)
        self.assertTrue(p.exists())
        first = p.read_bytes()
        r2 = G.write_tags_resource(path=p)
        self.assertEqual(r2["written"], 0)
        self.assertEqual(r2["already"], 1)
        self.assertEqual(p.read_bytes(), first)
        # check mode on a missing file reports but writes nothing
        p2 = self.root / "Tags2" / f"{G.CHAOS_SPAWN_TAG_UUID}.lsx"
        r3 = G.write_tags_resource(check=True, path=p2)
        self.assertEqual(r3["written"], 1)
        self.assertFalse(p2.exists())


class PatchTemplateTextFixtures(unittest.TestCase):
    def test_insert_plain_attribute_only_template(self):
        new, stats = G.patch_template_text(wrap(tpl("A")))
        self.assertEqual(stats["inserted"], 1)
        root = ET.fromstring(new)
        (node,) = root.findall(".//node[@id='GameObjects']")
        self.assertEqual(tagged_values(node), [G.CHAOS_SPAWN_TAG_UUID])
        self.assertEqual(len(node.findall("./children")), 1, "duplicate children wrapper")

    def test_already_tagged_template_untouched(self):
        original = wrap(tpl("B", tags_body(G.CHAOS_SPAWN_TAG_UUID)))
        new, stats = G.patch_template_text(original)
        self.assertEqual(new, original)
        self.assertEqual(stats["already"], 1)
        self.assertEqual(stats["inserted"] + stats["merged"] + stats["wrapped"], 0)

    def test_merge_into_existing_tags_preserves_other_tags(self):
        new, stats = G.patch_template_text(wrap(tpl("C", tags_body(OTHER_UUID))))
        self.assertEqual(stats["merged"], 1)
        (node,) = ET.fromstring(new).findall(".//node[@id='GameObjects']")
        vals = tagged_values(node)
        self.assertIn(OTHER_UUID, vals, "merge must not remove existing tags")
        self.assertEqual(vals.count(G.CHAOS_SPAWN_TAG_UUID), 1)
        self.assertEqual(len(node.findall(".//node[@id='Tags']")), 1, "nested Tags node")

    def test_insert_into_existing_children_wrapper_preserves_siblings(self):
        body = (f"{T*6}<children>\r\n{T*7}<node id=\"Action\">\r\n"
                f"{T*8}<attribute id=\"ActionType\" type=\"int32\" value=\"26\" />\r\n"
                f"{T*7}</node>\r\n{T*6}</children>\r\n")
        new, stats = G.patch_template_text(wrap(tpl("D", body)))
        self.assertEqual(stats["wrapped"], 1)
        (node,) = ET.fromstring(new).findall(".//node[@id='GameObjects']")
        self.assertIsNotNone(node.find("./children/node[@id='Action']"), "sibling lost")
        self.assertEqual(tagged_values(node), [G.CHAOS_SPAWN_TAG_UUID])
        self.assertEqual(len(node.findall("./children")), 1, "duplicate children wrapper")

    def test_idempotent_second_run(self):
        fixture = wrap(tpl("A") + tpl("C", tags_body(OTHER_UUID)))
        once, _ = G.patch_template_text(fixture)
        twice, stats = G.patch_template_text(once)
        self.assertEqual(twice, once)
        self.assertEqual(stats["already"], 2)
        self.assertEqual(stats["inserted"] + stats["merged"] + stats["wrapped"], 0)

    def test_crlf_preserved(self):
        new, _ = G.patch_template_text(wrap(tpl("A")))
        self.assertIn("\r\n", new)
        self.assertNotIn("\n", new.replace("\r\n", ""), "stray LF introduced")

    def test_every_template_tagged_exactly_once(self):
        fixture = wrap(tpl("A") + tpl("B", tags_body(G.CHAOS_SPAWN_TAG_UUID))
                       + tpl("C", tags_body(OTHER_UUID)))
        new, _ = G.patch_template_text(fixture)
        nodes = ET.fromstring(new).findall(".//node[@id='GameObjects']")
        self.assertEqual(len(nodes), 3)
        for node in nodes:
            self.assertEqual(tagged_values(node).count(G.CHAOS_SPAWN_TAG_UUID), 1)
            self.assertEqual(len(node.findall(".//node[@id='Tags']")), 1)


    def test_mixed_line_endings_preserved_per_block(self):
        # Review finding: real generated files can mix endings (ChaosItems.lsx has
        # 85 CRLF + 13,989 LF lines). Each block must keep its OWN ending.
        crlf_block = tpl("A")                                    # CRLF (tpl default)
        lf_block = tpl("B").replace("\r\n", "\n")                 # LF-only block
        fixture = wrap(crlf_block).replace("\r\n\t\t\t</children>",
                                           "\r\n" + lf_block + "\t\t\t</children>")
        new, stats = G.patch_template_text(fixture)
        self.assertEqual(stats["templates"], 2)
        self.assertEqual(stats["inserted"], 2)
        # the CRLF block's inserted lines end CRLF, the LF block's end LF
        tag_attr = f'<attribute id="Object" type="guid" value="{G.CHAOS_SPAWN_TAG_UUID}" />'
        self.assertEqual(new.count(tag_attr + "\r\n"), 1)
        self.assertEqual(new.count(tag_attr + "\n"), 1)
        self.assertNotIn(tag_attr + "\r\n\r\n", new)
        ET.fromstring(new)

    def test_self_closing_node_ignored_by_depth_count(self):
        # Review finding: ChaosItems.lsx has 402 self-closing <node id="X"/> lines;
        # they match neither the open nor the close regex and must not disturb
        # the GameObjects depth count.
        body = f"{T*6}<node id=\"SelfClosing\"/>\r\n"
        new, stats = G.patch_template_text(wrap(tpl("A", body)))
        self.assertEqual(stats["inserted"], 1)
        self.assertIn('<node id="SelfClosing"/>', new)
        (node,) = ET.fromstring(new).findall(".//node[@id='GameObjects']")
        self.assertEqual(tagged_values(node), [G.CHAOS_SPAWN_TAG_UUID])

    def test_merge_first_match_only_with_two_tags_nodes(self):
        # Review finding: the merge branch must tag only the FIRST Tags node —
        # a second one must never be double-tagged.
        two_tags = tags_body(OTHER_UUID) + tags_body(OTHER_UUID)
        new, stats = G.patch_template_text(wrap(tpl("A", two_tags)))
        self.assertEqual(stats["merged"], 1)
        self.assertEqual(new.count(f'value="{G.CHAOS_SPAWN_TAG_UUID}"'), 1)
        self.assertEqual(new.count('<node id="Tags">'), 2)

    def test_validation_rejects_double_tagged_template(self):
        # _validate_patched asserts UUID occurrence count == template count, so a
        # valid-XML template carrying the tag twice is refused before any write.
        once, _ = G.patch_template_text(wrap(tpl("A")))
        i = once.find(f"{T*9}<node id=\"Tag\">")
        j = once.find("</node>", i) + len("</node>\r\n")
        doubled = once[:j] + once[i:j] + once[j:]
        ET.fromstring(doubled)  # fixture itself is well-formed
        with self.assertRaises(SystemExit):
            G._validate_patched(doubled, "fixture")
        r = G._validate_patched(once, "fixture")
        self.assertEqual(r["tagged_templates"], 1)
        self.assertEqual(r["uuid_occurrences"], 1)


class TagsResourceFixtures(unittest.TestCase):
    def test_resource_parses_and_carries_frozen_identity(self):
        root = ET.fromstring(G.tags_resource_lsx())
        node = root.find("./region[@id='Tags']/node[@id='Tags']")
        self.assertIsNotNone(node)
        attrs = {a.get("id"): (a.get("value") if a.get("value") is not None else a.get("handle"))
                 for a in node.findall("./attribute")}
        self.assertEqual(attrs["Name"], "CHAOS_Spawn")
        self.assertEqual(attrs["UUID"], G.CHAOS_SPAWN_TAG_UUID)
        self.assertEqual(attrs["UUID"], "7dbec34c-6623-5560-9064-d31f69aeb3e3",
                         "frozen UUID drifted — save compatibility")
        self.assertEqual(attrs["DisplayName"], G.TAG_LOCA["DisplayName"][0])
        self.assertEqual(attrs["DisplayDescription"], G.TAG_LOCA["DisplayDescription"][0])
        cats = [c.find("./attribute[@id='Name']").get("value")
                for c in node.findall("./children/node[@id='Categories']/children/node[@id='Category']")]
        self.assertIn("Code", cats)

    def test_loca_handles_match_gen_teams_algorithm(self):
        # The tag entries must live in the same handle space as the team names:
        # same frozen namespace and algorithm as tools/gen_teams.py loca_handle.
        for key in ("tag:CHAOS_Spawn:DisplayName", "tag:CHAOS_Spawn:DisplayDescription",
                    "Halfling Hunter"):
            self.assertEqual(G.loca_handle(key), gen_teams.loca_handle(key))
        self.assertEqual(G.TAG_LOCA["DisplayName"][0],
                         G.loca_handle("tag:CHAOS_Spawn:DisplayName"))

    def test_generators_emit_the_same_node(self):
        # gen_look_templates.mint must emit the identical Tags block the patcher
        # inserts (single source of truth via gen_spawn_tag.tag_block_lines).
        import gen_look_templates as GL
        spec = {"stats": "Human_Commoner", "cvrid": "4047c801-a7df-3040-9d96-6e2484ee8f94",
                "visual": ""}
        node_str, _, _ = GL.mint("CHAOSDRESSED_Test", "26287685-17a9-443d-ab87-9d00f9fa7b3d", spec)
        root = ET.fromstring(wrap(node_str))
        (node,) = root.findall(".//node[@id='GameObjects']")
        self.assertEqual(tagged_values(node), [G.CHAOS_SPAWN_TAG_UUID])
        self.assertEqual(len(node.findall("./children")), 1)
        # gen_teams.py wires the same helper into its emission loop
        source = (TOOLS / "gen_teams.py").read_text(encoding="utf-8")
        self.assertIn("from gen_spawn_tag import tag_block_lines", source)
        self.assertIn("tag_block_lines(", source)


if __name__ == "__main__":
    unittest.main()
