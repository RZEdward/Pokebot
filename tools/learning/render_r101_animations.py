"""Generate 5 Obsidian-Spec scientific math & physics animations for Robotics 101.

Outputs crisp H.264 MP4 looping videos + matching PNG poster frames under
`docs/learning/animations/` using our exact Obsidian Spec v3 palette:
  - Canvas:    #070708 / #0D0D0F
  - Gridlines: #1E1E22
  - Bronze:    #C89362 (Actuation / Control / Learned Field)
  - Emerald:   #2FD180 (State / Kinematics / Valid Path)
  - Sky:       #6EA8FE (External / Sensors / Environment)
  - Crimson:   #F04F4F (Instability / Fault / Naive Failure)
"""

from __future__ import annotations

import math
from pathlib import Path

import imageio.v2 as imageio
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "docs" / "learning" / "animations"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BG = "#070708"
SURF = "#0D0D0F"
RULE = "#1E1E22"
INK = "#F2F2F4"
INK2 = "#9A9AA6"
INK3 = "#6A6A78"
BRONZE = "#C89362"
BRONZE_HI = "#DFB082"
EMERALD = "#2FD180"
SKY = "#6EA8FE"
CRIMSON = "#F04F4F"
GOLD = "#D4A14A"

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": SURF,
    "axes.edgecolor": RULE,
    "axes.labelcolor": INK2,
    "xtick.color": INK3,
    "ytick.color": INK3,
    "text.color": INK,
    "font.family": "DejaVu Sans",
    "mathtext.fontset": "stix",
})


def _fig_to_rgb(fig: plt.Figure) -> np.ndarray:
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3]
    h, w = buf.shape[:2]
    return buf[: h - (h % 2), : w - (w % 2), :].copy()


def _save_mp4_and_poster(stem: str, frames: list[np.ndarray], fps: int = 24, poster_idx: int | None = None) -> None:
    mp4_p = OUT_DIR / f"{stem}.mp4"
    png_p = OUT_DIR / f"{stem}_poster.png"
    with imageio.get_writer(str(mp4_p), fps=fps, codec="libx264", quality=8, macro_block_size=1) as w:
        for fr in frames:
            w.append_data(fr)
    p_idx = (len(frames) // 2) if poster_idx is None else poster_idx
    imageio.imwrite(str(png_p), frames[min(p_idx, len(frames) - 1)])
    print(f"[anim] {mp4_p.name} ({len(frames)} frames, {mp4_p.stat().st_size // 1024} KB)")


def render_m01_ankle_jacobian() -> None:
    """M01: Parallel twin-rod ankle pitch/roll coupling + live Jacobian torque mapping."""
    frames: list[np.ndarray] = []
    n_frames = 96
    # Hitmonlee ankle geometry (rear offset r_p = 46 mm, lateral half-span r_r = 28 mm)
    r_p, r_r = 0.046, 0.028

    for k in range(n_frames):
        th = 2.0 * math.pi * k / n_frames
        # First half: pure pitch (common-mode rods); second half: pure roll (differential rods)
        if k < n_frames // 2:
            t_loc = 2.0 * math.pi * k / (n_frames // 2)
            pitch = 0.34 * math.sin(t_loc)
            roll = 0.0
            mode_txt = "COMMON-MODE PUSH: BOTH RODS IN PHASE → PURE PITCH TORQUE"
        else:
            t_loc = 2.0 * math.pi * (k - n_frames // 2) / (n_frames // 2)
            pitch = 0.0
            roll = 0.24 * math.sin(t_loc)
            mode_txt = "DIFFERENTIAL PUSH: OPPOSING RODS → PURE ROLL TORQUE"

        # Linearized parallel ankle kinematics: [dz_L, dz_R]^T = J_a [pitch, roll]^T
        J_a = np.array([[r_p, r_r], [r_p, -r_r]])
        dz = J_a @ np.array([pitch, roll])
        if k < n_frames // 2:
            tau_des = np.array([42.0 * math.sin(2.0 * math.pi * k / (n_frames // 2)), 0.0])
        else:
            tau_des = np.array([0.0, 24.0 * math.sin(2.0 * math.pi * (k - n_frames // 2) / (n_frames // 2))])
        f_rods = np.linalg.solve(J_a.T, tau_des)  # tau = J_a^T f_rods

        fig = plt.figure(figsize=(10.6, 4.6), dpi=110)
        fig.suptitle("M01 // CLOSED-CHAIN PARALLEL ANKLE PUSHROD JACOBIAN", x=0.03, y=0.96,
                     ha="left", va="top", fontsize=11, fontweight="bold", color=BRONZE_HI, family="monospace")
        fig.text(0.97, 0.96, mode_txt, ha="right", va="top", fontsize=8.5, color=EMERALD, family="monospace")

        # Left subplot: Rear schematic showing twin rods + foot plate tilt
        ax1 = fig.add_axes([0.04, 0.12, 0.42, 0.74])
        ax1.set_xlim(-1.2, 1.2)
        ax1.set_ylim(-0.9, 1.45)
        ax1.set_aspect("equal")
        ax1.grid(True, color=RULE, lw=0.6, ls="--")
        ax1.set_title("Rear View — Twin 7075-T6 Pushrods & Foot Plate", fontsize=9.5, color=INK, pad=8)

        # Shank column & upper RS-03 crank pivots
        ax1.plot([0, 0], [0.0, 1.25], color="#3A3A46", lw=10, solid_capstyle="butt")
        ax1.scatter([0], [0], color=INK, s=55, zorder=6)
        ax1.text(0.08, 0.05, "Ankle U-Joint", fontsize=8, color=INK2)

        # Foot plate endpoints (rigidly coupled in phase with dz = J_a [pitch, roll]^T!)
        xL, xR = -0.62, 0.62
        yL = -0.22 + dz[0] * 10.5
        yR = -0.22 + dz[1] * 10.5
        ax1.plot([xL - 0.18, xR + 0.18], [yL - 0.12, yR - 0.12], color=BRONZE, lw=7, solid_capstyle="round")
        ax1.plot([0, xL], [0, yL], color=INK3, lw=1.4, ls=":")
        ax1.plot([0, xR], [0, yR], color=INK3, lw=1.4, ls=":")

        # Upper motor cranks (vertical displacement proportional to dz)
        cLx, cLy = -0.58, 0.95 + dz[0] * 10.5
        cRx, cRy = 0.58, 0.95 + dz[1] * 10.5
        ax1.plot([0, cLx], [0.95, cLy], color=SKY, lw=3.2)
        ax1.plot([0, cRx], [0.95, cRy], color=SKY, lw=3.2)
        # Twin pushrods (color intensity shows tension/compression)
        colL = EMERALD if f_rods[0] >= 0 else CRIMSON
        colR = EMERALD if f_rods[1] >= 0 else CRIMSON
        ax1.plot([cLx, xL], [cLy, yL], color=colL, lw=4.0)
        ax1.plot([cRx, xR], [cRy, yR], color=colR, lw=4.0)
        ax1.scatter([cLx, cRx, xL, xR], [cLy, cRy, yL, yR], color=INK, s=36, zorder=7)
        ax1.text(cLx - 0.36, 0.42, f"$f_L$\n{f_rods[0]:+.0f} N", fontsize=8.5, color=colL, family="monospace", fontweight="bold")
        ax1.text(cRx + 0.08, 0.42, f"$f_R$\n{f_rods[1]:+.0f} N", fontsize=8.5, color=colR, family="monospace", fontweight="bold")
        ax1.set_xticks([])
        ax1.set_yticks([])

        # Right subplot: Live Jacobian mapping bar chart
        ax2 = fig.add_axes([0.55, 0.18, 0.41, 0.64])
        labels = ["Rod L Force\n($f_L / 10$ N)", "Rod R Force\n($f_R / 10$ N)", "Ankle Pitch\n($\\tau_p$ Nm)", "Ankle Roll\n($\\tau_r$ Nm)"]
        vals = [f_rods[0] / 10.0, f_rods[1] / 10.0, tau_des[0], tau_des[1]]
        cols = [SKY, SKY, BRONZE, EMERALD]
        bars = ax2.bar(labels, vals, color=cols, width=0.52, edgecolor=RULE)
        ax2.axhline(0, color=INK3, lw=1.0)
        ax2.set_ylim(-65, 65)
        ax2.set_ylabel("Scaled Force (N/10) & Torque (Nm)", fontsize=8.0)
        ax2.grid(True, axis="y", color=RULE, lw=0.7, ls="--")
        ax2.set_title(r"$\boldsymbol{\tau}_{\mathrm{ankle}} = \mathbf{J}_a^T \mathbf{f}_{\mathrm{rods}}$   ($r_p=46\mathrm{mm},\ r_r=28\mathrm{mm}$)",
                      fontsize=9.5, color=INK, pad=10)
        ax2.tick_params(axis="x", labelsize=8, colors=INK2)
        ax2.tick_params(axis="y", labelsize=8, colors=INK3)
        for b, v in zip(bars, vals):
            y_txt = v + (3.0 if v >= 0 else -7.5)
            ax2.text(b.get_x() + b.get_width() / 2, y_txt, f"{v:+.1f}", ha="center", fontsize=8, color=INK, family="monospace")

        frames.append(_fig_to_rgb(fig))
        plt.close(fig)

    _save_mp4_and_poster("anim_m01_ankle_jacobian", frames, fps=24, poster_idx=12)


def render_m02_can_delay_phase() -> None:
    """M02: 0 ms vs 2 ms (Hitmonlee CAN-FD) vs 12 ms delay step response + phase margin."""
    dt = 0.002  # 500 Hz loop
    T = 1.6
    n_steps = int(T / dt)
    ts = np.arange(n_steps) * dt
    I_eff = 0.055  # kg m^2
    kp, kd = 280.0, 5.2

    def sim_delay(delay_ms: float) -> np.ndarray:
        d_steps = max(0, int(round(delay_ms / 2.0)))
        q = np.zeros(n_steps)
        qd = np.zeros(n_steps)
        buf = [0.0] * d_steps
        q_ref = 1.0
        for i in range(1, n_steps):
            tau_cmd = float(np.clip(kp * (q_ref - q[i - 1]) - kd * qd[i - 1], -120.0, 120.0))
            if d_steps == 0:
                tau = tau_cmd
            else:
                buf.append(tau_cmd)
                tau = buf.pop(0)
            qdd = (tau - 0.12 * qd[i - 1]) / I_eff
            qd[i] = qd[i - 1] + qdd * dt
            q[i] = np.clip(q[i - 1] + qd[i] * dt, -0.5, 2.35)
        return q

    q0 = sim_delay(0.0)
    q2 = sim_delay(2.0)
    q12 = sim_delay(12.0)

    frames: list[np.ndarray] = []
    n_frames = 84
    for f in range(n_frames):
        idx = max(8, int((f + 1) / n_frames * n_steps))
        fig = plt.figure(figsize=(10.6, 4.5), dpi=110)
        fig.suptitle("M02 // CAN-FD BUS LATENCY & PHASE MARGIN EROSION (500 HZ LOOP)", x=0.03, y=0.96,
                     ha="left", va="top", fontsize=11, fontweight="bold", color=BRONZE_HI, family="monospace")
        fig.text(0.97, 0.96, r"$\Delta\phi = -\omega_c \Delta t_{\mathrm{bus}}$", ha="right", va="top", fontsize=10.5, color=SKY)

        ax = fig.add_axes([0.07, 0.16, 0.89, 0.68])
        ax.axhline(1.0, color=INK3, ls=":", lw=1.1, label=r"Step Target $q^* = 1.0\ \mathrm{rad}$")
        ax.plot(ts[:idx], q2[:idx], color=EMERALD, lw=2.5, label="2 ms Hitmonlee CAN-FD (Stable · Damped)")
        ax.plot(ts[:idx], q0[:idx], color=SKY, lw=1.5, ls="--", label="0 ms Ideal (Zero Delay)")
        ax.plot(ts[:idx], q12[:idx], color=CRIMSON, lw=2.2, label="12 ms Sluggish Bus (Phase Margin Collapsed!)")
        ax.scatter([ts[idx - 1]] * 3, [q0[idx - 1], q2[idx - 1], q12[idx - 1]],
                   color=[SKY, EMERALD, CRIMSON], s=34, zorder=6)

        ax.set_xlim(0, T)
        ax.set_ylim(-0.15, 2.25)
        ax.set_xlabel("Time (s) — 500 Hz Control Loop (dt = 2 ms)", fontsize=9)
        ax.set_ylabel("Joint Angle q (rad)", fontsize=9)
        ax.grid(True, color=RULE, lw=0.7, ls="--")
        ax.legend(loc="upper right", facecolor=BG, edgecolor=RULE, fontsize=8.5, labelcolor=INK)

        frames.append(_fig_to_rgb(fig))
        plt.close(fig)

    _save_mp4_and_poster("anim_m02_can_delay_phase", frames, fps=24, poster_idx=68)


def render_m03_so3_vs_euler() -> None:
    """M03: SO(3) manifold attitude convergence + 8x FSR contact-switched velocity gate."""
    frames: list[np.ndarray] = []
    n_frames = 84
    ts = np.linspace(0, 4.0, n_frames)
    # Simulated pitch perturbation & Mahony recovery vs noisy raw accel
    true_pitch = 14.0 * np.sin(1.4 * ts) * np.exp(-0.22 * ts)
    rng = np.random.default_rng(7)
    raw_acc = true_pitch + rng.normal(0.0, 3.8, size=n_frames)
    so3_est = true_pitch + rng.normal(0.0, 0.35, size=n_frames)
    # Wet-tile slip window between t=1.8s and 2.5s: foot stays LOADED (~185 N) while FK-vs-IMU velocity residual spikes > 0.34 m/s!
    slip_mask = (ts >= 1.8) & (ts <= 2.5)
    vel_residual = np.where(slip_mask, 0.72 + 0.18 * np.sin(8.0 * ts), 0.05) + np.abs(rng.normal(0.0, 0.025, size=n_frames))

    for f in range(n_frames):
        idx = max(3, f + 1)
        fig = plt.figure(figsize=(10.6, 4.5), dpi=110)
        fig.suptitle("M03 // SO(3) MANIFOLD ESTIMATION & WET-TILE FSR CONTACT SWITCHING", x=0.03, y=0.955,
                     ha="left", fontsize=11, fontweight="bold", color=BRONZE_HI, family="monospace")

        # Left: Attitude fusion trace
        ax1 = fig.add_axes([0.07, 0.16, 0.44, 0.68])
        ax1.plot(ts[:idx], raw_acc[:idx], color=INK3, lw=1.1, alpha=0.8, label="Raw Accel Tilt (Noisy)")
        ax1.plot(ts[:idx], true_pitch[:idx], color=SKY, lw=1.8, ls="--", label="True Torso Pitch")
        ax1.plot(ts[:idx], so3_est[:idx], color=EMERALD, lw=2.3, label="SO(3) Mahony Fusion (Zero qpos!)")
        ax1.set_xlim(0, 4.0)
        ax1.set_ylim(-22, 22)
        ax1.set_xlabel("Time (s)", fontsize=8.5)
        ax1.set_ylabel("Torso Pitch (deg)", fontsize=8.5)
        ax1.set_title("Dual-IMU Fusion on SO(3) Manifold", fontsize=9.5, color=INK, pad=6)
        ax1.grid(True, color=RULE, lw=0.6, ls="--")
        ax1.legend(loc="upper right", facecolor=BG, edgecolor=RULE, fontsize=7.5, labelcolor=INK)

        # Right: Wet-tile slip velocity residual under loaded stance (FSR >= 120 N)
        ax2 = fig.add_axes([0.58, 0.16, 0.38, 0.68])
        ax2.axvspan(1.8, 2.5, color=CRIMSON, alpha=0.22, label="Wet Tile Slip (Loaded FSR ≥ 120 N)")
        ax2.axhline(0.34, color=BRONZE, ls=":", lw=1.3, label=r"Slip Threshold $v_{\mathrm{res}} = 0.34\ \mathrm{m/s}$")
        ax2.plot(ts[:idx], vel_residual[:idx], color=BRONZE_HI, lw=2.2, label=r"$\|\mathbf{v}_{\mathrm{FK}} - \mathbf{v}_{\mathrm{IMU}}\|$ (m/s)")
        cur_slip = bool(slip_mask[idx - 1])
        ax2.scatter([ts[idx - 1]], [vel_residual[idx - 1]], color=(CRIMSON if cur_slip else EMERALD), s=44, zorder=6)
        ax2.set_xlim(0, 4.0)
        ax2.set_ylim(-0.05, 1.15)
        ax2.set_xlabel("Time (s)", fontsize=8.5)
        ax2.set_ylabel("FK vs. IMU Slip Residual (m/s)", fontsize=8.5)
        st_txt = "WET-TILE SLIP FLAGGED → REDUCE FK TRUST" if cur_slip else "PLANTED STANCE (FSR ≥ 120 N) → FK ACTIVE"
        ax2.set_title(st_txt, fontsize=8.3, color=(CRIMSON if cur_slip else EMERALD), family="monospace", pad=6)
        ax2.grid(True, color=RULE, lw=0.6, ls="--")
        ax2.legend(loc="upper right", facecolor=BG, edgecolor=RULE, fontsize=7.3, labelcolor=INK)

        frames.append(_fig_to_rgb(fig))
        plt.close(fig)

    _save_mp4_and_poster("anim_m03_so3_vs_euler", frames, fps=24, poster_idx=46)


def render_m04_ppo_asymmetric() -> None:
    """M04: PPO clipped surrogate objective L^CLIP(r_t) animated across positive & negative Advantage."""
    frames: list[np.ndarray] = []
    n_frames = 84
    r = np.linspace(0.3, 1.8, 300)
    eps = 0.2

    for f in range(n_frames):
        # Smoothly sweep Advantage A from +1.2 down to -1.2 and back
        th = 2.0 * math.pi * f / n_frames
        adv = 1.25 * math.cos(th)
        unclipped = r * adv
        clipped = np.clip(r, 1.0 - eps, 1.0 + eps) * adv
        obj = np.minimum(unclipped, clipped)

        fig = plt.figure(figsize=(10.6, 4.5), dpi=110)
        fig.suptitle("M04 // PPO CLIPPED SURROGATE OBJECTIVE & TRUST REGION (ε = 0.20)", x=0.03, y=0.955,
                     ha="left", fontsize=11, fontweight="bold", color=BRONZE_HI, family="monospace")

        ax1 = fig.add_axes([0.07, 0.16, 0.50, 0.68])
        ax1.axvspan(1.0 - eps, 1.0 + eps, color=BRONZE, alpha=0.18, label=r"Safe Trust Band $[1-\varepsilon,\ 1+\varepsilon]$")
        ax1.axvline(1.0, color=INK3, lw=1.0, ls=":")
        ax1.plot(r, unclipped, color=INK3, lw=1.4, ls="--", label=r"Unclipped $r_t(\theta)\hat{A}_t$ (Risky Overshoot)")
        ax1.plot(r, obj, color=(EMERALD if adv >= 0 else CRIMSON), lw=2.6, label=r"$L^{\mathrm{CLIP}}(\theta) = \min(r\hat{A}, \mathrm{clip}(r)\hat{A})$")
        ax1.set_xlim(0.3, 1.8)
        ax1.set_ylim(-2.2, 2.2)
        ax1.set_xlabel(r"Policy Probability Ratio $r_t(\theta) = \pi_\theta(a|s) / \pi_{\mathrm{old}}(a|s)$", fontsize=8.5)
        ax1.set_ylabel(r"Surrogate Objective $L^{\mathrm{CLIP}}$", fontsize=8.5)
        ax1.set_title(f"Advantage Â = {adv:+.2f}   ({'Good Action: Cap Boost at 1.2' if adv >= 0 else 'Bad Action: Cap Suppression at 0.8'})",
                      fontsize=8.8, color=(EMERALD if adv >= 0 else CRIMSON), family="monospace", pad=7)
        ax1.grid(True, color=RULE, lw=0.6, ls="--")
        ax1.legend(loc="lower right" if adv >= 0 else "upper right", facecolor=BG, edgecolor=RULE, fontsize=7.5, labelcolor=INK)

        # Right: Asymmetric Actor-Critic schematic panel
        ax2 = fig.add_axes([0.63, 0.14, 0.34, 0.72])
        ax2.set_xlim(0, 10)
        ax2.set_ylim(0, 10)
        ax2.axis("off")
        ax2.set_title("Asymmetric Actor-Critic (Sim → Real)", fontsize=9.5, color=INK, pad=4)
        boxes = [
            (0.4, 6.8, 9.2, 2.4, SKY, r"PRIVILEGED CRITIC $V(s_{\mathrm{priv}})$  [SIM ONLY]", "Sees exact COM, floor μ, push forces, contacts\n→ Ultra-low-variance Advantage Â"),
            (0.4, 3.6, 9.2, 2.4, BRONZE, r"DEPLOYABLE ACTOR $\pi(a \mid o_{\mathrm{real}})$  [ONBOARD]", "Sees ONLY noisy IMU + encoders + cmd\n→ Folds into 0.050 ms ONNX graph"),
            (0.4, 0.5, 9.2, 2.2, EMERALD, "DOMAIN RANDOMIZATION + 2ms CAN", "Mass ±15%, μ ∈ [0.35, 1.1], I²t thermal\n→ Zero-shot transfer to Hitmonlee #106"),
        ]
        for bx, by, bw, bh, bc, t1, t2 in boxes:
            ax2.add_patch(FancyBboxPatch((bx, by), bw, bh, boxstyle="square,pad=0.1", facecolor=SURF, edgecolor=bc, lw=1.3))
            ax2.text(bx + 0.35, by + bh - 0.55, t1, fontsize=7.8, fontweight="bold", color=bc, family="monospace")
            ax2.text(bx + 0.35, by + 0.45, t2, fontsize=7.5, color=INK2)

        frames.append(_fig_to_rgb(fig))
        plt.close(fig)

    _save_mp4_and_poster("anim_m04_ppo_asymmetric", frames, fps=24, poster_idx=6)


def render_m06_flow_matching() -> None:
    """M06: Conditional Flow Matching ODE transporting Gaussian noise into 2 multimodal obstacle paths vs MSE crash."""
    rng = np.random.default_rng(42)
    n_pts = 110
    # Initial Gaussian cloud x0 ~ N([0, 0], 0.18 I)
    x0 = rng.normal(0.0, 0.18, size=(n_pts, 2))
    # Multimodal target distribution x1: half pass ABOVE obstacle (+1.05), half BELOW (-1.05)
    signs = np.where(np.arange(n_pts) % 2 == 0, 1.0, -1.0)
    x1 = np.column_stack([
        rng.normal(2.2, 0.14, size=n_pts),
        signs * 1.05 + rng.normal(0.0, 0.13, size=n_pts),
    ])
    # Optimal-transport straight path x_tau = (1 - tau) x0 + tau x1 + curved obstacle clearance bump
    frames: list[np.ndarray] = []
    n_frames = 84
    taus = np.concatenate([np.linspace(0.0, 1.0, 64), np.ones(20)])

    for f, tau in enumerate(taus):
        # Pure straight linear optimal-transport interpolant: x_tau = (1 - tau) x0 + tau x1
        xt = (1.0 - tau) * x0 + tau * x1
        # Naive MSE regression averages both modes -> crashes straight into obstacle!
        mse_x = tau * 2.2
        mse_y = 0.0

        fig = plt.figure(figsize=(10.6, 4.5), dpi=110)
        fig.suptitle("M06 // CONDITIONAL FLOW MATCHING ODE VS. NAIVE MSE REGRESSION", x=0.03, y=0.96,
                     ha="left", va="top", fontsize=11, fontweight="bold", color=BRONZE_HI, family="monospace")
        fig.text(0.97, 0.96, rf"FLOW TIME $\tau = {tau:.2f} / 1.00$    ($dx_\tau/d\tau = v_\theta(x_\tau, \tau \mid o_t, \mathrm{{text}})$)",
                 ha="right", va="top", fontsize=9, color=EMERALD)

        ax = fig.add_axes([0.07, 0.15, 0.89, 0.70])
        ax.set_xlim(-0.7, 2.9)
        ax.set_ylim(-1.75, 1.75)
        ax.grid(True, color=RULE, lw=0.6, ls="--")

        # Central obstacle (label shifted cleanly above MSE line)
        obs = Circle((1.1, 0.0), 0.38, facecolor="#241214", edgecolor=CRIMSON, lw=1.8, zorder=4)
        ax.add_patch(obs)
        ax.text(1.1, 0.21, "OBSTACLE", ha="center", va="center", fontsize=8, color=CRIMSON, family="monospace", fontweight="bold", zorder=5)

        # Target modes
        ax.add_patch(Circle((2.2, 1.05), 0.32, facecolor="none", edgecolor=EMERALD, ls="--", lw=1.2))
        ax.add_patch(Circle((2.2, -1.05), 0.32, facecolor="none", edgecolor=SKY, ls="--", lw=1.2))
        ax.text(2.2, 1.48, "MODE A: REACH LEFT", ha="center", fontsize=8, color=EMERALD, family="monospace")
        ax.text(2.2, -1.56, "MODE B: REACH RIGHT", ha="center", fontsize=8, color=SKY, family="monospace")
        ax.text(0.0, -0.68, r"$x_0 \sim \mathcal{N}(0,\ \mathbf{I})$ NOISE", ha="center", fontsize=8, color=INK2, family="monospace")

        # Flow particles
        upper = signs > 0
        ax.scatter(xt[upper, 0], xt[upper, 1], color=EMERALD, s=22, alpha=0.88, label="Flow Matching Chunk (Mode A: Left)", zorder=5)
        ax.scatter(xt[~upper, 0], xt[~upper, 1], color=SKY, s=22, alpha=0.88, label="Flow Matching Chunk (Mode B: Right)", zorder=5)

        # Naive MSE trajectory crashing straight into the obstacle
        ax.plot([0.0, mse_x], [0.0, mse_y], color=CRIMSON, lw=2.4, ls=":", zorder=6)
        ax.scatter([mse_x], [mse_y], color=CRIMSON, marker="X", s=95, label="Naive MSE Mean (Crashes Into Obstacle!)", zorder=7)

        ax.set_xlabel("Action Chunk Coordinate a₁ (Forward Progress)", fontsize=8.5)
        ax.set_ylabel("Action Chunk Coordinate a₂ (Lateral Offset)", fontsize=8.5)
        ax.legend(loc="upper left", facecolor=BG, edgecolor=RULE, fontsize=8, labelcolor=INK)

        frames.append(_fig_to_rgb(fig))
        plt.close(fig)

    _save_mp4_and_poster("anim_m06_flow_matching", frames, fps=24, poster_idx=38)


def main() -> int:
    render_m01_ankle_jacobian()
    render_m02_can_delay_phase()
    render_m03_so3_vs_euler()
    render_m04_ppo_asymmetric()
    render_m06_flow_matching()
    print(f"[anim] All 5 Robotics 101 Obsidian animations ready in {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
