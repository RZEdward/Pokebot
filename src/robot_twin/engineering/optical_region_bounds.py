"""Conservative local-coordinate bounds for native-proven optical regions.

These functions do not prove the native region is empty. Callers must supply
that separate geometry evidence before using a containment result as clearance.
"""

import numpy as np


def _points(value):
    result = np.asarray(value, dtype=float)
    if result.ndim != 2 or result.shape[1] != 3 or not np.isfinite(result).all():
        raise ValueError('Expected finite Nx3 local points')
    return result


def _parameters(radius, axial_interval):
    limits = np.asarray(axial_interval, dtype=float)
    if (not np.isfinite(radius) or radius <= 0 or limits.shape != (2,)
            or not np.isfinite(limits).all() or limits[0] > limits[1]):
        raise ValueError('Expected a positive radius and ordered finite axial interval')
    return limits


def inside_axial_cylinder(points, *, radius, axial_interval):
    """Test a finite cylinder whose axis is local X; its boundary is included."""
    points = _points(points)
    lower, upper = _parameters(radius, axial_interval)
    return ((points[:, 0] >= lower) & (points[:, 0] <= upper)
            & (np.linalg.norm(points[:, 1:], axis=1) <= radius))


def aperture_slab_contains_segment(origins, endpoints, *, radius, axial_interval):
    """Certify that each segment avoids opaque material outside a tube in a slab.

    All potential opaque material must lie in the supplied axial interval and
    the radius must describe a separately proven material-free through-hole.
    Within the slab, convexity makes the maximum radial distance occur at a
    clipped segment endpoint. A false result is inconclusive, not a collision.
    Reversed and axis-parallel segments are supported.
    """
    endpoints = _points(endpoints)
    origins = np.asarray(origins, dtype=float)
    if origins.shape == (3,):
        origins = np.broadcast_to(origins, endpoints.shape)
    origins = _points(origins)
    if origins.shape != endpoints.shape:
        raise ValueError('Origin and endpoint counts differ')
    lower, upper = _parameters(radius, axial_interval)
    delta = endpoints-origins
    parallel = delta[:, 0] == 0
    first, last = np.zeros(len(endpoints)), np.ones(len(endpoints))
    active = ~parallel
    a = (lower-origins[active, 0])/delta[active, 0]
    b = (upper-origins[active, 0])/delta[active, 0]
    first[active] = np.maximum(0., np.minimum(a, b))
    last[active] = np.minimum(1., np.maximum(a, b))
    absent = (first > last) | (parallel & ((origins[:, 0] < lower) | (origins[:, 0] > upper)))
    front = origins+first[:, None]*delta
    rear = origins+last[:, None]*delta
    contained = ((np.linalg.norm(front[:, 1:], axis=1) <= radius)
                 & (np.linalg.norm(rear[:, 1:], axis=1) <= radius))
    return absent | contained
