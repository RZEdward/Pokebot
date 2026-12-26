"""
Pokebot Production Factory — Supplier CAD & 3D-Print Importability Verification Gate

Proves every generated manufacturing artifact can actually be imported cleanly by real
CAD/CAM & 3D-print supplier tools before anyone uploads to JLCPCB CNC, PCBWay, or Xometry:
  1. Re-imports EVERY `.step` file via OpenCASCADE (`build123d.import_step`) and verifies
     valid solid B-Rep, positive volume, non-empty faces, and finite mm dimensions.
  2. Re-imports EVERY `.stl` outer armor/bellows mesh via `trimesh`, verifies non-degenerate
     geometry, and exports supplier-ready `.3mf` print packages into `build/print_3mf/`.
  3. Optionally compiles a native FreeCAD master assembly (`.FCStd`) via headless `freecadcmd.exe`
     (strictly headless, never touching any open FreeCAD GUI!).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import build123d as bd
import trimesh

from pokebot.factory.accounting import classify_part
from pokebot.factory.schema import load_embodiment


def find_freecadcmd() -> Path | None:
    candidates = [
        Path.home() / "AppData" / "Local" / "Programs" / "FreeCAD 1.1" / "bin" / "freecadcmd.exe",
        Path(r"C:\Program Files\FreeCAD 1.0\bin\freecadcmd.exe"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def verify_supplier_imports(embodiment_dir: str | Path, export_3mf: bool = True, build_fcstd: bool = True) -> dict[str, Any]:
    spec = load_embodiment(embodiment_dir)
    step_dir = spec.step_dir
    mesh_dir = spec.mesh_dir
    out_3mf_dir = spec.build_dir / "print_3mf"
    if export_3mf:
        out_3mf_dir.mkdir(parents=True, exist_ok=True)
        # Purge stale .3mf files before re-exporting so disk always matches manifest 1:1
        for old_3mf in out_3mf_dir.glob("*.3mf"):
            old_3mf.unlink()

    # 1) Verify every CNC .step file via OpenCASCADE round-trip import (TRUE NATIVE MILLIMETER SCALE!)
    step_results = []
    step_failures = []
    for sp in sorted(step_dir.glob("*.step")):
        try:
            shape = bd.import_step(str(sp))
            bb = shape.bounding_box()
            # STEP files MUST be authored in true native millimeters (max_dim >= 5.0 mm — blocks 1/1000x meter bugs!)
            size_mm = [round(float(bb.size.X), 2), round(float(bb.size.Y), 2), round(float(bb.size.Z), 2)]
            vol_cm3 = round(float(shape.volume) / 1000.0, 3)
            n_faces = len(shape.faces())
            n_solids = len(shape.solids())
            stl_match = mesh_dir / f"{sp.stem}.stl"
            stl_vol_cm3 = None
            vol_diff_pct = None
            vol_parity_ok = True
            if stl_match.exists():
                m_ref = trimesh.load(stl_match, force="mesh")
                if m_ref.is_watertight and float(m_ref.volume) > 0.0:
                    stl_vol_cm3 = round(float(m_ref.volume) * 1e6, 3)
                    vol_diff_pct = round(abs(vol_cm3 - stl_vol_cm3) / max(stl_vol_cm3, 1e-6) * 100.0, 2)
                    vol_parity_ok = vol_diff_pct <= 5.0
            ok = (
                (vol_cm3 > 0.0)
                and (n_faces >= 3)
                and (n_solids == 1)
                and all(x > 0.0 for x in size_mm)
                and (max(size_mm) >= 5.0)
                and vol_parity_ok
            )
            rec = {
                "file": sp.name,
                "size_kb": round(sp.stat().st_size / 1024.0, 1),
                "bbox_mm": size_mm,
                "volume_cm3": vol_cm3,
                "stl_volume_cm3": stl_vol_cm3,
                "vol_diff_pct": vol_diff_pct,
                "solids": n_solids,
                "faces": n_faces,
                "valid_brep": ok,
            }
            step_results.append(rec)
            if not ok:
                step_failures.append(rec)
        except Exception as e:
            rec = {"file": sp.name, "valid_brep": False, "error": str(e)}
            step_results.append(rec)
            step_failures.append(rec)

    # 2) Verify every .stl print/visual mesh & export clean .3mf files for MJF PA12 / SLS TPU suppliers
    mesh_results = []
    mesh_failures = []
    exported_3mf = 0
    for mp in sorted(mesh_dir.glob("*.stl")):
        if mp.stem.endswith("_full"):
            continue
        try:
            m = trimesh.load(mp, force="mesh")
            ext_mm = [round(float(x * 1000.0), 2) for x in m.extents]
            is_wt = bool(m.is_watertight)
            ok = (len(m.faces) >= 4) and (float(m.area) > 0.0) and all(x > 0.0 for x in ext_mm) and is_wt
            mat, proc, _, _, _ = classify_part(mp.stem)
            has_3mf = False
            if export_3mf and ok and mat in ("PA12_MJF", "TPU_90A_SLS", "PC_GLOSS", "6061-T6"):
                # Export scaled in millimetres (standard 3MF supplier print unit!)
                m_mm = m.copy()
                m_mm.apply_scale(1000.0)
                m_mm.export(out_3mf_dir / f"{mp.stem}.3mf")
                has_3mf = True
                exported_3mf += 1
            rec = {
                "file": mp.name,
                "faces": int(len(m.faces)),
                "bbox_mm": ext_mm,
                "area_cm2": round(float(m.area * 1e4), 2),
                "watertight": bool(m.is_watertight),
                "exported_3mf_mm": has_3mf,
                "valid_mesh": ok,
            }
            mesh_results.append(rec)
            if not ok:
                mesh_failures.append(rec)
        except Exception as e:
            rec = {"file": mp.name, "valid_mesh": False, "error": str(e)}
            mesh_results.append(rec)
            mesh_failures.append(rec)

    # 3) Headless FreeCAD 1.1 STEP round-trip & master .FCStd assembly generation
    fc_info: dict[str, Any] = {"ran": False, "passed": False}
    fc_cmd = find_freecadcmd()
    if build_fcstd and fc_cmd is not None:
        fc_out = spec.build_dir / f"{spec.robot_id}_cnc_library.FCStd"
        helper_py = spec.build_dir / "_build_fcstd_headless.py"
        helper_py.write_text(
            f"""import os, sys, json
from pathlib import Path
import FreeCAD, Part

step_dir = Path(r"{step_dir}")
out_fcstd = Path(r"{fc_out}")
doc = FreeCAD.newDocument("Pokebot_CNC_Library")
ok_cnt = 0
bad = []
x_off = 0.0
for sp in sorted(step_dir.glob("*.step")):
    try:
        sh = Part.read(str(sp))
        if sh.isNull() or len(sh.Faces) == 0:
            bad.append(sp.name)
            continue
        obj = doc.addObject("Part::Feature", sp.stem)
        obj.Shape = sh
        obj.Placement.Base = FreeCAD.Vector(x_off, 0.0, 0.0)
        x_off += max(sh.BoundBox.XLength + 40.0, 80.0)
        ok_cnt += 1
    except Exception as e:
        bad.append(f"{{sp.name}}: {{e}}")
doc.recompute()
doc.saveAs(str(out_fcstd))
print("FREECAD_VERIFY_JSON:" + json.dumps({{"imported": ok_cnt, "failed": bad, "fcstd": str(out_fcstd)}}))
""",
            encoding="utf-8",
        )
        try:
            proc = subprocess.run([str(fc_cmd), str(helper_py)], capture_output=True, text=True, timeout=120)
            helper_py.unlink(missing_ok=True)
            parsed = {}
            for line in (proc.stdout + "\n" + proc.stderr).splitlines():
                if "FREECAD_VERIFY_JSON:" in line:
                    parsed = json.loads(line.split("FREECAD_VERIFY_JSON:", 1)[1].strip())
            fc_info = {
                "ran": True,
                "returncode": proc.returncode,
                "imported_step_count": parsed.get("imported", 0),
                "failed_steps": parsed.get("failed", []),
                "fcstd_path": parsed.get("fcstd", str(fc_out)),
                "passed": (proc.returncode == 0) and (parsed.get("imported", 0) == len(step_results)) and (len(parsed.get("failed", [])) == 0),
            }
        except Exception as e:
            helper_py.unlink(missing_ok=True)
            fc_info = {"ran": True, "passed": False, "error": str(e)}

    report = {
        "robot_id": spec.robot_id,
        "passed": (len(step_failures) == 0) and (len(mesh_failures) == 0) and (fc_info.get("passed", True) if fc_info["ran"] else True),
        "step_summary": {
            "total": len(step_results),
            "valid": len(step_results) - len(step_failures),
            "failures": step_failures,
        },
        "mesh_summary": {
            "total": len(mesh_results),
            "valid": len(mesh_results) - len(mesh_failures),
            "exported_3mf_mm_count": exported_3mf,
            "failures": mesh_failures,
        },
        "freecad_assembly": fc_info,
        "step_parts": step_results,
        "mesh_parts": mesh_results,
    }
    spec.report_dir.mkdir(parents=True, exist_ok=True)
    out_json = spec.report_dir / "supplier_import_verification.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
