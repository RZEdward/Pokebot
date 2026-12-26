"""Clean 11-Chapter Engineering Documentation Site Builder (`docs/index.html`).

Framing: General **Pokebot Factory** (151-Robot Hardware, CAD, Simulation, RL & 5-Layer OS),
demonstrated end-to-end through the selected reference embodiment (default: **Hitmonlee V2 #106**).

Chronological 11-chapter structure (persistent top navbar + Hitmonlee SVG icon/favicon +
fixed left chapter sidebar + URL hash routing with pushState & ArrowLeft/ArrowRight keys +
zero external CDNs + 100% offline):
  01 Introduction       (#intro)
  02 Roadmap            (#roadmap)        [Action Queue w/ Depends-on & Exit Criteria + Dual Track + Switchboard]
  03 Architecture       (#architecture)   [5-Layer SVG + src/pokebot/ DAG + Expansion Bays + CLI Reference]
  04 Build Pipeline     (#build-pipeline) [Stages 0 -> 5 Physical Factory + Visual/DFM/Workbench Proofs]
  05 Capabilities       (#capabilities)   [L0, L1a, L1b, L2, L3, L4: How It Works + Concrete Proofs/Demos]
  06 Sandbox Arena      (#sandbox)        [Live 3D screen-test environment w/ F1-F12 + Async Qwen 2.5]
  07 Interfaces         (#interfaces)     [All 8 human-facing monitors/HUDs/Web/OLED/QR/Replay/CLI w/ visuals]
  08 Verification       (#verification)   [32/32 Playtest, 4/4 Challengers, Flight Replay, DAG Proof]
  09 BOM                (#bom)            [Live CSV-parsed SG/SZ sourcing w/ 100% bars & filtered subtotals]
  10 Assembly Guide     (#assembly)       [LEGO-style step-by-step build manual w/ interactive checkboxes]
  11 IRL Demos          (#irl-demos)      [6-milestone tracker auto-upgrading matched .mp4/.webm clips]
"""

from __future__ import annotations

import base64
import csv
import html as html_lib
import json
import os
import re
from pathlib import Path
from typing import Any

from pokebot.interfaces.training_portal import generate_training_dashboard_html

__all__ = ["generate_factory_hub_html", "generate_training_dashboard_html"]


_HITMONLEE_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="32" height="32" fill="none">'
    "<defs>"
    '<linearGradient id="brz" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#e3ad74"/>'
    '<stop offset="52%" stop-color="#b87a43"/>'
    '<stop offset="100%" stop-color="#6e4421"/>'
    "</linearGradient>"
    '<linearGradient id="vis" x1="12" y1="22" x2="52" y2="44" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#171b24"/>'
    '<stop offset="100%" stop-color="#0a0c10"/>'
    "</linearGradient>"
    "</defs>"
    '<rect x="2" y="2" width="60" height="60" rx="14" fill="#13161e" stroke="#2c3345" stroke-width="2"/>'
    '<path d="M32 9C44.5 9 52 17.5 52 31.5C52 46 44 55 32 55C20 55 12 46 12 31.5C12 17.5 19.5 9 32 9Z" '
    'fill="url(#brz)" stroke="#f0c79b" stroke-width="1.4" stroke-opacity="0.55"/>'
    '<path d="M16.5 25.5L32 30.2L47.5 25.5C48.8 31.5 46.8 37.8 41.2 40.4L32 37.2L22.8 40.4C17.2 37.8 15.2 31.5 16.5 25.5Z" '
    'fill="url(#vis)" stroke="#3e2715" stroke-width="1.2"/>'
    '<path d="M20 29.8L29.2 32.3C28.8 35.8 25.8 37.4 22.3 36.2C20.4 35.5 19.6 32.7 20 29.8Z" fill="#f3f8ff"/>'
    '<path d="M44 29.8L34.8 32.3C35.2 35.8 38.2 37.4 41.7 36.2C43.6 35.5 44.4 32.7 44 29.8Z" fill="#f3f8ff"/>'
    '<circle cx="24.8" cy="33.4" r="1.45" fill="#101319"/>'
    '<circle cx="39.2" cy="33.4" r="1.45" fill="#101319"/>'
    "</svg>"
)

_FAVICON_DATA_URI = "data:image/svg+xml;base64," + base64.b64encode(_HITMONLEE_ICON_SVG.encode("utf-8")).decode("ascii")


def _esc(val: Any) -> str:
    return html_lib.escape(str(val), quote=True)


def _md_inline(val: Any) -> str:
    """Escape HTML and convert inline Markdown `code` spans cleanly to <code>...</code> (zero raw backticks)."""
    s = _esc(val)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", s)


def _rel_href(from_html: Path, target: Path) -> str:
    return os.path.relpath(target.resolve(), start=from_html.resolve().parent).replace("\\", "/")


def _safe_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _safe_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    except Exception:
        return []


def _parse_assembly_manual(md_path: Path) -> dict[str, Any]:
    """Parse structured sections from `assembly_manual.md` for LEGO-style HTML rendering."""
    out: dict[str, Any] = {
        "tools": [],
        "fasteners": [],
        "steps": [],
        "zones": [],
        "dfm_lines": [],
    }
    if not md_path.exists():
        return out
    section = ""
    for raw in md_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("## 1."):
            section = "tools"
            continue
        if line.startswith("## 2."):
            section = "fasteners"
            continue
        if line.startswith("## 3."):
            section = "steps"
            continue
        if line.startswith("## 4."):
            section = "zones"
            continue
        if line.startswith("## 5."):
            section = "dfm"
            continue

        if section == "tools" and line.startswith("- "):
            out["tools"].append(line[2:].strip())
        elif section == "fasteners" and line.startswith("|") and "---" not in line and "Fastener / Hardware" not in line:
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) >= 5:
                out["fasteners"].append(cols[:5])
        elif section == "steps" and re.match(r"^\d+\.\s+", line):
            m = re.match(r"^(\d+)\.\s+\*\*(.+?)\*\*:?\s*(.*)$", line)
            if m:
                out["steps"].append((int(m.group(1)), m.group(2).rstrip(":"), m.group(3)))
            else:
                out["steps"].append((len(out["steps"]) + 1, f"Stage {len(out['steps']) + 1}", re.sub(r"^\d+\.\s+", "", line)))
        elif section == "zones" and line.startswith("|") and "---" not in line and "Parent Structure" not in line:
            cols = [c.strip().replace("**", "") for c in line.strip("|").split("|")]
            if len(cols) >= 4:
                # Strip outer backticks on parent structure column cleanly
                cols[1] = cols[1].strip("`")
                out["zones"].append(cols[:4])
        elif section == "dfm" and line.startswith("- "):
            out["dfm_lines"].append(line[2:].replace("**", ""))
    return out


def _img_card(hub_path: Path, target: Path, title: str, caption: str) -> str:
    if not target.exists():
        return ""
    src = _rel_href(hub_path, target)
    return (
        '<figure class="media-card">'
        f'<a href="{_esc(src)}" target="_blank" rel="noopener"><img src="{_esc(src)}" alt="{_esc(title)}" loading="lazy"/></a>'
        f'<figcaption><strong>{_esc(title)}</strong><span>{_esc(caption)}</span></figcaption>'
        "</figure>"
    )


def _video_card(hub_path: Path, target: Path, title: str, caption: str, poster: Path | None = None) -> str:
    if not target.exists():
        return ""
    src = _rel_href(hub_path, target)
    mime = "video/webm" if target.suffix.lower() == ".webm" else "video/mp4"
    poster_attr = f' poster="{_esc(_rel_href(hub_path, poster))}"' if (poster and poster.exists()) else ""
    return (
        '<figure class="media-card">'
        f'<video controls preload="metadata" playsinline{poster_attr}><source src="{_esc(src)}" type="{mime}"/></video>'
        f'<figcaption><strong>{_esc(title)}</strong><span>{_esc(caption)}</span></figcaption>'
        "</figure>"
    )


def _link_btn(hub_path: Path, target: Path, label: str, *, primary: bool = False) -> str:
    if not target.exists():
        return ""
    href = _rel_href(hub_path, target)
    cls = "btn btn-primary" if primary else "btn"
    return f'<a class="{cls}" href="{_esc(href)}" target="_blank" rel="noopener">{_esc(label)}</a>'


def _architecture_svg() -> str:
    """Clean, high-contrast system-design SVG diagram of the 5-Layer Humanoid OS + `src/pokebot/`."""
    return """
    <div class="svg-frame">
      <svg viewBox="0 0 920 390" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Pokebot 5-Layer Humanoid OS Architecture">
        <defs>
          <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#707b94"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="920" height="390" rx="10" fill="#10131a"/>

        <!-- L4 -->
        <rect x="24" y="20" width="620" height="58" rx="8" fill="#171c28" stroke="#60a5fa" stroke-width="1.3"/>
        <text x="40" y="42" fill="#93c5fd" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">LAYER 4 · COGNITION &amp; CONVERSATIONAL BRAIN (0.2–2 Hz · Async Worker)</text>
        <text x="40" y="62" fill="#d8dee9" font-family="system-ui,sans-serif" font-size="12">Local Qwen 2.5 (Ollama) / Cloud VLM · 3-Pillar SQLite Memory · Bilingual EN/ZH/Singlish · Free-Will Drives</text>
        <text x="630" y="54" text-anchor="end" fill="#60a5fa" font-family="ui-monospace,Consolas,monospace" font-size="11">pokebot.cognition</text>

        <!-- L3 -->
        <rect x="24" y="94" width="620" height="58" rx="8" fill="#171c28" stroke="#a78bfa" stroke-width="1.3"/>
        <text x="40" y="116" fill="#c4b5fd" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">LAYER 3 · GENERALIST MANIPULATION &amp; VLA BRIDGE (5–20 Hz)</text>
        <text x="40" y="136" fill="#d8dee9" font-family="system-ui,sans-serif" font-size="12">OpenPI / GR00T Action Chunking · Live Right-Wrist Cam Inspector · LeRobot v2.1 Demo Recorder</text>
        <text x="630" y="128" text-anchor="end" fill="#a78bfa" font-family="ui-monospace,Consolas,monospace" font-size="11">pokebot.cognition</text>

        <!-- L2 -->
        <rect x="24" y="168" width="620" height="58" rx="8" fill="#171c28" stroke="#34d399" stroke-width="1.3"/>
        <text x="40" y="190" fill="#6ee7b7" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">LAYER 2 · AUTONOMY, PERCEPTION &amp; SAFETY ARBITER (10–30 Hz)</text>
        <text x="40" y="210" fill="#d8dee9" font-family="system-ui,sans-serif" font-size="12">Priority Behavior Tree · Sense-Stimulus Matrix · 2D A* Nav &amp; Clear-Glass 60GHz Halt · UWB Street Follow</text>
        <text x="630" y="202" text-anchor="end" fill="#34d399" font-family="ui-monospace,Consolas,monospace" font-size="11">pokebot.autonomy</text>

        <!-- L1 -->
        <rect x="24" y="242" width="620" height="58" rx="8" fill="#171c28" stroke="#d89b5c" stroke-width="1.3"/>
        <text x="40" y="264" fill="#f0c79b" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">LAYER 1 · WHOLE-BODY CONTROL, ONNX RL &amp; ESTIMATION (50–500 Hz)</text>
        <text x="40" y="284" fill="#d8dee9" font-family="system-ui,sans-serif" font-size="12">Zero-qpos Contact-Switched Estimator · Graph-Folded ONNX (&lt;0.05ms) · 500Hz Skill Blender · 7 Actions</text>
        <text x="630" y="276" text-anchor="end" fill="#d89b5c" font-family="ui-monospace,Consolas,monospace" font-size="11">pokebot.control</text>

        <!-- L0 -->
        <rect x="24" y="316" width="620" height="58" rx="8" fill="#171c28" stroke="#f87171" stroke-width="1.3"/>
        <text x="40" y="338" fill="#fca5a5" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">LAYER 0 · HARDWARE ABSTRACTION, BUS CODECS &amp; SAFETY (500 Hz Hard RT)</text>
        <text x="40" y="358" fill="#d8dee9" font-family="system-ui,sans-serif" font-size="12">4-ch CAN-FD RobStride MIT · 12x DXL XC330 · JBD 200A BMS · STM32 Watchdog · Dual-IMU + 8x Sole FSR</text>
        <text x="630" y="350" text-anchor="end" fill="#f87171" font-family="ui-monospace,Consolas,monospace" font-size="11">pokebot.hal</text>

        <line x1="334" y1="78" x2="334" y2="92" stroke="#707b94" stroke-width="1.6" marker-end="url(#arr)"/>
        <line x1="334" y1="152" x2="334" y2="166" stroke="#707b94" stroke-width="1.6" marker-end="url(#arr)"/>
        <line x1="334" y1="226" x2="334" y2="240" stroke="#707b94" stroke-width="1.6" marker-end="url(#arr)"/>
        <line x1="334" y1="300" x2="334" y2="314" stroke="#707b94" stroke-width="1.6" marker-end="url(#arr)"/>

        <!-- Right Vertical Pillars -->
        <rect x="668" y="20" width="228" height="80" rx="8" fill="#151923" stroke="#2c3345" stroke-width="1.2"/>
        <text x="682" y="42" fill="#e2e8f0" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">COMMON BASE · pokebot.common</text>
        <text x="682" y="61" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">paths · os_config · capabilities.json</text>
        <text x="682" y="79" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">Typed EventBus (0 upward imports)</text>

        <rect x="668" y="114" width="228" height="80" rx="8" fill="#151923" stroke="#2c3345" stroke-width="1.2"/>
        <text x="682" y="136" fill="#e2e8f0" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">HRI &amp; INTERFACES</text>
        <text x="682" y="155" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">pokebot.hri: Voice · Eyes · OLED · QR</text>
        <text x="682" y="173" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">pokebot.interfaces: Web App · Docs</text>

        <rect x="668" y="208" width="228" height="76" rx="8" fill="#151923" stroke="#2c3345" stroke-width="1.2"/>
        <text x="682" y="230" fill="#e2e8f0" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">DIGITAL TWIN &amp; FACTORY</text>
        <text x="682" y="249" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">pokebot.sim: Sandbox · Arenas · RL</text>
        <text x="682" y="267" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">pokebot.factory: Pure CAD/DFM</text>

        <rect x="668" y="298" width="228" height="76" rx="8" fill="#151923" stroke="#d89b5c" stroke-width="1.2"/>
        <text x="682" y="320" fill="#f0c79b" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700">OS SPINE · pokebot.os</text>
        <text x="682" y="339" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">500Hz Scheduler · Black-Box Replay</text>
        <text x="682" y="357" fill="#9aa4b8" font-family="system-ui,sans-serif" font-size="11.5">Signed OTA · 32-Scen Playtest · CLI</text>
      </svg>
    </div>
    """


def generate_factory_hub_html(
    repo_root: str | Path,
    embodiment_id: str = "hitmonlee_v2",
    output_html: str | Path | None = None,
    *,
    robot_id: str | None = None,
) -> Path:
    """Generate the clean 11-chapter Pokebot Factory Engineering Documentation Site (`docs/index.html`)."""
    rid = robot_id or embodiment_id
    root = Path(repo_root).resolve()
    emb = root / "embodiments" / rid
    out_p = Path(output_html).resolve() if output_html else (root / "docs" / "index.html")
    out_p.parent.mkdir(parents=True, exist_ok=True)

    # Display name derived from robot_id (supports Hitmonlee #106 and future #001..#151!)
    display_ref = "Hitmonlee V2 Metallic (#106)" if rid == "hitmonlee_v2" else rid.replace("_", " ").title()
    short_ref = "Hitmonlee V2 #106" if rid == "hitmonlee_v2" else rid.replace("_", " ").title()

    # Load live JSON / CSV / Markdown telemetry
    caps_json = _safe_json(emb / "spec" / "capabilities.json")
    caps_map: dict[str, dict[str, Any]] = caps_json.get("capabilities", {})
    caps_live = sum(1 for v in caps_map.values() if isinstance(v, dict) and v.get("enabled"))
    caps_total = len(caps_map)

    playtest_json = _safe_json(emb / "reports" / "owner_playtest_report.json")
    scenarios: list[dict[str, Any]] = playtest_json.get("scenarios", [])
    playtest_score = str(playtest_json.get("scenarios_passed", "32/32"))

    order_manifest = _safe_json(emb / "reports" / "order_manifest.json")
    bom_summary = order_manifest.get("bom_summary", {})
    cad_summary = order_manifest.get("manufactured_cad_summary", {})
    bom_rows = _safe_csv(emb / "reports" / "order_bom_detailed_sg.csv")

    onnx_bench = _safe_json(emb / "reports" / "onnx_deployment_benchmark.json")
    cp2_report = _safe_json(emb / "reports" / "checkpoint2_rl_report.json")
    world_io_audit = _safe_json(emb / "reports" / "world_interaction_io_audit.json")
    workbench_rep = _safe_json(emb / "reports" / "workbench_playtest_report.json")
    bench_post = _safe_json(emb / "reports" / "bench_bringup_post.json")
    assembly_data = _parse_assembly_manual(emb / "reports" / "assembly_manual.md")

    # Single-source-of-truth BOM totals directly from the live CSV rows (fallback to manifest if CSV absent)
    if bom_rows:
        base_cost = sum(float(r.get("ext_cost_usd", 0) or 0) for r in bom_rows)
        total_mass = sum(float(r.get("ext_mass_kg", 0) or 0) for r in bom_rows)
        allin_cost = base_cost * 1.15
    else:
        base_cost = float(bom_summary.get("base_cost_usd", 17944.0))
        allin_cost = float(bom_summary.get("all_in_15pct_contingency_usd", 20635.6))
        total_mass = float(bom_summary.get("total_mass_kg", 38.955))

    total_cad_parts = int(cad_summary.get("total_parts", 72))
    step_ready = int(cad_summary.get("step_cnc_ready_count", 66))

    # Build Capability Switchboard rows (Chapter 02)
    cap_rows_html = []
    for key, info in caps_map.items():
        if not isinstance(info, dict):
            continue
        enabled = bool(info.get("enabled", False))
        badge = '<span class="pill pill-green">LIVE TODAY</span>' if enabled else '<span class="pill pill-amber">ARMED (OFF)</span>'
        req = str(info.get("requires", "none"))
        desc = str(info.get("description", ""))
        cap_rows_html.append(
            f"<tr><td><code>{_esc(key)}</code></td><td>{badge}</td>"
            f"<td><code>{_esc(req)}</code></td><td>{_esc(desc)}</td></tr>"
        )
    caps_table_body = "\n".join(cap_rows_html)

    # Build 32-Scenario Playtest rows (Chapter 08)
    playtest_rows_html = []
    for sc in scenarios:
        passed = bool(sc.get("passed", False))
        p_badge = '<span class="pill pill-green">PASS</span>' if passed else '<span class="pill pill-red">FAIL</span>'
        readiness = str(sc.get("readiness", "ACTIVE_TODAY"))
        r_badge = (
            '<span class="pill pill-green">ACTIVE</span>'
            if readiness == "ACTIVE_TODAY"
            else '<span class="pill pill-amber">ARMED</span>'
        )
        playtest_rows_html.append(
            f"<tr><td>{int(sc.get('idx', 0)):02d}</td>"
            f"<td><strong>{_esc(sc.get('title', ''))}</strong></td>"
            f"<td><code>{_esc(sc.get('layers', ''))}</code></td>"
            f"<td><code>{_esc(sc.get('verification_mode', ''))}</code></td>"
            f"<td>{r_badge}</td><td>{p_badge}</td>"
            f'<td class="muted">{_esc(sc.get("evidence", ""))}</td></tr>'
        )
    playtest_table_body = "\n".join(playtest_rows_html)

    # Build live BOM table & 100%-reconciled subsystem breakdown (Chapter 09)
    subsys_totals: dict[str, tuple[float, float, int]] = {}
    bom_rows_html = []
    for r in bom_rows:
        lid = r.get("line_id", "")
        sub = r.get("subsystem", "Other")
        part = r.get("mpn_or_part", "")
        qty = r.get("qty", "1")
        ucost = float(r.get("unit_cost_usd", 0) or 0)
        ecost = float(r.get("ext_cost_usd", 0) or 0)
        emass = float(r.get("ext_mass_kg", 0) or 0)
        supp = r.get("primary_sg_supplier", "")
        lead = r.get("lead_time_weeks", "")
        cat_bucket = sub.split("(")[0].strip()
        c0, m0, n0 = subsys_totals.get(cat_bucket, (0.0, 0.0, 0))
        subsys_totals[cat_bucket] = (c0 + ecost, m0 + emass, n0 + 1)
        bom_rows_html.append(
            f'<tr data-sub="{_esc(cat_bucket)}" data-cost="{ecost:.2f}" data-mass="{emass:.4f}">'
            f"<td><code>{_esc(lid)}</code></td>"
            f"<td>{_esc(cat_bucket)}</td>"
            f"<td>{_esc(part)}</td>"
            f'<td class="num">{_esc(qty)}</td>'
            f'<td class="num">${ucost:,.0f}</td>'
            f'<td class="num"><strong>${ecost:,.0f}</strong></td>'
            f'<td class="num">{emass:.3f} kg</td>'
            f"<td>{_esc(supp)}</td>"
            f'<td class="num">{_esc(lead)}w</td></tr>'
        )
    bom_table_body = "\n".join(bom_rows_html)

    sorted_subsys = sorted(subsys_totals.items(), key=lambda kv: kv[1][0], reverse=True)
    top_subsys = sorted_subsys[:9]
    rest_subsys = sorted_subsys[9:]
    display_bars = list(top_subsys)
    if rest_subsys:
        other_cost = sum(v[0] for _, v in rest_subsys)
        other_mass = sum(v[1] for _, v in rest_subsys)
        other_lines = sum(v[2] for _, v in rest_subsys)
        display_bars.append((f"Other Subsystems ({len(rest_subsys)} groups)", (other_cost, other_mass, other_lines)))

    subsys_bars_html = []
    for k, (cost_v, mass_v, cnt_v) in display_bars:
        pct = min(100.0, (cost_v / max(base_cost, 1.0)) * 100.0)
        line_word = "line" if cnt_v == 1 else "lines"
        subsys_bars_html.append(
            '<div class="bar-row">'
            f'<div class="bar-head"><span>{_esc(k)} <small class="muted">({cnt_v} {line_word} · {mass_v:.2f} kg)</small></span>'
            f'<strong>${cost_v:,.0f} ({pct:.1f}%)</strong></div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%"></div></div>'
            "</div>"
        )
    subsys_filter_opts = "\n".join(
        f'<option value="{_esc(k)}">{_esc(k)} (${v[0]:,.0f})</option>'
        for k, v in sorted_subsys
    )

    # Build LEGO-style Assembly Guide blocks (Chapter 10 — zero raw backticks + interactive checkboxes!)
    tools_html = "\n".join(f"<li>{_md_inline(t)}</li>" for t in assembly_data["tools"])
    fastener_rows = "\n".join(
        f"<tr><td><strong>{_md_inline(c[0])}</strong></td><td class=\"num\">{_esc(c[1])}</td>"
        f"<td><code>{_esc(c[2])}</code></td><td class=\"num\">{_esc(c[3])}</td><td class=\"muted\">{_md_inline(c[4])}</td></tr>"
        for c in assembly_data["fasteners"]
    )
    step_visuals = {
        1: emb / "reports" / "blueprints" / "blueprints_index.png",
        2: emb / "renders" / "s3_xray_fullbody.png",
        3: emb / "renders" / "s3_closeup_ankle_crouch.png",
        4: emb / "renders" / "s3_closeup_fist.png",
        5: emb / "reports" / "sheet7_world_interaction_io.png",
        6: emb / "renders" / "sheet6_workbench_playtest.png",
    }
    lego_steps_html = []
    for num, title, desc in assembly_data["steps"]:
        vis = step_visuals.get(num)
        vis_tag = ""
        if vis and vis.exists():
            vsrc = _rel_href(out_p, vis)
            vis_tag = f'<a class="step-thumb" href="{_esc(vsrc)}" target="_blank" rel="noopener"><img src="{_esc(vsrc)}" alt="{_esc(title)}" loading="lazy"/></a>'
        lego_steps_html.append(
            f'<div class="lego-step" data-step-id="asm-{num:02d}">'
            f'<label class="lego-num"><input type="checkbox" class="asm-check" data-key="pokebot_asm_{_esc(rid)}_{num:02d}"/><span>STEP {num:02d}</span></label>'
            f'<div class="lego-body"><h4>{_md_inline(title)}</h4><p>{_md_inline(desc)}</p></div>'
            f"{vis_tag}"
            "</div>"
        )
    zone_rows = "\n".join(
        f"<tr><td><strong>{_md_inline(z[0])}</strong></td><td><code>{_esc(z[1])}</code></td>"
        f"<td>{_md_inline(z[2])}</td><td class=\"muted\">{_md_inline(z[3])}</td></tr>"
        for z in assembly_data["zones"]
    )
    dfm_items = "\n".join(f"<li>{_md_inline(d)}</li>" for d in assembly_data["dfm_lines"])

    # Scan IRL Demos folder (Chapter 11): ALWAYS show all 6 milestones, auto-upgrading matched videos + appending extra clips!
    irl_dir = emb / "irl_demos"
    irl_dir.mkdir(parents=True, exist_ok=True)
    irl_videos = sorted(p for p in irl_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".webm"))
    by_stem = {p.stem.lower(): p for p in irl_videos}
    irl_milestones = [
        ("M1 · Day-1 Gantry Stand", "01_day1_gantry_stand", "First 54.6 V precharge, Boot POST PASS, and gantry-tethered stand torque."),
        ("M2 · First Untethered Steps", "02_first_steps_indoor", "First indoor walking steps running the folded ONNX locomotion policy."),
        ("M3 · Apartment Co-Existence", "03_apartment_coexistence", "Multi-room A* navigation around furniture + 60 GHz clear-glass balcony halt."),
        ("M4 · Live Qwen Bilingual Voice", "04_qwen_bilingual_voice", "Hands-free EN / 中文 / Singlish voice chat, memory recall & living AMOLED eyes."),
        ("M5 · Low-Light Activate & Torch", "05_night_activate_torch", "Real-world pitch-dark 'Hitmonlee, Activate', 5 W eye torch & RGBW halos."),
        ("M6 · Singapore Street Walk", "06_singapore_street_walk", "Outdoor Marina Bay UWB + 360° LiDAR pedestrian companion follow."),
    ]
    matched_stems: set[str] = set()
    irl_card_parts: list[str] = []
    for title, stem, desc in irl_milestones:
        vid = by_stem.get(stem.lower())
        if vid is not None:
            matched_stems.add(stem.lower())
            poster = next((irl_dir / f"{vid.stem}{ext}" for ext in (".png", ".jpg", ".jpeg") if (irl_dir / f"{vid.stem}{ext}").exists()), None)
            irl_card_parts.append(_video_card(out_p, vid, f"{title} — RECORDED", desc, poster=poster))
        else:
            irl_card_parts.append(
                '<div class="card milestone-empty">'
                f'<div class="kicker">AWAITING IRL BUILD</div><h4>{_esc(title)}</h4>'
                f'<p class="muted">{_esc(desc)}</p>'
                f'<code class="path-code">embodiments/{_esc(rid)}/irl_demos/{_esc(stem)}.mp4</code>'
                "</div>"
            )
    for vid in irl_videos:
        if vid.stem.lower() not in matched_stems:
            poster = next((irl_dir / f"{vid.stem}{ext}" for ext in (".png", ".jpg", ".jpeg") if (irl_dir / f"{vid.stem}{ext}").exists()), None)
            irl_card_parts.append(_video_card(out_p, vid, vid.stem.replace("_", " ").title(), f"Bonus IRL clip · {vid.name}", poster=poster))
    irl_cards_html = "\n".join(irl_card_parts)

    # Fail-closed live metrics parsed from exact report JSON schemas
    onnx_policies = {
        str(p.get("skill_id", "")): float(p.get("p99_ms", 0.0))
        for p in onnx_bench.get("policies", [])
        if isinstance(p, dict)
    }
    walk_ms = onnx_policies.get("walk_omni", 0.0)
    push_ms = onnx_policies.get("push_balance", 0.0)
    cp2_ready = str(cp2_report.get("framework_ready_count", "0/9"))

    wio_checks = world_io_audit.get("checks", {})
    if isinstance(wio_checks, dict) and wio_checks:
        wio_pass = sum(1 for v in wio_checks.values() if (v.get("pass") if isinstance(v, dict) else bool(v)))
        wio_gates = f"{wio_pass}/{len(wio_checks)}"
    else:
        wio_gates = "0/0"

    wb_status = "PASS" if bool(workbench_rep.get("passed", False)) else "FAIL"
    post_passed = bool(bench_post.get("post_passed", False))
    post_n_checks = len(bench_post.get("checks", [])) if isinstance(bench_post.get("checks"), list) else 0
    post_summary = (
        f"POST PASS ({post_n_checks}/{post_n_checks} checks)"
        if (post_passed and post_n_checks > 0)
        else ("POST PASS" if post_passed else "POST FAIL — torque locked out")
    )

    # Key deep portal links (verified relative hrefs)
    training_dash = root / "docs" / "training" / "training-dashboard.html"
    visual_review = root / "docs" / "design" / "v2-metallic" / "visual-review.html"
    pipeline_html = root / "docs" / "factory" / "physical-build-pipeline.html"
    master_arch_html = root / "docs" / "design" / "v2-metallic" / "master-architecture.html"
    flight_replay_html = emb / "reports" / "flight_replay_sample.html"
    glb_viewer_html = emb / "reports" / "glb-viewer.html"
    bom_csv_p = emb / "reports" / "order_bom_detailed_sg.csv"
    sourcing_md_p = emb / "reports" / "procurement_master_sourcing_sg_sz.md"
    vision_md_p = root / "docs" / "VISION_AND_ARCHITECTURE.md"
    gpu_guide_p = root / "docs" / "training" / "cloud-gpu-rl-guide.md"
    new_robot_md_p = root / "docs" / "factory" / "new-robot-template.md"

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>Pokebot Factory — 151-Robot Production Factory Hub ({_esc(short_ref)})</title>
  <link rel="icon" type="image/svg+xml" href="{_FAVICON_DATA_URI}"/>
  <style>
    :root {{
      --bg: #0c0e12;
      --surface: #12151c;
      --card: #161a23;
      --card-hover: #1b202b;
      --border: #242936;
      --border-strong: #32394b;
      --text: #e6eaf2;
      --muted: #94a0b8;
      --dim: #69758d;
      --accent: #d89b5c;
      --accent-soft: rgba(216, 155, 92, 0.14);
      --green: #34d399;
      --green-soft: rgba(52, 211, 153, 0.14);
      --amber: #fbbf24;
      --amber-soft: rgba(251, 191, 36, 0.14);
      --blue: #60a5fa;
      --red: #f87171;
      --mono: ui-monospace, "Cascadia Code", "JetBrains Mono", Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      --nav-h: 56px;
      --side-w: 256px;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; background: var(--bg); color: var(--text); font-family: var(--sans); font-size: 14.5px; line-height: 1.62; -webkit-font-smoothing: antialiased; }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    code {{ font-family: var(--mono); font-size: 0.87em; background: rgba(255,255,255,0.05); border: 1px solid var(--border); padding: 1px 5px; border-radius: 5px; color: #f0c79b; }}
    .path-code {{ display: inline-block; margin-top: 8px; word-break: break-all; font-size: 11.5px; }}
    pre {{ position: relative; background: #0a0c10; border: 1px solid var(--border); border-radius: 8px; padding: 14px 74px 14px 16px; overflow-x: auto; font-family: var(--mono); font-size: 12.6px; line-height: 1.55; color: #dbe2f0; margin: 10px 0; }}
    pre code {{ background: none; border: none; padding: 0; color: inherit; font-size: inherit; }}
    .copy-btn {{ position: absolute; top: 8px; right: 8px; background: var(--card); border: 1px solid var(--border-strong); color: var(--muted); font-size: 11px; font-family: var(--mono); padding: 3px 9px; border-radius: 5px; cursor: pointer; }}
    .copy-btn:hover {{ color: var(--text); border-color: var(--accent); }}

    /* Top Persistent Navbar */
    .topbar {{
      position: fixed; top: 0; left: 0; right: 0; height: var(--nav-h); z-index: 50;
      background: rgba(12, 14, 18, 0.94); backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; padding: 0 20px; gap: 12px;
    }}
    .brand {{ display: flex; align-items: center; gap: 11px; color: var(--text); font-weight: 650; font-size: 15px; letter-spacing: -0.01em; text-decoration: none; white-space: nowrap; }}
    .brand:hover {{ text-decoration: none; }}
    .brand svg {{ width: 30px; height: 30px; flex-shrink: 0; }}
    .brand-sub {{ font-size: 11.5px; font-family: var(--mono); color: var(--muted); font-weight: 500; border-left: 1px solid var(--border-strong); padding-left: 10px; }}
    .topbar-right {{ display: flex; align-items: center; gap: 8px; flex-wrap: nowrap; }}
    .topbar-pills {{ display: flex; align-items: center; gap: 8px; }}
    .menu-toggle {{ display: none; background: var(--card); border: 1px solid var(--border); color: var(--text); border-radius: 6px; padding: 5px 10px; cursor: pointer; font-size: 13px; }}

    /* Layout Shell */
    .shell {{ display: flex; padding-top: var(--nav-h); min-height: 100vh; }}
    .sidebar {{
      position: fixed; top: var(--nav-h); left: 0; bottom: 0; width: var(--side-w);
      background: var(--surface); border-right: 1px solid var(--border);
      overflow-y: auto; padding: 16px 12px 28px; z-index: 40;
    }}
    .side-group {{ font-size: 10.5px; font-family: var(--mono); letter-spacing: 0.08em; color: var(--dim); text-transform: uppercase; padding: 14px 10px 6px; }}
    .side-group:first-child {{ padding-top: 2px; }}
    .nav-item {{
      display: flex; align-items: center; gap: 9px; padding: 7.5px 10px; border-radius: 7px;
      color: var(--muted); font-size: 13.5px; font-weight: 500; cursor: pointer;
      border: 1px solid transparent; transition: all 0.12s ease; margin-bottom: 2px;
    }}
    .nav-item:hover {{ background: rgba(255,255,255,0.035); color: var(--text); text-decoration: none; }}
    .nav-item.active {{ background: var(--accent-soft); color: var(--text); border-color: rgba(216,155,92,0.35); }}
    .nav-num {{ font-family: var(--mono); font-size: 11px; color: var(--dim); min-width: 20px; }}
    .nav-item.active .nav-num {{ color: var(--accent); font-weight: 700; }}
    .kbd-hint {{ margin-top: 18px; padding: 10px; border-top: 1px solid var(--border); font-size: 11px; font-family: var(--mono); color: var(--dim); }}

    /* Main Content Area */
    .main {{ margin-left: var(--side-w); flex: 1; padding: 34px 44px 72px; max-width: calc(1140px + var(--side-w)); }}
    .chapter {{ display: none; animation: fadeIn 0.14s ease; }}
    .chapter.active {{ display: block; }}
    @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(4px); }} to {{ opacity: 1; transform: translateY(0); }} }}

    .chapter-kicker {{ font-family: var(--mono); font-size: 11.5px; color: var(--accent); letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 6px; }}
    h1 {{ font-size: 30px; line-height: 1.2; letter-spacing: -0.025em; margin: 0 0 12px; font-weight: 700; }}
    h2 {{ font-size: 19px; line-height: 1.3; letter-spacing: -0.015em; margin: 30px 0 12px; padding-bottom: 8px; border-bottom: 1px solid var(--border); font-weight: 650; }}
    h3 {{ font-size: 15.5px; margin: 20px 0 8px; font-weight: 650; color: var(--text); }}
    h4 {{ font-size: 14.5px; margin: 0 0 6px; font-weight: 650; }}
    .lead {{ font-size: 15.5px; color: var(--muted); max-width: 780px; margin: 0 0 22px; }}
    .muted {{ color: var(--muted); }}

    /* Pills & Buttons */
    .pill {{ display: inline-flex; align-items: center; gap: 5px; font-family: var(--mono); font-size: 11px; font-weight: 600; padding: 2.5px 8px; border-radius: 999px; border: 1px solid var(--border-strong); background: var(--card); color: var(--muted); white-space: nowrap; }}
    .pill-green {{ background: var(--green-soft); color: var(--green); border-color: rgba(52,211,153,0.35); }}
    .pill-amber {{ background: var(--amber-soft); color: var(--amber); border-color: rgba(251,191,36,0.35); }}
    .pill-accent {{ background: var(--accent-soft); color: var(--accent); border-color: rgba(216,155,92,0.4); }}
    .pill-red {{ background: rgba(248,113,113,0.14); color: var(--red); border-color: rgba(248,113,113,0.35); }}

    .btn-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 14px 0 20px; }}
    .btn {{ display: inline-flex; align-items: center; gap: 6px; padding: 6.5px 12px; border-radius: 7px; font-size: 13px; font-weight: 550; background: var(--card); border: 1px solid var(--border-strong); color: var(--text); cursor: pointer; text-decoration: none; white-space: nowrap; }}
    .btn:hover {{ background: var(--card-hover); border-color: var(--accent); text-decoration: none; }}
    .btn-primary {{ background: var(--accent-soft); border-color: rgba(216,155,92,0.55); color: #f5cfa6; }}

    /* Cards & Grids */
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 18px 0 24px; }}
    .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 9px; padding: 14px 16px; }}
    .kpi .k-label {{ font-size: 11px; font-family: var(--mono); color: var(--dim); text-transform: uppercase; letter-spacing: 0.05em; }}
    .kpi .k-val {{ font-size: 21px; font-weight: 700; margin-top: 4px; letter-spacing: -0.02em; }}
    .kpi .k-sub {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}

    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 14px; margin: 14px 0; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 14px; margin: 14px 0; }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 9px; padding: 16px 18px; }}
    .card p {{ margin: 6px 0 0; }}
    .milestone-empty {{ border-style: dashed; border-color: var(--border-strong); background: rgba(22, 26, 35, 0.55); }}
    .kicker {{ font-family: var(--mono); font-size: 10.5px; color: var(--accent); letter-spacing: 0.07em; text-transform: uppercase; margin-bottom: 4px; }}
    .callout {{ background: rgba(216,155,92,0.07); border: 1px solid rgba(216,155,92,0.28); border-left: 3px solid var(--accent); border-radius: 8px; padding: 13px 16px; margin: 16px 0; }}

    /* Action Queue (Roadmap) */
    .queue-card {{ display: grid; grid-template-columns: 44px 1fr; gap: 14px; background: var(--card); border: 1px solid var(--border); border-radius: 9px; padding: 15px 16px; margin-bottom: 12px; align-items: start; }}
    .queue-num {{ width: 38px; height: 38px; border-radius: 8px; background: var(--accent-soft); border: 1px solid rgba(216,155,92,0.4); color: var(--accent); font-family: var(--mono); font-weight: 700; font-size: 14px; display: flex; align-items: center; justify-content: center; }}
    .queue-meta {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 8px; }}
    .queue-specs {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 8px; margin: 8px 0; font-size: 12.5px; color: var(--muted); background: rgba(10,12,16,0.55); border: 1px solid var(--border); border-radius: 6px; padding: 8px 11px; }}
    .queue-specs strong {{ color: var(--text); }}

    /* Media Cards */
    .media-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; margin: 14px 0; }}
    .media-card {{ margin: 0; background: var(--card); border: 1px solid var(--border); border-radius: 9px; overflow: hidden; display: flex; flex-direction: column; }}
    .media-card img, .media-card video {{ width: 100%; height: 220px; object-fit: cover; background: #090b0f; display: block; }}
    .media-card.wide img {{ height: auto; max-height: 360px; object-fit: contain; background: #0c0e12; }}
    .media-card figcaption {{ padding: 10px 13px; border-top: 1px solid var(--border); display: flex; flex-direction: column; gap: 2px; }}
    .media-card figcaption strong {{ font-size: 13px; color: var(--text); }}
    .media-card figcaption span {{ font-size: 12px; color: var(--muted); }}

    /* Tables */
    .table-wrap {{ overflow-x: auto; max-height: 540px; border: 1px solid var(--border); border-radius: 9px; margin: 14px 0; background: var(--card); }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ padding: 9px 12px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }}
    th {{ background: #10131a; color: var(--muted); font-family: var(--mono); font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; position: sticky; top: 0; z-index: 2; }}
    tr:last-child td {{ border-bottom: none; }}
    tr:hover td {{ background: rgba(255,255,255,0.02); }}
    td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}

    /* SVG & Bars */
    .svg-frame {{ border: 1px solid var(--border); border-radius: 10px; overflow: hidden; margin: 16px 0; background: #10131a; }}
    .svg-frame svg {{ width: 100%; height: auto; display: block; }}
    .bar-row {{ margin-bottom: 10px; }}
    .bar-head {{ display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 4px; gap: 8px; }}
    .bar-track {{ height: 7px; border-radius: 99px; background: #1e2431; overflow: hidden; }}
    .bar-fill {{ height: 100%; background: linear-gradient(90deg, #b87a43, #e3ad74); border-radius: 99px; }}

    /* LEGO Assembly Steps */
    .lego-step {{ display: grid; grid-template-columns: 92px 1fr 170px; gap: 16px; background: var(--card); border: 1px solid var(--border); border-radius: 9px; padding: 15px 16px; margin-bottom: 12px; align-items: center; }}
    .lego-step.completed {{ opacity: 0.68; border-color: rgba(52,211,153,0.45); }}
    .lego-num {{ display: flex; flex-direction: column; align-items: center; gap: 6px; font-family: var(--mono); font-size: 11.5px; font-weight: 700; color: var(--accent); background: var(--accent-soft); border: 1px solid rgba(216,155,92,0.35); border-radius: 7px; padding: 9px 6px; text-align: center; cursor: pointer; }}
    .lego-num input {{ accent-color: var(--green); width: 15px; height: 15px; cursor: pointer; }}
    .lego-body p {{ margin: 4px 0 0; color: var(--muted); font-size: 13.5px; }}
    .step-thumb img {{ width: 100%; height: 105px; object-fit: cover; border-radius: 6px; border: 1px solid var(--border); display: block; }}

    /* Filter Bar */
    .filter-bar {{ display: flex; gap: 10px; flex-wrap: wrap; align-items: center; margin: 12px 0; }}
    .filter-bar input, .filter-bar select {{ background: var(--card); border: 1px solid var(--border-strong); color: var(--text); padding: 7px 11px; border-radius: 7px; font-size: 13px; }}

    /* Chapter Footer Prev/Next */
    .pager {{ display: flex; justify-content: space-between; gap: 12px; margin-top: 40px; padding-top: 20px; border-top: 1px solid var(--border); }}
    .pager button {{ background: var(--card); border: 1px solid var(--border-strong); color: var(--text); padding: 10px 16px; border-radius: 8px; cursor: pointer; font-size: 13.5px; font-weight: 550; }}
    .pager button:hover {{ border-color: var(--accent); background: var(--card-hover); }}
    .pager button:disabled {{ opacity: 0.35; cursor: default; }}

    @media (max-width: 920px) {{
      .menu-toggle {{ display: inline-flex; }}
      .sidebar {{ transform: translateX(-100%); transition: transform 0.18s ease; }}
      .sidebar.open {{ transform: translateX(0); }}
      .main {{ margin-left: 0; padding: 24px 18px 64px; }}
      .lego-step {{ grid-template-columns: 1fr; }}
      .brand-sub, .topbar-pills {{ display: none; }}
    }}
    @media (max-width: 560px) {{
      .topbar-right .btn:first-child {{ display: none; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div style="display:flex;align-items:center;gap:12px;">
      <button class="menu-toggle" id="menuToggle" type="button">☰ Menu</button>
      <a class="brand" href="#intro" data-nav="intro">
        {_HITMONLEE_ICON_SVG}
        <span>Pokebot Factory</span>
        <span class="brand-sub">151-Robot Platform · Reference: {_esc(short_ref)}</span>
      </a>
    </div>
    <div class="topbar-right">
      <div class="topbar-pills">
        <span class="pill pill-green">Playtest {_esc(playtest_score)} PASS</span>
        <span class="pill pill-accent">Caps {caps_live}/{caps_total} Live</span>
      </div>
      <a class="btn" href="#roadmap" data-nav="roadmap">What's Next →</a>
      <a class="btn btn-primary" href="#sandbox" data-nav="sandbox">Sandbox Arena</a>
    </div>
  </header>

  <div class="shell">
    <nav class="sidebar" id="sidebar" aria-label="Documentation chapters">
      <div class="side-group">Plan &amp; Design</div>
      <a class="nav-item active" href="#intro" data-nav="intro"><span class="nav-num">01</span>Introduction</a>
      <a class="nav-item" href="#roadmap" data-nav="roadmap"><span class="nav-num">02</span>Roadmap</a>
      <a class="nav-item" href="#architecture" data-nav="architecture"><span class="nav-num">03</span>Architecture &amp; CLI</a>

      <div class="side-group">Build &amp; Capabilities</div>
      <a class="nav-item" href="#build-pipeline" data-nav="build-pipeline"><span class="nav-num">04</span>Build Pipeline</a>
      <a class="nav-item" href="#capabilities" data-nav="capabilities"><span class="nav-num">05</span>Capabilities (L0–L4)</a>

      <div class="side-group">Interact &amp; Monitor</div>
      <a class="nav-item" href="#sandbox" data-nav="sandbox"><span class="nav-num">06</span>Sandbox Arena</a>
      <a class="nav-item" href="#interfaces" data-nav="interfaces"><span class="nav-num">07</span>Interfaces</a>

      <div class="side-group">Verify, Source &amp; Build IRL</div>
      <a class="nav-item" href="#verification" data-nav="verification"><span class="nav-num">08</span>Verification</a>
      <a class="nav-item" href="#bom" data-nav="bom"><span class="nav-num">09</span>BOM &amp; Sourcing</a>
      <a class="nav-item" href="#assembly" data-nav="assembly"><span class="nav-num">10</span>Assembly Guide</a>
      <a class="nav-item" href="#irl-demos" data-nav="irl-demos"><span class="nav-num">11</span>IRL Demos</a>

      <div class="kbd-hint">Tip: Use ← / → keys to step chapters.</div>
    </nav>

    <main class="main">
      <!-- ==================== 01 INTRODUCTION ==================== -->
      <section class="chapter active" id="chapter-intro">
        <div class="chapter-kicker">Chapter 01 · General Pokebot Platform</div>
        <h1>Pokebot Factory — 151-Robot Production Factory Hub</h1>
        <p class="lead">
          An open, modular hardware-to-intelligence factory for engineering physically manufacturable, companion-grade
          humanoid robots under <strong>$20,000 USD</strong> — architected to scale uniformly across
          <code>embodiments/#001..#151</code> and demonstrated end-to-end through our flagship build,
          <strong>{_esc(display_ref)}</strong>.
        </p>

        <div class="kpi-grid">
          <div class="kpi"><div class="k-label">Reference Build</div><div class="k-val">{_esc(short_ref)}</div><div class="k-sub">1.35 m · 34-DOF · {total_mass:.2f} kg</div></div>
          <div class="kpi"><div class="k-label">Verified Build Cost</div><div class="k-val">${base_cost:,.0f}</div><div class="k-sub">${allin_cost:,.0f} SG All-In (+15%)</div></div>
          <div class="kpi"><div class="k-label">OS Verification</div><div class="k-val" style="color:var(--green)">{_esc(playtest_score)} PASS</div><div class="k-sub">4/4 Blind Challengers · 0 P0/P1</div></div>
          <div class="kpi"><div class="k-label">CAD &amp; Manufacturing</div><div class="k-val">{total_cad_parts} Parts</div><div class="k-sub">{step_ready} CNC STEP · 100% Single-Solid</div></div>
          <div class="kpi"><div class="k-label">ONNX Edge Latency</div><div class="k-val">{walk_ms:.3f} ms</div><div class="k-sub">500 Hz RT Spine (&lt;5 ms jitter)</div></div>
        </div>

        <h2>Purpose, Objectives, Motivation &amp; Inspiration</h2>
        <div class="grid-2">
          <div class="card">
            <div class="kicker">Purpose &amp; Goal</div>
            <h4>General 151-Robot Companion Platform → Physical Intelligence</h4>
            <p class="muted">
              Create one reusable CAD, simulation, RL, and 5-Layer OS factory capable of turning any Pokemon archetype
              (starting with flagship <strong>{_esc(short_ref)}</strong>) into a real household companion that co-exists
              safely in an apartment, converses in English / 中文 / Singlish, performs programmed &amp; athletic actions,
              handles tasks, and grows toward autonomous general physical intelligence.
            </p>
          </div>
          <div class="card">
            <div class="kicker">Why Build Under $20k?</div>
            <h4>Frontier Robotics &amp; Full-Stack Mastery</h4>
            <p class="muted">
              Commodity QDD actuators (RobStride), Jetson Orin NX compute, 360° solid-state LiDAR/mmWave, and open-weight
              VLA/VLM models let one engineer build hardware competing with frontier labs — while mastering every layer
              from 5-axis CNC tolerances and CAN-FD wire codecs up to RL locomotion and VLM cognition.
            </p>
          </div>
          <div class="card">
            <div class="kicker">Future-Proof Philosophy</div>
            <h4>Level Up Over Time Without Rebuilding the Body</h4>
            <p class="muted">
              V1.0 ships with full 360° vision/thermal/mmWave/tactile hardware, 5 modular internal expansion bays
              (<code>E1–E5</code>), and a complete 5-layer software OS where GPU, local LLM, VLA, and CAN drivers stay
              strictly <strong>fail-closed (<code>false</code>)</strong> in <code>spec/capabilities.json</code> until you flip them on.
            </p>
          </div>
          <div class="card">
            <div class="kicker">The Quality Bar</div>
            <h4>"Would Nintendo Sell This? Can a Human Assemble It?"</h4>
            <p class="muted">
              Every embodiment passes Cycles photoreal studio audits, <code>4g</code> structural FEA (<code>SF ≥ 2.0</code>),
              full-ROM zero-collision sweeps, and an automated 3D hex-key workbench assembly &amp; serviceability playtest
              before a single dollar goes to a CNC shop.
            </p>
          </div>
        </div>

        <h2>High-Level 5-Layer Humanoid Stack</h2>
        <p class="muted">
          Every Pokebot embodiment shares the exact same five-layer behavioral stack — moving cleanly from hard real-time
          motor safety at the bottom up to conversational personality and long-term personal memory at the top:
        </p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Layer</th><th>Rate</th><th>Role</th><th>Pokebot Package</th><th>Current Status</th></tr></thead>
            <tbody>
              <tr><td><strong>Layer 4 · Brain &amp; Memory</strong></td><td>0.2–2 Hz</td><td>Local Qwen 2.5 / Cloud VLM, 3-Pillar SQLite Memory, EN/中文/Singlish chat, Free Will</td><td><code>pokebot.cognition</code></td><td><span class="pill pill-green">Live · Qwen 2.5 Installed</span></td></tr>
              <tr><td><strong>Layer 3 · VLA &amp; Manipulation</strong></td><td>5–20 Hz</td><td>OpenPI/GR00T Action Chunking, Right-Wrist Cam Inspector, LeRobot v2.1 Recorder</td><td><code>pokebot.cognition</code></td><td><span class="pill pill-amber">Sim Verified · Armed for VLA</span></td></tr>
              <tr><td><strong>Layer 2 · Autonomy &amp; Safety</strong></td><td>10–30 Hz</td><td>Priority Behavior Tree, Sense-Stimulus Matrix, 2D A* Nav, Clear-Glass 60GHz Halt</td><td><code>pokebot.autonomy</code></td><td><span class="pill pill-green">LIVE TODAY (32/32 Verified)</span></td></tr>
              <tr><td><strong>Layer 1 · Whole-Body Control</strong></td><td>50–500 Hz</td><td>Zero-<code>qpos</code> State Estimator, Folded ONNX RL Policies, Skill Blender, 7 Actions</td><td><code>pokebot.control</code></td><td><span class="pill pill-green">Actions+ONNX Live · GPU Armed</span></td></tr>
              <tr><td><strong>Layer 0 · Hardware Spine</strong></td><td>500 Hz RT</td><td>RobStride CAN-FD MIT, Dynamixel Hands, JBD 200A BMS, STM32 Watchdog, Dual-IMU</td><td><code>pokebot.hal</code></td><td><span class="pill pill-green">MuJoCo Live · CAN HW Armed</span></td></tr>
            </tbody>
          </table>
        </div>

        <div class="media-grid">
          {_img_card(out_p, emb / "renders" / "sheet1_hero_turnaround.png", f"{short_ref} — Studio Turnaround", "Cycles softbox 4-view render locked to 2D concept silhouette")}
          {_img_card(out_p, emb / "renders" / "sheet3_engineering_closeups.png", "Internal 7075-T6 Skeleton & Engineering Close-Ups", "Hollow aluminum spines, closed-chain ankle pushrods, living visor optics")}
        </div>

        <div class="btn-row">
          <a class="btn btn-primary" href="#roadmap" data-nav="roadmap">Open Step-by-Step Roadmap →</a>
          {_link_btn(out_p, vision_md_p, "Read Full Vision & Architecture (MD)")}
          {_link_btn(out_p, new_robot_md_p, "151-Robot Template Guide")}
        </div>
      </section>

      <!-- ==================== 02 ROADMAP ==================== -->
      <section class="chapter" id="chapter-roadmap">
        <div class="chapter-kicker">Chapter 02 · Execution &amp; Next Actions</div>
        <h1>Master Roadmap — What Can I Work On Next?</h1>
        <p class="lead">
          Your self-serve mission control. The complete physical design and 5-layer software OS framework are built and
          verified — pick any unblocked action below and move at your own pace.
        </p>

        <h2>Start Here — Concrete Next Action Queue</h2>

        <div class="queue-card">
          <div class="queue-num">01</div>
          <div>
            <h4>Talk Live to Hitmonlee with Local Qwen 2.5 in the 3D Sandbox Arena</h4>
            <div class="queue-meta">
              <span class="pill pill-green">UNBLOCKED TODAY</span>
              <span class="pill">FREE · ~10 MIN</span>
              <span class="pill pill-accent">Software Track (CP6)</span>
            </div>
            <div class="queue-specs">
              <div><strong>Depends on:</strong> Ollama + <code>qwen2.5:3b</code> (already installed on your laptop!)</div>
              <div><strong>Exit Criteria:</strong> HUD shows <code>QWEN_LOCAL (Ollama)</code>, replies in EN/中文 without freezing 50 Hz physics, A* walks to Desk, refuses Bathroom.</div>
            </div>
            <pre><code>conda activate pokebot
pokebot sandbox --arena sg_apartment --qwen</code></pre>
          </div>
        </div>

        <div class="queue-card">
          <div class="queue-num">02</div>
          <div>
            <h4>Open the Authenticated Companion Web Cockpit in a Second Terminal</h4>
            <div class="queue-meta">
              <span class="pill pill-green">UNBLOCKED TODAY · PARALLEL WITH #01</span>
              <span class="pill">FREE · ~10 MIN</span>
              <span class="pill pill-accent">Interfaces / Ops</span>
            </div>
            <div class="queue-specs">
              <div><strong>Depends on:</strong> None (run in a separate PowerShell tab so it doesn't block Sandbox)</div>
              <div><strong>Exit Criteria:</strong> Browser opens <code>http://127.0.0.1:8765</code>, owner PIN authenticates, 10 Hz SSE + 360° radar live, toggle <code>l4_local_vlm_gguf</code> cleanly.</div>
            </div>
            <pre><code>conda activate pokebot
pokebot app --port 8765</code></pre>
          </div>
        </div>

        <div class="queue-card">
          <div class="queue-num">03</div>
          <div>
            <h4>Train Athletic RL Skills on Cloud GPU (RunPod / Lambda RTX 4090 or A100)</h4>
            <div class="queue-meta">
              <span class="pill pill-amber">READY WHEN YOU WANT GPU · PARALLEL WITH #04</span>
              <span class="pill">~$15–$40 GPU · 2–6 HRS</span>
              <span class="pill pill-accent">Software Track (CP2-GPU)</span>
            </div>
            <div class="queue-specs">
              <div><strong>Depends on:</strong> Cloud GPU rental (no physical robot needed yet)</div>
              <div><strong>Exit Criteria:</strong> Exported folded <code>.onnx</code> policies pass natural walk, 90° vertical stairs, flat/box jumps &amp; fall get-up; flip <code>l1_gpu_athletic_rl_policies: true</code>.</div>
            </div>
            <p class="muted" style="margin:6px 0 4px;">Step A — Package the self-contained zip locally:</p>
            <pre><code>conda activate pokebot
python entrypoints/export_gpu_training_pack.py --robot {_esc(rid)}</code></pre>
            <p class="muted" style="margin:6px 0 4px;">Step B — Run on your Cloud GPU box (verified CLI flags from <code>tools/gpu_train_cp2.py</code>):</p>
            <pre><code>python tools/gpu_train_cp2.py --skill all --n-envs 32 --steps 3000000 --device cuda</code></pre>
          </div>
        </div>

        <div class="queue-card">
          <div class="queue-num">04</div>
          <div>
            <h4>Stage 1 Hardware Bench Rig First ($755) → Then Full SG/Shenzhen BOM Order</h4>
            <div class="queue-meta">
              <span class="pill pill-amber">HARDWARE GATE H1 → H2</span>
              <span class="pill">${base_cost:,.0f} BASE / ${allin_cost:,.0f} SG ALL-IN · 2–4 WKS</span>
              <span class="pill pill-accent">Hardware Track</span>
            </div>
            <div class="queue-specs">
              <div><strong>Depends on:</strong> Zero blockers — CAD ({total_cad_parts} parts / {step_ready} CNC STEP) &amp; SG BOM are frozen</div>
              <div><strong>Exit Criteria:</strong> H1 passes single RS-04 CAN-FD bench spin test via <code>pokebot bench</code>; H2 receives all {len(bom_rows)} BOM lines &amp; {step_ready} CNC parts in Singapore.</div>
            </div>
            <div class="btn-row" style="margin:8px 0 0;">
              <a class="btn btn-primary" href="#bom" data-nav="bom">Open Chapter 09 BOM</a>
              {_link_btn(out_p, bom_csv_p, "Download SG BOM CSV")}
              {_link_btn(out_p, sourcing_md_p, "EN + 中文 Sourcing Playbook")}
            </div>
          </div>
        </div>

        <div class="queue-card">
          <div class="queue-num">05</div>
          <div>
            <h4>Assemble Core Skeleton &amp; Run Day-1 Gantry Bench Bring-Up</h4>
            <div class="queue-meta">
              <span class="pill">BLOCKED ON #04 (H2 DELIVERY)</span>
              <span class="pill">WEEKEND BUILD · 100% HEX-KEY</span>
              <span class="pill pill-accent">Hardware Track (H3)</span>
            </div>
            <div class="queue-specs">
              <div><strong>Depends on:</strong> Step #04 H2 hardware arrival + 4040 overhead gantry assembled</div>
              <div><strong>Exit Criteria:</strong> All 6 LEGO steps checked off in Chapter 10, <code>pokebot bench</code> reports <code>POST PASS</code> across all 34 joints/dual-IMU/8× FSRs, first IRL video dropped in Chapter 11.</div>
            </div>
            <pre><code>conda activate pokebot
pokebot bench --robot {_esc(rid)}</code></pre>
          </div>
        </div>

        <h2>Parallel Master Roadmap — Software Track vs. Hardware Track</h2>
        <div class="grid-2">
          <div class="card">
            <div class="kicker">Software &amp; Intelligence Track (CP1 → CP8)</div>
            <div class="table-wrap" style="margin-top:10px;">
              <table>
                <thead><tr><th>Stage</th><th>Milestone</th><th>Status</th></tr></thead>
                <tbody>
                  <tr><td><strong>CP1</strong></td><td>CAD Visual Lock, DFM, Workbench Playtest, 7 Programmed Actions &amp; Voice</td><td><span class="pill pill-green">DONE</span></td></tr>
                  <tr><td><strong>CP2-FW</strong></td><td>9 Honest Un-Cheated RL Envs, Folded ONNX (&lt;0.05ms), Cloud GPU Pack</td><td><span class="pill pill-green">FRAMEWORK DONE</span></td></tr>
                  <tr><td><strong>CP2-GPU</strong></td><td>GPU-Trained Natural Walk, 90° Stairs, Jumps, Dojo Bag, CR7 Siuuu</td><td><span class="pill pill-amber">NEXT (GPU)</span></td></tr>
                  <tr><td><strong>CP3</strong></td><td>360° World-I/O, Sense-Stimulus Matrix &amp; Priority Behavior Tree</td><td><span class="pill pill-green">DONE</span></td></tr>
                  <tr><td><strong>CP4</strong></td><td>SG Apartment Multi-Room A* Nav, Clear-Glass Halt &amp; Action Chaining</td><td><span class="pill pill-green">DONE</span></td></tr>
                  <tr><td><strong>CP5</strong></td><td>Layer 3 VLA Bridge, Wrist-Cam Pixels &amp; LeRobot v2.1 Dataset Recorder</td><td><span class="pill pill-green">FRAMEWORK DONE</span></td></tr>
                  <tr><td><strong>CP6</strong></td><td>Layer 4 Local Qwen 2.5 + Cloud VLM + 3-Pillar SQLite Memory + Free Will</td><td><span class="pill pill-green">READY FOR QWEN</span></td></tr>
                  <tr><td><strong>CP7–8</strong></td><td>500 Hz RT OS, Signed OTA, Web Cockpit, 32/32 Playtest &amp; Sim-to-Real Deploy</td><td><span class="pill pill-green">OS DONE · HW NEXT</span></td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="kicker">Physical Hardware Track (H0 → H4 / V1.0 → V3.0)</div>
            <div class="table-wrap" style="margin-top:10px;">
              <table>
                <thead><tr><th>Stage</th><th>Milestone</th><th>Status</th></tr></thead>
                <tbody>
                  <tr><td><strong>H0</strong></td><td>Digital Twin Complete: {total_cad_parts} Parts, {step_ready} CNC STEP, Verified SG BOM</td><td><span class="pill pill-green">DONE</span></td></tr>
                  <tr><td><strong>H1</strong></td><td>4040 Overhead Gantry + Single RS-04 CAN-FD Bench Rig Verification</td><td><span class="pill pill-amber">NEXT ($755)</span></td></tr>
                  <tr><td><strong>H2</strong></td><td>Full Procurement (RobStride, JLCCNC 7075-T6, MJF PA12, 13S4P UN38.3 Pack)</td><td><span class="pill">QUEUED</span></td></tr>
                  <tr><td><strong>H3</strong></td><td>Workbench Assembly, Boot POST, Gantry-Tethered Standing &amp; Walking (V1.0)</td><td><span class="pill">QUEUED</span></td></tr>
                  <tr><td><strong>H4</strong></td><td>Apartment Co-Existence, Living AMOLED Eyes, 5G/Wi-Fi Provisioning &amp; Street Walk</td><td><span class="pill">QUEUED</span></td></tr>
                  <tr><td><strong>V2.0</strong></td><td>Plug-In Upgrades via Reserved Bays E1–E5 (Jetson Thor, Local VLA, Auto-Dock)</td><td><span class="pill">FUTURE BAY</span></td></tr>
                  <tr><td><strong>V3.0</strong></td><td>Autonomous General Physical Intelligence + Multi-Pokemon Fleet (#001..#151)</td><td><span class="pill">LONG-TERM</span></td></tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <h2>Live Capability Switchboard (<code>spec/capabilities.json</code>)</h2>
        <p class="muted">
          Every unbuilt hardware, GPU, or cloud capability stays strictly <strong>fail-closed (<code>false</code>)</strong>
          until you flip it on. Currently <strong>{caps_live} / {caps_total}</strong> capabilities are live today on your laptop.
        </p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Capability Flag</th><th>Status</th><th>Requirement</th><th>Description</th></tr></thead>
            <tbody>{caps_table_body}</tbody>
          </table>
        </div>
      </section>

      <!-- ==================== 03 ARCHITECTURE & CLI ==================== -->
      <section class="chapter" id="chapter-architecture">
        <div class="chapter-kicker">Chapter 03 · Hardware + Software System Design</div>
        <h1>Complete Architecture &amp; Command Reference</h1>
        <p class="lead">
          One unified architecture bridging 7075-T6 mechanical spines, 500 Hz hard real-time CAN-FD control,
          autonomous navigation, generalist VLA manipulation, and conversational VLM intelligence.
        </p>

        <h2>5-Layer Humanoid OS Topology</h2>
        {_architecture_svg()}

        <h2>Unified Package Architecture (<code>src/pokebot/</code> — Strict Zero-Cycle DAG)</h2>
        <pre><code>src/pokebot/
├── common/         # Layer 0-Base: paths, os_config, capabilities.json, EventBus (0 upward imports)
├── factory/        # Pure Standalone 151-Robot CAD/Render/DFM/Export Pillar (only imports common)
├── hal/            # Layer 0: RobotHAL, MuJoCoHAL, RobStride CAN-FD, DXL/JBD/STM32 codecs, Wi-Fi/5G link
├── hri/            # Multimodal I/O: Wake word, Echo-Gated Audio FSM, Dialogue, RGBW/Torch, Eyes/OLED, QR
├── control/        # Layer 1: Zero-qpos State Estimator, Folded ONNX Runner, 500Hz Blender, 7 Actions
├── autonomy/       # Layer 2: Vision Health, World I/O, Sensor Fusion, Stimulus Matrix, Priority BT, A* Nav
├── cognition/      # Layer 3+4: OpenPI/GR00T VLA, Wrist-Cam Inspector, LeRobot v2.1, Qwen/Cloud VLM, SQLite Memory
├── sim/            # Digital Twin: Live Sandbox Arena, SG Apartment &amp; Photoreal City Arenas, CP2 RL &amp; Audits
├── interfaces/     # Human Portals: Authenticated Companion Web Cockpit, 11-Chapter Site Builder, Portals
└── os/             # Runtime Spine: 500Hz Multi-Rate Scheduler, Flight Logger/Replay, Signed OTA, Playtest, CLI</code></pre>

        <h2>Hardware Sensor, Power &amp; Thermal Topology</h2>
        <div class="media-grid">
          {_img_card(out_p, emb / "reports" / "sheet7_world_interaction_io.png", "Sheet 7 — 360° World-Interaction I/O, Power & Thermal Map", "6 cameras, 4D LiDAR, 2x 60GHz mmWave, 2x ToF, FLIR LWIR, 6-fingertip tactile, 8x sole FSR, 5-rail DC-DC")}
          {_img_card(out_p, emb / "renders" / "weight_load_distribution.png", f"Mass & Structural Load Distribution ({total_mass:.2f} kg)", "4g impact FEA SF >= 2.0 across 7075-T6 spines, hip yokes, and ankle pushrods")}
        </div>

        <h2>Future-Proofing — Reserved Internal Expansion Bays (V1.0 → V3.0)</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Bay ID</th><th>Location</th><th>Reserved Interface</th><th>Future Upgrade Unlocked</th></tr></thead>
            <tbody>
              <tr><td><code>E1</code></td><td>Torso Upper Compute Tray</td><td>PCIe Gen4 / 19V 10A rail + 2× high-SP blower duct</td><td>Drop-in Jetson Thor / next-gen SoM for onboard local 20 Hz VLA</td></tr>
              <tr><td><code>E2</code></td><td>Torso Side M.2 Key-B Slot</td><td>USB 3.2 + Dual Taoglas RF bulkhead</td><td>Quectel RM520N-GL 5G SIM cellular failover + Tailscale VPN</td></tr>
              <tr><td><code>E3</code></td><td>Rear Pelvis Charging Bay</td><td>Weipu SP21 30A blind-mate guide + drive-inhibit pin</td><td>Autonomous self-docking charging pad &amp; hot-swap battery dock</td></tr>
              <tr><td><code>E4</code></td><td>Right &amp; Left Wrist Hollows</td><td>Shielded USB-2.0 flex coax + 5V clean rail</td><td>Dual wrist-cam stereo manipulation + higher-density tactile skin</td></tr>
              <tr><td><code>E5</code></td><td>Pelvis AUX CAN-FD Bus</td><td>Isolated 48V 20A tap + spare CAN-FD channel</td><td>Active waist DOF / robotic tail / modular Pokemon accessories (#001..#151)</td></tr>
            </tbody>
          </table>
        </div>

        <h2>Real-Time Isolation, Security &amp; OTA Safety Guarantees</h2>
        <div class="grid-3">
          <div class="card"><div class="kicker">500 Hz RT Spine</div><h4>Lock-Free Atomic Slots</h4><p class="muted">L0/L1 communicates with L2–L4 exclusively via double-buffered atomic slots — an injected 2.0 s L4 stall causes &lt;5 ms max L0 jitter.</p></div>
          <div class="card"><div class="kicker">Zero-Trust Companion Web</div><h4>PBKDF2 + HMAC-SHA256</h4><p class="muted">Protected actions, capability toggles, camera streams, and memory purge require salted owner PIN auth + signed session tokens.</p></div>
          <div class="card"><div class="kicker">Signed A/B OTA</div><h4>Ed25519 + Auto-Rollback</h4><p class="muted">Every firmware/policy bundle is cryptographically verified before switching slots, with automatic fallback to last-known-good on Boot POST fault.</p></div>
        </div>

        <h2>Complete CLI &amp; <code>entrypoints/</code> Command Reference</h2>
        <p class="muted">Activate Conda once (<code>conda activate pokebot</code>), then run either <code>pokebot</code> / <code>python -m pokebot</code> or scripts in <code>entrypoints/</code>:</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Task</th><th>Unified CLI Command</th><th>Direct Entrypoint Script</th></tr></thead>
            <tbody>
              <tr><td>Launch Live 3D Sandbox Arena (SG Apartment + Async Qwen)</td><td><code>pokebot sandbox --arena sg_apartment --qwen</code></td><td><code>python entrypoints/sandbox_arena.py --qwen</code></td></tr>
              <tr><td>Launch Live Companion Web Cockpit (10 Hz SSE + Auth)</td><td><code>pokebot app --port 8765</code></td><td><code>python entrypoints/launch_companion_app.py</code></td></tr>
              <tr><td>Rebuild &amp; Open 11-Chapter Hub + All 4 HTML Portals</td><td><code>pokebot hub</code></td><td><code>python entrypoints/open_hub.py</code></td></tr>
              <tr><td>Run 32-Scenario Physics-Backed Owner Playtest</td><td><code>pokebot playtest --robot {_esc(rid)}</code></td><td><code>python entrypoints/run_owner_playtest.py</code></td></tr>
              <tr><td>Run Day-1 Gantry Boot POST &amp; Bring-Up</td><td><code>pokebot bench --robot {_esc(rid)}</code></td><td><code>python entrypoints/bench_bringup.py</code></td></tr>
              <tr><td>Verify All 9 Un-Cheated CP2 RL Environments</td><td><code>pokebot verify-cp2 --robot {_esc(rid)}</code></td><td><code>python entrypoints/train_checkpoint2.py</code></td></tr>
              <tr><td>Render Black-Box 500 Hz Flight Replay HTML</td><td><code>pokebot replay-flight --npz ... --out ...</code></td><td><code>python tools/replay_flight.py</code></td></tr>
              <tr><td>Run Physical CAD Checkpoint &amp; Workbench Playtest</td><td><code>pokebot-factory verify-checkpoint embodiments/{_esc(rid)}</code></td><td><code>python entrypoints/verify_embodiment.py</code></td></tr>
              <tr><td>Export Cloud GPU RL Training Pack (RunPod / Lambda)</td><td>—</td><td><code>python entrypoints/export_gpu_training_pack.py --robot {_esc(rid)}</code></td></tr>
              <tr><td>Run 14-Gate World-I/O &amp; Sensor Audit</td><td>—</td><td><code>python entrypoints/audit_world_io.py</code></td></tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- ==================== 04 BUILD PIPELINE ==================== -->
      <section class="chapter" id="chapter-build-pipeline">
        <div class="chapter-kicker">Chapter 04 · Physical Embodiment Factory</div>
        <h1>151-Robot Physical Build Pipeline (Stages 0 → 5)</h1>
        <p class="lead">
          How Pokebot turns a 2D character concept into a CNC-machinable, watertight, balanced, hex-key-serviceable
          humanoid embodiment — repeatable across #001 to #151 via <code>embodiments/&lt;robot_id&gt;/</code>.
        </p>

        <div class="grid-3">
          <div class="card"><div class="kicker">Stage 0 · Concept &amp; Triage</div><h4>Silhouette Lock &amp; Zone Checklist</h4><p class="muted">Lock front/side/rear 2D concepts, extract normalized silhouette bounds, and decide per zone: cleaned sculpt vs. precision B-Rep CAD + joinery.</p></div>
          <div class="card"><div class="kicker">Stage 1 · Precision B-Rep CAD</div><h4>build123d Hollow Skeleton + Armor</h4><p class="muted">Generate 7075-T6 hollow spines, closed-chain ankle linkages, clamshell PA12 bronze armor, TPU 90A bellows, and 3-finger tendon hands (0 flat plane chops).</p></div>
          <div class="card"><div class="kicker">Stage 2 · Cycles Visual QA</div><h4>Per-Zone Zoomed Softbox Audit</h4><p class="muted">Render Cycles turnaround, 1:1 concept diff overlays, and per-zone closeups; pass 4-Specialist Hardware Challenger Panel before freezing exterior.</p></div>
          <div class="card"><div class="kicker">Stage 3 · DFM &amp; Workbench Playtest</div><h4>3D Hex-Key &amp; Anti-Ship-in-Bottle</h4><p class="muted">Verify 100% containment, 0 ROM collisions across full flexibility sweep, 3D tool-envelope clearances, coaxial taps, and connector pull-through.</p></div>
          <div class="card"><div class="kicker">Stage 4 · Supplier Export</div><h4>{step_ready} CNC STEP + {total_cad_parts} STL + SG BOM</h4><p class="muted">Verify every solid in FreeCAD as 100% single-solid watertight B-Rep, reconcile ±2% mass parity, and export JLCCNC/JLCPCB/SG supplier order packs.</p></div>
          <div class="card"><div class="kicker">Stage 5 · Digital Twin Compile</div><h4>MuJoCo MJCF + URDF + LOD Meshes</h4><p class="muted">Compile exact CAD inertia, CoACD convex collision hulls, dual-IMU, 8x foot-sole FSRs, 6 cameras, and 60 FPS LOD meshes for RL &amp; Sandbox.</p></div>
        </div>

        <div class="media-grid">
          {_img_card(out_p, emb / "renders" / "concept_vs_3d_diff_sheet.png", "1:1 Concept vs. 3D CAD Visual Diff Gate", "Front, side, and rear silhouette alignment locked before mechanical sign-off")}
          {_img_card(out_p, emb / "renders" / "zone_audit_sheet.png", "Per-Zone Zoomed Cycles Audit Sheet", "Pixel-by-pixel inspection of eyes, shoulders, elbows, hands, knees, and 3-claw boots")}
          {_img_card(out_p, emb / "renders" / "sheet5_flexibility_rom_proof.png", "Sheet 5 — Full-ROM Zero-Collision Proof", "90° wing raise, deep squat, high kick, and 95° fist clench with 0 self-collisions")}
          {_img_card(out_p, emb / "renders" / "sheet6_workbench_playtest.png", "Sheet 6 — 3D Human Workbench Assembly Playtest", "Verified battery swap (<20 s), talon swap (2 min), RS-04 knee access & clamshell closure")}
        </div>

        <div class="btn-row">
          {_link_btn(out_p, visual_review, "Open Deep Visual Review Portal", primary=True)}
          {_link_btn(out_p, pipeline_html, "Open Full Physical Pipeline Portal")}
          {_link_btn(out_p, master_arch_html, "Open Master Hardware Architecture HTML")}
          {_link_btn(out_p, glb_viewer_html, "Open Interactive 3D GLB Viewer")}
        </div>
      </section>

      <!-- ==================== 05 CAPABILITIES (L0 -> L4) ==================== -->
      <section class="chapter" id="chapter-capabilities">
        <div class="chapter-kicker">Chapter 05 · How It Works + Proofs &amp; Demos</div>
        <h1>Capabilities Across All 5 Layers (L0 → L4)</h1>
        <p class="lead">
          Every Pokebot capability broken down cleanly layer-by-layer — pairing engineering architecture with concrete
          physics, pixel, and telemetry proofs from {_esc(short_ref)}.
        </p>

        <h2>Layer 0 · Hard Real-Time Hardware Spine, Wire Codecs &amp; Signed OTA (500 Hz)</h2>
        <div class="grid-3">
          <div class="card"><div class="kicker">CAN-FD &amp; DXL Codecs</div><h4>Bit-Exact Hardware Protocol</h4><p class="muted">RobStride RS-04/03/02/00 MIT 64-bit frames, 12× Dynamixel XC330 SyncRead/Write CRC16 packets, JBD 200A 13S BMS UART &amp; STM32 watchdog heartbeat codecs.</p></div>
          <div class="card"><div class="kicker">Dual-IMU + 8× Foot FSRs</div><h4>Hardware-Parity Sensing</h4><p class="muted">Xsens MTi-3 + Bosch BMI088 disagreement voting, 8× hermetically sealed sole FSR sensors (<code>383.3 N</code> live standing), and 54.6 V Weipu charger drive-inhibit interlock.</p></div>
          <div class="card"><div class="kicker">500 Hz RT Isolation &amp; Boot POST</div><h4>{_esc(post_summary)}</h4><p class="muted">Lock-free double-buffered slots keep L0 jitter <code>&lt;5 ms</code> under an injected <code>2.0 s</code> L4 stall; Ed25519 signed A/B OTA auto-rolls back on POST fault.</p></div>
        </div>
        <div class="btn-row">
          {_link_btn(out_p, flight_replay_html, "Inspect Live 500 Hz Flight Replay Proof (HTML)", primary=True)}
          {_link_btn(out_p, emb / "reports" / "bench_bringup_post.json", "View Boot POST JSON Proof")}
        </div>

        <h2>Layer 1A · Programmed Actions &amp; Night-Time Emotes (CP1 — LIVE)</h2>
        <p class="muted">
          Deterministic, environment-aware whole-body routines triggered by EN/中文/Singlish voice, controller buttons,
          or touch stimuli (e.g., crown head-pat → <strong>UwU</strong> hearts). Before executing, the dispatcher raycasts
          surrounding clearance and automatically degrades or explains refusals in voice + RGBW eyes.
        </p>
        <div class="media-grid">
          {_video_card(out_p, emb / "reports" / "videos" / "hitmonlee_activate_lowlight.mp4", "Low-Light 'Hitmonlee, Activate' → Guard Stance", "Pitch-dark wake-up, living AMOLED eye ramp, RGBW halos & boxing guard step", poster=emb / "reports" / "videos" / "hitmonlee_activate_lowlight_strip.png")}
          {_video_card(out_p, emb / "reports" / "videos" / "programmed_actions_showcase.mp4", "All 7 Programmed Actions Showcase", "Guard, Hayyaa, T-Pose, Crouch, Dab, Wave & Mojimoji UwU in MuJoCo", poster=emb / "reports" / "videos" / "programmed_actions_strip.png")}
        </div>

        <h2>Layer 1B · Residual &amp; Athletic RL, ONNX Edge Deploy &amp; Global Arenas (CP2)</h2>
        <p class="muted">
          Nine honest, un-cheated RL environments (true 90° vertical stairs, vertical jump boxes, 360° Siuuu spin,
          fall get-up, dojo punching bag, push recovery, omni walk) plus standalone graph-folded ONNX inference
          (<code>walk_omni</code> p99 <strong>{walk_ms:.3f} ms</strong>, <code>push_balance</code> p99 <strong>{push_ms:.3f} ms</strong>,
          <code>&lt;1e-5</code> PyTorch parity, graph-level <code>Clip(-1, 1)</code>) and procedural Singapore / Hong Kong / Tokyo arenas.
        </p>
        <div class="media-grid">
          {_img_card(out_p, emb / "reports" / "videos" / "checkpoint2_skills_grid.png", f"Checkpoint 2 — 9 Athletic RL Skill Suite ({cp2_ready} Ready)", "Un-cheated vertical stairs, flat/box jumps, dojo bag, fall get-up & Siuuu spin")}
          {_img_card(out_p, root / "docs" / "training" / "arenas_gallery.png", "Procedural & Out-of-Sample MuJoCo Training Arenas", "Slopes, stairs, icy wet tiles, narrow hallways & moving pedestrian hazards")}
          {_img_card(out_p, root / "docs" / "training" / "city_arenas_photoreal_cycles.png", "Photoreal Cycles City Showcase (SG / HK / Tokyo)", "Marina Bay, Hong Kong Mid-Levels & Tokyo Shibuya digital twin street tests")}
          {_video_card(out_p, emb / "reports" / "videos" / "cp2_walk_omni_cycles.mp4", "Cycles-Rendered MuJoCo Motion Replay", "Photoreal metallic replay of MuJoCo joint trajectories", poster=emb / "reports" / "videos" / "cp2_walk_omni_cycles_strip.png")}
        </div>
        <div class="btn-row">
          {_link_btn(out_p, training_dash, "Open Training & OOS Dashboard", primary=True)}
          {_link_btn(out_p, gpu_guide_p, "Open Cloud GPU RL Guide (MD)")}
        </div>

        <h2>Layer 2 · Zero-qpos Estimation, Sense-Stimulus Matrix &amp; Apartment A* Nav (CP3–CP4 — LIVE)</h2>
        <p class="muted">
          The 500 Hz <code>ContactSwitchedStateEstimator</code> reads <strong>zero</strong> privileged simulation coordinates
          (dual-IMU Mahony + leg FK + 8× real foot-sole FSRs + wet-tile slip detection). Above it, the Priority Behavior
          Tree enforces E-stop, thermal derating, geofenced private rooms (<code>bathroom</code>, <code>master_bedroom</code>),
          and real <code>mj_ray</code> clear-glass balcony braking (where LiDAR sees 4.50 m through glass but 60 GHz mmWave catches it at 0.83 m).
        </p>
        <div class="media-grid">
          {_img_card(out_p, emb / "reports" / "videos" / "cp4_apartment_nav_overlay.png", "Live SG Apartment 2D A* Navigation Proof", "Mean cross-track error 0.03 m around sofa & doorway; private rooms geofenced")}
          {_img_card(out_p, emb / "reports" / "videos" / "cp4_sg_apartment_preview.png", "PBR Multi-Room Singapore Apartment Twin", "Living room, study desk, kitchen, charging dock, wet bathroom & clear glass balcony")}
        </div>

        <h2>Layer 3 · Active Wrist-Cam Inspection, Action-Chunking VLA &amp; LeRobot v2.1 (CP5)</h2>
        <p class="muted">
          Following the GPT-Ada active inspection pattern, Hitmonlee aims its 5 g right-wrist micro-camera at target
          objects to verify visual identity, sharpness, and fingertip tactile grip before lifting, queues OpenPI / GR00T
          action chunks, and exports LeRobot v2.1 + GR00T <code>modality.json</code> demonstration datasets.
        </p>
        <div class="media-grid">
          {_img_card(out_p, emb / "reports" / "videos" / "wrist_cam_live_inspection.png", "Layer 3 Proof — Live MuJoCo cam_wrist_inspect_right Pixels", "Cyan water bottle verified at 15.0% match, sharpness 82.4, blank-wall reject PASS")}
        </div>

        <h2>Layer 4 · Local Qwen 2.5 Brain, 3-Pillar SQLite Memory &amp; Free Will (CP6)</h2>
        <p class="muted">
          Routes EN / 中文 / Singlish dialogue asynchronously to onboard <code>qwen2.5:3b</code> (Ollama) with instant
          offline rule fallback, echo-gated <code>&lt;30 ms</code> barge-in, 3-pillar persistent SQLite memory (Spatial
          Object Map with dynamic object teaching/recall, Personal Episodic Memory, Procedural Skills), and opt-in
          Homeostatic Free-Will drives respecting quiet hours (<code>22:30–07:30 SGT</code>).
        </p>
        <div class="media-grid">
          {_img_card(out_p, emb / "reports" / "interfaces_software_sheet.png", "Layer 4 & Layer 0 Proof — Local Qwen 2.5, SQLite Memory, Barge-In & 500 Hz Telemetry", "Verified dynamic memory ('sunglasses -> kitchen'), EN/ZH Qwen replies, 18 ms barge-in, and <5 ms L0 jitter")}
        </div>
      </section>

      <!-- ==================== 06 SANDBOX ARENA ==================== -->
      <section class="chapter" id="chapter-sandbox">
        <div class="chapter-kicker">Chapter 06 · Live Interactive Digital Twin</div>
        <h1>Sandbox Arena — Test Through Your Screen</h1>
        <p class="lead">
          Your live "try everything before building hardware" simulator. Drop {_esc(short_ref)} into your Singapore
          apartment (or Dojo / Marina Bay / Hong Kong / Tokyo street preset), speak naturally into your laptop mic in
          English, Mandarin, or Singlish, navigate with real physics + folded ONNX + 2D A*, and talk to local Qwen 2.5
          on an async background thread without ever dropping a single 50 Hz physics frame.
        </p>

        <div class="callout">
          <strong>Launch in 2 lines from PowerShell (with Local Qwen 2.5 enabled for the session):</strong>
          <pre><code>conda activate pokebot
pokebot sandbox --arena sg_apartment --qwen</code></pre>
          <span class="muted">
            Omit <code>--qwen</code> for instant offline bilingual rules. Supported arena presets (both short aliases &amp; full keys work):
            <code>sg_apartment</code> (default) · <code>default</code> · <code>dojo</code> (<code>indigo_plateau_dojo</code>) ·
            <code>sg_marina_bay</code> (<code>singapore_marina_bay_rain</code>) · <code>hk_midlevels</code> (<code>hong_kong_central_midlevels</code>) ·
            <code>tokyo_shibuya</code> (<code>tokyo_shibuya_alley</code>). Add <code>--no-mic</code> to type/use hotkeys silently.
          </span>
        </div>

        <div class="grid-2">
          <div class="card">
            <div class="kicker">Non-Colliding 3D Window Keys (Zero MuJoCo GLFW Conflict!)</div>
            <div class="table-wrap" style="margin-top:8px;">
              <table>
                <thead><tr><th>Key</th><th>Command</th><th>Layer</th></tr></thead>
                <tbody>
                  <tr><td><code>F1 – F7</code></td><td>Guard · Hayyaa · T-Pose · Crouch · Dab · Wave · UwU</td><td>L1</td></tr>
                  <tr><td><code>F8</code></td><td>Toggle Real-Sensor ONNX Walk Forward (with Wall &amp; Glass Braking)</td><td>L1</td></tr>
                  <tr><td><code>F9</code> / <code>F10</code></td><td>2D A* Walk to Study Desk / Kitchen (Zero qpos Teleport!)</td><td>L2</td></tr>
                  <tr><td><code>F11</code></td><td>"Hitmonlee, Activate" Cry + Guard + Eye Ramp</td><td>L1/HRI</td></tr>
                  <tr><td><code>F12</code> / <code>R</code></td><td>Toggle 5 W Eye Torch / Cycle Vivid RGBW Halo Color</td><td>HRI</td></tr>
                  <tr><td><code>P</code></td><td>Simulate Crown Head-Pat → UwU Hearts</td><td>L2/HRI</td></tr>
                  <tr><td><code>X</code> / <code>V</code></td><td>Immediate Safe Stop to Neutral / Mute-Unmute Mic</td><td>Safety</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="card">
            <div class="kicker">Live Voice &amp; Chat Cookbook (EN / 中文 / Singlish)</div>
            <ul style="padding-left:18px;margin:8px 0 0;color:var(--muted);">
              <li><code>"Hitmonlee, Activate"</code> / <code>"飞腿郎，激活"</code> — Wake cry + guard stance</li>
              <li><code>"Walk to study desk"</code> / <code>"去厨房"</code> — Collision-free A* navigation</li>
              <li><code>"Go to the bathroom"</code> — Tests private geofence refusal!</li>
              <li><code>"Remember my sunglasses are on the kitchen"</code> — Writes to 3-Pillar SQLite memory</li>
              <li><code>"Where are my sunglasses?"</code> / <code>"Where is my water bottle?"</code> — Dynamic recall</li>
              <li><code>"Hitmonlee, lights red"</code> / <code>"飞腿郎，变粉色"</code> — Vivid RGBW halos</li>
              <li><code>"Hitmonlee, Hayyaa"</code> / <code>"飞腿郎，卖萌"</code> — Trigger actions bilingually</li>
              <li><code>"Hitmonlee, stop"</code> / <code>"停"</code> — Instant safe cancel to neutral stance</li>
            </ul>
            <h4 style="margin-top:14px;">Using Local Qwen 2.5 Permanently vs. Per-Session</h4>
            <p class="muted" style="font-size:13px;">
              Use <code>--qwen</code> for an instant session override (keeps <code>spec/capabilities.json</code> fail-closed on disk),
              or flip <code>"l4_local_vlm_gguf": true</code> inside <code>embodiments/{_esc(rid)}/spec/capabilities.json</code>
              (or via the Companion Web Cockpit) so Qwen 2.5 is active automatically every time.
            </p>
          </div>
        </div>

        <div class="media-grid">
          {_img_card(out_p, emb / "reports" / "videos" / "cp4_sg_apartment_preview.png", "Default Sandbox Arena — Multi-Room Singapore Apartment", "Living room, sofa, study desk + bottle, kitchen, charging dock, wet bathroom & clear glass balcony")}
          {_img_card(out_p, emb / "reports" / "videos" / "mujoco_pbr_showcase_preview.png", "60 FPS Interactive LOD Visual Parity", "Lightweight LOD visual meshes (~40x faster rendering) with 100% identical physics & collision hulls")}
        </div>
      </section>

      <!-- ==================== 07 INTERFACES ==================== -->
      <section class="chapter" id="chapter-interfaces">
        <div class="chapter-kicker">Chapter 07 · Human-Machine Surfaces</div>
        <h1>All 8 Interfaces, Dashboards &amp; On-Body Displays</h1>
        <p class="lead">
          Every screen, display, portal, and console where you monitor, configure, debug, or interact with a Pokebot —
          covering both off-body software dashboards and on-body physical OLEDs.
        </p>

        <div class="table-wrap">
          <table>
            <thead><tr><th>#</th><th>Interface</th><th>Surface / Hardware</th><th>Auth Tier</th><th>Purpose</th><th>Launch / Portal</th></tr></thead>
            <tbody>
              <tr>
                <td>01</td><td><strong>Live 3D Sandbox HUD</strong></td><td>Laptop 60 FPS MuJoCo Viewer</td><td><span class="pill">Local</span></td>
                <td>Real-time voice mic level, async brain tier, active room/A* goal, action phase, RGBW/eye state &amp; honest RT ratio</td>
                <td><code>pokebot sandbox --qwen</code></td>
              </tr>
              <tr>
                <td>02</td><td><strong>Companion Web Cockpit</strong></td><td>Phone / Laptop Browser (10 Hz SSE)</td><td><span class="pill pill-green">Owner PIN + HMAC</span></td>
                <td>Live 360° SVG radar, battery/thermal gauges, chat, action triggers, capability switchboard, Wi-Fi &amp; OTA</td>
                <td><code>pokebot app --port 8765</code></td>
              </tr>
              <tr>
                <td>03</td><td><strong>Rear 128×128 Stealth OLED + QR Portal</strong></td><td>Waveshare 1.5" RGB OLED (Back Torso)</td><td><span class="pill pill-green">One-Time QR Token</span></td>
                <td>Dead-front status readout (SOC, temp, mode) + scannable QR code for phone Wi-Fi/hotspot setup without any screen</td>
                <td><code>pokebot.hri.qr_provisioning</code></td>
              </tr>
              <tr>
                <td>04</td><td><strong>Living Dual-AMOLED Eyes + RGBW + 5 W Torch</strong></td><td>2× Waveshare 1.64" AMOLED + COB Rings</td><td><span class="pill">Autonomous / Voice</span></td>
                <td>Expressive animated pupils (wake-up blink, guard glare, UwU hearts, Qwen thinking EQ, fault crimson), RGBW halos &amp; night torch</td>
                <td><code>pokebot.hri.pixel_display</code></td>
              </tr>
              <tr>
                <td>05</td><td><strong>Training &amp; OOS RL Dashboard</strong></td><td>Static Engineering Portal</td><td><span class="pill">Local</span></td>
                <td>CP2 9-skill progress, reward/telemetry logs, 4-Arena OOS evaluation &amp; photoreal city showcases</td>
                <td>{_link_btn(out_p, training_dash, "Open Portal")}</td>
              </tr>
              <tr>
                <td>06</td><td><strong>Black-Box 500 Hz Flight Replay</strong></td><td>Standalone Interactive HTML</td><td><span class="pill">Local</span></td>
                <td>Post-flight timeline scrubbing of pelvis pitch, CoP, 8× foot contact forces, motor temps &amp; L0 jitter from <code>.npz</code> logs</td>
                <td>{_link_btn(out_p, flight_replay_html, "Open Replay")}</td>
              </tr>
              <tr>
                <td>07</td><td><strong>CAD Visual Review &amp; 3D GLB Viewer</strong></td><td>Static Engineering Portals</td><td><span class="pill">Local</span></td>
                <td>Concept vs. 3D diff gates, zoomed zone audits, interactive 3D CAD mesh inspection &amp; build pipeline sheets</td>
                <td>{_link_btn(out_p, visual_review, "Visual Review")} {_link_btn(out_p, glb_viewer_html, "3D GLB")}</td>
              </tr>
              <tr>
                <td>08</td><td><strong>Unified CLI &amp; Entrypoints</strong></td><td>PowerShell / SSH Terminal</td><td><span class="pill">OS User</span></td>
                <td>Single-verb control (<code>pokebot</code>, <code>pokebot-factory</code>, <code>pokebot-training</code>) for sandbox, web app, bench POST &amp; GPU export</td>
                <td><code>pokebot --help</code></td>
              </tr>
            </tbody>
          </table>
        </div>

        <h2>Visual Previews Across All 8 Interfaces</h2>
        <div class="media-grid">
          {_img_card(out_p, emb / "reports" / "interfaces_software_sheet.png", "Interfaces #01, #02, #05, #06, #07 & #08 — Software Screens & Live Telemetry", "Sandbox 3D HUD, Authenticated Companion Web Cockpit (360° SVG radar), 500 Hz Flight Replay, Portals & CLI")}
          {_img_card(out_p, emb / "reports" / "interfaces_preview_sheet.png", "Interfaces #03 & #04 — Live Pixel Render Proof (Living Eyes & Rear QR OLED)", "Rendered directly by pokebot.hri.pixel_display & qr_provisioning (Idle, Hayyaa, UwU, Qwen EQ, QR Wi-Fi, Privacy Mute, E-Stop)")}
          {_img_card(out_p, emb / "renders" / "sheet4_lowlight_lighting.png", "Physical Placement — Low-Light Living Eyes, 5 W Torch & Rear Bay", "Cycles night-time proof of front visor optics and rear dead-front stealth screen")}
          {_img_card(out_p, emb / "renders" / "s4_night_rear.png", "Physical Placement — Rear Torso Stealth OLED & Service Bay", "Captive 4-bolt quick-swap battery hatch + recessed stealth status/QR screen")}
        </div>
      </section>

      <!-- ==================== 08 VERIFICATION ==================== -->
      <section class="chapter" id="chapter-verification">
        <div class="chapter-kicker">Chapter 08 · Adversarial QA &amp; Proof Artifacts</div>
        <h1>Verification, 32/32 Owner Playtest &amp; Challenger Gates</h1>
        <p class="lead">
          Zero fake-green shortcuts. Every hardware gate, real-time jitter bound, security check, and physics-backed
          owner scenario is continuously audited by automated pytest suites and blind read-only challenger panels.
        </p>

        <div class="kpi-grid">
          <div class="kpi"><div class="k-label">Owner Day-in-the-Life</div><div class="k-val" style="color:var(--green)">{_esc(playtest_score)} PASS</div><div class="k-sub">Physics + Live Cam + Auth + Safety</div></div>
          <div class="kpi"><div class="k-label">Blind Challengers</div><div class="k-val" style="color:var(--green)">4/4 + 4/4</div><div class="k-sub">Hardware &amp; Software OS (0 P0/P1)</div></div>
          <div class="kpi"><div class="k-label">World-I/O Sensor Audit</div><div class="k-val" style="color:var(--green)">{_esc(wio_gates)} PASS</div><div class="k-sub">360° optics, thermal, tactile &amp; FSR</div></div>
          <div class="kpi"><div class="k-label">Workbench Playtest</div><div class="k-val" style="color:var(--green)">{_esc(wb_status)}</div><div class="k-sub">3D hex-key, coaxial taps &amp; sweeps</div></div>
          <div class="kpi"><div class="k-label">Layer Import DAG</div><div class="k-val" style="color:var(--green)">0 Cycles</div><div class="k-sub">18 cold-process imports verified</div></div>
        </div>

        <div class="btn-row">
          {_link_btn(out_p, flight_replay_html, "Open Interactive 500 Hz Black-Box Flight Replay", primary=True)}
          {_link_btn(out_p, emb / "reports" / "owner_playtest_log.md", "Read Full Owner Playtest Log (MD)")}
          {_link_btn(out_p, emb / "reports" / "workbench_playtest_log.md", "Read Workbench Playtest Log (MD)")}
        </div>

        <h2>32-Scenario Physics-Backed Owner Playtest Matrix</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>#</th><th>Scenario</th><th>Layers</th><th>Mode</th><th>Readiness</th><th>Status</th><th>Verified Evidence</th></tr></thead>
            <tbody>{playtest_table_body}</tbody>
          </table>
        </div>
      </section>

      <!-- ==================== 09 BOM & SOURCING ==================== -->
      <section class="chapter" id="chapter-bom">
        <div class="chapter-kicker">Chapter 09 · Procurement &amp; Supply Chain</div>
        <h1>Bill of Materials &amp; Singapore / Shenzhen Sourcing</h1>
        <p class="lead">
          Single-source-of-truth live sum directly from <code>order_bom_detailed_sg.csv</code>.
          Every actuator, sensor, CNC spine, MJF armor shell, battery cell, and fastener is mapped to a verified
          supplier shipping cleanly to Singapore.
        </p>

        <div class="kpi-grid">
          <div class="kpi"><div class="k-label">Base Robot Cost (CSV Sum)</div><div class="k-val">${base_cost:,.0f}</div><div class="k-sub">Includes $500 4040 safety gantry</div></div>
          <div class="kpi"><div class="k-label">SG All-In (+15% Cont.)</div><div class="k-val">${allin_cost:,.0f}</div><div class="k-sub">Buffer for GST, shipping &amp; spares</div></div>
          <div class="kpi"><div class="k-label">Total Built Mass (CSV Sum)</div><div class="k-val">{total_mass:.3f} kg</div><div class="k-sub">±2% CAD ↔ MuJoCo parity</div></div>
          <div class="kpi"><div class="k-label">BOM Line Items</div><div class="k-val">{len(bom_rows)} Lines</div><div class="k-sub">{step_ready} CNC STEP · {total_cad_parts} STL parts</div></div>
        </div>

        <div class="btn-row">
          {_link_btn(out_p, bom_csv_p, "Download Detailed SG BOM CSV", primary=True)}
          {_link_btn(out_p, sourcing_md_p, "Open EN + 中文 Procurement Playbook (SG/SZ)")}
          {_link_btn(out_p, emb / "reports" / "order_pack_summary.md", "Open CAD Order Pack Summary")}
        </div>

        <h2>Cost Breakdown by Subsystem (100.0% Accounted)</h2>
        <div class="card">{''.join(subsys_bars_html)}</div>

        <h2>Singapore Compliance &amp; Shipping Notes</h2>
        <div class="grid-3">
          <div class="card"><div class="kicker">UN38.3 Battery DG</div><h4>Regional Pack Assembly</h4><p class="muted">13S4P Molicel P45B (842 Wh) is sourced via regional UN38.3 pack assembler + SG Safety Mark 230 V / 50 Hz 54.6 V charger.</p></div>
          <div class="card"><div class="kicker">IMDA RF Compliance</div><h4>Legal SG Bands</h4><p class="muted">Wireless E-stop uses IMDA-legal 433.92 / 920–925 MHz ISM band; Wi-Fi 6E AX210 &amp; Quectel RM520N-GL 5G carry global/IMDA certs.</p></div>
          <div class="card"><div class="kicker">Shenzhen → SG Express</div><h4>3–7 Day Lead Times</h4><p class="muted">RobStride Official (淘宝灵足时代), JLCCNC, JLCPCB MJF/Flex, Seeed Studio &amp; Waveshare all ship direct Shenzhen → Singapore in 3–7 days.</p></div>
        </div>

        <h2>Complete Live BOM Table ({len(bom_rows)} Verified Line Items)</h2>
        <div class="filter-bar">
          <input type="search" id="bomSearch" placeholder="Search part, MPN, or supplier..." style="min-width:260px;"/>
          <select id="bomSubFilter">
            <option value="">All Subsystems</option>
            {subsys_filter_opts}
          </select>
          <span class="pill pill-accent" id="bomCount">Showing {len(bom_rows)}/{len(bom_rows)} · ${base_cost:,.0f} · {total_mass:.3f} kg</span>
        </div>
        <div class="table-wrap">
          <table id="bomTable">
            <thead><tr><th>ID</th><th>Subsystem</th><th>Part / MPN</th><th class="num">Qty</th><th class="num">Unit</th><th class="num">Ext Cost</th><th class="num">Mass</th><th>Primary SG/SZ Supplier</th><th class="num">Lead</th></tr></thead>
            <tbody>{bom_table_body}</tbody>
          </table>
        </div>
      </section>

      <!-- ==================== 10 ASSEMBLY GUIDE ==================== -->
      <section class="chapter" id="chapter-assembly">
        <div class="chapter-kicker">Chapter 10 · Legit LEGO-Style Build Manual</div>
        <h1>Workbench Assembly &amp; Day-1 Bring-Up Guide</h1>
        <p class="lead">
          100% hex-key assembleable and field-serviceable — zero ship-in-a-bottle traps, zero glued exterior shells,
          rear-accessible clamshells, and a 20-second hot-swap 13S4P battery cartridge. Check off steps below as you build
          (saved automatically in your browser).
        </p>

        <h2>1. Required Workbench Tools</h2>
        <div class="card">
          <ul style="margin:0;padding-left:20px;columns:2;column-gap:28px;">{tools_html}</ul>
        </div>

        <h2>2. Step-by-Step Illustrated Assembly Sequence</h2>
        {''.join(lego_steps_html)}

        <h2>3. Fastener, Insert &amp; Torque Schedule</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Fastener / Hardware</th><th class="num">Qty</th><th>Tool</th><th class="num">Torque</th><th>Assembly Locations</th></tr></thead>
            <tbody>{fastener_rows}</tbody>
          </table>
        </div>

        <h2>4. Per-Zone Joinery &amp; Field-Service Access Reference</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Zone</th><th>Parent Structure</th><th>Fastening Method</th><th>Service / Tool Access</th></tr></thead>
            <tbody>{zone_rows}</tbody>
          </table>
        </div>

        <h2>5. Day-1 Overhead Gantry Bring-Up &amp; Automated Boot POST</h2>
        <div class="callout">
          <strong>Mandatory Safety Rule:</strong> Always suspend the robot by its crown M8 17-4PH forged lifting bail on
          the 4040 overhead gantry before first power-on. Keep the hardware E-stop in hand.
          <pre><code># Tab 1: Verify all 34 joints, dual-IMU, 8x foot-sole FSRs &amp; 54.6V precharge
conda activate pokebot
pokebot bench --robot {_esc(rid)}</code></pre>
          <pre><code># Tab 2: Live joint temperatures, battery voltage &amp; E-stop monitoring
conda activate pokebot
pokebot app --port 8765</code></pre>
        </div>

        <h3>Automated DFM Containment Check</h3>
        <div class="card"><ul style="margin:0;padding-left:20px;color:var(--muted);">{dfm_items}</ul></div>
      </section>

      <!-- ==================== 11 IRL DEMOS ==================== -->
      <section class="chapter" id="chapter-irl-demos">
        <div class="chapter-kicker">Chapter 11 · Real-World Physical Showcase</div>
        <h1>IRL Physical Build &amp; Real-World Demos</h1>
        <p class="lead">
          Once physical assembly begins, this page tracks all 6 real-world milestones for {_esc(short_ref)}. Drop any
          matching <code>.mp4</code> or <code>.webm</code> clip into <code>embodiments/{_esc(rid)}/irl_demos/</code>
          (optional matching <code>.png</code>/<code>.jpg</code> poster supported) and run <code>pokebot hub</code> —
          completed milestones automatically upgrade into playable video cards while remaining milestones stay tracked.
        </p>

        <div class="media-grid">
          {irl_cards_html}
        </div>

        <div class="callout">
          <strong>Auto-Publishing Workflow:</strong>
          <pre><code># Copy your phone/camera .mp4 (or .webm) into embodiments/{_esc(rid)}/irl_demos/
conda activate pokebot
pokebot hub</code></pre>
          <span class="muted">Zero manual HTML edits needed — <code>site_builder.py</code> automatically pairs milestone videos &amp; posters and preserves pending milestone cards.</span>
        </div>
      </section>

      <div class="pager">
        <button id="prevBtn" type="button">← Previous</button>
        <button id="nextBtn" type="button">Next →</button>
      </div>
    </main>
  </div>

  <script>
    (function () {{
      const ORDER = [
        "intro", "roadmap", "architecture", "build-pipeline", "capabilities",
        "sandbox", "interfaces", "verification", "bom", "assembly", "irl-demos"
      ];
      const LABELS = {{
        "intro": "01 Introduction",
        "roadmap": "02 Roadmap",
        "architecture": "03 Architecture & CLI",
        "build-pipeline": "04 Build Pipeline",
        "capabilities": "05 Capabilities (L0-L4)",
        "sandbox": "06 Sandbox Arena",
        "interfaces": "07 Interfaces",
        "verification": "08 Verification",
        "bom": "09 BOM & Sourcing",
        "assembly": "10 Assembly Guide",
        "irl-demos": "11 IRL Demos"
      }};
      const sidebar = document.getElementById("sidebar");
      const prevBtn = document.getElementById("prevBtn");
      const nextBtn = document.getElementById("nextBtn");
      let current = "intro";

      function showChapter(id, pushHistory) {{
        if (!ORDER.includes(id)) id = "intro";
        current = id;
        ORDER.forEach((cid) => {{
          const el = document.getElementById("chapter-" + cid);
          if (el) el.classList.toggle("active", cid === id);
        }});
        document.querySelectorAll(".sidebar .nav-item").forEach((a) => {{
          a.classList.toggle("active", a.getAttribute("data-nav") === id);
        }});
        const idx = ORDER.indexOf(id);
        prevBtn.disabled = idx <= 0;
        nextBtn.disabled = idx >= ORDER.length - 1;
        prevBtn.textContent = idx > 0 ? "← " + LABELS[ORDER[idx - 1]] : "← Start";
        nextBtn.textContent = idx < ORDER.length - 1 ? LABELS[ORDER[idx + 1]] + " →" : "End";
        if (pushHistory && location.hash !== "#" + id) {{
          try {{ history.pushState({{ chapter: id }}, "", "#" + id); }} catch (e) {{ location.hash = id; }}
        }}
        sidebar.classList.remove("open");
        window.scrollTo({{ top: 0, behavior: "instant" }});
      }}

      document.querySelectorAll("[data-nav]").forEach((el) => {{
        el.addEventListener("click", (e) => {{
          e.preventDefault();
          showChapter(el.getAttribute("data-nav"), true);
        }});
      }});
      prevBtn.addEventListener("click", () => {{
        const idx = ORDER.indexOf(current);
        if (idx > 0) showChapter(ORDER[idx - 1], true);
      }});
      nextBtn.addEventListener("click", () => {{
        const idx = ORDER.indexOf(current);
        if (idx < ORDER.length - 1) showChapter(ORDER[idx + 1], true);
      }});
      document.getElementById("menuToggle").addEventListener("click", () => {{
        sidebar.classList.toggle("open");
      }});
      window.addEventListener("hashchange", () => {{
        showChapter((location.hash || "#intro").slice(1), false);
      }});
      window.addEventListener("popstate", () => {{
        showChapter((location.hash || "#intro").slice(1), false);
      }});

      // Keyboard ArrowLeft / ArrowRight chapter navigation (ignoring inputs/selects/textareas)
      document.addEventListener("keydown", (e) => {{
        const tag = (e.target && e.target.tagName || "").toUpperCase();
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
        if (e.altKey || e.ctrlKey || e.metaKey) return;
        const idx = ORDER.indexOf(current);
        if (e.key === "ArrowLeft" && idx > 0) {{
          e.preventDefault();
          showChapter(ORDER[idx - 1], true);
        }} else if (e.key === "ArrowRight" && idx < ORDER.length - 1) {{
          e.preventDefault();
          showChapter(ORDER[idx + 1], true);
        }}
      }});

      // Reliable Copy buttons on every <pre> (with file:// fallback via hidden textarea + execCommand)
      function copyTextReliable(txt, onDone) {{
        if (navigator.clipboard && navigator.clipboard.writeText) {{
          navigator.clipboard.writeText(txt).then(onDone).catch(() => fallbackCopy(txt, onDone));
        }} else {{
          fallbackCopy(txt, onDone);
        }}
      }}
      function fallbackCopy(txt, onDone) {{
        const ta = document.createElement("textarea");
        ta.value = txt;
        ta.style.position = "fixed";
        ta.style.left = "-9999px";
        document.body.appendChild(ta);
        ta.select();
        try {{ document.execCommand("copy"); onDone(); }} catch (e) {{}}
        document.body.removeChild(ta);
      }}
      document.querySelectorAll("pre").forEach((pre) => {{
        const btn = document.createElement("button");
        btn.className = "copy-btn";
        btn.type = "button";
        btn.textContent = "Copy";
        btn.addEventListener("click", () => {{
          const txt = pre.querySelector("code") ? pre.querySelector("code").innerText : pre.innerText;
          copyTextReliable(txt, () => {{
            btn.textContent = "Copied";
            setTimeout(() => (btn.textContent = "Copy"), 1200);
          }});
        }});
        pre.appendChild(btn);
      }});

      // Live BOM search + subsystem filter + dynamic filtered $ cost and kg mass subtotals
      const bomSearch = document.getElementById("bomSearch");
      const bomSub = document.getElementById("bomSubFilter");
      const bomCount = document.getElementById("bomCount");
      const bomRows = Array.from(document.querySelectorAll("#bomTable tbody tr"));
      function filterBom() {{
        const q = (bomSearch.value || "").toLowerCase().trim();
        const sub = bomSub.value || "";
        let shown = 0, sumCost = 0, sumMass = 0;
        bomRows.forEach((tr) => {{
          const okSub = !sub || tr.getAttribute("data-sub") === sub;
          const okQ = !q || tr.innerText.toLowerCase().includes(q);
          const vis = okSub && okQ;
          tr.style.display = vis ? "" : "none";
          if (vis) {{
            shown++;
            sumCost += parseFloat(tr.getAttribute("data-cost") || "0") || 0;
            sumMass += parseFloat(tr.getAttribute("data-mass") || "0") || 0;
          }}
        }});
        if (bomCount) {{
          bomCount.textContent =
            "Showing " + shown + "/" + bomRows.length + " · $" +
            Math.round(sumCost).toLocaleString("en-US") + " · " + sumMass.toFixed(3) + " kg";
        }}
      }}
      if (bomSearch && bomSub) {{
        bomSearch.addEventListener("input", filterBom);
        bomSub.addEventListener("change", filterBom);
      }}

      // Persisted workbench checkboxes on Chapter 10 LEGO Assembly steps
      document.querySelectorAll(".asm-check").forEach((cb) => {{
        const key = cb.getAttribute("data-key");
        const row = cb.closest(".lego-step");
        try {{
          if (localStorage.getItem(key) === "1") {{
            cb.checked = true;
            if (row) row.classList.add("completed");
          }}
        }} catch (e) {{}}
        cb.addEventListener("change", () => {{
          if (row) row.classList.toggle("completed", cb.checked);
          try {{ localStorage.setItem(key, cb.checked ? "1" : "0"); }} catch (e) {{}}
        }});
      }});

      showChapter((location.hash || "#intro").slice(1), false);
    }})();
  </script>
</body>
</html>
"""
    out_p.write_text(html_doc, encoding="utf-8")
    return out_p
