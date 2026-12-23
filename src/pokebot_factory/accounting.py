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

from .schema import EmbodimentSpec, load_embodiment

MATERIAL_DENSITY_KG_M3 = {
    "7075-T6": 2810.0,
    "6061-T6": 2700.0,
    "PA12_MJF": 1010.0,
    "TPU_90A_SLS": 1180.0,
    "PC_GLOSS": 1200.0,
    "17-4PH_SS": 7750.0,
}


def classify_part(stem: str) -> tuple[str, str, str, str, str]:
    """Return (material_code, process, finish, tolerance, supplier) for any factory part stem."""
    s = stem.lower()
    if "spine" in s or "bridge" in s or "clevis" in s or "rod" in s:
        return ("7075-T6", "CNC 5-Axis Machining (STEP)", "Clear/Hard Anodize Type-III", "±0.10 mm", "JLCPCB CNC / Xometry")
    if "drum" in s or "crank" in s or "frame" in s or "joint" in s or "louver" in s:
        return ("6061-T6", "CNC Turning/Milling (STEP)", "Type-III Hard Anodize Dark Gunmetal", "±0.05 mm", "JLCPCB CNC / PCBWay")
    if "lift" in s or "eye" in s:
        return ("17-4PH_SS", "Forged / CNC Stainless (STEP)", "Passivated / Brushed", "±0.10 mm", "McMaster-Carr / Accu")
    if "bellows" in s:
        return ("TPU_90A_SLS", "SLS 3D Print Flexible (STL/STEP)", "Dyed Charcoal Satin", "±0.35 mm", "JLCPCB / Xometry SLS")
    if "visor" in s or "eyes" in s or "window" in s:
        return ("PC_GLOSS", "CNC / Cast Polycarbonate + LED Backlight", "Optical Gloss Black / Diffused White", "±0.15 mm", "PCBWay / Xometry")
    if "claw" in s:
        return ("6061-T6", "CNC / MJF + Brushed Chrome Finish", "Brushed Silver Chrome", "±0.20 mm", "JLCPCB / Xometry")
    return ("PA12_MJF", "MJF 3D Print (STL/3MF)", "Bead-Blast + Satin Bronze 2K/Cerakote", "±0.30 mm", "JLCPCB / Xometry MJF")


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
                # Hollow exterior MJF armor shells (2.8 mm nominal wall) are always shell-massed via surface area!
                is_hollow_shell = mat == "PA12_MJF" and any(k in stem for k in ("torso", "pelvis", "foot", "pauldron"))
                if is_hollow_shell or (mat == "PA12_MJF" and not m.is_watertight):
                    vol_m3 = float(m.area) * 0.0028
                else:
                    vol_m3 = float(abs(m.volume)) if m.is_watertight else float(m.area) * 0.003
                vol_cm3 = round(vol_m3 * 1e6, 2)
                est_mass_g = round(vol_m3 * MATERIAL_DENSITY_KG_M3[mat] * 1000.0, 1)
            except Exception:
                pass
        manufactured_parts.append({
            "part_id": stem,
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
            "Description": item.get("name") or item.get("description", ""),
            "Material_or_Model": item.get("model") or item.get("material", ""),
            "Qty": int(qty) if qty.is_integer() else qty,
            "Unit_Mass_kg": round(unit_mass_kg, 4),
            "Total_Mass_kg": round(line_mass, 4),
            "Unit_Cost_USD": round(unit_cost_usd, 2),
            "Total_Cost_USD": round(line_cost, 2),
            "Supplier": vendor,
            "Quote_Basis": item.get("price_basis") or item.get("quote_status", "SPEC"),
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
