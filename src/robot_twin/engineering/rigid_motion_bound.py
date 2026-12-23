"""Conservative point displacement for a chain of revolute joints.

Radii must bound every material point's distance to each joint throughout the
interval. Summing individual chord bounds follows by telescoping one joint at
a time. This is not a collision check or an estimate of elastic deformation.
"""

import math


def revolute_displacement_bound_mm(radii_mm, maximum_angle_changes_rad):
    if len(radii_mm) != len(maximum_angle_changes_rad):
        raise ValueError('One radius is required per angle change')
    result = 0.
    for radius, angle in zip(radii_mm, maximum_angle_changes_rad, strict=True):
        if not math.isfinite(radius) or radius < 0 or not math.isfinite(angle) or angle < 0:
            raise ValueError('Finite nonnegative radii and angle changes required')
        # An interval wider than pi can include antipodal points; never let
        # sine reduce that bound again as the requested interval grows.
        result += 2 * radius * math.sin(min(angle, math.pi) / 2)
    return result
