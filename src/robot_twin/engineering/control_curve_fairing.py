"""Fair CAD control rows with explicit physical spacing and fixed boundaries."""

import math

import numpy as np


def fair_control_rows(values, *, spacing_mm, smoothing_length_mm, fixed_rows):
    """Minimise data displacement plus squared second differences.

    The weight is (smoothing_length / row_spacing)^4. Fixed rows remain exact,
    allowing a sole outline and ankle rim to constrain an organic surface.
    This changes designed geometry; it is not render-normal smoothing.
    """
    data = np.asarray(values, dtype=float)
    if data.ndim < 2 or len(data) < 3 or not np.isfinite(data).all():
        raise ValueError('Expected at least three finite control rows')
    if not math.isfinite(spacing_mm) or spacing_mm <= 0:
        raise ValueError('Row spacing must be finite and positive')
    if not math.isfinite(smoothing_length_mm) or smoothing_length_mm < 0:
        raise ValueError('Fairing length must be finite and nonnegative')
    fixed = list(fixed_rows)
    if any(isinstance(i, bool) or not isinstance(i, int) or i < 0 or i >= len(data) for i in fixed) or len(set(fixed)) != len(fixed):
        raise ValueError('Fixed row IDs must be unique valid integers')
    free = np.asarray([i for i in range(len(data)) if i not in fixed], dtype=int)
    result = data.copy()
    if not len(free) or smoothing_length_mm == 0:
        return result
    difference = np.diff(np.eye(len(data)), n=2, axis=0)
    system = np.eye(len(data))+(smoothing_length_mm/spacing_mm)**4*(difference.T @ difference)
    flat = data.reshape(len(data), -1)
    rhs = flat[free].copy()
    if fixed:
        rhs -= system[np.ix_(free, fixed)] @ flat[fixed]
    result.reshape(len(data), -1)[free] = np.linalg.solve(system[np.ix_(free, free)], rhs)
    return result
