"""Compare the current part inventory with independently compiled MuJoCo inertials."""

import json
from collections import defaultdict
from pathlib import Path

import mujoco
import numpy as np

from robot_twin.engineering.model_bundle import sha256_file

ROOT = Path(__file__).resolve().parents[2]
DESIGN = ROOT / "design/appearance-v1"
OUTPUT = DESIGN / "body-candidate-bom-reconciliation.json"
MASS_TOLERANCE_KG = 1e-9
CENTER_TOLERANCE_M = 1e-9
INERTIA_TOLERANCE_KG_M2 = 1e-8


def read(name, sources):
    path = DESIGN / name
    sources.add(path)
    report = json.loads(path.read_text(encoding="utf-8"))
    for source, digest in report["source_hashes"].items():
        if sha256_file(ROOT / source) != digest:
            raise ValueError(f"Stale input for {name}: {source}")
    return report


def aggregate(records):
    masses = np.asarray([part["mass_kg"] for part in records])
    centers = np.asarray([part["com_robot_mm"] for part in records]) / 1000.
    inertia = np.asarray([part["inertia_at_com_robot_kg_m2"] for part in records])
    mass = float(masses.sum())
    if mass <= 0 or not all(np.isfinite(array).all() for array in (masses, centers, inertia)):
        raise ValueError("Expected finite part mass properties")
    center = (masses @ centers) / mass
    offsets = centers - center
    displacement = np.einsum("ni,ni->n", offsets, offsets)
    shift = displacement[:, None, None] * np.eye(3) - np.einsum("ni,nj->nij", offsets, offsets)
    tensor = inertia.sum(axis=0) + np.einsum("n,nij->ij", masses, shift)
    return mass, center, tensor


def base_parts(ledger, assignment):
    links = {ledger_link: body for body, ledger_link in assignment.items()}
    records = []
    for part in ledger["parts"]:
        substitute = part.get("diagnostic_envelope_properties")
        properties = substitute or part
        records.append({
            "part_id": part["part_id"], "body": links[part["link"]],
            "material_or_model": part["material_or_model"], "mass_kg": part["mass_kg"],
            "volume_mm3": part["volume_mm3"], "mass_authority": part["mass_authority"],
            "com_robot_mm": properties["com_mm"],
            "inertia_at_com_robot_kg_m2": properties["inertia_at_com_kg_m2"],
            "mass_properties_authority": (
                substitute["authority"] if substitute else "CAD_GEOMETRY_BUDGET"
            ),
            "source_report": part["source_report"],
        })
    return records


def compiled_links(model, data, groups):
    compiled = {}
    for name, records in sorted(groups.items()):
        mass, center, inertia = aggregate(records)
        pose = data.body(name)
        rotation = pose.xmat.reshape(3, 3)
        local_center = rotation.T @ (center - pose.xpos)
        local_inertia = rotation.T @ inertia @ rotation
        body = model.body(name)
        axes = np.empty(9)
        mujoco.mju_quat2Mat(axes, body.iquat)
        principal = axes.reshape(3, 3)
        compiled_inertia = principal @ np.diag(body.inertia) @ principal.T
        errors = {
            "mass_kg": abs(mass - float(body.mass[0])),
            "center_m": float(np.max(np.abs(local_center - body.ipos))),
            "inertia_kg_m2": float(np.max(np.abs(local_inertia - compiled_inertia))),
        }
        compiled[name] = {
            "part_ids": [part["part_id"] for part in records], "mass_kg": mass,
            "com_link_m": local_center.tolist(), "inertia_at_com_link_kg_m2": local_inertia.tolist(),
            "compiled_error_max": errors,
            "passed": (errors["mass_kg"] <= MASS_TOLERANCE_KG
                       and errors["center_m"] <= CENTER_TOLERANCE_M
                       and errors["inertia_kg_m2"] <= INERTIA_TOLERANCE_KG_M2),
        }
    return compiled


def main():
    sources = {Path(__file__)}
    ledger = read("body-candidate-mass-ledger.json", sources)
    static = read("body-candidate-static-mujoco-validation.json", sources)
    exterior = read("body-candidate-arm-shell-mujoco-validation.json", sources)
    mjcf = DESIGN / "body-candidate-arm-shell-mujoco.xml"
    if sha256_file(mjcf) != exterior["xml_sha256"]:
        raise ValueError("Stale candidate MJCF")
    sources.add(mjcf)
    inventory = base_parts(ledger, static["body_to_ledger_link"])
    replaced = exterior.get("replaced_ledger_mass_kg", {})
    present = {part["part_id"]: part["mass_kg"] for part in inventory if part["part_id"] in replaced}
    if present != replaced:
        raise ValueError("Replacement geometry does not match the removed ledger masses")
    inventory = [part for part in inventory if part["part_id"] not in replaced]
    inventory.extend(
        {"part_id": name, **row}
        for name, row in sorted(exterior["exterior_part_mass_records"].items())
    )
    if len({part["part_id"] for part in inventory}) != len(inventory):
        raise ValueError("Duplicate part IDs in the inventory")
    groups = defaultdict(list)
    for part in inventory:
        groups[part["body"]].append(part)
    model = mujoco.MjModel.from_xml_path(str(mjcf))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    expected = {model.body(index).name for index in range(1, model.nbody) if model.body_mass[index] > 0}
    if groups.keys() != expected:
        raise ValueError(f"Unexpected body inventory: {sorted(groups.keys() ^ expected)}")
    links = compiled_links(model, data, groups)
    total, center, inertia = aggregate(inventory)
    compiled_inventory = []
    for name in sorted(expected):
        body = model.body(name)
        pose = data.body(name)
        axes = pose.ximat.reshape(3, 3)
        compiled_inventory.append({
            "mass_kg": float(body.mass[0]), "com_robot_mm": pose.xipos * 1000.,
            "inertia_at_com_robot_kg_m2": axes @ np.diag(body.inertia) @ axes.T,
        })
    compiled_mass, compiled_center, compiled_inertia = aggregate(compiled_inventory)
    whole_body_errors = {
        "mass_kg": abs(total - compiled_mass),
        "center_m": float(np.max(np.abs(center - compiled_center))),
        "inertia_kg_m2": float(np.max(np.abs(inertia - compiled_inertia))),
    }
    passed = (
        all(row["passed"] for row in links.values())
        and whole_body_errors["mass_kg"] <= MASS_TOLERANCE_KG
        and whole_body_errors["center_m"] <= CENTER_TOLERANCE_M
        and whole_body_errors["inertia_kg_m2"] <= INERTIA_TOLERANCE_KG_M2
    )
    by_authority = defaultdict(list)
    for part in inventory:
        by_authority[part["mass_properties_authority"]].append(part["mass_kg"])
    authority_totals = {
        authority: {"part_count": len(masses), "mass_kg": sum(masses)}
        for authority, masses in sorted(by_authority.items())
    }
    if not np.allclose(
        compiled_center, data.subtree_com[model.body("pelvis").id], atol=CENTER_TOLERANCE_M, rtol=0,
    ):
        raise ValueError("Candidate contains bodies outside the pelvis subtree")
    report = {
        "schema_version": 1, "training_authority": False,
        "scope": "As-modeled candidate inventory at CAD neutral, including provisional envelopes.",
        "source_hashes": {path.relative_to(ROOT).as_posix(): sha256_file(path) for path in sorted(sources)},
        "part_count": len(inventory), "body_count": len(links),
        "mass_kg": total, "com_robot_m": center.tolist(), "inertia_at_com_robot_kg_m2": inertia.tolist(),
        "whole_body_compiled_error_max": whole_body_errors, "mass_properties_authority_totals": authority_totals,
        "links": links, "parts": inventory, "compiled_reconciliation_passed": bool(passed),
        "authority_limits": [
            "Envelope mass properties are provisional and remain identified per part.",
            (
                "Unadopted fasteners, battery and sensor integration updates, wiring, remaining covers and "
                "manufacturing allowances require additional BOM work."
            ),
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"passed": bool(passed), "part_count": len(inventory), "body_count": len(links),
                      "mass_kg": total, "max_link_errors": {
                          key: max(row["compiled_error_max"][key] for row in links.values())
                          for key in ("mass_kg", "center_m", "inertia_kg_m2")
                      }}))
    return bool(passed)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
