import hashlib
import json

import pytest

from robot_twin.engineering.evidence_archive import archive_report_state


def setup_report(root):
    source = root/'parameters.json'
    source.write_bytes(b'{"wall_mm": 0.8}\n')
    report = root/'report.json'
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    report.write_text(json.dumps({'source_hashes': {'parameters.json': digest}}), encoding='utf-8')
    return source, report


def test_saved_state_survives_overwritten_original(tmp_path):
    source, report = setup_report(tmp_path)
    original = source.read_bytes()
    manifest = archive_report_state(tmp_path, report, tmp_path/'archive')
    source.write_bytes(b'changed')
    snapshot = next(row for row in manifest['entries'] if row['original_path'] == 'parameters.json')
    assert (tmp_path/snapshot['archive_path']).read_bytes() == original


def test_stale_source_cannot_be_attested(tmp_path):
    source, report = setup_report(tmp_path)
    source.write_bytes(b'changed before archive')
    with pytest.raises(ValueError, match='Stale evidence'):
        archive_report_state(tmp_path, report, tmp_path/'archive')


def test_corrupt_cache_is_not_silently_reused(tmp_path):
    _, report = setup_report(tmp_path)
    manifest = archive_report_state(tmp_path, report, tmp_path/'archive')
    (tmp_path/manifest['entries'][0]['archive_path']).write_bytes(b'corrupt')
    with pytest.raises(ValueError, match='Corrupt immutable'):
        archive_report_state(tmp_path, report, tmp_path/'archive')


def test_report_cannot_archive_outside_workspace(tmp_path):
    root = tmp_path/'workspace'
    root.mkdir()
    outside = tmp_path/'outside.txt'
    outside.write_bytes(b'outside')
    report = root/'report.json'
    report.write_text(json.dumps({'source_hashes': {'../outside.txt': hashlib.sha256(outside.read_bytes()).hexdigest()}}), encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid workspace'):
        archive_report_state(root, report, root/'archive')
