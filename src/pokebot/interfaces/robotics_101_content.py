"""POKEBOT ROBOTICS 101 — Textbook Lecture Content (`M01–M07`, `T01–T03`, Glossary).

Pedagogical structure modeled directly on:
  - ETH Zurich *Robot Dynamics* (Marco Hutter & Roland Siegwart)
  - MIT 6.8210 *Underactuated Robotics* (Russ Tedrake)
  - Northwestern *Modern Robotics* (Kevin Lynch & Frank Park)
  - UC Berkeley CS 285 *Deep Reinforcement Learning* (Sergey Levine)

Hard Editorial Rules Enforced Across Every Lecture:
  1. Real chapter introduction & learning objectives before any math.
  2. One concept per numbered section (§X.1, §X.2, ...) — zero run-on buzzword walls.
  3. Every equation carries a real mathematical title AND an always-visible
     Notation & Dimensions table directly underneath (hover adds quick Hitmonlee #106 lookup).
  4. Worked numerical examples use Given -> Step 1 -> Step 2 -> ... -> Takeaway formatting.
  5. Every concept connects cleanly back to real Hitmonlee #106 code, hardware, and labs.
"""

from __future__ import annotations

import html as html_lib
from typing import Any


def _esc(val: Any) -> str:
    return html_lib.escape(str(val), quote=True)


def sym(text_html: str, role: str, name: str, units: str, meaning: str, hitmonlee_num: str) -> str:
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


def mat2(a: str, b: str, c: str, d: str) -> str:
    """Clean CSS-rendered 2x2 textbook matrix (never ugly inline [[a,b],[c,d]])."""
    return (
        '<span class="m-mat" aria-label="2 by 2 matrix">'
        '<span class="m-mat-grid m-cols-2">'
        f"<span>{a}</span><span>{b}</span>"
        f"<span>{c}</span><span>{d}</span>"
        "</span></span>"
    )


def colvec(*entries: str) -> str:
    """Clean CSS-rendered column vector."""
    cells = "".join(f"<span>{e}</span>" for e in entries)
    return (
        '<span class="m-mat" aria-label="column vector">'
        f'<span class="m-mat-grid m-cols-1">{cells}</span></span>'
    )


def frac(num: str, den: str) -> str:
    """Clean textbook stacked fraction."""
    return f'<span class="m-frac"><span class="m-num">{num}</span><span class="m-den">{den}</span></span>'


def get_robotics_101_curriculum() -> dict[str, Any]:
    """Return structured Track A, Track B, Track C textbook chapters and Glossary."""

    # =========================================================================
    # TRACK A — PHYSICAL & CLASSICAL FOUNDATIONS (M01 -> M03)
    # =========================================================================
    modules_a: list[dict[str, Any]] = [
        {
            "id": "M01",
            "chap_num": 1,
            "track": "Track A · Physical Foundations",
            "cat": "DYNAMICS & ACTUATORS",
            "cat_cls": "",
            "title": "Floating-Base Rigid-Body Dynamics, Parallel Ankles & QDD Actuators",
            "short": "Dynamics & QDD",
            "time": "Brief 25 min · Full Lecture + Lab 2.5 hrs",
            "prereqs": "Classical Lagrangian mechanics, linear algebra (matrix transpose & inverse)",
            "why": "Explains why a bipedal humanoid is fundamentally underactuated, why Hitmonlee #106 moves ankle motors up into the shins via twin rear pushrods, and why low-gear-ratio Quasi-Direct-Drive (QDD) motors survive jump landings that shatter industrial gears.",
            "intro": [
                "An industrial robot arm on a factory floor is bolted to a concrete slab: every degree of freedom has a motor directly attached to it. A bipedal humanoid has no bolts to the floor. Its torso floats freely in 3D space, and the only way it can accelerate its center of mass or keep from falling is by pushing against the ground through its feet.",
                "In this first lecture, we bridge standard Lagrangian mechanics to modern legged robotics. We introduce floating-base coordinates cleanly, inspect every term of the manipulator equations of motion, derive the 2×2 Jacobian of Hitmonlee's twin rear ankle pushrods, and examine why low-gear-ratio Quasi-Direct-Drive (QDD) actuators replaced high-geared industrial servos in modern humanoids.",
            ],
            "objectives": [
                "Distinguish floating-base generalized coordinates <code>q</code> from generalized velocities <code>u</code> and explain why the top 6 rows of humanoid dynamics have zero direct motor torque.",
                "Read every matrix and vector in the floating-base equations of motion — including dimensions, SI units, and physical origin.",
                "Compute pushrod axial forces from desired ankle pitch/roll torques using virtual work (<code>τ = J<sub>a</sub><sup>T</sup> f<sub>rods</sub></code>) and check Euler buckling vs. material yield.",
                "Explain why reflected rotor inertia scales as <code>N<sup>2</sup></code> and how 20 kHz MIT-mode impedance control works inside each RobStride drive.",
            ],
            "sections": [
                {
                    "sec": "§1.1",
                    "title": "Why a Humanoid Is Not Bolted to the Floor (Configuration & Velocity)",
                    "depth": "brief",
                    "paras": [
                        "Following ETH Zürich's <em>Robot Dynamics</em> convention, we describe a humanoid's full pose by combining its unactuated 6-DOF torso (called the <strong>floating base</strong>) with its <code>n</code> internal motor joints. For Hitmonlee #106, there are <code>n = 34</code> actuated joints (22 limb QDD joints + 12 finger joints).",
                        "Because 3D orientation cannot be differentiated simply by subtracting Euler angles (which suffer from gimbal lock), robotics separates <strong>generalized positions</strong> <code>q</code> (using a 4-number unit quaternion for torso orientation) from <strong>generalized velocities</strong> <code>u</code> (using the 3D angular velocity vector <code>ω<sub>B</sub></code>).",
                    ],
                    "equation": {
                        "num": "Eq. 1.1",
                        "title": "Floating-Base Generalized Coordinates & Velocities",
                        "math": (
                            f"{sym('q', 'state', 'Generalized Position Vector', 'ℝ⁴¹ (3 + 4 + 34)', 'Full robot configuration: torso position, unit quaternion orientation, and n joint angles.', '41 values: 3 pos + 4 quat + 34 joints')} = "
                            f"{colvec('r<sub>B</sub>', 'φ<sub>B</sub>', 'q<sub>j</sub>')} &nbsp;&nbsp;,&nbsp;&nbsp;&nbsp; "
                            f"{sym('u', 'state', 'Generalized Velocity Vector', 'ℝ⁴⁰ (6 + 34)', 'Torso linear velocity, torso angular velocity, and n joint angular rates.', '40 values: 6 base twist + 34 joint velocities')} = "
                            f"{colvec('v<sub>B</sub>', 'ω<sub>B</sub>', 'q̇<sub>j</sub>')}"
                        ),
                        "notation": [
                            ("q", "state", "ℝ<sup>3</sup> × S<sup>3</sup> × ℝ<sup>n</sup>", "Full generalized position vector (41 values on Hitmonlee #106: 3 torso pos + 4 unit-quat + 34 joints)."),
                            ("u", "state", "ℝ<sup>6+n</sup>", "Full generalized velocity vector (40 values on Hitmonlee #106: 6 base twist + 34 joint rates)."),
                            ("r<sub>B</sub>", "state", "ℝ<sup>3</sup> (m)", "Position of the torso (floating base) origin in the world frame."),
                            ("φ<sub>B</sub>", "state", "S<sup>3</sup> ⊂ ℝ<sup>4</sup> (quat)", "Unit-quaternion orientation of the torso in SO(3) (avoids Euler gimbal lock)."),
                            ("q<sub>j</sub>, q̇<sub>j</sub>", "state", "ℝ<sup>n</sup> (rad, rad/s)", "Internal actuated joint angles and angular velocities (n = 34 on Hitmonlee #106)."),
                            ("v<sub>B</sub>, ω<sub>B</sub>", "state", "ℝ<sup>3</sup> (m/s, rad/s)", "Linear and angular velocity of the floating torso base."),
                        ],
                    },
                },
                {
                    "sec": "§1.2",
                    "title": "The Floating-Base Equations of Motion (Manipulator Equations)",
                    "depth": "brief",
                    "paras": [
                        "Applying the Euler–Lagrange equations to the kinetic energy <code>T(q, u) = ½ u<sup>T</sup>M(q)u</code> and gravitational potential energy <code>V(q)</code> yields the foundational differential equation of all rigid-body robotics. Every physics engine — MuJoCo, Isaac Sim, Drake, Pinocchio — integrates this exact equation at 500–1000 Hz.",
                        "Look closely at the right-hand side. There are two force sources: internal motor torques <code>S<sup>T</sup>τ</code> and external contact forces <code>J<sub>c</sub><sup>T</sup>f<sub>ext</sub></code> from the floor. Because no jetpack or floor bolt is attached to the torso, the first 6 rows of <code>S<sup>T</sup></code> are strictly zero — making every walking humanoid <strong>underactuated</strong>.",
                    ],
                    "equation": {
                        "num": "Eq. 1.2",
                        "title": "Floating-Base Manipulator Equations of Motion",
                        "math": (
                            f"{sym('M(q)', 'param', 'Generalized Mass / Inertia Matrix', 'ℝ⁴⁰ˣ⁴⁰ [kg, kg·m, kg·m²]', 'Symmetric positive-definite inertia matrix coupling torso translation, rotation, and all 34 joints.', '38.955 kg total; includes N² I_rotor armature')} "
                            f"{sym('u̇', 'state', 'Generalized Acceleration', 'ℝ⁴⁰ [m/s², rad/s²]', 'Time derivative of generalized velocity u (base accel + joint accel).', 'Up to 45 rad/s² during Hayyaa kick')} + "
                            f"{sym('C(q, u)u', 'state', 'Coriolis & Centrifugal Torques', 'ℝ⁴⁰ [N, N·m]', 'Velocity-dependent cross-coupling forces between swinging links.', 'Dominant during rapid leg swing & Siuuu spin')} + "
                            f"{sym('g(q)', 'env', 'Gravity Vector', 'ℝ⁴⁰ [N, N·m]', 'Static gravitational forces/torques derived from ∂V/∂q.', '~38 N·m continuous knee hold in deep squat')} = "
                            f"{sym('S<sup>T</sup>', 'param', 'Actuator Selection Matrix', 'ℝ⁴⁰ˣ³⁴ [unitless]', 'Zero in top 6 rows (unactuated base), identity in bottom 34 rows (motors).', 'Top 6 rows = 0, bottom 34 rows = I')} "
                            f"{sym('τ', 'act', 'Joint Actuator Torques', 'ℝ³⁴ [N·m]', 'Torques commanded to the 22 RobStride QDD + 12 Dynamixel actuators.', 'RS-04 peak 120 N·m; RS-03 60 N·m; RS-00 14 N·m')} + "
                            f"{sym('J<sub>c</sub><sup>T</sup>(q)', 'param', 'Contact Jacobian Transpose', 'ℝ⁴⁰ˣᵐ [1, m]', 'Maps external foot/hand contact forces into base forces (dimensionless) and joint torques (lever arm m).', 'Links 8 sole contact points to leg joints')} "
                            f"{sym('f<sub>ext</sub>', 'env', 'External Contact Forces', 'ℝᵐ [N]', 'Stacked m-dimensional external ground reaction forces (m = 3 per point contact).', '1g standing GRF = 382.1 N; 4g drop = 1,528 N')}"
                        ),
                        "notation": [
                            ("M(q)", "param", "ℝ<sup>(6+n)×(6+n)</sup>", "Symmetric positive-definite inertia matrix (mixed SI blocks: kg for base translation, kg·m coupling, kg·m² for rotations/joints)."),
                            ("u̇", "state", "ℝ<sup>6+n</sup>", "Generalized accelerations (torso linear/angular + joint angular accelerations)."),
                            ("C(q, u)u", "state", "ℝ<sup>6+n</sup>", "Velocity-squared centrifugal and Coriolis coupling torques."),
                            ("g(q)", "env", "ℝ<sup>6+n</sup>", "Gravitational force/torque vector (gradient of potential energy V(q))."),
                            ("S<sup>T</sup>", "param", "ℝ<sup>(6+n)×n</sup>", "Selection matrix: top 6 rows are 0 (torso has no direct thruster), bottom n rows are I<sub>n</sub>."),
                            ("τ", "act", "ℝ<sup>n</sup> (N·m)", "Internal joint motor torques (n = 34 actuated joints on Hitmonlee #106)."),
                            ("J<sub>c</sub><sup>T</sup>(q)", "param", "ℝ<sup>(6+n)×m</sup>", "Contact Jacobian transpose (dimensionless for base translation rows, lever arm [m] for rotational/joint rows)."),
                            ("f<sub>ext</sub>", "env", "ℝ<sup>m</sup> (N)", "Stacked external contact forces of dimension m (e.g., 3 force components per active contact point)."),
                        ],
                    },
                    "insight": "<strong>Why Simulators Are Fast (O(N) vs. O(N³)):</strong> Naively forming and inverting a 40×40 matrix M(q) costs O(N³) operations. Modern simulators (MuJoCo, Pinocchio) use Roy Featherstone's recursive Articulated Body Algorithm (ABA) in spatial 6D algebra to compute forward dynamics in <strong>O(N)</strong> linear time — keeping 500 Hz simulation effortless on a laptop.",
                },
                {
                    "sec": "§1.3",
                    "title": "Closed-Chain Parallel Ankles & the Principle of Virtual Work",
                    "depth": "full",
                    "paras": [
                        "Placing two heavy motors right at the ankle makes the lower leg sluggish to swing (high distal inertia) and bulky near the floor. Instead, Hitmonlee #106 mounts both ankle actuators high up in the shin and connects them to the foot through <strong>twin rear 7075-T6 aluminum pushrods</strong>.",
                        "Because both motors cooperate in a closed kinematic loop, we map motor pushrod forces <code>f<sub>L</sub>, f<sub>R</sub></code> into ankle pitch torque <code>τ<sub>pitch</sub></code> and ankle roll torque <code>τ<sub>roll</sub></code> via the principle of virtual work (<code>τ = J<sub>a</sub><sup>T</sup> f</code>). Pushing both rods together produces pure pitch; pushing them in opposite directions produces pure roll.",
                    ],
                    "equation": {
                        "num": "Eq. 1.3",
                        "title": "Parallel Ankle Pushrod Statics (Virtual Work)",
                        "math": (
                            f"{colvec('τ<sub>pitch</sub>', 'τ<sub>roll</sub>')} = "
                            f"{mat2('r<sub>p</sub>', 'r<sub>p</sub>', '+r<sub>r</sub>', '−r<sub>r</sub>')} "
                            f"{colvec('f<sub>L</sub>', 'f<sub>R</sub>')}"
                        ),
                        "notation": [
                            ("τ<sub>pitch</sub>, τ<sub>roll</sub>", "act", "N·m", "Desired sagittal pitch and lateral roll torque about the ankle universal joint."),
                            ("r<sub>p</sub>", "param", "m (46 mm)", "Fore-aft pitch moment arm from ankle pivot to rear pushrod clevis."),
                            ("r<sub>r</sub>", "param", "m (28 mm)", "Lateral half-spacing from ankle centerline to left/right pushrods."),
                            ("f<sub>L</sub>, f<sub>R</sub>", "act", "N", "Axial tension/compression forces carried by the left and right 7075-T6 pushrods."),
                        ],
                    },
                    "anim": ("anim_m01_ankle_jacobian", "FIG 1.1 // PARALLEL ANKLE PUSHROD KINEMATICS", "Common-mode rod motion drives pure pitch; differential motion drives pure roll."),
                },
                {
                    "sec": "§1.4",
                    "title": "Quasi-Direct-Drive (QDD) Actuators & 20 kHz MIT Impedance Mode",
                    "depth": "brief",
                    "paras": [
                        "Electric motors spin fast with modest torque, so every robot joint uses a gearbox of ratio <code>N</code>. Because the motor rotor spins <code>N</code> times faster than the output joint (<code>ω<sub>rotor</sub> = N ω<sub>joint</sub></code>), rotor kinetic energy is <code>½ I<sub>rotor</sub> (N ω<sub>joint</sub>)² = ½ (N² I<sub>rotor</sub>) ω<sub>joint</sub>²</code> — multiplying apparent rotor inertia at the output shaft by <strong><code>N<sup>2</sup></code></strong> (called <strong>reflected inertia</strong> or <code>armature</code> in MuJoCo).",
                        "Traditional industrial arms use <code>100:1</code> harmonic drives (<code>N<sup>2</sup> = 10,000×</code>), which behave like rigid hammers on foot impact and shatter gear teeth during jumps. Modern humanoids use <strong>Quasi-Direct-Drive (QDD)</strong> actuators — large-diameter brushless DC (BLDC) pancake motors paired with low <code>6:1–10:1</code> planetary gears (<code>N<sup>2</sup> = 36–100×</code>). They stay backdrivable, absorb landing shock naturally, and estimate torque directly from motor current (<code>τ = K<sub>t</sub> I</code>, where <code>K<sub>t</sub></code> is the motor torque constant in N·m/A).",
                        "Rather than streaming raw pulse-width modulation (PWM) voltages over our high-speed CAN-FD motor bus, each RobStride drive runs an internal 20 kHz Field-Oriented Control (FOC) impedance law called <strong>MIT Mode</strong>. Our Jetson sends five compact numbers per joint <code>i</code> at 500 Hz, and the drive closes the high-speed spring-damper loop locally:",
                    ],
                    "equation": {
                        "num": "Eq. 1.4",
                        "title": "MIT-Mode Joint Impedance Control Law (20 kHz On-Drive)",
                        "math": (
                            f"{sym('τ<sub>cmd</sub>', 'act', 'Commanded Motor Torque', 'N·m', 'Instantaneous torque applied by the motor FOC current loop.', 'Clamped to RS-04 120 N·m / RS-03 60 N·m')} = "
                            f"{sym('K<sub>p</sub>', 'param', 'Proportional Stiffness', 'N·m/rad', 'Virtual torsional spring constant pulling joint toward target angle.', 'Typical hip Kp = 80–160 N·m/rad')}("
                            f"{sym('q<sub>i</sub>*', 'act', 'Target Joint Angle', 'rad', 'Desired angle for joint i commanded from L1 controller at 500 Hz.', 'Packed as 16-bit uint in wire_codecs.py')} − "
                            f"{sym('q<sub>i</sub>', 'state', 'Measured Joint Angle', 'rad', 'Live magnetic encoder reading on joint i shaft.', '14-bit onboard magnetic encoder')}) + "
                            f"{sym('K<sub>d</sub>', 'param', 'Derivative Damping', 'N·m·s/rad', 'Virtual damper dissipating oscillation energy.', 'Typical hip Kd = 3.0–6.0 N·m·s/rad')}("
                            f"{sym('q̇<sub>i</sub>*', 'act', 'Target Joint Velocity', 'rad/s', 'Desired joint angular rate (0 for static stance holds).', 'Packed as 12-bit uint in CAN-FD frame')} − "
                            f"{sym('q̇<sub>i</sub>', 'state', 'Measured Joint Velocity', 'rad/s', 'Live motor velocity estimated inside the drive.', 'Measured at 20 kHz FOC loop')}) + "
                            f"{sym('τ<sub>ff</sub>', 'act', 'Feedforward Torque', 'N·m', 'Direct gravity/dynamics torque bypassing position error.', 'Enables compliant zero-stiffness torque control')}"
                        ),
                        "notation": [
                            ("τ<sub>cmd</sub>", "act", "N·m", "Total electromagnetic torque commanded to joint i (clamped to actuator peak torque)."),
                            ("K<sub>p</sub>, K<sub>d</sub>", "param", "N·m/rad, N·m·s/rad", "Virtual spring stiffness and damping gains executed at 20 kHz on the motor drive."),
                            ("q<sub>i</sub>*, q̇<sub>i</sub>*", "act", "rad, rad/s", "Desired angle and velocity for joint i sent from the Jetson every 2 ms over CAN-FD."),
                            ("q<sub>i</sub>, q̇<sub>i</sub>", "state", "rad, rad/s", "Actual joint angle and angular velocity read by the motor's onboard magnetic encoder."),
                            ("τ<sub>ff</sub>", "act", "N·m", "Feedforward torque term (e.g., gravity compensation or direct RL torque command)."),
                        ],
                    },
                },
            ],
            "worked_example": {
                "title": "Example 1.1 — Sizing Hitmonlee #106's Ankle Pushrods for a 4g Drop Landing",
                "problem": "Hitmonlee #106 (mass 38.955 kg) lands symmetrically from a jump at 4g peak deceleration. Determine the peak compressive force in each rear ankle pushrod and identify whether material yield or Euler column buckling governs failure.",
                "given": [
                    "Robot mass <code>m = 38.955 kg</code>, peak symmetric landing deceleration <code>4g</code> (<code>2g</code> per foot).",
                    "Center-of-pressure offsets on sole: <code>d<sub>x</sub> = 0.090 m</code> (pitch), <code>d<sub>y</sub> = 0.030 m</code> (roll).",
                    "Ankle pushrod geometry: pitch lever <code>r<sub>p</sub> = 0.046 m</code>, roll half-spacing <code>r<sub>r</sub> = 0.028 m</code>.",
                    "Pushrod stock: solid Ø10 mm × <code>L = 0.320 m</code> 7075-T6 aluminum (<code>E = 71.7 GPa</code>, <code>σ<sub>y</sub> = 503 MPa</code>).",
                ],
                "steps": [
                    ("Step 1 — Vertical ground reaction force per foot", "F<sub>foot</sub> = ½ × 4 m g = 2 × 38.955 × 9.80665 = <strong>764.0 N</strong>"),
                    ("Step 2 — Resulting ankle pitch & roll moments", "τ<sub>pitch</sub> = F<sub>foot</sub> · d<sub>x</sub> = 764.0 × 0.090 = <strong>68.8 N·m</strong><br/>τ<sub>roll</sub> = F<sub>foot</sub> · d<sub>y</sub> = 764.0 × 0.030 = <strong>22.9 N·m</strong>"),
                    ("Step 3 — Invert the 2×2 parallel ankle Jacobian (Eq. 1.3)", "f<sub>L</sub> = τ<sub>pitch</sub>/(2 r<sub>p</sub>) + τ<sub>roll</sub>/(2 r<sub>r</sub>) = 68.8/0.092 + 22.9/0.056 = 747.8 + 408.9 = <strong>1,156.7 N</strong><br/>f<sub>R</sub> = τ<sub>pitch</sub>/(2 r<sub>p</sub>) − τ<sub>roll</sub>/(2 r<sub>r</sub>) = 747.8 − 408.9 = <strong>338.9 N</strong>"),
                    ("Step 4 — Check axial yield vs. Euler critical buckling (pinned-pinned K = 1)", "Area A = π(5.0 mm)² = 78.54 mm² &nbsp;⇒&nbsp; σ = 1,156.7 N / 78.54 mm² = <strong>14.7 MPa</strong> &nbsp;⇒&nbsp; SF<sub>yield</sub> = 503 / 14.7 = <strong>34.2×</strong><br/>Second moment I = π d⁴ / 64 = 4.909×10⁻¹⁰ m⁴ &nbsp;⇒&nbsp; P<sub>cr</sub> = π² E I / L² = <strong>3,392 N</strong> &nbsp;⇒&nbsp; SF<sub>buck</sub> = 3,392 / 1,156.7 = <strong>2.93×</strong>"),
                ],
                "takeaway": "Axial stress is barely 3% of aluminum yield (34.2× margin), yet <strong>Euler buckling</strong> drops the true safety factor to <strong>2.93×</strong> (still safely above our 2.0× gate). On long, slender robotic linkages, buckling — not material yield — almost always dictates diameter.",
            },
            "ext": [
                ("ETH ZÜRICH NOTES", "Marco Hutter & Roland Siegwart — Robot Dynamics Lecture Notes", "The clearest concise graduate derivation of floating-base coordinates (q vs. u), selection matrix Sᵀ, and contact Jacobians.", "https://arxiv.org/abs/1705.05065"),
                ("TEXTBOOK + VIDEOS", "Kevin Lynch & Frank Park — Modern Robotics (Ch. 3, 5, 8)", "Pairs 5-minute lightboard videos with a free PDF covering SE(3), Jacobians, Lagrangian dynamics, and Section 8.9 reflected gear inertia.", "https://hades.mech.northwestern.edu/index.php/Modern_Robotics"),
                ("HARDWARE THESIS", "Ben Katz — A Low Cost Modular Actuator for Dynamic Robots (MIT)", "The engineering thesis that created the modern Quasi-Direct-Drive (QDD) + MIT-mode CAN architecture used in Hitmonlee's RobStride motors.", "https://dspace.mit.edu/handle/1721.1/118671"),
            ],
            "code": ["src/pokebot/hal/robstride_can.py", "src/pokebot/hal/wire_codecs.py", "src/pokebot/hal/actuator_specs.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab01_ankle_pushrod_jacobian.py",
            "lab_desc": "Builds Hitmonlee's 2×2 parallel ankle Jacobian in Python, verifies pure-pitch vs. pure-roll force splits, and reproduces both the 34.2× yield and 2.93× Euler buckling safety factors above.",
            "exams": [
                ("QUANTITATIVE", "In Example 1.1 (combined 4g landing: <code>τ<sub>pitch</sub> = 68.8 N·m</code>, <code>τ<sub>roll</sub> = 22.9 N·m</code>), suppose a CAD edit halves the ankle pitch lever arm <code>r<sub>p</sub></code> from <code>46 mm</code> to <code>23 mm</code> while keeping <code>r<sub>r</sub> = 28 mm</code> and rod length <code>L = 320 mm</code> unchanged. Compute the new peak pushrod force <code>f<sub>L</sub></code> and Euler buckling safety factor <code>SF<sub>buck</sub></code>.", "Halving <code>r<sub>p</sub></code> doubles the pitch force share from <code>747.8 N</code> to <code>1,495.6 N</code> while the roll share stays <code>408.9 N</code>: <code>f<sub>L</sub> = 1,495.6 + 408.9 = <strong>1,904.5 N</strong></code>. Since <code>P<sub>cr</sub> = 3,392 N</code> is unchanged, <code>SF<sub>buck</sub> = 3,392 / 1,904.5 = <strong>1.78×</strong></code> — dropping below our <code>2.0×</code> structural gate! (Under pure pitch alone, <code>SF<sub>buck</sub></code> halves cleanly from <code>4.54× → 2.27×</code>.)"),
                ("BUG-SPOTTING", "A developer forgets to populate rotor reflected inertia (<code>armature = N²·I<sub>rotor</sub></code>) in MuJoCo for a 9:1 hip motor. The simulated leg swings smoothly, but the real metal leg vibrates violently under the same <code>K<sub>p</sub></code> gain. Why?", "Without <code>81× I<sub>rotor</sub></code> in the simulator's mass matrix <code>M(q)</code>, the simulated joint has artificially low inertia, letting the developer pick overly aggressive PD gains that ring when confronted with the real drivetrain's effective inertia."),
                ("CONFERENCE DEFENSE", "Why does Hitmonlee #106 use 9:1 QDD actuators in its legs instead of compact 100:1 harmonic drives?", "A 100:1 harmonic drive multiplies reflected inertia by <code>10,000×</code> (vs. <code>81×</code> for 9:1 QDD), creating rigid impact hammers that chip gear teeth during jumps and lose clean current-based torque transparency."),
            ],
        },
        {
            "id": "M02",
            "chap_num": 2,
            "track": "Track A · Physical Foundations",
            "cat": "MECHATRONICS & RTOS",
            "cat_cls": "",
            "title": "48 V Power Electronics, Winding Thermodynamics & 500 Hz Real-Time Loops",
            "short": "Electronics & RT",
            "time": "Brief 20 min · Full Lecture + Lab 2.0 hrs",
            "prereqs": "Basic circuits (Ohm's law, power), 1st-order ODEs, Laplace/frequency intuition",
            "why": "Explains why jump landings turn motors into generators that can fry a 60 V inverter bus, why motor copper heats quadratically with torque, and why a 2-second LLM response must NEVER block the 500 Hz motor thread.",
            "intro": [
                "Equations of motion assume ideal torque sources that appear instantaneously with infinite endurance. Real humanoid hardware lives inside three harsh electromechanical boundaries: voltage ceilings during regenerative braking, copper heat buildup inside motor windings, and communication delay across the digital motor bus.",
                "This lecture walks cleanly through each boundary in order: how a 57 V over-voltage brake chopper protects Hitmonlee's 48 V bus, how lumped thermal ODEs govern torque derating in Singapore's 35 °C humidity, and why even a 12 ms CAN-FD bus delay turns a stable leg into a violent oscillator.",
            ],
            "objectives": [
                "Model winding temperature rise using a 1st-order lumped thermal circuit and explain positive thermal feedback from copper resistance <code>R(T)</code>.",
                "Calculate exact phase-margin loss <code>Δφ = −ω<sub>c</sub> Δt<sub>bus</sub></code> from transport delay and size maximum allowable CAN-FD latency.",
                "Explain why a fully charged Li-Ion BMS trips charge-disconnect during regenerative jump landings — requiring a 57 V brake chopper.",
                "Design lock-free producer-consumer isolation between slow 1 Hz L4 LLM threads and the deterministic 500 Hz L0 hardware spine.",
            ],
            "sections": [
                {
                    "sec": "§2.1",
                    "title": "Winding Thermodynamics: Why Double the Torque Means 4× the Heat",
                    "depth": "brief",
                    "paras": [
                        "In a permanent-magnet brushless motor, electromagnetic torque is proportional to stator current (<code>τ = K<sub>t</sub> I</code>, where <code>K<sub>t</sub></code> is the motor torque constant), whereas ohmic copper heating scales with current <em>squared</em> (<code>P<sub>loss</sub> = I² R</code>). Holding twice the squat torque therefore dumps <strong>four times</strong> the heat into the stator windings.",
                        "Worse still, copper's electrical resistance rises by <code>+0.39% per °C</code> — hotter windings create higher resistance, which creates even more heat at the same torque. We model stator temperature with a first-order thermal RC circuit (energy balance between Joule heating and convective cooling to ambient air):",
                    ],
                    "equation": {
                        "num": "Eq. 2.1",
                        "title": "Lumped Motor Winding Thermal Energy Balance",
                        "math": (
                            f"{sym('C<sub>th</sub>', 'param', 'Thermal Capacitance', 'J/K', 'Effective heat capacity of the copper stator and aluminum housing.', 'RS-04 thermal time constant τth ≈ 40 s')} "
                            f"{frac('dT', 'dt')} = "
                            f"{sym('I<sup>2</sup>', 'act', 'Squared Phase Current', 'A²', 'Because τ = Kt I, Joule heat scales quadratically with torque.', '3× peak burst = 9× heating rate!')} "
                            f"{sym('R(T)', 'param', 'Temp-Dependent Resistance', 'Ω', 'Copper resistance increases +0.39%/°C (positive thermal feedback).', '+27% higher R at 100°C vs 30°C SG ambient')} − "
                            f"{frac(sym('T', 'state', 'Winding Temperature', '°C', 'Live stator NTC temperature polled over CAN-FD.', 'Derate 85°C · Cut 100°C · Resume 72°C') + ' − ' + sym('T<sub>amb</sub>', 'env', 'Ambient Air Temp', '°C', 'Surrounding air temperature.', 'Singapore outdoor = 35°C; bay ≤ 44.5°C'), sym('R<sub>th</sub>', 'param', 'Thermal Resistance', 'K/W', 'Thermal impedance from stator windings to cooling airflow.', '3 W/mK TIM pads + 2× Delta blowers'))}"
                        ),
                        "notation": [
                            ("C<sub>th</sub>", "param", "J/K", "Lumped thermal capacitance of the stator copper and housing."),
                            ("T, T<sub>amb</sub>", "state / env", "°C", "Instantaneous winding temperature and surrounding ambient air temperature."),
                            ("I", "act", "A", "Effective stator current (proportional to commanded torque τ / K<sub>t</sub>)."),
                            ("R(T)", "param", "Ω", "Temperature-dependent copper resistance: R(T) = R<sub>25</sub>[1 + 0.00393(T − 25)]."),
                            ("R<sub>th</sub>", "param", "K/W", "Thermal resistance from winding to ambient air (lower = better cooling)."),
                        ],
                    },
                },
                {
                    "sec": "§2.2",
                    "title": "Digital Transport Delay & Why Sluggish Buses Destroy Balance",
                    "depth": "brief",
                    "paras": [
                        "Think of pushing a child on a swing: if your push arrives half a cycle late, damping turns into violent amplification. In closed-loop motor control, every millisecond spent serializing CAN-FD frames, polling encoders, and holding the last digital command constant between ticks (<strong>Zero-Order Hold, ZOH</strong>, adding half a sample period <code>0.5 T<sub>s</sub></code>) adds a pure transport delay <code>Δt<sub>bus</sub></code>.",
                        "In the frequency domain, a pure delay <code>e<sup>−s Δt</sup></code> leaves loop gain completely unchanged while subtracting phase linearly with frequency. The stiffer your joint gains (higher crossover frequency <code>ω<sub>c</sub></code>), the smaller the delay your robot can tolerate before oscillating uncontrollably:",
                    ],
                    "equation": {
                        "num": "Eq. 2.2",
                        "title": "Phase Margin Erosion from Bus Transport Delay",
                        "math": (
                            f"{sym('Δφ', 'state', 'Phase Margin Loss', 'rad', 'Stability margin directly consumed by round-trip digital delay.', '2 ms CAN loses 4.6°; 12 ms loses 27.5° @ 40 rad/s')} = − "
                            f"{sym('ω<sub>c</sub>', 'param', 'Gain Crossover Frequency', 'rad/s', 'Closed-loop bandwidth where open-loop gain crosses 1 (rises with stiffness Kp).', 'Stiff 500 Hz hip/ankle loop ≈ 40–65 rad/s')} · "
                            f"{sym('Δt<sub>bus</sub>', 'env', 'Total Transport Delay', 's', 'CAN-FD round-trip plus half-period zero-order hold (0.5 Ts).', 'Hitmonlee 500 Hz CAN-FD = 0.002 s (2.0 ms)')}"
                        ),
                        "notation": [
                            ("Δφ", "state", "rad", "Reduction in closed-loop phase margin in radians (multiply by 180/π for degrees; hitting 0° causes sustained oscillation)."),
                            ("ω<sub>c</sub>", "param", "rad/s", "Open-loop gain crossover frequency (increases with steeper proportional stiffness K<sub>p</sub>)."),
                            ("Δt<sub>bus</sub>", "env", "s", "Total sensing + compute + fieldbus + ZOH delay in seconds (e.g., 0.002 s for 2 ms CAN-FD)."),
                        ],
                    },
                    "anim": ("anim_m02_can_delay_phase", "FIG 2.1 // EFFECT OF CAN-FD LATENCY ON JOINT STABILITY", "0 ms ideal (dashed) vs. 2 ms Hitmonlee CAN-FD (cleanly damped) vs. 12 ms bus delay (sustained oscillation)."),
                },
                {
                    "sec": "§2.3",
                    "title": "48 V Regenerative Spikes, the 57 V OVP Chopper & Hard-RT Isolation",
                    "depth": "full",
                    "paras": [
                        "Hitmonlee's <strong>13S4P</strong> Molicel P45B lithium-ion pack (13 cells in series for voltage, 4 parallel strings for current &amp; capacity) charges to <code>13 × 4.2 V = 54.6 V</code>. When the robot drops from a jump, back-driven leg motors act as generators pushing energy back onto the 48 V DC bus. If the battery is at 100% state-of-charge, the JBD Battery Management System (BMS) opens its charge MOSFETs to protect the cells — leaving regenerative current nowhere to go.",
                        "Without protection, bus voltage rockets past <code>60 V</code> in milliseconds and destroys the motor-drive inverter MOSFETs. Hitmonlee solves this with a dedicated <strong>57 V Over-Voltage Protection (OVP) brake chopper</strong> that switches a <code>1.0 Ω</code> power resistor across the DC bus the instant voltage crosses 57 V.",
                        "On the software side, our 500 Hz L0 motor spine has a strict <code>2.0 ms</code> frame budget. Slow L4 LLM or database threads must NEVER hold a lock shared with L0: we exchange state via lock-free atomic double-buffers in <code>scheduler.py</code>, backed by an independent bare-metal <code>STM32</code> hardware watchdog that opens the main battery contactor if the heartbeat stops for <code>&gt;50 ms</code>.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example 2.1 — Sizing the 57 V OVP Brake Chopper for a 0.40 m Jump Landing",
                "problem": "Hitmonlee #106 (38.955 kg) lands from a 0.40 m drop while its 13S4P battery is at 100% charge (BMS charge FETs open). Calculate how fast our 57 V / 1.0 Ω brake chopper dissipates the regenerative pulse.",
                "given": [
                    "Mass <code>m = 38.955 kg</code>, drop height <code>h = 0.40 m</code>, gravity <code>g = 9.80665 m/s²</code>.",
                    "Conservative regenerative electrical return fraction: <code>η<sub>regen</sub> = 50%</code>.",
                    "Chopper clamp voltage <code>V<sub>clamp</sub> = 57.0 V</code> (safely below RobStride 60.0 V limit), dump resistor <code>R<sub>dump</sub> = 1.0 Ω</code>.",
                ],
                "steps": [
                    ("Step 1 — Total gravitational potential energy released", "E<sub>mech</sub> = m g h = 38.955 × 9.80665 × 0.40 = <strong>152.8 J</strong>"),
                    ("Step 2 — Electrical energy pushed back onto the DC bus", "E<sub>elec</sub> = η<sub>regen</sub> · E<sub>mech</sub> = 0.50 × 152.8 = <strong>76.4 J</strong>"),
                    ("Step 3 — Instantaneous dump power of the 57 V / 1.0 Ω brake chopper", "P<sub>dump</sub> = V<sub>clamp</sub>² / R<sub>dump</sub> = 57.0² / 1.0 = <strong>3,249 W</strong>"),
                    ("Step 4 — Pulse absorption duration", "t<sub>pulse</sub> = E<sub>elec</sub> / P<sub>dump</sub> = 76.4 / 3,249 = <strong>23.5 ms</strong>"),
                ],
                "takeaway": "A single 1.0 Ω pulse-rated aluminum-housed resistor absorbs the entire jump-landing regeneration surge in <strong>23.5 ms</strong> — keeping the bus safely clamped at 57 V and protecting all 22 RobStride motor drives.",
            },
            "ext": [
                ("MIT COURSE", "Russ Tedrake — MIT 6.8210 Underactuated Robotics", "Connects physical torque saturation, energy shaping, and phase portraits directly to real electromechanical limits.", "https://underactuated.mit.edu/"),
                ("POWER ELECTRONICS", "Texas Instruments — BLDC FOC & Regenerative Bus Clamping Guide", "Practical industrial hardware guide covering inverter MOSFET ratings, back-EMF spikes, and brake chopper design.", "https://www.ti.com/motor-drivers/overview.html"),
            ],
            "code": ["src/pokebot/hal/bms_estop.py", "src/pokebot/hal/sim_to_real.py", "src/pokebot/os/scheduler.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab02_can_delay_and_thermal.py",
            "lab_desc": "Sweeps 0–12 ms CAN-FD latency to observe limit-cycle oscillation at 12 ms, verifies OVP chopper sizing, and runs ThermalI2tTracker into smooth winding derating.",
            "exams": [
                ("QUANTITATIVE", "A stiff ankle loop has crossover frequency <code>ω<sub>c</sub> = 60 rad/s</code> and <code>45°</code> of baseline phase margin at zero delay. At what bus delay <code>Δt<sub>bus</sub></code> (in ms) does phase margin reach <code>0°</code>?", "<code>45° = π/4 ≈ 0.7854 rad</code>. Setting <code>ω<sub>c</sub> Δt = 0.7854</code> yields <code>Δt = 0.7854 / 60 = 13.1 ms</code>. Hitmonlee's <code>2.0 ms</code> CAN-FD loses only <code>6.9°</code>, keeping strong stability margin."),
                ("BUG-SPOTTING", "Hitmonlee stands cleanly until a user asks a Mandarin question. While Ollama generates tokens for 1.8 s, the legs go limp and the STM32 watchdog trips E-Stop. What went wrong?", "A shared mutex or blocking call coupled the slow 1 Hz L4 LLM thread to the 500 Hz L0 loop, starving motor updates past 50 ms. Fix: lock-free atomic double-buffers + dedicated async LLM worker thread."),
                ("CONFERENCE DEFENSE", "Why can't Hitmonlee's 842 Wh battery just absorb 76 J of jump-landing regen energy without a brake chopper?", "At 100% SoC (54.6 V), the BMS opens its charge MOSFETs to protect the cells from overvoltage. With the battery disconnected from charging, back-EMF spikes the DC bus past 60 V and blows the motor drives unless the 57 V chopper clamps it."),
            ],
        },
        {
            "id": "M03",
            "chap_num": 3,
            "track": "Track A · Physical Foundations",
            "cat": "CONTROL & ESTIMATION",
            "cat_cls": "",
            "title": "Manifold State Estimation on SO(3), Leg Odometry & Slip Detection",
            "short": "Control & SO(3)",
            "time": "Brief 25 min · Full Lecture + Lab 2.5 hrs",
            "prereqs": "M01 (Jacobians), 3D cross products & rotation matrices",
            "why": "On real metal there is NO ground-truth root position oracle (`qpos[0:3]`). You must fuse noisy IMU gyro/accelerometer data on SO(3) with leg forward kinematics and 8× sole force sensors — without getting fooled by wet bathroom tiles.",
            "intro": [
                "In a physics simulator, it is dangerously easy to cheat by reading the robot's exact floating-base position and velocity straight from the physics engine (<code>data.qpos[0:3]</code>, <code>data.qvel[0:3]</code>). On a physical humanoid walking across your apartment, no such oracle exists.",
                "Instead, the robot only knows three noisy things: how fast its torso is rotating and accelerating (dual IMUs), the angles of its own leg joints (magnetic encoders), and whether each sole is pressing against the floor (8× force-sensing resistors). In this lecture, we build a zero-cheat state estimator from first principles: attitude fusion on the 3D rotation manifold <code>SO(3)</code>, kinematic leg odometry, and wet-floor slip rejection.",
            ],
            "objectives": [
                "Explain the complementary frequency strengths of a gyroscope (short-term crisp, long-term drift) vs. an accelerometer (noisy impacts, accurate DC gravity).",
                "Write the Mahony PI attitude error on <code>SO(3)</code> without Euler angles or gimbal lock, and explain why yaw cannot be observed from gravity alone.",
                "Derive pelvis world velocity from a planted stance foot using leg forward kinematics and rigid-body velocity transport (<code>ω × r</code>).",
                "Detect load-bearing wet-tile slip by comparing kinematic velocity against IMU dead-reckoning and throttling encoder trust.",
            ],
            "sections": [
                {
                    "sec": "§3.1",
                    "title": "Attitude Estimation on SO(3): Fusing Gyroscope and Gravity",
                    "depth": "brief",
                    "paras": [
                        "Integrating a gyroscope's angular rate <code>ω<sub>b</sub></code> tracks rapid torso tilts cleanly, but tiny sensor bias causes its angle estimate to drift unboundedly within minutes. Conversely, a stationary accelerometer measures the <strong>upward specific force</strong> supporting the sensor against Earth's gravity (<code>a<sub>meas</sub> = a − g ≈ +g e<sub>z</sub></code> pointing strictly <em>upward</em>), which is noisy during footsteps yet drift-free over the long term.",
                        "A <strong>Mahony complementary filter</strong> fuses both directly on the 3D rotation group <code>SO(3)</code>. At every 500 Hz tick, we rotate the world upward unit vector <code>e<sub>z</sub> = [0, 0, 1]<sup>T</sup></code> into the body frame using our current orientation estimate <code>R<sub>WB</sub></code>, take its cross product with the normalized upward accelerometer vector <code>ĝ<sub>meas</sub></code>, and feed that error into a PI controller that estimates gyro bias <code>b̂</code> and updates <code>R<sub>WB</sub></code>:",
                    ],
                    "equation": {
                        "num": "Eq. 3.1",
                        "title": "Mahony SO(3) Attitude Error & PI Bias Update",
                        "math": (
                            f"{sym('e<sub>g</sub>', 'state', 'Upward-Reference Tilt Error', 'rad', '3D rotation error aligning estimated upward axis with measured specific force.', 'Converges 17.1° → 1.37° in Lab 03')} = "
                            f"{sym('ĝ<sub>meas</sub>', 'env', 'Unit Upward Specific Force', 'unit ℝ³', 'Normalized accelerometer reading a / ‖a‖ pointing upward at rest (gated when |‖a‖ − g| is large).', 'Xsens MTi-3 + BMI088 dual-IMU @ 500 Hz')} × "
                            f"({sym('R<sub>WB</sub><sup>T</sup>', 'state', 'World→Body Rotation Matrix', 'SO(3)', 'Transpose of current estimated torso orientation matrix.', 'Zero gimbal lock via quaternion exponential map')} "
                            f"{sym('e<sub>z</sub>', 'param', 'World Upward Unit Vector', '[0, 0, 1]ᵀ', 'Fixed upward vertical axis in the inertial world frame.', 'Gravity observes roll & pitch, never yaw!')})"
                            f"&nbsp;&nbsp;,&nbsp;&nbsp;&nbsp;"
                            f"ω<sub>corr</sub> = ω<sub>b</sub> − b̂ + k<sub>p</sub> e<sub>g</sub> &nbsp;,&nbsp; b̂̇ = −k<sub>i</sub> e<sub>g</sub>"
                        ),
                        "notation": [
                            ("e<sub>g</sub>", "state", "ℝ<sup>3</sup> (rad)", "Small-angle rotation error driving the Mahony PI attitude &amp; bias correction loop."),
                            ("ĝ<sub>meas</sub>", "env", "unit ℝ<sup>3</sup>", "Normalized upward specific-force vector a / ‖a‖ from accelerometer (down-weighted during impacts/sprints)."),
                            ("R<sub>WB</sub>", "state", "SO(3)", "Estimated 3×3 rotation matrix mapping body-frame vectors into world frame (integrated via ω<sub>corr</sub>)."),
                            ("e<sub>z</sub>", "param", "[0, 0, 1]<sup>T</sup>", "World upward vertical unit vector. Cross product vanishes about z, so yaw requires SLAM (M05)."),
                            ("b̂, k<sub>p</sub>, k<sub>i</sub>", "state / param", "rad/s, s<sup>−1</sup>, s<sup>−2</sup>", "Online estimated gyroscope bias and proportional/integral Mahony filter gains."),
                        ],
                    },
                },
                {
                    "sec": "§3.2",
                    "title": "Kinematic Leg Odometry: Estimating Pelvis Velocity Without Ground Truth",
                    "depth": "brief",
                    "paras": [
                        "How do we estimate linear torso velocity <code><sup>W</sup>v<sub>b</sub></code> with zero external cameras or simulator cheats? When a foot is firmly planted on the floor (verified by sole FSRs reading <code>≥ 22 N</code>), that foot's velocity in the world frame is zero (<code><sup>W</sup>v<sub>f</sub> = 0</code>).",
                        "By rigid-body kinematics, the foot's world velocity equals the pelvis velocity plus the foot's motion relative to the pelvis (both from swinging leg joints <code>J<sub>f</sub> q̇</code> and from torso rotation <code>ω<sub>b</sub> × p<sub>bf</sub></code>). Setting <code><sup>W</sup>v<sub>f</sub> = 0</code> and solving for pelvis velocity yields one of legged robotics' most famous formulas:",
                    ],
                    "equation": {
                        "num": "Eq. 3.2",
                        "title": "Stance-Foot Kinematic Pelvis Velocity Estimator",
                        "math": (
                            f"{sym('<sup>W</sup>v̂<sub>b</sub>', 'state', 'Estimated Pelvis World Velocity', 'm/s', 'Linear velocity of the floating pelvis inferred purely from encoders + IMU.', '0.09 cm root-z RMSE in state_estimator.py')} = − "
                            f"{sym('R<sub>WB</sub>', 'state', 'Body→World Rotation', 'SO(3)', 'Rotates body-frame relative velocity into the inertial world frame.', 'Estimated from Mahony SO(3) filter')} "
                            f"( {sym('J<sub>f</sub>(q)q̇', 'param', 'Leg FK Sole Velocity', 'm/s', 'Linear velocity of the stance sole relative to the pelvis from 6 leg joint encoders.', 'Analytical 6-DOF FK in leg_sole_vel_pelvis()')} + "
                            f"{sym('ω<sub>b</sub>', 'env', 'Torso Angular Velocity', 'rad/s', '3-axis gyroscope angular velocity in torso frame.', 'MTi-3 500 Hz')} × "
                            f"{sym('p<sub>bf</sub>', 'param', 'Pelvis→Sole Lever Vector', 'm', 'Position vector from pelvis origin to stance sole center in body frame.', 'Standing leg length ≈ [0, ±0.11, −0.65] m')} )"
                        ),
                        "notation": [
                            ("<sup>W</sup>v̂<sub>b</sub>", "state", "ℝ<sup>3</sup> (m/s)", "Estimated pelvis linear velocity in the inertial world frame (zero simulator qvel read)."),
                            ("R<sub>WB</sub>", "state", "SO(3)", "Estimated 3×3 rotation matrix from torso body frame B to world frame W (from Eq. 3.1)."),
                            ("J<sub>f</sub>(q)q̇", "param", "ℝ<sup>3</sup> (m/s)", "Sole linear velocity relative to pelvis computed via analytical 6-DOF leg forward kinematics."),
                            ("ω<sub>b</sub>", "env", "ℝ<sup>3</sup> (rad/s)", "Bias-corrected 3-axis gyroscope angular velocity expressed in the torso body frame."),
                            ("p<sub>bf</sub>", "param", "ℝ<sup>3</sup> (m)", "Position vector from pelvis origin to the planted stance sole center in body frame."),
                        ],
                    },
                    "insight": "<strong>Why the Minus Sign?</strong> If your foot is glued to the ground and your leg joints push your foot <em>backward</em> relative to your hips, your hips must be moving <em>forward</em> over the floor. That sign flip is the entire intuition of Eq. 3.2.",
                    "anim": ("anim_m03_so3_vs_euler", "FIG 3.1 // SO(3) ATTITUDE FUSION & LOADED WET-TILE SLIP GATE", "Left: Mahony SO(3) removes accelerometer noise. Right: comparing kinematic velocity against IMU flags loaded wet-tile slip above 0.34 m/s."),
                },
                {
                    "sec": "§3.3",
                    "title": "Wet-Tile Slip Detection, ZMP / Capture Point & Whole-Body Control",
                    "depth": "full",
                    "paras": [
                        "Equation 3.2 rests on one fragile assumption: that the stance foot is not sliding. On wet Singapore bathroom tiles (<code>μ = 0.40</code>), a foot can bear full body weight (<code>FSR ≥ 120 N</code>) while skidding sideways — poisoning kinematic odometry if trusted blindly. <code>ContactSwitchedStateEstimator</code> compares kinematic velocity <code><sup>W</sup>v̂<sub>FK</sub></code> against short-term IMU integration <code><sup>W</sup>v̂<sub>IMU</sub></code> during loaded stance; whenever <code>‖v̂<sub>FK</sub> − v̂<sub>IMU</sub>‖ &gt; 0.34 m/s</code>, it latches <code>wet_floor_slip_detected = True</code> and throttles FK trust from <code>0.42 → 0.08</code>.",
                        "Once clean state estimates exist, how do classical controllers keep a biped upright? Two physical stability criteria anchor bipedal balance: the <strong>Zero-Moment Point (ZMP)</strong> — the point on the ground where net horizontal tipping moment is zero (staying inside the foot support polygon prevents tipping) — and the <strong>Instantaneous Capture Point (ICP)</strong>, <code>x<sub>ICP</sub> = x<sub>COM</sub> + v<sub>COM</sub> / √(g / z<sub>c</sub>)</code>, which tells the robot the exact spot on the floor where it must step to come to a complete stop.",
                        "Classical <strong>Model Predictive Control (MPC)</strong> plans footsteps around ZMP/ICP over a short horizon, and <strong>Whole-Body Control (WBC)</strong> solves a quadratic program from Eq. 1.2 for joint torques. Frontier humanoids pair robust RL locomotion policies (M04) with a deterministic 500 Hz <strong>Skill Blender</strong> (<code>skill_blender.py</code>) that cross-fades cleanly between standing, walking, guard stance, and fall recovery.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example 3.1 — Inverted-Pendulum Velocity Check on a Planted Foot",
                "problem": "Hitmonlee #106 stands upright (R<sub>WB</sub> = I) with locked leg joints (q̇ = 0) and sole position p<sub>bf</sub> = [0, 0, −0.65] m below the pelvis. Suppose a light shove pitches the torso forward at ω<sub>b</sub> = [0, +0.50, 0] rad/s. Verify that Eq. 3.2 predicts the exact forward pelvis velocity.",
                "given": [
                    "Body orientation <code>R<sub>WB</sub> = I<sub>3</sub></code> (upright), locked leg joints <code>J<sub>f</sub> q̇ = [0, 0, 0]<sup>T</sup></code>.",
                    "Gyro reading <code>ω<sub>b</sub> = [0, +0.50, 0]<sup>T</sup> rad/s</code> (right-hand rule: +Y pitch leans forward toward +X).",
                    "Pelvis-to-sole vector <code>p<sub>bf</sub> = [0, 0, −0.65]<sup>T</sup> m</code>.",
                ],
                "steps": [
                    ("Step 1 — Compute tangential lever-arm term ω<sub>b</sub> × p<sub>bf</sub>", "[0, 0.50, 0] × [0, 0, −0.65] = [(0.50)(−0.65) − 0, 0, 0] = <strong>[−0.325, 0, 0] m/s</strong>"),
                    ("Step 2 — Substitute into Eq. 3.2 with the minus sign", "<sup>W</sup>v̂<sub>b</sub> = −I<sub>3</sub> ([0, 0, 0] + [−0.325, 0, 0]) = <strong>[+0.325, 0, 0] m/s</strong>"),
                    ("Step 3 — Physical sanity check (v = ω · L)", "An inverted pendulum of length L = 0.65 m tipping forward at 0.50 rad/s moves forward at v = 0.50 × 0.65 = <strong>+0.325 m/s</strong>. Exact match!"),
                ],
                "takeaway": "Eq. 3.2 requires ZERO simulator ground truth — just magnetic joint encoders, an IMU gyro, and sole FSRs — and reproduces exact rigid-body kinematics at 500 Hz.",
            },
            "ext": [
                ("FOUNDATIONAL PAPER", "Hartley et al. — Contact-Aided Invariant Extended Kalman Filter (IJRR)", "Shows why formulating bipedal state estimation on the Lie group SE₂(3) makes estimation error independent of heading angle.", "https://arxiv.org/abs/1904.09251"),
                ("ETH ZÜRICH NOTES", "Hutter & Siegwart — Robot Dynamics (Operational-Space WBC)", "Concise graduate treatment of whole-body inverse dynamics, support polygons, and contact-consistent control.", "https://arxiv.org/abs/1705.05065"),
            ],
            "code": ["src/pokebot/control/state_estimator.py", "src/pokebot/control/skill_blender.py", "src/pokebot/control/programmed_actions.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab03_so3_mahony_filter.py",
            "lab_desc": "Runs a Mahony SO(3) filter with gyro bias convergence (17.1° → 1.37°), then drives Hitmonlee's real ContactSwitchedStateEstimator through a loaded wet-tile slip event.",
            "exams": [
                ("QUANTITATIVE", "If Hitmonlee's torso rolls to the right (<code>ω<sub>x</sub> = +0.40 rad/s</code>) with <code>p<sub>bf</sub> = [0, 0, −0.65] m</code> and locked joints, what lateral velocity <code>v<sub>y</sub></code> does Eq. 3.2 predict?", "<code>[0.40, 0, 0] × [0, 0, −0.65] = [0, +0.260, 0]</code>; applying the minus sign gives <code>v<sub>y</sub> = −0.260 m/s</code> (moving right in standard +X forward / +Y left robotics coordinates)."),
                ("BUG-SPOTTING", "Your state estimator stays accurate to 0.5° while standing, yet during a brisk 0.4g forward sprint estimated torso pitch suddenly tilts 22° backward and trips fall recovery. Why?", "Forward linear acceleration adds directly to measured specific force inside the accelerometer, tilting the apparent 'down' vector backward. Fix: gate down accelerometer correction whenever <code>|‖a‖ − 9.81|</code> is large."),
                ("CONFERENCE DEFENSE", "Why can't an IMU + leg encoders prevent heading (yaw) drift during a 5-minute walk around an apartment?", "Gravity points vertically along world Z, so <code>ĝ<sub>meas</sub> × R<sub>WB</sub><sup>T</sup> e<sub>z</sub></code> always has zero component around the vertical yaw axis. Yaw is mathematically unobservable from gravity and must be anchored by 360° LiDAR/visual SLAM (M05)."),
            ],
        },
    ]

    # =========================================================================
    # TRACK B — MODERN ROBOTICS TOOLCHAIN (T01 -> T03)
    # =========================================================================
    modules_b: list[dict[str, Any]] = [
        {
            "id": "T01",
            "chap_num": 4,
            "track": "Track B · Modern Toolchain",
            "cat": "TOOLCHAIN · CONCEPT & CAD",
            "cat_cls": "cat-tool",
            "title": "From Generative Concepts (Nano Banana / Hunyuan3D) to Parametric B-Rep CAD",
            "short": "Concept → CAD",
            "time": "Brief 20 min · Full Lecture 1.5 hrs",
            "prereqs": "None (practical hardware & manufacturing workflow)",
            "why": "Draws the hard engineering boundary between where generative AI accelerates robot industrial design and where code-driven B-Rep CAD (build123d / FreeCAD) MUST take over so a CNC shop can actually cut metal.",
            "intro": [
                "Theory alone is a dead end if you cannot turn a design into real machined aluminum, 3D-printed shells, and a working assembly. Modern robotics hardware combines two completely different worlds of 3D geometry: <strong>polygonal meshes</strong> (triangles used by AI sculptors, video games, and raytracers) and <strong>Boundary-Representation (B-Rep) CAD</strong> (exact mathematical NURBS curves used by CNC mills).",
                "In this toolchain lecture, we trace Hitmonlee #106's physical creation pipeline end-to-end — clarifying exactly when to use Nano Banana, Hunyuan3D, build123d, FreeCAD, and Blender Cycles, and where crossing their boundaries causes expensive hardware disasters.",
            ],
            "objectives": [
                "Distinguish exact NURBS B-Rep geometry (<code>.step</code>) from polygon triangle meshes (<code>.stl</code> / <code>.3mf</code>) and calculate chordal error on bearing bores.",
                "Scope generative 2D/3D AI tools strictly to Stage 00 industrial design & aesthetic curvature — never load-bearing joints or fastener interfaces.",
                "Explain why automated 3D swept-insertion playtests catch 'ship-in-a-bottle' assembly traps before a single dollar is spent on CNC orders.",
            ],
            "pipeline": [
                sym("Nano Banana (2D)", "env", "2D Concept Image Studio", "4-View PNG", "Rapid orthographic front/side/rear industrial design & silhouette lock.", "Locked 4-view Hitmonlee concept (IoU 0.920)"),
                sym("Hunyuan3D-2mv", "state", "Multi-View 3D Sculpt", "OBJ / GLB", "Reconstructs smooth organic character curvature from locked 2D views.", "Organic outer shell reference before CAD cleanup"),
                sym("build123d + FreeCAD", "act", "Parametric B-Rep CAD", ".STEP / .3MF", "Code-driven OpenCASCADE exact geometry with bearing bores, bolt circles & tolerances.", "66 single-solid .step CNC + 54 .3mf armor shells"),
                sym("Blender Cycles", "param", "Studio Path-Tracing QA", "PNG / MP4", "Physically-based raytracing catching kinks, floating joints & finish defects.", "9-zone visual audit sheet & low-light Activate video"),
            ],
            "tool_matrix": [
                ("Nano Banana (2D AI)", "Stage 00 industrial design: locking silhouette, color-blocking & 4-view visual coherence in minutes.", "Never treat pixels as dimensional engineering drawings or skip kinematic clearance checks."),
                ("Hunyuan3D-2mv", "Organic aesthetic outer shells (helmet domes, sculpted torso curvature).", "Never slice AI triangle meshes with flat planes to make feet, elbows, knees, or load-bearing brackets."),
                ("build123d (Python CAD)", "Git-versioned parametric 7075-T6 spines, hip yokes, ankle pushrods & exact M3/M5 bolt patterns.", "Avoid for organic clay-like surfaces where OpenCASCADE fillets become fragile."),
                ("FreeCAD", "Headless single-solid STEP verification, engineering drawings & interactive 3D inspection.", "Never hand-edit part placements in the FreeCAD GUI — it desyncs from Git & JSON specs."),
                ("Blender Cycles", "Photoreal studio visual QA, metallic roughness inspection & cinema demo replays.", "Polygonal renderer only — never export Blender meshes to a 5-axis CNC mill."),
            ],
            "sections": [
                {
                    "sec": "§T1.1",
                    "title": "B-Rep (.step) vs. Polygon Meshes (.stl / .3mf)",
                    "depth": "brief",
                    "paras": [
                        "Think of a <strong>B-Rep file (<code>.step</code>, ISO 10303)</strong> like an exact symbolic equation (<code>x² + y² = R²</code>), and a <strong>polygon mesh (<code>.stl</code> / <code>.3mf</code>)</strong> like approximating that circle with straight flat chords. A 5-axis CNC mill cutting a 6806 bearing pocket to <code>±0.025 mm</code> MUST read exact B-Rep curves; a Multi-Jet Fusion (MJF) 3D printer or GPU renderer consumes watertight triangle meshes (<code>.3mf</code> is strongly preferred over unitless <code>.stl</code> because it embeds millimeter units).",
                        "This is why Pokebot enforces a strict <strong>Zone Triage Checklist</strong> (<code>spec/zone_checklist_and_joinery.json</code>) before manufacturing: load-bearing spines, hip yokes, pushrods, and claw sockets are 100% parametric <code>build123d</code> B-Rep solids verified single-solid in FreeCAD, while flexible TPU bellows and aesthetic outer skins ship as watertight <code>.3mf</code>.",
                    ],
                },
                {
                    "sec": "§T1.2",
                    "title": "Why Blender Cycles & 3D Swept-Insertion Playtests Are Mandatory Gates",
                    "depth": "full",
                    "paras": [
                        "Flat CAD viewports hide optical flaws: slightly misaligned shoulder pauldrons, harsh crease lines, and floating joint gaps look passable in flat gray shading and terrible in real anodized aluminum. Physically-based path-tracing in <strong>Blender Cycles</strong> (studio softbox lighting) exposes every surface defect before metal is cut.",
                        "Even more critically, visually pretty shells can be physically unbuildable ('ship-in-a-bottle' traps where an internal aluminum spine cannot pass through an outer armor opening, or a hex key cannot reach an M4 socket bolt). Our automated <code>workbench_playtest.py</code> simulates 15 swept insertion trajectories and 11 3D hex-key tool envelopes with 0% clash before Checkpoint 1 approval.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example T1.1 — Why You Never CNC-Machine a Bearing Bore from a Triangle Mesh",
                "problem": "A 6806 joint bearing has outer diameter D = 42.000 mm (radius R = 21.000 mm) and requires an ISO H7 locating bore (+0.025 / −0.000 mm tolerance band). Compute the geometric error if an AI triangle mesh approximates the circular bore with 24 straight facets.",
                "given": [
                    "Bearing bore radius <code>R = 21.000 mm</code>.",
                    "24-sided polygon approximation ⇒ central angle per facet <code>θ = 360° / 24 = 15°</code> (half-angle <code>7.5°</code>).",
                ],
                "steps": [
                    ("Step 1 — Radial chordal sagitta error (inscribed flat chord)", "s = R (1 − cos 7.5°) = 21.000 × (1 − 0.99144) = <strong>0.180 mm per side</strong>"),
                    ("Step 2 — Total effective bore diameter shrinkage", "ΔD = 2 s = <strong>0.360 mm undersize</strong>"),
                    ("Step 3 — Compare against ±0.025 mm bearing tolerance", "0.360 / 0.025 = <strong>14.4× out of tolerance</strong> — the bearing physically cannot enter the housing!"),
                ],
                "takeaway": "Exact NURBS B-Rep CAD (<code>.step</code> via <code>build123d</code>) eliminates chordal error completely, guaranteeing every machined bore matches ISO 2768-m / H7 tolerances.",
            },
            "ext": [
                ("PYTHON CAD", "build123d — Code-First Parametric B-Rep CAD", "Open-source Python CAD library built on OpenCASCADE — lets Git, pytest, and AI agents author real machinable STEP files.", "https://build123d.readthedocs.io/"),
                ("OPEN INSPECTOR", "FreeCAD — Open-Source B-Rep Verification Engine", "Headless Python STEP checker and 3D CAD viewer validating all 66 single-solid Hitmonlee CNC parts.", "https://www.freecad.org/"),
                ("PATH TRACER", "Blender Cycles — Physically-Based Studio Renderer", "Free studio raytracer powering our visual QA sheets and offline photoreal city motion replays.", "https://www.blender.org/"),
            ],
            "code": ["src/pokebot/factory/cad/hitmonlee_builder.py", "src/pokebot/factory/audit/workbench_playtest.py", "src/pokebot/factory/export/order_pack.py"],
            "lab_cmd": "conda activate pokebot\npokebot-factory verify-checkpoint embodiments/106_hitmonlee",
            "lab_desc": "Runs Hitmonlee #106's automated CAD containment, 50/50 ROM clearance sweep, and 15/15 3D hex-key workbench assembly playtest.",
            "exams": [
                ("QUANTITATIVE", "If you double a polygon bore from 24 facets to 48 facets (<code>θ/2 = 3.75°</code>) on a <code>R = 21 mm</code> bearing seat, what is the radial sagitta error <code>s = R(1 − cos 3.75°)</code> — and does it yet meet <code>±0.025 mm</code>?", "<code>s = 21 × (1 − 0.99786) = 0.045 mm</code> radial (<code>0.090 mm</code> diametral) — still <strong>3.6× out of tolerance</strong>! Always use exact B-Rep <code>.step</code> for machined seats."),
                ("BUG-SPOTTING", "An MJF PA12 torso shell prints cleanly from a sculpted mesh, yet on the workbench the aluminum torso spine physically cannot slide inside. Which pre-order gate was missed?", "A <strong>3D swept-insertion &amp; clamshell assembly playtest</strong> (anti-ship-in-a-bottle check) verifying split lines and unobstructed insertion paths before ordering."),
                ("CONFERENCE DEFENSE", "Is a 2D image generator like Nano Banana genuinely useful in serious robotics hardware, or just toy concept art?", "Highly valuable when strictly fenced to Stage 00 industrial design (locking 4-view silhouette and color-blocking in minutes) — provided you immediately transition to parametric B-Rep CAD for every millimeter of structure and kinematics."),
            ],
        },
        {
            "id": "T02",
            "chap_num": 5,
            "track": "Track B · Modern Toolchain",
            "cat": "TOOLCHAIN · SIM & COMPUTE",
            "cat_cls": "cat-tool",
            "title": "Simulators (MuJoCo / NVIDIA Omniverse / Isaac Lab), Formats & Folded ONNX",
            "short": "Sim, Omniverse & ONNX",
            "time": "Brief 20 min · Full Lecture 1.5 hrs",
            "prereqs": "M01 (equations of motion), T01 (CAD exports)",
            "why": "Explains how CAD becomes a 500 Hz digital twin without breaking closed-chain ankles, how NVIDIA Omniverse → Isaac Sim → Isaac Lab fit together, how MuJoCo trajectories render photoreally in Blender Cycles, and how RL policies deploy in 0.033 ms via folded ONNX.",
            "intro": [
                "Before touching $15,000 of real metal, we train and stress-test every controller inside a digital twin. Yet robotics beginners routinely get confused by overlapping ecosystem names: URDF vs. MJCF vs. OpenUSD, MuJoCo vs. MJX, and NVIDIA Omniverse vs. Isaac Sim vs. Isaac Lab.",
                "This lecture cuts through the naming fog cleanly. We map each file format and simulator to its exact engineering job, show how physics trajectories reverse-render into photoreal Blender Cycles demos, and explain why folding normalization into a static ONNX graph prevents silent deployment crashes.",
            ],
            "objectives": [
                "Choose cleanly between <code>URDF</code> (legacy ROS trees), <code>MJCF</code> (MuJoCo closed loops & tendons), and <code>OpenUSD</code> (NVIDIA Omniverse scenes).",
                "Explain the 3-tier NVIDIA stack: <strong>Omniverse</strong> (OpenUSD + RTX platform) → <strong>Isaac Sim</strong> (robotics sensor sim) → <strong>Isaac Lab</strong> (4,096-env GPU RL).",
                "Understand the Fast-Physics → Photoreal-Replay decoupling (train in MuJoCo/Isaac, replay <code>.npz</code> joint trajectories in Blender Cycles).",
                "Explain why observation normalization (<code>VecNormalize</code>) MUST be folded inside the exported <code>.onnx</code> graph before edge deployment.",
            ],
            "pipeline": [
                sym("CAD Solids (72 parts)", "param", "Exact Mass & Inertia", "38.955 kg", "Mass and inertia tensors exported directly from 7075-T6 / PA12 / RobStride specs.", "±0.0% CAD ↔ MuJoCo mass parity"),
                sym("CoACD + Sole Boxes", "env", "Collision Geometry", "Convex Hulls", "Convex hulls for curved armor + pure analytical boxes for flat foot soles.", "Zero faceted foot micro-bounce"),
                sym("MuJoCo / Isaac Lab", "state", "500 Hz & GPU Physics", "500 Hz / 4k envs", "CPU/CI contact fidelity (MuJoCo) + 4,096-env GPU RL (MJX / Isaac Lab on Omniverse).", "9 un-cheated CP2 arenas + 7 PBR worlds"),
                sym("Folded ONNX + Cycles", "act", "Edge Deploy & Demos", "0.033 ms p99", "Norm + MLP + clip baked into 1 static C++ graph; .npz replays in Blender Cycles.", "walk_omni/policy_folded.onnx (62→16)"),
            ],
            "tool_matrix": [
                ("MuJoCo / MJX", "500 Hz contact fidelity, closed-chain ankle constraints, fast laptop CI tests & JAX GPU RL.", "Avoid when you need photoreal RTX synthetic camera streams for vision-heavy VLA training."),
                ("NVIDIA Omniverse / Isaac Sim / Lab", "Omniverse (OpenUSD+RTX) → Isaac Sim (photoreal cameras/LiDAR) → Isaac Lab (4,096+ parallel GPU RL humanoids).", "Heavy VRAM & slow cold start — overkill for fast laptop unit tests or quick L0/L2 debugging."),
                ("MuJoCo → Blender Cycles Replay", "Reverse-rendering any recorded MuJoCo/Isaac .npz joint rollout onto our photoreal Cycles metallic rig & city scenes.", "Offline cinema demo pipeline only — never runs inside a live 500 Hz control loop."),
                ("URDF vs. MJCF vs. OpenUSD", "MJCF for MuJoCo closed loops; OpenUSD for Omniverse/Isaac Sim; URDF only for legacy ROS tools.", "URDF is strictly a kinematic tree — it cannot natively represent closed-chain twin ankle pushrods!"),
                ("ONNX Runtime", "Deterministic <0.05 ms edge execution of small RL control MLPs on Jetson or laptop CPU.", "Not for training backprop or large autoregressive LLMs (use Ollama / llama.cpp / TensorRT-LLM)."),
            ],
            "sections": [
                {
                    "sec": "§T2.1",
                    "title": "Why File Format Choice Matters (URDF vs. MJCF vs. OpenUSD)",
                    "depth": "brief",
                    "paras": [
                        "Most introductory tutorials default to <strong>URDF</strong> (Unified Robot Description Format). URDF only supports open kinematic trees — meaning every child link has strictly one parent. The moment a humanoid has a <strong>closed kinematic loop</strong> like Hitmonlee's twin ankle pushrods, URDF cannot represent the loop natively.",
                        "That is why Pokebot compiles two authoritative digital twins directly from CAD: <strong>MJCF</strong> (MuJoCo XML, which natively models equality constraints, tendons, and fast accurate contact) and <strong>OpenUSD</strong> (Pixar's universal scene format powering NVIDIA Omniverse and Isaac Sim).",
                    ],
                },
                {
                    "sec": "§T2.2",
                    "title": "Fast Physics vs. Photoreal Demos & Graph-Folded ONNX",
                    "depth": "full",
                    "paras": [
                        "Training an athletic policy takes millions of physics steps — you never want raytraced photorealism slowing down reinforcement learning. Instead, we decouple the two: run ultra-fast physics in MuJoCo or Isaac Lab, record the 34 joint trajectories to a compact <code>.npz</code> bundle, and replay them offline onto our studio-lit <strong>Blender Cycles</strong> metallic rig for cinema-grade demos.",
                        "For real-time deployment on Jetson Orin NX, we export PyTorch RL policies into <strong>ONNX</strong> with observation normalization (<code>(obs − μ) / σ</code>) and output action clipping <em>folded directly into the static computation graph</em>. That single step eliminates the #1 sim-to-real deployment bug (forgetting external normalizer stats) and hits <strong>0.033 ms p99</strong> CPU inference.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example T2.1 — Laptop CPU vs. Cloud RTX 4090 RL Throughput & Edge Budget",
                "problem": "Compare how long 3,000,000 RL environment steps (vertical stairs) take on a laptop CPU vs. 4,096 parallel environments on a cloud RTX 4090, and compute the CPU budget consumed by our folded ONNX policy at 50 Hz.",
                "given": [
                    "Target training horizon: <code>3.0 × 10⁶ steps</code>.",
                    "Laptop CPU throughput: <code>~3,000 steps/s</code>; Cloud GPU (MJX / Isaac Lab): <code>~150,000 steps/s</code>.",
                    "Edge RL control period at 50 Hz: <code>T<sub>RL</sub> = 20.0 ms</code>; folded ONNX p99 latency: <code>0.033 ms</code> (measured on walk_omni).",
                ],
                "steps": [
                    ("Step 1 — Laptop CPU wall-clock time (per tuning iteration)", "t<sub>CPU</sub> = 3,000,000 / 3,000 = 1,000 s ≈ <strong>16.7 min</strong> (hours across sweeps)"),
                    ("Step 2 — Cloud RTX 4090 wall-clock time (~$0.50/hr)", "t<sub>GPU</sub> = 3,000,000 / 150,000 = <strong>20 seconds</strong> (~50× faster, pennies per run!)"),
                    ("Step 3 — Folded ONNX fraction of the 50 Hz edge control frame", "0.033 ms / 20.0 ms = <strong>0.165%</strong> of the control budget"),
                ],
                "takeaway": "Train cheaply on burst Cloud GPUs (RunPod / Lambda) in minutes via our portable GPU pack, then deploy zero-overhead folded ONNX graphs on Hitmonlee's onboard Jetson using <0.2% CPU.",
            },
            "ext": [
                ("PHYSICS ENGINE", "Google DeepMind — MuJoCo & MJX Documentation", "Authoritative reference on MJCF XML, closed-chain equality constraints, contact solvers, and GPU JAX rollouts.", "https://mujoco.readthedocs.io/"),
                ("NVIDIA STACK", "NVIDIA Isaac Lab (Built on Omniverse & Isaac Sim)", "Open-source modular GPU RL framework simulating 4,096+ parallel humanoids on RTX 4090 / A100 GPUs.", "https://isaac-sim.github.io/IsaacLab/"),
                ("EDGE RUNTIME", "ONNX Runtime — Deterministic Edge Inference", "Cross-platform C++/Python runtime executing static graph-folded control policies with microsecond tail latency.", "https://onnxruntime.ai/"),
            ],
            "code": ["src/pokebot/factory/export/isaac_usd.py", "src/pokebot/sim/arenas/mesh_lod.py", "src/pokebot/control/onnx_policy.py", "tools/training/train_cp2_gpu.py"],
            "lab_cmd": "conda activate pokebot\npython tools/training/benchmark_onnx_policy.py",
            "lab_desc": "Benchmarks Hitmonlee's real graph-folded ONNX policies (walk_omni & push_balance) for p50/p99 latency and <1e-5 parity against PyTorch.",
            "exams": [
                ("QUANTITATIVE", "If you increase Hitmonlee's RL policy rate from <code>50 Hz</code> to <code>100 Hz</code> (<code>10.0 ms</code> frame), what percentage of the frame does <code>0.033 ms</code> ONNX inference consume?", "<code>0.033 / 10.0 = 0.33%</code> — still negligible compared to perception and state estimation."),
                ("BUG-SPOTTING", "A trained Stable-Baselines3 walking policy walks 10 m cleanly inside SB3 evaluation, yet collapses immediately after ONNX export. What was left out of the ONNX graph?", "The <strong><code>VecNormalize</code> running observation mean &amp; standard deviation</strong> (and action clipping). Folding them directly inside the ONNX graph makes every exported file self-contained."),
                ("CONFERENCE DEFENSE", "Explain in two sentences how NVIDIA Omniverse, Isaac Sim, and Isaac Lab relate to each other.", "Omniverse is NVIDIA's real-time OpenUSD + RTX 3D platform; Isaac Sim is the robotics simulator built on Omniverse (PhysX physics + RTX cameras/LiDAR); and Isaac Lab is the lightweight RL training layer on top of Isaac Sim for 4,096+ parallel robots."),
            ],
        },
        {
            "id": "T03",
            "chap_num": 6,
            "track": "Track B · Modern Toolchain",
            "cat": "TOOLCHAIN · EDGE & DATA",
            "cat_cls": "cat-tool",
            "title": "Onboard Compute (Jetson / STM32), ROS 2 vs. Zenoh, Telemetry & LeRobot",
            "short": "Edge Stack",
            "time": "Brief 20 min · Full Lecture 1.5 hrs",
            "prereqs": "M02 (hard real-time loops)",
            "why": "Maps the exact software & hardware stack living inside Hitmonlee's torso: why Linux AI compute pairs with a bare-metal STM32 safety MCU, why Zenoh beats DDS over home Wi-Fi, and how LeRobot v2.1 records VLA datasets.",
            "intro": [
                "A modern humanoid is a rolling data center squeezed inside a 39 kg torso. It simultaneously runs 500 Hz motor I/O, 30 Hz multi-sensor fusion, 10 Hz live cockpit telemetry, local bilingual LLM chat, and episodic dataset recording — all on battery power.",
                "In this lecture, we demystify the onboard edge stack. You will see why frontier humanoids split Linux AI compute from a bare-metal safety microcontroller, when to use ROS 2 vs. Eclipse Zenoh, and why three completely separate data formats exist for flight debugging, robot memory, and VLA imitation learning.",
            ],
            "objectives": [
                "Explain why a bare-metal <code>STM32</code> safety MCU sits beside the Linux <code>Jetson Orin NX</code> to enforce the 50 ms hardware E-Stop contactor.",
                "Compare ROS 2 (DDS multicast) against Eclipse Zenoh for tetherless apartment Wi-Fi/5G telemetry.",
                "Select the right storage format for each workload: <code>NPZ / MCAP</code> (500 Hz black-box), <code>SQLite</code> (personal memory), and <code>LeRobot v2.1</code> (VLA imitation datasets).",
            ],
            "pipeline": [
                sym("Jetson Orin NX + STM32", "act", "AI Compute + Safety MCU", "100 TOPS + 50 ms WD", "Linux AI brain + bare-metal safety contactor watchdog (Bay E1 reserved for future Jetson Thor).", "19 V 5 A rail + 2× Delta blowers"),
                sym("SocketCAN + Zenoh", "env", "Fieldbus & Wireless Pub/Sub", "5 Mbps CAN / Wi-Fi", "4× isolated local CAN-FD motor channels + low-overhead Wi-Fi/5G telemetry.", "Zero DDS discovery storms on home Wi-Fi"),
                sym("Flight Log + Cockpit", "state", "500 Hz Black-Box & UI", "NPZ / SSE / PIN Auth", "Ring-buffered 500 Hz incident recorder + offline oscilloscope + PIN-gated Web Cockpit.", "flight_replay_sample.html"),
                sym("Ollama + LeRobot v2.1", "param", "Local LLM & VLA Data", "qwen2.5:3b / Parquet", "Async offline EN/中文 dialogue + HuggingFace-standard imitation episodes.", "vlm_router.py + demo_recorder.py"),
            ],
            "tool_matrix": [
                ("Jetson Orin NX + STM32", "Onboard GPU inference (ONNX, Whisper, Qwen) paired with bare-metal hardware E-Stop.", "Never trust Linux/CPython alone for hard-RT safety; future Thor swap requires carrier + thermal headroom."),
                ("ROS 2 (DDS)", "Multi-team labs pulling off-the-shelf Nav2, MoveIt2, or vendor LiDAR drivers.", "Avoid 40 distributed DDS processes inside one 500 Hz balance spine or across home Wi-Fi/5G NAT."),
                ("Eclipse Zenoh", "Tetherless robot-to-laptop / 5G telemetry and fleet debugging with minimal discovery overhead.", "Unnecessary inside a single-process shared-memory L0 motor control loop."),
                ("NPZ / Foxglove MCAP", "500 Hz post-incident black-box waveform debugging (voltages, temps, slip flags, torques).", "Not meant for semantic memory search or cloud VLA training datasets."),
                ("LeRobot v2.1 (Parquet + MP4)", "20 Hz synchronized camera + joint-state + language episodes for π₀ / GR00T / ACT training.", "Overkill for 500 Hz electrical fault logging."),
            ],
            "sections": [
                {
                    "sec": "§T3.1",
                    "title": "Two Computers, One Torso: Jetson Orin NX vs. Bare-Metal STM32",
                    "depth": "brief",
                    "paras": [
                        "Linux — even with <code>PREEMPT_RT</code> patches — can stall for tens of milliseconds during memory compaction, Wi-Fi driver interrupts, or thermal throttling. For high-level AI (Whisper speech, Qwen 2.5 chat, vision), an occasional 40 ms hiccup is invisible; for a 48 V 200 A main contactor, a frozen OS is unacceptable.",
                        "Hitmonlee #106 therefore separates responsibilities physically: the <strong>Jetson Orin NX 16 GB</strong> runs the 5-Layer OS, while a tiny bare-metal <strong>STM32 microcontroller</strong> expects a crisp heartbeat toggle every few milliseconds. If the Jetson hangs for <code>&gt;50 ms</code> (or the RF E-Stop fob is clicked), the STM32 drops the main contactor in hardware.",
                    ],
                },
                {
                    "sec": "§T3.2",
                    "title": "Three Data Formats for Three Completely Different Time Scales",
                    "depth": "full",
                    "paras": [
                        "Mixing high-frequency electrical telemetry, long-term personal memory, and ML training videos into a single storage format guarantees pain. Pokebot therefore partitions <code>data/</code> cleanly across three purpose-built formats matched to their time scales:",
                        "<strong>1. Flight Logs (500 Hz · <code>NPZ / MCAP</code>):</strong> A pre-allocated ring buffer freezes the last 30 seconds before any fault (torques, bus voltage, temperatures, slip flags) into an offline interactive HTML oscilloscope for millisecond root-cause debugging.",
                        "<strong>2. Persistent Memory (Days–Months · <code>SQLite</code>):</strong> Structured tables store apartment room layouts, owner facts, and behavioral preferences with instant Owner <code>DELETE /api/memory</code> wipe support.",
                        "<strong>3. Imitation &amp; VLA Datasets (20 Hz · <code>LeRobot v2.1</code>):</strong> Synchronized Parquet joint trajectories, MP4 eye/wrist camera clips, and GR00T <code>modality.json</code> schemas feed directly into π₀, ACT, and GR00T fine-tuning.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example T3.1 — Sizing a 30-Second 500 Hz Black-Box Flight Ring Buffer",
                "problem": "Calculate the RAM footprint of keeping a continuous 30-second black-box ring buffer at 500 Hz recording 120 float32 channels (34 joint pos/vel/torque + dual IMU + 8 FSRs + bus V/I/temp).",
                "given": [
                    "Sample rate <code>f<sub>s</sub> = 500 Hz</code>, rolling window <code>T = 30 s</code>.",
                    "Channels per frame: <code>120 × float32</code> (4 bytes each = 480 bytes/frame).",
                ],
                "steps": [
                    ("Step 1 — Total frames in the ring buffer", "N<sub>frames</sub> = 500 × 30 = <strong>15,000 frames</strong>"),
                    ("Step 2 — Total pre-allocated RAM footprint", "RAM = 15,000 × 480 bytes = 7,200,000 bytes = <strong>6.87 MiB</strong> (7.20 MB decimal)"),
                ],
                "takeaway": "Full 500 Hz aircraft-style black-box logging takes under <strong>7 MiB of pre-allocated RAM</strong> (zero garbage-collection spikes!) and gives exact millisecond root-cause evidence after every fall or fault.",
            },
            "ext": [
                ("ROBOT DATA", "HuggingFace LeRobot — Open Imitation & VLA Standard", "The de-facto open dataset format (Parquet + MP4 v2.1) and training library for ACT, Diffusion Policy, and π₀.", "https://github.com/huggingface/lerobot"),
                ("MIDDLEWARE", "Eclipse Zenoh — Zero-Overhead Robotics Pub/Sub", "Official documentation explaining why modern robots bridge ROS 2 / edge telemetry over Zenoh instead of raw DDS multicast.", "https://zenoh.io/"),
            ],
            "code": ["src/pokebot/os/scheduler.py", "src/pokebot/os/flight_logger.py", "src/pokebot/os/ota_updater.py", "src/pokebot/cognition/demo_recorder.py"],
            "lab_cmd": "conda activate pokebot\npython entrypoints/qa/run_owner_playtest.py",
            "lab_desc": "Executes the full 32-scenario physics-backed Owner Playtest — proving 500 Hz L0 jitter <5 ms under a 2.0 s L4 stall, PIN auth, Ed25519 OTA, and black-box flight replay export.",
            "exams": [
                ("QUANTITATIVE", "If Hitmonlee's STM32 safety watchdog timeout is <code>50 ms</code> and L0 ticks at <code>500 Hz</code> (<code>2 ms</code>), how many consecutive missed L0 ticks trigger a hardware E-Stop?", "<code>50 ms / 2 ms = 25 consecutive missed ticks</code> — fast enough to arrest a stall before a falling robot accelerates significantly, yet tolerant of a single minor OS scheduling blip."),
                ("BUG-SPOTTING", "You deploy 18 ROS 2 nodes over your apartment Wi-Fi router with default DDS multicast. Suddenly latency spikes to 600 ms and video freezes. Why?", "Default DDS multicast discovery traffic floods consumer Wi-Fi routers (multicast drops to the lowest basic Wi-Fi bitrate!). Fix: keep L0–L2 local on Jetson and bridge external telemetry over unicast Zenoh or HTTP/SSE."),
                ("CONFERENCE DEFENSE", "Why keep a $5 STM32 microcontroller on a robot that already has a 100-TOPS Jetson Orin NX?", "Because Linux is not a hard-safety barrier: a kernel panic, GPU hang, or OOM kill on Jetson must never leave 48 V / 200 A power latched onto stalled actuators. An independent bare-metal MCU cuts power deterministically in hardware."),
            ],
        },
    ]

    # =========================================================================
    # TRACK C — FRONTIER PHYSICAL INTELLIGENCE (M04 -> M07)
    # =========================================================================
    modules_c: list[dict[str, Any]] = [
        {
            "id": "M04",
            "chap_num": 7,
            "track": "Track C · Frontier Physical AI",
            "cat": "REINFORCEMENT LEARNING",
            "cat_cls": "cat-ai",
            "title": "Policy Gradients, PPO + GAE, Asymmetric Actor-Critic & Sim2Real",
            "short": "Deep RL & PPO",
            "time": "Brief 25 min · Full Lecture + Lab 2.5 hrs",
            "prereqs": "M01 (dynamics), probability & expectations, gradient ascent",
            "why": "Bridges stochastic control & quant finance directly to modern legged locomotion RL: why REINFORCE has huge variance, how PPO + GAE tames updates, and how Asymmetric Actor-Critic crosses the Sim2Real gap.",
            "intro": [
                "Writing analytical Whole-Body Control equations for flat-floor walking is hard enough; writing hand-tuned equations for recovering from an 85 N torso shove on wet granite tile, climbing vertical concrete stairs, or landing a 150° spinning jump is nearly impossible. Reinforcement Learning (RL) flips the problem: specify <em>what</em> we want (reward), randomize the physics across thousands of parallel simulations, and let gradient ascent discover a robust neural policy.",
                "Following UC Berkeley CS 285's derivation arc, this lecture starts from the black-box policy-gradient objective, reveals why naive updates collapse, derives Generalized Advantage Estimation (GAE) and PPO's clipped trust region, and explains the Asymmetric Actor-Critic trick that makes Sim2Real transfer work on physical humanoids.",
            ],
            "objectives": [
                "Explain the log-derivative trick (why policy gradients differentiate through an unknown physics simulator without needing ∂P/∂θ).",
                "Read every term of the PPO clipped surrogate objective and explain why gradient vanishes outside <code>[1 − ε, 1 + ε]</code>.",
                "Distinguish the training-only privileged Critic from the deployed noisy-sensor Actor in Asymmetric Actor-Critic.",
                "Recognize reward hacking and design domain randomization schedules (mass, friction, CAN delay) that transfer cleanly to real metal.",
            ],
            "sections": [
                {
                    "sec": "§4.1",
                    "title": "From Optimal Control to Policy Gradients (The Log-Derivative Trick)",
                    "depth": "brief",
                    "paras": [
                        "An RL agent interacts with a Markov Decision Process (MDP): at step <code>t</code>, it observes state <code>s<sub>t</sub></code>, samples action <code>a<sub>t</sub> ~ π<sub>θ</sub>(a<sub>t</sub> | s<sub>t</sub>)</code> from a neural policy with weights <code>θ</code>, receives scalar reward <code>r<sub>t</sub></code>, and transitions via unknown environment physics <code>P(s<sub>t+1</sub> | s<sub>t</sub>, a<sub>t</sub>)</code>.",
                        "How can we differentiate expected total return <code>J(θ) = 𝔼[R(ξ)]</code> over a rollout trajectory <code>ξ = (s<sub>0</sub>, a<sub>0</sub>, ..., s<sub>T</sub>)</code> when contact dynamics <code>P</code> are non-differentiable? Applying the <strong>log-derivative trick</strong> (<code>∇<sub>θ</sub> p = p ∇<sub>θ</sub> log p</code>) turns products into sums inside the logarithm — and because environment transition terms do not depend on <code>θ</code>, <strong>they vanish completely under <code>∇<sub>θ</sub></code></strong>.",
                        "Because raw Monte Carlo returns suffer from high variance, modern actor-critic algorithms replace raw return <code>R(ξ)</code> with <strong>Generalized Advantage Estimation <code>Â<sub>t</sub></code></strong>, blending low-variance temporal-difference (TD) errors <code>δ<sub>t</sub></code> across horizon discount <code>γ</code> and smoothing factor <code>λ</code>:",
                    ],
                    "equation": {
                        "num": "Eq. 4.1",
                        "title": "Policy Gradient Theorem & Generalized Advantage Estimation (GAE)",
                        "math": (
                            f"∇<sub>θ</sub> J(θ) = 𝔼<sub>t</sub> [ ∇<sub>θ</sub> log π<sub>θ</sub>(a<sub>t</sub> | s<sub>t</sub>) · {sym('Â<sub>t</sub>', 'env', 'GAE(λ) Advantage', 'scalar return', 'Exponentially weighted sum of TD residuals measuring how much better action a_t performed than Value baseline V(s_t).', 'Computed using privileged Critic during training')} ]"
                            f"&nbsp;&nbsp;,&nbsp;&nbsp;&nbsp;"
                            f"Â<sub>t</sub> = ∑<sub>l≥0</sub> ({sym('γ', 'param', 'Discount Factor γ', '[0, 1)', 'Weights future rewards relative to immediate rewards.', 'Typical locomotion γ = 0.99')} {sym('λ', 'param', 'GAE Smoothing λ', '[0, 1]', 'Interpolates low-variance 1-step TD (λ=0) to unbiased Monte Carlo (λ=1).', 'Hitmonlee PPO default λ = 0.95')})<sup>l</sup> "
                            f"{sym('δ<sub>t+l</sub>', 'state', '1-Step TD Residual', 'scalar', 'Immediate surprise: δ_t = r_t + γ V(s_{t+1}) − V(s_t).', 'Zero mean under accurate Critic V(s)')}"
                        ),
                        "notation": [
                            ("∇<sub>θ</sub> J(θ)", "act", "gradient", "Gradient of expected total trajectory return with respect to neural policy weights θ."),
                            ("π<sub>θ</sub>(a<sub>t</sub>|s<sub>t</sub>)", "act", "probability", "Stochastic policy parameterized by weights θ outputting action distribution at state s<sub>t</sub>."),
                            ("Â<sub>t</sub>", "env", "scalar", "GAE(λ) advantage estimate: positive when action a<sub>t</sub> beat baseline V(s<sub>t</sub>), negative when worse."),
                            ("δ<sub>t</sub>", "state", "scalar", "1-step temporal-difference error: δ<sub>t</sub> = r<sub>t</sub> + γ V(s<sub>t+1</sub>) − V(s<sub>t</sub>)."),
                            ("γ, λ", "param", "[0, 1]", "Reward discount factor (γ ≈ 0.99) and GAE bias–variance trade-off parameter (λ ≈ 0.95)."),
                        ],
                    },
                },
                {
                    "sec": "§4.2",
                    "title": "Proximal Policy Optimization (PPO): Preventing Policy Collapse",
                    "depth": "brief",
                    "paras": [
                        "Even with clean GAE advantages, a single overly aggressive gradient step can push policy weights off a cliff — destroying walking balance so badly that subsequent rollouts only collect floor-crash data.",
                        "<strong>PPO</strong> fixes step-size collapse with a simple clipped surrogate objective that measures the probability ratio <code>r<sub>t</sub>(θ) = π<sub>θ</sub>(a<sub>t</sub>|s<sub>t</sub>) / π<sub>old</sub>(a<sub>t</sub>|s<sub>t</sub>)</code> and zeroes out any gradient pushing <code>r<sub>t</sub>(θ)</code> outside the trust band <code>[1 − ε, 1 + ε]</code>:",
                    ],
                    "equation": {
                        "num": "Eq. 4.2",
                        "title": "PPO Clipped Surrogate Objective (Schulman et al.)",
                        "math": (
                            f"{sym('L<sup>CLIP</sup>(θ)', 'act', 'PPO Clipped Surrogate', 'scalar', 'Surrogate objective maximized via mini-batch SGD across parallel rollouts.', 'Trains all 9 CP2 athletic skills')} = "
                            f"{sym('𝔼<sub>t</sub>', 'param', 'Empirical Batch Expectation', 'mean over steps', 'Average over all parallel environment timesteps collected under π_old.', 'Computed over 4,096 parallel envs on GPU')} [ min( "
                            f"{sym('r<sub>t</sub>(θ)', 'state', 'Probability Ratio', 'unitless', 'Ratio of new policy probability to old rollout policy probability on action a_t.', 'Kept inside [0.80, 1.20] for ε = 0.20')} "
                            f"{sym('Â<sub>t</sub>', 'env', 'GAE(λ) Advantage Estimate', 'scalar return', 'Advantage from Eq. 4.1 comparing realized return against Critic baseline V(s_t).', 'Uses privileged sim Critic during training')} , "
                            f"clip(r<sub>t</sub>(θ), 1 − {sym('ε', 'param', 'Trust-Region Clip ε', 'unitless', 'Max allowed fractional shift per policy update.', 'Hitmonlee PPO default ε = 0.20')}, 1 + ε) · Â<sub>t</sub> ) ]"
                        ),
                        "notation": [
                            ("L<sup>CLIP</sup>(θ)", "act", "scalar", "Clipped surrogate objective maximized with respect to policy weights θ."),
                            ("𝔼<sub>t</sub>[·]", "param", "expectation", "Empirical average over a batch of rollout timesteps collected under the previous policy π<sub>old</sub>."),
                            ("r<sub>t</sub>(θ)", "state", "ℝ<sub>+</sub> (ratio)", "Importance probability ratio π<sub>θ</sub>(a<sub>t</sub>|s<sub>t</sub>) / π<sub>old</sub>(a<sub>t</sub>|s<sub>t</sub>); equals 1.0 before the gradient update."),
                            ("Â<sub>t</sub>", "env", "scalar", "GAE(λ) advantage estimate from Eq. 4.1."),
                            ("ε", "param", "0.20 (typical)", "Clipping half-width: once r<sub>t</sub> exits [1 − ε, 1 + ε] in the incentivized direction, the min flattens to zero gradient."),
                        ],
                    },
                    "anim": ("anim_m04_ppo_asymmetric", "FIG 4.1 // PPO CLIPPING PLATEAUS & ASYMMETRIC ACTOR-CRITIC", "Left: positive advantage clips upside at 1+ε; negative clips downside at 1−ε. Right: privileged Critic trains the noisy-sensor Actor and is deleted before deployment."),
                },
                {
                    "sec": "§4.3",
                    "title": "Asymmetric Actor-Critic & Domain Randomization (Crossing Sim2Real)",
                    "depth": "full",
                    "paras": [
                        "Here is the single biggest Sim2Real breakthrough in modern humanoid RL: during GPU training, the Value network (<strong>Critic</strong>) is allowed to see <em>privileged simulator truth</em> — exact floor friction <code>μ</code>, exact torso velocity, and incoming push forces — giving ultra-low-variance advantage estimates <code>Â<sub>t</sub></code>. Crucially, the <strong>Critic is deleted before deployment</strong>.",
                        "The deployed policy network (<strong>Actor</strong>) sees ONLY real onboard observations (noisy IMU, joint encoders, velocity command, and a short history buffer). By randomizing body mass (±15%), floor friction (<code>μ ∈ [0.35, 1.1]</code>), 2 ms CAN-FD delay, and actuator torque limits every episode (<strong>Domain Randomization</strong>), the Actor learns to infer surface slipperiness implicitly from encoder/IMU residuals and transfers zero-shot to real hardware.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example 4.1 — Watching PPO Clipping Stop a Destructive Gradient Step",
                "problem": "Suppose a walking trajectory yields positive advantage Â<sub>t</sub> = +2.70 with clip parameter ε = 0.20. Compare the unclipped policy-gradient surrogate against PPO's clipped surrogate if an aggressive optimizer step pushes r<sub>t</sub>(θ) = 3.50.",
                "given": [
                    "Advantage <code>Â<sub>t</sub> = +2.70</code>, clipping parameter <code>ε = 0.20</code> (clip ceiling <code>1 + ε = 1.20</code>).",
                    "Candidate updated probability ratio <code>r<sub>t</sub>(θ) = 3.50</code>.",
                ],
                "steps": [
                    ("Step 1 — Unclipped surrogate term", "r<sub>t</sub> · Â<sub>t</sub> = 3.50 × 2.70 = <strong>+9.45</strong> (huge unchecked incentive to overfit one trajectory!)"),
                    ("Step 2 — Clipped surrogate term", "clip(3.50, 0.80, 1.20) · Â<sub>t</sub> = 1.20 × 2.70 = <strong>+3.24</strong>"),
                    ("Step 3 — Take the pessimistic minimum (Eq. 4.2)", "L<sup>CLIP</sup> = min(9.45, 3.24) = <strong>+3.24</strong> &nbsp;⇒&nbsp; gradient ∂L<sup>CLIP</sup>/∂r<sub>t</sub> = <strong>0</strong> past 1.20!"),
                ],
                "takeaway": "The instant the policy shifts more than +20% on a single batch, PPO flattens the gradient to zero — preserving walking stability across millions of updates.",
            },
            "ext": [
                ("CLEAN DERIVATION", "OpenAI Spinning Up — Policy Gradients & PPO", "The sharpest 15-minute mathematical walkthrough of REINFORCE, baselines, GAE(λ), and PPO clipping.", "https://spinningup.openai.com/en/latest/algorithms/ppo.html"),
                ("COURSE LECTURES", "Sergey Levine — UC Berkeley CS 285 Deep RL", "Full university lecture notes & videos peeling back policy gradients, actor-critic variance, and continuous control.", "https://rail.eecs.berkeley.edu/deeprlcourse/"),
                ("HUMANOID RL PAPER", "Rudin et al. (ETH Zürich) — Learning to Walk in Minutes", "Landmark paper demonstrating 4,096 parallel GPU robots + domain randomization transferring zero-shot to physical hardware.", "https://arxiv.org/abs/2109.11978"),
            ],
            "code": ["src/pokebot/sim/training/cp2_envs.py", "src/pokebot/sim/training/checkpoint2_rl.py", "src/pokebot/control/onnx_policy.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab04_ppo_clip_and_onnx.py",
            "lab_desc": "Compares GAE(λ) bias–variance across λ ∈ {0, 0.95, 1.0}, demonstrates PPO clipping at r=3.50, and benchmarks Hitmonlee's real folded ONNX policy on CPU.",
            "exams": [
                ("QUANTITATIVE", "Suppose <code>Â<sub>t</sub> = −1.50</code> (a bad action that caused a stumble), <code>ε = 0.20</code>, and the policy already lowered <code>r<sub>t</sub>(θ) = 0.65</code>. What is <code>L<sup>CLIP</sup></code> and its gradient <code>∂L<sup>CLIP</sup>/∂r<sub>t</sub></code>?", "Unclipped: <code>0.65 × (−1.50) = −0.975</code>. Clipped: <code>0.80 × (−1.50) = −1.200</code>. Because <code>min(−0.975, −1.200) = −1.200</code>, the objective sits on the flat floor — gradient is <strong>0</strong>, preventing over-penalization!"),
                ("BUG-SPOTTING", "You train a box-jump policy rewarding torso height <code>z</code>. Watching the rollout, Hitmonlee jams its shins against the box edge and vibrates upward on contact penetration instead of jumping cleanly. What happened?", "<strong>Reward hacking!</strong> Without strict both-feet-airborne clearance checks, zero-ramp vertical geometry, and <code>&lt;4g</code> landing penalties, RL exploits physics solver loopholes."),
                ("CONFERENCE DEFENSE", "How can an Asymmetric Critic legally read exact simulator floor friction during training if Hitmonlee has no friction sensor in an apartment?", "Because the Critic is strictly a training scaffold used to compute clean advantage gradients and is <strong>deleted before deployment</strong>. Only the Actor MLP (which never sees privileged truth) ships to the Jetson."),
            ],
        },
        {
            "id": "M05",
            "chap_num": 8,
            "track": "Track C · Frontier Physical AI",
            "cat": "PERCEPTION & AUTONOMY",
            "cat_cls": "cat-ai",
            "title": "Multi-Wave Perception, 60 GHz Glass Radar, A* Planning & Priority BTs",
            "short": "Perception & BT",
            "time": "Brief 20 min · Full Lecture + Lab 2.0 hrs",
            "prereqs": "M01 (SE(3) transforms), basic graph search & optics",
            "why": "Explains why RGB cameras and 905 nm LiDAR walk straight into clean Singapore balcony glass, how 60 GHz mmWave radar catches it, and why a deterministic Priority Behavior Tree guards every user and LLM command.",
            "intro": [
                "A robot with perfect leg balance is still dangerous in a home if it walks blindly through a clean glass balcony door or barges into a private bathroom. Real-world apartment autonomy rests on three distinct pillars: perceiving geometry across multiple electromagnetic wavelengths, planning collision-free paths on an inflated 2D occupancy map, and enforcing non-negotiable safety overrides.",
                "In this lecture, we start from pinhole camera projection and explain why optical sensors fail on glass, build admissible 8-connected A* search over configuration space, and show why modern humanoids replace tangled finite-state machines with deterministic Priority Behavior Trees.",
            ],
            "objectives": [
                "Project 3D world points onto 2D camera pixels via intrinsics <code>K</code> and extrinsics <code>[R | t]</code>.",
                "Explain via Fresnel/dielectric physics why 60 GHz mmWave radar detects clear apartment glass that 905 nm LiDAR misses.",
                "Verify A* admissibility (<code>h(n) ≤ h*(n)</code>) and configuration-space obstacle inflation by robot radius.",
                "Design a deterministic Priority Behavior Tree ensuring E-Stop, thermal cutoff, glass halt, and room geofences always preempt L4 LLM commands.",
            ],
            "sections": [
                {
                    "sec": "§5.1",
                    "title": "Pinhole Camera Geometry & Electromagnetic Complementarity",
                    "depth": "brief",
                    "paras": [
                        "Every onboard RGB and depth camera maps a 3D world point <code>X<sub>w</sub> = [X, Y, Z, 1]<sup>T</sup></code> into 2D pixel coordinates <code>u = [u<sub>x</sub>, u<sub>y</sub>, 1]<sup>T</sup></code> through a two-step transformation: first rotating and translating the point into the camera frame via <strong>extrinsics <code>[R | t]</code></strong>, then scaling by focal lengths and optical center via <strong>intrinsics <code>K</code></strong> (and dividing by optical depth <code>z<sub>c</sub></code>).",
                        "Yet visible cameras and 905 nm infrared LiDAR share one major blind spot: clean glass has refractive index <code>n ≈ 1.5</code> (~4% Fresnel reflectance per surface), transmitting ~92% of optical light straight through. At <strong>60 GHz millimeter-wave radar</strong> (<code>λ = 5 mm</code>), glass has high dielectric permittivity (<code>ε<sub>r</sub> ≈ 6–7</code>), producing strong surface reflection and penetrating rain/steam; paired with <strong>8–14 μm Long-Wave Infrared (LWIR) thermal</strong> imaging for dark human detection, fusing <code>min(d<sub>optical</sub>, d<sub>radar</sub>)</code> guarantees clear-glass braking.",
                    ],
                    "equation": {
                        "num": "Eq. 5.1",
                        "title": "Pinhole Camera Projection Equation",
                        "math": (
                            f"{sym('z<sub>c</sub>', 'param', 'Camera Optical Depth', 'm', 'Forward distance of 3D point along the camera optical axis.', 'Positive for points in front of lens')} "
                            f"{sym('u', 'state', 'Homogeneous Pixel Vector', 'px [ux, uy, 1]ᵀ', '2D image pixel vector (before Brown-Conrady lens distortion).', '8 onboard cameras · 0% self-occlusion')} = "
                            f"{sym('K', 'param', 'Camera Intrinsics Matrix', '3×3 [px]', 'Encodes focal lengths (fx, fy) and principal optical center (cx, cy).', 'Front stereo IMX708 + wrist cam + D435i')} "
                            f"[ {sym('R | t', 'env', 'Camera Extrinsics', '3×4 SE(3)', 'Rigid rotation R and translation t from world frame into camera frame.', 'D435i pitched −52° → 7.9 cm ahead of claws')} ] "
                            f"{sym('X<sub>w</sub>', 'env', 'Homogeneous 3D World Point', 'ℝ⁴ [X, Y, Z, 1]ᵀ', '3D point location in the inertial world frame.', 'Fused with 4D LiDAR + 2× 60 GHz radar')}"
                        ),
                        "notation": [
                            ("z<sub>c</sub>", "param", "m", "Optical depth (z-coordinate of the 3D point in the camera frame; dividing by z<sub>c</sub> recovers exact pixels)."),
                            ("u", "state", "ℝ<sup>3</sup> (px)", "Homogeneous 2D pixel vector [u<sub>x</sub>, u<sub>y</sub>, 1]<sup>T</sup>."),
                            ("K", "param", "ℝ<sup>3×3</sup> (px)", "Upper-triangular camera calibration matrix containing focal lengths f<sub>x</sub>, f<sub>y</sub> and optical center c<sub>x</sub>, c<sub>y</sub>."),
                            ("[R | t]", "env", "ℝ<sup>3×4</sup>", "Extrinsic rigid transform mapping world coordinates into the camera's local coordinate frame."),
                            ("X<sub>w</sub>", "env", "ℝ<sup>4</sup> (m)", "3D point in homogeneous world coordinates [X, Y, Z, 1]<sup>T</sup>."),
                        ],
                    },
                },
                {
                    "sec": "§5.2",
                    "title": "Configuration-Space A* Navigation & Admissible Heuristics",
                    "depth": "brief",
                    "paras": [
                        "To navigate a cluttered Singapore apartment without bumping sofas or doorways, we build a 2D occupancy grid (<code>0.05 m</code> cells) and <strong>inflate every obstacle by Hitmonlee's body radius (<code>0.26 m</code>)</strong>. That geometric trick reduces the 3D robot to a single moving point in free configuration space.",
                        "On that grid, 8-connected <strong>A* search</strong> expands the grid cell <code>n</code> minimizing total estimated path cost <code>f(n)</code>. As long as the remaining-distance heuristic <code>h(n)</code> NEVER overestimates true shortest distance (called <strong>admissibility</strong> — e.g. Euclidean distance with exact <code>√2</code> diagonal steps), A* is mathematically guaranteed to return the shortest collision-free route:",
                    ],
                    "equation": {
                        "num": "Eq. 5.2",
                        "title": "Admissible A* Priority Function",
                        "math": (
                            f"{sym('f(n)', 'act', 'Total Estimated Path Cost', 'm', 'Priority key used by the min-heap to choose the next grid cell to expand.', '0.03 m mean cross-track error in SG Apt')} = "
                            f"{sym('g(n)', 'state', 'Exact Cost From Start', 'm', 'Accumulated path length from start to cell n (1.0 orthogonal, √2 diagonal).', '0.05 m grid cells inflated by 0.26 m')} + "
                            f"{sym('h(n)', 'param', 'Admissible Heuristic', 'm', 'Lower bound on remaining distance to goal: h(n) ≤ h*(n).', 'Exact Euclidean distance hypot(Δx, Δy)')}"
                        ),
                        "notation": [
                            ("f(n)", "act", "m", "Estimated total length of the cheapest path passing through grid cell n."),
                            ("g(n)", "state", "m", "Exact shortest path length discovered so far from start cell to n."),
                            ("h(n)", "param", "m", "Heuristic estimate from n to goal; must satisfy h(n) ≤ true optimal remaining cost h*(n)."),
                        ],
                    },
                },
                {
                    "sec": "§5.3",
                    "title": "Priority Behavior Trees: Why Safety Is Never Left to an LLM",
                    "depth": "full",
                    "paras": [
                        "Traditional finite-state machines (FSMs) explode into unmaintainable transition spaghetti as soon as you combine battery warnings, thermal limits, glass detection, quiet hours, private-room geofences, and voice commands.",
                        "Modern humanoids use a <strong>Priority Behavior Tree (BT)</strong> evaluated deterministically at 30 Hz from highest to lowest priority: <code>P0 Hardware E-Stop &gt; P1 Fall Recovery &gt; P2 Thermal / Critical Battery &gt; P3 Manual Teleop &gt; P4 60 GHz Glass Halt &amp; Private-Room Geofence &gt; P5 User Command &gt; P6 Autonomous Free-Will</code>. No matter what a user says or an LLM hallucinates, a lower-priority node can never override a higher-priority safety guard.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example 5.1 — Calculating Minimum 60 GHz Glass-Halt Braking Distance",
                "problem": "Hitmonlee walks briskly at v = 0.85 m/s toward a clean balcony glass door. Optical LiDAR reads 4.50 m (seeing straight through the glass), while the front TI IWR6843 60 GHz radar detects the glass surface. Assuming 100 ms perception-to-command lag and 1.50 m/s² max safe deceleration, verify whether our 0.75 m glass-halt trigger distance is sufficient.",
                "given": [
                    "Walking speed <code>v = 0.85 m/s</code>, safe braking deceleration <code>a = 1.50 m/s²</code>.",
                    "End-to-end perception + BT reaction lag: <code>t<sub>lag</sub> = 0.10 s</code>.",
                    "Configured L2 Glass-Halt trigger threshold: <code>d<sub>trigger</sub> = 0.75 m</code>.",
                ],
                "steps": [
                    ("Step 1 — Distance traveled during 100 ms perception lag", "d<sub>react</sub> = v · t<sub>lag</sub> = 0.85 × 0.10 = <strong>0.085 m</strong>"),
                    ("Step 2 — Physical braking distance from kinematics (v² = 2 a d)", "d<sub>brake</sub> = v² / (2 a) = 0.85² / (2 × 1.50) = 0.7225 / 3.0 = <strong>0.241 m</strong>"),
                    ("Step 3 — Total minimum stopping distance vs. trigger threshold", "d<sub>stop</sub> = 0.085 + 0.241 = <strong>0.326 m</strong> &lt;&lt; 0.75 m &nbsp;(<strong>2.30× safety margin!</strong>)"),
                ],
                "takeaway": "Triggering the L2 Glass-Halt guard at <code>0.75 m</code> leaves more than <strong>2× stopping margin</strong> even when optical cameras and LiDAR are 100% blind to clean glass.",
            },
            "ext": [
                ("UNIVERSITY LECTURES", "Cyrill Stachniss — Photogrammetry, Mapping & SLAM (Univ. of Bonn)", "World-renowned, crystal-clear university lectures on camera projection matrices, occupancy grids, ICP, and SLAM.", "https://www.youtube.com/@CyrillStachniss"),
                ("OPEN TEXTBOOK", "Colledanchise & Ögren — Behavior Trees in Robotics and AI", "Free concise textbook explaining why modern drones and humanoids use Priority Behavior Trees instead of FSMs.", "https://arxiv.org/abs/1709.00084"),
            ],
            "code": ["src/pokebot/autonomy/world_io.py", "src/pokebot/autonomy/apartment_nav.py", "src/pokebot/autonomy/behavior_tree.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab05_glass_radar_astar.py",
            "lab_desc": "Runs Hitmonlee's real OccupancyGrid2D + 8-connected A* around a sofa, then injects a clear-glass balcony barrier to compare optical-blind crash vs. 60 GHz radar-fused halt.",
            "exams": [
                ("QUANTITATIVE", "If Hitmonlee sprints at <code>1.40 m/s</code> with the same <code>100 ms</code> lag and <code>1.50 m/s²</code> braking deceleration, what minimum stopping distance is needed — and does <code>0.75 m</code> still suffice?", "<code>d<sub>stop</sub> = 1.40(0.10) + 1.40²/(3.0) = 0.140 + 0.653 = 0.793 m</code> — exceeding <code>0.75 m</code>! That is why Hitmonlee caps indoor apartment speed below <code>0.9 m/s</code>."),
                ("BUG-SPOTTING", "A developer hardcodes A* diagonal step cost to <code>1.414</code> while using exact Euclidean heuristic <code>hypot(dx, dy)</code>. What subtle guarantee breaks?", "Because <code>1.414 &lt; √2 = 1.41421356...</code>, the Euclidean heuristic slightly <em>overestimates</em> grid cost on long diagonals, violating admissibility (<code>h(n) ≤ h*(n)</code>). Always use exact <code>math.sqrt(2.0)</code>."),
                ("CONFERENCE DEFENSE", "Why keep a deterministic Priority Behavior Tree in L2 if Hitmonlee already runs an LLM in L4?", "LLMs are slow (0.5–2 s) and probabilistic. Hard safety invariants — E-Stop, thermal cutoff, clear-glass braking, and private bathroom geofences — must run deterministically at 30 Hz regardless of what the LLM says."),
            ],
        },
        {
            "id": "M06",
            "chap_num": 9,
            "track": "Track C · Frontier Physical AI",
            "cat": "VLA & IMITATION",
            "cat_cls": "cat-ai",
            "title": "Vision-Language-Action (VLA), Action Chunking & Flow Matching",
            "short": "VLAs & Flow",
            "time": "Brief 25 min · Full Lecture + Lab 3.0 hrs",
            "prereqs": "M04 (neural policies), ODEs & probability distributions",
            "why": "Demystifies 2025–2026's defining frontier breakthrough (π₀, Figure Helix, NVIDIA GR00T N1) — explaining why naive imitation crashes into obstacles, how Action Chunking removes jitter, and why Flow Matching beats Diffusion in 5–10 ODE steps.",
            "intro": [
                "Reinforcement learning excels at athletic locomotion where rewards are simple numbers (walk forward, don't fall). Dexterous everyday manipulation — folding laundry, picking up a mug by its handle, handing over a bottle — is far harder to score with hand-written rewards. Frontier labs solve manipulation by learning directly from human demonstrations conditioned on camera pixels and natural language: <strong>Vision-Language-Action (VLA)</strong> models.",
                "This lecture builds the modern VLA stack piece by piece: first showing why naive mean-squared-error imitation fails catastrophically on multimodal human data, then introducing Action Chunking (ACT) to hide inference lag, and finally deriving Conditional Flow Matching — the exact optimal-transport ODE powering Physical Intelligence's π₀ and NVIDIA GR00T N1.",
            ],
            "objectives": [
                "Prove mathematically why L2/MSE regression averages multimodal demonstrations straight into an obstacle.",
                "Calculate receding-horizon overlap for an <code>H</code>-step Action Chunk given model inference latency.",
                "Read the Conditional Flow Matching ODE and training loss, and connect it directly to linear interpolation between noise and demo chunks.",
                "Explain the dual-system <strong>S2 (VLM) → S1 (VLA) → S0 (500 Hz WBC)</strong> architecture used by Figure Helix, GR00T, and Hitmonlee #106.",
            ],
            "sections": [
                {
                    "sec": "§6.1",
                    "title": "Why Naive MSE Imitation Crashes — And How Action Chunking Fixes Jitter",
                    "depth": "brief",
                    "paras": [
                        "Suppose you teleoperate Hitmonlee 100 times to reach around a vase: 50 demos curve cleanly to the <strong>left</strong> (<code>y = +1</code>) and 50 demos curve cleanly to the <strong>right</strong> (<code>y = −1</code>). Under standard L2 / Mean-Squared-Error loss, minimizing expected squared error sets <code>∂/∂ŷ 𝔼[(a − ŷ)² | o] = 0 ⇒ ŷ* = 𝔼[a | o] = 0</code> — driving the hand straight through the vase! To handle multimodal human demonstrations, the policy MUST represent a <em>generative distribution</em> that commits cleanly to ONE valid path.",
                        "Second, predicting only a single next frame at 20 Hz creates jerky motion and compounding errors. <strong>Action Chunking (ACT)</strong> predicts a smooth block of <code>H = 16</code> future actions (each of dimension <code>D</code>) at once. Using <strong>receding-horizon re-planning</strong>, the robot executes the first few steps while the GPU computes the next chunk in the background — keeping motion silky even with 100 ms network/GPU latency.",
                    ],
                },
                {
                    "sec": "§6.2",
                    "title": "Conditional Flow Matching: Turning Noise Into Smooth Action Chunks",
                    "depth": "brief",
                    "paras": [
                        "How does a generative VLA sample a clean <code>H</code>-step action chunk <code>x<sub>1</sub></code> in milliseconds? Earlier Diffusion Policies ran 50–100 noisy denoising steps — too slow for nimble 20 Hz control. <strong>Conditional Flow Matching (CFM)</strong> trains a neural vector field <code>v<sub>θ</sub></code> along straight linear paths <code>x<sub>τ</sub> = (1 − τ) x<sub>0</sub> + τ x<sub>1</sub></code> from Gaussian noise <code>x<sub>0</sub> ~ 𝒩(0, I)</code> to a real demo chunk <code>x<sub>1</sub></code>.",
                        "Wait — if §6.1 proved L2 loss averages modes, why doesn't CFM's L2 regression loss collapse to the mean? Because <code>v<sub>θ</sub></code> is conditioned on the <strong>random noisy state <code>x<sub>τ</sub></code></strong> (not just <code>o<sub>t</sub></code>): seeds starting slightly on the left side of Gaussian space flow cleanly along the left basin toward Mode A, while seeds on the right flow cleanly into Mode B! At test time we simply integrate the ODE from <code>τ = 0</code> to <code>τ = 1</code> in <strong>5 to 10 Euler steps</strong>:",
                    ],
                    "equation": {
                        "num": "Eq. 6.1",
                        "title": "Conditional Flow Matching ODE & Regression Loss (Lipman et al. / π₀)",
                        "math": (
                            f"{frac('dx<sub>τ</sub>', 'dτ')} = "
                            f"{sym('v<sub>θ</sub>', 'act', 'Learned Flow Vector Field', 'neural net', 'Action expert conditioned on current visual frames and language goal.', 'Core of Physical Intelligence π₀ & GR00T N1')}"
                            f"({sym('x<sub>τ</sub>', 'state', 'Interpolated Action Chunk', 'ℝᴴˣᴰ', 'Noisy chunk at dimensionless flow time τ ∈ [0, 1]: (1−τ)x₀ + τx₁.', 'Starts at N(0, I), lands on clean H=16 chunk')}, τ | "
                            f"{sym('o<sub>t</sub>', 'env', 'Visual + Proprio Obs', 'RGB + q', 'Eye stereo + right-wrist camera pixels plus current joint angles.', 'Hitmonlee cam_wrist_inspect_right + eyes')}, "
                            f"{sym('ℓ', 'env', 'Language Goal', 'tokens', 'Natural EN/中文 instruction from user or System 2 VLM.', 'e.g. Hand me the bottle on the desk')})"
                            f"&nbsp;&nbsp;,&nbsp;&nbsp;&nbsp;"
                            f"{sym('ℒ<sub>CFM</sub>(θ)', 'act', 'Flow-Matching Loss', 'scalar', 'Expected squared error between predicted velocity and straight target x₁ − x₀.', 'Trained over random τ ~ U[0,1], x₀ ~ N(0,I)')} = "
                            f"𝔼 ‖ {sym('v<sub>θ</sub>', 'act', 'Learned Flow Vector Field', 'neural net', 'Predicted transport velocity at noisy chunk xτ.', 'Same vector field integrated at test time')}("
                            f"{sym('x<sub>τ</sub>', 'state', 'Interpolated Action Chunk', 'ℝᴴˣᴰ', 'Linear blend (1−τ)x₀ + τx₁.', 'Conditions flow into distinct valid modes')}, τ | "
                            f"{sym('o<sub>t</sub>', 'env', 'Visual + Proprio Obs', 'RGB + q', 'Camera pixels + joint angles.', 'Eye + wrist cameras')}, "
                            f"{sym('ℓ', 'env', 'Language Goal', 'tokens', 'Language instruction.', 'EN / 中文 command')}) − ({sym('x<sub>1</sub>', 'state', 'Demo Action Chunk', 'ℝᴴˣᴰ', 'Ground-truth H-step action block from LeRobot dataset.', 'Recorded in demo_recorder.py')} − x<sub>0</sub>) ‖<sup>2</sup>"
                        ),
                        "notation": [
                            ("τ ∈ [0, 1]", "param", "unitless", "Dimensionless flow-integration time (NOT clock time or torque): τ=0 is pure noise, τ=1 is a clean action chunk."),
                            ("x<sub>0</sub>, x<sub>1</sub>, x<sub>τ</sub>", "state", "ℝ<sup>H×D</sup>", "Gaussian start sample x<sub>0</sub> ~ 𝒩(0, I), H-step demo chunk x<sub>1</sub> (each action of dimension D), and linear blend x<sub>τ</sub> = (1−τ)x<sub>0</sub> + τx<sub>1</sub>."),
                            ("v<sub>θ</sub>", "act", "neural net", "Learned velocity field predicting the straight transport direction (x<sub>1</sub> − x<sub>0</sub>)."),
                            ("ℒ<sub>CFM</sub>(θ), 𝔼", "act / param", "scalar loss", "Flow-matching loss averaged over τ ~ U(0,1), x<sub>0</sub> ~ 𝒩(0, I), and dataset demos (x<sub>1</sub>, o<sub>t</sub>, ℓ) ~ 𝒟."),
                            ("o<sub>t</sub>, ℓ", "env", "images + text", "Current camera frames + joint proprioception o<sub>t</sub> and natural-language instruction ℓ."),
                        ],
                    },
                    "anim": ("anim_m06_flow_matching", "FIG 6.1 // CONDITIONAL FLOW MATCHING ODE VS. NAIVE MSE CRASH", "Straight flow trajectories split cleanly around the central obstacle into valid left/right modes while naive MSE averages dead-center."),
                },
                {
                    "sec": "§6.3",
                    "title": "Dual-System Humanoid Control (S2 → S1 → S0)",
                    "depth": "full",
                    "paras": [
                        "Why not run a single 20 Hz VLA directly to all 34 joint torques? From Lecture M02 (Eq. 2.2), a 50 ms delay at 20 Hz collapses bipedal phase margin and drops the humanoid immediately. Frontier humanoids — Figure Helix, NVIDIA GR00T N1, and Hitmonlee #106 — therefore separate three distinct frequencies: <strong>System 2 (0.5–2 Hz VLM)</strong> understands semantics and breaks tasks into subgoals; <strong>System 1 (10–20 Hz VLA)</strong> emits smooth upper-body manipulation &amp; velocity chunks; and <strong>System 0 (500 Hz RL / WBC spine)</strong> keeps both feet balanced under gravity and pushes.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example 6.1 — Receding-Horizon Chunk Alignment Under 100 ms VLA Latency",
                "problem": "Hitmonlee streams eye + wrist camera frames to a remote π₀ / GR00T VLA server with 100 ms round-trip inference latency. Each returned chunk holds H = 16 actions spaced at 50 Hz (20 ms apart). Determine the total horizon and how many leading actions are already stale upon arrival.",
                "given": [
                    "Chunk length <code>H = 16 steps</code>, control spacing <code>Δt = 20 ms</code> (50 Hz).",
                    "End-to-end network + GPU inference latency: <code>t<sub>lat</sub> = 100 ms</code>.",
                ],
                "steps": [
                    ("Step 1 — Total future motion covered by one chunk", "T<sub>chunk</sub> = H × Δt = 16 × 20 ms = <strong>320 ms</strong>"),
                    ("Step 2 — Leading steps already elapsed while waiting for GPU reply", "k<sub>stale</sub> = t<sub>lat</sub> / Δt = 100 / 20 = <strong>5 steps</strong>"),
                    ("Step 3 — Remaining valid horizon executed before next chunk arrives", "16 − 5 = <strong>11 fresh steps (220 ms)</strong> — plenty of buffer to trigger the next async query cleanly!"),
                ],
                "takeaway": "Real-Time Chunking discards the 5 stale leading steps and starts executing cleanly at index 5 while requesting the next chunk — hiding 100 ms GPU latency completely.",
            },
            "ext": [
                ("FRONTIER VLA", "Physical Intelligence — π₀ Flow-Matching VLA", "Landmark architecture pairing a VLM backbone with a Flow-Matching action expert for general dexterous manipulation.", "https://www.physicalintelligence.company/blog/pi0"),
                ("HUMANOID VLA", "Figure AI — Helix Dual-System S1/S2 Architecture", "Engineering overview showing slow semantic VLM steering a fast visuomotor humanoid controller.", "https://www.figure.ai/news/helix"),
                ("OPEN WEIGHTS", "NVIDIA Isaac GR00T N1 Foundation Model", "Open dual-system humanoid model compatible with Hitmonlee's LeRobot v2.1 + modality.json exporter.", "https://arxiv.org/abs/2503.14734"),
                ("CORE MATH", "Lipman et al. — Flow Matching for Generative Modeling", "Clean 12-page paper deriving Conditional Flow Matching (CFM) from continuous normalizing flows.", "https://arxiv.org/abs/2210.02747"),
            ],
            "code": ["src/pokebot/cognition/vla_client.py", "src/pokebot/cognition/wrist_inspector.py", "src/pokebot/cognition/demo_recorder.py"],
            "lab_cmd": "conda activate pokebot\npython labs/lab06_flow_matching_2d.py",
            "lab_desc": "Trains a 45-line PyTorch independent-coupling Conditional Flow Matching model on CPU in ~2.5 s, proving 95% multimodal obstacle avoidance vs. 0% for naive MSE.",
            "exams": [
                ("QUANTITATIVE", "If your Euler ODE integrator uses <code>N = 8</code> uniform steps from <code>τ = 0</code> to <code>τ = 1</code>, what is the step size <code>Δτ</code> — and why does straight linear interpolation need far fewer steps than curved diffusion?", "<code>Δτ = 1 / 8 = 0.125</code>. Straight optimal-transport paths have near-constant velocity along the trajectory, so coarse Euler integration introduces tiny discretization error compared to sharply curved diffusion SDEs."),
                ("BUG-SPOTTING", "You train a manipulation network with L2/MSE loss on 500 teleop demos where half grasp a mug by the handle and half by the rim. At test time the fingers hover in empty air between handle and rim. Why?", "<strong>Mode averaging!</strong> Under L2 loss the optimal prediction is the mean of both valid modes, which lies outside both grasps. Replace L2 with Flow Matching or Diffusion."),
                ("CONFERENCE DEFENSE", "Why shouldn't we delete RL/WBC and feed a 20 Hz VLA directly into all 34 leg and arm torques?", "Bipedal balance requires 200–500 Hz closed-loop torque feedback; 50 ms delay at 20 Hz erodes phase margin (Eq. 2.2) and drops the robot immediately. Keep a 500 Hz S0 balance spine underneath a 10–20 Hz S1 VLA."),
            ],
        },
        {
            "id": "M07",
            "chap_num": 10,
            "track": "Track C · Frontier Physical AI",
            "cat": "WORLD MODELS & GPI",
            "cat_cls": "cat-ai",
            "title": "VLMs, Persistent Memory, World Models (JEPA / Dreamer) & Safe Free Will",
            "short": "World Models",
            "time": "Brief 20 min · Full Lecture + Lab 2.0 hrs",
            "prereqs": "M04 (RL), M05 (Priority BT), M06 (VLAs)",
            "why": "Completes the 5-Layer Humanoid OS: clarifying the exact difference between an LLM, VLM, VLA, and Learned World Model — plus how persistent 3-pillar SQLite memory and opt-in Free Will run safely inside Hitmonlee #106.",
            "intro": [
                "At any modern robotics meetup, four acronyms get tossed around almost interchangeably: <strong>LLM</strong>, <strong>VLM</strong>, <strong>VLA</strong>, and <strong>World Model (JEPA / Dreamer)</strong>. Confusing them leads to broken architectures — like trying to run balance through a chatbot or hoping an 8k context window remembers where you left your keys last Tuesday.",
                "In this final lecture, we separate all four cleanly, explain why frontier World Models predict compact <em>latent states</em> instead of raw RGB pixels, and tie the entire 5-layer stack together — from your live local Qwen 2.5 brain and SQLite memory today out to future General Physical Intelligence.",
            ],
            "objectives": [
                "Contrast the exact input/output contract and operating frequency of an LLM, VLM, VLA, and World Model.",
                "Explain why latent-space prediction (DreamerV3 RSSM &amp; Meta V-JEPA) beats raw pixel-by-pixel video generation for robotic planning.",
                "Architect 3-pillar external memory (Spatial, Episodic, Procedural) with explicit Owner forget/privacy controls.",
                "Design an opt-in autonomous 'Free Will' loop that remains strictly subordinate to L2 Quiet Hours and Private-Room Geofences.",
            ],
            "sections": [
                {
                    "sec": "§7.1",
                    "title": "LLM vs. VLM vs. VLA vs. World Model (No More Buzzword Fog)",
                    "depth": "brief",
                    "paras": [
                        "Each model class occupies a distinct layer and rate in the 5-Layer Humanoid OS. Hitmonlee's offline <code>qwen2.5:3b</code> is a fast <strong>text LLM</strong> (personality, EN/中文 dialogue, structured tool routing). A <strong>VLM</strong> (Cloud Gemini / GPT-4o / Qwen-VL) adds image understanding at ~0.5–2 Hz for high-level scene reasoning — still emitting text or goals, never motor torques.",
                        "A <strong>VLA</strong> (M06) adds a continuous action head outputting 20 Hz manipulation chunks. Finally, a <strong>World Model</strong> answers 'what will physically happen next if I take action <code>a<sub>t</sub></code>?' — allowing mental lookahead and planning before moving a single metal limb.",
                    ],
                },
                {
                    "sec": "§7.2",
                    "title": "Latent World Models: DreamerV3 vs. V-JEPA",
                    "depth": "brief",
                    "paras": [
                        "Predicting every raw RGB pixel of the next camera frame wastes enormous neural capacity hallucinating irrelevant details like carpet grain or flickering shadows. Modern World Models first pass observations through a learned encoder <code>z<sub>t</sub> = E(o<sub>t</sub>)</code> into a compact <strong>latent physical state</strong>, then learn forward dynamics purely inside that latent manifold.",
                        "Two flagship families lead the field: <strong>DreamerV3</strong> learns a compact stochastic Recurrent State-Space Model (RSSM) to train RL policies inside millions of imagined rollouts; <strong>V-JEPA</strong> (Yann LeCun / Meta AI) predicts masked spatiotemporal Vision Transformer patch embeddings deterministically without any pixel decoder, using a stop-gradient Exponential Moving Average (EMA) target encoder to prevent trivial representation collapse (<code>z<sub>t</sub> ≡ 0</code>):",
                    ],
                    "equation": {
                        "num": "Eq. 7.1",
                        "title": "Latent World-Model Dynamics & 3-Tier Cognitive Cascade",
                        "math": (
                            f"{sym('z<sub>t+1</sub>', 'state', 'Next Latent Physical State', 'latent vec / tokens', 'Abstract physical state (RSSM vector in DreamerV3; ViT patch tokens in V-JEPA).', 'Future Bay E1 upgrade target')} ∼ "
                            f"{sym('p<sub>φ</sub>', 'param', 'Learned Latent Dynamics', 'World Model', 'Predicts future physical state conditioned on current latent state and candidate action.', 'Mental lookahead before moving metal')}( · | "
                            f"{sym('z<sub>t</sub>', 'state', 'Encoded Current State', 'latent = E(ot)', 'Compressed representation stripping away irrelevant pixel noise.', 'Encoder maps camera obs → latent state')}, "
                            f"{sym('a<sub>t</sub>', 'act', 'Candidate Action', 'action', 'Hypothetical reach, step, or push evaluated in imagination.', 'Filtered by L2 safety + L4 Free Will')} )"
                            f"<br/><span style='font-size:15px;opacity:0.9;'>"
                            f"{sym('S2', 'env', 'System 2 (0.5–2 Hz)', 'LLM / VLM', 'Semantic planning + 3-pillar SQLite memory.', 'Local Qwen 2.5 + Cloud VLM Router')} → "
                            f"{sym('S1', 'act', 'System 1 (10–50 Hz)', 'VLA / RL', 'Reactive visuomotor chunks & athletic locomotion.', 'vla_client.py + folded ONNX')} → "
                            f"{sym('S0', 'state', 'System 0 (500 Hz)', 'WBC / CAN', 'Hard real-time motor spine & hardware E-Stop.', '500 Hz scheduler + STM32 watchdog')}</span>"
                        ),
                        "notation": [
                            ("z<sub>t</sub> = E(o<sub>t</sub>)", "state", "latent space", "Abstract encoded world state at step t (and predicted state z<sub>t+1</sub>), stripping irrelevant pixel clutter."),
                            ("p<sub>φ</sub>(· | z<sub>t</sub>, a<sub>t</sub>)", "param", "World Model", "Learned stochastic (DreamerV3) or deterministic (V-JEPA) latent forward-dynamics predictor."),
                            ("a<sub>t</sub>", "act", "action", "Candidate robot action evaluated mentally before physical execution."),
                            ("S2 → S1 → S0", "env / act / state", "1 Hz → 20 Hz → 500 Hz", "Hierarchical cascade decoupling slow language reasoning from fast motor balance."),
                        ],
                    },
                },
                {
                    "sec": "§7.3",
                    "title": "3-Pillar Persistent Memory & Safe Opt-In Free Will",
                    "depth": "full",
                    "paras": [
                        "An LLM's context window vanishes on reboot and degrades past a few thousand tokens. Hitmonlee's <code>memory_store.py</code> persists structured long-term knowledge inside <code>data/memory/106_hitmonlee/memory.sqlite</code> across three pillars: <strong>Spatial Memory</strong> (where objects &amp; rooms live), <strong>Episodic Memory</strong> (conversations &amp; events with the owner), and <strong>Procedural Preferences</strong> (favorite greetings, lighting modes) — with explicit Owner <code>DELETE /api/memory</code> wipe controls.",
                        "When the owner opts in via <code>l4_autonomous_free_will: true</code>, <code>free_will_loop.py</code> runs a gentle homeostatic motivation loop (curiosity, social check-in, self-docking on low battery). Crucially, Free Will emits <em>suggestions</em> at the lowest priority (<code>P6</code>) — meaning Quiet Hours (22:30–07:30 SGT), Private Room Geofences, and 60 GHz Glass Halt always override it cleanly.",
                    ],
                },
            ],
            "worked_example": {
                "title": "Example 7.1 — Latent State-Space Compression Ratio (Pixels vs. RSSM)",
                "problem": "Compare the state dimension of a raw RGB pixel-prediction video model (256×256×3) against a compact DreamerV3-style latent RSSM vector (512 floats) — and note how V-JEPA trades compactness for spatial grounding.",
                "given": [
                    "Raw camera frame: <code>256 × 256 × 3</code> RGB values.",
                    "Compact DreamerV3 latent vector: <code>512</code> floats.",
                ],
                "steps": [
                    ("Step 1 — Raw pixel state dimension", "D<sub>pixel</sub> = 256 × 256 × 3 = <strong>196,608 values per frame</strong>"),
                    ("Step 2 — Compression ratio into compact latent dynamics", "196,608 / 512 = <strong>384× smaller state space</strong>"),
                    ("Step 3 — Architectural trade-off vs. V-JEPA", "V-JEPA retains a grid of spatiotemporal ViT patch tokens (larger than 512 floats, yet far smaller than raw pixels) to preserve fine spatial object positions for manipulation."),
                ],
                "takeaway": "Predicting physics in latent space slashes dimensionality by two orders of magnitude — letting a robot imagine hundreds of candidate plans per second without generating photoreal wallpaper.",
            },
            "ext": [
                ("JEPA MANIFESTO", "Yann LeCun — A Path Towards Autonomous Machine Intelligence", "Foundational paper explaining why Joint-Embedding Predictive Architectures (JEPA) model physics in latent space rather than pixels.", "https://openreview.net/forum?id=BZ5a1r-kVsf"),
                ("VIDEO WORLD MODEL", "Meta AI — V-JEPA 2 for Robotic Understanding & Planning", "Demonstrates self-supervised video latent prediction paired with zero-shot action-conditioned robot planning.", "https://ai.meta.com/research/publications/v-jepa-2-self-supervised-video-models-enable-understanding-prediction-and-planning/"),
                ("LATENT RL", "Hafner et al. — Mastering Diverse Domains (DreamerV3)", "Landmark algorithm proving agents can master complex control purely inside learned latent RSSM rollouts.", "https://arxiv.org/abs/2301.04104"),
            ],
            "code": ["src/pokebot/cognition/vlm_router.py", "src/pokebot/cognition/memory_store.py", "src/pokebot/cognition/free_will_loop.py"],
            "lab_cmd": "conda activate pokebot\npokebot sandbox --arena sg_apartment --qwen",
            "lab_desc": "Talk live to Hitmonlee #106 with local Qwen 2.5 — test persistent spatial memory recall ('Remember my sunglasses are on the kitchen') and watch the private bathroom geofence refuse safely.",
            "exams": [
                ("QUANTITATIVE", "If a robot imagines <code>100</code> candidate 20-step trajectories inside a latent world model where each latent forward step takes <code>0.15 ms</code> (batched on GPU), how long does one full lookahead planning cycle take?", "<code>20 × 0.15 ms = 3.0 ms</code> (all 100 rollouts run in parallel on the GPU!) — fast enough for real-time 20–50 Hz receding-horizon planning."),
                ("BUG-SPOTTING", "You store chat history purely inside an LLM's 8k prompt window. Two weeks later the owner asks 'Where did I leave my keys?' and the robot hallucinates 'on the sofa.' What is missing?", "Structured external persistent memory! Hitmonlee's <code>memory_store.py</code> separates transient chat prompts from 3-pillar SQLite storage with deterministic lookup and Owner forget controls."),
                ("CONFERENCE DEFENSE", "Is Hitmonlee's local Qwen 2.5 (<code>qwen2.5:3b</code>) the same thing as a VLM, a VLA, or a World Model?", "No: <code>qwen2.5:3b</code> is an offline text LLM (chat &amp; tool routing); a VLM adds image reasoning (~1 Hz S2); a VLA adds a continuous 20 Hz action head (S1); and a World Model predicts future physical states under candidate actions."),
            ],
        },
    ]

    # =========================================================================
    # 29-TERM FRONTIER ROBOTICS JARGON DECODER
    # =========================================================================
    glossary: list[tuple[str, str, str, str]] = [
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
        ("MJX / Isaac Lab", "RL & Sim", "GPU-accelerated physics engines (JAX-MuJoCo / NVIDIA PhysX) simulating 4,096+ parallel humanoids for minute-scale RL.", "tools/training/train_cp2_gpu.py"),
        ("NVIDIA Omniverse / OpenUSD", "RL & Sim", "NVIDIA's real-time OpenUSD + RTX 3D simulation platform powering Isaac Sim (photoreal synthetic vision) & Isaac Lab (GPU RL).", "factory/export/isaac_usd.py"),
        ("WBC (Whole-Body Control)", "Control", "Coordinating legs, torso, arms, and contact forces simultaneously so reaching or kicking never tips the humanoid over.", "L1 · skill_blender.py"),
        ("MPC", "Control", "Model Predictive Control — solving a receding-horizon optimal control problem online at 20–100 Hz using an analytical dynamics model.", "M03 · Classical Ctrl"),
        ("ZMP / Capture Point", "Control", "Zero-Moment Point / Instantaneous Capture Point — classic bipedal balance metrics showing where to step to arrest a fall.", "M03 · Mass/COM Audit"),
        ("Invariant EKF (IEKF)", "Control", "Kalman filter formulated directly on Lie groups (SE₂(3)) so state-estimation error dynamics stay heading-invariant.", "L1 · state_estimator.py"),
        ("Behavior Tree (BT)", "Control", "Deterministic priority tree (Selector / Sequence / Guard nodes) arbitrating safety overrides & goals without FSM spaghetti.", "L2 · behavior_tree.py"),
        ("QDD (Quasi-Direct-Drive)", "Hardware", "High-torque BLDC motor + low gear ratio (~6:1–10:1): transparent, impact-safe, backdrivable torque control via motor current.", "22× RobStride RS"),
        ("FOC (Field-Oriented Control)", "Hardware", "20 kHz motor-drive vector transform (Clarke/Park) aligning stator current 90° to rotor flux for smooth, silent torque.", "Inside RobStride Drives"),
        ("MIT Mode (Impedance PD)", "Hardware", "Single CAN frame sending (q*, q̇*, Kp, Kd, τff) directly to each motor so compliant PD runs at 20 kHz on the drive.", "L0 · wire_codecs.py"),
        ("CAN-FD", "Hardware", "Controller Area Network Flexible Data-Rate (1 Mbps arb / 5 Mbps data) — deterministic industrial fieldbus linking Jetson to motors.", "4× Isolated Buses"),
        ("Closed-Chain Linkage", "Hardware", "Parallel mechanical loop (Hitmonlee's twin rear ankle pushrods) moving heavy motor mass up the leg for agile feet.", "Ankle 7075-T6 Rods"),
    ]

    return {
        "modules_a": modules_a,
        "modules_b": modules_b,
        "modules_c": modules_c,
        "glossary": glossary,
    }
