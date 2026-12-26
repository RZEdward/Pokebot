"""
Pokebot Production Factory — Generic Physical Assembly, Joinery & Zone-Checklist Audit

Reusable across all 151 Pokémon embodiments (`embodiments/<robot_id>/spec/zone_checklist_and_joinery.json`).
Verifies BEFORE Visual QA sign-off or RL training that:
  1. Every anatomical zone has an explicit Sculpt-vs-CAD triage (`sculpt_class_a_hollow` or `precision_brep_cad`).
  2. Every zone has complete physical joinery metadata (parent structure, real fastening method, tool/assembly access).
  3. Every listed part exists on disk in `build/meshes/` (or `build/step/`), is non-empty, and all exterior shells
     are watertight (`is_watertight == True`) or B-Rep valid `.step`.
  4. Zero zones are missing from the build or left without visual acceptance criteria.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import trimesh

from pokebot.factory.schema import load_embodiment

VALID_TRACKS = {"sculpt_class_a_hollow", "precision_brep_cad"}
REQUIRED_ZONE_FIELDS = (
    "zone_id",
    "label",
    "modeling_track",
    "why_this_track",
    "parts",
    "parent_structure",
    "fastening_method",
    "clamshell_or_access",
    "visual_acceptance_criteria",
)


def run_assembly_and_joinery_audit(embodiment_dir: str | Path) -> dict[str, Any]:
    spec = load_embodiment(embodiment_dir)
    spec_path = spec.spec_dir / "zone_checklist_and_joinery.json"
    if not spec_path.exists():
        raise FileNotFoundError(
            f"Missing mandatory zone checklist & joinery spec: {spec_path}. "
            "Follow .agents/workflows/physical-design-and-zone-audit.md Step 1."
        )

    cfg = json.loads(spec_path.read_text(encoding="utf-8"))
    zones = cfg.get("zones", [])
    imp_path = spec.report_dir / "supplier_import_verification.json"
    imp = json.loads(imp_path.read_text(encoding="utf-8")) if imp_path.exists() else {}
    step_valid_map = {
        Path(r["file"]).stem: bool(r.get("valid_brep", False))
        for r in imp.get("step_parts", [])
    }

    zone_results: list[dict[str, Any]] = []
    all_failures: list[str] = []

    for z in zones:
        zid = z.get("zone_id", "<unnamed>")
        z_fails: list[str] = []

        for fld in REQUIRED_ZONE_FIELDS:
            val = z.get(fld)
            if not val:
                z_fails.append(f"missing required field '{fld}'")

        track = z.get("modeling_track", "")
        if track not in VALID_TRACKS:
            z_fails.append(f"invalid modeling_track '{track}' (must be one of {sorted(VALID_TRACKS)})")

        part_checks = []
        for pid in z.get("parts", []):
            stl_p = spec.mesh_dir / f"{pid}.stl"
            step_p = spec.step_dir / f"{pid}.step"
            mf3_p = spec.build_dir / "print_3mf" / f"{pid}.3mf"
            exists_stl = stl_p.exists()
            exists_step = step_p.exists()
            exists_3mf = mf3_p.exists()
            watertight = False
            faces = 0
            if exists_stl:
                try:
                    m = trimesh.load(stl_p, force="mesh")
                    watertight = bool(m.is_watertight)
                    faces = int(len(m.faces))
                except Exception as exc:
                    z_fails.append(f"part '{pid}' STL load failed: {exc}")
            elif not exists_step:
                z_fails.append(f"part '{pid}' missing both STL and STEP on disk")

            step_ok = step_valid_map.get(pid, None) if exists_step else None
            if exists_step and step_ok is False:
                z_fails.append(f"part '{pid}.step' failed B-Rep validity gate")

            # EVERY production STL mesh listed in any zone must be strictly watertight!
            if exists_stl and not watertight:
                z_fails.append(f"part '{pid}.stl' is NOT watertight (hard printable/CAD gate failure)")

            part_checks.append({
                "part_id": pid,
                "has_stl": exists_stl,
                "has_step": exists_step,
                "step_valid_brep": step_ok,
                "has_3mf": exists_3mf,
                "watertight_stl": watertight,
                "faces": faces,
            })

        z_passed = len(z_fails) == 0
        if not z_passed:
            for msg in z_fails:
                all_failures.append(f"[{zid}] {msg}")

        zone_results.append({
            "zone_id": zid,
            "label": z.get("label", zid),
            "modeling_track": track,
            "parent_structure": z.get("parent_structure", ""),
            "fastening_method": z.get("fastening_method", ""),
            "clamshell_or_access": z.get("clamshell_or_access", ""),
            "concept_deviation_notes": z.get("concept_deviation_notes", ""),
            "visual_acceptance_criteria": z.get("visual_acceptance_criteria", []),
            "parts": part_checks,
            "passed": z_passed,
            "failures": z_fails,
        })

    n_sculpt = sum(1 for z in zone_results if z["modeling_track"] == "sculpt_class_a_hollow")
    n_cad = sum(1 for z in zone_results if z["modeling_track"] == "precision_brep_cad")

    # Generic Automated Recessed Optics Containment Gate (applies to all embodiments with visor + eyes):
    # Ensures glowing eye/OLED meshes stay strictly inside the dark visor Y/Z envelope AND flush
    # (never poking out > 0.6 mm in front of the recessed visor surface!).
    optics_check: dict[str, Any] = {"checked": False, "passed": True}
    eyes_stl = spec.mesh_dir / "eyes_glowing_white.stl"
    visor_stl = spec.mesh_dir / "visor_gloss_black.stl"
    if eyes_stl.exists() and visor_stl.exists():
        m_eyes = trimesh.load(eyes_stl, force="mesh")
        m_visor = trimesh.load(visor_stl, force="mesh")
        eb = m_eyes.bounds
        vb = m_visor.bounds
        x_protrusion_mm = float((eb[1, 0] - vb[1, 0]) * 1000.0)
        z_top_margin_mm = float((vb[1, 2] - eb[1, 2]) * 1000.0)
        z_bot_margin_mm = float((eb[0, 2] - vb[0, 2]) * 1000.0)
        y_outer_margin_mm = float((vb[1, 1] - eb[1, 1]) * 1000.0)
        optics_fails: list[str] = []
        if x_protrusion_mm > 0.65:
            optics_fails.append(f"eyes protrude +{x_protrusion_mm:.2f} mm in front of black visor (max 0.65 mm)")
        if z_top_margin_mm < 1.5:
            optics_fails.append(f"eyes within {z_top_margin_mm:.2f} mm of visor top edge (min 1.5 mm)")
        if z_bot_margin_mm < 1.5:
            optics_fails.append(f"eyes within {z_bot_margin_mm:.2f} mm of visor bottom edge (min 1.5 mm)")
        if y_outer_margin_mm < 1.5:
            optics_fails.append(f"eyes within {y_outer_margin_mm:.2f} mm of visor outer Y edge (min 1.5 mm)")
        optics_check = {
            "checked": True,
            "passed": len(optics_fails) == 0,
            "x_protrusion_mm": round(x_protrusion_mm, 3),
            "z_top_margin_mm": round(z_top_margin_mm, 3),
            "z_bot_margin_mm": round(z_bot_margin_mm, 3),
            "y_outer_margin_mm": round(y_outer_margin_mm, 3),
            "failures": optics_fails,
        }
        for msg in optics_fails:
            all_failures.append(f"[optics_containment] {msg}")

    report = {
        "robot_id": spec.robot_id,
        "zone_count": len(zone_results),
        "sculpt_zone_count": n_sculpt,
        "precision_cad_zone_count": n_cad,
        "optics_containment": optics_check,
        "passed": len(zone_results) > 0 and len(all_failures) == 0,
        "failures": all_failures,
        "zones": zone_results,
    }
    out_json = spec.report_dir / "assembly_and_joinery_audit.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
