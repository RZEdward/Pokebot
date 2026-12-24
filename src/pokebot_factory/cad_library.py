"""
Pokebot Production Factory — Track A Parametric CNC CAD Library (build123d / OpenCASCADE B-Rep)

Reusable across all 151 robot embodiments. Generates true, factory-orderable STEP (AP214/AP242)
and high-res STL meshes for:
  - RobStride RS-00 / RS-02 / RS-03 / RS-04 machined actuator drums
  - 7075-T6 CNC hollowed box spines, pelvis bridge & twin-plate clevis forks
  - Uniform SLS TPU 90A corrugated bellows sleeves
  - Closed-chain dual-pushrod ankle linkages & universal gimbals
  - Active XC330 3-finger fist-clenching mechanical hands (95+95 deg curl, 100 N extension stop)
  - Internal torso electronics/battery/OVP/cooling chassis + forged M8 gantry lifting D-ring
  - Precision curved visor bezels & backlit eye inserts (projected onto sculpted torso contour)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import build123d as bd
import numpy as np


@dataclass(frozen=True)
class ActuatorEnvelope:
    model: str
    radius_m: float
    length_m: float
    mass_kg: float
    peak_torque_nm: float
    n_bolts: int


ROBSTRIDE_CATALOG: dict[str, ActuatorEnvelope] = {
    "RS-04": ActuatorEnvelope("RS-04", 0.054, 0.060, 1.42, 120.0, 10),
    "RS-03": ActuatorEnvelope("RS-03", 0.048, 0.048, 0.88, 60.0, 8),
    "RS-02": ActuatorEnvelope("RS-02", 0.041, 0.040, 0.405, 17.0, 8),
    "RS-00": ActuatorEnvelope("RS-00", 0.033, 0.034, 0.31, 14.0, 6),
}


def export_cad_part(
    shape: bd.Part | bd.Compound,
    name: str,
    step_dir: Path,
    mesh_dir: Path,
    lin_def: float = 0.0003,
) -> tuple[Path, Path]:
    step_dir.mkdir(parents=True, exist_ok=True)
    mesh_dir.mkdir(parents=True, exist_ok=True)
    sp = step_dir / f"{name}.step"
    mp = mesh_dir / f"{name}.stl"
    bd.export_step(shape, str(sp))
    bd.export_stl(shape, str(mp), tolerance=lin_def, angular_tolerance=0.08)
    return sp, mp


def make_robstride_drum(model: str = "RS-04", axis: str = "Y") -> bd.Part:
    """Machined RobStride RS anodized dark-gunmetal actuator housing with cooling grooves & bolt ring."""
    env = ROBSTRIDE_CATALOG[model]
    r, L, n_bolts = env.radius_m, env.length_m, env.n_bolts
    with bd.BuildPart() as bp:
        bd.Cylinder(radius=r, height=L)
        bd.chamfer(bp.edges(), length=min(0.0032, L * 0.07))
        for s in (-1, 1):
            with bd.Locations((0, 0, s * (L * 0.5 + 0.0025))):
                bd.Cylinder(radius=r * 0.78, height=0.005)
            with bd.Locations((0, 0, s * (L * 0.5 + 0.004))):
                bd.Cylinder(radius=r * 0.34, height=0.004, mode=bd.Mode.SUBTRACT)
            bolt_r = r * 0.60
            pts = [
                (bolt_r * math.cos(2 * math.pi * i / n_bolts),
                 bolt_r * math.sin(2 * math.pi * i / n_bolts),
                 s * (L * 0.5 + 0.0035))
                for i in range(n_bolts)
            ]
            with bd.Locations(*pts):
                bd.Cylinder(radius=max(0.0022, r * 0.058), height=0.0045, mode=bd.Mode.SUBTRACT)
        for z_off in (-L * 0.24, 0.0, L * 0.24):
            outer = bd.Cylinder(radius=r + 0.002, height=0.0032, mode=bd.Mode.PRIVATE)
            inner = bd.Cylinder(radius=r - 0.0024, height=0.0042, mode=bd.Mode.PRIVATE)
            groove = bd.Pos(0, 0, z_off) * (outer - inner)
            bd.insert(groove, mode=bd.Mode.SUBTRACT)
    part = bp.part
    if axis == "Y":
        part = part.rotate(bd.Axis.X, 90)
    elif axis == "X":
        part = part.rotate(bd.Axis.Y, 90)
    return part


def make_bellows_sleeve(
    z_start: float,
    z_end: float,
    r_inner: float,
    r_peak_bot: float,
    r_peak_top: float,
    n_ribs: int,
    rib_depth: float = 0.010,
) -> bd.Part:
    """Crisp, uniform molded SLS TPU 90A corrugated bellows sleeve with chamfered end collars."""
    length = z_end - z_start
    collar_h = min(0.010, length * 0.08)
    rib_zone = length - 2 * collar_h
    pitch = rib_zone / n_ribs
    pts = [
        (r_inner, z_start),
        (r_peak_bot - rib_depth * 0.45, z_start),
        (r_peak_bot - rib_depth * 0.45, z_start + collar_h),
    ]
    steps_per_rib = 8
    for i in range(n_ribs):
        for s in range(steps_per_rib):
            t = (i + s / steps_per_rib) / n_ribs
            r_pk = r_peak_bot + (r_peak_top - r_peak_bot) * t
            r_val = max(r_inner + 0.0025, r_pk - rib_depth)
            phase = 2.0 * math.pi * (s / steps_per_rib)
            wave = 0.5 * (1.0 - math.cos(phase))
            r_cur = r_val + (r_pk - r_val) * (wave ** 0.56)
            z_cur = z_start + collar_h + (i + s / steps_per_rib) * pitch
            pts.append((r_cur, z_cur))
    pts.extend([
        (r_peak_top - rib_depth * 0.45, z_end - collar_h),
        (r_peak_top - rib_depth * 0.45, z_end),
        (r_inner, z_end),
    ])
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z, revolution_arc=360)
    return bp.part


def make_cnc_box_spine(
    length: float,
    width_x: float = 0.040,
    depth_y: float = 0.034,
    wall: float = 0.004,
    yoke_span: float = 0.066,
    ear_radius: float = 0.022,
    bore_radius: float = 0.0085,
) -> bd.Part:
    """7075-T6 CNC hollowed structural box-section limb spine with twin-plate clevis forks at both ends."""
    with bd.BuildPart() as bp:
        margin = min(0.034, length * 0.22)
        span = max(0.020, length - 2 * margin)
        with bd.Locations((0, 0, length * 0.5)):
            bd.Box(width_x, depth_y, span)
            bd.Box(width_x - 2 * wall, depth_y - 2 * wall, span + 0.01, mode=bd.Mode.SUBTRACT)
        if span > 0.09:
            n_win = max(2, int(span / 0.065))
            for i in range(n_win):
                zc = margin + span * (i + 0.5) / n_win
                with bd.Locations((0, 0, zc)):
                    bd.Box(width_x + 0.01, depth_y * 0.52, min(0.028, span / (n_win * 1.9)), mode=bd.Mode.SUBTRACT)
        ear_cyl = bd.Cylinder(radius=ear_radius, height=0.0085, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bore_cyl = bd.Cylinder(radius=bore_radius, height=0.015, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        for z_end, sgn in ((0.0, 1.0), (length, -1.0)):
            with bd.Locations((0, 0, z_end + sgn * margin)):
                bd.Box(width_x + 0.004, yoke_span + 0.016, 0.013)
            for sy in (-1, 1):
                yp = sy * (yoke_span * 0.5 + 0.0042)
                with bd.Locations((0, yp, z_end + sgn * (margin * 0.5))):
                    bd.Box(ear_radius * 2.0, 0.0085, margin)
                bd.insert(bd.Pos(0, yp, z_end) * ear_cyl)
                bd.insert(bd.Pos(0, yp, z_end) * bore_cyl, mode=bd.Mode.SUBTRACT)
    return bp.part


def _safe_fillet(part_builder, radius: float) -> None:
    for r in (radius, radius * 0.6, radius * 0.35):
        try:
            bd.fillet(part_builder.edges(), radius=r)
            return
        except Exception:
            continue


def _make_ellipsoid(rx: float, ry: float, rz: float, center: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bd.Part:
    """Create a true smooth NURBS ellipsoid solid with semi-axes (rx, ry, rz) centered at `center`."""
    # Revolve a smooth polyline-spline half-ellipse around Z (guaranteed B-Rep valid in OpenCASCADE STEP export!)
    n = 28
    pts = [(rx * math.cos(a), rz * math.sin(a)) for a in (math.pi * (-0.5 + i / n) for i in range(n + 1))]
    pts[0] = (0.0, -rz)
    pts[-1] = (0.0, rz)
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Spline(*pts)
                bd.Line((0.0, rz), (0.0, -rz))
            bd.make_face()
        bd.revolve(axis=bd.Axis.Z, revolution_arc=360)
    solid = bp.part
    if abs(ry - rx) > 1e-6:
        solid = bd.scale(solid, by=(1.0, ry / rx, 1.0))
    return bd.Pos(*center) * solid


def _rounded_armor_face(
    plane: bd.Plane,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    corner_ratio: float = 0.34,
) -> bd.Face:
    """Smooth automotive-industrial rounded-rectangle cross-section (crisp planar flanks + smooth G1 fillets, ZERO PS1 blockiness!)."""
    w = max(0.006, 2.0 * rx)
    h = max(0.006, 2.0 * ry)
    r = max(0.0012, min(rx, ry) * corner_ratio)
    with bd.BuildSketch(plane) as sk:
        with bd.Locations((cx, cy)):
            bd.RectangleRounded(w, h, radius=r)
    return sk.sketch.face()


def make_knee_guard(r_inner: float = 0.055, thickness: float = 0.012, half_width: float = 0.049) -> bd.Part:
    """
    Sleek automotive sculpted-chevron satin-bronze knee armor shield matching zone_knees_pushrods.png Panel 1:
      - Smooth curved front armor profile tapering cleanly to a crisp lower shield point & beveled upper brow
      - Subtle sculpted central vertical crease/ridge (NOT a round Easter-egg OR a harsh PS1 prism!)
      - Clean concentric rear framing around the circular dark-gunmetal side pivot cap (ZERO crouch clipping!)
    """
    def shield_section(z: float, x_back: float, x_crest: float, hy: float) -> bd.Face:
        # Smooth 6-point rounded kite/chevron spline-filleted cross-section (industrial automotive curvature!)
        x_cheek = x_back + 0.54 * (x_crest - x_back)
        y_cheek = hy * 0.78
        pts = [
            (x_back, -hy),
            (x_cheek, -y_cheek),
            (x_crest, 0.0),
            (x_cheek, +y_cheek),
            (x_back, +hy),
        ]
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.BuildLine():
                bd.Polyline(*pts, close=True)
            bd.make_face()
            try:
                bd.fillet(sk.vertices(), radius=min(0.009, hy * 0.36))
            except Exception:
                pass
        return sk.sketch.face()

    stations = [
        (-0.060, 0.018, 0.050, 0.017),  # tapered lower shield point
        (-0.044, 0.012, 0.067, 0.036),
        (-0.016, 0.006, 0.077, 0.048),  # sculpted automotive knee crest
        ( 0.014, 0.006, 0.077, 0.048),
        ( 0.040, 0.012, 0.066, 0.038),
        ( 0.056, 0.018, 0.048, 0.019),  # crisp beveled upper brow
    ]
    shield = bd.loft([shield_section(*st) for st in stations])

    with bd.BuildPart() as bp:
        bd.insert(shield)
        # Clean rear vertical trim strictly forward of X = +0.006 (ZERO bronze sliver on dark pivot cap during 100 deg crouch!)
        with bd.Locations((-0.056, 0.0, 0.0)):
            bd.Box(0.124, 0.16, 0.18, mode=bd.Mode.SUBTRACT)
        knee_cyl = bd.Cylinder(radius=0.0535, height=0.072, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(knee_cyl, mode=bd.Mode.SUBTRACT)
        # Crisp concentric circular cutout (R = 40.5 mm) framing the R = 37 mm dark side pivot cap cleanly!
        pivot_frame = bd.Cylinder(radius=0.0405, height=0.124, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(pivot_frame, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, -0.044)):
            bd.Cylinder(radius=0.046, height=0.064, mode=bd.Mode.SUBTRACT)
    return bp.part


def make_pelvis_armor_bronze(hip_half_y: float = 0.132) -> bd.Part:
    """
    Smooth automotive satin-bronze pelvis monocoque matching zone_waist_pelvis.png Panel 1:
      - Smooth curved front/side automotive fender curvature (ZERO low-poly octagonal stop-sign facets!)
      - Crisp machined beveled flat-topped waist rim (Z = +0.088 m) seating tightly around 5-rib dark waist bellows
      - Clean flat-bottomed athletic trapezoid saddle + smooth analytic circular hip cutouts
    """
    # Smooth automotive loft with crisp upper waist chamfer (last two stations create razor-sharp top rim bevel!)
    stations = [
        (-0.050, 0.008, 0.066, 0.044),  # crisp flat-bottomed trapezoid saddle
        (-0.042, 0.008, 0.078, 0.056),
        (-0.018, 0.008, 0.092, 0.078),
        ( 0.014, 0.008, 0.102, 0.106),
        ( 0.046, 0.007, 0.109, 0.126),
        ( 0.074, 0.006, 0.112, 0.134),  # full athletic upper hip crest
        ( 0.084, 0.005, 0.110, 0.132),  # crisp vertical upper rim shoulder
    ]
    secs = []
    for z, xc, rx, ry in stations:
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.Locations((xc, 0.0)):
                bd.Ellipse(rx, ry)
        secs.append(sk.sketch.face())
    body = bd.loft(secs)

    # Crisp machined 45-deg top collar bevel (separate ruled bevel band Z=0.084..0.089 -> razor-clean automotive rim!)
    bevel_secs = []
    for z, xc, rx, ry in ((0.0835, 0.005, 0.110, 0.132), (0.0895, 0.004, 0.104, 0.125)):
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.Locations((xc, 0.0)):
                bd.Ellipse(rx, ry)
        bevel_secs.append(sk.sketch.face())
    top_bevel = bd.loft(bevel_secs, ruled=True)

    with bd.BuildPart() as bp:
        bd.insert(body + top_bevel)
        hip_cyl = bd.Cylinder(radius=0.062, height=0.128, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        for sy in (-1, 1):
            bd.insert(bd.Pos(0.010, sy * (hip_half_y + 0.022), -0.010) * hip_cyl, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.006, 0.0, 0.020)):
            bd.Box(0.104, 0.110, 0.090, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.004, 0.0, 0.068)):
            bd.Cylinder(radius=0.086, height=0.058, mode=bd.Mode.SUBTRACT)
    return bp.part


def make_pelvis_clamshell_halves(hip_half_y: float = 0.132) -> tuple[bd.Part, bd.Part]:
    """Export real buildable 2-piece bolted Front + Rear pelvis clamshell STEP halves (split along X=0.008)."""
    full = make_pelvis_armor_bronze(hip_half_y)
    cut_rear = bd.Pos(-0.142, 0.0, 0.0) * bd.Box(0.30, 0.40, 0.30, mode=bd.Mode.PRIVATE)
    cut_front = bd.Pos(0.158, 0.0, 0.0) * bd.Box(0.30, 0.40, 0.30, mode=bd.Mode.PRIVATE)
    return full - cut_rear, full - cut_front


def make_shoulder_collar_gunmetal(side: str = "left") -> bd.Part:
    """
    Machined dark-gunmetal shoulder bridge collar & torso bulkhead mounting flange extending
    seamlessly FROM inside the torso OUT into the bronze shoulder pauldron (0.0 mm gap, hides
    any torso socket edge behind a crisp CNC anodized ring!).
    """
    sy = 1.0 if side == "left" else -1.0
    cyl_main = bd.Cylinder(radius=0.043, height=0.106, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
    ring_rib = bd.Cylinder(radius=0.048, height=0.016, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
    # Crisp CNC torso-side bulkhead flange ring seating cleanly into torso shoulder counterbore!
    torso_flange = bd.Cylinder(radius=0.056, height=0.018, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
    with bd.BuildPart() as bp:
        bd.insert(bd.Pos(0.0, -sy * 0.029, 0.0) * cyl_main)
        bd.insert(bd.Pos(0.0, -sy * 0.036, 0.0) * ring_rib)
        bd.insert(bd.Pos(0.0, -sy * 0.054, 0.0) * torso_flange)
        with bd.Locations((0.0, 0.0, -0.028)):
            bd.Cylinder(radius=0.038, height=0.052)
    return bp.part


def make_hip_shroud_gunmetal() -> bd.Part:
    """
    Watertight machined dark-gunmetal inner hip joint barrel & mounting hub (zero sphere-pole
    pinholes -> 100% watertight STL!) mating flush (0.0 mm gap) into pelvis bridge & hip cap.
    """
    # Pure analytic cylindrical/chamfered hub along Y + vertical thigh bellows retention collar
    hub = bd.Cylinder(radius=0.047, height=0.080, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
    flange = bd.Cylinder(radius=0.050, height=0.044, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
    collar = bd.Pos(0.0, 0.0, -0.042) * bd.Cylinder(radius=0.048, height=0.022, mode=bd.Mode.PRIVATE)
    return hub + flange + collar


def make_hip_armor_cap_bronze(side: str = "left") -> bd.Part:
    """
    Sleek curved satin cocoa-bronze outer hip shield cap matching zone_hips_thighs.png Panel 1:
      - Taut outer armor dome with crisp beveled lower cuff lip meeting thigh bellows collar cleanly
      - Perpendicular flat-faced circular outer hip pivot bezel + recessed ring groove (ZERO grazing jagged rim!)
    """
    sy = 1.0 if side == "left" else -1.0
    stations = [
        (-0.048, sy * 0.004, 0.052, 0.049),  # crisp beveled lower lip seating cleanly over thigh bellows collar
        (-0.043, sy * 0.005, 0.056, 0.052),
        (-0.022, sy * 0.007, 0.062, 0.055),
        ( 0.010, sy * 0.007, 0.064, 0.057),
        ( 0.042, sy * 0.005, 0.059, 0.053),
        ( 0.065, sy * 0.003, 0.044, 0.041),
        ( 0.078, sy * 0.001, 0.024, 0.022),
    ]
    secs = []
    for z, yc, rx, ry in stations:
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.Locations((0.0, yc)):
                bd.Ellipse(rx, ry)
        secs.append(sk.sketch.face())
    ovoid = bd.loft(secs)

    with bd.BuildPart() as bp:
        bd.insert(ovoid)
        inner_cut = bd.Box(0.16, 0.100, 0.22, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, sy * 16.0)
        bd.insert(bd.Pos(0.0, -sy * 0.058, 0.008) * inner_cut, mode=bd.Mode.SUBTRACT)
        # Perpendicular flat-faced circular outer pivot bezel pad -> ZERO grazing knife-cut jagged rim!
        bezel_pad = bd.Cylinder(radius=0.0255, height=0.018, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bezel_chamf = bd.Cone(bottom_radius=0.0255, top_radius=0.0225, height=0.0035, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        med_groove = bd.Cylinder(radius=0.0205, height=0.010, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        med_cap = bd.Cylinder(radius=0.0160, height=0.012, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(bd.Pos(0.0, sy * 0.056, 0.010) * bezel_pad)
        if sy > 0:
            bd.insert(bd.Pos(0.0, sy * 0.065, 0.010) * bezel_chamf.rotate(bd.Axis.Z, 180))
        else:
            bd.insert(bd.Pos(0.0, sy * 0.065, 0.010) * bezel_chamf)
        bd.insert(bd.Pos(0.0, sy * 0.064, 0.010) * med_groove, mode=bd.Mode.SUBTRACT)
        bd.insert(bd.Pos(0.0, sy * 0.060, 0.010) * med_cap)
        inner_cyl = bd.Cylinder(radius=0.053, height=0.060, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(inner_cyl, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, -0.022)):
            bd.Cylinder(radius=0.045, height=0.064, mode=bd.Mode.SUBTRACT)
    return bp.part


def make_curved_elbow_cuff_bronze() -> bd.Part:
    """
    Sleek tapered precision B-Rep satin-bronze forearm/elbow cuff matching zone_elbows_forearms.png Panel 1:
      - Crisp beveled lower cuff collar lip transitioning cleanly into brushed pewter forearm bellows
      - Clean symmetrical rounded anterior flexion arch (ZERO jagged corner step!)
    """
    stations = [
        (-0.074, 0.000, 0.0365, 0.0365),  # crisp 2.5 mm beveled lower collar lip!
        (-0.070, 0.000, 0.0390, 0.0390),
        (-0.052, 0.000, 0.0405, 0.0405),
        (-0.028, -0.001, 0.0430, 0.0430),
        (-0.004, -0.002, 0.0448, 0.0442),
        ( 0.015, -0.004, 0.0420, 0.0412),
        ( 0.026, -0.006, 0.0310, 0.0315),
    ]
    secs = []
    for z, xc, rx, ry in stations:
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.Locations((xc, 0.0)):
                bd.Ellipse(rx, ry)
        secs.append(sk.sketch.face())
    outer = bd.loft(secs)

    with bd.BuildPart() as bp:
        bd.insert(outer)
        # Smooth continuous anterior U-arch cut (cylinder cleanly merged with upper vertical tangent -> ZERO corner step!)
        flex_arch = bd.Cylinder(radius=0.028, height=0.110, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(bd.Pos(0.036, 0.0, 0.016) * flex_arch, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.036, 0.0, 0.038)):
            bd.Box(0.056, 0.110, 0.044, mode=bd.Mode.SUBTRACT)
        drum_cut = bd.Cylinder(radius=0.0345, height=0.042, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(drum_cut, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, -0.038)):
            bd.Cylinder(radius=0.0335, height=0.076, mode=bd.Mode.SUBTRACT)
    return bp.part


def make_u_notch_glowing_eyes(
    eye_center_local: tuple[float, float, float] = (0.205, 0.088, 0.382),
) -> bd.Part:
    """
    Exact bright glowing white U-shaped pupil-notch Hitmonlee eyes from front_apose_locked.png!
    Curved gently to follow the recessed gloss-black visor floor inside the sculpted brow sockets.
    """
    ex, ey, ez = eye_center_local

    def one_eye(side: int) -> bd.Part:
        # U-shaped glowing white eye with crisp top-center pupil notch (matching front_apose_locked.png!)
        # Outer white oval: width 26 mm, height 34 mm; top-center notch cut cleanly down 16 mm!
        yc = side * (ey - 0.010)  # positioned slightly medially inside each fierce visor socket
        zc = ez - 0.002
        with bd.BuildPart() as bp:
            with bd.BuildSketch(bd.Plane.YZ):
                # Outer oval ellipse
                with bd.Locations((yc, zc)):
                    bd.Ellipse(0.0135, 0.0185)
                # Top-center dark pupil notch (creates iconic bright glowing white U-shape!)
                with bd.Locations((yc, zc + 0.0085)):
                    bd.Ellipse(0.0052, 0.0110, mode=bd.Mode.SUBTRACT)
                # Slight top diagonal brow clip matching fierce inward slant
                poly_clip = [
                    (side * (ey - 0.035), zc + 0.006),
                    (side * (ey + 0.030), zc + 0.026),
                    (side * (ey + 0.030), zc + 0.050),
                    (side * (ey - 0.035), zc + 0.050),
                ]
                with bd.BuildLine():
                    bd.Polyline(*poly_clip, close=True)
                bd.make_face(mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=0.008)
        # Position cleanly 2.5 mm proud of the recessed gloss-black visor floor (still deep inside bronze brow!)
        part = bp.part.rotate(bd.Axis.Z, side * 14.0)
        return bd.Pos(ex + 0.003, 0.0, 0.0) * part

    return bd.Compound(children=[one_eye(+1), one_eye(-1)])


def make_ankle_components(shank_len: float = 0.280) -> dict[str, bd.Part]:
    """
    Heavy-duty rear dual-pushrod ankle hardware + stepped concentric dark-gunmetal knee pivot caps
    matching zone_knees_pushrods.png Panel 1:
      - Clean stepped concentric circular dark-gunmetal side pivot cap (R=37 mm with recessed ring groove)
        covering the RS-04 knee drum bolt-hole pit completely!
      - Sleek compact ankle_clevis sole core (76 mm wide) seating inside the 124 mm faceted bronze boot!
    """
    boss_y = bd.Cylinder(radius=0.011, height=0.016, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
    with bd.BuildPart() as bp_collar_cranks:
        # Machined dark-gunmetal stepped ankle collar sealing bottom of shin bellows into flat boot deck
        with bd.Locations((0, 0, 0.018)):
            bd.Cylinder(radius=0.046, height=0.034)
            bd.Cylinder(radius=0.035, height=0.042, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0, 0, 0.005)):
            bd.Cylinder(radius=0.048, height=0.010)
            bd.Cylinder(radius=0.035, height=0.014, mode=bd.Mode.SUBTRACT)

        # Clean dark knee yoke barrel + stepped concentric side pivot caps (R=37 mm, Y=±0.036..±0.0415)
        # Completely covers the RS-04 bolt-hole pit (which ends at Y=±0.035) with crisp concentric mechanical detail!
        yoke_ring = bd.Cylinder(radius=0.047, height=0.073, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(bd.Pos(0.0, 0.0, shank_len - 0.002) * yoke_ring)
        cap_outer = bd.Cylinder(radius=0.037, height=0.083, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        cap_groove_out = bd.Cylinder(radius=0.031, height=0.0045, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        cap_groove_in = bd.Cylinder(radius=0.0255, height=0.006, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        cap_ring_cut = cap_groove_out - cap_groove_in
        bd.insert(bd.Pos(0.0, 0.0, shank_len - 0.002) * cap_outer)
        for sy in (-1, 1):
            bd.insert(bd.Pos(0.0, sy * 0.0405, shank_len - 0.002) * cap_ring_cut, mode=bd.Mode.SUBTRACT)

        with bd.Locations((-0.038, 0.0, shank_len - 0.020)):
            bd.Box(0.044, 0.068, 0.022)
        for sy in (-1, 1):
            yp = sy * 0.030
            with bd.Locations((-0.052, yp, shank_len - 0.022)):
                bd.Box(0.028, 0.012, 0.018)
            bd.insert(bd.Pos(-0.066, yp, shank_len - 0.022) * boss_y)

    # Heavy-duty two-stage telescoping rear pushrod (origin at bottom heel ball eye, extending along +Z)
    def make_single_rod(length: float) -> bd.Part:
        eye = bd.Cylinder(radius=0.010, height=0.013, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        hole = bd.Cylinder(radius=0.0045, height=0.018, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        with bd.BuildPart() as bp:
            with bd.Locations((0, 0, length * 0.30)):
                bd.Cylinder(radius=0.0052, height=length * 0.58)
            with bd.Locations((0, 0, length * 0.72)):
                bd.Cylinder(radius=0.0080, height=length * 0.50)
            with bd.Locations((0, 0, length * 0.47)):
                bd.Cylinder(radius=0.0092, height=0.008)
            bd.insert(bd.Pos(0, 0, 0) * eye)
            bd.insert(bd.Pos(0, 0, length) * eye)
            bd.insert(bd.Pos(0, 0, 0) * hole, mode=bd.Mode.SUBTRACT)
            bd.insert(bd.Pos(0, 0, length) * hole, mode=bd.Mode.SUBTRACT)
        return bp.part

    # Universal 2-axis ankle clevis + sleek 76 mm 7075-T6 foot sole core + tucked rear heel clevis ears
    with bd.BuildPart() as bp_clevis:
        p_pin = bd.Cylinder(radius=0.009, height=0.064, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(p_pin)
        bd.Box(0.038, 0.040, 0.036)
        with bd.Locations((0.018, 0.0, -0.072)):
            bd.Box(0.148, 0.076, 0.014)
        with bd.Locations((-0.008, 0.0, -0.038)):
            bd.Box(0.042, 0.044, 0.056)
        for sy in (-1, 1):
            with bd.Locations((-0.046, sy * 0.030, -0.028)):
                bd.Box(0.038, 0.012, 0.028)
            bd.insert(bd.Pos(-0.064, sy * 0.030, -0.014) * boss_y)

    rod_len = shank_len - 0.010
    return {
        "ankle_collar_cranks": bp_collar_cranks.part,
        "ankle_rod_short": make_single_rod(rod_len),
        "ankle_rod_long": make_single_rod(rod_len),
        "ankle_clevis": bp_clevis.part,
    }


def make_sculpted_foot_boot_bronze() -> bd.Part:
    """
    Sleek automotive-sculpted satin-bronze Hitmonlee V2 foot boot matching zone_feet_claws.png Panel 1:
      - Sleek compact 138-140 mm width (half_y <= 0.069 m — matches front_apose_locked.png 1:1 while 42 mm sleeker than old 180 mm duck paddle!)
      - Smooth G2 automotive lofted cross-sections (RectangleRounded with crisp industrial 14 mm corner radii -> flat angled instep deck,
        smoothly rounded bevel chines, vertical lower skirt, flat-topped ankle deck, ZERO PS1 low-poly origami heel!)
      - Flat-faced chamfered circular ankle pivot side disks on both flanks (ZERO grazing shading bruises!)
      - 3 crisp individual arched bronze toe-socket hoods at Y = 0, ±0.041 m stopping safely 13 mm above sole
      - Bottom structural cavity seating cleanly over 76 mm 7075-T6 ankle_clevis + 4x M5 sole bolting
    Built in foot-local frame: ankle center (0, 0, 0), sole bottom Z = -0.092 m, toes along +X.
    """
    def smooth_boot_section(x: float, half_y: float, z_bot: float, z_top: float, corner_r: float = 0.015) -> bd.Face:
        h = max(0.016, z_top - z_bot)
        w = max(0.024, 2.0 * half_y)
        r = min(corner_r, w * 0.42, h * 0.44)
        with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
            with bd.Locations((0.0, 0.5 * (z_bot + z_top))):
                bd.RectangleRounded(w, h, radius=r)
        return sk.sketch.face()

    # Smooth automotive loft (flat-topped ankle deck + crisp sloped instep + sleek 138 mm forefoot width!)
    boot_stations = [
        (-0.068, 0.042, -0.090, -0.046, 0.016),  # smooth rounded muscular heel
        (-0.056, 0.056, -0.092, -0.016, 0.016),  # clean rounded heel arch
        (-0.032, 0.061, -0.092, -0.004, 0.015),  # rear flat-topped ankle deck
        ( 0.000, 0.063, -0.092, -0.002, 0.014),  # flat-topped ankle collar deck!
        ( 0.030, 0.065, -0.092, -0.006, 0.014),  # crisp transition to instep
        ( 0.064, 0.067, -0.092, -0.024, 0.014),  # smooth sloped armored instep deck
        ( 0.096, 0.069, -0.092, -0.044, 0.014),  # sleek forefoot brow (138 mm wide!)
        ( 0.116, 0.068, -0.092, -0.054, 0.012),  # crisp toe-hood brow line
        ( 0.125, 0.062, -0.092, -0.072, 0.009),  # solid 20 mm lower front toe plinth (ZERO thin floor flaps!)
    ]
    part = bd.loft([smooth_boot_section(*st) for st in boot_stations])

    # 3 crisp individual arched bronze toe-socket hoods at Y = 0, ±0.041 m stopping safely at Z = -0.079 (13 mm above sole!)
    # Use R = 0.0215 (> 0.041/2 = 0.0205) so adjacent hoods overlap cleanly by 2 mm -> ZERO tangent non-manifold edge -> 100% watertight STL!
    floor_keepout = bd.Pos(0.115, 0.0, -0.109) * bd.Box(0.120, 0.180, 0.060, mode=bd.Mode.PRIVATE)  # Z <= -0.079
    hood_outer_cyl = bd.Cylinder(radius=0.0215, height=0.036, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 90)
    hood_front_chamf = bd.Cone(bottom_radius=0.0215, top_radius=0.0190, height=0.004, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 90)
    hood_inner_bore = bd.Cylinder(radius=0.0168, height=0.044, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 90)
    for y_hood, x_shift in ((0.0, 0.004), (0.041, 0.0), (-0.041, 0.0)):
        hood_body = (bd.Pos(0.109 + x_shift, y_hood, -0.072) * hood_outer_cyl) + (
            bd.Pos(0.129 + x_shift, y_hood, -0.072) * hood_front_chamf
        )
        part = part + (hood_body - floor_keepout)
    for y_hood, x_shift in ((0.0, 0.004), (0.041, 0.0), (-0.041, 0.0)):
        part = part - ((bd.Pos(0.117 + x_shift, y_hood, -0.072) * hood_inner_bore) - floor_keepout)

    # Flat-faced chamfered circular ankle pivot side disks on both flanks (ZERO grazing shading bruise!)
    for sy in (-1, 1):
        disk_base = bd.Cylinder(radius=0.0235, height=0.014, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        disk_chamf = bd.Cone(bottom_radius=0.0235, top_radius=0.0210, height=0.003, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        disk_groove_o = bd.Cylinder(radius=0.0190, height=0.0045, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        disk_groove_i = bd.Cylinder(radius=0.0150, height=0.006, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        ring_cut = disk_groove_o - disk_groove_i
        part = part + (bd.Pos(-0.004, sy * 0.059, -0.048) * disk_base)
        if sy > 0:
            part = part + (bd.Pos(-0.004, sy * 0.0655, -0.048) * disk_chamf.rotate(bd.Axis.Z, 180))
        else:
            part = part + (bd.Pos(-0.004, sy * 0.0655, -0.048) * disk_chamf)
        part = part - (bd.Pos(-0.004, sy * 0.0662, -0.048) * ring_cut)

    # Clean top ankle bore (R=44 mm) + tucked rear pushrod ear slots + bottom structural pocket for 76 mm clevis
    part = part - (bd.Pos(0.0, 0.0, -0.004) * bd.Cylinder(radius=0.044, height=0.056, mode=bd.Mode.PRIVATE))
    for sy in (-1, 1):
        part = part - (bd.Pos(-0.054, sy * 0.030, -0.018) * bd.Box(0.032, 0.016, 0.034, mode=bd.Mode.PRIVATE))
    part = part - (bd.Pos(0.008, 0.0, -0.080) * bd.Box(0.116, 0.078, 0.032, mode=bd.Mode.PRIVATE))
    return part


def make_discrete_foot_claws() -> bd.Part:
    """
    3 sleek, muscular, tightly-grouped CNC 6061-T6 brushed-titanium talons matching zone_feet_claws.png Panel 1:
      - Snugly seated inside the 3 individual arched bronze toe-socket hoods at Y = 0, ±0.041 m (minimal sleek splay ±6.5 deg!)
      - Smooth muscular arched-ellipse beak profile filling each toe hood cleanly (ZERO hollow gap or skinny paper-triangle look!)
      - Graceful downward parabolic taper to rounded metallic tip at Z = -0.090 m
    """
    def one_talon(y_root: float, x_root: float, tip_y_splay: float, length: float, ry_root: float = 0.0165, rz_root: float = 0.0166) -> bd.Part:
        n_sec = 12
        sections = []
        for i in range(n_sec + 1):
            t = i / n_sec
            x = t * length
            # Hold FULL coaxial snug radius (R=16.5 mm inside R=16.8 mm bronze toe hood!) all the way through
            # the hood mouth (t <= 0.32 -> ZERO dark hollow ring gap!), then smoothly curve, splay & taper!
            u = max(0.0, (t - 0.32) / 0.68)
            y_ctr = tip_y_splay * (u ** 1.35)
            z_ctr = -0.072 - 0.017 * (u ** 1.25)
            ry = max(0.0032, ry_root * (1.0 - 0.80 * (u ** 1.35)))
            rz = max(0.0032, rz_root * (1.0 - 0.82 * (u ** 1.35)))
            with bd.BuildSketch(bd.Plane.YZ.offset(x)) as sk:
                with bd.Locations((y_ctr, z_ctr)):
                    bd.Ellipse(ry, rz)
            sections.append(sk.sketch.face())
        claw = bd.loft(sections)
        return bd.Pos(x_root, y_root, 0.0) * claw

    c_mid = one_talon( 0.0,   0.106,  0.000, length=0.079, ry_root=0.0166, rz_root=0.0167)
    c_l   = one_talon( 0.041, 0.102, +0.005, length=0.074, ry_root=0.0165, rz_root=0.0166)
    c_r   = one_talon(-0.041, 0.102, -0.005, length=0.074, ry_root=0.0165, rz_root=0.0166)
    return bd.Compound(children=[c_mid, c_l, c_r])


def make_active_3finger_hand_parts() -> dict[str, bd.Part]:
    """
    Sleek automotive multi-plate industrial-design build123d active 3-finger mechanical hand
    matching zone_hands_fingers.png Panel 1 (ZERO 'bronze potato' AND ZERO blocky PS1 hex-nut!):
      - Smooth tapered circular-oval wrist gauntlet collar + crisp stepped collar groove
      - Smoothly-curved chamfered-rectangle armored dorsal palm shield + crisp diagonal thumb-saddle panel-line groove
      - hand_palm_frame strictly recessed inside Y in [-0.014, -0.001] (ZERO palmar poke-through!)
      - Sleek automotive rounded-arch armored phalanges with crisp mid-phalanx seam grooves & clean dark knuckle barrels
    """
    # 1) Smooth tapered machined wrist cuff (Z = +0.014..-0.010) + sleek rounded-bevel armored palm (Z = -0.010..-0.086)
    palm_stations = [
        ( 0.014, 0.000,  0.000, 0.0365, 0.0355, 0.88),  # smooth cylindrical-oval wrist cuff!
        (-0.006, 0.000, -0.001, 0.0385, 0.0345, 0.78),
        (-0.022, 0.001, -0.004, 0.0410, 0.0285, 0.52),  # sleek contoured multi-plate dorsal shield
        (-0.048, 0.002, -0.005, 0.0425, 0.0245, 0.44),  # crisp beveled metacarpal armor plate
        (-0.072, 0.001, -0.005, 0.0405, 0.0205, 0.42),  # sleek knuckle brow
        (-0.082, 0.000, -0.004, 0.0355, 0.0165, 0.46),
        (-0.086, 0.000, -0.003, 0.0275, 0.0125, 0.56),
    ]
    p_secs = [
        _rounded_armor_face(bd.Plane.XY.offset(z), xc, yc, rx, ry, corner_ratio=cr)
        for z, xc, yc, rx, ry, cr in palm_stations
    ]
    palm_outer = bd.loft(p_secs)

    # Crisp subtle 1.6 mm stepped wrist gauntlet collar groove (Z = -0.008..-0.0115) separating wrist ring from palm plate!
    wrist_groove_o = bd.Pos(0.0, -0.001, -0.0098) * bd.Cylinder(radius=0.052, height=0.0026, mode=bd.Mode.PRIVATE)
    wrist_groove_i = bd.Pos(0.0, -0.001, -0.0098) * bd.Cylinder(radius=0.0355, height=0.0050, mode=bd.Mode.PRIVATE)
    wrist_groove = wrist_groove_o - wrist_groove_i

    # Crisp diagonal dorsal thumb-saddle panel-line seam groove (matches Panel 1 cleanly!)
    seam_bar = bd.Box(0.048, 0.014, 0.0020, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 46.0)
    thumb_seam = bd.Pos(0.023, -0.0275, -0.042) * seam_bar

    # Smooth contoured palmar scoop + wrist bore
    palmar_scoop = bd.Pos(0.0, 0.039, -0.062) * bd.Cylinder(radius=0.033, height=0.140, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 90)
    wrist_bore = bd.Pos(0.0, 0.0, 0.010) * bd.Cylinder(radius=0.026, height=0.026, mode=bd.Mode.PRIVATE)
    palm_bronze = palm_outer - wrist_groove - thumb_seam - palmar_scoop - wrist_bore

    # 100% WATERTIGHT unified dark-gunmetal inner palm core strictly recessed inside Y in [-0.014, -0.001] (ZERO palmar poke-through!)
    palm_core = bd.Pos(0.0, -0.008, -0.048) * bd.Box(0.044, 0.011, 0.050, mode=bd.Mode.PRIVATE)
    pin_x = bd.Cylinder(radius=0.0050, height=0.017, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 90)
    palm_frame = palm_core
    for fx in (0.020, -0.020):
        palm_frame = palm_frame + (bd.Pos(fx, -0.007, -0.072) * bd.Box(0.012, 0.009, 0.018, mode=bd.Mode.PRIVATE))
        palm_frame = palm_frame + (bd.Pos(fx, -0.005, -0.084) * pin_x)
    palm_frame = palm_frame + (bd.Pos(0.024, -0.007, -0.054) * bd.Box(0.012, 0.009, 0.014, mode=bd.Mode.PRIVATE))
    palm_frame = palm_frame + (bd.Pos(0.030, -0.004, -0.056) * bd.Cylinder(radius=0.0048, height=0.014, mode=bd.Mode.PRIVATE))

    # Sleek automotive rounded-arch armored phalanges with crisp recessed mid-phalanx seam grooves & clean dark knuckle barrels!
    def make_sleek_armored_phalanx(length: float, width: float, depth: float, tapered_tip: bool = False) -> tuple[bd.Part, bd.Part]:
        knuckle = bd.Cylinder(radius=depth * 0.34, height=width * 0.78, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 90)
        if tapered_tip:
            st = [
                (-0.002, width * 0.46, depth * 0.44),
                (-length * 0.24, width * 0.50, depth * 0.47),
                (-length * 0.64, width * 0.44, depth * 0.41),
                (-length * 0.88, width * 0.34, depth * 0.31),
                (-length * 1.00, width * 0.18, depth * 0.17),
            ]
        else:
            st = [
                (-0.004, width * 0.46, depth * 0.44),
                (-length * 0.18, width * 0.51, depth * 0.48),
                (-length * 0.50, width * 0.50, depth * 0.47),
                (-length * 0.84, width * 0.48, depth * 0.45),
                (-length * 0.96, width * 0.41, depth * 0.39),
            ]
        f_secs = [
            _rounded_armor_face(bd.Plane.XY.offset(z), 0.0, -depth * 0.06, rx, ry, corner_ratio=0.52)
            for z, rx, ry in st
        ]
        seg = bd.loft(f_secs)

        # Crisp 1.4 mm recessed mid-phalanx mechanical seam groove on proximal armor plate
        if not tapered_tip:
            gr_o = bd.Pos(0.0, -depth * 0.06, -length * 0.50) * bd.Box(width * 1.3, depth * 1.3, 0.0014, mode=bd.Mode.PRIVATE)
            gr_i = bd.Pos(0.0, -depth * 0.06, -length * 0.50) * bd.Box(width * 0.84, depth * 0.82, 0.0030, mode=bd.Mode.PRIVATE)
            seg = seg - (gr_o - gr_i)

        cut_in = bd.Pos(0.0, depth * 0.30 + 0.012, -length * 0.5) * bd.Box(width * 1.6, 0.024, length * 1.3, mode=bd.Mode.PRIVATE)
        armor = seg - cut_in

        joint = knuckle + (bd.Pos(0.0, depth * 0.15, -length * 0.48) * bd.Box(width * 0.54, depth * 0.22, length * 0.66, mode=bd.Mode.PRIVATE))
        if not tapered_tip:
            joint = joint + (bd.Pos(0, 0, -length) * knuckle)
        return armor, joint

    prox_armor, prox_joint = make_sleek_armored_phalanx(0.050, 0.021, 0.019, tapered_tip=False)
    dist_armor, dist_joint = make_sleek_armored_phalanx(0.044, 0.0185, 0.017, tapered_tip=True)
    thumb_prox_a, thumb_prox_j = make_sleek_armored_phalanx(0.042, 0.021, 0.019, tapered_tip=False)
    thumb_dist_a, thumb_dist_j = make_sleek_armored_phalanx(0.036, 0.0185, 0.017, tapered_tip=True)

    return {
        "hand_palm_bronze": palm_bronze,
        "hand_palm_frame": palm_frame,
        "finger_prox_bronze": prox_armor,
        "finger_prox_joint": prox_joint,
        "finger_dist_bronze": dist_armor,
        "finger_dist_joint": dist_joint,
        "thumb_prox_bronze": thumb_prox_a,
        "thumb_prox_joint": thumb_prox_j,
        "thumb_dist_bronze": thumb_dist_a,
        "thumb_dist_joint": thumb_dist_j,
    }


def make_shoulder_pauldron_bronze(side: str = "left") -> bd.Part:
    """
    Taut architectural satin-bronze shoulder pauldron matching zone_shoulders_collars.png Panel 1:
      - Sleek taut dome (R_max = 0.053 m) with crisp 2.5 mm beveled bottom cuff lip
      - Perpendicular flat-faced stepped circular outer pivot bezel + recessed ring (ZERO knife-cut jagged rim!)
    """
    sy = 1.0 if side == "left" else -1.0
    stations = [
        (-0.047, sy * 0.005, 0.0445, 0.0445),  # crisp beveled bottom cuff lip!
        (-0.042, sy * 0.005, 0.0485, 0.0485),
        (-0.020, sy * 0.005, 0.0520, 0.0515),
        ( 0.010, sy * 0.005, 0.0530, 0.0525),  # taut architectural shoulder crest (R_max = 0.053 m)
        ( 0.040, sy * 0.004, 0.0485, 0.0480),
        ( 0.064, sy * 0.003, 0.0355, 0.0350),
        ( 0.078, sy * 0.002, 0.0170, 0.0170),
    ]
    secs = []
    for z, yc, rx, ry in stations:
        with bd.BuildSketch(bd.Plane.XY.offset(z)) as sk:
            with bd.Locations((0.0, yc)):
                bd.Ellipse(rx, ry)
        secs.append(sk.sketch.face())
    dome = bd.loft(secs)

    with bd.BuildPart() as bp:
        bd.insert(dome)
        with bd.Locations((0.0, -sy * 0.086, 0.014)):
            bd.Box(0.16, 0.100, 0.22, mode=bd.Mode.SUBTRACT)
        # Perpendicular flat-faced circular outer pivot bezel pad -> ZERO grazing knife-cut jagged rim!
        bezel_pad = bd.Cylinder(radius=0.0225, height=0.018, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bezel_chamf = bd.Cone(bottom_radius=0.0225, top_radius=0.0200, height=0.003, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        med_groove = bd.Cylinder(radius=0.0180, height=0.009, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        med_cap = bd.Cylinder(radius=0.0140, height=0.011, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(bd.Pos(0.0, sy * 0.051, 0.010) * bezel_pad)
        if sy > 0:
            bd.insert(bd.Pos(0.0, sy * 0.0595, 0.010) * bezel_chamf.rotate(bd.Axis.Z, 180))
        else:
            bd.insert(bd.Pos(0.0, sy * 0.0595, 0.010) * bezel_chamf)
        bd.insert(bd.Pos(0.0, sy * 0.0585, 0.010) * med_groove, mode=bd.Mode.SUBTRACT)
        bd.insert(bd.Pos(0.0, sy * 0.055, 0.010) * med_cap)

        drum_cut = bd.Cylinder(radius=0.0420, height=0.056, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        bd.insert(bd.Pos(0.0, 0.0, 0.004) * drum_cut, mode=bd.Mode.SUBTRACT)
        with bd.Locations((0.0, 0.0, -0.028)):
            bd.Cylinder(radius=0.0375, height=0.062, mode=bd.Mode.SUBTRACT)
    return bp.part


def make_torso_internal_chassis(
    pelvis_z: float = 0.675,
    waist_z: float = 0.770,
    shoulder_z: float = 1.070,
    torso_top_z: float = 1.350,
    hip_half_y: float = 0.115,
    shoulder_half_y: float = 0.255,
    rear_x_lift: float = -0.178,
) -> dict[str, bd.Part]:
    """
    Build real internal structural CNC skeleton & packaged subsystems (visible in X-Ray & exportable as CNC STEP):
      - 7075-T6 Pelvis structural bridge + twin hip-yaw hollow shafts
      - 7075-T6 Torso vertical twin-rail aluminum spine + shoulder crossbar
      - Rear-extractable 13S4P 842 Wh battery pack cartridge (Molicel P45B)
      - Jetson Orin NX compute module + PDB + 57 V OVP brake chopper + twin 40 mm cooling blowers
      - Forged M8 gantry lifting D-ring at top rear spine
      - Flush Intel RealSense D435i optical module below visor
    Coordinates in torso-local frame (origin at Z = waist_z = 0.770 m, except pelvis_bridge in pelvis-local Z = pelvis_z).
    """
    # 1) Pelvis 7075-T6 structural bridge (pelvis-local: hip pivots at (0, ±hip_half_y, 0))
    # Strictly enclosed inside tapered pelvis_armor_bronze clamshells (ZERO lower wall breakthrough!)
    # with coaxial CNC hip-spindle bosses mating flush (0.0 mm) into hip_shroud_gunmetal (R=47 mm).
    with bd.BuildPart() as bp_pelvis:
        with bd.Locations((0.006, 0.0, 0.028)):
            bd.Box(0.070, max(0.080, (hip_half_y - 0.044) * 2.0), 0.042)
        # Central waist adapter column rising to waist_z
        h_waist = waist_z - pelvis_z
        with bd.Locations((0.004, 0.0, h_waist * 0.5 + 0.008)):
            bd.Cylinder(radius=0.048, height=max(0.030, h_waist - 0.016))
            bd.Cylinder(radius=0.034, height=max(0.030, h_waist - 0.006), mode=bd.Mode.SUBTRACT)
        # Coaxial CNC hip-spindle mounting bosses + coplanar bearing shoulder face flush (0.00 mm) at Y = ±(hip_half_y - 0.040)
        hip_spindle = bd.Cylinder(radius=0.021, height=0.066, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        hip_shoulder = bd.Cylinder(radius=0.026, height=0.012, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        for sy in (-1, 1):
            bd.insert(bd.Pos(0.008, sy * (hip_half_y - 0.030), 0.018) * hip_spindle)
            bd.insert(bd.Pos(0.008, sy * (hip_half_y - 0.046), 0.018) * hip_shoulder)

    # 2) Torso 7075-T6 CNC spine & shoulder crossbar (torso-local: origin at Z = waist_z)
    sh_dz = shoulder_z - waist_z
    top_dz = torso_top_z - waist_z
    with bd.BuildPart() as bp_spine:
        # Waist base flange
        with bd.Locations((0, 0, 0.015)):
            bd.Cylinder(radius=0.068, height=0.026)
        # Twin vertical 7075-T6 spine rails
        for sy in (-1, 1):
            with bd.Locations((-0.025, sy * 0.058, sh_dz * 0.58)):
                bd.Box(0.036, 0.016, sh_dz * 1.15)
        # Heavy shoulder crossbar connecting both RS-02 shoulder mounts
        with bd.Locations((0.0, 0.0, sh_dz)):
            bd.Box(0.064, shoulder_half_y * 2.0 - 0.06, 0.056)
        # Upper crown arch supporting lifting eye & eye camera bracket
        with bd.Locations((0.0, 0.0, sh_dz + 0.145)):
            bd.Box(0.075, 0.145, 0.024)

    # 3) Packaged 13S4P Battery Pack (160 x 145 x 115 mm, strictly enclosed inside rear torso bay!)
    with bd.BuildPart() as bp_batt:
        with bd.Locations((-0.066, 0.0, 0.215)):
            bd.Box(0.106, 0.142, 0.160)
            bd.chamfer(bp_batt.edges(), length=0.006)

    # 4) Electronics Stack: Jetson Orin NX + PDB + 57 V OVP Brake Chopper + Twin Blowers (ZERO rear shell poke-through!)
    with bd.BuildPart() as bp_elec:
        with bd.Locations((0.048, 0.0, 0.185)):
            bd.Box(0.045, 0.115, 0.110)
        with bd.Locations((0.015, 0.0, 0.095)):
            bd.Box(0.092, 0.120, 0.048)
        # Twin 40mm blowers tucked safely inside lower-rear exhaust plenum (X = -0.088 -> >25 mm clearance from rear bronze!)
        for sy in (-1, 1):
            with bd.Locations((-0.088, sy * 0.048, 0.130)):
                bd.Box(0.026, 0.042, 0.042)

    # 5) Forged M8 Brushed-Titanium Hinged Gantry Lifting O-Ring Bail dead-centered at Z = 0.440 inside torso_brep pill pocket!
    with bd.BuildPart() as bp_lift:
        # Build local-aligned subassembly (centered at origin) then tilt +20 deg around Y to lie flush along rear dome slope!
        with bd.BuildSketch(bd.Plane.YZ) as sk_back:
            bd.SlotOverall(0.050, 0.034, rotation=90)
        back_plate = bd.extrude(sk_back.sketch.face(), amount=0.008, dir=(1, 0, 0))
        back_plate = bd.Pos(0.006, 0.0, 0.0) * back_plate
        ring = bd.Torus(major_radius=0.0145, minor_radius=0.0038, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 90.0)
        ring = bd.Pos(0.001, 0.0, -0.004) * ring
        pin = bd.Cylinder(radius=0.0044, height=0.030, mode=bd.Mode.PRIVATE).rotate(bd.Axis.X, 90)
        pin = bd.Pos(0.003, 0.0, 0.012) * pin
        sub_lift = (back_plate + ring + pin).rotate(bd.Axis.Y, 24.0)
        bd.insert(bd.Pos(rear_x_lift + 0.007, 0.0, 0.440) * sub_lift)

    # 5b) Dark-gunmetal recessed louver plenum backing centered strictly behind all 4 louvers (Z=0.169..0.217, ZERO poke-through!)
    with bd.BuildPart() as bp_vent_back:
        with bd.Locations((rear_x_lift + 0.036, 0.0, 0.193)):
            bd.Box(0.010, 0.096, 0.068)

    # 6) Flush Intel RealSense D435i downward-tilted depth camera tucked cleanly inside lower torso bay
    #    (X = 0.092 keeps corners 100% hidden behind waist bellows ribs — ZERO black corner poke-through!)
    with bd.BuildPart() as bp_cam:
        cam_body = bd.Box(0.024, 0.084, 0.022, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 28)
        bd.insert(bd.Pos(0.092, 0.0, 0.024) * cam_body)

    return {
        "pelvis_bridge_7075": bp_pelvis.part,
        "torso_spine_7075": bp_spine.part,
        "battery_pack_13s4p": bp_batt.part,
        "electronics_stack": bp_elec.part,
        "gantry_lifting_eye": bp_lift.part,
        "rear_vent_backing": bp_vent_back.part,
        "realsense_d435i": bp_cam.part,
    }


def make_official_hitmonlee_visor_parts(
    eye_center_z_local: float = 0.395,
    front_x_surface: float = 0.176,
    curve_radius: float = 0.215,
) -> dict[str, bd.Part]:
    """
    Precision Nintendo-accurate Hitmonlee eye visor, glowing white eyes, and dark stealth-camera pupils!
    Directly matches official Hitmonlee front-face reference (candidate-arms-down-face-front.png):
      - Flat horizontal lower socket border
      - Nearly vertical outer cheek edge wrapping gently around the torso curvature
      - Sharp downward-slanting fierce top brow (~24 deg) meeting at crisp pointed inner corners
      - Wide satin-bronze nose bridge (~36 mm) between the left & right sockets
      - Tall oval white sclera positioned cleanly in the center-inner socket with centered dark pupil!

    Built in torso-local frame (origin at Z = waist_z) and curved cleanly around the front torso cylinder!
    """
    # Helper: extrude a 2D (y, z) contour into a curved shell conformal to cylinder centered at (front_x - R, 0)
    xc = front_x_surface - curve_radius

    def make_curved_mask(poly_yz: list[tuple[float, float]], r_in: float, r_out: float) -> bd.Part:
        # Build flat prism along X and intersect with cylindrical shell [r_in, r_out] centered at (xc, 0)
        with bd.BuildPart() as bp_prism:
            with bd.BuildSketch(bd.Plane.YZ):
                with bd.BuildLine():
                    bd.Polyline(*poly_yz, close=True)
                bd.make_face()
            bd.extrude(amount=front_x_surface + 0.06)
        with bd.BuildPart() as bp_shell:
            with bd.Locations((xc, 0.0, eye_center_z_local - 0.05)):
                bd.Cylinder(radius=r_out, height=0.45)
                bd.Cylinder(radius=r_in, height=0.47, mode=bd.Mode.SUBTRACT)
        return bp_prism.part & bp_shell.part

    # Exact official Hitmonlee left-eye socket polygon in (Y, Z) [metres, +Y is robot left]:
    # Inner pointed corner at Y = +0.020 (36-40 mm bronze nose bridge!), flat bottom at Z = cz - 0.026,
    # nearly vertical outer edge at Y = +0.118, fierce straight diagonal brow from (0.118, cz+0.036) down to (0.020, cz-0.018)!
    cz = eye_center_z_local

    def socket_poly(side: int) -> list[tuple[float, float]]:
        pts = [
            (0.019, cz - 0.024),   # crisp inner corner (lower)
            (0.032, cz - 0.028),   # smooth lower inner curve
            (0.098, cz - 0.028),   # flat horizontal bottom edge!
            (0.114, cz - 0.022),   # subtle rounded lower-outer corner
            (0.119, cz - 0.008),   # nearly vertical outer cheek edge
            (0.118, cz + 0.033),   # sharp outer-upper brow corner!
            (0.088, cz + 0.026),   # fierce diagonal top brow slant
            (0.056, cz + 0.009),   # fierce diagonal top brow slant
            (0.025, cz - 0.013),   # inner brow meet
        ]
        return [(side * y, z) for y, z in pts]

    # Tall clean oval/almond white eye inside each black socket (slightly medial-center like official Hitmonlee!)
    def white_eye_poly(side: int) -> list[tuple[float, float]]:
        ey, ez = 0.068, cz - 0.005
        ry, rz = 0.0155, 0.0215
        pts = []
        for i in range(20):
            th = 2.0 * math.pi * i / 20
            y = ey + ry * math.cos(th)
            z = ez + rz * math.sin(th)
            # Clip top softly under the fierce diagonal brow line: z_brow(y) = (cz - 0.013) + 0.50*(y - 0.025)
            z_brow = (cz - 0.014) + 0.50 * (y - 0.025)
            z = min(z, z_brow - 0.002)
            pts.append((side * y, z))
        return pts

    # Centered dark stealth-camera pupil inside the white eye
    def pupil_poly(side: int) -> list[tuple[float, float]]:
        py, pz = 0.067, cz - 0.003
        ry, rz = 0.0055, 0.0080
        return [(side * (py + ry * math.cos(2 * math.pi * i / 16)),
                 pz + rz * math.sin(2 * math.pi * i / 16)) for i in range(16)]

    # Build both left (+1) and right (-1) curved visor sockets, glowing white eyes, and dark pupils
    visor_l = make_curved_mask(socket_poly(+1), curve_radius - 0.018, curve_radius + 0.004)
    visor_r = make_curved_mask(socket_poly(-1), curve_radius - 0.018, curve_radius + 0.004)
    visor_bezel = bd.Compound(children=[visor_l, visor_r])

    eye_l = make_curved_mask(white_eye_poly(+1), curve_radius + 0.001, curve_radius + 0.0065)
    eye_r = make_curved_mask(white_eye_poly(-1), curve_radius + 0.001, curve_radius + 0.0065)
    eye_white = bd.Compound(children=[eye_l, eye_r])

    pup_l = make_curved_mask(pupil_poly(+1), curve_radius + 0.004, curve_radius + 0.0078)
    pup_r = make_curved_mask(pupil_poly(-1), curve_radius + 0.004, curve_radius + 0.0078)
    eye_pupils = bd.Compound(children=[pup_l, pup_r])

    # Flush dark optical lens window nested seamlessly into the lower abdomen/waist collar (Z_local = 0.018)!
    # Keeps Hitmonlee's upper chest 100% iconic and uninterrupted — zero "mouth" artifact!
    with bd.BuildPart() as bp_win:
        win = bd.Box(0.012, 0.056, 0.014, mode=bd.Mode.PRIVATE).rotate(bd.Axis.Y, 24)
        bd.insert(bd.Pos(0.118, 0.0, 0.016) * win)
    cam_window = bp_win.part

    return {
        "visor_gloss_black": visor_bezel,
        "eyes_glowing_white": eye_white,
        "eyes_camera_pupils": eye_pupils,
        "d435i_optical_window": cam_window,
    }
