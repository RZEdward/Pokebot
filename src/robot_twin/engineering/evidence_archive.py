"""Preserve report-bound bytes so later edits cannot erase an experiment state."""

import json
import os
import re
import shutil
import uuid
from pathlib import Path

from .artifacts import sha256_file


def archive_report_state(root, report_path, archive_root, *, extra_hashes=None):
    root, report_path, archive_root = Path(root).resolve(), Path(report_path).resolve(), Path(archive_root).resolve()
    if not report_path.is_relative_to(root) or not archive_root.is_relative_to(root):
        raise ValueError('Evidence report and archive must stay inside the workspace')
    report = json.loads(report_path.read_text(encoding='utf-8'))
    expected = {}
    bindings = [report.get(field, {}) for field in ('source_hashes', 'output_hashes')]
    bindings.append(extra_hashes or {})
    for binding in bindings:
        for name, digest in binding.items():
            path = (root/name).resolve()
            if not path.is_relative_to(root) or not re.fullmatch('[a-f0-9]{64}', digest):
                raise ValueError('Invalid workspace evidence binding: '+name)
            if path in expected and expected[path] != digest:
                raise ValueError('Report overwrote a source before it could be archived: '+name)
            expected[path] = digest
    expected[report_path] = sha256_file(report_path)
    entries = []
    for source, digest in sorted(expected.items()):
        if sha256_file(source) != digest:
            raise ValueError('Stale evidence cannot be archived: '+str(source))
        target = archive_root/digest[:2]/digest
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if sha256_file(target) != digest:
                raise ValueError('Corrupt immutable evidence object: '+str(target))
        else:
            temporary = target.with_name(digest+'.partial-'+uuid.uuid4().hex)
            try:
                shutil.copyfile(source, temporary)
                if sha256_file(temporary) != digest:
                    raise ValueError('Evidence changed while being copied: '+str(source))
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
        entries.append({'original_path': source.relative_to(root).as_posix(), 'sha256': digest,
                        'archive_path': target.relative_to(root).as_posix(), 'bytes': target.stat().st_size})
    return {'schema_version': 1, 'report_path': report_path.relative_to(root).as_posix(),
            'entries': entries, 'scope': 'Byte-preserving immutable input/output/report archive, not engineering approval.'}
