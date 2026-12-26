"""Tests for B7/S6 Connectivity 4-Tier Failover, Rear-OLED QR Provisioning & Authenticated Companion Cockpit."""

from __future__ import annotations

import json
from pathlib import Path

from pokebot.common.capabilities import CapabilityRegistry
from pokebot.hal.connectivity import ConnectivityManager, ConnectivityTier, LinkProbe
from pokebot.hri.qr_provisioning import QRProvisioningManager
from pokebot.interfaces.companion_web import CompanionAppState, CompanionWebServer

REPO_ROOT = Path(__file__).resolve().parents[2]
EMB_DIR = REPO_ROOT / "embodiments" / "106_hitmonlee"


def test_four_tier_connectivity_failover_and_elevator_offline() -> None:
    caps = CapabilityRegistry.load(EMB_DIR)
    caps.set_enabled("ops_cellular_5g_modem", True)
    cm = ConnectivityManager(caps)

    s1 = cm.evaluate(LinkProbe(home_wifi_rssi_dbm=-55, hotspot_rssi_dbm=-65, cellular_5g_rssi_dbm=-75))
    assert s1.active_tier == ConnectivityTier.WIFI_6E_HOME and s1.lan_rtx_available is True

    s2 = cm.evaluate(LinkProbe(home_wifi_rssi_dbm=None, hotspot_rssi_dbm=-62, cellular_5g_rssi_dbm=-75))
    assert s2.active_tier == ConnectivityTier.PHONE_HOTSPOT and s2.internet_available is True

    s3 = cm.evaluate(LinkProbe(home_wifi_rssi_dbm=None, hotspot_rssi_dbm=None, cellular_5g_rssi_dbm=-80))
    assert s3.active_tier == ConnectivityTier.CELLULAR_5G_SIM and s3.tailscale_url is not None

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


def test_authenticated_companion_web_server_all_endpoints(tmp_path: Path) -> None:
    state = CompanionAppState(
        EMB_DIR,
        memory_db=tmp_path / "web_mem.sqlite",
        owner_pin="106106",
        audit_log_path=tmp_path / "auth_audit.jsonl",
        local_time_hhmm="14:00",
    )
    state.qr = QRProvisioningManager(tmp_path / "web_wifi.json")
    _, state._qr_bmp = state.qr.start_setup_ap()
    srv = CompanionWebServer(state, host="127.0.0.1", port=0)

    try:
        # 1. HTML dashboard + 10 Hz SSE frame + Status JSON + QR PNG
        code, ctype, body = srv.dispatch_http("GET", "/")
        assert code == 200 and "text/html" in ctype and b"Hitmonlee V2" in body

        code, ctype, sse = srv.dispatch_http("GET", "/api/stream")
        assert code == 200 and "text/event-stream" in ctype and sse.startswith(b"data: ")
        sse_obj = json.loads(sse[6:].decode("utf-8"))
        assert len(sse_obj["radar_sectors_16"]) == 16

        code, ctype, png = srv.dispatch_http("GET", "/api/qr.png")
        assert code == 200 and ctype == "image/png" and png[:4] == b"\x89PNG"

        # 2. Unauthenticated owner spoofing MUST return 403!
        c_spoof, _, _ = srv.dispatch_http("POST", "/api/capability", {"name": "privacy_mode", "enabled": True, "caller_role": "owner"})
        assert c_spoof == 403

        # 3. Guest can engage E-STOP (fail-safe) & wave, but gets 403 clearing E-STOP or running hayyaa!
        c_wave, _, b_wave = srv.dispatch_http("POST", "/api/action", {"skill": "wave"})
        assert c_wave == 200 and json.loads(b_wave)["ok"] is True
        c_kick, _, _ = srv.dispatch_http("POST", "/api/action", {"skill": "hayyaa"})
        assert c_kick == 403
        c_estop, _, _ = srv.dispatch_http("POST", "/api/estop", {"active": True})
        assert c_estop == 200
        c_clr_guest, _, _ = srv.dispatch_http("POST", "/api/estop", {"active": False})
        assert c_clr_guest == 403

        # 4. Login with valid PIN -> HMAC Bearer token -> Owner actions succeed!
        c_log, _, b_log = srv.dispatch_http("POST", "/api/auth/login", {"pin": "106106"})
        assert c_log == 200
        tok = json.loads(b_log)["token"]
        owner_hdrs = {"Authorization": f"Bearer {tok}"}

        c_clr, _, b_clr = srv.dispatch_http("POST", "/api/estop", {"active": False}, headers=owner_hdrs)
        assert c_clr == 200 and json.loads(b_clr)["estop_active"] is False

        c_stairs, _, b_stairs = srv.dispatch_http("POST", "/api/action", {"skill": "stairs"}, headers=owner_hdrs)
        assert c_stairs == 200 and json.loads(b_stairs)["dispatch"] == "GATED_NEEDS_GPU_RL"

        # 5. Camera JPEG works when normal, returns 403 when Privacy Mode is enabled!
        c_cam, ctype_cam, jpg = srv.dispatch_http("GET", "/api/camera/cam_eye_left.jpg", headers=owner_hdrs)
        assert c_cam == 200 and ctype_cam == "image/jpeg" and jpg[:2] == b"\xff\xd8"

        c_priv, _, _ = srv.dispatch_http("POST", "/api/capability", {"name": "privacy_mode", "enabled": True}, headers=owner_hdrs)
        assert c_priv == 200
        c_cam_muted, _, _ = srv.dispatch_http("GET", "/api/camera/cam_eye_left.jpg", headers=owner_hdrs)
        assert c_cam_muted == 403

        # 6. Wi-Fi provisioning save (owner only)
        c_wifi, _, b_wifi = srv.dispatch_http("POST", "/api/wifi", {"ssid": "Singapore_5G_Home", "password": "pw"}, headers=owner_hdrs)
        assert c_wifi == 200 and len(json.loads(b_wifi)["profiles"]) == 1
        assert (tmp_path / "auth_audit.jsonl").exists()
    finally:
        state.close()
