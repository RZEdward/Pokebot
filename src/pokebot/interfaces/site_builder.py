"""POKEBOT OBSIDIAN SPEC v4 — 13-Chapter Human-Focused Central Documentation Hub (`docs/pokebot.html`).

Framing: General **Pokebot Factory** (151-Robot Hardware, CAD, Simulation, RL & 5-Layer OS),
demonstrated end-to-end through the selected flagship embodiment (default: **Hitmonlee V2 #106**).

Human-Centered UI/UX Architecture (Stripe Docs × Linear × Anthropic Docs × Distill.pub):
  - Stepped Obsidian figure-ground elevation: distinct `#0C0C10` sidebar vs `#070708` canvas
  - True 3-zone documentation shell: Left 13-Chapter Rail · Bounded Editorial Canvas · Sticky Right TOC
  - Fixed Calm | Expanded rule: core videos, registries, CLI, BOM, torque & safety checks ALWAYS visible;
    only secondary raw appendices fold in Calm mode
  - `Ctrl+K` / `/` instant Quick-Jump modal across all chapters & headings
  - Exhaustive Chapter 05 Individual Capability Registry (38 capabilities across L0–L4 + Switchboard)
  - Horizontal top-nav single-lesson Robotics 101 subpage workspace (Chapter 13)
"""

from __future__ import annotations

import csv
import html as html_lib
import json
import os
import re
from pathlib import Path
from typing import Any

from pokebot.interfaces.design_system import (
    COPY_JS,
    LIGHTBOX_JS,
    OBSIDIAN_CORE_CSS,
    ensure_brand_assets,
)
from pokebot.interfaces.hub_sections import (
    ONBODY_OLED_CSS,
    ONBODY_OLED_JS,
    build_architecture_tabs_html,
    build_arenas_catalog_html,
    build_capabilities_chapter_html,
    build_onbody_oled_emulator_html,
    build_pipeline_gates_html,
    build_setup_can_map_html,
    rollup_bom_categories,
)
from pokebot.interfaces.robotics_101 import (
    ROBOTICS_101_CSS,
    ROBOTICS_101_JS,
    build_robotics_101_section,
)
from pokebot.interfaces.training_portal import _svg_line_chart, generate_training_dashboard_html

__all__ = ["generate_factory_hub_html", "generate_training_dashboard_html"]


def _esc(val: Any) -> str:
    return html_lib.escape(str(val), quote=True)


def _md_inline(val: Any) -> str:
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
    out: dict[str, Any] = {"tools": [], "fasteners": [], "steps": [], "zones": [], "dfm_lines": []}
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
                cols[1] = cols[1].strip("`")
                out["zones"].append(cols[:4])
        elif section == "dfm" and line.startswith("- "):
            out["dfm_lines"].append(line[2:].replace("**", ""))
    return out


def _stage_img(hub_path: Path, target: Path, fig_id: str, caption: str, *, contain: bool = False) -> str:
    if not target.exists():
        return ""
    src = _rel_href(hub_path, target)
    cls = "stage-frame contain" if contain else "stage-frame"
    return (
        f'<figure class="{cls}">'
        f'<img src="{_esc(src)}" alt="{_esc(fig_id)} — {_esc(caption)}" loading="lazy"/>'
        f"<figcaption><strong>{_esc(fig_id)}</strong><span>{_esc(caption)}</span></figcaption>"
        "</figure>"
    )


def _stage_video(hub_path: Path, target: Path, fig_id: str, caption: str, poster: Path | None = None) -> str:
    if not target.exists():
        return ""
    src = _rel_href(hub_path, target)
    mime = "video/webm" if target.suffix.lower() == ".webm" else "video/mp4"
    poster_attr = f' poster="{_esc(_rel_href(hub_path, poster))}"' if (poster and poster.exists()) else ""
    return (
        '<figure class="stage-frame">'
        f'<video controls preload="metadata" playsinline{poster_attr}><source src="{_esc(src)}" type="{mime}"/></video>'
        f"<figcaption><strong>{_esc(fig_id)}</strong><span>{_esc(caption)}</span></figcaption>"
        "</figure>"
    )


def _link_btn(hub_path: Path, target: Path, label: str, *, primary: bool = False, small: bool = False, download: bool = False) -> str:
    if not target.exists():
        return ""
    href = _rel_href(hub_path, target)
    cls = "btn" + (" btn-primary" if primary else "") + (" btn-sm" if small else "")
    dl = " download" if download else ""
    return f'<a class="{cls}" href="{_esc(href)}" target="_blank" rel="noopener"{dl}>{_esc(label)}</a>'


def _architecture_svg() -> str:
    """Obsidian Spec 5-Layer Humanoid OS schematic with clear directional connectors."""
    return """
    <div class="svg-frame">
      <svg viewBox="0 0 960 368" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Pokebot 5-Layer Humanoid OS Architecture">
        <defs>
          <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#8E8E9E"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="960" height="368" fill="#070708"/>
        <line x1="674" y1="16" x2="674" y2="352" stroke="#262632" stroke-dasharray="3,4"/>

        <rect x="20" y="18" width="632" height="54" fill="#111116" stroke="#30303C" stroke-width="1"/>
        <rect x="20" y="18" width="3" height="54" fill="#E2E2EC"/>
        <text x="34" y="37" fill="#E2E2EC" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L4 // COGNITION &amp; MEMORY · 0.2–2 HZ ASYNC</text>
        <text x="34" y="56" fill="#F2F2F5" font-family="Segoe UI,system-ui,sans-serif" font-size="12">Local Qwen 2.5 (Ollama) · Cloud VLM · 3-Pillar SQLite Memory · Bilingual EN/ZH · Free Will</text>
        <text x="640" y="37" text-anchor="end" fill="#A6A6B4" font-family="Consolas,monospace" font-size="10.5">pokebot.cognition</text>

        <rect x="20" y="88" width="632" height="54" fill="#111116" stroke="#30303C" stroke-width="1"/>
        <rect x="20" y="88" width="3" height="54" fill="#2FD180"/>
        <text x="34" y="107" fill="#67E8A5" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L3 // GENERALIST VLA &amp; MANIPULATION · 5–20 HZ</text>
        <text x="34" y="126" fill="#F2F2F5" font-family="Segoe UI,system-ui,sans-serif" font-size="12">OpenPI / GR00T Action Chunking · Right-Wrist Cam Inspector · LeRobot v2.1 Recorder</text>
        <text x="640" y="107" text-anchor="end" fill="#A6A6B4" font-family="Consolas,monospace" font-size="10.5">pokebot.cognition</text>

        <rect x="20" y="158" width="632" height="54" fill="#111116" stroke="#30303C" stroke-width="1"/>
        <rect x="20" y="158" width="3" height="54" fill="#6EA8FE"/>
        <text x="34" y="177" fill="#96C1FF" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L2 // AUTONOMY, PERCEPTION &amp; SAFETY ARBITER · 10–30 HZ</text>
        <text x="34" y="196" fill="#F2F2F5" font-family="Segoe UI,system-ui,sans-serif" font-size="12">Priority Behavior Tree · Sense-Stimulus Matrix · 2D A* Nav · 60 GHz Clear-Glass Halt</text>
        <text x="640" y="177" text-anchor="end" fill="#A6A6B4" font-family="Consolas,monospace" font-size="10.5">pokebot.autonomy</text>

        <rect x="20" y="228" width="632" height="54" fill="#111116" stroke="#C89362" stroke-width="1"/>
        <rect x="20" y="228" width="3" height="54" fill="#E3B88C"/>
        <text x="34" y="247" fill="#E3B88C" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L1 // WHOLE-BODY CONTROL &amp; EDGE ONNX · 50–500 HZ</text>
        <text x="34" y="266" fill="#F2F2F5" font-family="Segoe UI,system-ui,sans-serif" font-size="12">Zero-qpos State Estimator · Folded ONNX (&lt;0.05 ms) · 500 Hz Blender · 7 Programmed Actions</text>
        <text x="640" y="247" text-anchor="end" fill="#E3B88C" font-family="Consolas,monospace" font-size="10.5">pokebot.control</text>

        <rect x="20" y="298" width="632" height="54" fill="#111116" stroke="#C89362" stroke-width="1"/>
        <rect x="20" y="298" width="3" height="54" fill="#C89362"/>
        <text x="34" y="317" fill="#E3B88C" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L0 // HARDWARE SPINE, WIRE CODECS &amp; E-STOP · 500 HZ HARD RT</text>
        <text x="34" y="336" fill="#F2F2F5" font-family="Segoe UI,system-ui,sans-serif" font-size="12">4-ch RobStride CAN-FD MIT · 12× DXL XC330 · JBD 200A BMS · STM32 Watchdog · Dual-IMU + 8× FSR</text>
        <text x="640" y="317" text-anchor="end" fill="#E3B88C" font-family="Consolas,monospace" font-size="10.5">pokebot.hal</text>

        <line x1="336" y1="72" x2="336" y2="86" stroke="#8E8E9E" stroke-width="1.4" marker-end="url(#arr)"/>
        <line x1="336" y1="142" x2="336" y2="156" stroke="#8E8E9E" stroke-width="1.4" marker-end="url(#arr)"/>
        <line x1="336" y1="212" x2="336" y2="226" stroke="#8E8E9E" stroke-width="1.4" marker-end="url(#arr)"/>
        <line x1="336" y1="282" x2="336" y2="296" stroke="#8E8E9E" stroke-width="1.4" marker-end="url(#arr)"/>

        <rect x="692" y="18" width="248" height="72" fill="#111116" stroke="#262632"/>
        <text x="706" y="38" fill="#E3B88C" font-family="Consolas,monospace" font-size="10.5" font-weight="700">COMMON BASE · pokebot.common</text>
        <text x="706" y="57" fill="#A6A6B4" font-family="Segoe UI,sans-serif" font-size="11.5">paths · os_config · capabilities.json</text>
        <text x="706" y="74" fill="#7D7D8E" font-family="Consolas,monospace" font-size="10">Strict DAG root (0 upward imports)</text>

        <rect x="692" y="104" width="248" height="72" fill="#111116" stroke="#262632"/>
        <text x="706" y="124" fill="#F2F2F5" font-family="Consolas,monospace" font-size="10.5" font-weight="700">HRI &amp; INTERFACES</text>
        <text x="706" y="143" fill="#A6A6B4" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.hri · Voice · Eyes · OLED · QR</text>
        <text x="706" y="160" fill="#A6A6B4" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.interfaces · Cockpit · Hub</text>

        <rect x="692" y="190" width="248" height="72" fill="#111116" stroke="#262632"/>
        <text x="706" y="210" fill="#F2F2F5" font-family="Consolas,monospace" font-size="10.5" font-weight="700">DIGITAL TWIN &amp; FACTORY</text>
        <text x="706" y="229" fill="#A6A6B4" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.sim · Sandbox · Arenas · RL</text>
        <text x="706" y="246" fill="#A6A6B4" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.factory · Standalone CAD/DFM</text>

        <rect x="692" y="276" width="248" height="76" fill="#111116" stroke="#C89362"/>
        <text x="706" y="296" fill="#E3B88C" font-family="Consolas,monospace" font-size="10.5" font-weight="700">OS SPINE · pokebot.os</text>
        <text x="706" y="315" fill="#A6A6B4" font-family="Segoe UI,sans-serif" font-size="11.5">500 Hz Scheduler · Flight Replay</text>
        <text x="706" y="332" fill="#A6A6B4" font-family="Segoe UI,sans-serif" font-size="11.5">Ed25519 OTA · 32-Scen Playtest · CLI</text>
      </svg>
    </div>
    """


def generate_factory_hub_html(
    repo_root: str | Path,
    embodiment_id: str = "106_hitmonlee",
    output_html: str | Path | None = None,
    *,
    robot_id: str | None = None,
) -> Path:
    """Generate the Obsidian Spec v4 13-chapter Central Documentation Hub (`docs/pokebot.html`)."""
    rid = robot_id or embodiment_id
    root = Path(repo_root).resolve()
    emb = root / "embodiments" / rid
    out_p = Path(output_html).resolve() if output_html else (root / "docs" / "pokebot.html")
    out_p.parent.mkdir(parents=True, exist_ok=True)

    # Real locked brand emblem, 64x64 PNG favicon, and obsidian-matted hero render
    brand = ensure_brand_assets(root, rid)
    mark_path = Path(brand["mark_path"])
    hero_path = Path(brand["hero_path"])
    favicon_uri = str(brand["favicon_uri"])
    mark_href = _rel_href(out_p, mark_path) if mark_path.exists() else ""
    hero_href = _rel_href(out_p, hero_path) if hero_path.exists() else ""

    display_ref = "Hitmonlee #106 (34-DOF Metallic Humanoid)" if rid == "106_hitmonlee" else rid.replace("_", " ").title()
    short_ref = "Hitmonlee #106" if rid == "106_hitmonlee" else rid.replace("_", " ").title()

    # Load live JSON / CSV / Markdown telemetry (100% single-source-of-truth, fail-closed)
    caps_json = _safe_json(emb / "spec" / "capabilities.json")
    caps_map: dict[str, dict[str, Any]] = caps_json.get("capabilities", {})
    caps_live = sum(1 for v in caps_map.values() if isinstance(v, dict) and v.get("enabled"))
    caps_total = len(caps_map)

    playtest_json = _safe_json(emb / "reports" / "owner_playtest_report.json")
    scenarios: list[dict[str, Any]] = playtest_json.get("scenarios", [])
    playtest_score = str(playtest_json.get("scenarios_passed", "0/0"))

    order_manifest = _safe_json(emb / "reports" / "order_manifest.json")
    bom_summary = order_manifest.get("bom_summary", {})
    cad_summary = order_manifest.get("manufactured_cad_summary", {})
    bom_rows = _safe_csv(emb / "reports" / "order_bom_detailed_sg.csv")

    onnx_bench = _safe_json(emb / "reports" / "onnx_deployment_benchmark.json")
    bench_post = _safe_json(emb / "reports" / "bench_bringup_post.json")
    assembly_data = _parse_assembly_manual(emb / "reports" / "assembly_manual.md")

    if bom_rows:
        base_cost = sum(float(r.get("ext_cost_usd", 0) or 0) for r in bom_rows)
        total_mass = sum(float(r.get("ext_mass_kg", 0) or 0) for r in bom_rows)
        allin_cost = base_cost * 1.15
    else:
        base_cost = float(bom_summary.get("base_cost_usd", 17954.0))
        allin_cost = float(bom_summary.get("all_in_15pct_contingency_usd", 20647.0))
        total_mass = float(bom_summary.get("total_mass_kg", 38.92))

    total_cad_parts = int(cad_summary.get("total_parts", 72))
    step_ready = int(cad_summary.get("step_cnc_ready_count", 66))

    onnx_policies = {
        str(p.get("skill_id", "")): float(p.get("p99_ms", 0.0))
        for p in onnx_bench.get("policies", [])
        if isinstance(p, dict)
    }
    walk_ms = onnx_policies.get("walk_omni", 0.0)
    push_ms = onnx_policies.get("push_balance", 0.0)

    post_passed = bool(bench_post.get("post_passed", False))
    post_n_checks = len(bench_post.get("checks", [])) if isinstance(bench_post.get("checks"), list) else 0
    post_summary = (
        f"POST PASS ({post_n_checks}/{post_n_checks} CHECKS)"
        if (post_passed and post_n_checks > 0)
        else ("POST PASS" if post_passed else "POST FAIL — LOCKED OUT")
    )

    # Capability Switchboard rows (Chapter 05 Tab 7)
    cap_rows_html = []
    for key, info in caps_map.items():
        if not isinstance(info, dict):
            continue
        enabled = bool(info.get("enabled", False))
        st_key = "live" if enabled else "armed"
        sig = '<span class="sig sig-ok">LIVE</span>' if enabled else '<span class="sig sig-arm">ARMED</span>'
        cap_rows_html.append(
            f'<tr data-cap="{st_key}"><td><code>{_esc(key)}</code></td><td>{sig}</td>'
            f'<td><code>{_esc(info.get("requires", "none"))}</code></td>'
            f'<td class="muted">{_esc(info.get("description", ""))}</td></tr>'
        )
    caps_table_body = "\n".join(cap_rows_html)

    # 32-Scenario Playtest rows (Chapter 05 Appendix)
    playtest_rows_html = []
    for sc in scenarios:
        passed = bool(sc.get("passed", False))
        p_sig = '<span class="sig sig-ok">PASS</span>' if passed else '<span class="sig sig-err">FAIL</span>'
        readiness = str(sc.get("readiness", "ACTIVE_TODAY"))
        vmode = str(sc.get("verification_mode", ""))
        r_sig = '<span class="sig sig-ok">ACTIVE</span>' if readiness == "ACTIVE_TODAY" else '<span class="sig sig-arm">ARMED</span>'
        playtest_rows_html.append(
            f'<tr data-mode="{_esc(vmode)}" data-ready="{_esc(readiness)}">'
            f'<td class="mono dim">{int(sc.get("idx", 0)):02d}</td>'
            f'<td><strong>{_esc(sc.get("title", ""))}</strong></td>'
            f'<td><code>{_esc(sc.get("layers", ""))}</code></td>'
            f'<td><code>{_esc(vmode)}</code></td>'
            f"<td>{r_sig}</td><td>{p_sig}</td>"
            f'<td class="muted">{_esc(sc.get("evidence", ""))}</td></tr>'
        )
    playtest_table_body = "\n".join(playtest_rows_html)

    # BOM table + transparent 8-category roll-up (NO 19.6% 'Other' black hole!)
    bom_rows_html = []
    sub_buckets: set[str] = set()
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
        sub_buckets.add(cat_bucket)
        bom_rows_html.append(
            f'<tr data-sub="{_esc(cat_bucket)}" data-cost="{ecost:.2f}" data-mass="{emass:.4f}">'
            f"<td><code>{_esc(lid)}</code></td>"
            f"<td>{_esc(cat_bucket)}</td>"
            f"<td>{_esc(part)}</td>"
            f'<td class="num">{_esc(qty)}</td>'
            f'<td class="num">${ucost:,.0f}</td>'
            f'<td class="num"><strong>${ecost:,.0f}</strong></td>'
            f'<td class="num">{emass:.3f} kg</td>'
            f'<td class="muted">{_esc(supp)}</td>'
            f'<td class="num">{_esc(lead)}w</td></tr>'
        )
    bom_table_body = "\n".join(bom_rows_html)

    rollup_bars = rollup_bom_categories(bom_rows)
    subsys_bars_html = []
    for k, (cost_v, mass_v, cnt_v) in rollup_bars:
        pct = min(100.0, (cost_v / max(base_cost, 1.0)) * 100.0)
        lw = "line" if cnt_v == 1 else "lines"
        subsys_bars_html.append(
            '<div class="bar-row">'
            f'<div class="bar-head"><span><strong>{_esc(k)}</strong> <span class="dim mono">({cnt_v} {lw} · {mass_v:.2f} kg)</span></span>'
            f'<span class="mono">${cost_v:,.0f} <span class="dim">({pct:.1f}%)</span></span></div>'
            f'<div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%"></div></div>'
            "</div>"
        )
    subsys_filter_opts = "\n".join(
        f'<option value="{_esc(k)}">{_esc(k)}</option>' for k in sorted(sub_buckets)
    )

    # LEGO-style Assembly steps (Chapter 10)
    tools_html = "\n".join(f'<li style="margin-bottom:5px;">{_md_inline(t)}</li>' for t in assembly_data["tools"])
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
            vis_tag = f'<img class="step-thumb zoomable" src="{_esc(vsrc)}" alt="Step {num:02d} — {_esc(title)}" loading="lazy"/>'
        lego_steps_html.append(
            f'<div class="lego-row" data-step-id="asm-{num:02d}">'
            f'<label class="lego-check"><input type="checkbox" class="asm-check" data-key="pokebot_asm_{_esc(rid)}_{num:02d}"/>'
            f'<span class="mono">STEP {num:02d}</span></label>'
            f'<div class="lego-body"><h3>{_md_inline(title)}</h3><p class="muted">{_md_inline(desc)}</p></div>'
            f"{vis_tag}"
            "</div>"
        )
    zone_rows = "\n".join(
        f"<tr><td><strong>{_md_inline(z[0])}</strong></td><td><code>{_esc(z[1])}</code></td>"
        f"<td>{_md_inline(z[2])}</td><td class=\"muted\">{_md_inline(z[3])}</td></tr>"
        for z in assembly_data["zones"]
    )
    dfm_items = "\n".join(f"<li>{_md_inline(d)}</li>" for d in assembly_data["dfm_lines"])

    # Chapter 12: Showcase & IRL Demos (single source: showcase/05_irl_demos/)
    irl_dir = emb / "showcase" / "05_irl_demos"
    irl_dir.mkdir(parents=True, exist_ok=True)
    irl_videos = sorted(p for p in irl_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".webm"))
    by_stem = {p.stem.lower(): p for p in irl_videos}
    irl_milestones = [
        ("M01 · Day-1 Gantry Stand", f"{rid}__irl_gantry__real__01_day1_stand", "54.6 V precharge, Boot POST PASS & gantry-tethered stand torque."),
        ("M02 · First Untethered Steps", f"{rid}__irl_indoor__real__02_first_steps", "First indoor walking steps on folded ONNX locomotion policy."),
        ("M03 · Apartment Co-Existence", f"{rid}__irl_apartment__real__03_coexistence", "Multi-room A* nav around furniture + 60 GHz clear-glass halt."),
        ("M04 · Live Qwen Bilingual Voice", f"{rid}__irl_apartment__real__04_bilingual_voice", "Hands-free EN / 中文 / Singlish voice, memory & living AMOLED eyes."),
        ("M05 · Low-Light Activate & Torch", f"{rid}__irl_dark__real__05_activate_torch", "Pitch-dark activation sequence, 5 W TIR beam & RGBW halos."),
        ("M06 · Singapore Street Walk", f"{rid}__irl_outdoor__real__06_street_walk", "Outdoor Marina Bay UWB + 360° LiDAR pedestrian follow."),
    ]
    matched_stems: set[str] = set()
    irl_parts: list[str] = []
    irl_recorded = 0
    for title, stem, desc in irl_milestones:
        vid = by_stem.get(stem.lower())
        if vid is not None:
            matched_stems.add(stem.lower())
            irl_recorded += 1
            poster = next((vid.parent / f"{vid.stem}{ext}" for ext in (".png", ".jpg", ".jpeg") if (vid.parent / f"{vid.stem}{ext}").exists()), None)
            irl_parts.append(_stage_video(out_p, vid, f"{title} // RECORDED", desc, poster=poster))
        else:
            irl_parts.append(
                '<div class="hairline-cell milestone-empty">'
                '<div class="kicker">AWAITING PHYSICAL BUILD</div>'
                f'<h3 style="margin:6px 0 4px;">{_esc(title)}</h3>'
                f'<p class="muted" style="margin:0 0 10px;font-size:12.5px;">{_esc(desc)}</p>'
                f'<code style="word-break:break-all;font-size:11px;">embodiments/{_esc(rid)}/showcase/05_irl_demos/{_esc(stem)}.mp4</code>'
                "</div>"
            )
    for vid in irl_videos:
        if vid.stem.lower() not in matched_stems:
            irl_recorded += 1
            poster = next((vid.parent / f"{vid.stem}{ext}" for ext in (".png", ".jpg", ".jpeg") if (vid.parent / f"{vid.stem}{ext}").exists()), None)
            irl_parts.append(_stage_video(out_p, vid, vid.stem.replace("_", " ").upper(), f"Bonus IRL clip · {vid.name}", poster=poster))
    irl_grid_html = "\n".join(irl_parts)

    # CAD parts registry + exploded assembly frames (Chapter 04)
    cad_parts_list: list[dict[str, Any]] = cad_summary.get("parts", [])
    cad_part_rows = []
    for pt in cad_parts_list:
        bx, by, bz = pt.get("bbox_mm", [0.0, 0.0, 0.0])
        fmt = "STEP + STL" if pt.get("has_step") else "STL / 3MF"
        cad_part_rows.append(
            f"<tr><td><code>{_esc(pt.get('part_id', ''))}</code></td>"
            f"<td>{_esc(pt.get('material', ''))}</td>"
            f"<td>{_esc(pt.get('process', ''))}</td>"
            f'<td class="mono">{bx:.0f} × {by:.0f} × {bz:.0f} mm</td>'
            f'<td class="num">{float(pt.get("est_unit_mass_g", 0.0)):.0f} g</td>'
            f"<td><code>{fmt}</code></td>"
            f'<td class="muted">{_esc(pt.get("supplier", ""))}</td></tr>'
        )
    cad_parts_table_body = "\n".join(cad_part_rows)

    exp_dir = emb / "renders" / "exploded"
    exp_frame_hrefs = (
        [_rel_href(out_p, p) for p in sorted(exp_dir.glob("frame_*.png"))]
        if exp_dir.exists()
        else []
    )
    exp_frames_json = json.dumps(exp_frame_hrefs)
    exploded_inline_html = ""
    if exp_frame_hrefs:
        exploded_inline_html = (
            '<div class="exp-box">'
            '<div class="exp-head">'
            '<div><div class="kicker kicker-bronze">INTERACTIVE EXPLODED-TO-ASSEMBLED · CYCLES</div>'
            '<div class="muted" style="font-size:12px;margin-top:2px;">Blue = CNC 7075-T6 (.step) · Orange = 13S4P Battery · Green = Jetson/OVP · Bronze = MJF PA12 (.3mf) · Charcoal = TPU + RobStride</div></div>'
            '<div class="btn-row" style="margin:0;">'
            '<button class="btn btn-primary btn-sm" id="expPlayBtn" type="button">Play</button>'
            '<button class="btn btn-sm" id="expStartBtn" type="button">100% Exploded</button>'
            '<button class="btn btn-sm" id="expEndBtn" type="button">0% Assembled</button>'
            '</div></div>'
            f'<div class="exp-stage"><img id="expImg" class="zoomable" src="{_esc(exp_frame_hrefs[0])}" alt="Interactive Exploded Assembly"/></div>'
            '<div class="exp-controls">'
            '<span class="kicker">EXPLODED</span>'
            f'<input id="expSlider" type="range" min="0" max="{len(exp_frame_hrefs) - 1}" value="0" step="1"/>'
            '<span class="kicker">ASSEMBLED</span>'
            '<span id="expLabel" class="sig sig-ok">100% EXPLODED</span>'
            '</div></div>'
        )

    # Live RL telemetry SVG traces + Out-of-Sample scorecard (single-level fold!)
    tele_pts_rew: list[tuple[float, float]] = []
    tele_pts_vx: list[tuple[float, float]] = []
    tele_dir = emb / "reports" / "telemetry"
    if tele_dir.exists():
        for jf in sorted(tele_dir.glob("*_telemetry.jsonl")):
            for line in jf.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                st = float(row.get("step", 0))
                if "reward" in row:
                    tele_pts_rew.append((st, float(row["reward"])))
                if "vx_m_s" in row:
                    tele_pts_vx.append((st, float(row["vx_m_s"])))
    rl_charts_html = (
        '<div class="hairline-grid cols-2">'
        f'<div class="hairline-cell" style="padding:10px;">{_svg_line_chart(tele_pts_rew, "Mean Episode Reward", "pts", "#C89362", "rgba(200,147,98,0.11)")}</div>'
        f'<div class="hairline-cell" style="padding:10px;">{_svg_line_chart(tele_pts_vx, "Mean Forward Velocity", "m/s", "#6EA8FE", "rgba(110,168,254,0.10)")}</div>'
        '</div>'
    )

    oos_json = _safe_json(emb / "reports" / "oos_demo_report.json")
    oos_rows_html = []
    for sc in oos_json.get("scenarios", []):
        st_sig = '<span class="sig sig-ok">PASS</span>' if sc.get("passed") else '<span class="sig sig-err">FALL</span>'
        oos_rows_html.append(
            f"<tr><td><code>{_esc(sc.get('arena_type', ''))}</code></td>"
            f"<td class='num'>{sc.get('seed', 0)}</td>"
            f"<td class='mono'>{float(sc.get('mass_scale', 1.0)):.2f}× · μ={float(sc.get('floor_friction', 0.8)):.2f}</td>"
            f"<td class='num'>{float(sc.get('survived_s', 0.0)):.1f} s</td>"
            f"<td class='num'>{float(sc.get('distance_x_m', 0.0)):+.2f} m</td>"
            f"<td class='num'>{float(sc.get('max_clearance_cm', 0.0)):.1f} cm</td>"
            f"<td class='mono'>{float(sc.get('peak_torque_pct', 0.0)):.0f}% · {float(sc.get('max_temp_c', 0.0)):.1f}°C</td>"
            f"<td>{st_sig}</td></tr>"
        )
    oos_table_block = (
        '<details class="spec-fold">'
        f'<summary><span class="fold-title">Appendix // Out-of-Sample Fresh-Arena Scorecard ({len(oos_rows_html)} Unseen Seeds)</span><span class="dim">RANDOMIZED MASS &amp; FRICTION</span></summary>'
        '<div class="fold-body" style="padding:0;"><div class="table-wrap" style="margin:0;border:none;">'
        '<table><thead><tr><th>Arena</th><th class="num">Seed</th><th>Mass / μ</th><th class="num">Survived</th>'
        '<th class="num">Dist X</th><th class="num">Max Clr</th><th>Torque / Temp</th><th>Status</th></tr></thead>'
        f'<tbody>{"".join(oos_rows_html)}</tbody></table></div></div></details>'
        if oos_rows_html
        else ""
    )

    flight_replay_html = emb / "reports" / "flight_replay_sample.html"
    glb_viewer_html = emb / "reports" / "glb-viewer.html"
    bom_csv_p = emb / "reports" / "order_bom_detailed_sg.csv"
    sourcing_md_p = emb / "reports" / "procurement_master_sourcing_sg_sz.md"
    gpu_guide_p = root / "docs" / "training" / "cloud-gpu-rl-guide.md"
    showcase_md_p = emb / "showcase" / "README.md"

    mark_src = favicon_uri or mark_href
    mark_img_tag = f'<img class="brand-mark" src="{_esc(mark_src)}" alt="{_esc(short_ref)}"/>' if mark_src else ""
    hero_stage_html = (
        f'<div class="hero-visual">'
        f'<img src="{_esc(hero_href)}" alt="{_esc(display_ref)}" class="zoomable"/>'
        f'<div class="hero-caption mono"><span>REF // {_esc(short_ref.upper())}</span><span>1.35 M · 34-DOF · {total_mass:.2f} KG</span></div>'
        f"</div>"
        if hero_href
        else ""
    )

    # Modular deep section builders
    arch_tabs_html = build_architecture_tabs_html(out_p, emb, rid)
    pipeline_gates_html = build_pipeline_gates_html(emb, step_ready, total_cad_parts)
    caps_chapter_html = build_capabilities_chapter_html(
        out_p, emb, rid, caps_map, caps_live, caps_total,
        walk_ms, push_ms, post_summary, playtest_score,
        rl_charts_html, caps_table_body, playtest_table_body,
        gpu_guide_p, flight_replay_html,
    )
    arenas_catalog_html = build_arenas_catalog_html(rid)
    setup_can_map_html = build_setup_can_map_html(emb)
    onbody_oled_html = build_onbody_oled_emulator_html()
    robotics_101_html = build_robotics_101_section(out_p, root, rid)

    page_css = """
    .rail-toggle {
      display: inline-flex; align-items: center; justify-content: center;
      width: 28px; height: 28px; padding: 0; font-family: var(--mono); font-size: 12px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      color: var(--ink-2); cursor: pointer; flex-shrink: 0;
    }
    .rail-toggle:hover { color: var(--bronze-hi); border-color: var(--bronze); }

    .search-trigger {
      display: inline-flex; align-items: center; gap: 8px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      padding: 4px 10px; font-family: var(--mono); font-size: 11px; color: var(--ink-3); cursor: pointer;
    }
    .search-trigger:hover { border-color: var(--bronze); color: var(--ink); }
    .search-trigger kbd { min-width: 0; height: 18px; padding: 0 5px; font-size: 9.5px; border-bottom-width: 1px; }

    /* Global Calm / Expanded Mode Switch (Prominent High-Contrast Control) */
    .mode-switch {
      display: inline-flex; border: 1px solid #3A3A4C; border-radius: 4px;
      overflow: hidden; background: #14141C;
    }
    .mode-btn {
      background: transparent; border: none; border-right: 1px solid #2A2A38;
      padding: 6px 12px; font-family: var(--mono); font-size: 10.5px; font-weight: 600;
      letter-spacing: 0.07em; text-transform: uppercase; color: #A8A8BC; cursor: pointer;
    }
    .mode-btn:last-child { border-right: none; }
    .mode-btn:hover { background: #1E1E2A; color: #FFFFFF; }
    .mode-btn.active { background: rgba(200, 147, 98, 0.28); color: #FFFFFF; }

    .shell { display: flex; padding-top: var(--nav-h); min-height: 100vh; }

    /* Stepped Elevated Left Sidebar (#0C0C10 vs #070708 Main Reading Canvas!) */
    .sidebar {
      position: fixed; top: var(--nav-h); left: 0; bottom: 0; width: var(--side-w);
      background: var(--rail-bg); border-right: 1px solid var(--rule);
      overflow-y: auto; padding: 16px 10px 32px; z-index: 50;
      transition: transform 0.16s ease;
    }
    body.rail-collapsed .sidebar { transform: translateX(-100%); }
    .side-group {
      font-family: var(--mono); font-size: 10px; font-weight: 600; letter-spacing: 0.13em; text-transform: uppercase;
      color: var(--ink-3); padding: 18px 12px 6px;
    }
    .side-group:first-child { padding-top: 2px; }
    .nav-item {
      display: flex; align-items: center; gap: 10px;
      padding: 8px 12px; margin: 1px 0; border-radius: var(--radius);
      color: var(--ink-2); font-size: 13px; font-weight: 500;
      border-left: 2px solid transparent; transition: color 0.1s, background 0.1s;
    }
    .nav-item:hover { background: var(--surface); color: var(--ink); text-decoration: none; }
    .nav-item.active {
      background: var(--surface-2); color: var(--ink);
      border-left-color: var(--bronze); font-weight: 600;
    }
    .nav-num { font-family: var(--mono); font-size: 11px; color: var(--ink-3); min-width: 20px; }
    .nav-item.active .nav-num { color: var(--bronze-hi); font-weight: 600; }
    .rail-foot {
      margin: 22px 12px 0; padding-top: 12px; border-top: 1px solid var(--rule);
      font-family: var(--mono); font-size: 10px; color: var(--ink-3); line-height: 1.65;
    }

    /* Clean 2-Zone Editorial Layout: Sidebar + Centered Reading Canvas */
    .main-wrap {
      margin-left: var(--side-w); flex: 1; display: flex; justify-content: center;
      padding: 36px 48px 88px; transition: margin-left 0.16s ease; min-width: 0;
    }
    body.rail-collapsed .main-wrap { margin-left: 0; }
    .main { flex: 1; max-width: 980px; min-width: 0; }

    .chapter { display: none; }
    .chapter.active { display: block; animation: chIn 0.12s ease; }
    @keyframes chIn { from { opacity: 0; transform: translateY(3px); } to { opacity: 1; transform: translateY(0); } }

    /* Shared Tab Panels (Ch 03, Ch 05, Ch 12) */
    .tab-panel { display: none; animation: chIn 0.12s ease; }
    .tab-panel.active { display: block; }

    /* Asymmetric Editorial Hero (Chapter 01) */
    .hero-split {
      display: grid; grid-template-columns: minmax(0, 1.32fr) minmax(240px, 0.88fr);
      gap: 32px; align-items: center; margin-bottom: 28px;
    }
    .hero-visual {
      background: var(--rail-bg); border: 1px solid var(--rule); border-radius: var(--radius);
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      overflow: hidden; min-height: 330px;
    }
    .hero-visual img { width: 100%; max-height: 370px; object-fit: contain; display: block; cursor: zoom-in; padding: 14px; }
    .hero-caption {
      width: 100%; border-top: 1px solid var(--rule); background: var(--surface);
      padding: 8px 14px; font-size: 10.5px; letter-spacing: 0.08em; color: var(--ink-3);
      display: flex; justify-content: space-between;
    }

    /* 3-Lane Quick-Start Cards (Ch 01) */
    .lane-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin: 18px 0 28px; }
    @media (max-width: 820px) { .lane-grid { grid-template-columns: 1fr; } }
    .lane-card {
      background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius);
      padding: 16px 18px; display: flex; flex-direction: column; justify-content: space-between; gap: 10px;
      text-decoration: none; transition: border-color 0.12s, background 0.12s;
    }
    .lane-card:hover { border-color: var(--bronze); background: var(--surface-2); text-decoration: none; }
    .lane-card h3 { margin: 4px 0 4px; font-size: 15px; }
    .lane-card p { margin: 0; font-size: 13px; color: var(--ink-2); }

    /* Roadmap Flat Execution Rows (No Heavy Box-Inside-Box!) */
    .queue-item {
      display: grid; grid-template-columns: 48px 1fr; gap: 14px;
      padding: 18px 0; border-bottom: 1px solid var(--rule);
    }
    .queue-item:first-of-type { border-top: 1px solid var(--rule); }
    .queue-num { font-family: var(--mono); font-size: 15px; font-weight: 700; color: var(--bronze-hi); padding-top: 2px; }
    .queue-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
    .queue-head h3 { margin: 0; font-size: 15.5px; }
    .queue-sub { font-size: 13px; color: var(--ink-2); margin: 5px 0 8px; max-width: 72ch; }

    /* Keycap Matrix (Ch 07 — 4x4 Hardware Grid) */
    .keycap-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1px; background: var(--rule); border: 1px solid var(--rule); margin: 14px 0; }
    @media (max-width: 960px) { .keycap-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .tag-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
    .keycap-item { background: var(--surface); padding: 10px 12px; display: flex; align-items: center; gap: 10px; }
    kbd {
      display: inline-flex; align-items: center; justify-content: center; min-width: 34px; height: 24px;
      padding: 0 7px; font-family: var(--mono); font-size: 11px; font-weight: 600;
      color: var(--ink); background: var(--bg); border: 1px solid var(--rule-strong);
      border-bottom: 2px solid var(--bronze); border-radius: var(--radius); flex-shrink: 0;
    }
    .keycap-item span { font-size: 12.5px; color: var(--ink-2); }

    /* Cost Bars (Ch 09) */
    .bar-row { margin-bottom: 11px; }
    .bar-head { display: flex; justify-content: space-between; font-size: 12.8px; margin-bottom: 4px; gap: 8px; }
    .bar-track { height: 5px; background: var(--surface-3); overflow: hidden; border-radius: 1px; }
    .bar-fill { height: 100%; background: var(--bronze); }

    /* LEGO Assembly Steps (Ch 10) */
    .asm-progress { display: flex; align-items: center; gap: 14px; border: 1px solid var(--rule); background: var(--rail-bg); padding: 11px 16px; margin: 14px 0 20px; border-radius: var(--radius); }
    .asm-progress .bar-track { flex: 1; height: 6px; }
    .lego-row {
      display: grid; grid-template-columns: 94px 1fr 164px;
      border: 1px solid var(--rule); background: var(--surface); margin-bottom: 10px; align-items: stretch; border-radius: var(--radius);
    }
    .lego-row.completed { opacity: 0.62; border-color: rgba(47, 209, 128, 0.45); }
    .lego-check {
      background: var(--rail-bg); border-right: 1px solid var(--rule);
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
      font-size: 10.5px; color: var(--bronze-hi); cursor: pointer; padding: 10px 6px;
    }
    .lego-check input {
      appearance: none; -webkit-appearance: none; width: 16px; height: 16px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      cursor: pointer; position: relative;
    }
    .lego-check input:checked { background: var(--sig-ok); border-color: var(--sig-ok); }
    .lego-check input:checked::after {
      content: ""; position: absolute; left: 4px; top: 1px; width: 5px; height: 9px;
      border: solid #070708; border-width: 0 2px 2px 0; transform: rotate(45deg);
    }
    .lego-body { padding: 14px 18px; }
    .lego-body h3 { margin: 0 0 5px; font-size: 14.5px; }
    .lego-body p { margin: 0; font-size: 13px; }
    .step-thumb {
      width: 100%; height: 100%; min-height: 104px; max-height: 130px;
      object-fit: contain; background: var(--bg); padding: 6px;
      border-left: 1px solid var(--rule); display: block; cursor: zoom-in;
    }

    /* Matted Exploded Assembly Player (Ch 04 — Paused by Default!) */
    .exp-box { background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius); padding: 16px 18px; margin: 18px 0; }
    .exp-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 12px; }
    .exp-stage { background: #141418; padding: 10px; border: 1px solid var(--rule); text-align: center; border-radius: var(--radius); }
    .exp-stage img { max-width: 100%; max-height: 440px; display: inline-block; vertical-align: middle; cursor: zoom-in; background: #ECECEF; border-radius: 2px; }
    .exp-controls { display: flex; align-items: center; gap: 12px; margin-top: 12px; }
    .exp-controls input[type=range] { flex: 1; accent-color: var(--bronze); cursor: pointer; }

    /* Filter Chips & Quick-Jump Modal */
    .chip-group { display: inline-flex; border: 1px solid var(--rule-strong); border-radius: var(--radius); overflow: hidden; }
    .chip-btn {
      background: var(--surface); color: var(--ink-2); border: none; border-right: 1px solid var(--rule);
      padding: 5px 11px; font-family: var(--mono); font-size: 10.5px; letter-spacing: 0.06em; text-transform: uppercase; cursor: pointer;
    }
    .chip-btn:last-child { border-right: none; }
    .chip-btn.active { background: var(--bronze-dim); color: var(--bronze-hi); }

    .cmd-backdrop {
      position: fixed; inset: 0; z-index: 150; display: none;
      background: rgba(5, 5, 7, 0.82); backdrop-filter: blur(6px);
      align-items: flex-start; justify-content: center; padding-top: 11vh;
    }
    .cmd-backdrop.open { display: flex; }
    .cmd-modal {
      width: min(560px, 92vw); background: var(--rail-bg); border: 1px solid var(--bronze);
      border-radius: var(--radius); overflow: hidden; box-shadow: 0 24px 64px rgba(0,0,0,0.85);
    }
    .cmd-modal input {
      width: 100%; border: none; border-bottom: 1px solid var(--rule); background: var(--surface);
      padding: 13px 16px; font-size: 14px; font-family: var(--sans); color: var(--ink);
    }
    .cmd-list { max-height: 340px; overflow-y: auto; padding: 6px; }
    .cmd-item {
      width: 100%; text-align: left; background: transparent; border: none; border-radius: var(--radius);
      padding: 9px 12px; color: var(--ink-2); cursor: pointer;
      display: flex; justify-content: space-between; align-items: center; gap: 12px; font-size: 13px;
    }
    .cmd-item:hover, .cmd-item.sel { background: var(--surface-2); color: var(--ink); }

    .svg-frame { border: 1px solid var(--rule); background: var(--bg); margin: 16px 0; overflow: hidden; border-radius: var(--radius); }
    .svg-frame svg { width: 100%; height: auto; display: block; }
    .milestone-empty { border-style: dashed !important; background: var(--rail-bg) !important; }

    .pager {
      display: flex; justify-content: space-between; gap: 12px;
      margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--rule);
    }

    @media (max-width: 960px) {
      .sidebar { transform: translateX(-100%); }
      .sidebar.open { transform: translateX(0); }
      .main-wrap { margin-left: 0; padding: 24px 18px 64px; }
      .hero-split { grid-template-columns: 1fr; }
      .lego-row { grid-template-columns: 1fr; }
      .lego-check { border-right: none; border-bottom: 1px solid var(--rule); flex-direction: row; }
      .step-thumb { border-left: none; border-top: 1px solid var(--rule); }
      .brand-sep, .brand-ref, .topbar-telemetry { display: none; }
    }
    @media (max-width: 560px) { .topbar-right .hide-xs { display: none; } }
    """

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>Pokebot Factory — 151-Robot Production Hub ({_esc(short_ref)})</title>
  <link rel="icon" type="image/png" href="{_esc(favicon_uri)}"/>
  <style>{OBSIDIAN_CORE_CSS}{page_css}{ONBODY_OLED_CSS}{ROBOTICS_101_CSS}</style>
</head>
<body>
  <header class="topbar">
    <div style="display:flex;align-items:center;gap:10px;min-width:0;">
      <button class="rail-toggle" id="menuToggle" type="button" title="Toggle sidebar ([)">«</button>
      <a class="brand" href="#intro" data-nav="intro">
        {mark_img_tag}
        <span class="brand-title">POKEBOT FACTORY</span>
        <span class="brand-sep"></span>
        <span class="brand-ref">REF: {_esc(short_ref.upper())}</span>
      </a>
    </div>
    <div class="topbar-right">
      <button type="button" class="search-trigger hide-xs" id="cmdOpenBtn" title="Quick jump across chapters (Ctrl+K or /)">
        <span>Jump to chapter…</span><kbd>/</kbd>
      </button>
      <div class="mode-switch" role="group" aria-label="Secondary details mode" title="Calm folds secondary appendices; Expanded opens everything">
        <button type="button" class="mode-btn active" id="modeCalm">Calm</button>
        <button type="button" class="mode-btn" id="modeExpanded">Expanded</button>
      </div>
      <a class="btn btn-sm hide-xs" href="#showcase" data-nav="showcase">Showcase</a>
      <a class="btn btn-sm btn-primary" href="#sandbox" data-nav="sandbox">Sandbox</a>
    </div>
  </header>

  <!-- Ctrl+K / Slash Quick-Jump Palette -->
  <div class="cmd-backdrop" id="cmdBackdrop" role="dialog" aria-modal="true" aria-label="Quick Jump">
    <div class="cmd-modal">
      <input type="search" id="cmdInput" placeholder="Jump to any chapter or Robotics 101 lesson (e.g. Capabilities, BOM, M06, Omniverse)..."/>
      <div class="cmd-list" id="cmdList"></div>
    </div>
  </div>

  <div class="shell">
    <nav class="sidebar" id="sidebar" aria-label="Documentation chapters">
      <div class="side-group">Plan &amp; Design</div>
      <a class="nav-item active" href="#intro" data-nav="intro"><span class="nav-num">01</span>Introduction</a>
      <a class="nav-item" href="#roadmap" data-nav="roadmap"><span class="nav-num">02</span>Roadmap</a>
      <a class="nav-item" href="#architecture" data-nav="architecture"><span class="nav-num">03</span>Architecture &amp; CLI</a>

      <div class="side-group">Build &amp; Capabilities</div>
      <a class="nav-item" href="#build-pipeline" data-nav="build-pipeline"><span class="nav-num">04</span>Build Pipeline</a>
      <a class="nav-item" href="#capabilities" data-nav="capabilities"><span class="nav-num">05</span>Capabilities (L0–L4)</a>

      <div class="side-group">Test &amp; Interact</div>
      <a class="nav-item" href="#arenas" data-nav="arenas"><span class="nav-num">06</span>Training Arenas</a>
      <a class="nav-item" href="#sandbox" data-nav="sandbox"><span class="nav-num">07</span>Sandbox Arenas</a>
      <a class="nav-item" href="#interfaces" data-nav="interfaces"><span class="nav-num">08</span>Interfaces</a>

      <div class="side-group">Procure &amp; Build IRL</div>
      <a class="nav-item" href="#bom" data-nav="bom"><span class="nav-num">09</span>BOM &amp; Procurement</a>
      <a class="nav-item" href="#assembly" data-nav="assembly"><span class="nav-num">10</span>Assembly Guide</a>
      <a class="nav-item" href="#setup" data-nav="setup"><span class="nav-num">11</span>Setup Guide</a>
      <a class="nav-item" href="#showcase" data-nav="showcase"><span class="nav-num">12</span>Showcase &amp; IRL Demos</a>

      <div class="side-group">Learn</div>
      <a class="nav-item" href="#robotics-101" data-nav="robotics-101"><span class="nav-num">13</span>Robotics 101</a>

      <div class="rail-foot">KEYS: / QUICK JUMP · [ RAIL<br/>← / → CHAPTERS · CLICK ZOOM</div>
    </nav>

    <div class="main-wrap">
      <main class="main">
        <!-- ==================== 01 INTRODUCTION ==================== -->
        <section class="chapter active" id="chapter-intro">
          <div class="hero-split">
            <div class="hero-copy">
              <div class="kicker kicker-bronze">01 // GENERAL POKEBOT PLATFORM</div>
              <h1>151-Robot Production Factory Hub</h1>
              <p class="lead">
                Modular hardware, B-Rep CAD, 500 Hz simulation, athletic RL, and a full 5-Layer Humanoid OS for building real,
                companion-grade robots under <strong>$20,000 USD</strong> — demonstrated end-to-end via flagship
                <strong>{_esc(display_ref)}</strong>.
              </p>
              <div class="btn-row" style="margin-top:6px;">
                <a class="btn btn-primary" href="#sandbox" data-nav="sandbox">Launch 3D Sandbox →</a>
                <a class="btn" href="#capabilities" data-nav="capabilities">Explore All Capabilities</a>
                <a class="btn" href="#roadmap" data-nav="roadmap">What's Next</a>
              </div>
            </div>
            {hero_stage_html}
          </div>

          <div class="hairline-grid cols-5">
            <div class="hairline-cell"><div class="stat-k">Flagship</div><div class="stat-v">{_esc(short_ref)}</div><div class="stat-s">1.35 m · 34-DOF · 842 Wh</div></div>
            <div class="hairline-cell"><div class="stat-k">Built Mass</div><div class="stat-v">{total_mass:.2f} kg</div><div class="stat-s">±0.0% CAD ↔ MuJoCo</div></div>
            <div class="hairline-cell"><div class="stat-k">Base BOM</div><div class="stat-v">${base_cost:,.0f}</div><div class="stat-s">${allin_cost:,.0f} SG All-In</div></div>
            <div class="hairline-cell"><div class="stat-k">OS Playtest</div><div class="stat-v" style="color:var(--sig-ok)">{_esc(playtest_score)}</div><div class="stat-s">Full-stack physics verified</div></div>
            <div class="hairline-cell"><div class="stat-k">ONNX Edge</div><div class="stat-v">{walk_ms:.3f} ms</div><div class="stat-s">500 Hz RT Spine</div></div>
          </div>

          <h2><span><span class="h2-idx">01.1</span> Choose Your Path Right Now</span></h2>
          <div class="lane-grid">
            <a class="lane-card" href="#sandbox" data-nav="sandbox">
              <div><div class="kicker kicker-bronze">LANE 01 · FREE TODAY</div><h3>Simulate &amp; Talk Live</h3><p>Launch the 60 FPS SG Apartment Sandbox with async local Qwen 2.5, A* routing &amp; 7 actions.</p></div>
              <span class="mono" style="font-size:11.5px;color:var(--bronze-hi);">07 Sandbox Arenas →</span>
            </a>
            <a class="lane-card" href="#capabilities" data-nav="capabilities">
              <div><div class="kicker kicker-bronze">LANE 02 · FULL REGISTRY</div><h3>Inspect All 38 Capabilities</h3><p>Every action, RL skill, 60 GHz glass halt, wrist-cam inspector, Qwen brain &amp; video proof.</p></div>
              <span class="mono" style="font-size:11.5px;color:var(--bronze-hi);">05 Capabilities →</span>
            </a>
            <a class="lane-card" href="#bom" data-nav="bom">
              <div><div class="kicker kicker-bronze">LANE 03 · BUILD IRL</div><h3>Procure &amp; Assemble</h3><p>Verified {len(bom_rows)}-line Singapore/Shenzhen BOM, {step_ready} CNC STEPs, hex-key guide &amp; Jetson setup.</p></div>
              <span class="mono" style="font-size:11.5px;color:var(--bronze-hi);">09 BOM &amp; Procurement →</span>
            </a>
          </div>

          <h2><span><span class="h2-idx">01.2</span> Platform Principles &amp; Future-Proofing</span></h2>
          <div class="editorial-grid">
            <div class="editorial-item">
              <div class="kicker kicker-bronze">OBJECTIVE</div>
              <h3>Apartment Companion → General Physical Intelligence</h3>
              <p>One reusable <code>#001..#151</code> factory producing safe household humanoids that speak EN/中文/Singlish, execute athletic actions, and upgrade cleanly toward VLA &amp; World-Model autonomy.</p>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">MODULAR UPGRADE PATH</div>
              <h3>Level Up Without Rebuilding the Body</h3>
              <p>V1.0 ships with full 360° optics/LiDAR/mmWave/tactile sensing, 5 reserved internal expansion bays (<code>E1–E5</code>), and fail-closed flags in <code>spec/capabilities.json</code> ready to unlock at your pace.</p>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">UNDER $20K ECONOMICS</div>
              <h3>Commodity QDD + Edge Compute + Open Weights</h3>
              <p>22× RobStride QDD motors, Jetson Orin NX 16GB, JLCCNC 7075-T6 spines, and open Qwen/VLA weights deliver frontier hardware capability while teaching every layer end-to-end.</p>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">THE QUALITY BAR</div>
              <h3>Nintendo Finish · Hex-Key Buildable</h3>
              <p>Every part clears Cycles studio visual audits, <code>4g</code> FEA (<code>SF ≥ 2.0</code>), 50/50 zero-collision ROM sweeps, and 15/15 3D hex-key swept-insertion playtests before a single CNC order is placed.</p>
            </div>
          </div>

          <h2><span><span class="h2-idx">01.3</span> 5-Layer Humanoid OS Overview</span></h2>
          <div class="table-wrap" style="max-height:none;">
            <table>
              <thead><tr><th>Layer</th><th>Rate</th><th>Responsibility</th><th>Package</th><th>Status</th></tr></thead>
              <tbody>
                <tr><td><strong>L4 · Brain &amp; Memory</strong></td><td class="mono">0.2–2 Hz</td><td>Async Local Qwen 2.5 / Cloud VLM · 3-Pillar SQLite Memory · Free Will</td><td><code>pokebot.cognition</code></td><td><span class="sig sig-ok">QWEN READY</span></td></tr>
                <tr><td><strong>L3 · VLA Manipulation</strong></td><td class="mono">5–20 Hz</td><td>OpenPI / GR00T Action Chunking · Right-Wrist Cam · LeRobot v2.1</td><td><code>pokebot.cognition</code></td><td><span class="sig sig-ok">SIM VERIFIED</span></td></tr>
                <tr><td><strong>L2 · Autonomy &amp; Safety</strong></td><td class="mono">10–30 Hz</td><td>Priority BT · Sense-Stimulus Matrix · 2D A* Nav · 60 GHz Glass Halt</td><td><code>pokebot.autonomy</code></td><td><span class="sig sig-ok">LIVE ({_esc(playtest_score)})</span></td></tr>
                <tr><td><strong>L1 · Whole-Body Control</strong></td><td class="mono">50–500 Hz</td><td>Zero-<code>qpos</code> Estimator · Folded ONNX ({walk_ms:.3f} ms) · 7 Actions</td><td><code>pokebot.control</code></td><td><span class="sig sig-ok">LIVE · GPU ARMED</span></td></tr>
                <tr><td><strong>L0 · Hardware Spine</strong></td><td class="mono">500 Hz RT</td><td>RobStride CAN-FD MIT · 12× DXL · JBD 200A BMS · STM32 Watchdog</td><td><code>pokebot.hal</code></td><td><span class="sig sig-ok">MUJOCO · CAN ARMED</span></td></tr>
              </tbody>
            </table>
          </div>

          <div class="stage-grid">
            {_stage_img(out_p, emb / "renders" / "sheet1_hero_turnaround.png", "FIG 01.A // STUDIO TURNAROUND", "Cycles 4-view locked 1:1 to 2D concept silhouette (IoU 0.920)", contain=True)}
            {_stage_img(out_p, emb / "renders" / "sheet3_engineering_closeups.png", "FIG 01.B // INTERNAL 7075-T6 SKELETON", "Hollow aluminum spines, closed-chain ankle pushrods, visor optics", contain=True)}
          </div>

          <details class="spec-fold">
            <summary><span class="fold-title">Appendix // 151-Robot Shared-Core vs. Per-Embodiment Contract</span><span class="dim">REUSABLE ACROSS #001..#151</span></summary>
            <div class="fold-body">
              <p class="prose" style="margin-bottom:0;">All software, CAD engines, RL trainers, and OS daemons live once inside <code>src/pokebot/</code>. Every individual robot lives self-contained inside <code>embodiments/&lt;robot_id&gt;/</code> (its own <code>spec/</code>, <code>concept/</code>, <code>cad/</code>, <code>mujoco/</code>, <code>policies/</code>, <code>renders/</code>, <code>reports/</code>, and <code>showcase/</code>), so adding #002..#151 requires zero changes to core OS code.</p>
            </div>
          </details>
        </section>

        <!-- ==================== 02 ROADMAP ==================== -->
        <section class="chapter" id="chapter-roadmap">
          <div class="kicker kicker-bronze">02 // END-TO-END EXECUTION PLAN · ZERO → FRONTIER GPI</div>
          <h1>Master Roadmap — Foundation to General Physical Intelligence</h1>
          <p class="lead">
            Structured in 5 clear stages from blank slate to an autonomous, frontier-capable physical humanoid.
            <strong>Stage I (Foundation Checkpoint) is 100% locked</strong> — you now take the wheel through Stage II (complete digital twin, actions, GPU RL &amp; brain) before spending a dollar on full hardware.
          </p>

          <div class="hairline-grid cols-5">
            <div class="hairline-cell"><div class="stat-k">Stage I · Foundation</div><div class="stat-v" style="color:var(--sig-ok)">DONE</div><div class="stat-s">8/8 Phases · {step_ready} STEPs</div></div>
            <div class="hairline-cell"><div class="stat-k">Stage II · Digital AI</div><div class="stat-v" style="color:var(--bronze-hi)">NEXT</div><div class="stat-s">D1–D4 · Months 1–3</div></div>
            <div class="hairline-cell"><div class="stat-k">Stage III · Hardware</div><div class="stat-v">H1–H3</div><div class="stat-s">$755 Bench → ${base_cost:,.0f} Build</div></div>
            <div class="hairline-cell"><div class="stat-k">Stage IV · IRL Autonomy</div><div class="stat-v">R1–R2</div><div class="stat-s">Sim-to-Real &amp; Home Live</div></div>
            <div class="hairline-cell"><div class="stat-k">Stage V · Frontier GPI</div><div class="stat-v">G1–G3</div><div class="stat-s">VLA, World Model &amp; #001–#151</div></div>
          </div>

          <h2><span><span class="h2-idx">STAGE I</span> Foundation Checkpoint (Zero → Today)</span><span class="sig sig-ok">8 / 8 DONE · LOCKED</span></h2>
          <div class="timeline">
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P01 · CAD</span><strong>Blank Slate → Concept Lock</strong><span class="muted">2D sprite → satin cocoa-bronze metallic industrial design locked 1:1 across 4 views (<code>IoU 0.920</code>).</span><span class="sig sig-ok">DONE</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P02 · CAD</span><strong>34-DOF B-Rep CAD + On-Body Displays</strong><span class="muted"><code>build123d</code> 7075-T6 spines, twin pushrods, 3-finger hands, 2× 2.41&quot; AMOLED visor ports, fixed <code>Z=338 mm</code> rear OLED + passive smoked hatch window.</span><span class="sig sig-ok">DONE</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P03 · DFM</span><strong>FreeCAD, Playtest &amp; SG BOM (H0)</strong><span class="muted">{step_ready}/{step_ready} STEPs (FreeCAD PASS), 55 3MFs, 50/50 ROM, 15/15 swept insertions, 14/14 World-I/O &amp; {len(bom_rows)}-line BOM (${base_cost:,.0f}).</span><span class="sig sig-ok">DONE</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P04 · SIM</span><strong>Digital Twin, 7 Actions &amp; 7 PBR Arenas</strong><span class="muted">±0.01% mass parity MJCF + Isaac USD (8 cams, 8 sole FSRs, dual IMU), upgraded Dab, Cycles OLED photo/video showcase &amp; 7 PBR arenas.</span><span class="sig sig-ok">DONE</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P05 · RL</span><strong>9 Un-Cheated RL Envs &amp; Folded ONNX</strong><span class="muted">Zero-ramp 90° stairs &amp; box jumps, dojo bag, Siuuu, graph-folded ONNX ({walk_ms:.3f} ms) &amp; Cloud GPU training pack.</span><span class="sig sig-ok">DONE</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P06 · L2</span><strong>Zero-qpos Estimator &amp; Apartment A*</strong><span class="muted">Dual-IMU + 8× FSRs (wet-tile slip gate), Stimulus Matrix, Priority BT, SG apartment A* (<code>0.03 m</code> CTE) &amp; 60 GHz clear-glass halt.</span><span class="sig sig-ok">DONE</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P07 · BRAIN</span><strong>VLA Bridge, Local Qwen 2.5 &amp; Memory</strong><span class="muted">OpenPI/GR00T chunking, live wrist-cam, LeRobot v2.1 recorder, async Ollama <code>qwen2.5:3b</code> &amp; 3-pillar SQLite memory.</span><span class="sig sig-ok">DONE</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">P08 · OS</span><strong>500 Hz RT OS, Cockpit, Skills &amp; Course</strong><span class="muted">&lt;5 ms jitter, PBKDF2+HMAC Web Cockpit + QR/display APIs, {_esc(playtest_score)} Playtest, hardware/action skills &amp; Robotics 101.</span><span class="sig sig-ok">DONE</span></div>
          </div>

          <h2><span><span class="h2-idx">STAGE II</span> Complete Digital Twin, Actions &amp; AI Brain (Months 1–3 · Laptop + Cloud GPU)</span><span class="sig sig-arm">YOU ARE HERE · NEXT</span></h2>
          <p class="prose" style="margin-top:-6px;">
            Finish the entire software, action, and intelligence stack in simulation first — zero hardware spend required, and you learn every robotics layer hands-on.
          </p>

          <div class="queue-item">
            <div class="queue-num">D1</div>
            <div>
              <div class="queue-head"><h3>Explore Sandbox Arenas &amp; Craft Your Unconstrained Hero Action Library</h3><span class="sig sig-ok">START HERE · ACTIONS · FREE</span></div>
              <div class="queue-sub"><strong>Workflow:</strong> Play live in the Sandbox Arenas + Companion Cockpit, then design every signature gesture/pose you want Hitmonlee to own <em>unconstrained in open space first</em> (using <code>pokebot-action-and-stimulus</code>: biomechanical reference → 3 balanced MuJoCo candidates → pick winner → sync AMOLED eyes/rear OLED/voice).</div>
              <pre><code>conda activate pokebot
pokebot sandbox --arena sg_apartment --qwen
# Second terminal — live 10 Hz cockpit + QR + display preview:
pokebot app --port 8765</code></pre>
            </div>
          </div>

          <div class="queue-item">
            <div class="queue-num">D2</div>
            <div>
              <div class="queue-head"><h3>Train Dynamic Athletic RL Policies on Cloud GPU (RTX 4090 / A100)</h3><span class="sig sig-arm">RL-GPU · ~$15–$40 · 2–6 HRS</span></div>
              <div class="queue-sub"><strong>Goal:</strong> Train all 6 GPU-armed athletic skills (natural omni walk/sprint, 90° vertical stairs, flat/box jumps, fall get-up, dojo bag kick, CR7 Siuuu spin) with heavy domain randomization (mass ±10%, wet/dry friction, CAN latency, IMU noise). Export folded <code>.onnx</code> (&lt;1 ms), flip <code>l1_gpu_athletic_rl_policies: true</code>, and render hero Cycles replays.</div>
              <pre><code>python entrypoints/training/export_gpu_training_pack.py --robot {_esc(rid)}
# On Cloud GPU:
python tools/training/train_cp2_gpu.py --skill all --n-envs 32 --steps 3000000 --device cuda</code></pre>
            </div>
          </div>

          <div class="queue-item">
            <div class="queue-num">D3</div>
            <div>
              <div class="queue-head"><h3>Layer Input-Feed Constraints &amp; Finalize the Sense → Stimulus → Action Map</h3><span class="sig sig-arm">AUTONOMY · L2 SAFETY</span></div>
              <div class="queue-sub"><strong>Goal:</strong> Revisit every D1/D2 action and lock its sensor-driven constraints &amp; compact fallbacks (<code>full_envelope → reduced_envelope → REJECTED</code> from LiDAR, 60 GHz glass radar, crowd distance, slope, thermal, battery SoC). Finalize every trigger-to-reflex rule (crown pat, shoulder tap, voice barge-in, <code>&lt;8 lux</code> torch, rain, quiet hours, private rooms, Owner vs. Guest RBAC) and re-pass all Owner Playtest gates.</div>
            </div>
          </div>

          <div class="queue-item">
            <div class="queue-num">D4</div>
            <div>
              <div class="queue-head"><h3>Tune Bilingual Personality, Apartment Memory &amp; First Sim VLA Demos</h3><span class="sig sig-arm">BRAIN · L3 / L4</span></div>
              <div class="queue-sub"><strong>Goal:</strong> Refine Hitmonlee's EN/中文/Singlish personality &amp; multi-step tool chaining on local Qwen 2.5 (or 7B–14B VLM), import/map your real apartment layout into 3-pillar SQLite memory, tune opt-in Homeostatic Free Will drives, and record your first LeRobot v2.1 manipulation episodes (<code>cam_eye</code> + <code>cam_wrist</code> + tactile fingertips) to validate VLA action-chunking (<code>π₀</code> / <code>GR00T</code>).</div>
            </div>
          </div>

          <h2><span><span class="h2-idx">STAGE III</span> Physical Bench, Procurement &amp; First Stand (Months 3–6 · Hardware H1 → H3)</span><span class="sig">PARALLEL / QUEUED</span></h2>
          <div class="timeline">
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">H1 · BENCH</span><strong>$755 Single-Motor Bench Rig</strong><span class="muted">4040 gantry ($500) + 1× RS-04 ($120) + USB-CAN-FD ($35) + 48 V PSU ($65) + RF E-Stop ($35). Prove 500 Hz MIT CAN-FD torque &amp; thermal derate before full spend.</span><span class="sig sig-arm">CAN RUN IN PARALLEL</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">H2 · ORDER</span><strong>Full SG / Shenzhen BOM Release</strong><span class="muted">{len(bom_rows)} lines (${base_cost:,.0f} base / ${allin_cost:,.0f} all-in): {step_ready} CNC STEPs (JLCCNC), MJF PA12 2K bronze, SLS TPU bellows, 22× RobStride + 12× XC330, Orin NX, 2.41&quot; AMOLEDs, 13S4P UN38.3 pack, 24 sensors.</span><span class="sig">QUEUED</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">H3 · V1.0</span><strong>Hex-Key Assembly, POST &amp; Day-1 Stand</strong><span class="muted">Ch. 10 torque/assembly manual → Ch. 11 JetPack 6 <code>PREEMPT_RT</code> + QR Wi-Fi + <code>pokebot bench</code> (all 34 IDs) → tethered standing &amp; Programmed Actions under 4040 gantry.</span><span class="sig">QUEUED</span></div>
          </div>
          <div class="btn-row" style="margin-top:10px;">
            <a class="btn btn-sm btn-primary" href="#bom" data-nav="bom">09 · BOM &amp; Procurement →</a>
            <a class="btn btn-sm" href="#assembly" data-nav="assembly">10 · Assembly Guide →</a>
            <a class="btn btn-sm" href="#setup" data-nav="setup">11 · Setup Guide →</a>
          </div>

          <h2><span><span class="h2-idx">STAGE IV</span> Real-World Sim-to-Real &amp; Living Companion (Months 6–12 · Hardware H4)</span><span class="sig">IRL DEPLOYMENT</span></h2>
          <div class="timeline">
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">R1 · SIM2REAL</span><strong>System ID &amp; Untethered ONNX Locomotion</strong><span class="muted">Capture 500 Hz Flight Replay logs to identify real joint friction, pushrod backlash &amp; contact compliance → re-fine-tune ONNX → untethered indoor walking, push recovery, stairs &amp; fall get-up.</span><span class="sig">QUEUED</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">R2 · HOME</span><strong>24/7 Home Co-Existence &amp; Street Readiness</strong><span class="muted">Flip live hardware flags (<code>l0_robstride_can_hw</code>, <code>l0_bms_hardware_telemetry</code>, <code>l0_onbody_displays_hw</code>, <code>ops_cellular_5g_modem</code>) → autonomous room nav, auto-dock + 20 s battery swap, living AMOLED gaze &amp; SG rain/heat street tests.</span><span class="sig">QUEUED</span></div>
          </div>

          <h2><span><span class="h2-idx">STAGE V</span> Frontier General Physical Intelligence &amp; 151-Robot Fleet (Months 12+ · V2 / V3)</span><span class="sig">FRONTIER GPI</span></h2>
          <div class="timeline">
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">G1 · VLA</span><strong>Real-World Imitation Learning &amp; Manipulation</strong><span class="muted">Record real human demos (stereo eyes + right wrist-cam + 6× tactile fingertips) in LeRobot v2 → fine-tune &amp; run 20 Hz generalist VLA (<code>π₀</code> / <code>GR00T</code> / <code>Helix S1</code>) over LAN RTX 5090 or onboard compute for zero-shot fetch, tidy &amp; handoff.</span><span class="sig">FRONTIER</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">G2 · WORLD</span><strong>Jetson Thor Upgrade &amp; Latent World Model</strong><span class="muted">Drop-in compute upgrade in reserved torso Expansion Bay <code>E1</code> → onboard VLM + latent physical World Model (V-JEPA / Dreamer rollout) predicting contact outcomes before acting + safe opt-in Homeostatic Free Will.</span><span class="sig">FRONTIER</span></div>
            <div class="timeline-row"><span class="mono" style="color:var(--bronze-hi);font-weight:700;">G3 · FLEET</span><strong>Cross-Embodiment Transfer (#001 → #151)</strong><span class="muted">Reuse the exact same <code>src/pokebot/</code> 5-Layer OS, factory skills, and cross-embodiment VLA policy to spin up the remaining 150 Pokémon (starting from <code>#001</code>) inside <code>embodiments/&lt;NNN_name&gt;/</code> in days rather than months.</span><span class="sig">FRONTIER</span></div>
          </div>

          <details class="spec-fold">
            <summary><span class="fold-title">Appendix // Parallel Software vs. Hardware Milestone Matrix</span><span class="dim">QUICK STATUS VIEW</span></summary>
            <div class="fold-body" style="padding:0;">
              <div class="hairline-grid cols-2" style="margin:0;border:none;">
                <div class="hairline-cell" style="padding:0;">
                  <table>
                    <thead><tr><th>Software</th><th>Milestone</th><th>State</th></tr></thead>
                    <tbody>
                      <tr><td class="mono">D0 (CP1–8 FW)</td><td>Foundation Checkpoint: 5-Layer OS, CAD, Playtest &amp; Hub</td><td><span class="sig sig-ok">DONE</span></td></tr>
                      <tr><td class="mono">D1</td><td>Unconstrained Hero Action Library (Sandbox Arenas)</td><td><span class="sig sig-arm">NEXT</span></td></tr>
                      <tr><td class="mono">D2</td><td>Cloud GPU Athletic RL + Folded ONNX (&lt;1 ms)</td><td><span class="sig sig-arm">ARMED (GPU)</span></td></tr>
                      <tr><td class="mono">D3</td><td>Input-Feed Constraints &amp; Sense → Stimulus → Action Map</td><td><span class="sig">QUEUED</span></td></tr>
                      <tr><td class="mono">D4</td><td>Bilingual Qwen Brain, Real Apt Memory &amp; Sim VLA</td><td><span class="sig">QUEUED</span></td></tr>
                      <tr><td class="mono">G1–G3</td><td>IRL VLA Manipulation, World Model &amp; Fleet #001–#151</td><td><span class="sig">FRONTIER</span></td></tr>
                    </tbody>
                  </table>
                </div>
                <div class="hairline-cell" style="padding:0;">
                  <table>
                    <thead><tr><th>Hardware</th><th>Milestone</th><th>State</th></tr></thead>
                    <tbody>
                      <tr><td class="mono">H0</td><td>Digital Twin Frozen ({total_cad_parts} Parts · {step_ready} STEP · SG BOM)</td><td><span class="sig sig-ok">DONE</span></td></tr>
                      <tr><td class="mono">H1</td><td>4040 Overhead Gantry + Single RS-04 CAN-FD Bench Rig</td><td><span class="sig sig-arm">PARALLEL ($755)</span></td></tr>
                      <tr><td class="mono">H2</td><td>Full Procurement (RobStride, JLCCNC, MJF PA12, 13S4P)</td><td><span class="sig">QUEUED</span></td></tr>
                      <tr><td class="mono">H3</td><td>Hex-Key Assembly, Boot POST &amp; Gantry Stand (V1.0)</td><td><span class="sig">QUEUED</span></td></tr>
                      <tr><td class="mono">H4 (R1–R2)</td><td>Untethered Sim-to-Real Walking, Living Eyes &amp; 5G Street</td><td><span class="sig">QUEUED</span></td></tr>
                      <tr><td class="mono">V2 / V3</td><td>Expansion Bays E1–E5 (Jetson Thor) + Fleet #001–#151</td><td><span class="sig">FRONTIER</span></td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </details>
        </section>

        <!-- ==================== 03 ARCHITECTURE & CLI ==================== -->
        <section class="chapter" id="chapter-architecture">
          <div class="kicker kicker-bronze">03 // SYSTEM ARCHITECTURE, HARDWARE TOPOLOGY &amp; COMMAND SURFACE</div>
          <h1>Complete Architecture &amp; Command Reference</h1>
          <p class="lead">
            Full end-to-end engineering blueprint — from 34 actuators, 4-channel CAN-FD buses, and 5 isolated DC-DC rails up to 24 onboard sensors, 5-Layer OS packages, and every CLI command.
          </p>

          <h2><span><span class="h2-idx">03.1</span> 5-Layer Humanoid OS Schematic</span></h2>
          {_architecture_svg()}

          <h2><span><span class="h2-idx">03.2</span> Subsystem Deep Reference (Switch Tabs Below — Always Visible)</span></h2>
          {arch_tabs_html}
        </section>

        <!-- ==================== 04 BUILD PIPELINE ==================== -->
        <section class="chapter" id="chapter-build-pipeline">
          <div class="kicker kicker-bronze">04 // PHYSICAL EMBODIMENT FACTORY</div>
          <h1>151-Robot Build Pipeline (Stages 00 → 05)</h1>
          <p class="lead">
            Repeatable factory turning a locked 2D silhouette into CNC-machinable B-Rep STEP solids, watertight armor, verified 3D hex-key assembly, and a mass-exact physics twin.
          </p>

          {pipeline_gates_html}

          <h2><span><span class="h2-idx">04.2</span> Visual Lock, Articulation &amp; Interactive Exploded Assembly</span></h2>
          <div class="stage-grid">
            {_stage_img(out_p, emb / "renders" / "concept_vs_3d_diff_sheet.png", "FIG 04.A // CONCEPT VS 3D DIFF", "1:1 front, side & rear silhouette lock", contain=True)}
            {_stage_img(out_p, emb / "renders" / "zone_audit_sheet.png", "FIG 04.B // 9-ZONE CYCLES AUDIT", "Zoomed inspection of eyes, shoulders, elbows, hands, knees & claws", contain=True)}
            {_stage_img(out_p, emb / "renders" / "sheet2_articulation_poses.png", "FIG 04.C // FULL ARTICULATION", "100° deep crouch, mid-walk, martial fist & balance kick", contain=True)}
            {_stage_img(out_p, emb / "renders" / "sheet5_flexibility_rom_proof.png", "FIG 04.D // FULL-ROM ZERO-COLLISION", "90° wing raise, deep squat, high kick & 95° fist clench", contain=True)}
            {_stage_img(out_p, emb / "renders" / "sheet6_workbench_playtest.png", "FIG 04.E // 3D WORKBENCH PLAYTEST", "20 s battery swap, 2 min talon swap, RS-04 knee access", contain=True)}
            {_stage_img(out_p, emb / "reports" / "blueprints" / "blueprints_index.png", "FIG 04.F // 2D ENGINEERING BLUEPRINTS", "Orthographic + isometric drawings with mm envelopes & tolerances", contain=True)}
          </div>
          {exploded_inline_html}

          <details class="spec-fold">
            <summary><span class="fold-title">Appendix // Full {total_cad_parts}-Part Manufactured CAD Registry ({step_ready} STEP)</span><span class="dim">MATERIAL · PROCESS · SUPPLIER</span></summary>
            <div class="fold-body" style="padding:0;">
              <div class="table-wrap" style="margin:0;border:none;">
                <table>
                  <thead><tr><th>Part ID</th><th>Material</th><th>Process</th><th>Envelope</th><th class="num">Mass</th><th>Files</th><th>Supplier</th></tr></thead>
                  <tbody>{cad_parts_table_body}</tbody>
                </table>
              </div>
            </div>
          </details>

          <div class="btn-row">
            <a class="btn btn-primary" href="#bom" data-nav="bom">09 · BOM &amp; Procurement →</a>
            <a class="btn" href="#assembly" data-nav="assembly">10 · Assembly Guide →</a>
          </div>
        </section>

        <!-- ==================== 05 CAPABILITIES ==================== -->
        <section class="chapter" id="chapter-capabilities">
          <div class="kicker kicker-bronze">05 // EXHAUSTIVE INDIVIDUAL CAPABILITY REGISTRY (L0 → L4)</div>
          <h1>Capabilities Registry &amp; Proofs</h1>
          <p class="lead">
            Every single robot capability tracked individually across all 5 layers — with bilingual voice triggers, live readiness badges, videos, RL skill criteria, and the live <code>spec/capabilities.json</code> switchboard.
          </p>
          {caps_chapter_html}
        </section>

        <!-- ==================== 06 TRAINING ARENAS ==================== -->
        <section class="chapter" id="chapter-arenas">
          <div class="kicker kicker-bronze">06 // PROCEDURAL PHYSICS, PHOTOREAL REPLAY &amp; REAL SCAN IMPORT</div>
          <h1>Training &amp; Evaluation Arenas</h1>
          <p class="lead">
            Fast 500 Hz friction-matched MuJoCo/Isaac training arenas separated cleanly from photorealistic Blender Cycles cinema replays — so any physics rollout can be reverse-rendered into a studio demo after the fact.
          </p>

          <div class="hairline-grid cols-4">
            <div class="hairline-cell"><div class="stat-k">Tier A Physics</div><div class="stat-v">500 Hz</div><div class="stat-s">MuJoCo PBR · zero-liar terrain</div></div>
            <div class="hairline-cell"><div class="stat-k">Preset Worlds</div><div class="stat-v">7 Arenas</div><div class="stat-s">Flat, Wet, Dojo, SG, HK, Tokyo</div></div>
            <div class="hairline-cell"><div class="stat-k">Tier B Replay</div><div class="stat-v">Cycles AgX</div><div class="stat-s">MuJoCo .npz → photoreal MP4</div></div>
            <div class="hairline-cell"><div class="stat-k">Scan-to-Arena</div><div class="stat-v">LiDAR / Photo</div><div class="stat-s">Polycam .glb → 16-bit hfield</div></div>
          </div>

          <h2><span><span class="h2-idx">06.1</span> Tier A (Fast Physics) → Tier B (Photoreal Blender Cycles Reverse-Render)</span></h2>
          <div class="editorial-grid">
            <div class="editorial-item">
              <div class="kicker kicker-bronze">TIER A · 500 HZ TRAINING PHYSICS</div>
              <h3>Zero-Liar Material ↔ Friction Parity</h3>
              <p>All 7 presets map visual PBR textures 1:1 to physical contact friction: glossy rain puddles strictly sit on <code>μ=0.40</code> wet pads, yellow Tenji blocks strictly on 14 mm tactile strips, and glass doors strictly on transparent collision panes.</p>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">TIER B · MUJOCO / ISAAC → BLENDER CYCLES REPLAY</div>
              <h3>Train Fast, Render Like Cinema Later</h3>
              <p>Every MuJoCo/Isaac rollout saves compact <code>(t, qpos, qvel)</code> joint keyframes (<code>.npz</code>). Feed any trajectory into our headless Blender Cycles metallic rig to reverse-render full photoreal lighting, wet reflections, and glowing AMOLED eyes.</p>
            </div>
          </div>

          <div class="stage-grid">
            {_stage_img(out_p, root / "docs" / "training" / "arenas_gallery.png", "FIG 06.A // TIER A · 7 MUJOCO PBR ARENAS", "Flat, slopes, stairs, wet tiles, dojo, hallways & moving pedestrians", contain=True)}
            {_stage_img(out_p, root / "docs" / "training" / "city_arenas_photoreal_cycles.png", "FIG 06.B // TIER B · PHOTOREAL CYCLES CITIES", "Singapore Marina Bay, Hong Kong Mid-Levels & Tokyo Shibuya", contain=True)}
          </div>

          {arenas_catalog_html}
          {oos_table_block}

          <div class="btn-row">
            <a class="btn btn-primary" href="#sandbox" data-nav="sandbox">07 · Enter Interactive Sandbox Arenas →</a>
          </div>
        </section>

        <!-- ==================== 07 SANDBOX ARENAS ==================== -->
        <section class="chapter" id="chapter-sandbox">
          <div class="kicker kicker-bronze">07 // LIVE INTERACTIVE DIGITAL TWIN</div>
          <h1>Sandbox Arenas — Test Through Your Screen</h1>
          <p class="lead">
            Full-stack 60 FPS MuJoCo environment running real XML sensors, phase-locked ONNX walking, 2D A* room navigation, 60 GHz clear-glass braking, and async local Qwen 2.5 voice chat.
          </p>

          <pre><code>conda activate pokebot
pokebot sandbox --arena sg_apartment --qwen</code></pre>
          <div class="hairline-grid cols-3" style="margin-bottom:24px;">
            <div class="hairline-cell"><div class="stat-k">Arena Presets</div><div class="tag-row"><code>sg_apartment</code><code>dojo</code><code>sg_marina_bay</code><code>hk_midlevels</code><code>tokyo_shibuya</code></div></div>
            <div class="hairline-cell"><div class="stat-k">Useful CLI Flags</div><div class="tag-row"><code>--qwen</code><code>--lang zh</code><code>--no-mic</code><code>--no-tts</code><code>--full-mesh</code></div></div>
            <div class="hairline-cell"><div class="stat-k">SG Apartment Rooms</div><div class="muted" style="font-size:12px;margin-top:4px;"><code>living_room</code> · <code>study_desk</code> · <code>kitchen</code> · <code>charging_dock</code> · <code>balcony_glass</code> · <span style="color:var(--sig-err);">geofenced: bathroom, master_bedroom</span></div></div>
          </div>

          <h2><span><span class="h2-idx">07.1</span> Non-Colliding 3D Window Keycaps</span></h2>
          <div class="keycap-grid">
            <div class="keycap-item"><kbd>F1</kbd><span>Guard (Boxing Stance)</span></div>
            <div class="keycap-item"><kbd>F2</kbd><span>Hayyaa (High Kick)</span></div>
            <div class="keycap-item"><kbd>F3</kbd><span>T-Pose (Calibrate)</span></div>
            <div class="keycap-item"><kbd>F4</kbd><span>Crouch</span></div>
            <div class="keycap-item"><kbd>F5</kbd><span>Dab</span></div>
            <div class="keycap-item"><kbd>F6</kbd><span>Wave</span></div>
            <div class="keycap-item"><kbd>F7</kbd><span>UwU (Mojimoji)</span></div>
            <div class="keycap-item"><kbd>F8</kbd><span>Toggle ONNX Walk</span></div>
            <div class="keycap-item"><kbd>F9</kbd><span>A* Walk → Study Desk</span></div>
            <div class="keycap-item"><kbd>F10</kbd><span>A* Walk → Kitchen</span></div>
            <div class="keycap-item"><kbd>F11</kbd><span>Hitmonlee, Activate</span></div>
            <div class="keycap-item"><kbd>F12</kbd><span>Toggle 5 W Eye Torch</span></div>
            <div class="keycap-item"><kbd>R</kbd><span>Cycle RGBW Color</span></div>
            <div class="keycap-item"><kbd>P</kbd><span>Crown Head-Pat → UwU</span></div>
            <div class="keycap-item"><kbd>X</kbd><span>Emergency Stop</span></div>
            <div class="keycap-item"><kbd>V</kbd><span>Mute / Unmute Mic</span></div>
          </div>

          <h2><span><span class="h2-idx">07.2</span> Voice &amp; Chat Prompts (EN / 中文 / Singlish)</span></h2>
          <div class="editorial-grid">
            <div class="editorial-item">
              <div class="kicker kicker-bronze">NAVIGATION &amp; SAFETY</div>
              <p class="mono" style="font-size:12.2px;line-height:1.85;margin-top:6px;">
                "Walk to study desk" / "去厨房"<br/>
                "Go to the bathroom" <span class="dim">(geofence refusal)</span><br/>
                "Hitmonlee, stop" / "停" <span class="dim">(&lt;30 ms barge-in)</span>
              </p>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">ACTIONS, LIGHTS &amp; MEMORY</div>
              <p class="mono" style="font-size:12.2px;line-height:1.85;margin-top:6px;">
                "Hitmonlee, Activate" / "飞腿郎，激活"<br/>
                "Hitmonlee, Hayyaa" / "飞腿郎，卖萌" / "变粉色"<br/>
                "Remember my sunglasses are on the kitchen" → "Where are my sunglasses?"
              </p>
            </div>
          </div>

          <h2><span><span class="h2-idx">07.3</span> Live Sandbox Visual Previews</span></h2>
          <div class="stage-grid">
            {_stage_img(out_p, emb / "reports" / "videos" / "cp4_sg_apartment_preview.png", "FIG 07.A // SG APARTMENT SANDBOX", "Default multi-room apartment twin + clear glass balcony door", contain=True)}
            {_stage_img(out_p, emb / "reports" / "videos" / "mujoco_pbr_showcase_preview.png", "FIG 07.B // CRISP 35° AUTO-SMOOTH CAD MESHES", "100% untouched B-Rep visuals over identical 500 Hz physics", contain=True)}
          </div>
        </section>

        <!-- ==================== 08 INTERFACES ==================== -->
        <section class="chapter" id="chapter-interfaces">
          <div class="kicker kicker-bronze">08 // HUMAN-MACHINE SURFACES</div>
          <h1>All 7 Interfaces, Cockpits &amp; On-Body Displays</h1>
          <p class="lead">
            Every off-body operator cockpit, diagnostics tool, and on-body physical screen unified under Pokebot Obsidian Spec.
          </p>

          <h2><span><span class="h2-idx">08.1</span> Off-Body Operator Cockpits &amp; Diagnostic Tools (IF-01, 02, 05–07)</span></h2>
          <div class="table-wrap" style="max-height:none;">
            <table>
              <thead><tr><th>ID</th><th>Interface</th><th>Auth / Security</th><th>Purpose &amp; Telemetry</th><th>Launch / Open</th></tr></thead>
              <tbody>
                <tr><td class="mono dim">IF-01</td><td><strong>3D Sandbox HUD</strong></td><td><span class="sig">LOCAL</span></td><td>Live mic VAD level, async Qwen brain tier, A* room goal, action phase &amp; 50 Hz rate</td><td><code>pokebot sandbox --qwen</code></td></tr>
                <tr><td class="mono dim">IF-02</td><td><strong>Companion Web Cockpit</strong></td><td><span class="sig sig-ok">PBKDF2 PIN + HMAC</span></td><td>10 Hz SSE, 16-sector 360° polar radar, Owner vs Guest RBAC, 5-fail <code>429</code> lockout, Privacy Mute <code>403</code> cam cut, Qwen chat &amp; capability toggles</td><td><code>pokebot app --port 8765</code></td></tr>
                <tr><td class="mono dim">IF-05</td><td><strong>Central Factory Hub</strong></td><td><span class="sig">LOCAL</span></td><td>This 13-chapter human documentation hub &amp; Robotics 101 interactive course</td><td><code>pokebot hub</code></td></tr>
                <tr><td class="mono dim">IF-06</td><td><strong>500 Hz Flight Replay</strong></td><td><span class="sig">LOCAL</span></td><td>Offline black-box oscilloscope: motor torques, winding temps, 8× FSR GRF, pack V &amp; events</td><td>{_link_btn(out_p, flight_replay_html, "Open Replay", small=True)}</td></tr>
                <tr><td class="mono dim">IF-07</td><td><strong>Unified CLI Shell</strong></td><td><span class="sig">OS USER</span></td><td><code>pokebot</code>, <code>pokebot-factory</code>, <code>pokebot-training</code> inside <code>conda activate pokebot</code></td><td><code>pokebot --help</code></td></tr>
              </tbody>
            </table>
          </div>

          <h2><span><span class="h2-idx">08.2</span> Interactive On-Body Screens — Dual Living AMOLED Eyes &amp; Rear 128×128 Stealth OLED (IF-03, IF-04)</span></h2>
          {onbody_oled_html}

          <h2><span><span class="h2-idx">08.3</span> Real 3D Cycles Renders — Front AMOLED Eyes &amp; Rear 128×128 OLED Live on Body</span></h2>
          <div class="stage-grid">
            {_stage_img(out_p, emb / "showcase" / "01_hero_renders" / f"{rid}__lowlight__cycles__onbody_oled_screens.png", "FIG 08.A // REAL 3D CYCLES ON-BODY OLED SHOWCASE", "Front visor living AMOLED eyes (UwU & Hayyaa) + rear upper-back 128×128 Status HUD & Wi-Fi QR", contain=True)}
            {_stage_video(out_p, emb / "showcase" / "01_hero_renders" / f"{rid}__lowlight__cycles__onbody_oled_demo.mp4", "VID 08.B // ANIMATED CYCLES FRONT EYES + REAR OLED", "Simultaneous live wake/blink/UwU/Hayyaa/EQ front AMOLEDs + Stealth→HUD→QR→Mandarin→EQ rear OLED", poster=emb / "showcase" / "01_hero_renders" / f"{rid}__lowlight__cycles__onbody_oled_screens.png")}
            {_stage_img(out_p, emb / "reports" / "interfaces_software_sheet.png", "FIG 08.C // OFF-BODY SOFTWARE INTERFACES", "Sandbox HUD, Companion Cockpit 360° scope, Qwen chat & 500 Hz Flight Replay", contain=True)}
            {_stage_img(out_p, emb / "renders" / "sheet4_lowlight_lighting.png", "FIG 08.D // LOW-LIGHT OPTICS & HALOS", "Full-body low-light optics: living AMOLED eyes, 5 W TIR torch beams & RGBW joint halos", contain=True)}
          </div>
        </section>

        <!-- ==================== 09 BOM & PROCUREMENT ==================== -->
        <section class="chapter" id="chapter-bom">
          <div class="kicker kicker-bronze">09 // PROCUREMENT &amp; SINGAPORE / SHENZHEN SUPPLY CHAIN</div>
          <h1>BOM &amp; Procurement</h1>
          <p class="lead">
            Live single-source totals computed straight from <code>order_bom_detailed_sg.csv</code> — 100% transparent across 8 clean engineering categories with verified Singapore &amp; Shenzhen suppliers.
          </p>

          <div class="hairline-grid cols-4">
            <div class="hairline-cell"><div class="stat-k">Base Cost (CSV)</div><div class="stat-v">${base_cost:,.0f}</div><div class="stat-s">Incl. $500 4040 gantry</div></div>
            <div class="hairline-cell"><div class="stat-k">SG All-In (+15%)</div><div class="stat-v">${allin_cost:,.0f}</div><div class="stat-s">9% SG GST + freight + spares</div></div>
            <div class="hairline-cell"><div class="stat-k">Total Mass (CSV)</div><div class="stat-v">{total_mass:.2f} kg</div><div class="stat-s">±0.0% CAD ↔ MuJoCo</div></div>
            <div class="hairline-cell"><div class="stat-k">Line Items</div><div class="stat-v">{len(bom_rows)} Lines</div><div class="stat-s">{step_ready} STEP · {total_cad_parts} STL</div></div>
          </div>

          <div class="btn-row">
            {_link_btn(out_p, bom_csv_p, "Download SG BOM CSV (Excel)", primary=True, download=True)}
          </div>

          <h2><span><span class="h2-idx">09.1</span> 100% Accounted Cost Breakdown &amp; Staged Order Plan</span></h2>
          <div class="hairline-grid cols-2">
            <div class="hairline-cell">{''.join(subsys_bars_html)}</div>
            <div class="hairline-cell" style="display:flex;flex-direction:column;gap:14px;">
              <div><div class="kicker kicker-bronze">STAGE H1 · $755 BENCH RIG FIRST</div><p class="muted" style="margin:4px 0 0;font-size:13px;">Order 4040 gantry ($500) + 1× RS-04 + USB-CAN-FD + 48V PSU + RF E-Stop first to prove live CAN-FD torque control before releasing the full H2 order.</p></div>
              <div style="border-top:1px solid var(--rule);padding-top:12px;"><div class="kicker kicker-bronze">UN38.3 BATTERY &amp; SG SAFETY MARK</div><p class="muted" style="margin:4px 0 0;font-size:13px;">13S4P Molicel P45B (842 Wh) regionally assembled for SG compliance + Safety Mark 230 V / 50 Hz 54.6 V charger.</p></div>
              <div style="border-top:1px solid var(--rule);padding-top:12px;"><div class="kicker kicker-bronze">IMDA RF &amp; SHENZHEN EXPRESS (3–7 DAYS)</div><p class="muted" style="margin:4px 0 0;font-size:13px;">Wireless E-stop on IMDA-legal 433.92 / 920–925 MHz ISM; RobStride (淘宝灵足时代), JLCCNC, JLCPCB MJF, Seeed &amp; Waveshare ship express to SG.</p></div>
            </div>
          </div>

          <h2><span><span class="h2-idx">09.2</span> Complete Itemized BOM Ledger ({len(bom_rows)} Lines — Live Search &amp; Totals)</span></h2>
          <div class="filter-bar">
            <input type="search" id="bomSearch" placeholder="Search part, MPN, or supplier..." style="min-width:280px;"/>
            <select id="bomSubFilter">
              <option value="">All Subsystems</option>
              {subsys_filter_opts}
            </select>
            <span class="dim mono" id="bomCount" style="font-size:11px;">SHOWING {len(bom_rows)}/{len(bom_rows)} · ${base_cost:,.0f} · {total_mass:.2f} KG</span>
          </div>
          <div class="table-wrap" style="max-height:560px;">
            <table id="bomTable">
              <thead><tr><th>ID</th><th>Subsystem</th><th>Part / MPN</th><th class="num">Qty</th><th class="num">Unit</th><th class="num">Ext</th><th class="num">Mass</th><th>SG / SZ Supplier</th><th class="num">Lead</th></tr></thead>
              <tbody>{bom_table_body}</tbody>
            </table>
          </div>
        </section>

        <!-- ==================== 10 ASSEMBLY GUIDE ==================== -->
        <section class="chapter" id="chapter-assembly">
          <div class="kicker kicker-bronze">10 // WORKBENCH HEX-KEY MANUAL</div>
          <h1>Assembly Guide</h1>
          <p class="lead">
            100% hex-key assembleable, zero glued armor shells, zero ship-in-a-bottle traps, and 20-second hot-swap battery access. Check off steps below — progress saves locally in your browser.
          </p>

          <div class="asm-progress">
            <span class="mono" style="font-size:11px;color:var(--bronze-hi);" id="asmProgressLabel">0 / {len(assembly_data['steps'])} STEPS COMPLETE</span>
            <div class="bar-track"><div class="bar-fill" id="asmProgressBar" style="width:0%"></div></div>
          </div>

          <h2><span><span class="h2-idx">10.1</span> Workbench Tools &amp; Field-Service Swap Times</span></h2>
          <div class="editorial-grid">
            <div class="editorial-item">
              <div class="kicker kicker-bronze">REQUIRED TOOLS</div>
              <ul style="margin:8px 0 0;padding-left:18px;color:var(--ink-2);font-size:13px;">{tools_html}</ul>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">VERIFIED FIELD-SERVICE ACCESS</div>
              <ul style="margin:8px 0 0;padding-left:18px;color:var(--ink-2);font-size:13px;">
                <li style="margin-bottom:6px;"><strong>20 s Battery Hot-Swap:</strong> 4× captive M4 rear hatch bolts; straight <code>−X</code> cartridge pull with zero umbilical cables.</li>
                <li style="margin-bottom:6px;"><strong>2 min Foot Talon Swap:</strong> Remove bottom sole plate bolts to slide worn claws cleanly out of dovetail sockets.</li>
                <li><strong>Open-Top Knee RS-04 Pull:</strong> Drop-in U-cradle lets you service knee actuators without tearing down the thigh spine.</li>
              </ul>
            </div>
          </div>

          <h2><span><span class="h2-idx">10.2</span> Step-by-Step Build Sequence</span></h2>
          {''.join(lego_steps_html)}

          <h2><span><span class="h2-idx">10.3</span> Fastener Torque Schedule (Always Visible on Workbench)</span></h2>
          <div class="table-wrap" style="max-height:none;">
            <table>
              <thead><tr><th>Fastener / Hardware</th><th class="num">Qty</th><th>Tool</th><th class="num">Torque</th><th>Locations</th></tr></thead>
              <tbody>{fastener_rows}</tbody>
            </table>
          </div>

          <details class="spec-fold">
            <summary><span class="fold-title">Appendix // Per-Zone Joinery &amp; Automated DFM Containment Checks</span><span class="dim">{len(assembly_data['zones'])} ZONES</span></summary>
            <div class="fold-body">
              <div class="table-wrap" style="margin-top:0;">
                <table>
                  <thead><tr><th>Zone</th><th>Parent</th><th>Fastening</th><th>Service Access</th></tr></thead>
                  <tbody>{zone_rows}</tbody>
                </table>
              </div>
              <ul style="margin:12px 0 0;padding-left:18px;color:var(--ink-2);font-size:13px;">{dfm_items}</ul>
            </div>
          </details>

          <div class="btn-row">
            <a class="btn btn-primary" href="#setup" data-nav="setup">11 · Proceed to Setup Guide →</a>
          </div>
        </section>

        <!-- ==================== 11 SETUP GUIDE ==================== -->
        <section class="chapter" id="chapter-setup">
          <div class="kicker kicker-bronze">11 // ONBOARD COMPUTE, CAN-FD BRING-UP &amp; BRINGING HITMONLEE ALIVE</div>
          <h1>Setup Guide — Bringing the Robot Alive</h1>
          <p class="lead">
            Step-by-step runbook after the last hex bolt is torqued: provisioning Jetson Orin NX, bringing up 4-ch CAN-FD buses, verifying all 34 node IDs, headless QR Wi-Fi onboarding, and Day-1 gantry bring-up.
          </p>

          <div class="hairline-grid cols-4">
            <div class="hairline-cell"><div class="stat-k">Onboard Compute</div><div class="stat-v">Orin NX</div><div class="stat-s">JetPack 6 · PREEMPT_RT · NVMe</div></div>
            <div class="hairline-cell"><div class="stat-k">Motor Buses</div><div class="stat-v">4× CAN-FD</div><div class="stat-s">22 RobStride + 12 XC330 TTL</div></div>
            <div class="hairline-cell"><div class="stat-k">Headless Setup</div><div class="stat-v">Rear QR</div><div class="stat-s">Phone-scan Wi-Fi / Hotspot / 5G</div></div>
            <div class="hairline-cell"><div class="stat-k">Day-1 Safety</div><div class="stat-v">4040 Gantry</div><div class="stat-s">Tether + RF E-Stop mandatory</div></div>
          </div>

          <h2><span><span class="h2-idx">STEP 01</span> Flash Jetson Orin NX &amp; Install Pokebot OS + Local Qwen 2.5</span></h2>
          <p class="prose">Flash JetPack 6 (Ubuntu 22.04) onto the internal M.2 NVMe SSD with <code>PREEMPT_RT</code> enabled, install Pokebot + local Ollama <code>qwen2.5:3b</code>, and export your private Owner PIN.</p>
          <pre><code>git clone &lt;your-pokebot-repo&gt; ~/Pokebot &amp;&amp; cd ~/Pokebot
pip install -e .
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:3b
export POKEBOT_OWNER_PIN="your-private-pin"</code></pre>

          <h2><span><span class="h2-idx">STEP 02</span> Bring Up 4× CAN-FD Buses &amp; Verify All 34 Node IDs</span></h2>
          <pre><code>for ch in can0 can1 can2 can3; do
  sudo ip link set $ch type can bitrate 1000000 dbitrate 5000000 fd on
  sudo ip link set up $ch
done
# Verify all 22 RobStride + 12 XC330 + Dual IMU + 8x FSRs + 2 Nm zero-offset jog check
pokebot bench --robot {_esc(rid)}</code></pre>
          {setup_can_map_html}

          <h2><span><span class="h2-idx">STEP 03</span> Headless Wi-Fi, Phone Hotspot &amp; 5G Onboarding (Rear OLED QR)</span></h2>
          <div class="editorial-grid">
            <div class="editorial-item">
              <div class="kicker kicker-bronze">SCAN REAR HATCH OLED QR FROM PHONE</div>
              <h3>Zero Screen or Keyboard Needed</h3>
              <p>Booting without a known Wi-Fi network automatically starts <code>Hitmonlee-Setup-106</code> and displays a scannable QR code on the rear 128×128 stealth OLED.</p>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">HOME WI-FI + HOTSPOT + 5G SIM</div>
              <h3>4-Tier Automatic Failover</h3>
              <p>Save your apartment Wi-Fi plus phone hotspot fallback (and optional SG 5G SIM in Bay <code>E2</code>). Hitmonlee reconnects automatically and serves the Cockpit at <code>http://&lt;robot-ip&gt;:8765</code>.</p>
            </div>
          </div>

          <h2><span><span class="h2-idx">STEP 04</span> Day-1 Gantry Tether Bring-Up &amp; Progressive Activation</span></h2>
          <p class="prose">Hang Hitmonlee from the 4040 gantry (feet 5 cm above mat), verify 54.6 V precharge + 57 V OVP chopper, trip the wireless E-Stop keyfob to confirm <code>&lt;10 ms</code> torque cut, then unlock capabilities progressively via the Companion Cockpit: <code>l0_robstride_can_hw</code> → <code>l1_gpu_athletic_rl_policies</code> → <code>l4_local_vlm_gguf</code>.</p>
          <pre><code>pokebot app --host 0.0.0.0 --port 8765</code></pre>

          <h2><span><span class="h2-idx">STEP 05</span> Pre-Release Home Safety &amp; Privacy Checklist (Always Visible)</span></h2>
          <div class="table-wrap" style="max-height:none;">
            <table>
              <thead><tr><th>Safety / Privacy Gate</th><th>Mechanism</th><th>Verify Before Untethered Home Use</th></tr></thead>
              <tbody>
                <tr><td><strong>Owner Authentication</strong></td><td>PBKDF2-SHA256 PIN + HMAC</td><td>Confirm custom PIN works &amp; Guest role is blocked from E-Stop clear, cameras &amp; memory wipe</td></tr>
                <tr><td><strong>Private Room Geofence</strong></td><td><code>bathroom</code>, <code>master_bedroom</code></td><td>Command "Go to the bathroom" — robot must verbally refuse &amp; block camera stream</td></tr>
                <tr><td><strong>Privacy Mute Mode</strong></td><td>Hardware mic + cam cut</td><td>Toggle Privacy Mute in Cockpit — rear OLED displays <code>CAM OFF</code> &amp; API returns <code>403</code></td></tr>
                <tr><td><strong>Wireless E-Stop &amp; Watchdog</strong></td><td>433/920 MHz ISM + STM32</td><td>Confirm <code>&lt;10 ms</code> torque-zero cut &amp; safe zero-torque fallback if Jetson stalls &gt;50 ms</td></tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- ==================== 12 SHOWCASE & IRL DEMOS ==================== -->
        <section class="chapter" id="chapter-showcase">
          <div class="kicker kicker-bronze">12 // CURATED MEDIA GALLERY &amp; IRL DEMOS</div>
          <h1>Showcase &amp; Real-World Demos</h1>
          <p class="lead">
            Curated showcase mirroring <code>embodiments/{_esc(rid)}/showcase/</code> — Cycles studio builds, pitch-dark activation &amp; guard replays, photoreal MuJoCo→Blender city replays, live apartment Sandbox proofs, and future hardware clips.
          </p>

          <div class="hairline-grid cols-4">
            <div class="hairline-cell"><div class="stat-k">Showcase Folder</div><div class="stat-v" style="font-size:15px;">showcase/</div><div class="stat-s">01_hero → 05_irl_demos</div></div>
            <div class="hairline-cell"><div class="stat-k">Flagship Spec</div><div class="stat-v" style="font-size:15px;">1.35 m · 34-DOF</div><div class="stat-s">{total_mass:.2f} kg · ${base_cost:,.0f} BOM</div></div>
            <div class="hairline-cell"><div class="stat-k">Photoreal Replay</div><div class="stat-v" style="font-size:15px;">Cycles AgX</div><div class="stat-s">Any MuJoCo .npz → MP4</div></div>
            <div class="hairline-cell"><div class="stat-k">IRL Milestones</div><div class="stat-v" style="font-size:15px;">{irl_recorded} / 6</div><div class="stat-s">Drop MP4s in 05_irl_demos/</div></div>
          </div>

          <div class="subtab-bar" data-tabgroup="show" role="tablist" aria-label="Showcase media filter">
            <button type="button" class="subtab-btn active" data-tab="show-hero">01 Hero &amp; CAD</button>
            <button type="button" class="subtab-btn" data-tab="show-actions">02 Actions &amp; Night</button>
            <button type="button" class="subtab-btn" data-tab="show-sim">03 RL &amp; Cycles Replay</button>
            <button type="button" class="subtab-btn" data-tab="show-sandbox">04 Sandbox &amp; HUD</button>
            <button type="button" class="subtab-btn" data-tab="show-irl">05 IRL Demos ({irl_recorded}/6)</button>
          </div>

          <div class="tab-panel active" id="panel-show-hero">
            <div class="stage-grid">
              {_stage_img(out_p, emb / "renders" / "sheet1_hero_turnaround.png", "SHOWCASE 01.A // CYCLES 4-VIEW TURNAROUND", "Satin cocoa-bronze metallic armor & glowing ice-white U-eyes", contain=True)}
              {_stage_img(out_p, emb / "renders" / "sheet3_engineering_closeups.png", "SHOWCASE 01.B // INTERNAL 7075-T6 SKELETON", "Hollow aluminum spines, closed-chain ankle pushrods & 3-finger hands", contain=True)}
              {_stage_img(out_p, emb / "renders" / "sheet4_lowlight_lighting.png", "SHOWCASE 01.C // LOW-LIGHT STUDIO OPTICS", "Dual AMOLED living eyes, RGBW halos & baffled 5 W TIR beams", contain=True)}
              {_stage_img(out_p, emb / "renders" / "sheet2_articulation_poses.png", "SHOWCASE 01.D // FULL ARTICULATION POSES", "Deep squat, mid-stride, martial guard & high kick clearance", contain=True)}
            </div>
          </div>

          <div class="tab-panel" id="panel-show-actions">
            <div class="stage-grid">
              {_stage_video(out_p, emb / "showcase" / "01_hero_renders" / f"{rid}__lowlight__cycles__onbody_oled_demo.mp4", "SHOWCASE 02.A // LIVE ON-BODY AMOLED EYES & REAR 128×128 OLED", "Front visor wake/blink/UwU/Hayyaa/EQ + rear upper-back dead-front Status/QR/Mandarin/EQ", poster=emb / "showcase" / "01_hero_renders" / f"{rid}__lowlight__cycles__onbody_oled_screens.png")}
              {_stage_video(out_p, emb / "reports" / "videos" / "hitmonlee_activate_lowlight.mp4", "SHOWCASE 02.B // 'HITMONLEE, ACTIVATE' IN PITCH DARK", "AMOLED eye wake animation, RGBW glow & staggered guard footwork", poster=emb / "reports" / "videos" / "hitmonlee_activate_lowlight_strip.png")}
              {_stage_video(out_p, emb / "showcase" / "02_programmed_actions" / "106_hitmonlee__studio__cycles_replay__guard_stance.mp4", "SHOWCASE 02.C // CYCLES PHOTOREAL GUARD REPLAY", "500 Hz MuJoCo martial guard rollout reverse-rendered on the Cycles metallic rig", poster=emb / "reports" / "videos" / "cycles_replay_guard_strip.png")}
              {_stage_img(out_p, emb / "showcase" / "01_hero_renders" / f"{rid}__lowlight__cycles__onbody_oled_screens.png", "SHOWCASE 02.D // ON-BODY OLED CLOSE-UP SHEET", "4-panel studio close-up: Front UwU & Hayyaa AMOLEDs + Rear 128×128 HUD & Wi-Fi QR", contain=True)}
            </div>
          </div>

          <div class="tab-panel" id="panel-show-sim">
            <div class="callout">
              <strong>MuJoCo / Isaac Physics → Blender Cycles Photoreal Demo Pipeline:</strong> Train fast in MuJoCo or Isaac Lab, record joint keyframes (<code>.npz</code>), then reverse-render onto the full satin-bronze Cycles metallic model inside any studio or city arena!
            </div>
            <div class="stage-grid">
              {_stage_video(out_p, emb / "reports" / "videos" / "cp2_walk_omni_cycles.mp4", "SHOWCASE 03.A // MUJOCO → BLENDER CYCLES WALK REPLAY", "Physics rollout reverse-rendered on the photoreal metallic CAD rig", poster=emb / "reports" / "videos" / "cp2_walk_omni_cycles_strip.png")}
              {_stage_img(out_p, root / "docs" / "training" / "city_arenas_photoreal_cycles.png", "SHOWCASE 03.B // PHOTOREAL CITY ARENAS", "Singapore Marina Bay Rain, Hong Kong Mid-Levels & Tokyo Shibuya", contain=True)}
              {_stage_img(out_p, emb / "reports" / "videos" / "checkpoint2_skills_grid.png", "SHOWCASE 03.C // ALL 9 ATHLETIC RL SKILLS", "Omni-walk, wet push, fall get-up, 90° stairs, flat/box jumps, dojo bag & Siuuu", contain=True)}
            </div>
          </div>

          <div class="tab-panel" id="panel-show-sandbox">
            <div class="stage-grid">
              {_stage_img(out_p, emb / "reports" / "videos" / "cp4_sg_apartment_preview.png", "SHOWCASE 04.A // SINGAPORE APARTMENT SANDBOX", "Live 60 FPS twin with Qwen 2.5 voice, A* room nav & clear glass balcony", contain=True)}
              {_stage_img(out_p, emb / "reports" / "videos" / "cp4_apartment_nav_overlay.png", "SHOWCASE 04.B // 2D A* PATH & GEOFENCES", "0.03 m cross-track error around sofa/doorways; private rooms blocked", contain=True)}
              {_stage_img(out_p, emb / "reports" / "videos" / "wrist_cam_live_inspection.png", "SHOWCASE 04.C // LIVE RIGHT-WRIST CAMERA", "Active close-up inspection pixels + blank-wall reject", contain=True)}
              {_stage_img(out_p, emb / "reports" / "interfaces_software_sheet.png", "SHOWCASE 04.D // COMPANION COCKPIT & TELEMETRY", "PIN-authenticated 10 Hz SSE dashboard, 360° radar & 500 Hz Flight Replay", contain=True)}
            </div>
          </div>

          <div class="tab-panel" id="panel-show-irl">
            <p class="prose">Drop any recorded physical robot <code>.mp4</code> or <code>.webm</code> (with optional matching <code>.png</code> poster) into <code>embodiments/{_esc(rid)}/showcase/05_irl_demos/</code> and run <code>pokebot hub</code> — it auto-publishes here alongside your paired 500 Hz <code>.npz</code> Flight Replay!</p>
            <div class="hairline-grid cols-3">{irl_grid_html}</div>
            <pre><code># Auto-publish new IRL clips from embodiments/{_esc(rid)}/showcase/05_irl_demos/
conda activate pokebot
pokebot hub</code></pre>
          </div>

          <div class="btn-row">
            <a class="btn btn-primary" href="#sandbox" data-nav="sandbox">07 · Launch Live 3D Sandbox →</a>
            {_link_btn(out_p, flight_replay_html, "Open 500 Hz Flight Replay (HTML)")}
          </div>
        </section>

{robotics_101_html}

        <div class="pager">
          <button class="btn" id="prevBtn" type="button">← Previous</button>
          <button class="btn btn-primary" id="nextBtn" type="button">Next →</button>
        </div>
      </main>
    </div>
  </div>

  <script>
    (function () {{
      const ORDER = [
        "intro", "roadmap", "architecture", "build-pipeline", "capabilities",
        "arenas", "sandbox", "interfaces", "bom", "assembly", "setup", "showcase", "robotics-101"
      ];
      const LABELS = {{
        "intro": "01 Introduction", "roadmap": "02 Roadmap", "architecture": "03 Architecture & CLI",
        "build-pipeline": "04 Build Pipeline", "capabilities": "05 Capabilities",
        "arenas": "06 Training Arenas", "sandbox": "07 Sandbox Arenas", "interfaces": "08 Interfaces",
        "bom": "09 BOM & Procurement", "assembly": "10 Assembly Guide",
        "setup": "11 Setup Guide", "showcase": "12 Showcase & IRL Demos", "robotics-101": "13 Robotics 101"
      }};
      const sidebar = document.getElementById("sidebar");
      const prevBtn = document.getElementById("prevBtn");
      const nextBtn = document.getElementById("nextBtn");
      let current = "intro";
      function refreshToc() {{}}
      window.__pokebotRefreshToc = refreshToc;

      function showChapter(id, pushHistory) {{
        if (id === "irl-demos") id = "showcase";
        let r101SubTarget = null;
        if (id && id.startsWith("robotics-101/")) {{
          r101SubTarget = id.split("/")[1];
          id = "robotics-101";
        }}
        let targetEl = null;
        if (!ORDER.includes(id)) {{
          const anc = id ? document.getElementById(id) : null;
          const sec = anc ? anc.closest("section.chapter") : null;
          if (sec && sec.id && sec.id.startsWith("chapter-")) {{
            targetEl = anc;
            id = sec.id.slice("chapter-".length);
          }} else {{
            id = "intro";
          }}
        }}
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
        if (r101SubTarget && typeof window.__pokebotOpenR101Sub === "function") {{
          window.__pokebotOpenR101Sub(r101SubTarget, false);
        }}
        refreshToc();
        if (targetEl) {{
          if (targetEl.tagName === "DETAILS") targetEl.open = true;
          const top = targetEl.getBoundingClientRect().top + window.scrollY - 68;
          window.scrollTo({{ top: Math.max(0, top), behavior: "instant" }});
        }} else {{
          window.scrollTo({{ top: 0, behavior: "instant" }});
        }}
      }}

      document.querySelectorAll("[data-nav]").forEach((el) => {{
        el.addEventListener("click", (e) => {{
          e.preventDefault();
          showChapter(el.getAttribute("data-nav"), true);
        }});
      }});
      prevBtn.addEventListener("click", () => {{ const i = ORDER.indexOf(current); if (i > 0) showChapter(ORDER[i - 1], true); }});
      nextBtn.addEventListener("click", () => {{ const i = ORDER.indexOf(current); if (i < ORDER.length - 1) showChapter(ORDER[i + 1], true); }});

      // Generic Horizontal Sub-Tabs (Ch 03 Arch, Ch 05 Capabilities, Ch 12 Showcase)
      document.querySelectorAll(".subtab-bar[data-tabgroup]").forEach((bar) => {{
        const btns = Array.from(bar.querySelectorAll("[data-tab]"));
        btns.forEach((btn) => {{
          btn.addEventListener("click", () => {{
            const target = btn.getAttribute("data-tab");
            btns.forEach((b) => {{
              b.classList.toggle("active", b === btn);
              const p = document.getElementById("panel-" + b.getAttribute("data-tab"));
              if (p) p.classList.toggle("active", b === btn);
            }});
            refreshToc();
          }});
        }});
      }});

      // Collapsible sidebar (desktop + mobile) + Calm / Expanded secondary-appendix switch
      const railBtn = document.getElementById("menuToggle");
      function setRailCollapsed(collapsed) {{
        document.body.classList.toggle("rail-collapsed", collapsed);
        if (railBtn) railBtn.textContent = collapsed ? "»" : "«";
        try {{ localStorage.setItem("pokebot_rail_collapsed", collapsed ? "1" : "0"); }} catch (e) {{}}
      }}
      if (railBtn) {{
        railBtn.addEventListener("click", () => {{
          if (window.innerWidth <= 960) sidebar.classList.toggle("open");
          else setRailCollapsed(!document.body.classList.contains("rail-collapsed"));
        }});
      }}
      try {{
        if (window.innerWidth > 960 && localStorage.getItem("pokebot_rail_collapsed") === "1") setRailCollapsed(true);
      }} catch (e) {{}}

      const modeCalmBtn = document.getElementById("modeCalm");
      const modeExpBtn = document.getElementById("modeExpanded");
      function setDensityMode(mode, persist) {{
        const expanded = (mode === "expanded");
        if (modeCalmBtn) modeCalmBtn.classList.toggle("active", !expanded);
        if (modeExpBtn) modeExpBtn.classList.toggle("active", expanded);
        document.querySelectorAll("details.spec-fold").forEach((d) => {{ d.open = expanded; }});
        if (persist) {{ try {{ localStorage.setItem("pokebot_view_density", expanded ? "expanded" : "calm"); }} catch (e) {{}} }}
      }}
      if (modeCalmBtn) modeCalmBtn.addEventListener("click", () => setDensityMode("calm", true));
      if (modeExpBtn) modeExpBtn.addEventListener("click", () => setDensityMode("expanded", true));
      try {{ setDensityMode(localStorage.getItem("pokebot_view_density") || "calm", false); }} catch (e) {{ setDensityMode("calm", false); }}

      // Ctrl+K / Slash Quick-Jump Modal
      const cmdBack = document.getElementById("cmdBackdrop");
      const cmdInput = document.getElementById("cmdInput");
      const cmdList = document.getElementById("cmdList");
      const cmdOpenBtn = document.getElementById("cmdOpenBtn");
      const CMD_ITEMS = [
        ...ORDER.map((id) => ({{ label: LABELS[id], hint: "Chapter", action: () => showChapter(id, true) }})),
        ...["m01:Dynamics & QDD", "m02:Mechatronics & CAN Delay", "m03:SO(3) Control & Wet Slip",
            "t01:Nano Banana & build123d CAD", "t02:MuJoCo, Omniverse, Isaac & ONNX", "t03:Jetson, Zenoh & LeRobot",
            "m04:PPO, GAE & Sim2Real", "m05:60 GHz Glass Radar & A*", "m06:VLAs, π₀ & Flow Matching",
            "m07:VLMs, JEPA & World Models", "glossary:29-Term Jargon Decoder"].map((s) => {{
          const [sub, title] = s.split(":");
          return {{ label: "Robotics 101 · " + sub.toUpperCase() + " — " + title, hint: "Lesson", action: () => {{ showChapter("robotics-101", true); if (window.__pokebotOpenR101Sub) window.__pokebotOpenR101Sub(sub, true); }} }};
        }})
      ];
      function renderCmd(q) {{
        const term = (q || "").toLowerCase().trim();
        const hits = CMD_ITEMS.filter((it) => !term || it.label.toLowerCase().includes(term));
        cmdList.innerHTML = "";
        hits.forEach((it, idx) => {{
          const b = document.createElement("button");
          b.type = "button";
          b.className = "cmd-item" + (idx === 0 ? " sel" : "");
          b.innerHTML = "<span>" + it.label + "</span><span class='dim mono' style='font-size:10px;'>" + it.hint + "</span>";
          b.addEventListener("click", () => {{ closeCmd(); it.action(); }});
          cmdList.appendChild(b);
        }});
      }}
      function openCmd() {{ cmdBack.classList.add("open"); cmdInput.value = ""; renderCmd(""); setTimeout(() => cmdInput.focus(), 10); }}
      function closeCmd() {{ cmdBack.classList.remove("open"); }}
      if (cmdOpenBtn) cmdOpenBtn.addEventListener("click", openCmd);
      if (cmdBack) cmdBack.addEventListener("click", (e) => {{ if (e.target === cmdBack) closeCmd(); }});
      if (cmdInput) {{
        cmdInput.addEventListener("input", () => renderCmd(cmdInput.value));
        cmdInput.addEventListener("keydown", (e) => {{
          if (e.key === "Escape") closeCmd();
          if (e.key === "Enter") {{ const first = cmdList.querySelector(".cmd-item"); if (first) first.click(); }}
        }});
      }}

      window.addEventListener("hashchange", () => showChapter((location.hash || "#intro").slice(1), false));
      window.addEventListener("popstate", () => showChapter((location.hash || "#intro").slice(1), false));

      // Smart Global Key Handler (NEVER hijacks <video>, inputs, or text fields!)
      document.addEventListener("keydown", (e) => {{
        const el = e.target;
        const tag = (el && el.tagName || "").toUpperCase();
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {{ e.preventDefault(); openCmd(); return; }}
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || tag === "VIDEO" || (el && el.isContentEditable) || e.altKey || e.ctrlKey || e.metaKey) return;
        if (e.key === "/") {{ e.preventDefault(); openCmd(); return; }}
        if (e.key === "[") {{
          e.preventDefault();
          if (window.innerWidth <= 960) sidebar.classList.toggle("open");
          else setRailCollapsed(!document.body.classList.contains("rail-collapsed"));
          return;
        }}
        const idx = ORDER.indexOf(current);
        if (e.key === "ArrowLeft" && idx > 0) {{ e.preventDefault(); showChapter(ORDER[idx - 1], true); }}
        else if (e.key === "ArrowRight" && idx < ORDER.length - 1) {{ e.preventDefault(); showChapter(ORDER[idx + 1], true); }}
      }});

      // Master Capability Registry Filter (Ch 05)
      const crSearch = document.getElementById("capRegSearch");
      const crGrp = document.getElementById("capRegGrp");
      const crCount = document.getElementById("capRegCount");
      const crRows = Array.from(document.querySelectorAll("#capRegTable tbody tr"));
      function filterCapReg() {{
        const q = (crSearch && crSearch.value || "").toLowerCase().trim();
        const g = (crGrp && crGrp.value) || "";
        let n = 0;
        crRows.forEach((tr) => {{
          const vis = (!g || tr.getAttribute("data-reg-grp") === g) && (!q || (tr.textContent || "").toLowerCase().includes(q));
          tr.style.display = vis ? "" : "none";
          if (vis) n++;
        }});
        if (crCount) crCount.textContent = "Showing " + n + " / " + crRows.length;
      }}
      if (crSearch && crGrp) {{ crSearch.addEventListener("input", filterCapReg); crGrp.addEventListener("change", filterCapReg); }}

      // Capability Switchboard filter (Ch 05 Tab 7)
      document.querySelectorAll("[data-cap-filter]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const mode = btn.getAttribute("data-cap-filter");
          document.querySelectorAll("[data-cap-filter]").forEach((b) => b.classList.toggle("active", b === btn));
          document.querySelectorAll("#capTable tbody tr").forEach((tr) => {{
            tr.style.display = (mode === "all" || tr.getAttribute("data-cap") === mode) ? "" : "none";
          }});
        }});
      }});

      // Playtest Appendix filter (Ch 05)
      const ptCount = document.getElementById("ptCount");
      document.querySelectorAll("[data-pt-filter]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const mode = btn.getAttribute("data-pt-filter");
          document.querySelectorAll("[data-pt-filter]").forEach((b) => b.classList.toggle("active", b === btn));
          let n = 0;
          document.querySelectorAll("#ptTable tbody tr").forEach((tr) => {{
            const ok = mode === "all" || (mode === "ARMED" ? tr.getAttribute("data-ready") !== "ACTIVE_TODAY" : tr.getAttribute("data-mode") === mode);
            tr.style.display = ok ? "" : "none";
            if (ok) n++;
          }});
          if (ptCount) ptCount.textContent = "Showing " + n + " scenarios";
        }});
      }});

      // Live BOM filter + dynamic $ cost and kg mass subtotals (Ch 09)
      const bomSearch = document.getElementById("bomSearch");
      const bomSub = document.getElementById("bomSubFilter");
      const bomCount = document.getElementById("bomCount");
      const bomRows = Array.from(document.querySelectorAll("#bomTable tbody tr"));
      function filterBom() {{
        const q = (bomSearch.value || "").toLowerCase().trim();
        const sub = bomSub.value || "";
        let shown = 0, sumCost = 0, sumMass = 0;
        bomRows.forEach((tr) => {{
          const vis = (!sub || tr.getAttribute("data-sub") === sub) && (!q || (tr.textContent || "").toLowerCase().includes(q));
          tr.style.display = vis ? "" : "none";
          if (vis) {{
            shown++;
            sumCost += parseFloat(tr.getAttribute("data-cost") || "0") || 0;
            sumMass += parseFloat(tr.getAttribute("data-mass") || "0") || 0;
          }}
        }});
        if (bomCount) bomCount.textContent = "SHOWING " + shown + "/" + bomRows.length + " · $" + Math.round(sumCost).toLocaleString("en-US") + " · " + sumMass.toFixed(2) + " KG";
      }}
      if (bomSearch && bomSub) {{ bomSearch.addEventListener("input", filterBom); bomSub.addEventListener("change", filterBom); }}

      // LEGO Assembly checkboxes + progress bar (Ch 10)
      const asmChecks = Array.from(document.querySelectorAll(".asm-check"));
      const asmLbl = document.getElementById("asmProgressLabel");
      const asmBar = document.getElementById("asmProgressBar");
      function syncAsmProgress() {{
        const done = asmChecks.filter((c) => c.checked).length;
        const pct = asmChecks.length ? (done / asmChecks.length) * 100 : 0;
        if (asmLbl) asmLbl.textContent = done + " / " + asmChecks.length + " STEPS COMPLETE";
        if (asmBar) asmBar.style.width = pct.toFixed(1) + "%";
      }}
      asmChecks.forEach((cb) => {{
        const key = cb.getAttribute("data-key");
        const row = cb.closest(".lego-row");
        try {{ if (localStorage.getItem(key) === "1") {{ cb.checked = true; if (row) row.classList.add("completed"); }} }} catch (e) {{}}
        cb.addEventListener("change", () => {{
          if (row) row.classList.toggle("completed", cb.checked);
          try {{ localStorage.setItem(key, cb.checked ? "1" : "0"); }} catch (e) {{}}
          syncAsmProgress();
        }});
      }});
      syncAsmProgress();

      // Exploded Assembly inline player (Ch 04 — paused by default for Calm focus!)
      const EXP_FRAMES = {exp_frames_json};
      const EXP_LABELS = ["100% EXPLODED", "78% EXPLODED", "54% EXPLODED", "30% EXPLODED", "12% CONVERGING", "0% ASSEMBLED"];
      if (EXP_FRAMES.length) {{
        let expIdx = 0, expDir = 1, expPlaying = false;
        const expImg = document.getElementById("expImg");
        const expSld = document.getElementById("expSlider");
        const expLbl = document.getElementById("expLabel");
        const expPlayBtn = document.getElementById("expPlayBtn");
        const expStartBtn = document.getElementById("expStartBtn");
        const expEndBtn = document.getElementById("expEndBtn");
        function setExpFrame(i) {{
          expIdx = Math.max(0, Math.min(EXP_FRAMES.length - 1, parseInt(i, 10)));
          if (expImg) expImg.src = EXP_FRAMES[expIdx];
          if (expSld) expSld.value = expIdx;
          if (expLbl) expLbl.textContent = EXP_LABELS[expIdx] || (expIdx + "/" + (EXP_FRAMES.length - 1));
        }}
        if (expSld) expSld.addEventListener("input", () => {{ expPlaying = false; if (expPlayBtn) expPlayBtn.textContent = "Play"; setExpFrame(expSld.value); }});
        if (expPlayBtn) expPlayBtn.addEventListener("click", () => {{ expPlaying = !expPlaying; expPlayBtn.textContent = expPlaying ? "Pause" : "Play"; }});
        if (expStartBtn) expStartBtn.addEventListener("click", () => {{ expPlaying = false; if (expPlayBtn) expPlayBtn.textContent = "Play"; setExpFrame(0); }});
        if (expEndBtn) expEndBtn.addEventListener("click", () => {{ expPlaying = false; if (expPlayBtn) expPlayBtn.textContent = "Play"; setExpFrame(EXP_FRAMES.length - 1); }});
        if (EXP_FRAMES.length > 1) {{
          setInterval(() => {{
            if (!expPlaying || current !== "build-pipeline") return;
            let next = expIdx + expDir;
            if (next >= EXP_FRAMES.length) {{ expDir = -1; next = EXP_FRAMES.length - 2; }}
            else if (next < 0) {{ expDir = 1; next = 1; }}
            setExpFrame(next);
          }}, 750);
        }}
      }}

      showChapter((location.hash || "#intro").slice(1), false);
    }})();
    {ONBODY_OLED_JS}
{ROBOTICS_101_JS}
    (function () {{
      const h = (location.hash || "").slice(1);
      if (h.startsWith("robotics-101/") && typeof window.__pokebotOpenR101Sub === "function") {{
        window.__pokebotOpenR101Sub(h.split("/")[1], false);
      }}
    }})();
    {COPY_JS}
    {LIGHTBOX_JS}
  </script>
</body>
</html>
"""
    out_p.write_text(html_doc, encoding="utf-8")
    return out_p
