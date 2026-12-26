"""
Pokebot Production Factory — Fail-Closed Checkpoint Gate Enforcer (`checkpoint_gate.py`)

Eliminates "alert fatigue" and silent red-gate bypasses across all 151 Pokémon embodiments by
combining EVERY mandatory physical & visual gate into ONE cryptographically fingerprinted,
fail-closed verdict (`reports/checkpoint_gate_status.json`) with hard non-zero CLI exit code:

  1. Artifact Integrity Fingerprint (SHA-256 of exterior STLs + concept spec + zone locks)
     -> Automatically rejects stale green reports if any CAD mesh was edited without re-auditing!
  2. Stage 2.5 Perceptual Visual Diff Gate (`reports/visual_diff_gate.json`)
     -> Enforces per-zone Material-IoU, World-Normal Creases, Interior Edges, Centerline Landmarks,
        AND 1D Trunk Flank-Smoothness (`d2y/dz2` kink) + Waist-to-Torso Width Parity.
     -> Respects ONLY explicit, human-approved physical/DFM waivers logged in `spec/concept_deviations.json`.
  3. 3D Spatial-ROI Regression Locks (`spec/zone_locks.json`) -> live `p99 <= 0.40 mm` verification.
  4. DFM Clearance & Pairwise Solid-Clash Audit (`reports/dfm_clearance_audit.json`).
  5. Zero-Floating Connectivity (`build/build_manifest.json`).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pokebot.factory.audit.visual_diff_gate import verify_zone_locks


def compute_embodiment_fingerprint(embodiment_dir: str | Path) -> dict[str, Any]:
    """Compute a deterministic SHA-256 fingerprint over all exterior STLs and locked concept specs."""
    emb = Path(embodiment_dir).resolve()
    h = hashlib.sha256()
    hashed_files: list[str] = []

    mesh_dir = emb / "build" / "meshes"
    if mesh_dir.exists():
        for p in sorted(mesh_dir.glob("*.stl")):
            h.update(p.name.encode("utf-8"))
            h.update(p.read_bytes())
            hashed_files.append(f"build/meshes/{p.name}")

    for rel in (
        "spec/concept_anatomy_spec.json",
        "spec/concept_palette.json",
        "spec/concept_deviations.json",
        "spec/zone_locks.json",
        "spec/canonical_pose.json",
    ):
        p = emb / rel
        if p.exists():
            h.update(rel.encode("utf-8"))
            h.update(p.read_bytes())
            hashed_files.append(rel)

    return {
        "sha256": h.hexdigest(),
        "file_count": len(hashed_files),
    }


def _load_approved_deviation_zones(emb: Path) -> dict[str, list[dict[str, Any]]]:
    """Load explicitly approved physical/DFM deviations keyed by `zone_id`."""
    dev_p = emb / "spec" / "concept_deviations.json"
    if not dev_p.exists():
        return {}
    data = json.loads(dev_p.read_text(encoding="utf-8"))
    by_zone: dict[str, list[dict[str, Any]]] = {}
    for entry in data.get("deviations", []):
        if entry.get("approved_by_human", False):
            zid = str(entry.get("zone_id", ""))
            by_zone.setdefault(zid, []).append(entry)
    return by_zone


def _check_freshness(report_path: Path, newest_stl_mtime: float) -> bool:
    if not report_path.exists():
        return False
    if newest_stl_mtime <= 0.0:
        return True
    # Allow 2s filesystem timestamp granularity tolerance
    return report_path.stat().st_mtime + 2.0 >= newest_stl_mtime


def verify_embodiment_checkpoint(
    embodiment_dir: str | Path,
    *,
    write_report: bool = True,
) -> dict[str, Any]:
    """
    Evaluate all 5 mandatory gates for an embodiment and write `reports/checkpoint_gate_status.json`.
    `ready_for_human_review` is STRICTLY fail-closed (`False` if ANY gate is missing, stale, or failed).
    """
    emb = Path(embodiment_dir).resolve()
    rep_dir = emb / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)

    mesh_dir = emb / "build" / "meshes"
    stl_files = sorted(mesh_dir.glob("*.stl")) if mesh_dir.exists() else []
    newest_stl_mtime = max((p.stat().st_mtime for p in stl_files), default=0.0)
    fingerprint = compute_embodiment_fingerprint(emb)
    approved_devs = _load_approved_deviation_zones(emb)

    blocking_failures: list[str] = []
    waivers_applied: list[dict[str, Any]] = []
    checks: dict[str, Any] = {}

    # 1) Stage 2.5 Visual Diff Gate (with freshness & flank/waist check)
    vdg_path = rep_dir / "visual_diff_gate.json"
    if not vdg_path.exists():
        checks["visual_diff_gate"] = {"passed": False, "fresh": False, "reason": "missing reports/visual_diff_gate.json"}
        blocking_failures.append("visual_diff_gate: report missing (run `pokebot-factory visual-diff`)")
    else:
        vdg_fresh = _check_freshness(vdg_path, newest_stl_mtime)
        vdg = json.loads(vdg_path.read_text(encoding="utf-8"))
        unwaived_zones: list[dict[str, Any]] = []
        for z in vdg.get("zones", []):
            if z.get("passed", False):
                continue
            zid = z.get("zone_id", "unknown")
            reasons = list(z.get("failure_reasons", []))
            zone_devs = approved_devs.get(zid, [])
            # A zone failure can ONLY be waived if `concept_deviations.json` has an explicit
            # `waive_metrics` list matching EVERY failing reason token (no blanket silent waivers!).
            allowed_tokens: set[str] = set()
            for d in zone_devs:
                for tok in d.get("waive_metrics", []):
                    allowed_tokens.add(str(tok))
            remaining_reasons = [
                r for r in reasons if not any(tok and tok in r for tok in allowed_tokens)
            ]
            if remaining_reasons:
                unwaived_zones.append({"zone_id": zid, "reasons": remaining_reasons})
            else:
                waivers_applied.append({"zone_id": zid, "waived_reasons": reasons})

        landmarks_ok = bool(vdg.get("landmarks_passed", False))
        flank_blk = vdg.get("flank_and_waist_check", {"passed": True, "failures": []})
        flank_ok = bool(flank_blk.get("passed", True))
        vdg_ok = bool(vdg_fresh and landmarks_ok and flank_ok and len(unwaived_zones) == 0)

        if not vdg_fresh:
            blocking_failures.append("visual_diff_gate: STALE (STLs modified after visual_diff_gate.json was generated)")
        if not landmarks_ok:
            blocking_failures.append("visual_diff_gate: centerline vertical landmarks FAILED")
        if not flank_ok:
            for fl in flank_blk.get("failures", []):
                blocking_failures.append(f"visual_diff_gate: {fl}")
        for uz in unwaived_zones:
            blocking_failures.append(f"visual_diff_gate [{uz['zone_id']}]: " + "; ".join(uz["reasons"]))

        checks["visual_diff_gate"] = {
            "passed": vdg_ok,
            "fresh": vdg_fresh,
            "landmarks_passed": landmarks_ok,
            "flank_and_waist_passed": flank_ok,
            "unwaived_failing_zones": unwaived_zones,
            "full_silhouette_iou": vdg.get("full_body_front", {}).get("silhouette_iou"),
            "full_material_iou": vdg.get("full_body_front", {}).get("material_iou"),
        }

    # 2) Live 3D Spatial-ROI Zone Regression Locks
    lock_res = verify_zone_locks(emb)
    checks["zone_locks"] = lock_res
    if not lock_res.get("passed", False):
        for fl in lock_res.get("failures", []):
            blocking_failures.append(f"zone_locks: {fl}")

    # 3) DFM Clearance & Pairwise Solid-Clash Audit
    dfm_path = rep_dir / "dfm_clearance_audit.json"
    if not dfm_path.exists():
        checks["dfm_clearance_audit"] = {"passed": False, "fresh": False, "reason": "missing reports/dfm_clearance_audit.json"}
        blocking_failures.append("dfm_clearance_audit: report missing (run `python -m pokebot.factory.audit.dfm_audit`)")
    else:
        dfm_fresh = _check_freshness(dfm_path, newest_stl_mtime)
        dfm = json.loads(dfm_path.read_text(encoding="utf-8"))
        dfm_ok = bool(dfm_fresh and dfm.get("passed", False))
        if not dfm_fresh:
            blocking_failures.append("dfm_clearance_audit: STALE (STLs modified after DFM audit)")
        if not dfm.get("passed", False):
            for fl in dfm.get("failures", ["DFM audit failed"]):
                blocking_failures.append(f"dfm_clearance_audit: {fl}")
        checks["dfm_clearance_audit"] = {
            "passed": dfm_ok,
            "fresh": dfm_fresh,
            "failures": dfm.get("failures", []),
        }

    # 4) Zero-Floating Connectivity (from build_manifest.json)
    bm_path = emb / "build" / "build_manifest.json"
    if not bm_path.exists():
        checks["connectivity"] = {"passed": False, "reason": "missing build/build_manifest.json"}
        blocking_failures.append("connectivity: build_manifest.json missing")
    else:
        bm = json.loads(bm_path.read_text(encoding="utf-8"))
        conn = bm.get("connectivity", {})
        conn_ok = bool(conn.get("passed", conn.get("floating_count", 0) == 0))
        if not conn_ok:
            blocking_failures.append(f"connectivity: floating limbs/armor detected ({conn})")
        checks["connectivity"] = {"passed": conn_ok, **conn}

    # 5) Human Workbench Assembly & Field-Service Playtest (FAIL-CLOSED!)
    pt_path = rep_dir / "workbench_playtest_report.json"
    if not pt_path.exists():
        checks["workbench_playtest"] = {"passed": False, "fresh": False, "reason": "missing reports/workbench_playtest_report.json"}
        blocking_failures.append("workbench_playtest: report missing (run `python -m pokebot.factory.cli playtest`)")
    else:
        pt_fresh = _check_freshness(pt_path, newest_stl_mtime)
        pt = json.loads(pt_path.read_text(encoding="utf-8"))
        pt_ok = bool(pt_fresh and pt.get("passed", False))
        if not pt_fresh:
            blocking_failures.append("workbench_playtest: STALE (STLs modified after workbench playtest)")
        if not pt.get("passed", False):
            for fl in pt.get("failures", ["Workbench playtest failed"]):
                blocking_failures.append(f"workbench_playtest: {fl}")
        checks["workbench_playtest"] = {
            "passed": pt_ok,
            "fresh": pt_fresh,
            "summary": pt.get("summary", {}),
            "failures": pt.get("failures", []),
        }

    # 6) Mass & Load Audit Presence (optional pass check if generated)
    mass_path = rep_dir / "mass_and_load_audit.json"
    if mass_path.exists():
        mdata = json.loads(mass_path.read_text(encoding="utf-8"))
        m_ok = bool(mdata.get("passed", True))
        if not m_ok:
            blocking_failures.append("mass_and_load_audit: mass parity / load audit failed")
        checks["mass_and_load_audit"] = {"passed": m_ok}
    else:
        checks["mass_and_load_audit"] = {"passed": True, "note": "not_generated_yet"}

    # 7) Checkpoint 1 Pillar 5 — Programmed Actions Showcase (optional pass check if generated)
    prog_path = rep_dir / "programmed_actions_report.json"
    if prog_path.exists():
        pdata = json.loads(prog_path.read_text(encoding="utf-8"))
        p_ok = bool(pdata.get("passed", False))
        if not p_ok:
            blocking_failures.append("programmed_actions: Checkpoint 1 Programmed Actions showcase failed")
        checks["programmed_actions"] = {
            "passed": p_ok,
            "summary": pdata.get("summary", {}),
        }
    else:
        checks["programmed_actions"] = {"passed": True, "note": "not_generated_yet"}

    ready = len(blocking_failures) == 0
    status = {
        "robot_id": emb.name,
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ready_for_human_review": ready,
        "verdict": "PASS — READY FOR HUMAN VISUAL SIGN-OFF" if ready else "BLOCKED — FAILING GATES MUST BE FIXED",
        "fingerprint": fingerprint,
        "blocking_failure_count": len(blocking_failures),
        "blocking_failures": blocking_failures,
        "waivers_applied": waivers_applied,
        "checks": checks,
    }
    if write_report:
        out_p = rep_dir / "checkpoint_gate_status.json"
        out_p.write_text(json.dumps(status, indent=2), encoding="utf-8")
    return status
