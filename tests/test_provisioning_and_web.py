"""Tests for B7 Connectivity 4-Tier Failover, Rear-OLED QR Provisioning & Live Companion Web Server."""

from __future__ import annotations

import json
from pathlib import Path
from urllib import request as urllib_request

from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.connectivity import ConnectivityManager, ConnectivityTier, LinkProbe
from pokebot_runtime.qr_provisioning import QRProvisioningManager
from pokebot_web import CompanionAppState, CompanionWebServer

REPO_ROOT = Path(__file__).resolve().parents[1]
EMB_DIR = REPO_ROOT / "embodiments" / "hitmonlee_v2"


def test_four_tier_connectivity_failover_and_elevator_offline() -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    caps.set_enabled("ops_cellular_5g_modem", True)
    cm = ConnectivityManager(caps)

    # Tier 1: Home Wi-Fi 6E
    s1 = cm.evaluate(LinkProbe(home_wifi_rssi_dbm=-55, hotspot_rssi_dbm=-65, cellular_5g_rssi_dbm=-75))
    assert s1.active_tier == ConnectivityTier.WIFI_6E_HOME and s1.lan_rtx_available is True

    # Tier 2: Phone Hotspot when out of apartment
    s2 = cm.evaluate(LinkProbe(home_wifi_rssi_dbm=None, hotspot_rssi_dbm=-62, cellular_5g_rssi_dbm=-75))
    assert s2.active_tier == ConnectivityTier.PHONE_HOTSPOT and s2.internet_available is True

    # Tier 3: Built-in 5G SIM
    s3 = cm.evaluate(LinkProbe(home_wifi_rssi_dbm=None, hotspot_rssi_dbm=None, cellular_5g_rssi_dbm=-80))
    assert s3.active_tier == ConnectivityTier.CELLULAR_5G_SIM and s3.tailscale_url is not None

    # Tier 4: Elevator / Basement 100% Offline Autonomous
    s4 = cm.evaluate(LinkProbe(home_wifi_rssi_dbm=None, hotspot_rssi_dbm=None, cellular_5g_rssi_dbm=None))
    assert s4.active_tier == ConnectivityTier.OFFLINE_AUTONOMOUS and s4.internet_available is False


def test_qr_oled_128x128_and_wifi_profile_save(tmp_path: Path) -> None:
    qr = QRProvisioningManager(tmp_path / "wifi_profiles.json")
    sess, bmp = qr.start_setup_ap()
    assert sess.active is True and "Hitmonlee-Setup-106" in sess.ap_ssid
    assert bmp.shape == (128, 128, 3)

    profiles = qr.save_wifi_credentials("Ross_SG_Fiber_6E", "super-secret-pass")
    assert len(profiles) == 1 and profiles[0]["ssid"] == "Ross_SG_Fiber_6E"
    assert qr.session is not None and qr.session.active is False


def test_live_companion_web_server_all_endpoints(tmp_path: Path) -> None:
    state = CompanionAppState(EMB_DIR, memory_db=tmp_path / "web_mem.sqlite")
    state.qr = QRProvisioningManager(tmp_path / "web_wifi.json")
    _, state._qr_bmp = state.qr.start_setup_ap()
    srv = CompanionWebServer(state, host="127.0.0.1", port=0)

    try:
        # 1. HTML dashboard
        code, ctype, body = srv.dispatch_http("GET", "/")
        assert code == 200 and "text/html" in ctype and b"Hitmonlee V2" in body

        # 2. Status JSON
        code, _, body = srv.dispatch_http("GET", "/api/status")
        st = json.loads(body.decode("utf-8"))
        assert code == 200 and st["robot_id"] == "hitmonlee_v2" and len(st["capabilities"]) >= 15

        # 3. QR PNG
        code, ctype, png = srv.dispatch_http("GET", "/api/qr.png")
        assert code == 200 and ctype == "image/png" and png[:4] == b"\x89PNG"

        def _post(path: str, payload: dict) -> dict:
            c, _, raw = srv.dispatch_http("POST", path, payload)
            assert c == 200
            return json.loads(raw.decode("utf-8"))

        # 4. Action endpoint (programmed action + GPU-gated skill)
        assert _post("/api/action", {"skill": "wave"})["ok"] is True
        assert _post("/api/action", {"skill": "stairs"})["dispatch"] == "GATED_NEEDS_GPU_RL"

        # 5. Bilingual chat
        res_chat = _post("/api/chat", {"text": "Give me Singapore weather"})
        assert "Singapore" in res_chat["en"]

        # 6. Remote E-Stop + Guest denied clearing E-Stop + Owner clears E-Stop
        assert _post("/api/estop", {"active": True})["estop_active"] is True
        assert _post("/api/estop", {"active": False, "caller_role": "guest"})["ok"] is False
        assert _post("/api/estop", {"active": False, "caller_role": "owner"})["estop_active"] is False

        # 7. Capability toggle (guest denied, owner allowed)
        assert _post("/api/capability", {"name": "privacy_mode", "enabled": True, "caller_role": "guest"})["ok"] is False
        assert _post("/api/capability", {"name": "privacy_mode", "enabled": True, "caller_role": "owner"})["enabled"] is True

        # 8. Wi-Fi provisioning save
        res_wifi = _post("/api/wifi", {"ssid": "Singapore_5G_Home", "password": "pw"})
        assert res_wifi["ok"] is True and len(res_wifi["profiles"]) == 1
    finally:
        state.close()
