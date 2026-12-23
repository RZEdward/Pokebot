"""Verify report-embedded artifact hashes against workspace inputs.

Paths in manifests are workspace-relative. JSON pointers support ``*`` across
object properties and array indices; all resolved files stay inside the root.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


def load_evidence_json(path: Path) -> Any:
    """Read unambiguous engineering evidence; reject duplicate keys and NaN.

    Python's default decoder silently keeps the last duplicate property and
    permits nonfinite numbers. Neither is appropriate for validation evidence.
    """

    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON property: {key!r}")
            result[key] = value
        return result

    def invalid_number(value: str) -> None:
        raise ValueError(f"Nonfinite JSON number: {value}")

    def finite_float(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError(f"JSON number exceeds finite float range: {value}")
        return parsed

    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=invalid_number,
        parse_float=finite_float,
    )


def resolve_workspace_path(workspace: Path, relative_path: str) -> Path:
    """Resolve a relative file reference and reject absolute/path-escape inputs."""
    root = workspace.resolve()
    supplied = Path(relative_path)
    if supplied.is_absolute():
        raise ValueError("absolute paths are not allowed")
    resolved = (root / supplied).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("path escapes the workspace")
    return resolved


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _tokens(pointer: str) -> list[str]:
    if pointer == "":
        return []
    if not pointer.startswith("/"):
        raise ValueError("JSON pointer must be empty or start with '/' ")
    return [part.replace("~1", "/").replace("~0", "~") for part in pointer[1:].split("/")]


def _select_pointer(document: Any, pointer: str) -> list[tuple[Any, dict[str, str | int]]]:
    states: list[tuple[Any, dict[str, str | int]]] = [(document, {})]
    for token in _tokens(pointer):
        next_states = []
        for value, context in states:
            if token == "*":
                if isinstance(value, Mapping):
                    next_states.extend(
                        (item, {**context, "key": str(key)}) for key, item in value.items()
                    )
                elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
                    next_states.extend(
                        (item, {**context, "index": index}) for index, item in enumerate(value)
                    )
                continue
            if isinstance(value, Mapping) and token in value:
                next_states.append((value[token], context))
            elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
                try:
                    index = int(token)
                except ValueError:
                    continue
                if 0 <= index < len(value):
                    next_states.append((value[index], context))
        states = next_states
        if not states:
            break
    return states


def audit_manifest(workspace: Path, manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Return a deterministic audit report; findings make the audit stale."""
    root = workspace.resolve()
    artifacts = []
    total_issues = 0
    rows = manifest.get("artifacts")
    if not isinstance(rows, list) or not rows:
        rows = []
        manifest_issue = {
            "code": "invalid_manifest",
            "message": "manifest must contain a non-empty artifacts array",
        }
    else:
        manifest_issue = None

    for index, row in enumerate(rows):
        if not isinstance(row, Mapping):
            total_issues += 1
            artifacts.append(
                {
                    "id": f"<invalid-{index}>",
                    "report_path": None,
                    "status": "STALE",
                    "issues": [
                        {"code": "invalid_artifact", "message": "artifact must be an object"}
                    ],
                }
            )
            continue
        artifact_id = str(row.get("id", "<unnamed>"))
        report_path = str(row.get("report_path", ""))
        findings: list[dict[str, Any]] = []
        try:
            report_file = resolve_workspace_path(root, report_path)
        except ValueError as exc:
            findings.append(
                {"code": "path_escape", "report_path": report_path, "message": str(exc)}
            )
            report_file = None
        report = None
        if report_file is not None:
            if not report_file.is_file():
                findings.append({"code": "missing_report", "report_path": report_path})
            else:
                try:
                    report = load_evidence_json(report_file)
                except (OSError, ValueError) as exc:
                    findings.append(
                        {"code": "invalid_report", "report_path": report_path, "message": str(exc)}
                    )

        bindings = row.get("bindings", [])
        if not isinstance(bindings, list) or not bindings:
            findings.append({"code": "invalid_bindings", "message": "artifact has no bindings"})
            bindings = []
        for binding in bindings:
            if not isinstance(binding, Mapping):
                findings.append({"code": "invalid_binding", "message": "binding must be an object"})
                continue
            pointer = str(binding.get("report_pointer", ""))
            source_template = str(binding.get("source_path", ""))
            try:
                selected = _select_pointer(report, pointer) if report is not None else []
            except ValueError as exc:
                findings.append(
                    {"code": "invalid_pointer", "report_pointer": pointer, "message": str(exc)}
                )
                continue
            expected_count_pointer = binding.get("expected_match_count_pointer")
            if expected_count_pointer is not None and report is not None:
                try:
                    count_selection = _select_pointer(report, str(expected_count_pointer))
                except ValueError as exc:
                    findings.append(
                        {
                            "code": "invalid_expected_match_count_pointer",
                            "report_pointer": str(expected_count_pointer),
                            "message": str(exc),
                        }
                    )
                    continue
                if (
                    len(count_selection) != 1
                    or not isinstance(count_selection[0][0], Sequence)
                    or isinstance(count_selection[0][0], (str, bytes, bytearray))
                ):
                    findings.append(
                        {
                            "code": "invalid_expected_match_collection",
                            "report_pointer": str(expected_count_pointer),
                        }
                    )
                    continue
                expected_count = len(count_selection[0][0])
                if expected_count == 0:
                    findings.append(
                        {
                            "code": "empty_expected_match_collection",
                            "report_pointer": str(expected_count_pointer),
                        }
                    )
                    continue
                if len(selected) != expected_count:
                    findings.append(
                        {
                            "code": "wildcard_match_count_mismatch",
                            "report_pointer": pointer,
                            "expected_match_count": expected_count,
                            "actual_match_count": len(selected),
                        }
                    )
            if not selected:
                findings.append(
                    {
                        "code": "missing_report_hash",
                        "report_path": report_path,
                        "report_pointer": pointer,
                    }
                )
                continue
            for recorded, context in selected:
                report_source_pointer = binding.get("source_report_pointer")
                if report_source_pointer is None:
                    try:
                        source_path = source_template.format(**context)
                    except (KeyError, ValueError) as exc:
                        findings.append(
                            {
                                "code": "invalid_source_template",
                                "report_pointer": pointer,
                                "message": str(exc),
                            }
                        )
                        continue
                else:
                    try:
                        resolved_report_pointer = str(report_source_pointer).format(**context)
                        path_selection = _select_pointer(report, resolved_report_pointer)
                    except (KeyError, ValueError) as exc:
                        findings.append(
                            {
                                "code": "invalid_source_report_pointer",
                                "report_pointer": str(report_source_pointer),
                                "message": str(exc),
                            }
                        )
                        continue
                    if len(path_selection) != 1 or not isinstance(path_selection[0][0], str):
                        findings.append(
                            {
                                "code": "invalid_source_report_path",
                                "report_pointer": resolved_report_pointer,
                            }
                        )
                        continue
                    prefix = str(binding.get("source_path_prefix", ""))
                    source_path = str(Path(prefix) / path_selection[0][0])
                try:
                    source_file = resolve_workspace_path(root, source_path)
                except ValueError as exc:
                    findings.append(
                        {
                            "code": "path_escape",
                            "report_pointer": pointer,
                            "source_path": source_path,
                            "message": str(exc),
                        }
                    )
                    continue
                if not source_file.is_file():
                    findings.append(
                        {
                            "code": "missing_input_file",
                            "report_pointer": pointer,
                            "source_path": source_path,
                        }
                    )
                    continue
                if not isinstance(recorded, str) or len(recorded) != 64:
                    findings.append(
                        {
                            "code": "invalid_recorded_hash",
                            "report_pointer": pointer,
                            "source_path": source_path,
                        }
                    )
                    continue
                try:
                    actual = sha256_file(source_file)
                except OSError as exc:
                    findings.append(
                        {
                            "code": "missing_input_file",
                            "report_pointer": pointer,
                            "source_path": source_path,
                            "message": str(exc),
                        }
                    )
                    continue
                if recorded.lower() != actual:
                    findings.append(
                        {
                            "code": "hash_mismatch",
                            "report_pointer": pointer,
                            "source_path": source_path,
                            "recorded_sha256": recorded.lower(),
                            "actual_sha256": actual,
                        }
                    )

        total_issues += len(findings)
        artifacts.append(
            {
                "id": artifact_id,
                "report_path": report_path,
                "status": "PASS" if not findings else "STALE",
                "issues": findings,
            }
        )
    if manifest_issue:
        total_issues += 1
    return {
        "schema_version": 1,
        "status": "PASS" if total_issues == 0 else "STALE",
        "workspace": ".",
        "artifact_count": len(artifacts),
        "issue_count": total_issues,
        "issues": [manifest_issue] if manifest_issue else [],
        "artifacts": artifacts,
    }
