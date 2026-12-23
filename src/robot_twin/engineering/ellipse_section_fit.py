"""Fit observed planar sections; no manufacturing or between-sample claim."""

import numpy as np
from scipy.optimize import least_squares


def fit_ellipse_section(points):
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 2 or len(points) < 6 or not np.isfinite(points).all():
        raise ValueError('At least six finite planar observations required')
    mean = points.mean(axis=0)
    extent = np.ptp(points, axis=0)
    if np.min(extent) < 1e-9:
        raise ValueError('Degenerate section observations')
    eigenvalues, eigenvectors = np.linalg.eigh(np.cov((points - mean).T))
    angle = float(np.arctan2(eigenvectors[1, -1], eigenvectors[0, -1]))
    initial = [*mean, *np.log(np.sqrt(2 * eigenvalues[::-1])), angle]

    def residual(parameters):
        x, y, log_a, log_b, phi = parameters
        c, s = np.cos(phi), np.sin(phi)
        local = (points - [x, y]) @ np.array([[c, -s], [s, c]])
        axes = np.exp([log_a, log_b])
        return (np.linalg.norm(local / axes, axis=1) - 1) * np.sqrt(np.prod(axes))

    scale = float(np.linalg.norm(extent))
    lower = [*(points.min(axis=0) - extent), np.log(scale * 1e-4), np.log(scale * 1e-4), -2*np.pi]
    upper = [*(points.max(axis=0) + extent), np.log(scale * 10), np.log(scale * 10), 2*np.pi]
    fit = least_squares(residual, initial, bounds=(lower, upper), xtol=1e-13, ftol=1e-13, gtol=1e-13, max_nfev=2000)
    if not fit.success:
        raise ValueError('Ellipse fit did not converge')
    center, axes, phi = fit.x[:2], np.exp(fit.x[2:4]), float(fit.x[4])
    c, s = np.cos(phi), np.sin(phi)
    rotation = np.array([[c, -s], [s, c]])
    local = (points - center) @ rotation
    angles = np.arctan2(local[:, 1] / axes[1], local[:, 0] / axes[0])
    targets = np.column_stack((axes[0] * np.cos(angles), axes[1] * np.sin(angles))) @ rotation.T + center
    errors = np.linalg.norm(targets - points, axis=1)
    return {'center_uv': center.tolist(), 'semi_axes': axes.tolist(), 'rotation_rad': phi,
            'maximum_radial_point_error': float(errors.max()), 'rms_radial_point_error': float(np.sqrt(np.mean(errors**2))),
            'scope': 'Nonlinear normalized-radial least-squares ellipse fit. Reported distances go to the reconstructed same-angle ellipse point, giving an upper bound on closest-point distance for each observation. No between-observation error, missing-shape or manufacturing inference.'}
