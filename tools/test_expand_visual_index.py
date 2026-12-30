#!/usr/bin/env python3
"""Hermetic fixtures for tools/expand_visual_index.py."""
import json
import shutil
import sys
import tempfile
import unittest
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import expand_visual_index as V


def guid(number):
    return str(uuid.UUID(int=number))


def resource(gid, slots=()):
    slot_xml = ''.join(
        f'<node id="Slots"><attribute id="Slot" type="FixedString" value="{slot}" /></node>'
        for slot in slots)
    return (f'<node id="Resource">'
            f'<attribute id="ID" type="FixedString" value="{gid}" />'
            f'<attribute id="Name" type="LSString" value="Visual_{gid}" />'
            f'<children>{slot_xml}</children></node>')


def bank(*resources):
    return ('<save><version major="4" minor="0" revision="9" build="0" />'
            '<region id="CharacterVisualBank"><node id="CharacterVisualBank"><children>'
            + ''.join(resources) + '</children></node></region></save>')


def material_bank(gid):
    return ('<save><region id="MaterialPresetBank"><node id="MaterialPresetBank">'
            f'<children>{resource(gid, ("Body",))}</children>'
            '</node></region></save>')


def combined(*regions):
    return '<save><version major="4" minor="0" revision="9" build="0" />' + ''.join(regions) + '</save>'


def character_region(*resources):
    return ('<region id="CharacterVisualBank"><node id="CharacterVisualBank"><children>'
            + ''.join(resources) + '</children></node></region>')


def material_region(gid):
    return ('<region id="MaterialPresetBank"><node id="MaterialPresetBank"><children>'
            + resource(gid, ('Body',)) + '</children></node></region>')


def resource_ids(path, region_id='CharacterVisualBank'):
    root = ET.parse(path).getroot()
    result = []
    for region in root.iter('region'):
        if region.attrib.get('id') != region_id:
            continue
        for node in region.iter('node'):
            if node.attrib.get('id') != 'Resource':
                continue
            attrs = {a.attrib.get('id'): a.attrib.get('value')
                     for a in node.findall('attribute')}
            result.append(attrs.get('ID'))
    return result


class ExpandVisualIndexFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.build = self.base / 'build'
        self.roots = self.build / 'roots'
        self.extract = self.build / 'extract'
        self.converted = self.build / 'output' / 'converted'
        self.out = self.build / 'output' / 'index'
        self.roots.mkdir(parents=True)
        self.extract.mkdir(parents=True)
        (self.roots / 'Shared.lsx').write_text('<save><root /></save>\n', encoding='utf-8')
        (self.roots / 'Visuals-Old.lsx').write_text('<save><old /></save>\n', encoding='utf-8')

    def tearDown(self):
        self.temp.cleanup()

    def write_extract(self, relative, text):
        path = self.extract / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    @staticmethod
    def fake_converter(source, destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        return V.sha256(source), False

    def run_build(self, out=None, divine=None):
        converter = self.fake_converter if divine is None else None
        return V.build_index(
            self.roots, [('Fixture', self.extract)], self.converted,
            out or self.out, divine or self.base / 'no-divine-needed',
            build_root=self.build, converter=converter)

    def make_divine(self, mode='success'):
        log = self.base / 'divine-calls.log'
        script = self.base / f'fake-divine-{mode}.sh'
        if mode == 'success':
            action = 'cp "$src" "$dst"'
        elif mode == 'failure':
            action = 'printf partial > "$dst"; exit 1'
        elif mode == 'malformed':
            action = 'printf "<save>" > "$dst"; exit 0'
        elif mode == 'sleep':
            action = 'printf partial > "$dst"; sleep 5'
        else:
            raise ValueError(mode)
        script.write_text(f'''#!/bin/sh
echo call >> '{log}'
src=''; dst=''
while [ "$#" -gt 0 ]; do
  case "$1" in
    -s) src="$2"; shift 2 ;;
    -d) dst="$2"; shift 2 ;;
    *) shift ;;
  esac
done
{action}
''', encoding='utf-8')
        script.chmod(0o755)
        return script, log

    def test_merges_only_character_visual_regions_and_copies_roots(self):
        first, material, second = guid(1), guid(2), guid(3)
        self.write_extract(
            'Public/Shared/Content/A/_merged.lsf',
            combined(character_region(resource(first, ('Body',)), '<node id="Metadata" />'),
                     material_region(material)))
        self.write_extract(
            'Public/SharedDev/Content/B/_merged.lsf', bank(resource(second, ('Head',))))
        self.write_extract('Public/Shared/Content/Animations/_merged.lsf', '<save />')
        self.write_extract('Mods/Shared/GUI/metadata.lsf', 'CharacterVisualBank')
        manifest = self.run_build()
        self.assertEqual((self.out / 'Shared.lsx').read_bytes(),
                         (self.roots / 'Shared.lsx').read_bytes())
        self.assertFalse((self.out / 'Visuals-Old.lsx').exists())
        self.assertEqual(resource_ids(self.out / 'Visuals-Shared.lsx'), [first])
        self.assertEqual(resource_ids(self.out / 'Visuals-SharedDev.lsx'), [second])
        self.assertEqual(resource_ids(self.out / 'Visuals-Shared.lsx', 'MaterialPresetBank'), [])
        root = ET.parse(self.out / 'Visuals-Shared.lsx').getroot()
        self.assertFalse(any(node.attrib.get('id') == 'Metadata' for node in root.iter('node')))
        self.assertEqual(manifest['layers']['Shared']['resources'], 1)
        self.assertEqual(manifest['layers']['SharedDev']['resources'], 1)
        self.assertEqual(len(manifest['banks']), 2)
        self.assertEqual(manifest['skipped_without_layer'], 1)
        self.assertEqual([item['name'] for item in manifest['root_files']], ['Shared.lsx'])
        self.assertEqual([item['name'] for item in manifest['excluded_root_visual_files']],
                         ['Visuals-Old.lsx'])
        on_disk = json.loads((self.out / 'index-manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(on_disk['layers'], manifest['layers'])

    def test_duplicate_resources_are_preserved_in_source_order(self):
        shared = guid(1)
        self.write_extract('Public/Shared/Content/A/_merged.lsf',
                           bank(resource(shared, ('Body',))))
        self.write_extract('Public/Shared/Content/B/_merged.lsf',
                           bank(resource(shared, ('Body', 'Footwear'))))
        manifest = self.run_build()
        self.assertEqual(resource_ids(self.out / 'Visuals-Shared.lsx'), [shared, shared])
        self.assertEqual(manifest['layers']['Shared']['resources'], 2)
        root = ET.parse(self.out / 'Visuals-Shared.lsx').getroot()
        slots = []
        for node in root.iter('node'):
            if node.attrib.get('id') == 'Resource':
                slots.append(tuple(a.attrib.get('value') for a in node.iter('attribute')
                                   if a.attrib.get('id') == 'Slot'))
        self.assertEqual(slots, [('Body',), ('Body', 'Footwear')])

    def test_output_safety_and_nonempty_refusal(self):
        self.write_extract('Public/Shared/Content/A/_merged.lsf', bank(resource(guid(1))))
        cases = []
        nonempty = self.build / 'output' / 'nonempty'
        nonempty.mkdir(parents=True)
        (nonempty / 'keep.txt').write_text('keep', encoding='utf-8')
        cases.append(nonempty)
        cases.append(self.extract / 'inside-input')
        cases.append(self.build)  # output contains inputs: reverse overlap direction
        cases.append(self.base / 'outside-build')
        for out in cases:
            with self.subTest(out=out):
                with self.assertRaises(V.ExpandError):
                    self.run_build(out=out)
        self.assertEqual((nonempty / 'keep.txt').read_text(encoding='utf-8'), 'keep')

    def test_duplicate_extract_labels_are_rejected(self):
        with self.assertRaisesRegex(V.ExpandError, 'labels must be unique'):
            V.build_index(self.roots, [('Same', self.extract), ('Same', self.extract)],
                          self.converted, self.out, self.base / 'unused',
                          build_root=self.build, converter=self.fake_converter)

    def test_matching_sidecar_reuses_conversion_without_divine(self):
        source = self.write_extract('Public/Shared/Content/A/_merged.lsf',
                                    bank(resource(guid(1))))
        destination = self.converted / 'Fixture' / 'Public/Shared/Content/A/_merged.lsx'
        destination.parent.mkdir(parents=True)
        converted_xml = bank(resource(guid(2)))
        destination.write_text(converted_xml, encoding='utf-8')
        sidecar = destination.with_name(destination.name + '.sha256')
        sidecar.write_text(f'{V.sha256(source)} {V.sha256(destination)}\n', encoding='ascii')
        source_hash, reused = V.convert_resource(self.base / 'missing-divine', source, destination)
        self.assertTrue(reused)
        self.assertEqual(source_hash, V.sha256(source))
        self.assertEqual(destination.read_text(encoding='utf-8'), converted_xml)

    def test_malformed_strong_sidecar_cache_self_heals(self):
        source = self.write_extract('Public/Shared/Content/A/_merged.lsf',
                                    bank(resource(guid(1))))
        destination = self.converted / 'Fixture' / 'Public/Shared/Content/A/_merged.lsx'
        destination.parent.mkdir(parents=True)
        destination.write_text('<save>', encoding='utf-8')
        sidecar = destination.with_name(destination.name + '.sha256')
        sidecar.write_text(f'{V.sha256(source)} {V.sha256(destination)}\n', encoding='ascii')
        divine, log = self.make_divine('success')
        _, reused = V.convert_resource(divine, source, destination)
        self.assertFalse(reused)
        self.assertEqual(len(log.read_text(encoding='utf-8').splitlines()), 1)
        self.assertEqual(destination.read_bytes(), source.read_bytes())

    def test_sidecar_destination_mismatch_reconverts(self):
        source = self.write_extract('Public/Shared/Content/A/_merged.lsf',
                                    bank(resource(guid(1))))
        destination = self.converted / 'Fixture' / 'Public/Shared/Content/A/_merged.lsx'
        destination.parent.mkdir(parents=True)
        destination.write_text('stale', encoding='utf-8')
        sidecar = destination.with_name(destination.name + '.sha256')
        sidecar.write_text(f'{V.sha256(source)} {"0" * 64}\n', encoding='ascii')
        divine, _ = self.make_divine('success')
        _, reused = V.convert_resource(divine, source, destination)
        self.assertFalse(reused)
        self.assertEqual(destination.read_bytes(), source.read_bytes())
        self.assertEqual(sidecar.read_text(encoding='ascii').split()[1], V.sha256(destination))

    def test_legacy_one_hash_sidecar_is_reconverted(self):
        source = self.write_extract('Public/Shared/Content/A/_merged.lsf',
                                    bank(resource(guid(1))))
        destination = self.converted / 'Fixture' / 'Public/Shared/Content/A/_merged.lsx'
        destination.parent.mkdir(parents=True)
        destination.write_bytes(source.read_bytes())
        sidecar = destination.with_name(destination.name + '.sha256')
        sidecar.write_text(V.sha256(source) + '\n', encoding='ascii')
        divine, log = self.make_divine('success')
        _, reused = V.convert_resource(divine, source, destination)
        self.assertFalse(reused)
        self.assertEqual(len(log.read_text(encoding='utf-8').splitlines()), 1)
        self.assertEqual(len(sidecar.read_text(encoding='ascii').split()), 2)

    def test_malformed_returncode_zero_is_not_cached(self):
        source = self.write_extract('Public/Shared/Content/A/_merged.lsf',
                                    bank(resource(guid(1))))
        destination = self.converted / 'Fixture' / 'Public/Shared/Content/A/_merged.lsx'
        divine, _ = self.make_divine('malformed')
        with self.assertRaisesRegex(V.ExpandError, 'invalid LSX'):
            V.convert_resource(divine, source, destination)
        self.assertFalse(destination.exists())
        self.assertFalse(destination.with_name(destination.name + '.sha256').exists())
        self.assertEqual(list(destination.parent.iterdir()), [])

    def test_failed_conversion_cleans_temporary_and_sidecar(self):
        source = self.write_extract('Public/Shared/Content/A/_merged.lsf',
                                    bank(resource(guid(1))))
        destination = self.converted / 'Fixture' / 'Public/Shared/Content/A/_merged.lsx'
        divine, _ = self.make_divine('failure')
        with self.assertRaisesRegex(V.ExpandError, 'conversion failed'):
            V.convert_resource(divine, source, destination)
        self.assertFalse(destination.exists())
        self.assertFalse(destination.with_name(destination.name + '.sha256').exists())
        self.assertEqual(list(destination.parent.iterdir()), [])

    def test_conversion_timeout_cleans_temporary(self):
        source = self.write_extract('Public/Shared/Content/A/_merged.lsf',
                                    bank(resource(guid(1))))
        destination = self.converted / 'Fixture' / 'Public/Shared/Content/A/_merged.lsx'
        divine, _ = self.make_divine('sleep')
        with self.assertRaisesRegex(V.ExpandError, 'conversion failed'):
            V.convert_resource(divine, source, destination, timeout=0.01)
        self.assertFalse(destination.exists())
        self.assertEqual(list(destination.parent.iterdir()), [])

    def test_false_marker_alone_fails_closed(self):
        text = combined(material_region(guid(1))).replace(
            '</save>', '<!-- CharacterVisualBank --></save>')
        self.write_extract('Public/Shared/Content/A/_merged.lsf', text)
        with self.assertRaisesRegex(V.ExpandError, 'refusing an empty index'):
            self.run_build()
        self.assertFalse(self.out.exists())
        self.assertEqual(list(self.out.parent.glob(f'.{self.out.name}.*.tmp')), [])

    def test_wrong_tag_resource_fails_closed(self):
        wrong_tag = (f'<attribute id="Resource"><attribute id="ID" type="FixedString" '
                     f'value="{guid(1)}" /></attribute>')
        self.write_extract('Public/Shared/Content/A/_merged.lsf',
                           combined(character_region(wrong_tag)))
        with self.assertRaisesRegex(V.ExpandError, 'refusing an empty index'):
            self.run_build()
        self.assertFalse(self.out.exists())

    def test_false_marker_is_recorded_when_valid_banks_exist(self):
        self.write_extract('Public/Shared/Content/A/_merged.lsf', bank(resource(guid(1))))
        text = combined(material_region(guid(2))).replace(
            '</save>', '<!-- CharacterVisualBank --></save>')
        self.write_extract('Public/Shared/Content/B/_merged.lsf', text)
        manifest = self.run_build()
        self.assertEqual(manifest['skipped_no_character_visual_resources'],
                         ['Fixture:Public/Shared/Content/B/_merged.lsf'])
        self.assertEqual(resource_ids(self.out / 'Visuals-Shared.lsx'), [guid(1)])

    def test_labels_and_public_file_layer_are_validated(self):
        for label in ('../escape', 'a/b', '.', 'two words'):
            with self.subTest(label=label):
                with self.assertRaises(V.ExpandError):
                    V.validate_label(label)
        self.assertIsNone(V.layer_for(Path('Public/foo.lsf')))
        self.assertEqual(V.layer_for(Path('Public/Shared/Content/A/_merged.lsf')), 'Shared')

    def test_build_twice_is_byte_deterministic_and_resumes(self):
        self.write_extract('Public/Shared/Content/A/_merged.lsf',
                           bank(resource(guid(1), ('Body',))))
        divine, log = self.make_divine('success')
        first = self.build / 'output' / 'first'
        second = self.build / 'output' / 'second'
        self.run_build(out=first, divine=divine)
        self.assertEqual(len(log.read_text(encoding='utf-8').splitlines()), 1)
        self.run_build(out=second, divine=divine)
        self.assertEqual(len(log.read_text(encoding='utf-8').splitlines()), 1)  # reused
        first_files = sorted(path.name for path in first.glob('*.lsx'))
        self.assertEqual(first_files, sorted(path.name for path in second.glob('*.lsx')))
        for name in first_files:
            self.assertEqual((first / name).read_bytes(), (second / name).read_bytes(), name)
        self.assertEqual((first / 'index-manifest.json').read_bytes(),
                         (second / 'index-manifest.json').read_bytes())

    def test_missing_version_uses_default(self):
        text = bank(resource(guid(1))).replace(
            '<version major="4" minor="0" revision="9" build="0" />', '')
        self.write_extract('Public/Shared/Content/A/_merged.lsf', text)
        self.run_build()
        root = ET.parse(self.out / 'Visuals-Shared.lsx').getroot()
        self.assertEqual(dict(root.find('version').attrib), V.DEFAULT_VERSION)


if __name__ == '__main__':
    unittest.main()
