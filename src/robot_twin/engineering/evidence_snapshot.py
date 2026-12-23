"""Freeze fresh report source bindings while retaining live output checks.

Geometry iterations can then use an existing candidate without requiring its
producer to remain at the old source revision. Original engineering pass/fail
fields are preserved; a byte snapshot does not qualify a failed experiment.
"""

import json
from pathlib import Path

from .artifacts import sha256_file
from .evidence_archive import archive_report_state


def freeze_report(root, report_path, output_path, *, producer_paths=()):
    root, report_path, output_path = (Path(p).resolve() for p in (root, report_path, output_path))
    receipt_path = output_path.with_suffix('.archive.json')
    if (not output_path.is_relative_to(root) or output_path in (root, report_path)
            or output_path.exists() or receipt_path.exists()):
        raise ValueError('Choose a new workspace report snapshot path')
    record = json.loads(report_path.read_text(encoding='utf-8'))
    extras = {Path(p).resolve().relative_to(root).as_posix(): sha256_file(p) for p in producer_paths}
    receipt = archive_report_state(root, report_path, root/'design/character-exterior/exports/evidence-inputs',
                                   extra_hashes=extras)
    original = next(e for e in receipt['entries'] if e['original_path'] == receipt['report_path'])
    record['source_hashes'] = {e['archive_path']: e['sha256'] for e in receipt['entries']}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    record['source_hashes'][receipt_path.relative_to(root).as_posix()] = sha256_file(receipt_path)
    record['frozen_from_report'] = {'original_path': original['original_path'],
                                    'archive_path': original['archive_path'], 'sha256': original['sha256']}
    record['binding_snapshot_policy'] = 'Source bytes are frozen; original output checks and engineering pass/fail fields are retained unchanged. This is not new engineering qualification.'
    output_path.write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    return record
