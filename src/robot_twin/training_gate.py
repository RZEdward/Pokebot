"""Public re-export of the fail-closed training authority gate."""

from robot_twin.engineering.training_gate import (
    reject_inspection_only_training,
    require_training_authority,
)

__all__ = ["reject_inspection_only_training", "require_training_authority"]
