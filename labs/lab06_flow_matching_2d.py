"""Robotics 101 — Lab 06: Conditional Flow Matching ODE vs. Naive MSE Regression (PyTorch).

Objective:
  Train a tiny 2-layer Conditional Flow Matching vector field v_theta(x_tau, tau) in ~1.5 s
  on CPU to transport Gaussian noise x_0 ~ N(0, I) into a multimodal 2D action distribution:
    - Mode A: reach ABOVE an obstacle (+1.0)
    - Mode B: reach BELOW an obstacle (-1.0)
  Compare directly against naive MSE regression (which outputs the average y = 0.0 and
  crashes straight into the obstacle — the exact reason frontier VLAs like pi_0 & GR00T
  use Flow Matching / Diffusion instead of MSE!).

Run:
    conda activate pokebot
    python labs/lab06_flow_matching_2d.py
"""

from __future__ import annotations

import time
import numpy as np
import torch
import torch.nn as nn


class FlowNet(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(3, 64),
            nn.SiLU(),
            nn.Linear(64, 64),
            nn.SiLU(),
            nn.Linear(64, 2),
        )

    def forward(self, x: torch.Tensor, tau: torch.Tensor) -> torch.Tensor:
        return self.net(torch.cat([x, tau], dim=-1))


def run_lab() -> dict[str, float]:
    torch.manual_seed(106)
    t0 = time.perf_counter()

    # 1. Multimodal target action distribution (half at [2.0, +1.0], half at [2.0, -1.0])
    n_data = 1024
    signs = torch.where(torch.arange(n_data) % 2 == 0, 1.0, -1.0)
    x1_data = torch.stack([
        torch.full((n_data,), 2.0) + 0.08 * torch.randn(n_data),
        signs * 1.0 + 0.08 * torch.randn(n_data),
    ], dim=-1)

    # Naive MSE regression predicts the unconditional mean -> [2.0, 0.0] (DEAD CENTER OF OBSTACLE!)
    mse_pred = x1_data.mean(dim=0)
    mse_clearance = float(abs(mse_pred[1].item()))

    # 2. Train pure Independent-Coupling Conditional Flow Matching:
    #    x_0 ~ N(0, I) independent of x_1,  L_CFM = E || v_theta(x_tau, tau) - (x_1 - x_0) ||^2
    model = FlowNet()
    opt = torch.optim.Adam(model.parameters(), lr=5e-3)
    for _ in range(450):
        idx = torch.randint(0, n_data, (256,))
        x1 = x1_data[idx]
        x0 = torch.randn_like(x1)
        tau = torch.rand(256, 1)
        x_tau = (1.0 - tau) * x0 + tau * x1
        v_target = x1 - x0
        loss = torch.mean((model(x_tau, tau) - v_target) ** 2)
        opt.zero_grad()
        loss.backward()
        opt.step()

    # 3. Sample 200 action chunks from standard isotropic Gaussian N(0, I) via 10 Euler ODE steps!
    with torch.no_grad():
        x = torch.randn(200, 2)
        n_ode = 10
        dt = 1.0 / n_ode
        for i in range(n_ode):
            tau_col = torch.full((200, 1), i * dt)
            x = x + dt * model(x, tau_col)
    ys = x[:, 1].numpy()
    clear_pct = float(np.mean(np.abs(ys) > 0.55) * 100.0)
    elapsed_s = time.perf_counter() - t0

    print("=== LAB 06: CONDITIONAL FLOW MATCHING ODE VS. NAIVE MSE ===")
    print(f"  Trained + Sampled in {elapsed_s:.2f} s on CPU (10 Euler ODE steps)")
    print(f"  Naive MSE Regression Prediction:  y = {mse_pred[1].item():+.3f}  (|y| = {mse_clearance:.3f} -> CRASHES OBSTACLE!)")
    print(f"  Flow Matching Sample Clearance:   {clear_pct:.1f}% of samples cleanly split left/right (|y| > 0.55)")
    return {"mse_clearance": mse_clearance, "flow_clear_pct": clear_pct, "elapsed_s": elapsed_s}


if __name__ == "__main__":
    run_lab()
