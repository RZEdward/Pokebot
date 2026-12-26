"""NVIDIA Isaac Sim / Isaac Lab OpenUSD export helper & CLI for Pokebot factory URDFs.

Because local development workstations may run Intel Arc GPUs without Omniverse RTX,
this module validates any factory URDF locally and generates a complete, self-contained
RTX Isaac Sim / Isaac Lab handoff bundle containing:
  1. ``convert_to_usd.py``: ready-to-run Omniverse / Isaac Sim headless import script
     that imports the URDF, applies ``UsdPhysics.ArticulationRootAPI`` +
     ``PhysxSchema.PhysxArticulationAPI``, configures exact ``UsdPhysics.DriveAPI``
     stiffness/damping/maxForce on every actuated joint, and verifies the resulting USD.
  2. ``isaac_lab_asset_cfg.py``: ready-to-import Isaac Lab ``ArticulationCfg`` /
     ``ImplicitActuatorCfg`` snippet with exact SI drive gains and limits.
  3. ``isaac_export_manifest.json``: SHA-256 verified URDF & mesh asset manifest,
     validation report, drive table, and fail-closed ``training_authority`` flag.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

SUPPORTED_MESH_EXTENSIONS = frozenset({".stl", ".obj", ".dae", ".ply", ".glb", ".gltf"})
MOVABLE_JOINT_TYPES = frozenset({"revolute", "continuous", "prismatic"})
DEG_TO_RAD = math.pi / 180.0


class URDFValidationError(ValueError):
    """Raised when a factory URDF fails structural, inertial, joint, or asset checks."""


@dataclass(frozen=True)
class URDFJointSpec:
    name: str
    joint_type: str
    parent: str
    child: str
    axis: tuple[float, float, float]
    lower: float | None
    upper: float | None
    effort: float | None
    velocity: float | None


@dataclass(frozen=True)
class URDFLinkSpec:
    name: str
    mass_kg: float | None
    inertia_diag: tuple[float, float, float] | None
    visual_meshes: tuple[str, ...]
    collision_meshes: tuple[str, ...]


@dataclass(frozen=True)
class JointDriveSpec:
    joint_name: str
    joint_type: str
    drive_type: str  # "angular" or "linear"
    stiffness_si: float  # N·m/rad (revolute) or N/m (prismatic)
    damping_si: float  # N·m·s/rad (revolute) or N·s/m (prismatic)
    usd_stiffness: float  # N·m/deg (angular) or N/m (linear) for UsdPhysics.DriveAPI
    usd_damping: float  # N·m·s/deg (angular) or N·s/m (linear) for UsdPhysics.DriveAPI
    max_force: float
    velocity_limit: float
    lower_limit: float | None
    upper_limit: float | None


@dataclass
class URDFValidationReport:
    robot_name: str
    urdf_path: str
    urdf_sha256: str
    root_link: str
    links: list[URDFLinkSpec]
    joints: list[URDFJointSpec]
    total_mass_kg: float
    mesh_files: dict[str, dict[str, Any]]
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_xyz(raw: str | None, default: tuple[float, float, float]) -> tuple[float, float, float]:
    if raw is None:
        return default
    parts = [float(tok) for tok in raw.split()]
    if len(parts) != 3 or not all(math.isfinite(v) for v in parts):
        raise URDFValidationError(f"Invalid 3D vector attribute: {raw!r}")
    return (parts[0], parts[1], parts[2])


def _resolve_mesh_path(filename: str, urdf_dir: Path) -> Path:
    cleaned = filename.strip()
    if cleaned.startswith("package://"):
        # Strip package://<pkg_name>/ prefix to resolve locally relative to URDF dir.
        rest = cleaned[len("package://") :]
        parts = rest.split("/", 1)
        cleaned = parts[1] if len(parts) == 2 else parts[0]
    candidate = Path(cleaned)
    return candidate.resolve() if candidate.is_absolute() else (urdf_dir / candidate).resolve()


def validate_urdf(urdf_path: str | Path, *, strict: bool = True) -> URDFValidationReport:
    """Parse and validate any Pokebot factory URDF for Isaac Sim / OpenUSD export."""
    path = Path(urdf_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"URDF file not found: {path}")

    urdf_sha256 = _sha256_file(path)
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise URDFValidationError(f"Malformed URDF XML in {path}: {exc}") from exc

    if root.tag != "robot":
        raise URDFValidationError(f"Expected root <robot> element, got <{root.tag}>")
    robot_name = (root.get("name") or "").strip()
    if not robot_name:
        raise URDFValidationError("URDF <robot> element must have a non-empty 'name' attribute")

    errors: list[str] = []
    warnings: list[str] = []
    links: list[URDFLinkSpec] = []
    link_names: set[str] = set()
    mesh_files: dict[str, dict[str, Any]] = {}
    total_mass = 0.0

    for link_el in root.findall("link"):
        lname = (link_el.get("name") or "").strip()
        if not lname:
            errors.append("Encountered <link> without a name attribute")
            continue
        if lname in link_names:
            errors.append(f"Duplicate link name: {lname!r}")
            continue
        link_names.add(lname)

        mass_kg: float | None = None
        inertia_diag: tuple[float, float, float] | None = None
        inertial_el = link_el.find("inertial")
        if inertial_el is not None:
            mass_el = inertial_el.find("mass")
            if mass_el is not None and mass_el.get("value") is not None:
                try:
                    mass_kg = float(mass_el.attrib["value"])
                except ValueError:
                    errors.append(f"Link {lname!r} has non-numeric mass")
                else:
                    if not math.isfinite(mass_kg) or mass_kg < 0.0:
                        errors.append(f"Link {lname!r} has invalid negative/non-finite mass: {mass_kg}")
                    else:
                        total_mass += mass_kg
            inertia_el = inertial_el.find("inertia")
            if inertia_el is not None:
                try:
                    ixx = float(inertia_el.get("ixx", "nan"))
                    iyy = float(inertia_el.get("iyy", "nan"))
                    izz = float(inertia_el.get("izz", "nan"))
                except ValueError:
                    errors.append(f"Link {lname!r} has non-numeric inertia tensor")
                else:
                    inertia_diag = (ixx, iyy, izz)
                    if not all(math.isfinite(v) and v >= 0.0 for v in inertia_diag):
                        errors.append(f"Link {lname!r} has invalid diagonal inertia: {inertia_diag}")
                    elif (
                        ixx + iyy + 1e-9 < izz
                        or ixx + izz + 1e-9 < iyy
                        or iyy + izz + 1e-9 < ixx
                    ):
                        warnings.append(
                            f"Link {lname!r} diagonal inertia {inertia_diag} violates triangle inequality"
                        )
        else:
            warnings.append(f"Link {lname!r} has no <inertial> block (massless/fixed frame)")

        visual_meshes: list[str] = []
        collision_meshes: list[str] = []
        for bucket_tag, bucket_list in (("visual", visual_meshes), ("collision", collision_meshes)):
            for container in link_el.findall(bucket_tag):
                mesh_el = container.find("geometry/mesh")
                if mesh_el is None:
                    continue
                fname = (mesh_el.get("filename") or "").strip()
                if not fname:
                    errors.append(f"Link {lname!r} <{bucket_tag}> mesh missing filename")
                    continue
                bucket_list.append(fname)
                resolved = _resolve_mesh_path(fname, path.parent)
                if fname not in mesh_files:
                    ext = resolved.suffix.lower()
                    if ext not in SUPPORTED_MESH_EXTENSIONS:
                        errors.append(
                            f"Unsupported mesh extension {ext!r} for {fname!r} on link {lname!r}"
                        )
                    if not resolved.is_file():
                        errors.append(f"Missing mesh asset referenced by {lname!r}: {fname} ({resolved})")
                        mesh_files[fname] = {"resolved_path": str(resolved), "exists": False}
                    else:
                        size = resolved.stat().st_size
                        if size == 0:
                            errors.append(f"Empty mesh file referenced by {lname!r}: {fname}")
                        mesh_files[fname] = {
                            "resolved_path": str(resolved),
                            "exists": True,
                            "size_bytes": size,
                            "sha256": _sha256_file(resolved),
                        }

        links.append(
            URDFLinkSpec(
                name=lname,
                mass_kg=mass_kg,
                inertia_diag=inertia_diag,
                visual_meshes=tuple(visual_meshes),
                collision_meshes=tuple(collision_meshes),
            )
        )

    if not links:
        errors.append("URDF defines zero <link> elements")

    joints: list[URDFJointSpec] = []
    joint_names: set[str] = set()
    child_links: set[str] = set()
    parent_map: dict[str, str] = {}

    for joint_el in root.findall("joint"):
        jname = (joint_el.get("name") or "").strip()
        jtype = (joint_el.get("type") or "").strip().lower()
        if not jname:
            errors.append("Encountered <joint> without a name attribute")
            continue
        if jname in joint_names:
            errors.append(f"Duplicate joint name: {jname!r}")
            continue
        joint_names.add(jname)

        parent_el = joint_el.find("parent")
        child_el = joint_el.find("child")
        parent_name = (parent_el.get("link") if parent_el is not None else "") or ""
        child_name = (child_el.get("link") if child_el is not None else "") or ""
        if parent_name not in link_names:
            errors.append(f"Joint {jname!r} references missing parent link {parent_name!r}")
        if child_name not in link_names:
            errors.append(f"Joint {jname!r} references missing child link {child_name!r}")
        if child_name in child_links:
            errors.append(f"Link {child_name!r} has multiple parent joints (cycle/non-tree)")
        child_links.add(child_name)
        parent_map[child_name] = parent_name

        axis_el = joint_el.find("axis")
        axis = _parse_xyz(axis_el.get("xyz") if axis_el is not None else None, (1.0, 0.0, 0.0))
        if jtype in MOVABLE_JOINT_TYPES and math.sqrt(sum(c * c for c in axis)) < 1e-6:
            errors.append(f"Joint {jname!r} has zero-length axis vector")

        limit_el = joint_el.find("limit")
        lower = upper = effort = velocity = None
        if limit_el is not None:
            for attr in ("lower", "upper", "effort", "velocity"):
                raw = limit_el.get(attr)
                if raw is not None:
                    val = float(raw)
                    if not math.isfinite(val):
                        errors.append(f"Joint {jname!r} limit {attr} is non-finite")
                    if attr == "lower":
                        lower = val
                    elif attr == "upper":
                        upper = val
                    elif attr == "effort":
                        effort = val
                    elif attr == "velocity":
                        velocity = val
        if jtype in ("revolute", "prismatic"):
            if limit_el is None or lower is None or upper is None:
                errors.append(f"Joint {jname!r} ({jtype}) is missing required lower/upper limits")
            elif lower > upper:
                errors.append(f"Joint {jname!r} has lower limit ({lower}) > upper ({upper})")
            if effort is None or effort <= 0.0:
                errors.append(f"Joint {jname!r} ({jtype}) must specify positive effort limit")
            if velocity is None or velocity <= 0.0:
                errors.append(f"Joint {jname!r} ({jtype}) must specify positive velocity limit")

        joints.append(
            URDFJointSpec(
                name=jname,
                joint_type=jtype,
                parent=parent_name,
                child=child_name,
                axis=axis,
                lower=lower,
                upper=upper,
                effort=effort,
                velocity=velocity,
            )
        )

    # Verify strict single-root tree with no cycles.
    roots = [link.name for link in links if link.name not in child_links]
    if len(roots) != 1:
        errors.append(f"URDF kinematic tree must have exactly 1 root link, found {len(roots)}: {roots}")
        root_link = roots[0] if roots else ""
    else:
        root_link = roots[0]

    # Cycle detection by walking parent pointers.
    for link in links:
        seen: set[str] = set()
        curr = link.name
        while curr in parent_map:
            if curr in seen:
                errors.append(f"Kinematic cycle detected involving link {curr!r}")
                break
            seen.add(curr)
            curr = parent_map[curr]

    if total_mass <= 0.0 and any(j.joint_type in MOVABLE_JOINT_TYPES for j in joints):
        errors.append("Articulated URDF must have positive total mass")

    report = URDFValidationReport(
        robot_name=robot_name,
        urdf_path=str(path),
        urdf_sha256=urdf_sha256,
        root_link=root_link,
        links=links,
        joints=joints,
        total_mass_kg=round(total_mass, 6),
        mesh_files=mesh_files,
        warnings=warnings,
        errors=errors,
    )
    if strict and not report.is_valid:
        joined = "\n  - ".join(report.errors)
        raise URDFValidationError(f"URDF validation failed for {path}:\n  - {joined}")
    return report


def compute_joint_drives(
    joints: list[URDFJointSpec],
    drive_overrides: Mapping[str, Mapping[str, float]] | None = None,
) -> list[JointDriveSpec]:
    """Compute SI and USD-native ``UsdPhysics.DriveAPI`` gains for all movable joints."""
    overrides = drive_overrides or {}
    drives: list[JointDriveSpec] = []
    for joint in joints:
        if joint.joint_type not in MOVABLE_JOINT_TYPES:
            continue
        effort = float(joint.effort if joint.effort is not None and joint.effort > 0 else 20.0)
        velocity = float(joint.velocity if joint.velocity is not None and joint.velocity > 0 else 10.0)

        custom = overrides.get(joint.name)
        if custom is not None and "stiffness" in custom and "damping" in custom:
            kp_si = float(custom["stiffness"])
            kd_si = float(custom["damping"])
        elif effort >= 80.0:
            kp_si, kd_si = 180.0, 12.0
        elif effort >= 40.0:
            kp_si, kd_si = 100.0, 8.0
        elif effort >= 10.0:
            kp_si, kd_si = 40.0, 3.5
        else:
            kp_si, kd_si = 8.0, 0.8

        if joint.joint_type == "prismatic":
            drive_type = "linear"
            usd_kp = kp_si
            usd_kd = kd_si
        else:
            drive_type = "angular"
            # UsdPhysics.DriveAPI angular stiffness/damping are per-degree, whereas
            # Isaac Lab ImplicitActuatorCfg uses SI per-radian.
            usd_kp = round(kp_si * DEG_TO_RAD, 6)
            usd_kd = round(kd_si * DEG_TO_RAD, 6)

        drives.append(
            JointDriveSpec(
                joint_name=joint.name,
                joint_type=joint.joint_type,
                drive_type=drive_type,
                stiffness_si=kp_si,
                damping_si=kd_si,
                usd_stiffness=usd_kp,
                usd_damping=usd_kd,
                max_force=effort,
                velocity_limit=velocity,
                lower_limit=joint.lower,
                upper_limit=joint.upper,
            )
        )
    return drives


def render_convert_to_usd_script(
    report: URDFValidationReport,
    drives: list[JointDriveSpec],
    *,
    usd_filename: str | None = None,
    fix_base: bool = False,
    merge_fixed_joints: bool = False,
    self_collision: bool = True,
) -> str:
    """Render a standalone Omniverse / Isaac Sim Python script to convert the URDF to OpenUSD."""
    usd_name = usd_filename or f"{report.robot_name}.usd"
    drive_table_json = json.dumps(
        {
            d.joint_name: {
                "drive_type": d.drive_type,
                "usd_stiffness": d.usd_stiffness,
                "usd_damping": d.usd_damping,
                "max_force": d.max_force,
                "stiffness_si": d.stiffness_si,
                "damping_si": d.damping_si,
            }
            for d in drives
        },
        indent=2,
        sort_keys=True,
    )
    urdf_posix = Path(report.urdf_path).as_posix()
    return f'''#!/usr/bin/env python3
r"""Auto-generated NVIDIA Isaac Sim / OpenUSD URDF import & UsdPhysics setup script.

Robot: {report.robot_name}
Root link: {report.root_link}
URDF SHA-256: {report.urdf_sha256}
Movable joints: {len(drives)}

Run on an RTX Isaac Sim / Isaac Lab workstation:
    ./python.sh convert_to_usd.py --urdf "{urdf_posix}" --output "{usd_name}"
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

EXPECTED_ROBOT_NAME = {report.robot_name!r}
EXPECTED_ROOT_LINK = {report.root_link!r}
EXPECTED_URDF_SHA256 = {report.urdf_sha256!r}
EXPECTED_TOTAL_MASS_KG = {report.total_mass_kg!r}
FIX_BASE = {fix_base!r}
MERGE_FIXED_JOINTS = {merge_fixed_joints!r}
SELF_COLLISION = {self_collision!r}

JOINT_DRIVE_CONFIG = json.loads(r"""{drive_table_json}""")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _launch_simulation_app(headless: bool = True):
    try:
        from isaacsim.simulation_app import SimulationApp
    except ImportError:
        from omni.isaac.kit import SimulationApp
    return SimulationApp({{"headless": headless}})


def _import_urdf(urdf_path: Path, usd_path: Path) -> str:
    import omni.kit.commands

    try:
        from isaacsim.asset.importer.urdf import _urdf
    except ImportError:
        from omni.importer.urdf import _urdf

    cfg = _urdf.ImportConfig()
    cfg.fix_base = FIX_BASE
    cfg.merge_fixed_joints = MERGE_FIXED_JOINTS
    cfg.self_collision = SELF_COLLISION
    cfg.make_default_prim = True
    cfg.create_physics_scene = False
    cfg.import_inertia_tensor = True
    cfg.convex_decomp = False
    cfg.default_drive_type = _urdf.UrdfJointTargetType.JOINT_DRIVE_POSITION

    ok, prim_path = omni.kit.commands.execute(
        "URDFParseAndImportFile",
        urdf_path=str(urdf_path),
        import_config=cfg,
        dest_path=str(usd_path),
    )
    if not ok:
        raise RuntimeError(f"URDFParseAndImportFile failed for {{urdf_path}}")
    return str(prim_path)


def _configure_usd_physics(usd_path: Path) -> dict[str, object]:
    from pxr import PhysxSchema, Usd, UsdPhysics

    stage = Usd.Stage.Open(str(usd_path))
    if stage is None:
        raise RuntimeError(f"Failed to open generated USD stage: {{usd_path}}")

    default_prim = stage.GetDefaultPrim()
    if not default_prim or not default_prim.IsValid():
        raise RuntimeError("Generated USD stage is missing a valid defaultPrim")

    # Apply UsdPhysics.ArticulationRootAPI on the root articulation prim (or root link).
    root_prim = default_prim
    for prim in stage.Traverse():
        if prim.GetName() == EXPECTED_ROOT_LINK:
            root_prim = prim
            break

    UsdPhysics.ArticulationRootAPI.Apply(root_prim)
    physx_art = PhysxSchema.PhysxArticulationAPI.Apply(root_prim)
    physx_art.CreateEnabledSelfCollisionsAttr().Set(SELF_COLLISION)
    physx_art.CreateSolverPositionIterationCountAttr().Set(8)
    physx_art.CreateSolverVelocityIterationCountAttr().Set(4)

    configured_joints: list[str] = []
    for prim in stage.Traverse():
        if not prim.IsA(UsdPhysics.Joint):
            continue
        jname = prim.GetName()
        spec = JOINT_DRIVE_CONFIG.get(jname)
        if spec is None:
            continue
        drive = UsdPhysics.DriveAPI.Apply(prim, spec["drive_type"])
        drive.CreateTypeAttr().Set("force")
        drive.CreateStiffnessAttr().Set(float(spec["usd_stiffness"]))
        drive.CreateDampingAttr().Set(float(spec["usd_damping"]))
        drive.CreateMaxForceAttr().Set(float(spec["max_force"]))
        configured_joints.append(jname)

    missing_joints = sorted(set(JOINT_DRIVE_CONFIG) - set(configured_joints))
    if missing_joints:
        raise RuntimeError(
            f"USD post-export sanity check failed; missing joint drives: {{missing_joints}}"
        )

    stage.GetRootLayer().Save()
    return {{
        "usd_path": str(usd_path),
        "articulation_root_prim": str(root_prim.GetPath()),
        "configured_joint_count": len(configured_joints),
        "configured_joints": sorted(configured_joints),
    }}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--urdf", type=Path, default=Path({report.urdf_path!r}))
    parser.add_argument("--output", type=Path, default=Path({usd_name!r}))
    parser.add_argument("--skip-hash-check", action="store_true")
    args = parser.parse_args()

    urdf_path = args.urdf.resolve()
    if not urdf_path.is_file():
        raise FileNotFoundError(f"URDF not found: {{urdf_path}}")
    if not args.skip_hash_check:
        actual_hash = _sha256_file(urdf_path)
        if actual_hash != EXPECTED_URDF_SHA256:
            raise ValueError(
                f"URDF SHA-256 mismatch: expected {{EXPECTED_URDF_SHA256}}, got {{actual_hash}}"
            )

    usd_path = args.output.resolve()
    usd_path.parent.mkdir(parents=True, exist_ok=True)
    sim_app = _launch_simulation_app(headless=True)
    try:
        _import_urdf(urdf_path, usd_path)
        summary = _configure_usd_physics(usd_path)
        print(json.dumps(summary, indent=2))
    finally:
        sim_app.close()


if __name__ == "__main__":
    main()
'''


def render_isaac_lab_asset_cfg(
    report: URDFValidationReport,
    drives: list[JointDriveSpec],
    *,
    usd_filename: str | None = None,
    self_collision: bool = True,
) -> str:
    """Render an Isaac Lab ``ArticulationCfg`` + ``ImplicitActuatorCfg`` configuration module."""
    usd_name = usd_filename or f"{report.robot_name}.usd"
    stiffness_map = {d.joint_name: d.stiffness_si for d in drives}
    damping_map = {d.joint_name: d.damping_si for d in drives}
    effort_map = {d.joint_name: d.max_force for d in drives}
    velocity_map = {d.joint_name: d.velocity_limit for d in drives}
    joint_names = [d.joint_name for d in drives]

    return f'''"""Auto-generated Isaac Lab ArticulationCfg specification for {report.robot_name}."""

from __future__ import annotations

ROBOT_NAME = {report.robot_name!r}
ROOT_LINK = {report.root_link!r}
USD_FILENAME = {usd_name!r}
SELF_COLLISION = {self_collision!r}

JOINT_NAMES = {json.dumps(joint_names, indent=2)}

# SI units for Isaac Lab ImplicitActuatorCfg (N*m/rad and N*m*s/rad).
STIFFNESS_SI = {json.dumps(stiffness_map, indent=2, sort_keys=True)}
DAMPING_SI = {json.dumps(damping_map, indent=2, sort_keys=True)}
EFFORT_LIMIT_SI = {json.dumps(effort_map, indent=2, sort_keys=True)}
VELOCITY_LIMIT_SI = {json.dumps(velocity_map, indent=2, sort_keys=True)}


def build_articulation_cfg(usd_path: str):
    """Instantiate an Isaac Lab ArticulationCfg on an RTX Isaac Lab workstation."""
    import isaaclab.sim as sim_utils
    from isaaclab.actuators import ImplicitActuatorCfg
    from isaaclab.assets.articulation import ArticulationCfg

    return ArticulationCfg(
        spawn=sim_utils.UsdFileCfg(
            usd_path=usd_path,
            activate_contact_sensors=True,
            rigid_props=sim_utils.RigidBodyPropertiesCfg(
                disable_gravity=False,
                linear_damping=0.0,
                angular_damping=0.0,
                max_linear_velocity=1000.0,
                max_angular_velocity=1000.0,
                max_depenetration_velocity=1.0,
            ),
            articulation_props=sim_utils.ArticulationRootPropertiesCfg(
                enabled_self_collisions=SELF_COLLISION,
                solver_position_iteration_count=8,
                solver_velocity_iteration_count=4,
            ),
        ),
        actuators={{
            "all_joints": ImplicitActuatorCfg(
                joint_names_expr=[".*"],
                effort_limit=EFFORT_LIMIT_SI,
                velocity_limit=VELOCITY_LIMIT_SI,
                stiffness=STIFFNESS_SI,
                damping=DAMPING_SI,
            ),
        }},
    )
'''


def _load_drive_overrides(path: Path | None) -> dict[str, dict[str, float]]:
    if path is None:
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    overrides: dict[str, dict[str, float]] = {}
    # Support explicit "joint_drives" mapping or robot_twin "torque_position_control.drives"
    if isinstance(payload.get("joint_drives"), Mapping):
        for jname, cfg in payload["joint_drives"].items():
            if isinstance(cfg, Mapping) and "stiffness" in cfg and "damping" in cfg:
                overrides[jname] = {
                    "stiffness": float(cfg["stiffness"]),
                    "damping": float(cfg["damping"]),
                }
    tpc = payload.get("torque_position_control")
    if isinstance(tpc, Mapping) and isinstance(tpc.get("drives"), Mapping):
        for jname, cfg in tpc["drives"].items():
            if isinstance(cfg, Mapping) and "kp" in cfg and "kd" in cfg:
                overrides[jname] = {"stiffness": float(cfg["kp"]), "damping": float(cfg["kd"])}
    return overrides


def prepare_isaac_export_bundle(
    urdf_path: str | Path,
    output_dir: str | Path,
    *,
    actuators_config: str | Path | None = None,
    usd_filename: str | None = None,
    fix_base: bool = False,
    merge_fixed_joints: bool = False,
    self_collision: bool = True,
    training_authority: bool = False,
) -> dict[str, Any]:
    """Validate a factory URDF and write a complete RTX Isaac Sim / Isaac Lab handoff bundle."""
    report = validate_urdf(urdf_path, strict=True)
    overrides = _load_drive_overrides(Path(actuators_config) if actuators_config else None)
    drives = compute_joint_drives(report.joints, drive_overrides=overrides)

    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    usd_name = usd_filename or f"{report.robot_name}.usd"

    convert_script = render_convert_to_usd_script(
        report,
        drives,
        usd_filename=usd_name,
        fix_base=fix_base,
        merge_fixed_joints=merge_fixed_joints,
        self_collision=self_collision,
    )
    lab_cfg_script = render_isaac_lab_asset_cfg(
        report,
        drives,
        usd_filename=usd_name,
        self_collision=self_collision,
    )

    convert_path = out_dir / "convert_to_usd.py"
    lab_cfg_path = out_dir / "isaac_lab_asset_cfg.py"
    manifest_path = out_dir / "isaac_export_manifest.json"

    convert_path.write_text(convert_script, encoding="utf-8")
    lab_cfg_path.write_text(lab_cfg_script, encoding="utf-8")

    manifest: dict[str, Any] = {
        "schema_version": 1,
        "bundle_kind": "isaac_sim_openusd_handoff",
        "robot_name": report.robot_name,
        "root_link": report.root_link,
        "urdf_path": report.urdf_path,
        "urdf_sha256": report.urdf_sha256,
        "target_usd_filename": usd_name,
        "total_mass_kg": report.total_mass_kg,
        "link_count": len(report.links),
        "joint_count": len(report.joints),
        "movable_joint_count": len(drives),
        "fix_base": bool(fix_base),
        "merge_fixed_joints": bool(merge_fixed_joints),
        "self_collision": bool(self_collision),
        "training_authority": bool(training_authority),
        "generated_files": {
            "convert_to_usd": convert_path.name,
            "isaac_lab_asset_cfg": lab_cfg_path.name,
        },
        "joint_drives": [asdict(d) for d in drives],
        "mesh_files": report.mesh_files,
        "warnings": report.warnings,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urdf", type=Path, help="Path to factory URDF (.urdf) file")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Destination directory for convert_to_usd.py, isaac_lab_asset_cfg.py, and manifest",
    )
    parser.add_argument(
        "--actuators-config",
        type=Path,
        default=None,
        help="Optional JSON with joint_drives or torque_position_control.drives overrides",
    )
    parser.add_argument("--usd-filename", type=str, default=None)
    parser.add_argument("--fix-base", action="store_true")
    parser.add_argument("--merge-fixed-joints", action="store_true")
    parser.add_argument("--no-self-collision", action="store_true")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate URDF and mesh assets without writing output files",
    )
    args = parser.parse_args(argv)

    if args.check_only:
        report = validate_urdf(args.urdf, strict=True)
        print(
            json.dumps(
                {
                    "valid": report.is_valid,
                    "robot_name": report.robot_name,
                    "root_link": report.root_link,
                    "total_mass_kg": report.total_mass_kg,
                    "links": len(report.links),
                    "joints": len(report.joints),
                    "meshes_verified": len(report.mesh_files),
                    "warnings": report.warnings,
                },
                indent=2,
            )
        )
        return 0

    output_dir = args.output_dir or (args.urdf.resolve().parent / "isaac_usd_handoff")
    manifest = prepare_isaac_export_bundle(
        args.urdf,
        output_dir,
        actuators_config=args.actuators_config,
        usd_filename=args.usd_filename,
        fix_base=args.fix_base,
        merge_fixed_joints=args.merge_fixed_joints,
        self_collision=not args.no_self_collision,
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
