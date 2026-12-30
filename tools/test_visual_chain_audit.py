#!/usr/bin/env python3
"""Hermetic fixtures for tools/visual_chain_audit.py (standard-library unittest).

Run directly or through pytest:
    python3 tools/test_visual_chain_audit.py -v
    python3 -m pytest tools/test_visual_chain_audit.py -v
"""
import contextlib
import csv
import io
import os
import shutil
import sys
import tempfile
import unittest
import uuid
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visual_chain_audit as V


def guid(number):
    return str(uuid.UUID(int=number))


def root_node(name, mapkey, parent=None, cvrid=None, visual=None, equipment=None,
              stats='Stats_A', type_name='character'):
    attrs = [
        ('MapKey', 'FixedString', mapkey), ('Name', 'LSString', name),
        ('Type', 'FixedString', type_name), ('Stats', 'FixedString', stats),
    ]
    if parent is not None:
        attrs.append(('ParentTemplateId', 'FixedString', parent))
    if cvrid is not None:
        attrs.append(('CharacterVisualResourceID', 'FixedString', cvrid))
    if visual is not None:
        attrs.append(('VisualTemplate', 'FixedString', visual))
    if equipment is not None:
        attrs.append(('Equipment', 'FixedString', equipment))
    body = ''.join(f'\n<attribute id="{key}" type="{kind}" value="{value}" />'
                   for key, kind, value in attrs)
    return f'<node id="GameObjects">{body}\n</node>'


def visual_node(cvrid, slots, show=None, body_set='body-set', extra_attrs=''):
    attrs = f'\n<attribute id="ID" type="FixedString" value="{cvrid}" />'
    attrs += f'\n<attribute id="BodySetVisual" type="FixedString" value="{body_set}" />'
    attrs += extra_attrs
    if show is not None:
        attrs += f'\n<attribute id="ShowEquipmentVisuals" type="bool" value="{show}" />'
    children = ''.join(f'\n<node id="Slots"><attribute id="Slot" type="FixedString" value="{slot}" /></node>'
                       for slot in slots)
    return f'<node id="Resource">{attrs}\n<children>{children}\n</children>\n</node>'


def equipment_node(name, cvrid):
    return (f'<node id="EquipmentRace">\n<attribute id="Name" type="LSString" value="{name}" />'
            f'\n<attribute id="CharacterVisual" type="guid" value="{cvrid}" />\n</node>')


class VisualChainAuditFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root_dir = self.base / 'roots'
        self.shared_dir = self.base / 'shared'
        self.workspace = self.base / 'workspace'
        self.evidence = self.base / 'config' / 'evidence.txt'
        self.out = self.base / 'report'
        self.server = self.workspace / V.SERVER_REL
        self.root_templates = self.workspace / V.ROOTS_REL
        self.write(self.root_dir / 'Shared.lsx', '<save>\n</save>\n')
        self.write(self.root_dir / 'Visuals-Shared.lsx', '<save>\n</save>\n')
        self.equipment_path = self.shared_dir / 'Mods/Shared/EquipmentSettings/EquipmentRaces.lsx'
        self.write(self.equipment_path, '<save>\n</save>\n')
        self.write(self.server / 'CreatureDB.lua', 'CHAOS_DB = {\n}\n')
        self.write(self.server / 'LookTemplates.lua', 'CHAOS_DRESSED = {\n}\nCHAOS_LOOK = {\n}\n')
        self.write(self.root_templates / 'ChaosTeams.lsx', '<save>\n</save>\n')
        self.write(self.root_templates / 'ChaosDressed.lsx', '<save>\n</save>\n')
        self.write(self.evidence, '# no curated evidence\n')

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    @staticmethod
    def append(path, node):
        text = path.read_text(encoding='utf-8')
        if '</save>' not in text:
            text = '<save>\n</save>\n'
        path.write_text(text.replace('</save>', node + '\n</save>'), encoding='utf-8')

    def add_root(self, node, layer='Shared.lsx'):
        path = self.root_dir / layer
        if not path.exists():
            self.write(path, '<save>\n</save>\n')
        self.append(path, node)

    def add_visual(self, node, layer='Visuals-Shared.lsx', region='CharacterVisualBank'):
        path = self.root_dir / layer
        if not path.exists():
            self.write(path, '<save>\n</save>\n')
        self.append(path, (f'<region id="{region}"><node id="{region}"><children>'
                           f'{node}</children></node></region>'))

    def add_equipment(self, node):
        self.append(self.equipment_path, node)

    def add_workspace_root(self, node, filename='ChaosDressed.lsx'):
        self.append(self.root_templates / filename, node)

    def set_db(self, *entries):
        lines = ['CHAOS_DB = {', '  Humanoid = {']
        for pool_id, player_race in entries:
            suffix = ', pr = true' if player_race else ''
            lines.append(f'    {{ id = "{pool_id}", hp = 1{suffix} }},')
        lines += ['  },', '}', '']
        self.write(self.server / 'CreatureDB.lua', '\n'.join(lines))

    def set_look(self, mappings=()):
        lines = ['CHAOS_DRESSED = {']
        for original, replacement in mappings:
            lines.append(f'  ["{original}"] = "{replacement}",')
        lines += ['}', 'CHAOS_LOOK = {', '}', '']
        self.write(self.server / 'LookTemplates.lua', '\n'.join(lines))

    def set_evidence(self, text):
        self.write(self.evidence, text)

    def audit(self):
        return V.VisualAudit(self.root_dir, self.shared_dir, self.workspace, self.evidence).load()

    def main(self, *args):
        argv = ['--root-dir', str(self.root_dir), '--shared-dir', str(self.shared_dir),
                '--workspace', str(self.workspace), '--evidence', str(self.evidence),
                '--out-dir', str(self.out)] + list(args)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return V.main(argv)

    def test_inherited_ordinary_visual_and_slots(self):
        parent, child, cvrid = guid(2), guid(1), guid(100)
        self.add_root(root_node('BASE_Parent', parent, cvrid=cvrid))
        self.add_root(root_node('Child', child, parent=parent, stats='Stats_Child'))
        self.add_visual(visual_node(cvrid, ['Head', 'Body', 'Footwear']))
        self.set_db((f'Child_{child}', True))
        row = self.audit().rows()[0]
        self.assertEqual(row['class'], 'ordinary-visual')
        self.assertEqual(row['queue'], 'static-resolved')
        self.assertEqual(row['review'], 'no')
        self.assertEqual(row['slots'], 'Head;Body;Footwear')
        self.assertEqual(row['cvrid_source'], 'BASE_Parent')
        self.assertIn('Child', row['parent_chain'])
        self.assertIn('BASE_Parent', row['parent_chain'])
        self.assertEqual(row['player_race'], 'true')

    def test_equipment_race_is_composition_review_not_hard_error(self):
        root, cvrid = guid(1), guid(101)
        self.add_root(root_node('HumanRoot', root, cvrid=cvrid, equipment='EQP_Test'))
        self.add_equipment(equipment_node('Human Female', cvrid))
        self.set_db((f'HumanRoot_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['class'], 'equipment-race-visual')
        self.assertEqual(row['queue'], 'composition-review')
        self.assertEqual(row['review'], 'yes')
        self.assertEqual(row['equipment_race'], 'Human Female')
        self.assertEqual(row['equipment'], 'EQP_Test')

    def test_index_gap_and_evidence_scope(self):
        direct, probe, composition, naked, donor_naked = guid(1), guid(2), guid(3), guid(4), guid(5)
        unresolved, equipment_cvrid, donor_naked_cvrid = guid(102), guid(103), guid(104)
        for number, name, cvrid in ((direct, 'Direct', unresolved), (probe, 'Probe', unresolved),
                                    (composition, 'Composition', equipment_cvrid),
                                    (naked, 'Naked', unresolved),
                                    (donor_naked, 'DonorNaked', donor_naked_cvrid)):
            self.add_root(root_node(name, number, cvrid=cvrid))
        self.add_workspace_root(root_node('Probe', probe, cvrid=unresolved))
        self.add_equipment(equipment_node('Human Female', equipment_cvrid))
        self.set_db((f'Direct_{direct}', False), (f'Composition_{composition}', False),
                    (f'Naked_{naked}', False), (f'DonorNaked_{donor_naked}', False))
        self.set_evidence(
            f'cvrid {unresolved} live-clothed fixture donor-proven-elsewhere\n'
            f'cvrid {equipment_cvrid} live-clothed fixture donor-proven-elsewhere\n'
            f'cvrid {donor_naked_cvrid} live-naked fixture donor-observed-elsewhere\n'
            f'root {naked} live-naked fixture exact-root-observation\n')
        rows = {row['root_guid']: row for row in self.audit().rows()}
        self.assertEqual(rows[direct]['queue'], 'index-gap-explained')
        self.assertEqual(rows[direct]['review'], 'no')
        self.assertEqual(rows[probe]['queue'], 'probe-only')
        self.assertEqual(rows[probe]['review'], 'no')
        self.assertEqual(rows[composition]['queue'], 'composition-review')
        self.assertEqual(rows[composition]['review'], 'yes')
        self.assertEqual(rows[naked]['queue'], 'confirmed-visual')
        self.assertEqual(rows[naked]['review'], 'yes')
        self.assertEqual(rows[donor_naked]['queue'], 'index-gap')
        self.assertNotEqual(rows[donor_naked]['queue'], 'confirmed-visual')

    def test_root_naked_overrides_derived_live_dressed(self):
        original, replacement, ordinary, unresolved = guid(1), guid(2), guid(100), guid(102)
        self.add_root(root_node('Original', original, cvrid=ordinary))
        self.add_visual(visual_node(ordinary, ['Body']))
        self.add_workspace_root(root_node('Replacement', replacement, cvrid=unresolved))
        self.set_look(((f'Original_{original}', f'Replacement_{replacement}'),))
        self.set_db((f'Original_{original}', False))
        self.set_evidence(f'root {replacement} live-naked fixture exact-root-observation\n')
        rows = self.audit().rows()
        self.assertEqual(len(rows), 1)  # live replacement is not double-listed
        row = rows[0]
        self.assertEqual(row['root_guid'], replacement)
        self.assertEqual(row['delivery'], 'dressed')
        self.assertEqual(row['evidence'], 'live-dressed')
        self.assertEqual(row['queue'], 'confirmed-visual')
        self.assertEqual(row['original_class'], 'ordinary-visual')
        self.assertEqual(row['review'], 'yes')

    def test_visual_template_cleared_uses_own_cvrid_only(self):
        parent, child, dressed, control = guid(2), guid(1), guid(3), guid(4)
        inherited_cvrid, own_cvrid = guid(100), guid(101)
        self.add_root(root_node('BASE_Parent', parent, cvrid=inherited_cvrid))
        self.add_visual(visual_node(inherited_cvrid, ['Body']))
        # Own VisualTemplate="" clears inherited art; no own CVRID -> invisible/artless.
        self.add_root(root_node('ClearedNoOwn', child, parent=parent, visual=''))
        # Same cleared shape WITH its own CVRID -> resolves on that CVRID alone.
        self.add_root(root_node('ClearedOwn', dressed, parent=parent, visual='', cvrid=own_cvrid))
        self.add_visual(visual_node(own_cvrid, ['Body', 'Footwear']))
        # Control: no own VisualTemplate -> normal inheritance still works.
        self.add_root(root_node('Control', control, parent=parent))
        # INHERITED clear (documented limit): a parent with VisualTemplate="" and no
        # own CVRID does NOT sever CVRID lookup for descendants. Vanilla female-Guild
        # roots prove deeper generic CVRIDs still render body art (naked but visible),
        # so the leaf resolves chain-wide instead of becoming a false hard-error.
        grand, mid, leaf, leaf_own = guid(5), guid(6), guid(7), guid(8)
        grand_cvrid, leaf_cvrid = guid(105), guid(106)
        self.add_root(root_node('BASE_Grand', grand, cvrid=grand_cvrid))
        self.add_visual(visual_node(grand_cvrid, ['Body']))
        self.add_root(root_node('ClearedMid', mid, parent=grand, visual=''))
        self.add_root(root_node('LeafOfCleared', leaf, parent=mid))
        self.add_root(root_node('LeafOwnCvrid', leaf_own, parent=mid, cvrid=leaf_cvrid))
        self.add_visual(visual_node(leaf_cvrid, ['Body']))
        self.set_db((f'ClearedNoOwn_{child}', False), (f'ClearedOwn_{dressed}', False),
                    (f'Control_{control}', False), (f'LeafOfCleared_{leaf}', False),
                    (f'LeafOwnCvrid_{leaf_own}', False))
        rows = {row['root_name']: row for row in self.audit().rows()}
        self.assertEqual(rows['ClearedNoOwn']['queue'], 'hard-error')
        self.assertIn('empty-visual-no-cvrid', rows['ClearedNoOwn']['class'])
        self.assertEqual(rows['ClearedOwn']['queue'], 'static-resolved')
        self.assertEqual(rows['ClearedOwn']['class'], 'ordinary-visual')
        self.assertEqual(rows['ClearedOwn']['cvrid'], own_cvrid)
        self.assertEqual(rows['ClearedOwn']['cvrid_source'], 'ClearedOwn')
        self.assertEqual(rows['ClearedOwn']['slots'], 'Body;Footwear')
        self.assertEqual(rows['Control']['queue'], 'static-resolved')
        self.assertEqual(rows['Control']['cvrid'], inherited_cvrid)
        self.assertEqual(rows['LeafOfCleared']['queue'], 'static-resolved')
        self.assertEqual(rows['LeafOfCleared']['cvrid'], grand_cvrid)
        self.assertEqual(rows['LeafOfCleared']['cvrid_source'], 'BASE_Grand')
        self.assertEqual(rows['LeafOwnCvrid']['queue'], 'static-resolved')
        self.assertEqual(rows['LeafOwnCvrid']['cvrid'], leaf_cvrid)
        self.assertEqual(rows['LeafOwnCvrid']['cvrid_source'], 'LeafOwnCvrid')

    def test_live_dressed_not_duplicated_and_index_gap_stays_visible(self):
        original, replacement, probe = guid(1), guid(2), guid(3)
        ordinary, unresolved, probe_cvrid = guid(100), guid(102), guid(103)
        self.add_root(root_node('Original', original, cvrid=ordinary))
        self.add_visual(visual_node(ordinary, ['Body']))
        self.add_workspace_root(root_node('Replacement', replacement, cvrid=unresolved))
        self.add_workspace_root(root_node('ProbeVariant', probe, cvrid=probe_cvrid))
        self.set_look(((f'Original_{original}', f'Replacement_{replacement}'),))
        self.set_db((f'Original_{original}', False))
        rows = self.audit().rows()
        self.assertEqual(len(rows), 2)  # one production row + one probe-only variant
        by_name = {row['root_name']: row for row in rows}
        live = by_name['Replacement']
        self.assertEqual(live['delivery'], 'dressed')
        self.assertEqual(live['evidence'], 'live-dressed')
        self.assertEqual(live['queue'], 'index-gap')  # Lua-derived "live" hides nothing
        self.assertEqual(live['review'], 'yes')
        self.assertEqual(by_name['ProbeVariant']['queue'], 'probe-only')
        self.assertEqual(by_name['ProbeVariant']['review'], 'no')
        # Donor-level evidence can explain the gap, still without proving the root.
        self.set_evidence(f'cvrid {unresolved} live-clothed fixture donor-proven-elsewhere\n')
        rows = {row['root_name']: row for row in self.audit().rows()}
        self.assertEqual(rows['Replacement']['queue'], 'index-gap-explained')
        self.assertEqual(rows['Replacement']['review'], 'no')
        self.assertEqual(rows['ProbeVariant']['queue'], 'probe-only')

    def test_symlinked_workspace_root_templates_are_found(self):
        real = self.base / 'real-root-templates'
        self.write(real / 'ChaosTeams.lsx', '<save>\n</save>\n')
        self.write(real / 'ChaosDressed.lsx', '<save>\n</save>\n')
        shutil.rmtree(self.root_templates)
        self.root_templates.symlink_to(real, target_is_directory=True)
        root, team, cvrid = guid(1), guid(2), guid(100)
        self.add_root(root_node('Root', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']))
        self.append(real / 'ChaosTeams.lsx', root_node('Team', team, cvrid=cvrid))
        self.set_db((f'Root_{root}', False))
        rows = self.audit().rows()
        self.assertIn('CHAOST', {row['source'] for row in rows})
        self.assertEqual(len(rows), 2)

    def test_guid_case_is_normalized(self):
        parent, child, cvrid = guid(2), guid(1), guid(100)
        self.add_root(root_node('BASE_Parent', parent.upper(), cvrid=cvrid.upper()))
        self.add_root(root_node('Child', child.upper(), parent=parent.upper()))
        self.add_visual(visual_node(cvrid.upper(), ['Body']))
        self.set_db((f'Child_{child}', False))  # Lua ids are lowercase
        row = self.audit().rows()[0]
        self.assertEqual(row['queue'], 'static-resolved')
        self.assertEqual(row['root_guid'], child)
        self.assertEqual(row['cvrid'], cvrid)
        self.assertEqual(row['cvrid_source'], 'BASE_Parent')

    def test_unused_evidence_is_reported(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('Root', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']))
        self.set_db((f'Root_{root}', False))
        self.set_evidence(f'root {guid(9)} accepted fixture typo-or-stale\n')
        audit = self.audit()
        rows = audit.rows()
        result = V.write_reports(audit, rows, self.out)
        self.assertTrue(any('matched no audited row' in warning
                            for warning in result['warnings']))
        self.assertIn('Input warnings', result['summary'])
        self.set_evidence(f'root {root} live-verified fixture exact-root-observation\n')
        audit = self.audit()
        result = V.write_reports(audit, audit.rows(), self.out)
        self.assertEqual(result['warnings'], [])

    def test_structural_hard_errors_win_over_accepted_evidence(self):
        missing, empty, ghost, cycle_a, cycle_b = guid(1), guid(2), guid(3), guid(4), guid(5)
        self.add_root(root_node('MissingParent', missing, parent=guid(99)))
        self.add_root(root_node('EmptyVisual', empty, visual=''))
        self.add_root(root_node('CycleA', cycle_a, parent=cycle_b, cvrid=guid(100)))
        self.add_root(root_node('CycleB', cycle_b, parent=cycle_a, cvrid=guid(100)))
        self.add_visual(visual_node(guid(100), ['Body']))
        # ghost has a CreatureDB entry but no root LSX anywhere: root-not-in-index.
        self.set_db((f'MissingParent_{missing}', False), (f'EmptyVisual_{empty}', False),
                    (f'Ghost_{ghost}', False), (f'CycleA_{cycle_a}', False),
                    (f'CycleB_{cycle_b}', False))
        self.set_evidence(f'root {missing} accepted fixture acceptance-must-not-hide-structure\n')
        audit = self.audit()
        rows = audit.rows()
        self.assertEqual(len(rows), 5)
        self.assertEqual([row['queue'] for row in rows], ['hard-error'] * 5)
        by_name = {row['root_name']: row for row in rows}
        self.assertEqual(by_name['MissingParent']['status'], 'missing-parent')
        self.assertEqual(by_name['MissingParent']['root_evidence'], 'accepted')
        self.assertEqual(by_name['EmptyVisual']['class'], 'empty-visual-no-cvrid')
        self.assertEqual(by_name[ghost]['status'], 'root-not-in-index')
        self.assertEqual(by_name['CycleA']['status'], 'parent-cycle')
        self.assertEqual(by_name['CycleB']['status'], 'parent-cycle')
        result = V.write_reports(audit, rows, self.out)
        self.assertEqual(result['structural'], 5)
        self.assertEqual(result['strict_failures'], 5)

    def test_chaost_workspace_coverage_and_idempotent_load(self):
        root, team, cvrid = guid(1), guid(2), guid(100)
        self.add_root(root_node('Root', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']))
        self.add_workspace_root(root_node('Team', team, cvrid=cvrid), 'ChaosTeams.lsx')
        self.set_db((f'Root_{root}', False))
        audit = self.audit()
        occurrences = {guid: len(items) for guid, items in audit.roots.items()}
        input_paths = list(audit.input_paths)
        first_rows = audit.rows()
        self.assertEqual(audit.load(), audit)
        self.assertEqual({guid: len(items) for guid, items in audit.roots.items()}, occurrences)
        self.assertEqual(audit.input_paths, input_paths)
        self.assertEqual(len(audit.input_paths), len(set(audit.input_paths)))
        second_rows = audit.rows()
        self.assertEqual(first_rows, second_rows)
        sources = Counter(row['source'] for row in second_rows)
        self.assertEqual(sources['CHAOST'], 1)
        self.assertEqual(sources['CreatureDB:Humanoid'], 1)
        team_row = next(row for row in second_rows if row['source'] == 'CHAOST')
        self.assertEqual(team_row['root_guid'], team)
        self.assertEqual(team_row['queue'], 'static-resolved')

    def test_root_layer_conflict_is_flagged_and_precedence_is_visible(self):
        root, shared_cvrid, dev_cvrid = guid(1), guid(100), guid(101)
        self.add_root(root_node('Conflict', root, cvrid=shared_cvrid), 'Shared.lsx')
        self.add_root(root_node('Conflict', root, cvrid=dev_cvrid), 'SharedDev.lsx')
        self.add_visual(visual_node(shared_cvrid, ['Body']))
        self.add_visual(visual_node(dev_cvrid, ['Body', 'Footwear']), 'Visuals-SharedDev.lsx')
        self.set_db((f'Conflict_{root}', False))
        audit = self.audit()
        row = audit.rows()[0]
        self.assertEqual(row['queue'], 'layer-conflict')
        self.assertIn('layer-conflict', row['class'])
        self.assertEqual(row['cvrid'], dev_cvrid)
        self.assertEqual(row['slots'], 'Body;Footwear')
        self.assertEqual(V.write_reports(audit, [row], self.out)['structural'], 1)

    def test_visual_layer_conflict_is_flagged(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('VisualConflict', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']), 'Visuals-Shared.lsx')
        self.add_visual(visual_node(cvrid, ['Body', 'Footwear']), 'Visuals-SharedDev.lsx')
        self.set_db((f'VisualConflict_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['queue'], 'layer-conflict')
        self.assertIn('visual-layer-conflict', row['class'])

    def test_material_preset_resources_are_not_character_visuals(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('MaterialOnly', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']), region='MaterialPresetBank')
        self.set_db((f'MaterialOnly_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['class'], 'unresolved-offline-cvrid')
        self.assertEqual(row['queue'], 'index-gap')
        self.assertEqual(row['slots'], '')

    def test_equipment_race_stays_in_composition_review_with_bank_entry(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('GenericBody', root, cvrid=cvrid))
        self.add_equipment(equipment_node('Human Female', cvrid))
        self.add_visual(visual_node(cvrid, ['Head'], show='False'))
        self.set_db((f'GenericBody_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['class'], 'equipment-race-visual')
        self.assertEqual(row['queue'], 'composition-review')
        self.assertEqual(row['equipment_race'], 'Human Female')
        self.assertEqual(row['slots'], 'Head')
        self.assertEqual(row['visual_file'], 'Visuals-Shared.lsx')

    def test_visual_conflict_signature_covers_more_than_slots(self):
        root, cvrid, first, second = guid(1), guid(100), guid(101), guid(102)
        self.add_root(root_node('VisualConflict', root, cvrid=cvrid))
        extra_first = f'<attribute id="BaseVisual" type="FixedString" value="{first}" />'
        extra_second = f'<attribute id="BaseVisual" type="FixedString" value="{second}" />'
        self.add_visual(visual_node(cvrid, ['Body'], extra_attrs=extra_first),
                        'Visuals-Shared.lsx')
        self.add_visual(visual_node(cvrid, ['Body'], extra_attrs=extra_second),
                        'Visuals-SharedDev.lsx')
        self.set_db((f'VisualConflict_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['queue'], 'layer-conflict')
        self.assertIn('visual-layer-conflict', row['class'])

    def test_visual_signature_ignores_name_and_version_metadata(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('MetadataOnly', root, cvrid=cvrid))
        first = ('<attribute id="Name" type="LSString" value="First" />'
                 '<attribute id="_OriginalFileVersion_" type="int64" value="1" />')
        second = ('<attribute id="Name" type="LSString" value="Second" />'
                  '<attribute id="_OriginalFileVersion_" type="int64" value="2" />')
        self.add_visual(visual_node(cvrid, ['Body'], extra_attrs=first),
                        'Visuals-Shared.lsx')
        self.add_visual(visual_node(cvrid, ['Body'], extra_attrs=second),
                        'Visuals-SharedDev.lsx')
        self.set_db((f'MetadataOnly_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['queue'], 'static-resolved')
        self.assertNotIn('visual-layer-conflict', row['class'])

    def test_visual_signature_ignores_guid_case(self):
        root, cvrid, base = guid(1), guid(100), guid(101)
        self.add_root(root_node('CaseInsensitive', root, cvrid=cvrid))
        first = f'<attribute id="BaseVisual" type="FixedString" value="{base.upper()}" />'
        second = f'<attribute id="BaseVisual" type="FixedString" value="{base}" />'
        self.add_visual(visual_node(cvrid.upper(), ['Body'], extra_attrs=first),
                        'Visuals-Shared.lsx')
        self.add_visual(visual_node(cvrid, ['Body'], extra_attrs=second),
                        'Visuals-SharedDev.lsx')
        self.set_db((f'CaseInsensitive_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['queue'], 'static-resolved')
        self.assertNotIn('visual-layer-conflict', row['class'])

    def test_live_dressed_equipment_race_stays_in_composition_review(self):
        original, replacement, cvrid = guid(1), guid(2), guid(100)
        self.add_root(root_node('Original', original, cvrid=guid(101)))
        self.add_visual(visual_node(guid(101), ['Body']))
        self.add_workspace_root(root_node('Replacement', replacement, cvrid=cvrid))
        self.add_equipment(equipment_node('Human Female', cvrid))
        self.add_visual(visual_node(cvrid, ['Head'], show='False'))
        self.set_look(((f'Original_{original}', f'Replacement_{replacement}'),))
        self.set_db((f'Original_{original}', False))
        rows = self.audit().rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['evidence'], 'live-dressed')
        self.assertEqual(row['class'], 'equipment-race-visual')
        self.assertEqual(row['queue'], 'composition-review')

    def test_resource_outside_divine_bank_shape_is_ignored(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('WrongShape', root, cvrid=cvrid))
        path = self.root_dir / 'Visuals-Shared.lsx'
        self.append(path, f'<region id="CharacterVisualBank">{visual_node(cvrid, ["Body"])}</region>')
        self.set_db((f'WrongShape_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['class'], 'unresolved-offline-cvrid')
        self.assertEqual(row['queue'], 'index-gap')

    def test_unranked_visual_layer_warns(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('CustomLayer', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']), 'Visuals-Custom.lsx')
        self.set_db((f'CustomLayer_{root}', False))
        audit = self.audit()
        result = V.write_reports(audit, audit.rows(), self.out)
        self.assertTrue(any('Unranked visual layer' in warning
                            for warning in result['warnings']))

    def test_gustavx_visual_precedence_follows_honour(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('LayeredVisual', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']), 'Visuals-Honour.lsx')
        self.add_visual(visual_node(cvrid, ['Body', 'Footwear']), 'Visuals-GustavX.lsx')
        self.set_db((f'LayeredVisual_{root}', False))
        row = self.audit().rows()[0]
        self.assertEqual(row['queue'], 'layer-conflict')
        self.assertEqual(row['slots'], 'Body;Footwear')
        self.assertEqual(row['visual_file'], 'Visuals-GustavX.lsx')

    def test_evidence_validation_errors(self):
        root = guid(1)
        cases = {
            'duplicate': (f'root {root} accepted fixture one\nroot {root} accepted fixture two\n', 'duplicate'),
            'status': (f'root {root} not-a-status fixture note\n', 'unknown status'),
            'uuid': ('root not-a-uuid accepted fixture note\n', 'invalid UUID'),
            'kind': (f'template {root} accepted fixture note\n', 'kind must be root or cvrid'),
            'shape': ('root only-a-guid\n', 'expected'),
        }
        for name, (text, message) in cases.items():
            with self.subTest(name=name):
                path = self.base / 'config' / f'{name}.txt'
                self.write(path, text)
                with self.assertRaisesRegex(V.AuditError, message):
                    V.EvidenceBook.load(path)

    def test_output_safety_and_source_preservation(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('Root', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']))
        self.set_db((f'Root_{root}', False))
        audit = self.audit()
        rows = audit.rows()
        before = {path: V.sha256(path) for path in audit.input_paths}
        with self.assertRaisesRegex(V.AuditError, 'refusing to write reports'):
            V.write_reports(audit, rows, self.workspace / 'report')
        result = V.write_reports(audit, rows, self.out)
        self.assertEqual(result['structural'], 0)
        self.assertTrue((self.out / 'audit.csv').is_file())
        self.assertTrue((self.out / 'review.csv').is_file())
        self.assertTrue((self.out / 'summary.md').is_file())
        self.assertTrue((self.out / 'input-sha256.txt').is_file())
        after = {path: V.sha256(path) for path in audit.input_paths}
        self.assertEqual(before, after)
        with (self.out / 'review.csv').open(newline='') as handle:
            self.assertTrue(all(row['review'] == 'yes' for row in csv.DictReader(handle)))

    def test_reports_are_deterministic_across_output_directories(self):
        root, cvrid = guid(1), guid(100)
        self.add_root(root_node('Root', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']))
        self.set_db((f'Root_{root}', False))
        audit = self.audit()
        rows = audit.rows()
        first, second = self.base / 'report-one', self.base / 'report-two'
        V.write_reports(audit, rows, first)
        fresh = self.audit()  # independent load, not a reused object
        V.write_reports(fresh, fresh.rows(), second)
        for name in ('audit.csv', 'review.csv', 'summary.md', 'input-sha256.txt'):
            with self.subTest(name=name):
                self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())

    def test_exit_gates(self):
        root, cvrid = guid(1), guid(101)
        self.add_root(root_node('Composition', root, cvrid=cvrid))
        self.add_equipment(equipment_node('Human Female', cvrid))
        self.set_db((f'Composition_{root}', False))
        self.assertEqual(self.main('--check'), 0)
        self.assertEqual(self.main('--strict'), 1)
        missing = guid(2)
        self.add_root(root_node('Missing', missing, parent=guid(99)))
        self.set_db((f'Composition_{root}', False), (f'Missing_{missing}', False))
        self.assertEqual(self.main('--check'), 1)
        self.assertEqual(self.main('--strict'), 1)

    def test_input_error_does_not_create_report_directory(self):
        self.set_evidence('root not-a-uuid accepted fixture note\n')
        self.assertEqual(self.main(), 2)
        self.assertFalse(self.out.exists())

    def test_hash_failure_after_load_does_not_create_report_directory(self):
        root, cvrid = guid(1), guid(100)
        root_path = self.root_dir / 'Shared.lsx'
        self.add_root(root_node('Root', root, cvrid=cvrid))
        self.add_visual(visual_node(cvrid, ['Body']))
        self.set_db((f'Root_{root}', False))
        audit = self.audit()
        rows = audit.rows()
        root_path.unlink()  # input disappears between load() and report hashing
        with self.assertRaises(OSError):
            V.write_reports(audit, rows, self.out)
        self.assertFalse(self.out.exists())


    @unittest.skipUnless(os.environ.get('BG3_VISUAL_AUDIT_REAL'),
                         'set BG3_VISUAL_AUDIT_REAL=1 to audit the real default inputs')
    def test_real_default_inputs_smoke(self):
        args = V.build_parser().parse_args([])
        audit = V.VisualAudit(args.root_dir, args.shared_dir,
                              args.workspace, args.evidence).load()
        rows = audit.rows()
        self.assertGreater(len(rows), 2000)
        self.assertEqual(audit.unused_evidence, [])
        result = V.write_reports(audit, rows, self.out)
        self.assertEqual(result['structural'], 0)
        self.assertEqual(result['strict_failures'], result['review_rows'])


if __name__ == '__main__':
    unittest.main()
