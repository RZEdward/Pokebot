"""
Live Training Telemetry Logger (JSONL + Optional TensorBoard) & Multi-Robot Tiled Progress Grid Renderer.

Supports both:
  - Live metric streaming (`training_metrics.jsonl` + TensorBoard if installed) during CPU/GPU PPO training.
  - Multi-robot side-by-side tiled progress MP4s (`2x2` or `3x2` grid of parallel seeds or training checkpoints
    e.g. Step 0k -> 100k -> 250k -> 400k) so you can visually watch N robots learning at once!
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import sys
import time
from pathlib import Path
from typing import Any, Iterator

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw


@contextlib.contextmanager
def prevent_system_sleep() -> Iterator[None]:
    """
    Prevent Windows from entering System Sleep while an overnight RL training run is active,
    while still allowing the laptop screen to turn off cleanly (`ES_CONTINUOUS | ES_SYSTEM_REQUIRED`).
    Automatically restores normal sleep policy when training finishes or exits.
    """
    es_continuous = 0x80000000
    es_system_required = 0x00000001
    active = False
    if sys.platform == "win32":
        try:
            ctypes.windll.kernel32.SetThreadExecutionState(es_continuous | es_system_required)
            active = True
        except Exception:
            active = False
    try:
        yield
    finally:
        if active and sys.platform == "win32":
            try:
                ctypes.windll.kernel32.SetThreadExecutionState(es_continuous)
            except Exception:
                pass


class TrainingTelemetryLogger:
    """Lightweight, zero-bloat JSONL + optional TensorBoard telemetry logger for any Pokebot RL run."""

    def __init__(self, log_dir: str | Path, run_name: str = "ppo_run") -> None:
        self.log_dir = Path(log_dir).resolve()
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.run_name = run_name
        self.jsonl_path = self.log_dir / f"{run_name}_telemetry.jsonl"
        self.t0 = time.perf_counter()
        self.records: list[dict[str, Any]] = []
        self._tb_writer = None
        try:
            from torch.utils.tensorboard import SummaryWriter  # type: ignore
            self._tb_writer = SummaryWriter(log_dir=str(self.log_dir / "tb" / run_name))
        except Exception:
            self._tb_writer = None

    def log(self, step: int, metrics: dict[str, float]) -> dict[str, Any]:
        rec = {
            "step": int(step),
            "wall_s": round(time.perf_counter() - self.t0, 2),
            **{k: round(float(v), 4) for k, v in metrics.items()},
        }
        self.records.append(rec)
        with self.jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        if self._tb_writer is not None:
            for k, v in metrics.items():
                self._tb_writer.add_scalar(k, float(v), int(step))
        return rec

    def close(self) -> None:
        if self._tb_writer is not None:
            self._tb_writer.flush()
            self._tb_writer.close()


def stitch_tiled_video_grid(
    tile_streams: list[tuple[str, list[np.ndarray]]],
    out_mp4: str | Path,
    *,
    cols: int = 2,
    tile_size: tuple[int, int] = (640, 360),
    fps: int = 25,
    header_title: str = "POKEBOT MULTI-ROBOT PARALLEL SIMULATION GRID",
) -> Path:
    """
    Combine N parallel rollout frame streams (`[(label, frames), ...]`) into one synchronized
    tiled MP4 grid (e.g., 2x2 showing 4 parallel seeds or 4 training stages side-by-side).
    """
    if not tile_streams:
        raise ValueError("tile_streams must be non-empty")
    out_p = Path(out_mp4).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    tw, th = tile_size
    n_tiles = len(tile_streams)
    rows = (n_tiles + cols - 1) // cols
    pad = 8
    top_h = 38
    lbl_h = 22
    W = cols * tw + (cols + 1) * pad
    H = top_h + rows * (th + lbl_h + pad) + pad
    # Ensure H/W divisible by 16 for clean H.264 encoding
    W = ((W + 15) // 16) * 16
    H = ((H + 15) // 16) * 16

    n_frames = max(len(frames) for _, frames in tile_streams)
    with imageio.get_writer(str(out_p), fps=fps, codec="libx264", quality=8, macro_block_size=16) as writer:
        for f_i in range(n_frames):
            canvas = Image.new("RGB", (W, H), (14, 18, 26))
            dr = ImageDraw.Draw(canvas)
            dr.text((pad + 4, 10), f"{header_title}  |  t = {f_i / max(1, fps):4.2f} s  ({n_tiles} parallel sims)", fill=(235, 186, 132))
            for t_i, (label, frames) in enumerate(tile_streams):
                r = t_i // cols
                c = t_i % cols
                x0 = pad + c * (tw + pad)
                y0 = top_h + r * (th + lbl_h + pad)
                dr.text((x0 + 4, y0 + 2), label, fill=(205, 220, 236))
                src_frame = frames[min(f_i, len(frames) - 1)]
                tile_im = Image.fromarray(src_frame).resize((tw, th), Image.LANCZOS)
                canvas.paste(tile_im, (x0, y0 + lbl_h))
            writer.append_data(np.asarray(canvas))
    return out_p
