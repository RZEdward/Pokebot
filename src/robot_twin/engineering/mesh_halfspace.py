"""Clip triangle surfaces while interpolating UVs and rigid-link influences.

This operation leaves an open boundary. It does not build a physical cap or
certify the input mesh's topology, volume, winding or self-intersections.
"""

import numpy as np


def clip_mesh_halfspace(vertices, faces, normal, offset, *, attributes=None):
    """Retain dot(normal, position) <= offset; preserve original vertex IDs.

    Intersections on a shared indexed edge reuse one appended vertex. UV seams
    intentionally remain distinct when the input uses distinct vertex IDs.
    Attribute arrays have shape (vertex_count, ...), and interpolate linearly.
    """
    points, indices = np.asarray(vertices, dtype=float), np.asarray(faces)
    axis = np.asarray(normal, dtype=float)
    if (points.ndim != 2 or points.shape[1:] != (3,) or not np.isfinite(points).all()
            or axis.shape != (3,) or not np.isfinite(axis).all()
            or np.linalg.norm(axis) == 0 or not np.isfinite(offset)):
        raise ValueError('Expected finite positions and a nonzero finite clipping plane')
    if (indices.ndim != 2 or indices.shape[1:] != (3,) or not np.issubdtype(indices.dtype, np.integer)
            or (len(indices) and (indices.min() < 0 or indices.max() >= len(points)))):
        raise ValueError('Expected triangle indices within the vertex array')
    arrays = {name: np.asarray(value, dtype=float) for name, value in (attributes or {}).items()}
    if any(a.ndim < 1 or len(a) != len(points) or not np.isfinite(a).all() for a in arrays.values()):
        raise ValueError('Attributes must be finite with one entry per vertex')
    signed = points@axis-float(offset)
    out_points = list(points.copy())
    out_attributes = {name: list(a.copy()) for name, a in arrays.items()}
    cache, triangles = {}, []

    def crossing(first, second):
        if signed[first] == 0:
            return int(first)
        if signed[second] == 0:
            return int(second)
        a, b = sorted((int(first), int(second)))
        if (a, b) not in cache:
            fraction = signed[a]/(signed[a]-signed[b])
            cache[a, b] = len(out_points)
            out_points.append(points[a]+fraction*(points[b]-points[a]))
            for name, array in arrays.items():
                out_attributes[name].append(array[a]+fraction*(array[b]-array[a]))
        return cache[a, b]

    for triangle in indices:
        if np.all(signed[triangle] <= 0):
            triangles.append(triangle.tolist())
            continue
        polygon = []
        for first, second in zip(triangle, np.roll(triangle, -1), strict=True):
            if signed[first] <= 0:
                polygon.append(int(first))
            if (signed[first] < 0 and signed[second] > 0) or (signed[first] > 0 and signed[second] < 0):
                polygon.append(crossing(first, second))
        polygon = [index for i, index in enumerate(polygon) if i == 0 or index != polygon[i-1]]
        if len(polygon) > 1 and polygon[0] == polygon[-1]:
            polygon.pop()
        for i in range(1, len(polygon)-1):
            face = [polygon[0], polygon[i], polygon[i+1]]
            a, b, c = (out_points[index] for index in face)
            if len(set(face)) == 3 and np.linalg.norm(np.cross(b-a, c-a)) > 0:
                triangles.append(face)
    return (np.asarray(out_points).reshape(-1, 3), np.asarray(triangles, dtype=int).reshape(-1, 3),
            {name: np.asarray(value) for name, value in out_attributes.items()})
