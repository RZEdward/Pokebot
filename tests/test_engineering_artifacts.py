from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from robot_twin.engineering.artifacts import audit_manifest, load_evidence_json


def write(path: Path, contents: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contents)
    return hashlib.sha256(contents).hexdigest()


class ArtifactAuditTests(unittest.TestCase):
    def test_duplicate_report_hash_cannot_be_hidden_by_last_value(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_hash = write(root / "source.bin", b"design")
            (root / "report.json").write_text(
                '{"source_sha256":"' + "0" * 64 + '","source_sha256":"' + source_hash + '"}',
                encoding="utf-8",
            )
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "ambiguous",
                            "report_path": "report.json",
                            "bindings": [
                                {"report_pointer": "/source_sha256", "source_path": "source.bin"}
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["status"], "STALE")
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "invalid_report")

    def test_evidence_rejects_nested_duplicates_and_nonfinite_numbers(self):
        for payload in (
            '{"a":{"b":1,"b":2}}',
            '{"a":NaN}',
            '{"a":Infinity}',
            '{"a":-Infinity}',
            '{"a":1e999}',
        ):
            with self.subTest(payload=payload), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "evidence.json"
                path.write_text(payload, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_evidence_json(path)

    def test_empty_artifact_manifest_is_stale(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = audit_manifest(Path(temporary), {"artifacts": []})
            self.assertEqual(result["status"], "STALE")
            self.assertEqual(result["issues"][0]["code"], "invalid_manifest")

    def test_matching_embedded_hash_passes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_hash = write(root / "source.bin", b"design")
            (root / "report.json").write_text(json.dumps({"source_sha256": source_hash}))
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "part",
                            "report_path": "report.json",
                            "bindings": [
                                {"report_pointer": "/source_sha256", "source_path": "source.bin"}
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["issue_count"], 0)

    def test_modified_input_is_stale_against_recorded_hash(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            old_hash = write(root / "source.bin", b"old")
            write(root / "source.bin", b"modified")
            (root / "report.json").write_text(json.dumps({"source_sha256": old_hash}))
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "part",
                            "report_path": "report.json",
                            "bindings": [
                                {"report_pointer": "/source_sha256", "source_path": "source.bin"}
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "hash_mismatch")

    def test_missing_input_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "report.json").write_text(json.dumps({"mesh_sha256": "0" * 64}))
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "mesh",
                            "report_path": "report.json",
                            "bindings": [
                                {"report_pointer": "/mesh_sha256", "source_path": "missing.obj"}
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "missing_input_file")

    def test_workspace_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "workspace"
            root.mkdir()
            (root / "report.json").write_text(json.dumps({"sha256": "0" * 64}))
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "escape",
                            "report_path": "report.json",
                            "bindings": [
                                {"report_pointer": "/sha256", "source_path": "../outside.bin"}
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "path_escape")

    def test_dynamic_pointer_key_cannot_escape_workspace(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "report.json").write_text(json.dumps({"meshes": {"../../outside": "0" * 64}}))
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "dynamic-escape",
                            "report_path": "report.json",
                            "bindings": [
                                {
                                    "report_pointer": "/meshes/*",
                                    "source_path": "meshes/{key}.obj",
                                }
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "path_escape")

    def test_json_pointer_wildcard_audits_every_array_mesh(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = write(root / "meshes/0.obj", b"left")
            second = write(root / "meshes/1.obj", b"right")
            report = {
                "parts": [
                    {"mesh_sha256": first},
                    {"mesh_sha256": second},
                ]
            }
            (root / "report.json").write_text(json.dumps(report))
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "array",
                            "report_path": "report.json",
                            "bindings": [
                                {
                                    "report_pointer": "/parts/*/mesh_sha256",
                                    "source_path": "meshes/{index}.obj",
                                }
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["status"], "PASS")

    def test_dynamic_report_paths_audit_new_rows_without_manifest_edits(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = write(root / "meshes/first.stl", b"first")
            second = write(root / "meshes/second.stl", b"second")
            report = {
                "parts": [
                    {"mesh": "meshes/first.stl", "mesh_sha256": first},
                    {"mesh": "meshes/second.stl", "mesh_sha256": second},
                ]
            }
            (root / "report.json").write_text(json.dumps(report))
            manifest = {
                "artifacts": [
                    {
                        "id": "dynamic-parts",
                        "report_path": "report.json",
                        "bindings": [
                            {
                                "report_pointer": "/parts/*/mesh_sha256",
                                "source_report_pointer": "/parts/{index}/mesh",
                                "source_path_prefix": "",
                                "expected_match_count_pointer": "/parts",
                            }
                        ],
                    }
                ]
            }
            result = audit_manifest(root, manifest)
            self.assertEqual(result["status"], "PASS")
            write(root / "meshes/second.stl", b"new second mesh")
            result = audit_manifest(root, manifest)
            self.assertEqual(result["status"], "STALE")
            self.assertEqual(
                Path(result["artifacts"][0]["issues"][0]["source_path"]),
                Path("meshes/second.stl"),
            )

    def test_dynamic_part_missing_hash_fails_collection_count(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_hash = write(root / "mesh.stl", b"mesh")
            (root / "report.json").write_text(
                json.dumps(
                    {
                        "parts": [
                            {"mesh": "mesh.stl", "mesh_sha256": source_hash},
                            {"mesh": "mesh2.stl"},
                        ]
                    }
                )
            )
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "missing-hash",
                            "report_path": "report.json",
                            "bindings": [
                                {
                                    "report_pointer": "/parts/*/mesh_sha256",
                                    "source_report_pointer": "/parts/{index}/mesh",
                                    "expected_match_count_pointer": "/parts",
                                }
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["status"], "STALE")
            self.assertIn(
                "wildcard_match_count_mismatch",
                [issue["code"] for issue in result["artifacts"][0]["issues"]],
            )

    def test_dynamic_report_path_cannot_escape_workspace(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "report.json").write_text(
                json.dumps({"parts": [{"mesh": "../../outside.stl", "mesh_sha256": "0" * 64}]})
            )
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "dynamic-path-escape",
                            "report_path": "report.json",
                            "bindings": [
                                {
                                    "report_pointer": "/parts/*/mesh_sha256",
                                    "source_report_pointer": "/parts/{index}/mesh",
                                    "expected_match_count_pointer": "/parts",
                                }
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["status"], "STALE")
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "path_escape")

    def test_missing_or_empty_expected_collection_fails_closed(self):
        for report, expected_code in (
            ({}, "invalid_expected_match_collection"),
            ({"parts": []}, "empty_expected_match_collection"),
        ):
            with self.subTest(report=report), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / "report.json").write_text(json.dumps(report))
                result = audit_manifest(
                    root,
                    {
                        "artifacts": [
                            {
                                "id": "collection",
                                "report_path": "report.json",
                                "bindings": [
                                    {
                                        "report_pointer": "/parts/*/mesh_sha256",
                                        "source_report_pointer": "/parts/{index}/mesh",
                                        "expected_match_count_pointer": "/parts",
                                    }
                                ],
                            }
                        ]
                    },
                )
                self.assertEqual(result["status"], "STALE")
                self.assertEqual(result["artifacts"][0]["issues"][0]["code"], expected_code)

    def test_missing_recorded_pointer_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write(root / "source.bin", b"source")
            (root / "report.json").write_text("{}")
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "missing-pointer",
                            "report_path": "report.json",
                            "bindings": [
                                {"report_pointer": "/source_sha256", "source_path": "source.bin"}
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "missing_report_hash")

    def test_wildcard_with_zero_matches_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "report.json").write_text(json.dumps({"parts": []}))
            result = audit_manifest(
                root,
                {
                    "artifacts": [
                        {
                            "id": "empty-array",
                            "report_path": "report.json",
                            "bindings": [
                                {
                                    "report_pointer": "/parts/*/mesh_sha256",
                                    "source_path": "meshes/{index}.stl",
                                }
                            ],
                        }
                    ]
                },
            )
            self.assertEqual(result["status"], "STALE")
            self.assertEqual(result["artifacts"][0]["issues"][0]["code"], "missing_report_hash")


if __name__ == "__main__":
    unittest.main()
