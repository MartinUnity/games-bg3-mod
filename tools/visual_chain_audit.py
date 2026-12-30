#!/usr/bin/env python3
"""Read-only visual/parent-chain audit for every production spawn template.

The tool NEVER edits root templates, Lua, stats, paks, saves, or game state. It writes
only CSV/Markdown/hash reports under --out-dir, and refuses to place that directory
inside the extracted inputs, mods/, or tools/.

Default inputs are the expanded local CharacterVisualBank index built by
tools/expand_visual_index.py from the approved current-vanilla extracts. Override
--root-dir/--shared-dir for another approved index (including the legacy partial
obs029/031 inputs). Run from any directory; defaults are anchored at the repository root.

Evidence has two deliberately different scopes:
  root  <root-mapkey>  -> observation of THAT runtime root/template
  cvrid <visual-id>    -> evidence about a donor visual resource, NOT every user root

A live-clothed CVRID can explain an offline index gap, but it cannot promote a probe
variant or prove composition on another race/gender/root. Root evidence is required
for that. See docs/visual-chain-audit.md and tools/visual_evidence.txt.

Exit gates (reports are still written):
  default          input/evidence errors only (exit 2)
  --check          exit 1 on hard-error or layer-conflict rows
  --strict         exit 1 on every review queue (expected until curation is complete)
"""
import argparse
import csv
import hashlib
import os
import re
import sys
import uuid
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SERVER_REL = Path('Mods/ChaosReinforcements/ScriptExtender/Lua/Server')
ROOTS_REL = Path('Public/ChaosReinforcements/RootTemplates')
UUID_RE = re.compile(r'([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$')
ZERO = '00000000-0000-0000-0000-000000000000'
PRECEDENCE = ['Shared.lsx', 'SharedDev.lsx', 'Gustav.lsx', 'GustavDev.lsx',
              'Honour.lsx', 'GustavX.lsx', 'ChaosTeams.lsx', 'ChaosDressed.lsx',
              'Visuals-Engine.lsx', 'Visuals-Shared.lsx', 'Visuals-SharedDev.lsx',
              'Visuals-Gustav.lsx', 'Visuals-GustavDev.lsx', 'Visuals-Honour.lsx',
              'Visuals-GustavX.lsx']
RANK = {name: i for i, name in enumerate(PRECEDENCE)}
FIELDS = ['Name', 'ParentTemplateId', 'CharacterVisualResourceID', 'VisualTemplate',
          'Equipment', 'Stats', 'LevelOverride', 'EquipmentRace', 'Race', 'Type',
          'Icon', 'GeneratePortrait', 'DisplayName']
STATUSES = {'live-clothed', 'live-naked', 'live-partial', 'live-verified',
            'accepted', 'needs-probe', 'probe-only'}
REVIEW_QUEUES = {'hard-error', 'layer-conflict', 'confirmed-visual', 'needs-probe',
                 'index-gap', 'composition-review'}
QUEUE_HELP = {
    'hard-error': 'Missing root/parent, cycle, or empty/no visual reference; structural review.',
    'layer-conflict': 'Duplicate layer/visual definitions differ; effective result needs precedence review.',
    'confirmed-visual': 'Root-specific live naked/partial observation; cause is not inferred.',
    'needs-probe': 'Curated evidence explicitly requests a probe.',
    'index-gap': 'CVRID absent from available offline indexes and without explaining evidence.',
    'composition-review': 'Equipment-race mapping (with or without a bank entry) or VisualTemplate-only reference; appearance unproven.',
    'index-gap-explained': 'Offline gap has donor-level evidence; root composition is still not inferred.',
    'live-dressed': 'Derived live CHAOS_DRESSED replacement; root evidence overrides; unresolved CVRIDs still surface as index-gap.',
    'live-clothed': 'Root-specific live-clothed observation.',
    'live-verified': 'Root-specific general live verification.',
    'accepted': 'Owner accepted this exact root state; structural errors still win.',
    'probe-only': 'Intentional probe-only row; donor evidence does not promote it.',
    'static-resolved': 'Static reference resolved; this is not proof of rendered clothing.',
}
CSV_FIELDS = [
    'review', 'queue', 'class', 'evidence', 'root_evidence', 'root_evidence_source',
    'root_evidence_note', 'cvrid_evidence', 'cvrid_evidence_source', 'cvrid_evidence_note',
    'source', 'delivery', 'player_race', 'pool_id', 'root_guid', 'root_name',
    'original_root_guid', 'original_class', 'cvrid', 'cvrid_source', 'visual_file',
    'equipment_race', 'slots', 'show_equipment_visuals', 'visual_template', 'equipment',
    'stats', 'level_override', 'parent_chain', 'layer_conflicts', 'status',
]


class AuditError(Exception):
    """Input, evidence, or output-safety error."""


def attributes(node):
    return {a.attrib.get('id'): (a.attrib.get('value') if a.attrib.get('value') is not None
                                else a.attrib.get('handle'))
            for a in node.findall('attribute')}


def visual_signature(node):
    """Canonical visual XML, ignoring only resource Name/version metadata."""
    def canonical(element, root=False):
        attrs = tuple(sorted(
            (key, value.strip().lower()
             if key == 'value' and UUID_RE.fullmatch(value.strip()) else value)
            for key, value in element.attrib.items()
            if not (root and key == 'id' and value in ('Name', '_OriginalFileVersion_'))))
        children = []
        for child in element:
            # LSX metadata are child <attribute>/<node> elements, not XML attrs on
            # the Resource node itself. Name and format version do not alter art.
            if (root and child.tag in ('attribute', 'node')
                    and child.attrib.get('id') in ('Name', '_OriginalFileVersion_')):
                continue
            children.append(canonical(child))
        return (element.tag, attrs, (element.text or '').strip(), tuple(children))
    return canonical(node, root=True)


def guid_from_id(value):
    match = UUID_RE.search(value.strip())
    return match.group(1).lower() if match else None


def norm_guid(value):
    """Lowercase GUID-shaped values so LSX/Lua/evidence case cannot break walking."""
    value = value.strip()
    match = UUID_RE.search(value)
    return match.group(1).lower() if match else value


def ordered(occurrences):
    return sorted(occurrences, key=lambda item: (RANK.get(item[0].name, -1), item[0].name))


def is_within(path, directory):
    try:
        path.relative_to(directory)
        return True
    except ValueError:
        return False


def display_path(path):
    try:
        return str(path.relative_to(REPO))
    except ValueError:
        return str(path)


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


class EvidenceBook:
    def __init__(self, records=None):
        self.records = records or {}

    @classmethod
    def load(cls, path):
        records = {}
        if path is None:
            return cls(records)
        if not path.is_file():
            raise AuditError(f'evidence file not found: {path}')
        for lineno, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split(None, 4)
            if len(parts) != 5:
                raise AuditError(f'{path}:{lineno}: expected: root|cvrid UUID STATUS SOURCE NOTE')
            kind, raw_guid, status, source, note = parts
            if kind not in ('root', 'cvrid'):
                raise AuditError(f'{path}:{lineno}: evidence kind must be root or cvrid')
            try:
                guid = str(uuid.UUID(raw_guid))
            except ValueError as exc:
                raise AuditError(f'{path}:{lineno}: invalid UUID {raw_guid!r}') from exc
            if status not in STATUSES:
                raise AuditError(f'{path}:{lineno}: unknown status {status!r}; expected {sorted(STATUSES)}')
            key = (kind, guid)
            if key in records:
                raise AuditError(f'{path}:{lineno}: duplicate {kind} evidence for {guid}')
            records[key] = {'status': status, 'source': source, 'note': note, 'line': lineno}
        return cls(records)

    def get(self, kind, guid):
        return self.records.get((kind, guid)) if guid else None

    def counts(self):
        return Counter(kind for kind, _ in self.records)


class VisualAudit:
    def __init__(self, root_dir, shared_dir, workspace, evidence_path=None):
        self.root_dir = Path(root_dir).resolve()
        self.shared_dir = Path(shared_dir).resolve()
        self.workspace = Path(workspace).resolve()
        self.evidence_path = Path(evidence_path).resolve() if evidence_path else None
        self.roots = {}
        self.file_roots = {}
        self.visuals = {}
        self.equipment_races = {}
        self.cache = {}
        self.entries = []
        self.dressed = {}
        self.evidence = EvidenceBook()
        self.root_paths = []
        self.visual_paths = []
        self.equipment_paths = []
        self.workspace_paths = []
        self.input_paths = []
        self.unused_evidence = []
        self.workspace_root_paths = {}
        self.loaded = False

    def _parse(self, path):
        try:
            return ET.parse(path)
        except (OSError, ET.ParseError) as exc:
            raise AuditError(f'cannot parse {path}: {exc}') from exc

    def _load_root_file(self, path):
        tree = self._parse(path)
        for node in tree.getroot().iter('node'):
            if node.attrib.get('id') != 'GameObjects':
                continue
            attrs = dict(attributes(node))
            for field in ('MapKey', 'ParentTemplateId', 'CharacterVisualResourceID'):
                if attrs.get(field):
                    attrs[field] = norm_guid(attrs[field])
            guid = attrs.get('MapKey')
            if not guid:
                continue
            item = (path, attrs)  # keyed by full path: same-named files never merge
            self.roots.setdefault(guid, []).append(item)
            self.file_roots.setdefault(path, []).append(item)

    def _load_visual_file(self, path):
        tree = self._parse(path)
        for region in tree.getroot().iter('region'):
            if region.attrib.get('id') != 'CharacterVisualBank':
                continue  # MaterialPresetBank IDs are not character body resources
            # Pin the actual Divine shape: region -> CharacterVisualBank node ->
            # children -> Resource. Do not index arbitrary descendant Resources.
            for bank in region.findall('node'):
                if bank.attrib.get('id') != 'CharacterVisualBank':
                    continue
                for container in bank.findall('children'):
                    for node in container.findall('node'):
                        if node.attrib.get('id') != 'Resource':
                            continue
                        attrs = attributes(node)
                        guid = attrs.get('ID')
                        if not guid:
                            continue
                        guid = norm_guid(guid)
                        slots = []
                        for slot_node in node.findall('./children/node'):
                            if slot_node.attrib.get('id') == 'Slots':
                                slot = next((a for a in slot_node.findall('attribute')
                                             if a.attrib.get('id') == 'Slot'), None)
                                slots.append((slot.attrib.get('value') or '?')
                                             if slot is not None else '?')
                        signature = visual_signature(node)
                        self.visuals.setdefault(guid, []).append(
                            (path, attrs, slots, signature))

    def _load_equipment_file(self, path):
        tree = self._parse(path)
        for node in tree.getroot().iter('node'):
            if node.attrib.get('id') != 'EquipmentRace':
                continue
            attrs = attributes(node)
            guid = attrs.get('CharacterVisual')
            if guid:
                self.equipment_races.setdefault(norm_guid(guid), set()).add(attrs.get('Name') or '?')

    def _load_entries(self):
        server = self.workspace / SERVER_REL
        root_templates = self.workspace / ROOTS_REL
        required = [server / 'CreatureDB.lua', server / 'LookTemplates.lua',
                    root_templates / 'ChaosTeams.lsx', root_templates / 'ChaosDressed.lsx']
        for path in required:
            if not path.is_file():
                raise AuditError(f'workspace input not found: {path}')
        self.workspace_paths = required

        look_text = (server / 'LookTemplates.lua').read_text(encoding='utf-8')
        dressed_text = look_text.split('CHAOS_LOOK = {', 1)[0]
        for line in dressed_text.splitlines():
            if line.lstrip().startswith('--'):
                continue  # commented-out mappings are not live
            match = re.match(r'\s*\["([^"]+)"\]\s*=\s*"([^"]+)"', line)
            if not match:
                continue
            original, replacement = guid_from_id(match.group(1)), guid_from_id(match.group(2))
            if original and replacement:
                self.dressed[original] = replacement

        entries = []
        section = None
        for line in (server / 'CreatureDB.lua').read_text(encoding='utf-8').splitlines():
            if line.lstrip().startswith('--'):
                continue  # commented-out entries are not audited
            sec = re.match(r'^  ([A-Za-z]+) = \{', line)
            if sec:
                section = sec.group(1)
            match = re.search(r'\{ id = "([^"]+)"', line)
            if not match:
                continue
            pool_id = match.group(1)
            original = guid_from_id(pool_id)
            if not original:
                raise AuditError(f'cannot extract root MapKey from CreatureDB id: {pool_id!r}')
            replacement = self.dressed.get(original)
            entries.append({
                'source': 'CreatureDB:' + str(section), 'pool_id': pool_id,
                'root_guid': replacement or original, 'original_guid': original,
                'delivery': 'dressed' if replacement else 'direct',
                'derived': 'live-dressed' if replacement else 'static-only',
                'player_race': 'true' if 'pr = true' in line else 'false',
            })

        teams_path = self.workspace_root_paths.get('ChaosTeams.lsx') or root_templates / 'ChaosTeams.lsx'
        dressed_path = (self.workspace_root_paths.get('ChaosDressed.lsx')
                        or root_templates / 'ChaosDressed.lsx')
        for _, attrs in self.file_roots.get(teams_path, []):
            if attrs.get('Type') != 'character':
                continue
            guid = attrs['MapKey']
            entries.append({'source': 'CHAOST', 'pool_id': attrs.get('Name') or guid,
                            'root_guid': guid, 'original_guid': guid, 'delivery': 'direct',
                            'derived': 'static-only', 'player_race': ''})

        live_replacements = set(self.dressed.values())
        covered = {entry['root_guid'] for entry in entries}
        for _, attrs in self.file_roots.get(dressed_path, []):
            if attrs.get('Type') != 'character':
                continue
            guid = attrs['MapKey']
            live = guid in live_replacements
            if live and guid in covered:
                continue  # already audited via its CreatureDB/CHAOST entry: no duplicate rows
            entries.append({
                'source': 'DressedVariant:' + ('live' if live else 'probe'),
                'pool_id': attrs.get('Name') or guid, 'root_guid': guid, 'original_guid': guid,
                'delivery': 'dressed-live' if live else 'probe-only',
                'derived': 'live-dressed' if live else 'probe-only', 'player_race': '',
            })
        return entries

    def load(self):
        if self.loaded:
            return self
        if not self.root_dir.is_dir():
            raise AuditError(f'root LSX directory not found: {self.root_dir}')
        # Resolve every input path so symlinked files/dirs cannot be double-loaded or
        # keyed differently between load() and the entry loops.
        self.root_paths = sorted(path.resolve() for path in self.root_dir.glob('*.lsx')
                                 if not path.name.startswith('Visuals-'))
        if not self.root_paths:
            raise AuditError(f'no root LSX files in {self.root_dir}')
        loaded_root_paths = set()
        for path in self.root_paths:
            self._load_root_file(path)
            loaded_root_paths.add(path)
        for name in ('ChaosTeams.lsx', 'ChaosDressed.lsx'):
            path = (self.workspace / ROOTS_REL / name).resolve()
            self.workspace_root_paths[name] = path
            if path.is_file() and path not in loaded_root_paths:
                self._load_root_file(path)
                loaded_root_paths.add(path)

        self.visual_paths = sorted(path.resolve() for path in self.root_dir.glob('Visuals-*.lsx'))
        for path in self.visual_paths:
            self._load_visual_file(path)
        self.equipment_paths = sorted(path.resolve() for path in
                                      self.shared_dir.glob('Mods/*/EquipmentSettings/EquipmentRaces.lsx'))
        for path in self.equipment_paths:
            self._load_equipment_file(path)

        self.evidence = EvidenceBook.load(self.evidence_path)
        self.entries = self._load_entries()
        self.input_paths = list(dict.fromkeys(
            self.root_paths + self.visual_paths + self.equipment_paths
            + self.workspace_paths + ([self.evidence_path] if self.evidence_path else [])))
        self.loaded = True
        return self

    def _choose_root(self, guid):
        occurrences = self.roots.get(guid) or []
        if not occurrences:
            return None, False, []
        chosen = ordered(occurrences)[-1]
        signatures = {tuple(attrs.get(field) for field in FIELDS) for _, attrs in occurrences}
        return chosen, len(signatures) > 1, [path.name for path, _ in occurrences]

    def _choose_visual(self, guid):
        occurrences = self.visuals.get(guid) or []
        if not occurrences:
            return None, False
        chosen = ordered(occurrences)[-1]
        signatures = {occurrence[3] for occurrence in occurrences}
        return chosen, len(signatures) > 1

    @staticmethod
    def _effective(chain, field):
        for path, attrs in chain:
            if field in attrs:
                return attrs[field], attrs.get('Name') or path.name
        return None, None

    def classify(self, guid):
        if guid in self.cache:
            return self.cache[guid]
        chain, conflicts, status = [], [], None
        seen = set()
        current = guid
        while current:
            if current in seen:
                status = 'parent-cycle'
                break
            seen.add(current)
            chosen, conflict, layers = self._choose_root(current)
            if chosen is None:
                status = 'root-not-in-index' if not chain else 'missing-parent'
                break
            if conflict:
                conflicts.append(current + ':' + '|'.join(sorted(layers)))
            chain.append(chosen)
            current = chosen[1].get('ParentTemplateId')

        if not chain:
            base = status or 'root-not-in-index'
            result = {'base_class': base, 'class': base, 'hard': True,
                      'layer_conflict': bool(conflicts), 'root_name': guid, 'cvrid': '',
                      'cvrid_source': '', 'visual_file': '', 'equipment_race': '', 'slots': '',
                      'show': '', 'visual_template': '', 'equipment': '', 'stats': '', 'level': '',
                      'chain_text': '', 'conflicts': conflicts, 'status': status,
                      'visual_conflict': False}
            self.cache[guid] = result
            return result

        # An explicit EMPTY VisualTemplate on the audited node ITSELF clears inherited
        # art; only that node's OWN CVRID prevents an invisible body (the proven
        # build_creature_db.py / GOTCHAS drop rule). INHERITED clears are deliberately
        # NOT treated the same way: vanilla female-Guild roots clear VisualTemplate at
        # BASE_*_Female_Guild yet still render body art from the deeper generic
        # BASE_*_Female CVRID (obs031: naked but VISIBLE, not invisible). Restricting
        # CVRID lookup at an inherited clear produced 5 false "invisible" hard-errors
        # on those vanilla roots, so chain-wide resolution stays for that case.
        # See docs/visual-chain-audit.md "Effective visual semantics".
        own = chain[0][1]
        if own.get('VisualTemplate') == '':
            cvrid = own.get('CharacterVisualResourceID')
            cvrid_source = own.get('Name') or chain[0][0].name
            visual_template = ''
        else:
            cvrid, cvrid_source = self._effective(chain, 'CharacterVisualResourceID')
            visual_template, _ = self._effective(chain, 'VisualTemplate')
        equipment, _ = self._effective(chain, 'Equipment')
        stats, _ = self._effective(chain, 'Stats')
        level, _ = self._effective(chain, 'LevelOverride')
        root_name = chain[0][1].get('Name') or guid
        chain_text = ' -> '.join(f"{attrs.get('Name') or '?'}[{attrs.get('MapKey') or '?'}]"
                                 for _, attrs in chain)
        visual_file = slots = show = ''
        equipment_race = ';'.join(sorted(self.equipment_races.get(cvrid, set()))) if cvrid else ''
        visual_conflict = False
        hard = bool(status)
        if cvrid and cvrid != ZERO:
            visual, visual_conflict = self._choose_visual(cvrid)
            if visual:
                # An EquipmentRaces mapping remains composition-relevant even when
                # the expanded index also finds a base-body bank entry (generic
                # Human/Dwarf bodies can expose only Head + ShowEquipmentVisuals=False).
                base = ('equipment-race-visual' if cvrid in self.equipment_races
                        else 'ordinary-visual')
                visual_path, attrs, slot_values, _ = visual
                visual_file = visual_path.name
                slots = ';'.join(slot_values)
                show = attrs.get('ShowEquipmentVisuals') or ''
            elif cvrid in self.equipment_races:
                base = 'equipment-race-visual'
            else:
                base = 'unresolved-offline-cvrid'
        else:
            cvrid = cvrid or ''
            if visual_template == '':
                base = 'empty-visual-no-cvrid'
                hard = True
            elif visual_template:
                base = 'visual-template-only'
            else:
                base = 'no-visual-reference'
                hard = True
        detailed = base
        if status:
            detailed += '+' + status
        if visual_conflict:
            detailed += '+visual-layer-conflict'
        if conflicts:
            detailed += '+layer-conflict'
        result = {'base_class': base, 'class': detailed, 'hard': hard,
                  'layer_conflict': bool(conflicts) or visual_conflict,
                  'root_name': root_name, 'cvrid': cvrid or '', 'cvrid_source': cvrid_source or '',
                  'visual_file': visual_file, 'equipment_race': equipment_race, 'slots': slots,
                  'show': show, 'visual_template': visual_template or '', 'equipment': equipment or '',
                  'stats': stats or '', 'level': level or '', 'chain_text': chain_text,
                  'conflicts': conflicts, 'status': status, 'visual_conflict': visual_conflict}
        self.cache[guid] = result
        return result

    @staticmethod
    def _queue(info, derived, root_evidence, cvrid_evidence):
        if info['hard']:
            return 'hard-error'
        if info['layer_conflict']:
            return 'layer-conflict'
        if root_evidence:
            return {
                'live-naked': 'confirmed-visual', 'live-partial': 'confirmed-visual',
                'needs-probe': 'needs-probe', 'live-clothed': 'live-clothed',
                'live-verified': 'live-verified', 'accepted': 'accepted',
                'probe-only': 'probe-only',
            }[root_evidence['status']]
        if derived == 'probe-only':
            return 'probe-only'  # intentional non-production probe variant
        if info['base_class'] == 'unresolved-offline-cvrid':
            # An offline gap on a PRODUCTION row must stay visible, including on
            # Lua-derived live-dressed rows: "live" comes from a table, not from
            # observation, so it cannot hide an unresolved CVRID.
            if cvrid_evidence:
                status = cvrid_evidence['status']
                if status in ('live-clothed', 'live-verified', 'accepted'):
                    return 'index-gap-explained'
                if status in ('needs-probe', 'probe-only'):
                    return 'needs-probe'
            return 'index-gap'
        if info['base_class'] in ('equipment-race-visual', 'visual-template-only'):
            return 'composition-review'
        if derived == 'live-dressed':
            return 'live-dressed'
        return 'static-resolved'

    def rows(self):
        rows = []
        used_evidence = set()
        for entry in self.entries:
            info = self.classify(entry['root_guid'])
            original = (self.classify(entry['original_guid'])
                        if entry['original_guid'] != entry['root_guid'] else None)
            root_evidence = self.evidence.get('root', entry['root_guid'])
            cvrid_evidence = self.evidence.get('cvrid', info['cvrid'])
            if root_evidence:
                used_evidence.add(('root', entry['root_guid']))
            if cvrid_evidence:
                used_evidence.add(('cvrid', info['cvrid']))
            queue = self._queue(info, entry['derived'], root_evidence, cvrid_evidence)
            rows.append({
                'review': 'yes' if queue in REVIEW_QUEUES else 'no', 'queue': queue,
                'class': info['class'], 'evidence': entry['derived'],
                'root_evidence': root_evidence['status'] if root_evidence else '',
                'root_evidence_source': root_evidence['source'] if root_evidence else '',
                'root_evidence_note': root_evidence['note'] if root_evidence else '',
                'cvrid_evidence': cvrid_evidence['status'] if cvrid_evidence else '',
                'cvrid_evidence_source': cvrid_evidence['source'] if cvrid_evidence else '',
                'cvrid_evidence_note': cvrid_evidence['note'] if cvrid_evidence else '',
                'source': entry['source'], 'delivery': entry['delivery'],
                'player_race': entry['player_race'], 'pool_id': entry['pool_id'],
                'root_guid': entry['root_guid'], 'root_name': info['root_name'],
                'original_root_guid': entry['original_guid'],
                'original_class': original['class'] if original else '',
                'cvrid': info['cvrid'], 'cvrid_source': info['cvrid_source'],
                'visual_file': info['visual_file'], 'equipment_race': info['equipment_race'],
                'slots': info['slots'], 'show_equipment_visuals': info['show'],
                'visual_template': info['visual_template'], 'equipment': info['equipment'],
                'stats': info['stats'], 'level_override': info['level'],
                'parent_chain': info['chain_text'],
                'layer_conflicts': ';'.join(info['conflicts']), 'status': info['status'] or '',
            })
        rows.sort(key=lambda row: (row['review'] != 'yes', row['queue'], row['source'],
                                   row['root_name'], row['root_guid']))
        self.unused_evidence = [
            (kind, guid, record['line'], record['status'])
            for (kind, guid), record in sorted(self.evidence.records.items())
            if (kind, guid) not in used_evidence
        ]
        return rows


def _write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def write_reports(audit, rows, out_dir):
    out_dir = Path(out_dir).resolve()
    protected = [audit.root_dir, audit.shared_dir, audit.workspace,
                 (REPO / 'mods').resolve(), (REPO / 'tools').resolve()]
    for directory in protected:
        if is_within(out_dir, directory):
            raise AuditError(f'refusing to write reports inside input/protected directory: {out_dir}')
    hash_lines = [f'{sha256(path)}  {display_path(path)}'
                  for path in sorted(audit.input_paths, key=display_path)]
    out_dir.mkdir(parents=True, exist_ok=True)

    _write_csv(out_dir / 'audit.csv', rows)
    review_rows = [row for row in rows if row['review'] == 'yes']
    _write_csv(out_dir / 'review.csv', review_rows)
    (out_dir / 'input-sha256.txt').write_text('\n'.join(hash_lines) + '\n', encoding='utf-8')

    queue_counts = Counter(row['queue'] for row in rows)
    class_counts = Counter(row['class'] for row in rows)
    source_counts = Counter(row['source'].split(':')[0] for row in rows)
    derived_counts = Counter(row['evidence'] for row in rows)
    structural = queue_counts['hard-error'] + queue_counts['layer-conflict']
    strict_failures = len(review_rows)
    warnings = []
    if not audit.visual_paths:
        warnings.append('No Visuals-*.lsx inputs: ordinary visual resources cannot be resolved.')
    if not audit.equipment_paths:
        warnings.append('No EquipmentRaces.lsx inputs: equipment-race visuals cannot be resolved.')
    unranked = [path.name for path in audit.visual_paths if path.name not in RANK]
    if unranked:
        warnings.append('Unranked visual layer file(s): ' + ', '.join(sorted(unranked))
                        + '; precedence is not established and needs review.')
    for kind, guid, line, status in audit.unused_evidence:
        warnings.append(f'Evidence line {line} ({kind} {guid}, {status}) matched no audited row; '
                        'typo or stale entry? Root evidence must key the EFFECTIVE (spawned) root.')

    lines = [
        '# Visual chain audit', '',
        '**Read-only with respect to all source/game inputs.** Reports only; no fixes applied.',
        'Static resolution is not proof of rendered clothing. Root evidence and CVRID donor evidence have different scopes.', '',
        '## Inputs', '',
        f'- Root LSX: `{display_path(audit.root_dir)}` ({len(audit.root_paths)} files)',
        f'- Visual LSX: {len(audit.visual_paths)} files; EquipmentRaces: {len(audit.equipment_paths)} files',
        f'- Workspace: `{display_path(audit.workspace)}`',
        f'- Evidence: `{display_path(audit.evidence_path) if audit.evidence_path else "(none)"}` '
        f'({dict(audit.evidence.counts())})',
        '- Input hashes: `input-sha256.txt`',
    ]
    if warnings:
        lines += ['', '## Input warnings', ''] + [f'- **{warning}**' for warning in warnings]
    lines += [
        '', '## Coverage', '',
        f'- Rows: **{len(rows)}** ({dict(source_counts)}); unique effective roots: **{len(set(row["root_guid"] for row in rows))}**.',
        f'- Live dress mappings: **{len(audit.dressed)}**; derived evidence: **{dict(derived_counts)}**.',
        f'- Full report: `audit.csv`; review-only: `review.csv` (**{strict_failures}** rows, '
        f'**{len(set(row["root_guid"] for row in review_rows))}** unique roots).', '',
        '## Queues', '', '| Queue | Rows | Meaning |', '|---|---:|---|',
    ]
    for queue, count in sorted(queue_counts.items()):
        lines.append(f'| `{queue}` | {count} | {QUEUE_HELP[queue]} |')
    lines += ['', '## Classes', '', '| Class | Rows |', '|---|---:|']
    for cls, count in sorted(class_counts.items()):
        lines.append(f'| `{cls}` | {count} |')
    lines += [
        '', '## Gates', '',
        f'- `--check`: structural failures (**hard-error + layer-conflict**) = **{structural}** -> '
        f'{"PASS" if structural == 0 else "FAIL"}.',
        f'- `--strict`: all review rows = **{strict_failures}** -> '
        f'{"PASS" if strict_failures == 0 else "FAIL (expected until curation is complete)"}.', '',
        '## Limits', '',
        '- `unresolved-offline-cvrid` means absent from the supplied indexes, not confirmed broken. Expand/verify current CharacterVisuals coverage before treating it as a defect.',
        '- Equipment-race mappings and VisualTemplate-only references are valid shapes; they enter composition review even when a bank entry exists, not automatic repair.',
        '- Root evidence applies only to that root. CVRID evidence can explain an index gap but cannot promote a probe or prove another race/gender/root.',
        '- Layer choice follows build_creature_db.py base→override order with workspace last; differing duplicates are flagged. Live runtime readback remains authoritative.',
        '- No parent/CVRID change is generated. Any probe/build/install/disposable-save test is a separate owner-approved action.', '',
    ]
    summary = '\n'.join(lines)
    (out_dir / 'summary.md').write_text(summary, encoding='utf-8')
    return {'summary': summary, 'queue_counts': queue_counts, 'structural': structural,
            'strict_failures': strict_failures, 'review_rows': len(review_rows),
            'warnings': warnings}


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root-dir', type=Path,
                        default=Path(os.environ.get('BG3_VISUAL_ROOTS',
                                                    REPO / 'build/visual-index-expansion/current')),
                        help='directory containing root *.lsx and Visuals-*.lsx')
    parser.add_argument('--shared-dir', type=Path,
                        default=Path(os.environ.get('BG3_VISUAL_SHARED',
                                                    REPO / 'build/obs029-donor-review/current-shared')),
                        help='extract containing Mods/*/EquipmentSettings/EquipmentRaces.lsx')
    parser.add_argument('--workspace', type=Path, default=REPO / 'mods/chaos-reinforcements')
    parser.add_argument('--evidence', type=Path, default=REPO / 'tools/visual_evidence.txt')
    parser.add_argument('--out-dir', type=Path, default=REPO / 'build/visual-chain-audit')
    parser.add_argument('--check', action='store_true', help='exit 1 on hard-error/layer-conflict rows')
    parser.add_argument('--strict', action='store_true', help='exit 1 on every review queue')
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        audit = VisualAudit(args.root_dir, args.shared_dir, args.workspace, args.evidence).load()
        rows = audit.rows()
        result = write_reports(audit, rows, args.out_dir)
    except (AuditError, OSError) as exc:
        print(f'visual_chain_audit: ERROR: {exc}', file=sys.stderr)
        return 2
    counts = result['queue_counts']
    for warning in result['warnings']:
        print(f'visual_chain_audit: WARNING: {warning}', file=sys.stderr)
    print(f"visual_chain_audit: {len(rows)} rows; review={result['review_rows']}; "
          f"structural={result['structural']}; report={(args.out_dir / 'summary.md').resolve()}")
    print('queues:', dict(sorted(counts.items())))
    if args.strict and result['strict_failures']:
        print(f"visual_chain_audit: STRICT FAIL: {result['strict_failures']} review row(s)", file=sys.stderr)
        return 1
    if args.check and result['structural']:
        print(f"visual_chain_audit: CHECK FAIL: {result['structural']} structural row(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
