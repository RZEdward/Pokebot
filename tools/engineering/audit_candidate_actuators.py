"""Reconcile purchased motor counts with the current CAD mass ledger."""

import json
import math
from pathlib import Path

from robot_twin.engineering.model_bundle import sha256_file

ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "design/appearance-v1"
LEDGER = DESIGN / "body-candidate-mass-ledger.json"
REPORT = DESIGN / "body-candidate-actuator-inventory.json"
MODELS = {
    "AK80-64 KV80": {
        "source": "https://www.cubemars.com/goods.php?id=1143",
        "catalog_mass_kg": 0.850,
        "listed_nominal_voltage_v": [24, 48],
        "rated_output_speed_rpm_by_voltage": {"24": 23, "48": 48},
    },
    "AK45-36 V3.0 KV80": {
        "source": "https://www.cubemars.com/product/AK45-36.html",
        "catalog_mass_kg": 0.349,
        "listed_nominal_voltage_v": [24],
    },
    "AK45-10 V3.0 KV75": {
        "source": "https://www.cubemars.com/product/ak45-10-v3-0-kv75-robotic-actuator.html",
        "catalog_mass_kg": 0.262,
        "listed_nominal_voltage_v": [24],
    },
}


def purchased_components(side):
    mirror = "" if side == "left" else "right_mirror_"
    for joint in ("yaw", "roll", "pitch"):
        yield f"hip_{joint}", "AK80-64 KV80", [f"v1_source_{side}_hip_{joint}_motor"]
    yield "knee_pitch", "AK80-64 KV80", [
        f"{mirror}left_knee_pitch_motor", f"{mirror}left_knee_pitch_motor_output_ref",
    ]
    for position in ("upper", "lower"):
        yield f"ankle_{position}", "AK80-64 KV80", [f"{mirror}ak80_{position}_case_reference"]
    for joint in ("yaw", "pitch"):
        yield f"shoulder_{joint}", "AK45-36 V3.0 KV80", [f"{side}_arm_shoulder_{joint}_motor_envelope"]
    yield "elbow", "AK45-36 V3.0 KV80", [
        f"{side}_arm_elbow_motor_case_reference", f"{side}_arm_elbow_motor_output_reference",
    ]
    yield "wrist_twist", "AK45-10 V3.0 KV75", [f"{side}_arm_wrist_ak45_motor_envelope"]


def main():
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    parts = {part["part_id"]: part for part in ledger["parts"]}
    sources = {Path(__file__), LEDGER}
    units = {}
    claimed = set()
    for side in ("left", "right"):
        for name, model, ids in purchased_components(side):
            if claimed.intersection(ids):
                raise ValueError(f"Actuator geometry counted twice: {ids}")
            claimed.update(ids)
            rows = [parts[part_id] for part_id in ids]
            mass = math.fsum(row["mass_kg"] for row in rows)
            if not math.isclose(mass, MODELS[model]["catalog_mass_kg"], abs_tol=1e-9):
                raise ValueError(f"{side} {name} mass mismatch: {mass:.6f} kg for {model}")
            sources.update(DESIGN / row["source_report"] for row in rows)
            units[f"{side}_{name}"] = {
                "model": model, "cad_parts": ids, "ledger_mass_kg": mass,
                "mass_authority": [row["mass_authority"] for row in rows],
            }
    detected = {name for name in parts if (
        ("_motor" in name and name.endswith(("_motor", "_motor_envelope", "_motor_output_ref",
                                              "_motor_case_reference", "_motor_output_reference")))
        or ("ak80_" in name and name.endswith("_case_reference"))
    )}
    if detected != claimed:
        raise ValueError(f"CAD actuator inventory changed: {sorted(detected ^ claimed)}")
    report = {
        "schema_version": 1,
        "scope": "Purchased actuator units represented by the current CAD candidate only.",
        "source_hashes": {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in sorted(sources)},
        "models": {
            name: {**spec, "quantity": sum(unit["model"] == name for unit in units.values())}
            for name, spec in MODELS.items()
        },
        "units": units,
        "motor_mass_kg": math.fsum(unit["ledger_mass_kg"] for unit in units.values()),
        "limits": [
            "Nominal listed voltages do not define allowable driver input or regenerative limits.",
            "The named actuator families do not settle controller revision, the final motion axes or bus choice.",
            "Motor center of mass and inertia remain provisional where the CAD ledger uses envelope geometry.",
        ],
    }
    REPORT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(units)} motors, {report['motor_mass_kg']:.3f} kg, reconciled to current CAD ledger")


if __name__ == "__main__":
    main()
