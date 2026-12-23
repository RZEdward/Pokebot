"""Checked primitive containment for monotone native CSG cut revisions.

Only parallel, identically oriented full circular cylinders are supported.
No fuzzy positional allowance is used to turn a negative margin into a pass.
The caller must verify that these descriptors are the actual native primitives
and that both cuts have the same base and corresponding union of cutters.
"""

import math


def cylinder_containment(outer, inner):
    def read(record):
        radius, height = float(record['radius_mm']), float(record['height_mm'])
        base, axis = tuple(record['base_world_mm']), tuple(record['axis_world'])
        if (len(base) != 3 or len(axis) != 3 or radius <= 0 or height <= 0
                or not all(math.isfinite(v) for v in (*base, *axis, radius, height))
                or record.get('angle_degrees', 360) != 360):
            raise ValueError('Expected finite full circular cylinders')
        length = math.hypot(*axis)
        if not math.isfinite(length) or length <= 1e-12:
            raise ValueError('Zero cylinder axis')
        return radius, height, base, tuple(v/length for v in axis)

    outer_radius, outer_height, outer_base, outer_axis = read(outer)
    inner_radius, inner_height, inner_base, inner_axis = read(inner)
    if outer_axis != inner_axis:
        return {'contained': False, 'method': 'unsupported_differing_axes'}
    delta = tuple(a-b for a, b in zip(inner_base, outer_base, strict=True))
    if not all(math.isfinite(v) for v in delta):
        raise ValueError('Cylinder coordinate range exceeds finite arithmetic')
    start = sum(a*b for a, b in zip(delta, outer_axis, strict=True))
    perpendicular = math.hypot(*(d-start*a for d, a in zip(delta, outer_axis, strict=True)))
    radial_margin = outer_radius-inner_radius-perpendicular
    end_margin = outer_height-start-inner_height
    return {'contained': radial_margin >= 0 and start >= 0 and end_margin >= 0,
            'method': 'parallel_circular_cross_sections_and_axial_intervals',
            'radial_containment_margin_mm': radial_margin,
            'axial_start_margin_mm': start, 'axial_end_margin_mm': end_margin,
            'perpendicular_axis_offset_mm': perpendicular,
            'negative_margin_waiver_mm': 0.}
