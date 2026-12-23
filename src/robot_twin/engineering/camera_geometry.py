"""Ideal camera ray bundles and aperture-plane geometry, without lens optics."""

import math

import numpy as np


def ideal_ray_families(horizontal_deg, vertical_deg, diagonal_deg):
    """Rectilinear grid and conservative diagonal cone; neither is calibration."""
    angles = (horizontal_deg, vertical_deg, diagonal_deg)
    if any(isinstance(a, bool) or not math.isfinite(a) or not 0 < a < 180 for a in angles):
        raise ValueError('Fields of view must be finite degrees strictly between 0 and 180')
    u, v = np.meshgrid(np.linspace(-1, 1, 31), np.linspace(-1, 1, 21))
    rectangular = np.stack((np.ones_like(u), u*np.tan(np.deg2rad(horizontal_deg/2)),
                            v*np.tan(np.deg2rad(vertical_deg/2))), axis=-1).reshape(-1, 3)
    theta, phi = np.meshgrid(np.deg2rad(np.linspace(diagonal_deg/40, diagonal_deg/2, 20)),
                            np.linspace(0, 2*np.pi, 36, endpoint=False))
    cone = np.stack((np.cos(theta), np.sin(theta)*np.cos(phi), np.sin(theta)*np.sin(phi)), axis=-1).reshape(-1, 3)
    return {'rectilinear': rectangular/np.linalg.norm(rectangular, axis=1)[:, None],
            'diagonal_cone': np.vstack(([1., 0., 0.], cone))}


def intersect_plane(origin, directions, plane_point, plane_normal):
    """Return forward-hit mask and points; lengths use the input coordinate unit."""
    origin, directions, point, normal = [np.asarray(a, dtype=float)
                                         for a in (origin, directions, plane_point, plane_normal)]
    if origin.shape != (3,) or point.shape != (3,) or normal.shape != (3,) or directions.ndim != 2 or directions.shape[1] != 3:
        raise ValueError('Expected 3D origin/plane vectors and (rays,3) directions')
    if not all(np.isfinite(a).all() for a in (origin, directions, point, normal)):
        raise ValueError('Plane/ray geometry must be finite')
    if np.linalg.norm(normal) == 0 or np.any(np.linalg.norm(directions, axis=1) == 0):
        raise ValueError('Normals and ray directions must be nonzero')
    denominator = directions @ normal
    travel = np.full(len(directions), np.inf)
    np.divide(np.dot(point-origin, normal), denominator, out=travel, where=np.abs(denominator) > 1e-12*np.linalg.norm(normal)*np.linalg.norm(directions, axis=1))
    forward = np.isfinite(travel) & (travel >= 0)
    points = np.full(directions.shape, np.nan)
    points[forward] = origin + travel[forward, None]*directions[forward]
    return forward, points
