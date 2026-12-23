import json

import pytest

from robot_twin.engineering.artifacts import sha256_file
from robot_twin.engineering.evidence_snapshot import freeze_report


def fixture(root, *, completed=True, passed=True):
    source, output, report = (root/name for name in ('producer.py', 'part.dat', 'report.json'))
    source.write_text('original producer')
    output.write_text('original geometry')
    report.write_text(json.dumps({'completed': completed, 'passed': passed,
        'source_hashes': {'producer.py': sha256_file(source)}, 'output_hashes': {'part.dat': sha256_file(output)}}))
    return source, output, report


def test_source_snapshot_survives_producer_edits_and_keeps_output_checks(tmp_path):
    source, output, report = fixture(tmp_path)
    frozen = freeze_report(tmp_path, report, tmp_path/'frozen.json')
    source.write_text('next producer revision')
    for name, digest in frozen['source_hashes'].items():
        assert sha256_file(tmp_path/name) == digest
    assert frozen['output_hashes'] == {'part.dat': sha256_file(output)}
    output.write_text('changed geometry')
    assert frozen['output_hashes']['part.dat'] != sha256_file(output)


def test_failed_engineering_status_is_never_promoted(tmp_path):
    _, _, report = fixture(tmp_path, completed=False, passed=False)
    frozen = freeze_report(tmp_path, report, tmp_path/'frozen.json')
    assert frozen['completed'] is False and frozen['passed'] is False


def test_stale_sources_and_existing_snapshots_are_rejected(tmp_path):
    source, _, report = fixture(tmp_path)
    freeze_report(tmp_path, report, tmp_path/'frozen.json')
    with pytest.raises(ValueError):
        freeze_report(tmp_path, report, tmp_path/'frozen.json')
    source.write_text('stale source')
    with pytest.raises(ValueError):
        freeze_report(tmp_path, report, tmp_path/'other.json')
    assert not (tmp_path/'other.json').exists()
