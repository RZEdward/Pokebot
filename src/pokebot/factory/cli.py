"""Single reproducible CLI entrypoint for the Pokebot 151-Robot Production Factory."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

from pokebot.factory.accounting import generate_accounting_pack
from pokebot.factory.audit.assembly_audit import run_assembly_and_joinery_audit
from pokebot.factory.concept.blueprints import generate_blueprints
from pokebot.factory.audit.checkpoint_gate import verify_embodiment_checkpoint
from pokebot.factory.concept.concept_scanner import scan_concept_pack
from pokebot.factory.audit.dfm_audit import generate_fastener_schedule_and_manual
from pokebot.factory.audit.mass_audit import generate_mass_and_load_audit
from pokebot.factory.audit.serviceability_audit import run_serviceability_and_maintenance_audit
from pokebot.factory.twin_config import generate_twin_config
from pokebot.factory.audit.visual_diff_gate import run_visual_diff_gate, verify_zone_locks
from pokebot.factory.audit.visual_qa import generate_concept_overlay, run_exploded_animation
from pokebot.factory.audit.workbench_playtest import run_workbench_playtest
from pokebot.factory.audit.zone_audit import run_zone_visual_audit
from pokebot.factory.export.isaac_usd import prepare_isaac_export_bundle


def find_blender() -> Path:
    candidates = [
        Path(r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe"),
        Path(r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe"),
    ]
    for p in candidates:
        if p.exists():
            return p
    found = shutil.which("blender")
    if found:
        return Path(found)
    raise FileNotFoundError("Blender executable not found on system.")


def stitch_review_sheets(render_dir: Path) -> list[Path]:
    specs = [
        ("sheet1_hero_turnaround.png", ["s1_front.png", "s1_hero34.png", "s1_side.png", "s1_rear.png"]),
        ("sheet2_articulation_poses.png", ["s2_crouch.png", "s2_walk.png", "s2_martial.png", "s2_kick.png"]),
        ("sheet3_engineering_closeups.png", ["s3_closeup_eyes.png", "s3_closeup_fist.png", "s3_closeup_ankle_crouch.png", "s3_xray_fullbody.png"]),
    ]
    out_paths = []
    for out_name, panels in specs:
        imgs = [Image.open(render_dir / f) for f in panels]
        w, h = imgs[0].size
        sheet = Image.new("RGB", (w * len(imgs), h), (240, 240, 242))
        for i, im in enumerate(imgs):
            sheet.paste(im, (i * w, 0))
        dst = render_dir / out_name
        sheet.resize((2200, int(2200 * h / (w * len(imgs)))), Image.LANCZOS).save(dst)
        out_paths.append(dst)
        print(f"  Stitched visual sheet: {dst}")
    return out_paths


def run_blender_studio(embodiment_dir: Path) -> list[Path]:
    blender = find_blender()
    studio_script = Path(__file__).resolve().parent / "render" / "render_studio.py"
    cmd = [str(blender), "--background", "--python-exit-code", "1", "--python", str(studio_script), "--", str(embodiment_dir.resolve())]
    print(f"[Factory] Launching Blender Studio: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)
    return stitch_review_sheets(embodiment_dir / "renders")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pokebot-factory", description="Pokebot 151-Robot Production Factory CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_build = sub.add_parser("build", help="Run full CAD + Sculpt + Sim + Blender Visual Gate for an embodiment")
    p_build.add_argument("embodiment_dir", type=Path)
    p_build.add_argument("--skip-render", action="store_true")
    p_render = sub.add_parser("render", help="Render Blender photoreal review sheets only")
    p_render.add_argument("embodiment_dir", type=Path)
    p_scan = sub.add_parser("scan-concept", help="Stage 1.5: Scan locked 2D orthographic concepts into concept_anatomy_spec.json")
    p_scan.add_argument("embodiment_dir", type=Path)
    p_diff = sub.add_parser("visual-diff", help="Stage 2.5: Render ground-truth Ortho MatID/Normal/Clay passes + run perceptual visual diff gate")
    p_diff.add_argument("embodiment_dir", type=Path)
    p_diff.add_argument("--skip-ortho", action="store_true")
    p_prev = sub.add_parser("preview-zone", help="Fast ~20s single-zone orthographic preview (Cycles + MatID + Normal)")
    p_prev.add_argument("embodiment_dir", type=Path)
    p_prev.add_argument("--zone", required=True)
    p_chk = sub.add_parser("verify-checkpoint", help="Fail-closed hard checkpoint gate across Visual Diff, Zone Locks, DFM & Connectivity")
    p_chk.add_argument("embodiment_dir", type=Path)
    p_play = sub.add_parser("playtest", help="Run the 3D Human Workbench Assembly & Field-Service Playtest gate")
    p_play.add_argument("embodiment_dir", type=Path)

    args = parser.parse_args(argv)
    emb_dir = args.embodiment_dir.resolve()

    if args.cmd == "scan-concept":
        sc = scan_concept_pack(emb_dir)
        print(f"  Concept scanner complete: sym={sc['bilateral_symmetry_front']:.3f} | runs={len(sc['views']['front']['centerline_material_runs'])} -> {sc['material_map_png']}")
        return 0

    if args.cmd == "visual-diff":
        if not args.skip_ortho:
            ortho_script = Path(__file__).resolve().parent / "render" / "render_ortho_passes.py"
            subprocess.run([str(find_blender()), "--background", "--python-exit-code", "1", "--python", str(ortho_script), "--", str(emb_dir)], check=True)
        vd = run_visual_diff_gate(emb_dir)
        zl = verify_zone_locks(emb_dir)
        print(f"  Visual Diff Gate: passed={vd['passed']} | failing_zones={vd['failing_zones']} | landmarks_ok={vd['landmarks_passed']} | locks_ok={zl['passed']}")
        return 0 if (vd["passed"] and zl["passed"]) else 1

    if args.cmd == "preview-zone":
        ortho_script = Path(__file__).resolve().parent / "render" / "render_ortho_passes.py"
        subprocess.run([str(find_blender()), "--background", "--python-exit-code", "1", "--python", str(ortho_script), "--", str(emb_dir), "--zone", args.zone], check=True)
        return 0

    if args.cmd == "verify-checkpoint":
        st = verify_embodiment_checkpoint(emb_dir)
        print(f"  [Checkpoint Gate] {st['verdict']} | failures={st['blocking_failure_count']} | sha256={st['fingerprint']['sha256'][:12]}")
        for fl in st["blocking_failures"]:
            print(f"    - BLOCKING: {fl}")
        return 0 if st["ready_for_human_review"] else 1

    if args.cmd == "playtest":
        pt = run_workbench_playtest(emb_dir)
        print(f"  Human Workbench Playtest: passed={pt['passed']} | {pt['summary']} | failures={pt['failures']}")
        return 0 if pt["passed"] else 1

    if args.cmd == "build":
        from pokebot.factory.cad.hitmonlee_builder import build_106_hitmonlee
        from pokebot.factory.export.import_verify import verify_supplier_imports

        summary = build_106_hitmonlee(emb_dir)
        imp = verify_supplier_imports(emb_dir, export_3mf=True, build_fcstd=True)
        print(f"  Supplier import gate: passed={imp['passed']} | STEP={imp['step_summary']['valid']}/{imp['step_summary']['total']} | 3MF={imp['mesh_summary']['exported_3mf_mm_count']} | FreeCAD={imp['freecad_assembly'].get('passed')}")
        asm = run_assembly_and_joinery_audit(emb_dir)
        print(f"  Assembly & Joinery audit: passed={asm['passed']} | zones={asm['zone_count']} (sculpt={asm['sculpt_zone_count']}, cad={asm['precision_cad_zone_count']})")
        dfm_out = generate_fastener_schedule_and_manual(emb_dir)
        print(f"  Pre-CNC DFM & Assembly Manual: passed={dfm_out['dfm']['passed']} | fasteners={dfm_out['schedule']['total_fastener_count']} | failures={dfm_out['dfm']['failures']}")
        srv_out = run_serviceability_and_maintenance_audit(emb_dir)
        print(f"  Serviceability & 63-Part Audit: passed={srv_out['passed']} | batt_swap={srv_out['battery_quick_swap']['passed']} | harness_fill={srv_out['cable_harness_routing']['max_fill_ratio_pct']}% | failures={srv_out['failures']}")
        pt_out = run_workbench_playtest(emb_dir)
        print(f"  Human Workbench Playtest: passed={pt_out['passed']} | {pt_out['summary']} | failures={pt_out['failures']}")
        acct = generate_accounting_pack(emb_dir)
        print(f"  Accounting pack: {acct['bom_summary']['line_items']} BOM lines | ${acct['bom_summary']['base_cost_usd']:,.0f} base | {acct['manufactured_cad_summary']['step_cnc_ready_count']} STEP parts")
        bp = generate_blueprints(emb_dir)
        print(f"  Engineering blueprints: {bp['count']} drawings + {bp['index_sheet']}")
        urdf_path = Path(summary["simulation"]["urdf_path"])
        isaac_out = emb_dir / "build" / "isaac_usd_handoff"
        prepare_isaac_export_bundle(urdf_path, isaac_out)
        print(f"  Isaac Sim OpenUSD handoff bundle: {isaac_out}")
        tc = generate_twin_config(emb_dir)
        print(f"  MuJoCo twin config: {tc}")
        ma = generate_mass_and_load_audit(emb_dir)
        print(f"  Mass & Load Audit: passed={ma['passed']} | BOM={ma['bom_total_mass_kg']} kg vs Sim={ma['sim_total_mass_kg']} kg ({ma['total_mass_delta_pct']:+.2f}%) | COM Z={ma['standing_com_m'][2]:.3f} m ({ma['com_height_pct']}% H)")
        if not args.skip_render:
            run_blender_studio(emb_dir)
            ov = generate_concept_overlay(emb_dir)
            print(f"  Orthographic Visual QA: whole_iou={ov['whole_body_iou']:.3f} | upper={ov['upper_body_iou']:.3f} | lower={ov['lower_body_iou']:.3f} | passed={ov['passed']}")
            za = run_zone_visual_audit(emb_dir, find_blender())
            print(f"  Per-Zone Zoomed Visual Audit: {za['zone_count']} zones -> {za['poster_path']}")
            run_exploded_animation(emb_dir, find_blender())
            print("  Tip: run `pokebot hub` to refresh all 4 HTML portals (docs/index.html, visual-review, pipeline, training).")
    elif args.cmd == "render":
        run_blender_studio(emb_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
