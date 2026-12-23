"""Geometric screens for concentric joint covers, not structural qualification."""

import numpy as np
from scipy.optimize import least_squares


def fit_sphere(points, *, fixed_center=None):
    """Fit radial least-squares residuals to uniformly supplied surface samples.

    Samples are not implicitly area weighted. A fixed centre tests whether an
    existing mechanical datum is compatible with the sampled appearance.
    """
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) < 4 or not np.isfinite(points).all():
        raise ValueError('Expected at least four finite 3D points')
    if fixed_center is None:
        origin = points.mean(axis=0)
        shifted = points-origin
        matrix = np.column_stack((2*shifted, np.ones(len(points))))
        if np.linalg.matrix_rank(matrix) != 4:
            raise ValueError('Free sphere fit requires non-coplanar samples')
        initial = np.linalg.lstsq(matrix, np.square(shifted).sum(axis=1), rcond=None)[0][:3]
        result = least_squares(lambda c: np.linalg.norm(shifted-c, axis=1)
                               - np.linalg.norm(shifted-c, axis=1).mean(), initial,
                               xtol=1e-12, ftol=1e-12, gtol=1e-12)
        if not result.success:
            raise ValueError('Sphere fit did not converge')
        center = result.x+origin
    else:
        center = np.asarray(fixed_center, dtype=float)
        if center.shape != (3,) or not np.isfinite(center).all():
            raise ValueError('Expected a finite 3D fixed centre')
    distances = np.linalg.norm(points-center, axis=1)
    radius = float(distances.mean())
    if radius <= 0:
        raise ValueError('Sphere radius must be positive')
    return center, radius, distances-radius


def aperture_margin_degrees(axis, neck_directions, *, opening_half_angle_degrees, neck_half_angle_degrees):
    """Angular gap between a radial neck cone and a circular socket opening.

    This is exact for ideal cones about one common centre. It does not screen
    an arbitrary limb, cable, support, cover edge, pinch point or tolerance.
    Positive values mean cone containment, not whole-joint clearance.
    """
    axis = np.asarray(axis, dtype=float)
    directions = np.asarray(neck_directions, dtype=float)
    if (axis.shape != (3,) or directions.ndim != 2 or directions.shape[1] != 3
            or not np.isfinite(axis).all() or not np.isfinite(directions).all()
            or np.linalg.norm(axis) == 0 or np.any(np.linalg.norm(directions, axis=1) == 0)
            or not 0 < opening_half_angle_degrees < 180 or not 0 <= neck_half_angle_degrees < 90):
        raise ValueError('Expected finite nonzero directions and valid cone angles')
    cosines = directions @ (axis/np.linalg.norm(axis))/np.linalg.norm(directions, axis=1)
    angles = np.rad2deg(np.arccos(np.clip(cosines, -1., 1.)))
    return opening_half_angle_degrees-neck_half_angle_degrees-angles
