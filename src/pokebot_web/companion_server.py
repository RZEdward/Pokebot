"""Authenticated Live Hitmonlee Companion Web Cockpit, 10 Hz SSE Telemetry & QR Portal (`companion_server.py`).

Security & Real-Time Architecture:
  - **PBKDF2-HMAC-SHA256 PIN Login (`/api/auth/login`) + HMAC-SHA256 Signed Bearer/Cookie Tokens:**
    Role is NEVER trusted from an unauthenticated JSON payload (`"caller_role": "owner"` without a
    valid signed token is rejected with `403 Forbidden`!).
  - **5-Fail Exponential PIN Lockout (`429`)** + **Append-Only JSONL Security Audit Log**.
  - **Fail-Safe E-STOP:** Anyone (even unauthenticated guests) can ENGAGE E-STOP immediately;
    only an authenticated owner can CLEAR E-STOP, toggle capabilities, save Wi-Fi, or run kicks!
  - **Live 10 Hz Server-Sent Events (`GET /api/stream`)** streaming compact telemetry + 16-sector
    360-deg radar clearances into an inline SVG radar & 60 s sparklines.
  - **Live Onboard Camera Stream (`GET /api/camera/<cam>.jpg`)** — returns `403` when Privacy Mode
    is active!
"""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from PIL import Image

from pokebot_brain import PersistentMemoryStore, VLMBrainRouter, WebToolRegistry
from pokebot_hardware import MuJoCoRobotHAL
from pokebot_runtime.apartment_nav import MuJoCoCameraRenderer, raycast_multiwave_clearance
from pokebot_runtime.behavior_tree import PendingCommand, PriorityBehaviorTree
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.connectivity import ConnectivityManager, LinkProbe
from pokebot_runtime.dialogue import LanguageMode
from pokebot_runtime.event_bus import FlightRecorder, RuntimeEventBus
from pokebot_runtime.qr_provisioning import QRProvisioningManager
from pokebot_runtime.sensor_fusion import SensorFusionEngine
from pokebot_runtime.skill_router import SkillRouter
from pokebot_runtime.world_io import MultiWaveClearance


class OwnerAuthManager:
    """PBKDF2-HMAC-SHA256 PIN verifier + HMAC-SHA256 signed session tokens + exponential lockout."""

    def __init__(
        self,
        *,
        owner_pin: str = "106106",
        ttl_s: float = 43200.0,
        max_failures: int = 5,
        lockout_base_s: float = 15.0,
        audit_log_path: str | Path | None = None,
    ) -> None:
        self._salt = secrets.token_bytes(16)
        self._pin_hash = hashlib.pbkdf2_hmac("sha256", owner_pin.encode("utf-8"), self._salt, 100_000)
        self._signing_key = secrets.token_bytes(32)
        self.ttl_s = float(ttl_s)
        self.max_failures = int(max_failures)
        self.lockout_base_s = float(lockout_base_s)
        self._revoked: set[str] = set()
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

            cand_hash = hashlib.pbkdf2_hmac("sha256", str(pin).encode("utf-8"), self._salt, 100_000)
            if not hmac.compare_digest(cand_hash, self._pin_hash):
                fails = self._failed_attempts.get(client_ip, 0) + 1
                self._failed_attempts[client_ip] = fails
                if fails >= self.max_failures:
                    backoff = self.lockout_base_s * (2 ** (fails - self.max_failures))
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

    def logout(self, token: str | None) -> None:
        if token:
            with self._lock:
                self._revoked.add(token.strip())

    def resolve_role(self, headers: dict[str, str] | None, *, now_s: float | None = None) -> str:
        """Strictly derive role from verified HMAC-SHA256 Bearer/Cookie token; default is ALWAYS 'guest'."""
        if not headers:
            return "guest"
        low_h = {k.lower(): v for k, v in headers.items()}
        token = ""
        auth = low_h.get("authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
        elif "cookie" in low_h:
            for part in low_h["cookie"].split(";"):
                if part.strip().startswith("pokebot_session="):
                    token = part.strip().split("=", 1)[1].strip()
                    break
        if not token:
            return "guest"
        with self._lock:
            if token in self._revoked:
                return "guest"
        parts = token.split(":")
        if len(parts) != 4:
            return "guest"
        role, exp_s, nonce, rx_sig = parts
        try:
            exp = int(exp_s)
        except ValueError:
            return "guest"
        now = time.time() if now_s is None else float(now_s)
        if now > exp or role != "owner":
            return "guest"
        msg = f"{role}:{exp_s}:{nonce}"
        calc = hmac.new(self._signing_key, msg.encode("utf-8"), hashlib.sha256).hexdigest()
        return "owner" if hmac.compare_digest(rx_sig, calc) else "guest"


class CompanionAppState:
    """Thread-safe 5-layer robot runtime state with separate locks for HAL vs Brain/DB."""

    def __init__(
        self,
        embodiment_dir: str | Path,
        *,
        memory_db: str | Path | None = None,
        owner_pin: str = "106106",
        audit_log_path: str | Path | None = None,
    ) -> None:
        self.emb_dir = Path(embodiment_dir).resolve()
        self.caps = CapabilityRegistry.load(self.emb_dir)
        self.bus = RuntimeEventBus(FlightRecorder(ring_size=500))

        xml_p = self.emb_dir / "build" / f"{self.emb_dir.name}_metallic_interactive.xml"
        self.hal = MuJoCoRobotHAL(xml_p)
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

        audit_p = audit_log_path if audit_log_path is not None else (repo_root / "logs" / "security_audit" / "companion_auth.jsonl")
        self.auth = OwnerAuthManager(owner_pin=owner_pin, audit_log_path=audit_p)

        self.current_room = "living_room"
        self.local_time_hhmm = "14:00"
        self.last_bt_mode = "STAND_IDLE"
        self.last_message = "Hitmonlee V2 online and ready."
        self.last_radar_16: tuple[float, ...] = (4.0,) * 16
        # Decoupled locks: Brain/SQLite never blocks HAL status snapshots!
        self._hal_lock = threading.Lock()
        self._brain_lock = threading.Lock()

    def snapshot_status(self) -> dict[str, Any]:
        with self._hal_lock:
            obs = self.hal.read_observation()
            sweep = raycast_multiwave_clearance(self.hal.model, self.hal.data)
            self.last_radar_16 = sweep.sector_ranges_16
            st = self.fusion.fuse(
                obs,
                sweep.clearance,
                now_s=obs.timestamp_s,
                local_time_hhmm=self.local_time_hhmm,
                current_room=self.current_room,
            )
            c_stat = self.conn.evaluate(LinkProbe())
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
                "radar_sectors_16": list(self.last_radar_16),
                "wifi_profiles": self.qr.list_profiles(),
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
            st = self.fusion.fuse(
                obs,
                MultiWaveClearance(),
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
                disp = self.router.dispatch(dec.selected_skill, battery_soc_pct=st.battery_soc_pct)
                self.last_message = disp.detail
                return 200, {"ok": disp.status in ("EXECUTED_FULL", "EXECUTED_REDUCED"), "bt_mode": dec.mode, "dispatch": disp.status, "detail": disp.detail}
            self.last_message = dec.reason_en
            return 200, {"ok": False, "bt_mode": dec.mode, "dispatch": "BLOCKED_BY_L2", "detail": dec.reason_en}

    def chat(self, text: str, *, language: str = "bilingual") -> dict[str, Any]:
        with self._brain_lock:
            mode = LanguageMode(language) if language in ("en", "zh", "bilingual", "auto") else LanguageMode.BILINGUAL
            resp = self.brain.respond(text, language=mode, is_online=self.conn.last_status.internet_available)
            self.last_message = resp.reply.text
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
            if name == "privacy_mode":
                self.caps.set_privacy_mode(enabled)
                return 200, {"ok": True, "name": "privacy_mode", "enabled": self.caps.privacy_mode}
            self.caps.set_enabled(name, enabled)
            return 200, {"ok": True, "name": name, "enabled": self.caps.is_enabled(name)}

    def set_estop(self, active: bool, *, caller_role: str = "guest") -> tuple[int, dict[str, Any]]:
        with self._hal_lock:
            if active:
                # Fail-safe: ANY caller can trigger E-STOP immediately!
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
            profs = self.qr.save_wifi_credentials(ssid, password)
            return 200, {"ok": True, "profiles": profs}

    def render_camera_jpeg(self, camera_name: str) -> tuple[int, str, bytes]:
        if self.caps.privacy_mode:
            return 403, "application/json; charset=utf-8", b'{"error":"privacy_mode_active"}'
        allowed = {"cam_eye_left", "cam_eye_right", "cam_wrist_inspect_right", "cam_rear_wide"}
        if camera_name not in allowed:
            return 404, "application/json; charset=utf-8", b'{"error":"unknown_camera"}'
        with self._hal_lock:
            ren = MuJoCoCameraRenderer(self.hal.model, width=320, height=240)
            try:
                rgb = ren.render_camera(self.hal.data, camera_name)
            finally:
                ren.close()
        buf = io.BytesIO()
        Image.fromarray(rgb).save(buf, format="JPEG", quality=82)
        return 200, "image/jpeg", buf.getvalue()

    def qr_png_bytes(self) -> bytes:
        buf = io.BytesIO()
        Image.fromarray(self._qr_bmp).save(buf, format="PNG")
        return buf.getvalue()

    def close(self) -> None:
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
  input{background:#0e131e;color:#fff;border:1px solid var(--border);border-radius:8px;padding:8px;margin-bottom:8px;}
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
      <input id="pin" type="password" placeholder="Owner PIN (106106)" style="width:140px;margin:0;"/>
      <button onclick="login()">Owner Login</button>
      <button class="danger" onclick="setEstop(true)">E-STOP CUT</button>
      <button onclick="setEstop(false)">Clear E-Stop</button>
      <button onclick="toggleCap('privacy_mode', !window._priv)">Privacy Mute</button>
    </div>
  </header>
  <div class="kpis" id="kpis"></div>
  <div class="grid">
    <div class="card">
      <h2>1. Live 360° 16-Sector LiDAR + 60 GHz Radar</h2>
      <svg id="radar" viewBox="0 0 220 220" width="220" height="220" style="display:block;margin:0 auto;background:#0e131e;border-radius:50%;border:1px solid var(--border);"></svg>
    </div>
    <div class="card">
      <h2>2. Actions &amp; Utility Pad (L2 + Owner Auth Gated)</h2>
      <div>
        <button onclick="act('guard')">Guard 防御</button>
        <button onclick="act('hayyaa')">Hayyaa 飞腿</button>
        <button onclick="act('wave')">Wave 挥手</button>
        <button onclick="act('uwu')">UwU 卖萌</button>
        <button onclick="act('dab')">Dab</button>
        <button onclick="act('walk_omni')">Walk (ONNX/PPO)</button>
        <button onclick="act('stairs')">Stairs (GPU Gated)</button>
        <button onclick="act('battery_swap_park')">Battery Swap Park</button>
      </div>
      <div id="actout" style="margin-top:10px;font-size:12.5px;color:var(--muted);"></div>
    </div>
    <div class="card">
      <h2>3. Bilingual EN / 中文 Companion Brain (L4)</h2>
      <div id="chatlog"></div>
      <input id="chatin" style="width:100%" placeholder="Ask in English, Mandarin, or Singlish..." onkeydown="if(event.key==='Enter')sendChat()"/>
      <button onclick="sendChat()">Send</button>
    </div>
    <div class="card">
      <h2>4. Rear 128×128 OLED QR &amp; Headless Wi-Fi</h2>
      <div style="display:flex;gap:12px;align-items:center;">
        <img src="/api/qr.png" width="128" height="128" style="border-radius:8px;border:1px solid var(--border);image-rendering:pixelated;"/>
        <div style="flex:1">
          <input id="ssid" style="width:100%" placeholder="Wi-Fi SSID"/>
          <input id="pw" style="width:100%" type="password" placeholder="Wi-Fi Password"/>
          <button onclick="saveWifi()">Save Wi-Fi</button>
          <div id="wifiout" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
        </div>
      </div>
    </div>
    <div class="card" style="grid-column:span 2;">
      <h2>5. Capability Switchboard (spec/capabilities.json)</h2>
      <div id="caps" style="max-height:220px;overflow-y:auto;"></div>
    </div>
  </div>
</div>
<script>
window._tok = "";
function authHeaders(){ return window._tok ? {'Content-Type':'application/json','Authorization':'Bearer '+window._tok} : {'Content-Type':'application/json'}; }
function drawRadar(sectors){
  const cx=110, cy=110, maxR=98, maxM=4.5;
  let pts=[];
  (sectors||[]).forEach((d,i)=>{ const a=(i*22.5 - 90)*Math.PI/180; const r=Math.min(maxR, (d/maxM)*maxR); pts.push(`${(cx+r*Math.cos(a)).toFixed(1)},${(cy+r*Math.sin(a)).toFixed(1)}`); });
  document.getElementById('radar').innerHTML = `<circle cx="110" cy="110" r="33" fill="none" stroke="#22304a"/><circle cx="110" cy="110" r="66" fill="none" stroke="#22304a"/><circle cx="110" cy="110" r="98" fill="none" stroke="#22304a"/><polygon points="${pts.join(' ')}" fill="rgba(48,196,122,0.22)" stroke="#30c47a" stroke-width="2"/><circle cx="110" cy="110" r="5" fill="#e8a86b"/>`;
}
function renderStatus(d){
  window._priv = d.privacy_mode;
  document.getElementById('subtitle').textContent = `Role: ${window._tok?'OWNER':'GUEST'} · HAL: ${d.hal_backend} · Link: ${d.connectivity_tier} · Privacy: ${d.privacy_mode?'MUTED':'OFF'} · ${d.last_message}`;
  document.getElementById('kpis').innerHTML = [
    ['Battery', d.battery_soc_pct + '% (' + d.pack_voltage_v + 'V)'], ['Motor Peak', d.peak_motor_temp_c + ' °C'],
    ['L2 Mode', d.last_bt_mode], ['Connectivity', d.connectivity_tier],
    ['Memory', `${d.memory_counts.spatial_objects}obj / ${d.memory_counts.episodic_memories}ep`], ['E-Stop', d.estop_active?'ACTIVE':'CLEAR'],
  ].map(([k,v]) => `<div class="kpi"><b>${v}</b><span>${k}</span></div>`).join('');
  drawRadar(d.radar_sectors_16);
  document.getElementById('caps').innerHTML = d.capabilities.map(c =>
    `<div class="cap-row"><span>${c.name}</span><span><span class="pill ${c.enabled?'on':'off'}">${c.enabled?'ACTIVE':'ARMED'}</span> <button style="padding:2px 6px;font-size:11px" onclick="toggleCap('${c.name}', ${!c.enabled})">${c.enabled?'Disable':'Enable'}</button></span></div>`
  ).join('');
}
async function login(){
  const r = await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pin:document.getElementById('pin').value})});
  const d = await r.json(); if(d.ok){ window._tok = d.token; document.getElementById('actout').textContent='Owner authenticated.'; } else { document.getElementById('actout').textContent=d.error; }
}
async function act(skill){ const r=await fetch('/api/action',{method:'POST',headers:authHeaders(),body:JSON.stringify({skill})}); const d=await r.json(); document.getElementById('actout').textContent=`[${r.status} ${d.bt_mode}] ${d.detail}`; }
async function sendChat(){ const el=document.getElementById('chatin'); const txt=el.value.trim(); if(!txt)return; el.value=''; const r=await fetch('/api/chat',{method:'POST',headers:authHeaders(),body:JSON.stringify({text:txt})}); const d=await r.json(); const log=document.getElementById('chatlog'); log.innerHTML+=`<div><b>You:</b> ${txt}</div><div style="color:#f0c69a;margin-bottom:6px"><b>Hitmonlee:</b> ${d.reply}</div>`; log.scrollTop=log.scrollHeight; }
async function toggleCap(name,enabled){ const r=await fetch('/api/capability',{method:'POST',headers:authHeaders(),body:JSON.stringify({name,enabled})}); const d=await r.json(); if(!d.ok) document.getElementById('actout').textContent=d.error; }
async function setEstop(active){ const r=await fetch('/api/estop',{method:'POST',headers:authHeaders(),body:JSON.stringify({active})}); const d=await r.json(); if(!d.ok) document.getElementById('actout').textContent=d.error; }
async function saveWifi(){ const r=await fetch('/api/wifi',{method:'POST',headers:authHeaders(),body:JSON.stringify({ssid:document.getElementById('ssid').value,password:document.getElementById('pw').value})}); const d=await r.json(); document.getElementById('wifiout').textContent=d.ok?`Saved (${d.profiles.length})`:d.error; }
const es = new EventSource('/api/stream'); es.onmessage = e => renderStatus(JSON.parse(e.data));
</script>
</body>
</html>"""


class CompanionWebServer:
    """Authenticated Threaded HTTP + 10 Hz SSE Companion Cockpit server."""

    def __init__(self, state: CompanionAppState, *, host: str = "127.0.0.1", port: int = 8765) -> None:
        self.state = state
        self.host = host
        self.port = int(port)
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def format_sse_frame(self) -> bytes:
        snap = self.state.snapshot_status()
        return f"data: {json.dumps(snap, ensure_ascii=False)}\n\n".encode("utf-8")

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
        payload = body or {}
        role = self.state.auth.resolve_role(headers)

        if m == "GET":
            if path in ("/", "/index.html"):
                return 200, "text/html; charset=utf-8", _DASHBOARD_HTML.encode("utf-8")
            if path == "/api/status":
                return 200, "application/json; charset=utf-8", json.dumps(self.state.snapshot_status(), ensure_ascii=False).encode("utf-8")
            if path == "/api/stream":
                return 200, "text/event-stream; charset=utf-8", self.format_sse_frame()
            if path == "/api/qr.png":
                return 200, "image/png", self.state.qr_png_bytes()
            if path.startswith("/api/camera/") and path.endswith(".jpg"):
                cam_name = path[len("/api/camera/") : -4]
                return self.state.render_camera_jpeg(cam_name)
            return 404, "application/json; charset=utf-8", b'{"error":"not_found"}'

        if m == "POST":
            if path == "/api/auth/login":
                code, obj = self.state.auth.login(str(payload.get("pin", "")), client_ip=client_ip)
                return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8")
            if path == "/api/auth/logout":
                auth_h = {k.lower(): v for k, v in (headers or {}).items()}.get("authorization", "")
                tok = auth_h[7:].strip() if auth_h.lower().startswith("bearer ") else ""
                self.state.auth.logout(tok)
                return 200, "application/json; charset=utf-8", b'{"ok":true}'

            # Reject explicit spoofing attempts cleanly with 403!
            if payload.get("caller_role") == "owner" and role != "owner":
                self.state.auth.audit(client_ip=client_ip, role="guest", endpoint=path, decision="SPOOF_DENIED_403")
                return 403, "application/json; charset=utf-8", b'{"ok":false,"error":"Unauthenticated owner role spoofing rejected."}'

            if path == "/api/action":
                code, obj = self.state.run_action(
                    str(payload.get("skill", "")),
                    caller_role=role,
                    target_room=payload.get("target_room"),
                )
            elif path == "/api/chat":
                code, obj = 200, self.state.chat(str(payload.get("text", "")), language=str(payload.get("language", "bilingual")))
            elif path == "/api/capability":
                code, obj = self.state.toggle_capability(str(payload.get("name", "")), bool(payload.get("enabled", False)), caller_role=role)
            elif path == "/api/estop":
                code, obj = self.state.set_estop(bool(payload.get("active", True)), caller_role=role)
            elif path == "/api/wifi":
                code, obj = self.state.save_wifi(str(payload.get("ssid", "")), str(payload.get("password", "")), caller_role=role)
            else:
                return 404, "application/json; charset=utf-8", b'{"error":"not_found"}'

            self.state.auth.audit(client_ip=client_ip, role=role, endpoint=path, decision=f"HTTP_{code}")
            return code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8")

        return 405, "application/json; charset=utf-8", b'{"error":"method_not_allowed"}'

    def start(self, *, background: bool = True) -> tuple[str, int]:
        server_ref = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return None

            def _send(self, code: int, ctype: str, raw: bytes) -> None:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:
                if self.path == "/api/stream":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "keep-alive")
                    self.end_headers()
                    try:
                        while True:
                            self.wfile.write(server_ref.format_sse_frame())
                            self.wfile.flush()
                            time.sleep(0.10)  # 10 Hz live SSE telemetry
                    except Exception:
                        return
                hdrs = {k: v for k, v in self.headers.items()}
                self._send(*server_ref.dispatch_http("GET", self.path, headers=hdrs, client_ip=self.client_address[0]))

            def do_POST(self) -> None:
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}
                hdrs = {k: v for k, v in self.headers.items()}
                self._send(*server_ref.dispatch_http("POST", self.path, body, headers=hdrs, client_ip=self.client_address[0]))

        self._httpd = ThreadingHTTPServer((self.host, self.port), _Handler)
        actual_host, actual_port = self._httpd.server_address[:2]
        if background:
            self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
            self._thread.start()
        else:
            self._httpd.serve_forever()
        return str(actual_host), int(actual_port)

    def stop(self) -> None:
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
