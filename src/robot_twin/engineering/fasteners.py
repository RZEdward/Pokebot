"""First-pass bolted-joint stress screens; not a joint qualification method."""

from __future__ import annotations

import math


def screen_two_bolt_couple(
    *,
    torque_nm: float,
    spacing_mm: float,
    nominal_bolt_diameter_mm: float,
    tube_wall_thickness_mm: float,
    arm_plate_thickness_mm: float,
    target_tube_bearing_stress_pa: float = 120e6,
) -> dict[str, float | bool]:
    """Return idealized bolt load and gross bearing/shear stresses in SI units.

    ``force_n`` is the force in each bolt for a pure two-bolt couple, T/s.
    Bearing uses the nominal bolt shank diameter, not clearance-hole diameter.
    Tube bearing is shown with either one wall taking the force or two walls
    sharing it equally. Bolt shear similarly shows single and double shear.
    The 120 MPa value is only a configurable preliminary screening target.
    """
    values = {
        "torque_nm": torque_nm,
        "spacing_mm": spacing_mm,
        "nominal_bolt_diameter_mm": nominal_bolt_diameter_mm,
        "tube_wall_thickness_mm": tube_wall_thickness_mm,
        "arm_plate_thickness_mm": arm_plate_thickness_mm,
        "target_tube_bearing_stress_pa": target_tube_bearing_stress_pa,
    }
    if any(not math.isfinite(value) or value <= 0 for value in values.values()):
        raise ValueError("all dimensions, torque and target stress must be finite and positive")

    force = torque_nm / (spacing_mm / 1000.0)
    bearing_width_m = nominal_bolt_diameter_mm / 1000
    tube_one_wall = force / (bearing_width_m * tube_wall_thickness_mm / 1000)
    tube_two_walls = tube_one_wall / 2
    arm_bearing = force / (bearing_width_m * arm_plate_thickness_mm / 1000)
    bolt_area = math.pi * (nominal_bolt_diameter_mm / 1000) ** 2 / 4
    bolt_single_shear = force / bolt_area
    return {
        "force_per_bolt_n": force,
        "tube_bearing_one_wall_pa": tube_one_wall,
        "tube_bearing_two_walls_equal_share_pa": tube_two_walls,
        "tube_bearing_one_wall_target_utilization": tube_one_wall / target_tube_bearing_stress_pa,
        "tube_bearing_one_wall_exceeds_target": tube_one_wall > target_tube_bearing_stress_pa,
        "arm_plate_bearing_pa": arm_bearing,
        "bolt_single_shear_pa": bolt_single_shear,
        "bolt_double_shear_equal_share_pa": bolt_single_shear / 2,
    }


def screen_rectangular_bolt_pattern(
    *,
    points_xz_mm: list[list[float]],
    bounds_xz_mm: tuple[float, float, float, float],
    nominal_bolt_diameter_mm: float,
    nominal_edge_ratio: float = 2.0,
    minimum_edge_ratio: float = 1.5,
    nominal_pitch_ratio: float = 4.0,
) -> dict[str, object]:
    """Compare rectangular web/tube edge and pitch distances with heuristics.

    Bounds are ``(x_min, x_max, z_min, z_max)``. Guidance ratios are
    practice-based checks and are not a complete bearing, tear-out or fatigue
    qualification.
    """
    if not math.isfinite(nominal_bolt_diameter_mm) or nominal_bolt_diameter_mm <= 0:
        raise ValueError("nominal bolt diameter must be finite and positive")
    x_min, x_max, z_min, z_max = bounds_xz_mm
    if any(not math.isfinite(value) for value in bounds_xz_mm) or x_max <= x_min or z_max <= z_min:
        raise ValueError("rectangle bounds must be finite and increasing")
    if len(points_xz_mm) != 2 or any(len(point) != 2 for point in points_xz_mm):
        raise ValueError("expected exactly two x-z bolt-center points")
    if any(not math.isfinite(value) for point in points_xz_mm for value in point):
        raise ValueError("bolt center coordinates must be finite")
    edge_distances = []
    for index, (x, z) in enumerate(points_xz_mm):
        distances = {
            "x_min_mm": x - x_min,
            "x_max_mm": x_max - x,
            "z_min_mm": z - z_min,
            "z_max_mm": z_max - z,
        }
        edge_distances.append(
            {
                "bolt_index": index,
                "distances_mm": distances,
                "ratios_to_nominal_diameter": {
                    key: value / nominal_bolt_diameter_mm for key, value in distances.items()
                },
            }
        )
    pitch = math.dist(points_xz_mm[0], points_xz_mm[1])
    min_edge = min(
        value for hole in edge_distances for value in hole["distances_mm"].values()
    )
    return {
        "bounds_xz_mm": [x_min, x_max, z_min, z_max],
        "bolt_center_spacing_mm": pitch,
        "pitch_ratio_to_nominal_diameter": pitch / nominal_bolt_diameter_mm,
        "edge_distances": edge_distances,
        "minimum_edge_distance_mm": min_edge,
        "minimum_edge_ratio_to_nominal_diameter": min_edge / nominal_bolt_diameter_mm,
        "all_edges_meet_nominal_2d_guidance": all(
            value >= nominal_edge_ratio * nominal_bolt_diameter_mm
            for hole in edge_distances
            for value in hole["distances_mm"].values()
        ),
        "all_edges_meet_minimum_1_5d_guidance": all(
            value >= minimum_edge_ratio * nominal_bolt_diameter_mm
            for hole in edge_distances
            for value in hole["distances_mm"].values()
        ),
        "pitch_meets_4d_guidance": pitch >= nominal_pitch_ratio * nominal_bolt_diameter_mm,
        "guidance_ratios": {
            "nominal_edge_diameters": nominal_edge_ratio,
            "minimum_edge_diameters": minimum_edge_ratio,
            "nominal_pitch_diameters": nominal_pitch_ratio,
        },
    }


def sleeve_compression_sensitivity(
    *, sleeve_outer_diameter_mm: float, sleeve_inner_diameter_mm: float, loads_n: list[float]
) -> dict[str, object]:
    """Compute ideal uniform axial compression stress for hypothesized sleeve loads."""
    if (
        not math.isfinite(sleeve_outer_diameter_mm)
        or not math.isfinite(sleeve_inner_diameter_mm)
        or sleeve_outer_diameter_mm <= sleeve_inner_diameter_mm
        or sleeve_inner_diameter_mm <= 0
    ):
        raise ValueError("sleeve diameters must be finite, positive, and outer > inner")
    if not loads_n or any(not math.isfinite(load) or load <= 0 for load in loads_n):
        raise ValueError("sleeve loads must be a non-empty list of finite positive values")
    area_mm2 = math.pi / 4 * (sleeve_outer_diameter_mm**2 - sleeve_inner_diameter_mm**2)
    return {
        "annular_area_mm2": area_mm2,
        "cases": [
            {"hypothetical_preload_n": load, "uniform_compression_stress_pa": load / (area_mm2 * 1e-6)}
            for load in loads_n
        ],
    }


def exposed_bolt_length_mm(*, underhead_length_mm: float, grip_stack_mm: list[float]) -> float:
    """Return bolt length remaining beyond nut after a dimensional stack estimate."""
    values = [underhead_length_mm, *grip_stack_mm]
    if any(not math.isfinite(value) or value <= 0 for value in values):
        raise ValueError("bolt length and stack dimensions must be finite and positive")
    return underhead_length_mm - sum(grip_stack_mm)
