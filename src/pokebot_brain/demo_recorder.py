"""LeRobot-Compatible Episode Demonstration Dataset Recorder (`demo_recorder.py`).

Records teleop or autonomous episodes (34-DOF joint states, actions, 6x tactile fingertip forces,
eye & right-wrist camera frames, and natural-language task instructions) into self-contained
episode directories (`meta.json` + `trajectory.npz`) ready for downstream `pi0` / `GR00T` /
`OpenVLA` / `LeRobot` fine-tuning.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(frozen=True)
class DemoFrame:
    timestamp_s: float
    joint_q_rad: np.ndarray
    joint_qd_rad_s: np.ndarray
    action_rad: np.ndarray
    tactile_forces_n: np.ndarray
    wrist_cam_rgb: np.ndarray | None = None
    eye_cam_rgb: np.ndarray | None = None


class DemoDatasetRecorder:
    """Records structured demonstration episodes for future VLA fine-tuning."""

    def __init__(self, dataset_root: str | Path, *, robot_id: str = "hitmonlee_v2") -> None:
        self.dataset_root = Path(dataset_root).resolve()
        self.robot_id = robot_id
        self._active_episode_id: str | None = None
        self._task_instruction: str = ""
        self._frames: list[DemoFrame] = []

    def start_episode(self, episode_id: str, task_instruction: str) -> None:
        self._active_episode_id = episode_id
        self._task_instruction = task_instruction
        self._frames = []

    def append_frame(self, frame: DemoFrame) -> None:
        if self._active_episode_id is None:
            raise RuntimeError("Call start_episode() before append_frame().")
        self._frames.append(frame)

    def finish_and_save(self, *, extra_meta: dict[str, Any] | None = None) -> Path:
        if self._active_episode_id is None:
            raise RuntimeError("No active episode to save.")
        ep_dir = self.dataset_root / self._active_episode_id
        ep_dir.mkdir(parents=True, exist_ok=True)

        ts = np.asarray([f.timestamp_s for f in self._frames], dtype=np.float64)
        q = np.asarray([f.joint_q_rad for f in self._frames], dtype=np.float32)
        qd = np.asarray([f.joint_qd_rad_s for f in self._frames], dtype=np.float32)
        act = np.asarray([f.action_rad for f in self._frames], dtype=np.float32)
        tact = np.asarray([f.tactile_forces_n for f in self._frames], dtype=np.float32)

        arrays: dict[str, np.ndarray] = {
            "timestamp_s": ts,
            "observation.state.q": q,
            "observation.state.qd": qd,
            "action": act,
            "observation.tactile_n": tact,
        }
        if self._frames and self._frames[0].wrist_cam_rgb is not None:
            arrays["observation.images.wrist_right"] = np.asarray(
                [f.wrist_cam_rgb for f in self._frames], dtype=np.uint8
            )
        if self._frames and self._frames[0].eye_cam_rgb is not None:
            arrays["observation.images.eye_front"] = np.asarray(
                [f.eye_cam_rgb for f in self._frames], dtype=np.uint8
            )

        np.savez_compressed(ep_dir / "trajectory.npz", **arrays)
        meta = {
            "format": "lerobot_v2_pokebot",
            "robot_id": self.robot_id,
            "episode_id": self._active_episode_id,
            "task_instruction": self._task_instruction,
            "num_frames": len(self._frames),
            "fps": 20,
            "saved_at_unix": time.time(),
            "arrays": {k: list(v.shape) for k, v in arrays.items()},
            "extra": extra_meta or {},
        }
        (ep_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        # Also emit exact Hugging Face LeRobot v2 + NVIDIA GR00T `modality.json` dataset metadata!
        meta_dir = self.dataset_root / "meta"
        data_dir = self.dataset_root / "data" / "chunk-000"
        meta_dir.mkdir(parents=True, exist_ok=True)
        data_dir.mkdir(parents=True, exist_ok=True)
        ep_idx = len(list((meta_dir / "episodes.jsonl").read_text(encoding="utf-8").splitlines())) if (meta_dir / "episodes.jsonl").exists() else 0
        with (meta_dir / "episodes.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"episode_index": ep_idx, "episode_id": self._active_episode_id, "tasks": [self._task_instruction], "length": len(self._frames)}, ensure_ascii=False) + "\n")
        with (meta_dir / "tasks.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"task_index": ep_idx, "task": self._task_instruction}, ensure_ascii=False) + "\n")
        (meta_dir / "info.json").write_text(
            json.dumps(
                {
                    "codebase_version": "v2.1",
                    "robot_type": self.robot_id,
                    "fps": 20,
                    "total_episodes": ep_idx + 1,
                    "features": {k: {"dtype": str(v.dtype), "shape": list(v.shape[1:])} for k, v in arrays.items()},
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        (meta_dir / "modality.json").write_text(
            json.dumps(
                {
                    "state": {
                        "left_leg": {"start": 0, "end": 6},
                        "left_arm": {"start": 6, "end": 11},
                        "left_hand": {"start": 11, "end": 17},
                        "right_leg": {"start": 17, "end": 23},
                        "right_arm": {"start": 23, "end": 28},
                        "right_hand": {"start": 28, "end": 34},
                    },
                    "action": {"locomotion_upper_16dof": {"start": 0, "end": 16}},
                    "tactile": {"fingertips_6x": {"start": 0, "end": 6}},
                    "video": {
                        "eye_front": {"original_key": "observation.images.eye_front"},
                        "wrist_right": {"original_key": "observation.images.wrist_right"},
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        self._active_episode_id = None
        self._frames = []
        return ep_dir
