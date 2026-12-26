"""POKEBOT ROBOTICS 101 — Dual-Depth Top-Nav Subpage Curriculum (`docs/pokebot.html#robotics-101`).

Human-centered Stripe × Linear × Distill.pub course architecture:
  - Horizontal top lesson bar (`Overview` · `M01–M03` · `T01–T03` · `M04–M07` · `Glossary`)
    showing ONE serene, focused subpage at a time (zero 15,000px vertical scroll walls!)
  - True dual-depth switch: `Builder Brief (~4.5h)` vs `Full Depth + Worked Math (~22h)`
    with zero duplicated content and zero conflict with topbar Calm/Expanded mode
  - Semantic HTML `<sub>`/`<sup>` color-coded equations with clamped, keyboard-accessible
    hover tooltips (distinct Bronze / Emerald / Sky / Violet role colors + Hitmonlee numbers)
  - Dedicated Track B Pipeline Strips + explicit When-to-Use / When-NOT-to-Use tool matrices
  - 5 verified Obsidian physics animations, 6 verified runnable Python labs, 30 3-style exam Qs
"""

from __future__ import annotations

import html as html_lib
import os
from pathlib import Path
from typing import Any


def _esc(val: Any) -> str:
    return html_lib.escape(str(val), quote=True)


def _rel_href(from_html: Path, target: Path) -> str:
    return os.path.relpath(target.resolve(), start=from_html.resolve().parent).replace("\\", "/")


def _sym(text_html: str, role: str, name: str, units: str, meaning: str, hitmonlee_num: str) -> str:
    """Emit a color-coded, keyboard-focusable equation symbol with live tooltip metadata."""
    cls = {
        "act": "sym sym-act",
        "state": "sym sym-state",
        "env": "sym sym-env",
        "param": "sym sym-param",
    }.get(role, "sym")
    return (
        f'<span class="{cls}" tabindex="0" aria-describedby="r101SymPop" '
        f'data-sym-name="{_esc(name)}" '
        f'data-sym-units="{_esc(units)}" '
        f'data-sym-meaning="{_esc(meaning)}" '
        f'data-sym-num="{_esc(hitmonlee_num)}">{text_html}</span>'
    )


def _dependency_dag_svg() -> str:
    """Clickable Obsidian Cognitive Dependency Graph — every box opens its dedicated lesson subpage."""
    def _node(x: int, y: int, w: int, h: int, stroke: str, fill_t: str, target: str, head: str, sub: str) -> str:
        return (
            f'<g class="dag-node" data-r101-open="{target}" role="button" tabindex="0">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="#111116" stroke="{stroke}" stroke-width="1.1"/>'
            f'<text x="{x + 12}" y="{y + 20}" fill="{fill_t}" font-family="Consolas,monospace" font-size="10" font-weight="700">{head}</text>'
            f'<text x="{x + 12}" y="{y + 39}" fill="#F2F2F5" font-family="Segoe UI,sans-serif" font-size="11.3">{sub}</text>'
            "</g>"
        )

    return f"""
    <div class="svg-frame" style="margin:18px 0 28px;">
      <svg viewBox="0 0 960 284" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Interactive Robotics 101 Cognitive Dependency Graph">
        <defs>
          <marker id="r101arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#7D7D8E"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="960" height="284" fill="#070708"/>

        <text x="18" y="22" fill="#E3B88C" font-family="Consolas,monospace" font-size="10" font-weight="700" letter-spacing="1">TRACK A // PHYSICAL &amp; CLASSICAL FOUNDATIONS (CLICK ANY MODULE)</text>
        <text x="18" y="116" fill="#6EA8FE" font-family="Consolas,monospace" font-size="10" font-weight="700" letter-spacing="1">TRACK B // MODERN ROBOTICS TOOLCHAIN (NO THEORY DEAD-ENDS)</text>
        <text x="18" y="210" fill="#2FD180" font-family="Consolas,monospace" font-size="10" font-weight="700" letter-spacing="1">TRACK C // FRONTIER PHYSICAL INTELLIGENCE</text>

        {_node(18, 32, 286, 54, "#C89362", "#E3B88C", "m01", "M01 · DYNAMICS &amp; ACTUATORS", "SE(3) · Floating-Base · Pushrods · QDD")}
        <line x1="304" y1="59" x2="334" y2="59" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(338, 32, 286, 54, "#C89362", "#E3B88C", "m02", "M02 · MECHATRONICS &amp; RTOS", "48V Regen · I²t Thermal · CAN Delay · RT")}
        <line x1="624" y1="59" x2="654" y2="59" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(658, 32, 284, 54, "#C89362", "#E3B88C", "m03", "M03 · CONTROL &amp; ESTIMATION", "SO(3) Mahony · Zero-qpos · Wet Slip · WBC")}

        {_node(18, 126, 286, 54, "#6EA8FE", "#6EA8FE", "t01", "T01 · CONCEPT, SCULPT &amp; CAD", "Nano Banana · Hunyuan3D · build123d · Cycles")}
        <line x1="304" y1="153" x2="334" y2="153" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(338, 126, 286, 54, "#6EA8FE", "#6EA8FE", "t02", "T02 · SIMULATORS &amp; RL COMPUTE", "MJCF/URDF/USD · MuJoCo · Isaac Lab · ONNX")}
        <line x1="624" y1="153" x2="654" y2="153" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(658, 126, 284, 54, "#6EA8FE", "#6EA8FE", "t03", "T03 · EDGE STACK &amp; DATA", "Jetson/STM32 · ROS 2/Zenoh · Qwen · LeRobot")}

        {_node(18, 220, 214, 52, "#2FD180", "#2FD180", "m04", "M04 · REINFORCEMENT LEARNING", "PPO · GAE · Asymmetric AC · Sim2Real")}
        <line x1="232" y1="246" x2="254" y2="246" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(258, 220, 214, 52, "#2FD180", "#2FD180", "m05", "M05 · PERCEPTION &amp; AUTONOMY", "60 GHz Glass · SLAM · A* · Priority BT")}
        <line x1="472" y1="246" x2="494" y2="246" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(498, 220, 214, 52, "#2FD180", "#2FD180", "m06", "M06 · VLA &amp; IMITATION", "S1/S2 · ACT · Flow Matching · π₀/GR00T")}
        <line x1="712" y1="246" x2="734" y2="246" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(738, 220, 204, 52, "#2FD180", "#2FD180", "m07", "M07 · WORLD MODELS &amp; GPI", "VLMs · Memory · JEPA · DreamerV3")}
      </svg>
    </div>"""


ROBOTICS_101_CSS = """
    /* Robotics 101 Horizontal Subpage Workspace (Chapter 13) */
    .r101-subpage { display: none; animation: chIn 0.12s ease; }
    .r101-subpage.active { display: block; }

    .dag-node { cursor: pointer; }
    .dag-node:hover rect, .dag-node:focus rect { fill: #181822; stroke-width: 1.8; }
    .dag-node:focus { outline: none; }

    .r101-controls {
      display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
      padding: 12px 16px; background: var(--rail-bg); border: 1px solid var(--rule);
      border-radius: var(--radius); margin: 16px 0 24px;
    }
    .depth-switch { display: inline-flex; border: 1px solid var(--rule-strong); background: var(--bg); border-radius: var(--radius); overflow: hidden; }
    .depth-btn {
      background: transparent; border: none; border-right: 1px solid var(--rule);
      padding: 6px 12px; font-family: var(--mono); font-size: 10.5px; font-weight: 600;
      letter-spacing: 0.07em; text-transform: uppercase; color: var(--ink-2); cursor: pointer;
    }
    .depth-btn:last-child { border-right: none; }
    .depth-btn:hover { color: var(--ink); }
    .depth-btn.active { background: var(--bronze-dim); color: var(--bronze-hi); }

    .jump-router {
      display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px; margin: 16px 0 24px;
    }
    @media (max-width: 900px) { .jump-router { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 600px) { .jump-router { grid-template-columns: 1fr; } }
    .jump-card {
      text-align: left; background: var(--surface); border: 1px solid var(--rule);
      border-radius: var(--radius); padding: 12px 14px; cursor: pointer;
      display: flex; flex-direction: column; gap: 4px; transition: border-color 0.12s, background 0.12s;
    }
    .jump-card:hover { border-color: var(--bronze); background: var(--surface-2); }
    .jump-card strong { font-size: 13px; color: var(--ink); font-weight: 500; line-height: 1.4; }

    .syllabus-list { border-top: 1px solid var(--rule); margin: 10px 0 26px; }
    .syllabus-row {
      display: grid; grid-template-columns: 62px 190px 1fr auto; gap: 14px; align-items: center;
      padding: 13px 10px; border-bottom: 1px solid var(--rule); cursor: pointer;
      background: transparent; border-left: none; border-right: none; border-top: none;
      width: 100%; text-align: left; color: inherit; transition: background 0.1s;
    }
    .syllabus-row:hover { background: var(--surface); }
    @media (max-width: 820px) { .syllabus-row { grid-template-columns: 54px 1fr auto; } .syllabus-row .syl-cat { display: none; } }

    /* Single-Lesson Subpage Editorial Layout */
    .lesson-header {
      display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
      padding-bottom: 14px; border-bottom: 1px solid var(--rule); margin-bottom: 22px;
    }
    .lesson-crumb { font-family: var(--mono); font-size: 11px; color: var(--ink-3); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .lesson-crumb button { background: none; border: none; padding: 0; color: var(--bronze-hi); font: inherit; cursor: pointer; }
    .lesson-crumb button:hover { text-decoration: underline; }
    .mastery-pill {
      display: inline-flex; align-items: center; gap: 8px; padding: 5px 11px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      font-family: var(--mono); font-size: 10.5px; color: var(--ink-2); cursor: pointer; user-select: none;
    }
    .mastery-pill input {
      appearance: none; -webkit-appearance: none; width: 15px; height: 15px;
      background: var(--bg); border: 1px solid var(--rule-strong); border-radius: 2px;
      cursor: pointer; position: relative;
    }
    .mastery-pill input:checked { background: var(--sig-ok); border-color: var(--sig-ok); }
    .mastery-pill input:checked::after {
      content: ""; position: absolute; left: 4px; top: 1px; width: 4px; height: 8px;
      border: solid #070708; border-width: 0 2px 2px 0; transform: rotate(45deg);
    }
    .mastery-pill.is-done { border-color: rgba(47,209,128,0.55); color: var(--sig-ok); }

    .mod-cat {
      display: inline-block; padding: 3px 8px; font-family: var(--mono); font-size: 10px; font-weight: 600;
      letter-spacing: 0.10em; text-transform: uppercase;
      color: var(--bronze-hi); background: var(--bronze-dim); border: 1px solid rgba(200,147,98,0.55);
      border-radius: var(--radius); white-space: nowrap;
    }
    .mod-cat.cat-tool { color: #96C1FF; background: rgba(110, 168, 254, 0.12); border-color: rgba(110, 168, 254, 0.55); }
    .mod-cat.cat-ai { color: #67E8A5; background: rgba(47, 209, 128, 0.11); border-color: rgba(47, 209, 128, 0.55); }

    .brief-list { margin: 14px 0 24px; padding-left: 20px; max-width: 70ch; color: var(--ink-2); font-size: 14.5px; line-height: 1.66; }
    .brief-list li { margin-bottom: 10px; }
    .brief-list strong { color: var(--ink); }

    /* Interactive Color-Coded Equations (Semantic HTML sub/sup) */
    .eq-box {
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
      background: var(--rail-bg); border: 1px solid var(--rule); border-left: 3px solid var(--bronze);
      border-radius: var(--radius); padding: 15px 18px; overflow-x: auto; margin: 18px 0 6px;
    }
    .eq-math {
      font-family: "Cambria Math", "STIX Two Math", Georgia, "Times New Roman", serif;
      font-size: 17px; color: var(--ink); letter-spacing: 0.015em; white-space: nowrap; line-height: 1.6;
    }
    .eq-math sub, .eq-math sup { font-size: 0.72em; line-height: 0; }
    .eq-num { font-family: var(--mono); font-size: 11px; color: var(--ink-3); flex-shrink: 0; }

    /* Track B Pipeline Strip (Non-math semantic styling!) */
    .pipe-box {
      display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
      background: var(--rail-bg); border: 1px solid var(--rule); border-left: 3px solid var(--sig-info);
      border-radius: var(--radius); padding: 14px 16px; margin: 18px 0 6px;
      font-family: var(--mono); font-size: 12.5px;
    }
    .pipe-arrow { color: var(--ink-3); font-weight: 700; }

    .sym {
      position: relative; display: inline-block; padding: 1px 4px; border-radius: 2px;
      cursor: help; border-bottom: 1px dashed currentColor; transition: background 0.12s;
    }
    .sym:hover { background: rgba(255, 255, 255, 0.09); }
    .sym:focus-visible { background: rgba(255, 255, 255, 0.12); outline: 2px solid var(--bronze); outline-offset: 2px; }
    .sym-act { color: #E3B88C; }
    .sym-state { color: #2FD180; }
    .sym-env { color: #6EA8FE; }
    .sym-param { color: #C4A5FF; }

    .eq-legend {
      display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
      font-family: var(--mono); font-size: 10.5px; color: var(--ink-3); margin: 0 0 22px;
    }

    /* Clamped Floating Symbol Tooltip */
    .sym-pop {
      position: fixed; z-index: 160; max-width: 340px; pointer-events: none;
      background: #101015; border: 1px solid var(--bronze); border-radius: var(--radius);
      padding: 11px 14px; box-shadow: 0 14px 36px rgba(0, 0, 0, 0.78);
      display: none; font-size: 12.5px; line-height: 1.52;
    }
    .sym-pop.open { display: block; }
    .sym-pop-head { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 5px; }
    .sym-pop-name { font-family: var(--mono); font-size: 11px; font-weight: 700; color: var(--bronze-hi); text-transform: uppercase; }
    .sym-pop-units { font-family: var(--mono); font-size: 10.5px; color: var(--ink-3); }
    .sym-pop-meaning { color: var(--ink-2); margin-bottom: 7px; }
    .sym-pop-num {
      font-family: var(--mono); font-size: 11px; color: #2FD180;
      border-top: 1px solid var(--rule); padding-top: 6px;
    }

    /* True Dual-Depth Toggle (Brief hides full-depth editorial blocks; Full reveals them cleanly!) */
    .r101-full-block { display: none; margin-top: 28px; padding-top: 22px; border-top: 1px solid var(--rule); }
    body.r101-full .r101-full-block { display: block; }
    .brief-cta {
      display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
      background: var(--rail-bg); border: 1px dashed var(--rule-strong); border-radius: var(--radius);
      padding: 14px 18px; margin-top: 26px;
    }
    body.r101-full .brief-cta { display: none; }

    .anim-stage {
      margin: 22px 0; border: 1px solid var(--rule); background: #070708; border-radius: var(--radius); overflow: hidden;
    }
    .anim-stage video { width: 100%; display: block; max-height: 440px; background: #070708; }
    .anim-stage figcaption {
      padding: 9px 14px; border-top: 1px solid var(--rule); background: var(--surface);
      display: flex; justify-content: space-between; align-items: baseline; gap: 10px; flex-wrap: wrap;
    }
    .anim-stage figcaption strong { font-family: var(--mono); font-size: 11px; color: var(--bronze-hi); }
    .anim-stage figcaption span { font-size: 12px; color: var(--ink-2); }

    .ext-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin: 12px 0 22px; }
    @media (max-width: 760px) { .ext-grid { grid-template-columns: 1fr; } }
    .ext-card {
      display: flex; flex-direction: column; gap: 5px; padding: 13px 15px;
      background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius);
      text-decoration: none; transition: border-color 0.12s, background 0.12s;
    }
    .ext-card:hover { border-color: var(--bronze); background: var(--surface-2); text-decoration: none; }
    .ext-card strong { font-size: 13px; color: var(--ink); font-weight: 600; }
    .ext-card p { margin: 0; font-size: 12.2px; color: var(--ink-2); line-height: 1.5; }

    .code-link {
      font-family: var(--mono); font-size: 12px; padding: 4px 10px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      color: var(--bronze-hi); text-decoration: none;
    }
    .code-link:hover { border-color: var(--bronze); color: var(--ink); text-decoration: none; }

    /* Interactive 3-Style Exam Cards (with rotating chevron) */
    .exam-card {
      border: 1px solid var(--rule); background: var(--surface); border-radius: var(--radius);
      padding: 14px 16px; margin-bottom: 12px;
    }
    .exam-q { margin: 7px 0 10px; font-size: 13.8px; color: var(--ink); line-height: 1.58; max-width: 72ch; }
    .exam-ans { border-top: 1px dashed var(--rule-strong); padding-top: 8px; }
    .exam-ans summary {
      cursor: pointer; font-family: var(--mono); font-size: 11px; color: var(--bronze-hi);
      letter-spacing: 0.07em; text-transform: uppercase; list-style: none; user-select: none;
      display: inline-flex; align-items: center; gap: 7px;
    }
    .exam-ans summary::-webkit-details-marker { display: none; }
    .exam-ans summary::before { content: "▸"; display: inline-block; transition: transform 0.14s ease; }
    .exam-ans[open] summary::before { transform: rotate(90deg); }
    .exam-ans-body { margin-top: 9px; font-size: 13.2px; color: var(--ink-2); line-height: 1.62; max-width: 72ch; }

    .lesson-pager {
      display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
      margin-top: 40px; padding-top: 18px; border-top: 1px solid var(--rule);
    }
"""


ROBOTICS_101_JS = """
      (function () {
        // 1. Horizontal Top Subpage Router (Overview | M01..M07 | T01..T03 | Glossary)
        const SUB_ORDER = ["overview", "m01", "m02", "m03", "t01", "t02", "t03", "m04", "m05", "m06", "m07", "glossary"];
        const subTabs = Array.from(document.querySelectorAll(".r101-subtab"));
        const subPages = Array.from(document.querySelectorAll(".r101-subpage"));

        function openR101Subpage(subId, scrollTop) {
          if (!SUB_ORDER.includes(subId)) subId = "overview";
          subPages.forEach((p) => p.classList.toggle("active", p.id === "r101-page-" + subId));
          subTabs.forEach((b) => b.classList.toggle("active", b.getAttribute("data-r101-sub") === subId));
          try { localStorage.setItem("pokebot_r101_sub", subId); } catch (e) {}
          if (scrollTop) window.scrollTo({ top: 0, behavior: "instant" });
          if (typeof window.__pokebotRefreshToc === "function") window.__pokebotRefreshToc();
        }
        window.__pokebotOpenR101Sub = openR101Subpage;

        subTabs.forEach((b) => b.addEventListener("click", () => openR101Subpage(b.getAttribute("data-r101-sub"), true)));
        document.querySelectorAll("[data-r101-open]").forEach((el) => {
          el.addEventListener("click", () => openR101Subpage(el.getAttribute("data-r101-open"), true));
          el.addEventListener("keydown", (e) => {
            if (e.key === "Enter" || e.key === " ") {
              e.preventDefault();
              openR101Subpage(el.getAttribute("data-r101-open"), true);
            }
          });
        });
        try {
          const savedSub = localStorage.getItem("pokebot_r101_sub") || "overview";
          openR101Subpage(savedSub, false);
        } catch (e) { openR101Subpage("overview", false); }

        // 2. Dual-Depth Toggle (Builder Brief ~4.5h vs Full Depth ~22h — synced across Overview & Lessons!)
        const briefBtns = Array.from(document.querySelectorAll("[data-r101-depth='brief']"));
        const fullBtns = Array.from(document.querySelectorAll("[data-r101-depth='full']"));
        function setR101Depth(mode, persist) {
          const isFull = (mode === "full");
          document.body.classList.toggle("r101-full", isFull);
          briefBtns.forEach((b) => b.classList.toggle("active", !isFull));
          fullBtns.forEach((b) => b.classList.toggle("active", isFull));
          if (persist) { try { localStorage.setItem("pokebot_r101_depth", isFull ? "full" : "brief"); } catch (e) {} }
          if (typeof window.__pokebotRefreshToc === "function") window.__pokebotRefreshToc();
        }
        briefBtns.forEach((b) => b.addEventListener("click", () => setR101Depth("brief", true)));
        fullBtns.forEach((b) => b.addEventListener("click", () => setR101Depth("full", true)));
        try { setR101Depth(localStorage.getItem("pokebot_r101_depth") || "brief", false); } catch (e) { setR101Depth("brief", false); }

        // 3. Clamped, Accessible Floating Symbol Tooltip (hover, focus, tap, Escape/scroll dismiss)
        const pop = document.createElement("div");
        pop.className = "sym-pop";
        pop.id = "r101SymPop";
        pop.setAttribute("role", "tooltip");
        pop.innerHTML = '<div class="sym-pop-head"><span class="sym-pop-name"></span><span class="sym-pop-units"></span></div><div class="sym-pop-meaning"></div><div class="sym-pop-num"></div>';
        document.body.appendChild(pop);
        const spName = pop.querySelector(".sym-pop-name");
        const spUnits = pop.querySelector(".sym-pop-units");
        const spMean = pop.querySelector(".sym-pop-meaning");
        const spNum = pop.querySelector(".sym-pop-num");
        let activeSym = null;

        function showSymPop(el) {
          activeSym = el;
          spName.textContent = el.getAttribute("data-sym-name") || "";
          spUnits.textContent = el.getAttribute("data-sym-units") || "";
          spMean.textContent = el.getAttribute("data-sym-meaning") || "";
          spNum.textContent = "Hitmonlee V2: " + (el.getAttribute("data-sym-num") || "");
          pop.classList.add("open");
          const r = el.getBoundingClientRect();
          const pw = pop.offsetWidth || 320;
          const ph = pop.offsetHeight || 110;
          const maxLeft = Math.max(12, window.innerWidth - pw - 12);
          const left = Math.max(12, Math.min(r.left, maxLeft));
          let top = r.top - ph - 10;
          if (top < 58) top = Math.min(window.innerHeight - ph - 12, r.bottom + 10);
          pop.style.left = left + "px";
          pop.style.top = Math.max(58, top) + "px";
        }
        function hideSymPop() { activeSym = null; pop.classList.remove("open"); }
        document.querySelectorAll(".sym").forEach((el) => {
          el.addEventListener("mouseenter", () => showSymPop(el));
          el.addEventListener("focus", () => showSymPop(el));
          el.addEventListener("mouseleave", hideSymPop);
          el.addEventListener("blur", hideSymPop);
          el.addEventListener("click", (e) => {
            e.stopPropagation();
            if (activeSym === el && pop.classList.contains("open")) hideSymPop();
            else showSymPop(el);
          });
        });
        window.addEventListener("scroll", hideSymPop, { passive: true });
        window.addEventListener("resize", hideSymPop, { passive: true });
        document.addEventListener("click", hideSymPop);
        document.addEventListener("keydown", (e) => { if (e.key === "Escape") hideSymPop(); });

        // 4. Mastery Checkboxes + Progress Bar + Top-Nav Green Mastery Dots
        const r101Checks = Array.from(document.querySelectorAll(".r101-check"));
        const r101Lbl = document.getElementById("r101ProgressLabel");
        const r101Bar = document.getElementById("r101ProgressBar");
        function syncR101Progress() {
          const done = r101Checks.filter((c) => c.checked).length;
          const pct = r101Checks.length ? (done / r101Checks.length) * 100 : 0;
          if (r101Lbl) r101Lbl.textContent = done + " / " + r101Checks.length + " MODULES MASTERED";
          if (r101Bar) r101Bar.style.width = pct.toFixed(1) + "%";
          r101Checks.forEach((cb) => {
            const sub = cb.getAttribute("data-mod-sub");
            const pill = cb.closest(".mastery-pill");
            if (pill) pill.classList.toggle("is-done", cb.checked);
            const tab = document.querySelector(".r101-subtab[data-r101-sub='" + sub + "']");
            if (tab) tab.classList.toggle("mastered", cb.checked);
          });
        }
        r101Checks.forEach((cb) => {
          const key = cb.getAttribute("data-key");
          try { if (localStorage.getItem(key) === "1") cb.checked = true; } catch (e) {}
          cb.addEventListener("change", () => {
            try { localStorage.setItem(key, cb.checked ? "1" : "0"); } catch (e) {}
            syncR101Progress();
          });
        });
        syncR101Progress();

        // 5. Jargon Decoder Search & Filter (with empty-state message & textContent)
        const gSearch = document.getElementById("glossSearch");
        const gCat = document.getElementById("glossCat");
        const gCount = document.getElementById("glossCount");
        const gEmpty = document.getElementById("glossEmpty");
        const gRows = Array.from(document.querySelectorAll("#glossTable tbody tr"));
        function filterGloss() {
          if (!gSearch || !gCat) return;
          const q = (gSearch.value || "").toLowerCase().trim();
          const cat = gCat.value || "";
          let shown = 0;
          gRows.forEach((tr) => {
            const txt = (tr.textContent || "").toLowerCase();
            const vis = (!cat || tr.getAttribute("data-gcat") === cat) && (!q || txt.includes(q));
            tr.style.display = vis ? "" : "none";
            if (vis) shown++;
          });
          if (gCount) gCount.textContent = "Showing " + shown + " / " + gRows.length + " terms";
          if (gEmpty) gEmpty.style.display = shown === 0 ? "block" : "none";
        }
        if (gSearch && gCat) {
          gSearch.addEventListener("input", filterGloss);
          gCat.addEventListener("change", filterGloss);
          filterGloss();
        }
      })();
"""


def build_robotics_101_section(out_p: Path, root: Path, rid: str) -> str:
    """Build Chapter 13 (`Robotics 101`) as a clean horizontal top-nav subpage workspace."""

    def _code_chip(rel: str) -> str:
        p = root / rel
        if not p.exists():
            return f"<code>{_esc(Path(rel).name)}</code>"
        return f'<a class="code-link" href="{_esc(_rel_href(out_p, p))}" target="_blank" rel="noopener">{_esc(Path(rel).name)}</a>'

    def _ext_card(tag: str, title: str, summary: str, url: str) -> str:
        return (
            f'<a class="ext-card" href="{_esc(url)}" target="_blank" rel="noopener">'
            f'<span class="kicker kicker-bronze">{_esc(tag)}</span>'
            f'<strong>{_esc(title)} ↗</strong>'
            f'<p>{_esc(summary)}</p>'
            "</a>"
        )

    def _anim_block(stem: str, fig_id: str, caption: str) -> str:
        mp4 = root / "docs" / "learning" / "animations" / f"{stem}.mp4"
        poster = root / "docs" / "learning" / "animations" / f"{stem}_poster.png"
        if not mp4.exists():
            return ""
        src = _rel_href(out_p, mp4)
        p_attr = f' poster="{_esc(_rel_href(out_p, poster))}"' if poster.exists() else ""
        return (
            '<figure class="anim-stage">'
            f'<video controls loop muted playsinline preload="metadata"{p_attr}>'
            f'<source src="{_esc(src)}" type="video/mp4"/></video>'
            f'<figcaption><strong>{_esc(fig_id)}</strong><span>{_esc(caption)}</span></figcaption>'
            "</figure>"
        )

    def _exam_cards(items: list[tuple[str, str, str]]) -> str:
        out = []
        for etype, q_html, a_html in items:
            out.append(
                '<div class="exam-card">'
                f'<span class="kicker kicker-bronze">{_esc(etype)} CHECK</span>'
                f'<div class="exam-q">{q_html}</div>'
                '<details class="exam-ans"><summary>Reveal Worked Solution</summary>'
                f'<div class="exam-ans-body">{a_html}</div></details>'
                "</div>"
            )
        return "".join(out)

    # ------------------------------------------------------------------
    # TRACK A: PHYSICAL & CLASSICAL FOUNDATIONS (M01 -> M03)
    # ------------------------------------------------------------------
    modules_a: list[dict[str, Any]] = [
        {
            "id": "M01", "track": "Track A · Physical Foundations", "cat": "DYNAMICS & ACTUATORS", "cat_cls": "",
            "title": "Spatial Mechanics, Closed-Chain Ankles & QDD Actuators",
            "short": "Dynamics", "time": "Brief 25 min · Full + Lab 2.5 hrs",
            "why": "Explains why Hitmonlee uses low-gear-ratio Quasi-Direct-Drive (QDD) RobStride motors and twin rear 7075-T6 aluminum ankle pushrods instead of high-geared harmonic drives.",
            "brief": [
                "<strong>Core Mental Model:</strong> Humanoid dynamics is Euler–Lagrange mechanics in 3D rigid-body algebra (<code>SE(3)</code>) with an unactuated 6-DOF floating torso base. Moving heavy ankle motors up the shin and driving the foot via twin rear pushrods slashes foot inertia.",
                "<strong>Why QDD Wins for Legged Robots:</strong> Low gear ratios (<code>6:1–10:1</code>) stay <em>backdrivable</em> (pushing the limb freely spins the rotor without shattering gear teeth). Because friction is tiny, torque tracks motor current directly (<code>τ = K<sub>t</sub>·I</code>) — no fragile $1,500 joint torque sensors needed.",
                "<strong>Reflected Inertia &amp; What to Check:</strong> Spinning a rotor through gear ratio <code>N</code> multiplies apparent inertia by <code>N<sup>2</sup>·I<sub>rotor</sub></code> (called <code>armature</code> in simulators). Always verify continuous vs. peak torque, Euler rod buckling, and ankle Jacobian singularities at deep crouch.",
            ],
            "eq": (
                f"{_sym('M(q)', 'param', 'Generalized Inertia Matrix', 'kg·m²', 'Configuration-dependent mass matrix (34 joints + 6-DOF floating base).', '38.95 kg total; RS-04 hip reflected inertia ~0.045 kg·m²')} "
                f"{_sym('q̈', 'state', 'Generalized Acceleration', 'rad/s²', 'Angular accelerations of all joints plus 6-DOF floating torso.', 'Up to 45 rad/s² during Hayyaa kick')} + "
                f"{_sym('C(q,q̇)q̇', 'state', 'Coriolis & Centrifugal Terms', 'N·m', 'Velocity-dependent cross-coupling torques between moving links.', 'Dominant in rapid leg swing & Siuuu spin')} + "
                f"{_sym('g(q)', 'env', 'Gravity Torque Vector', 'N·m', 'Static gravitational torques acting on every limb COM.', '~38 Nm continuous knee hold in 90° squat')} = "
                f"{_sym('S<sup>T</sup>τ', 'act', 'Actuated Joint Torques', 'N·m', 'Selection matrix Sᵀ maps 34 motor torques into floating-base dynamics (0 direct torque on the 6 floating base DOFs!).', '22× RobStride QDD (14–120 Nm) + 12× XC330')} + "
                f"{_sym('J<sup>T</sup>(q)', 'param', 'Contact Jacobian Transpose', 'm', 'Virtual-work map turning foot contact forces into joint torques (and twin pushrod forces f_rods into ankle τ = J_aᵀ f_rods).', 'Ankle J_a: r_p = 46 mm heel lever, r_r = 28 mm half-span')} "
                f"{_sym('f<sub>ext</sub>', 'env', 'External Contact Forces', 'N', 'Ground reaction forces (GRF) at the soles or dojo heavy-bag recoil.', '1g standing GRF = 382.1 N; 4g drop = 1,528 N')}"
            ),
            "eq_num": "(1.1)",
            "worked": (
                "<strong>Worked Hitmonlee Calculation (4g Drop Landing — Yield vs. Euler Buckling):</strong> "
                "At <code>4g</code> symmetric landing on <code>38.92 kg</code>, each foot takes <code>F = 763.6 N</code>. "
                "With 90 mm pitch &amp; 30 mm roll center-of-pressure offsets, ankle torques hit <code>τ<sub>p</sub> = 68.7 N·m</code> &amp; <code>τ<sub>r</sub> = 22.9 N·m</code>. "
                "Solving <code>τ = J<sub>a</sub><sup>T</sup>f<sub>rods</sub></code> (<code>r<sub>p</sub> = 46 mm</code>, <code>r<sub>r</sub> = 28 mm</code>) gives peak rod force <code>f<sub>max</sub> = 1,156 N</code>. "
                "On our Ø10 mm × 320 mm 7075-T6 pushrod: axial stress is only <code>14.7 MPa</code> (yield <code>503 MPa → SF<sub>yield</sub> = 34.2×</code>), "
                "while <strong>Euler critical buckling</strong> (<code>P<sub>cr</sub> = π<sup>2</sup>EI/L<sup>2</sup> = 3,392 N</code>) gives <strong><code>SF<sub>buckling</sub> = 2.93×</code></strong> — still passing <code>&gt;= 2.0×</code>, and proving why buckling (not yield!) governs slender pushrods."
            ),
            "anim": ("anim_m01_ankle_jacobian", "ANIM 01 // PARALLEL ANKLE PUSHROD JACOBIAN", "Common-mode rod push = pure pitch torque · Differential push = pure roll torque (rigid kinematics)"),
            "bridge": "You already know Euler–Lagrange equations. Modern legged robotics packages them in <b>SE(3)</b> spatial vectors so simulators solve forward dynamics in <i>O(N)</i> via Featherstone's algorithm, adds the underactuation selector <b>S<sup>T</sup></b> because a humanoid floats freely in air without bolts to the floor, couples Hitmonlee's twin rear pushrods via <b>τ<sub>ankle</sub> = J<sub>a</sub><sup>T</sup>f<sub>rods</sub></b> (or rotary crank ratio <code>[[0.90, 0.90], [0.60, -0.60]]</code> in <code>wire_codecs.py</code>), and executes soft MIT-mode impedance PD (<code>τ = K<sub>p</sub>(q*−q) + K<sub>d</sub>(q̇*−q̇) + τ<sub>ff</sub></code>) at 20 kHz inside each motor drive.",
            "ext": [
                ("LECTURE SERIES", "Kevin Lynch — Modern Robotics (Ch. 3–8 Book + 5-Min Videos)", "The gold-standard geometric introduction to SE(3) rigid-body motion, Jacobians, and manipulator dynamics — pairs crisp 5-minute videos with a free textbook.", "https://hades.mech.northwestern.edu/index.php/Modern_Robotics"),
                ("HARDWARE BIBLE", "Ben Katz — MIT Cheetah QDD Actuator Thesis", "The exact engineering thesis behind modern Quasi-Direct-Drive actuators (direct ancestor of Hitmonlee's RobStride RS-04/03/02/00 series).", "https://dspace.mit.edu/handle/1721.1/118671"),
            ],
            "code": ["src/pokebot/hal/robstride_can.py", "src/pokebot/hal/wire_codecs.py", "src/pokebot/hal/actuator_specs.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab01_ankle_pushrod_jacobian.py",
            "lab_desc": "Builds Hitmonlee's 2×2 parallel ankle Jacobian, solves pure pitch vs. pure roll rod forces, and verifies BOTH axial yield (34.2×) and Euler critical buckling (2.93×) at 4g landing.",
            "exams": [
                ("QUANTITATIVE", "If a CAD change halves Hitmonlee's ankle pitch lever arm <code>r<sub>p</sub></code> from <code>46 mm</code> to <code>23 mm</code> while keeping rod length <code>L = 320 mm</code> fixed, what happens to peak pushrod axial force <code>f</code> and Euler buckling safety factor <code>SF<sub>buck</sub> = P<sub>cr</sub> / f</code> for the same pitch torque?", "Since <code>τ<sub>p</sub> = r<sub>p</sub>(f<sub>L</sub> + f<sub>R</sub>)</code>, halving <code>r<sub>p</sub></code> <strong>doubles</strong> axial rod force <code>f</code>. Because Euler critical load <code>P<sub>cr</sub> = π<sup>2</sup>EI / (KL)<sup>2</sup></code> depends only on rod geometry/material (not <code>r<sub>p</sub></code>), doubling <code>f</code> <strong>halves</strong> the buckling safety factor (2× higher buckling demand; <code>2.93× → 1.47×</code>, failing our 2.0× gate!)."),
                ("BUG-SPOTTING", "A developer forgets to set rotor reflected inertia (<code>armature = N<sup>2</sup>·I<sub>rotor</sub></code>) in the simulator for a 9:1 hip motor. In sim the leg swings effortlessly; on real hardware the high-gain PD loop rings violently. Why?", "Without <code>N<sup>2</sup>·I<sub>rotor</sub></code> (`81×` the rotor inertia!), the simulator vastly underestimates effective joint inertia, letting you tune overly aggressive <code>K<sub>p</sub></code> gains that overshoot and chatter on the real metal drivetrain."),
                ("CONFERENCE DEFENSE", "A colleague asks: 'Why not use 100:1 harmonic drives in Hitmonlee's legs instead of 9:1 QDD actuators?' Give the crisp 2-sentence engineering rebuttal.", "A 100:1 harmonic drive multiplies reflected inertia by <code>10,000×</code> (vs <code>81×</code> for 9:1 QDD), turning the foot into a rigid hammer on landing that shatters gear teeth during jumps and destroys natural current-based compliance. QDD stays impact-safe, transparent, and affordable."),
            ],
        },
        {
            "id": "M02", "track": "Track A · Physical Foundations", "cat": "MECHATRONICS & RTOS", "cat_cls": "",
            "title": "48 V Power Electronics, Thermal I²t & 500 Hz Real-Time OS",
            "short": "Electronics & RT", "time": "Brief 20 min · Full + Lab 2.0 hrs",
            "why": "Explains why landing drives motors as generators into a 57 V over-voltage brake chopper, why copper heats as I²t, and why a 2 s LLM pause must never stall the 500 Hz motor loop.",
            "brief": [
                "<strong>Why Regenerative Braking Needs a 57 V OVP Chopper:</strong> Hitmonlee's <code>13S4P</code> Li-Ion battery charges to <code>13 × 4.2 V = 54.6 V</code>. On landing, spinning motors act as generators pushing current back up the 48 V bus. At 100% battery state-of-charge (SoC), the Battery Management System (BMS) opens its charge FETs to protect the cells — so without a <code>57 V</code> brake resistor dumping that pulse, bus voltage spikes past <code>60 V</code> and destroys the motor-drive inverter MOSFETs.",
                "<strong>Why Bus Delay Kills Balance:</strong> Think of pushing a child on a swing: pushing 180° late turns damping into violent runaway oscillation. A deterministic <code>CAN-FD</code> motor fieldbus keeps transport delay at <code>2 ms</code>; a sluggish <code>12 ms</code> bus erodes phase margin and causes sustained joint oscillation.",
                "<strong>Hard Real-Time Isolation:</strong> A 500 Hz control loop has a strict <code>2.0 ms</code> frame budget. Never share a lock between L0 motor I/O and slow L4 LLM/database calls; a separate bare-metal <code>STM32</code> hardware watchdog cuts main contactor power if the heartbeat stalls <code>&gt;50 ms</code>.",
            ],
            "eq": (
                f"{_sym('C<sub>th</sub>', 'param', 'Thermal Capacitance', 'J/K', 'Mass × specific heat of copper stator & aluminum housing.', 'RS-04 stator thermal time constant ~40 s')} "
                f"{_sym('dT/dt', 'state', 'Winding Heating Rate', '°C/s', 'Rate of motor copper temperature rise under load.', 'BMS derate 85°C / cut 100°C / resume 72°C')} = "
                f"{_sym('I<sup>2</sup>', 'act', 'Squared Phase Current', 'A²', 'Torque ∝ I, so copper Joule heat scales quadratically with torque! (3-phase FOC: 3/2 I_q² R_ph).', '3× torque burst = 9× heat generation!')} "
                f"{_sym('R(T)', 'param', 'Temp-Dependent Resistance', 'Ω', 'Copper resistance rises +0.39%/°C (positive thermal feedback!).', 'R rises +27% between 30°C SG ambient & 100°C')} − "
                f"({_sym('T', 'state', 'Winding Temp', '°C', 'Live NTC temperature polled over CAN-FD.', 'ThermalI2tTracker cosine derate from 81°C')} − "
                f"{_sym('T<sub>amb</sub>', 'env', 'Ambient Air Temp', '°C', 'Local environment temperature (Singapore outdoor = 35°C!).', '2× Delta BFB0712HH-A blowers hold bay ≤44.5°C')}) / "
                f"{_sym('R<sub>th</sub>', 'param', 'Thermal Resistance', 'K/W', 'Impedance from stator to anodized aluminum drum & airflow.', '3 W/mK silicone TIM pads on joint drums')} &nbsp;|&nbsp; "
                f"{_sym('Δφ', 'state', 'Phase Margin Loss', 'rad', 'Stability margin eaten directly by closed-loop transport delay.', '2 ms CAN loses 4.6° @ 40 rad/s; 12 ms loses 27.5°')} = −"
                f"{_sym('ω<sub>c</sub>', 'param', 'Gain Crossover Freq', 'rad/s', 'Closed-loop bandwidth where open-loop gain crosses 1 (higher stiffness K_p raises ω_c).', 'Stiff 500 Hz hip loop ~40–65 rad/s')} "
                f"{_sym('Δt<sub>bus</sub>', 'env', 'Control Transport Delay', 's', 'CAN-FD round-trip + ZOH sampling delay.', 'Hitmonlee 500 Hz CAN-FD = 2.0 ms')}"
            ),
            "eq_num": "(2.1)",
            "worked": (
                "<strong>Worked Hitmonlee Calculation (Drop Regen &amp; OVP Dump):</strong> "
                "Dropping <code>38.95 kg</code> from <code>0.40 m</code> releases <code>E = mgh = 152.8 J</code>. "
                "Even if 50% returns electrically (<code>76.4 J</code>), our 57 V OVP chopper across a <code>1.0 Ω</code> brake resistor "
                "dumps <code>P = 57<sup>2</sup> / 1.0 = 3,249 W</code> — absorbing the entire jump pulse in just <strong><code>23.5 ms</code></strong> "
                "safely below RobStride's <code>60.0 V</code> ceiling. In Lab 02, holding <code>100 N·m</code> on an RS-04 hip at <code>30 °C</code> SG ambient "
                "drives winding temp to <code>105.4 °C</code> and smoothly derates applied torque down to <code>54.8 N·m</code>."
            ),
            "anim": ("anim_m02_can_delay_phase", "ANIM 02 // CAN-FD LATENCY & PHASE MARGIN COLLAPSE", "0 ms ideal (dashed) vs. 2 ms Hitmonlee CAN-FD (stable) vs. 12 ms sluggish bus (sustained oscillation!)"),
            "bridge": "Control theory meets thermodynamics: a pure transport delay <i>e<sup>−sΔt</sup></i> leaves gain untouched while subtracting phase linearly (<i>Δφ = −ω<sub>c</sub>Δt</i>) — plus digital zero-order hold adds <code>0.5 T<sub>s</sub> = 1 ms</code> lag. Meanwhile copper loss scales as <i>I<sup>2</sup>R(T)</i>: doubling squat torque quadruples heat while hotter copper increases resistance further, which is why Hitmonlee runs both hardware BMS cutoffs (<code>85°C → 100°C</code>) and smooth <code>ThermalI2tTracker</code> torque derating.",
            "ext": [
                ("MIT COURSE", "Russ Tedrake — MIT 6.8210 Underactuated Robotics", "The best modern graduate course on nonlinear dynamics, torque limits, phase portraits, and real physical control boundaries.", "https://underactuated.mit.edu/"),
                ("ELECTRONICS", "Texas Instruments — Motor Drives, FOC & Regenerative Braking", "Practical industrial reference explaining Field-Oriented Control (FOC), inverter MOSFET voltage spikes, and DC-bus brake choppers.", "https://www.ti.com/motor-drivers/overview.html"),
            ],
            "code": ["src/pokebot/hal/bms_estop.py", "src/pokebot/hal/sim_to_real.py", "src/pokebot/os/scheduler.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab02_can_delay_and_thermal.py",
            "lab_desc": "Sweeps 0–12 ms CAN-FD latency to trigger real phase-margin limit-cycle collapse at 12 ms, sizes the 57 V OVP chopper, and runs ThermalI2tTracker into live torque derating.",
            "exams": [
                ("QUANTITATIVE", "A stiff ankle loop has crossover frequency <code>ω<sub>c</sub> = 60 rad/s</code> and <code>45°</code> of baseline phase margin at zero delay. At what bus transport delay <code>Δt<sub>bus</sub></code> (in ms) does phase margin hit <code>0°</code> (instability)?", "<code>45° = π/4 ≈ 0.7854 rad</code>. Setting <code>ω<sub>c</sub>·Δt = 0.7854</code> gives <code>Δt = 0.7854 / 60 = 13.1 ms</code> — which is why Hitmonlee's <code>2 ms</code> CAN-FD stays rock-solid while a <code>12–14 ms</code> bus oscillates violently!"),
                ("BUG-SPOTTING", "Your robot stands calmly until a user speaks a Mandarin question. While Ollama generates tokens for 1.8 s, the legs go limp and the STM32 watchdog trips E-Stop. What architectural bug caused this?", "A shared mutex or synchronous call coupled the slow 1 Hz L4 LLM thread to the 500 Hz L0 motor loop, starving heartbeat updates past 50 ms. Fix: lock-free atomic double-buffers (<code>scheduler.py</code>) + dedicated async worker thread."),
                ("CONFERENCE DEFENSE", "Why can't Hitmonlee's 842 Wh 13S4P Li-Ion battery simply absorb the 76 J of regenerative energy from a drop landing without an external OVP brake resistor?", "At 100% SoC (54.6 V), the JBD BMS opens its charge FETs to prevent overcharging cells. With the battery disconnected from charging, regenerative back-EMF has nowhere to go, spiking the bus past 60 V and destroying the RobStride inverter MOSFETs unless the 57 V brake chopper clamps it."),
            ],
        },
        {
            "id": "M03", "track": "Track A · Physical Foundations", "cat": "CONTROL & ESTIMATION", "cat_cls": "",
            "title": "Manifold State Estimation (SO(3)) & Whole-Body Control",
            "short": "Control & SO(3)", "time": "Brief 25 min · Full + Lab 2.5 hrs",
            "why": "On physical hardware there is ZERO ground-truth root position oracle — fuse noisy gyro/accelerometer IMUs on SO(3) with leg forward kinematics (FK) and 8× sole force-sensing resistors (FSRs) while catching wet bathroom tile slip.",
            "brief": [
                "<strong>Why Gyro + Accel Fusion Works:</strong> A gyroscope is crisp short-term but drifts linearly over time; an accelerometer is noisy during footsteps but always knows which way gravity points down. A Mahony PI filter on the 3D rotation group <code>SO(3)</code> blends both without Euler gimbal lock.",
                "<strong>The Classic Sim-to-Real Cheat:</strong> Reading MuJoCo's ground-truth <code>data.qpos[0:3]</code> or <code>data.qvel[0:3]</code> works in sim and fails 100% on real metal. Instead, assume a planted stance foot has zero world velocity and invert leg forward kinematics — then watch the velocity residual <code>‖v<sub>FK</sub> − v<sub>IMU</sub>‖</code> to catch wet-tile slip!",
                "<strong>WBC vs. MPC vs. RL:</strong> Classical Whole-Body Control (WBC) and Model Predictive Control (MPC) solve quadratic programs from analytical equations (exact, but brittle on unmodeled slip). Frontier humanoids blend RL locomotion with a smooth 500 Hz skill blender.",
            ],
            "eq": (
                f"{_sym('e<sub>g</sub>', 'state', 'Mahony Gravity Tilt Error', 'rad', 'Cross-product between measured body gravity vector & predicted gravity (drives PI attitude correction on SO(3) without gimbal lock).', 'Converges 17.1° → 1.37° in Lab 03')} = "
                f"{_sym('ĝ<sub>meas</sub>', 'env', 'Unit Accelerometer Gravity', 'unit vec', 'Measured gravity direction in torso frame (gated when |a| ≈ 9.81 m/s²).', 'Xsens MTi-3 + BMI088 backup check @ 500 Hz')} × "
                f"{_sym('R<sub>WB</sub><sup>T</sup>e<sub>z</sub>', 'state', 'Predicted Gravity in Body', 'unit vec', 'World vertical unit vector rotated into body frame via estimated SO(3) matrix R_WB.', 'Updated via exact quaternion exponential map')} &nbsp;|&nbsp; "
                f"{_sym('<sup>W</sup>v̂<sub>b</sub>', 'state', 'World-Frame Pelvis Velocity', 'm/s', 'World-frame torso velocity inferred from planted foot kinematics (zero ground-truth qvel!).', '0.09 cm root-z RMSE in state_estimator.py')} = −"
                f"{_sym('R<sub>WB</sub>', 'state', 'Body→World Rotation', 'SO(3)', 'Transforms body-frame foot velocity into world frame.', 'Strict zero-qpos orientation estimate')}("
                f"{_sym('J<sub>f</sub>(q)q̇', 'param', 'Leg FK Foot Velocity', 'm/s', 'Linear velocity of sole center relative to pelvis from 6 leg encoders (Forward Kinematics).', 'Analytical 6-DOF FK in leg_sole_vel_pelvis()')} + "
                f"{_sym('ω<sub>b</sub>', 'env', 'Body Angular Rate', 'rad/s', '3-axis gyro angular velocity.', 'MTi-3 500 Hz')} × "
                f"{_sym('p<sub>bf</sub>', 'param', 'Pelvis→Foot Lever Arm', 'm', 'Vector from pelvis origin to stance sole (creates tangential velocity ω×p).', '~0.65 m standing leg length')})"
            ),
            "eq_num": "(3.1)",
            "worked": (
                "<strong>Worked Hitmonlee Logic (Load-Bearing Wet-Tile Slip Rejection):</strong> "
                "A slipping foot on wet Singapore bathroom tiles still bears weight (<code>FSR ≥ 120 N</code>), NOT zero load! "
                "<code>ContactSwitchedStateEstimator</code> detects stance above <code>22 N</code>, then checks settled stance (<code>≥ 120 N</code>): "
                "when the sliding foot's FK velocity disagrees with IMU prediction by <code>‖v<sub>FK</sub> − v<sub>IMU</sub>‖ &gt; 0.34 m/s</code>, "
                "it latches <code>wet_floor_slip_detected = True</code> and throttles FK trust from <code>0.42 → 0.08</code> to lean on IMU dead-reckoning."
            ),
            "anim": ("anim_m03_so3_vs_euler", "ANIM 03 // SO(3) MAHONY FUSION & LOADED WET-TILE SLIP GATE", "Noisy accel fused into clean SO(3) pitch · Wet-tile velocity residual > 0.34 m/s under load flags slip"),
            "bridge": "Why is there a minus sign in <code><sup>W</sup>v̂<sub>b</sub> = −R<sub>WB</sub>(J<sub>f</sub>q̇ + ω<sub>b</sub> × p<sub>bf</sub>)</code>? Because if a planted foot is stationary on the floor (<code><sup>W</sup>v<sub>f</sub> = 0</code>), then moving the foot backward relative to the pelvis means the pelvis is moving <em>forward</em> in the world! Also note: gravity observes pitch &amp; roll on <code>SO(3)</code>, never yaw — yaw requires visual/LiDAR odometry (M05).",
            "ext": [
                ("FOUNDATIONAL PAPER", "Hartley et al. — Contact-Aided Invariant EKF (IJRR)", "The seminal paper proving how formulating a Kalman filter directly on the Lie group SE₂(3) makes humanoid state estimation heading-invariant and rock-solid.", "https://arxiv.org/abs/1904.09251"),
                ("REFERENCE NOTES", "ETH Zurich — Robot Dynamics Lecture Notes (Hutter / Siegwart)", "Clear, compact graduate reference bridging floating-base kinematics, operational-space WBC, and bipedal stability criteria.", "https://arxiv.org/abs/1705.05065"),
            ],
            "code": ["src/pokebot/control/state_estimator.py", "src/pokebot/control/skill_blender.py", "src/pokebot/control/programmed_actions.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab03_so3_mahony_filter.py",
            "lab_desc": "Runs a PI Mahony SO(3) filter with gyro bias rejection (17.1° → 1.37° tilt error), then drives Hitmonlee's real ContactSwitchedStateEstimator through a loaded wet-tile slip event.",
            "exams": [
                ("QUANTITATIVE", "Hitmonlee stands upright (<code>p<sub>bf</sub> = [0, 0, -0.65] m</code>) and pitches forward at <code>ω<sub>y</sub> = 0.5 rad/s</code> while feet stay planted with locked leg joints (<code>q̇ = 0</code>). What world forward velocity <code>v<sub>x</sub></code> does Eq. (3.1) estimate?", "<code>ω<sub>b</sub> × p<sub>bf</sub> = [0, 0.5, 0] × [0, 0, -0.65] = [-0.325, 0, 0] m/s</code>. With the minus sign: <code><sup>W</sup>v̂<sub>b,x</sub> = −(−0.325) = +0.325 m/s</code> forward — exact inverted-pendulum kinematics!"),
                ("BUG-SPOTTING", "Your estimator passes standing tests with 0.5° error, but during a rapid 0.4g forward sprint the estimated torso pitch suddenly tilts 22° backward and triggers a false fall recovery. Why?", "Linear forward acceleration adds to gravity inside the accelerometer reading (<code>|a| &gt; 9.81 m/s²</code>), fooling a naive filter into thinking 'down' tilted backward. Fix: gate down accelerometer gain whenever <code>|‖a‖ − 9.81|</code> grows large (just as <code>state_estimator.py</code> does!)."),
                ("CONFERENCE DEFENSE", "Why can't an IMU + leg encoders alone prevent yaw drift over a 5-minute walk through Ross's apartment?", "Gravity points vertically along world Z, so <code>ĝ<sub>meas</sub> × ĝ<sub>est</sub></code> produces zero torque around the vertical yaw axis — yaw is unobservable from accelerometer + gyro alone and must be anchored by 360° LiDAR/visual SLAM (M05)."),
            ],
        },
    ]

    # ------------------------------------------------------------------
    # TRACK B: MODERN ROBOTICS TOOLCHAIN (T01 -> T03)
    # ------------------------------------------------------------------
    modules_b: list[dict[str, Any]] = [
        {
            "id": "T01", "track": "Track B · Modern Toolchain", "cat": "TOOLCHAIN · CONCEPT & CAD", "cat_cls": "cat-tool",
            "title": "Generative AI (Nano Banana / Hunyuan3D) → Parametric B-Rep CAD",
            "short": "Concept → CAD", "time": "Brief 20 min · Full 1.5 hrs",
            "why": "Draws the exact boundary between where generative AI accelerates robot industrial design and where precision parametric B-Rep CAD (build123d / FreeCAD) MUST take over so a CNC shop can actually cut metal.",
            "brief": [
                "<strong>Where Nano Banana &amp; Hunyuan3D Belong:</strong> Nano Banana (2D generative image studio) + Hunyuan3D-2mv (multi-view 3D mesh generator) are unbeatable for silhouette exploration and organic shell aesthetics in minutes instead of weeks — <strong>never</strong> for bearing bores, bolt circles, or structural clearances.",
                "<strong>B-Rep (.step) vs. Polygon Mesh (.stl / .3mf):</strong> CNC machines need mathematical NURBS surfaces (<code>.step</code>, ISO 10303 exchange) machined to <code>±0.05 mm</code> ISO 2768-m tolerances. MJF/SLS 3D printers take watertight <code>.3mf</code> meshes (preferred over unitless <code>.stl</code>).",
                "<strong>Blender Cycles Is an Audit Instrument:</strong> Studio softbox path-tracing reveals surface kinks, floating limbs, and claw-socket gaps that flat CAD viewports completely hide.",
            ],
            "pipeline": [
                _sym("Nano Banana (2D)", "env", "2D Concept Image Generator", "PNG 4-View", "Generates orthographic front/side/rear industrial-design sheets for rapid visual iteration.", "Locked 4-view Hitmonlee concept (IoU 0.920)"),
                _sym("Hunyuan3D-2mv", "state", "Multi-View 3D Sculpt", "OBJ / GLB", "Reconstructs organic character curvature from locked 2D turnarounds.", "Base organic armor curvature before CAD cleanup"),
                _sym("build123d + FreeCAD", "act", "Parametric B-Rep CAD", ".STEP / .3MF", "Code-driven OpenCASCADE NURBS geometry with exact bearing bores, M3/M5 threads & tolerances.", "66 single-solid .step CNC + 54 .3mf armor parts"),
                _sym("Blender Cycles", "param", "Photoreal Path-Tracing QA", "PNG / MP4", "Physically-based studio lighting exposing visual flaws before ordering metal.", "9-zone audit sheet & low-light Activate video"),
            ],
            "tool_matrix": [
                ("Nano Banana (2D AI)", "Rapid concept exploration & locked 4-view orthographic style references.", "Never treat pixels as dimensional CAD or copy proportions blindly without kinematic checks."),
                ("Hunyuan3D-2mv", "Organic aesthetic outer shells (helmet domes, sculpted torso contours).", "Never slice AI meshes with flat planes to make joints, feet, or load-bearing brackets."),
                ("build123d (Python CAD)", "Version-controlled parametric 7075-T6 spines, yokes, pushrods & bolt patterns.", "Avoid for freeform clay-like character surfaces where OCCT fillets become fragile."),
                ("FreeCAD", "Automated single-solid STEP verification, 2D blueprints & interactive inspection.", "Never hand-edit assembly positions in FreeCAD GUI — it desyncs from Git & spec JSON!"),
                ("Blender Cycles", "Photoreal studio visual QA, material roughness checks & city hero replays.", "Polygonal mesh tool only — never export Blender meshes to a 5-axis CNC mill."),
            ],
            "worked": (
                "<strong>Hitmonlee Triage Split (`zone_checklist_and_joinery.json`):</strong> "
                "<code>66/72</code> load-bearing parts (7075-T6 spines, hip yokes, closed-chain ankle pushrods, claw sockets) are pure parametric B-Rep <code>.step</code> solids verified single-solid in FreeCAD; "
                "the remaining 6 cosmetic/flexible parts (TPU bellows &amp; soft pads) ship as watertight <code>.3mf</code>. Zero ship-in-a-bottle traps: automated 3D swept-insertion playtest passes <code>15/15</code>."
            ),
            "anim": None,
            "bridge": "Think of <b>B-Rep CAD (`.step`)</b> as exact analytical equations (like symbolic circles `x² + y² = r²`) and <b>polygon meshes (`.stl`/`.3mf`)</b> as piecewise-linear finite-element triangulations. A CNC mill needs exact curves to bore a bearing pocket within ±0.05 mm; a GPU raytracer or 3D printer needs watertight triangles.",
            "ext": [
                ("PYTHON CAD", "build123d — Code-First Parametric B-Rep CAD", "Open-source Python CAD library built on OpenCASCADE — lets Git, pytest, and AI agents author real machinable STEP files.", "https://build123d.readthedocs.io/"),
                ("OPEN INSPECTOR", "FreeCAD — Open-Source Parametric B-Rep Inspector", "Industry-capable open B-Rep viewer & headless Python verification engine we use to validate 66/66 single-solid STEP exports.", "https://www.freecad.org/"),
                ("RENDER ENGINE", "Blender Cycles — Physically-Based Raytracing", "Free studio path-tracer powering our metallic paint verification, exploded views, and photoreal city replays.", "https://www.blender.org/"),
            ],
            "code": ["src/pokebot/factory/cad/hitmonlee_builder.py", "src/pokebot/factory/audit/workbench_playtest.py", "src/pokebot/factory/export/order_pack.py"],
            "lab_cmd": "conda activate pokebot\npokebot-factory verify-checkpoint embodiments/hitmonlee_v2",
            "lab_desc": "Runs Hitmonlee's automated CAD containment, ROM clearance (50/50), and 3D hex-key workbench assembly playtest (15/15 swept insertions).",
            "exams": [
                ("QUANTITATIVE", "A 6806 bearing outer diameter is <code>42.000 mm</code>. If an AI triangle mesh approximates the circle with 24 straight chords (15° per segment), what is the chordal sagitta error <code>s = R(1 − cos(7.5°))</code> — and does it fit an <code>±0.025 mm</code> bearing press tolerance?", "<code>s = 21.0 × (1 − cos 7.5°) = 0.180 mm</code> (diameter shrinks by <code>0.36 mm</code>!) — <strong>7× worse</strong> than an ISO 2768-m / H7 bearing tolerance! That's why every bearing bore MUST be exact NURBS B-Rep (<code>.step</code>, ISO 10303) machined to ISO 2768-m / ASME Y14.5 tolerances."),
                ("BUG-SPOTTING", "You order an MJF PA12 torso shell from a 3D sculpt with zero wall-thickness check and no clamshell split line. On delivery it prints cleanly, but you physically cannot slide the aluminum torso spine inside. What DFM gate was skipped?", "A <strong>3D swept-insertion &amp; clamshell assembly playtest</strong> (anti-ship-in-a-bottle check)! Our <code>workbench_playtest.py</code> simulates sliding every internal module along its real insertion axis with zero clash before ordering parts."),
                ("CONFERENCE DEFENSE", "Is a generative image tool like Nano Banana actually useful in serious hardware engineering, or is it just hype?", "Extremely useful when strictly scoped to <em>Stage 00 Industrial Design</em>: locking silhouette proportions, color-blocking, and 4-view visual coherence in minutes — provided you immediately hand off to parametric B-Rep CAD for every millimeter of structure, fasteners, and kinematics."),
            ],
        },
        {
            "id": "T02", "track": "Track B · Modern Toolchain", "cat": "TOOLCHAIN · SIM & COMPUTE", "cat_cls": "cat-tool",
            "title": "Simulators (MuJoCo / Omniverse / Isaac Lab), MJCF vs. URDF & ONNX",
            "short": "Sim, Omniverse & RL", "time": "Brief 20 min · Full 1.5 hrs",
            "why": "Explains how CAD becomes a 500 Hz physics twin without closed-chain breakage, how NVIDIA Omniverse → Isaac Sim → Isaac Lab fit together, how MuJoCo rollouts reverse-render in Blender Cycles, and how policies deploy in 0.033 ms via folded ONNX.",
            "brief": [
                "<strong>URDF vs. MJCF vs. OpenUSD (Omniverse):</strong> <code>URDF</code> is strictly a kinematic tree — it <strong>cannot natively model closed loops</strong> like Hitmonlee's twin ankle pushrods! <code>MJCF</code> (MuJoCo XML) natively supports closed-chain constraints &amp; tendons; <code>OpenUSD</code> is the scene foundation of <strong>NVIDIA Omniverse</strong>.",
                "<strong>The NVIDIA Omniverse Stack Clarified:</strong> <strong>Omniverse</strong> is NVIDIA's OpenUSD + RTX real-time 3D platform; <strong>Isaac Sim</strong> is the robotics simulator built <em>on</em> Omniverse (RTX cameras, LiDAR, PhysX); <strong>Isaac Lab</strong> sits on top of Isaac Sim to train 4,096+ parallel RL humanoids in minutes.",
                "<strong>Fast Physics → Photoreal Demo Replay + Folded ONNX:</strong> Train fast in MuJoCo/Isaac Lab, then export joint trajectories (<code>.npz</code>) directly into our headless <strong>Blender Cycles</strong> metallic rig for cinema-grade demos. For onboard execution, fold observation normalization (<code>VecNormalize</code>) into a <code>&lt;0.05 ms</code> static <code>.onnx</code> graph.",
            ],
            "pipeline": [
                _sym("STEP / STL (72 parts)", "param", "Exact CAD Solids", "38.955 kg", "Mass & inertia tensors computed straight from 7075-T6 / PA12 / motor specs.", "±0.0% CAD ↔ MuJoCo mass parity"),
                _sym("CoACD + Primitives", "env", "Collision Hulls", "Convex", "Decomposes non-convex armor while keeping flat analytical sole boxes.", "Zero faceted contact chatter"),
                _sym("MuJoCo / Isaac Lab", "state", "Physics & GPU RL", "500 Hz / 4k envs", "Fast accurate CPU contact (MuJoCo) + 4,096-env GPU parallel training (MJX / Isaac Lab).", "9 un-cheated CP2 arenas + 7 PBR worlds"),
                _sym("Folded ONNX", "act", "Edge Policy Graph", "0.033 ms p99", "Observation norm + MLP + clip baked into one static C++ inference graph.", "walk_omni/policy_folded.onnx (62→16)"),
            ],
            "tool_matrix": [
                ("MuJoCo / MJX", "500 Hz contact fidelity, closed-chain constraints, fast laptop/CI tests & JAX GPU RL.", "Avoid when you need photoreal RTX camera feeds for vision-heavy VLA training (use Isaac Sim)."),
                ("NVIDIA Omniverse / Isaac Sim / Lab", "Omniverse (OpenUSD+RTX) -> Isaac Sim (sensors/RTX vision) -> Isaac Lab (4,096+ GPU RL humanoids).", "Overkill for rapid laptop unit tests or quick controller debugging (heavy VRAM & cold-start)."),
                ("MuJoCo → Blender Cycles Replay", "Reverse-rendering any recorded MuJoCo/Isaac .npz trajectory onto our photoreal metallic Cycles rig & city arenas.", "Offline cinema demo export only — never runs inside a live 500 Hz control loop."),
                ("CoACD", "Curved armor/torso/limb shells that must stay watertight for self-collision checks.", "Avoid on flat foot soles — use pure analytical box primitives to prevent contact micro-bounce."),
                ("URDF / MJCF / OpenUSD", "Use MJCF for MuJoCo closed loops; OpenUSD for Omniverse/Isaac Sim; URDF only for legacy ROS tools.", "Never expect URDF → USD conversion to preserve parallel ankle pushrod loops automatically."),
                ("ONNX Runtime", "Deterministic <0.05 ms edge deployment of small RL control MLPs on Jetson/CPU.", "Not for training backprop or large autoregressive LLMs (use llama.cpp / Ollama / TensorRT-LLM)."),
            ],
            "worked": (
                "<strong>Why Training on Laptop CPU Takes Days vs. 20 Min on Cloud GPU:</strong> "
                "A laptop CPU steps ~1–4 MuJoCo environments (`~3,000 steps/s`) — reaching 3M PPO steps for vertical stairs takes ~16+ minutes per iteration and hours to tune. "
                "Parallelizing 4,096 humanoids on an RTX 4090 / A100 in MJX or Isaac Lab runs at <code>&gt;150,000 steps/s</code> (~50× faster) for ~$15–$40 total via our portable Cloud GPU Pack."
            ),
            "anim": None,
            "bridge": "Think of <b>MuJoCo</b> as an ultra-fast C++ differential-equation + complementarity contact solver, and <b>ONNX Runtime</b> as compiling your trained neural policy into a stripped, zero-allocation C++ math kernel (like exporting a quant model from Python research notebooks into a C++ trading engine).",
            "ext": [
                ("PHYSICS ENGINE", "Google DeepMind — MuJoCo & MJX Documentation", "Authoritative reference on MJCF XML, tendon/equality constraints, contact solvers, and GPU-accelerated JAX rollouts.", "https://mujoco.readthedocs.io/"),
                ("GPU RL SUITE", "NVIDIA Isaac Lab — Open-Source GPU Humanoid RL", "NVIDIA's modular framework for training 4,096 parallel humanoids in minutes on RTX 4090 / A100 GPUs.", "https://isaac-sim.github.io/IsaacLab/"),
                ("EDGE RUNTIME", "ONNX Runtime — Deterministic Edge Inference", "Cross-platform C++/Python runtime executing graph-folded neural policies with sub-millisecond tail latency.", "https://onnxruntime.ai/"),
            ],
            "code": ["src/pokebot/factory/export/isaac_usd.py", "src/pokebot/sim/arenas/mesh_lod.py", "src/pokebot/control/onnx_policy.py", "tools/gpu_train_cp2.py"],
            "lab_cmd": "conda activate pokebot\npython tools/bench_onnx_policy.py",
            "lab_desc": "Benchmarks Hitmonlee's real graph-folded ONNX policies (walk_omni & push_balance) for p50/p99 latency and <1e-5 numerical parity against PyTorch.",
            "exams": [
                ("QUANTITATIVE", "Hitmonlee's RL policy runs at <code>50 Hz</code> (<code>20.0 ms</code> budget per step). If folded ONNX inference takes <code>0.035 ms</code> p99, what percentage of the 50 Hz budget does inference consume?", "<code>0.035 / 20.0 = 0.175%</code> — leaving 99.8% of CPU headroom for perception, A* navigation, and 500 Hz motor I/O!"),
                ("BUG-SPOTTING", "You export an RL policy from Stable-Baselines3 (SB3) to ONNX, run it in the 3D Sandbox, and Hitmonlee immediately collapses — even though evaluation inside SB3 walked 10 m cleanly. What did you forget to fold into the ONNX graph?", "The <strong><code>VecNormalize</code> running observation mean &amp; variance</strong> (and final action clipping)! Raw un-normalized IMU/joint readings push the MLP into saturated nonsense unless normalization is baked inside the ONNX graph."),
                ("CONFERENCE DEFENSE", "Why does Pokebot export BOTH MuJoCo MJCF and NVIDIA Isaac USD instead of using URDF for everything?", "URDF is strictly a tree format that breaks on closed-chain linkages like Hitmonlee's twin ankle pushrods. MJCF gives fast, exact laptop/CI physics with closed-chain constraints, while OpenUSD unlocks 4,096-env GPU RL and RTX synthetic vision in Isaac Sim."),
            ],
        },
        {
            "id": "T03", "track": "Track B · Modern Toolchain", "cat": "TOOLCHAIN · EDGE & DATA", "cat_cls": "cat-tool",
            "title": "Edge Compute (Jetson / STM32), ROS 2 vs. Zenoh, Telemetry & LeRobot",
            "short": "Edge Stack", "time": "Brief 20 min · Full 1.5 hrs",
            "why": "Shows the production software stack running inside Hitmonlee's torso: why a bare-metal STM32 pairs with Jetson Orin NX, why Zenoh beats DDS over Wi-Fi, and how LeRobot v2.1 turns teleop into VLA data.",
            "brief": [
                "<strong>Why Jetson Orin NX + Separate STM32 Watchdog:</strong> Jetson Orin NX 16 GB (100 TOPS AI, Linux + <code>PREEMPT_RT</code>) runs vision, ONNX, and local Qwen 2.5 — while an independent bare-metal <code>STM32</code> MCU enforces the 50 ms hardware E-Stop contactor so a Linux kernel panic or Python GC pause can never drop the robot unsafely.",
                "<strong>ROS 2 DDS vs. Eclipse Zenoh:</strong> ROS 2 is unmatched for off-the-shelf Nav2/SLAM packages, but stock DDS multicast storms over apartment Wi-Fi/NAT. <strong>Zenoh</strong> bridges robot-to-laptop telemetry cleanly with low overhead; inside L0 itself, we keep a lean zero-broker spine (Python today for rapid sim prototyping, portable to C++/Rust with <code>mlockall</code> for production hard-RT).",
                "<strong>Three Distinct Data Formats:</strong> Use <code>NPZ / Foxglove MCAP</code> for 500 Hz hardware fault debugging, <code>SQLite</code> for Hitmonlee's persistent personal memory, and <code>LeRobot v2.1</code> (Parquet + MP4) for 20 Hz imitation/VLA training episodes.",
            ],
            "pipeline": [
                _sym("Jetson Orin NX + STM32", "act", "Onboard Compute + Safety MCU", "100 TOPS + 50ms WD", "Linux AI brain + bare-metal safety contactor watchdog. (Future Jetson Thor in Bay E1 requires carrier swap + higher thermal budget).", "19V 5A rail + 2× Delta blowers"),
                _sym("Zenoh / SocketCAN", "env", "Fieldbus & Wireless Pub/Sub", "5 Mbps CAN / Wi-Fi", "4× isolated CAN-FD motor channels locally + optional Zenoh bridge for tetherless Wi-Fi/5G telemetry.", "0 discovery storms on home Wi-Fi"),
                _sym("Flight Log + Cockpit", "state", "500 Hz Telemetry & Replay", "NPZ / JSONL / SSE", "Ring-buffered 500 Hz black-box capture + offline HTML oscilloscope + PIN-gated 10 Hz Web Cockpit.", "flight_replay_sample.html"),
                _sym("Ollama + LeRobot v2.1", "param", "Local LLM & VLA Dataset", "qwen2.5:3b / Parquet", "Async local bilingual dialogue (never in L0/L1!) + HuggingFace-standard imitation episodes.", "demo_recorder.py + vlm_router.py"),
            ],
            "tool_matrix": [
                ("Jetson Orin NX + STM32", "Onboard GPU inference (ONNX/Whisper/Qwen) + hardware-isolated E-Stop safety.", "Never treat CPython on Linux as hard-RT without C++/Rust L0 + hardware MCU watchdog; Thor upgrade needs carrier + power swap."),
                ("ROS 2 (DDS)", "Multi-team labs pulling off-the-shelf Nav2, MoveIt2, or vendor LiDAR drivers.", "Avoid 40 distributed DDS nodes inside a single-body 500 Hz motor balance loop or over Wi-Fi/5G NAT."),
                ("Eclipse Zenoh", "Tetherless robot-to-cloud / Wi-Fi / 5G telemetry and fleet debugging without DDS storms.", "Unnecessary overhead for intra-process shared-memory L0 motor ticks on one board."),
                ("NPZ / Foxglove MCAP", "500 Hz black-box post-mortem analysis (torques, BMS voltage, IMU, FSRs).", "Not an ML training dataset format (use LeRobot v2.1 for VLA training)."),
                ("Ollama / Qwen 2.5", "Private, offline, zero-API-cost bilingual EN/中文 apartment conversation & tool routing.", "NEVER place inside L0/L1/L2 safety or balance loops (0.5–2 s non-deterministic latency!)."),
            ],
            "worked": (
                "<strong>Why Hitmonlee Has a Rear 128×128 QR OLED + PIN-Gated Cockpit:</strong> "
                "A humanoid has no monitor or keyboard. On a new Wi-Fi network, Hitmonlee opens a local setup hotspot and paints a scannable QR code on its rear stealth OLED — letting Ross join from his phone, store home Wi-Fi + hotspot failover, and control the robot over PBKDF2-PIN + HMAC-authenticated 10 Hz SSE."
            ),
            "anim": None,
            "bridge": "Think of Hitmonlee's edge stack like a <b>low-latency trading box</b>: an ultra-lean 500 Hz execution engine (`L0/L1` + hardware `STM32` kill-switch) isolated via lock-free ring buffers from slow research/NLP analytics (`L4 Qwen 2.5`), with every tick streamed to an O(1) black-box flight recorder.",
            "ext": [
                ("MIDDLEWARE", "Eclipse Zenoh — Zero-Discovery-Storm Robotics Pub/Sub", "Modern Rust-based pub/sub protocol adopted by ROS 2 Jazzy/Kilted (`rmw_zenoh`) to fix DDS multicast issues over Wi-Fi and 5G.", "https://zenoh.io/"),
                ("ROBOT OS", "ROS 2 Documentation — Industry Robotics Ecosystem", "The open-source robotics ecosystem worth knowing for third-party sensor drivers, TF2 transforms, and MoveIt2/Nav2 tooling.", "https://docs.ros.org/"),
                ("DATA STANDARD", "HuggingFace LeRobot — Open Imitation & VLA Data Format", "Parquet + MP4 episode format enabling plug-and-play fine-tuning of π₀, ACT, Diffusion Policy, and NVIDIA GR00T N1.", "https://github.com/huggingface/lerobot"),
                ("TELEMETRY", "Foxglove Studio & MCAP — Robotics Black-Box Replay", "Industry-standard robotics telemetry visualization & container spec inspiring our offline 500 Hz Flight Replay.", "https://foxglove.dev/"),
            ],
            "code": ["src/pokebot/os/scheduler.py", "src/pokebot/os/flight_logger.py", "src/pokebot/cognition/demo_recorder.py", "src/pokebot/interfaces/companion_web.py"],
            "lab_cmd": "conda activate pokebot\npokebot app --port 8765",
            "lab_desc": "Launches Hitmonlee's PIN-authenticated Companion Web Cockpit (10 Hz SSE live telemetry, 360° radar scope, Qwen chat, and capability switchboard).",
            "exams": [
                ("QUANTITATIVE", "A 500 Hz black-box logger records <code>34</code> joints × <code>4</code> float32 telemetry values (<code>q, q̇, τ, T</code>) every tick. What is the raw uncompressed bandwidth in kB/s and MB/min?", "<code>34 × 4 × 4 bytes = 544 B/tick</code> → <code>544 × 500 = 272 kB/s ≈ 16.3 MB/min</code> — tiny for an NVMe SSD, which is why recording EVERY second of physical flight is mandatory."),
                ("BUG-SPOTTING", "You drop 30 ROS 2 nodes using default UDP multicast DDS onto an apartment Wi-Fi router so your laptop can view telemetry. Suddenly your phone Wi-Fi crawls and packets drop. Why, and what fixes it?", "DDS multicast discovery floods consumer Wi-Fi routers with broadcast traffic. Fix: keep internal L0–L2 communication local on Jetson and bridge laptop telemetry cleanly via <strong>Zenoh</strong> or unicast HTTP/SSE."),
                ("CONFERENCE DEFENSE", "Can pure Python on Linux guarantee hard 500 Hz real-time deadlines on physical hardware? Be brutally honest.", "No — CPython's GIL, garbage collector, and dynamic allocations can stall by tens of milliseconds. Our Python scheduler proves lock-free architecture in simulation, while physical production hard-RT L0 uses a compiled C++/Rust RT thread (<code>SCHED_FIFO</code> + <code>mlockall</code>) backed by an independent bare-metal <code>STM32</code> watchdog."),
            ],
        },
    ]

    # ------------------------------------------------------------------
    # TRACK C: FRONTIER PHYSICAL INTELLIGENCE (M04 -> M07)
    # ------------------------------------------------------------------
    modules_c: list[dict[str, Any]] = [
        {
            "id": "M04", "track": "Track C · Frontier Physical AI", "cat": "REINFORCEMENT LEARNING", "cat_cls": "cat-ai",
            "title": "Deep RL, Asymmetric Actor-Critic & Sim-to-Real Locomotion",
            "short": "Deep RL & PPO", "time": "Brief 25 min · Full + Lab 3.0 hrs",
            "why": "Bridges stochastic optimal control / HJB straight into Proximal Policy Optimization (PPO), Generalized Advantage Estimation (GAE), and why sim-trained walking transfers zero-shot onto Hitmonlee.",
            "brief": [
                "<strong>PPO + GAE in Quant Terms:</strong> RL is stochastic dynamic programming (Bellman/HJB) without an analytical transition matrix. <code>GAE(λ)</code> is a bias–variance control variate for returns, and PPO's clipping band <code>[1−ε, 1+ε]</code> is a cheap first-order trust region preventing destructive gradient steps.",
                "<strong>Asymmetric Actor-Critic (Sim2Real Secret):</strong> During GPU training, the <strong>Critic</strong> sees privileged simulator ground truth (exact COM, floor friction, external pushes) for ultra-clean gradients — and is <strong>completely discarded at deployment</strong>. The deployed <strong>Actor</strong> sees ONLY noisy onboard IMU + encoders + velocity commands.",
                "<strong>Domain Randomization Kills Reality Gap:</strong> Randomizing mass (±15%), friction (<code>μ ∈ [0.35, 1.1]</code>), 2 ms CAN delay, and winding thermal limits every episode forces the Actor to infer slippery floors implicitly instead of overfitting to one simulator constant.",
            ],
            "eq": (
                f"{_sym('L<sup>CLIP</sup>(θ)', 'act', 'PPO Clipped Surrogate', 'scalar', 'Objective maximized via SGD; caps probability-ratio step size to prevent policy collapse.', 'Trains all 9 CP2 athletic skills')} = "
                f"𝔼<sub>t</sub>[ min( {_sym('r<sub>t</sub>(θ)', 'state', 'Policy Probability Ratio', 'ratio', 'π_θ(a_t|s_t) / π_old(a_t|s_t): how much the updated policy shifted on action a_t.', 'Stays inside [0.8, 1.2] for ε = 0.20')} "
                f"{_sym('Â<sub>t</sub>', 'env', 'GAE(λ) Advantage', 'return', 'How much better action a_t performed than Critic baseline V(s_t): Σ (γλ)^l δ_{t+l}.', 'Computed using privileged sim Critic (discarded at deploy!)')}, "
                f"clip(r<sub>t</sub>, 1−{_sym('ε', 'param', 'Trust-Region Clip ε', 'unitless', 'Max fractional shift per update; caps good-action boost at 1+ε and bad-action suppression at 1−ε.', 'Hitmonlee PPO default ε = 0.20')}, 1+ε) Â<sub>t</sub> ) ]"
            ),
            "eq_num": "(4.1)",
            "worked": (
                "<strong>Worked Hitmonlee Numbers (`lab04_ppo_clip_and_onnx.py`):</strong> "
                "When a lucky trajectory gives <code>Â<sub>t</sub> = +2.70</code> and an aggressive gradient pushes <code>r<sub>t</sub> = 3.50</code>, "
                "unclipped policy gradient jumps to <code>+9.45</code> (destroying walking stability!), while PPO caps the surrogate at <code>1.20 × 2.70 = +3.24</code> (zero gradient past 1.20!). "
                "After training, our folded <code>walk_omni/policy_folded.onnx</code> (62→16) runs in <strong><code>0.033 ms</code> p99</strong> on CPU."
            ),
            "anim": ("anim_m04_ppo_asymmetric", "ANIM 04 // PPO TRUST REGION & ASYMMETRIC ACTOR-CRITIC", "Positive Advantage caps boost at 1+ε · Negative Advantage caps suppression at 1−ε · Critic discarded at deploy"),
            "bridge": "Physicists and quants pick up Deep RL faster than almost anyone: an MDP is a discrete-time stochastic control process, the Value function <i>V(s)</i> solves the discrete Hamilton–Jacobi–Bellman (HJB) equation, <b>GAE(λ)</b> smoothly interpolates between low-variance 1-step TD bootstrapping (<i>λ=0</i>) and unbiased Monte Carlo returns (<i>λ=1</i>), and <b>PPO</b> approximates Natural Policy Gradient without inverting a million-parameter Fisher matrix.",
            "ext": [
                ("MATH EXPLAINER", "OpenAI Spinning Up — PPO & Policy Gradients", "The cleanest 15-minute mathematical derivation of policy gradients, GAE(λ), and why PPO clipping works in practice.", "https://spinningup.openai.com/en/latest/algorithms/ppo.html"),
                ("LOCOMOTION PAPER", "Rudin et al. (ETH Zurich) — Learning to Walk in Minutes", "The landmark paper proving massively parallel GPU RL + domain randomization trains real-world legged robots in under 20 minutes.", "https://arxiv.org/abs/2109.11978"),
            ],
            "code": ["src/pokebot/sim/training/cp2_envs.py", "src/pokebot/sim/training/checkpoint2_rl.py", "src/pokebot/control/onnx_policy.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab04_ppo_clip_and_onnx.py",
            "lab_desc": "Demonstrates GAE(λ) variance vs. bias across λ ∈ {0, 0.95, 1.0}, proves PPO clipping stops wild r=3.50 updates, and benchmarks Hitmonlee's real policy_folded.onnx on CPU.",
            "exams": [
                ("QUANTITATIVE", "Suppose <code>Â<sub>t</sub> = +2.0</code>, <code>ε = 0.20</code>, and the current gradient step already moved <code>r<sub>t</sub>(θ) = 1.35</code>. What is the gradient <code>∂L<sup>CLIP</sup> / ∂r<sub>t</sub></code> at this sample?", "<strong>Exactly <code>0</code>!</strong> Because <code>r<sub>t</sub> &gt; 1 + ε = 1.20</code> with positive advantage, the <code>min</code> selects the flat constant plateau <code>1.20 × 2.0 = 2.40</code>, cutting off any further risky push."),
                ("BUG-SPOTTING", "You train a 'vertical box jump' RL policy and reward height <code>z</code>. After 2M steps you watch the video: the robot slams its shins into the side of the box, vibrates upward on contact penetration, and never cleanly jumps. What happened?", "<strong>Reward hacking!</strong> Without strict both-feet-airborne clearance gates, flat zero-ramp geometry, and <code>&lt;4g</code> landing impact penalties, RL happily exploits contact physics loopholes — which is why our 9 CP2 envs enforce strict un-cheated geometry and anti-cheat tests."),
                ("CONFERENCE DEFENSE", "How can an Asymmetric Critic legally use ground-truth floor friction and COM during training if Hitmonlee doesn't have those sensors in Ross's apartment?", "Because the <strong>Critic is strictly a training scaffold and is deleted before deployment!</strong> Only the Actor MLP (which never sees privileged truth — only noisy onboard IMU + encoders) is exported to ONNX for the Jetson."),
            ],
        },
        {
            "id": "M05", "track": "Track C · Frontier Physical AI", "cat": "PERCEPTION & AUTONOMY", "cat_cls": "cat-ai",
            "title": "Multi-Wave Perception, 60 GHz Glass Radar, A* & Priority BTs",
            "short": "Perception & BT", "time": "Brief 20 min · Full + Lab 2.0 hrs",
            "why": "Explains why optical cameras and 905 nm LiDAR miss clean Singapore apartment balcony glass, how 60 GHz mmWave radar catches it, and why a deterministic Priority Behavior Tree guards every command.",
            "brief": [
                "<strong>Why Multi-Wave Sensing Beats Cameras Alone:</strong> Optical 905 nm LiDAR and RGB pass straight through clean glass at most angles (~4% Fresnel reflectance at normal incidence). <code>60 GHz</code> mmWave radar (<code>λ = 5 mm</code>) has much higher dielectric reflectance (~19%/surface) plus wider beamwidth catching near-normal glass &amp; mullions — stopping Hitmonlee safely before balcony doors.",
                "<strong>2D Occupancy + Admissible A*:</strong> Inflating apartment walls and sofas by Hitmonlee's radius (<code>0.26 m</code>) turns a 3D robot into a point moving through free configuration space, where 8-connected A* with exact <code>√2</code> diagonal cost finds optimal collision-free routes.",
                "<strong>Priority Behavior Tree (Zero FSM Spaghetti):</strong> Deterministic priority ordering guarantees hard invariants always preempt user chat: <code>E-Stop &gt; Fall Recovery &gt; Thermal Cutoff &gt; 60 GHz Glass Halt &gt; Private Room Geofence &gt; User Goal</code>.",
            ],
            "eq": (
                f"{_sym('u', 'state', 'Image Pixel Coordinates', 'px (homog.)', '2D camera pixel projection [u, v, 1]ᵀ of a 3D world point (before Brown-Conrady lens distortion).', '8 onboard cameras · 0% self-occlusion')} ~ "
                f"{_sym('K', 'param', 'Camera Intrinsics Matrix', 'px', 'Focal lengths (f_x, f_y) & optical center (c_x, c_y).', 'Front stereo IMX708 + wrist cam + D435i')} "
                f"[{_sym('R|t', 'env', 'Camera Extrinsics', 'SE(3)', '3×4 rigid transform from world frame into camera frame.', 'D435i pitched -52° -> 7.9 cm ahead of claws')}] "
                f"{_sym('X<sub>w</sub>', 'env', 'Homogeneous 3D Point', 'm (ℝ⁴)', '3D world point [X, Y, Z, 1]ᵀ.', 'Fused with 4D LiDAR + 2× 60 GHz radar')} &nbsp;|&nbsp; "
                f"{_sym('f(n)', 'act', 'A* Total Priority Cost', 'm', 'Estimated shortest path through grid cell n.', 'Mean CTE 0.03 m in SG Apartment')} = "
                f"{_sym('g(n)', 'state', 'Exact Path Cost So Far', 'm', 'Accumulated distance from start (1.0 orthogonal, √2 diagonal).', '0.05 m grid inflated by 0.26 m radius')} + "
                f"{_sym('h(n)', 'param', 'Admissible Heuristic', 'm', 'Euclidean distance h(n) ≤ true remaining cost h*(n) -> guarantees shortest path!', 'Zero-collision path around sofa & doorway')}"
            ),
            "eq_num": "(5.1)",
            "worked": (
                "<strong>Worked Hitmonlee Safety Case (Clear Balcony Glass):</strong> "
                "Walking at <code>0.85 m/s</code> toward the balcony door, optical LiDAR reads <code>4.50 m</code> (straight through clean glass). "
                "The front TI <code>IWR6843</code> 60 GHz radar returns <code>0.52 m</code>. Fusing <code>min(optical, radar) = 0.52 m &lt; 0.75 m</code> "
                "trips the L2 Glass-Halt guard node inside the Priority BT, injects the glass barrier into <code>OccupancyGrid2D</code>, and halts smoothly before impact."
            ),
            "anim": None,
            "bridge": "Physicists recognize multi-wave perception immediately as <b>electromagnetic spectrum complementarity</b>: visible/905 nm NIR photons see rich texture &amp; edges (but transmit through glass), 60 GHz millimeter waves reflect off dielectric glass &amp; penetrate rain/steam (but have coarse angular resolution), and 8–14 μm LWIR thermal sees warm humans in pitch darkness.",
            "ext": [
                ("YOUTUBE LECTURES", "Cyrill Stachniss — Photogrammetry, Mapping & SLAM", "University of Bonn's world-renowned, math-clear lecture series on camera projection, occupancy grids, ICP, and SLAM.", "https://www.youtube.com/@CyrillStachniss"),
                ("OPEN BOOK", "Colledanchise & Ögren — Behavior Trees in Robotics and AI", "Free, concise book explaining why modern humanoids and drones use Priority Behavior Trees instead of tangled finite-state machines.", "https://arxiv.org/abs/1709.00084"),
            ],
            "code": ["src/pokebot/autonomy/world_io.py", "src/pokebot/autonomy/apartment_nav.py", "src/pokebot/autonomy/behavior_tree.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab05_glass_radar_astar.py",
            "lab_desc": "Runs Hitmonlee's real OccupancyGrid2D + 8-connected A* planner around an apartment sofa, then injects a 60 GHz clear-glass balcony barrier to prove optical-blind crash vs. radar-fused reroute & halt.",
            "exams": [
                ("QUANTITATIVE", "Hitmonlee walks at <code>v = 0.85 m/s</code> with max safe deceleration <code>a = 1.5 m/s²</code> and <code>100 ms</code> perception lag. What minimum glass-halt trigger distance is needed to stop before impact?", "Reaction distance <code>0.85 × 0.10 = 0.085 m</code> + braking distance <code>v²/(2a) = 0.7225 / 3.0 = 0.241 m</code> = <strong><code>0.326 m</code></strong> minimum. Our <code>0.75 m</code> trigger leaves &gt;2× safety margin!"),
                ("BUG-SPOTTING", "A developer sets A* diagonal grid step cost to <code>1.414</code> while using exact Euclidean heuristic <code>hypot(dx, dy)</code>, or multiplies <code>h(n)</code> by <code>2.0</code> for speed. What theoretical guarantee breaks?", "Admissibility (<code>h(n) ≤ h*(n)</code>)! Whenever <code>h(n)</code> overestimates true remaining cost (even slightly, or via <code>2×</code> inflation), A* is no longer guaranteed to return the shortest optimal path — use exact <code>math.sqrt(2.0)</code>."),
                ("CONFERENCE DEFENSE", "Why does Hitmonlee still need a deterministic Priority Behavior Tree in L2 if we already have an LLM brain in L4?", "LLMs are probabilistic and slow (0.5–2 s). You never ask an LLM whether to stop before a glass balcony door, respect a private bathroom geofence, or cut torque on E-Stop — deterministic L2 guards enforce hard safety invariants at 30 Hz regardless of what L4 suggests."),
            ],
        },
        {
            "id": "M06", "track": "Track C · Frontier Physical AI", "cat": "VLA & IMITATION", "cat_cls": "cat-ai",
            "title": "Vision-Language-Action (VLA), Action Chunking & Flow Matching",
            "short": "VLAs & Flow", "time": "Brief 25 min · Full + Lab 3.0 hrs",
            "why": "Demystifies 2025–2026's defining frontier breakthrough (π₀, Figure Helix, NVIDIA GR00T N1) — connecting directly from physics continuity equations & quant SDEs to smooth 20 Hz humanoid manipulation.",
            "brief": [
                "<strong>Why Naive MSE Imitation Crashes:</strong> If human teleoperation demos pass 50% left and 50% right around a vase, an L2/MSE neural network predicts the average — driving straight into the vase! Generative policies (Diffusion / Flow Matching) sample cleanly from ONE valid mode.",
                "<strong>Action Chunking (ACT) &amp; Receding Horizon:</strong> Predicting a block of <code>H = 16</code> future actions at once eliminates jerky frame-to-frame jitter. Running <strong>receding-horizon re-planning</strong> (executing the first ~5 steps and temporally ensembling the fresh chunk) keeps reaction crisp despite 100 ms GPU latency.",
                "<strong>Dual-System S2 → S1 → S0 + Flow Matching:</strong> Frontier humanoids split slow semantic reasoning (<strong>System 2</strong> VLM, 1–9 Hz) from fast visuomotor chunks (<strong>System 1</strong> VLA, 20–200 Hz) over a 500 Hz balance spine (<strong>System 0</strong>). <strong>Flow Matching</strong> beats Diffusion via straight optimal-transport ODE paths requiring only 5–10 Euler steps!",
            ],
            "eq": (
                f"{_sym('dx<sub>τ</sub>/dτ', 'state', 'Flow ODE Velocity', 'action (τ ∈ [0,1])', 'Transport velocity w.r.t. dimensionless flow time τ ∈ [0, 1] from noise x₀ to clean action chunk x₁.', 'Integrated in 5–10 Euler steps @ 20 Hz')} = "
                f"{_sym('v<sub>θ</sub>', 'act', 'Learned Vector Field', 'neural net', 'Action expert conditioned on camera frames o_t and language goal ℓ.', 'Core of Physical Intelligence π₀ & GR00T N1')}"
                f"(x<sub>τ</sub>, τ | {_sym('o<sub>t</sub>', 'env', 'Multimodal Observation', 'RGB + q', 'Eye + right-wrist camera pixels + proprioceptive joint angles.', 'Hitmonlee cam_wrist_inspect_right + dual eyes')}, "
                f"{_sym('ℓ', 'env', 'Language Instruction', 'tokens', 'Natural EN/中文 task instruction from user or System 2 VLM.', 'e.g. Hand me the water bottle on the desk')}) &nbsp;|&nbsp; "
                f"ℒ<sub>CFM</sub> = 𝔼‖v<sub>θ</sub> − ({_sym('x<sub>1</sub>', 'state', 'Demo Action Chunk', 'ℝ^(H×D)', 'Ground-truth H-step trajectory from LeRobot teleop dataset.', 'H=16 chunk recorded in demo_recorder.py')} − x<sub>0</sub>)‖<sup>2</sup>"
            ),
            "eq_num": "(6.1)",
            "worked": (
                "<strong>Live Proof in Lab 06 (`lab06_flow_matching_2d.py`):</strong> "
                "On a symmetric 2D obstacle dataset (50% reach <code>+1.0</code>, 50% reach <code>−1.0</code>), naive MSE outputs <code>y = 0.000</code> (instant obstacle crash). "
                "Training pure <strong>independent-coupling</strong> Conditional Flow Matching (`x<sub>0</sub> ~ N(0, I)` with zero oracle pairing!) in 45 lines of PyTorch takes <strong>~2.5 s on CPU</strong> and splits <strong>95.0%</strong> of samples cleanly around the obstacle in 10 Euler ODE steps."
            ),
            "anim": ("anim_m06_flow_matching", "ANIM 06 // CONDITIONAL FLOW MATCHING ODE VS. NAIVE MSE CRASH", "Straight linear transport from N(0, I) splits cleanly into Mode A & B while naive MSE crashes dead-center"),
            "bridge": "Physicists and quants recognize Conditional Flow Matching immediately: it is the <b>continuity equation / deterministic optimal-transport ODE</b> (the probability-flow twin of Fokker–Planck SDEs!). Instead of learning a noisy score function over 100 steps, you regress straight velocity vectors <i>x<sub>1</sub> − x<sub>0</sub></i> along linear interpolants <i>x<sub>τ</sub> = (1−τ)x<sub>0</sub> + τx<sub>1</sub></i>.",
            "ext": [
                ("FRONTIER VLA", "Physical Intelligence — π₀ Flow-Matching VLA", "The landmark blog & paper coupling a VLM backbone to a Flow-Matching action expert for general dexterous manipulation.", "https://www.physicalintelligence.company/blog/pi0"),
                ("HUMANOID VLA", "Figure AI — Helix Dual-System S1/S2 Architecture", "Engineering blueprint showing 7–9 Hz System 2 semantic VLM steering a 200 Hz System 1 visuomotor humanoid controller.", "https://www.figure.ai/news/helix"),
                ("OPEN WEIGHTS", "NVIDIA Isaac GR00T N1 Foundation Model", "Open dual-system humanoid foundation model pairing a VLM planner with a Flow/Diffusion action head — compatible with our LeRobot exporter.", "https://arxiv.org/abs/2503.14734"),
                ("CORE MATH", "Lipman et al. — Flow Matching for Generative Modeling", "The clean 12-page original paper deriving Conditional Flow Matching (CFM) from continuous normalizing flows.", "https://arxiv.org/abs/2210.02747"),
            ],
            "code": ["src/pokebot/cognition/vla_client.py", "src/pokebot/cognition/wrist_inspector.py", "src/pokebot/cognition/demo_recorder.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab06_flow_matching_2d.py",
            "lab_desc": "Trains a real 45-line PyTorch independent-coupling Conditional Flow Matching model on CPU in ~2.5 s and proves 95% multimodal obstacle clearance vs. 0% for naive MSE.",
            "exams": [
                ("QUANTITATIVE", "A VLA runs at <code>10 Hz</code> (<code>100 ms</code> inference latency) and emits an action chunk of <code>H = 16</code> steps spaced at <code>20 ms</code> (50 Hz). How many milliseconds of future motion does one chunk cover, and how many initial steps are already stale by arrival?", "Total horizon: <code>16 × 20 ms = 320 ms</code>. With <code>100 ms</code> inference lag, the first <code>100 / 20 = 5</code> steps are already stale on arrival — so Real-Time Chunking (receding horizon) starts execution at step 5 and re-plans every ~100 ms!"),
                ("BUG-SPOTTING", "You train a manipulation network with L2/MSE loss on 500 teleop demos where the demonstrator grabs a mug either by the handle or by the rim. At test time the hand hovers awkwardly between handle and rim and knocks the mug over. Why?", "<strong>Mode averaging!</strong> Under L2 loss, the Bayes-optimal predictor is the conditional expectation <code>E[a | o]</code>, which lands in empty air between two valid grasp modes. Replace L2 with Flow Matching or Diffusion."),
                ("CONFERENCE DEFENSE", "Someone at a robotics conference (CoRL) says: 'Delete RL and WBC — run a single 20 Hz VLA directly to all 34 joint torques!' What breaks first on a bipedal humanoid?", "Bipedal ankle/hip balance needs 200–500 Hz closed-loop torque feedback (from M02, a 50 ms delay at 20 Hz collapses phase margin and drops the robot immediately). That is why Figure Helix, GR00T, and Hitmonlee keep a fast 500 Hz S0 balance spine underneath a 10–20 Hz S1 VLA."),
            ],
        },
        {
            "id": "M07", "track": "Track C · Frontier Physical AI", "cat": "WORLD MODELS & GPI", "cat_cls": "cat-ai",
            "title": "VLMs, Persistent Memory, World Models (JEPA / Dreamer) & GPI",
            "short": "World Models", "time": "Brief 20 min · Full + Lab 2.0 hrs",
            "why": "Completes the 5-layer stack: separating a text LLM / Vision-Language Model + 3-pillar SQLite memory from Learned World Models (DreamerV3, V-JEPA) and safe opt-in Free Will.",
            "brief": [
                "<strong>LLM vs. VLM vs. VLA vs. World Model:</strong> Hitmonlee's local <code>qwen2.5:3b</code> is a fast offline <strong>text LLM</strong> for EN/中文 chat &amp; tool routing; a <strong>VLM</strong> (Cloud Gemini/GPT-4o) adds image reasoning (~1 Hz, no motor torques); a <strong>VLA</strong> outputs 20 Hz motor chunks; a <strong>World Model</strong> predicts how the physical world will evolve under candidate actions!",
                "<strong>Why Persistent 3-Pillar Memory Beats Context Windows:</strong> Stuffing history into an 8k prompt fails across days. Hitmonlee's <code>memory_store.py</code> persists 3 structured SQLite pillars — <em>Apartment Spatial Map</em>, <em>Personal Episodic Facts</em>, and <em>Procedural Preferences</em> — with explicit Owner <code>DELETE /api/memory</code> wipe controls.",
                "<strong>DreamerV3 vs. V-JEPA (Latent Prediction):</strong> Predicting every raw RGB pixel wastes huge compute on irrelevant wall textures. <strong>DreamerV3</strong> learns a compact stochastic latent state (RSSM) to train RL inside imagined rollouts; <strong>V-JEPA</strong> predicts deterministic masked spatiotemporal ViT patch embeddings in latent space for physical intuition &amp; MPC.",
            ],
            "eq": (
                f"{_sym('z<sub>t+1</sub>', 'state', 'Next Latent World State', 'latent vec/tokens', 'Abstract physical state (compact RSSM vector in DreamerV3; spatiotemporal ViT patch embeddings in V-JEPA).', 'Future Bay E1 upgrade target')} ~ "
                f"{_sym('p<sub>φ</sub>', 'param', 'Learned Dynamics Model', 'World Model', 'Stochastic transition p_φ (DreamerV3) or deterministic predictor f_φ (V-JEPA 2-AC) imagining action outcomes.', 'Enables mental lookahead before moving')}("
                f"{_sym('z<sub>t</sub>', 'state', 'Current Latent State', 'latent', 'Encoded observation without wasting capacity on raw pixel noise.', 'Compresses visual clutter into physics state')}, "
                f"{_sym('a<sub>t</sub>', 'act', 'Candidate Action', 'action', 'Hypothetical reach, step, or push evaluated in imagination before acting.', 'Arbitrated by L2 safety + L4 Free Will')}) &nbsp;|&nbsp; "
                f"{_sym('S2', 'env', 'System 2 (0.2–2 Hz)', 'LLM/VLM', 'Slow semantic planner + 3-pillar SQLite memory.', 'Local Qwen 2.5 + Cloud VLM Router')} → "
                f"{_sym('S1', 'act', 'System 1 (10–50 Hz)', 'VLA/RL', 'Fast reactive visuomotor & athletic locomotion.', 'vla_client.py + folded ONNX')} → "
                f"{_sym('S0', 'state', 'System 0 (500 Hz)', 'WBC/CAN', 'Hard real-time motor spine & hardware safety.', '500 Hz scheduler + STM32 watchdog')}"
            ),
            "eq_num": "(7.1)",
            "worked": (
                "<strong>Hitmonlee Full 5-Layer Loop Running Today (`pokebot sandbox --qwen`):</strong> "
                "Say <code>\"Remember my sunglasses are on the kitchen\"</code> → Whisper STT → L4 Qwen + <code>memory_store.py</code> persists spatial fact in SQLite → "
                "ask <code>\"Where are my sunglasses?\"</code> later → instant recall without stalling the 500 Hz L0 loop; "
                "then say <code>\"Go to the bathroom\"</code> → L2 private-room geofence deterministically refuses!"
            ),
            "anim": None,
            "bridge": "Think of a <b>Latent World Model</b> like a reduced-order physics model (or a statistical factor model in commodities quant finance): you project high-dimensional noisy pixel streams onto a structured latent manifold where physical cause-and-effect is smooth, fast to roll forward, and free of irrelevant surface noise.",
            "ext": [
                ("WORLD MODELS", "Yann LeCun — A Path Towards Autonomous Machine Intelligence (JEPA)", "The manifesto explaining why generative pixel prediction fails for planning and why Joint-Embedding Predictive Architectures (JEPA) model physics in latent space.", "https://openreview.net/forum?id=BZ5a1r-kVsf"),
                ("VIDEO JEPA", "Meta AI — V-JEPA 2 (Self-Supervised Video World Models for Robotics)", "Demonstrates latent masked-embedding video prediction paired with zero-shot action-conditioned robotic planning.", "https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/"),
                ("LATENT RL", "Hafner et al. — Mastering Diverse Domains (DreamerV3)", "Landmark algorithm proving an agent can learn a compact stochastic latent world model (RSSM) and master tasks inside imagined rollouts.", "https://arxiv.org/abs/2301.04104"),
            ],
            "code": ["src/pokebot/cognition/vlm_router.py", "src/pokebot/cognition/memory_store.py", "src/pokebot/cognition/free_will_loop.py"],
            "lab_cmd": "conda activate pokebot\npokebot sandbox --arena sg_apartment --qwen",
            "lab_desc": "Talk live to Hitmonlee with local Qwen 2.5 — test persistent spatial memory recall + private bathroom geofence refusal while watching the 50 Hz physics HUD stay silky smooth.",
            "exams": [
                ("QUANTITATIVE", "A pixel-space video model predicts <code>256×256×3 = 196,608</code> RGB values per frame, whereas a DreamerV3-style compact RSSM latent state uses <code>512</code> floats. What is the state-space compression ratio (and how does V-JEPA differ)?", "<strong><code>384×</code> smaller state space</strong> (<code>196,608 / 512</code>), enabling fast imagined rollouts. Note: <strong>V-JEPA</strong> keeps spatial structure via ViT patch tokens rather than pooling to one 512-d vector — trading compact vector size for richer spatial object grounding!"),
                ("BUG-SPOTTING", "You store conversation history solely inside an LLM's 8k-token prompt window. Two weeks later Ross asks 'Where did I leave my keys?' and the robot hallucinates 'on the sofa.' What architectural piece is missing?", "Persistent structured external memory! Hitmonlee's <code>memory_store.py</code> separates working chat context from 3-pillar SQLite storage (spatial objects, episodic events, preferences) with deterministic retrieval and Owner <code>DELETE /api/memory</code> controls."),
                ("CONFERENCE DEFENSE", "Is Hitmonlee's local Qwen 2.5 (`qwen2.5:3b`) the same thing as a VLM, a VLA, or a World Model? Give the crisp 15-second conference answer.", "No: <code>qwen2.5:3b</code> is an offline <strong>text LLM</strong> (personality + tool routing); a <strong>VLM</strong> adds image understanding (~1 Hz S2); a <strong>VLA</strong> adds an action head emitting 20 Hz motor chunks (S1); a <strong>World Model</strong> predicts future physical states under candidate actions. Frontier GPI orchestrates all of them over a 500 Hz S0 spine."),
            ],
        },
    ]

    all_mods = modules_a + modules_b + modules_c

    # 28-term Frontier Robotics Event, Twitter/X & r/robotics Jargon Decoder
    glossary = [
        ("VLA", "Frontier AI", "Vision-Language-Action model (π₀, Helix, GR00T) mapping camera pixels + text directly into continuous robot action chunks.", "L3 · vla_client.py"),
        ("VLM", "Frontier AI", "Vision-Language Model (Gemini, GPT-4o, Qwen-VL) reasoning about images & text at ~0.5–2 Hz without outputting motor torques.", "L4 · vlm_router.py"),
        ("JEPA / V-JEPA", "World Models", "Joint-Embedding Predictive Architecture (LeCun): predicts masked spatiotemporal latent patch representations instead of raw pixels.", "M07 · Future Bay E1"),
        ("World Model", "World Models", "Learned neural simulator of physical dynamics (DreamerV3 RSSM, V-JEPA 2, Cosmos) enabling mental lookahead before moving.", "M07 · Sim + Learned"),
        ("System 1 / System 2", "Frontier AI", "Dual-frequency brain split (Figure Helix / GR00T): slow semantic VLM (S2) steering a fast reactive visuomotor policy (S1) over 500 Hz S0.", "L4 S2 → L3/L1 S1 → L0"),
        ("Action Chunking (ACT)", "Imitation", "Predicting H future actions (e.g. 16 steps) per pass with receding-horizon re-planning — kills jitter & hides inference latency.", "L3 · vla_client.py"),
        ("Flow Matching", "Imitation", "Continuous-time optimal-transport ODE transforming Gaussian noise into smooth robot action chunks in 5–10 Euler steps.", "M06 · Lab 06"),
        ("Diffusion Policy", "Imitation", "Denoising SDE/score model generating multimodal trajectories (avoids averaging 'go left' + 'go right' into an obstacle).", "M06 · Imitation"),
        ("Embodied / Physical AI", "Frontier AI", "AI grounded in a real body governed by inertia, friction, contact, thermal limits, and irreversible safety constraints.", "Entire Pokebot Stack"),
        ("Cross-Embodiment", "Frontier AI", "A single policy trained across many robot morphologies (arms, bipeds, quadrupeds) via unified state/action tokenization.", "151-Robot Factory"),
        ("Sim2Real", "RL & Sim", "Transferring policies trained in MuJoCo / Isaac Lab onto physical metal without crashing from friction, latency, or sensor mismatch.", "L0 · sim_to_real.py"),
        ("Domain Randomization", "RL & Sim", "Randomizing mass, friction, actuator delay, and IMU noise every episode so policies generalize zero-shot to real hardware.", "CP2 · cp2_envs.py"),
        ("Asymmetric Actor-Critic", "RL & Sim", "Privileged sim-truth Critic trains a deployable noisy-sensor Actor, then the Critic is discarded before edge deployment.", "M04 · sim_to_real.py"),
        ("PPO + GAE", "RL & Sim", "Proximal Policy Optimization + Generalized Advantage Estimation — workhorse clipped policy-gradient RL for legged locomotion.", "M04 · Lab 04"),
        ("Reward Hacking", "RL & Sim", "When an RL policy exploits simulator/reward loopholes (e.g. vibrating up a box wall) instead of learning real athletic motion.", "Honest CP2 Envs"),
        ("Teleop / Leader-Follower", "Imitation", "Human demonstrating manipulation tasks via VR, exoskeleton, or mirrored ALOHA leader arm to record VLA datasets.", "L3 · demo_recorder.py"),
        ("LeRobot", "Imitation", "HuggingFace's open robotics data standard (Parquet + MP4 v2.1) & training stack for imitation learning and VLAs.", "L3 · demo_recorder.py"),
        ("MJX / Isaac Lab", "RL & Sim", "GPU-accelerated physics engines (JAX-MuJoCo / NVIDIA PhysX) simulating 4,096+ parallel humanoids for minute-scale RL.", "tools/gpu_train_cp2.py"),
        ("NVIDIA Omniverse / OpenUSD", "RL & Sim", "NVIDIA's real-time OpenUSD + RTX 3D simulation platform powering Isaac Sim (photoreal synthetic vision) & Isaac Lab (GPU RL).", "factory/export/isaac_usd.py"),
        ("WBC (Whole-Body Control)", "Control", "Coordinating legs, torso, arms, and contact forces simultaneously so reaching or kicking never tips the humanoid over.", "L1 · skill_blender.py"),
        ("MPC", "Control", "Model Predictive Control — solving a receding-horizon optimal control problem online at 20–100 Hz using an analytical dynamics model.", "M03 · Classical Ctrl"),
        ("ZMP / Capture Point", "Control", "Zero-Moment Point / Instantaneous Capture Point — classic bipedal balance metrics showing where to step to arrest a fall.", "M03 · Mass/COM Audit"),
        ("Invariant EKF (IEKF)", "Control", "Kalman filter formulated directly on Lie groups (SE₂(3)) so state-estimation error dynamics stay heading-invariant.", "L1 · state_estimator.py"),
        ("Behavior Tree (BT)", "Control", "Deterministic priority tree (Selector / Sequence / Guard nodes) arbitrating safety overrides & goals without FSM spaghetti.", "L2 · behavior_tree.py"),
        ("QDD (Quasi-Direct-Drive)", "Hardware", "High-torque BLDC motor + low gear ratio (~6:1–10:1): transparent, impact-safe, backdrivable torque control via motor current.", "22× RobStride RS"),
        ("FOC (Field-Oriented Control)", "Hardware", "20 kHz motor-drive vector transform (Clarke/Park) aligning stator current 90° to rotor flux for smooth, silent torque.", "Inside RobStride Drives"),
        ("MIT Mode (Impedance PD)", "Hardware", "Single CAN frame sending (q*, q̇*, Kp, Kd, τ_ff) directly to each motor so compliant PD runs at 20 kHz on the drive.", "L0 · wire_codecs.py"),
        ("CAN-FD", "Hardware", "Controller Area Network Flexible Data-Rate (1 Mbps arb / 5 Mbps data) — deterministic industrial fieldbus linking Jetson to motors.", "4× Isolated Buses"),
        ("Closed-Chain Linkage", "Hardware", "Parallel mechanical loop (Hitmonlee's twin rear ankle pushrods) moving heavy motor mass up the leg for agile feet.", "Ankle 7075-T6 Rods"),
    ]
    gloss_rows = "".join(
        f'<tr data-gcat="{_esc(gcat)}">'
        f'<td class="mono" style="color:var(--bronze-hi);font-weight:600;">{_esc(term)}</td>'
        f'<td><code>{_esc(gcat)}</code></td>'
        f'<td class="muted">{_esc(defn)}</td>'
        f'<td class="mono dim">{_esc(where)}</td></tr>'
        for term, gcat, defn, where in glossary
    )

    # Render Horizontal Top Lesson Bar (Overview | M01-M03 | T01-T03 | M04-M07 | Glossary)
    top_nav_items = [
        '<button type="button" class="subtab-btn r101-subtab active" data-r101-sub="overview">Overview</button>',
        '<span class="subtab-sep"></span>',
    ]
    for m in modules_a:
        sid = m["id"].lower()
        top_nav_items.append(
            f'<button type="button" class="subtab-btn r101-subtab track-a" data-r101-sub="{sid}">'
            f'<span class="tab-dot"></span>{m["id"]}</button>'
        )
    top_nav_items.append('<span class="subtab-sep"></span>')
    for m in modules_b:
        sid = m["id"].lower()
        top_nav_items.append(
            f'<button type="button" class="subtab-btn r101-subtab track-b" data-r101-sub="{sid}">'
            f'<span class="tab-dot"></span>{m["id"]}</button>'
        )
    top_nav_items.append('<span class="subtab-sep"></span>')
    for m in modules_c:
        sid = m["id"].lower()
        top_nav_items.append(
            f'<button type="button" class="subtab-btn r101-subtab track-c" data-r101-sub="{sid}">'
            f'<span class="tab-dot"></span>{m["id"]}</button>'
        )
    top_nav_items.append('<span class="subtab-sep"></span>')
    top_nav_items.append('<button type="button" class="subtab-btn r101-subtab" data-r101-sub="glossary">Glossary (29)</button>')

    # Render Syllabus Index Rows for Overview Subpage
    def _syllabus_rows(mods: list[dict[str, Any]]) -> str:
        rows = []
        for m in mods:
            sid = m["id"].lower()
            cat_cls = f"mod-cat {m['cat_cls']}".strip()
            rows.append(
                f'<button type="button" class="syllabus-row" data-r101-open="{sid}">'
                f'<span class="mono" style="color:var(--bronze-hi);font-weight:700;">{m["id"]}</span>'
                f'<span class="syl-cat"><span class="{cat_cls}">{_esc(m["cat"])}</span></span>'
                f'<span><strong style="display:block;font-size:14px;">{_esc(m["title"])}</strong>'
                f'<span class="muted" style="font-size:12.5px;">{_esc(m["why"])}</span></span>'
                f'<span class="mono dim" style="font-size:11px;white-space:nowrap;">Open →</span>'
                "</button>"
            )
        return '<div class="syllabus-list">' + "".join(rows) + "</div>"

    # Render Individual Focused Lesson Subpages (ONE serene view per module!)
    lesson_order = [m["id"].lower() for m in all_mods]
    lesson_pages: list[str] = []
    for idx, m in enumerate(all_mods):
        sid = m["id"].lower()
        cat_cls = f"mod-cat {m['cat_cls']}".strip()
        brief_items = "".join(f"<li>{b}</li>" for b in m["brief"])
        ext_html = "".join(_ext_card(tag, ttl, summ, url) for tag, ttl, summ, url in m["ext"])
        code_html = " ".join(_code_chip(c) for c in m["code"])
        anim_html = _anim_block(*m["anim"]) if m.get("anim") else ""
        exam_html = _exam_cards(m["exams"])

        # Core Formula (Track A & C) OR Pipeline Stage Strip + Tool Matrix (Track B)
        if "pipeline" in m:
            stages = '<span class="pipe-arrow">→</span>'.join(m["pipeline"])
            t_rows = "".join(
                f'<tr><td><strong>{_esc(tool)}</strong></td><td class="muted">{_esc(when_use)}</td><td class="muted">{_esc(when_not)}</td></tr>'
                for tool, when_use, when_not in m["tool_matrix"]
            )
            core_model_html = (
                '<h2><span><span class="h2-idx">PIPELINE</span>Interactive Stage Chain &amp; Tool Boundaries</span></h2>'
                f'<div class="pipe-box">{stages}</div>'
                '<div class="eq-legend"><span>HOVER OR FOCUS ANY STAGE FOR ITS ROLE &amp; HITMONLEE ARTIFACT</span><span>TOOLCHAIN BOUNDARY MAP</span></div>'
                '<div class="table-wrap" style="max-height:none;margin:14px 0 24px;">'
                '<table><thead><tr><th>Tool</th><th>When to Use It</th><th>When NOT to Use It</th></tr></thead>'
                f'<tbody>{t_rows}</tbody></table></div>'
            )
        else:
            core_model_html = (
                '<h2><span><span class="h2-idx">EQUATION</span>Governing Law (Hover Any Symbol)</span></h2>'
                f'<div class="eq-box"><span class="eq-math">{m["eq"]}</span><span class="eq-num">{_esc(m["eq_num"])}</span></div>'
                '<div class="eq-legend">'
                '<span>HOVER OR TAB-FOCUS ANY UNDERLINED SYMBOL FOR SI UNITS &amp; REAL HITMONLEE NUMBERS</span>'
                '<span><span style="color:#E3B88C;">■</span> Control/Actuation · <span style="color:#2FD180;">■</span> State · <span style="color:#6EA8FE;">■</span> Env/Sensors · <span style="color:#C4A5FF;">■</span> Params</span>'
                '</div>'
            )

        prev_target = "overview" if idx == 0 else lesson_order[idx - 1]
        prev_label = "← Course Overview" if idx == 0 else f"← {all_mods[idx - 1]['id']} · {all_mods[idx - 1]['short']}"
        next_target = "glossary" if idx == len(all_mods) - 1 else lesson_order[idx + 1]
        next_label = "Glossary (28 Terms) →" if idx == len(all_mods) - 1 else f"{all_mods[idx + 1]['id']} · {all_mods[idx + 1]['short']} →"

        lesson_pages.append(f"""
        <div class="r101-subpage" id="r101-page-{sid}">
          <div class="lesson-header">
            <div class="lesson-crumb">
              <button type="button" data-r101-open="overview">Robotics 101</button>
              <span>/</span>
              <span>{_esc(m['track'])}</span>
              <span>/</span>
              <strong style="color:var(--ink);">{m['id']}</strong>
              <span class="dim">· {_esc(m['time'])}</span>
            </div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              <div class="depth-switch" role="group" aria-label="Lesson depth">
                <button type="button" class="depth-btn active" data-r101-depth="brief">Brief</button>
                <button type="button" class="depth-btn" data-r101-depth="full">Full Depth</button>
              </div>
              <label class="mastery-pill">
                <input type="checkbox" class="r101-check" data-key="pokebot_r101_{m['id']}" data-mod-sub="{sid}"/>
                <span>Mark Mastered</span>
              </label>
            </div>
          </div>

          <div style="margin-bottom:8px;"><span class="{cat_cls}">{_esc(m['cat'])}</span></div>
          <h1>{m['id']} — {_esc(m['title'])}</h1>
          <p class="lead"><strong style="color:var(--ink);">Hitmonlee Connection:</strong> {_esc(m['why'])}</p>

          <h2><span><span class="h2-idx">BRIEF</span>Core Mental Model &amp; AI Oversight Checks</span></h2>
          <ul class="brief-list">{brief_items}</ul>

          {core_model_html}
          {anim_html}

          <div class="brief-cta">
            <div>
              <div class="kicker kicker-bronze">CURRENTLY IN BUILDER BRIEF MODE</div>
              <div class="muted" style="font-size:13px;margin-top:3px;">Switch to <strong>Full Depth</strong> to unlock the Physics/Quant Bridge, Worked Hitmonlee Numbers, Summarized Sources, Runnable Lab &amp; 3-Style Exam.</div>
            </div>
            <button type="button" class="btn btn-primary" data-r101-depth="full">Unlock Full Depth →</button>
          </div>

          <div class="r101-full-block">
            <h2><span><span class="h2-idx">BRIDGE</span>Physics / Quant → Robotics Derivation &amp; Worked Numbers</span></h2>
            <p class="prose">{m['bridge']}</p>
            <div class="callout">{m['worked']}</div>

            <h2><span><span class="h2-idx">LAB</span>Read Hitmonlee's Code &amp; Run the Hands-On Lab</span></h2>
            <div class="tag-row" style="margin:6px 0 14px;">{code_html}</div>
            <p class="prose" style="margin-bottom:8px;">{_esc(m['lab_desc'])}</p>
            <pre><code>{_esc(m['lab_cmd'])}</code></pre>

            <h2><span><span class="h2-idx">READ</span>Curated External Anchors (Summarized Before Clicking Out)</span></h2>
            <div class="ext-grid">{ext_html}</div>

            <h2><span><span class="h2-idx">EXAM</span>3-Style Mastery Check (Quant · Bug-Spotting · Conference Defense)</span></h2>
            {exam_html}
          </div>

          <div class="lesson-pager">
            <button type="button" class="btn" data-r101-open="{prev_target}">{_esc(prev_label)}</button>
            <button type="button" class="btn btn-sm" data-r101-open="overview">All Modules</button>
            <button type="button" class="btn btn-primary" data-r101-open="{next_target}">{_esc(next_label)}</button>
          </div>
        </div>""")

    total_mods = len(all_mods)
    syllabus_md = root / "docs" / "learning" / "robotics-101.md"
    labs_md = root / "labs" / "README.md"
    syllabus_btn = (
        f'<a class="btn btn-sm" href="{_esc(_rel_href(out_p, syllabus_md))}" target="_blank" rel="noopener">Study Notes (MD)</a>'
        if syllabus_md.exists() else ""
    )
    labs_btn = (
        f'<a class="btn btn-sm" href="{_esc(_rel_href(out_p, labs_md))}" target="_blank" rel="noopener">6 Runnable Labs</a>'
        if labs_md.exists() else ""
    )

    return f"""
      <!-- ==================== 13 ROBOTICS 101 ==================== -->
      <section class="chapter" id="chapter-robotics-101">
        <!-- Sticky Horizontal Top Lesson Bar (Zero Sidebar Bloat!) -->
        <nav class="subtab-bar" aria-label="Robotics 101 lesson navigation">
          {''.join(top_nav_items)}
        </nav>

        <!-- SUBPAGE 00: COURSE OVERVIEW & SYLLABUS -->
        <div class="r101-subpage active" id="r101-page-overview">
          <div class="kicker kicker-bronze">13 // APPLIED CURRICULUM · ZERO ROBOTICS → FRONTIER HUMANOID FLUENCY</div>
          <h1>Robotics 101 — Learn Through What You're Building</h1>
          <p class="lead">
            A dual-depth, math-first curriculum tailored for a <strong>Physics Master's / Commodities Quant</strong> working full-time alongside AI tools.
            Every lesson sits in its own focused reading view above — connecting equations, toolchain boundaries, animations, and runnable Python labs directly back to <strong>Hitmonlee V2 (#106)</strong>.
          </p>

          <div class="hairline-grid cols-4">
            <div class="hairline-cell"><div class="stat-k">Target Student</div><div class="stat-v" style="font-size:16px;">Physics / Quant</div><div class="stat-s">0 robotics · skips undergrad filler</div></div>
            <div class="hairline-cell"><div class="stat-k">Builder Brief</div><div class="stat-v" style="font-size:16px;">~4.5 Hours</div><div class="stat-s">Core intuition &amp; AI oversight</div></div>
            <div class="hairline-cell"><div class="stat-k">Full Depth + Labs</div><div class="stat-v" style="font-size:16px;">~22 Hours</div><div class="stat-s">10 lessons · 6 Python labs · 30 exams</div></div>
            <div class="hairline-cell"><div class="stat-k">Interactive Math</div><div class="stat-v" style="font-size:16px;">Hover Symbols</div><div class="stat-s">Live SI units &amp; Hitmonlee numbers</div></div>
          </div>

          <div class="r101-controls">
            <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">
              <span class="kicker kicker-bronze">DEFAULT LESSON DEPTH</span>
              <div class="depth-switch" role="group" aria-label="Course depth mode">
                <button type="button" class="depth-btn active" data-r101-depth="brief">Builder Brief (~4.5h)</button>
                <button type="button" class="depth-btn" data-r101-depth="full">Full Depth + Labs (~22h)</button>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:10px;flex:1;min-width:240px;">
              <span class="mono" style="font-size:11px;color:var(--bronze);white-space:nowrap;" id="r101ProgressLabel">0 / {total_mods} MODULES MASTERED</span>
              <div class="bar-track" style="flex:1;height:5px;"><div class="bar-fill" id="r101ProgressBar" style="width:0%"></div></div>
              {labs_btn}
              {syllabus_btn}
            </div>
          </div>

          <h2><span><span class="h2-idx">PRIMER</span>30-Second Layer &amp; Acronym Map (Read Before M01)</span></h2>
          <div class="editorial-grid">
            <div class="editorial-item">
              <div class="kicker kicker-bronze">HITMONLEE'S 5 SOFTWARE LAYERS</div>
              <p style="margin-top:6px;"><strong>L0</strong> (500 Hz motor CAN-FD bus + E-Stop) · <strong>L1</strong> (balance, state estimation, ONNX RL &amp; 7 actions) · <strong>L2</strong> (360° sensors, A* nav &amp; safety Behavior Tree) · <strong>L3</strong> (20 Hz VLA manipulation &amp; wrist cam) · <strong>L4</strong> (1 Hz Qwen 2.5 chat &amp; SQLite memory).</p>
            </div>
            <div class="editorial-item">
              <div class="kicker kicker-bronze">6 ACRONYMS YOU WILL SEE EVERYWHERE</div>
              <p style="margin-top:6px;"><strong>QDD</strong> (Quasi-Direct-Drive backdrivable motor) · <strong>CAN-FD</strong> (5 Mbps motor fieldbus) · <strong>BMS / OVP</strong> (Battery Management / 57 V Over-Voltage brake) · <strong>IMU / FSR</strong> (Inertial gyro+accel / Foot-Sole Force sensor) · <strong>FK</strong> (Forward Kinematics) · <strong>VLA / JEPA</strong> (Vision-Language-Action / Latent World Model).</p>
            </div>
          </div>

          <h2><span><span class="h2-idx">JUMP</span>Where Should I Go Right Now?</span></h2>
          <div class="jump-router">
            <button type="button" class="jump-card" data-r101-open="m01"><span class="kicker kicker-bronze">M01 · 25 MIN</span><strong>Why QDD motors + twin ankle pushrods?</strong></button>
            <button type="button" class="jump-card" data-r101-open="t01"><span class="kicker" style="color:var(--sig-info);">T01 · 20 MIN</span><strong>Where Nano Banana / Hunyuan3D works vs. build123d CAD</strong></button>
            <button type="button" class="jump-card" data-r101-open="t02"><span class="kicker" style="color:var(--sig-info);">T02 · 20 MIN</span><strong>MuJoCo vs. Isaac Sim · URDF vs. MJCF · ONNX folding</strong></button>
            <button type="button" class="jump-card" data-r101-open="m04"><span class="kicker" style="color:var(--sig-ok);">M04 · 25 MIN</span><strong>Why sim-trained RL fails on real metal (Sim2Real)</strong></button>
            <button type="button" class="jump-card" data-r101-open="m06"><span class="kicker" style="color:var(--sig-ok);">M06 · 25 MIN</span><strong>What are VLAs, π₀, Helix, Action Chunking &amp; Flow Matching?</strong></button>
            <button type="button" class="jump-card" data-r101-open="glossary"><span class="kicker kicker-bronze">GLOSSARY · 29 TERMS</span><strong>What did that speaker mean by JEPA / Omniverse / WBC?</strong></button>
          </div>

          <h2><span><span class="h2-idx">GRAPH</span>Cognitive Dependency Map (Click Any Box to Open Lesson)</span></h2>
          {_dependency_dag_svg()}

          <h2><span><span class="h2-idx">TRACK A</span>Physical &amp; Classical Foundations (M01 → M03)</span></h2>
          {_syllabus_rows(modules_a)}

          <h2><span><span class="h2-idx">TRACK B</span>Modern Robotics Toolchain (T01 → T03)</span></h2>
          {_syllabus_rows(modules_b)}

          <h2><span><span class="h2-idx">TRACK C</span>Frontier Physical Intelligence (M04 → M07)</span></h2>
          {_syllabus_rows(modules_c)}

          <div class="lesson-pager">
            <span></span>
            <button type="button" class="btn btn-primary" data-r101-open="m01">Start Lesson M01 · Dynamics &amp; Actuators →</button>
          </div>
        </div>

        <!-- DEDICATED SINGLE-LESSON SUBPAGES (M01..M07, T01..T03) -->
        {''.join(lesson_pages)}

        <!-- SUBPAGE 12: SEARCHABLE JARGON DECODER -->
        <div class="r101-subpage" id="r101-page-glossary">
          <div class="lesson-header">
            <div class="lesson-crumb">
              <button type="button" data-r101-open="overview">Robotics 101</button>
              <span>/</span>
              <strong style="color:var(--ink);">Jargon Decoder (28 Terms)</strong>
            </div>
          </div>
          <h1>Robotics Event, Twitter/X &amp; r/robotics Jargon Decoder</h1>
          <p class="lead">Plain-English, hype-free definitions of every frontier term you'll hear at CoRL, ICRA, Figure/1X launches, or on r/robotics — mapped directly to where it lives on Hitmonlee.</p>

          <div class="filter-bar">
            <input type="search" id="glossSearch" placeholder="Search term (e.g. JEPA, QDD, WBC, Flow Matching)..." style="min-width:300px;"/>
            <select id="glossCat">
              <option value="">All Categories ({len(glossary)})</option>
              <option value="Frontier AI">Frontier AI</option>
              <option value="World Models">World Models</option>
              <option value="Imitation">Imitation</option>
              <option value="RL &amp; Sim">RL &amp; Sim</option>
              <option value="Control">Control</option>
              <option value="Hardware">Hardware</option>
            </select>
            <span class="dim mono" id="glossCount" style="font-size:11px;">Showing {len(glossary)} / {len(glossary)} terms</span>
          </div>
          <div class="table-wrap" style="max-height:none;">
            <table id="glossTable">
              <thead><tr><th>Term</th><th>Category</th><th>What It Actually Means (No Hype)</th><th>Where on Hitmonlee</th></tr></thead>
              <tbody>{gloss_rows}</tbody>
            </table>
          </div>
          <div id="glossEmpty" class="callout" style="display:none;">No glossary terms matched your filter. Try clearing the search box or switching to <strong>All Categories</strong>.</div>

          <div class="lesson-pager">
            <button type="button" class="btn" data-r101-open="m07">← M07 · World Models</button>
            <button type="button" class="btn btn-primary" data-r101-open="overview">Back to Course Overview</button>
          </div>
        </div>
      </section>"""
