"""Bounded-memory geometric ray queries for aperture studies, without refraction."""

from __future__ import annotations

import math

import numpy as np


def first_triangle_hits(origins, directions, triangles, *, batch_size=32, min_distance=1e-8):
    """Return distance, triangle ID and barycentric weights for each first hit.

    Lengths use the input coordinate unit. Directions are normalized; hits are
    double-sided. Misses have distance infinity, ID -1 and NaN weights. This is
    geometry only, with no lens distortion, transmission or refraction model.
    """
    directions = np.asarray(directions, dtype=float)
    origins = np.asarray(origins, dtype=float)
    triangles = np.asarray(triangles, dtype=float)
    if directions.ndim != 2 or directions.shape[1] != 3:
        raise ValueError("directions must have shape (rays, 3)")
    if origins.shape == (3,):
        origins = np.broadcast_to(origins, directions.shape)
    if origins.shape != directions.shape:
        raise ValueError("origins must have shape (3,) or match directions")
    if triangles.ndim != 3 or triangles.shape[1:] != (3, 3):
        raise ValueError("triangles must have shape (triangles, 3, 3)")
    if not all(np.isfinite(array).all() for array in (origins, directions, triangles)):
        raise ValueError("ray geometry must be finite")
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    if isinstance(min_distance, bool) or not math.isfinite(min_distance) or min_distance < 0:
        raise ValueError("min_distance must be finite and nonnegative")
    lengths = np.linalg.norm(directions, axis=1)
    if np.any(lengths == 0):
        raise ValueError("ray directions must be nonzero")
    directions = directions / lengths[:, None]
    distances = np.full(len(directions), np.inf)
    identifiers = np.full(len(directions), -1, dtype=int)
    weights = np.full((len(directions), 3), np.nan)
    if not len(triangles):
        return distances, identifiers, weights
    anchors = triangles[:, 0]
    edge1, edge2 = triangles[:, 1] - anchors, triangles[:, 2] - anchors
    scale = np.linalg.norm(edge1, axis=1) * np.linalg.norm(edge2, axis=1)
    area2 = np.linalg.norm(np.cross(edge1, edge2), axis=1)
    if np.any((scale == 0) | (area2 <= 1e-12 * scale)):
        raise ValueError("degenerate triangle in aperture geometry")
    for start in range(0, len(directions), batch_size):
        stop = min(start + batch_size, len(directions))
        rays = directions[start:stop]
        cross = np.cross(rays[:, None, :], edge2[None, :, :])
        determinant = np.einsum("tj,btj->bt", edge1, cross)
        valid = np.abs(determinant) > 1e-12 * scale
        inverse = np.zeros_like(determinant)
        np.divide(1, determinant, out=inverse, where=valid)
        delta = origins[start:stop, None, :] - anchors[None, :, :]
        u = np.einsum("btj,btj->bt", delta, cross) * inverse
        q = np.cross(delta, edge1[None, :, :])
        v = np.einsum("bj,btj->bt", rays, q) * inverse
        distance = np.einsum("tj,btj->bt", edge2, q) * inverse
        valid &= (u >= -1e-10) & (v >= -1e-10) & (u + v <= 1 + 1e-10) & (distance > min_distance)
        distance = np.where(valid, distance, np.inf)
        best = np.argmin(distance, axis=1)
        rows = np.arange(stop - start)
        found = np.isfinite(distance[rows, best])
        distances[start:stop] = distance[rows, best]
        identifiers[start:stop] = np.where(found, best, -1)
        chosen_u, chosen_v = u[rows, best], v[rows, best]
        weights[start:stop] = np.where(
            found[:, None], np.column_stack((1 - chosen_u - chosen_v, chosen_u, chosen_v)), np.nan
        )
    return distances, identifiers, weights
