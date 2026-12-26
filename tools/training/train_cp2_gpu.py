"""Cloud GPU Parallel RL Trainer for Checkpoint 2 (`tools/training/train_cp2_gpu.py`).

Designed to run straight out of the box on a rented Cloud GPU instance
(RunPod / Lambda Labs / Vast.ai — RTX 4090, L40S, or A100 with 16–64 CPU cores):

  # Train a single skill (e.g., real 90-deg vertical stairs or CR7 Siuuu spin):
  python tools/training/train_cp2_gpu.py --skill stairs --n-envs 32 --steps 3000000 --device cuda

  # Train ALL 9 honest Checkpoint 2 skills sequentially:
  python tools/training/train_cp2_gpu.py --skill all --n-envs 32 --steps 2000000 --device cuda

  # Dry-run verification on laptop CPU (zero training waste):
  python tools/training/train_cp2_gpu.py --skill stairs --dry-run

Saves per-skill:
  - `embodiments/<robot>/policies/<skill>/policy.zip`
  - `embodiments/<robot>/policies/<skill>/vecnorm.pkl`
  - `embodiments/<robot>/policies/<skill>/best/best_model.zip`
  - `embodiments/<robot>/policies/<skill>/replay_bundle.npz` (ready for Tier 1B Blender Cycles!)
  - TensorBoard logs under `embodiments/<robot>/reports/tb_cp2/<skill>/`
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback, EvalCallback
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv, VecNormalize

from pokebot.factory.render.render_mujoco_cycles import export_mujoco_replay_bundle
from pokebot.sim.training.checkpoint2_rl import require_checkpoint1_training_authority
from pokebot.sim.training.cp2_envs import ALL_CP2_SKILLS, CP2_SKILL_SPECS, ensure_cp2_arena_xml, make_cp2_env


def _make_worker_fn(skill_id: str, emb_dir: Path, seed: int, randomize: bool) -> Callable:
    def _init():
        os.environ["OMP_NUM_THREADS"] = "1"
        os.environ["MKL_NUM_THREADS"] = "1"
        torch.set_num_threads(1)
        env = make_cp2_env(skill_id, emb_dir, randomize=randomize)
        env.reset(seed=seed)
        return Monitor(env)

    return _init


def _linear_schedule(initial_lr: float) -> Callable[[float], float]:
    def _lr(progress_remaining: float) -> float:
        return max(1e-5, initial_lr * float(progress_remaining))

    return _lr


def train_skill_gpu(
    emb_dir: Path,
    skill_id: str,
    *,
    n_envs: int = 32,
    total_timesteps: int | None = None,
    device: str = "auto",
    seed: int = 42,
    resume: bool = True,
    export_cycles_bundle: bool = True,
    dry_run: bool = False,
) -> dict:
    """Train a single honest Checkpoint 2 skill with vectorized PPO + VecNormalize."""
    spec = CP2_SKILL_SPECS[skill_id]
    steps = int(total_timesteps if total_timesteps is not None else spec.recommended_gpu_steps)
    arena_xml = ensure_cp2_arena_xml(skill_id, emb_dir)

    pol_dir = emb_dir / "policies" / skill_id
    pol_dir.mkdir(parents=True, exist_ok=True)
    best_dir = pol_dir / "best"
    ckpt_dir = pol_dir / "checkpoints"
    tb_dir = emb_dir / "reports" / "tb_cp2" / skill_id

    if dry_run:
        env = make_cp2_env(skill_id, emb_dir, randomize=True)
        obs, _ = env.reset(seed=seed)
        assert np.all(np.isfinite(obs)), f"Non-finite initial obs in {skill_id}"
        for _ in range(5):
            obs, rew, term, trunc, _ = env.step(np.zeros(env.action_space.shape, dtype=np.float32))
            assert np.all(np.isfinite(obs)) and np.isfinite(rew), f"Non-finite step in {skill_id}"
            if term or trunc:
                break
        return {
            "skill_id": skill_id,
            "mode": "dry_run",
            "arena_xml": str(arena_xml),
            "obs_dim": int(env.observation_space.shape[0]),
            "action_dim": int(env.action_space.shape[0]),
            "planned_steps": steps,
            "n_envs": n_envs,
            "device": device,
            "ok": True,
        }

    resolved_device = "cuda" if (device == "auto" and torch.cuda.is_available()) else ("cpu" if device == "auto" else device)
    print(
        f"[GPU-TRAIN] Skill={skill_id} | envs={n_envs} | steps={steps:,} | device={resolved_device} | arena={arena_xml.name}",
        flush=True,
    )

    env_fns = [_make_worker_fn(skill_id, emb_dir, seed + i * 17, randomize=True) for i in range(max(1, n_envs))]
    raw_vec = SubprocVecEnv(env_fns, start_method="spawn") if n_envs > 1 else DummyVecEnv(env_fns)

    pol_zip = pol_dir / "policy.zip"
    vn_pkl = pol_dir / "vecnorm.pkl"

    if resume and pol_zip.exists() and vn_pkl.exists():
        print(f"  Resuming from existing checkpoint: {pol_zip}", flush=True)
        vec_env = VecNormalize.load(str(vn_pkl), raw_vec)
        vec_env.training = True
        vec_env.norm_reward = True
        model = PPO.load(str(pol_zip), env=vec_env, device=resolved_device)
    else:
        vec_env = VecNormalize(raw_vec, norm_obs=True, norm_reward=True, clip_obs=10.0)
        # Larger MLP for high-DOF athletic coordination on GPU
        net_arch = dict(pi=[256, 256, 128], vf=[256, 256, 128])
        n_steps_per_env = max(128, 4096 // max(1, n_envs))
        model = PPO(
            "MlpPolicy",
            vec_env,
            learning_rate=_linear_schedule(3.0e-4),
            n_steps=n_steps_per_env,
            batch_size=512 if n_envs >= 8 else 128,
            n_epochs=8,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            ent_coef=0.003,
            max_grad_norm=0.8,
            policy_kwargs={"net_arch": net_arch},
            tensorboard_log=str(tb_dir),
            device=resolved_device,
            seed=seed,
            verbose=1,
        )

    eval_raw = DummyVecEnv([_make_worker_fn(skill_id, emb_dir, seed + 9999, randomize=False)])
    eval_vec = VecNormalize(eval_raw, training=False, norm_reward=False, clip_obs=10.0)
    eval_vec.obs_rms = vec_env.obs_rms

    callbacks = [
        CheckpointCallback(
            save_freq=max(10_000, steps // (10 * max(1, n_envs))),
            save_path=str(ckpt_dir),
            name_prefix=f"{skill_id}_ppo",
        ),
        EvalCallback(
            eval_vec,
            best_model_save_path=str(best_dir),
            log_path=str(pol_dir / "eval_logs"),
            eval_freq=max(10_000, steps // (12 * max(1, n_envs))),
            n_eval_episodes=3,
            deterministic=True,
        ),
    ]

    t0 = time.perf_counter()
    model.learn(total_timesteps=steps, callback=callbacks, progress_bar=False)
    elapsed_s = time.perf_counter() - t0

    model.save(str(pol_zip))
    vec_env.save(str(vn_pkl))
    vec_env.close()
    eval_vec.close()

    bundle_path = None
    if export_cycles_bundle:
        eval_env = make_cp2_env(skill_id, emb_dir, randomize=False)
        eval_vn = VecNormalize.load(str(vn_pkl), DummyVecEnv([lambda: make_cp2_env(skill_id, emb_dir, randomize=False)]))
        eval_vn.training = False
        eval_vn.norm_reward = False
        obs, _ = eval_env.reset(seed=0)
        qpos_log = []
        for s in range(min(400, eval_env.max_steps)):
            nobs = eval_vn.normalize_obs(obs[None, :])[0]
            act, _ = model.predict(nobs, deterministic=True)
            obs, _, term, trunc, _ = eval_env.step(act)
            if s % 2 == 0:
                qpos_log.append(eval_env.data.qpos.copy())
            if term or trunc:
                break
        if qpos_log:
            bundle_path = pol_dir / "replay_bundle.npz"
            export_mujoco_replay_bundle(
                arena_xml,
                qpos_log,
                bundle_path,
                fps=25,
                title=f"Hitmonlee V2 — {spec.title} (GPU PPO -> Cycles)",
                subtitle=f"{steps:,} GPU Steps | Un-Cheated Real Arena",
            )

    summary = {
        "skill_id": skill_id,
        "steps_trained": steps,
        "n_envs": n_envs,
        "device": resolved_device,
        "elapsed_s": round(elapsed_s, 1),
        "policy_zip": str(pol_zip),
        "vecnorm_pkl": str(vn_pkl),
        "cycles_bundle": str(bundle_path) if bundle_path else None,
    }
    (pol_dir / "train_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[GPU-TRAIN] Finished {skill_id} in {elapsed_s/60.0:.1f} min -> {pol_zip}", flush=True)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Cloud GPU PPO Trainer for Pokebot Checkpoint 2")
    parser.add_argument("--robot", default="106_hitmonlee")
    parser.add_argument("--skill", default="all", help=f"'all' or one of: {', '.join(ALL_CP2_SKILLS)}")
    parser.add_argument("--n-envs", type=int, default=32, help="Parallel SubprocVecEnv workers (32-64 on cloud GPU)")
    parser.add_argument("--steps", type=int, default=None, help="Override timesteps per skill (default: skill spec)")
    parser.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-resume", action="store_true", help="Train from scratch even if policy.zip exists")
    parser.add_argument("--dry-run", action="store_true", help="Verify env/arena/obs/step without running PPO training")
    args = parser.parse_args()

    emb = (REPO_ROOT / "embodiments" / args.robot).resolve()
    require_checkpoint1_training_authority(emb)

    targets = list(ALL_CP2_SKILLS) if args.skill == "all" else [args.skill]
    for sid in targets:
        if sid not in CP2_SKILL_SPECS:
            raise ValueError(f"Unknown skill '{sid}'. Valid: all, {', '.join(ALL_CP2_SKILLS)}")

    summaries = []
    for sid in targets:
        res = train_skill_gpu(
            emb,
            sid,
            n_envs=args.n_envs,
            total_timesteps=args.steps,
            device=args.device,
            seed=args.seed,
            resume=not args.no_resume,
            dry_run=args.dry_run,
        )
        summaries.append(res)
    print(json.dumps({"robot": args.robot, "dry_run": args.dry_run, "results": summaries}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
