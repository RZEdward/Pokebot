"""Evaluate native-convention periodic cubic lofts and project onto their surface.

This handles the axial-height control nets used by the exterior studies, where
each angular control row has one Z coordinate. It does not validate solids,
contact geometry, self-intersections, manufacturing clearances or dynamics.
"""

import numpy as np
from scipy.interpolate import BSpline, PchipInterpolator


class PeriodicCubicLoft:
    """Native U=0 evaluates (P0 + 4 P1 + P2)/6; U wraps at angular_count."""

    def __init__(self, poles_mm, axial_knots, axial_multiplicities):
        poles = np.asarray(poles_mm, dtype=float)
        if (poles.ndim != 3 or poles.shape[2] != 3 or min(poles.shape[:2]) < 4
                or not np.isfinite(poles).all()):
            raise ValueError('Expected finite axial x angular x 3 cubic control poles')
        if np.max(np.ptp(poles[:, :, 2], axis=1)) > 1e-7:
            raise ValueError('Each angular control row must have one axial height')
        knots = np.asarray(axial_knots, dtype=float)
        mults = np.asarray(axial_multiplicities)
        if (knots.ndim != 1 or mults.shape != knots.shape or not np.isfinite(knots).all()
                or not np.issubdtype(mults.dtype, np.integer) or np.any(mults < 1)
                or np.any(np.diff(knots) <= 0) or mults[0] != 4 or mults[-1] != 4
                or mults.sum() != len(poles)+4):
            raise ValueError('Expected a clamped cubic axial knot vector')
        self.poles = poles.copy()
        self.angular_count = poles.shape[1]
        self.knots = np.repeat(knots, mults)
        self.v_range = (float(knots[0]), float(knots[-1]))
        self._height = BSpline(self.knots, poles[:, 0, 2], 3)
        self._height_derivative = self._height.derivative()
        sample_v = np.linspace(*self.v_range, 4097)
        sample_z = self._height(sample_v)
        if np.any(np.diff(sample_z) <= 0):
            raise ValueError('Loft height must increase strictly inside its parameter domain')
        self.z_range = (float(sample_z[0]), float(sample_z[-1]))
        self._inverse_height = PchipInterpolator(sample_z, sample_v, extrapolate=False)
        self._curves = [BSpline(self.knots, poles[:, (i+np.arange(4)) % self.angular_count], 3, axis=0)
                        for i in range(self.angular_count)]
        self.center_xy = poles[-1, :, :2].mean(axis=0)

    def parameters_at_height(self, height_mm):
        height = np.asarray(height_mm, dtype=float)
        if (not np.isfinite(height).all() or np.any(height < self.z_range[0]-1e-6)
                or np.any(height > self.z_range[1]+1e-6)):
            raise ValueError('Requested height is outside the native loft')
        clipped = np.clip(height, *self.z_range)
        v = np.asarray(self._inverse_height(clipped))
        for _ in range(5):
            derivative = self._height_derivative(v)
            step = np.divide(self._height(v)-clipped, derivative,
                             out=np.zeros_like(v), where=np.abs(derivative) > 1e-12)
            v = np.clip(v-step, *self.v_range)
        if np.max(np.abs(self._height(v)-clipped), initial=0) > 1e-7:
            raise ValueError('Native loft height inversion failed')
        return v

    def evaluate(self, u, v, *, angular_derivative=0):
        u, v = np.broadcast_arrays(np.asarray(u, dtype=float), np.asarray(v, dtype=float))
        if (not np.isfinite(u).all() or not np.isfinite(v).all()
                or np.any(v < self.v_range[0]) or np.any(v > self.v_range[1])):
            raise ValueError('Invalid native loft parameters')
        if angular_derivative not in (0, 1, 2):
            raise ValueError('Angular derivative order must be 0, 1 or 2')
        shape = u.shape
        wrapped, values_v = np.mod(u.ravel(), self.angular_count), v.ravel()
        # IEEE remainder of a tiny negative U can round to the period itself.
        # That endpoint is U=0, not a nonexistent angular control group.
        wrapped = np.where(wrapped >= self.angular_count, 0., wrapped)
        indices = np.floor(wrapped).astype(int)
        t = wrapped-indices
        if angular_derivative == 0:
            weights = np.column_stack(((1-t)**3, 3*t**3-6*t*t+4,
                                        -3*t**3+3*t*t+3*t+1, t**3))/6
        elif angular_derivative == 1:
            weights = np.column_stack((-.5*(1-t)**2, 1.5*t*t-2*t,
                                        -1.5*t*t+t+.5, .5*t*t))
        else:
            weights = np.column_stack((1-t, 3*t-2, -3*t+1, t))
        points = np.empty((len(wrapped), 3))
        for index in np.unique(indices):
            selected = np.flatnonzero(indices == index)
            local = self._curves[index](values_v[selected])
            points[selected] = np.einsum('ij,ijk->ik', weights[selected], local)
        return points.reshape(*shape, 3)

    def radial_parameters(self, height_mm, angle_rad):
        """Return native U/V on the requested polar direction at physical Z."""
        height, angle = np.broadcast_arrays(np.asarray(height_mm, dtype=float), np.asarray(angle_rad, dtype=float))
        v = self.parameters_at_height(height)
        u = angle*self.angular_count/(2*np.pi)-1
        for _ in range(10):
            point = self.evaluate(u, v)
            derivative = self.evaluate(u, v, angular_derivative=1)
            radial = point[..., :2]-self.center_xy
            radius2 = np.square(radial).sum(axis=-1)
            error = np.arctan2(np.sin(np.arctan2(radial[..., 1], radial[..., 0])-angle),
                               np.cos(np.arctan2(radial[..., 1], radial[..., 0])-angle))
            slope = np.divide(radial[..., 0]*derivative[..., 1]-radial[..., 1]*derivative[..., 0],
                              radius2, out=np.zeros_like(radius2), where=radius2 > 1e-14)
            step = np.divide(error, slope, out=np.zeros_like(error), where=np.abs(slope) > 1e-12)
            u = u-np.clip(step, -2, 2)
        point = self.evaluate(u, v)
        radial = point[..., :2]-self.center_xy
        error = np.arctan2(radial[..., 1]*np.cos(angle)-radial[..., 0]*np.sin(angle),
                           radial[..., 0]*np.cos(angle)+radial[..., 1]*np.sin(angle))
        if np.any((np.linalg.norm(radial, axis=-1) > 1e-6) & (np.abs(error) > 1e-8)):
            raise ValueError('Native loft radial query did not converge')
        return u, v

    def radial_points(self, height_mm, angle_rad):
        u, v = self.radial_parameters(height_mm, angle_rad)
        return self.evaluate(u, v)

    def project_x(self, height_mm, y_mm, *, maximum_x=True):
        """Preserve Y/Z and choose the positive or negative X branch.

        Returns (points, covered). Uncovered points remain NaN; the method never
        shrinks the requested outline to conceal an insufficient surface width.
        Assumes each section has one Y minimum/maximum and two monotone branches.
        """
        height, target_y = np.broadcast_arrays(np.asarray(height_mm, dtype=float), np.asarray(y_mm, dtype=float))
        if not np.isfinite(target_y).all():
            raise ValueError('Expected finite lateral coordinates')
        shape = height.shape
        target_y = target_y.ravel()
        v = self.parameters_at_height(height).ravel()
        negative = np.full(len(v), -self.angular_count/4-1.)
        positive = np.full(len(v), self.angular_count/4-1.)
        for extreme in (negative, positive):
            for _ in range(8):
                first = self.evaluate(extreme, v, angular_derivative=1)[:, 1]
                second = self.evaluate(extreme, v, angular_derivative=2)[:, 1]
                step = np.divide(first, second, out=np.zeros_like(first), where=np.abs(second) > 1e-12)
                extreme -= np.clip(step, -1, 1)
        minimum = self.evaluate(negative, v)[:, 1]
        maximum = self.evaluate(positive, v)[:, 1]
        if np.any(minimum > maximum+1e-7):
            raise ValueError('Loft sections do not have the expected lateral extrema')
        covered = (target_y >= minimum-1e-7) & (target_y <= maximum+1e-7)
        points = np.full((len(v), 3), np.nan)
        ids = np.flatnonzero(covered)
        lo = negative[ids].copy() if maximum_x else positive[ids].copy()
        hi = positive[ids].copy() if maximum_x else negative[ids]+self.angular_count
        for _ in range(42):
            mid = (lo+hi)/2
            y = self.evaluate(mid, v[ids])[:, 1]
            choose_low = y < target_y[ids] if maximum_x else y > target_y[ids]
            lo = np.where(choose_low, mid, lo)
            hi = np.where(choose_low, hi, mid)
        points[ids] = self.evaluate((lo+hi)/2, v[ids])
        if np.max(np.abs(points[ids, 1]-target_y[ids]), initial=0) > 2e-7:
            raise ValueError('Native loft outline-preserving projection failed')
        return points.reshape(*shape, 3), covered.reshape(shape)
