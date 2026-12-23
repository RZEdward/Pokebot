"""Explicit image-space texture sampling for CAD/optical appearance checks."""

import numpy as np


def sample_repeating_image_uv(image, coordinates):
    """Nearest repeated RGB/RGBA image samples, with +V increasing image row.

    This explicit image convention matches the canonical CAD color producer.
    Callers using bottom-left-origin UVs must convert them before calling.
    Negative and integer coordinates wrap; they are never edge-clamped.
    """
    image = np.asarray(image)
    coordinates = np.asarray(coordinates, dtype=float)
    if image.ndim != 3 or min(image.shape[:2]) < 1 or image.shape[2] not in (3, 4):
        raise ValueError('Expected nonempty RGB/RGBA image')
    if coordinates.ndim != 2 or coordinates.shape[1] != 2 or not np.isfinite(coordinates).all():
        raise ValueError('Expected finite (samples, 2) UV coordinates')
    repeated = coordinates % 1.
    x = np.floor(repeated[:, 0]*image.shape[1]).astype(int)
    y = np.floor(repeated[:, 1]*image.shape[0]).astype(int)
    return image[y, x]
