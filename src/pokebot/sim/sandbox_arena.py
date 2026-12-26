"""Interactive 60 FPS Full-Stack 3D MuJoCo Sandbox Arena (`pokebot sandbox`).

Your live "test through the screen" environment — speak, chat, or command Hitmonlee
in a multi-room Singapore apartment (or Dojo / Marina Bay / Hong Kong / Tokyo street
preset) running the full 5-Layer Humanoid Companion OS:

  - Layer 0/1: 500 Hz MuJoCo physics + real `torso_gyro`/`torso_accel`/`sole_*` sensors
               + zero-qpos ContactSwitchedStateEstimator + folded ONNX policy + 7 Actions
  - Layer 2:   2D A* Apartment Navigation + Private Room Geofences + heading-gated
               60 GHz Clear-Glass & opaque obstacle braking (zero qpos teleporting!)
  - Layer 3/4: Async background `VLMBrainRouter` (Local Qwen 2.5 via Ollama when enabled,
               never blocking the 50 Hz physics loop!) + 3-Pillar SQLite Memory
               + Living Dual-AMOLED Eyes + RGBW Halos + 5 W Torch

Non-colliding 3D Window Hotkeys (zero conflict with MuJoCo GLFW W/T/S/C/H/M/1-5):
  - [F1]Guard [F2]Hayyaa [F3]T-Pose [F4]Crouch [F5]Dab [F6]Wave [F7]UwU
  - [F8]ONNX Walk  [F9]A* Study Desk  [F10]A* Kitchen  [F11]Activate  [F12]Torch
  - [R]RGBW Color  [P]Head-Pat  [X]Stop  [V]Mute Mic
  - Terminal input also accepts 1-7, w, d, k, s, EN / 中文 / Singlish natural language.
"""

from __future__ import annotations

import math
import os
import queue
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import mujoco
import numpy as np

from pokebot.autonomy.apartment_nav import OccupancyGrid2D, raycast_multiwave_clearance
from pokebot.autonomy.world_io import WorldIOHub
from pokebot.cognition.memory_store import PersistentMemoryStore
from pokebot.cognition.vlm_router import VLMBrainRouter
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.control.onnx_policy import (
    ONNXPolicyRunner,
    WALK_ACTIVE_JOINTS,
    build_onboard_policy_obs,
)
from pokebot.control.programmed_actions import (
    ActionPhase,
    ActionRequest,
    ProgrammedActionDispatcher,
    TriggerSource,
)
from pokebot.control.state_estimator import ContactSwitchedStateEstimator
from pokebot.hal.interface import IMUReading, JointState, PowerBMSState, RobotObservation
from pokebot.hri.dialogue import LanguageMode, load_persona_profile
from pokebot.hri.lighting_controller import LightingCommand, LightingController, LightingState
from pokebot.hri.pixel_display import EyePixelMode, PixelDisplayController
from pokebot.hri.voice_wake import SkillCommand, WakeWordRouter
from pokebot.sim.arenas.apartment import SG_APARTMENT_ROOMS, build_sg_apartment_arena_xml
from pokebot.sim.arenas.mesh_lod import ensure_interactive_lod_xml
from pokebot.sim.training.motion_suite import HitmonleeWalkEnv
from pokebot.sim.training.programmed_actions_sim import (
    _attitude_from_quat,
    _make_pose_targets,
    _smoothstep,
    measure_mujoco_environment,
)

# Terminal / text shortcut map (1..7 -> programmed actions)
HOTKEY_MAP: dict[str, str] = {
    "1": "guard",
    "2": "hayyaa",
    "3": "t_pose",
    "4": "crouch",
    "5": "dab",
    "6": "wave",
    "7": "uwu",
}

# GLFW Function-key codes (F1=290 .. F12=301) — zero collision with MuJoCo built-in W/T/S/C/H/M/1-5!
GLFW_FKEY_COMMANDS: dict[int, tuple[str, str]] = {
    290: ("1", "[F1] Guard"),
    291: ("2", "[F2] Hayyaa"),
    292: ("3", "[F3] T-Pose"),
    293: ("4", "[F4] Crouch"),
    294: ("5", "[F5] Dab"),
    295: ("6", "[F6] Wave"),
    296: ("7", "[F7] UwU"),
    297: ("w", "[F8] ONNX Walk"),
    298: ("d", "[F9] A* Study Desk"),
    299: ("k", "[F10] A* Kitchen"),
    300: ("Hitmonlee, activate", "[F11] Activate"),
    301: ("Hitmonlee, torch", "[F12] Torch"),
}

# Friendly short arena aliases -> exact preset_arenas.py keys
ARENA_PRESET_ALIASES: dict[str, str] = {
    "dojo": "indigo_plateau_dojo",
    "sg_marina_bay": "singapore_marina_bay_rain",
    "marina_bay": "singapore_marina_bay_rain",
    "hk_midlevels": "hong_kong_central_midlevels",
    "hong_kong": "hong_kong_central_midlevels",
    "tokyo_shibuya": "tokyo_shibuya_alley",
    "shibuya": "tokyo_shibuya_alley",
}

COLOR_CYCLE: tuple[str, ...] = ("monochrome", "red", "blue", "pink", "gold", "emerald", "purple")

_WHISPER_INITIAL_PROMPT = (
    "Hitmonlee, 飞腿郎, activate, guard, hayyaa, T-pose, crouch, dab, wave, uwu, "
    "walk forward, study desk, kitchen, charging dock, living room, bathroom, bedroom, "
    "water bottle, torch, lights red, lights blue, lights pink, stop, "
    "激活, 防御, 哈呀, 飞腿, 深蹲, 挥手, 卖萌, 去书桌, 去厨房, 变红色, 停"
)

_ROOM_ALIASES: dict[str, tuple[str, ...]] = {
    "study_desk": ("study desk", "study", "desk", "书桌", "书房"),
    "kitchen": ("kitchen", "counter", "厨房"),
    "charging_dock": ("charging dock", "dock", "charger", "charge", "充电", "回充"),
    "living_room": ("living room", "lounge", "sofa", "客厅", "回来"),
    "balcony_glass_door": ("balcony", "glass door", "阳台"),
    "bathroom": ("bathroom", "toilet", "washroom", "浴室", "厕所", "洗手间"),
    "master_bedroom": ("master bedroom", "bedroom", "卧室", "房间"),
}

_REQUIRED_REAL_SENSORS: tuple[str, ...] = (
    "torso_gyro",
    "torso_accel",
    "sole_l_toe_in",
    "sole_l_toe_out",
    "sole_l_heel_in",
    "sole_l_heel_out",
    "sole_r_toe_in",
    "sole_r_toe_out",
    "sole_r_heel_in",
    "sole_r_heel_out",
)


def _body_tilt_from_quat(q_wxyz: np.ndarray) -> tuple[float, float]:
    """Compute true BODY-FRAME `(roll_left, pitch_fwd)` from projected gravity `R_wb^T @ [0, 0, -1]`.

    Yaw-invariant at every heading (0°, ±90°, 180°): never cross-couples or inverts sign!
    """
    w, x, y, z = float(q_wxyz[0]), float(q_wxyz[1]), float(q_wxyz[2]), float(q_wxyz[3])
    # Third row of R_wb is R_wb^T @ [0, 0, 1]; negate for gravity [0, 0, -1]
    gz_x = 2.0 * (x * z - w * y)
    gz_y = 2.0 * (y * z + w * x)
    gz_z = 1.0 - 2.0 * (x * x + y * y)
    # Body +Z in world is (R[0,2], R[1,2], R[2,2]); body gravity is (-gz_x, -gz_y, -gz_z)
    # Forward pitch (+ when leaning forward onto +X body) -> -gz_x; left roll (+ when leaning left onto +Y body) -> -gz_y
    denom = max(1e-6, abs(gz_z))
    pitch_fwd_body = float(math.atan2(-gz_x, denom))
    roll_left_body = float(math.atan2(-gz_y, denom))
    return roll_left_body, pitch_fwd_body


def _yaw_from_quat(q_wxyz: np.ndarray) -> float:
    """Extract true world yaw angle (radians) from MuJoCo `(w, x, y, z)` quaternion."""
    w, x, y, z = float(q_wxyz[0]), float(q_wxyz[1]), float(q_wxyz[2]), float(q_wxyz[3])
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    return float(math.atan2(siny_cosp, cosy_cosp))


def _ascii_hud(text: str, max_len: int = 86) -> str:
    """Keep MuJoCo's ASCII bitmap overlay legible (avoid CJK/diacritic tofu boxes in 3D HUD)."""
    # Prefer English portion before ' / ' if bilingual text includes non-ASCII
    clean = text.replace("\n", " ").strip()
    if " / " in clean and any(ord(c) > 127 for c in clean):
        head = clean.split(" / ", 1)[0].strip()
        if head and all(ord(c) < 128 for c in head):
            clean = head
    ascii_only = "".join(c if 32 <= ord(c) < 127 else " " for c in clean)
    ascii_only = re.sub(r"\s+", " ", ascii_only).strip()
    return ascii_only[:max_len]


@dataclass
class _HudState:
    """Thread-safe shared state displayed live inside the MuJoCo 3D HUD overlay."""

    lock: threading.Lock = field(default_factory=threading.Lock)
    mic_status: str = "INITIALIZING..."
    mic_muted: bool = False
    mic_level: float = 0.0
    last_heard: str = "(speak, type, or press F1-F12 / R / P / X / V)"
    last_reply: str = "Ready in Sandbox! Try 'Walk to study desk' or press F1-F7"
    brain_thinking: bool = False
    tts_mute_until: float = 0.0
    fps_ema: float = 50.0


@dataclass
class SandboxCommandOutcome:
    """Structured result returned for every voice, text, or hotkey command."""

    mode: str
    reply_text: str
    brain_tier: str
    reply_en: str = ""
    accepted: bool = True
    pending_async: bool = False
    target_room: str | None = None
    waypoints_count: int = 0
    action_id: str | None = None


class _SerializedTTSWorker:
    """Single-worker serialized Windows SAPI TTS queue (zero overlapping voices, clean mic muting)."""

    def __init__(self, stop_event: threading.Event, hud: _HudState | None = None) -> None:
        self._stop = stop_event
        self._hud = hud
        self._q: queue.Queue[str] = queue.Queue()
        self._started = False
        if sys.platform == "win32":
            self._started = True
            threading.Thread(target=self._loop, daemon=True, name="pokebot-tts").start()

    def speak(self, text: str) -> None:
        if not self._started or not text.strip():
            return
        clean = _ascii_hud(text, max_len=200).replace("'", " ").replace('"', " ")
        if not clean:
            return
        # Drop any stale queued speech so only the latest reply speaks
        while not self._q.empty():
            try:
                self._q.get_nowait()
            except queue.Empty:
                break
        self._q.put(clean)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                msg = self._q.get(timeout=0.2)
            except queue.Empty:
                continue
            if self._hud is not None:
                est_s = max(1.8, min(14.0, len(msg) * 0.085 + 0.9))
                with self._hud.lock:
                    self._hud.tts_mute_until = max(self._hud.tts_mute_until, time.monotonic() + est_s)
            ps_cmd = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                f"$s.Speak('{msg}')"
            )
            try:
                subprocess.run(
                    ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=18,
                    check=False,
                )
            except Exception:
                pass
            if self._hud is not None:
                with self._hud.lock:
                    self._hud.tts_mute_until = time.monotonic() + 0.35


def _play_activate_cry(embodiment_dir: Path, hud: _HudState | None = None) -> None:
    if sys.platform != "win32":
        return
    wav_p = embodiment_dir / "assets" / "audio" / "hitmonlee_activate_cry.wav"
    if not wav_p.exists():
        return
    if hud is not None:
        with hud.lock:
            hud.tts_mute_until = max(hud.tts_mute_until, time.monotonic() + 1.8)
    try:
        import winsound

        winsound.PlaySound(str(wav_p), winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass


def _load_whisper_model(preferred_model: str = "auto"):
    """Load fastest locally cached `faster-whisper` model (`small` if cached, else `tiny`)."""
    from faster_whisper import WhisperModel  # type: ignore[import-not-found]

    hf_cache = Path.home() / ".cache" / "huggingface" / "hub"
    if preferred_model != "auto":
        candidates = [(preferred_model, True), (preferred_model, False)]
    else:
        candidates = []
        if (hf_cache / "models--Systran--faster-whisper-small").exists():
            candidates.append(("small", True))
        if (hf_cache / "models--Systran--faster-whisper-base").exists():
            candidates.append(("base", True))
        if (hf_cache / "models--Systran--faster-whisper-tiny").exists():
            candidates.append(("tiny", True))
        candidates.extend([("tiny", False), ("small", False)])

    last_err: Exception | None = None
    for name, local_only in candidates:
        try:
            model = WhisperModel(
                name,
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
                local_files_only=local_only,
            )
            return model, name
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Unable to load faster-whisper model: {last_err}")


def _start_mic_listener(
    cmd_queue: "queue.Queue[str]",
    stop_event: threading.Event,
    hud: _HudState,
    *,
    whisper_model: str = "auto",
) -> bool:
    """Hands-free auto-VAD laptop microphone listener (`sounddevice` + offline `faster-whisper`)."""
    try:
        import faster_whisper  # noqa: F401
        import sounddevice as sd
    except ImportError:
        with hud.lock:
            hud.mic_status = "UNAVAILABLE (pip install sounddevice faster-whisper)"
        return False

    def _worker() -> None:
        with hud.lock:
            hud.mic_status = "LOADING OFFLINE VOICE MODEL..."
        try:
            model, model_name = _load_whisper_model(whisper_model)
        except Exception as exc:
            with hud.lock:
                hud.mic_status = f"MODEL ERROR: {str(exc)[:42]}"
            print(f"[SandboxArena] Mic disabled: {exc}")
            return

        sr = 16000
        block_s = 0.08
        block_len = int(sr * block_s)
        audio_q: queue.Queue[np.ndarray] = queue.Queue(maxsize=120)

        def _audio_cb(indata, frames, time_info, status) -> None:  # noqa: ARG001
            if not stop_event.is_set():
                try:
                    audio_q.put_nowait(indata[:, 0].copy())
                except queue.Full:
                    pass

        try:
            dev_info = sd.query_devices(kind="input")
            mic_name = str(dev_info.get("name", "Default Mic"))[:34]
        except Exception:
            mic_name = "Default Mic"

        print(f"[Mic] Ready on '{mic_name}' using offline Whisper-{model_name} (hands-free auto-VAD)")

        try:
            with sd.InputStream(samplerate=sr, channels=1, dtype="float32", blocksize=block_len, callback=_audio_cb):
                calib_rms: list[float] = []
                t_cal_end = time.monotonic() + 0.5
                while time.monotonic() < t_cal_end and not stop_event.is_set():
                    try:
                        blk = audio_q.get(timeout=0.15)
                        calib_rms.append(float(np.sqrt(np.mean(blk * blk))))
                    except queue.Empty:
                        pass
                noise_floor = float(np.median(calib_rms)) if calib_rms else 0.008
                speech_thresh = max(0.014, min(0.06, noise_floor * 2.6 + 0.007))

                with hud.lock:
                    hud.mic_status = f"LISTENING ({mic_name}) - JUST SPEAK!"

                pre_ring: list[np.ndarray] = []
                speech_buf: list[np.ndarray] = []
                in_speech = False
                silence_blocks = 0
                max_utterance_blocks = int(4.5 / block_s)
                end_silence_blocks = int(0.55 / block_s)

                while not stop_event.is_set():
                    try:
                        blk = audio_q.get(timeout=0.15)
                    except queue.Empty:
                        continue

                    rms = float(np.sqrt(np.mean(blk * blk)))
                    now_m = time.monotonic()
                    with hud.lock:
                        hud.mic_level = rms
                        muted = hud.mic_muted or (now_m < hud.tts_mute_until)
                        if hud.mic_muted:
                            hud.mic_status = "MUTED (press V in 3D window to unmute)"
                        elif now_m < hud.tts_mute_until:
                            hud.mic_status = "SPEAKING REPLY..."

                    if muted:
                        in_speech = False
                        speech_buf.clear()
                        pre_ring.clear()
                        continue

                    if not in_speech:
                        pre_ring.append(blk)
                        if len(pre_ring) > 4:
                            pre_ring.pop(0)
                        if rms >= speech_thresh:
                            in_speech = True
                            silence_blocks = 0
                            speech_buf = list(pre_ring)
                            with hud.lock:
                                hud.mic_status = "HEARING YOU..."
                        else:
                            noise_floor = 0.96 * noise_floor + 0.04 * rms
                            speech_thresh = max(0.014, min(0.06, noise_floor * 2.6 + 0.007))
                            with hud.lock:
                                hud.mic_status = "LISTENING - JUST SPEAK! (V=Mute)"
                    else:
                        speech_buf.append(blk)
                        if rms < speech_thresh * 0.72:
                            silence_blocks += 1
                        else:
                            silence_blocks = 0

                        if silence_blocks >= end_silence_blocks or len(speech_buf) >= max_utterance_blocks:
                            clip = np.concatenate(speech_buf)
                            speech_buf.clear()
                            in_speech = False
                            silence_blocks = 0
                            if len(clip) < int(0.28 * sr):
                                continue
                            with hud.lock:
                                hud.mic_status = "TRANSCRIBING..."
                            try:
                                segments, _ = model.transcribe(
                                    clip,
                                    beam_size=1,
                                    vad_filter=True,
                                    initial_prompt=_WHISPER_INITIAL_PROMPT,
                                    condition_on_previous_text=False,
                                )
                                txt = " ".join(
                                    seg.text.strip() for seg in segments if getattr(seg, "text", "").strip()
                                ).strip()
                            except Exception as exc:
                                txt = ""
                                print(f"[Mic] Transcribe error: {exc}")
                            with hud.lock:
                                hud.mic_status = "LISTENING - JUST SPEAK! (V=Mute)"
                                if txt:
                                    hud.last_heard = f'"{txt}"'
                            if txt:
                                print(f'\n[Mic Heard] "{txt}"')
                                cmd_queue.put(txt)
        except Exception as exc:
            with hud.lock:
                hud.mic_status = f"MIC ERROR: {str(exc)[:42]}"
            print(f"[SandboxArena] Microphone stream failed: {exc}")

    threading.Thread(target=_worker, daemon=True, name="pokebot-mic-vad").start()
    return True


def resolve_sandbox_arena_xml(emb: Path, arena: str, *, use_lod: bool = True) -> Path:
    """Resolve or compile the requested arena MJCF XML (`sg_apartment`, `default`, or preset/alias)."""
    raw_key = arena.lower().strip()
    key = ARENA_PRESET_ALIASES.get(raw_key, raw_key)

    if key in ("sg_apartment", "apartment", "home"):
        if not use_lod:
            from pokebot.sim.arenas.apartment import _sg_apartment_world_xml
            from pokebot.sim.training.cp2_envs import build_pbr_arena_xml

            full_base = emb / "build" / f"{emb.name}_metallic.xml"
            out_full = emb / "build" / "arenas" / "cp4_sg_apartment_arena_full.xml"
            return build_pbr_arena_xml(full_base, out_full, extra_world_xml=_sg_apartment_world_xml())
        return build_sg_apartment_arena_xml(emb)

    if key == "default":
        raw = emb / "build" / f"{emb.name}_metallic.xml"
        return ensure_interactive_lod_xml(raw) if use_lod else raw

    candidates = [
        emb / "build" / "arenas" / "presets" / f"{key}.xml",
        emb / "build" / "arenas" / f"{key}.xml",
        emb / "build" / "arenas" / f"arena_{key}.xml",
        emb / "build" / "arenas" / f"preset_{key}.xml",
    ]
    for p in candidates:
        if p.exists():
            return p

    # Compile preset blueprint on demand if recognized in preset_arenas.py
    from pokebot.sim.arenas.presets import get_preset_blueprint
    from pokebot.sim.arenas.scan_to_arena import compile_blueprint_to_mjcf

    try:
        bp = get_preset_blueprint(key)
    except KeyError:
        raw = emb / "build" / f"{emb.name}_metallic.xml"
        return ensure_interactive_lod_xml(raw) if use_lod else raw

    base_xml = (
        ensure_interactive_lod_xml(emb / "build" / f"{emb.name}_metallic.xml")
        if use_lod
        else (emb / "build" / f"{emb.name}_metallic.xml")
    )
    out_xml = emb / "build" / "arenas" / "presets" / f"{key}.xml"
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    return compile_blueprint_to_mjcf(bp, base_xml, out_xml)


def _sync_mujoco_eye_lighting(
    model: mujoco.MjModel,
    eye_mat_id: int,
    lgt_cmd: LightingCommand,
) -> None:
    """Update Hitmonlee's MuJoCo eye OLED material RGBA live to reflect RGBW accent/torch/fault state."""
    if eye_mat_id < 0:
        return
    r, g, b = lgt_cmd.eye_oled_rgb
    # LightingController already emits normalized [0.0..1.0]; guard against 0..255 inputs too.
    if max(float(r), float(g), float(b)) > 1.0:
        r, g, b = float(r) / 255.0, float(g) / 255.0, float(b) / 255.0
    lum = max(0.18, min(1.0, float(lgt_cmd.eye_oled_brightness)))
    if float(lgt_cmd.eye_tir_torch_pwm) > 0.1:
        model.mat_rgba[eye_mat_id] = [1.0, 1.0, 1.0, 1.0]
        model.mat_emission[eye_mat_id] = 2.4
    else:
        model.mat_rgba[eye_mat_id] = [
            float(np.clip(float(r) * lum, 0.04, 1.0)),
            float(np.clip(float(g) * lum, 0.04, 1.0)),
            float(np.clip(float(b) * lum, 0.04, 1.0)),
            1.0,
        ]
        model.mat_emission[eye_mat_id] = float(0.4 + 1.4 * lum)


def _match_room_in_text(text: str) -> str | None:
    low = text.lower()
    for room_id, aliases in _ROOM_ALIASES.items():
        if any(a in low for a in aliases):
            return room_id
    return None


def _is_conversational_chat(text: str) -> bool:
    """Return True when a user utterance is multi-word conversation (route to Qwen, not Wave emote)."""
    low = text.lower().strip()
    if any(p in low for p in ("how are you", "what's up", "whats up", "tell me", "why ", "explain ", "who are you", "what can you")):
        return True
    if "?" in low or "？" in low:
        return True
    return False


class SandboxController:
    """Headless-testable full-stack 5-Layer Sandbox Arena controller.

    Drives real MuJoCo physics (zero qpos teleporting!), reads real XML IMU + 8x foot-sole
    sensors into `ContactSwitchedStateEstimator` + folded `ONNXPolicyRunner`, executes 2D A*
    apartment planning with private-room geofences and heading-gated 60 GHz clear-glass &
    opaque obstacle braking, runs all 7 programmed actions, and routes natural dialogue through
    `VLMBrainRouter` (async non-blocking worker in live viewer; sync option for deterministic tests).
    """

    def __init__(
        self,
        embodiment_dir: str | Path,
        *,
        arena: str = "sg_apartment",
        language: str = "bilingual",
        use_lod: bool = True,
        memory_db_path: str | Path | None = None,
        log_jsonl_path: str | Path | None = None,
        enable_local_qwen: bool | None = None,
        local_vlm_timeout_s: float = 15.0,
    ) -> None:
        self.emb = Path(embodiment_dir).resolve()
        self.arena_name = arena
        self.lang_mode = LanguageMode(language)
        self.xml_path = resolve_sandbox_arena_xml(self.emb, arena, use_lod=use_lod)

        self.capabilities = CapabilityRegistry.load(self.emb)
        if enable_local_qwen is not None:
            self.capabilities.set_enabled("l4_local_vlm_gguf", bool(enable_local_qwen))

        db_p = Path(memory_db_path) if memory_db_path else (self.emb / "runtime_state" / "sandbox_memory.sqlite")
        db_p.parent.mkdir(parents=True, exist_ok=True)
        self.memory = PersistentMemoryStore(db_p)
        if self.memory.find_object("water_bottle") is None:
            self.memory.remember_object_location("water_bottle", "study_desk", (2.80, 1.52, 0.84))

        self.persona = load_persona_profile(self.emb)
        self.brain = VLMBrainRouter(
            self.capabilities,
            persona=self.persona,
            memory=self.memory,
            local_vlm_model="qwen2.5:3b",
        )
        # Allow laptop CPU cold-load time for local Ollama Qwen 2.5 without premature 3.5s drop
        self.brain.local_backend.timeout_s = float(local_vlm_timeout_s)

        self.lighting = LightingController(initial_state=LightingState.ACTIVE)
        self.pixel_display = PixelDisplayController()
        self.world_io = WorldIOHub(lighting=self.lighting, pixel_display=self.pixel_display)
        self.router = WakeWordRouter(wake_word="hitmonlee", robot_id=self.emb.name)
        log_p = Path(log_jsonl_path) if log_jsonl_path else (self.emb / "reports" / "live_sandbox_arena_log.jsonl")
        self.dispatcher = ProgrammedActionDispatcher.from_embodiment(
            self.emb,
            lighting_controller=self.lighting,
            log_jsonl_path=log_p,
        )

        self.env = HitmonleeWalkEnv(self.xml_path, episode_seconds=3600.0, randomize=False)
        self.j2i = {n: i for i, n in enumerate(self.env.all_joints)}
        self.eye_mat_id = mujoco.mj_name2id(self.env.model, mujoco.mjtObj.mjOBJ_MATERIAL, "eye_white")
        mujoco.mj_resetDataKeyframe(self.env.model, self.env.data, self.env.stand_key_id)
        mujoco.mj_forward(self.env.model, self.env.data)

        # Standalone ONNX walk policy + zero-qpos ContactSwitchedStateEstimator
        self.estimator = ContactSwitchedStateEstimator()
        self.prev_onnx_action = np.zeros(len(WALK_ACTIVE_JOINTS), dtype=np.float32)
        self.onnx_steps_run: int = 0
        self.onnx_runner: ONNXPolicyRunner | None = None
        onnx_p = self.emb / "policies" / "walk_omni" / "policy_folded.onnx"
        if onnx_p.exists():
            try:
                self.onnx_runner = ONNXPolicyRunner(onnx_p)
            except Exception:
                self.onnx_runner = None

        # Index ALL real MuJoCo sensors (`torso_gyro`, `torso_accel`, `sole_{l,r}_{toe,heel}_{in,out}`)
        self._sensor_slices: dict[str, tuple[int, int]] = {}
        for s_idx in range(self.env.model.nsensor):
            sname = mujoco.mj_id2name(self.env.model, mujoco.mjtObj.mjOBJ_SENSOR, s_idx)
            if sname:
                adr = int(self.env.model.sensor_adr[s_idx])
                dim = int(self.env.model.sensor_dim[s_idx])
                self._sensor_slices[sname] = (adr, dim)
        self.real_sensors_active: bool = all(name in self._sensor_slices for name in _REQUIRED_REAL_SENSORS)

        # 2D A* occupancy grid (active only for sg_apartment)
        self.occ_grid: OccupancyGrid2D | None = None
        if arena.lower().strip() in ("sg_apartment", "apartment", "home"):
            self.occ_grid = OccupancyGrid2D.from_mjcf(self.xml_path)

        # Active navigation / locomotion state
        self.mode: str = "IDLE"  # IDLE | ACTION | ONNX_WALK | ASTAR_NAV | GLASS_HALT | OBSTACLE_HALT
        self.waypoints: list[tuple[float, float]] = []
        self.wp_idx: int = 0
        self.target_room: str | None = None
        self.walk_phase_rad: float = 0.0
        self.t_sim: float = 0.0
        self.last_snap = measure_mujoco_environment(self.env, now_s=0.0)
        self.last_ray_t: float = 0.0
        self.last_glass_halt_m: float | None = None
        self.last_obstacle_halt_m: float | None = None

        # Async background worker for non-blocking Qwen / VLM inference during 50 Hz live viewer
        self._brain_stop = threading.Event()
        self._brain_req_q: queue.Queue[tuple[str, dict[str, Any]]] = queue.Queue()
        self._brain_res_q: queue.Queue[SandboxCommandOutcome] = queue.Queue()
        self.brain_thinking: bool = False
        self._brain_thread = threading.Thread(target=self._brain_worker_loop, daemon=True, name="pokebot-vlm-async")
        self._brain_thread.start()

    def close(self) -> None:
        self._brain_stop.set()
        if self._brain_thread.is_alive():
            self._brain_thread.join(timeout=1.5)
        self.memory.close()

    def _brain_worker_loop(self) -> None:
        while not self._brain_stop.is_set():
            try:
                user_text, ctx = self._brain_req_q.get(timeout=0.15)
            except queue.Empty:
                continue
            try:
                brain_rep = self.brain.respond(user_text, language=self.lang_mode, context=ctx)
                out = SandboxCommandOutcome(
                    mode=self.mode,
                    reply_text=brain_rep.reply.text,
                    reply_en=brain_rep.reply.en or brain_rep.reply.text,
                    brain_tier=brain_rep.tier_used,
                    accepted=True,
                )
            except Exception as exc:
                out = SandboxCommandOutcome(
                    mode=self.mode,
                    reply_text=f"Brain fallback ({str(exc)[:48]}).",
                    reply_en="Standing by.",
                    brain_tier="error_fallback",
                    accepted=False,
                )
            finally:
                self.brain_thinking = False
            self._brain_res_q.put(out)

    def poll_async_brain_replies(self) -> list[SandboxCommandOutcome]:
        """Non-blocking drain of completed async Qwen/VLM replies."""
        results: list[SandboxCommandOutcome] = []
        while not self._brain_res_q.empty():
            try:
                results.append(self._brain_res_q.get_nowait())
            except queue.Empty:
                break
        return results

    @property
    def brain_tier_label(self) -> str:
        if self.capabilities.is_enabled("l4_local_vlm_gguf"):
            return "QWEN_LOCAL (Ollama)"
        if self.capabilities.is_enabled("l4_cloud_vlm_api"):
            return "CLOUD_VLM"
        return "OFFLINE_BILINGUAL_RULES"

    def current_room_label(self) -> str:
        if self.arena_name.lower().strip() not in ("sg_apartment", "apartment", "home"):
            return self.arena_name
        px, py = float(self.env.data.qpos[0]), float(self.env.data.qpos[1])
        best_r, best_d = "living_room", 1e9
        for rid, rm in SG_APARTMENT_ROOMS.items():
            d = math.hypot(px - rm.center_xy[0], py - rm.center_xy[1])
            if d < best_d:
                best_d = d
                best_r = rid
        return best_r

    def _start_room_navigation(self, room_id: str) -> SandboxCommandOutcome:
        if self.occ_grid is None:
            return SandboxCommandOutcome(
                mode=self.mode,
                reply_text="Room navigation is only available in --arena sg_apartment.",
                reply_en="Room navigation requires the Singapore apartment arena.",
                brain_tier=self.brain_tier_label,
                accepted=False,
            )
        rm = SG_APARTMENT_ROOMS.get(room_id)
        if rm is None:
            return SandboxCommandOutcome(
                mode=self.mode,
                reply_text=f"Unknown room '{room_id}'.",
                reply_en=f"Unknown room {room_id}.",
                brain_tier=self.brain_tier_label,
                accepted=False,
            )
        # Private room geofence check (from spec/capabilities.json)
        if rm.is_private_geofence or room_id in self.capabilities.private_geofence_rooms():
            self.mode = "IDLE"
            self.waypoints = []
            self.target_room = None
            en = f"Refused: {room_id} is a private geofenced room."
            return SandboxCommandOutcome(
                mode="IDLE",
                reply_text=f"{en} / 已拒绝：{room_id} 是隐私禁区。",
                reply_en=en,
                brain_tier=self.brain_tier_label,
                accepted=False,
                target_room=room_id,
            )

        start_xy = (float(self.env.data.qpos[0]), float(self.env.data.qpos[1]))
        # Verified collision-free stand-in-front coordinates outside inflated furniture/wall margins
        room_goals: dict[str, tuple[float, float]] = {
            "study_desk": (2.80, 0.85),
            "kitchen": (3.00, -1.15),
            "charging_dock": (-1.20, 1.25),
            "balcony_glass_door": (3.95, 0.0),
            "living_room": (0.0, 0.0),
        }
        goal_xy = room_goals.get(room_id, rm.center_xy)

        pts = self.occ_grid.plan_astar(start_xy, goal_xy)
        if not pts or len(pts) < 2:
            en = f"No collision-free A* path found to {room_id} from current pose."
            return SandboxCommandOutcome(
                mode=self.mode,
                reply_text=f"{en} / 当前位置无法规划无碰撞路径。",
                reply_en=en,
                brain_tier=self.brain_tier_label,
                accepted=False,
                target_room=room_id,
            )

        self.dispatcher.cancel_active_action(
            now_s=self.t_sim, reason_code="NAV_OVERRIDE", reason_detail=f"A* -> {room_id}", env=self.last_snap
        )
        self.waypoints = pts
        self.wp_idx = 1
        self.target_room = room_id
        self.last_glass_halt_m = None
        self.last_obstacle_halt_m = None
        self.mode = "ASTAR_NAV"
        en = f"A* path locked to {room_id} ({len(pts)} waypoints) - walking now."
        return SandboxCommandOutcome(
            mode="ASTAR_NAV",
            reply_text=f"{en} / 正在前往 {room_id}。",
            reply_en=en,
            brain_tier=self.brain_tier_label,
            accepted=True,
            target_room=room_id,
            waypoints_count=len(pts),
        )

    def handle_command(
        self,
        raw_cmd: str,
        *,
        hud: _HudState | None = None,
        sync_brain: bool = True,
    ) -> SandboxCommandOutcome:
        """Process a voice, text, or hotkey command through the full 5-Layer stack."""
        cmd = raw_cmd.strip()
        low = cmd.lower()
        self.last_snap = measure_mujoco_environment(self.env, now_s=self.t_sim)
        self.last_ray_t = self.t_sim

        # 1. Stop / Emergency Cancel (including "Hitmonlee, stop" / "飞腿郎，停")
        if low in ("s", "x", "stop", "halt", "停", "停止") or re.search(
            r"(?:^|\b)(?:hitmonlee|飞腿郎)[\s,，]*(?:stop|halt|停|停止)(?:\b|$)", low
        ):
            self.mode = "IDLE"
            self.waypoints = []
            self.target_room = None
            st_stop = self.dispatcher.cancel_active_action(
                now_s=self.t_sim, reason_code="USER_STOP", reason_detail="operator stop", env=self.last_snap
            )
            en = st_stop.voice_response or "Holding neutral stance."
            return SandboxCommandOutcome(
                mode="IDLE",
                reply_text=f"{en} / 保持站立待命。",
                reply_en=en,
                brain_tier=self.brain_tier_label,
            )

        # 2. Direct ONNX Walk toggle (`w` or "walk forward")
        if low in ("w", "walk", "walk forward", "start walking", "往前走", "走路"):
            if self.mode == "ONNX_WALK":
                self.mode = "IDLE"
                return SandboxCommandOutcome(
                    mode="IDLE",
                    reply_text="Stopped walking - standing neutral. / 已停止行走。",
                    reply_en="Stopped walking. Standing neutral.",
                    brain_tier=self.brain_tier_label,
                )
            self.dispatcher.cancel_active_action(
                now_s=self.t_sim, reason_code="WALK_OVERRIDE", reason_detail="onnx walk", env=self.last_snap
            )
            self.mode = "ONNX_WALK"
            self.waypoints = []
            self.target_room = None
            self.last_glass_halt_m = None
            self.last_obstacle_halt_m = None
            pol_tag = "ONNX folded policy" if self.onnx_runner is not None else "balanced gait controller"
            en = f"Walking forward with {pol_tag}. Press X or say stop to halt."
            return SandboxCommandOutcome(
                mode="ONNX_WALK",
                reply_text=f"{en} / 正在向前行走。",
                reply_en=en,
                brain_tier=self.brain_tier_label,
            )

        # 3. Room Navigation Hotkeys & Natural-Language Nav ("walk to study desk", "go to bathroom", etc.)
        if low == "d":
            return self._start_room_navigation("study_desk")
        if low == "k":
            return self._start_room_navigation("kitchen")

        nav_triggers = ("go to", "walk to", "head to", "navigate to", "move to", "come to", "return to", "去", "走到", "前往")
        matched_room = _match_room_in_text(cmd)
        if matched_room is not None and any(tok in low for tok in nav_triggers):
            return self._start_room_navigation(matched_room)

        # 4. Spatial Memory Teaching ("remember my <obj> is/are in/on/at <room>")
        m_rem = re.search(
            r"remember\s+(?:my\s+|the\s+)?([a-zA-Z0-9_ ]+?)\s+(?:(?:is|are)\s+)?(?:in|on|at)\s+(?:the\s+)?([a-zA-Z0-9_ ]+)",
            low,
        )
        if m_rem:
            raw_obj = re.sub(r"\s+(?:is|are)$", "", m_rem.group(1).strip())
            obj_name = raw_obj.replace(" ", "_")
            loc_raw = m_rem.group(2).strip().rstrip(".!?")
            rm_id = _match_room_in_text(loc_raw) or loc_raw.replace(" ", "_")
            self.memory.remember_object_location(obj_name, rm_id, (0.0, 0.0, 0.8))
            en = f"Saved to 3-Pillar Memory: {obj_name} is in {rm_id}."
            return SandboxCommandOutcome(
                mode=self.mode,
                reply_text=f"{en} / 已记住 {obj_name} 在 {rm_id}。",
                reply_en=en,
                brain_tier=self.brain_tier_label,
            )

        # 5. Hotkeys 1..7 -> Programmed Actions
        req: ActionRequest | None = None
        if low in HOTKEY_MAP:
            self.waypoints = []
            req = ActionRequest(
                HOTKEY_MAP[low],
                TriggerSource.CONTROLLER_BUTTON,
                trigger_detail=f"hotkey:{low}",
                timestamp_s=self.t_sim,
            )
        elif not _is_conversational_chat(cmd):
            # 6. Voice Wake / Skill Router (Activate, Torch, RGBW Color, Safe Stop, 7 Programmed Actions)
            va = self.router.route_text(cmd, now_s=self.t_sim, wake_already_confirmed=True, defer_action_safety=True)
            if va.matched:
                if va.skill == SkillCommand.SAFE_STOP:
                    self.mode = "IDLE"
                    self.waypoints = []
                    self.target_room = None
                    self.dispatcher.cancel_active_action(
                        now_s=self.t_sim, reason_code="USER_STOP", reason_detail="voice stop", env=self.last_snap
                    )
                    en = "Safe stop engaged. Holding neutral stance."
                    return SandboxCommandOutcome(
                        mode="IDLE",
                        reply_text=f"{en} / 已安全停止。",
                        reply_en=en,
                        brain_tier=self.brain_tier_label,
                    )
                if va.skill == SkillCommand.STAND_READY:
                    _play_activate_cry(self.emb, hud)
                    self.lighting.trigger_activate()
                    req = ActionRequest("guard", TriggerSource.VOICE, trigger_detail="activate", timestamp_s=self.t_sim)
                elif va.skill in (SkillCommand.TORCH_ON, SkillCommand.TORCH_OFF, SkillCommand.TORCH_TOGGLE):
                    if va.skill == SkillCommand.TORCH_ON:
                        self.lighting.set_torch(True)
                    elif va.skill == SkillCommand.TORCH_OFF:
                        self.lighting.set_torch(False)
                    else:
                        self.lighting.toggle_torch()
                    t_state = "ON" if self.lighting.state == LightingState.TORCH else "OFF"
                    en = f"Eye 5W torch beam {t_state}."
                    return SandboxCommandOutcome(
                        mode=self.mode,
                        reply_text=en,
                        reply_en=en,
                        brain_tier=self.brain_tier_label,
                    )
                elif va.skill == SkillCommand.SET_LIGHT_COLOR and va.target_light_color:
                    self.lighting.set_accent_color(va.target_light_color)
                    self.lighting.set_state(LightingState.ACTIVE)
                    en = f"RGBW halos set to {va.target_light_color.upper()}."
                    return SandboxCommandOutcome(
                        mode=self.mode,
                        reply_text=en,
                        reply_en=en,
                        brain_tier=self.brain_tier_label,
                    )
                else:
                    req = self.dispatcher.request_from_voice(va, timestamp_s=self.t_sim)

        if req is not None:
            self.waypoints = []
            outcome = self.dispatcher.evaluate_and_dispatch(req, self.last_snap)
            if outcome.accepted:
                self.mode = "ACTION"
            en = f"[{outcome.decision.value}] {outcome.display_name}: {outcome.voice_response}"
            return SandboxCommandOutcome(
                mode=self.mode,
                reply_text=en,
                reply_en=outcome.voice_response or outcome.display_name,
                brain_tier=self.brain_tier_label,
                accepted=bool(outcome.accepted),
                action_id=outcome.action_id,
            )

        # 7. General Chat, Spatial Recall & Reasoning -> VLMBrainRouter (Local Qwen 2.5 when enabled!)
        ctx = {
            "battery_soc_pct": self.last_snap.battery_soc_pct,
            "motor_max_temp_c": self.last_snap.motor_max_temp_c,
            "current_room": self.current_room_label(),
            "arena": self.arena_name,
        }
        if not sync_brain:
            self.brain_thinking = True
            self._brain_req_q.put((cmd, ctx))
            return SandboxCommandOutcome(
                mode=self.mode,
                reply_text=f"Thinking ({self.brain_tier_label})...",
                reply_en="",
                brain_tier=self.brain_tier_label,
                accepted=True,
                pending_async=True,
            )

        brain_rep = self.brain.respond(cmd, language=self.lang_mode, context=ctx)
        return SandboxCommandOutcome(
            mode=self.mode,
            reply_text=brain_rep.reply.text,
            reply_en=brain_rep.reply.en or brain_rep.reply.text,
            brain_tier=brain_rep.tier_used,
            accepted=True,
        )

    def _read_sensor(self, name: str, default: tuple[float, ...]) -> tuple[float, ...]:
        sl = self._sensor_slices.get(name)
        if sl is None:
            return default
        adr, dim = sl
        return tuple(float(x) for x in self.env.data.sensordata[adr : adr + dim])

    def _compute_walk_targets(self, cmd_vx: float, cmd_yaw: float) -> np.ndarray:
        """Compute real 34-DOF stepping targets phase-locked to `HitmonleeWalkEnv._phase_reference_offsets` + ONNX."""
        # Exact phase synchronization with HitmonleeWalkEnv._phase_reference_offsets() (reads data.time!)
        ph = (
            2.0 * math.pi * float(self.env.gait_freq_hz) * float(self.env.data.time)
            + float(self.env.phase_offset)
        ) % (2.0 * math.pi)
        self.walk_phase_rad = ph

        # Real phase-locked reference gait offsets (includes yaw steering + body-frame stabilization)
        self.env.cur_cmd_vx = float(cmd_vx)
        self.env.cur_cmd_yaw = float(cmd_yaw)
        self.env.steps += 1
        q_tgt = self.env.neutral_q.copy()
        ref_offsets = self.env._phase_reference_offsets()
        for idx_c, j_idx in enumerate(self.env.ctrl_idx):
            q_tgt[j_idx] += float(ref_offsets[idx_c])

        # Run REAL zero-qpos ContactSwitchedStateEstimator + folded ONNX policy using real XML sensors
        if self.onnx_runner is not None:
            gyro = self._read_sensor("torso_gyro", (0.0, 0.0, 0.0))
            accel = self._read_sensor("torso_accel", (0.0, 0.0, 9.81))
            l_sole = (
                self._read_sensor("sole_l_toe_in", (0.0,))[0],
                self._read_sensor("sole_l_toe_out", (0.0,))[0],
                self._read_sensor("sole_l_heel_in", (0.0,))[0],
                self._read_sensor("sole_l_heel_out", (0.0,))[0],
            )
            r_sole = (
                self._read_sensor("sole_r_toe_in", (0.0,))[0],
                self._read_sensor("sole_r_toe_out", (0.0,))[0],
                self._read_sensor("sole_r_heel_in", (0.0,))[0],
                self._read_sensor("sole_r_heel_out", (0.0,))[0],
            )
            q_now = np.asarray(self.env.data.qpos[self.env.all_qpos_ids], dtype=np.float64)
            qd_now = np.asarray(self.env.data.qvel[self.env.all_qvel_ids], dtype=np.float64)
            est = self.estimator.update(
                dt_s=self.env.dt,
                gyro_rad_s=(gyro[0], gyro[1], gyro[2]),
                accel_m_s2=(accel[0], accel[1], accel[2]),
                joint_names=tuple(self.env.all_joints),
                q_rad=q_now,
                qd_rad_s=qd_now,
                left_sole_n=l_sole,
                right_sole_n=r_sole,
            )
            obs_pkt = RobotObservation(
                joints=JointState(
                    names=tuple(self.env.all_joints),
                    q_rad=q_now,
                    qd_rad_s=qd_now,
                    tau_nm=np.zeros_like(q_now),
                    temp_c=np.full_like(q_now, 36.0),
                    online_mask=tuple(True for _ in self.env.all_joints),
                    timestamp_s=self.t_sim,
                ),
                imu=IMUReading(
                    quat_wxyz=est.quat_wxyz,
                    gyro_rad_s=(gyro[0], gyro[1], gyro[2]),
                    accel_m_s2=(accel[0], accel[1], accel[2]),
                    dual_imu_disagreement_deg=0.0,
                    timestamp_s=self.t_sim,
                ),
                bms=PowerBMSState(pack_voltage_v=50.4, pack_current_a=8.0, soc_pct=88.0, timestamp_s=self.t_sim),
                left_sole_n=l_sole,
                right_sole_n=r_sole,
                timestamp_s=self.t_sim,
            )
            obs_vec = build_onboard_policy_obs(
                obs_pkt,
                est,
                neutral_q=self.env.neutral_q,
                prev_action=self.prev_onnx_action,
                cmd_vx=cmd_vx,
                cmd_yaw=cmd_yaw,
                phase_rad=ph,
            )
            act = self.onnx_runner.predict(obs_vec)
            self.prev_onnx_action = act.astype(np.float32)
            self.onnx_steps_run += 1
            # Apply policy outputs using trained `env.ctrl_spans` (bounded for safe CPU-policy stability)
            for idx_a, jname in enumerate(WALK_ACTIVE_JOINTS):
                if jname in self.j2i and idx_a < len(act) and idx_a < len(self.env.ctrl_spans):
                    span = float(self.env.ctrl_spans[idx_a])
                    q_tgt[self.j2i[jname]] += float(np.clip(act[idx_a], -1.0, 1.0)) * span * 0.35
        return q_tgt

    def step_once(self) -> dict[str, Any]:
        """Advance real MuJoCo physics by 1 control step (`env.dt = 0.02 s` / 50 Hz, zero qpos cheating)."""
        dt_ctrl = self.env.dt
        if (self.t_sim - self.last_ray_t) >= 0.25:
            self.last_snap = measure_mujoco_environment(self.env, now_s=self.t_sim)
            self.last_ray_t = self.t_sim

        st = self.dispatcher.tick(self.t_sim, self.last_snap)
        lgt_cmd = self.lighting.tick(dt_ctrl)
        _sync_mujoco_eye_lighting(self.env.model, self.eye_mat_id, lgt_cmd)

        q_tgt = self.env.neutral_q.copy()
        single_leg_left = False
        com_y_target = 0.0

        # Active locomotion / A* navigation mode (100% physics-stepped, ZERO qpos teleportation!)
        if self.mode in ("ONNX_WALK", "ASTAR_NAV"):
            cmd_vx, cmd_yaw = 0.38, 0.0
            err_yaw = 0.0

            if self.mode == "ASTAR_NAV" and self.waypoints:
                px, py = float(self.env.data.qpos[0]), float(self.env.data.qpos[1])
                tx, ty = self.waypoints[min(self.wp_idx, len(self.waypoints) - 1)]
                dist = math.hypot(tx - px, ty - py)
                if dist < 0.26:
                    if self.wp_idx + 1 < len(self.waypoints):
                        self.wp_idx += 1
                        tx, ty = self.waypoints[self.wp_idx]
                    else:
                        self.mode = "IDLE"
                        self.waypoints = []
                        cmd_vx = 0.0
                if self.mode == "ASTAR_NAV":
                    yaw_now = _yaw_from_quat(self.env.data.qpos[3:7])
                    des_yaw = math.atan2(ty - py, tx - px)
                    err_yaw = (des_yaw - yaw_now + math.pi) % (2.0 * math.pi) - math.pi
                    cmd_yaw = float(np.clip(1.6 * err_yaw, -0.75, 0.75))
                    # Turn in place first if heading error is large (>60 deg), then walk forward
                    cmd_vx = float(np.clip(0.42 * max(0.0, math.cos(err_yaw)), 0.0, 0.42))

            if self.mode in ("ONNX_WALK", "ASTAR_NAV"):
                # Heading-gated 60 GHz clear-glass & opaque obstacle braking
                # (Only halts when actually advancing toward the front hazard, so turning/walking away always recovers!)
                moving_forward = (self.mode == "ONNX_WALK") or (abs(err_yaw) < math.radians(60.0) and cmd_vx > 0.05)
                if moving_forward:
                    ray = raycast_multiwave_clearance(self.env.model, self.env.data)
                    clr = ray.clearance
                    if clr.glass_hazard_detected and clr.mmwave_front_m < 0.90:
                        self.mode = "GLASS_HALT"
                        self.waypoints = []
                        self.last_glass_halt_m = float(clr.mmwave_front_m)
                    elif self.mode == "ONNX_WALK" and clr.fused_front_m < 0.55:
                        self.mode = "OBSTACLE_HALT"
                        self.waypoints = []
                        self.last_obstacle_halt_m = float(clr.fused_front_m)

                if self.mode in ("ONNX_WALK", "ASTAR_NAV"):
                    q_tgt = self._compute_walk_targets(cmd_vx, cmd_yaw)
        elif st.phase != ActionPhase.IDLE and st.action_id is not None:
            self.mode = "ACTION"
            if st.phase == ActionPhase.ENTER:
                alpha = _smoothstep(st.phase_elapsed_s / max(st.enter_s, 1e-4))
                q_peak, single_leg_left = _make_pose_targets(
                    st.action_id, st.variant, 0.0, st.hold_s, self.env.neutral_q, self.j2i, scale_factor=st.scale_factor
                )
                q_tgt = (1.0 - alpha) * self.env.neutral_q + alpha * q_peak
                if st.action_id == "hayyaa" and st.variant == "full":
                    shift_a = _smoothstep(st.phase_elapsed_s / max(0.65 * st.enter_s, 1e-4))
                    lift_a = _smoothstep((st.phase_elapsed_s - 0.65 * st.enter_s) / max(0.35 * st.enter_s, 1e-4))
                    q_shift = self.env.neutral_q.copy()
                    q_shift[self.j2i["left_ankle_roll"]] = +0.20
                    q_shift[self.j2i["right_ankle_roll"]] = +0.20
                    q_shift[self.j2i["left_hip_roll"]] = -0.07
                    q_shift[self.j2i["right_hip_roll"]] = -0.22
                    q_mid = (1.0 - shift_a) * self.env.neutral_q + shift_a * q_shift
                    q_tgt = (1.0 - lift_a) * q_mid + lift_a * q_peak
                    single_leg_left = lift_a > 0.12
                    mid_y = 0.5 * (float(self.env.data.xpos[self.env.lfoot_bid][1]) + float(self.env.data.xpos[self.env.rfoot_bid][1]))
                    com_y_target = (1.0 - shift_a) * mid_y + shift_a * float(self.env.data.xpos[self.env.lfoot_bid][1])
                elif st.action_id == "guard":
                    u_e = float(np.clip(st.phase_elapsed_s / max(st.enter_s, 1e-4), 0.0, 1.0))
                    step_lift = (math.sin(math.pi * u_e) ** 1.4) * st.scale_factor
                    q_tgt[self.j2i["left_hip_pitch"]] -= 0.34 * step_lift
                    q_tgt[self.j2i["left_knee"]] += 0.52 * step_lift
                    q_tgt[self.j2i["left_ankle_pitch"]] -= 0.12 * step_lift
                    mid_y = 0.5 * (float(self.env.data.xpos[self.env.lfoot_bid][1]) + float(self.env.data.xpos[self.env.rfoot_bid][1]))
                    com_y_target = (1.0 - 0.65 * step_lift) * mid_y + 0.65 * step_lift * float(self.env.data.xpos[self.env.rfoot_bid][1])
            elif st.phase == ActionPhase.HOLD:
                q_tgt, single_leg_left = _make_pose_targets(
                    st.action_id,
                    st.variant,
                    st.phase_elapsed_s,
                    st.hold_s,
                    self.env.neutral_q,
                    self.j2i,
                    scale_factor=st.scale_factor,
                )
                if single_leg_left:
                    com_y_target = float(self.env.data.xpos[self.env.lfoot_bid][1])
            else:
                alpha = _smoothstep(st.phase_elapsed_s / max(st.return_s, 1e-4))
                q_peak, _ = _make_pose_targets(
                    st.action_id, st.variant, st.hold_s, st.hold_s, self.env.neutral_q, self.j2i, scale_factor=st.scale_factor
                )
                q_tgt = (1.0 - alpha) * q_peak + alpha * self.env.neutral_q
                single_leg_left = False
        elif self.mode == "ACTION":
            self.mode = "IDLE"

        # Standing / action COM balance compensation in TRUE body frame (gated OFF during ONNX_WALK/ASTAR_NAV
        # so we never fight HitmonleeWalkEnv._phase_reference_offsets()'s own body-frame stabilizer!)
        q_cmd = q_tgt.copy()
        if self.mode not in ("ONNX_WALK", "ASTAR_NAV"):
            rl_b, pf_b = _body_tilt_from_quat(self.env.data.qpos[3:7])
            yaw_now = _yaw_from_quat(self.env.data.qpos[3:7])
            av_b = self._read_sensor("torso_gyro", tuple(float(v) for v in self.env.data.qvel[3:6]))
            com = self.env.data.subtree_com[self.env.pelvis_bid]
            lf = self.env.data.xpos[self.env.lfoot_bid]
            rf = self.env.data.xpos[self.env.rfoot_bid]
            supp_wx = float(lf[0]) if single_leg_left else 0.5 * (float(lf[0]) + float(rf[0]))
            supp_wy = (
                float(lf[1])
                if single_leg_left
                else (com_y_target if abs(com_y_target) > 1e-4 else 0.5 * (float(lf[1]) + float(rf[1])))
            )
            dx_w = float(com[0]) - supp_wx
            dy_w = float(com[1]) - supp_wy
            cy, sy = math.cos(yaw_now), math.sin(yaw_now)
            xe = (cy * dx_w + sy * dy_w) - 0.045
            ye = -sy * dx_w + cy * dy_w
            pc = float(np.clip(+0.55 * pf_b + 0.08 * float(av_b[1]) + 1.80 * xe, -0.24, 0.24))
            rc = float(np.clip(-0.45 * rl_b - 0.07 * float(av_b[0]) - 2.40 * ye, -0.22, 0.22))
            q_cmd[self.j2i["left_ankle_pitch"]] += pc
            q_cmd[self.j2i["left_ankle_roll"]] += rc
            if not single_leg_left:
                q_cmd[self.j2i["right_ankle_pitch"]] += pc
                q_cmd[self.j2i["right_ankle_roll"]] += rc
            else:
                q_cmd[self.j2i["left_hip_roll"]] += float(np.clip(-1.2 * ye, -0.12, 0.12))
        q_cmd = np.clip(q_cmd, self.env.all_ranges[:, 0], self.env.all_ranges[:, 1])

        for _ in range(self.env.decimation):
            tau = np.clip(
                self.env.kp * (q_cmd - self.env.data.qpos[self.env.all_qpos_ids])
                - self.env.kd * self.env.data.qvel[self.env.all_qvel_ids],
                -self.env.peak_nm,
                self.env.peak_nm,
            )
            self.env.data.ctrl[:] = self.env.thermal.apply(tau, float(self.env.model.opt.timestep))
            mujoco.mj_step(self.env.model, self.env.data)

        self.t_sim += dt_ctrl
        return {
            "t_sim": self.t_sim,
            "mode": self.mode,
            "room": self.current_room_label(),
            "action_state": st,
            "pelvis_z": float(self.env.data.qpos[2]),
            "yaw_rad": _yaw_from_quat(self.env.data.qpos[3:7]),
            "xy": (float(self.env.data.qpos[0]), float(self.env.data.qpos[1])),
        }


def launch_sandbox_arena(
    embodiment_dir: str | Path,
    *,
    arena: str = "sg_apartment",
    language: str = "bilingual",
    enable_mic: bool = True,
    enable_tts: bool = True,
    whisper_model: str = "auto",
    use_lod: bool = True,
    enable_local_qwen: bool | None = None,
) -> None:
    """Open live 60 FPS Full-Stack 3D MuJoCo Sandbox Arena window with voice, A*, ONNX & async Qwen brain."""
    import mujoco.viewer

    ctrl = SandboxController(
        embodiment_dir,
        arena=arena,
        language=language,
        use_lod=use_lod,
        enable_local_qwen=enable_local_qwen,
    )
    cmd_queue: queue.Queue[str] = queue.Queue()
    stop_event = threading.Event()
    hud = _HudState()
    tts = _SerializedTTSWorker(stop_event, hud) if enable_tts else None
    color_idx = [0]

    mic_ok = False
    if enable_mic:
        mic_ok = _start_mic_listener(cmd_queue, stop_event, hud, whisper_model=whisper_model)
    else:
        with hud.lock:
            hud.mic_status = "OFF (--no-mic) | Keys F1-F12/R/P/X or terminal"

    def _stdin_worker() -> None:
        while not stop_event.is_set():
            try:
                line = input("\n[Sandbox EN/中文/Singlish | 1-7 | w=walk | d=desk | k=kitchen | s=stop | q=quit] > ").strip()
            except (EOFError, KeyboardInterrupt):
                stop_event.set()
                break
            if line.lower() in ("q", "quit", "exit"):
                stop_event.set()
                break
            if line:
                with hud.lock:
                    hud.last_heard = f'[typed] "{line}"'
                cmd_queue.put(line)

    if sys.stdin is not None and sys.stdin.isatty():
        threading.Thread(target=_stdin_worker, daemon=True, name="pokebot-stdin").start()

    def _on_viewer_key(keycode: int) -> None:
        """Non-colliding 3D window keys (F1-F12, R, P, X, V) — never triggers MuJoCo W/T/S/C/H/M/1-5!"""
        if keycode in GLFW_FKEY_COMMANDS:
            cmd_str, label = GLFW_FKEY_COMMANDS[keycode]
            with hud.lock:
                hud.last_heard = label
            cmd_queue.put(cmd_str)
            return
        try:
            ch = chr(keycode).lower()
        except ValueError:
            return
        if ch == "r":
            color_idx[0] = (color_idx[0] + 1) % len(COLOR_CYCLE)
            theme = COLOR_CYCLE[color_idx[0]]
            with hud.lock:
                hud.last_heard = f"[R] lights {theme}"
            cmd_queue.put(f"Hitmonlee, lights {theme}")
        elif ch == "p":
            _, act_id = ctrl.world_io.map_body_touch_to_stimulus("crown_pat")
            with hud.lock:
                hud.last_heard = "[P] Crown Head-Pat -> UwU Hearts!"
            cmd_queue.put("7" if act_id == "uwu" else "6")
        elif ch == "x":
            with hud.lock:
                hud.last_heard = "[X] STOP"
            cmd_queue.put("s")
        elif ch == "v":
            with hud.lock:
                hud.mic_muted = not hud.mic_muted
                hud.mic_status = "MUTED" if hud.mic_muted else "LISTENING - JUST SPEAK!"

    print("=" * 90)
    print(f"POKEBOT LIVE SANDBOX ARENA — {ctrl.emb.name} | Arena: {arena} | Brain: {ctrl.brain_tier_label}")
    print(f"Mesh: {ctrl.xml_path.name} ({ctrl.env.model.nmeshface:,} tris) | Real Sensors: {ctrl.real_sensors_active} | ONNX: {'READY' if ctrl.onnx_runner else 'OFF'}")
    print(f"Mic STT: {'ON (hands-free auto-VAD)' if mic_ok else 'OFF'}")
    print("3D Window Keys (zero MuJoCo conflict): [F1]Guard [F2]Hayyaa [F3]T-Pose [F4]Crouch [F5]Dab [F6]Wave [F7]UwU")
    print("                [F8]ONNX Walk [F9]A* Study Desk [F10]A* Kitchen [F11]Activate [F12]Torch")
    print("                [R]RGBW Color [P]Head-Pat [X]Stop [V]Mute Mic")
    print('Voice/Chat: "Walk to study desk" | "Go to bathroom" | "Where is my water bottle?" | "飞腿郎，卖萌"')
    print("=" * 90)

    last_hud_wall = 0.0
    last_sync_wall = 0.0
    step_count = 0
    t_fps_mark = time.perf_counter()

    try:
        with mujoco.viewer.launch_passive(
            ctrl.env.model,
            ctrl.env.data,
            key_callback=_on_viewer_key,
            show_left_ui=False,
            show_right_ui=False,
        ) as viewer:
            with viewer.lock():
                viewer.cam.lookat[:] = [0.0, 0.0, 0.72]
                viewer.cam.distance = 3.10
                viewer.cam.elevation = -16.0
                viewer.cam.azimuth = 142.0
                if os.environ.get("POKEBOT_NO_SHADOWS", "0") == "1":
                    viewer.user_scn.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = 0

            while viewer.is_running() and not stop_event.is_set():
                t_wall0 = time.perf_counter()

                # 1. Drain completed async Qwen/VLM replies without blocking physics!
                for async_out in ctrl.poll_async_brain_replies():
                    print(f"[{ctrl.emb.name} | {async_out.mode} | {async_out.brain_tier}] {async_out.reply_text}")
                    with hud.lock:
                        hud.last_reply = async_out.reply_en or async_out.reply_text
                        hud.brain_thinking = ctrl.brain_thinking
                    if tts is not None:
                        tts.speak(async_out.reply_en or async_out.reply_text)

                # 2. Dispatch incoming voice/hotkey/stdin commands (sync_brain=False keeps 50 Hz loop butter-smooth!)
                while not cmd_queue.empty():
                    raw_cmd = cmd_queue.get_nowait()
                    out = ctrl.handle_command(raw_cmd, hud=hud, sync_brain=False)
                    print(f"[{ctrl.emb.name} | {out.mode} | {out.brain_tier}] {out.reply_text}")
                    with hud.lock:
                        hud.last_reply = out.reply_en or out.reply_text
                        hud.brain_thinking = ctrl.brain_thinking
                    if tts is not None and not out.pending_async:
                        tts.speak(out.reply_en or out.reply_text)

                # 3. Step real MuJoCo physics under viewer lock (thread-safe!)
                with viewer.lock():
                    tick_info = ctrl.step_once()
                    if ctrl.mode in ("ONNX_WALK", "ASTAR_NAV"):
                        viewer.cam.lookat[0] = 0.94 * viewer.cam.lookat[0] + 0.06 * tick_info["xy"][0]
                        viewer.cam.lookat[1] = 0.94 * viewer.cam.lookat[1] + 0.06 * tick_info["xy"][1]

                if ctrl.mode == "GLASS_HALT" and ctrl.last_glass_halt_m is not None:
                    msg = f"60 GHz CLEAR-GLASS HALT at {ctrl.last_glass_halt_m:.2f} m! / 检测到玻璃门，已安全刹停。"
                    with hud.lock:
                        hud.last_reply = msg
                    if tts is not None:
                        tts.speak(f"Clear glass detected at {ctrl.last_glass_halt_m:.1f} meters. Halting safely.")
                    ctrl.last_glass_halt_m = None
                elif ctrl.mode == "OBSTACLE_HALT" and ctrl.last_obstacle_halt_m is not None:
                    msg = f"OBSTACLE HALT at {ctrl.last_obstacle_halt_m:.2f} m! / 前方有障碍物，已安全停止。"
                    with hud.lock:
                        hud.last_reply = msg
                    if tts is not None:
                        tts.speak("Obstacle ahead. Halting safely.")
                    ctrl.last_obstacle_halt_m = None

                step_count += 1
                now_wall = time.perf_counter()
                if (now_wall - last_hud_wall) >= 0.16:
                    dt_win = max(1e-3, now_wall - t_fps_mark)
                    fps_now = step_count / dt_win if step_count > 0 else 50.0
                    if dt_win >= 0.5:
                        with hud.lock:
                            hud.fps_ema = 0.7 * hud.fps_ema + 0.3 * fps_now
                        step_count = 0
                        t_fps_mark = now_wall

                    st = tick_info["action_state"]
                    with hud.lock:
                        mode_txt = ctrl.mode
                        if ctrl.mode == "ASTAR_NAV" and ctrl.target_room:
                            mode_txt = f"A* NAV -> {ctrl.target_room} (wp {ctrl.wp_idx}/{len(ctrl.waypoints)})"
                        elif st.action_id and st.phase != ActionPhase.IDLE:
                            mode_txt = f"{st.action_id.upper()} ({st.phase.value})"
                        torch_txt = " + TORCH" if ctrl.lighting.state == LightingState.TORCH else ""
                        lgt_txt = f"{ctrl.lighting.accent_theme.upper()}{torch_txt}"
                        lvl_bars = "#" * min(10, int(hud.mic_level * 180))
                        pixel_st = ctrl.pixel_display.sync_for_action(
                            st.action_id if st.phase != ActionPhase.IDLE else None
                        )
                        eye_label = EyePixelMode.THINKING_EQ.value if hud.brain_thinking else pixel_st.eye_mode.value
                        rt_ratio = hud.fps_ema * ctrl.env.dt
                        top_left_k = (
                            "ARENA / ROOM\nBRAIN TIER\nMODE\nMIC STATUS\nMIC LEVEL\n"
                            "LAST HEARD\nRGBW / EYES\nSIM SPEED"
                        )
                        top_left_v = (
                            f"{_ascii_hud(arena, 28)} ({tick_info['room']})\n"
                            f"{ctrl.brain_tier_label}{' [THINKING]' if hud.brain_thinking else ''}\n"
                            f"{_ascii_hud(mode_txt, 46)}\n"
                            f"{_ascii_hud(hud.mic_status, 46)}\n"
                            f"[{lvl_bars:<10}]\n"
                            f"{_ascii_hud(hud.last_heard, 56)}\n"
                            f"{lgt_txt} | Eyes:{eye_label}\n"
                            f"{hud.fps_ema:.0f} Hz ({rt_ratio:.2f}x realtime)"
                        )
                        bot_left_k = "SANDBOX KEYS (F1-F12)"
                        bot_left_v = (
                            "[F1]Guard [F2]Hayyaa [F3]T-Pose [F4]Crouch [F5]Dab [F6]Wave [F7]UwU\n"
                            "[F8]Walk [F9]Desk [F10]Kitchen [F11]Activate [F12]Torch [R]Color [P]Pat [X]Stop [V]Mute"
                        )
                        bot_right_k = "HITMONLEE"
                        bot_right_v = _ascii_hud(hud.last_reply, 86)

                    try:
                        viewer.set_texts([
                            (mujoco.mjtFontScale.mjFONTSCALE_150, mujoco.mjtGridPos.mjGRID_TOPLEFT, top_left_k, top_left_v),
                            (mujoco.mjtFontScale.mjFONTSCALE_100, mujoco.mjtGridPos.mjGRID_BOTTOMLEFT, bot_left_k, bot_left_v),
                            (mujoco.mjtFontScale.mjFONTSCALE_100, mujoco.mjtGridPos.mjGRID_BOTTOMRIGHT, bot_right_k, bot_right_v),
                        ])
                    except Exception:
                        pass
                    last_hud_wall = now_wall

                if (now_wall - last_sync_wall) >= (1.0 / 45.0):
                    viewer.sync()
                    last_sync_wall = now_wall

                dt_sleep = ctrl.env.dt - (time.perf_counter() - t_wall0)
                if dt_sleep > 0:
                    time.sleep(dt_sleep)
    finally:
        stop_event.set()
        ctrl.close()


# Backward-compatible alias for `entrypoints/voice_arena.py`
launch_interactive_voice_arena = launch_sandbox_arena
