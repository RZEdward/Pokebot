"""Bounded-memory distances to triangle surfaces, independent of mesh sampling."""

import numpy as np
from scipy.spatial import cKDTree


def point_mesh_distances(points, triangles, *, batch_size=32):
    """Minimum point-to-triangle distance, including edges and collapsed faces.

    This is exact for the supplied planar triangles up to floating-point
    arithmetic. Sampling points on a curved CAD surface does not turn it into
    a continuous Hausdorff certificate for that CAD surface.
    """
    points, triangles = np.asarray(points, dtype=float), np.asarray(triangles, dtype=float)
    if points.ndim != 2 or points.shape[1:] != (3,):
        raise ValueError('points must have shape (points, 3)')
    if triangles.ndim != 3 or triangles.shape[1:] != (3, 3):
        raise ValueError('triangles must have shape (triangles, 3, 3)')
    if not np.isfinite(points).all() or not np.isfinite(triangles).all():
        raise ValueError('geometry must be finite')
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError('batch_size must be a positive integer')
    distances = np.full(len(points), np.inf)
    if not len(triangles):
        return distances
    centers = triangles.mean(axis=1)
    radii = np.linalg.norm(triangles-centers[:, None, :], axis=2).max(axis=1)
    # A nearest vertex is a valid upper bound. A triangle can improve it
    # only if center distance <= bound + its enclosing-sphere radius.
    # Radius buckets avoid a single large cap defeating spatial pruning.
    vertex_tree = cKDTree(triangles.reshape(-1, 3))
    buckets = np.ceil(np.log2(np.maximum(radii, np.finfo(float).tiny)))
    groups = []
    for bucket in np.unique(buckets):
        ids = np.flatnonzero(buckets == bucket)
        groups.append((ids, cKDTree(centers[ids]), float(radii[ids].max())))
    for start in range(0, len(points), batch_size):
        batch = points[start:start+batch_size]
        upper = vertex_tree.query(batch)[0]
        rows, identifiers = [], []
        for ids, tree, radius in groups:
            candidates = tree.query_ball_point(batch, np.nextafter(upper+radius, np.inf))
            for row, choices in enumerate(candidates):
                rows.extend([row]*len(choices))
                identifiers.extend(ids[choices])
        rows, identifiers = np.asarray(rows, dtype=int), np.asarray(identifiers, dtype=int)
        a, b, c = np.moveaxis(triangles[identifiers], 1, 0)
        query = batch[rows]
        e0, e1, delta = b-a, c-a, query-a
        # Cross products avoid catastrophic cancellation of the Gram
        # determinant for a valid long, thin triangle. Do not discard its
        # interior merely because its aspect ratio is small.
        normal = np.cross(e0, e1)
        norm2 = np.einsum('ti,ti->t', normal, normal)
        valid = norm2 > 0
        height = np.zeros(len(delta))
        np.divide(np.einsum('ti,ti->t', delta, normal), norm2, out=height, where=valid)
        projection = query-height[:, None]*normal
        inside = valid.copy()
        for first, second in ((a, b), (b, c), (c, a)):
            side = np.einsum('ti,ti->t', np.cross(second-first, query-first), normal)
            inside &= side >= 0
        squared = np.where(inside, np.sum((query-projection)**2, axis=1), np.inf)
        for first, second in ((a, b), (b, c), (c, a)):
            edge = second-first
            length2 = np.einsum('ti,ti->t', edge, edge)
            fraction = np.zeros(len(delta))
            np.divide(np.einsum('ti,ti->t', query-first, edge), length2, out=fraction, where=length2 > 0)
            closest = first+np.clip(fraction, 0, 1)[:, None]*edge
            squared = np.minimum(squared, np.sum((query-closest)**2, axis=1))
        best = upper**2
        np.minimum.at(best, rows, squared)
        distances[start:start+len(batch)] = np.sqrt(best)
    return distances
