"""Layer 4 Sandboxed Internet Research & Companion Tool Registry (`web_tools.py`).

Allows Hitmonlee to answer live questions (Singapore weather, MRT transit status, general web
research, timers) while maintaining strict safety & privacy boundaries:
  - Strict fail-closed default (`allow_sim_mock=False`): refuses network tools whenever
    `l4_live_web_research` is False, `privacy_mode` is True, or connectivity is OFFLINE.
  - Honest `used_live_network`: ONLY True when an actual live network handler executes (NEVER
    faked as True on static offline fallback strings!).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from pokebot_runtime.capabilities import CapabilityRegistry


@dataclass(frozen=True)
class ToolResult:
    tool_name: str
    ok: bool
    used_live_network: bool
    summary_en: str
    summary_zh: str
    data: dict[str, Any]


class WebToolRegistry:
    """Sandboxed Layer 4 tool-calling registry gated by `capabilities.json` and connectivity."""

    def __init__(self, capabilities: CapabilityRegistry) -> None:
        self.capabilities = capabilities
        self._local_timers: list[dict[str, Any]] = []
        self._custom_handlers: dict[str, Callable[[dict[str, Any]], ToolResult]] = {}

    def register_handler(self, name: str, fn: Callable[[dict[str, Any]], ToolResult]) -> None:
        self._custom_handlers[name] = fn

    def call_tool(
        self,
        tool_name: str,
        params: dict[str, Any] | None = None,
        *,
        is_online: bool = True,
        allow_sim_mock: bool = False,
    ) -> ToolResult:
        args = params or {}
        tname = tool_name.lower().strip()

        # Local offline-capable tool: countdown timer (works even in an elevator!)
        if tname == "set_timer":
            mins = float(args.get("minutes", 5.0))
            label = str(args.get("label", "timer"))
            self._local_timers.append({"minutes": mins, "label": label})
            return ToolResult(
                tool_name=tname,
                ok=True,
                used_live_network=False,
                summary_en=f"Timer set for {mins:.0f} min ({label}).",
                summary_zh=f"已设置{mins:.0f}分钟计时器（{label}）。",
                data={"minutes": mins, "label": label},
            )

        # All internet-backed research tools require: !privacy_mode AND (capability+online OR explicit allow_sim_mock)
        if self.capabilities.privacy_mode:
            return ToolResult(
                tool_name=tname,
                ok=False,
                used_live_network=False,
                summary_en="Privacy Mode is active — internet research tools are muted.",
                summary_zh="隐私模式已开启，网络搜索工具已静音。",
                data={"blocked_by": "privacy_mode"},
            )

        live_allowed = self.capabilities.is_enabled("l4_live_web_research") and is_online
        if not live_allowed and not allow_sim_mock:
            return ToolResult(
                tool_name=tname,
                ok=False,
                used_live_network=False,
                summary_en="Offline or `l4_live_web_research` inactive — using onboard knowledge only.",
                summary_zh="当前离线或未开启联网搜索，仅使用本地知识。",
                data={"blocked_by": "offline_or_disabled"},
            )

        if tname in self._custom_handlers:
            if not live_allowed and not allow_sim_mock:
                return ToolResult(tname, False, False, "Blocked (offline/disabled).", "离线或未启用。", {"blocked_by": "offline_or_disabled"})
            return self._custom_handlers[tname](args)

        # Simulated/cached briefing responses honestly report `used_live_network=False` (no live HTTP call made)
        if tname == "weather_singapore":
            return ToolResult(
                tool_name=tname,
                ok=True,
                used_live_network=False,
                summary_en="Singapore forecast (sim-cached): 31 C, 82% RH, passing afternoon showers — anti-fog ready.",
                summary_zh="新加坡天气（本地模拟缓存）：31度，湿度82%，午后有阵雨，防雾模式已就绪。",
                data={"temp_c": 31, "rh_pct": 82, "rain_risk": "moderate", "simulated": True},
            )

        if tname == "mrt_status":
            return ToolResult(
                tool_name=tname,
                ok=True,
                used_live_network=False,
                summary_en="Singapore MRT (sim-cached): North-South, East-West, Downtown & Thomson-East Coast lines running normally.",
                summary_zh="新加坡地铁（本地模拟缓存）：各主要线路运行正常。",
                data={"lines_ok": True, "simulated": True},
            )

        if tname == "web_search":
            q = str(args.get("query", ""))
            return ToolResult(
                tool_name=tname,
                ok=True,
                used_live_network=False,
                summary_en=f"Simulated research summary ready for '{q}' (connect custom HTTP search handler for live web).",
                summary_zh=f"已为你准备关于“{q}”的模拟查询摘要。",
                data={"query": q, "simulated": True},
            )

        return ToolResult(
            tool_name=tname,
            ok=False,
            used_live_network=False,
            summary_en=f"Unknown tool '{tname}'.",
            summary_zh=f"未知工具：{tname}。",
            data={},
        )
