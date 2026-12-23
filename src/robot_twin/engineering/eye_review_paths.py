"""Explicit, isolated output locations for physical-eye review candidates.

Standard-library only so native CAD and simulation producers share the same
selection rules. A candidate cannot silently overwrite the baseline review.
"""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EyeReviewPaths:
    variant: str
    base: Path
    output: Path
    native_report: Path
    torso_report: Path

    @property
    def configuration_source(self):
        return Path(__file__).resolve()


def eye_review_paths(root, variant=None):
    selected = variant if variant is not None else os.environ.get('POKEBOT_EYE_REVIEW_VARIANT', 'baseline')
    base = Path(root) / 'design/character-exterior/studies/eye-service'
    if selected == 'baseline':
        return EyeReviewPaths(selected, base, base, base / 'eye-window-native-validation.json',
                              base / 'eye-torso-interface-validation.json')
    if selected == 'mask-seam':
        output = base / selected
        return EyeReviewPaths(selected, base, output, output / 'mask-seam-native-validation.json',
                              output / 'mask-seam-native-validation.json')
    raise ValueError(f'Unknown eye review candidate: {selected!r}')
