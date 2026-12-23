"""Conforming triangle splits selected by geometric error across UV charts."""

import numpy as np


def split_marked_edges(vertices, faces, marked):
    """Return faces and source edge pairs for newly inserted midpoint vertices.

    ``marked`` is a boolean per sorted unique chart edge. A marked geometric
    edge is split on both sides, including duplicated texture-chart vertices.
    Geometry, UV and skin-weight interpolation belong to the caller.
    """
    chart_edges, inverse = np.unique(np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1), axis=0, return_inverse=True)
    if np.asarray(marked).shape != (len(chart_edges),):
        raise ValueError('One split flag required per unique chart edge')
    _, weld = np.unique(np.round(vertices, 9), axis=0, return_inverse=True)
    geometric_edges, group = np.unique(np.sort(weld[chart_edges], axis=1), axis=0, return_inverse=True)
    selected = np.zeros(len(geometric_edges), dtype=bool)
    np.logical_or.at(selected, group, marked)
    flags = selected[group]
    ids = np.full(len(chart_edges), -1, dtype=int)
    ids[flags] = np.arange(len(vertices), len(vertices) + int(flags.sum()))
    face_edges = inverse.reshape(-1, 3)
    output, counts = [], [0, 0, 0, 0]
    for face, indices in zip(faces, face_edges, strict=True):
        a, b, c = map(int, face)
        split, mids = flags[indices].tolist(), ids[indices].tolist()
        count = sum(split)
        counts[count] += 1
        if count == 0:
            output.append((a, b, c))
        elif count == 3:
            ab, bc, ca = mids
            output.extend(((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)))
        elif count == 1:
            start = split.index(True)
            corners = [a, b, c]
            a, b, c = corners[start:] + corners[:start]
            mid = mids[start]
            output.extend(((a, mid, c), (mid, b, c)))
        else:
            start = (split.index(False) + 1) % 3
            corners = [a, b, c]
            a, b, c = corners[start:] + corners[:start]
            ab, bc = mids[start], mids[(start + 1) % 3]
            output.extend(((b, bc, ab), (a, ab, c), (ab, bc, c)))
    return np.asarray(output, dtype=int), chart_edges[flags], counts
