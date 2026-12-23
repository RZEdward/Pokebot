"""Isolated outputs for alternative camera concealment geometries."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CameraEnclosurePaths:
    variant: str
    eye_base: Path
    mask_base: Path
    shared_root: Path
    output: Path

    @property
    def configuration_source(self):
        return Path(__file__).resolve()


def camera_enclosure_paths(root):
    variant = os.environ.get('POKEBOT_CAMERA_ENCLOSURE_VARIANT', 'lens-hood')
    eye = Path(root)/'design/character-exterior/studies/eye-service'
    mask = eye/'mask-seam'
    shared = mask/'camera-enclosure'
    if variant == 'lens-hood':
        return CameraEnclosurePaths(variant, eye, mask, shared, shared)
    if variant == 'board-shroud':
        return CameraEnclosurePaths(variant, eye, mask, shared, shared/variant)
    raise ValueError('Unknown camera enclosure candidate: '+repr(variant))
