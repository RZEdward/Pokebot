"""Tests for B5 Layer 3 VLA Bridge, Wrist-Cam Inspector & LeRobot Demo Dataset Recorder."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from pokebot.cognition import (
    DemoDatasetRecorder,
    DemoFrame,
    MockVLAPolicy,
    VLAActionChunk,
    VLAClient,
    VLAObservationPacket,
    WristCamInspector,
)
from pokebot.common.capabilities import CapabilityDisabledError, CapabilityRegistry
from pokebot.autonomy.world_io import SurfaceClass, TactileFingerSample

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_vla_client_fail_closed_privacy_and_delta_clamping() -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    client = VLAClient(caps, max_arm_delta_rad=0.12)
    obs = VLAObservationPacket(
        instruction="Pick up the water bottle from the desk",
        joint_q_rad=np.zeros(34, dtype=np.float32),
        tactile_forces_n=(0.0,) * 6,
    )

    # Fail-closed when l3_vla_remote_endpoint is False and no mock fallback requested
    with pytest.raises(CapabilityDisabledError):
        client.request_action_chunk(obs, allow_mock_fallback=False)

    # Explicit sim mock fallback works when privacy_mode is False
    chunk = client.request_action_chunk(obs, allow_mock_fallback=True)
    assert chunk.backend_name == "mock_vla_sim"
    assert chunk.gripper_target_closed > 0.7

    # Privacy mode hard-blocks even mock/remote VLA requests!
    caps.set_privacy_mode(True)
    with pytest.raises(CapabilityDisabledError):
        client.request_action_chunk(obs, allow_mock_fallback=True)
    caps.set_privacy_mode(False)

    # Verify crazy hallucinated VLA deltas get strictly clamped to ±0.12 rad!
    class _WildVLA(MockVLAPolicy):
        def infer(self, _obs: VLAObservationPacket) -> VLAActionChunk:
            return VLAActionChunk({"right_elbow": 2.5}, 1.8, 0.9, "wild", 1.0)

    safe = VLAClient(caps, max_arm_delta_rad=0.12, mock_policy=_WildVLA()).request_action_chunk(
        obs, allow_mock_fallback=True
    )
    assert safe.clamped is True
    assert safe.arm_joint_deltas_rad["right_elbow"] == 0.12
    assert safe.gripper_target_closed == 1.0


def test_wrist_cam_inspector_sharp_vs_fogged_and_tactile() -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    inspector = WristCamInspector(caps)

    # Sharp cyan-bottle textured RGB frame + smooth glass tactile sample
    yy, xx = np.indices((64, 64))
    chk = (((xx // 4) + (yy // 4)) % 2).astype(np.uint8)
    sharp_rgb = np.zeros((64, 64, 3), dtype=np.uint8)
    sharp_rgb[:, :, 0] = 35 + chk * 20
    sharp_rgb[:, :, 1] = 135 + chk * 75
    sharp_rgb[:, :, 2] = 175 + chk * 75
    glass_touch = TactileFingerSample("right_index", 2.0, 0.3, vibration_rms=0.05, surface_temp_c=24.0, compliance_mm_per_n=0.04)

    res = inspector.inspect_object("water_bottle_label", sharp_rgb, tactile_sample=glass_touch)
    assert res.passed is True
    assert res.surface_class == SurfaceClass.SMOOTH_GLASS
    assert res.recommended_grip_force_n >= 4.0

    # Sharp monochrome non-bottle wall MUST fail visual target check!
    wall_gray = (((xx // 4) + (yy // 4)) % 2 * 180 + 40).astype(np.uint8)
    wall_rgb = np.stack([wall_gray, wall_gray, wall_gray], axis=-1)
    assert inspector.inspect_object("water_bottle_label", wall_rgb).passed is False

    # Uniform gray fogged frame MUST fail safely!
    fogged = np.full((64, 64, 3), 128, dtype=np.uint8)
    res_fog = inspector.inspect_object("water_bottle_label", fogged)
    assert res_fog.passed is False and res_fog.lens_healthy is False


def test_demo_dataset_recorder_roundtrip(tmp_path: Path) -> None:
    rec = DemoDatasetRecorder(tmp_path)
    rec.start_episode("ep_0001_fetch_bottle", "Fetch water bottle from study desk")
    for i in range(5):
        rec.append_frame(
            DemoFrame(
                timestamp_s=i * 0.05,
                joint_q_rad=np.zeros(34, dtype=np.float32),
                joint_qd_rad_s=np.zeros(34, dtype=np.float32),
                action_rad=np.ones(16, dtype=np.float32) * 0.05,
                tactile_forces_n=np.array([1.2, 1.1, 0.0, 0.0, 0.0, 0.0], dtype=np.float32),
                wrist_cam_rgb=np.zeros((32, 32, 3), dtype=np.uint8),
            )
        )
    ep_dir = rec.finish_and_save(extra_meta={"source": "teleop"})
    meta = json.loads((ep_dir / "meta.json").read_text(encoding="utf-8"))
    assert meta["num_frames"] == 5
    npz = np.load(ep_dir / "trajectory.npz")
    assert npz["observation.state.q"].shape == (5, 34)
    assert npz["observation.images.wrist_right"].shape == (5, 32, 32, 3)
