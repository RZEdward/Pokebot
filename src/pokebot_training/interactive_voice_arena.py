"""Interactive Laptop MuJoCo 3D Arena + Live Bilingual (EN/ZH) Voice & Text Console.

Launches a real-time 60 FPS `mujoco.viewer` window on your laptop where you can
see Hitmonlee (or any of the 151 Pokemon embodiments) in an arena, trigger
Programmed Actions via:
  - Live laptop microphone (offline `sounddevice` + `faster-whisper` when installed)
  - Bilingual English / Mandarin / Pinyin text commands (`"Hitmonlee, Hayyaa"`, `"飞腿郎，卖萌"`, `"停"`)
  - Instant single-key shortcuts (`1=Guard`, `2=Hayyaa`, `3=T-Pose`, `4=Crouch`, `5=Dab`, `6=Wave`, `7=UwU`, `s=Stop`)
  - Free-dialogue Mandarin practice (`"你好"`, `"你是谁"`, `"状态"`) powered by `DialogueEngine`

Live MuJoCo `mj_ray` scans supply a real `EnvironmentSnapshot` (front, left,
right, rear, overhead clearances + live IMU attitude + thermal telemetry) so
you can watch `EXECUTE_FULL`, `EXECUTE_REDUCED`, and `REJECTED` safety behavior
happen live in physics!
"""

from __future__ import annotations

import math
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import mujoco
import numpy as np

from pokebot_factory.motion_suite import HitmonleeWalkEnv
from pokebot_runtime import (
    ActionDecision,
    ActionPhase,
    ActionRequest,
    DialogueEngine,
    EnvironmentSnapshot,
    LanguageMode,
    LightingController,
    LightingState,
    ProgrammedActionDispatcher,
    SkillCommand,
    TriggerSource,
    WakeWordRouter,
    load_persona_profile,
)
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


def _speak_nonblocking(text: str) -> None:
    """Best-effort local Windows SAPI TTS speaker output (zero extra dependencies)."""
    if sys.platform != "win32" or not text.strip():
        return
    clean = text.replace("'", " ").replace('"', " ").replace("\n", " ")[:240]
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


def _play_activate_cry(embodiment_dir: Path) -> None:
    if sys.platform != "win32":
        return
    wav_p = embodiment_dir / "assets" / "audio" / "hitmonlee_activate_cry.wav"
    if not wav_p.exists():
        return
    try:
        import winsound

        winsound.PlaySound(str(wav_p), winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass


def _start_mic_listener(
    cmd_queue: "queue.Queue[str]",
    stop_event: threading.Event,
    *,
    whisper_model: str = "tiny",
) -> bool:
    """Optional offline laptop microphone listener (`sounddevice` + `faster-whisper`)."""
    try:
        import sounddevice as sd
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
    except ImportError:
        return False

    model = WhisperModel(whisper_model, device="cpu", compute_type="int8")

    def _worker() -> None:
        sr = 16000
        chunk_s = 2.6
        n_samples = int(sr * chunk_s)
        while not stop_event.is_set():
            try:
                audio = sd.rec(n_samples, samplerate=sr, channels=1, dtype="float32")
                sd.wait()
                rms = float(np.sqrt(np.mean(audio**2)))
                if rms < 0.015:
                    continue
                segments, _ = model.transcribe(audio.ravel(), beam_size=1)
                txt = " ".join(seg.text.strip() for seg in segments if getattr(seg, "text", "").strip())
                if txt:
                    print(f"\n[Mic Heard] {txt}")
                    cmd_queue.put(txt)
            except Exception:
                time.sleep(0.5)

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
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


def launch_interactive_voice_arena(
    embodiment_dir: str | Path,
    *,
    arena: str = "default",
    language: str = "bilingual",
    enable_mic: bool = False,
    enable_tts: bool = True,
) -> None:
    """Open live 3D MuJoCo arena window + bilingual EN/ZH voice/text/hotkey console."""
    import mujoco.viewer

    emb = Path(embodiment_dir).resolve()
    xml_path = _resolve_arena_xml(emb, arena)
    lang_mode = LanguageMode(language)

    lighting = LightingController(initial_state=LightingState.ACTIVE)
    router = WakeWordRouter(wake_word="hitmonlee", robot_id=emb.name)
    dispatcher = ProgrammedActionDispatcher.from_embodiment(
        emb,
        lighting_controller=lighting,
        log_jsonl_path=emb / "reports" / "live_voice_arena_log.jsonl",
    )
    dialogue = DialogueEngine(load_persona_profile(emb), language_mode=lang_mode)

    env = HitmonleeWalkEnv(xml_path, episode_seconds=3600.0, randomize=False)
    j2i = {n: i for i, n in enumerate(env.all_joints)}
    mujoco.mj_resetDataKeyframe(env.model, env.data, env.stand_key_id)
    mujoco.mj_forward(env.model, env.data)

    cmd_queue: queue.Queue[str] = queue.Queue()
    stop_event = threading.Event()

    mic_ok = False
    if enable_mic:
        mic_ok = _start_mic_listener(cmd_queue, stop_event)
        if not mic_ok:
            print("[VoiceArena] Note: install `faster-whisper` (`pip install faster-whisper`) for live mic STT. Falling back to text + hotkeys.")

    def _stdin_worker() -> None:
        while not stop_event.is_set():
            try:
                line = input("\n[You (EN / 中文 / 1-7 / s=stop / q=quit)] > ").strip()
            except (EOFError, KeyboardInterrupt):
                stop_event.set()
                break
            if line.lower() in ("q", "quit", "exit"):
                stop_event.set()
                break
            if line:
                cmd_queue.put(line)

    threading.Thread(target=_stdin_worker, daemon=True).start()

    print("=" * 76)
    print(f"POKEBOT LIVE VOICE ARENA — {emb.name} | Arena: {xml_path.name} | Lang: {lang_mode.value}")
    print(f"Mic STT: {'ACTIVE (offline faster-whisper)' if mic_ok else 'Text + Hotkeys (pass --mic after pip install faster-whisper)'}")
    print("Hotkeys: 1=Guard(防御) 2=Hayyaa(哈呀/飞腿) 3=T-Pose(T字) 4=Crouch(深蹲) 5=Dab(斜摆) 6=Wave(挥手) 7=UwU(卖萌) s=Stop(停)")
    print('Voice/Text examples: "Hitmonlee, Hayyaa" | "飞腿郎，卖萌" | "飞腿郎，防御" | "你好" | "停"')
    print("=" * 76)

    t_sim = 0.0
    dt_ctrl = env.dt

    with mujoco.viewer.launch_passive(env.model, env.data) as viewer:
        viewer.cam.lookat[:] = [0.0, 0.0, 0.72]
        viewer.cam.distance = 2.65
        viewer.cam.elevation = -10.0
        viewer.cam.azimuth = 148.0

        while viewer.is_running() and not stop_event.is_set():
            t_wall0 = time.perf_counter()
            snap = measure_mujoco_environment(env, now_s=t_sim)

            # Drain any incoming voice / text / hotkey commands
            while not cmd_queue.empty():
                raw_cmd = cmd_queue.get_nowait()
                low = raw_cmd.lower()
                if low in ("s", "stop", "停", "停止"):
                    st = dispatcher.cancel_active_action(now_s=t_sim, reason_code="USER_STOP", reason_detail="operator stop", env=snap)
                    msg = st.voice_response or "Holding neutral stance."
                    print(f"[{emb.name}] {msg}")
                    if enable_tts:
                        _speak_nonblocking(msg)
                    continue

                req: ActionRequest | None = None
                if low in HOTKEY_MAP:
                    req = ActionRequest(HOTKEY_MAP[low], TriggerSource.CONTROLLER_BUTTON, trigger_detail=f"hotkey:{low}", timestamp_s=t_sim)
                else:
                    # Try bilingual wake/voice router first (allow unaddressed commands in interactive console)
                    va = router.route_text(raw_cmd, now_s=t_sim, wake_already_confirmed=True, defer_action_safety=True)
                    if va.matched:
                        if va.skill == SkillCommand.STAND_READY:
                            _play_activate_cry(emb)
                            lighting.trigger_activate()
                            rep = dialogue.respond("hello", context={"battery_soc_pct": snap.battery_soc_pct, "motor_max_temp_c": snap.motor_max_temp_c}, timestamp_s=t_sim)
                            print(f"[{emb.name} ({rep.backend_name})] {rep.text}")
                            if enable_tts:
                                _speak_nonblocking(rep.en if lang_mode == LanguageMode.EN else rep.zh)
                            continue
                        req = dispatcher.request_from_voice(va, timestamp_s=t_sim)
                    else:
                        # Free conversational dialogue (Mandarin practice / status / personality!)
                        rep = dialogue.respond(
                            raw_cmd,
                            context={"battery_soc_pct": snap.battery_soc_pct, "motor_max_temp_c": snap.motor_max_temp_c},
                            timestamp_s=t_sim,
                        )
                        print(f"[{emb.name} ({rep.backend_name})] {rep.text}")
                        if enable_tts:
                            _speak_nonblocking(rep.en if lang_mode == LanguageMode.EN else rep.zh)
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
                    print(f"   Light: {outcome.lighting_cue.pattern} | Clearances(F/L/R): {snap.front_clearance_m:.2f}/{snap.left_clearance_m:.2f}/{snap.right_clearance_m:.2f} m")
                    if enable_tts:
                        _speak_nonblocking(rep.en if lang_mode == LanguageMode.EN else rep.zh)

            # Tick stateful dispatcher lifecycle + mid-action safety watchdog
            st = dispatcher.tick(t_sim, snap)
            lighting.tick(dt_ctrl)

            # Compute whole-body target pose + COM balance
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
                elif st.phase == ActionPhase.HOLD:
                    q_tgt, single_leg_left = _make_pose_targets(
                        st.action_id, st.variant, st.phase_elapsed_s, st.hold_s, env.neutral_q, j2i, scale_factor=st.scale_factor
                    )
                    if single_leg_left:
                        com_y_target = float(env.data.xpos[env.lfoot_bid][1])
                else:  # RETURN or ABORT_TO_NEUTRAL
                    alpha = _smoothstep(st.phase_elapsed_s / max(st.return_s, 1e-4))
                    q_peak, _ = _make_pose_targets(
                        st.action_id, st.variant, st.hold_s, st.hold_s, env.neutral_q, j2i, scale_factor=st.scale_factor
                    )
                    q_tgt = (1.0 - alpha) * q_peak + alpha * env.neutral_q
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
            viewer.sync()
            dt_sleep = dt_ctrl - (time.perf_counter() - t_wall0)
            if dt_sleep > 0:
                time.sleep(dt_sleep)

    stop_event.set()
