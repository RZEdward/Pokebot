"""Uniform-density geometric moments of a closed, consistently oriented mesh.

Inputs must already be free of self-intersections and overlapping solid regions.
The indexed topology checks here do not prove that geometric precondition.
Output units follow input coordinates: volume L^3 and unit-density inertia L^5.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class GeometricMoments:
    volume: float
    center: np.ndarray
    inertia_at_center: np.ndarray


def closed_mesh_moments(vertices, faces) -> GeometricMoments:
    """Integrate signed tetrahedra around a local origin, retaining cavity signs."""
    points = np.asarray(vertices, dtype=float)
    indices = np.asarray(faces)
    if (points.ndim != 2 or points.shape[1] != 3 or len(points) < 4
            or not np.isfinite(points).all()):
        raise ValueError('Expected finite Nx3 vertices')
    if (indices.ndim != 2 or indices.shape[1] != 3 or len(indices) < 4
            or not np.issubdtype(indices.dtype, np.integer)
            or indices.min() < 0 or indices.max() >= len(points)):
        raise ValueError('Expected integer triangle indices within the vertex array')
    edges = np.concatenate((indices[:, [0, 1]], indices[:, [1, 2]], indices[:, [2, 0]]))
    _, inverse, counts = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True)
    orientation = np.bincount(inverse, weights=np.where(edges[:, 0] < edges[:, 1], 1, -1))
    if not np.all(counts == 2) or not np.all(orientation == 0):
        raise ValueError('Mesh must be indexed closed with opposite edge winding')
    origin = (points.min(axis=0)+points.max(axis=0))/2
    triangles = points[indices]-origin
    a, b, c = triangles.transpose(1, 0, 2)
    if np.any(np.linalg.norm(np.cross(b-a, c-a), axis=1) == 0):
        raise ValueError('Degenerate triangle')
    signed = np.einsum('ij,ij->i', a, np.cross(b, c))/6
    volume = float(signed.sum())
    if not np.isfinite(volume) or volume <= 0:
        raise ValueError('Expected positive oriented material volume')
    sums = triangles.sum(axis=1)
    center = np.einsum('f,fi->i', signed, sums)/(4*volume)
    second = (np.einsum('f,fi,fj->ij', signed, sums, sums)
              + np.einsum('f,fki,fkj->ij', signed, triangles, triangles))/20
    second -= volume*np.outer(center, center)
    inertia = np.trace(second)*np.eye(3)-second
    if not np.isfinite(inertia).all() or np.linalg.eigvalsh(inertia).min() <= 0:
        raise ValueError('Non-positive or non-finite material inertia')
    return GeometricMoments(volume, center+origin, inertia)
