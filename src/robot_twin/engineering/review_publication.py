"""Package file-backed MJCF assets without changing their content.

This is review interchange, not a physics or manufacturing qualification.
Callers must independently compile and compare the packaged model.
"""

import hashlib
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path


def package_mjcf_assets(root, source_xml, destination, *, filename):
    """Copy a self-contained MJCF and content-addressed assets inside root.

    Explicitly reject includes and compiler asset directories rather than
    silently resolving them incorrectly. Existing publication XMLs cannot be
    overwritten; immutable asset copies can only be reused if their bytes match.
    """
    root, source_xml, destination = (Path(p).resolve() for p in (root, source_xml, destination))
    if not source_xml.is_relative_to(root) or not destination.is_relative_to(root):
        raise ValueError('MJCF review paths must stay inside the workspace')
    if Path(filename).name != filename or not filename.endswith('.xml'):
        raise ValueError('Publication filename must be one XML basename')
    target_xml = destination / filename
    if target_xml.exists():
        raise ValueError('Refusing to replace an existing published model')
    tree = ET.parse(source_xml)
    if tree.findall('.//include'):
        raise ValueError('Review packaging requires resolved MJCF includes')
    compiler = tree.find('./compiler')
    if compiler is not None and any(compiler.get(name) for name in ('assetdir', 'meshdir', 'texturedir')):
        raise ValueError('Resolve compiler asset directories before review packaging')
    bindings, planned = [], []
    for asset in tree.findall('./asset/*'):
        if not asset.get('file'):
            continue
        source = (source_xml.parent / asset.get('file')).resolve()
        if not source.is_relative_to(root) or not source.is_file():
            raise ValueError('Missing or external asset: '+str(source))
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        # Deep immutable snapshot paths already consume much of Windows'
        # legacy path budget. Provenance retains the descriptive source name.
        target = destination / 'assets' / (digest[:16]+source.suffix.lower())
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Existing packaged asset has unexpected bytes')
        planned.append((source, target, digest))
        asset.set('file', target.relative_to(destination).as_posix())
        bindings.append({'original_path': source.relative_to(root).as_posix(),
                         'packaged_path': target.relative_to(root).as_posix(), 'sha256': digest})
    # Validate every input before writing any output.
    destination.mkdir(parents=True, exist_ok=True)
    for source, target, digest in planned:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(source, target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Asset changed while copying: '+str(source))
    tree.write(target_xml, encoding='utf-8', xml_declaration=True)
    return {'xml_path': target_xml.relative_to(root).as_posix(), 'assets': bindings}
