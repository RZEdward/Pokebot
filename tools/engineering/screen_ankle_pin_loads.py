"""Screen nominal double-shear ankle pin sections using the saved rod loads."""

import json
import math
from pathlib import Path

from robot_twin.engineering.model_bundle import sha256_file

ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "design/appearance-v1"
ROUTE = DESIGN / "ankle-fixed-motor-rod-route-validation.json"
PACKAGE = DESIGN / "ankle-rod-end-package-validation.json"
OUTPUT = DESIGN / "ankle-pin-static-screen.json"
ROD_END_CATALOG = "https://www.aurorabearing.com/wp-content/uploads/2024/02/DES16907_319_Catalog_Updates_HighRes.pdf"
RING_CATALOG = "https://www.rotorclip.com/product/sh-25/"

# Both catalog rod ends have nominal 0.250 in bores. The smaller pin dimension
# is a study value. A supplier fit and running clearance are still required.
PIN_DIAMETER_MM = 6.33
ENDS = {
    "crank": {"bearing": "AM-4", "ball_width_mm": 9.53, "fork_cheek_mm": 3., "side_gap_mm": .6},
    "foot": {"bearing": "HXAM-4T", "ball_width_mm": 15.0622, "fork_cheek_mm": 4., "side_gap_mm": .7},
}


def section_screen(force_n, end):
    width, cheek, gap = (end[key] for key in ("ball_width_mm", "fork_cheek_mm", "side_gap_mm"))
    diameter = PIN_DIAMETER_MM
    support_span = width + 2 * gap + cheek
    area = math.pi * diameter**2 / 4
    section_modulus = math.pi * diameter**3 / 32
    uniform_moment = force_n * (2 * support_span - width) / 8
    point_moment = force_n * support_span / 4
    shear = force_n / (2 * area)
    point_bending = point_moment / section_modulus
    return {
        "load_n": force_n,
        "pin_diameter_mm": diameter,
        "nominal_fork_outer_span_mm": width + 2 * gap + 2 * cheek,
        "support_center_span_mm": support_span,
        "average_double_shear_mpa": shear,
        "average_projected_cheek_pressure_mpa": force_n / (2 * diameter * cheek),
        "central_distributed_load_bending_mpa": uniform_moment / section_modulus,
        "central_point_load_bending_mpa": point_bending,
        "point_bending_and_average_shear_screen_mpa": math.hypot(point_bending, math.sqrt(3) * shear),
    }


def main():
    route = json.loads(ROUTE.read_text(encoding="utf-8"))
    package = json.loads(PACKAGE.read_text(encoding="utf-8"))
    if not route["transmission_analysis"]["summary"]["full_grid_closure"]:
        raise ValueError("Need a closed linkage before screening pin loads")
    forces = route["transmission_analysis"]["summary"]["maximum_rod_force_abs_N_over_declared_torque_cases"]
    package_forces = [row["illustrative_max_rod_force_n"] for row in package["mass_and_load_screen"]]
    if len(forces) != 2 or forces != package_forces or any(not math.isfinite(x) or x <= 0 for x in forces):
        raise ValueError("Rod package and transmission load cases differ")
    sources = {Path(__file__), ROUTE, PACKAGE, ROOT / "tools/cad/cad_ankle_transmission.py"}
    screen = {
        "schema_version": 1, "status": "NOMINAL_SECTION_SCREEN",
        "source_hashes": {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in sorted(sources)},
        "manufacturer_references": {"rod_ends": ROD_END_CATALOG, "quarter_inch_ring": RING_CATALOG},
        "loads": {
            f"rod_{index}_{joint}": {**end, **section_screen(force, end)}
            for index, force in enumerate(forces, start=1) for joint, end in ENDS.items()
        },
        "limits": [
            "These are illustrative peak linkage forces, with centered load and ideal support at cheek centers.",
            "The combined stress is a screening index using maximum bending and average section shear.",
            (
                "A retaining-ring groove belongs outside the loaded cheek span. Groove fatigue, pin fit, "
                "bending deflection, wear, service access, impact and the material condition remain unqualified."
            ),
        ],
    }
    OUTPUT.write_text(json.dumps(screen, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(screen["loads"]))


if __name__ == "__main__":
    main()
