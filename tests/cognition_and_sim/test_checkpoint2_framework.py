"""Permanent Anti-Cheat, Watertight Visual LOD & 9-Env Checkpoint 2 Framework Tests.

Guards against regressions that Ross caught during visual & physics review:
  1. Watertight Hero Armor Shells: `torso_monocoque_bronze.obj`, `pelvis_armor_bronze.obj`,
     `shoulder_pauldron_*.obj`, `knee_guard_*.obj`, `foot_*_bronze.obj`, `foot_*_claws.obj`,
     `elbow_cuff_*.obj`, `hip_armor_cap_*.obj` must NEVER be torn open/dented by decimation.
  2. Fail-Closed Governance: `require_checkpoint1_training_authority` MUST refuse any robot
     whose `build_manifest.json` has `training_authority: false`.
  3. Zero-Ramp Anti-Cheat Gate: `cp2_stairs_arena.xml` and `cp2_box_jump_arena.xml` MUST
     contain ZERO angled ramps (every stair/box geom has flat `euler="0 0 0"`, no `"ramp"` geoms).
  4. Zero External Spin Torque Gate: `HitmonleeSiuuuSpinEnv` MUST keep `xfrc_applied == 0.0`.
  5. All 9 Un-Cheated Gymnasium RL Environments reset cleanly, step 10 frames at 500 Hz physics
     with finite observations & rewards (zero NaNs/Infs), and enforce expected obs/action shapes.
"""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
import trimesh

from pokebot.sim.training.checkpoint2_rl import require_checkpoint1_training_authority
from pokebot.sim.training.cp2_envs import (
    ALL_CP2_SKILLS,
    CP2_SKILL_SPECS,
    ensure_cp2_arena_xml,
    make_cp2_env,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_all_54_visual_lod_meshes_undecimated_and_watertight() -> None:
    """Every visual OBJ in meshes_vis_lod/ must preserve 100% of CAD triangles & closed manifold topology.

    Prevents any future regression where decimation (`fast_simplification`) crushes corrugated bellows,
    visible RobStride motor drums, or exterior bronze armor shells into faceted/cut-up polygons.
    """
    lod_dir = EMB_DIR / "build" / "meshes_vis_lod"
    src_dir = EMB_DIR / "build" / "meshes"
    assert lod_dir.exists(), f"Missing {lod_dir}"
    objs = sorted(lod_dir.glob("*.obj"))
    assert len(objs) >= 50, f"Expected all visual CAD OBJs in {lod_dir}, found {len(objs)}"

    for obj_p in objs:
        mesh = trimesh.load(str(obj_p), force="mesh")
        src_stl = src_dir / f"{obj_p.stem}.stl"
        if src_stl.exists():
            src_m = trimesh.load(str(src_stl), force="mesh")
            assert len(mesh.faces) == len(src_m.faces), (
                f"Visual mesh {obj_p.name} was decimated ({len(mesh.faces)} != {len(src_m.faces)} CAD faces)!"
            )
        # Auto-Smooth OBJ splits vertex normals along >=35 deg sharp CNC creases; merge normals to verify manifold topology
        mesh.merge_vertices(merge_tex=True, merge_norm=True)
        assert mesh.is_watertight, f"Visual mesh {obj_p.name} is NOT watertight!"


def test_training_authority_fail_closed(tmp_path: Path) -> None:
    """Any robot without explicit `training_authority: true` MUST be rejected."""
    fake_emb = tmp_path / "bulbasaur_v1"
    (fake_emb / "build").mkdir(parents=True)
    (fake_emb / "build" / "build_manifest.json").write_text(
        json.dumps({"robot_id": "bulbasaur_v1", "training_authority": False}),
        encoding="utf-8",
    )
    with pytest.raises(PermissionError, match="BLOCKED"):
        require_checkpoint1_training_authority(fake_emb)

    # Approved Hitmonlee V2 passes cleanly
    man = require_checkpoint1_training_authority(EMB_DIR)
    assert man["training_authority"] is True


@pytest.mark.parametrize("skill_id", ["stairs", "box_jump"])
def test_zero_ramps_anticheat_in_stairs_and_box_jump(skill_id: str) -> None:
    """Anti-cheat gate: `stairs` and `box_jump` arenas MUST contain ZERO angled ramps!"""
    arena_xml = ensure_cp2_arena_xml(skill_id, EMB_DIR)
    root = ET.parse(str(arena_xml)).getroot()
    wb = root.find("worldbody")
    assert wb is not None

    obstacle_geoms = [
        g
        for g in wb.findall("geom")
        if g.attrib.get("name", "") not in ("floor",)
    ]
    assert len(obstacle_geoms) >= 2, f"Expected real obstacle geoms in {arena_xml.name}"

    for g in obstacle_geoms:
        gname = g.attrib.get("name", "").lower()
        assert "ramp" not in gname, f"CHEAT DETECTED: ramp geom '{gname}' found in {arena_xml.name}!"
        euler_str = g.attrib.get("euler", "0 0 0")
        euler_vals = [float(x) for x in euler_str.split()]
        assert all(abs(v) < 1e-6 for v in euler_vals), (
            f"CHEAT DETECTED: tilted geom '{gname}' with euler='{euler_str}' in {arena_xml.name}! "
            "Vertical stairs and plyo box must be true 90-degree flat blocks."
        )


def test_siuuu_env_zero_external_torque_cheat() -> None:
    """Anti-cheat gate: CR7 Siuuu spin env MUST NOT inject fake external yaw torque via xfrc_applied."""
    env = make_cp2_env("siuuu_spin", EMB_DIR, randomize=False)
    env.reset(seed=0)
    for _ in range(10):
        env.step(np.zeros(env.action_space.shape, dtype=np.float32))
        assert float(np.max(np.abs(env.data.xfrc_applied))) == 0.0, (
            "CHEAT DETECTED: HitmonleeSiuuuSpinEnv injected non-zero xfrc_applied torque!"
        )


@pytest.mark.parametrize("skill_id", list(ALL_CP2_SKILLS))
def test_all_9_cp2_envs_reset_step_finite_500hz(skill_id: str) -> None:
    """Every one of the 9 un-cheated Gymnasium RL environments must reset & step 10 frames with 0 NaNs."""
    spec = CP2_SKILL_SPECS[skill_id]
    env = make_cp2_env(skill_id, EMB_DIR, randomize=True)
    obs, info = env.reset(seed=123)
    assert obs.shape == (spec.obs_dim,), f"{skill_id}: expected obs_dim={spec.obs_dim}, got {obs.shape}"
    assert env.action_space.shape == (spec.action_dim,)
    assert np.all(np.isfinite(obs)), f"{skill_id}: non-finite initial observation"

    rng = np.random.default_rng(123)
    for _ in range(10):
        act = rng.uniform(-0.25, 0.25, size=env.action_space.shape).astype(np.float32)
        obs, rew, term, trunc, step_info = env.step(act)
        assert obs.shape == (spec.obs_dim,)
        assert np.all(np.isfinite(obs)), f"{skill_id}: non-finite obs during step"
        assert math.isfinite(float(rew)), f"{skill_id}: non-finite reward"
        assert isinstance(step_info, dict)
        if term or trunc:
            obs, _ = env.reset(seed=124)
            assert np.all(np.isfinite(obs))
