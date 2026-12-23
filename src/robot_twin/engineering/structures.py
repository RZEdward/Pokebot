"""Gross-section linear-elastic screens, not joint or fabrication qualification.

Euler-Bernoulli tip-load relation: NASA Mechanical Design Reliability Monograph
https://extapps.ksc.nasa.gov/Reliability/Documents/Mechanical-Design-Reliability-Monograph.pdf
Section moments are rectangle subtraction. Holes, radii, joint slip, stress
concentrations, shear deformation, fatigue and impact contact are excluded.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


def positive_finite(value: float, name: str) -> None:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")


@dataclass(frozen=True)
class RectangularTube:
    """Tube along Z; width along X, depth along Y, all in metres."""

    width_m: float
    depth_m: float
    wall_m: float

    def __post_init__(self):
        for name in ("width_m", "depth_m", "wall_m"):
            positive_finite(getattr(self, name), name)
        if 2 * self.wall_m >= min(self.width_m, self.depth_m):
            raise ValueError("Tube must have a positive inner cavity")

    @property
    def area_m2(self) -> float:
        b, h, t = self.width_m, self.depth_m, self.wall_m
        return b * h - (b - 2 * t) * (h - 2 * t)

    @property
    def second_moments_m4(self) -> tuple[float, float]:
        b, h, t = self.width_m, self.depth_m, self.wall_m
        return (
            (b * h**3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12,
            (h * b**3 - (h - 2 * t) * (b - 2 * t) ** 3) / 12,
        )


def cantilever_screen(
    section: RectangularTube,
    length_m: float,
    force_xyz_n: tuple[float, float, float],
    youngs_modulus_pa: float,
) -> dict[str, float]:
    """Ideal fixed-free uniform tube with end load; +Fz denotes compression.

    Max stress is a gross-section corner bound. It is not the local stress at
    fasteners/carriers, and cannot establish a factor of safety for the assembly.
    """
    positive_finite(length_m, "length_m")
    positive_finite(youngs_modulus_pa, "youngs_modulus_pa")
    if len(force_xyz_n) != 3 or not all(math.isfinite(f) for f in force_xyz_n):
        raise ValueError("force_xyz_n must contain three finite forces")
    fx, fy, fz = force_xyz_n
    ix, iy = section.second_moments_m4
    axial = fz / section.area_m2
    bending = abs(fx) * length_m * section.width_m / (2 * iy) + abs(
        fy
    ) * length_m * section.depth_m / (2 * ix)
    return {
        "axial_stress_pa": axial,
        "max_absolute_corner_stress_pa": abs(axial) + bending,
        "tip_deflection_x_m": fx * length_m**3 / (3 * youngs_modulus_pa * iy),
        "tip_deflection_y_m": fy * length_m**3 / (3 * youngs_modulus_pa * ix),
    }


def gravity_moment_nm(
    mass_kg: float, horizontal_arm_m: float, support_fraction: float, gravity_m_s2: float = 9.80665
) -> float:
    """Point-resultant gravity moment; not inverse dynamics or a gait model."""
    positive_finite(mass_kg, "mass_kg")
    positive_finite(gravity_m_s2, "gravity_m_s2")
    if not math.isfinite(horizontal_arm_m) or not 0 < support_fraction <= 1:
        raise ValueError("Invalid horizontal arm or support fraction")
    return mass_kg * gravity_m_s2 * horizontal_arm_m * support_fraction
