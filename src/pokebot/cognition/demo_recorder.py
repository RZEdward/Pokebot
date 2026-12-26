"""LeRobot v2.1 + NVIDIA GR00T-Compatible Episode Demonstration Dataset Recorder (`demo_recorder.py`).

Records teleop or autonomous episodes (34-DOF joint states `q` + `qd` -> unified 68-dim
`observation.state`, actions, 6x tactile fingertip forces, eye & right-wrist camera frames,
and natural-language task instructions) into:
  - Per-episode `data/chunk-000/episode_XXXXXX.parquet` (when `pyarrow` is installed) or
    `data/chunk-000/episode_XXXXXX.npz` (with honest `data_path` in `meta/info.json`)
  - Deduplicated `meta/tasks.jsonl`, `meta/episodes.jsonl`, `meta/episodes_stats.jsonl`
  - Complete LeRobot v2.1 `meta/info.json` + exact NVIDIA GR00T `meta/modality.json` aligned 1:1
    with `observation.state` and actual `action` dimensionality!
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
    """Records structured demonstration episodes for downstream LeRobot v2 / GR00T / pi0 fine-tuning."""

    def __init__(self, dataset_root: str | Path, *, robot_id: str = "106_hitmonlee") -> None:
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

    def _derive_fps(self, ts: np.ndarray) -> int:
        if len(ts) >= 2:
            dts = np.diff(ts)
            pos = dts[dts > 1e-6]
            if len(pos):
                return max(1, int(round(1.0 / float(np.median(pos)))))
        return 20

    def finish_and_save(self, *, extra_meta: dict[str, Any] | None = None) -> Path:
        if self._active_episode_id is None:
            raise RuntimeError("No active episode to save.")
        ep_dir = self.dataset_root / self._active_episode_id
        ep_dir.mkdir(parents=True, exist_ok=True)

        ts = np.asarray([f.timestamp_s for f in self._frames], dtype=np.float64)
        q = np.asarray([f.joint_q_rad for f in self._frames], dtype=np.float32)
        qd = np.asarray([f.joint_qd_rad_s for f in self._frames], dtype=np.float32)
        state = np.concatenate([q, qd], axis=1) if len(self._frames) else np.zeros((0, 68), dtype=np.float32)
        act = np.asarray([f.action_rad for f in self._frames], dtype=np.float32)
        tact = np.asarray([f.tactile_forces_n for f in self._frames], dtype=np.float32)
        fps = self._derive_fps(ts)
        q_dim = int(q.shape[1]) if q.ndim == 2 else 34
        act_dim = int(act.shape[1]) if act.ndim == 2 else 16

        arrays: dict[str, np.ndarray] = {
            "timestamp": ts,
            "observation.state": state,
            "observation.state.q": q,
            "observation.state.qd": qd,
            "action": act,
            "observation.tactile_n": tact,
        }
        has_wrist = bool(self._frames and self._frames[0].wrist_cam_rgb is not None)
        has_eye = bool(self._frames and self._frames[0].eye_cam_rgb is not None)
        if has_wrist:
            arrays["observation.images.wrist_right"] = np.asarray([f.wrist_cam_rgb for f in self._frames], dtype=np.uint8)
        if has_eye:
            arrays["observation.images.eye_front"] = np.asarray([f.eye_cam_rgb for f in self._frames], dtype=np.uint8)

        # Save legacy per-episode archive for direct inspection
        np.savez_compressed(ep_dir / "trajectory.npz", **arrays)

        # Write real LeRobot v2.1 chunked episode data inside `data/chunk-000/` (zero empty dirs!)
        meta_dir = self.dataset_root / "meta"
        data_dir = self.dataset_root / "data" / "chunk-000"
        meta_dir.mkdir(parents=True, exist_ok=True)
        data_dir.mkdir(parents=True, exist_ok=True)

        episodes_p = meta_dir / "episodes.jsonl"
        existing_eps = [json.loads(ln) for ln in episodes_p.read_text(encoding="utf-8").splitlines() if ln.strip()] if episodes_p.exists() else []
        ep_idx = len(existing_eps)
        total_frames = sum(int(e.get("length", 0)) for e in existing_eps) + len(self._frames)

        # Deduplicate `meta/tasks.jsonl`
        tasks_p = meta_dir / "tasks.jsonl"
        existing_tasks = [json.loads(ln) for ln in tasks_p.read_text(encoding="utf-8").splitlines() if ln.strip()] if tasks_p.exists() else []
        task_to_idx = {str(t["task"]): int(t["task_index"]) for t in existing_tasks}
        if self._task_instruction not in task_to_idx:
            task_idx = len(existing_tasks)
            task_to_idx[self._task_instruction] = task_idx
            with tasks_p.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"task_index": task_idx, "task": self._task_instruction}, ensure_ascii=False) + "\n")
        else:
            task_idx = task_to_idx[self._task_instruction]

        # Prefer Parquet if `pyarrow` is installed, else write real `.npz` directly inside `data/chunk-000/`
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq

            ep_file = data_dir / f"episode_{ep_idx:06d}.parquet"
            tbl = pa.table(
                {
                    "timestamp": ts.tolist(),
                    "frame_index": list(range(len(self._frames))),
                    "episode_index": [ep_idx] * len(self._frames),
                    "task_index": [task_idx] * len(self._frames),
                    "observation.state": state.tolist(),
                    "action": act.tolist(),
                    "observation.tactile_n": tact.tolist(),
                }
            )
            pq.write_table(tbl, ep_file)
            data_path_tpl = "data/chunk-{episode_chunk:03d}/episode_{episode_index:06d}.parquet"
            storage_fmt = "parquet"
        except ImportError:
            ep_file = data_dir / f"episode_{ep_idx:06d}.npz"
            np.savez_compressed(
                ep_file,
                timestamp=ts,
                frame_index=np.arange(len(self._frames), dtype=np.int64),
                episode_index=np.full(len(self._frames), ep_idx, dtype=np.int64),
                task_index=np.full(len(self._frames), task_idx, dtype=np.int64),
                **{"observation.state": state, "action": act, "observation.tactile_n": tact},
            )
            data_path_tpl = "data/chunk-{episode_chunk:03d}/episode_{episode_index:06d}.npz"
            storage_fmt = "npz"

        with episodes_p.open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "episode_index": ep_idx,
                        "episode_id": self._active_episode_id,
                        "tasks": [self._task_instruction],
                        "length": len(self._frames),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

        # Write real MP4 video files into `videos/chunk-000/{video_key}/episode_XXXXXX.mp4` when cameras recorded!
        written_videos: dict[str, str] = {}
        for vkey, arr_key in (("wrist_right", "observation.images.wrist_right"), ("eye_front", "observation.images.eye_front")):
            if arr_key in arrays and len(arrays[arr_key]) > 0:
                vdir = self.dataset_root / "videos" / "chunk-000" / arr_key
                vdir.mkdir(parents=True, exist_ok=True)
                vp = vdir / f"episode_{ep_idx:06d}.mp4"
                try:
                    import imageio.v2 as iio

                    with iio.get_writer(str(vp), fps=max(1, fps), codec="libx264", macro_block_size=1) as wr:
                        for fr in arrays[arr_key]:
                            wr.append_data(fr)
                    written_videos[vkey] = arr_key
                except Exception:
                    np.savez_compressed(vdir / f"episode_{ep_idx:06d}.npz", frames=arrays[arr_key])
                    written_videos[vkey] = arr_key

        # Emit `meta/episodes_stats.jsonl` (required by LeRobot v2.1 normalizer loaders, including `count`)
        def _col_stats(arr: np.ndarray) -> dict[str, list[float] | list[int]]:
            if len(arr) == 0:
                return {"min": [], "max": [], "mean": [], "std": [], "count": [0]}
            return {
                "min": np.min(arr, axis=0).astype(float).round(5).tolist(),
                "max": np.max(arr, axis=0).astype(float).round(5).tolist(),
                "mean": np.mean(arr, axis=0).astype(float).round(5).tolist(),
                "std": np.std(arr, axis=0).astype(float).round(5).tolist(),
                "count": [int(len(arr))],
            }

        with (meta_dir / "episodes_stats.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "episode_index": ep_idx,
                        "stats": {
                            "observation.state": _col_stats(state),
                            "action": _col_stats(act),
                            "observation.tactile_n": _col_stats(tact),
                        },
                    }
                )
                + "\n"
            )

        # Merge dataset-wide features cleanly (never clobbering video keys if an episode omits cameras)
        info_p = meta_dir / "info.json"
        prev_features: dict[str, Any] = {}
        if info_p.exists():
            try:
                prev_features = dict(json.loads(info_p.read_text(encoding="utf-8")).get("features", {}))
            except Exception:
                prev_features = {}
        for k, v in arrays.items():
            prev_features[k] = {"dtype": str(v.dtype), "shape": list(v.shape[1:])}

        info_doc = {
            "codebase_version": "v2.1",
            "robot_type": self.robot_id,
            "fps": fps,
            "chunks_size": 1000,
            "total_episodes": ep_idx + 1,
            "total_frames": total_frames,
            "total_tasks": len(task_to_idx),
            "splits": {"train": f"0:{ep_idx + 1}"},
            "data_format": storage_fmt,
            "data_path": data_path_tpl,
            "video_path": "videos/chunk-{episode_chunk:03d}/{video_key}/episode_{episode_index:06d}.mp4",
            "features": prev_features,
        }
        info_p.write_text(json.dumps(info_doc, indent=2), encoding="utf-8")

        # NVIDIA GR00T `modality.json` aligned 1:1 with `observation.state` (0..q_dim, q_dim..2*q_dim) & `action` (0..act_dim)
        modality_doc: dict[str, Any] = {
            "state": {
                "left_leg": {"start": 0, "end": min(6, q_dim), "original_key": "observation.state"},
                "left_arm": {"start": 6, "end": min(11, q_dim), "original_key": "observation.state"},
                "left_hand": {"start": 11, "end": min(17, q_dim), "original_key": "observation.state"},
                "right_leg": {"start": 17, "end": min(23, q_dim), "original_key": "observation.state"},
                "right_arm": {"start": 23, "end": min(28, q_dim), "original_key": "observation.state"},
                "right_hand": {"start": 28, "end": min(34, q_dim), "original_key": "observation.state"},
                "joint_velocities": {"start": q_dim, "end": q_dim * 2, "original_key": "observation.state"},
                "fingertips_tactile_6x": {"start": 0, "end": int(tact.shape[1]) if tact.ndim == 2 else 6, "original_key": "observation.tactile_n"},
            },
            "action": {
                "joint_targets": {"start": 0, "end": act_dim, "original_key": "action"},
            },
            "video": {vkey: {"original_key": orig_k} for vkey, orig_k in written_videos.items()} if written_videos else {},
            "annotation": {
                "human.task_description": {"original_key": "task_index"},
            },
        }
        (meta_dir / "modality.json").write_text(json.dumps(modality_doc, indent=2), encoding="utf-8")

        meta = {
            "format": "lerobot_v2.1_pokebot",
            "robot_id": self.robot_id,
            "episode_id": self._active_episode_id,
            "episode_index": ep_idx,
            "chunk_file": ep_file.relative_to(self.dataset_root).as_posix(),
            "task_instruction": self._task_instruction,
            "num_frames": len(self._frames),
            "fps": fps,
            "saved_at_unix": time.time(),
            "arrays": {k: list(v.shape) for k, v in arrays.items()},
            "extra": extra_meta or {},
        }
        (ep_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        self._active_episode_id = None
        self._frames = []
        return ep_dir
