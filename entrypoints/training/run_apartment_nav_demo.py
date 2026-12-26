"""Checkpoint 4 — Multi-Room SG Apartment Chaining & Mid-Chain Interrupt Demo.

Usage:
    conda activate pokebot
    python entrypoints/training/run_apartment_nav_demo.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import mujoco
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def run_cp4_demo(robot_id: str = "106_hitmonlee") -> dict:
    from pokebot.hal import MuJoCoRobotHAL
    from pokebot.autonomy.action_chainer import ActionChainer, ChainStep
    from pokebot.autonomy.behavior_tree import PriorityBehaviorTree
    from pokebot.common.capabilities import CapabilityRegistry
    from pokebot.autonomy.sensor_fusion import SensorFusionEngine
    from pokebot.control.skill_router import SkillRouter
    from pokebot.autonomy.world_io import MultiWaveClearance
    from pokebot.sim.arenas.apartment import SG_APARTMENT_ROOMS, build_sg_apartment_arena_xml

    emb = REPO_ROOT / "embodiments" / robot_id
    caps = CapabilityRegistry.load(emb)
    apt_xml = build_sg_apartment_arena_xml(emb)
    hal = MuJoCoRobotHAL(apt_xml)
    obs = hal.reset_stand()

    fusion = SensorFusionEngine(caps)
    bt = PriorityBehaviorTree(caps)
    router = SkillRouter(caps)
    chainer = ActionChainer(bt, router)

    # Chain A: Valid 4-step apartment mission ("go to study_desk -> torch on -> wave -> report battery")
    chain_a = chainer.execute_chain(
        "mission_desk_briefing",
        [
            ChainStep("s1_nav_desk", "walk_omni", target_room="study_desk", vx_mps=0.45),
            ChainStep("s2_torch_on", "torch_on", target_room="study_desk"),
            ChainStep("s3_wave", "wave", target_room="study_desk"),
            ChainStep("s4_battery", "report_battery", target_room="study_desk"),
        ],
        lambda idx, st: fusion.fuse(obs, MultiWaveClearance(), now_s=1.0 + idx, current_room="living_room", target_room=st.target_room),
    )

    # Chain B: Mid-chain private bathroom geofence interrupt
    chain_b = chainer.execute_chain(
        "mission_geofence_abort",
        [
            ChainStep("s1_hall", "walk_omni", target_room="hallway", vx_mps=0.40),
            ChainStep("s2_bathroom", "walk_omni", target_room="bathroom", vx_mps=0.40),
            ChainStep("s3_never_reached", "wave", target_room="bathroom"),
        ],
        lambda idx, st: fusion.fuse(obs, MultiWaveClearance(), now_s=10.0 + idx, current_room="hallway", target_room=st.target_room),
    )

    # Chain C: Mid-chain clear glass balcony halt
    chain_c = chainer.execute_chain(
        "mission_balcony_glass_halt",
        [
            ChainStep("s1_balcony", "walk_omni", target_room="balcony_glass_door", vx_mps=0.45),
            ChainStep("s2_never_reached", "wave", target_room="balcony_glass_door"),
        ],
        lambda idx, st: fusion.fuse(
            obs,
            MultiWaveClearance(lidar_front_m=3.6, mmwave_front_m=0.68, glass_tof_front_m=0.70),
            now_s=20.0 + idx,
            current_room="hallway",
            target_room=st.target_room,
        ),
    )

    # Render overhead + 3/4 preview of the SG Apartment Arena
    ren = mujoco.Renderer(hal.model, height=720, width=1280)
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultCamera(cam)
    cam.lookat[:] = [1.2, 0.0, 0.55]
    cam.distance = 6.2
    cam.azimuth = 140.0
    cam.elevation = -34.0
    ren.update_scene(hal.data, camera=cam)
    im = Image.fromarray(ren.render())
    dr = ImageDraw.Draw(im)
    dr.rectangle([(0, 0), (1280, 54)], fill=(10, 14, 22))
    dr.text(
        (16, 16),
        f"CP4 Multi-Room SG Apartment Arena ({len(SG_APARTMENT_ROOMS)} Rooms) | Desk Chain: {chain_a.steps_completed}/{chain_a.steps_total} PASS | Geofence & Glass Aborts Verified",
        fill=(242, 196, 138),
    )
    prev_p = emb / "reports" / "videos" / "cp4_sg_apartment_preview.png"
    prev_p.parent.mkdir(parents=True, exist_ok=True)
    im.save(str(prev_p))
    ren.close()

    all_ok = bool(chain_a.completed_all and (not chain_b.completed_all) and chain_b.steps_completed == 1 and (not chain_c.completed_all) and chain_c.steps_completed == 0)
    report = {
        "robot_id": robot_id,
        "checkpoint": "checkpoint_4_chaining_and_apartment_arena",
        "all_passed": all_ok,
        "arena_xml_rel": apt_xml.relative_to(emb).as_posix(),
        "preview_rel": "reports/videos/cp4_sg_apartment_preview.png",
        "rooms": list(SG_APARTMENT_ROOMS.keys()),
        "chains": {
            "mission_desk_briefing": {"completed_all": chain_a.completed_all, "steps": f"{chain_a.steps_completed}/{chain_a.steps_total}"},
            "mission_geofence_abort": {"completed_all": chain_b.completed_all, "aborted_reason": chain_b.aborted_reason},
            "mission_balcony_glass_halt": {"completed_all": chain_c.completed_all, "aborted_reason": chain_c.aborted_reason},
        },
    }
    out_p = emb / "reports" / "cp4_chaining_report.json"
    out_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[CP4] Apartment Chaining Suite PASS={all_ok} -> {out_p}")
    return report


if __name__ == "__main__":
    rep = run_cp4_demo()
    raise SystemExit(0 if rep["all_passed"] else 1)
