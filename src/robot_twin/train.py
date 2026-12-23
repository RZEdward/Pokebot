"""Train and checkpoint a PPO proprioceptive standing controller."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv

from robot_twin.engineering.model_bundle import (
    ModelBundleError,
    checkpoint_bundle_identity,
    verify_model_bundle,
    verify_run_model_bundle,
)
from robot_twin.engineering.training_gate import reject_inspection_only_training
from robot_twin.env import CONFIG_PATH, ROOT, HumanoidBalanceEnv, load_config
from robot_twin.experiments import RunTelemetry, write_json_atomic


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--steps", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--run-dir", type=Path)
    ap.add_argument("--resume", type=Path, help="Resume from a saved Stable-Baselines3 checkpoint")
    embodiment = ap.add_mutually_exclusive_group()
    embodiment.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help="Robot embodiment/task config; defaults to the standard robot config",
    )
    embodiment.add_argument(
        "--model-bundle",
        type=Path,
        help="Verified MJCF bundle with a robot_config role",
    )
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--device", choices=["cpu", "cuda", "auto"], default="cpu")
    ap.add_argument("--torch-threads", type=int, default=2, help="Limit PyTorch CPU threads")
    ap.add_argument("--gamma", type=float, default=0.995, help="PPO discount factor")
    ap.add_argument(
        "--control-mode",
        choices=("direct", "ankle_pd_residual"),
        default="ankle_pd_residual",
        help="Learn direct targets or bounded residuals over the ankle-PD stabilizer",
    )
    ap.add_argument(
        "--residual-scale",
        type=float,
        default=None,
        help="Override residual amplitude from the robot config for this run",
    )
    a = ap.parse_args()
    if a.torch_threads < 1:
        ap.error("--torch-threads must be positive")
    if a.residual_scale is not None and not 0.0 <= a.residual_scale <= 1.0:
        ap.error("--residual-scale must be in [0, 1]")
    if not 0.0 < a.gamma <= 1.0:
        ap.error("--gamma must be in (0, 1]")
    if a.resume and not a.resume.is_file():
        ap.error(f"Resume checkpoint does not exist: {a.resume}")
    prior = {}
    prior_model = None
    if a.resume:
        source_manifest = a.resume.parent / "run.json"
        if source_manifest.is_file():
            prior = json.loads(source_manifest.read_text(encoding="utf-8"))
            source_mode = prior.get("control_mode", "direct")
            if source_mode != a.control_mode:
                ap.error(f"Resume control mode {source_mode!r} does not match {a.control_mode!r}")
        try:
            prior_model = verify_run_model_bundle(a.resume.parent, prior)
        except (OSError, ModelBundleError) as exc:
            ap.error(str(exc))
        if bool(prior_model) != bool(a.model_bundle):
            ap.error("Resume requires the same bundled or legacy input mode as the checkpoint")
    torch.set_num_threads(a.torch_threads)
    try:
        torch.set_num_interop_threads(1)
    except RuntimeError:
        pass
    run = a.run_dir or ROOT / "runs" / datetime.now(UTC).strftime("humanoid-balance-%Y%m%d-%H%M%S")
    run = run.resolve()
    bundle = None
    bundle_dir = None
    if a.model_bundle:
        bundle_dir = a.model_bundle.resolve()
        if run.is_relative_to(bundle_dir):
            ap.error("Run directory must be outside the input model bundle")
        try:
            bundle = verify_model_bundle(bundle_dir)
        except (OSError, ModelBundleError) as exc:
            ap.error(str(exc))
        config_role = bundle["config_files"].get("robot_config")
        if not config_role:
            ap.error("Model bundle requires a robot_config role")
        config_path = bundle_dir / config_role
        if prior_model and bundle["bundle_digest_sha256"] != prior["model_bundle_digest_sha256"]:
            ap.error("Resume requires the exact model bundle used by the checkpoint")
    else:
        config_path = a.config.resolve()
    if not config_path.is_file():
        ap.error(f"Robot config does not exist: {config_path}")
    config_bytes = config_path.read_bytes()
    config_hash = hashlib.sha256(config_bytes).hexdigest()
    robot = json.loads(config_bytes.decode("utf-8"))
    try:
        reject_inspection_only_training(robot)
    except (TypeError, ValueError) as exc:
        ap.error(str(exc))
    motor_control = robot.get("torque_position_control") is not None
    if motor_control and (a.control_mode != "direct" or a.residual_scale is not None):
        ap.error("Torque motor runs require --control-mode direct")
    if bundle:
        model_source = bundle_dir / bundle["model_entrypoint"]
        run_model_path = Path("model_bundle", bundle["model_entrypoint"]).as_posix()
    else:
        configured_model = Path(robot["model_path"])
        local_model = config_path.parent / configured_model
        model_source = (
            local_model.resolve() if local_model.is_file() else (ROOT / configured_model).resolve()
        )
        run_model_path = "robot_model.xml"
    if not model_source.is_file():
        ap.error(f"Configured MJCF does not exist: {model_source}")
    if a.residual_scale is not None:
        robot["evaluation_baselines"]["ankle_upright_pd"]["residual_scale"] = a.residual_scale
    run_config = dict(robot)
    run_config["model_path"] = run_model_path
    if prior_model and load_config(a.resume.parent / "robot_config_snapshot.json") != run_config:
        ap.error("Resume requires the exact runtime config used by the checkpoint")
    run.mkdir(parents=True, exist_ok=False)
    if bundle:
        destination = run / "model_bundle"
        shutil.copytree(bundle_dir, destination)
        try:
            copied = verify_model_bundle(destination)
            if copied["bundle_digest_sha256"] != bundle["bundle_digest_sha256"]:
                raise ModelBundleError("Model bundle changed during snapshotting")
            if hashlib.sha256((destination / config_role).read_bytes()).hexdigest() != config_hash:
                raise ModelBundleError("Robot config changed during snapshotting")
        except (OSError, ModelBundleError) as exc:
            ap.error(str(exc))
    else:
        shutil.copy2(model_source, run / run_model_path)
        model_mesh_dir = model_source.parent / "meshes"
        if model_mesh_dir.is_dir():
            shutil.copytree(model_mesh_dir, run / "meshes")
    write_json_atomic(run / "robot_config_snapshot.json", run_config)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)

    def make_env():
        return Monitor(
            HumanoidBalanceEnv(
                render_mode="human" if a.live else "rgb_array",
                config_path=run / "robot_config_snapshot.json",
                control_mode=a.control_mode,
            )
        )

    env = DummyVecEnv([make_env])
    ppo = {
        "learning_rate": 3e-4,
        "n_steps": 256,
        "batch_size": 64,
        "n_epochs": 5,
        "gamma": a.gamma,
        "gae_lambda": 0.95,
        "clip_range": 0.2,
        "ent_coef": 0.005,
        "policy_kwargs": {"net_arch": {"pi": [128, 128], "vf": [128, 128]}, "log_std_init": -0.7},
    }
    model = (
        PPO.load(a.resume, env=env, device=a.device)
        if a.resume
        else PPO("MlpPolicy", env, seed=a.seed, device=a.device, verbose=1, **ppo)
    )
    if a.resume and getattr(model, "pokebot_model_bundle", None) != checkpoint_bundle_identity(
        prior
    ):
        env.close()
        ap.error("Checkpoint model bundle identity does not match its run")
    starting_timesteps = int(model.num_timesteps)
    meta = {
        "status": "running",
        "started_utc": datetime.now(UTC).isoformat(),
        "seed": a.seed,
        "requested_steps": a.steps,
        "algorithm": "PPO",
        "device": str(model.device),
        "torch_threads": a.torch_threads,
        "task": "proprioceptive_stand",
        "control_mode": a.control_mode,
        "residual_scale_override": a.residual_scale,
        "resumed_from": str(a.resume.resolve()) if a.resume else None,
        "resume_source_timesteps": starting_timesteps if a.resume else 0,
        "model_path": str(model_source.relative_to(ROOT))
        if model_source.is_relative_to(ROOT)
        else str(model_source),
        "robot_config_path": str(config_path.relative_to(ROOT))
        if config_path.is_relative_to(ROOT)
        else str(config_path),
        "nominal_total_mass_kg": float(robot["nominal_mass_kg"]),
        "mass_authority": robot["mass_authority"],
        "reference_com_m": robot["reference_mass_com_m"],
        "joint_groups": robot["joint_groups"],
        "domain_randomization": robot["randomization"],
        "surface_profiles": robot["surfaces"],
        "mjcf_sha256": hashlib.sha256((run / run_model_path).read_bytes()).hexdigest(),
        "robot_config_sha256": config_hash,
        "environment_sha256": hashlib.sha256(
            Path(__file__).with_name("env.py").read_bytes()
        ).hexdigest(),
        "action_interface": (
            "normalized motor position offset about a closed-linkage reset, per-step torque PD"
            if motor_control
            else "normalized target position around configured neutral, 0.35 joint half-range, "
            "finite gain/torque saturation"
        ),
        "domain_randomization_schedule": "linear nominal-to-full-ranges over first 60% of PPO steps",
        "python": platform.python_version(),
        "torch": torch.__version__,
        "mujoco": version("mujoco"),
        "gymnasium": version("gymnasium"),
        "stable_baselines3": version("stable-baselines3"),
        "train_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "run_config_snapshot_sha256": hashlib.sha256(
            (run / "robot_config_snapshot.json").read_bytes()
        ).hexdigest(),
        "run_model_sha256": hashlib.sha256((run / run_model_path).read_bytes()).hexdigest(),
        "ppo": {k: v for k, v in ppo.items() if k != "policy_kwargs"},
    }
    if bundle:
        meta["model_bundle_digest_sha256"] = bundle["bundle_digest_sha256"]
        model.pokebot_model_bundle = checkpoint_bundle_identity(meta)
    write_json_atomic(run / "run.json", meta)
    started = time.perf_counter()
    try:
        model.learn(
            total_timesteps=a.steps,
            callback=RunTelemetry(run),
            progress_bar=False,
            reset_num_timesteps=True,
        )
        model.save(run / "policy")
        meta.update(
            status="completed",
            actual_steps=int(model.num_timesteps),
            wall_seconds=time.perf_counter() - started,
            completed_utc=datetime.now(UTC).isoformat(),
        )
    except BaseException as e:
        meta.update(
            status="failed", error=f"{type(e).__name__}: {e}", actual_steps=int(model.num_timesteps)
        )
        raise
    finally:
        write_json_atomic(run / "run.json", meta)
        env.close()
    print(f"RUN_DIR={run}")


if __name__ == "__main__":
    main()
