"""Measure radial screening of the motor case by the original and revised cap."""

import json
from pathlib import Path

import numpy as np
from verify_eye_shell_ray_clearance import DESIGN, ROOT, triangles

from robot_twin.engineering.model_bundle import sha256_file
from robot_twin.engineering.optics import first_triangle_hits

OUTPUT = DESIGN / "elbow-cap-screening-validation.json"
HISTORY = DESIGN / "history/elbow-short-skirt"


def main():
    sources = {Path(__file__), Path(__file__).with_name("verify_eye_shell_ray_clearance.py"),
               ROOT / "src/robot_twin/engineering/optics.py"}
    cassette = DESIGN / "elbow-cassette-v1-validation.json"
    spec_path = DESIGN / "elbow-cassette-v1-spec.json"
    sources.update((cassette, spec_path))
    pivot = np.asarray(json.loads(cassette.read_text(encoding="utf-8"))["metadata"]["axis_point_mm"])
    motor = json.loads(spec_path.read_text(encoding="utf-8"))["motor"]
    axial_low, axial_high = sorted(-value for value in motor["case_s_interval_mm"])
    radius = motor["case_diameter_mm"] / 2
    step_deg, step_mm = 2, 1
    angles, axial = np.meshgrid(np.arange(0, 360, step_deg), np.arange(axial_low + .5, axial_high, step_mm))
    azimuth = np.deg2rad(angles.ravel())
    outward = np.stack((np.cos(azimuth), np.sin(azimuth), np.zeros(len(azimuth))), axis=1)
    probe_radius = 80.
    origins = pivot + probe_radius * outward
    origins[:, 2] += axial.ravel()
    results = {}
    for name, directory in (("original", HISTORY), ("revised", DESIGN)):
        path = directory / "elbow-guard-trial-validation.json"
        sources.add(path)
        report = json.loads(path.read_text(encoding="utf-8"))
        part = report["parts"]["left_elbow_motor_side_cap_with_skirt"]
        mesh = triangles(directory / part["mesh"], part["mesh_sha256"], sources)
        distance, _, _ = first_triangle_hits(origins, -outward, mesh)
        screened = distance < probe_radius - radius
        by_station = screened.reshape(angles.shape).mean(axis=1)
        results[name] = {
            "radial_samples_screened": int(screened.sum()),
            "radial_samples_total": len(screened),
            "screened_fraction": float(screened.mean()),
            "screened_fraction_by_axial_distance": dict(zip(axial[:, 0].tolist(), by_station.tolist(), strict=True)),
        }
    report = {
        "schema_version": 1,
        "source_hashes": {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in sorted(sources)},
        "motor_case_radius_mm": radius, "motor_case_axial_interval_mm": [axial_low, axial_high],
        "angular_step_deg": step_deg, "axial_step_mm": step_mm,
        "results": results,
        "scope": "Radial rays toward the installed left elbow motor case. "
                 "Measures cap-only screening and excludes the carrier, other shell parts and oblique views.",
    }
    OUTPUT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({name: row["screened_fraction"] for name, row in results.items()}))


if __name__ == "__main__":
    main()
