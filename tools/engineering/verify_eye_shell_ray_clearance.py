"""Compare geometric ray obstruction before and after the native eye cuts."""

import json
from pathlib import Path

import numpy as np

from robot_twin.engineering.model_bundle import sha256_file
from robot_twin.engineering.optics import first_triangle_hits

ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "design/appearance-v1"
OUTPUT = DESIGN / "eye-shell-ray-clearance.json"
STL_FACE = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attribute", "<u2")])


def read(name, sources):
    path = DESIGN / name
    sources.add(path)
    return json.loads(path.read_text(encoding="utf-8"))


def triangles(mesh, expected, sources):
    if sha256_file(mesh) != expected:
        raise ValueError(f"Stale tessellation {mesh}")
    sources.add(mesh)
    data = mesh.read_bytes()
    count = int.from_bytes(data[80:84], byteorder="little")
    if len(data) != 84 + STL_FACE.itemsize * count:
        raise ValueError(f"Unexpected STL format: {mesh}")
    return np.frombuffer(data, dtype=STL_FACE, offset=84)["vertices"].astype(float)


def ideal_ray_families(horizontal_deg, vertical_deg, diagonal_deg):
    u, v = np.meshgrid(np.linspace(-1., 1., 31), np.linspace(-1., 1., 21))
    rectangle = np.stack(
        (np.ones_like(u), u * np.tan(np.deg2rad(horizontal_deg / 2)),
         v * np.tan(np.deg2rad(vertical_deg / 2))),
        axis=-1,
    ).reshape(-1, 3)
    rectangle /= np.linalg.norm(rectangle, axis=1)[:, None]
    theta, phi = np.meshgrid(
        np.deg2rad(np.linspace(3., diagonal_deg / 2, 20)), np.linspace(0, 2 * np.pi, 36, endpoint=False),
    )
    cone = np.stack((np.cos(theta), np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi)), axis=-1)
    return {"rectilinear": rectangle, "diagonal_bound": np.vstack(([1., 0., 0.], cone.reshape(-1, 3)))}


def obstruction(origin, directions, faces):
    distance, index, _ = first_triangle_hits(origin, directions, faces)
    hits = index >= 0
    points = origin + distance[hits, None] * directions[hits]
    return {
        "blocked_rays": int(hits.sum()),
        "first_hit_bounds_mm": (
            [points.min(axis=0).tolist(), points.max(axis=0).tolist()] if len(points) else None
        ),
    }


def main():
    sources = {Path(__file__), ROOT / "src/robot_twin/engineering/optics.py"}
    old = read("torso-battery-hatch-validation.json", sources)
    new = read("eye-cartridge-shell-fit-validation.json", sources)
    spec = read("eye-camera-cartridge-spec.json", sources)
    screen = read("eye-camera-aperture-screen.json", sources)
    before = next(part for part in old["parts"] if part["id"] == "upper_torso_shell_opened")
    uncut = triangles(DESIGN / before["mesh"], before["mesh_sha256"], sources)
    opened = triangles(ROOT / new["opened_shell_mesh"], new["opened_shell_mesh_sha256"], sources)
    field = screen["field_of_view_degrees"]
    directions = ideal_ray_families(field["horizontal"], field["vertical"], field["diagonal"])
    params = spec["ray_screen"]
    pupil_x = params["camera_package_front_mm"] - params["assumed_pupil_recess_behind_package_front_mm"]
    cases = {}
    for side, settings in spec["sides"].items():
        _, y, z = settings["camera_center_mm"]
        origin = np.array([pupil_x, y, z])
        cases[side] = {
            name: {
                "origin_mm": origin.tolist(), "rays": len(rays),
                "before": obstruction(origin, rays, uncut),
                "after": obstruction(origin, rays, opened),
            }
            for name, rays in directions.items()
        }
    result = {
        "schema_version": 1, "optical_qualification": False,
        "source_hashes": {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in sorted(sources)},
        "cases": cases,
        "all_sampled_shell_rays_clear": all(
            not row["after"]["blocked_rays"] for side in cases.values() for row in side.values()
        ),
        "limits": [
            "Measures shell obstruction only using tessellated CAD, ideal rays, and the assumed pupil.",
            "The window, artwork, camera mount, cables, transmission, refraction and image quality are excluded.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"passed": result["all_sampled_shell_rays_clear"], "cases": cases}))


if __name__ == "__main__":
    main()
