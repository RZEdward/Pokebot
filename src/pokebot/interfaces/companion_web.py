"""Authenticated Live Hitmonlee Companion Web Cockpit, 10 Hz SSE Telemetry & QR Portal (`companion_server.py`).

Security, Privacy & Real-Time Architecture:
  - **PBKDF2-HMAC-SHA256 PIN Login (`/api/auth/login`) + HMAC-SHA256 Signed Bearer/Cookie Tokens:**
    PBKDF2 executes OUTSIDE the auth mutex so failed logins can NEVER stall E-STOP clear!
    PIN, TTL, lockout, and audit paths load from `config/default_os_config.json` (or `POKEBOT_OWNER_PIN` env).
  - **Zero DOM XSS & Zero Global Token Leak:** All client rendering uses safe `textContent` /
    `createElement` (ZERO `innerHTML` with user/reply data!), and the Bearer token stays inside a
    private JS closure (never `window._tok`).
  - **Cookie CSRF Guard + Full Logout Revocation:** Cross-site cookie POSTs rejected (`403`);
    `POST /api/auth/logout` revokes BOTH Bearer AND Cookie tokens and writes an audit event.
  - **Owner-Gated Camera Stream (`GET /api/camera/<cam>.jpg`):** Requires `role == "owner"`,
    checks `privacy_mode` AND private room geofence atomically inside `_hal_lock`, reuses a cached
    `MuJoCoCameraRenderer`, and logs every access/denial!
  - **Real Live Clearances & Persisted Capabilities:** `run_action()` runs real thread-safe
    `raycast_multiwave_clearance()` + live `EnvironmentSnapshot`, and capability/privacy toggles
    atomically persist to disk via `caps.save_atomic()` (when `persist_capabilities=True`).
  - **Owner Memory Inspect & Forget (`GET/DELETE /api/memory`) + SSE Client Cap & Clean Shutdown.**
"""

from __future__ import annotations

import datetime
import hashlib
import hmac
import io
import json
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from PIL import Image

from pokebot.cognition import PersistentMemoryStore, VLMBrainRouter, WebToolRegistry
from pokebot.hal import ControlMode, JointCommand, create_hal
from pokebot.autonomy.apartment_nav import MuJoCoCameraRenderer, raycast_multiwave_clearance
from pokebot.autonomy.behavior_tree import PendingCommand, PriorityBehaviorTree
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.hal.connectivity import ConnectivityManager, LinkProbe
from pokebot.hri.dialogue import LanguageMode
from pokebot.common.event_bus import FlightRecorder, RuntimeEventBus
from pokebot.common.config import load_os_config
from pokebot.control.programmed_actions import EnvironmentSnapshot
from pokebot.hri.pixel_display import (
    PixelDisplayController,
    render_eye_pair,
    render_rear_matrix_bitmap,
)
from pokebot.hri.qr_provisioning import QRProvisioningManager
from pokebot.autonomy.sensor_fusion import SensorFusionEngine
from pokebot.control.skill_router import SkillRouter
from pokebot.autonomy.world_io import MultiWaveClearance
from pokebot.interfaces.design_system import OBSIDIAN_CORE_CSS, ensure_brand_assets

_MAX_BODY_BYTES = 65536
_MAX_SSE_CLIENTS = 12


class OwnerAuthManager:
    """PBKDF2-HMAC-SHA256 PIN verifier + HMAC-SHA256 signed session tokens + bounded exponential lockout."""

    def __init__(
        self,
        *,
        owner_pin: str | None = None,
        ttl_s: float | None = None,
        max_failures: int | None = None,
        lockout_base_s: float | None = None,
        audit_log_path: str | Path | None = None,
    ) -> None:
        sec_cfg = load_os_config().get("security", {})
        eff_pin = owner_pin or os.environ.get("POKEBOT_OWNER_PIN") or str(sec_cfg.get("default_owner_pin", "106106"))
        self._salt = secrets.token_bytes(16)
        self._pin_hash = hashlib.pbkdf2_hmac("sha256", eff_pin.encode("utf-8"), self._salt, 100_000)
        self._signing_key = secrets.token_bytes(32)
        self.ttl_s = float(ttl_s if ttl_s is not None else sec_cfg.get("session_ttl_seconds", 43200.0))
        self.max_failures = int(max_failures if max_failures is not None else sec_cfg.get("max_failed_pin_attempts", 5))
        self.lockout_base_s = float(lockout_base_s if lockout_base_s is not None else sec_cfg.get("lockout_base_seconds", 15.0))
        self._revoked: dict[str, int] = {}  # token -> exp_unix (pruned by expiry, NEVER bulk-wiped!)
        self._failed_attempts: dict[str, int] = {}
        self._locked_until: dict[str, float] = {}
        self._lock = threading.RLock()
        self.audit_log_path = Path(audit_log_path).resolve() if audit_log_path else None
        if self.audit_log_path is not None:
            self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)

    def audit(self, *, client_ip: str, role: str, endpoint: str, decision: str, detail: str = "") -> None:
        if self.audit_log_path is None:
            return
        row = {
            "ts": round(time.time(), 3),
            "ip": client_ip,
            "role": role,
            "endpoint": endpoint,
            "decision": decision,
            "detail": detail,
        }
        with self._lock:
            with self.audit_log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def login(self, pin: str, *, client_ip: str = "127.0.0.1", now_s: float | None = None) -> tuple[int, dict[str, Any]]:
        now = time.time() if now_s is None else float(now_s)
        with self._lock:
            lock_until = self._locked_until.get(client_ip, 0.0)
            if now < lock_until:
                rem = round(lock_until - now, 1)
                self.audit(client_ip=client_ip, role="guest", endpoint="/api/auth/login", decision="LOCKED_429", detail=f"{rem}s remaining")
                return 429, {"ok": False, "error": f"Too many failed PIN attempts. Locked for {rem}s."}
            salt = self._salt
            expected_hash = self._pin_hash

        # Run 100k-iteration PBKDF2 OUTSIDE `_lock` so login attempts never stall E-STOP clear or SSE!
        cand_hash = hashlib.pbkdf2_hmac("sha256", str(pin).encode("utf-8"), salt, 100_000)

        with self._lock:
            if not hmac.compare_digest(cand_hash, expected_hash):
                if len(self._failed_attempts) > 1024:
                    self._failed_attempts.clear()
                    self._locked_until.clear()
                fails = self._failed_attempts.get(client_ip, 0) + 1
                self._failed_attempts[client_ip] = fails
                if fails >= self.max_failures:
                    backoff = self.lockout_base_s * (2 ** min(fails - self.max_failures, 6))
                    self._locked_until[client_ip] = now + backoff
                self.audit(client_ip=client_ip, role="guest", endpoint="/api/auth/login", decision="DENIED_401", detail=f"attempt={fails}")
                return 401, {"ok": False, "error": "Invalid owner PIN.", "attempts": fails}

            self._failed_attempts[client_ip] = 0
            self._locked_until.pop(client_ip, None)
            exp = int(now + self.ttl_s)
            nonce = secrets.token_hex(12)
            msg = f"owner:{exp}:{nonce}"
            sig = hmac.new(self._signing_key, msg.encode("utf-8"), hashlib.sha256).hexdigest()
            token = f"{msg}:{sig}"
            self.audit(client_ip=client_ip, role="owner", endpoint="/api/auth/login", decision="GRANTED_200")
            return 200, {"ok": True, "role": "owner", "token": token, "expires_at": exp}

    @staticmethod
    def extract_all_tokens(headers: dict[str, str] | None) -> list[tuple[str, str]]:
        """Return all `(token, source)` pairs present across Authorization Bearer and Cookie headers."""
        if not headers:
            return []
        low_h = {k.lower(): v for k, v in headers.items()}
        out: list[tuple[str, str]] = []
        auth = low_h.get("authorization", "")
        if auth.lower().startswith("bearer "):
            tok = auth[7:].strip()
            if tok:
                out.append((tok, "bearer"))
        if "cookie" in low_h:
            for part in low_h["cookie"].split(";"):
                if part.strip().startswith("pokebot_session="):
                    tok = part.strip().split("=", 1)[1].strip()
                    if tok:
                        out.append((tok, "cookie"))
                    break
        return out

    @staticmethod
    def extract_token(headers: dict[str, str] | None) -> tuple[str, str]:
        """Return primary `(token, source)` where source is `'bearer'`, `'cookie'`, or `'none'`."""
        toks = OwnerAuthManager.extract_all_tokens(headers)
        return toks[0] if toks else ("", "none")

    def _verify_token_exp(self, token: str, now: float) -> int | None:
        parts = token.split(":")
        if len(parts) != 4:
            return None
        role, exp_s, nonce, rx_sig = parts
        if role != "owner":
            return None
        try:
            exp = int(exp_s)
        except ValueError:
            return None
        if now > exp:
            return None
        msg = f"{role}:{exp_s}:{nonce}"
        calc = hmac.new(self._signing_key, msg.encode("utf-8"), hashlib.sha256).hexdigest()
        return exp if hmac.compare_digest(rx_sig, calc) else None

    def logout(self, token: str | None, *, client_ip: str = "127.0.0.1", now_s: float | None = None) -> bool:
        """Revoke ONLY cryptographically valid, non-expired owner tokens (immune to bogus-token wipe DoS!)."""
        if not token:
            return False
        now = time.time() if now_s is None else float(now_s)
        tok = token.strip()
        exp = self._verify_token_exp(tok, now)
        if exp is None:
            return False
        with self._lock:
            # Prune naturally expired entries only — NEVER bulk-clear active revocations!
            expired = [k for k, v in self._revoked.items() if now > v]
            for k in expired:
                self._revoked.pop(k, None)
            self._revoked[tok] = exp
        self.audit(client_ip=client_ip, role="owner", endpoint="/api/auth/logout", decision="REVOKED_200")
        return True

    def resolve_role(self, headers: dict[str, str] | None, *, now_s: float | None = None) -> str:
        """Strictly derive role from verified HMAC-SHA256 Bearer/Cookie token; default is ALWAYS 'guest'."""
        token, _ = self.extract_token(headers)
        if not token:
            return "guest"
        with self._lock:
            if token in self._revoked:
                return "guest"
        now = time.time() if now_s is None else float(now_s)
        return "owner" if self._verify_token_exp(token, now) is not None else "guest"


class CompanionAppState:
    """Thread-safe 5-layer robot runtime state with decoupled HAL vs Brain/DB locks."""

    def __init__(
        self,
        embodiment_dir: str | Path,
        *,
        memory_db: str | Path | None = None,
        owner_pin: str | None = None,
        audit_log_path: str | Path | None = None,
        persist_capabilities: bool = False,
        local_time_hhmm: str | None = None,
    ) -> None:
        self.emb_dir = Path(embodiment_dir).resolve()
        self.caps = CapabilityRegistry.load(self.emb_dir)
        self.persist_capabilities = bool(persist_capabilities)
        self.bus = RuntimeEventBus(FlightRecorder(ring_size=500))

        self.hal = create_hal(
            self.emb_dir,
            hal_backend=self.caps.hal_backend,
            hardware_enabled=self.caps.is_enabled("l0_robstride_can_hw"),
        )
        if hasattr(self.hal, "reset_stand"):
            self.hal.reset_stand()

        self.fusion = SensorFusionEngine(self.caps)
        self.bt = PriorityBehaviorTree(self.caps, event_bus=self.bus)
        self.router = SkillRouter(self.caps)
        self.conn = ConnectivityManager(self.caps)
        self.conn.evaluate(LinkProbe())

        repo_root = self.emb_dir.parents[1]
        mem_path = Path(memory_db) if memory_db else (repo_root / "data" / "memory" / self.emb_dir.name / "memory.sqlite")
        mem_path.parent.mkdir(parents=True, exist_ok=True)
        self.memory = PersistentMemoryStore(mem_path)
        self.tools = WebToolRegistry(self.caps)
        self.brain = VLMBrainRouter(self.caps, memory=self.memory, tools=self.tools)

        self.pixel_display = PixelDisplayController(default_rear_stealth=False)
        self.qr = QRProvisioningManager(repo_root / "logs" / "wifi_profiles.json", pixel_display=self.pixel_display)
        _, self._qr_bmp = self.qr.start_setup_ap()

        sec_cfg = load_os_config().get("security", {})
        audit_p = audit_log_path if audit_log_path is not None else (repo_root / str(sec_cfg.get("audit_log_rel", "logs/security_audit/companion_auth.jsonl")))
        self.auth = OwnerAuthManager(owner_pin=owner_pin, audit_log_path=audit_p)

        self.current_room = "living_room"
        self._override_local_time_hhmm: str | None = local_time_hhmm
        self.last_bt_mode = "STAND_IDLE"
        self.last_message = "Hitmonlee V2 online and ready."
        self.last_radar_16: tuple[float, ...] = (4.0,) * 16
        self._cam_renderer: MuJoCoCameraRenderer | None = None
        self._hal_lock = threading.Lock()
        self._brain_lock = threading.Lock()

    @property
    def local_time_hhmm(self) -> str:
        if self._override_local_time_hhmm is not None:
            return self._override_local_time_hhmm
        return datetime.datetime.now().strftime("%H:%M")

    @local_time_hhmm.setter
    def local_time_hhmm(self, val: str | None) -> None:
        self._override_local_time_hhmm = val

    def _live_clearance_locked(self) -> tuple[MultiWaveClearance, tuple[float, ...]]:
        if hasattr(self.hal, "model") and hasattr(self.hal, "data"):
            sw = raycast_multiwave_clearance(self.hal.model, self.hal.data)
            self.last_radar_16 = sw.sector_ranges_16
            return sw.clearance, sw.sector_ranges_16
        return MultiWaveClearance(), self.last_radar_16

    def snapshot_status(self, *, caller_role: str = "guest") -> dict[str, Any]:
        with self._hal_lock:
            obs = self.hal.read_observation()
            clr, radar_16 = self._live_clearance_locked()
            st = self.fusion.fuse(
                obs,
                clr,
                now_s=obs.timestamp_s,
                local_time_hhmm=self.local_time_hhmm,
                current_room=self.current_room,
            )
            c_stat = self.conn.evaluate(LinkProbe())
            profs = self.qr.list_profiles()
            snap_core = {
                "robot_id": self.caps.robot_id,
                "hal_backend": self.caps.hal_backend,
                "config_revision": self.caps.config_revision,
                "battery_soc_pct": round(st.battery_soc_pct, 1),
                "pack_voltage_v": round(st.pack_voltage_v, 2),
                "peak_motor_temp_c": round(st.peak_motor_temp_c, 1),
                "estop_active": st.estop_active,
                "privacy_mode": st.privacy_mode,
                "quiet_hours_active": st.quiet_hours_active,
                "current_room": st.current_room,
                "connectivity_tier": c_stat.active_tier.value,
                "internet_available": c_stat.internet_available,
                "last_bt_mode": self.last_bt_mode,
                "last_message": self.last_message,
                "radar_sectors_16": list(radar_16),
                "wifi_profile_count": len(profs),
                "wifi_profiles": profs if caller_role == "owner" else [],
                "display_state": {
                    "eye_mode": self.pixel_display.current_state().eye_mode.value,
                    "rear_mode": self.pixel_display.current_state().rear_mode.value,
                    "rear_label": self.pixel_display.current_state().rear_label,
                    "estop_override": self.pixel_display.current_state().estop_override,
                },
                "capabilities": [
                    {"name": c.name, "enabled": c.enabled, "requires": c.requires, "description": c.description}
                    for c in self.caps.list_capabilities()
                ],
            }
        with self._brain_lock:
            snap_core["memory_counts"] = self.memory.summary_counts()
        return snap_core

    def run_action(self, skill: str, *, caller_role: str = "guest", target_room: str | None = None) -> tuple[int, dict[str, Any]]:
        with self._hal_lock:
            obs = self.hal.read_observation()
            clr, _ = self._live_clearance_locked()
            st = self.fusion.fuse(
                obs,
                clr,
                now_s=obs.timestamp_s,
                local_time_hhmm=self.local_time_hhmm,
                current_room=self.current_room,
                target_room=target_room,
            )
            dec = self.bt.tick(
                st,
                user_cmd=PendingCommand(
                    command_id=f"web_{skill}",
                    skill_or_action=skill,
                    caller_role=caller_role,
                    target_room=target_room,
                ),
            )
            self.last_bt_mode = dec.mode
            if "guest_auth_denied" in dec.tags:
                self.last_message = dec.reason_en
                return 403, {"ok": False, "bt_mode": dec.mode, "dispatch": "FORBIDDEN", "detail": dec.reason_en}
            if dec.mode in ("EXECUTE_FULL", "EXECUTE_REDUCED"):
                env_snap = EnvironmentSnapshot(
                    front_clearance_m=clr.fused_front_m,
                    left_clearance_m=clr.lidar_left_m,
                    right_clearance_m=clr.lidar_right_m,
                    rear_clearance_m=clr.fused_rear_m,
                    overhead_clearance_m=clr.overhead_m,
                    crowd_distance_m=clr.thermal_person_dist_m,
                    floor_slope_deg=st.tilt_deg,
                    is_balanced=not st.fell_detected,
                    estop_active=st.estop_active,
                    motor_max_temp_c=st.peak_motor_temp_c,
                    battery_soc_pct=st.battery_soc_pct,
                    sensor_health_ok=len(st.stale_sensors) == 0,
                    timestamp_s=st.timestamp_s,
                )
                disp = self.router.dispatch(dec.selected_skill, env_snapshot=env_snap, battery_soc_pct=st.battery_soc_pct)
                # Step HAL cleanly with safe neutral/override pose so MuJoCo telemetry reflects live execution
                q_tgt = self.hal.neutral_q.copy()
                if disp.target_joint_overrides_rad:
                    jmap = {n: i for i, n in enumerate(self.hal.joint_names)}
                    for jn, val in disp.target_joint_overrides_rad.items():
                        if jn in jmap:
                            q_tgt[jmap[jn]] = float(val)
                self.hal.apply_command(JointCommand(mode=ControlMode.POSITION_PD, target_q_rad=q_tgt))
                self.pixel_display.sync_for_action(dec.selected_skill)
                self.last_message = disp.detail
                return 200, {"ok": disp.status in ("EXECUTED_FULL", "EXECUTED_REDUCED"), "bt_mode": dec.mode, "dispatch": disp.status, "detail": disp.detail}
            self.last_message = dec.reason_en
            return 200, {"ok": False, "bt_mode": dec.mode, "dispatch": "BLOCKED_BY_L2", "detail": dec.reason_en}

    def chat(self, text: str, *, language: str = "bilingual", caller_role: str = "guest") -> dict[str, Any]:
        with self._brain_lock:
            mode = LanguageMode(language) if language in ("en", "zh", "bilingual", "auto") else LanguageMode.BILINGUAL
            resp = self.brain.respond(
                text,
                language=mode,
                is_online=self.conn.last_status.internet_available,
                caller_role=caller_role,
            )
        # Do NOT broadcast private chat/memory replies to unauthenticated `self.last_message` status stream!
        return {
            "reply": resp.reply.text,
            "en": resp.reply.en,
            "zh": resp.reply.zh,
            "pinyin": resp.reply.pinyin,
            "tier_used": resp.tier_used,
            "tool_invoked": resp.tool_invoked,
        }

    def toggle_capability(self, name: str, enabled: bool, *, caller_role: str = "guest") -> tuple[int, dict[str, Any]]:
        if caller_role != "owner":
            return 403, {"ok": False, "error": "Owner authentication required to toggle capabilities."}
        with self._hal_lock:
            try:
                if name == "privacy_mode":
                    self.caps.set_privacy_mode(enabled)
                    self.pixel_display.sync_for_privacy(self.caps.privacy_mode)
                    val = self.caps.privacy_mode
                else:
                    self.caps.set_enabled(name, enabled)
                    val = self.caps.is_enabled(name)
                if self.persist_capabilities:
                    self.caps.save_atomic()
            except KeyError as exc:
                return 400, {"ok": False, "error": str(exc)}
            return 200, {"ok": True, "name": name, "enabled": val}

    def set_estop(self, active: bool, *, caller_role: str = "guest") -> tuple[int, dict[str, Any]]:
        with self._hal_lock:
            if active:
                self.hal.trigger_estop("web_dashboard")
                self.pixel_display.set_estop(True)
                self.last_bt_mode = "ESTOP"
                self.last_message = "REMOTE E-STOP TRIGGERED"
                return 200, {"ok": True, "estop_active": True}
            if caller_role != "owner":
                return 403, {"ok": False, "error": "Owner auth required to clear E-Stop."}
            self.hal.clear_estop()
            self.pixel_display.set_estop(False)
            self.last_bt_mode = "STAND_IDLE"
            self.last_message = "E-Stop cleared by owner."
            return 200, {"ok": True, "estop_active": False}

    def save_wifi(self, ssid: str, password: str, *, caller_role: str = "guest") -> tuple[int, dict[str, Any]]:
        if caller_role != "owner":
            return 403, {"ok": False, "error": "Owner auth required for Wi-Fi provisioning."}
        with self._hal_lock:
            try:
                profs = self.qr.save_wifi_credentials(ssid, password)
            except ValueError as exc:
                return 400, {"ok": False, "error": str(exc)}
            return 200, {"ok": True, "profiles": profs}

    def list_memories(self, *, caller_role: str = "guest") -> tuple[int, dict[str, Any]]:
        if caller_role != "owner":
            return 403, {"ok": False, "error": "Owner authentication required to inspect private memory."}
        with self._brain_lock:
            recs = self.memory.recall_episodic("", top_k=20)
            return 200, {
                "ok": True,
                "counts": self.memory.summary_counts(),
                "recent_episodic": [{"id": r.memory_id, "category": r.category, "content": r.content} for r in recs],
            }

    def forget_memory(self, keyword: str, *, caller_role: str = "guest") -> tuple[int, dict[str, Any]]:
        if caller_role != "owner":
            return 403, {"ok": False, "error": "Owner authentication required to purge memory."}
        kw = keyword.strip()
        if not kw:
            return 400, {"ok": False, "error": "Keyword must be non-empty."}
        with self._brain_lock:
            deleted = self.memory.forget_episodic(kw)
            return 200, {"ok": True, "deleted": deleted, "counts": self.memory.summary_counts()}

    def render_camera_jpeg(self, camera_name: str, *, caller_role: str = "guest", client_ip: str = "127.0.0.1") -> tuple[int, str, bytes]:
        if caller_role != "owner":
            self.auth.audit(client_ip=client_ip, role=caller_role, endpoint=f"/api/camera/{camera_name}.jpg", decision="DENIED_403_GUEST")
            return 403, "application/json; charset=utf-8", b'{"error":"owner_auth_required_for_camera"}'
        allowed = {"cam_eye_left", "cam_eye_right", "cam_wrist_inspect_right", "cam_rear_wide"}
        if camera_name not in allowed:
            return 404, "application/json; charset=utf-8", b'{"error":"unknown_camera"}'
        with self._hal_lock:
            if self.caps.privacy_mode:
                self.auth.audit(client_ip=client_ip, role=caller_role, endpoint=f"/api/camera/{camera_name}.jpg", decision="DENIED_403_PRIVACY")
                return 403, "application/json; charset=utf-8", b'{"error":"privacy_mode_active"}'
            if self.current_room in self.caps.private_geofence_rooms():
                self.auth.audit(client_ip=client_ip, role=caller_role, endpoint=f"/api/camera/{camera_name}.jpg", decision="DENIED_403_GEOFENCE")
                return 403, "application/json; charset=utf-8", b'{"error":"private_room_geofence_active"}'
            if not hasattr(self.hal, "model"):
                return 503, "application/json; charset=utf-8", b'{"error":"camera_unavailable_on_hal"}'
            if self._cam_renderer is None:
                self._cam_renderer = MuJoCoCameraRenderer(self.hal.model, width=320, height=240)
            rgb = self._cam_renderer.render_camera(self.hal.data, camera_name)
        buf = io.BytesIO()
        Image.fromarray(rgb).save(buf, format="JPEG", quality=82)
        self.auth.audit(client_ip=client_ip, role=caller_role, endpoint=f"/api/camera/{camera_name}.jpg", decision="GRANTED_200")
        return 200, "image/jpeg", buf.getvalue()

    def qr_png_bytes(self) -> bytes:
        buf = io.BytesIO()
        Image.fromarray(self._qr_bmp).save(buf, format="PNG")
        return buf.getvalue()

    def display_eyes_png_bytes(self) -> bytes:
        st = self.pixel_display.current_state()
        left, right = render_eye_pair(st.eye_mode, color=st.eye_rgb, width_per_eye=160, height=96, eyelid_open=st.eyelid_open, gaze_xy=st.gaze_xy)
        gap = np.zeros((96, 20, 3), dtype=np.uint8)
        buf = io.BytesIO()
        Image.fromarray(np.hstack([left, gap, right])).save(buf, format="PNG")
        return buf.getvalue()

    def display_rear_png_bytes(self) -> bytes:
        st = self.pixel_display.current_state()
        if st.rear_mode.value == "QR_PROVISIONING":
            return self.qr_png_bytes()
        bmp = render_rear_matrix_bitmap(st.rear_mode, label=st.rear_label, color=st.rear_rgb, width=128, height=128)
        buf = io.BytesIO()
        Image.fromarray(bmp).save(buf, format="PNG")
        return buf.getvalue()

    def close(self) -> None:
        if self._cam_renderer is not None:
            self._cam_renderer.close()
            self._cam_renderer = None
        self.memory.close()
        self.hal.close()


def _build_dashboard_html() -> str:
    """Build the Anduril Lattice / SpaceX Dragon inspired Obsidian Spec Companion Cockpit HTML."""
    repo_root = Path(__file__).resolve().parents[3]
    assets = ensure_brand_assets(repo_root, "106_hitmonlee")
    fav_uri = str(assets.get("favicon_uri", ""))
    mark_uri = str(assets.get("mark_uri", ""))
    fav_tag = f'<link rel="icon" type="image/png" href="{fav_uri}"/>' if fav_uri else ""
    mark_img = f'<img class="brand-mark" src="{mark_uri}" alt="Hitmonlee #106"/>' if mark_uri else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Hitmonlee V2 (#106) — Companion OS Cockpit</title>
{fav_tag}
<style>
{OBSIDIAN_CORE_CSS}
body {{ padding-top: var(--nav-h); }}
.cockpit-wrap {{ max-width: 1420px; margin: 0 auto; padding: 14px 18px 32px; }}

/* Sub-header Telemetry Ribbon */
.status-ribbon {{
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  padding: 8px 12px; background: var(--surface); border: 1px solid var(--rule); margin-bottom: 12px;
  font-family: var(--mono); font-size: 11px; color: var(--ink-2);
}}
.auth-bar {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
.auth-bar input {{ width: 130px; padding: 5px 8px; font-size: 11px; }}

/* 6-Column Flush Telemetry Strip */
.kpis {{
  display: grid; grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 1px; background: var(--rule); border: 1px solid var(--rule); margin-bottom: 14px;
}}
@media (max-width: 1020px) {{ .kpis {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
@media (max-width: 600px) {{ .kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.kpi {{ background: var(--surface); padding: 11px 14px; }}
.kpi span {{
  display: block; font-family: var(--mono); font-size: 9.5px; letter-spacing: 0.11em;
  text-transform: uppercase; color: var(--ink-3);
}}
.kpi b {{
  display: block; margin-top: 4px; font-family: var(--mono); font-size: 16px; font-weight: 600;
  color: var(--ink); font-variant-numeric: tabular-nums;
}}
.kpi b.ok {{ color: var(--sig-ok); }}
.kpi b.err {{ color: var(--sig-err); }}
.kpi b.bronze {{ color: var(--bronze-hi); }}

/* Architectural Swiss Hairline Panel Matrix */
.matrix {{
  display: grid; grid-template-columns: repeat(12, minmax(0, 1fr));
  gap: 1px; background: var(--rule); border: 1px solid var(--rule);
}}
.pane {{ background: var(--surface); padding: 16px; display: flex; flex-direction: column; }}
.span-4 {{ grid-column: span 4; }}
.span-6 {{ grid-column: span 6; }}
.span-12 {{ grid-column: span 12; }}
@media (max-width: 1120px) {{ .span-4 {{ grid-column: span 6; }} }}
@media (max-width: 780px) {{ .span-4, .span-6 {{ grid-column: span 12; }} }}

.pane-head {{
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding-bottom: 10px; margin-bottom: 12px; border-bottom: 1px solid var(--rule);
}}
.pane-title {{
  font-family: var(--mono); font-size: 11px; font-weight: 600; letter-spacing: 0.10em;
  text-transform: uppercase; color: var(--ink); margin: 0; padding-top: 0; border-top: none;
  display: inline-flex; align-items: center;
}}
.pane-idx {{ color: var(--bronze); margin-right: 6px; }}
.pane-meta {{ font-family: var(--mono); font-size: 10px; color: var(--ink-3); text-transform: uppercase; letter-spacing: 0.06em; }}

/* Radar Stage */
.radar-stage {{
  display: flex; align-items: center; justify-content: center; flex: 1;
  background: var(--bg); border: 1px solid var(--rule); padding: 12px;
}}
#radar {{ display: block; width: 236px; height: 236px; }}

/* Camera Viewport */
.cam-stage {{
  position: relative; background: #040405; border: 1px solid var(--rule);
  min-height: 204px; display: flex; align-items: center; justify-content: center; overflow: hidden;
}}
#camImg {{ width: 100%; max-height: 215px; object-fit: contain; display: none; }}
.cam-placeholder {{
  display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 24px;
  text-align: center; font-family: var(--mono); font-size: 10.5px; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--ink-3);
}}
.cam-placeholder strong {{ color: var(--ink-2); font-weight: 600; }}
.cam-status {{
  margin-top: 8px; font-family: var(--mono); font-size: 10.5px; color: var(--ink-2);
  padding: 5px 8px; background: var(--bg); border: 1px solid var(--rule);
}}

/* Action Keycap Grid (Teenage Engineering style) */
#actButtons {{
  display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px;
}}
#actButtons button {{
  background: var(--surface-2); color: var(--ink); border: 1px solid var(--rule-strong);
  border-radius: var(--radius); padding: 9px 10px; cursor: pointer; text-align: left;
  font-family: var(--mono); font-size: 11px; font-weight: 500; letter-spacing: 0.04em;
  transition: border-color 0.12s, background 0.12s;
}}
#actButtons button:hover {{ border-color: var(--bronze); background: var(--surface-3); color: var(--bronze-hi); }}
#actout {{
  margin-top: auto; padding: 8px 10px; background: var(--bg); border: 1px solid var(--rule);
  font-family: var(--mono); font-size: 11px; color: var(--ink-2); min-height: 36px;
}}

/* Chat Console */
#chatlog {{
  height: 170px; overflow-y: auto; background: var(--bg); border: 1px solid var(--rule);
  padding: 10px 12px; font-size: 12.5px; margin-bottom: 10px; line-height: 1.5;
}}
.row-inline {{ display: flex; gap: 6px; align-items: center; margin-bottom: 8px; }}
.row-inline input {{ flex: 1; min-width: 0; }}

/* QR & Wi-Fi */
.qr-split {{ display: flex; gap: 16px; align-items: flex-start; flex-wrap: wrap; }}
.qr-frame {{
  background: var(--bg); padding: 6px; border: 1px solid var(--rule-strong); flex-shrink: 0;
}}
.qr-frame img {{ display: block; width: 124px; height: 124px; image-rendering: pixelated; }}

/* Capability Switchboard (3-column flush grid!) */
#caps {{
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1px; background: var(--rule); border: 1px solid var(--rule);
}}
@media (max-width: 1080px) {{ #caps {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 680px) {{ #caps {{ grid-template-columns: 1fr; }} }}
.cap-row {{
  display: flex; justify-content: space-between; align-items: center; gap: 8px;
  padding: 8px 10px; background: var(--bg); font-family: var(--mono); font-size: 11px;
}}
.cap-name {{ color: var(--ink); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.cap-ctl {{ display: inline-flex; align-items: center; gap: 8px; flex-shrink: 0; }}
.cap-btn {{
  padding: 2px 7px; font-family: var(--mono); font-size: 9.5px; letter-spacing: 0.06em;
  text-transform: uppercase; background: var(--surface-2); border: 1px solid var(--rule-strong);
  color: var(--ink-2); border-radius: var(--radius); cursor: pointer;
}}
.cap-btn:hover {{ border-color: var(--bronze); color: var(--ink); }}
</style>
</head>
<body>
<header class="topbar">
  <div style="display:flex;align-items:center;gap:10px;min-width:0;">
    <a class="brand" href="/">
      {mark_img}
      <span class="brand-title">HITMONLEE #106</span>
      <span class="brand-sep"></span>
      <span class="brand-ref">COMPANION OS COCKPIT · 10 HZ SSE</span>
    </a>
  </div>
  <div class="auth-bar">
    <input id="pin" type="password" placeholder="OWNER PIN"/>
    <button class="btn btn-primary btn-sm" id="btnLogin">Login</button>
    <button class="btn btn-sm" id="btnLogout">Logout</button>
    <span class="brand-sep"></span>
    <button class="btn btn-sm" id="btnPrivacy">Privacy Mute</button>
    <span class="brand-sep"></span>
    <button class="btn btn-danger btn-sm" id="btnEstopOn">E-STOP CUT</button>
    <button class="btn btn-sm" id="btnEstopOff">Clear E-Stop</button>
  </div>
</header>

<div class="cockpit-wrap">
  <div class="status-ribbon">
    <span class="sig sig-ok" id="subtitle">CONNECTING 10 HZ SSE TELEMETRY STREAM...</span>
    <span class="mono dim">AUTH: PBKDF2-SHA256 + HMAC · LOCALHOST / LAN QR</span>
  </div>

  <div class="kpis" id="kpis"></div>

  <div class="matrix">
    <section class="pane span-4">
      <div class="pane-head">
        <h2 class="pane-title"><span class="pane-idx">01</span>360° LiDAR + 60 GHz Radar</h2>
        <span class="pane-meta">16 SECTORS · 4.5 M MAX</span>
      </div>
      <div class="radar-stage">
        <svg id="radar" viewBox="0 0 240 240" width="236" height="236"></svg>
      </div>
    </section>

    <section class="pane span-4">
      <div class="pane-head">
        <h2 class="pane-title"><span class="pane-idx">02</span>Onboard Cameras</h2>
        <span class="pane-meta">OWNER · PRIVACY-GATED</span>
      </div>
      <div class="row-inline">
        <select id="camSel" style="flex:1;">
          <option value="cam_eye_left">cam_eye_left · Left Eye RGB</option>
          <option value="cam_wrist_inspect_right">cam_wrist_inspect_right · Wrist</option>
          <option value="cam_rear_wide">cam_rear_wide · Rear Wide</option>
        </select>
        <button class="btn btn-sm btn-primary" id="btnCamSnap">Capture</button>
      </div>
      <div class="cam-stage">
        <div id="camPlaceholder" class="cam-placeholder">
          <span class="sig sig-arm">FEED LOCKED</span>
          <strong>OWNER AUTHENTICATION REQUIRED</strong>
          <span>Select sensor &amp; click Capture after PIN login</span>
        </div>
        <img id="camImg" alt="Live camera feed"/>
      </div>
      <div id="camStatus" class="cam-status">LOCKED · Authenticate with Owner PIN to inspect camera feeds.</div>
    </section>

    <section class="pane span-4">
      <div class="pane-head">
        <h2 class="pane-title"><span class="pane-idx">03</span>L2 Action &amp; Utility Pad</h2>
        <span class="pane-meta">500 HZ BLENDER · SAFETY-GATED</span>
      </div>
      <div id="actButtons"></div>
      <div id="actout">READY · Select an L2 skill or trigger via bilingual voice.</div>
    </section>

    <section class="pane span-6">
      <div class="pane-head">
        <h2 class="pane-title"><span class="pane-idx">04</span>Bilingual Companion Brain (L4)</h2>
        <span class="pane-meta">EN / 中文 / SINGLISH · SQLITE MEMORY</span>
      </div>
      <div id="chatlog"></div>
      <div class="row-inline">
        <input id="chatin" type="text" placeholder="Command or converse in English, Mandarin, or Singlish..."/>
        <button class="btn btn-primary btn-sm" id="btnChat">Send</button>
      </div>
      <div class="row-inline" style="margin-bottom:0;">
        <input id="forgetKw" type="text" placeholder="Purge memory keyword (Owner auth)..."/>
        <button class="btn btn-sm" id="btnForget">Forget</button>
      </div>
    </section>

    <section class="pane span-6">
      <div class="pane-head">
        <h2 class="pane-title"><span class="pane-idx">05</span>Rear 128×128 OLED QR &amp; Headless Wi-Fi</h2>
        <span class="pane-meta">SSD1306 · ZERO-SCREEN PROVISIONING</span>
      </div>
      <div class="qr-split">
        <div class="qr-frame">
          <img src="/api/qr.png" width="124" height="124" alt="Onboarding QR"/>
        </div>
        <div style="flex:1;min-width:200px;display:flex;flex-direction:column;gap:8px;">
          <input id="ssid" type="text" placeholder="Wi-Fi SSID (Home / Mobile Hotspot)"/>
          <input id="pw" type="password" placeholder="WPA2 / WPA3 Password"/>
          <div>
            <button class="btn btn-primary btn-sm" id="btnWifi">Save Wi-Fi Profile</button>
          </div>
          <div id="wifiout" class="mono dim" style="font-size:11px;">Scan rear hatch OLED QR (Z=338 mm) from phone when robot is unconfigured.</div>
        </div>
      </div>
    </section>

    <section class="pane span-12">
      <div class="pane-head">
        <h2 class="pane-title"><span class="pane-idx">06</span>Capability Switchboard (spec/capabilities.json)</h2>
        <span class="pane-meta">FAIL-CLOSED HARDWARE / GPU GATES · ATOMIC PERSIST</span>
      </div>
      <div id="caps"></div>
    </section>
  </div>
</div>

<script>
(() => {{
  let sessionTok = "";
  let privMode = false;
  function authHeaders(){{ return sessionTok ? {{'Content-Type':'application/json','Authorization':'Bearer '+sessionTok}} : {{'Content-Type':'application/json'}}; }}
  function mkEl(tag, text, cls){{ const e=document.createElement(tag); if(text!==undefined) e.textContent=text; if(cls) e.className=cls; return e; }}

  const actions=[
    ['guard','GUARD · 防御'],['hayyaa','HAYYAA · 飞腿'],
    ['wave','WAVE · 挥手'],['uwu','UWU · 卖萌'],
    ['dab','DAB · 嘻哈'],['walk_omni','WALK · ONNX'],
    ['stairs','STAIRS · GPU'],['battery_swap_park','SWAP PARK · 换电']
  ];
  const abox=document.getElementById('actButtons');
  actions.forEach(([id,lbl])=>{{ const b=mkEl('button',lbl); b.addEventListener('click',()=>act(id)); abox.appendChild(b); }});

  function drawRadar(sectors){{
    const svg=document.getElementById('radar');
    const ns='http://www.w3.org/2000/svg';
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    const cx=120, cy=120, maxR=96;
    // Concentric range rings + crosshairs
    [32,64,96].forEach(r=>{{
      const c=document.createElementNS(ns,'circle');
      c.setAttribute('cx',String(cx)); c.setAttribute('cy',String(cy)); c.setAttribute('r',String(r));
      c.setAttribute('fill','none'); c.setAttribute('stroke','#1E1E22'); c.setAttribute('stroke-width','1');
      svg.appendChild(c);
    }});
    [[cx-maxR,cy,cx+maxR,cy],[cx,cy-maxR,cx,cy+maxR]].forEach(([x1,y1,x2,y2])=>{{
      const l=document.createElementNS(ns,'line');
      l.setAttribute('x1',String(x1)); l.setAttribute('y1',String(y1)); l.setAttribute('x2',String(x2)); l.setAttribute('y2',String(y2));
      l.setAttribute('stroke','#19191E'); l.setAttribute('stroke-dasharray','2,3');
      svg.appendChild(l);
    }});
    // Cardinal azimuth labels
    [['0°',cx,15,'middle'],['90°',232,cy+3,'end'],['180°',cx,234,'middle'],['270°',8,cy+3,'start']].forEach(([txt,x,y,anc])=>{{
      const t=document.createElementNS(ns,'text');
      t.setAttribute('x',String(x)); t.setAttribute('y',String(y)); t.setAttribute('text-anchor',anc);
      t.setAttribute('fill','#5E5E6B'); t.setAttribute('font-size','9'); t.setAttribute('font-family','monospace');
      t.textContent=txt; svg.appendChild(t);
    }});
    // 16-sector clearance polygon
    const pts=(sectors||[]).map((d,i)=>{{
      const a=(i*22.5-90)*Math.PI/180;
      const r=Math.min(maxR,(Number(d)/4.5)*maxR);
      return (cx+r*Math.cos(a)).toFixed(1)+','+(cy+r*Math.sin(a)).toFixed(1);
    }});
    if(pts.length){{
      const poly=document.createElementNS(ns,'polygon');
      poly.setAttribute('points',pts.join(' '));
      poly.setAttribute('fill','rgba(47,209,128,0.16)');
      poly.setAttribute('stroke','#2FD180');
      poly.setAttribute('stroke-width','1.6');
      svg.appendChild(poly);
    }}
    // Robot origin marker (satin bronze)
    const dot=document.createElementNS(ns,'circle');
    dot.setAttribute('cx',String(cx)); dot.setAttribute('cy',String(cy)); dot.setAttribute('r','4.5');
    dot.setAttribute('fill','#C89362'); svg.appendChild(dot);
  }}

  function renderStatus(d){{
    privMode = Boolean(d.privacy_mode);
    const sub=document.getElementById('subtitle');
    sub.className = 'sig ' + (d.estop_active ? 'sig-err' : (privMode ? 'sig-arm' : 'sig-ok'));
    sub.textContent = `ROLE:${{sessionTok?'OWNER':'GUEST'}} · HAL:${{d.hal_backend}} · LINK:${{d.connectivity_tier}} · PRIVACY:${{privMode?'MUTED':'OPEN'}} · ${{d.last_message}}`;

    const kbox=document.getElementById('kpis'); kbox.textContent='';
    [
      ['Battery Pack', d.battery_soc_pct + '% · ' + d.pack_voltage_v + 'V', 'ok'],
      ['Motor Peak', d.peak_motor_temp_c + ' °C', Number(d.peak_motor_temp_c) > 65 ? 'err' : ''],
      ['L2 Mode', String(d.last_bt_mode || 'IDLE'), 'bronze'],
      ['Connectivity', String(d.connectivity_tier || 'OFFLINE'), ''],
      ['Memory Store', `${{d.memory_counts.spatial_objects}} OBJ · ${{d.memory_counts.episodic_memories}} EP`, ''],
      ['E-Stop Bus', d.estop_active ? 'CUT / ACTIVE' : 'CLEAR', d.estop_active ? 'err' : 'ok'],
    ].forEach(([k,v,cls])=>{{
      const div=mkEl('div','','kpi');
      div.appendChild(mkEl('span',String(k)));
      div.appendChild(mkEl('b',String(v),cls));
      kbox.appendChild(div);
    }});

    drawRadar(d.radar_sectors_16);

    const cbox=document.getElementById('caps'); cbox.textContent='';
    (d.capabilities||[]).forEach(c=>{{
      const row=mkEl('div','','cap-row');
      row.appendChild(mkEl('span',c.name,'cap-name'));
      const right=mkEl('span','','cap-ctl');
      right.appendChild(mkEl('span',c.enabled?'ACTIVE':'ARMED','sig '+(c.enabled?'sig-ok':'sig-arm')));
      const btn=mkEl('button',c.enabled?'Off':'On','cap-btn');
      btn.addEventListener('click',()=>toggleCap(c.name, !c.enabled));
      right.appendChild(btn); row.appendChild(right); cbox.appendChild(row);
    }});
  }}

  async function login(){{ const r=await fetch('/api/auth/login',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{pin:document.getElementById('pin').value}})}}); const d=await r.json(); if(d.ok){{ sessionTok=d.token; document.getElementById('pin').value=''; document.getElementById('actout').textContent='OWNER AUTHENTICATED · Session active.'; }} else {{ document.getElementById('actout').textContent=d.error; }} }}
  async function logout(){{ await fetch('/api/auth/logout',{{method:'POST',headers:authHeaders()}}); sessionTok=''; const img=document.getElementById('camImg'); const ph=document.getElementById('camPlaceholder'); if(img){{img.style.display='none'; img.removeAttribute('src');}} if(ph) ph.style.display='flex'; document.getElementById('actout').textContent='LOGGED OUT · Reverted to Guest mode.'; }}
  async function act(skill){{ const r=await fetch('/api/action',{{method:'POST',headers:authHeaders(),body:JSON.stringify({{skill}})}}); const d=await r.json(); document.getElementById('actout').textContent=`[${{r.status}} ${{d.bt_mode}}] ${{d.detail}}`; }}
  async function sendChat(){{ const el=document.getElementById('chatin'); const txt=el.value.trim(); if(!txt)return; el.value=''; const r=await fetch('/api/chat',{{method:'POST',headers:authHeaders(),body:JSON.stringify({{text:txt}})}}); const d=await r.json(); const log=document.getElementById('chatlog'); const u=mkEl('div'); u.appendChild(mkEl('b','YOU › ')); u.appendChild(document.createTextNode(txt)); const b=mkEl('div'); b.style.color='#DFB082'; b.style.marginBottom='8px'; b.appendChild(mkEl('b','HITMONLEE › ')); b.appendChild(document.createTextNode(String(d.reply||''))); log.appendChild(u); log.appendChild(b); log.scrollTop=log.scrollHeight; }}
  async function forgetMem(){{ const kw=document.getElementById('forgetKw').value.trim(); if(!kw)return; const r=await fetch('/api/memory',{{method:'DELETE',headers:authHeaders(),body:JSON.stringify({{keyword:kw}})}}); const d=await r.json(); document.getElementById('actout').textContent=d.ok?`PURGED ${{d.deleted}} matching memories.`:d.error; }}
  async function toggleCap(name,enabled){{ const r=await fetch('/api/capability',{{method:'POST',headers:authHeaders(),body:JSON.stringify({{name,enabled}})}}); const d=await r.json(); if(!d.ok) document.getElementById('actout').textContent=d.error; }}
  async function setEstop(active){{ const r=await fetch('/api/estop',{{method:'POST',headers:authHeaders(),body:JSON.stringify({{active}})}}); const d=await r.json(); if(!d.ok) document.getElementById('actout').textContent=d.error; }}
  async function saveWifi(){{ const r=await fetch('/api/wifi',{{method:'POST',headers:authHeaders(),body:JSON.stringify({{ssid:document.getElementById('ssid').value,password:document.getElementById('pw').value}})}}); const d=await r.json(); document.getElementById('wifiout').textContent=d.ok?`SAVED (${{d.profiles.length}} profiles)`:d.error; }}
  async function snapCam(){{ const cam=document.getElementById('camSel').value; const img=document.getElementById('camImg'); const ph=document.getElementById('camPlaceholder'); const r=await fetch('/api/camera/'+cam+'.jpg',{{headers:authHeaders()}}); if(r.ok){{ const blob=await r.blob(); img.onload=()=>{{ img.style.display='block'; if(ph) ph.style.display='none'; }}; img.onerror=()=>{{ img.style.display='none'; if(ph) ph.style.display='flex'; }}; img.src=URL.createObjectURL(blob); document.getElementById('camStatus').textContent='LIVE FRAME CAPTURED · '+cam; }} else {{ img.style.display='none'; if(ph) ph.style.display='flex'; document.getElementById('camStatus').textContent='BLOCKED ('+r.status+') · Owner login required or privacy active.'; }} }}

  document.getElementById('btnLogin').addEventListener('click',login);
  document.getElementById('btnLogout').addEventListener('click',logout);
  document.getElementById('btnEstopOn').addEventListener('click',()=>setEstop(true));
  document.getElementById('btnEstopOff').addEventListener('click',()=>setEstop(false));
  document.getElementById('btnPrivacy').addEventListener('click',()=>toggleCap('privacy_mode', !privMode));
  document.getElementById('btnChat').addEventListener('click',sendChat);
  document.getElementById('chatin').addEventListener('keydown',e=>{{ if(e.key==='Enter') sendChat(); }});
  document.getElementById('btnForget').addEventListener('click',forgetMem);
  document.getElementById('btnWifi').addEventListener('click',saveWifi);
  document.getElementById('btnCamSnap').addEventListener('click',snapCam);
  if (typeof EventSource !== 'undefined' && location.protocol !== 'file:') {{
    const es = new EventSource('/api/stream');
    es.onmessage = e => renderStatus(JSON.parse(e.data));
  }}
  window.__pokebotRenderStatus = renderStatus;
}})();
</script>
</body>
</html>"""


_DASHBOARD_HTML = _build_dashboard_html()


class CompanionWebServer:
    """Authenticated Threaded HTTP + 10 Hz SSE Companion Cockpit server with CSRF & DoS guards."""

    def __init__(self, state: CompanionAppState, *, host: str = "127.0.0.1", port: int = 8765) -> None:
        self.state = state
        self.host = host
        self.port = int(port)
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._shutdown_evt = threading.Event()
        self._sse_sem = threading.Semaphore(_MAX_SSE_CLIENTS)

    def format_sse_frame(self) -> bytes:
        snap = self.state.snapshot_status()
        return f"data: {json.dumps(snap, ensure_ascii=False)}\n\n".encode("utf-8")

    def _csrf_cookie_ok(self, headers: dict[str, str] | None) -> bool:
        """Reject cross-site cookie-authenticated mutations (CSRF protection)."""
        if not headers:
            return True
        low_h = {k.lower(): v for k, v in headers.items()}
        origin = low_h.get("origin", "").strip()
        if not origin:
            return True
        parsed = urlsplit(origin)
        host_hdr = low_h.get("host", f"{self.host}:{self.port}").split(":")[0]
        return parsed.hostname in ("127.0.0.1", "localhost", host_hdr)

    def dispatch_http(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        *,
        headers: dict[str, str] | None = None,
        client_ip: str = "127.0.0.1",
    ) -> tuple[int, str, bytes]:
        m = method.upper()
        clean_path = urlsplit(path).path
        payload = body if isinstance(body, dict) else {}
        tok, tok_src = self.state.auth.extract_token(headers)
        role = self.state.auth.resolve_role(headers)

        if m == "GET":
            if clean_path in ("/", "/index.html"):
                return 200, "text/html; charset=utf-8", _DASHBOARD_HTML.encode("utf-8")
            if clean_path == "/api/status":
                return 200, "application/json; charset=utf-8", json.dumps(self.state.snapshot_status(caller_role=role), ensure_ascii=False).encode("utf-8")
            if clean_path == "/api/stream":
                return 200, "text/event-stream; charset=utf-8", self.format_sse_frame()
            if clean_path == "/api/qr.png":
                return 200, "image/png", self.state.qr_png_bytes()
            if clean_path == "/api/display_eyes.png":
                return 200, "image/png", self.state.display_eyes_png_bytes()
            if clean_path == "/api/display_rear.png":
                return 200, "image/png", self.state.display_rear_png_bytes()
            if clean_path == "/api/memory":
                code, obj = self.state.list_memories(caller_role=role)
                return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8")
            if clean_path.startswith("/api/camera/") and clean_path.endswith(".jpg"):
                cam_name = clean_path[len("/api/camera/") : -4]
                return self.state.render_camera_jpeg(cam_name, caller_role=role, client_ip=client_ip)
            return 404, "application/json; charset=utf-8", b'{"error":"not_found"}'

        # Cookie CSRF protection on ALL state-changing methods!
        if m in ("POST", "DELETE") and tok_src == "cookie" and not self._csrf_cookie_ok(headers):
            self.state.auth.audit(client_ip=client_ip, role=role, endpoint=clean_path, decision="CSRF_DENIED_403")
            return 403, "application/json; charset=utf-8", b'{"ok":false,"error":"Cross-site cookie request rejected (CSRF)."}'

        if m == "DELETE" and clean_path == "/api/memory":
            code, obj = self.state.forget_memory(str(payload.get("keyword", "")), caller_role=role)
            self.state.auth.audit(client_ip=client_ip, role=role, endpoint=clean_path, decision=f"HTTP_{code}")
            return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8")

        if m == "POST":
            if clean_path == "/api/auth/login":
                code, obj = self.state.auth.login(str(payload.get("pin", "")), client_ip=client_ip)
                return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8")
            if clean_path == "/api/auth/logout":
                # Revoke ALL valid Bearer and Cookie tokens present on this request!
                for t_val, _ in self.state.auth.extract_all_tokens(headers):
                    self.state.auth.logout(t_val, client_ip=client_ip)
                return 200, "application/json; charset=utf-8", b'{"ok":true}'

            # Case-insensitive owner role spoofing rejection!
            raw_role = str(payload.get("caller_role", "")).strip().lower()
            if raw_role == "owner" and role != "owner":
                self.state.auth.audit(client_ip=client_ip, role="guest", endpoint=clean_path, decision="SPOOF_DENIED_403")
                return 403, "application/json; charset=utf-8", b'{"ok":false,"error":"Unauthenticated owner role spoofing rejected."}'

            if clean_path == "/api/action":
                raw_tr = payload.get("target_room")
                if raw_tr is not None and not isinstance(raw_tr, str):
                    return 400, "application/json; charset=utf-8", b'{"ok":false,"error":"target_room must be a string or null."}'
                code, obj = self.state.run_action(
                    str(payload.get("skill", "")),
                    caller_role=role,
                    target_room=raw_tr,
                )
            elif clean_path == "/api/chat":
                code, obj = 200, self.state.chat(
                    str(payload.get("text", "")),
                    language=str(payload.get("language", "bilingual")),
                    caller_role=role,
                )
            elif clean_path == "/api/capability":
                code, obj = self.state.toggle_capability(str(payload.get("name", "")), bool(payload.get("enabled", False)), caller_role=role)
            elif clean_path == "/api/estop":
                code, obj = self.state.set_estop(bool(payload.get("active", True)), caller_role=role)
            elif clean_path == "/api/wifi":
                code, obj = self.state.save_wifi(str(payload.get("ssid", "")), str(payload.get("password", "")), caller_role=role)
            else:
                return 404, "application/json; charset=utf-8", b'{"error":"not_found"}'

            self.state.auth.audit(client_ip=client_ip, role=role, endpoint=clean_path, decision=f"HTTP_{code}")
            return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8")

        return 405, "application/json; charset=utf-8", b'{"error":"method_not_allowed"}'

    def start(self, *, background: bool = True) -> tuple[str, int]:
        server_ref = self
        self._shutdown_evt.clear()

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return None

            def _send(self, code: int, ctype: str, raw: bytes) -> None:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(raw)

            def _read_json_body(self) -> tuple[dict[str, Any] | None, str | None]:
                try:
                    n = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    return None, "invalid_content_length"
                if n < 0 or n > _MAX_BODY_BYTES:
                    return None, "payload_too_large"
                if n == 0:
                    return {}, None
                try:
                    obj = json.loads(self.rfile.read(n).decode("utf-8"))
                except Exception:
                    return None, "invalid_json"
                if not isinstance(obj, dict):
                    return None, "json_object_required"
                return obj, None

            def do_GET(self) -> None:
                clean_p = urlsplit(self.path).path
                if clean_p == "/api/stream":
                    if not server_ref._sse_sem.acquire(blocking=False):
                        self._send(503, "application/json; charset=utf-8", b'{"error":"too_many_sse_clients"}')
                        return
                    try:
                        self.send_response(200)
                        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                        self.send_header("Cache-Control", "no-cache")
                        self.send_header("Connection", "keep-alive")
                        self.end_headers()
                        while not server_ref._shutdown_evt.is_set():
                            self.wfile.write(server_ref.format_sse_frame())
                            self.wfile.flush()
                            server_ref._shutdown_evt.wait(0.10)
                    except Exception:
                        pass
                    finally:
                        server_ref._sse_sem.release()
                    return
                hdrs = {k: v for k, v in self.headers.items()}
                self._send(*server_ref.dispatch_http("GET", self.path, headers=hdrs, client_ip=self.client_address[0]))

            def do_POST(self) -> None:
                body, err = self._read_json_body()
                if err:
                    code = 413 if err == "payload_too_large" else 400
                    self._send(code, "application/json; charset=utf-8", json.dumps({"ok": False, "error": err}).encode("utf-8"))
                    return
                hdrs = {k: v for k, v in self.headers.items()}
                self._send(*server_ref.dispatch_http("POST", self.path, body, headers=hdrs, client_ip=self.client_address[0]))

            def do_DELETE(self) -> None:
                body, err = self._read_json_body()
                if err:
                    self._send(400, "application/json; charset=utf-8", json.dumps({"ok": False, "error": err}).encode("utf-8"))
                    return
                hdrs = {k: v for k, v in self.headers.items()}
                self._send(*server_ref.dispatch_http("DELETE", self.path, body, headers=hdrs, client_ip=self.client_address[0]))

        self._httpd = ThreadingHTTPServer((self.host, self.port), _Handler)
        self._httpd.daemon_threads = True
        actual_host, actual_port = self._httpd.server_address[:2]
        if background:
            self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
            self._thread.start()
        else:
            self._httpd.serve_forever()
        return str(actual_host), int(actual_port)

    def stop(self) -> None:
        self._shutdown_evt.set()
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
