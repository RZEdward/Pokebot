"""Publish immutable, content-addressed groups of review files.

An existing HTML page must not silently acquire a later experiment's images
while retaining the earlier experiment's numbers and acceptance labels.
"""
import hashlib
import json
import shutil
import uuid
from pathlib import Path


def create_review_snapshot(root, folder, names):
    root, folder = Path(root).resolve(), Path(folder).resolve()
    if not folder.is_relative_to(root):
        raise ValueError('Review snapshot source must stay inside the workspace')
    names = sorted(set(names))
    contents, entries = {}, []
    for name in names:
        if Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('Review snapshot names must be relative without traversal')
        source = (folder/name).resolve()
        if not source.is_relative_to(folder) or not source.is_file():
            raise ValueError('Invalid review snapshot source '+name)
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        contents[name] = data
        entries.append({'name': name, 'source_path': source.relative_to(root).as_posix(),
                        'sha256': digest, 'bytes': len(data)})
    if not entries:
        raise ValueError('Review snapshot cannot be empty')
    captured_hashes = {row['source_path']: row['sha256'] for row in entries}
    for name, data in contents.items():
        if not name.endswith('.json'):
            continue
        report = json.loads(data)
        if not isinstance(report, dict):
            continue
        for field in ('source_hashes', 'output_hashes'):
            for path, digest in report.get(field, {}).items():
                if path in captured_hashes and captured_hashes[path] != digest:
                    raise ValueError('Review files changed between validation and capture: '+path)
    identity = hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
    parent = folder / 'review-snapshots'
    if not parent.resolve().is_relative_to(folder):
        raise ValueError('Review snapshot destination escaped its source folder')
    target = parent / identity
    manifest = {'schema_version': 1, 'identity_sha256': identity, 'files': entries,
                'scope': 'Immutable display/download snapshot of one review state; not appearance approval, a hardware release or independent engineering verification.'}
    if target.exists():
        if json.loads((target/'snapshot.json').read_text()) != manifest:
            raise ValueError('Existing review snapshot manifest changed')
        for row in entries:
            if hashlib.sha256((target/row['name']).read_bytes()).hexdigest() != row['sha256']:
                raise ValueError('Existing review snapshot file changed: '+row['name'])
    else:
        parent.mkdir(exist_ok=True)
        temporary = parent / ('.pending-'+uuid.uuid4().hex)
        temporary.mkdir()
        try:
            for name, data in contents.items():
                path = temporary / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            (temporary/'snapshot.json').write_text(json.dumps(manifest, indent=2)+'\n')
            temporary.rename(target)
        finally:
            # Only this owned staging directory, never a completed snapshot.
            if temporary.exists():
                if temporary.resolve().parent != parent.resolve() or not temporary.resolve().is_relative_to(root):
                    raise ValueError('Snapshot staging cleanup escaped its owned directory')
                shutil.rmtree(temporary)
    return {'directory': target.relative_to(root).as_posix(), 'manifest': manifest}
