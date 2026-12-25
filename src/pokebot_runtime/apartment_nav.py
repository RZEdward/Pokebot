"""2D Occupancy Grid, 8-Connected A* Apartment Planner, Real MuJoCo Raycast & Camera Renderer (`apartment_nav.py`).

Zero-cheating perception & navigation for the multi-room Singapore apartment arena:
  1. `OccupancyGrid2D.from_mjcf()`: Auto-rasterizes static world `<geom>` obstacles + private room
     geofences (`bathroom`, `master_bedroom`) at `0.05 m` resolution inflated by `0.26 m` robot radius.
  2. `plan_astar()`: 8-connected A* global planner + line-of-sight shortcutting.
  3. `raycast_multiwave_clearance()`: Real MuJoCo `mj_ray` sensor simulation where 905 nm LiDAR
     passes through translucent glass (`alpha < 0.4`, e.g. `apt_balcony_glass`) while 60 GHz mmWave
     & VL53L8CX ToF detect ALL solid geoms — physically triggering `GLASS_HALT` before collision!
  4. `MuJoCoCameraRenderer`: Renders real RGB frames (`320x240`) from onboard MJCF cameras
     (`cam_wrist_inspect_right`, `cam_eye_left`, `cam_rear_wide`) with blank-frame assertions.
"""

from __future__ import annotations

import heapq
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw

from pokebot_runtime.world_io import MultiWaveClearance


@dataclass(frozen=True)
class RaycastSweepResult:
    clearance: MultiWaveClearance
    sector_ranges_16: tuple[float, ...]  # 16 polar sectors (every 22.5 deg, 0=front)


class OccupancyGrid2D:
    """0.05 m 2D occupancy grid rasterized directly from a MuJoCo arena XML + private geofences."""

    def __init__(
        self,
        *,
        x_bounds: tuple[float, float] = (-2.6, 5.2),
        y_bounds: tuple[float, float] = (-2.8, 3.4),
        resolution_m: float = 0.05,
        robot_radius_m: float = 0.26,
    ) -> None:
        self.x_min, self.x_max = x_bounds
        self.y_min, self.y_max = y_bounds
        self.res = float(resolution_m)
        self.robot_radius_m = float(robot_radius_m)
        self.nx = int(math.ceil((self.x_max - self.x_min) / self.res))
        self.ny = int(math.ceil((self.y_max - self.y_min) / self.res))
        self.occ = np.zeros((self.ny, self.nx), dtype=np.uint8)      # 1 = obstacle
        self.geofence = np.zeros((self.ny, self.nx), dtype=np.uint8) # 1 = private room geofence
        self.inflated = np.zeros((self.ny, self.nx), dtype=np.uint8) # 1 = blocked for planning

    def world_to_grid(self, x: float, y: float) -> tuple[int, int]:
        ix = max(0, min(self.nx - 1, int(round((x - self.x_min) / self.res))))
        iy = max(0, min(self.ny - 1, int(round((y - self.y_min) / self.res))))
        return ix, iy

    def grid_to_world(self, ix: int, iy: int) -> tuple[float, float]:
        return (round(self.x_min + ix * self.res, 3), round(self.y_min + iy * self.res, 3))

    def mark_box(self, cx: float, cy: float, hx: float, hy: float, *, as_geofence: bool = False) -> None:
        x0, y0 = self.world_to_grid(cx - hx, cy - hy)
        x1, y1 = self.world_to_grid(cx + hx, cy + hy)
        if as_geofence:
            self.geofence[y0 : y1 + 1, x0 : x1 + 1] = 1
        else:
            self.occ[y0 : y1 + 1, x0 : x1 + 1] = 1

    def build_inflated(self) -> None:
        r_cells = int(math.ceil(self.robot_radius_m / self.res))
        base = (self.occ | self.geofence) > 0
        inf = base.copy()
        ys, xs = np.nonzero(base)
        for dy in range(-r_cells, r_cells + 1):
            for dx in range(-r_cells, r_cells + 1):
                if dx * dx + dy * dy <= r_cells * r_cells:
                    ny = np.clip(ys + dy, 0, self.ny - 1)
                    nx = np.clip(xs + dx, 0, self.nx - 1)
                    inf[ny, nx] = True
        self.inflated = inf.astype(np.uint8)

    @classmethod
    def from_mjcf(cls, arena_xml: str | Path, *, robot_radius_m: float = 0.26) -> "OccupancyGrid2D":
        grid = cls(robot_radius_m=robot_radius_m)
        root = ET.parse(str(arena_xml)).getroot()
        wb = root.find("worldbody")
        if wb is not None:
            for g in wb.findall("geom"):
                gname = g.attrib.get("name", "")
                if gname == "floor" or g.attrib.get("contype") == "0":
                    continue
                if "wet_tile" in gname:
                    continue
                pos = [float(v) for v in g.attrib.get("pos", "0 0 0").split()]
                size = [float(v) for v in g.attrib.get("size", "0.1 0.1 0.1").split()]
                gtype = g.attrib.get("type", "box")
                # Ignore floor-flush carpets (< 4 cm high)
                if gtype == "box" and len(size) >= 3 and pos[2] + size[2] > 0.05:
                    grid.mark_box(pos[0], pos[1], size[0], size[1], as_geofence=False)
                elif gtype == "cylinder" and len(size) >= 1:
                    grid.mark_box(pos[0], pos[1], size[0], size[0], as_geofence=False)

        # Private geofence polygons matching SG_APARTMENT_ROOMS (bathroom & master_bedroom)
        grid.mark_box(-1.60, -1.80, 0.90, 0.80, as_geofence=True)  # bathroom
        grid.mark_box(0.80, 2.95, 1.15, 0.50, as_geofence=True)    # master_bedroom
        grid.build_inflated()
        return grid

    def _line_free(self, a: tuple[int, int], b: tuple[int, int]) -> bool:
        steps = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1) * 2
        for i in range(steps + 1):
            u = i / steps
            ix = int(round(a[0] + u * (b[0] - a[0])))
            iy = int(round(a[1] + u * (b[1] - a[1])))
            if self.inflated[iy, ix]:
                return False
        return True

    def plan_astar(self, start_xy: tuple[float, float], goal_xy: tuple[float, float]) -> list[tuple[float, float]]:
        """8-connected A* global path planner with line-of-sight shortcutting (returns [] if blocked/geofenced)."""
        sx, sy = self.world_to_grid(*start_xy)
        gx, gy = self.world_to_grid(*goal_xy)
        if self.inflated[gy, gx]:
            return []

        pq: list[tuple[float, int, int]] = [(0.0, sx, sy)]
        g_cost: dict[tuple[int, int], float] = {(sx, sy): 0.0}
        parent: dict[tuple[int, int], tuple[int, int]] = {}
        neighbors = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]

        found = False
        while pq:
            _, cx, cy = heapq.heappop(pq)
            if (cx, cy) == (gx, gy):
                found = True
                break
            cur_g = g_cost[(cx, cy)]
            for dx, dy, step_c in neighbors:
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < self.nx and 0 <= ny < self.ny and not self.inflated[ny, nx]:
                    ng = cur_g + step_c
                    if ng < g_cost.get((nx, ny), 1e9):
                        g_cost[(nx, ny)] = ng
                        parent[(nx, ny)] = (cx, cy)
                        h = math.hypot(gx - nx, gy - ny)
                        heapq.heappush(pq, (ng + h, nx, ny))
        if not found:
            return []

        cells = [(gx, gy)]
        while cells[-1] != (sx, sy):
            cells.append(parent[cells[-1]])
        cells.reverse()

        # Line-of-sight shortcutting for smooth humanoid waypoints
        short = [cells[0]]
        i = 0
        while i < len(cells) - 1:
            j = len(cells) - 1
            while j > i + 1 and not self._line_free(cells[i], cells[j]):
                j -= 1
            short.append(cells[j])
            i = j
        return [self.grid_to_world(ix, iy) for ix, iy in short]


def raycast_multiwave_clearance(
    model: mujoco.MjModel,
    data: mujoco.MjData,
    *,
    torso_bid: int | None = None,
    max_range_m: float = 4.5,
) -> RaycastSweepResult:
    """Real MuJoCo `mj_ray` multi-wave perception sweep.

    Crucial physical realism:
      - 905 nm LiDAR passes straight through translucent glass geoms (`rgba[3] < 0.4`, e.g. `apt_balcony_glass`).
      - 60 GHz mmWave Radar & VL53L8CX ToF reflect cleanly off ALL solid geoms including clear glass!
    """
    tbid = model.body("torso").id if torso_bid is None else torso_bid
    R9 = np.empty(9)
    mujoco.mju_quat2Mat(R9, data.qpos[3:7])
    R = R9.reshape(3, 3)
    yaw = math.atan2(float(R[1, 0]), float(R[0, 0]))
    origin = np.array([float(data.qpos[0]), float(data.qpos[1]), float(data.qpos[2]) + 0.18], dtype=np.float64)

    # Identify translucent glass geoms that LiDAR misses
    glass_gids = {
        g
        for g in range(model.ngeom)
        if int(model.geom_bodyid[g]) == 0 and float(model.geom_rgba[g, 3]) < 0.40 and int(model.geom_contype[g]) > 0
    }
    saved_groups = {g: int(model.geom_group[g]) for g in glass_gids}

    def _cast(angle_rad: float, *, include_glass: bool) -> float:
        rdir = np.array([math.cos(angle_rad), math.sin(angle_rad), 0.0], dtype=np.float64)
        gid_out = np.array([-1], dtype=np.int32)
        gmask = np.array([1, 1, 1, 1, 1, 0], dtype=np.uint8) if (not include_glass and glass_gids) else None
        if gmask is not None:
            for g in glass_gids:
                model.geom_group[g] = 5
        try:
            traveled = 0.0
            cur_orig = origin.copy()
            # Skip any self-hits on Hitmonlee's own arms/torso/pelvis (geom_bodyid > 0)
            for _ in range(6):
                d = float(mujoco.mj_ray(model, data, cur_orig, rdir, gmask, 1, tbid, gid_out))
                if d < 0.0 or (traveled + d) > max_range_m:
                    return max_range_m
                gid = int(gid_out[0])
                if gid >= 0 and int(model.geom_bodyid[gid]) == 0 and int(model.geom_contype[gid]) > 0:
                    return traveled + d
                step = max(d, 0.01) + 0.005
                traveled += step
                cur_orig = origin + traveled * rdir
            return max_range_m
        finally:
            if gmask is not None:
                for g, orig_grp in saved_groups.items():
                    model.geom_group[g] = orig_grp

    sectors: list[float] = []
    for k in range(16):
        ang = yaw + math.radians(k * 22.5)
        sectors.append(round(_cast(ang, include_glass=True), 3))

    lidar_front = min(_cast(yaw + math.radians(a), include_glass=False) for a in (-12, 0, 12))
    mmwave_front = min(_cast(yaw + math.radians(a), include_glass=True) for a in (-12, 0, 12))
    tof_front = _cast(yaw, include_glass=True)
    lidar_left = min(_cast(yaw + math.radians(a), include_glass=False) for a in (75, 90, 105))
    lidar_right = min(_cast(yaw + math.radians(a), include_glass=False) for a in (-75, -90, -105))
    lidar_rear = _cast(yaw + math.pi, include_glass=False)
    mmwave_rear = _cast(yaw + math.pi, include_glass=True)

    clr = MultiWaveClearance(
        lidar_front_m=round(lidar_front, 3),
        mmwave_front_m=round(mmwave_front, 3),
        glass_tof_front_m=round(tof_front, 3),
        depth_floor_obstacle_m=round(lidar_front, 3),
        thermal_person_dist_m=4.0,
        lidar_left_m=round(lidar_left, 3),
        lidar_right_m=round(lidar_right, 3),
        lidar_rear_m=round(lidar_rear, 3),
        mmwave_rear_m=round(mmwave_rear, 3),
        overhead_m=2.6,
    )
    return RaycastSweepResult(clearance=clr, sector_ranges_16=tuple(sectors))


class MuJoCoCameraRenderer:
    """Renders real RGB frames from onboard Hitmonlee V2 MJCF cameras with non-blank verification."""

    def __init__(self, model: mujoco.MjModel, *, width: int = 320, height: int = 240) -> None:
        self.model = model
        self.width = int(width)
        self.height = int(height)
        self._renderer = mujoco.Renderer(model, height=self.height, width=self.width)

    def render_camera(self, data: mujoco.MjData, camera_name: str) -> np.ndarray:
        self._renderer.update_scene(data, camera=camera_name)
        frame = np.asarray(self._renderer.render(), dtype=np.uint8)
        if float(np.std(frame)) < 1.0:
            raise RuntimeError(f"Camera '{camera_name}' rendered a blank/flat frame (std={float(np.std(frame)):.2f})!")
        return frame

    def close(self) -> None:
        self._renderer.close()


def render_apartment_nav_overlay(
    grid: OccupancyGrid2D,
    planned_path_xy: list[tuple[float, float]],
    actual_traj_xy: list[tuple[float, float]],
    out_png: str | Path,
    *,
    title: str = "SG Apartment 2D Occupancy Grid + A* Plan vs Physical Trajectory",
) -> Path:
    scale = 4
    w, h = grid.nx * scale, grid.ny * scale
    im = Image.new("RGB", (w, h + 44), (12, 16, 24))
    dr = ImageDraw.Draw(im)
    dr.text((12, 12), title, fill=(242, 196, 138))

    def _px(ix: int, iy: int) -> tuple[int, int]:
        return (ix * scale, 44 + (grid.ny - 1 - iy) * scale)

    for iy in range(grid.ny):
        for ix in range(grid.nx):
            if grid.geofence[iy, ix]:
                c = (150, 42, 52)
            elif grid.occ[iy, ix]:
                c = (115, 130, 155)
            elif grid.inflated[iy, ix]:
                c = (34, 42, 56)
            else:
                continue
            x0, y0 = _px(ix, iy)
            dr.rectangle([x0, y0, x0 + scale - 1, y0 + scale - 1], fill=c)

    if len(planned_path_xy) >= 2:
        pts = [_px(*grid.world_to_grid(x, y)) for x, y in planned_path_xy]
        dr.line(pts, fill=(86, 200, 245), width=3)
    if len(actual_traj_xy) >= 2:
        pts2 = [_px(*grid.world_to_grid(x, y)) for x, y in actual_traj_xy]
        dr.line(pts2, fill=(242, 186, 92), width=3)

    out_p = Path(out_png).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    im.save(str(out_p))
    return out_p
