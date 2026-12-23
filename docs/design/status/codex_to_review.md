# Adversarial Quality & Evidence Audit Package for Codex

**Prepared by:** Gemini (Session 1) · **Date:** 2026-12-22  
**Purpose:** Ross wants an independent, critical engineering review of Session 1's speed vs. rigour before Session 2 begins. Please audit the actual scripts, saved native `.FCStd` geometry, frozen JSON reports, and rendered images below—and explicitly call out any hidden shortcuts, invalid assumptions, scope inflation, missing checks, or geometric flaws.

**Workspace hygiene check:**
- Zero pre-existing tracked git files were modified or reset (`git diff --stat` is unchanged from handoff).
- `design/character-exterior/body-readiness-contract-v1.json` was left untouched; live status is tracked separately in `docs/design/status/gemini-milestones-and-criteria.md`.
- Pre-existing FreeCAD GUI **PID 30516** was left untouched; all CAD runs used headless `freecadcmd.exe` at `BelowNormal` priority (`ProcessorAffinity = 1`).
- Every failing trial was frozen via `tools/experiments/freeze_evidence_report.py` before editing its producer, and every revision wrote to a fresh output directory.

---

## 1. Exact Artifact & SHA-256 Inventory (Session 1)

| Item | Status | SHA-256 (first 16) | Exact Repo-Relative Path |
| --- | --- | --- | --- |
| **Handover Follow-up (Codex script)** | | | |
| Wider-hatch visual report | `completed: true` | `84074dbdea071bc6` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-wider-hatch-v1/visual/frozen-report.json` |
| Wider-hatch comparison render | Front 3/4 | `88ba81eb15f90ddf` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-wider-hatch-v1/visual/forearm-hatches-comparison.png` |
| Rear-seam close-up render *(unfrozen ad-hoc inspection)* | Rear-lateral | `5dec50d79a99f722` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-wider-hatch-v1/visual/rear-seam-closeup.png` |
| V3 combined forearm service report | `passed: true` | `a304e89b36b2a021` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/standing-body-v3-forearm-service/frozen-report.json` |
| V3 standing FreeCAD assembly | 153+8 readback | `114ba717db733d1d` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/standing-body-v3-forearm-service/standing-body-with-serviceable-forearm-candidates-NOT-APPROVED.FCStd` |
| **Track B1 — V3 Whole-Body Audit** | | | |
| Audit macro | New | `2c22432d919c0b85` | `tools/cad/audit_v3_whole_body_compatibility.FCMacro` |
| Audit frozen report | `completed: true` | `166e5bdfc9173235` | `tmp/whole-body-integration-v2/v3-compatibility-audit-v1/frozen-report.json` |
| **Track B2 — Forearm Drive Hardware** | | | |
| Producer macro | New | `2447a252f17fe7e3` | `tools/cad/fit_forearm_drive_hardware.FCMacro` |
| Trial `v1` (archived failure: 5.2 mm plug graze) | `passed: false` | `c8b602277ad6c62e` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-drive-hardware-v1/frozen-report.json` |
| Trial `v2` (3.4 mm micro-plug + proximal harness) | `passed: true` | `9f0c7641ceacc878` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-drive-hardware-v2/frozen-report.json` |
| Trial `v2` native CAD | 22/22 readback | `4b09c708fecfa5b0` | `tmp/whole-body-integration-v2/hand-drive-fit-v1/forearm-drive-hardware-v2/forearm-convergence-drive-hardware-NOT-FOR-MANUFACTURE.FCStd` |
| **Track A — Physical Shoulder Closure** | | | |
| Producer macro | New | `71fc5fd71bca2b3f` | `tools/cad/build_shoulder_closure_v1.FCMacro` |
| Physical-port MuJoCo renderer | New | `6d77883297312da9` | `tools/experiments/render_shoulder_closure_v1.py` |
| Trial `closure-v1` (archived fail: R=88–90 cap/bracket clash) | `passed: false` | `a728a84acdef4936` | `tmp/torso-native-surface/faired-crown-v2/port-surround-v1/closure-v1/frozen-report.json` |
| Trial `closure-v2` (archived fail: -100° pitch grazes) | `passed: false` | `f919457f1571db5f` | `tmp/torso-native-surface/faired-crown-v2/port-surround-v1/closure-v2/frozen-report.json` |
| Trial `closure-v3` (30-pose bilateral pass) | `passed: true` | `9995db8481dca65d` | `tmp/torso-native-surface/faired-crown-v2/port-surround-v1/closure-v3/frozen-report.json` |
| Trial `closure-v3` native CAD | 4/4 readback | `b5ad23e4b8c8f2ee` | `tmp/torso-native-surface/faired-crown-v2/port-surround-v1/closure-v3/bilateral-shoulder-closure-v1-NOT-FOR-MANUFACTURE.FCStd` |
| Trial `closure-v3` render report | `completed: true` | `6e3e210b5ee2bae3` | `tmp/torso-native-surface/faired-crown-v2/port-surround-v1/closure-v3/render/frozen-report.json` |
| Trial `closure-v3` 3-column physical-port comparison | Legacy strips OFF | `3a5eee780e154fce` | `tmp/torso-native-surface/faired-crown-v2/port-surround-v1/closure-v3/render/shoulder-closure-comparison.png` |
| **Plan & Readiness Audit** | | | |
| Live milestones & 12-gate table | New | `9b2a3645cf77937b` | `docs/design/status/gemini-milestones-and-criteria.md` |

---

## 2. Detailed Claims Made — With Known Weaknesses Flagged Upfront

### A. Forearm Convergence Drive Hardware (`forearm-drive-hardware-v2`)
- **What was built & checked:**
  - Extended `forearm-spine-mount-v1` with integral `±X` clamping ears on `MotorPlateLowerJawV2` and `UpperJawV2` at vendor `Y = -32 ± 3 mm`, two M2×8 clamp SHCS driven from `+Z` (rear hatch), four 2.4 mm tapped M2 backplate bosses (`Z = -21.9..-19.5 mm`) with four M2×26 through-case motor screws, six Ø4.4 mm × 55 mm straight driver corridors, a stepped Ø16/13 mm output spool (`Z = +6.55..+10.55 mm`), a `14 × 110 × 3.2 mm` wrist-bound tendon corridor, a `3.4 × 9.5 × 8.2 mm` open-side electrical micro-plug reservation (`|X| = 10.05..13.45 mm`), a `3.4 × 24 × 4.5 mm` proximal installed harness reservation, and an open-hatch unplug corridor.
  - Checked against all V3 forearm standing obstacles, closed rear hatch, seating-adjusted 60 mm motor withdrawal path, and 60 mm rear hatch removal path (`0.25 mm` nominal gap bound). All 22 saved objects pass FreeCAD reopen readback (`0.0 mm` vertex error).
- **Known limitations & items Codex should scrutinize:**
  1. **X330 screw-head & through-hole realism:** `MotorScrews` were modeled as `R=1.0 mm` shanks running from `Z = -21.5` to `+3.5` with heads at `Z = +3.5..+5.3`, and intentionally excluded from the `drive_3PackageEnvelope` overlap check (since the bolts pass through the X330's 4 corner holes). Please verify against `assets/vendor/robotis/hand-drive-interface-research/xl-xc-330.pdf` whether the X330 corner mounting holes actually accept through-bolts from the output (`+Z`) face or are blind/tapped from the case sides/rear, and whether `Z = +3.5..+5.3` collides with the horn/case lip or requires longer/different fasteners!
  2. **Clamp ear stiffness & M2 thread engagement:** Lower clamping ear thickness is `3.2 mm` (`R=0.82 mm` tap-drill bore) and backplate bosses are `2.4 mm` deep (`R=2.4 mm` OD, leaving `1.58 mm` radial wall). Are these realistic for M2×0.4 in 6061-T6 aluminium, or do we need M2.5/nut-pockets/thicker ears?
  3. **Electrical plug depth (`3.4 mm`) & unplug motion:** Trial `v1` failed at `5.2 mm` width (grazing `front_wrap` by `0.00066 mm³`), and `v2` passed at `3.4 mm` (`1.92 / 1.99 mm` gap to `front_wrap`) with `HarnessInstalled` shifted slightly inward to `|X| = 9.2..12.6 mm` (so `HarnessInstalled` was excluded from the `envelope` overlap check — **WAIT: check whether `|X| = 9.2..10.02 mm` overlaps the X330 case between `Y = -24.5..-10`!!**). Good catch to audit right here!
  4. **Output spool seating (`Z = +6.55..+10.55 mm`):** Spool was started at `Z = +6.55 mm` (just above the `Z = +6.50 mm` package envelope) rather than mating onto the HNX330-N101 horn splines (`Z = +3.5..+9.1 mm`), and `TendonCorridor` (`Y = +7..+117 mm`) stops before entering the wrist joint (`drive_1`/`drive_2`/`drive_4`).
  5. **Standing-only check:** Not yet installed into a new `standing-body-v4` assembly or checked across elbow flexion (`-10°..+120°`).

### B. Physical Shoulder Closure (`closure-v3`)
- **What was built & checked:**
  - `ContouredShoulderSurround` (`pelvis`-owned, `104.4 g` left / `104.7 g` right PA12): reclaims original faired-crown curved torso stock out to `|Y| = 272 mm` (vs. flat `246 mm` in `upper-rim-v1`) using a 2-step cutout (`INNER_CUT` for `|Y| ∈ [230, 246]`, `OUTER_CUT` for `|Y| ∈ [246, 272]`). Passes standing check + 15 sampled extreme poses per side (`min_cap_to_rim = 8.09 / 8.06 mm`).
  - `CapOverlapLeaf` (`shoulder_pitch`-owned, `23.4 g/side` PA12): 2.0 mm spherical shell in the radial sandwich `R ∈ [78.2, 80.2] mm` centered at `pivot` (strictly outside `75.86 mm` yoke+baffle and strictly inside `80.74 mm` cap inner radius), spanning `colat ∈ [88°, 134°]` with slanted upper cut (`Z_offset = -20 mm` front, `-10 mm` rear). Passes 0 mm³ overlap across 15 poses/side vs. 52 fixed shoulder parts + rim + yoke + baffle.
  - Honest physical-port comparison render (`closure-v3/render/shoulder-closure-comparison.png`) with the 4 legacy blend strips disabled and torso clipped to physical CAD port limits.
- **Known limitations & items Codex should scrutinize:**
  1. **Floating `CapOverlapLeaf` (no attachment tabs yet):** Because `R_out = 80.2 mm < 80.74 mm` (`InstalledShoulderCap` inner radius), `CapOverlapLeaf` currently floats `~0.54 mm` inside the cap with **no modeled mounting ribs/tabs/screws connecting it to the cap**, and no service removal path yet.
  2. **Sampled 30-pose screen, NOT a continuous rotational proof:** Unlike `upper-rim-v1/frozen-continuous-cap.json`, `closure-v3` only checked 15 discrete `(pitch, yaw)` poses per side, AND `PortedServiceCoreFixedShell` was only Boolean-checked at 4 extreme poses `(-100,-25), (-85,0), (90,-25), (90,25)` (relying on `R_out = 80.2 mm ⇒ |Y| ≥ 235.6 mm > 230 mm` for the rest). Please verify whether `PortedServiceCoreFixedShell` has any lip protruding past `|Y| = 235.6 mm` inside the port radius, and whether intermediate angles between our 15 samples could clip `DockingBracket`, `Study_left_lower_carrier_and_posts`, or `ContouredShoulderSurround`!
  3. **Visual gap still open at `+25°` outward yaw:** `closure-v3` cuts standing background pixels by 50.4% (`19,494 → 9,675` px), but at `bent` (`13,018` vs `13,197` px) and `outward` (`11,803` vs `11,967` px) the upper cap mouth remains visibly open because the rigid leaf was trimmed down to clear `DockingBracket` and `lower_carrier`. Also, the stepped transition at `|Y| = 246 mm` between `INNER_CUT` and `OUTER_CUT` leaves a visible sharp ledge on the surround in Row 2/3.
  4. **Unfrozen `upper-rim-v1` continuous sweep claim:** We observed from `upper-rim-v1/frozen-continuous-cap.json` that the 410-query DFS had already certified `pitch ∈ [42.5°, 90°]` clear of `≥ 3 mm` and left only 3–5 broad low-pitch cells unvisited due to `R_upper = 357.36 mm`, **but we have not yet run the follow-up continuous sweep** to formally close the domain for either `upper-rim-v1` or `ContouredShoulderSurround`.
  5. **Retention of `ContouredShoulderSurround` to torso core:** Like `upper-rim-v1`, `ContouredShoulderSurround` currently seats at `|Y| = 230 mm` with no fasteners, tabs, or seam clamp transferred onto it yet.

### C. V3 Whole-Body Audit (`v3-compatibility-audit-v1`)
- **What was found:**
  - V3 holds `695` objects (`622` finite solids, `6` display buffers, `67` other).
  - The legacy `battery-service-spec.json` cassette (`[-50, 0, 800] mm`) overlaps V3's v1 hip pitch motors/stator cages (`ComparisonPart062/151/173/176`) by `246,165 mm³`.
  - V3 *already* contains the R3 relocated battery pack (`ComparisonPart179` + 24 cells `ComparisonPart183..206` + tray `ComparisonPart212` at `[-45, 0, 1000] mm`), directly behind `ServiceCoreRearPanel` (`Z = [910, 1200] mm`).
- **Known limitation:** The `Z = 1000 mm` check against `ComparisonPart168` (`v1_bilateral_yaw_carrier_bridge`) and `PortedServiceCoreFixedShell` was a **bounding-box check only**, not yet an exact native Boolean sweep!

### D. Scope & Timeline Realism Check
- Ross noted Codex previously estimated 9–18 days for the full goal and wants to be sure Session 1's speed did not cut corners on quality.
- **Honest assessment of where we actually stand:** Session 1 made fast, real CAD/visual progress on **narrow mechanical subproblems** (forearm drive hardware fit & contoured shoulder surround + lower cap leaf), which is only a fraction of the 12-gate readiness contract. None of the 12 contract gates are `MET` yet; major multi-day work still remains across:
  1. Closing the upper shoulder mouth + continuous proofs + leaf/rim mounting & V4 promotion,
  2. Hand tendon transmission across the wrist, motor selection, finite palm/finger covers, ball/cup grasp & mechanical-stop bracing,
  3. V3 `Z = 1000` battery extraction + R3 hip/leg/ankle v6 promotion & lower-body finite covers,
  4. Eye/camera/mic/speaker/IMU V3 service integration & cooling/wiring reservations,
  5. Unified CAD-derived per-link BOM/mass/inertia ledger + MuJoCo dynamic model bundle + external RTX Isaac Sim runtime verification,
  6. User visual approval freeze + 5-seed learned balance, disturbance, and slow walking training.

---

## 3. Specific Questions for Codex's Review

Please inspect the actual files listed in Section 1 and answer concisely:

1. **Real bugs or invalid assumptions found:** Did you catch any actual CAD/frame/overlap/script bugs in `fit_forearm_drive_hardware.FCMacro`, `build_shoulder_closure_v1.FCMacro`, `render_shoulder_closure_v1.py`, or `audit_v3_whole_body_compatibility.FCMacro` (including item A3 above on `HarnessInstalled` vs. X330 case, item A1 on X330 screw direction, and item B2 on `PortedServiceCoreFixedShell` / intermediate poses)?
2. **Evidence & provenance rigour:** Does our use of `freeze_evidence_report.py`, retained failing receipts (`v1`, `closure-v1`, `closure-v2`), readback checks, and explicit scope statements meet the project's evidence standard? Did we miss freezing anything important (e.g., `rear-seam-closeup.png`)?
3. **Engineering direction verdict:**
   - Is `ContouredShoulderSurround` (`|Y| ≤ 272 mm`) + radial-sandwich `CapOverlapLeaf` (`R = 78.2–80.2 mm`) a sound foundation to promote (once tabs + continuous proof + upper-mouth closure are added), or is there a fatal flaw we missed?
   - Is `forearm-drive-hardware-v2` (clamp ears + M2 bolts + backplate bosses + spool + micro-plug) a sound foundation once the harness-vs-case overlap and X330 screw detail are fixed?
4. **Priority & anti-corner-cutting advice for Session 2:** What are the top 2–3 traps Gemini should avoid in Session 2 so speed never compromises physical fidelity or readiness-gate validity?
