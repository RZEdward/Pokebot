"""
Pokebot Production Factory — Generic Manufacturing, Procurement & Mass/Cost Accounting Engine

Reusable across all 151 robot embodiments. Scans `spec/` + `build/step/` + `build/meshes/`,
computes real CAD part volumes/masses, routes every part to its real manufacturing process
(CNC 7075-T6 / 6061-T6 STEP -> JLCPCB/Xometry, MJF PA12 -> JLCPCB/Xometry, SLS TPU 90A -> Xometry,
COTS actuators/electronics -> RobStride/ROBOTIS/suppliers), and exports:
  - reports/order_manifest.json
  - reports/order_bom.csv
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import trimesh

from pokebot.factory.schema import EmbodimentSpec, load_embodiment

MATERIAL_DENSITY_KG_M3 = {
    "7075-T6": 2810.0,
    "6061-T6": 2700.0,
    "PA12_MJF": 1010.0,
    "TPU_90A_SLS": 1180.0,
    "PC_GLOSS": 1200.0,
    "17-4PH_SS": 7750.0,
    "COTS_REF": 0.0,
}


COTS_REFERENCE_STEMS = {
    "rs00_drum_y", "rs00_drum_z", "rs02_drum_x", "rs02_drum_y", "rs03_drum_x", "rs04_drum_y",
    "battery_pack_13s4p", "electronics_stack", "realsense_d435i",
}
MASTER_UNSPLIT_REFERENCE_STEMS = {
    "torso_monocoque_bronze",
    "pelvis_armor_bronze",
    "ankle_collar_cranks",
    "foot_left_claws",
    "foot_right_claws",
    "visor_gloss_black",
    "eyes_glowing_white",
    "eye_led_diffuser_plate",
}
PER_ROBOT_QTY_MAP = {
    "thigh_spine_7075": 2, "shank_spine_7075": 2, "upper_arm_spine_7075": 2, "forearm_spine_7075": 2,
    "thigh_bellows": 2, "shank_bellows": 2, "upper_arm_bellows": 2, "forearm_bellows": 2,
    "hip_shroud_gunmetal": 2, "ankle_collar_lower": 2, "knee_crank_yoke": 2,
    "ankle_rod_short": 2, "ankle_rod_long": 2, "ankle_clevis": 2,
    "foot_sole_plate": 2, "foot_claw_center": 2, "foot_claw_outer": 4,
    "finger_prox_bronze": 4, "finger_prox_joint": 4, "finger_dist_bronze": 4, "finger_dist_joint": 4,
    "thumb_prox_bronze": 2, "thumb_prox_joint": 2, "thumb_dist_bronze": 2, "thumb_dist_joint": 2,
}


def classify_part(stem: str) -> tuple[str, str, str, str, str]:
    """Return (material_code, process, finish, tolerance, supplier) for any factory part stem."""
    s = stem.lower()
    if s in COTS_REFERENCE_STEMS:
        return ("COTS_REF", "COTS Stand-In Envelope (DO NOT FABRICATE)", "Purchased Off-The-Shelf", "N/A", "See BOM (RobStride / NVIDIA / Intel / Molicel)")
    if s in MASTER_UNSPLIT_REFERENCE_STEMS:
        if "visor" in s or "eye" in s or "diffuser" in s:
            mcode = "PC_GLOSS"
        elif "crank" in s or "collar" in s or "claw" in s:
            mcode = "6061-T6"
        else:
            mcode = "PA12_MJF"
        return (mcode, "Unsplit / Composite Reference (Order Split Parts Instead)", "Reference Assembly Only", "±0.30 mm", "Reference Only")
    if "lift" in s:
        return ("17-4PH_SS", "Forged / CNC Stainless (STEP)", "Passivated / Brushed", "±0.10 mm", "McMaster-Carr / Accu")
    if "visor" in s or "eye" in s or "window" in s or "diffuser" in s or "led_" in s or "tir_" in s:
        return ("PC_GLOSS", "CNC / Cast Polycarbonate + LED Backlight", "Optical Gloss Black / Frosted Silicone Diffuser", "±0.15 mm", "PCBWay / Xometry")
    if "sole_plate" in s:
        return ("6061-T6", "CNC Milling (STEP) + Bonded 2 mm Shore 65A Tread", "Type-III Dark Gunmetal + Anti-Slip Tread", "±0.10 mm", "JLCPCB CNC / Xometry")
    if "spine" in s or "bridge" in s or "clevis" in s or "rod" in s:
        return ("7075-T6", "CNC 5-Axis Machining (STEP)", "Clear/Hard Anodize Type-III", "±0.10 mm", "JLCPCB CNC / Xometry")
    if "drum" in s or "crank" in s or "frame" in s or "joint" in s or "louver" in s or "collar" in s or "shroud" in s or "vent_backing" in s:
        return ("6061-T6", "CNC Turning/Milling (STEP)", "Type-III Hard Anodize Dark Gunmetal", "±0.05 mm", "JLCPCB CNC / PCBWay")
    if "bellows" in s:
        return ("TPU_90A_SLS", "SLS 3D Print Flexible (STL/3MF)", "Dyed Charcoal / Brushed Pewter Satin", "±0.35 mm", "JLCPCB / Xometry SLS")
    if "claw" in s:
        return ("6061-T6", "CNC / MJF + Brushed Titanium Finish", "Satin Brushed Titanium/Chrome", "±0.20 mm", "JLCPCB / Xometry")
    return ("PA12_MJF", "MJF 3D Print (STL/3MF)", "Bead-Blast + Satin Cocoa-Bronze 2K/Cerakote", "±0.30 mm", "JLCPCB / Xometry MJF")


def generate_accounting_pack(embodiment_dir: str | Path) -> dict[str, Any]:
    spec = load_embodiment(embodiment_dir)
    spec.report_dir.mkdir(parents=True, exist_ok=True)

    # 1) Measure every manufactured CAD/Sculpt part present in build/
    step_files = {p.stem: p for p in sorted(spec.step_dir.glob("*.step"))} if spec.step_dir.exists() else {}
    mesh_files = {p.stem: p for p in sorted(spec.mesh_dir.glob("*.stl"))} if spec.mesh_dir.exists() else {}

    manufactured_parts = []
    for stem in sorted(set(step_files) | set(mesh_files)):
        if stem.endswith("_full"):
            continue
        mat, proc, finish, tol, supplier = classify_part(stem)
        vol_cm3 = 0.0
        est_mass_g = 0.0
        extents_mm = [0.0, 0.0, 0.0]
        if stem in mesh_files:
            try:
                m = trimesh.load(mesh_files[stem], force="mesh")
                extents_mm = [round(float(x * 1000.0), 1) for x in m.extents]
                # True watertight volume for hollowed shells & CNC solids; area*3.2mm fallback only if open mesh
                if m.is_watertight and abs(float(m.volume)) > 1e-8:
                    vol_m3 = float(abs(m.volume))
                else:
                    vol_m3 = float(m.area) * 0.0032
                vol_cm3 = round(vol_m3 * 1e6, 2)
                est_mass_g = round(vol_m3 * MATERIAL_DENSITY_KG_M3.get(mat, 0.0) * 1000.0, 1)
            except Exception:
                pass
        qty_per_robot = PER_ROBOT_QTY_MAP.get(stem, 1)
        order_cat = (
            "cots_reference" if stem in COTS_REFERENCE_STEMS
            else "master_assembly_reference" if stem in MASTER_UNSPLIT_REFERENCE_STEMS
            else "custom_manufactured"
        )
        manufactured_parts.append({
            "part_id": stem,
            "order_category": order_cat,
            "qty_per_robot": qty_per_robot,
            "material": mat,
            "process": proc,
            "finish": finish,
            "tolerance": tol,
            "supplier": supplier,
            "has_step": stem in step_files,
            "has_stl": stem in mesh_files,
            "cad_file": f"build/step/{stem}.step" if stem in step_files else f"build/meshes/{stem}.stl",
            "bbox_mm": extents_mm,
            "est_volume_cm3": vol_cm3,
            "est_unit_mass_g": est_mass_g,
            "est_total_mass_g": round(est_mass_g * qty_per_robot, 1) if order_cat == "custom_manufactured" else 0.0,
        })

    # 2) Parse authoritative BOM from spec/bom_cost_mass.json
    bom = spec.bom_cost_mass
    bom_items = bom.get("line_items") or bom.get("items") or []
    total_mass_kg = 0.0
    total_cost_usd = 0.0
    by_vendor: dict[str, dict[str, Any]] = {}
    csv_rows = []

    for item in bom_items:
        qty = float(item.get("qty", 1))
        unit_mass_kg = float(item.get("unit_mass_kg", 0.0))
        unit_cost_usd = float(item.get("unit_cost_usd", 0.0))
        line_mass = qty * unit_mass_kg
        line_cost = qty * unit_cost_usd
        total_mass_kg += line_mass
        total_cost_usd += line_cost
        suppliers_list = item.get("suppliers") or []
        vendor = str(
            item.get("supplier")
            or (suppliers_list[0] if isinstance(suppliers_list, list) and suppliers_list else None)
            or item.get("vendor")
            or "TBD"
        )
        vrec = by_vendor.setdefault(vendor, {"line_count": 0, "total_cost_usd": 0.0, "total_mass_kg": 0.0})
        vrec["line_count"] += 1
        vrec["total_cost_usd"] = round(vrec["total_cost_usd"] + line_cost, 2)
        vrec["total_mass_kg"] = round(vrec["total_mass_kg"] + line_mass, 3)

        csv_rows.append({
            "Part_ID": item.get("id") or item.get("name", ""),
            "Category": item.get("subsystem") or item.get("category", ""),
            "Description": item.get("part") or item.get("name") or item.get("description", ""),
            "Material_or_Model": item.get("model") or item.get("material") or item.get("location", ""),
            "Qty": int(qty) if qty.is_integer() else qty,
            "Unit_Mass_kg": round(unit_mass_kg, 4),
            "Total_Mass_kg": round(line_mass, 4),
            "Unit_Cost_USD": round(unit_cost_usd, 2),
            "Total_Cost_USD": round(line_cost, 2),
            "Supplier": vendor,
            "Quote_Basis": item.get("price_basis") or item.get("confidence") or item.get("quote_status", "SPEC"),
        })

    # Write procurement CSV
    csv_path = spec.report_dir / "order_bom.csv"
    fieldnames = [
        "Part_ID", "Category", "Description", "Material_or_Model", "Qty",
        "Unit_Mass_kg", "Total_Mass_kg", "Unit_Cost_USD", "Total_Cost_USD", "Supplier", "Quote_Basis",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for row in csv_rows:
            w.writerow(row)

    manifest = {
        "robot_id": spec.robot_id,
        "height_m": spec.height_m,
        "bom_summary": {
            "line_items": len(csv_rows),
            "total_mass_kg": round(total_mass_kg, 3),
            "base_cost_usd": round(total_cost_usd, 2),
            "all_in_15pct_contingency_usd": round(total_cost_usd * 1.15, 2),
            "vendor_breakdown": by_vendor,
        },
        "manufactured_cad_summary": {
            "total_parts": len(manufactured_parts),
            "step_cnc_ready_count": sum(1 for p in manufactured_parts if p["has_step"]),
            "stl_mesh_count": sum(1 for p in manufactured_parts if p["has_stl"]),
            "parts": manufactured_parts,
        },
        "order_bom_csv": str(csv_path),
    }
    manifest_path = spec.report_dir / "order_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
