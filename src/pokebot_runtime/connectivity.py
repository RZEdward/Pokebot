"""4-Tier Connectivity Failover Manager (`connectivity.py`).

Manages seamless automatic failover across Hitmonlee V2's 4 physical connectivity tiers:
  1. `WIFI_6E_HOME`       — Intel AX210 apartment Wi-Fi 6E (<5 ms LAN RTX VLA + internet)
  2. `PHONE_HOTSPOT`      — Seamless roaming onto Ross's phone hotspot outdoors
  3. `CELLULAR_5G_SIM`    — Built-in Quectel RM520N-GL 5G SIM + Tailscale VPN (gated by `ops_cellular_5g_modem`)
  4. `OFFLINE_AUTONOMOUS` — 100% onboard Jetson Orin NX L0–L2 + local GGUF/rule fallback (elevators/basements)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from pokebot_runtime.capabilities import CapabilityRegistry


class ConnectivityTier(str, Enum):
    WIFI_6E_HOME = "WIFI_6E_HOME"
    PHONE_HOTSPOT = "PHONE_HOTSPOT"
    CELLULAR_5G_SIM = "CELLULAR_5G_SIM"
    OFFLINE_AUTONOMOUS = "OFFLINE_AUTONOMOUS"


@dataclass(frozen=True)
class LinkProbe:
    home_wifi_rssi_dbm: int | None = -52
    hotspot_rssi_dbm: int | None = None
    cellular_5g_rssi_dbm: int | None = -74
    home_rtx_lan_reachable: bool = True


@dataclass(frozen=True)
class ConnectivityStatus:
    active_tier: ConnectivityTier
    internet_available: bool
    lan_rtx_available: bool
    estimated_latency_ms: float
    interface_label: str
    tailscale_url: str | None


class ConnectivityManager:
    """Evaluates physical link probes and selects the highest-priority valid connectivity tier."""

    def __init__(self, capabilities: CapabilityRegistry, *, hostname: str = "hitmonlee-106") -> None:
        self.capabilities = capabilities
        self.hostname = hostname
        self.last_status: ConnectivityStatus = ConnectivityStatus(
            active_tier=ConnectivityTier.OFFLINE_AUTONOMOUS,
            internet_available=False,
            lan_rtx_available=False,
            estimated_latency_ms=0.0,
            interface_label="onboard_orin_nx",
            tailscale_url=None,
        )

    def evaluate(self, probe: LinkProbe) -> ConnectivityStatus:
        # Privacy mode keeps LAN local-only and suppresses cloud/5G uplinks
        privacy = self.capabilities.privacy_mode

        if probe.home_wifi_rssi_dbm is not None and probe.home_wifi_rssi_dbm > -84:
            st = ConnectivityStatus(
                active_tier=ConnectivityTier.WIFI_6E_HOME,
                internet_available=not privacy,
                lan_rtx_available=bool(probe.home_rtx_lan_reachable and not privacy),
                estimated_latency_ms=3.5,
                interface_label="wlan0 (Intel AX210 Wi-Fi 6E)",
                tailscale_url=f"http://{self.hostname}.local:8765",
            )
        elif probe.hotspot_rssi_dbm is not None and probe.hotspot_rssi_dbm > -86 and not privacy:
            st = ConnectivityStatus(
                active_tier=ConnectivityTier.PHONE_HOTSPOT,
                internet_available=True,
                lan_rtx_available=False,
                estimated_latency_ms=28.0,
                interface_label="wlan0 (Ross iPhone Hotspot)",
                tailscale_url=f"http://{self.hostname}:8765",
            )
        elif (
            probe.cellular_5g_rssi_dbm is not None
            and probe.cellular_5g_rssi_dbm > -105
            and self.capabilities.is_enabled("ops_cellular_5g_modem")
            and not privacy
        ):
            st = ConnectivityStatus(
                active_tier=ConnectivityTier.CELLULAR_5G_SIM,
                internet_available=True,
                lan_rtx_available=False,
                estimated_latency_ms=24.0,
                interface_label="wwan0 (Quectel RM520N-GL 5G SIM)",
                tailscale_url=f"http://{self.hostname}.ts.net:8765",
            )
        else:
            st = ConnectivityStatus(
                active_tier=ConnectivityTier.OFFLINE_AUTONOMOUS,
                internet_available=False,
                lan_rtx_available=False,
                estimated_latency_ms=0.5,
                interface_label="onboard_orin_nx (100% Offline)",
                tailscale_url=None,
            )

        self.last_status = st
        return st
