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

from pokebot_brain import PersistentMemoryStore, VLMBrainRouter, WebToolRegistry
from pokebot_hardware import ControlMode, JointCommand, create_hal
from pokebot_runtime.apartment_nav import MuJoCoCameraRenderer, raycast_multiwave_clearance
from pokebot_runtime.behavior_tree import PendingCommand, PriorityBehaviorTree
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.connectivity import ConnectivityManager, LinkProbe
from pokebot_runtime.dialogue import LanguageMode
from pokebot_runtime.event_bus import FlightRecorder, RuntimeEventBus
from pokebot_runtime.os_config import load_os_config
from pokebot_runtime.programmed_actions import EnvironmentSnapshot
from pokebot_runtime.qr_provisioning import QRProvisioningManager
from pokebot_runtime.sensor_fusion import SensorFusionEngine
from pokebot_runtime.skill_router import SkillRouter
from pokebot_runtime.world_io import MultiWaveClearance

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
        mem_path = Path(memory_db) if memory_db else (repo_root / "data" / "hitmonlee_memory.sqlite")
        self.memory = PersistentMemoryStore(mem_path)
        self.tools = WebToolRegistry(self.caps)
        self.brain = VLMBrainRouter(self.caps, memory=self.memory, tools=self.tools)

        self.qr = QRProvisioningManager(repo_root / "logs" / "wifi_profiles.json")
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
                self.last_bt_mode = "ESTOP"
                self.last_message = "REMOTE E-STOP TRIGGERED"
                return 200, {"ok": True, "estop_active": True}
            if caller_role != "owner":
                return 403, {"ok": False, "error": "Owner auth required to clear E-Stop."}
            self.hal.clear_estop()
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

    def close(self) -> None:
        if self._cam_renderer is not None:
            self._cam_renderer.close()
            self._cam_renderer = None
        self.memory.close()
        self.hal.close()


_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Hitmonlee #106 — Authenticated Companion OS Cockpit</title>
<style>
  :root{--bg:#0b0f17;--card:#141b28;--border:#253147;--text:#e6edf7;--muted:#93a3bc;--accent:#e8a86b;--ok:#30c47a;--warn:#e8b34b;--red:#e84c4c;}
  *{box-sizing:border-box;} body{margin:0;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--text);}
  .wrap{max-width:1280px;margin:0 auto;padding:20px;}
  header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--border);padding-bottom:14px;margin-bottom:16px;flex-wrap:wrap;gap:10px;}
  h1{margin:0;font-size:21px;} h2{margin:0 0 10px;font-size:15px;color:var(--accent);}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px;}
  .card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;}
  .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin-bottom:14px;}
  .kpi{background:#0e131e;border:1px solid var(--border);border-radius:10px;padding:10px;}
  .kpi b{display:block;font-size:17px;} .kpi span{font-size:11px;color:var(--muted);}
  button{background:#1d273a;color:#fff;border:1px solid var(--border);border-radius:8px;padding:8px 12px;cursor:pointer;font-weight:600;margin:3px;}
  button:hover{border-color:var(--accent);} button.danger{background:rgba(232,76,76,0.2);border-color:var(--red);color:#ff9494;}
  input,select{background:#0e131e;color:#fff;border:1px solid var(--border);border-radius:8px;padding:8px;margin-bottom:8px;}
  .cap-row{display:flex;justify-content:space-between;align-items:center;padding:5px 0;border-bottom:1px solid #1d2638;font-size:12px;}
  .pill{font-size:10px;padding:2px 7px;border-radius:999px;font-weight:700;}
  .on{background:rgba(48,196,122,0.18);color:var(--ok);} .off{background:rgba(232,179,75,0.16);color:var(--warn);}
  #chatlog{height:150px;overflow-y:auto;background:#0e131e;border:1px solid var(--border);border-radius:8px;padding:10px;font-size:13px;margin-bottom:8px;}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div><h1>Hitmonlee V2 (#106) · Live Companion OS Cockpit (10 Hz SSE)</h1><div style="color:var(--muted);font-size:12px" id="subtitle">Connecting SSE...</div></div>
    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
      <input id="pin" type="password" placeholder="Enter Owner PIN" style="width:145px;margin:0;"/>
      <button id="btnLogin">Owner Login</button>
      <button id="btnLogout">Logout</button>
      <button class="danger" id="btnEstopOn">E-STOP CUT</button>
      <button id="btnEstopOff">Clear E-Stop</button>
      <button id="btnPrivacy">Privacy Mute</button>
    </div>
  </header>
  <div class="kpis" id="kpis"></div>
  <div class="grid">
    <div class="card">
      <h2>1. Live 360° 16-Sector LiDAR + 60 GHz Radar</h2>
      <svg id="radar" viewBox="0 0 220 220" width="220" height="220" style="display:block;margin:0 auto;background:#0e131e;border-radius:50%;border:1px solid var(--border);"></svg>
    </div>
    <div class="card">
      <h2>2. Owner Live Onboard Cameras (Privacy-Gated)</h2>
      <div style="display:flex;gap:8px;align-items:center;margin-bottom:8px;">
        <select id="camSel" style="margin:0;">
          <option value="cam_eye_left">Left Eye RGB</option>
          <option value="cam_wrist_inspect_right">Right Wrist Inspector</option>
          <option value="cam_rear_wide">Rear Wide</option>
        </select>
        <button id="btnCamSnap">Capture Frame</button>
      </div>
      <img id="camImg" style="width:100%;max-height:185px;object-fit:contain;background:#0e131e;border-radius:8px;border:1px solid var(--border);" alt="Owner login required for live camera"/>
      <div id="camStatus" style="font-size:11.5px;color:var(--muted);margin-top:4px;">Login as Owner to inspect onboard cameras.</div>
    </div>
    <div class="card">
      <h2>3. Actions &amp; Utility Pad (L2 + Owner Auth Gated)</h2>
      <div id="actButtons"></div>
      <div id="actout" style="margin-top:10px;font-size:12.5px;color:var(--muted);"></div>
    </div>
    <div class="card">
      <h2>4. Bilingual EN / 中文 Companion Brain (L4)</h2>
      <div id="chatlog"></div>
      <input id="chatin" style="width:100%" placeholder="Ask in English, Mandarin, or Singlish..."/>
      <button id="btnChat">Send</button>
      <input id="forgetKw" style="width:62%;margin-top:6px" placeholder="Forget memory keyword..."/>
      <button id="btnForget">Forget</button>
    </div>
    <div class="card">
      <h2>5. Rear 128×128 OLED QR &amp; Headless Wi-Fi</h2>
      <div style="display:flex;gap:12px;align-items:center;">
        <img src="/api/qr.png" width="128" height="128" style="border-radius:8px;border:1px solid var(--border);image-rendering:pixelated;"/>
        <div style="flex:1">
          <input id="ssid" style="width:100%" placeholder="Wi-Fi SSID"/>
          <input id="pw" style="width:100%" type="password" placeholder="Wi-Fi Password"/>
          <button id="btnWifi">Save Wi-Fi</button>
          <div id="wifiout" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
        </div>
      </div>
    </div>
    <div class="card" style="grid-column:span 2;">
      <h2>6. Capability Switchboard (spec/capabilities.json)</h2>
      <div id="caps" style="max-height:220px;overflow-y:auto;"></div>
    </div>
  </div>
</div>
<script>
(() => {
  let sessionTok = "";
  let privMode = false;
  function authHeaders(){ return sessionTok ? {'Content-Type':'application/json','Authorization':'Bearer '+sessionTok} : {'Content-Type':'application/json'}; }
  function mkEl(tag, text, cls){ const e=document.createElement(tag); if(text!==undefined) e.textContent=text; if(cls) e.className=cls; return e; }

  const actions=[['guard','Guard 防御'],['hayyaa','Hayyaa 飞腿'],['wave','Wave 挥手'],['uwu','UwU 卖萌'],['dab','Dab'],['walk_omni','Walk (ONNX)'],['stairs','Stairs (GPU)'],['battery_swap_park','Battery Swap Park']];
  const abox=document.getElementById('actButtons');
  actions.forEach(([id,lbl])=>{ const b=mkEl('button',lbl); b.addEventListener('click',()=>act(id)); abox.appendChild(b); });

  function drawRadar(sectors){
    const svg=document.getElementById('radar');
    const ns='http://www.w3.org/2000/svg';
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    [33,66,98].forEach(r=>{ const c=document.createElementNS(ns,'circle'); c.setAttribute('cx','110'); c.setAttribute('cy','110'); c.setAttribute('r',String(r)); c.setAttribute('fill','none'); c.setAttribute('stroke','#22304a'); svg.appendChild(c); });
    const pts=(sectors||[]).map((d,i)=>{ const a=(i*22.5-90)*Math.PI/180; const r=Math.min(98,(Number(d)/4.5)*98); return (110+r*Math.cos(a)).toFixed(1)+','+(110+r*Math.sin(a)).toFixed(1); });
    const poly=document.createElementNS(ns,'polygon'); poly.setAttribute('points',pts.join(' ')); poly.setAttribute('fill','rgba(48,196,122,0.22)'); poly.setAttribute('stroke','#30c47a'); poly.setAttribute('stroke-width','2'); svg.appendChild(poly);
    const dot=document.createElementNS(ns,'circle'); dot.setAttribute('cx','110'); dot.setAttribute('cy','110'); dot.setAttribute('r','5'); dot.setAttribute('fill','#e8a86b'); svg.appendChild(dot);
  }

  function renderStatus(d){
    privMode = Boolean(d.privacy_mode);
    document.getElementById('subtitle').textContent = `Role: ${sessionTok?'OWNER':'GUEST'} · HAL: ${d.hal_backend} · Link: ${d.connectivity_tier} · Privacy: ${privMode?'MUTED':'OFF'} · ${d.last_message}`;
    const kbox=document.getElementById('kpis'); kbox.textContent='';
    [
      ['Battery', d.battery_soc_pct + '% (' + d.pack_voltage_v + 'V)'], ['Motor Peak', d.peak_motor_temp_c + ' °C'],
      ['L2 Mode', d.last_bt_mode], ['Connectivity', d.connectivity_tier],
      ['Memory', `${d.memory_counts.spatial_objects}obj / ${d.memory_counts.episodic_memories}ep`], ['E-Stop', d.estop_active?'ACTIVE':'CLEAR'],
    ].forEach(([k,v])=>{ const div=mkEl('div','','kpi'); div.appendChild(mkEl('b',String(v))); div.appendChild(mkEl('span',String(k))); kbox.appendChild(div); });
    drawRadar(d.radar_sectors_16);
    const cbox=document.getElementById('caps'); cbox.textContent='';
    (d.capabilities||[]).forEach(c=>{
      const row=mkEl('div','','cap-row');
      row.appendChild(mkEl('span',c.name));
      const right=mkEl('span');
      right.appendChild(mkEl('span',c.enabled?'ACTIVE':'ARMED','pill '+(c.enabled?'on':'off')));
      const btn=mkEl('button',c.enabled?'Disable':'Enable');
      btn.style.cssText='padding:2px 6px;font-size:11px';
      btn.addEventListener('click',()=>toggleCap(c.name, !c.enabled));
      right.appendChild(btn); row.appendChild(right); cbox.appendChild(row);
    });
  }

  async function login(){ const r=await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pin:document.getElementById('pin').value})}); const d=await r.json(); if(d.ok){ sessionTok=d.token; document.getElementById('pin').value=''; document.getElementById('actout').textContent='Owner authenticated.'; } else { document.getElementById('actout').textContent=d.error; } }
  async function logout(){ await fetch('/api/auth/logout',{method:'POST',headers:authHeaders()}); sessionTok=''; document.getElementById('actout').textContent='Logged out (Guest mode).'; }
  async function act(skill){ const r=await fetch('/api/action',{method:'POST',headers:authHeaders(),body:JSON.stringify({skill})}); const d=await r.json(); document.getElementById('actout').textContent=`[${r.status} ${d.bt_mode}] ${d.detail}`; }
  async function sendChat(){ const el=document.getElementById('chatin'); const txt=el.value.trim(); if(!txt)return; el.value=''; const r=await fetch('/api/chat',{method:'POST',headers:authHeaders(),body:JSON.stringify({text:txt})}); const d=await r.json(); const log=document.getElementById('chatlog'); const u=mkEl('div'); u.appendChild(mkEl('b','You: ')); u.appendChild(document.createTextNode(txt)); const b=mkEl('div'); b.style.color='#f0c69a'; b.style.marginBottom='6px'; b.appendChild(mkEl('b','Hitmonlee: ')); b.appendChild(document.createTextNode(String(d.reply||''))); log.appendChild(u); log.appendChild(b); log.scrollTop=log.scrollHeight; }
  async function forgetMem(){ const kw=document.getElementById('forgetKw').value.trim(); if(!kw)return; const r=await fetch('/api/memory',{method:'DELETE',headers:authHeaders(),body:JSON.stringify({keyword:kw})}); const d=await r.json(); document.getElementById('actout').textContent=d.ok?`Purged ${d.deleted} matching memories.`:d.error; }
  async function toggleCap(name,enabled){ const r=await fetch('/api/capability',{method:'POST',headers:authHeaders(),body:JSON.stringify({name,enabled})}); const d=await r.json(); if(!d.ok) document.getElementById('actout').textContent=d.error; }
  async function setEstop(active){ const r=await fetch('/api/estop',{method:'POST',headers:authHeaders(),body:JSON.stringify({active})}); const d=await r.json(); if(!d.ok) document.getElementById('actout').textContent=d.error; }
  async function saveWifi(){ const r=await fetch('/api/wifi',{method:'POST',headers:authHeaders(),body:JSON.stringify({ssid:document.getElementById('ssid').value,password:document.getElementById('pw').value})}); const d=await r.json(); document.getElementById('wifiout').textContent=d.ok?`Saved (${d.profiles.length})`:d.error; }
  async function snapCam(){ const cam=document.getElementById('camSel').value; const r=await fetch('/api/camera/'+cam+'.jpg',{headers:authHeaders()}); if(r.ok){ const blob=await r.blob(); document.getElementById('camImg').src=URL.createObjectURL(blob); document.getElementById('camStatus').textContent='Live frame captured: '+cam; } else { document.getElementById('camStatus').textContent='Blocked ('+r.status+'): Owner login required / Privacy active.'; } }

  document.getElementById('btnLogin').addEventListener('click',login);
  document.getElementById('btnLogout').addEventListener('click',logout);
  document.getElementById('btnEstopOn').addEventListener('click',()=>setEstop(true));
  document.getElementById('btnEstopOff').addEventListener('click',()=>setEstop(false));
  document.getElementById('btnPrivacy').addEventListener('click',()=>toggleCap('privacy_mode', !privMode));
  document.getElementById('btnChat').addEventListener('click',sendChat);
  document.getElementById('chatin').addEventListener('keydown',e=>{ if(e.key==='Enter') sendChat(); });
  document.getElementById('btnForget').addEventListener('click',forgetMem);
  document.getElementById('btnWifi').addEventListener('click',saveWifi);
  document.getElementById('btnCamSnap').addEventListener('click',snapCam);
  const es = new EventSource('/api/stream'); es.onmessage = e => renderStatus(JSON.parse(e.data));
})();
</script>
</body>
</html>"""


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
