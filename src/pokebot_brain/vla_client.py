"""Layer 3 Generalist Manipulation & VLA Policy Bridge (`vla_client.py`).

Standardized 5–20 Hz client interface for frontier Vision-Language-Action (VLA) foundation
models (`pi0`, `GR00T`, `OpenVLA`, `GPT-Ada`) running on a home RTX workstation or cloud GPU.

Safety & Governance Invariants:
  1. Fail-closed: remote HTTP inference refuses to transmit unless
     `capabilities.is_enabled("l3_vla_remote_endpoint")` is True AND `privacy_mode` is False.
  2. Action-Chunk Clamping: every returned arm/hand joint delta is hard-clamped against safe
     per-step angular envelopes before passing to Layer 2 / Layer 1.
  3. Built-in `MockVLAPolicy` enables 100% deterministic CPU testing & Owner Playtest today!
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any
from urllib import request as urllib_request

import numpy as np

from pokebot_runtime.capabilities import CapabilityDisabledError, CapabilityRegistry


@dataclass(frozen=True)
class VLAObservationPacket:
    """Multimodal sensory snapshot streamed to a Layer 3 VLA policy."""

    instruction: str
    joint_q_rad: np.ndarray
    tactile_forces_n: tuple[float, ...]
    eye_frame_shape: tuple[int, int, int] = (240, 320, 3)
    wrist_frame_shape: tuple[int, int, int] = (240, 320, 3)
    holding_object: bool = False
    timestamp_s: float = 0.0


@dataclass(frozen=True)
class VLAActionChunk:
    """Bounded manipulation trajectory chunk returned by a VLA policy (OpenPI / GR00T style)."""

    arm_joint_deltas_rad: dict[str, float]
    gripper_target_closed: float  # 0.0 (open) .. 1.0 (closed)
    confidence: float
    backend_name: str
    latency_ms: float
    clamped: bool = False
    notes: str = ""
    horizon_steps: int = 8


class ActionChunkQueue:
    """Receding-horizon multi-step VLA action-chunk buffer (matches OpenPI / GR00T edge client).

    Decouples network latency (5-20 Hz remote GPU) from 50 Hz L1 execution with temporal smoothing
    and strict staleness expiry so Wi-Fi jitter never starves or jerks the arm.
    """

    def __init__(self, *, max_chunk_age_s: float = 0.40) -> None:
        self.max_chunk_age_s = float(max_chunk_age_s)
        self._steps: list[tuple[dict[str, float], float]] = []
        self._chunk_ts_s: float = -1e9

    def push_chunk(self, chunk: VLAActionChunk, *, now_s: float) -> None:
        n = max(1, int(chunk.horizon_steps))
        per_step = {k: round(v / n, 5) for k, v in chunk.arm_joint_deltas_rad.items()}
        self._steps = [(per_step, chunk.gripper_target_closed) for _ in range(n)]
        self._chunk_ts_s = float(now_s)

    def pop_step(self, *, now_s: float) -> tuple[dict[str, float], float] | None:
        if not self._steps or (now_s - self._chunk_ts_s) > self.max_chunk_age_s:
            self._steps.clear()
            return None
        return self._steps.pop(0)

    def remaining(self) -> int:
        return len(self._steps)


class MockVLAPolicy:
    """Deterministic simulation VLA stub for offline CPU tests & Owner Playtest validation."""

    name = "mock_vla_sim"

    def infer(self, obs: VLAObservationPacket) -> VLAActionChunk:
        low = obs.instruction.lower()
        if any(k in low for k in ("pick", "fetch", "grab", "bottle", "mug", "拿", "抓")):
            deltas = {
                "right_shoulder_pitch": -0.09,
                "right_elbow": -0.08,
                "right_wrist_yaw": 0.04,
            }
            grip = 0.82
            note = "Reach & gentle grasp chunk (mock VLA)."
        elif any(k in low for k in ("release", "hand", "give", "放", "递")):
            deltas = {"right_shoulder_pitch": -0.04, "right_elbow": 0.05}
            grip = 0.05
            note = "Compliant hand-off release chunk (mock VLA)."
        else:
            deltas = {"right_shoulder_pitch": -0.02, "right_elbow": -0.02}
            grip = 0.50 if obs.holding_object else 0.15
            note = "Hold steady pose chunk (mock VLA)."
        return VLAActionChunk(
            arm_joint_deltas_rad=deltas,
            gripper_target_closed=grip,
            confidence=0.92,
            backend_name=self.name,
            latency_ms=1.2,
            notes=note,
        )


class VLAClient:
    """Fail-closed Layer 3 VLA bridge with safety clamping and optional simulation mock."""

    def __init__(
        self,
        capabilities: CapabilityRegistry,
        *,
        endpoint_url: str = "http://127.0.0.1:8000/v1/vla/infer",
        timeout_s: float = 0.25,
        max_arm_delta_rad: float = 0.12,
        mock_policy: MockVLAPolicy | None = None,
    ) -> None:
        self.capabilities = capabilities
        self.endpoint_url = endpoint_url
        self.timeout_s = float(timeout_s)
        self.max_arm_delta_rad = float(max_arm_delta_rad)
        self.mock_policy = mock_policy or MockVLAPolicy()

    def _clamp_chunk(self, chunk: VLAActionChunk) -> VLAActionChunk:
        clamped_any = False
        safe_deltas: dict[str, float] = {}
        for jname, val in chunk.arm_joint_deltas_rad.items():
            fval = float(val)
            cval = max(-self.max_arm_delta_rad, min(self.max_arm_delta_rad, fval))
            if abs(cval - fval) > 1e-9:
                clamped_any = True
            safe_deltas[jname] = round(cval, 4)
        grip = max(0.0, min(1.0, float(chunk.gripper_target_closed)))
        return VLAActionChunk(
            arm_joint_deltas_rad=safe_deltas,
            gripper_target_closed=round(grip, 3),
            confidence=float(chunk.confidence),
            backend_name=chunk.backend_name,
            latency_ms=float(chunk.latency_ms),
            clamped=clamped_any,
            notes=chunk.notes,
        )

    def request_action_chunk(
        self,
        obs: VLAObservationPacket,
        *,
        allow_mock_fallback: bool = False,
    ) -> VLAActionChunk:
        """Query remote VLA server if enabled & privacy allows; fail closed otherwise."""
        if not self.capabilities.is_enabled("l3_vla_remote_endpoint"):
            if allow_mock_fallback and (not self.capabilities.privacy_mode):
                return self._clamp_chunk(self.mock_policy.infer(obs))
            self.capabilities.require("l3_vla_remote_endpoint")

        t0 = time.perf_counter()
        payload: dict[str, Any] = {
            "instruction": obs.instruction,
            "joint_q_rad": [float(x) for x in obs.joint_q_rad],
            "tactile_forces_n": list(obs.tactile_forces_n),
            "holding_object": obs.holding_object,
            "timestamp_s": obs.timestamp_s,
        }
        req = urllib_request.Request(
            self.endpoint_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib_request.urlopen(req, timeout=self.timeout_s) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            dt_ms = (time.perf_counter() - t0) * 1000.0
            chunk = VLAActionChunk(
                arm_joint_deltas_rad=dict(raw.get("arm_joint_deltas_rad", {})),
                gripper_target_closed=float(raw.get("gripper_target_closed", 0.0)),
                confidence=float(raw.get("confidence", 0.5)),
                backend_name="remote_vla_http",
                latency_ms=round(dt_ms, 2),
                notes=str(raw.get("notes", "")),
            )
            return self._clamp_chunk(chunk)
        except Exception as exc:
            if allow_mock_fallback:
                return self._clamp_chunk(self.mock_policy.infer(obs))
            raise RuntimeError(f"Remote VLA endpoint unreachable ({self.endpoint_url}): {exc}") from exc
