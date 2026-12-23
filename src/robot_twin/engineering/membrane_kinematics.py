"""In-plane triangle stretches for geometric cover studies.

No constitutive law, stress, thickness, bending, self-contact or fatigue model
is inferred. Discrete samples do not prove an inversion-free motion path.
"""

import numpy as np


class TriangleMembraneReference:
    """Reference triangle metrics, independent of their world orientation."""

    def __init__(self, triangles):
        points = np.asarray(triangles, dtype=float)
        if points.ndim != 3 or points.shape[1:] != (3, 3) or not len(points) or not np.isfinite(points).all():
            raise ValueError('Expected finite nonempty triangle coordinates')
        e1, e2 = points[:, 1]-points[:, 0], points[:, 2]-points[:, 0]
        first = np.linalg.norm(e1, axis=1)
        second = np.linalg.norm(e2, axis=1)
        area2 = np.linalg.norm(np.cross(e1, e2), axis=1)
        if np.any(first == 0) or np.any(second == 0) or np.any(area2 <= 1e-12*first*second):
            raise ValueError('Degenerate reference membrane triangle')
        off_diagonal = np.einsum('ij,ij->i', e1, e2)/first
        # area/edge avoids cancellation in sqrt(|e2|² - projection²) for
        # narrow but nondegenerate source-clipping triangles.
        diagonal = area2/first
        self._inverse = np.zeros((len(points), 2, 2))
        self._inverse[:, 0, 0] = 1/first
        self._inverse[:, 0, 1] = -off_diagonal/(first*diagonal)
        self._inverse[:, 1, 1] = 1/diagonal
        self.shape = points.shape
        self.minimum_reference_double_area = float(area2.min())

    def principal_stretches(self, triangles):
        """Return per-triangle stretches, ordered maximum then minimum."""
        points = np.asarray(triangles, dtype=float)
        if points.shape != self.shape or not np.isfinite(points).all():
            raise ValueError('Deformed triangles must be finite and match the reference')
        edges = np.stack((points[:, 1]-points[:, 0], points[:, 2]-points[:, 0]), axis=2)
        deformation = edges @ self._inverse
        return np.linalg.svd(deformation, compute_uv=False)
