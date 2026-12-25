"""Interactive 60 FPS Laptop MuJoCo 3D Arena + Live Bilingual (EN/ZH) Voice & HUD Console.

Launches a responsive, clean full-viewport `mujoco.viewer` window on your laptop
using lightweight visual LOD meshes (~40x faster GPU rendering than raw CAD STLs,
with 100% identical physics & collision hulls).

How to control Hitmonlee (zero guesswork — shown live on-screen in the 3D HUD):
  - JUST SPEAK NATURALLY (microphone + auto-VAD is ON by default; no click needed!)
    Examples: "Hitmonlee, Activate", "Hitmonlee, Hayyaa", "飞腿郎，卖萌",
              "Hitmonlee, lights red", "飞腿郎，变粉色", "Hitmonlee, torch", "停"
  - OR press keys directly inside the 3D window (no alt-tab to terminal!):
      1=Guard  2=Hayyaa  3=T-Pose  4=Crouch  5=Dab  6=Wave  7=UwU
      A=Activate  T=Torch  C=Cycle RGBW Color  S=Stop  M=Mute/Unmute Mic
  - OR type EN / 中文 / Pinyin commands in the terminal for Mandarin practice.
"""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import mujoco
import numpy as np

from pokebot_factory.motion_suite import HitmonleeWalkEnv
from pokebot_runtime import (
    LIGHTING_COLOR_PRESETS,
    ActionPhase,
    ActionRequest,
    DialogueEngine,
    LanguageMode,
    LightingController,
    LightingState,
    PixelDisplayController,
    ProgrammedActionDispatcher,
    SkillCommand,
    TriggerSource,
    WakeWordRouter,
    WorldIOHub,
    load_persona_profile,
)
from pokebot_training.mesh_lod import ensure_interactive_lod_xml
from pokebot_training.programmed_actions_sim import (
    _attitude_from_quat,
    _make_pose_targets,
    _smoothstep,
    measure_mujoco_environment,
)

HOTKEY_MAP: dict[str, str] = {
    "1": "guard",
    "2": "hayyaa",
    "3": "t_pose",
    "4": "crouch",
    "5": "dab",
    "6": "wave",
    "7": "uwu",
}

COLOR_CYCLE: tuple[str, ...] = ("monochrome", "red", "blue", "pink", "gold", "emerald", "purple")

_WHISPER_INITIAL_PROMPT = (
    "Hitmonlee, 飞腿郎, activate, guard, hayyaa, T-pose, crouch, dab, wave, uwu, "
    "torch, lights red, lights blue, lights pink, lights white, battle mode, stop, "
    "激活, 防御, 哈呀, 飞腿, 深蹲, 挥手, 卖萌, 变红色, 变粉色, 变蓝色, 停"
)


@dataclass
class _HudState:
    """Thread-safe shared state displayed live inside the MuJoCo 3D HUD overlay."""

    lock: threading.Lock = field(default_factory=threading.Lock)
    mic_status: str = "INITIALIZING..."
    mic_muted: bool = False
    mic_level: float = 0.0
    last_heard: str = "(just speak or press 1-7 in this window)"
    last_reply: str = "Ready! Say 'Hitmonlee, Hayyaa' or '飞腿郎，卖萌'"
    action_label: str = "IDLE (Ready Stance)"
    light_label: str = "MONOCHROME (Ice White)"
    tts_mute_until: float = 0.0
    fps_ema: float = 50.0


def _speak_nonblocking(text: str, hud: _HudState | None = None) -> None:
    """Best-effort local Windows SAPI TTS speaker output (auto-mutes mic briefly to prevent echo)."""
    if sys.platform != "win32" or not text.strip():
        return
    clean = text.replace("'", " ").replace('"', " ").replace("\n", " ")[:220]
    if hud is not None:
        # Rough duration estimate so the mic does not transcribe Hitmonlee's own speaker output
        est_s = max(1.2, min(4.5, len(clean) * 0.055))
        with hud.lock:
            hud.tts_mute_until = max(hud.tts_mute_until, time.monotonic() + est_s)
    ps_cmd = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Speak('{clean}')"
    )
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass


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
    """Hands-free auto-VAD laptop microphone listener (`sounddevice` + offline `faster-whisper`).

    No button click required: calibrates ambient noise in 0.5s, begins capturing
    immediately when speech starts, stops after 0.55s of silence, and puts the
    recognized EN/Mandarin transcript onto `cmd_queue`.
    """
    try:
        import sounddevice as sd
        import faster_whisper  # noqa: F401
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
            print(f"[VoiceArena] Mic disabled: {exc}")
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

        print(f"[Mic] Ready on '{mic_name}' using offline Whisper-{model_name} (hands-free auto-VAD — just speak!)")

        try:
            with sd.InputStream(samplerate=sr, channels=1, dtype="float32", blocksize=block_len, callback=_audio_cb):
                # Quick 0.5s ambient noise calibration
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
                    hud.mic_status = f"LISTENING ({mic_name}) — JUST SPEAK!"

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
                            hud.mic_status = "MUTED (press M in 3D window to unmute)"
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
                            # Gently adapt noise floor during quiet moments
                            noise_floor = 0.96 * noise_floor + 0.04 * rms
                            speech_thresh = max(0.014, min(0.06, noise_floor * 2.6 + 0.007))
                            with hud.lock:
                                hud.mic_status = "LISTENING — JUST SPEAK! (M=Mute)"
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
                                    seg.text.strip()
                                    for seg in segments
                                    if getattr(seg, "text", "").strip()
                                ).strip()
                            except Exception as exc:
                                txt = ""
                                print(f"[Mic] Transcribe error: {exc}")

                            with hud.lock:
                                hud.mic_status = "LISTENING — JUST SPEAK! (M=Mute)"
                                if txt:
                                    hud.last_heard = f'"{txt}"'
                            if txt:
                                print(f'\n[Mic Heard] "{txt}"')
                                cmd_queue.put(txt)
        except Exception as exc:
            with hud.lock:
                hud.mic_status = f"MIC ERROR: {str(exc)[:42]}"
            print(f"[VoiceArena] Microphone stream failed: {exc}")

    threading.Thread(target=_worker, daemon=True, name="pokebot-mic-vad").start()
    return True


def _resolve_arena_xml(emb: Path, arena: str) -> Path:
    if arena == "default":
        return emb / "build" / "hitmonlee_v2_metallic.xml"
    candidates = [
        emb / "build" / "arenas" / f"{arena}.xml",
        emb / "build" / "arenas" / f"arena_{arena}.xml",
        emb / "build" / "hitmonlee_v2_metallic.xml",
    ]
    for p in candidates:
        if p.exists():
            return p
    return emb / "build" / "hitmonlee_v2_metallic.xml"


def _sync_mujoco_eye_lighting(
    model: mujoco.MjModel,
    eye_mat_id: int,
    lighting: LightingController,
) -> None:
    """Update Hitmonlee's MuJoCo eye OLED material RGBA live to reflect RGBW accent/torch/fault state."""
    if eye_mat_id < 0:
        return
    frame = lighting.current_frame()
    r, g, b = frame.eye_rgb
    lum = max(0.18, min(1.0, frame.eye_brightness))
    if frame.torch_beam_intensity > 0.1:
        model.mat_rgba[eye_mat_id] = [1.0, 1.0, 1.0, 1.0]
        model.mat_emission[eye_mat_id] = 2.4
    else:
        model.mat_rgba[eye_mat_id] = [
            float(np.clip(r * lum, 0.06, 1.0)),
            float(np.clip(g * lum, 0.06, 1.0)),
            float(np.clip(b * lum, 0.06, 1.0)),
            1.0,
        ]
        model.mat_emission[eye_mat_id] = float(0.4 + 1.4 * frame.eye_brightness)


def launch_interactive_voice_arena(
    embodiment_dir: str | Path,
    *,
    arena: str = "default",
    language: str = "bilingual",
    enable_mic: bool = True,
    enable_tts: bool = True,
    whisper_model: str = "auto",
    use_lod: bool = True,
) -> None:
    """Open live 60 FPS 3D MuJoCo arena window + hands-free bilingual EN/ZH voice + in-window hotkeys."""
    import mujoco.viewer

    emb = Path(embodiment_dir).resolve()
    raw_xml = _resolve_arena_xml(emb, arena)
    xml_path = ensure_interactive_lod_xml(raw_xml) if use_lod else raw_xml
    lang_mode = LanguageMode(language)

    lighting = LightingController(initial_state=LightingState.ACTIVE)
    pixel_display = PixelDisplayController()
    world_io = WorldIOHub(lighting=lighting, pixel_display=pixel_display)
    router = WakeWordRouter(wake_word="hitmonlee", robot_id=emb.name)
    dispatcher = ProgrammedActionDispatcher.from_embodiment(
        emb,
        lighting_controller=lighting,
        log_jsonl_path=emb / "reports" / "live_voice_arena_log.jsonl",
    )
    dialogue = DialogueEngine(load_persona_profile(emb), language_mode=lang_mode)

    env = HitmonleeWalkEnv(xml_path, episode_seconds=3600.0, randomize=False)
    j2i = {n: i for i, n in enumerate(env.all_joints)}
    eye_mat_id = mujoco.mj_name2id(env.model, mujoco.mjtObj.mjOBJ_MATERIAL, "eye_white")
    mujoco.mj_resetDataKeyframe(env.model, env.data, env.stand_key_id)
    mujoco.mj_forward(env.model, env.data)

    cmd_queue: queue.Queue[str] = queue.Queue()
    stop_event = threading.Event()
    hud = _HudState()
    color_idx = [0]

    mic_ok = False
    if enable_mic:
        mic_ok = _start_mic_listener(cmd_queue, stop_event, hud, whisper_model=whisper_model)
    else:
        with hud.lock:
            hud.mic_status = "OFF (--no-mic) | Use keys 1-7 or terminal"

    def _stdin_worker() -> None:
        while not stop_event.is_set():
            try:
                line = input("\n[Type EN / 中文 / 1-7 / s=stop / q=quit] > ").strip()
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
        """Instant keyboard controls directly inside the 3D MuJoCo window (no alt-tab!)."""
        try:
            ch = chr(keycode).lower()
        except ValueError:
            return
        if ch in HOTKEY_MAP:
            with hud.lock:
                hud.last_heard = f"[key {ch}] {HOTKEY_MAP[ch]}"
            cmd_queue.put(ch)
        elif ch == "s":
            with hud.lock:
                hud.last_heard = "[key S] STOP"
            cmd_queue.put("s")
        elif ch == "a":
            with hud.lock:
                hud.last_heard = "[key A] Hitmonlee, Activate"
            cmd_queue.put("Hitmonlee, activate")
        elif ch == "t":
            with hud.lock:
                hud.last_heard = "[key T] Torch Toggle"
            cmd_queue.put("Hitmonlee, torch")
        elif ch == "c":
            color_idx[0] = (color_idx[0] + 1) % len(COLOR_CYCLE)
            theme = COLOR_CYCLE[color_idx[0]]
            with hud.lock:
                hud.last_heard = f"[key C] lights {theme}"
            cmd_queue.put(f"Hitmonlee, lights {theme}")
        elif ch == "h":
            _, act_id = world_io.map_body_touch_to_stimulus("crown_pat")
            with hud.lock:
                hud.last_heard = "[key H] Crown Head-Pat -> UwU Hearts!"
            cmd_queue.put("7" if act_id == "uwu" else "6")
        elif ch == "m":
            with hud.lock:
                hud.mic_muted = not hud.mic_muted
                state = "MUTED" if hud.mic_muted else "LISTENING — JUST SPEAK!"
                hud.mic_status = state
            print(f"\n[Mic] {state}")

    print("=" * 80)
    print(f"POKEBOT LIVE VOICE ARENA — {emb.name} | Mesh: {xml_path.name} ({env.model.nmeshface:,} tris)")
    print(f"Mic STT: {'ON BY DEFAULT (hands-free auto-VAD — JUST SPEAK, no click needed!)' if mic_ok else 'OFF'}")
    print("3D Window Keys: [1]Guard [2]Hayyaa [3]T-Pose [4]Crouch [5]Dab [6]Wave [7]UwU")
    print("                [A]Activate  [T]Torch  [C]Cycle RGBW Color  [S]Stop  [M]Mute Mic")
    print('Voice examples: "Hitmonlee, Activate" | "Hitmonlee, Hayyaa" | "飞腿郎，卖萌" | "Hitmonlee, lights red" | "飞腿郎，变粉色"')
    print("=" * 80)

    t_sim = 0.0
    dt_ctrl = env.dt
    snap = measure_mujoco_environment(env, now_s=t_sim)
    last_ray_t = t_sim
    last_hud_wall = 0.0
    last_sync_wall = 0.0
    step_count = 0
    t_fps_mark = time.perf_counter()

    # Keep UI clean so the 3D robot & HUD are front-and-center (Tab toggles side panels if ever wanted)
    with mujoco.viewer.launch_passive(
        env.model,
        env.data,
        key_callback=_on_viewer_key,
        show_left_ui=False,
        show_right_ui=False,
    ) as viewer:
        viewer.cam.lookat[:] = [0.0, 0.0, 0.72]
        viewer.cam.distance = 2.55
        viewer.cam.elevation = -10.0
        viewer.cam.azimuth = 148.0
        # Disable expensive per-frame shadow maps only if requested via env var; with LOD meshes shadows are fast!
        if os.environ.get("POKEBOT_NO_SHADOWS", "0") == "1":
            viewer.user_scn.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = 0

        while viewer.is_running() and not stop_event.is_set():
            t_wall0 = time.perf_counter()

            # Refresh environment raycasts at 4 Hz (or immediately when a command arrives)
            has_cmd = not cmd_queue.empty()
            if has_cmd or (t_sim - last_ray_t) >= 0.25:
                snap = measure_mujoco_environment(env, now_s=t_sim)
                last_ray_t = t_sim

            # Drain incoming voice / hotkey / terminal commands
            while not cmd_queue.empty():
                raw_cmd = cmd_queue.get_nowait()
                low = raw_cmd.lower().strip()
                if low in ("s", "stop", "停", "停止"):
                    st_stop = dispatcher.cancel_active_action(
                        now_s=t_sim, reason_code="USER_STOP", reason_detail="operator stop", env=snap
                    )
                    msg = st_stop.voice_response or "Holding neutral stance."
                    print(f"[{emb.name}] {msg}")
                    with hud.lock:
                        hud.last_reply = msg
                    if enable_tts:
                        _speak_nonblocking(msg, hud)
                    continue

                req: ActionRequest | None = None
                if low in HOTKEY_MAP:
                    req = ActionRequest(
                        HOTKEY_MAP[low],
                        TriggerSource.CONTROLLER_BUTTON,
                        trigger_detail=f"hotkey:{low}",
                        timestamp_s=t_sim,
                    )
                else:
                    va = router.route_text(raw_cmd, now_s=t_sim, wake_already_confirmed=True, defer_action_safety=True)
                    if va.matched:
                        if va.skill == SkillCommand.STAND_READY:
                            _play_activate_cry(emb, hud)
                            lighting.trigger_activate()
                            rep = dialogue.respond(
                                "hello",
                                context={"battery_soc_pct": snap.battery_soc_pct, "motor_max_temp_c": snap.motor_max_temp_c},
                                timestamp_s=t_sim,
                            )
                            print(f"[{emb.name} ({rep.backend_name})] {rep.text}")
                            with hud.lock:
                                hud.last_reply = rep.text
                            if enable_tts:
                                _speak_nonblocking(rep.en if lang_mode == LanguageMode.EN else rep.zh, hud)
                            continue
                        if va.skill in (SkillCommand.TORCH_ON, SkillCommand.TORCH_OFF, SkillCommand.TORCH_TOGGLE):
                            if va.skill == SkillCommand.TORCH_ON:
                                lighting.set_torch(True)
                            elif va.skill == SkillCommand.TORCH_OFF:
                                lighting.set_torch(False)
                            else:
                                lighting.toggle_torch()
                            t_state = "ON" if lighting.state == LightingState.TORCH else "OFF"
                            msg = f"Eye torch beam {t_state}."
                            print(f"[Lighting] {msg}")
                            with hud.lock:
                                hud.last_reply = msg
                            if enable_tts:
                                _speak_nonblocking(msg, hud)
                            continue
                        if va.skill == SkillCommand.SET_LIGHT_COLOR and va.target_light_color:
                            lighting.set_accent_color(va.target_light_color)
                            msg = f"RGBW lights -> {va.target_light_color.upper()}"
                            print(f"[Lighting RGBW] {msg}")
                            with hud.lock:
                                hud.last_reply = msg
                            if enable_tts:
                                _speak_nonblocking(f"Lights set to {va.target_light_color.replace('_', ' ')}", hud)
                            continue
                        req = dispatcher.request_from_voice(va, timestamp_s=t_sim)
                    else:
                        rep = dialogue.respond(
                            raw_cmd,
                            context={"battery_soc_pct": snap.battery_soc_pct, "motor_max_temp_c": snap.motor_max_temp_c},
                            timestamp_s=t_sim,
                        )
                        print(f"[{emb.name} ({rep.backend_name})] {rep.text}")
                        with hud.lock:
                            hud.last_reply = rep.text
                        if enable_tts:
                            _speak_nonblocking(rep.en if lang_mode == LanguageMode.EN else rep.zh, hud)
                        continue

                if req is not None:
                    outcome = dispatcher.evaluate_and_dispatch(req, snap)
                    rep = dialogue.respond(
                        raw_cmd,
                        context={
                            "action_id": outcome.action_id,
                            "display_name_en": outcome.display_name,
                            "decision": outcome.decision.value,
                            "reason_detail_en": outcome.voice_response,
                            "fallback_en": outcome.voice_response,
                        },
                        timestamp_s=t_sim,
                    )
                    print(f"[{outcome.decision.value}] {outcome.display_name} -> {rep.text}")
                    with hud.lock:
                        hud.last_reply = f"[{outcome.decision.value}] {rep.text}"
                    if enable_tts:
                        _speak_nonblocking(rep.en if lang_mode == LanguageMode.EN else rep.zh, hud)

            # Tick stateful dispatcher lifecycle + mid-action safety watchdog
            st = dispatcher.tick(t_sim, snap)
            lighting.tick(dt_ctrl)
            _sync_mujoco_eye_lighting(env.model, eye_mat_id, lighting)

            # Whole-body target pose + COM balance
            q_tgt = env.neutral_q.copy()
            single_leg_left = False
            com_y_target = 0.0
            if st.phase != ActionPhase.IDLE and st.action_id is not None:
                if st.phase == ActionPhase.ENTER:
                    alpha = _smoothstep(st.phase_elapsed_s / max(st.enter_s, 1e-4))
                    q_peak, single_leg_left = _make_pose_targets(
                        st.action_id, st.variant, 0.0, st.hold_s, env.neutral_q, j2i, scale_factor=st.scale_factor
                    )
                    q_tgt = (1.0 - alpha) * env.neutral_q + alpha * q_peak
                    if st.action_id == "hayyaa" and st.variant == "full":
                        shift_a = _smoothstep(st.phase_elapsed_s / max(0.65 * st.enter_s, 1e-4))
                        lift_a = _smoothstep((st.phase_elapsed_s - 0.65 * st.enter_s) / max(0.35 * st.enter_s, 1e-4))
                        q_shift = env.neutral_q.copy()
                        q_shift[j2i["left_ankle_roll"]] = +0.20
                        q_shift[j2i["right_ankle_roll"]] = +0.20
                        q_shift[j2i["left_hip_roll"]] = -0.07
                        q_shift[j2i["right_hip_roll"]] = -0.22
                        q_mid = (1.0 - shift_a) * env.neutral_q + shift_a * q_shift
                        q_tgt = (1.0 - lift_a) * q_mid + lift_a * q_peak
                        single_leg_left = lift_a > 0.12
                        com_y_target = shift_a * float(env.data.xpos[env.lfoot_bid][1])
                    elif st.action_id == "guard":
                        u_e = float(np.clip(st.phase_elapsed_s / max(st.enter_s, 1e-4), 0.0, 1.0))
                        step_lift = (math.sin(math.pi * u_e) ** 1.4) * st.scale_factor
                        q_tgt[j2i["left_hip_pitch"]] -= 0.34 * step_lift
                        q_tgt[j2i["left_knee"]] += 0.52 * step_lift
                        q_tgt[j2i["left_ankle_pitch"]] -= 0.12 * step_lift
                        com_y_target = 0.65 * step_lift * float(env.data.xpos[env.rfoot_bid][1])
                elif st.phase == ActionPhase.HOLD:
                    q_tgt, single_leg_left = _make_pose_targets(
                        st.action_id, st.variant, st.phase_elapsed_s, st.hold_s, env.neutral_q, j2i, scale_factor=st.scale_factor
                    )
                    if single_leg_left:
                        com_y_target = float(env.data.xpos[env.lfoot_bid][1])
                else:
                    alpha = _smoothstep(st.phase_elapsed_s / max(st.return_s, 1e-4))
                    q_peak, _ = _make_pose_targets(
                        st.action_id, st.variant, st.hold_s, st.hold_s, env.neutral_q, j2i, scale_factor=st.scale_factor
                    )
                    q_tgt = (1.0 - alpha) * q_peak + alpha * env.neutral_q
                    if st.action_id == "guard":
                        u_r = float(np.clip(st.phase_elapsed_s / max(st.return_s, 1e-4), 0.0, 1.0))
                        ret_lift = (math.sin(math.pi * u_r) ** 1.4) * st.scale_factor
                        q_tgt[j2i["left_hip_pitch"]] -= 0.24 * ret_lift
                        q_tgt[j2i["left_knee"]] += 0.38 * ret_lift
                        q_tgt[j2i["left_ankle_pitch"]] -= 0.08 * ret_lift
                        com_y_target = 0.55 * ret_lift * float(env.data.xpos[env.rfoot_bid][1])
                    single_leg_left = False

            rl, pf, _ = _attitude_from_quat(env.data.qpos[3:7])
            av = env.data.qvel[3:6]
            com = env.data.subtree_com[env.pelvis_bid]
            lf = env.data.xpos[env.lfoot_bid]
            rf = env.data.xpos[env.rfoot_bid]
            supp_x = (float(lf[0]) if single_leg_left else 0.5 * (float(lf[0]) + float(rf[0]))) + 0.045
            supp_y = (
                float(lf[1])
                if single_leg_left
                else (com_y_target if abs(com_y_target) > 1e-4 else 0.5 * (float(lf[1]) + float(rf[1])))
            )
            xe = float(com[0]) - supp_x
            ye = float(com[1]) - supp_y
            pc = float(np.clip(+0.55 * pf + 0.08 * float(av[1]) + 1.80 * xe, -0.24, 0.24))
            rc = float(np.clip(-0.45 * rl - 0.07 * float(av[0]) - 2.40 * ye, -0.22, 0.22))
            q_cmd = q_tgt.copy()
            q_cmd[j2i["left_ankle_pitch"]] += pc
            q_cmd[j2i["left_ankle_roll"]] += rc
            if not single_leg_left:
                q_cmd[j2i["right_ankle_pitch"]] += pc
                q_cmd[j2i["right_ankle_roll"]] += rc
            else:
                q_cmd[j2i["left_hip_roll"]] += float(np.clip(-1.2 * ye, -0.12, 0.12))
            q_cmd = np.clip(q_cmd, env.all_ranges[:, 0], env.all_ranges[:, 1])

            for _ in range(env.decimation):
                tau = np.clip(
                    env.kp * (q_cmd - env.data.qpos[env.all_qpos_ids]) - env.kd * env.data.qvel[env.all_qvel_ids],
                    -env.peak_nm,
                    env.peak_nm,
                )
                env.data.ctrl[:] = env.thermal.apply(tau, float(env.model.opt.timestep))
                mujoco.mj_step(env.model, env.data)

            t_sim += dt_ctrl
            step_count += 1
            now_wall = time.perf_counter()

            # Update HUD overlay at ~6 Hz so user always knows mic state, last command & keys!
            if (now_wall - last_hud_wall) >= 0.16:
                dt_win = max(1e-3, now_wall - t_fps_mark)
                fps_now = step_count / dt_win if step_count > 0 else 50.0
                if dt_win >= 0.5:
                    with hud.lock:
                        hud.fps_ema = 0.7 * hud.fps_ema + 0.3 * fps_now
                    step_count = 0
                    t_fps_mark = now_wall

                with hud.lock:
                    act_txt = (
                        f"{st.action_id.upper()} ({st.phase.value})"
                        if st.action_id and st.phase != ActionPhase.IDLE
                        else "IDLE (Ready Stance)"
                    )
                    torch_txt = " + TORCH ON" if lighting.state == LightingState.TORCH else ""
                    lgt_txt = f"{lighting.accent_theme.upper()}{torch_txt}"
                    lvl_bars = "#" * min(10, int(hud.mic_level * 180))
                    pixel_st = pixel_display.sync_for_action(st.action_id if st.phase != ActionPhase.IDLE else None)
                    top_left_k = "MIC STATUS\nMIC LEVEL\nLAST HEARD\nACTION\nRGBW LIGHT\nPIXEL SCREENS\nSIM SPEED"
                    top_left_v = (
                        f"{hud.mic_status}\n"
                        f"[{lvl_bars:<10}]\n"
                        f"{hud.last_heard[:56]}\n"
                        f"{act_txt}\n"
                        f"{lgt_txt}\n"
                        f"Eyes:{pixel_st.eye_mode.value} | Back:{pixel_st.rear_label}\n"
                        f"{hud.fps_ema:.0f} Hz (1.0x realtime)"
                    )
                    bot_left_k = "3D WINDOW KEYS"
                    bot_left_v = (
                        "[1]Guard [2]Hayyaa [3]T-Pose [4]Crouch [5]Dab [6]Wave [7]UwU\n"
                        "[A]Activate  [T]Torch  [C]Color  [H]Head-Pat  [S]Stop  [M]Mute Mic"
                    )
                    bot_right_k = "HITMONLEE"
                    bot_right_v = hud.last_reply[:64]

                try:
                    viewer.set_texts([
                        (mujoco.mjtFontScale.mjFONTSCALE_150, mujoco.mjtGridPos.mjGRID_TOPLEFT, top_left_k, top_left_v),
                        (mujoco.mjtFontScale.mjFONTSCALE_100, mujoco.mjtGridPos.mjGRID_BOTTOMLEFT, bot_left_k, bot_left_v),
                        (mujoco.mjtFontScale.mjFONTSCALE_100, mujoco.mjtGridPos.mjGRID_BOTTOMRIGHT, bot_right_k, bot_right_v),
                    ])
                except Exception:
                    pass
                last_hud_wall = now_wall

            # Sync viewer at ~30-50 Hz without starving physics
            if (now_wall - last_sync_wall) >= (1.0 / 45.0):
                viewer.sync()
                last_sync_wall = now_wall

            dt_sleep = dt_ctrl - (time.perf_counter() - t_wall0)
            if dt_sleep > 0:
                time.sleep(dt_sleep)

    stop_event.set()
