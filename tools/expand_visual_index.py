#!/usr/bin/env python3
"""Build an expanded, per-layer CharacterVisualBank LSX index.

This tool reads existing package extracts and writes only repo-local build input.
It never modifies game paks, the mod workspace, saves, or the running game. Every
candidate LSF is converted with Divine, but only resources inside a
``CharacterVisualBank`` region are merged; MaterialPresetBank and other regions
are deliberately excluded.

Approved extraction used for the current expansion (absolute paths required)::

    GAME="/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data"
    REPO="/home/martin/src/games/games-bg3-mod"
    for name in Gustav GustavX Engine; do
      mkdir -p "$REPO/build/visual-index-expansion/extracted/$name"
      "$REPO/tools/divine.sh" -g bg3 -a extract-package \
        -s "$GAME/$name.pak" \
        -d "$REPO/build/visual-index-expansion/extracted/$name" \
        -x 'Public/*/*/_merged.lsf'
    done

The existing ``build/obs029-donor-review/current-shared`` extract already contains
all 2,545 public merged LSFs inventoried in Shared.pak. Example build::

    python3 tools/expand_visual_index.py \
      --roots build/obs029-donor-review/current-lsx \
      --extract Shared=build/obs029-donor-review/current-shared \
      --extract Gustav=build/visual-index-expansion/extracted/Gustav \
      --extract GustavX=build/visual-index-expansion/extracted/GustavX \
      --extract Engine=build/visual-index-expansion/extracted/Engine \
      --converted-dir build/visual-index-expansion/converted \
      --out-dir build/visual-index-expansion/current

The output directory must be empty. Converted files are resumable: strong
source+destination SHA256 sidecars let a rerun reuse only unchanged, validated
conversions. Output is written to a unique staging directory and atomically
renamed only after the manifest is complete. The published output contains
copies of the root LSX files, one ``Visuals-<Layer>.lsx`` per layer, and
``index-manifest.json`` with source hashes and resource counts. Duplicate
resource IDs are preserved so the auditor can flag conflicts rather than
silently hiding them.
"""
import argparse
import copy
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MARKER = b'CharacterVisualBank'
LABEL_RE = re.compile(r'^[A-Za-z0-9_-]+$')
DEFAULT_VERSION = {
    'major': '4', 'minor': '0', 'revision': '9', 'build': '0',
    'lslib_meta': 'v1,bswap_guids,lsf_adjacency',
}


class ExpandError(Exception):
    """Input, conversion, or output-safety error."""


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def is_within(path, directory):
    try:
        path.relative_to(directory)
        return True
    except ValueError:
        return False


def validate_label(label):
    if not LABEL_RE.fullmatch(label):
        raise ExpandError(f'invalid extract label {label!r}; use letters, digits, _ or -')


def parse_extract(value):
    label, separator, raw_path = value.partition('=')
    if not separator or not label or not raw_path:
        raise ExpandError(f'--extract expects LABEL=PATH, got {value!r}')
    validate_label(label)
    path = Path(raw_path).resolve()
    if not path.is_dir():
        raise ExpandError(f'extract directory not found: {path}')
    return label, path


def layer_for(relative):
    parts = relative.parts
    if len(parts) >= 3 and parts[0] == 'Public' and parts[1]:
        return parts[1]
    return None


def find_candidates(extracts):
    """Return (label, absolute path, relative path, layer) for marker matches."""
    candidates = []
    skipped_without_layer = 0
    for label, root in extracts:
        for path in sorted(root.rglob('*.lsf')):
            if MARKER not in path.read_bytes():
                continue
            relative = path.relative_to(root)
            layer = layer_for(relative)
            if layer is None:
                skipped_without_layer += 1
                continue
            candidates.append((label, path, relative, layer))
    candidates.sort(key=lambda item: (item[3], item[0], str(item[2])))
    return candidates, skipped_without_layer


def convert_resource(divine, source, destination, timeout=180):
    """Convert one LSF, reusing only a sidecar-verified unchanged conversion."""
    source_hash = sha256(source)
    sidecar = destination.with_name(destination.name + '.sha256')
    if destination.is_file() and sidecar.is_file():
        parts = sidecar.read_text(encoding='ascii').split()
        destination_hash = sha256(destination)
        # Only strong sidecars pin both source and converted bytes. Legacy one-hash
        # entries are reconverted rather than trusted without a destination hash.
        if (len(parts) >= 2 and parts[0] == source_hash
                and parts[1] == destination_hash):
            try:
                ET.parse(destination)  # a hash-valid but malformed cache must self-heal
            except (OSError, ET.ParseError):
                pass  # reconvert below
            else:
                return source_hash, True
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(
        f'.{destination.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp.lsx')
    command = [str(divine), '-g', 'bg3', '-a', 'convert-resource',
               '-i', 'lsf', '-o', 'lsx', '-s', str(source), '-d', str(temporary)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        temporary.unlink(missing_ok=True)
        raise ExpandError(f'conversion failed for {source}: {exc}') from exc
    if result.returncode or not temporary.is_file():
        detail = (result.stderr or result.stdout).strip()
        temporary.unlink(missing_ok=True)
        raise ExpandError(f'conversion failed for {source}: {detail}')
    try:
        ET.parse(temporary)  # never commit malformed returncode-0 output to the cache
    except (OSError, ET.ParseError) as exc:
        temporary.unlink(missing_ok=True)
        raise ExpandError(f'conversion produced invalid LSX for {source}: {exc}') from exc
    temporary.replace(destination)
    sidecar.write_text(f'{source_hash} {sha256(destination)}\n', encoding='ascii')
    return source_hash, False


def character_visual_children(path):
    """Return (version attributes, top-level bank children, resource count)."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise ExpandError(f'cannot parse converted LSX {path}: {exc}') from exc
    version = root.find('version')
    version_attrs = dict(version.attrib) if version is not None else dict(DEFAULT_VERSION)
    children = []
    resource_count = 0
    for region in root.iter('region'):
        if region.attrib.get('id') != 'CharacterVisualBank':
            continue
        for bank in region.findall('node'):
            if bank.attrib.get('id') != 'CharacterVisualBank':
                continue
            for container in bank.findall('children'):
                for child in list(container):
                    if child.tag != 'node' or child.attrib.get('id') != 'Resource':
                        continue  # match the auditor: metadata/wrong-shape nodes stay out
                    children.append(copy.deepcopy(child))
                    resource_count += 1
    return version_attrs, children, resource_count


def validate_output(roots_dir, extracts, converted_dir, out_dir, build_root):
    inputs = [roots_dir] + [path for _, path in extracts]
    for output in (converted_dir, out_dir):
        if not is_within(output, build_root):
            raise ExpandError(f'output must stay inside {build_root}: {output}')
        for input_dir in inputs:
            if is_within(output, input_dir) or is_within(input_dir, output):
                raise ExpandError(f'output overlaps input directory: {output} vs {input_dir}')
    if is_within(converted_dir, out_dir) or is_within(out_dir, converted_dir):
        raise ExpandError('converted-dir and out-dir must be disjoint')
    if out_dir.exists() and any(out_dir.iterdir()):
        raise ExpandError(f'out-dir must be empty: {out_dir}')


def _build_index_unlocked(roots_dir, extracts, converted_dir, out_dir, divine,
                          build_root=REPO / 'build', converter=None,
                          display_out_dir=None):
    roots_dir = Path(roots_dir).resolve()
    converted_dir = Path(converted_dir).resolve()
    out_dir = Path(out_dir).resolve()
    display_out_dir = (Path(display_out_dir).resolve() if display_out_dir is not None
                       else out_dir)
    build_root = Path(build_root).resolve()
    extracts = [(label, Path(path).resolve()) for label, path in extracts]
    for label, _ in extracts:
        validate_label(label)
    if len({label for label, _ in extracts}) != len(extracts):
        raise ExpandError('extract labels must be unique')
    divine = Path(divine).resolve()
    if not roots_dir.is_dir():
        raise ExpandError(f'roots directory not found: {roots_dir}')
    validate_output(roots_dir, extracts, converted_dir, out_dir, build_root)
    root_paths = [path for path in sorted(roots_dir.glob('*.lsx'))
                  if not path.name.startswith('Visuals-')]
    if not root_paths:
        raise ExpandError(f'no root LSX files in {roots_dir}')
    convert = converter or (lambda source, destination: convert_resource(
        divine, source, destination))

    candidates, skipped_without_layer = find_candidates(extracts)
    print(f'visual index: {len(candidates)} CharacterVisualBank candidate LSFs'
          f' ({skipped_without_layer} marker matches without Public/<Layer> skipped)')
    converted = []
    skipped_no_region = []
    reused = 0
    for label, source, relative, layer in candidates:
        destination = (converted_dir / label / relative).with_suffix('.lsx')
        destination.parent.mkdir(parents=True, exist_ok=True)
        source_hash, was_reused = convert(source, destination)
        reused += int(was_reused)
        _, _, resource_count = character_visual_children(destination)
        if not resource_count:
            skipped_no_region.append(f'{label}:{relative}')
            continue
        converted.append({
            'label': label, 'source': source, 'relative': relative, 'layer': layer,
            'destination': destination, 'sha256': source_hash,
            'resources': resource_count,
        })
        print(f'  {label}:{relative} -> {layer} ({resource_count} resources)'
              f'{" [reused]" if was_reused else ""}')

    if not converted:
        raise ExpandError('no CharacterVisualBank resources found; refusing an empty index')
    by_layer = defaultdict(list)
    for item in converted:
        by_layer[item['layer']].append(item)
    out_dir.mkdir(parents=True, exist_ok=True)
    root_files = []
    for source in root_paths:
        destination = out_dir / source.name
        destination.write_bytes(source.read_bytes())
        root_files.append({'name': source.name, 'sha256': sha256(source)})

    layers = {}
    for layer, items in sorted(by_layer.items()):
        save = ET.Element('save')
        version_attrs = dict(DEFAULT_VERSION)
        bank = ET.SubElement(ET.SubElement(save, 'region', {'id': 'CharacterVisualBank'}),
                             'node', {'id': 'CharacterVisualBank'})
        container = ET.SubElement(bank, 'children')
        resource_count = 0
        for index, item in enumerate(sorted(
                items, key=lambda entry: (entry['label'], str(entry['relative'])))):
            child_version, children, _ = character_visual_children(item['destination'])
            if index == 0:
                version_attrs = child_version
            for child in children:
                container.append(child)
                resource_count += int(child.attrib.get('id') == 'Resource')
        save.insert(0, ET.Element('version', version_attrs))
        tree = ET.ElementTree(save)
        ET.indent(tree, space='\t')
        destination = out_dir / f'Visuals-{layer}.lsx'
        tree.write(destination, encoding='utf-8', xml_declaration=True)
        layers[layer] = {
            'file': destination.name, 'banks': len(items),
            'resources': resource_count, 'sha256': sha256(destination),
        }
        print(f'  wrote {destination.name}: {len(items)} banks, {resource_count} resources')

    manifest = {
        'format': 1,
        'root_files': root_files,
        'layers': layers,
        'banks': [{
            'label': item['label'], 'source': str(item['relative']),
            'layer': item['layer'], 'sha256': item['sha256'],
            'resources': item['resources'],
        } for item in converted],
        'skipped_no_character_visual_resources': sorted(skipped_no_region),
        'skipped_without_layer': skipped_without_layer,
        'excluded_root_visual_files': [
            {'name': path.name, 'sha256': sha256(path)}
            for path in sorted(roots_dir.glob('Visuals-*.lsx'))
        ],
    }
    (out_dir / 'index-manifest.json').write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(f'visual index: wrote {len(root_files)} root files and {len(layers)} visual layers'
          f' to {display_out_dir}; reused {reused} conversions;'
          f' skipped {len(skipped_no_region)} without CharacterVisualBank resources')
    return manifest


@contextmanager
def conversion_lock(converted_dir):
    """Serialize builders sharing a converted directory; flock releases on death."""
    converted_dir.mkdir(parents=True, exist_ok=True)
    lock_path = converted_dir / '.expand-visual-index.lock'
    with lock_path.open('a+') as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


@contextmanager
def publication_directory(out_dir):
    """Stage a complete index beside its destination, then atomically publish it."""
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f'.{out_dir.name}.', suffix='.tmp',
                                    dir=out_dir.parent))
    try:
        yield staging
        if out_dir.exists() and any(out_dir.iterdir()):
            raise ExpandError(f'out-dir became nonempty during build: {out_dir}')
        staging.rename(out_dir)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def build_index(roots_dir, extracts, converted_dir, out_dir, divine,
                build_root=REPO / 'build', converter=None):
    """Validate outputs before taking the lock, then build atomically per converter."""
    roots_dir = Path(roots_dir).resolve()
    converted_dir = Path(converted_dir).resolve()
    out_dir = Path(out_dir).resolve()
    build_root = Path(build_root).resolve()
    extracts = [(label, Path(path).resolve()) for label, path in extracts]
    for label, _ in extracts:
        validate_label(label)
    if not roots_dir.is_dir():
        raise ExpandError(f'roots directory not found: {roots_dir}')
    validate_output(roots_dir, extracts, converted_dir, out_dir, build_root)
    with conversion_lock(converted_dir):
        with publication_directory(out_dir) as staging:
            return _build_index_unlocked(
                roots_dir, extracts, converted_dir, staging, divine, build_root,
                converter, display_out_dir=out_dir)


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--roots', type=Path,
                        default=REPO / 'build/obs029-donor-review/current-lsx',
                        help='directory containing the root (non-Visuals) LSX files')
    parser.add_argument('--extract', action='append', default=[], metavar='LABEL=PATH',
                        help='approved package extract; repeat for each package')
    parser.add_argument('--converted-dir', type=Path, required=True,
                        help='repo-local build directory for converted bank LSX files')
    parser.add_argument('--out-dir', type=Path, required=True,
                        help='empty repo-local build directory for the merged index')
    parser.add_argument('--divine', type=Path, default=REPO / 'tools/divine.sh')
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        extracts = [parse_extract(value) for value in args.extract]
        if not extracts:
            raise ExpandError('at least one --extract LABEL=PATH is required')
        build_index(args.roots, extracts, args.converted_dir, args.out_dir, args.divine)
    except (ExpandError, OSError) as exc:
        print(f'expand_visual_index: ERROR: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
