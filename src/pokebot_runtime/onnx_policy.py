"""Graph-Folded PyTorch/SB3 -> ONNX Runtime Embedded Deployment Pipeline (`onnx_policy.py`).

Folds `VecNormalize` (`obs_mean`, `obs_var`, `clip_obs`, `epsilon`) directly into the exported
opset-17 ONNX actor graph (`Sub -> Div -> Clip -> Gemm/Act... -> action`) so Jetson Orin NX
deploys a single self-contained `.onnx` file via `onnxruntime` / `TensorrtExecutionProvider`
with ZERO PyTorch / Stable-Baselines3 / `vecnorm.pkl` runtime drift!
"""

from __future__ import annotations

import json
import struct
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import onnxruntime as ort


# ---------------------------------------------------------------------------
# Minimal Zero-Dependency Standard ONNX Opset-17 Protobuf Wire Encoder
# (Validated directly by Microsoft C++ `onnxruntime.InferenceSession`!)
# ---------------------------------------------------------------------------
def _varint(val: int) -> bytes:
    if val < 0:
        val &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = val & 0x7F
        val >>= 7
        if val:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _tag_varint(field_num: int, val: int) -> bytes:
    return _varint((field_num << 3) | 0) + _varint(val)


def _tag_bytes(field_num: int, data: bytes) -> bytes:
    return _varint((field_num << 3) | 2) + _varint(len(data)) + data


def _tag_str(field_num: int, s: str) -> bytes:
    return _tag_bytes(field_num, s.encode("utf-8"))


def _tensor_proto_f32(name: str, arr: np.ndarray) -> bytes:
    a = np.ascontiguousarray(arr, dtype=np.float32)
    out = bytearray()
    for d in a.shape:
        out.extend(_tag_varint(1, int(d)))  # dims
    out.extend(_tag_varint(2, 1))           # data_type = FLOAT (1)
    out.extend(_tag_str(8, name))           # name
    out.extend(_tag_bytes(9, a.tobytes()))  # raw_data
    return bytes(out)


def _attr_int(name: str, val: int) -> bytes:
    return _tag_str(1, name) + _tag_varint(3, val) + _tag_varint(20, 2)  # type=INT(2)


def _node_proto(op_type: str, inputs: list[str], outputs: list[str], name: str, attrs: list[bytes] | None = None) -> bytes:
    out = bytearray()
    for inp in inputs:
        out.extend(_tag_str(1, inp))
    for o in outputs:
        out.extend(_tag_str(2, o))
    out.extend(_tag_str(3, name))
    out.extend(_tag_str(4, op_type))
    for at in (attrs or []):
        out.extend(_tag_bytes(5, at))
    return bytes(out)


def _value_info_f32(name: str, shape: tuple[int, ...]) -> bytes:
    # ValueInfoProto -> TypeProto -> TensorTypeProto -> TensorShapeProto
    shape_proto = b"".join(_tag_bytes(1, _tag_varint(1, int(d))) for d in shape)
    tensor_type = _tag_varint(1, 1) + _tag_bytes(2, shape_proto)  # elem_type=FLOAT(1)
    type_proto = _tag_bytes(1, tensor_type)
    return _tag_str(1, name) + _tag_bytes(2, type_proto)


def build_folded_mlp_onnx_bytes(
    *,
    obs_mean: np.ndarray,
    obs_std: np.ndarray,
    clip_obs: float,
    layers: list[tuple[np.ndarray, np.ndarray, str | None]],
    model_doc: str = "Pokebot Graph-Folded VecNormalize + Actor MLP",
) -> bytes:
    """Serialize a spec-compliant ONNX opset-17 graph: Sub -> Div -> Clip -> (Gemm + Act)*."""
    obs_dim = int(obs_mean.shape[0])
    act_dim = int(layers[-1][1].shape[0])

    initializers: list[bytes] = [
        _tensor_proto_f32("vn_mean", obs_mean.reshape(1, obs_dim)),
        _tensor_proto_f32("vn_std", obs_std.reshape(1, obs_dim)),
        _tensor_proto_f32("vn_clip_min", np.array(-abs(float(clip_obs)), dtype=np.float32)),
        _tensor_proto_f32("vn_clip_max", np.array(+abs(float(clip_obs)), dtype=np.float32)),
    ]
    nodes: list[bytes] = [
        _node_proto("Sub", ["obs", "vn_mean"], ["obs_centered"], "vn_sub"),
        _node_proto("Div", ["obs_centered", "vn_std"], ["obs_scaled"], "vn_div"),
        _node_proto("Clip", ["obs_scaled", "vn_clip_min", "vn_clip_max"], ["h_in"], "vn_clip"),
    ]

    cur = "h_in"
    for idx, (weight, bias, act_op) in enumerate(layers):
        w_name, b_name = f"W_{idx}", f"b_{idx}"
        initializers.append(_tensor_proto_f32(w_name, weight))  # shape (out, in)
        initializers.append(_tensor_proto_f32(b_name, bias))    # shape (out,)
        gemm_out = "action" if (idx == len(layers) - 1 and act_op is None) else f"z_{idx}"
        nodes.append(
            _node_proto(
                "Gemm",
                [cur, w_name, b_name],
                [gemm_out],
                f"gemm_{idx}",
                attrs=[_attr_int("transB", 1)],
            )
        )
        cur = gemm_out
        if act_op is not None:
            act_out = "action" if idx == len(layers) - 1 else f"h_{idx}"
            nodes.append(_node_proto(act_op, [cur], [act_out], f"act_{idx}"))
            cur = act_out

    graph = bytearray()
    for n in nodes:
        graph.extend(_tag_bytes(1, n))
    graph.extend(_tag_str(2, "pokebot_folded_policy"))
    for init in initializers:
        graph.extend(_tag_bytes(5, init))
    graph.extend(_tag_bytes(11, _value_info_f32("obs", (1, obs_dim))))
    graph.extend(_tag_bytes(12, _value_info_f32("action", (1, act_dim))))

    opset = _tag_str(1, "") + _tag_varint(2, 17)  # default domain "", opset 17
    model = (
        _tag_varint(1, 8)  # ir_version = 8
        + _tag_str(2, "pokebot_runtime.onnx_policy")
        + _tag_str(3, "1.0")
        + _tag_str(6, model_doc)
        + _tag_bytes(7, bytes(graph))
        + _tag_bytes(8, opset)
    )
    return model


def _extract_sb3_actor_layers(ppo_model: Any) -> list[tuple[np.ndarray, np.ndarray, str | None]]:
    """Extract ordered (weight, bias, activation_op) tuples from an SB3 MlpPolicy actor."""
    import torch.nn as nn

    pol = ppo_model.policy
    seq_modules: list[nn.Module] = list(pol.mlp_extractor.policy_net) + [pol.action_net]
    layers: list[tuple[np.ndarray, np.ndarray, str | None]] = []
    pending_linear: tuple[np.ndarray, np.ndarray] | None = None

    for mod in seq_modules:
        if isinstance(mod, nn.Linear):
            if pending_linear is not None:
                layers.append((pending_linear[0], pending_linear[1], None))
            pending_linear = (
                mod.weight.detach().cpu().numpy().astype(np.float32),
                mod.bias.detach().cpu().numpy().astype(np.float32),
            )
        elif isinstance(mod, nn.Tanh):
            assert pending_linear is not None
            layers.append((pending_linear[0], pending_linear[1], "Tanh"))
            pending_linear = None
        elif isinstance(mod, nn.ReLU):
            assert pending_linear is not None
            layers.append((pending_linear[0], pending_linear[1], "Relu"))
            pending_linear = None
        elif isinstance(mod, nn.ELU):
            assert pending_linear is not None
            layers.append((pending_linear[0], pending_linear[1], "Elu"))
            pending_linear = None

    if pending_linear is not None:
        layers.append((pending_linear[0], pending_linear[1], None))
    return layers


def export_sb3_ppo_to_onnx(
    policy_zip: str | Path,
    vecnorm_pkl: str | Path,
    out_onnx_path: str | Path,
) -> Path:
    """Export a saved SB3 PPO + VecNormalize checkpoint into a standalone graph-folded `.onnx` file."""
    import pickle

    from stable_baselines3 import PPO

    pol_p = Path(policy_zip).resolve()
    vn_p = Path(vecnorm_pkl).resolve()
    out_p = Path(out_onnx_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    ppo = PPO.load(str(pol_p), device="cpu")
    with vn_p.open("rb") as fh:
        vn = pickle.load(fh)

    obs_mean = np.asarray(vn.obs_rms.mean, dtype=np.float32)
    obs_var = np.asarray(vn.obs_rms.var, dtype=np.float32)
    eps = float(getattr(vn, "epsilon", 1e-8))
    clip_obs = float(getattr(vn, "clip_obs", 10.0))
    obs_std = np.sqrt(obs_var + eps).astype(np.float32)

    layers = _extract_sb3_actor_layers(ppo)
    onnx_bytes = build_folded_mlp_onnx_bytes(
        obs_mean=obs_mean,
        obs_std=obs_std,
        clip_obs=clip_obs,
        layers=layers,
    )
    out_p.write_bytes(onnx_bytes)

    meta = {
        "source_policy": pol_p.name,
        "source_vecnorm": vn_p.name,
        "opset_version": 17,
        "vecnorm_folded": True,
        "obs_dim": int(obs_mean.shape[0]),
        "action_dim": int(layers[-1][1].shape[0]),
        "onnx_size_kb": round(len(onnx_bytes) / 1024.0, 2),
    }
    out_p.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return out_p


class ONNXPolicyRunner:
    """Zero-PyTorch, low-latency ONNX Runtime policy runner for Jetson Orin NX & laptop CPU."""

    def __init__(self, onnx_path: str | Path, *, providers: list[str] | None = None) -> None:
        self.onnx_path = Path(onnx_path).resolve()
        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(self.onnx_path),
            sess_options=opts,
            providers=providers or ["CPUExecutionProvider"],
        )
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name

    def predict(self, raw_obs: np.ndarray) -> np.ndarray:
        x = np.asarray(raw_obs, dtype=np.float32)
        if x.ndim == 1:
            x = x[None, :]
        out = self.session.run([self.output_name], {self.input_name: x})[0]
        return np.clip(out[0], -1.0, 1.0)


@dataclass(frozen=True)
class ONNXBenchmarkResult:
    onnx_path: str
    obs_dim: int
    action_dim: int
    max_abs_diff: float
    p50_ms: float
    p99_ms: float
    passed: bool


def verify_onnx_parity_and_latency(
    policy_zip: str | Path,
    vecnorm_pkl: str | Path,
    onnx_path: str | Path,
    *,
    n_parity: int = 100,
    n_bench: int = 2000,
) -> ONNXBenchmarkResult:
    import pickle

    from stable_baselines3 import PPO

    ppo = PPO.load(str(policy_zip), device="cpu")
    with Path(vecnorm_pkl).open("rb") as fh:
        vn = pickle.load(fh)
    runner = ONNXPolicyRunner(onnx_path)

    obs_dim = int(vn.obs_rms.mean.shape[0])
    rng = np.random.default_rng(106)
    max_diff = 0.0
    for _ in range(n_parity):
        raw = rng.normal(0.0, 1.5, size=(obs_dim,)).astype(np.float32)
        n_obs = np.clip((raw - vn.obs_rms.mean) / np.sqrt(vn.obs_rms.var + vn.epsilon), -vn.clip_obs, vn.clip_obs).astype(np.float32)
        ref_act, _ = ppo.predict(n_obs, deterministic=True)
        ort_act = runner.predict(raw)
        max_diff = max(max_diff, float(np.max(np.abs(ref_act - ort_act))))

    sample = np.zeros((1, obs_dim), dtype=np.float32)
    # Warm-up
    for _ in range(50):
        runner.session.run([runner.output_name], {runner.input_name: sample})
    lat_ms = np.empty(n_bench, dtype=np.float64)
    for i in range(n_bench):
        t0 = time.perf_counter_ns()
        runner.session.run([runner.output_name], {runner.input_name: sample})
        lat_ms[i] = (time.perf_counter_ns() - t0) / 1_000_000.0

    p50 = float(np.percentile(lat_ms, 50))
    p99 = float(np.percentile(lat_ms, 99))
    passed = bool(max_diff < 1e-5 and p99 < 2.0)
    return ONNXBenchmarkResult(
        onnx_path=str(Path(onnx_path).resolve()),
        obs_dim=obs_dim,
        action_dim=int(runner.predict(sample[0]).shape[0]),
        max_abs_diff=float(max_diff),
        p50_ms=round(p50, 4),
        p99_ms=round(p99, 4),
        passed=passed,
    )
