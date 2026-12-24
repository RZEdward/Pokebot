"""
Blender 5.3 Cycles Headless Worker — Per-Zone Zoomed Visual Audit Renderer

Invoked by `zone_audit.py`. Loads the embodiment's assembled rig via `render_studio.py`,
reads `spec/zone_checklist_and_joinery.json`, and renders crisp zoomed close-up Cycles views
of EVERY anatomical zone so zero local defects (feet, elbows, hands, knees, pelvis, torso)
can ever hide behind a whole-body turnaround or global IoU score.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Import studio builder from sibling render_studio.py
THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

from render_studio import apply_pose, build_robot_scene  # noqa: E402


def look_at(cam, loc: tuple[float, float, float], tgt: tuple[float, float, float]) -> None:
    cam.location = Vector(loc)
    direction = Vector(tgt) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _cam_offset_for_view(view_name: str, dist: float) -> tuple[float, float, float]:
    if view_name == "front":
        return (dist * 1.15, 0.0, dist * 0.04)
    if view_name == "rear":
        return (-dist * 1.15, 0.0, dist * 0.06)
    if view_name == "side_left":
        return (0.0, -dist * 1.15, dist * 0.04)
    if view_name == "side_right":
        return (0.0, dist * 1.15, dist * 0.04)
    # three_quarter (hero front-left 3/4)
    return (dist * 0.88, -dist * 0.78, dist * 0.14)


def main() -> None:
    argv = sys.argv
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    emb_dir = Path(args[0]).resolve()
    samples = int(args[1]) if len(args) > 1 else 20
    res_px = int(args[2]) if len(args) > 2 else 640

    spec_path = emb_dir / "spec" / "zone_checklist_and_joinery.json"
    cfg = json.loads(spec_path.read_text(encoding="utf-8"))
    zones = cfg["zones"]

    out_dir = emb_dir / "renders" / "zones"
    out_dir.mkdir(parents=True, exist_ok=True)

    scene, cam, joints, pushrod_pairs = build_robot_scene(emb_dir / "build" / "meshes")
    scene.render.resolution_x = res_px
    scene.render.resolution_y = res_px
    scene.cycles.samples = samples
    cam.data.type = "PERSP"
    cam.data.lens = 85.0

    # Natural locked A-pose standing posture matching front_apose_locked.png
    apose = {
        "left_shoulder_roll": 15.0,
        "right_shoulder_roll": -15.0,
        "left_elbow": -10.0,
        "right_elbow": -10.0,
        "left_hip_roll": 3.5,
        "right_hip_roll": -3.5,
        "left_ankle_roll": -3.5,
        "right_ankle_roll": 3.5,
        "fingers": 16.0,
    }
    apply_pose(joints, pushrod_pairs, apose)

    for z in zones:
        zid = z["zone_id"]
        tgt = tuple(float(x) for x in z.get("camera_target_m", [0.0, 0.0, 0.7]))
        dist = float(z.get("camera_dist_m", 0.42))
        views = z.get("cam_views", ["front", "three_quarter"])[:2]
        for v_idx, vname in enumerate(views):
            dx, dy, dz = _cam_offset_for_view(vname, dist)
            cam_pos = (tgt[0] + dx, tgt[1] + dy, tgt[2] + dz)
            look_at(cam, cam_pos, tgt)
            out_p = out_dir / f"raw_{zid}_{v_idx}_{vname}.png"
            scene.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            print(f"  [ZoneAudit] Rendered {out_p.name}", flush=True)


if __name__ == "__main__":
    main()
