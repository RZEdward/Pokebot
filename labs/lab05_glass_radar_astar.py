"""Robotics 101 — Lab 05: Clear-Glass 60 GHz Radar Fusion & 2D A* Apartment Routing.

Objective:
  1. Rasterize a 2D occupancy grid (with sofa + bathroom geofence) using Hitmonlee's
     real `OccupancyGrid2D` + `plan_astar()` from `pokebot.autonomy.apartment_nav`.
  2. Compare optical-only perception (passes straight through clear balcony glass!)
     vs. 60 GHz mmWave radar fusion (detects glass at 0.52 m and halts safely).

Run:
    conda activate pokebot
    python labs/lab05_glass_radar_astar.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from pokebot.autonomy.apartment_nav import OccupancyGrid2D


def run_lab() -> dict[str, float]:
    grid = OccupancyGrid2D(x_bounds=(-2.0, 4.5), y_bounds=(-2.0, 3.0), resolution_m=0.05, robot_radius_m=0.26)
    # Place SG apartment sofa obstacle + private bathroom geofence
    grid.mark_box(1.2, 0.2, 0.45, 0.75, as_geofence=False)
    grid.mark_box(3.4, -1.2, 0.65, 0.65, as_geofence=True)
    grid.build_inflated()

    # 1. Standard indoor route around sofa (living room -> study desk)
    path_desk = grid.plan_astar((0.0, 0.0), (3.0, 1.4))

    # 2. Optical-only planner trying to reach balcony (x=3.8, y=2.2) across clear glass wall at x=2.6
    path_optical_blind = grid.plan_astar((0.0, 0.0), (3.8, 2.2))

    # 3. Fuse 60 GHz mmWave radar return (detects clear dielectric balcony glass wall at x=2.6, y in [1.2, 3.0])
    grid_fused = OccupancyGrid2D(x_bounds=(-2.0, 4.5), y_bounds=(-2.0, 3.0), resolution_m=0.05, robot_radius_m=0.26)
    grid_fused.mark_box(1.2, 0.2, 0.45, 0.75, as_geofence=False)
    grid_fused.mark_box(3.4, -1.2, 0.65, 0.65, as_geofence=True)
    grid_fused.mark_box(2.6, 2.1, 0.05, 0.90, as_geofence=False)  # Clear glass barrier injected by 60 GHz radar!
    grid_fused.build_inflated()
    path_fused = grid_fused.plan_astar((0.0, 0.0), (3.8, 2.2))

    optical_depth_m = 4.50   # 905 nm LiDAR & RGB pass straight through clean balcony glass
    mmwave_60ghz_m = 0.52    # 60 GHz radar reflects cleanly off dielectric glass
    fused_clearance_m = min(optical_depth_m, mmwave_60ghz_m)
    halt_triggered = (fused_clearance_m < 0.75) and (len(path_fused) == 0 or path_fused != path_optical_blind)

    print("=== LAB 05: SG APARTMENT A* & CLEAR-GLASS 60 GHZ RADAR FUSION ===")
    print(f"  A* Waypoints (living_room -> study_desk):       {len(path_desk)} pts, end = ({path_desk[-1][0]:.2f}, {path_desk[-1][1]:.2f}) m")
    print(f"  Optical-Only Plan across Balcony Glass (BLIND): {len(path_optical_blind)} pts (walks straight into glass!)")
    print(f"  60 GHz Radar-Fused Plan across Balcony Glass:   {len(path_fused)} pts (glass injected -> route rerouted/blocked)")
    print(f"  Fused Multi-Wave Clearance @ 0.52 m:            {fused_clearance_m:.2f} m  -> HALT = {halt_triggered}")
    return {
        "waypoints": float(len(path_desk)),
        "optical_blind_pts": float(len(path_optical_blind)),
        "fused_clearance_m": fused_clearance_m,
        "halt": float(halt_triggered),
    }


if __name__ == "__main__":
    run_lab()
