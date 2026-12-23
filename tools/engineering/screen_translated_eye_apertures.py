"""Check whether dark-artwork openings can clear the nominal wide-camera rays."""

import json
from pathlib import Path

import numpy as np
from verify_eye_shell_ray_clearance import DESIGN, ROOT, ideal_ray_families, read, triangles

from robot_twin.engineering.model_bundle import sha256_file
from robot_twin.engineering.optics import first_triangle_hits

OUTPUT = DESIGN / "translated-eye-aperture-ray-screen.json"


def main():
    sources = {Path(__file__), Path(__file__).with_name("verify_eye_shell_ray_clearance.py"),
               ROOT / "src/robot_twin/engineering/optics.py"}
    artwork = read("eye-opening-artwork-projection.json", sources)
    spec = read("eye-camera-cartridge-spec.json", sources)
    hatch = read("torso-battery-hatch-validation.json", sources)
    shell = next(row for row in hatch["parts"] if row["id"] == "upper_torso_shell_opened")
    faces = triangles(DESIGN / shell["mesh"], shell["mesh_sha256"], sources)
    field = read("eye-camera-aperture-screen.json", sources)["field_of_view_degrees"]
    families = ideal_ray_families(field["horizontal"], field["vertical"], field["diagonal"])
    nominal = spec["ray_screen"]
    pupil_x = nominal["camera_package_front_mm"] - nominal["assumed_pupil_recess_behind_package_front_mm"]
    cases = {}
    for side, settings in spec["sides"].items():
        rows = []
        for size in artwork["cases"][side]["translation_screen"]["aperture_sizes"]:
            radii = np.asarray(size["radii_yz_mm"])
            for aperture in size["best_fully_covered_candidates"]:
                if aperture["dark_samples_inside_opening"] != aperture["opening_samples"]:
                    continue
                yz = np.asarray(settings["camera_center_mm"][1:]) + aperture["offset_yz_mm"]
                origin = np.r_[pupil_x, yz]
                # Test both ends of the shell crossing. The last hit can be much
                # farther out than the inner wall and determines the required radius.
                families_report = {}
                for name, directions in families.items():
                    distance, indices, _ = first_triangle_hits(origin, directions, faces)
                    hits = indices >= 0
                    radial = (distance[hits, None] * directions[hits, 1:]) / radii
                    ratios = np.linalg.norm(radial, axis=1)
                    reverse_distance, reverse_indices, _ = first_triangle_hits(
                        origin + 400 * directions, -directions, faces,
                    )
                    final_distance = 400 - reverse_distance
                    final_hits = (reverse_indices >= 0) & (final_distance > 0)
                    final_radial = (final_distance[final_hits, None] * directions[final_hits, 1:]) / radii
                    final_ratios = np.linalg.norm(final_radial, axis=1)
                    final_x = origin[0] + final_distance[final_hits] * directions[final_hits, 0]
                    center_index = 0 if name == "diagonal_bound" else len(directions) // 2
                    families_report[name] = {
                        "rays": len(directions),
                        "uncut_shell_hits": int(hits.sum()),
                        "first_hits_outside_ellipse": int(np.count_nonzero(ratios > 1)),
                        "max_normalized_hit_radius": float(ratios.max()) if len(ratios) else None,
                        "last_hits_outside_ellipse": int(np.count_nonzero(final_ratios > 1)),
                        "last_forward_hits": int(final_hits.sum()),
                        "max_normalized_last_hit_radius": float(final_ratios.max()) if len(final_ratios) else None,
                        "last_hit_x_range_mm": [float(final_x.min()), float(final_x.max())] if len(final_x) else None,
                        "centerline_first_hit_mm": float(distance[center_index]) if hits[center_index] else None,
                    }
                center_gap = families_report["diagonal_bound"]["centerline_first_hit_mm"]
                rows.append({
                    "radii_yz_mm": radii.tolist(), "offset_yz_mm": aperture["offset_yz_mm"],
                    "assumed_pupil_mm": origin.tolist(), "families": families_report,
                    "nominal_package_front_clears_uncut_inner_wall": (
                        center_gap is not None
                        and center_gap >= nominal["assumed_pupil_recess_behind_package_front_mm"]
                    ),
                    "shell_crossing_screen_passed": all(
                        row["uncut_shell_hits"] == row["last_forward_hits"] == row["rays"]
                        and row["first_hits_outside_ellipse"] == row["last_hits_outside_ellipse"] == 0
                        for row in families_report.values()
                    ),
                })
        cases[side] = rows
    report = {
        "schema_version": 1, "optical_qualification": False,
        "source_hashes": {p.relative_to(ROOT).as_posix(): sha256_file(p) for p in sorted(sources)},
        "cases": cases,
        "limits": [
            "Moves the nominal optical pupil laterally with the aperture and holds its depth and axis fixed.",
            "First and last intersections with the uncut shell. A finite physical cut and window still need CAD verification.",
            "A clear geometry sample does not qualify camera, mount, window, field of view, or cable.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({side: {"screened": len(rows),
                            "ray_only_passes": sum(row["shell_crossing_screen_passed"] for row in rows),
                            "passes_with_centerline_package_room": sum(
                                row["shell_crossing_screen_passed"]
                                and row["nominal_package_front_clears_uncut_inner_wall"] for row in rows
                            )}
                      for side, rows in cases.items()}))


if __name__ == "__main__":
    main()
