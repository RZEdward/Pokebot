"""Live Hitmonlee Companion Web Dashboard, Telemetry & QR Provisioning Server (`companion_server.py`).

Zero external web-framework dependencies (pure Python `http.server.ThreadingHTTPServer`).
Opens on `http://127.0.0.1:8765` (or `http://hitmonlee.local:8765` on Jetson Orin NX) and gives
Ross a single live control console across all 5 layers:
  - Live L0/L2 Telemetry (battery SoC, voltage, peak motor temp, connectivity tier, room, BT mode)
  - One-Tap Action & Utility Pad (Guard, Hayyaa, Wave, UwU, Dab, Battery-Swap Park, Auto-Dock, E-STOP)
  - Bilingual English + Mandarin (中文/Pinyin) Chat Console wired to Layer 4 `VLMBrainRouter` & 3-pillar SQLite memory
  - Interactive Capability Switchboard (`capabilities.json` toggles + Privacy Mode + Quiet Hours)
  - Headless Wi-Fi Provisioning & Live Rear `128x128` OLED QR Preview (`/api/qr.png`)
"""

from __future__ import annotations

import io
import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from PIL import Image

from pokebot_brain import PersistentMemoryStore, VLMBrainRouter, WebToolRegistry
from pokebot_hardware import MuJoCoRobotHAL
from pokebot_runtime.behavior_tree import PendingCommand, PriorityBehaviorTree
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.connectivity import ConnectivityManager, LinkProbe
from pokebot_runtime.dialogue import LanguageMode
from pokebot_runtime.event_bus import FlightRecorder, RuntimeEventBus
from pokebot_runtime.qr_provisioning import QRProvisioningManager
from pokebot_runtime.sensor_fusion import SensorFusionEngine
from pokebot_runtime.skill_router import SkillRouter
from pokebot_runtime.world_io import MultiWaveClearance


class CompanionAppState:
    """Live in-process 5-layer robot runtime state backing the Companion Web Dashboard."""

    def __init__(self, embodiment_dir: str | Path, *, memory_db: str | Path | None = None) -> None:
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

        mem_path = Path(memory_db) if memory_db else (self.emb_dir / "reports" / "hitmonlee_memory.sqlite")
        self.memory = PersistentMemoryStore(mem_path)
        self.tools = WebToolRegistry(self.caps)
        self.brain = VLMBrainRouter(self.caps, memory=self.memory, tools=self.tools)

        self.qr = QRProvisioningManager(self.emb_dir / "reports" / "wifi_profiles.json")
        _, self._qr_bmp = self.qr.start_setup_ap()

        self.current_room = "living_room"
        self.local_time_hhmm = "14:00"
        self.last_bt_mode = "STAND_IDLE"
        self.last_message = "Hitmonlee V2 online and ready."
        self._lock = threading.Lock()

    def snapshot_status(self) -> dict[str, Any]:
        with self._lock:
            obs = self.hal.read_observation()
            st = self.fusion.fuse(
                obs,
                MultiWaveClearance(),
                now_s=obs.timestamp_s,
                local_time_hhmm=self.local_time_hhmm,
                current_room=self.current_room,
            )
            c_stat = self.conn.evaluate(LinkProbe())
            return {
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
                "memory_counts": self.memory.summary_counts(),
                "wifi_profiles": self.qr.list_profiles(),
                "capabilities": [
                    {"name": c.name, "enabled": c.enabled, "requires": c.requires, "description": c.description}
                    for c in self.caps.list_capabilities()
                ],
            }

    def run_action(self, skill: str, *, caller_role: str = "owner", target_room: str | None = None) -> dict[str, Any]:
        with self._lock:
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
            if dec.mode in ("EXECUTE_FULL", "EXECUTE_REDUCED"):
                disp = self.router.dispatch(dec.selected_skill, battery_soc_pct=st.battery_soc_pct)
                self.last_message = disp.detail
                return {"ok": disp.status in ("EXECUTED_FULL", "EXECUTED_REDUCED"), "bt_mode": dec.mode, "dispatch": disp.status, "detail": disp.detail}
            self.last_message = dec.reason_en
            return {"ok": False, "bt_mode": dec.mode, "dispatch": "BLOCKED_BY_L2", "detail": dec.reason_en}

    def chat(self, text: str, *, language: str = "bilingual") -> dict[str, Any]:
        with self._lock:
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

    def toggle_capability(self, name: str, enabled: bool, *, caller_role: str = "owner") -> dict[str, Any]:
        with self._lock:
            if caller_role != "owner":
                return {"ok": False, "error": "Owner authentication required to toggle capabilities."}
            if name == "privacy_mode":
                self.caps.set_privacy_mode(enabled)
                return {"ok": True, "name": "privacy_mode", "enabled": self.caps.privacy_mode}
            self.caps.set_enabled(name, enabled)
            return {"ok": True, "name": name, "enabled": self.caps.is_enabled(name)}

    def set_estop(self, active: bool, *, caller_role: str = "owner") -> dict[str, Any]:
        with self._lock:
            if active:
                self.hal.trigger_estop("web_dashboard")
                self.last_bt_mode = "ESTOP"
                self.last_message = "REMOTE E-STOP TRIGGERED"
                return {"ok": True, "estop_active": True}
            if caller_role != "owner":
                return {"ok": False, "error": "Owner auth required to clear E-Stop."}
            self.hal.clear_estop()
            self.last_bt_mode = "STAND_IDLE"
            self.last_message = "E-Stop cleared by owner."
            return {"ok": True, "estop_active": False}

    def save_wifi(self, ssid: str, password: str, *, caller_role: str = "owner") -> dict[str, Any]:
        with self._lock:
            if caller_role != "owner":
                return {"ok": False, "error": "Owner auth required for Wi-Fi provisioning."}
            profs = self.qr.save_wifi_credentials(ssid, password)
            return {"ok": True, "profiles": profs}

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
<title>Hitmonlee #106 — Live Companion OS Dashboard</title>
<style>
  :root{--bg:#0b0f17;--card:#141b28;--border:#253147;--text:#e6edf7;--muted:#93a3bc;--accent:#e8a86b;--ok:#30c47a;--warn:#e8b34b;--red:#e84c4c;}
  *{box-sizing:border-box;} body{margin:0;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--text);}
  .wrap{max-width:1240px;margin:0 auto;padding:20px;}
  header{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--border);padding-bottom:14px;margin-bottom:18px;flex-wrap:wrap;gap:10px;}
  h1{margin:0;font-size:22px;} h2{margin:0 0 10px;font-size:15px;color:var(--accent);}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px;}
  .card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;}
  .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;margin-bottom:14px;}
  .kpi{background:#0e131e;border:1px solid var(--border);border-radius:10px;padding:10px;}
  .kpi b{display:block;font-size:17px;} .kpi span{font-size:11px;color:var(--muted);}
  button{background:#1d273a;color:#fff;border:1px solid var(--border);border-radius:8px;padding:8px 12px;cursor:pointer;font-weight:600;margin:3px;}
  button:hover{border-color:var(--accent);} button.danger{background:rgba(232,76,76,0.2);border-color:var(--red);color:#ff9494;}
  input,select{background:#0e131e;color:#fff;border:1px solid var(--border);border-radius:8px;padding:8px;width:100%;margin-bottom:8px;}
  .cap-row{display:flex;justify-content:space-between;align-items:center;padding:5px 0;border-bottom:1px solid #1d2638;font-size:12px;}
  .pill{font-size:10px;padding:2px 7px;border-radius:999px;font-weight:700;}
  .on{background:rgba(48,196,122,0.18);color:var(--ok);} .off{background:rgba(232,179,75,0.16);color:var(--warn);}
  #chatlog{height:160px;overflow-y:auto;background:#0e131e;border:1px solid var(--border);border-radius:8px;padding:10px;font-size:13px;margin-bottom:8px;}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div><h1>Hitmonlee V2 (#106) · Live Companion OS Dashboard</h1><div style="color:var(--muted);font-size:12px" id="subtitle">Loading...</div></div>
    <div>
      <button class="danger" onclick="setEstop(true)">E-STOP CUT</button>
      <button onclick="setEstop(false)">Clear E-Stop</button>
      <button onclick="toggleCap('privacy_mode', !window._priv)">Toggle Privacy Mute</button>
    </div>
  </header>
  <div class="kpis" id="kpis"></div>
  <div class="grid">
    <div class="card">
      <h2>1. Actions &amp; Utility Commands (L2 Gated)</h2>
      <div>
        <button onclick="act('guard')">Guard 防御</button>
        <button onclick="act('hayyaa')">Hayyaa 飞腿</button>
        <button onclick="act('wave')">Wave 挥手</button>
        <button onclick="act('uwu')">UwU 卖萌</button>
        <button onclick="act('dab')">Dab</button>
        <button onclick="act('crouch')">Crouch</button>
        <button onclick="act('walk_omni')">Walk (PPO)</button>
        <button onclick="act('stairs')">Stairs (GPU Gated)</button>
        <button onclick="act('battery_swap_park')">Battery Swap Park</button>
        <button onclick="act('auto_dock_rth')">Auto-Dock</button>
      </div>
      <div id="actout" style="margin-top:10px;font-size:12.5px;color:var(--muted);"></div>
    </div>
    <div class="card">
      <h2>2. Bilingual EN / 中文 Companion Brain (L4)</h2>
      <div id="chatlog"></div>
      <input id="chatin" placeholder="Ask in English or Mandarin (e.g., Singapore weather / 你好)..." onkeydown="if(event.key==='Enter')sendChat()"/>
      <button onclick="sendChat()">Send</button>
    </div>
    <div class="card">
      <h2>3. Rear 128×128 OLED QR &amp; Headless Wi-Fi Setup</h2>
      <div style="display:flex;gap:12px;align-items:center;">
        <img src="/api/qr.png" width="128" height="128" style="border-radius:8px;border:1px solid var(--border);image-rendering:pixelated;"/>
        <div style="flex:1">
          <input id="ssid" placeholder="Wi-Fi SSID (Home / Hotspot)"/>
          <input id="pw" type="password" placeholder="Wi-Fi Password"/>
          <button onclick="saveWifi()">Save Wi-Fi Profile</button>
          <div id="wifiout" style="font-size:12px;color:var(--muted);margin-top:6px;"></div>
        </div>
      </div>
    </div>
    <div class="card">
      <h2>4. Capability Switchboard (capabilities.json)</h2>
      <div id="caps" style="max-height:240px;overflow-y:auto;"></div>
    </div>
  </div>
</div>
<script>
async function refresh(){
  const r = await fetch('/api/status'); const d = await r.json();
  window._priv = d.privacy_mode;
  document.getElementById('subtitle').textContent = `HAL: ${d.hal_backend} · Connectivity: ${d.connectivity_tier} · Room: ${d.current_room} · Privacy: ${d.privacy_mode ? 'MUTED' : 'OFF'} · ${d.last_message}`;
  document.getElementById('kpis').innerHTML = [
    ['Battery', d.battery_soc_pct + '% (' + d.pack_voltage_v + 'V)'],
    ['Motor Peak', d.peak_motor_temp_c + ' °C'],
    ['L2 Mode', d.last_bt_mode],
    ['Connectivity', d.connectivity_tier],
    ['Memory', `${d.memory_counts.spatial_objects}obj / ${d.memory_counts.episodic_memories}ep`],
    ['E-Stop', d.estop_active ? 'ACTIVE' : 'CLEAR'],
  ].map(([k,v]) => `<div class="kpi"><b>${v}</b><span>${k}</span></div>`).join('');
  document.getElementById('caps').innerHTML = d.capabilities.map(c =>
    `<div class="cap-row"><span>${c.name}</span><span><span class="pill ${c.enabled?'on':'off'}">${c.enabled?'ACTIVE':'ARMED'}</span> <button style="padding:2px 6px;font-size:11px" onclick="toggleCap('${c.name}', ${!c.enabled})">${c.enabled?'Disable':'Enable'}</button></span></div>`
  ).join('');
}
async function act(skill){
  const r = await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({skill})});
  const d = await r.json();
  document.getElementById('actout').textContent = `[${d.bt_mode} / ${d.dispatch}] ${d.detail}`;
  refresh();
}
async function sendChat(){
  const el = document.getElementById('chatin'); const txt = el.value.trim(); if(!txt) return; el.value='';
  const r = await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:txt})});
  const d = await r.json();
  const log = document.getElementById('chatlog');
  log.innerHTML += `<div><b>You:</b> ${txt}</div><div style="color:#f0c69a;margin-bottom:6px"><b>Hitmonlee [${d.tier_used}]:</b> ${d.reply}</div>`;
  log.scrollTop = log.scrollHeight;
}
async function toggleCap(name, enabled){
  await fetch('/api/capability',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name, enabled})});
  refresh();
}
async function setEstop(active){
  await fetch('/api/estop',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({active})});
  refresh();
}
async function saveWifi(){
  const ssid = document.getElementById('ssid').value; const password = document.getElementById('pw').value;
  const r = await fetch('/api/wifi',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ssid, password})});
  const d = await r.json();
  document.getElementById('wifiout').textContent = d.ok ? `Saved (${d.profiles.length} profiles)` : d.error;
  refresh();
}
refresh(); setInterval(refresh, 3000);
</script>
</body>
</html>"""


class CompanionWebServer:
    """Threaded local HTTP Companion Dashboard server with pure in-process `dispatch_http` router."""

    def __init__(self, state: CompanionAppState, *, host: str = "127.0.0.1", port: int = 8765) -> None:
        self.state = state
        self.host = host
        self.port = int(port)
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def dispatch_http(self, method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, str, bytes]:
        """Pure HTTP request dispatcher (reused by both TCP handler and zero-socket CI tests)."""
        m = method.upper()
        payload = body or {}
        if m == "GET":
            if path in ("/", "/index.html"):
                return (200, "text/html; charset=utf-8", _DASHBOARD_HTML.encode("utf-8"))
            if path == "/api/status":
                return (200, "application/json; charset=utf-8", json.dumps(self.state.snapshot_status(), ensure_ascii=False).encode("utf-8"))
            if path == "/api/qr.png":
                return (200, "image/png", self.state.qr_png_bytes())
            return (404, "application/json; charset=utf-8", b'{"error":"not_found"}')

        if m == "POST":
            if path == "/api/action":
                obj = self.state.run_action(
                    str(payload.get("skill", "")),
                    caller_role=str(payload.get("caller_role", "owner")),
                    target_room=payload.get("target_room"),
                )
            elif path == "/api/chat":
                obj = self.state.chat(str(payload.get("text", "")), language=str(payload.get("language", "bilingual")))
            elif path == "/api/capability":
                obj = self.state.toggle_capability(
                    str(payload.get("name", "")),
                    bool(payload.get("enabled", False)),
                    caller_role=str(payload.get("caller_role", "owner")),
                )
            elif path == "/api/estop":
                obj = self.state.set_estop(
                    bool(payload.get("active", True)),
                    caller_role=str(payload.get("caller_role", "owner")),
                )
            elif path == "/api/wifi":
                obj = self.state.save_wifi(
                    str(payload.get("ssid", "")),
                    str(payload.get("password", "")),
                    caller_role=str(payload.get("caller_role", "owner")),
                )
            else:
                return (404, "application/json; charset=utf-8", b'{"error":"not_found"}')
            return (200, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8"))

        return (405, "application/json; charset=utf-8", b'{"error":"method_not_allowed"}')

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
                self._send(*server_ref.dispatch_http("GET", self.path))

            def do_POST(self) -> None:
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}
                self._send(*server_ref.dispatch_http("POST", self.path, body))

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
