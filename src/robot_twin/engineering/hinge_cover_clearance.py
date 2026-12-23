"""Continuous nominal clearance from opposed hinge-cover support planes.

In the hinge Y/Z section, establish fixed bounds y<=p, y+b*z<=-a,
and moving bounds y>=d, y-b*z>=a, with C=d-p>0. Rotate the moving
piece toward +Z. For t in [0, 2*atan(b)], the unit bisector normal
is a nonnegative combination of each piece's two support normals.

Its separation is at least f(t)=C*cos(t/2)+(2*a-C)*sin(t/2)/b.
This bound is positive and concave on the interval: f''=-f/4<0.
Therefore its minimum is attained at an endpoint, covering every
intermediate angle without treating discrete poses as a sweep proof.

The caller must establish these bounds in a common hinge frame. This
module proves neither its input geometry nor manufactured clearance.
"""

import math


def certify_relief_interval(*, plane_reservation_mm, slope, maximum_angle_rad,
                            neutral_axis_gap_mm, required_gap_mm=1., numerical_guard_mm=.001):
    inputs = (plane_reservation_mm, slope, maximum_angle_rad, neutral_axis_gap_mm,
              required_gap_mm, numerical_guard_mm)
    if any(not math.isfinite(v) or v <= 0 for v in inputs):
        raise ValueError('Relief certificate inputs must be finite and positive')
    if maximum_angle_rad >= math.pi or maximum_angle_rad > 2 * math.atan(slope) + 1e-12:
        raise ValueError('Relief planes do not cover the requested angle')
    half = maximum_angle_rad / 2
    axial_coefficient = math.cos(half) - math.sin(half) / slope
    plane_coefficient = math.sin(half) / slope
    end_gap = axial_coefficient * neutral_axis_gap_mm + 2 * plane_coefficient * plane_reservation_mm
    lower = min(neutral_axis_gap_mm, end_gap) - numerical_guard_mm
    return {'certified': lower >= required_gap_mm,
            'method': 'Positive bisector support bound; concavity establishes minimum at interval endpoints',
            'angle_interval_rad': [0., maximum_angle_rad],
            'endpoint_gap_lower_bounds_mm': [neutral_axis_gap_mm, end_gap],
            'gap_lower_bound_mm': lower, 'required_gap_mm': required_gap_mm,
            'numerical_guard_mm': numerical_guard_mm}
