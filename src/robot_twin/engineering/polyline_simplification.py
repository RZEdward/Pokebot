"""Bounded vertex-subset simplification for closed sampled outlines.

Lengths use the caller's units. The bound covers the supplied polygonal
samples/segments, not an unsampled CAD curve or arbitrary topology changes.
"""

import math


def point_segment_distance(point, start, end):
    delta = [b-a for a, b in zip(start, end, strict=True)]
    norm2 = sum(v*v for v in delta)
    fraction = (sum((p-a)*v for p, a, v in zip(point, start, delta, strict=True))/norm2) if norm2 else 0.
    fraction = min(1., max(0., fraction))
    return math.sqrt(sum((p-a-fraction*v)**2 for p, a, v in zip(point, start, delta, strict=True)))


def simplify_closed_polyline(points, tolerance):
    """Return original vertex indices using two open Douglas–Peucker chains.

    The input must omit its duplicated closing vertex. Downstream CAD must
    independently validate the resulting planar wire and solid.
    """
    points = [tuple(float(v) for v in p) for p in points]
    if (len(points) < 3 or not math.isfinite(tolerance) or tolerance <= 0
            or len({len(p) for p in points}) != 1 or len(points[0]) not in (2, 3)
            or not all(math.isfinite(v) for p in points for v in p)
            or any(a == b for a, b in zip(points, points[1:]+points[:1], strict=True))):
        raise ValueError('Expected finite distinct adjacent loop vertices and positive tolerance')
    split = max(range(1, len(points)), key=lambda i: math.dist(points[0], points[i]))

    def chain(indices):
        retained, pending = {indices[0], indices[-1]}, [indices]
        while pending:
            row = pending.pop()
            if len(row) <= 2:
                continue
            maximum, pivot = max((point_segment_distance(points[i], points[row[0]], points[row[-1]]), j)
                                 for j, i in enumerate(row[1:-1], 1))
            if maximum > tolerance:
                retained.add(row[pivot])
                pending.extend((row[:pivot+1], row[pivot:]))
        return retained

    retained = sorted(chain(list(range(split+1))) | chain(list(range(split, len(points)))+[0]))
    if len(retained) < 3:
        raise ValueError('Simplification collapses the closed loop')
    return retained
