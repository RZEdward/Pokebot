"""POKEBOT OBSIDIAN SPEC v3 — 13-Chapter Central Human-Readable Documentation Hub (`docs/pokebot.html`).

Framing: General **Pokebot Factory** (151-Robot Hardware, CAD, Simulation, RL & 5-Layer OS),
demonstrated end-to-end through the selected flagship embodiment (default: **Hitmonlee V2 #106**).

Visual grammar (Anduril Lattice × Teenage Engineering × SpaceX Dragon × Foxglove):
  - Pure neutral obsidian surfaces (`#070708` / `#0D0D0F`) + `1px #1E1E22` Swiss hairline grids
  - Real cropped & flood-fill alpha-matted Hitmonlee V2 brand mark + `64×64` PNG favicon
  - Editorial 60/40 hero with obsidian-matted Cycles 3/4 silhouette (zero floating white box)
  - Zero card soup, zero prose walls, click-to-zoom fullscreen lightbox, `←`/`→` keyboard nav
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


def _link_btn(hub_path: Path, target: Path, label: str, *, primary: bool = False, small: bool = False) -> str:
    if not target.exists():
        return ""
    href = _rel_href(hub_path, target)
    cls = "btn" + (" btn-primary" if primary else "") + (" btn-sm" if small else "")
    return f'<a class="{cls}" href="{_esc(href)}" target="_blank" rel="noopener">{_esc(label)}</a>'


def _architecture_svg() -> str:
    """Obsidian Spec 5-Layer Humanoid OS schematic (pure #070708 / #0D0D0F / #1E1E22 / #C89362)."""
    return """
    <div class="svg-frame">
      <svg viewBox="0 0 960 368" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Pokebot 5-Layer Humanoid OS Architecture">
        <defs>
          <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#5E5E6B"/>
          </marker>
        </defs>
        <rect x="0" y="0" width="960" height="368" fill="#070708"/>
        <!-- Subtle architectural grid lines -->
        <line x1="674" y1="16" x2="674" y2="352" stroke="#1E1E22" stroke-dasharray="2,4"/>

        <!-- L4 -->
        <rect x="20" y="18" width="632" height="54" fill="#0D0D0F" stroke="#2F2F37" stroke-width="1"/>
        <rect x="20" y="18" width="3" height="54" fill="#D4D4DE"/>
        <text x="34" y="37" fill="#D4D4DE" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L4 // COGNITION &amp; MEMORY · 0.2–2 HZ ASYNC</text>
        <text x="34" y="56" fill="#F2F2F4" font-family="Segoe UI,system-ui,sans-serif" font-size="12">Local Qwen 2.5 (Ollama) · Cloud VLM · 3-Pillar SQLite Memory · Bilingual EN/ZH · Free Will</text>
        <text x="640" y="37" text-anchor="end" fill="#8E8E9E" font-family="Consolas,monospace" font-size="10.5">pokebot.cognition</text>

        <!-- L3 -->
        <rect x="20" y="88" width="632" height="54" fill="#0D0D0F" stroke="#2F2F37" stroke-width="1"/>
        <rect x="20" y="88" width="3" height="54" fill="#A8A8B6"/>
        <text x="34" y="107" fill="#B8B8C6" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L3 // GENERALIST VLA &amp; MANIPULATION · 5–20 HZ</text>
        <text x="34" y="126" fill="#F2F2F4" font-family="Segoe UI,system-ui,sans-serif" font-size="12">OpenPI / GR00T Action Chunking · Right-Wrist Cam Inspector · LeRobot v2.1 Recorder</text>
        <text x="640" y="107" text-anchor="end" fill="#8E8E9E" font-family="Consolas,monospace" font-size="10.5">pokebot.cognition</text>

        <!-- L2 -->
        <rect x="20" y="158" width="632" height="54" fill="#0D0D0F" stroke="#2F2F37" stroke-width="1"/>
        <rect x="20" y="158" width="3" height="54" fill="#8C8C9A"/>
        <text x="34" y="177" fill="#A8A8B6" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L2 // AUTONOMY, PERCEPTION &amp; SAFETY ARBITER · 10–30 HZ</text>
        <text x="34" y="196" fill="#F2F2F4" font-family="Segoe UI,system-ui,sans-serif" font-size="12">Priority Behavior Tree · Sense-Stimulus Matrix · 2D A* Nav · 60 GHz Clear-Glass Halt</text>
        <text x="640" y="177" text-anchor="end" fill="#8E8E9E" font-family="Consolas,monospace" font-size="10.5">pokebot.autonomy</text>

        <!-- L1 -->
        <rect x="20" y="228" width="632" height="54" fill="#0D0D0F" stroke="#C89362" stroke-width="1"/>
        <rect x="20" y="228" width="3" height="54" fill="#DFB082"/>
        <text x="34" y="247" fill="#DFB082" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L1 // WHOLE-BODY CONTROL &amp; EDGE ONNX · 50–500 HZ</text>
        <text x="34" y="266" fill="#F2F2F4" font-family="Segoe UI,system-ui,sans-serif" font-size="12">Zero-qpos State Estimator · Folded ONNX (&lt;0.05 ms) · 500 Hz Blender · 7 Programmed Actions</text>
        <text x="640" y="247" text-anchor="end" fill="#C89362" font-family="Consolas,monospace" font-size="10.5">pokebot.control</text>

        <!-- L0 -->
        <rect x="20" y="298" width="632" height="54" fill="#0D0D0F" stroke="#C89362" stroke-width="1"/>
        <rect x="20" y="298" width="3" height="54" fill="#C89362"/>
        <text x="34" y="317" fill="#C89362" font-family="Consolas,monospace" font-size="10.5" font-weight="700" letter-spacing="1">L0 // HARDWARE SPINE, WIRE CODECS &amp; E-STOP · 500 HZ HARD RT</text>
        <text x="34" y="336" fill="#F2F2F4" font-family="Segoe UI,system-ui,sans-serif" font-size="12">4-ch RobStride CAN-FD MIT · 12× DXL XC330 · JBD 200A BMS · STM32 Watchdog · Dual-IMU + 8× FSR</text>
        <text x="640" y="317" text-anchor="end" fill="#C89362" font-family="Consolas,monospace" font-size="10.5">pokebot.hal</text>

        <line x1="336" y1="72" x2="336" y2="86" stroke="#5E5E6B" stroke-width="1.2" marker-end="url(#arr)"/>
        <line x1="336" y1="142" x2="336" y2="156" stroke="#5E5E6B" stroke-width="1.2" marker-end="url(#arr)"/>
        <line x1="336" y1="212" x2="336" y2="226" stroke="#5E5E6B" stroke-width="1.2" marker-end="url(#arr)"/>
        <line x1="336" y1="282" x2="336" y2="296" stroke="#5E5E6B" stroke-width="1.2" marker-end="url(#arr)"/>

        <!-- Right Architectural Support Pillars -->
        <rect x="692" y="18" width="248" height="72" fill="#0D0D0F" stroke="#1E1E22"/>
        <text x="706" y="38" fill="#DFB082" font-family="Consolas,monospace" font-size="10.5" font-weight="700">COMMON BASE · pokebot.common</text>
        <text x="706" y="57" fill="#9A9AA6" font-family="Segoe UI,sans-serif" font-size="11.5">paths · os_config · capabilities.json</text>
        <text x="706" y="74" fill="#5E5E6B" font-family="Consolas,monospace" font-size="10">Strict DAG root (0 upward imports)</text>

        <rect x="692" y="104" width="248" height="72" fill="#0D0D0F" stroke="#1E1E22"/>
        <text x="706" y="124" fill="#F2F2F4" font-family="Consolas,monospace" font-size="10.5" font-weight="700">HRI &amp; INTERFACES</text>
        <text x="706" y="143" fill="#9A9AA6" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.hri · Voice · Eyes · OLED · QR</text>
        <text x="706" y="160" fill="#9A9AA6" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.interfaces · Web · Docs</text>

        <rect x="692" y="190" width="248" height="72" fill="#0D0D0F" stroke="#1E1E22"/>
        <text x="706" y="210" fill="#F2F2F4" font-family="Consolas,monospace" font-size="10.5" font-weight="700">DIGITAL TWIN &amp; FACTORY</text>
        <text x="706" y="229" fill="#9A9AA6" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.sim · Sandbox · Arenas · RL</text>
        <text x="706" y="246" fill="#9A9AA6" font-family="Segoe UI,sans-serif" font-size="11.5">pokebot.factory · Standalone CAD/DFM</text>

        <rect x="692" y="276" width="248" height="76" fill="#0D0D0F" stroke="#C89362"/>
        <text x="706" y="296" fill="#DFB082" font-family="Consolas,monospace" font-size="10.5" font-weight="700">OS SPINE · pokebot.os</text>
        <text x="706" y="315" fill="#9A9AA6" font-family="Segoe UI,sans-serif" font-size="11.5">500 Hz Scheduler · Flight Replay</text>
        <text x="706" y="332" fill="#9A9AA6" font-family="Segoe UI,sans-serif" font-size="11.5">Ed25519 OTA · 32-Scen Playtest · CLI</text>
      </svg>
    </div>
    """


def _build_robotics_101_section(out_p: Path, root: Path, rid: str) -> str:
    """Build Chapter 13 (Robotics 101) — Physics/Quant -> Frontier Humanoid curriculum anchored to Hitmonlee."""

    def _code_chip(rel: str) -> str:
        p = root / rel
        if not p.exists():
            return f"<code>{_esc(Path(rel).name)}</code>"
        href = _rel_href(out_p, p)
        return f'<a class="code-link" href="{_esc(href)}" target="_blank" rel="noopener">{_esc(Path(rel).name)}</a>'

    def _ext_link(label: str, url: str, tag: str) -> str:
        return (
            f'<a class="ext-card" href="{_esc(url)}" target="_blank" rel="noopener">'
            f'<span class="kicker kicker-bronze">{_esc(tag)}</span>'
            f'<strong>{_esc(label)} ↗</strong>'
            "</a>"
        )

    modules = [
        (
            "M01",
            "DYNAMICS & ACTUATORS",
            "Spatial Mechanics, Closed-Chain Ankles & QDD Actuators",
            "L0 HARDWARE & KINEMATICS",
            "Why Hitmonlee uses low-gear-ratio RobStride QDD motors and twin rear 7075-T6 ankle pushrods instead of high-geared servos.",
            "<b>M</b>(<i>q</i>)<i>q̈</i> + <b>C</b>(<i>q</i>,<i>q̇</i>)<i>q̇</i> + <b>g</b>(<i>q</i>) = <b>τ</b> + <b>J</b><sup>T</sup>(<i>q</i>)<b>f</b><sub>ext</sub> &nbsp;&nbsp;|&nbsp;&nbsp; τ = <i>K<sub>p</sub></i>(<i>q</i>* − <i>q</i>) + <i>K<sub>d</sub></i>(<i>q̇</i>* − <i>q̇</i>) + τ<sub>ff</sub>",
            "(1.1)",
            "You already know Euler–Lagrange equations. Modern robotics simply packages them in <b>SE(3)</b> spatial algebra so MuJoCo computes inverse/forward dynamics in O(<i>N</i>) via Featherstone's algorithm, couples Hitmonlee's twin rear pushrods through the ankle Jacobian <b>τ</b><sub>ankle</sub> = <b>J</b><sub>a</sub><sup>T</sup><b>f</b><sub>rods</sub>, and runs soft MIT-mode impedance directly inside each motor's 20 kHz FOC loop.",
            [
                ("Kevin Lynch — Modern Robotics (Ch 3–8 Book + 5-Min Videos)", "https://hades.mech.northwestern.edu/index.php/Modern_Robotics", "LECTURE SERIES"),
                ("Ben Katz — MIT Cheetah QDD Actuator Thesis", "https://dspace.mit.edu/handle/1721.1/118671", "HARDWARE BIBLE"),
            ],
            ["src/pokebot/hal/robstride_can.py", "src/pokebot/hal/wire_codecs.py", "src/pokebot/hal/actuator_specs.py"],
            "conda activate pokebot\npytest tests/test_wire_codecs_and_ota.py -v",
            "Inspect 8-byte MIT-mode CAN-FD bit packing in <code>wire_codecs.py</code> and verify quantization bounds on <code>Kp / Kd / tau_ff</code>.",
        ),
        (
            "M02",
            "MECHATRONICS & RTOS",
            "48 V Power Electronics, Thermal I²t & 500 Hz Real-Time OS",
            "L0 REAL-TIME & POWER",
            "Why landing from a jump spikes bus voltage into a 57 V OVP brake chopper, why copper heats as I²t, and why a 2 s LLM pause must never stall L0.",
            "<i>C</i><sub>th</sub> <i>dT</i>/<i>dt</i> = <i>I</i><sup>2</sup><i>R</i>(<i>T</i>) − (<i>T</i> − <i>T</i><sub>amb</sub>)/<i>R</i><sub>th</sub> &nbsp;&nbsp;|&nbsp;&nbsp; Δφ = −ω<sub>c</sub> Δ<i>t</i><sub>bus</sub>",
            "(2.1)",
            "In continuous physics, a 2 ms bus delay looks tiny; in a 500 Hz closed loop it eats phase margin Δφ = −ω<sub>c</sub>Δ<i>t</i> and excites ankle chatter. Meanwhile regenerative back-EMF pumps current back into the 13S4P pack, requiring a hardware OVP chopper, and lock-free atomic double-buffers decouple 500 Hz L0 from slow L4 cognition.",
            [
                ("Russ Tedrake — MIT 6.8210 Underactuated Robotics", "https://underactuated.mit.edu/", "MIT COURSE"),
                ("TI Motor Drives, FOC & Regenerative Braking Notes", "https://www.ti.com/motor-drivers/overview.html", "ELECTRONICS"),
            ],
            ["src/pokebot/hal/bms_estop.py", "src/pokebot/hal/sim_to_real.py", "src/pokebot/os/scheduler.py"],
            "conda activate pokebot\npytest tests/test_rt_isolation.py -v",
            "Injects a brutal 2.0 s blocking SQLite/LLM stall in L4 and proves L0 p99 jitter stays <code>&lt;5 ms</code> with zero watchdog trips.",
        ),
        (
            "M03",
            "CONTROL & ESTIMATION",
            "Manifold State Estimation (SO(3)) & Whole-Body Control",
            "L1 ESTIMATION & BLENDING",
            "Real robots have no ground-truth qpos[0:3] oracle — fuse noisy dual IMUs + 8× sole FSRs on SO(3) and detect wet bathroom tile slip.",
            "<b>e</b><sub>R</sub> = ½ (<b>R</b><sup>T</sup><b>R</b><sub>d</sub> − <b>R</b><sub>d</sub><sup>T</sup><b>R</b>)<sup>∨</sup> &nbsp;&nbsp;|&nbsp;&nbsp; <b>v̂</b><sub>b</sub> = −<b>R</b><sub>b</sub>(<b>J</b><sub>f</sub><i>q̇</i> + <b>ω</b><sub>b</sub> × <b>p</b><sub>bf</sub>)",
            "(3.1)",
            "Euler angles hit gimbal lock and break linear error subtraction; attitude lives on the Lie group <b>SO(3)</b>. Hitmonlee fuses dual IMUs (MTi-3 + BMI088) via Mahony/EKF filtering and switches leg-kinematics velocity updates cleanly whenever the 8× sole FSRs confirm foot contact — rejecting wet-tile slip.",
            [
                ("Hartley et al. — Contact-Aided Invariant EKF (IJRR)", "https://arxiv.org/abs/1904.09251", "FOUNDATIONAL PAPER"),
                ("ETH Zurich — Robot Dynamics Lecture Notes", "https://arxiv.org/abs/1705.05065", "REFERENCE NOTES"),
            ],
            ["src/pokebot/control/state_estimator.py", "src/pokebot/control/skill_blender.py", "src/pokebot/control/programmed_actions.py"],
            "conda activate pokebot\npytest tests/test_state_estimator_and_blender.py -v",
            "Verifies zero-<code>qpos</code> velocity RMSE, wet-tile slip flagging, and smooth 500 Hz transitions across <code>stand → guard → crouch → stand</code>.",
        ),
        (
            "M04",
            "REINFORCEMENT LEARNING",
            "Deep RL, Asymmetric Actor-Critic & Sim-to-Real Locomotion",
            "L1 ATHLETIC RL & EDGE ONNX",
            "How stochastic control / HJB becomes PPO + GAE, why privileged critics beat naive RL, and how policies run in 0.050 ms on CPU.",
            "<i>L</i><sup>CLIP</sup>(θ) = 𝔼<sub>t</sub>[ min( <i>r<sub>t</sub></i>(θ)<i>Â<sub>t</sub></i> , clip(<i>r<sub>t</sub></i>(θ), 1−ε, 1+ε)<i>Â<sub>t</sub></i> ) ]",
            "(4.1)",
            "Your quant intuition maps 1:1 here: RL is stochastic dynamic programming (Bellman/HJB) with GAE(λ) as a bias–variance control variate. During GPU training the <b>privileged Critic</b> sees true COM, friction &amp; pushes while the <b>deployable Actor</b> sees only noisy IMU + encoders, then folds <code>VecNormalize</code> into a single graph-folded ONNX file.",
            [
                ("OpenAI Spinning Up — PPO & Policy Gradients", "https://spinningup.openai.com/en/latest/algorithms/ppo.html", "MATH EXPLAINER"),
                ("Rudin et al. (ETH) — Learning to Walk in Minutes", "https://arxiv.org/abs/2109.11978", "LOCOMOTION PAPER"),
            ],
            ["src/pokebot/sim/training/cp2_envs.py", "src/pokebot/sim/training/checkpoint2_rl.py", "src/pokebot/control/onnx_policy.py"],
            "conda activate pokebot\npython tools/bench_onnx_policy.py",
            "Measures folded ONNX inference latency (<code>0.050 ms</code> p99) and numerical parity (<code>&lt;1e-5</code>) against PyTorch.",
        ),
        (
            "M05",
            "PERCEPTION & AUTONOMY",
            "Multi-Wave Perception, Occupancy Mapping & Priority Autonomy",
            "L2 PERCEPTION & SAFETY",
            "Why optical cameras & LiDAR fail on clear Singapore balcony glass — and why deterministic Behavior Trees guard every user command.",
            "<b>u</b> ~ <b>K</b>[<b>R</b> | <b>t</b>]<b>X</b><sub>w</sub> &nbsp;&nbsp;|&nbsp;&nbsp; <i>f</i>(<i>n</i>) = <i>g</i>(<i>n</i>) + <i>h</i>(<i>n</i>) &nbsp; (admissible A*)",
            "(5.1)",
            "Photons pass straight through glass doors, so optical depth sees empty balcony air. Hitmonlee fuses 360° LiDAR with dual 60 GHz mmWave radar (which reflects cleanly off glass), plans collision-free apartment routes via 2D A*, and enforces hard priority ordering: <code>E-Stop &gt; Fall &gt; Thermal &gt; Glass Halt &gt; Geofence &gt; Goal</code>.",
            [
                ("Cyrill Stachniss — Photogrammetry, Mapping & SLAM", "https://www.youtube.com/@CyrillStachniss", "YOUTUBE LECTURES"),
                ("Colledanchise & Ögren — Behavior Trees in Robotics", "https://arxiv.org/abs/1709.00084", "OPEN BOOK"),
            ],
            ["src/pokebot/autonomy/world_io.py", "src/pokebot/autonomy/apartment_nav.py", "src/pokebot/autonomy/behavior_tree.py"],
            "conda activate pokebot\npytest tests/test_apartment_nav_and_cams.py -v",
            "Steps real MuJoCo A* navigation around the sofa/doorway and triggers an automatic 60 GHz raycast halt before the glass balcony.",
        ),
        (
            "M06",
            "VLA & IMITATION",
            "Vision-Language-Action (VLA), Action Chunking & Flow Matching",
            "L3 GENERALIST MANIPULATION",
            "How π₀, Figure Helix & GR00T turn camera pixels + English/中文 text into smooth 20 Hz multi-step action chunks via optimal transport ODEs.",
            "<i>dx</i><sub>τ</sub>/<i>d</i>τ = <i>v</i><sub>θ</sub>(<i>x</i><sub>τ</sub>, τ | <i>o<sub>t</sub></i>, ℓ) &nbsp;&nbsp;|&nbsp;&nbsp; ℒ<sub>CFM</sub> = 𝔼‖<i>v</i><sub>θ</sub>(<i>x</i><sub>τ</sub>, τ) − (<i>x</i><sub>1</sub> − <i>x</i><sub>0</sub>)‖<sup>2</sup>",
            "(6.1)",
            "Autoregressive action tokens jitter and average across multimodal trajectories (e.g. passing left vs. right of an obstacle). <b>Conditional Flow Matching</b> — literally the continuity equation / optimal-transport ODE from physics &amp; quant SDEs — integrates a learned vector field from Gaussian noise <i>x</i><sub>0</sub> to a smooth 16-step action chunk <b>a</b><sub>t:t+H</sub> in 5–10 Euler steps.",
            [
                ("Physical Intelligence — π₀ Flow-Matching VLA", "https://www.physicalintelligence.company/blog/pi0", "FRONTIER VLA"),
                ("Figure AI — Helix S1/S2 Humanoid VLA Architecture", "https://www.figure.ai/news/helix", "HUMANOID VLA"),
                ("NVIDIA Isaac GR00T N1 Foundation Model", "https://arxiv.org/abs/2503.14734", "OPEN WEIGHTS"),
                ("Lipman et al. — Flow Matching for Generative Modeling", "https://arxiv.org/abs/2210.02747", "CORE MATH"),
            ],
            ["src/pokebot/cognition/vla_client.py", "src/pokebot/cognition/wrist_inspector.py", "src/pokebot/cognition/demo_recorder.py"],
            "conda activate pokebot\npytest tests/test_l3_vla_bridge.py -v",
            "Feeds real MuJoCo <code>cam_wrist_inspect_right</code> RGB frames into the inspector, executes VLA chunks, and writes a LeRobot v2.1 episode.",
        ),
        (
            "M07",
            "WORLD MODELS & GPI",
            "VLMs, World Models & General Physical Intelligence",
            "L4 COGNITION & WORLD MODELS",
            "Separating slow semantic reasoning (Qwen 2.5 + SQLite memory) from latent physical prediction (V-JEPA / DreamerV3) and safe free will.",
            "<i>z</i><sub>t+1</sub> ~ <i>p</i><sub>φ</sub>(<i>z</i><sub>t+1</sub> | <i>z<sub>t</sub></i>, <i>a<sub>t</sub></i>) &nbsp;&nbsp;|&nbsp;&nbsp; S2 (1 Hz VLM) → S1 (20 Hz VLA) → S0 (500 Hz WBC)",
            "(7.1)",
            "A chat LLM alone suffers from context amnesia and zero physics intuition. General Physical Intelligence pairs a <b>grounded VLM + persistent episodic/spatial memory</b> (knowing where Ross left his sunglasses) with a <b>Latent World Model</b> predicting future physical states in abstract representation space — letting future hardware (Jetson Thor in Bay E1) imagine rollouts before acting.",
            [
                ("Yann LeCun — Autonomous Machine Intelligence (JEPA)", "https://openreview.net/forum?id=BZ5a1r-kVsf", "WORLD MODELS"),
                ("Hafner et al. — DreamerV3 World Models", "https://arxiv.org/abs/2301.04104", "LATENT DYNAMICS"),
                ("HuggingFace LeRobot Open Robotics Stack", "https://github.com/huggingface/lerobot", "ECOSYSTEM"),
            ],
            ["src/pokebot/cognition/vlm_router.py", "src/pokebot/cognition/memory_store.py", "src/pokebot/cognition/free_will_loop.py"],
            "conda activate pokebot\npokebot sandbox --arena sg_apartment --qwen",
            "Tell Hitmonlee <code>\"Remember my sunglasses are on the kitchen\"</code>, query it back, then command <code>\"Go to the bathroom\"</code> to watch L4 memory + L2 geofence arbitration live.",
        ),
    ]

    mod_blocks: list[str] = []
    for mid, cat, title, layer_tag, why, eq_html, eq_num, bridge_html, ext_list, code_list, lab_cmd, lab_note in modules:
        ext_html = "".join(_ext_link(lbl, url, tag) for lbl, url, tag in ext_list)
        code_html = " ".join(_code_chip(rel) for rel in code_list)
        mod_blocks.append(
            f'<div class="mod-card" data-mod-id="{mid}">'
            '<div class="mod-top">'
            f'<label class="mod-check"><input type="checkbox" class="r101-check" data-key="pokebot_r101_{mid}"/>'
            f'<span class="mono">{mid}</span></label>'
            '<div class="mod-head-body">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">'
            f'<div style="display:flex;align-items:center;gap:9px;flex-wrap:wrap;">'
            f'<span class="mod-cat">{_esc(cat)}</span>'
            f'<h3 style="margin:0;font-size:14.5px;">{_esc(title)}</h3>'
            "</div>"
            f'<span class="kicker dim">{_esc(layer_tag)}</span>'
            "</div>"
            f'<p class="muted" style="margin:6px 0 10px;font-size:12.5px;"><strong style="color:var(--ink);">Hitmonlee Connection:</strong> {_esc(why)}</p>'
            f'<div class="eq-box"><span class="eq-math">{eq_html}</span><span class="eq-num">{_esc(eq_num)}</span></div>'
            "</div></div>"
            '<details class="spec-fold" style="margin:0;border:none;border-top:1px solid var(--rule);">'
            f'<summary><span class="fold-title">Open {mid} Deep Dive · External Anchors · Code &amp; 20-Min Lab</span><span class="dim">{len(ext_list)} SOURCES · {len(code_list)} FILES</span></summary>'
            '<div class="fold-body">'
            '<div class="kicker kicker-bronze">PHYSICS / QUANT → ROBOTICS BRIDGE</div>'
            f'<p class="muted" style="margin:6px 0 14px;font-size:12.5px;">{bridge_html}</p>'
            '<div class="kicker kicker-bronze">CURATED EXTERNAL ANCHORS (BEST-IN-CLASS)</div>'
            f'<div class="ext-grid">{ext_html}</div>'
            '<div class="kicker kicker-bronze" style="margin-top:14px;">READ HITMONLEE\'S ACTUAL IMPLEMENTATION</div>'
            f'<div class="tag-row" style="margin:6px 0 14px;">{code_html}</div>'
            '<div class="kicker kicker-bronze">20-MIN HANDS-ON LAB (BREAK IT &amp; MEASURE IT)</div>'
            f'<p class="muted" style="margin:5px 0 6px;font-size:12px;">{lab_note}</p>'
            f'<pre style="margin:6px 0 0;"><code>{_esc(lab_cmd)}</code></pre>'
            "</div></details>"
            "</div>"
        )

    # Frontier Robotics Event, Twitter/X & r/robotics Jargon Decoder (searchable + filterable)
    glossary = [
        ("VLA", "Frontier AI", "Vision-Language-Action model (π₀, Helix, GR00T) mapping camera pixels + text directly into continuous robot actions.", "L3 · vla_client.py"),
        ("VLM", "Frontier AI", "Vision-Language Model (Qwen-VL, GPT-4o, Gemini) reasoning about scenes & instructions at ~0.5–2 Hz without outputting motor torques.", "L4 · vlm_router.py"),
        ("JEPA / V-JEPA", "World Models", "Joint-Embedding Predictive Architecture (LeCun): predicts future states in abstract latent space rather than wasting capacity predicting every raw pixel.", "M07 · Future Bay E1"),
        ("World Model", "World Models", "Learned neural simulator of physical dynamics (DreamerV3, Cosmos, JEPA) allowing a robot to imagine action outcomes before moving.", "M07 · Sim + Learned"),
        ("System 1 / System 2", "Frontier AI", "Dual-frequency brain split (Figure Helix / GR00T): slow 1–2 Hz semantic VLM (S2) steering a fast 20–50 Hz reactive visuomotor policy (S1).", "L4 S2 → L3/L1 S1 → L0"),
        ("Action Chunking (ACT)", "Imitation", "Predicting a block of H future actions (e.g. 16 steps) per inference pass instead of 1 step — kills jitter & handles teleop latency.", "L3 · vla_client.py"),
        ("Flow Matching", "Imitation", "Continuous-time optimal-transport ODE transforming Gaussian noise into smooth robot action chunks in 5–10 steps (faster than Diffusion).", "M06 · π₀ / GR00T"),
        ("Diffusion Policy", "Imitation", "Denoising SDE/score model generating multimodal robot action trajectories (avoids averaging 'go left' + 'go right' into a wall).", "M06 · Imitation"),
        ("Embodied / Physical AI", "Frontier AI", "AI systems grounded in a physical body experiencing real inertia, friction, contact, and irreversible energy/safety constraints.", "Entire Pokebot Stack"),
        ("Cross-Embodiment", "Frontier AI", "A single policy trained across many different robot morphologies (arms, bipeds, quadrupeds) via unified action/observation tokenization.", "151-Robot Factory"),
        ("Sim2Real", "RL & Sim", "Transferring policies trained in MuJoCo / Isaac Sim onto physical hardware without crashing from friction, latency, or sensor mismatch.", "L0 · sim_to_real.py"),
        ("Domain Randomization", "RL & Sim", "Randomizing mass, floor friction, actuator delay, and IMU noise every sim episode so the policy becomes robust to real-world uncertainty.", "CP2 · cp2_envs.py"),
        ("Asymmetric Actor-Critic", "RL & Sim", "Giving the training Critic privileged sim ground truth (COM, friction, pushes) while restricting the deployed Actor to real noisy onboard sensors.", "M04 · sim_to_real.py"),
        ("PPO + GAE", "RL & Sim", "Proximal Policy Optimization + Generalized Advantage Estimation — the workhorse clipped policy-gradient algorithm for humanoid locomotion.", "CP2 · checkpoint2_rl.py"),
        ("Reward Hacking", "RL & Sim", "When an RL policy exploits simulator/reward loopholes (e.g. vibrating in place or skiing on heels) instead of learning the intended motion.", "Honest CP2 Envs"),
        ("Teleop / Leader-Follower", "Imitation", "Human demonstrating tasks via VR, exoskeleton, or mirrored ALOHA leader arm to collect imitation data for VLAs.", "L3 · demo_recorder.py"),
        ("LeRobot", "Imitation", "HuggingFace's open robotics data standard (Parquet + MP4 v2.1) & training stack for imitation learning and VLAs.", "L3 · demo_recorder.py"),
        ("MJX / Isaac Lab", "RL & Sim", "GPU-accelerated physics engines (JAX-MuJoCo / NVIDIA PhysX) simulating 4,000+ parallel humanoids simultaneously for minute-scale RL.", "tools/gpu_train_cp2.py"),
        ("WBC (Whole-Body Control)", "Control", "Coordinating legs, torso, arms, and contact forces simultaneously so reaching or kicking never tips the humanoid over.", "L1 · skill_blender.py"),
        ("MPC", "Control", "Model Predictive Control — solving a receding-horizon optimal control problem online at 20–100 Hz using an analytical dynamics model.", "M03 · Classical Ctrl"),
        ("ZMP / Capture Point", "Control", "Zero-Moment Point / Instantaneous Capture Point — classic bipedal stability metrics showing where the foot must step to arrest a fall.", "M03 · Mass/COM Audit"),
        ("Invariant EKF (IEKF)", "Control", "Kalman filter formulated directly on Lie groups (SE₂(3)) so state-estimation error dynamics stay independent of robot heading.", "L1 · state_estimator.py"),
        ("Behavior Tree (BT)", "Control", "Modular priority tree (Selector / Sequence / Guard nodes) arbitrating safety overrides & goals cleanly without FSM spaghetti.", "L2 · behavior_tree.py"),
        ("QDD (Quasi-Direct-Drive)", "Hardware", "High-torque-density BLDC motor + low gear ratio (~6:1–12:1): transparent, impact-safe, backdrivable torque control via motor current.", "22× RobStride RS"),
        ("FOC (Field-Oriented Control)", "Hardware", "20 kHz motor-drive vector transform (Clarke/Park) aligning stator current 90° to rotor flux for smooth, silent torque.", "Inside RobStride Drives"),
        ("MIT Mode (Impedance PD)", "Hardware", "Single CAN frame sending (q*, q̇*, Kp, Kd, τ_ff) directly to each actuator so fast compliance runs at 20 kHz inside the motor.", "L0 · wire_codecs.py"),
        ("CAN-FD", "Hardware", "Controller Area Network Flexible Data-Rate (1 Mbps arb / 5 Mbps payload) — deterministic industrial fieldbus linking Jetson to motors.", "4× Isolated Buses"),
        ("Closed-Chain Linkage", "Hardware", "Parallel mechanical loop (Hitmonlee's twin rear ankle pushrods) moving heavy motor mass up the leg while keeping ankles agile.", "Ankle 7075-T6 Rods"),
    ]
    gloss_rows = "".join(
        f'<tr data-gcat="{_esc(gcat)}">'
        f'<td class="mono" style="color:var(--bronze-hi);font-weight:600;">{_esc(term)}</td>'
        f'<td><code>{_esc(gcat)}</code></td>'
        f'<td class="muted">{_esc(defn)}</td>'
        f'<td class="mono dim">{_esc(where)}</td></tr>'
        for term, gcat, defn, where in glossary
    )

    syllabus_md = root / "docs" / "learning" / "robotics-101.md"
    syllabus_btn = _link_btn(out_p, syllabus_md, "Full Study Notes (MD)", small=True)

    return f"""
      <!-- ==================== 13 ROBOTICS 101 ==================== -->
      <section class="chapter" id="chapter-robotics-101">
        <div class="kicker kicker-bronze">13 // APPLIED CURRICULUM · ZERO ROBOTICS → FRONTIER HUMANOID</div>
        <h1>Robotics 101 — Learn Through What You're Building</h1>
        <p class="lead">
          Not a generic textbook. A math-first, learning-by-doing curriculum designed specifically for a
          <strong>Physics Master's / Quantitative Analyst</strong> starting from zero robotics — connecting every
          equation, external lecture, event buzzword, and 20-minute lab directly back to <strong>Hitmonlee V2 (#106)</strong>.
        </p>

        <div class="hairline-grid cols-3" style="margin-bottom:16px;">
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">TARGET AUDIENCE &amp; PREREQS</div>
            <p class="muted" style="margin:6px 0 0;font-size:12px;">Assumes fluency in linear algebra, ODEs, Lagrangian mechanics, SDEs/probability &amp; Python. <strong>Skips undergrad filler</strong> — focuses purely on robotics, mechatronics, RL, VLAs &amp; World Models.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">CORE RULE: CONNECT TO HITMONLEE</div>
            <p class="muted" style="margin:6px 0 0;font-size:12px;">Every module links directly into <code>src/pokebot/</code> and ends with a real MuJoCo/Python experiment so abstract math immediately locks into physical hardware intuition.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">CURATED, NOT REINVENTED</div>
            <p class="muted" style="margin:6px 0 0;font-size:12px;">Points straight to the 1–2 sharpest external lectures or frontier papers per topic (Lynch, Katz, Tedrake, Rudin, π₀, Helix, GR00T, LeCun) rather than rewriting them.</p>
          </div>
        </div>

        <div class="asm-progress">
          <span class="mono" style="font-size:11px;color:var(--bronze);" id="r101ProgressLabel">0 / {len(modules)} MODULES MASTERED</span>
          <div class="bar-track"><div class="bar-fill" id="r101ProgressBar" style="width:0%"></div></div>
          {syllabus_btn}
        </div>

        <h2><span><span class="h2-idx">13.1</span>7-Module Applied Curriculum (M01 → M07)</span><span class="kicker">CATEGORY-TAGGED · EXPAND ANY MODULE</span></h2>
        {''.join(mod_blocks)}

        <details class="spec-fold">
          <summary><span class="fold-title">13.2 // Robotics Event, Twitter/X &amp; r/robotics Jargon Decoder ({len(glossary)} Essential Terms)</span><span class="dim">VLA · JEPA · WBC · QDD · FLOW MATCHING · SEARCHABLE</span></summary>
          <div class="fold-body">
            <div class="filter-bar" style="margin-top:0;">
              <input type="search" id="glossSearch" placeholder="Search term (e.g. JEPA, QDD, WBC, Flow Matching)..." style="min-width:280px;"/>
              <select id="glossCat">
                <option value="">All Categories ({len(glossary)})</option>
                <option value="Frontier AI">Frontier AI</option>
                <option value="World Models">World Models</option>
                <option value="Imitation">Imitation</option>
                <option value="RL &amp; Sim">RL &amp; Sim</option>
                <option value="Control">Control</option>
                <option value="Hardware">Hardware</option>
              </select>
              <span class="dim mono" id="glossCount" style="font-size:11px;">Showing {len(glossary)}/{len(glossary)} terms</span>
            </div>
            <div class="table-wrap" style="margin-bottom:0;">
              <table id="glossTable">
                <thead><tr><th>Term</th><th>Category</th><th>What It Actually Means (No Hype)</th><th>Where on Hitmonlee</th></tr></thead>
                <tbody>{gloss_rows}</tbody>
              </table>
            </div>
          </div>
        </details>
      </section>"""


def generate_factory_hub_html(
    repo_root: str | Path,
    embodiment_id: str = "hitmonlee_v2",
    output_html: str | Path | None = None,
    *,
    robot_id: str | None = None,
) -> Path:
    """Generate the Obsidian Spec v3 13-chapter Central Documentation Hub (`docs/pokebot.html`)."""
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

    display_ref = "Hitmonlee V2 Metallic (#106)" if rid == "hitmonlee_v2" else rid.replace("_", " ").title()
    short_ref = "Hitmonlee #106" if rid == "hitmonlee_v2" else rid.replace("_", " ").title()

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
    cp2_report = _safe_json(emb / "reports" / "checkpoint2_rl_report.json")
    world_io_audit = _safe_json(emb / "reports" / "world_interaction_io_audit.json")
    workbench_rep = _safe_json(emb / "reports" / "workbench_playtest_report.json")
    bench_post = _safe_json(emb / "reports" / "bench_bringup_post.json")
    assembly_data = _parse_assembly_manual(emb / "reports" / "assembly_manual.md")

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

    # Fail-closed live telemetry parsing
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
        f"POST PASS ({post_n_checks}/{post_n_checks} CHECKS)"
        if (post_passed and post_n_checks > 0)
        else ("POST PASS" if post_passed else "POST FAIL — LOCKED OUT")
    )

    # Capability Switchboard rows (filterable ALL / LIVE / ARMED)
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

    # 32-Scenario Playtest rows (filterable ALL / PHYSICS / LIVE_CAM / ARMED)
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

    # Live BOM table + 100.0% accounted subsystem bars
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
            f'<td class="muted">{_esc(supp)}</td>'
            f'<td class="num">{_esc(lead)}w</td></tr>'
        )
    bom_table_body = "\n".join(bom_rows_html)

    sorted_subsys = sorted(subsys_totals.items(), key=lambda kv: kv[1][0], reverse=True)
    display_bars = list(sorted_subsys[:9])
    if len(sorted_subsys) > 9:
        rest = sorted_subsys[9:]
        display_bars.append((
            f"Other Subsystems ({len(rest)} groups)",
            (sum(v[0] for _, v in rest), sum(v[1] for _, v in rest), sum(v[2] for _, v in rest)),
        ))

    subsys_bars_html = []
    for k, (cost_v, mass_v, cnt_v) in display_bars:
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
        f'<option value="{_esc(k)}">{_esc(k)} (${v[0]:,.0f})</option>' for k, v in sorted_subsys
    )

    # LEGO-style Assembly steps (Chapter 10)
    tools_html = "\n".join(f'<div class="hairline-cell mono" style="font-size:12px;">{_md_inline(t)}</div>' for t in assembly_data["tools"])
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

    # IRL Demos 6-milestone tracker (Chapter 11)
    irl_dir = emb / "irl_demos"
    irl_dir.mkdir(parents=True, exist_ok=True)
    irl_videos = sorted(p for p in irl_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".webm"))
    by_stem = {p.stem.lower(): p for p in irl_videos}
    irl_milestones = [
        ("M01 · Day-1 Gantry Stand", "01_day1_gantry_stand", "54.6 V precharge, Boot POST PASS & gantry-tethered stand torque."),
        ("M02 · First Untethered Steps", "02_first_steps_indoor", "First indoor walking steps on folded ONNX locomotion policy."),
        ("M03 · Apartment Co-Existence", "03_apartment_coexistence", "Multi-room A* nav around furniture + 60 GHz clear-glass halt."),
        ("M04 · Live Qwen Bilingual Voice", "04_qwen_bilingual_voice", "Hands-free EN / 中文 / Singlish voice, memory & living AMOLED eyes."),
        ("M05 · Low-Light Activate & Torch", "05_night_activate_torch", "Pitch-dark 'Hitmonlee, Activate', 5 W TIR beam & RGBW halos."),
        ("M06 · Singapore Street Walk", "06_singapore_street_walk", "Outdoor Marina Bay UWB + 360° LiDAR pedestrian follow."),
    ]
    matched_stems: set[str] = set()
    irl_parts: list[str] = []
    for title, stem, desc in irl_milestones:
        vid = by_stem.get(stem.lower())
        if vid is not None:
            matched_stems.add(stem.lower())
            poster = next((irl_dir / f"{vid.stem}{ext}" for ext in (".png", ".jpg", ".jpeg") if (irl_dir / f"{vid.stem}{ext}").exists()), None)
            irl_parts.append(_stage_video(out_p, vid, f"{title} // RECORDED", desc, poster=poster))
        else:
            irl_parts.append(
                '<div class="hairline-cell milestone-empty">'
                f'<div class="kicker">AWAITING IRL BUILD</div>'
                f'<h3 style="margin:6px 0 4px;">{_esc(title)}</h3>'
                f'<p class="muted" style="margin:0 0 10px;font-size:12.5px;">{_esc(desc)}</p>'
                f'<code style="word-break:break-all;font-size:11px;">embodiments/{_esc(rid)}/irl_demos/{_esc(stem)}.mp4</code>'
                "</div>"
            )
    for vid in irl_videos:
        if vid.stem.lower() not in matched_stems:
            poster = next((irl_dir / f"{vid.stem}{ext}" for ext in (".png", ".jpg", ".jpeg") if (irl_dir / f"{vid.stem}{ext}").exists()), None)
            irl_parts.append(_stage_video(out_p, vid, vid.stem.replace("_", " ").upper(), f"Bonus IRL clip · {vid.name}", poster=poster))
    irl_grid_html = "\n".join(irl_parts)

    # CAD parts registry + exploded assembly frames (embedded directly inside Chapter 04)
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
            '<div class="muted" style="font-size:11.5px;margin-top:2px;">Blue = CNC 7075-T6 (.step) · Orange = 13S4P Battery · Green = Jetson/OVP · Bronze = MJF PA12 (.3mf) · Charcoal = TPU + RobStride</div></div>'
            '<div class="btn-row" style="margin:0;">'
            '<button class="btn btn-primary btn-sm" id="expPlayBtn" type="button">Pause</button>'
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

    # Live RL telemetry SVG traces + Out-of-Sample scorecard (embedded directly inside Chapter 05)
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
        f'<summary><span>Out-of-Sample Fresh-Arena Scorecard ({len(oos_rows_html)} unseen arenas)</span><span class="dim">EXPAND ▾</span></summary>'
        '<div class="fold-body" style="padding:0;"><div class="table-wrap" style="margin:0;border:none;">'
        '<table><thead><tr><th>Arena</th><th class="num">Seed</th><th>Mass / μ</th><th class="num">Survived</th>'
        '<th class="num">Dist X</th><th class="num">Max Clr</th><th>Torque / Temp</th><th>Status</th></tr></thead>'
        f'<tbody>{"".join(oos_rows_html)}</tbody></table></div></div></details>'
        if oos_rows_html
        else ""
    )

    # Verified artifact links (NO splintered static HTML doc sub-portals!)
    flight_replay_html = emb / "reports" / "flight_replay_sample.html"
    glb_viewer_html = emb / "reports" / "glb-viewer.html"
    bom_csv_p = emb / "reports" / "order_bom_detailed_sg.csv"
    sourcing_md_p = emb / "reports" / "procurement_master_sourcing_sg_sz.md"
    vision_md_p = root / "docs" / "VISION_AND_ARCHITECTURE.md"
    gpu_guide_p = root / "docs" / "training" / "cloud-gpu-rl-guide.md"
    new_robot_md_p = root / "docs" / "factory" / "new-robot-template.md"

    mark_img_tag = f'<img class="brand-mark" src="{_esc(mark_href)}" alt="{_esc(short_ref)}"/>' if mark_href else ""
    hero_stage_html = (
        f'<div class="hero-visual">'
        f'<img src="{_esc(hero_href)}" alt="{_esc(display_ref)}" class="zoomable"/>'
        f'<div class="hero-caption mono"><span>REF // {_esc(short_ref.upper())}</span><span>1.35 M · 34-DOF · {total_mass:.2f} KG</span></div>'
        f"</div>"
        if hero_href
        else ""
    )

    page_css = """
    .rail-toggle {
      display: inline-flex; align-items: center; justify-content: center;
      width: 28px; height: 26px; padding: 0; font-family: var(--mono); font-size: 12px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      color: var(--ink-2); cursor: pointer; flex-shrink: 0;
    }
    .rail-toggle:hover { color: var(--bronze-hi); border-color: var(--bronze); }

    /* Global Calm / Expanded Mode Switch in Topbar */
    .mode-switch {
      display: inline-flex; border: 1px solid var(--rule-strong); border-radius: var(--radius);
      overflow: hidden; background: var(--surface);
    }
    .mode-btn {
      background: transparent; border: none; border-right: 1px solid var(--rule);
      padding: 4px 9px; font-family: var(--mono); font-size: 10px; font-weight: 600;
      letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink-3); cursor: pointer;
    }
    .mode-btn:last-child { border-right: none; }
    .mode-btn:hover { color: var(--ink); }
    .mode-btn.active { background: var(--bronze-dim); color: var(--bronze-hi); }

    .shell { display: flex; padding-top: var(--nav-h); min-height: 100vh; }

    /* Fixed Left Chapter Rail (Collapsible on Desktop & Mobile!) */
    .sidebar {
      position: fixed; top: var(--nav-h); left: 0; bottom: 0; width: var(--side-w);
      background: var(--bg); border-right: 1px solid var(--rule);
      overflow-y: auto; padding: 14px 0 28px; z-index: 50;
      transition: transform 0.16s ease;
    }
    body.rail-collapsed .sidebar { transform: translateX(-100%); }
    .side-group {
      font-family: var(--mono); font-size: 9.5px; letter-spacing: 0.14em; text-transform: uppercase;
      color: var(--ink-3); padding: 16px 18px 6px;
    }
    .side-group:first-child { padding-top: 2px; }
    .nav-item {
      display: flex; align-items: center; gap: 10px;
      padding: 7px 18px; color: var(--ink-2);
      font-size: 12.5px; font-weight: 500;
      border-left: 2px solid transparent; transition: color 0.1s, background 0.1s;
    }
    .nav-item:hover { background: var(--surface); color: var(--ink); text-decoration: none; }
    .nav-item.active {
      background: var(--surface); color: var(--ink);
      border-left-color: var(--bronze);
    }
    .nav-num { font-family: var(--mono); font-size: 10.5px; color: var(--ink-3); min-width: 18px; }
    .nav-item.active .nav-num { color: var(--bronze); font-weight: 600; }
    .rail-foot {
      margin: 22px 18px 0; padding-top: 12px; border-top: 1px solid var(--rule);
      font-family: var(--mono); font-size: 10px; color: var(--ink-3); letter-spacing: 0.05em;
    }

    /* Main Editorial Canvas (centers smoothly when sidebar collapses!) */
    .main {
      margin-left: var(--side-w); flex: 1; padding: 34px 48px 72px;
      max-width: calc(1140px + var(--side-w)); transition: margin-left 0.16s ease;
    }
    body.rail-collapsed .main { margin-left: auto; margin-right: auto; max-width: 1140px; }
    .chapter { display: none; }
    .chapter.active { display: block; animation: chIn 0.12s ease; }
    @keyframes chIn { from { opacity: 0; transform: translateY(3px); } to { opacity: 1; transform: translateY(0); } }

    /* Asymmetric Editorial Hero (Chapter 01) */
    .hero-split {
      display: grid; grid-template-columns: minmax(0, 1.38fr) minmax(240px, 0.82fr);
      gap: 28px; align-items: stretch; margin-bottom: 24px;
    }
    .hero-copy { display: flex; flex-direction: column; justify-content: center; }
    .hero-visual {
      position: relative; background: var(--bg); border: 1px solid var(--rule);
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      overflow: hidden; min-height: 330px;
    }
    .hero-visual img {
      width: 100%; max-height: 365px; object-fit: contain; display: block; cursor: zoom-in;
      padding: 14px 12px 18px;
    }
    .hero-caption {
      width: 100%; border-top: 1px solid var(--rule); background: var(--surface);
      padding: 7px 12px; font-size: 10px; letter-spacing: 0.08em; color: var(--ink-3);
      display: flex; justify-content: space-between;
    }

    /* Roadmap Execution Timeline Rows */
    .queue-row {
      display: grid; grid-template-columns: 56px 1fr;
      border: 1px solid var(--rule); background: var(--surface); margin-bottom: 10px;
    }
    .queue-idx {
      background: var(--bg); border-right: 1px solid var(--rule);
      display: flex; flex-direction: column; align-items: center; justify-content: flex-start;
      padding-top: 14px; font-family: var(--mono); font-size: 13px; font-weight: 600; color: var(--bronze);
    }
    .queue-body { padding: 14px 16px; min-width: 0; }
    .queue-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
    .queue-head h3 { margin: 0; font-size: 14px; }
    .queue-meta { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; border-top: 1px solid var(--rule); padding-top: 9px; margin: 10px 0 6px; }
    @media (max-width: 720px) { .queue-meta { grid-template-columns: 1fr; } }
    .queue-meta > div { font-size: 12px; color: var(--ink-2); }

    /* Keycap Matrix (Chapter 06 — exact 4x4 Teenage Engineering hardware grid, 0 orphans) */
    .keycap-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1px; background: var(--rule); border: 1px solid var(--rule); margin: 12px 0; }
    @media (max-width: 960px) { .keycap-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    .tag-row { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 5px; }
    .keycap-item { background: var(--surface); padding: 9px 12px; display: flex; align-items: center; gap: 10px; }
    kbd {
      display: inline-flex; align-items: center; justify-content: center; min-width: 34px; height: 24px;
      padding: 0 7px; font-family: var(--mono); font-size: 11px; font-weight: 600;
      color: var(--ink); background: var(--bg); border: 1px solid var(--rule-strong);
      border-bottom: 2px solid var(--bronze); border-radius: var(--radius); flex-shrink: 0;
    }
    .keycap-item span { font-size: 12px; color: var(--ink-2); }

    /* Cost Bars (Chapter 09) */
    .bar-row { margin-bottom: 9px; }
    .bar-head { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px; gap: 8px; }
    .bar-track { height: 4px; background: var(--surface-3); overflow: hidden; }
    .bar-fill { height: 100%; background: var(--bronze); }

    /* LEGO Assembly Steps (Chapter 10) */
    .asm-progress { display: flex; align-items: center; gap: 14px; border: 1px solid var(--rule); background: var(--surface); padding: 10px 14px; margin: 12px 0 16px; }
    .asm-progress .bar-track { flex: 1; height: 5px; }
    .lego-row {
      display: grid; grid-template-columns: 94px 1fr 164px;
      border: 1px solid var(--rule); background: var(--surface); margin-bottom: 10px; align-items: stretch;
    }
    .lego-row.completed { opacity: 0.62; border-color: rgba(47, 209, 128, 0.45); }
    .lego-check {
      background: var(--bg); border-right: 1px solid var(--rule);
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
      font-size: 10.5px; color: var(--bronze); cursor: pointer; padding: 10px 6px;
    }
    .lego-check input {
      appearance: none; -webkit-appearance: none; width: 16px; height: 16px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      cursor: pointer; position: relative; transition: border-color 0.12s, background 0.12s;
    }
    .lego-check input:hover { border-color: var(--bronze); }
    .lego-check input:checked { background: var(--sig-ok); border-color: var(--sig-ok); }
    .lego-check input:checked::after {
      content: ""; position: absolute; left: 4px; top: 1px; width: 5px; height: 9px;
      border: solid #070708; border-width: 0 2px 2px 0; transform: rotate(45deg);
    }
    .lego-body { padding: 13px 16px; }
    .lego-body h3 { margin: 0 0 4px; font-size: 13.5px; }
    .lego-body p { margin: 0; font-size: 12.5px; }
    .step-thumb {
      width: 100%; height: 100%; min-height: 102px; max-height: 128px;
      object-fit: contain; background: var(--bg); padding: 6px;
      border-left: 1px solid var(--rule); display: block; cursor: zoom-in;
    }

    /* Exploded Assembly Player (Chapter 04 inline) */
    .exp-box { background: var(--surface); border: 1px solid var(--rule); padding: 14px 16px; margin: 16px 0; }
    .exp-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 12px; }
    .exp-stage { background: #FFFFFF; border: 1px solid var(--rule); text-align: center; }
    .exp-stage img { max-width: 100%; max-height: 460px; display: inline-block; vertical-align: middle; cursor: zoom-in; }
    .exp-controls { display: flex; align-items: center; gap: 12px; margin-top: 10px; }
    .exp-controls input[type=range] { flex: 1; accent-color: var(--bronze); cursor: pointer; }

    /* Robotics 101 Curriculum Cards & Offline Math Typesetting (Chapter 13) */
    .mod-card { border: 1px solid var(--rule); background: var(--surface); margin-bottom: 12px; }
    .mod-card.completed { border-color: rgba(47, 209, 128, 0.45); }
    .mod-card.completed .mod-head-body { opacity: 0.72; }
    .mod-top { display: grid; grid-template-columns: 78px 1fr; align-items: stretch; }
    .mod-check {
      background: var(--bg); border-right: 1px solid var(--rule);
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
      font-size: 10.5px; color: var(--bronze); cursor: pointer; padding: 12px 6px;
    }
    .mod-check input {
      appearance: none; -webkit-appearance: none; width: 16px; height: 16px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      cursor: pointer; position: relative;
    }
    .mod-check input:hover { border-color: var(--bronze); }
    .mod-check input:checked { background: var(--sig-ok); border-color: var(--sig-ok); }
    .mod-check input:checked::after {
      content: ""; position: absolute; left: 4px; top: 1px; width: 5px; height: 9px;
      border: solid #070708; border-width: 0 2px 2px 0; transform: rotate(45deg);
    }
    .mod-head-body { padding: 14px 16px; min-width: 0; }
    .mod-cat {
      display: inline-block; padding: 2px 7px; font-family: var(--mono); font-size: 9.5px; font-weight: 600;
      letter-spacing: 0.10em; text-transform: uppercase;
      color: var(--bronze-hi); background: var(--bronze-dim); border: 1px solid var(--bronze);
      border-radius: var(--radius); white-space: nowrap;
    }
    .eq-box {
      display: flex; align-items: center; justify-content: space-between; gap: 14px;
      background: var(--bg); border: 1px solid var(--rule); border-left: 2px solid var(--bronze);
      padding: 9px 14px; overflow-x: auto;
    }
    .eq-math {
      font-family: "Cambria Math", "STIX Two Math", Georgia, "Times New Roman", serif;
      font-size: 14.5px; color: var(--ink); letter-spacing: 0.015em; white-space: nowrap;
    }
    .eq-math b { font-style: normal; font-weight: 700; color: var(--bronze-hi); }
    .eq-num { font-family: var(--mono); font-size: 10.5px; color: var(--ink-3); flex-shrink: 0; }
    .ext-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 6px; }
    @media (max-width: 760px) { .ext-grid { grid-template-columns: 1fr; } .mod-top { grid-template-columns: 1fr; } .mod-check { border-right: none; border-bottom: 1px solid var(--rule); flex-direction: row; } }
    .ext-card {
      display: flex; flex-direction: column; gap: 3px; padding: 9px 12px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      text-decoration: none; transition: border-color 0.12s, background 0.12s;
    }
    .ext-card:hover { border-color: var(--bronze); background: var(--surface-2); text-decoration: none; }
    .ext-card strong { font-size: 12px; color: var(--ink); font-weight: 500; }
    .code-link {
      font-family: var(--mono); font-size: 11.5px; padding: 3px 8px;
      background: var(--surface); border: 1px solid var(--rule-strong); border-radius: var(--radius);
      color: var(--bronze-hi); text-decoration: none;
    }
    .code-link:hover { border-color: var(--bronze); color: var(--ink); text-decoration: none; }

    /* Chapter 05 Layer Jump Strip */
    .layer-strip { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 18px; }

    /* Filter Chips */
    .chip-group { display: inline-flex; border: 1px solid var(--rule-strong); }
    .chip-btn {
      background: var(--surface); color: var(--ink-2); border: none; border-right: 1px solid var(--rule);
      padding: 5px 10px; font-family: var(--mono); font-size: 10.5px; letter-spacing: 0.06em; text-transform: uppercase; cursor: pointer;
    }
    .chip-btn:last-child { border-right: none; }
    .chip-btn.active { background: var(--bronze-dim); color: var(--bronze-hi); }

    .svg-frame { border: 1px solid var(--rule); background: var(--bg); margin: 14px 0; overflow: hidden; }
    .svg-frame svg { width: 100%; height: auto; display: block; }
    .milestone-empty { border-style: dashed !important; background: var(--bg) !important; }

    .pager {
      display: flex; justify-content: space-between; gap: 12px;
      margin-top: 44px; padding-top: 18px; border-top: 1px solid var(--rule);
    }

    @media (max-width: 960px) {
      .sidebar { transform: translateX(-100%); }
      .sidebar.open { transform: translateX(0); }
      .main { margin-left: 0; padding: 24px 18px 64px; }
      .hero-split { grid-template-columns: 1fr; }
      .lego-row { grid-template-columns: 1fr; }
      .lego-check { border-right: none; border-bottom: 1px solid var(--rule); flex-direction: row; }
      .step-thumb { border-left: none; border-top: 1px solid var(--rule); }
      .brand-sep, .brand-ref, .topbar-telemetry { display: none; }
    }
    @media (max-width: 560px) {
      .topbar-right .hide-xs { display: none; }
    }
    """

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>Pokebot Factory — 151-Robot Production Factory Hub ({_esc(short_ref)})</title>
  <link rel="icon" type="image/png" href="{_esc(favicon_uri)}"/>
  <style>{OBSIDIAN_CORE_CSS}{page_css}</style>
</head>
<body>
  <header class="topbar">
    <div style="display:flex;align-items:center;gap:10px;min-width:0;">
      <button class="rail-toggle" id="menuToggle" type="button" title="Toggle chapter sidebar ([)">«</button>
      <a class="brand" href="#intro" data-nav="intro">
        {mark_img_tag}
        <span class="brand-title">POKEBOT FACTORY</span>
        <span class="brand-sep"></span>
        <span class="brand-ref">151-ROBOT PLATFORM // REF: {_esc(short_ref.upper())}</span>
      </a>
    </div>
    <div class="topbar-right">
      <div class="topbar-telemetry">
        <span class="sig sig-ok">PLAYTEST {_esc(playtest_score)}</span>
        <span class="sig sig-bronze">CAPS {caps_live}/{caps_total}</span>
      </div>
      <div class="mode-switch" role="group" aria-label="View density mode">
        <button type="button" class="mode-btn active" id="modeCalm" data-density="calm">Calm</button>
        <button type="button" class="mode-btn" id="modeExpanded" data-density="expanded">Expanded</button>
      </div>
      <a class="btn btn-sm hide-xs" href="#roadmap" data-nav="roadmap">Roadmap →</a>
      <a class="btn btn-sm btn-primary" href="#sandbox" data-nav="sandbox">Sandbox</a>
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

      <div class="side-group">Test &amp; Interact</div>
      <a class="nav-item" href="#arenas" data-nav="arenas"><span class="nav-num">06</span>Training Arenas</a>
      <a class="nav-item" href="#sandbox" data-nav="sandbox"><span class="nav-num">07</span>Sandbox Arena</a>
      <a class="nav-item" href="#interfaces" data-nav="interfaces"><span class="nav-num">08</span>Interfaces</a>

      <div class="side-group">Procure &amp; Build IRL</div>
      <a class="nav-item" href="#bom" data-nav="bom"><span class="nav-num">09</span>BOM &amp; Procurement</a>
      <a class="nav-item" href="#assembly" data-nav="assembly"><span class="nav-num">10</span>Assembly Guide</a>
      <a class="nav-item" href="#setup" data-nav="setup"><span class="nav-num">11</span>Setup Guide</a>
      <a class="nav-item" href="#irl-demos" data-nav="irl-demos"><span class="nav-num">12</span>IRL Demos</a>

      <div class="side-group">Learn</div>
      <a class="nav-item" href="#robotics-101" data-nav="robotics-101"><span class="nav-num">13</span>Robotics 101</a>

      <div class="rail-foot">KEYS: ← / → CHAPTERS<br/>[ TOGGLE RAIL · CLICK TO ZOOM</div>
    </nav>

    <main class="main">
      <!-- ==================== 01 INTRODUCTION ==================== -->
      <section class="chapter active" id="chapter-intro">
        <div class="hero-split">
          <div class="hero-copy">
            <div class="kicker kicker-bronze">01 // GENERAL POKEBOT PLATFORM</div>
            <h1>151-Robot Production Factory Hub</h1>
            <p class="lead">
              Modular hardware, CAD, simulation, RL, and 5-Layer OS factory for building real, companion-grade
              humanoid robots under <strong>$20,000 USD</strong> — demonstrated end-to-end via flagship
              <strong>{_esc(display_ref)}</strong>.
            </p>
            <div class="btn-row" style="margin-top:4px;">
              <a class="btn btn-primary" href="#roadmap" data-nav="roadmap">02 · What's Next →</a>
              <a class="btn" href="#sandbox" data-nav="sandbox">07 · Launch Sandbox</a>
              {_link_btn(out_p, vision_md_p, "Vision Spec (MD)")}
              {_link_btn(out_p, new_robot_md_p, "151-Robot Template")}
            </div>
          </div>
          {hero_stage_html}
        </div>

        <div class="hairline-grid cols-5">
          <div class="hairline-cell"><div class="stat-k">Flagship</div><div class="stat-v">{_esc(short_ref)}</div><div class="stat-s">1.35 m · 34-DOF</div></div>
          <div class="hairline-cell"><div class="stat-k">Built Mass</div><div class="stat-v">{total_mass:.2f} kg</div><div class="stat-s">±2% CAD ↔ Sim</div></div>
          <div class="hairline-cell"><div class="stat-k">Base BOM</div><div class="stat-v">${base_cost:,.0f}</div><div class="stat-s">${allin_cost:,.0f} SG All-In</div></div>
          <div class="hairline-cell"><div class="stat-k">OS Playtest</div><div class="stat-v" style="color:var(--sig-ok)">{_esc(playtest_score)}</div><div class="stat-s">4/4 Challengers PASS</div></div>
          <div class="hairline-cell"><div class="stat-k">ONNX Edge</div><div class="stat-v">{walk_ms:.3f} ms</div><div class="stat-s">500 Hz RT Spine</div></div>
        </div>

        <h2><span><span class="h2-idx">01.1</span>Platform Principles</span><span class="kicker">PURPOSE · MOTIVATION · FUTURE-PROOFING</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">OBJECTIVE</div>
            <h3 style="margin-top:4px;">Apartment Companion → General Physical Intelligence</h3>
            <p class="muted" style="margin:0;">One reusable <code>#001..#151</code> factory producing safe household humanoids that converse in EN/中文/Singlish, execute programmed &amp; athletic actions, and upgrade cleanly toward autonomous VLA/VLM intelligence.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">MODULAR UPGRADE PATH</div>
            <h3 style="margin-top:4px;">Level Up Without Rebuilding the Body</h3>
            <p class="muted" style="margin:0;">V1.0 ships with full 360° optics/LiDAR/mmWave/tactile hardware, 5 reserved internal bays (<code>E1–E5</code>), and fail-closed capability flags in <code>spec/capabilities.json</code> ready to flip on as hardware &amp; GPUs arrive.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">UNDER $20K ECONOMICS</div>
            <h3 style="margin-top:4px;">Commodity QDD + Edge Compute + Open Weights</h3>
            <p class="muted" style="margin:0;">RobStride QDD actuators, Jetson Orin NX, JLCCNC 7075-T6 spines, and open Qwen/VLA weights deliver frontier hardware capability while teaching every layer from CNC tolerances to CAN-FD and RL.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">THE QUALITY GATE</div>
            <h3 style="margin-top:4px;">Nintendo Finish · Hex-Key Buildable</h3>
            <p class="muted" style="margin:0;">Every part passes Cycles studio audits, <code>4g</code> FEA (<code>SF ≥ 2.0</code>), zero-collision ROM sweeps, and automated 3D hex-key workbench assembly playtests before a single CNC order is placed.</p>
          </div>
        </div>

        <div class="stage-grid">
          {_stage_img(out_p, emb / "renders" / "sheet1_hero_turnaround.png", "FIG 01.A // STUDIO TURNAROUND", "Cycles 4-view locked to 2D concept silhouette", contain=True)}
          {_stage_img(out_p, emb / "renders" / "sheet3_engineering_closeups.png", "FIG 01.B // INTERNAL 7075-T6 SKELETON", "Hollow aluminum spines, closed-chain ankles, visor optics", contain=True)}
        </div>

        <details class="spec-fold">
          <summary><span class="fold-title">01.2 // 5-Layer Humanoid OS Summary Table</span><span class="dim">L0–L4 RATES &amp; PACKAGES</span></summary>
          <div class="fold-body" style="padding:0;">
            <div class="table-wrap" style="margin:0;border:none;">
              <table>
                <thead><tr><th>Layer</th><th>Rate</th><th>Responsibility</th><th>Package</th><th>Status</th></tr></thead>
                <tbody>
                  <tr><td><strong>L4 · Brain &amp; Memory</strong></td><td class="mono">0.2–2 Hz</td><td>Async Local Qwen 2.5 / Cloud VLM · 3-Pillar SQLite Memory · Free Will</td><td><code>pokebot.cognition</code></td><td><span class="sig sig-ok">LIVE · QWEN READY</span></td></tr>
                  <tr><td><strong>L3 · VLA Manipulation</strong></td><td class="mono">5–20 Hz</td><td>OpenPI / GR00T Action Chunking · Right-Wrist Cam · LeRobot v2.1</td><td><code>pokebot.cognition</code></td><td><span class="sig sig-arm">SIM VERIFIED</span></td></tr>
                  <tr><td><strong>L2 · Autonomy &amp; Safety</strong></td><td class="mono">10–30 Hz</td><td>Priority BT · Sense-Stimulus Matrix · 2D A* Nav · 60 GHz Glass Halt</td><td><code>pokebot.autonomy</code></td><td><span class="sig sig-ok">LIVE ({_esc(playtest_score)})</span></td></tr>
                  <tr><td><strong>L1 · Whole-Body Control</strong></td><td class="mono">50–500 Hz</td><td>Zero-<code>qpos</code> Estimator · Folded ONNX ({walk_ms:.3f} ms) · 7 Actions</td><td><code>pokebot.control</code></td><td><span class="sig sig-ok">LIVE · GPU ARMED</span></td></tr>
                  <tr><td><strong>L0 · Hardware Spine</strong></td><td class="mono">500 Hz RT</td><td>RobStride CAN-FD MIT · 12× DXL · JBD 200A BMS · STM32 Watchdog</td><td><code>pokebot.hal</code></td><td><span class="sig sig-ok">MUJOCO · CAN ARMED</span></td></tr>
                </tbody>
              </table>
            </div>
          </div>
        </details>
      </section>

      <!-- ==================== 02 ROADMAP ==================== -->
      <section class="chapter" id="chapter-roadmap">
        <div class="kicker kicker-bronze">02 // EXECUTION &amp; MISSION CONTROL</div>
        <h1>Master Roadmap — Done Until Now &amp; What's Next</h1>
        <p class="lead">
          All laptop-doable engineering is complete: physical CAD ({total_cad_parts} parts), SG/SZ BOM ({len(bom_rows)} lines), full 5-Layer OS, and local Qwen 2.5 are built and verified. Pick any unblocked next track below.
        </p>

        <h2><span><span class="h2-idx">02.1</span>Completed Until Now (Zero → Today)</span><span class="sig sig-ok">8 / 8 FOUNDATIONAL PHASES DONE</span></h2>
        <div class="hairline-grid cols-4">
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">01 // ZERO → CONCEPT</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">Blank Slate → Locked 4-View Master</h3>
            <p class="muted" style="margin:0;font-size:12px;">Started from a 2D sprite; engineered a custom satin cocoa-bronze metallic industrial design with 1:1 4-view orthographic lock (<code>IoU 0.920</code>), zero mouth &amp; glowing U-eyes.</p>
          </div>
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">02 // SCULPT → CAD</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">34-DOF Parametric CNC Skeleton</h3>
            <p class="muted" style="margin:0;font-size:12px;">Cleaned multi-view 3D sculpt + <code>build123d</code> hollow 7075-T6 spines, closed-chain rear ankle pushrods, active 3-finger hands, TPU bellows, precision claw sockets &amp; <code>4g</code> FEA.</p>
          </div>
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">03 // DFM + BOM (H0)</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">Buildability, Playtest &amp; SG Supply Chain</h3>
            <p class="muted" style="margin:0;font-size:12px;">{step_ready}/66 FreeCAD STEPs, 54 3MFs, 50/50 zero-collision ROM, 3D hex-key workbench playtest (20 s battery swap), 360° World-I/O &amp; {len(bom_rows)}-line SG/SZ BOM (${base_cost:,.0f}).</p>
          </div>
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">04 // DIGITAL TWIN</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">Sim-to-Real Twin &amp; 7 Bilingual Actions</h3>
            <p class="muted" style="margin:0;font-size:12px;">±0.0% mass parity MuJoCo MJCF + Isaac USD, 60 FPS LODs, 7 EN/中文 Programmed Actions, pitch-dark Activate video, living AMOLED eyes &amp; 7 PBR/Cycles arenas.</p>
          </div>
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">05 // CP2-FW + ONNX</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">9 Un-Cheated RL Envs &amp; Edge ONNX</h3>
            <p class="muted" style="margin:0;font-size:12px;">True elevation stairs, jumps, dojo bag, fall get-up &amp; Siuuu envs; graph-folded ONNX ({walk_ms:.3f} ms) &amp; portable RTX 4090 / A100 Cloud GPU training pack.</p>
          </div>
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">06 // CP3–CP4 NAV</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">Zero-qpos State, BT &amp; Apartment A*</h3>
            <p class="muted" style="margin:0;font-size:12px;">Dual-IMU + 8× FSR estimator, Priority BT, multi-room SG apartment 2D A* routing (<code>0.03 m</code> CTE), 60 GHz clear-glass balcony halt &amp; private room geofences.</p>
          </div>
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">07 // CP5–CP6 BRAIN</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">VLA Bridge, Local Qwen 2.5 &amp; Memory</h3>
            <p class="muted" style="margin:0;font-size:12px;">OpenPI/GR00T chunking, live wrist-cam inspector, LeRobot v2.1 recorder, async local Ollama <code>qwen2.5:3b</code>, 3-pillar SQLite memory &amp; &lt;30 ms EN/中文 barge-in.</p>
          </div>
          <div class="hairline-cell">
            <div style="display:flex;justify-content:space-between;align-items:center;"><span class="kicker">08 // CP7–CP8 OS</span><span class="sig sig-ok">DONE</span></div>
            <h3 style="margin:6px 0 4px;">500 Hz RT OS, Cockpit &amp; Obsidian Hub</h3>
            <p class="muted" style="margin:0;font-size:12px;">500 Hz RT isolation (&lt;5 ms jitter), CAN-FD/DXL/BMS wire codecs, PIN-gated Web Cockpit, signed OTA, {_esc(playtest_score)} Playtest, 8/8 Challengers &amp; unified <code>src/pokebot/</code>.</p>
          </div>
        </div>

        <h2><span><span class="h2-idx">02.2</span>Next Action Queue</span><span class="kicker">PRIORITIZED SELF-SERVE EXECUTION</span></h2>

        <div class="queue-row">
          <div class="queue-idx">01</div>
          <div class="queue-body">
            <div class="queue-head">
              <h3>Talk Live to Hitmonlee with Local Qwen 2.5 in the 3D Sandbox Arena</h3>
              <span class="sig sig-ok">UNBLOCKED TODAY · FREE · 10 MIN</span>
            </div>
            <div class="queue-meta">
              <div><strong>Depends on:</strong> Ollama + <code>qwen2.5:3b</code> (already installed)</div>
              <div><strong>Exit Criteria:</strong> HUD reads <code>QWEN_LOCAL (Ollama)</code>, 50 Hz loop stays smooth, A* walks to Desk, Bathroom geofence refuses.</div>
            </div>
            <pre><code>conda activate pokebot
pokebot sandbox --arena sg_apartment --qwen</code></pre>
          </div>
        </div>

        <div class="queue-row">
          <div class="queue-idx">02</div>
          <div class="queue-body">
            <div class="queue-head">
              <h3>Launch the Authenticated Companion Web Cockpit (Second Terminal)</h3>
              <span class="sig sig-ok">UNBLOCKED TODAY · PARALLEL WITH #01</span>
            </div>
            <div class="queue-meta">
              <div><strong>Depends on:</strong> Separate PowerShell tab (non-blocking foreground server)</div>
              <div><strong>Exit Criteria:</strong> <code>http://127.0.0.1:8765</code> authenticates Owner PIN, 10 Hz SSE + 360° radar live, toggle <code>l4_local_vlm_gguf</code>.</div>
            </div>
            <pre><code>conda activate pokebot
pokebot app --port 8765</code></pre>
          </div>
        </div>

        <div class="queue-row">
          <div class="queue-idx">03</div>
          <div class="queue-body">
            <div class="queue-head">
              <h3>Train Athletic RL Skills on Cloud GPU (RunPod / Lambda RTX 4090 or A100)</h3>
              <span class="sig sig-arm">PARALLEL WITH #04 · ~$15–$40 · 2–6 HRS</span>
            </div>
            <div class="queue-meta">
              <div><strong>Depends on:</strong> Cloud GPU rental (zero physical hardware required)</div>
              <div><strong>Exit Criteria:</strong> Folded <code>.onnx</code> policies pass natural walk, 90° stairs, jumps &amp; get-up; flip <code>l1_gpu_athletic_rl_policies: true</code>.</div>
            </div>
            <pre><code># 1. Export portable Cloud GPU zip on laptop
conda activate pokebot
python entrypoints/export_gpu_training_pack.py --robot {_esc(rid)}

# 2. Train all athletic RL skills on Cloud RTX 4090 / A100
python tools/gpu_train_cp2.py --skill all --n-envs 32 --steps 3000000 --device cuda</code></pre>
          </div>
        </div>

        <div class="queue-row">
          <div class="queue-idx">04</div>
          <div class="queue-body">
            <div class="queue-head">
              <h3>Hardware Stage H1 Bench Rig ($755) → Full SG / Shenzhen BOM Order</h3>
              <span class="sig sig-arm">${base_cost:,.0f} BASE / ${allin_cost:,.0f} SG ALL-IN · 2–4 WKS</span>
            </div>
            <div class="queue-meta">
              <div><strong>Depends on:</strong> Zero blockers — {total_cad_parts} CAD parts ({step_ready} STEP) &amp; {len(bom_rows)} BOM lines frozen</div>
              <div><strong>Exit Criteria:</strong> H1 passes single RS-04 CAN-FD bench spin test; H2 receives all {len(bom_rows)} BOM lines &amp; {step_ready} CNC parts in SG.</div>
            </div>
            <div class="btn-row" style="margin:8px 0 0;">
              <a class="btn btn-sm btn-primary" href="#bom" data-nav="bom">09 · Open BOM</a>
              {_link_btn(out_p, bom_csv_p, "SG BOM CSV", small=True)}
              {_link_btn(out_p, sourcing_md_p, "EN + 中文 Sourcing Playbook", small=True)}
            </div>
          </div>
        </div>

        <div class="queue-row">
          <div class="queue-idx">05</div>
          <div class="queue-body">
            <div class="queue-head">
              <h3>Workbench Assembly &amp; Day-1 Overhead Gantry Bring-Up</h3>
              <span class="sig">BLOCKED ON #04 (H2 DELIVERY) · WEEKEND BUILD</span>
            </div>
            <div class="queue-meta">
              <div><strong>Depends on:</strong> Step #04 H2 hardware arrival + 4040 overhead gantry built</div>
              <div><strong>Exit Criteria:</strong> All 6 steps checked off in Chapter 10, Chapter 11 Setup &amp; <code>pokebot bench</code> pass 34 joints/IMU/FSRs, first IRL MP4 added to Chapter 12.</div>
            </div>
            <pre><code>conda activate pokebot
pokebot bench --robot {_esc(rid)}</code></pre>
          </div>
        </div>

        <h2><span><span class="h2-idx">02.3</span>Parallel Master Tracks</span><span class="kicker">SOFTWARE (CP1–CP8) VS HARDWARE (H0–H4)</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell" style="padding:0;">
            <table>
              <thead><tr><th>Software</th><th>Milestone</th><th>State</th></tr></thead>
              <tbody>
                <tr><td class="mono">CP1</td><td>CAD Visual Lock, DFM, Workbench Playtest &amp; 7 Actions</td><td><span class="sig sig-ok">DONE</span></td></tr>
                <tr><td class="mono">CP2-FW</td><td>9 Un-Cheated RL Envs, Folded ONNX &amp; GPU Pack</td><td><span class="sig sig-ok">DONE</span></td></tr>
                <tr><td class="mono">CP2-GPU</td><td>Natural Walk, 90° Stairs, Jumps, Dojo Bag, Siuuu</td><td><span class="sig sig-arm">NEXT (GPU)</span></td></tr>
                <tr><td class="mono">CP3–CP4</td><td>360° World-I/O, BT, SG Apartment A* &amp; Glass Halt</td><td><span class="sig sig-ok">DONE</span></td></tr>
                <tr><td class="mono">CP5–CP6</td><td>VLA Bridge, Wrist-Cam, Local Qwen 2.5 &amp; SQLite Memory</td><td><span class="sig sig-ok">QWEN READY</span></td></tr>
                <tr><td class="mono">CP7–CP8</td><td>500 Hz RT OS, Signed OTA, Web Cockpit &amp; Sim-to-Real</td><td><span class="sig sig-ok">OS DONE</span></td></tr>
              </tbody>
            </table>
          </div>
          <div class="hairline-cell" style="padding:0;">
            <table>
              <thead><tr><th>Hardware</th><th>Milestone</th><th>State</th></tr></thead>
              <tbody>
                <tr><td class="mono">H0</td><td>Digital Twin Frozen ({total_cad_parts} Parts · {step_ready} STEP · SG BOM)</td><td><span class="sig sig-ok">DONE</span></td></tr>
                <tr><td class="mono">H1</td><td>4040 Overhead Gantry + Single RS-04 CAN-FD Bench Rig</td><td><span class="sig sig-arm">NEXT ($755)</span></td></tr>
                <tr><td class="mono">H2</td><td>Full Procurement (RobStride, JLCCNC, MJF PA12, 13S4P)</td><td><span class="sig">QUEUED</span></td></tr>
                <tr><td class="mono">H3</td><td>Hex-Key Assembly, Boot POST &amp; Gantry Stand (V1.0)</td><td><span class="sig">QUEUED</span></td></tr>
                <tr><td class="mono">H4</td><td>Apartment Co-Existence, Living Eyes, 5G &amp; Street Walk</td><td><span class="sig">QUEUED</span></td></tr>
                <tr><td class="mono">V2 / V3</td><td>Expansion Bays E1–E5 (Thor, Local VLA) + Fleet #001..#151</td><td><span class="sig">RESERVED</span></td></tr>
              </tbody>
            </table>
          </div>
        </div>

        <details class="spec-fold">
          <summary><span class="fold-title">02.4 // Capability Switchboard (spec/capabilities.json)</span><span class="dim">{caps_live}/{caps_total} LIVE · FILTERABLE</span></summary>
          <div class="fold-body">
            <div class="filter-bar" style="margin-top:0;">
              <div class="chip-group" id="capFilters">
                <button type="button" class="chip-btn active" data-cap-filter="all">All ({caps_total})</button>
                <button type="button" class="chip-btn" data-cap-filter="live">Live ({caps_live})</button>
                <button type="button" class="chip-btn" data-cap-filter="armed">Armed ({caps_total - caps_live})</button>
              </div>
              <span class="dim mono" style="font-size:11px;">All unbuilt hardware, GPU &amp; cloud flags remain strictly fail-closed (false).</span>
            </div>
            <div class="table-wrap" style="margin-bottom:0;">
              <table id="capTable">
                <thead><tr><th>Flag</th><th>State</th><th>Requires</th><th>Description</th></tr></thead>
                <tbody>{caps_table_body}</tbody>
              </table>
            </div>
          </div>
        </details>
      </section>

      <!-- ==================== 03 ARCHITECTURE & CLI ==================== -->
      <section class="chapter" id="chapter-architecture">
        <div class="kicker kicker-bronze">03 // SYSTEM ARCHITECTURE &amp; COMMAND SURFACE</div>
        <h1>Complete Architecture &amp; Command Reference</h1>
        <p class="lead">
          One unified stack from 7075-T6 mechanical spines and 500 Hz CAN-FD motor loops up to autonomous navigation, VLA manipulation, and async Qwen 2.5 cognition.
        </p>

        <h2><span><span class="h2-idx">03.1</span>5-Layer OS Schematic</span><span class="kicker">STRICT ZERO-CYCLE IMPORT DAG</span></h2>
        {_architecture_svg()}

        <h2><span><span class="h2-idx">03.2</span>Hardware Topology &amp; Mass Parity</span><span class="kicker">V1.0 → V3.0 FUTURE-PROOFING</span></h2>
        <div class="stage-grid">
          {_stage_img(out_p, emb / "reports" / "sheet7_world_interaction_io.png", "FIG 03.A // SHEET 7 WORLD-I/O TOPOLOGY", "6 cams, 4D LiDAR, 2× 60 GHz radar, FLIR LWIR, tactile fingertips, 8× FSR, 5-rail DC-DC", contain=True)}
          {_stage_img(out_p, emb / "renders" / "weight_load_distribution.png", "FIG 03.B // STRUCTURAL MASS & 4G FEA", f"{total_mass:.2f} kg · SF >= 2.0 across 7075-T6 spines, hip yokes & ankle pushrods", contain=True)}
        </div>

        <details class="spec-fold">
          <summary><span class="fold-title">03.3 // Package Tree (src/pokebot/) &amp; Reserved Expansion Bays (E1–E5)</span><span class="dim">10 SUBPACKAGES · 5 BAYS</span></summary>
          <div class="fold-body">
            <pre class="tree-pre" style="margin-top:0;"><code>src/pokebot/
├── common/         # Layer 0-Base: paths, os_config, capabilities.json, EventBus (0 upward imports)
├── factory/        # Pure Standalone 151-Robot CAD/Render/DFM/Export Pillar (only imports common)
├── hal/            # Layer 0: RobotHAL, MuJoCoHAL, RobStride CAN-FD, DXL/JBD/STM32 codecs, Wi-Fi/5G
├── hri/            # Voice wake, echo-gated audio, bilingual dialogue, RGBW/torch, living eyes, OLED QR
├── control/        # Layer 1: Zero-qpos State Estimator, Folded ONNX Runner, 500 Hz Blender, 7 Actions
├── autonomy/       # Layer 2: Vision Health, World I/O, Sensor Fusion, Stimulus Matrix, Priority BT, A* Nav
├── cognition/      # Layer 3+4: OpenPI/GR00T VLA, Wrist-Cam Inspector, LeRobot v2.1, Qwen/Cloud VLM, SQLite
├── sim/            # Digital Twin: Live Sandbox Arena, SG Apartment &amp; Photoreal Arenas, CP2 RL &amp; Audits
├── interfaces/     # Obsidian Spec v3: Companion Web Cockpit, Central Hub &amp; Standalone Tools
└── os/             # Runtime Spine: 500 Hz Scheduler, Flight Logger/Replay, Signed OTA, Playtest &amp; CLI</code></pre>
            <div class="table-wrap" style="margin-bottom:0;">
              <table>
                <thead><tr><th>Bay</th><th>Location</th><th>Reserved Interface</th><th>Future Upgrade Unlocked</th></tr></thead>
                <tbody>
                  <tr><td><code>E1</code></td><td>Torso Upper Compute Tray</td><td>PCIe Gen4 · 19V 10A · 2× high-SP ducts</td><td>Drop-in Jetson Thor for onboard 20 Hz local VLA</td></tr>
                  <tr><td><code>E2</code></td><td>Torso Side M.2 Key-B</td><td>USB 3.2 · Dual Taoglas RF bulkhead</td><td>Quectel RM520N-GL 5G SIM failover + Tailscale VPN</td></tr>
                  <tr><td><code>E3</code></td><td>Rear Pelvis Charging Bay</td><td>Weipu SP21 30A blind-mate + drive-inhibit</td><td>Autonomous self-docking pad &amp; hot-swap bay</td></tr>
                  <tr><td><code>E4</code></td><td>Left &amp; Right Wrist Hollows</td><td>Shielded USB-2.0 flex coax · 5V clean</td><td>Dual wrist-cam stereo &amp; dense tactile skin</td></tr>
                  <tr><td><code>E5</code></td><td>Pelvis AUX CAN-FD Bus</td><td>Isolated 48V 20A tap · spare CAN-FD</td><td>Active waist DOF / tail / modular #001..#151 packs</td></tr>
                </tbody>
              </table>
            </div>
          </div>
        </details>

        <details class="spec-fold">
          <summary><span class="fold-title">03.4 // Complete CLI &amp; Entrypoints Reference</span><span class="dim">10 WORKFLOWS · CONDA ACTIVATE POKEBOT</span></summary>
          <div class="fold-body" style="padding:0;">
            <div class="table-wrap" style="margin:0;border:none;">
              <table>
                <thead><tr><th>Workflow</th><th>Unified CLI (`pokebot` / `python -m pokebot`)</th><th>Direct Entrypoint</th></tr></thead>
                <tbody>
                  <tr><td>Live 3D Sandbox Arena (SG Apartment + Async Qwen)</td><td><code>pokebot sandbox --arena sg_apartment --qwen</code></td><td><code>python entrypoints/sandbox_arena.py --qwen</code></td></tr>
                  <tr><td>Authenticated Companion Web Cockpit (10 Hz SSE)</td><td><code>pokebot app --port 8765</code></td><td><code>python entrypoints/launch_companion_app.py</code></td></tr>
                  <tr><td>Rebuild &amp; Open Central Hub (`docs/pokebot.html`)</td><td><code>pokebot hub</code></td><td><code>python entrypoints/open_hub.py</code></td></tr>
                  <tr><td>32-Scenario Physics-Backed Owner Playtest</td><td><code>pokebot playtest --robot {_esc(rid)}</code></td><td><code>python entrypoints/run_owner_playtest.py</code></td></tr>
                  <tr><td>Day-1 Gantry Boot POST &amp; Bring-Up</td><td><code>pokebot bench --robot {_esc(rid)}</code></td><td><code>python entrypoints/bench_bringup.py</code></td></tr>
                  <tr><td>Verify All 9 Un-Cheated CP2 RL Envs</td><td><code>pokebot verify-cp2 --robot {_esc(rid)}</code></td><td><code>python entrypoints/train_checkpoint2.py</code></td></tr>
                  <tr><td>Black-Box 500 Hz Flight Replay HTML</td><td><code>pokebot replay-flight --npz ... --out ...</code></td><td><code>python tools/replay_flight.py</code></td></tr>
                  <tr><td>Physical CAD Checkpoint &amp; Workbench Playtest</td><td><code>pokebot-factory verify-checkpoint embodiments/{_esc(rid)}</code></td><td><code>python entrypoints/verify_embodiment.py</code></td></tr>
                  <tr><td>Cloud GPU RL Training Pack (RunPod / Lambda)</td><td class="dim">—</td><td><code>python entrypoints/export_gpu_training_pack.py --robot {_esc(rid)}</code></td></tr>
                  <tr><td>14-Gate World-I/O &amp; Sensor Parity Audit</td><td class="dim">—</td><td><code>python entrypoints/audit_world_io.py</code></td></tr>
                </tbody>
              </table>
            </div>
          </div>
        </details>
      </section>

      <!-- ==================== 04 BUILD PIPELINE ==================== -->
      <section class="chapter" id="chapter-build-pipeline">
        <div class="kicker kicker-bronze">04 // PHYSICAL EMBODIMENT FACTORY</div>
        <h1>151-Robot Build Pipeline (Stages 00 → 05)</h1>
        <p class="lead">
          Repeatable pipeline turning a 2D character concept into CNC-machinable B-Rep STEP solids, watertight armor, verified assembly, and a physics-exact digital twin.
        </p>

        <div class="hairline-grid cols-3">
          <div class="hairline-cell"><div class="kicker kicker-bronze">STAGE 00 // TRIAGE</div><h3>Concept &amp; Zone Checklist</h3><p class="muted" style="margin:0;font-size:12.5px;">Lock 4-view 2D silhouettes; assign per-zone B-Rep CAD vs. cleaned sculpt + mechanical joinery.</p></div>
          <div class="hairline-cell"><div class="kicker kicker-bronze">STAGE 01 // CAD</div><h3>build123d Hollow Skeleton</h3><p class="muted" style="margin:0;font-size:12.5px;">7075-T6 spines, closed-chain ankle pushrods, PA12 bronze clamshells, TPU 90A bellows, 3-finger hands.</p></div>
          <div class="hairline-cell"><div class="kicker kicker-bronze">STAGE 02 // VISUAL QA</div><h3>Cycles Per-Zone Audit</h3><p class="muted" style="margin:0;font-size:12.5px;">Studio softbox turnaround, 1:1 concept diff overlays &amp; 4-Specialist Hardware Challenger gate.</p></div>
          <div class="hairline-cell"><div class="kicker kicker-bronze">STAGE 03 // PLAYTEST</div><h3>3D Hex-Key &amp; ROM Sweep</h3><p class="muted" style="margin:0;font-size:12.5px;">100% containment, 0 ROM collisions, 3D tool envelopes, coaxial taps &amp; connector pull-through.</p></div>
          <div class="hairline-cell"><div class="kicker kicker-bronze">STAGE 04 // EXPORT</div><h3>{step_ready} STEP · {total_cad_parts} STL · SG BOM</h3><p class="muted" style="margin:0;font-size:12.5px;">FreeCAD single-solid verification, ±2% mass parity &amp; supplier-ready Shenzhen/SG order packs.</p></div>
          <div class="hairline-cell"><div class="kicker kicker-bronze">STAGE 05 // DIGITAL TWIN</div><h3>MJCF · URDF · 60 FPS LOD</h3><p class="muted" style="margin:0;font-size:12.5px;">Exact CAD inertia, CoACD hulls, dual-IMU, 8× sole FSRs, 6 cameras &amp; lightweight interactive LODs.</p></div>
        </div>

        <h2><span><span class="h2-idx">04.1</span>Visual Lock &amp; Interactive Exploded Assembly</span><span class="kicker">CLICK ANY SHEET TO ZOOM</span></h2>
        <div class="stage-grid">
          {_stage_img(out_p, emb / "renders" / "concept_vs_3d_diff_sheet.png", "FIG 04.A // CONCEPT VS 3D DIFF", "1:1 front, side & rear silhouette lock", contain=True)}
          {_stage_img(out_p, emb / "renders" / "zone_audit_sheet.png", "FIG 04.B // 9-ZONE CYCLES AUDIT", "Zoomed inspection of eyes, shoulders, elbows, hands, knees & claws", contain=True)}
        </div>
        {exploded_inline_html}

        <details class="spec-fold">
          <summary><span class="fold-title">04.2 // Full CAD Proofs (Articulation, ROM, Playtest, Blueprints) &amp; {total_cad_parts}-Part Registry</span><span class="dim">{step_ready} STEP · {total_cad_parts} PARTS</span></summary>
          <div class="fold-body">
            <div class="stage-grid" style="margin-top:0;">
              {_stage_img(out_p, emb / "renders" / "sheet2_articulation_poses.png", "FIG 04.C // FULL ARTICULATION", "100° deep crouch, mid-walk, martial fist & balance kick", contain=True)}
              {_stage_img(out_p, emb / "renders" / "sheet5_flexibility_rom_proof.png", "FIG 04.D // FULL-ROM ZERO-COLLISION", "90° wing raise, deep squat, high kick & 95° fist clench", contain=True)}
              {_stage_img(out_p, emb / "renders" / "sheet6_workbench_playtest.png", "FIG 04.E // 3D WORKBENCH PLAYTEST", "20 s battery swap, 2 min talon swap, RS-04 knee access", contain=True)}
              {_stage_img(out_p, emb / "reports" / "blueprints" / "blueprints_index.png", "FIG 04.F // 2D ENGINEERING BLUEPRINTS", "Orthographic + isometric drawings with mm envelopes & tolerances", contain=True)}
            </div>
            <div class="table-wrap" style="margin-bottom:0;">
              <table>
                <thead><tr><th>Part ID</th><th>Material</th><th>Process</th><th>Envelope</th><th class="num">Mass</th><th>Files</th><th>Supplier</th></tr></thead>
                <tbody>{cad_parts_table_body}</tbody>
              </table>
            </div>
          </div>
        </details>

        <div class="btn-row">
          {_link_btn(out_p, glb_viewer_html, "Interactive 3D GLB Inspector", primary=True)}
          <a class="btn" href="#bom" data-nav="bom">09 · BOM &amp; Procurement →</a>
          <a class="btn" href="#assembly" data-nav="assembly">10 · Assembly Guide →</a>
        </div>
      </section>

      <!-- ==================== 05 CAPABILITIES ==================== -->
      <section class="chapter" id="chapter-capabilities">
        <div class="kicker kicker-bronze">05 // MECHANISM + PROOF ACROSS ALL 5 LAYERS</div>
        <h1>Capabilities (L0 → L4)</h1>
        <div class="layer-strip">
          <a class="btn btn-sm" href="#cap-l0">L0 Spine</a>
          <a class="btn btn-sm" href="#cap-l1a">L1A Actions</a>
          <a class="btn btn-sm" href="#cap-l1b">L1B RL &amp; Arenas</a>
          <a class="btn btn-sm" href="#cap-l2">L2 Autonomy</a>
          <a class="btn btn-sm" href="#cap-l3">L3 VLA</a>
          <a class="btn btn-sm" href="#cap-l4">L4 Qwen Brain</a>
        </div>

        <h2 id="cap-l0"><span><span class="h2-idx">L0</span>Hardware Spine, Codecs &amp; Signed OTA</span><span class="sig sig-ok">500 HZ HARD RT</span></h2>
        <div class="hairline-grid cols-3">
          <div class="hairline-cell"><div class="kicker">BUS PROTOCOLS</div><h3>CAN-FD · DXL · BMS · STM32</h3><p class="muted" style="margin:0;font-size:12.5px;">Bit-exact RobStride MIT frames, 12× XC330 CRC16 sync packets, JBD 200A UART &amp; watchdog heartbeats.</p></div>
          <div class="hairline-cell"><div class="kicker">SENSING PARITY</div><h3>Dual-IMU + 8× Sole FSRs</h3><p class="muted" style="margin:0;font-size:12.5px;">MTi-3 + BMI088 voting, <code>383.3 N</code> live standing GRF &amp; 54.6 V Weipu charger drive-inhibit.</p></div>
          <div class="hairline-cell"><div class="kicker">BOOT POST &amp; RT</div><h3>{_esc(post_summary)}</h3><p class="muted" style="margin:0;font-size:12.5px;">Lock-free atomic slots keep L0 jitter <code>&lt;5 ms</code> under 2.0 s L4 stall; Ed25519 A/B OTA auto-rollback.</p></div>
        </div>
        <div class="btn-row">
          {_link_btn(out_p, flight_replay_html, "Open 500 Hz Flight Replay (HTML)", primary=True)}
          {_link_btn(out_p, emb / "reports" / "bench_bringup_post.json", "Boot POST JSON Proof")}
        </div>

        <h2 id="cap-l1a"><span><span class="h2-idx">L1A</span>Programmed Actions &amp; Night Emotes</span><span class="sig sig-ok">7 BILINGUAL ACTIONS LIVE</span></h2>
        <div class="stage-grid">
          {_stage_video(out_p, emb / "reports" / "videos" / "hitmonlee_activate_lowlight.mp4", "VID 05.A // PITCH-DARK ACTIVATE → GUARD", "Living AMOLED eye ramp, RGBW halos & staggered boxing footwork", poster=emb / "reports" / "videos" / "hitmonlee_activate_lowlight_strip.png")}
          {_stage_video(out_p, emb / "reports" / "videos" / "programmed_actions_showcase.mp4", "VID 05.B // 7 PROGRAMMED ACTIONS", "Guard, Hayyaa, T-Pose, Crouch, Dab, Wave & Mojimoji UwU", poster=emb / "reports" / "videos" / "programmed_actions_strip.png")}
        </div>

        <h2 id="cap-l1b"><span><span class="h2-idx">L1B</span>Athletic RL &amp; Edge ONNX Inference</span><span class="sig sig-bronze">WALK {walk_ms:.3f} MS · PUSH {push_ms:.3f} MS</span></h2>
        <div class="stage-grid">
          {_stage_img(out_p, emb / "reports" / "videos" / "checkpoint2_skills_grid.png", f"FIG 05.C // CP2 9-SKILL SUITE ({cp2_ready})", "Un-cheated vertical stairs, jumps, dojo bag, fall get-up & Siuuu", contain=True)}
          {_stage_video(out_p, emb / "reports" / "videos" / "cp2_walk_omni_cycles.mp4", "VID 05.D // CYCLES MOTION REPLAY", "Photoreal metallic replay of MuJoCo joint rollouts", poster=emb / "reports" / "videos" / "cp2_walk_omni_cycles_strip.png")}
        </div>
        <details class="spec-fold">
          <summary><span class="fold-title">L1B // Live RL Training Telemetry Oscilloscopes</span><span class="dim">REWARD &amp; FORWARD VELOCITY</span></summary>
          <div class="fold-body" style="padding:10px;">{rl_charts_html}</div>
        </details>
        <div class="btn-row">
          {_link_btn(out_p, gpu_guide_p, "Cloud GPU RL Guide (MD)", primary=True)}
          <a class="btn" href="#arenas" data-nav="arenas">06 · Training Arenas →</a>
          <a class="btn" href="#sandbox" data-nav="sandbox">07 · Test in 3D Sandbox →</a>
        </div>

        <h2 id="cap-l2"><span><span class="h2-idx">L2</span>Zero-qpos Estimation, BT &amp; SG Apartment Nav</span><span class="sig sig-ok">MEAN CTE 0.03 M · GLASS HALT</span></h2>
        <div class="stage-grid">
          {_stage_img(out_p, emb / "reports" / "videos" / "cp4_apartment_nav_overlay.png", "FIG 05.E // 2D A* APARTMENT NAV", "Collision-free routing around sofa & doorway; bathroom/bedroom geofenced", contain=True)}
          {_stage_img(out_p, emb / "reports" / "videos" / "cp4_sg_apartment_preview.png", "FIG 05.F // PBR SG APARTMENT TWIN", "Living room, study desk, kitchen, dock, wet tiles & clear glass balcony", contain=True)}
        </div>

        <h2 id="cap-l3"><span><span class="h2-idx">L3</span>Wrist-Cam Inspection, VLA &amp; LeRobot v2.1</span><span class="sig sig-arm">LIVE CAM VERIFIED · VLA ARMED</span></h2>
        <div class="stage-grid">
          {_stage_img(out_p, emb / "reports" / "videos" / "wrist_cam_live_inspection.png", "FIG 05.G // LIVE CAM_WRIST_INSPECT_RIGHT", "Cyan bottle verified 15.0% match · sharpness 82.4 · blank-wall reject PASS", contain=True)}
        </div>

        <h2 id="cap-l4"><span><span class="h2-idx">L4</span>Async Local Qwen 2.5, SQLite Memory &amp; Free Will</span><span class="sig sig-ok">QWEN 2.5 INSTALLED · &lt;30 MS BARGE-IN</span></h2>
        <div class="stage-grid">
          {_stage_img(out_p, emb / "reports" / "interfaces_software_sheet.png", "FIG 05.H // L4 QWEN, MEMORY & L0 TELEMETRY PROOF", "Dynamic memory recall, bilingual EN/ZH Qwen replies, 18 ms barge-in & <5 ms L0 jitter", contain=True)}
        </div>
      </section>

      <!-- ==================== 06 TRAINING ARENAS ==================== -->
      <section class="chapter" id="chapter-arenas">
        <div class="kicker kicker-bronze">06 // PROCEDURAL PHYSICS, PHOTOREAL REPLAY &amp; REAL SCAN IMPORT</div>
        <h1>Training &amp; Evaluation Arenas</h1>
        <p class="lead">
          Two-tier arena architecture separating fast 500 Hz friction-matched CPU/GPU training physics from photorealistic Blender Cycles hero replays and real iPhone LiDAR / street-photo scan imports.
        </p>

        <div class="hairline-grid cols-4">
          <div class="hairline-cell"><div class="stat-k">Tier A Physics</div><div class="stat-v">500 Hz</div><div class="stat-s">MuJoCo PBR · zero-liar terrain</div></div>
          <div class="hairline-cell"><div class="stat-k">Preset Worlds</div><div class="stat-v">7 Arenas</div><div class="stat-s">Apartment, Dojo, SG, HK, Tokyo</div></div>
          <div class="hairline-cell"><div class="stat-k">Tier B Replay</div><div class="stat-v">Cycles AgX</div><div class="stat-s">Photoreal city &amp; wet-slate lighting</div></div>
          <div class="hairline-cell"><div class="stat-k">Scan-to-Arena</div><div class="stat-v">LiDAR / Photo</div><div class="stat-s">Polycam .glb/.ply → 16-bit hfield</div></div>
        </div>

        <h2><span><span class="h2-idx">06.1</span>Tier A (MuJoCo PBR Physics) vs. Tier B (Photoreal Cycles Replay)</span><span class="kicker">CLICK ANY GALLERY TO ZOOM</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell"><div class="kicker kicker-bronze">TIER A · FAST 500 HZ CPU / GPU TRAINING</div><p class="muted" style="margin:6px 0 0;">All 7 presets map 2D PBR materials 1:1 to physical contact friction: glossy puddles strictly sit on <code>μ=0.38–0.44</code> wet pads, yellow Tenji blocks strictly on 14 mm tactile strips, and glass doors strictly on transparent collision panes.</p></div>
          <div class="hairline-cell"><div class="kicker kicker-bronze">TIER B · CYCLES HERO REPLAY &amp; REAL SCANS</div><p class="muted" style="margin:6px 0 0;"><code>scan_3d_to_arena()</code> imports real iPhone LiDAR/Polycam scans (decimated <code>&lt;=20k</code>-face visual mesh + textures over <code>&lt;hfield&gt;</code> physics) and <code>street_photo_to_arena()</code> projects rectified street ground textures directly from photos.</p></div>
        </div>

        <div class="stage-grid">
          {_stage_img(out_p, root / "docs" / "training" / "arenas_gallery.png", "FIG 06.A // TIER A · 7 MUJOCO PBR ARENAS", "Flat, slopes, stairs, wet tiles, dojo, hallways & moving pedestrians", contain=True)}
          {_stage_img(out_p, root / "docs" / "training" / "city_arenas_photoreal_cycles.png", "FIG 06.B // TIER B · PHOTOREAL CYCLES CITIES", "Singapore Marina Bay, Hong Kong Mid-Levels & Tokyo Shibuya", contain=True)}
        </div>

        <details class="spec-fold">
          <summary><span class="fold-title">06.2 // Out-of-Sample Scorecard &amp; Arena CLI Commands</span><span class="dim">UNSEEN SEEDS · CLOUD GPU PACK</span></summary>
          <div class="fold-body">
            {oos_table_block}
            <pre style="margin-bottom:0;"><code>conda activate pokebot
# Run 4-arena unseen out-of-sample evaluation grid &amp; scorecard
python -m pokebot.sim.training.cli eval-oos embodiments/{_esc(rid)}

# Export portable Cloud GPU RL training pack (RTX 4090 / A100)
python entrypoints/export_gpu_training_pack.py --robot {_esc(rid)}</code></pre>
          </div>
        </details>
        <div class="btn-row">
          <a class="btn btn-primary" href="#sandbox" data-nav="sandbox">07 · Enter Interactive Sandbox Arena →</a>
        </div>
      </section>

      <!-- ==================== 07 SANDBOX ARENA ==================== -->
      <section class="chapter" id="chapter-sandbox">
        <div class="kicker kicker-bronze">07 // LIVE INTERACTIVE DIGITAL TWIN</div>
        <h1>Sandbox Arena — Test Through Your Screen</h1>
        <p class="lead">
          Full-stack 60 FPS MuJoCo environment running real XML sensors, phase-locked ONNX walking, 2D A* room navigation, clear-glass braking, and async local Qwen 2.5 voice chat.
        </p>

        <pre><code>conda activate pokebot
pokebot sandbox --arena sg_apartment --qwen</code></pre>
        <div class="hairline-grid cols-3" style="margin-bottom:22px;">
          <div class="hairline-cell"><div class="stat-k">Default Arena</div><div class="mono" style="margin-top:4px;"><code>sg_apartment</code></div><div class="stat-s">Multi-room home + glass door</div></div>
          <div class="hairline-cell"><div class="stat-k">Preset Aliases</div><div class="tag-row"><code>dojo</code><code>sg_marina_bay</code><code>hk_midlevels</code><code>tokyo_shibuya</code></div><div class="stat-s">Full keys &amp; short aliases supported</div></div>
          <div class="hairline-cell"><div class="stat-k">Qwen 2.5 Mode</div><div class="mono" style="margin-top:4px;"><code>--qwen</code> or <code>l4_local_vlm_gguf: true</code></div><div class="stat-s">Async worker — zero 50 Hz stalls</div></div>
        </div>

        <h2><span><span class="h2-idx">07.1</span>Non-Colliding 3D Window Keycaps</span><span class="kicker">ZERO CONFLICT WITH MUJOCO W/T/S/C/H/M</span></h2>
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

        <h2><span><span class="h2-idx">07.2</span>Voice &amp; Chat Prompts (EN / 中文 / Singlish)</span><span class="kicker">AUTO-VAD MIC ON BY DEFAULT</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell mono" style="font-size:12px;line-height:1.85;">
            "Hitmonlee, Activate" / "飞腿郎，激活"<br/>
            "Walk to study desk" / "去厨房"<br/>
            "Go to the bathroom" <span class="dim">(geofence refusal)</span><br/>
            "Hitmonlee, stop" / "停"
          </div>
          <div class="hairline-cell mono" style="font-size:12px;line-height:1.85;">
            "Remember my sunglasses are on the kitchen"<br/>
            "Where are my sunglasses?" / "Where is my water bottle?"<br/>
            "Hitmonlee, lights red" / "飞腿郎，变粉色"<br/>
            "Hitmonlee, Hayyaa" / "飞腿郎，卖萌"
          </div>
        </div>

        <details class="spec-fold">
          <summary><span class="fold-title">07.3 // Interactive Sandbox Visual Previews</span><span class="dim">SG APARTMENT &amp; 60 FPS LOD</span></summary>
          <div class="fold-body">
            <div class="stage-grid" style="margin:0;">
              {_stage_img(out_p, emb / "reports" / "videos" / "cp4_sg_apartment_preview.png", "FIG 07.A // SG APARTMENT SANDBOX", "Default multi-room apartment arena", contain=True)}
              {_stage_img(out_p, emb / "reports" / "videos" / "mujoco_pbr_showcase_preview.png", "FIG 07.B // 60 FPS INTERACTIVE LOD", "~40x faster visual meshes, 100% identical physics", contain=True)}
            </div>
          </div>
        </details>
      </section>

      <!-- ==================== 08 INTERFACES ==================== -->
      <section class="chapter" id="chapter-interfaces">
        <div class="kicker kicker-bronze">08 // HUMAN-MACHINE SURFACES</div>
        <h1>All 8 Interfaces, Cockpits &amp; On-Body Displays</h1>
        <p class="lead">
          Every off-body cockpit, portal, CLI shell, and on-body physical OLED unified under Pokebot Obsidian Spec v3.
        </p>

        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Interface</th><th>Surface</th><th>Auth</th><th>Function</th><th>Open / Run</th></tr></thead>
            <tbody>
              <tr><td class="mono dim">IF-01</td><td><strong>3D Sandbox HUD</strong></td><td>60 FPS MuJoCo Viewer</td><td><span class="sig">LOCAL</span></td><td>Mic level, async brain tier, room/A* goal, action phase, RT rate</td><td><code>pokebot sandbox --qwen</code></td></tr>
              <tr><td class="mono dim">IF-02</td><td><strong>Companion Web Cockpit</strong></td><td>Browser (10 Hz SSE)</td><td><span class="sig sig-ok">PIN + HMAC</span></td><td>360° polar scope, privacy-gated cams, actions, Qwen chat, QR, switches</td><td><code>pokebot app --port 8765</code></td></tr>
              <tr><td class="mono dim">IF-03</td><td><strong>Rear 128×128 Stealth OLED</strong></td><td>Waveshare 1.5" RGB OLED</td><td><span class="sig sig-ok">QR TOKEN</span></td><td>Dead-front SOC/temp/mode + scannable QR Wi-Fi provisioning</td><td><code>pokebot.hri.qr_provisioning</code></td></tr>
              <tr><td class="mono dim">IF-04</td><td><strong>Living Dual-AMOLED Eyes</strong></td><td>2× Waveshare 1.64" AMOLED</td><td><span class="sig">VOICE/AUTO</span></td><td>Animated pupils (Idle, Guard, UwU, Qwen EQ, E-Stop) + RGBW + 5W torch</td><td><code>pokebot.hri.pixel_display</code></td></tr>
              <tr><td class="mono dim">IF-05</td><td><strong>Central Factory Hub</strong></td><td>This Single-Page Docs Site</td><td><span class="sig">LOCAL</span></td><td>All 12 chapters: Roadmap, Architecture, Pipeline, Arenas, BOM, Assembly &amp; Setup</td><td><a class="btn btn-sm" href="#intro" data-nav="intro">Chapter 01</a></td></tr>
              <tr><td class="mono dim">IF-06</td><td><strong>500 Hz Flight Replay</strong></td><td>Offline Incident Export</td><td><span class="sig">LOCAL</span></td><td>Oscilloscope torque, motor temp, 8× FSR GRF, pack V &amp; event timeline</td><td>{_link_btn(out_p, flight_replay_html, "Open Replay", small=True)}</td></tr>
              <tr><td class="mono dim">IF-07</td><td><strong>Interactive 3D GLB Viewer</strong></td><td>WebGL CAD Inspector</td><td><span class="sig">LOCAL</span></td><td>Orbit &amp; inspect compiled metallic 3D mesh directly in browser</td><td>{_link_btn(out_p, glb_viewer_html, "3D GLB", small=True)}</td></tr>
              <tr><td class="mono dim">IF-08</td><td><strong>Unified CLI Shell</strong></td><td>PowerShell / SSH</td><td><span class="sig">OS USER</span></td><td><code>pokebot</code>, <code>pokebot-factory</code>, <code>pokebot-training</code></td><td><code>pokebot --help</code></td></tr>
            </tbody>
          </table>
        </div>

        <h2><span><span class="h2-idx">08.1</span>Visual Interface Proofs (Click to Zoom)</span><span class="kicker">SOFTWARE + ON-BODY OLEDS</span></h2>
        <div class="stage-grid">
          {_stage_img(out_p, emb / "reports" / "interfaces_software_sheet.png", "FIG 08.A // SOFTWARE INTERFACES (#01, #02, #05–#08)", "Sandbox HUD, Companion Web Cockpit 360° scope, Qwen chat, 500 Hz Replay & CLI", contain=True)}
          {_stage_img(out_p, emb / "reports" / "interfaces_preview_sheet.png", "FIG 08.B // ON-BODY OLEDS (#03, #04)", "Live pixel output from pokebot.hri.pixel_display & qr_provisioning", contain=True)}
        </div>
        <details class="spec-fold">
          <summary><span class="fold-title">08.2 // Low-Light Optics &amp; Rear Stealth OLED Close-Ups</span><span class="dim">NIGHT STUDIO CYCLES RENDERS</span></summary>
          <div class="fold-body">
            <div class="stage-grid" style="margin:0;">
              {_stage_img(out_p, emb / "renders" / "sheet4_lowlight_lighting.png", "FIG 08.C // LOW-LIGHT OPTICS", "Physical placement of living AMOLED eyes, 5 W TIR beam & RGBW halos", contain=True)}
              {_stage_img(out_p, emb / "renders" / "s4_night_rear.png", "FIG 08.D // REAR STEALTH OLED", "Captive 4-bolt battery hatch + dead-front 128×128 QR/status bay", contain=True)}
            </div>
          </div>
        </details>
      </section>

      <!-- ==================== 09 BOM ==================== -->
      <section class="chapter" id="chapter-bom">
        <div class="kicker kicker-bronze">09 // PROCUREMENT &amp; SINGAPORE / SHENZHEN SUPPLY CHAIN</div>
        <h1>BOM &amp; Procurement</h1>
        <p class="lead">
          Live single-source totals computed directly from <code>order_bom_detailed_sg.csv</code> — every part mapped to a verified SG or Shenzhen supplier.
        </p>

        <div class="hairline-grid cols-4">
          <div class="hairline-cell"><div class="stat-k">Base Cost (CSV)</div><div class="stat-v">${base_cost:,.0f}</div><div class="stat-s">Incl. $500 4040 gantry</div></div>
          <div class="hairline-cell"><div class="stat-k">SG All-In (+15%)</div><div class="stat-v">${allin_cost:,.0f}</div><div class="stat-s">GST, freight &amp; spares</div></div>
          <div class="hairline-cell"><div class="stat-k">Total Mass (CSV)</div><div class="stat-v">{total_mass:.3f} kg</div><div class="stat-s">±2% CAD ↔ MuJoCo</div></div>
          <div class="hairline-cell"><div class="stat-k">Line Items</div><div class="stat-v">{len(bom_rows)} Lines</div><div class="stat-s">{step_ready} STEP · {total_cad_parts} STL</div></div>
        </div>

        <div class="btn-row">
          {_link_btn(out_p, bom_csv_p, "Download SG BOM CSV", primary=True)}
          {_link_btn(out_p, sourcing_md_p, "EN + 中文 Sourcing Playbook")}
          {_link_btn(out_p, emb / "reports" / "order_pack_summary.md", "CAD Order Summary")}
        </div>

        <h2><span><span class="h2-idx">09.1</span>Subsystem Cost Share</span><span class="kicker">100.0% ACCOUNTED</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell">{''.join(subsys_bars_html)}</div>
          <div class="hairline-cell" style="display:flex;flex-direction:column;justify-content:flex-start;gap:18px;">
            <div><div class="kicker kicker-bronze">UN38.3 BATTERY DG</div><p class="muted" style="margin:4px 0 0;font-size:12.5px;">13S4P Molicel P45B (842 Wh) regionally assembled + SG Safety Mark 230 V / 50 Hz 54.6 V charger.</p></div>
            <div style="border-top:1px solid var(--rule);padding-top:12px;"><div class="kicker kicker-bronze">IMDA RF COMPLIANCE</div><p class="muted" style="margin:4px 0 0;font-size:12.5px;">Wireless E-stop on IMDA-legal 433.92 / 920–925 MHz ISM; AX210 Wi-Fi 6E &amp; Quectel RM520N-GL 5G certified.</p></div>
            <div style="border-top:1px solid var(--rule);padding-top:12px;"><div class="kicker kicker-bronze">SHENZHEN → SG EXPRESS</div><p class="muted" style="margin:4px 0 0;font-size:12.5px;">RobStride Official (淘宝灵足时代), JLCCNC, JLCPCB MJF/Flex, Seeed &amp; Waveshare deliver in 3–7 days.</p></div>
          </div>
        </div>

        <details class="spec-fold">
          <summary><span class="fold-title">09.2 // Full Itemized BOM Ledger ({len(bom_rows)} Lines · Search &amp; Filter)</span><span class="dim" id="bomCount">SHOWING {len(bom_rows)}/{len(bom_rows)} · ${base_cost:,.0f} · {total_mass:.3f} KG</span></summary>
          <div class="fold-body">
            <div class="filter-bar" style="margin-top:0;">
              <input type="search" id="bomSearch" placeholder="Search part, MPN, or supplier..." style="min-width:260px;"/>
              <select id="bomSubFilter">
                <option value="">All Subsystems</option>
                {subsys_filter_opts}
              </select>
            </div>
            <div class="table-wrap" style="margin-bottom:0;">
              <table id="bomTable">
                <thead><tr><th>ID</th><th>Subsystem</th><th>Part / MPN</th><th class="num">Qty</th><th class="num">Unit</th><th class="num">Ext</th><th class="num">Mass</th><th>SG / SZ Supplier</th><th class="num">Lead</th></tr></thead>
                <tbody>{bom_table_body}</tbody>
              </table>
            </div>
          </div>
        </details>
      </section>

      <!-- ==================== 10 ASSEMBLY GUIDE ==================== -->
      <section class="chapter" id="chapter-assembly">
        <div class="kicker kicker-bronze">10 // WORKBENCH HEX-KEY MANUAL</div>
        <h1>Assembly Guide</h1>
        <p class="lead">
          100% hex-key assembleable, zero glued shells, 20-second hot-swap battery. Check off physical build steps below — progress saves locally in your browser.
        </p>

        <div class="asm-progress">
          <span class="mono" style="font-size:11px;color:var(--bronze);" id="asmProgressLabel">0 / {len(assembly_data['steps'])} STEPS COMPLETE</span>
          <div class="bar-track"><div class="bar-fill" id="asmProgressBar" style="width:0%"></div></div>
        </div>

        <h2><span><span class="h2-idx">10.1</span>Required Tools</span><span class="kicker">WORKBENCH PREP</span></h2>
        <div class="hairline-grid cols-2">{tools_html}</div>

        <h2><span><span class="h2-idx">10.2</span>Step-by-Step Build Sequence</span><span class="kicker">CLICK ANY REFERENCE SHEET TO ZOOM</span></h2>
        {''.join(lego_steps_html)}

        <details class="spec-fold">
          <summary><span class="fold-title">10.3 // Fastener Torque Schedule, Per-Zone Joinery &amp; DFM Containment</span><span class="dim">{len(assembly_data['fasteners'])} GROUPS · {len(assembly_data['zones'])} ZONES</span></summary>
          <div class="fold-body">
            <div class="kicker kicker-bronze" style="margin-bottom:6px;">FASTENER &amp; TORQUE SCHEDULE</div>
            <div class="table-wrap" style="margin-top:0;">
              <table>
                <thead><tr><th>Fastener / Hardware</th><th class="num">Qty</th><th>Tool</th><th class="num">Torque</th><th>Locations</th></tr></thead>
                <tbody>{fastener_rows}</tbody>
              </table>
            </div>
            <div class="kicker kicker-bronze" style="margin:14px 0 6px;">PER-ZONE JOINERY &amp; FIELD-SERVICE ACCESS</div>
            <div class="table-wrap" style="margin-top:0;">
              <table>
                <thead><tr><th>Zone</th><th>Parent</th><th>Fastening</th><th>Service Access</th></tr></thead>
                <tbody>{zone_rows}</tbody>
              </table>
            </div>
            <div class="kicker kicker-bronze" style="margin:14px 0 6px;">AUTOMATED DFM CONTAINMENT CHECKS</div>
            <ul style="margin:0;padding-left:18px;color:var(--ink-2);font-size:12.5px;">{dfm_items}</ul>
          </div>
        </details>

        <div class="btn-row">
          <a class="btn btn-primary" href="#setup" data-nav="setup">11 · Proceed to Setup Guide →</a>
        </div>
      </section>

      <!-- ==================== 11 SETUP GUIDE ==================== -->
      <section class="chapter" id="chapter-setup">
        <div class="kicker kicker-bronze">11 // ONBOARD COMPUTER, NETWORKING &amp; BRINGING HITMONLEE ALIVE</div>
        <h1>Setup Guide — Bringing the Robot Alive</h1>
        <p class="lead">
          Everything required after the last hex bolt is torqued: configuring the onboard <strong>Jetson Orin NX</strong> computer, bringing up the 4-channel CAN-FD motor buses, pairing Wi-Fi/hotspot via the rear OLED QR, running Day-1 gantry Boot POST, and unlocking capabilities safely.
        </p>

        <div class="hairline-grid cols-4">
          <div class="hairline-cell"><div class="stat-k">Onboard Compute</div><div class="stat-v">Orin NX</div><div class="stat-s">JetPack 6 · PREEMPT_RT · NVMe</div></div>
          <div class="hairline-cell"><div class="stat-k">Motor &amp; Sensor Bus</div><div class="stat-v">4× CAN-FD</div><div class="stat-s">22 RobStride + 12 XC330 + IMUs</div></div>
          <div class="hairline-cell"><div class="stat-k">Headless Network</div><div class="stat-v">Rear QR</div><div class="stat-s">Zero-screen Wi-Fi / Hotspot / 5G</div></div>
          <div class="hairline-cell"><div class="stat-k">Day-1 Safety</div><div class="stat-v">4040 Gantry</div><div class="stat-s">Tether + RF E-Stop mandatory</div></div>
        </div>

        <h2><span><span class="h2-idx">11.1</span>Flash &amp; Provision the Onboard Jetson Orin NX</span><span class="kicker">JETPACK 6 · PREEMPT_RT · LOCAL QWEN</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">STEP 01 // OS IMAGE &amp; REAL-TIME KERNEL</div>
            <p class="muted" style="margin:6px 0 0;font-size:12.5px;">Flash JetPack 6 (Ubuntu 22.04) onto the internal M.2 NVMe SSD and enable the <code>PREEMPT_RT</code> kernel patch so the 500 Hz L0 control loop maintains <code>&lt;5 ms</code> worst-case jitter even during heavy LLM inference.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">STEP 02 // POKEBOT OS + ON-ROBOT LLM WEIGHTS</div>
            <p class="muted" style="margin:6px 0 0;font-size:12.5px;">Install the <code>pokebot</code> runtime, local Whisper STT + TTS voices, folded ONNX motion policies, and local Ollama (<code>qwen2.5:3b</code>) so Hitmonlee speaks and remembers even with zero internet.</p>
          </div>
        </div>
        <pre><code># Run once over SSH / USB-C console on the onboard Jetson Orin NX
git clone &lt;your-pokebot-repo&gt; ~/Pokebot &amp;&amp; cd ~/Pokebot
pip install -e .
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:3b

# Set your private Owner PIN (never commit to git)
export POKEBOT_OWNER_PIN="your-private-pin"</code></pre>

        <h2><span><span class="h2-idx">11.2</span>Bring Up CAN-FD Motor Buses &amp; Sensor Calibration</span><span class="kicker">CAN0–CAN3 @ 1/5 MBPS · ZERO OFFSETS</span></h2>
        <pre><code># Bring up all 4 isolated RobStride CAN-FD channels (left leg, right leg, left arm, right arm)
for ch in can0 can1 can2 can3; do
  sudo ip link set $ch type can bitrate 1000000 dbitrate 5000000 fd on
  sudo ip link set up $ch
done

# Verify all 22 RobStride IDs, 12x Dynamixel XC330 hands, dual IMUs &amp; 8x sole FSRs respond
pokebot bench --robot {_esc(rid)}</code></pre>

        <h2><span><span class="h2-idx">11.3</span>Headless Wi-Fi, Hotspot &amp; 5G Onboarding (Rear OLED QR)</span><span class="kicker">NO MONITOR OR KEYBOARD NEEDED</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">STEP 03 // SCAN REAR CHEST QR FROM PHONE</div>
            <p class="muted" style="margin:6px 0 0;font-size:12.5px;">Because Hitmonlee has no screen or keyboard, booting without a known network automatically opens a local Wi-Fi Setup AP and renders a scannable QR code on the rear 128×128 OLED. Scan with your phone camera to open the onboarding page.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">STEP 04 // SAVE HOME WI-FI + PHONE HOTSPOT FAILOVER</div>
            <p class="muted" style="margin:6px 0 0;font-size:12.5px;">Enter your apartment Wi-Fi plus your phone hotspot as a fallback profile (and optionally insert a Singapore 5G SIM into bay <code>E2</code>). Once saved, the robot reboots onto your network and serves the Companion Cockpit at <code>http://&lt;robot-ip&gt;:8765</code>.</p>
          </div>
        </div>

        <h2><span><span class="h2-idx">11.4</span>Day-1 Overhead Gantry Power-On &amp; Progressive Activation</span><span class="sig sig-arm">TETHER &amp; E-STOP MANDATORY</span></h2>
        <div class="hairline-grid cols-2">
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">STEP 05 // GANTRY TETHER &amp; E-STOP PROOF</div>
            <p class="muted" style="margin:6px 0 0;font-size:12.5px;">Hang Hitmonlee from the 4040 overhead gantry (feet 5 cm above the mat), verify 54.6 V precharge + 57 V OVP brake chopper, and trip the 433/920 MHz wireless E-Stop keyfob to confirm instant torque-zero cut before enabling any actuator.</p>
          </div>
          <div class="hairline-cell">
            <div class="kicker kicker-bronze">STEP 06 // FLIP CAPABILITIES ONE BY ONE</div>
            <p class="muted" style="margin:6px 0 0;font-size:12.5px;">Keep <code>spec/capabilities.json</code> fail-closed on Day 1. Open the Companion Cockpit from your phone/laptop and unlock progressively: <code>l0_robstride_can_hw</code> (stand on gantry) → <code>l1_gpu_athletic_rl_policies</code> (first steps) → <code>l4_local_vlm_gguf</code> (live voice &amp; memory).</p>
          </div>
        </div>
        <pre><code># Launch the authenticated Companion Cockpit on the robot (open from phone or laptop)
pokebot app --host 0.0.0.0 --port 8765</code></pre>

        <details class="spec-fold">
          <summary><span class="fold-title">11.5 // Pre-Release Home Safety &amp; Privacy Checklist</span><span class="dim">PIN · GEOFENCE · PRIVACY MUTE · E-STOP</span></summary>
          <div class="fold-body" style="padding:0;">
            <div class="table-wrap" style="margin:0;border:none;">
              <table>
                <thead><tr><th>Safety / Privacy Gate</th><th>Mechanism</th><th>Verify Before Untethered Home Use</th></tr></thead>
                <tbody>
                  <tr><td><strong>Owner Authentication</strong></td><td>PBKDF2-SHA256 PIN + HMAC</td><td>Confirm custom PIN works &amp; Guest role is blocked from E-Stop clear, cameras &amp; memory wipe</td></tr>
                  <tr><td><strong>Private Room Geofence</strong></td><td><code>bathroom</code>, <code>bedroom</code> polygons</td><td>Command "Go to the bathroom" — robot must verbally refuse &amp; block camera stream</td></tr>
                  <tr><td><strong>Privacy Mute Mode</strong></td><td>Hardware mic + cam cut</td><td>Toggle Privacy Mute in Cockpit — rear OLED displays <code>CAM OFF</code> &amp; API returns <code>403</code></td></tr>
                  <tr><td><strong>Wireless E-Stop &amp; Watchdog</strong></td><td>433/920 MHz ISM + STM32</td><td>Confirm <code>&lt;10 ms</code> torque-zero cut &amp; safe zero-torque fallback if Jetson stalls</td></tr>
                </tbody>
              </table>
            </div>
          </div>
        </details>
      </section>

      <!-- ==================== 12 IRL DEMOS ==================== -->
      <section class="chapter" id="chapter-irl-demos">
        <div class="kicker kicker-bronze">12 // REAL-WORLD PHYSICAL SHOWCASE</div>
        <h1>IRL Build &amp; Real-World Demos</h1>
        <p class="lead">
          Drop any matching <code>.mp4</code> or <code>.webm</code> (with optional <code>.png</code>/<code>.jpg</code> poster) into <code>embodiments/{_esc(rid)}/irl_demos/</code> and run <code>pokebot hub</code>.
        </p>

        <div class="hairline-grid cols-3">{irl_grid_html}</div>

        <pre><code># Auto-publish any newly recorded physical robot video to Chapter 12
conda activate pokebot
pokebot hub</code></pre>
      </section>
{_build_robotics_101_section(out_p, root, rid)}

      <div class="pager">
        <button class="btn" id="prevBtn" type="button">← Previous</button>
        <button class="btn btn-primary" id="nextBtn" type="button">Next →</button>
      </div>
    </main>
  </div>

  <script>
    (function () {{
      const ORDER = [
        "intro", "roadmap", "architecture", "build-pipeline", "capabilities",
        "arenas", "sandbox", "interfaces", "bom", "assembly", "setup", "irl-demos", "robotics-101"
      ];
      const LABELS = {{
        "intro": "01 Introduction", "roadmap": "02 Roadmap", "architecture": "03 Architecture & CLI",
        "build-pipeline": "04 Build Pipeline", "capabilities": "05 Capabilities",
        "arenas": "06 Training Arenas", "sandbox": "07 Sandbox Arena", "interfaces": "08 Interfaces",
        "bom": "09 BOM & Procurement", "assembly": "10 Assembly Guide",
        "setup": "11 Setup Guide", "irl-demos": "12 IRL Demos", "robotics-101": "13 Robotics 101"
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
      prevBtn.addEventListener("click", () => {{ const i = ORDER.indexOf(current); if (i > 0) showChapter(ORDER[i - 1], true); }});
      nextBtn.addEventListener("click", () => {{ const i = ORDER.indexOf(current); if (i < ORDER.length - 1) showChapter(ORDER[i + 1], true); }});
      // Collapsible sidebar (desktop + mobile) + Global Calm / Expanded Density Switch
      const railBtn = document.getElementById("menuToggle");
      function setRailCollapsed(collapsed) {{
        document.body.classList.toggle("rail-collapsed", collapsed);
        if (railBtn) railBtn.textContent = collapsed ? "»" : "«";
        try {{ localStorage.setItem("pokebot_rail_collapsed", collapsed ? "1" : "0"); }} catch (e) {{}}
      }}
      if (railBtn) {{
        railBtn.addEventListener("click", () => {{
          if (window.innerWidth <= 960) {{
            sidebar.classList.toggle("open");
          }} else {{
            setRailCollapsed(!document.body.classList.contains("rail-collapsed"));
          }}
        }});
      }}
      try {{
        if (window.innerWidth > 960 && localStorage.getItem("pokebot_rail_collapsed") === "1") {{
          setRailCollapsed(true);
        }}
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
      try {{
        const savedDensity = localStorage.getItem("pokebot_view_density") || "calm";
        setDensityMode(savedDensity, false);
      }} catch (e) {{ setDensityMode("calm", false); }}

      window.addEventListener("hashchange", () => showChapter((location.hash || "#intro").slice(1), false));
      window.addEventListener("popstate", () => showChapter((location.hash || "#intro").slice(1), false));

      document.addEventListener("keydown", (e) => {{
        const tag = (e.target && e.target.tagName || "").toUpperCase();
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || e.altKey || e.ctrlKey || e.metaKey) return;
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

      // Capability Switchboard filter (Chapter 02)
      document.querySelectorAll("[data-cap-filter]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const mode = btn.getAttribute("data-cap-filter");
          document.querySelectorAll("[data-cap-filter]").forEach((b) => b.classList.toggle("active", b === btn));
          document.querySelectorAll("#capTable tbody tr").forEach((tr) => {{
            tr.style.display = (mode === "all" || tr.getAttribute("data-cap") === mode) ? "" : "none";
          }});
        }});
      }});

      // Playtest filter (Chapter 08)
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

      // Live BOM filter + dynamic $ cost and kg mass subtotals (Chapter 09)
      const bomSearch = document.getElementById("bomSearch");
      const bomSub = document.getElementById("bomSubFilter");
      const bomCount = document.getElementById("bomCount");
      const bomRows = Array.from(document.querySelectorAll("#bomTable tbody tr"));
      function filterBom() {{
        const q = (bomSearch.value || "").toLowerCase().trim();
        const sub = bomSub.value || "";
        let shown = 0, sumCost = 0, sumMass = 0;
        bomRows.forEach((tr) => {{
          const vis = (!sub || tr.getAttribute("data-sub") === sub) && (!q || tr.innerText.toLowerCase().includes(q));
          tr.style.display = vis ? "" : "none";
          if (vis) {{
            shown++;
            sumCost += parseFloat(tr.getAttribute("data-cost") || "0") || 0;
            sumMass += parseFloat(tr.getAttribute("data-mass") || "0") || 0;
          }}
        }});
        if (bomCount) bomCount.textContent = "SHOWING " + shown + "/" + bomRows.length + " · $" + Math.round(sumCost).toLocaleString("en-US") + " · " + sumMass.toFixed(3) + " KG";
      }}
      if (bomSearch && bomSub) {{ bomSearch.addEventListener("input", filterBom); bomSub.addEventListener("change", filterBom); }}

      // LEGO Assembly checkboxes + progress bar (Chapter 10)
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

      // Exploded Assembly inline player (Chapter 04)
      const EXP_FRAMES = {exp_frames_json};
      const EXP_LABELS = ["100% EXPLODED", "78% EXPLODED", "54% EXPLODED", "30% EXPLODED", "12% CONVERGING", "0% ASSEMBLED"];
      if (EXP_FRAMES.length) {{
        let expIdx = 0, expDir = 1, expPlaying = true;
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

      // Robotics 101 module mastery progress bar (Chapter 13)
      const r101Checks = Array.from(document.querySelectorAll(".r101-check"));
      const r101Lbl = document.getElementById("r101ProgressLabel");
      const r101Bar = document.getElementById("r101ProgressBar");
      function syncR101Progress() {{
        const done = r101Checks.filter((c) => c.checked).length;
        const pct = r101Checks.length ? (done / r101Checks.length) * 100 : 0;
        if (r101Lbl) r101Lbl.textContent = done + " / " + r101Checks.length + " MODULES MASTERED";
        if (r101Bar) r101Bar.style.width = pct.toFixed(1) + "%";
      }}
      r101Checks.forEach((cb) => {{
        const key = cb.getAttribute("data-key");
        const card = cb.closest(".mod-card");
        try {{ if (localStorage.getItem(key) === "1") {{ cb.checked = true; if (card) card.classList.add("completed"); }} }} catch (e) {{}}
        cb.addEventListener("change", () => {{
          if (card) card.classList.toggle("completed", cb.checked);
          try {{ localStorage.setItem(key, cb.checked ? "1" : "0"); }} catch (e) {{}}
          syncR101Progress();
        }});
      }});
      syncR101Progress();

      // Robotics 101 Jargon Decoder live search & category filter (Chapter 13)
      const gSearch = document.getElementById("glossSearch");
      const gCat = document.getElementById("glossCat");
      const gCount = document.getElementById("glossCount");
      const gRows = Array.from(document.querySelectorAll("#glossTable tbody tr"));
      function filterGloss() {{
        const q = (gSearch.value || "").toLowerCase().trim();
        const cat = gCat.value || "";
        let shown = 0;
        gRows.forEach((tr) => {{
          const vis = (!cat || tr.getAttribute("data-gcat") === cat) && (!q || tr.innerText.toLowerCase().includes(q));
          tr.style.display = vis ? "" : "none";
          if (vis) shown++;
        }});
        if (gCount) gCount.textContent = "Showing " + shown + "/" + gRows.length + " terms";
      }}
      if (gSearch && gCat) {{ gSearch.addEventListener("input", filterGloss); gCat.addEventListener("change", filterGloss); }}

      showChapter((location.hash || "#intro").slice(1), false);
    }})();
    {COPY_JS}
    {LIGHTBOX_JS}
  </script>
</body>
</html>
"""
    out_p.write_text(html_doc, encoding="utf-8")
    return out_p
