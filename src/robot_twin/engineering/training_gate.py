"""Strict fail-closed training authority gate for robot configurations.

Every training entrypoint MUST verify ``training_authority`` is explicitly ``True``
(JSON boolean). Missing, ``None``, non-boolean, or ``False`` values are strictly
rejected so unapproved inspection/design candidates can never enter RL training.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def reject_inspection_only_training(config: Mapping[str, Any]) -> None:
    """Fail-closed training gate: require explicit ``training_authority: true``."""
    if not isinstance(config, Mapping):
        raise TypeError("config must be a mapping containing 'training_authority'")
    if "training_authority" not in config:
        raise ValueError(
            "This configuration has no training authority: required key "
            "'training_authority' is missing. Training gate is strictly fail-closed; "
            "complete the embodiment and model reconciliation gates and set "
            "'training_authority': true before training."
        )
    authority = config["training_authority"]
    if not isinstance(authority, bool):
        raise TypeError(
            "training_authority must be a JSON boolean (explicit true required to authorize training)"
        )
    if authority is not True:
        raise ValueError(
            "This configuration explicitly has no training authority. It is an "
            "inspection/design candidate; complete the embodiment and model "
            "reconciliation gates before training it."
        )


require_training_authority = reject_inspection_only_training
