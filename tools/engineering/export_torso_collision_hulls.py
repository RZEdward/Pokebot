"""Decompose the installed torso shell while retaining its shoulder openings."""

import json
from importlib.metadata import version
from pathlib import Path

import coacd
import numpy as np
from verify_eye_shell_ray_clearance import DESIGN, ROOT, triangles

from robot_twin.engineering.model_bundle import sha256_file

PARTS = (
    "upper_torso_shell_opened", "lower_torso_shell",
    "left_upper_arm_front_panel", "left_upper_arm_rear_panel",
    "right_upper_arm_front_panel", "right_upper_arm_rear_panel",
)
PARAMETERS = {
    "threshold": .035, "preprocess_mode": "off",
    "resolution": 1000, "mcts_nodes": 8, "mcts_iterations": 15, "seed": 7,
}


def write_obj(path, vertices, faces):
    lines = [f"v {x:.10g} {y:.10g} {z:.10g}" for x, y, z in vertices]
    lines.extend(f"f {a} {b} {c}" for a, b, c in faces + 1)
    path.write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")


def main():
    coacd.set_log_level("warn")
    evidence = DESIGN / "body-candidate-arm-shell-mujoco-validation.json"
    source_parts = json.loads(evidence.read_text(encoding="utf-8"))["exterior_part_mass_records"]
    sources = {Path(__file__), Path(__file__).with_name("verify_eye_shell_ray_clearance.py"), evidence}
    destination = DESIGN / "torso-collision-hulls"
    destination.mkdir(exist_ok=True)
    parts = []
    for part in PARTS:
        row = source_parts[part]
        source = ROOT / row["mesh"]
        facets = triangles(source, row["mesh_sha256"], sources)
        vertices, indices = np.unique(facets.reshape(-1, 3), axis=0, return_inverse=True)
        faces = indices.reshape(-1, 3)
        edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
        undirected, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        if not np.all(counts == 2) or len(np.unique(edges, axis=0)) != 2 * len(undirected):
            raise ValueError(f"Expected closed, consistently oriented CAD mesh: {part}")
        hulls = coacd.run_coacd(coacd.Mesh(vertices * .001, faces.astype(np.int32)), **PARAMETERS)
        for index, (points, indices) in enumerate(hulls):
            mesh = destination / f"{part}_{index:03}.obj"
            write_obj(mesh, np.asarray(points), np.asarray(indices))
            parts.append({"parent_shell": part, "body": row["body"],
                          "mesh": mesh.relative_to(DESIGN).as_posix(), "mesh_sha256": sha256_file(mesh)})
        print(f"{part}: {len(hulls)} hulls", flush=True)
    report = {
        "schema_version": 1, "coacd_version": version("coacd"), "parameters": PARAMETERS,
        "source_hashes": {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in sorted(sources)},
        "parts": parts,
        "scope": "Approximate convex pieces from installed shell geometry, in neutral world meters.",
    }
    (DESIGN / "torso-collision-hulls.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    main()
