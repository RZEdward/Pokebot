"""POKEBOT ROBOTICS 101 — Modern Web Textbook Renderer (`docs/pokebot.html#robotics-101`).

Design & Pedagogy (MIT 6.8210 Underactuated Robotics × ETH Robot Dynamics × Distill.pub):
  - Horizontal top lesson bar (`Overview` · `M01–M03` · `T01–T03` · `M04–M07` · `Glossary (29)`)
    rendering ONE calm, focused lecture subpage at a time.
  - Real textbook anatomy per lecture:
      1. Chapter Header, Prerequisites, Reading Time & Mastery Check
      2. Chapter Introduction (motivation in plain English before any math) + Learning Objectives
      3. Numbered Concept Sections (§X.1, §X.2, ...) — ONE idea per section
      4. Named Equations with CSS-rendered vectors/matrices/fractions + ALWAYS-VISIBLE
         Notation & Dimensions table directly beneath (plus hover lookup for Hitmonlee #106 values)
      5. Stepped Worked Numerical Example (Given -> Step 1 -> Step 2 -> ... -> Takeaway)
      6. Hitmonlee Code, Runnable Python Lab, Summarized University Lectures & 3-Style Exercises
  - True dual-depth toggle: `Executive Brief (~4.5h)` vs `Full Lecture (~22h)`.
"""

from __future__ import annotations

import html as html_lib
import os
from pathlib import Path
from typing import Any

from pokebot.interfaces.robotics_101_content import get_robotics_101_curriculum


def _esc(val: Any) -> str:
    return html_lib.escape(str(val), quote=True)


def _rel_href(from_html: Path, target: Path) -> str:
    return os.path.relpath(target.resolve(), start=from_html.resolve().parent).replace("\\", "/")


def _dependency_dag_svg() -> str:
    """Clickable Obsidian Cognitive Dependency Graph — every box opens its dedicated lecture."""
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

        <text x="18" y="22" fill="#E3B88C" font-family="Consolas,monospace" font-size="10" font-weight="700" letter-spacing="1">TRACK A // PHYSICAL &amp; CLASSICAL FOUNDATIONS (CLICK ANY LECTURE)</text>
        <text x="18" y="116" fill="#6EA8FE" font-family="Consolas,monospace" font-size="10" font-weight="700" letter-spacing="1">TRACK B // MODERN ROBOTICS TOOLCHAIN (NO THEORY DEAD-ENDS)</text>
        <text x="18" y="210" fill="#2FD180" font-family="Consolas,monospace" font-size="10" font-weight="700" letter-spacing="1">TRACK C // FRONTIER PHYSICAL INTELLIGENCE</text>

        {_node(18, 32, 286, 54, "#C89362", "#E3B88C", "m01", "M01 · DYNAMICS &amp; ACTUATORS", "Floating-Base · Pushrods · QDD · MIT")}
        <line x1="304" y1="59" x2="334" y2="59" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(338, 32, 286, 54, "#C89362", "#E3B88C", "m02", "M02 · MECHATRONICS &amp; RTOS", "48V Regen · I²t Thermal · CAN Delay · RT")}
        <line x1="624" y1="59" x2="654" y2="59" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(658, 32, 284, 54, "#C89362", "#E3B88C", "m03", "M03 · CONTROL &amp; ESTIMATION", "SO(3) Mahony · Leg Odometry · Wet Slip")}

        {_node(18, 126, 286, 54, "#6EA8FE", "#6EA8FE", "t01", "T01 · CONCEPT, SCULPT &amp; CAD", "Nano Banana · Hunyuan3D · build123d · Cycles")}
        <line x1="304" y1="153" x2="334" y2="153" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(338, 126, 286, 54, "#6EA8FE", "#6EA8FE", "t02", "T02 · SIMULATORS &amp; COMPUTE", "MJCF/USD · MuJoCo · Omniverse · ONNX")}
        <line x1="624" y1="153" x2="654" y2="153" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(658, 126, 284, 54, "#6EA8FE", "#6EA8FE", "t03", "T03 · EDGE STACK &amp; DATA", "Jetson/STM32 · Zenoh · Flight Log · LeRobot")}

        {_node(18, 220, 214, 52, "#2FD180", "#2FD180", "m04", "M04 · REINFORCEMENT LEARNING", "Policy Grad · PPO · GAE · Sim2Real")}
        <line x1="232" y1="246" x2="254" y2="246" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(258, 220, 214, 52, "#2FD180", "#2FD180", "m05", "M05 · PERCEPTION &amp; AUTONOMY", "Pinhole · 60 GHz Glass · A* · BT")}
        <line x1="472" y1="246" x2="494" y2="246" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(498, 220, 214, 52, "#2FD180", "#2FD180", "m06", "M06 · VLA &amp; IMITATION", "S1/S2 · ACT · Flow Matching · π₀")}
        <line x1="712" y1="246" x2="734" y2="246" stroke="#7D7D8E" stroke-width="1.3" marker-end="url(#r101arr)"/>
        {_node(738, 220, 204, 52, "#2FD180", "#2FD180", "m07", "M07 · WORLD MODELS &amp; GPI", "LLM/VLM · Memory · JEPA · Dreamer")}
      </svg>
    </div>"""


ROBOTICS_101_CSS = """
    /* Robotics 101 Modern Web Textbook (MIT Underactuated × ETH Robot Dynamics × Obsidian Spec) */
    .r101-subpage { display: none; animation: chIn 0.12s ease; }
    .r101-subpage.active { display: block; }
    .r101-subtab { padding: 7px 10.5px; font-size: 12px; }

    .dag-node { cursor: pointer; }
    .dag-node:hover rect, .dag-node:focus rect { fill: #181822; stroke-width: 1.8; }
    .dag-node:focus { outline: none; }

    .r101-controls {
      display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
      padding: 12px 16px; background: var(--rail-bg); border: 1px solid var(--rule);
      border-radius: var(--radius); margin: 16px 0 24px;
    }
    .depth-switch { display: inline-flex; border: 1px solid #3A3A4C; background: #12121A; border-radius: 4px; overflow: hidden; }
    .depth-btn {
      background: transparent; border: none; border-right: 1px solid #2A2A38;
      padding: 7.5px 14px; font-family: var(--mono); font-size: 11px; font-weight: 600;
      letter-spacing: 0.06em; text-transform: uppercase; color: #B4B4C6; cursor: pointer;
    }
    .depth-btn:last-child { border-right: none; }
    .depth-btn:hover { background: #1C1C28; color: #FFFFFF; }
    .depth-btn.active { background: rgba(200, 147, 98, 0.28); color: #FFFFFF; }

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

    /* Single-Lecture Textbook Anatomy */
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
      content: "✓"; position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
      color: #070708; font-weight: 900; font-size: 11px;
    }
    .mastery-pill.is-done { border-color: rgba(47, 209, 128, 0.45); color: var(--sig-ok); }

    .mod-cat {
      font-family: var(--mono); font-size: 10px; font-weight: 700; letter-spacing: 0.1em;
      text-transform: uppercase; padding: 3px 8px; border-radius: 2px;
      background: var(--bronze-dim); color: var(--bronze-hi);
      border: 1px solid rgba(200, 147, 98, 0.30); display: inline-block;
    }
    .mod-cat.cat-tool { background: rgba(110, 168, 254, 0.12); color: #6EA8FE; border-color: rgba(110, 168, 254, 0.32); }
    .mod-cat.cat-ai { background: rgba(47, 209, 128, 0.10); color: #2FD180; border-color: rgba(47, 209, 128, 0.28); }

    .lesson-meta-bar {
      display: flex; flex-wrap: wrap; gap: 18px; margin: 14px 0 24px;
      padding: 10px 14px; background: var(--rail-bg); border: 1px solid var(--rule); border-radius: var(--radius);
      font-size: 12.5px; color: var(--ink-2);
    }
    .lesson-meta-bar strong { font-family: var(--mono); font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--ink-3); margin-right: 6px; }

    /* Textbook Intro & Learning Objectives Box */
    .tx-intro p {
      font-size: 15.2px; line-height: 1.74; color: #CFCFD9; max-width: 68ch; margin: 0 0 14px;
    }
    .tx-objectives {
      background: var(--surface); border: 1px solid var(--rule); border-left: 3px solid var(--bronze);
      border-radius: var(--radius); padding: 16px 20px; margin: 20px 0 30px; max-width: 72ch;
    }
    .tx-objectives-title {
      font-family: var(--mono); font-size: 10.5px; font-weight: 700; letter-spacing: 0.1em;
      text-transform: uppercase; color: var(--bronze-hi); margin-bottom: 10px;
    }
    .tx-objectives ul { margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 7px; }
    .tx-objectives li { font-size: 13.8px; line-height: 1.6; color: var(--ink-2); }

    /* Textbook Numbered Sections */
    .tx-section { margin: 34px 0 30px; }
    .tx-section h2 {
      margin: 0 0 14px; padding-top: 22px; border-top: 1px solid var(--rule);
      font-size: 19.5px; font-weight: 600; color: var(--ink); letter-spacing: -0.015em;
    }
    .tx-sec-num {
      font-family: var(--mono); font-size: 12px; font-weight: 700; color: var(--bronze-hi);
      margin-right: 8px;
    }
    .tx-section p {
      font-size: 14.8px; line-height: 1.72; color: #C2C2CE; max-width: 68ch; margin: 0 0 14px;
    }
    .tx-intro code, .tx-objectives code, .tx-section p code, .ex-given code, .ex-takeaway code {
      background: rgba(200, 147, 98, 0.08); border: none; padding: 0.5px 4px;
      color: var(--bronze-hi); font-size: 0.91em;
    }

    /* Proper Textbook Equation Card + Always-Visible Notation Table */
    .tx-eq-card {
      margin: 20px 0 24px; background: #0B0B10; border: 1px solid var(--rule-strong);
      border-radius: var(--radius); overflow: hidden; max-width: 820px;
    }
    .tx-eq-head {
      display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap;
      padding: 9px 16px; background: var(--surface); border-bottom: 1px solid var(--rule);
    }
    .tx-eq-title { font-size: 12.8px; font-weight: 600; color: var(--ink); }
    .tx-eq-num { font-family: var(--mono); font-size: 11px; font-weight: 700; color: var(--bronze-hi); letter-spacing: 0.06em; }
    .tx-eq-body {
      padding: 22px 20px; overflow-x: auto; text-align: center;
      font-family: "Cambria Math", "STIX Two Math", Georgia, "Times New Roman", serif;
      font-size: 18.5px; line-height: 1.7; color: #F5F5F8; letter-spacing: 0.01em;
    }
    .tx-notation {
      border-top: 1px solid var(--rule); background: #0E0E14; padding: 12px 16px 14px;
    }
    .tx-notation-head {
      display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
      font-family: var(--mono); font-size: 10px; font-weight: 700; letter-spacing: 0.09em;
      text-transform: uppercase; color: var(--ink-3); margin-bottom: 9px;
    }
    .tx-notation-grid {
      display: grid; grid-template-columns: 112px 128px 1fr; gap: 7px 14px; align-items: baseline;
      font-size: 12.8px; line-height: 1.5;
    }
    @media (max-width: 680px) { .tx-notation-grid { grid-template-columns: 92px 1fr; } .tx-not-dim { grid-column: 2; font-size: 11px; } }
    .tx-not-sym { font-family: "Cambria Math", Georgia, serif; font-size: 14.5px; font-weight: 600; }
    .tx-not-dim { font-family: var(--mono); font-size: 12px; color: #A8A8BC; }
    .tx-not-desc { color: var(--ink-2); }

    /* CSS Math Primitives (Clean Vectors, 2x2 Matrices & Stacked Fractions) */
    .m-mat {
      display: inline-flex; align-items: center; vertical-align: middle; margin: 0 3px;
      padding: 2px 7px; border-left: 1.5px solid #B5B5C5; border-right: 1.5px solid #B5B5C5;
      border-radius: 3px;
    }
    .m-mat-grid { display: grid; gap: 2px 14px; text-align: center; font-size: 15.5px; line-height: 1.35; }
    .m-cols-1 { grid-template-columns: 1fr; }
    .m-cols-2 { grid-template-columns: repeat(2, auto); }
    .m-frac {
      display: inline-flex; flex-direction: column; align-items: center; vertical-align: middle;
      margin: 0 4px; font-size: 0.88em; line-height: 1.2;
    }
    .m-num { padding: 0 4px 2px; border-bottom: 1.2px solid #D4D4E0; }
    .m-den { padding: 2px 4px 0; }

    /* Color-Coded Interactive Equation Symbols */
    .sym {
      cursor: help; padding: 1px 4px; border-radius: 2px; border-bottom: 1.5px dashed currentColor;
      transition: background 0.12s; white-space: nowrap;
    }
    .sym:hover, .sym:focus { background: rgba(255, 255, 255, 0.10); outline: none; }
    .sym-act   { color: #E3B88C; }
    .sym-state { color: #2FD180; }
    .sym-env   { color: #6EA8FE; }
    .sym-param { color: #C4A5FF; }

    .pipe-box {
      display: flex; align-items: center; flex-wrap: wrap; gap: 10px;
      padding: 16px 18px; background: #0B0B10; border: 1px solid var(--rule-strong);
      border-radius: var(--radius); margin: 14px 0 8px;
      font-family: var(--mono); font-size: 13px;
    }
    .pipe-arrow { color: var(--ink-3); font-weight: 700; }

    /* Clamped Floating Symbol Tooltip (Quick Hitmonlee #106 Lookup Bonus) */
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

    /* Textbook Stepped Worked Example Card (Zero Inline Prose Walls!) */
    .ex-card {
      margin: 26px 0 30px; background: var(--surface); border: 1px solid var(--rule-strong);
      border-top: 2px solid var(--bronze); border-radius: var(--radius); overflow: hidden; max-width: 820px;
    }
    .ex-head {
      padding: 13px 18px; background: #13131A; border-bottom: 1px solid var(--rule);
    }
    .ex-head h3 { margin: 4px 0 0; font-size: 16px; color: var(--ink); }
    .ex-body { padding: 16px 20px 18px; }
    .ex-problem { font-size: 14px; line-height: 1.65; color: #DCDCE6; margin: 0 0 14px; max-width: 72ch; }
    .ex-given {
      background: #0C0C11; border: 1px solid var(--rule); border-radius: var(--radius);
      padding: 11px 15px; margin-bottom: 16px;
    }
    .ex-given-lbl { font-family: var(--mono); font-size: 10px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: var(--ink-3); margin-bottom: 6px; }
    .ex-given ul { margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 4px; font-size: 13px; color: var(--ink-2); }
    .ex-steps { display: flex; flex-direction: column; gap: 11px; margin-bottom: 16px; }
    .ex-step {
      padding: 10px 14px; background: #0C0C11; border-left: 2px solid var(--rule-strong); border-radius: 2px;
    }
    .ex-step-title { font-family: var(--mono); font-size: 11px; font-weight: 600; color: var(--bronze-hi); margin-bottom: 5px; }
    .ex-step-math { font-family: var(--mono); font-size: 12.6px; line-height: 1.68; color: #EAEAF2; }
    .ex-takeaway {
      padding: 12px 15px; background: rgba(47, 209, 128, 0.07); border: 1px solid rgba(47, 209, 128, 0.25);
      border-radius: var(--radius); font-size: 13.4px; line-height: 1.6; color: #D4EADF;
    }

    /* Dual-Depth Toggle (Brief vs Full Lecture) */
    .r101-full-block { display: none; }
    body.r101-full .r101-full-block { display: block; }
    .brief-cta {
      display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
      background: var(--rail-bg); border: 1px dashed var(--rule-strong); border-radius: var(--radius);
      padding: 15px 18px; margin-top: 26px;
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

    .exam-card {
      border: 1px solid var(--rule); background: var(--surface); border-radius: var(--radius);
      padding: 14px 16px; margin-bottom: 12px; max-width: 820px;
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
    .exam-ans-body { margin-top: 9px; font-size: 13.4px; color: var(--ink-2); line-height: 1.65; max-width: 72ch; }

    .lesson-pager {
      display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
      margin-top: 40px; padding-top: 18px; border-top: 1px solid var(--rule);
    }
"""


ROBOTICS_101_JS = """
      (function () {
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
          openR101Subpage(localStorage.getItem("pokebot_r101_sub") || "overview", false);
        } catch (e) { openR101Subpage("overview", false); }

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
        try { setR101Depth(localStorage.getItem("pokebot_r101_depth") || "full", false); } catch (e) { setR101Depth("full", false); }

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
          spNum.textContent = "Hitmonlee #106: " + (el.getAttribute("data-sym-num") || "");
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

        const r101Checks = Array.from(document.querySelectorAll(".r101-check"));
        const r101Lbl = document.getElementById("r101ProgressLabel");
        const r101Bar = document.getElementById("r101ProgressBar");
        function syncR101Progress() {
          const done = r101Checks.filter((c) => c.checked).length;
          const pct = r101Checks.length ? (done / r101Checks.length) * 100 : 0;
          if (r101Lbl) r101Lbl.textContent = done + " / " + r101Checks.length + " LECTURES MASTERED";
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


def _role_color(role: str) -> str:
    if "act" in role:
        return "#E3B88C"
    if "state" in role:
        return "#2FD180"
    if "env" in role:
        return "#6EA8FE"
    return "#C4A5FF"


def build_robotics_101_section(out_p: Path, root: Path, rid: str) -> str:
    """Build Chapter 13 (`Robotics 101`) as a real modern web textbook workspace."""
    cur = get_robotics_101_curriculum()
    modules_a = cur["modules_a"]
    modules_b = cur["modules_b"]
    modules_c = cur["modules_c"]
    glossary = cur["glossary"]
    all_mods = modules_a + modules_b + modules_c

    def _code_chip(rel: str) -> str:
        return f'<code class="code-link">{_esc(rel)}</code>'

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

    def _render_equation_card(eq: dict[str, Any]) -> str:
        not_rows = "".join(
            f'<div class="tx-not-sym" style="color:{_role_color(role)};">{sym_html}</div>'
            f'<div class="tx-not-dim">{dim}</div>'
            f'<div class="tx-not-desc">{desc}</div>'
            for sym_html, role, dim, desc in eq.get("notation", [])
        )
        return (
            '<div class="tx-eq-card">'
            f'<div class="tx-eq-head"><span class="tx-eq-title">{_esc(eq["title"])}</span>'
            f'<span class="tx-eq-num">{_esc(eq["num"])}</span></div>'
            f'<div class="tx-eq-body">{eq["math"]}</div>'
            '<div class="tx-notation">'
            '<div class="tx-notation-head">'
            '<span>Notation &amp; Dimensions (Always Defined Inline)</span>'
            '<span><span style="color:#E3B88C;">■</span> Actuation · <span style="color:#2FD180;">■</span> State · <span style="color:#6EA8FE;">■</span> Env · <span style="color:#C4A5FF;">■</span> Params</span>'
            '</div>'
            f'<div class="tx-notation-grid">{not_rows}</div>'
            '</div></div>'
        )

    def _render_worked_example(ex: dict[str, Any]) -> str:
        given_lis = "".join(f"<li>{g}</li>" for g in ex.get("given", []))
        step_blocks = "".join(
            '<div class="ex-step">'
            f'<div class="ex-step-title">{st_title}</div>'
            f'<div class="ex-step-math">{st_math}</div>'
            '</div>'
            for st_title, st_math in ex.get("steps", [])
        )
        return (
            '<div class="ex-card">'
            '<div class="ex-head">'
            '<span class="kicker kicker-bronze">WORKED NUMERICAL EXAMPLE</span>'
            f'<h3>{_esc(ex["title"])}</h3>'
            '</div>'
            '<div class="ex-body">'
            f'<p class="ex-problem">{ex["problem"]}</p>'
            '<div class="ex-given"><div class="ex-given-lbl">Given</div>'
            f'<ul>{given_lis}</ul></div>'
            f'<div class="ex-steps">{step_blocks}</div>'
            f'<div class="ex-takeaway"><strong>Engineering Takeaway:</strong> {ex["takeaway"]}</div>'
            '</div></div>'
        )

    def _exam_cards(items: list[tuple[str, str, str]]) -> str:
        out = []
        for etype, q_html, a_html in items:
            out.append(
                '<div class="exam-card">'
                f'<span class="kicker kicker-bronze">{_esc(etype)} EXERCISE</span>'
                f'<div class="exam-q">{q_html}</div>'
                '<details class="exam-ans"><summary>Reveal Worked Solution</summary>'
                f'<div class="exam-ans-body">{a_html}</div></details>'
                "</div>"
            )
        return "".join(out)

    # Top Horizontal Lesson Bar
    top_nav_items = [
        '<button type="button" class="subtab-btn r101-subtab active" data-r101-sub="overview">Overview</button>',
        '<span class="subtab-sep"></span>',
    ]
    for grp, cls in ((modules_a, "track-a"), (modules_b, "track-b"), (modules_c, "track-c")):
        for m in grp:
            sid = m["id"].lower()
            top_nav_items.append(
                f'<button type="button" class="subtab-btn r101-subtab {cls}" data-r101-sub="{sid}">'
                f'<span class="tab-dot"></span>{m["id"]}</button>'
            )
        top_nav_items.append('<span class="subtab-sep"></span>')
    top_nav_items.append(f'<button type="button" class="subtab-btn r101-subtab" data-r101-sub="glossary">Glossary ({len(glossary)})</button>')

    # Syllabus Index for Overview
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
                f'<span class="mono dim" style="font-size:11px;white-space:nowrap;">Read Lecture →</span>'
                "</button>"
            )
        return '<div class="syllabus-list">' + "".join(rows) + "</div>"

    # Build Each Focused Textbook Lecture Page
    lesson_order = [m["id"].lower() for m in all_mods]
    lesson_pages: list[str] = []
    for idx, m in enumerate(all_mods):
        sid = m["id"].lower()
        cat_cls = f"mod-cat {m['cat_cls']}".strip()
        intro_html = "".join(f"<p>{p}</p>" for p in m["intro"])
        obj_html = "".join(f"<li>{o}</li>" for o in m["objectives"])

        # Pipeline + Tool Matrix for Track B Toolchain Lectures
        pipeline_html = ""
        if "pipeline" in m:
            stages = '<span class="pipe-arrow">→</span>'.join(m["pipeline"])
            t_rows = "".join(
                f'<tr><td><strong>{_esc(tool)}</strong></td><td class="muted">{_esc(when_use)}</td><td class="muted">{_esc(when_not)}</td></tr>'
                for tool, when_use, when_not in m["tool_matrix"]
            )
            pipeline_html = (
                '<div class="tx-section">'
                '<h2><span><span class="tx-sec-num">Pipeline</span> End-to-End Tool Chain &amp; Boundaries</span></h2>'
                f'<div class="pipe-box">{stages}</div>'
                '<div class="table-wrap" style="max-height:none;margin:14px 0 18px;">'
                '<table><thead><tr><th>Tool</th><th>When to Use It</th><th>When NOT to Use It</th></tr></thead>'
                f'<tbody>{t_rows}</tbody></table></div>'
                '</div>'
            )

        # Numbered Concept Sections (§X.1, §X.2, ...)
        sec_blocks = []
        for s in m.get("sections", []):
            depth_cls = " r101-full-block" if s.get("depth") == "full" else ""
            paras = "".join(f"<p>{p}</p>" for p in s.get("paras", []))
            eq_html = _render_equation_card(s["equation"]) if s.get("equation") else ""
            ins_html = f'<div class="callout">{s["insight"]}</div>' if s.get("insight") else ""
            anim_html = _anim_block(*s["anim"]) if s.get("anim") else ""
            sec_blocks.append(
                f'<div class="tx-section{depth_cls}">'
                f'<h2><span><span class="tx-sec-num">{_esc(s["sec"])}</span> {_esc(s["title"])}</span></h2>'
                f'{paras}{eq_html}{ins_html}{anim_html}'
                '</div>'
            )

        worked_html = _render_worked_example(m["worked_example"]) if m.get("worked_example") else ""
        ext_html = "".join(_ext_card(tag, ttl, summ, url) for tag, ttl, summ, url in m["ext"])
        code_html = " ".join(_code_chip(c) for c in m["code"])
        exam_html = _exam_cards(m["exams"])

        prev_target = "overview" if idx == 0 else lesson_order[idx - 1]
        prev_label = "← Course Overview" if idx == 0 else f"← {all_mods[idx - 1]['id']} · {all_mods[idx - 1]['short']}"
        next_target = "glossary" if idx == len(all_mods) - 1 else lesson_order[idx + 1]
        next_label = f"Glossary ({len(glossary)} Terms) →" if idx == len(all_mods) - 1 else f"{all_mods[idx + 1]['id']} · {all_mods[idx + 1]['short']} →"

        lesson_pages.append(f"""
        <div class="r101-subpage" id="r101-page-{sid}">
          <div class="lesson-header">
            <div class="lesson-crumb">
              <button type="button" data-r101-open="overview">Robotics 101</button>
              <span>/</span>
              <span>{_esc(m['track'])}</span>
              <span>/</span>
              <strong style="color:var(--ink);">{m['id']}</strong>
            </div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              <div class="depth-switch" role="group" aria-label="Lecture depth">
                <button type="button" class="depth-btn" data-r101-depth="brief">Executive Brief</button>
                <button type="button" class="depth-btn active" data-r101-depth="full">Full Lecture</button>
              </div>
              <label class="mastery-pill">
                <input type="checkbox" class="r101-check" data-key="pokebot_r101_{m['id']}" data-mod-sub="{sid}"/>
                <span>Mark Mastered</span>
              </label>
            </div>
          </div>

          <div style="margin-bottom:8px;"><span class="{cat_cls}">{_esc(m['cat'])}</span></div>
          <h1>{m['id']} — {_esc(m['title'])}</h1>

          <div class="lesson-meta-bar">
            <div><strong>Estimated Time</strong>{_esc(m['time'])}</div>
            <div><strong>Prerequisites</strong>{_esc(m['prereqs'])}</div>
          </div>

          <div class="tx-intro">
            {intro_html}
          </div>

          <div class="tx-objectives">
            <div class="tx-objectives-title">Learning Objectives — By the End of {m['id']} You Will Be Able To</div>
            <ul>{obj_html}</ul>
          </div>

          {pipeline_html}
          {''.join(sec_blocks)}

          <div class="brief-cta">
            <div>
              <div class="kicker kicker-bronze">EXECUTIVE BRIEF VIEW</div>
              <div class="muted" style="font-size:13px;margin-top:3px;">Switch to <strong>Full Lecture</strong> to reveal deeper derivations, the step-by-step Worked Example, Hitmonlee code &amp; runnable lab, university lecture links, and mastery exercises.</div>
            </div>
            <button type="button" class="btn btn-primary" data-r101-depth="full">Show Full Lecture →</button>
          </div>

          <div class="r101-full-block">
            {worked_html}

            <div class="tx-section">
              <h2><span><span class="tx-sec-num">Code &amp; Lab</span> Hitmonlee #106 Implementation &amp; Hands-On Lab</span></h2>
              <div class="tag-row" style="margin:6px 0 14px;">{code_html}</div>
              <p>{_esc(m['lab_desc'])}</p>
              <pre><code>{_esc(m['lab_cmd'])}</code></pre>
            </div>

            <div class="tx-section">
              <h2><span><span class="tx-sec-num">Reading</span> Primary University Notes &amp; Reference Papers</span></h2>
              <div class="ext-grid">{ext_html}</div>
            </div>

            <div class="tx-section">
              <h2><span><span class="tx-sec-num">Exercises</span> Check Your Understanding (Quant · Debugging · Design)</span></h2>
              {exam_html}
            </div>
          </div>

          <div class="lesson-pager">
            <button type="button" class="btn" data-r101-open="{prev_target}">{_esc(prev_label)}</button>
            <button type="button" class="btn btn-sm" data-r101-open="overview">All Lectures</button>
            <button type="button" class="btn btn-primary" data-r101-open="{next_target}">{_esc(next_label)}</button>
          </div>
        </div>""")

    gloss_rows = "".join(
        f'<tr data-gcat="{_esc(gcat)}">'
        f'<td class="mono" style="color:var(--bronze-hi);font-weight:600;">{_esc(term)}</td>'
        f'<td><code>{_esc(gcat)}</code></td>'
        f'<td class="muted">{_esc(defn)}</td>'
        f'<td class="mono dim">{_esc(where)}</td></tr>'
        for term, gcat, defn, where in glossary
    )

    total_mods = len(all_mods)

    return f"""
      <!-- ==================== 13 ROBOTICS 101 ==================== -->
      <section class="chapter" id="chapter-robotics-101">
        <nav class="subtab-bar" aria-label="Robotics 101 lecture navigation">
          {''.join(top_nav_items)}
        </nav>

        <!-- SUBPAGE 0: COURSE OVERVIEW & SYLLABUS -->
        <div class="r101-subpage active" id="r101-page-overview">
          <div class="kicker kicker-bronze">13 // MODERN ROBOTICS TEXTBOOK &amp; APPLIED LECTURES</div>
          <h1>Robotics 101 — Physics &amp; Quant → General Physical Intelligence</h1>
          <p class="lead">
            A structured, university-grade lecture series modeled on ETH Zürich's <em>Robot Dynamics</em>, MIT 6.8210 <em>Underactuated Robotics</em>,
            and UC Berkeley <em>CS 285</em> — written specifically for a physicist / quant engineer building a real humanoid, with every equation defined inline and grounded directly in <strong>Hitmonlee #106</strong>.
          </p>

          <div class="r101-controls">
            <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap;">
              <span class="kicker kicker-bronze">DEPTH MODE</span>
              <div class="depth-switch" role="group" aria-label="Course reading depth">
                <button type="button" class="depth-btn" data-r101-depth="brief">Executive Brief (~4.5 h)</button>
                <button type="button" class="depth-btn active" data-r101-depth="full">Full Lecture (~22 h)</button>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
              <span class="mono" style="font-size:11px;color:var(--sig-ok);" id="r101ProgressLabel">0 / {total_mods} LECTURES MASTERED</span>
            </div>
          </div>
          <div style="height:4px;background:var(--surface-2);border-radius:2px;overflow:hidden;margin:-14px 0 24px;">
            <div id="r101ProgressBar" style="height:100%;width:0%;background:linear-gradient(90deg,var(--bronze),var(--sig-ok));transition:width 0.2s;"></div>
          </div>

          <div class="hairline-grid cols-4">
            <div class="hairline-cell"><div class="stat-k">Target Reader</div><div class="stat-v">MSc Physics</div><div class="stat-s">Strong math &amp; Python · 0 robotics assumed</div></div>
            <div class="hairline-cell"><div class="stat-k">Executive Brief</div><div class="stat-v">~4.5 hrs</div><div class="stat-s">Core equations, notation &amp; mental models</div></div>
            <div class="hairline-cell"><div class="stat-k">Full Lecture</div><div class="stat-v">~22 hrs</div><div class="stat-s">Derivations, worked examples, labs &amp; exercises</div></div>
            <div class="hairline-cell"><div class="stat-k">Applied Artifacts</div><div class="stat-v">6 Labs · 5 Clips</div><div class="stat-s">Every formula tied to real Hitmonlee code</div></div>
          </div>

          <h2><span><span class="h2-idx">13.1</span> How to Read These Lectures</span></h2>
          <p class="prose">
            Every lecture follows the same disciplined university textbook arc: plain-English motivation first, learning objectives, one concept per numbered section (<code>§X.1, §X.2, ...</code>), every symbol explicitly defined in a <strong>Notation &amp; Dimensions</strong> table directly below its equation, a step-by-step worked Hitmonlee calculation, and hands-on Python labs. Click any node in the map below to open that lecture.
          </p>
          {_dependency_dag_svg()}

          <h2><span><span class="h2-idx">13.2</span> Jump Straight to a Question</span></h2>
          <div class="jump-router">
            <button type="button" class="jump-card" data-r101-open="m01"><span class="kicker kicker-bronze">M01 · DYNAMICS</span><strong>Why floating-base math, ankle pushrods &amp; QDD motors?</strong></button>
            <button type="button" class="jump-card" data-r101-open="m02"><span class="kicker kicker-bronze">M02 · ELECTRONICS</span><strong>Why 57 V brake choppers, I²t heat &amp; 2 ms CAN-FD?</strong></button>
            <button type="button" class="jump-card" data-r101-open="t01"><span class="kicker" style="color:#6EA8FE;">T01 · CAD PIPELINE</span><strong>Where does Nano Banana stop and B-Rep CAD begin?</strong></button>
            <button type="button" class="jump-card" data-r101-open="t02"><span class="kicker" style="color:#6EA8FE;">T02 · OMNIVERSE &amp; SIM</span><strong>How do MuJoCo, Omniverse, Isaac Lab &amp; ONNX fit together?</strong></button>
            <button type="button" class="jump-card" data-r101-open="m06"><span class="kicker" style="color:#2FD180;">M06 · VLAs &amp; FLOW</span><strong>How do π₀, Figure Helix, Action Chunking &amp; Flow Matching work?</strong></button>
            <button type="button" class="jump-card" data-r101-open="glossary"><span class="kicker kicker-bronze">GLOSSARY ({len(glossary)})</span><strong>Decode JEPA, VLA, VLM, IEKF, QDD, Omniverse &amp; ZMP</strong></button>
          </div>

          <h2><span><span class="h2-idx">13.3</span> Track A — Physical &amp; Classical Foundations (M01 → M03)</span></h2>
          {_syllabus_rows(modules_a)}

          <h2><span><span class="h2-idx">13.4</span> Track B — Modern Robotics Toolchain (T01 → T03)</span></h2>
          {_syllabus_rows(modules_b)}

          <h2><span><span class="h2-idx">13.5</span> Track C — Frontier Physical Intelligence (M04 → M07)</span></h2>
          {_syllabus_rows(modules_c)}
        </div>

        <!-- DEDICATED SINGLE-LECTURE SUBPAGES -->
        {''.join(lesson_pages)}

        <!-- SUBPAGE: FRONTIER GLOSSARY -->
        <div class="r101-subpage" id="r101-page-glossary">
          <div class="lesson-header">
            <div class="lesson-crumb">
              <button type="button" data-r101-open="overview">Robotics 101</button>
              <span>/</span>
              <strong style="color:var(--ink);">Frontier Jargon Decoder ({len(glossary)} Terms)</strong>
            </div>
            <button type="button" class="btn btn-sm" data-r101-open="overview">← Back to Course Overview</button>
          </div>
          <div class="kicker kicker-bronze">CONFERENCE, X / TWITTER &amp; R/ROBOTICS DECODER</div>
          <h1>Frontier Robotics Jargon Decoder</h1>
          <p class="lead">Every acronym you will hear at CoRL, ICRA, Humanoids, or on robotics Twitter — stripped of hype and mapped directly to where it lives inside Pokebot.</p>

          <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:14px 0 12px;">
            <input type="search" id="glossSearch" placeholder="Search term (e.g. JEPA, Flow Matching, QDD, Omniverse, IEKF, VLA)..."
                   style="flex:1;min-width:220px;background:var(--surface);border:1px solid var(--rule-strong);border-radius:var(--radius);padding:8px 12px;color:var(--ink);font-family:var(--sans);font-size:13px;"/>
            <select id="glossCat" aria-label="Filter glossary category"
                    style="background:var(--surface);border:1px solid var(--rule-strong);border-radius:var(--radius);padding:8px 12px;color:var(--ink);font-family:var(--mono);font-size:12px;">
              <option value="">All Categories ({len(glossary)})</option>
              <option value="Frontier AI">Frontier AI</option>
              <option value="World Models">World Models</option>
              <option value="Imitation">Imitation</option>
              <option value="RL & Sim">RL &amp; Sim</option>
              <option value="Control">Control</option>
              <option value="Hardware">Hardware</option>
            </select>
            <span class="mono dim" id="glossCount" style="font-size:11px;">Showing {len(glossary)} / {len(glossary)} terms</span>
          </div>
          <div class="table-wrap" style="max-height:none;">
            <table id="glossTable">
              <thead><tr><th>Term / Acronym</th><th>Category</th><th>Plain-English Technical Definition</th><th>Where in Pokebot</th></tr></thead>
              <tbody>{gloss_rows}</tbody>
            </table>
          </div>
          <div id="glossEmpty" class="callout" style="display:none;margin-top:12px;">No matching robotics terms found. Try searching <code>JEPA</code>, <code>VLA</code>, <code>QDD</code>, <code>Omniverse</code>, or clear the category filter.</div>
        </div>
      </section>"""
