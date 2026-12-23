# Ankle actuator shank repack study

## Current common-X rear web candidate

The latest candidate returns both AK80 cases to their common-X V4 positions. It shortens the original R4 output web below Z394 mm, brings the rear spine forward and uses narrow rear pads at four candidate fastener positions per motor. The shortened web, bridge, spine and pads form one connected CAD solid for this package study. Both actual motor cases and the connected structure are inside the neutral reference volume, with no positive-volume intersections against the six checked retained knee parts. The tightest structural gap is 4.46 mm at the spine, above the provisional 3 mm shell allowance.

The knee motion screen checked all 51 previous knee angles. Its first recorded clash is at 2.25 rad (129°), where the new structure reaches the fixed knee bearing carrier. At 2.5 rad the bridge accounts for most of the interference, with smaller contributions from the spine and upper motor pad. Treat the clear samples through 2.20 rad as metal clearance evidence for the listed parts. The attached rods, crank supports, foot, moving skin and wires are still outside this screen. The existing common-X rod-to-motor clash remains open. [Editable CAD](../../../design/appearance-v1/ankle_rear_web_repack.FCStd) · [Native validation](../../../design/appearance-v1/ankle-rear-web-repack-validation.json).

The subsequent rod route holds the motor positions fixed, increases the lower and upper crank standoffs to 12 and 18 mm, and moves the upper rod's foot attachment forward by 8 mm. The native check finds zero overlaps across 81 sampled pitch and roll combinations from −20° to +20°. The tightest rod-to-case gap is 5.54 mm and the rods clear each other by at least 32.09 mm. The 5 mm radius capsule proxies cover the rods. Crank adapters, actual spherical joints, foot support, connectors and moving shell require their own checks. [Native rod check](../../../design/appearance-v1/ankle-fixed-motor-rod-native-validation.json).

The passive support study adds a concurrent cross shaft, four bearing envelopes, a shank yoke and a foot bridge. Moving both roll bearing seats inward cleared the four initial rod-to-carrier clashes. The revised support clears all 81 sampled pitch and roll combinations against the rods and modeled fixed hardware. The smallest neutral boundary gap is 4.17 mm at the shank yoke. The new yoke and spine overlap at the intended attachment, which needs a real joint design. Bearing ratings, rod clevises, crank supports, sole and covers remain open. [Support CAD](../../../design/appearance-v1/ankle_concurrent_support_screen.FCStd) · [Support validation](../../../design/appearance-v1/ankle-concurrent-support-validation.json).

## Catalog-sized rod ends and tube candidates

The current study uses the Aurora AM-4 at the cranks and the HXAM-4T at the foot. The modeled pin directions are +X at the crank and foot-local +Y at the other end. Over the 81 sampled combinations, the largest crank articulation is 8.78° against the catalog's 16°, and the largest foot articulation is 18.90° against 23°. [Aurora catalog, pages 35 and 40](https://www.aurorabearing.com/wp-content/uploads/2024/02/DES16907_319_Catalog_Updates_HighRes.pdf).

The 14 mm short tube hit the foot bridge at +20° pitch and −20° roll. A 12 × 10 mm short tube and 14 × 10 mm long tube clear the represented metal and left solid foot wall in the 81 samples. Their provisional masses with two catalog rod ends are about 82 and 113 g per rod, before threaded inserts, locknuts, and clevis hardware. The ideal pinned-tube Euler calculation gives 27.1 and 18.8 kN respectively under the chosen tube assumptions, using the full pin-to-pin distance. The illustrative axial cases reach 1.29 and 1.22 kN. End transitions, threaded adapters, fasteners and fatigue still need separate checks. The installed assembly and ledger continue to reference the prior rod capsules pending those interfaces.

Build and check from the repository root:

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/check_ankle_rod_end_package.FCMacro *> tmp/ankle-rod-end-package.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Native rod-end candidate](../../../design/appearance-v1/ankle_rod_end_package.FCStd) · [Articulation, collision and mass report](../../../design/appearance-v1/ankle-rod-end-package-validation.json).

## Crank and clevis packaging

The rod package now carries forked cranks with double-shear pin bores and foot clevises with seat faces aimed at the sole load frame. The first connector sweep found eye-to-base interference and four crank-to-long-tube intersections. The revised sketch lowers the clevis bases by 2 mm, narrows the crank cheeks and reduces the crank hub diameter beyond its motor flange. The current report separates connector, rod and foot wall intersections. The [first connector sweep](../../../design/appearance-v1/history/ankle-connector-first-pass/validation.json) records the rejected geometry results.

The second sweep left one clash of 158.8 mm³ between the upper crank and its own tube at −20° pitch and −20° roll. Exposing 12 mm of the upper crank rod-end stem and shortening the tube by the same distance reduced the clash to 78.9 mm³. The fourth trial reduces the hub beyond the motor flange to 16 mm diameter and uses 12 × 10 mm stock for both tubes. All 81 samples then clear the modeled connectors, rods and foot wall. The crank and foot pin centers stay at the solved linkage positions. The revised long tube and catalog ends total 91.2 g before attachment hardware. Its ideal pinned-tube Euler load drops to 7.09 kN. Thread engagement and the unsupported stem still need verification in the actual insert design.

The crank-to-motor bolt pattern, actual pins, clevis-to-sole fasteners and threaded rod inserts remain open. The foot clevis seat location references the neutral sole frame dimensions. The sweep does not qualify the installed joint, load capacity or service access.

For scale, an ideal solid 16 mm round hub sees about 60 MPa nominal torsional shear at 48 N·m and 149 MPa at 120 N·m. These values use the AK80 catalog torque cases and exclude the flange transition, overhung rod force, fastener holes and fatigue. Use the motor and rod forces in the same combined load cases when sizing the real crank. [AK80 evidence](../../../design/appearance-v1/ak80-engineering-evidence.json).

The next gate is to close the ankle bearing, clevis and sole design, then revise the upper bridge against the required knee range. Check the modeled fastener pattern and load path before adopting the geometry. The earlier layouts below record why the intact web and full rear disks were set aside.

## Decision from the native ankle screen

The staggered AK80 pair with an upper-motor Y offset did not fit the present R4 lower leg. In the r218 native check the upper AK80 case is outside the source exterior by 7,178.7 mm³ and overlaps the retained knee output arm by 5,912.1 mm³. The upper rod also intersects the replaced ankle-motor envelope in all 25 sampled poses and leaves the provisional moved-foot/body partition in all 25. The lower case has 10.41 mm nearest-face distance and zero outside volume. The failed candidate and source hashes remain in [native validation](../../../design/appearance-v1/ankle-pushrod-ak80-common-x-stagger-y25-r30-rod218-native-validation.json).

The geometry also rules out a local knee-web notch as a complete fix. The original shank tube occupies X [−53.2, −13.2], Y [131.28, 151.28], Z [225, 420] mm. Both AK80 case cylinders cross that region; exact tube overlaps are 16,592.8 mm³ for the lower motor and 21,264.8 mm³ for the upper. The original knee and ankle M8 sleeve joints share that occupied region.

| Current R4 M8 joint | Closest relevant AK80 | Minimum centerline distance in YZ | Case radius + M8 radius | Screen |
| --- | --- | ---: | ---: | --- |
| Knee arm, X−33.2 / Z340 | Upper motor, Y107.33 / Z340 | 23.95 mm | 53 mm | Interference |
| Knee arm, X−33.2 / Z400 | Upper motor, Y107.33 / Z340 | 60 mm | 53 mm | 7 mm nominal clearance |
| Ankle carrier, X−33.2 / Z250 | Lower motor, Y132.33 / Z230 | 20 mm | 53 mm | Interference |
| Ankle carrier, X−33.2 / Z295 | Upper motor, Y107.33 / Z340 | 50.98 mm | 53 mm | Interference at the M8 envelope |

The distance calculation checks a nominal cylindrical bolt envelope against the AK80 circular case envelope over the tube's Y span. It does not include nuts, sleeves, washers, tools, tolerances, or a fully modeled fastener path. It is a conservative packaging screen, not a joint-strength result.

## Bounded repack concept

Keep the R4 knee AK80, RU42 bearing, rotor hub, M6 retention concept, and six-M4 output interface. Replace the central tube and current output/carrier webs with a rear structural spine and separate upper and lower bridge yokes. The ankle stators mount to rear plates or collars tied to the spine. The knee output hub drives the upper yoke; the spine carries load to the lower yoke and ankle carrier. Retain four M8 joints as a count if geometry permits, but relocate their axes outside the AK80 axial case interval.

The first section reservation is a 24 × 24 mm spine section centered near X=−84, Y=132.33 mm, from approximately Z225 to Z410 mm. Its front face at X=−72 sits about 7.6 mm behind the AK80 case rear plane at X=−64.38 mm. At the rear-face section X=−96, the source model leaves about 5.44 mm between this nominal Y band and the source surface at Z295; the profile must taper before the narrow Z420 section. These are triangulated outer-surface section measurements, not proof of internal cavity or shell clearance. The complete station data and hashes are in the [section screen](../../../design/appearance-v1/ankle-rear-spine-section-screen.json).

The proposed load path is:

```text
R4 knee motor output and rotor hub
  → revised upper torque yoke
  → relocated M8 pair
  → rear spine
  → relocated M8 pair
  → lower carrier bridge and ankle support
```

This changes the baseline load path from one continuous central tube to an offset spine. The spine center is about 50 mm behind the knee output axis, so the bridge introduces bending and torsion that must be calculated. The ankle motors' case reaction loads also need a qualified attachment; the manufacturer rear-hole pattern or a clamp cannot be assumed to carry them.

The generated [repack sketch JSON](../../../design/appearance-v1/ankle-shank-repack-sketch-v1.json) includes the R4 baseline, motor/bolt interference calculations, sampled section bounds, proposed initial section, preserved and changed interfaces, and next validation gates. It is a study hypothesis only. It contains no approved material, actuator mount, strength model, fabrication drawing, or training-authority geometry.

## Spine wall sensitivity

A 24 mm square section with a 4 mm wall has nearly the same mass per metre as the R4 40 × 20 × 3 mm tube and 36.5% of its bending stiffness about Y for the same material. The proposed spine center sits 50.1 mm from the saved knee axis in X. For a vertical force along that axis, the offset produces 50.1 N·m of bending per kilonewton. The ideal combined corner stress is 47.7 MPa per kN for a 2 mm wall, 35.8 MPa per kN for 3 mm, and 30.2 MPa per kN for 4 mm. These comparisons use unperforated straight stock and a normalized force. The bridge, local fasteners and actual motion loads still determine whether the section works. [Section sensitivity report](../../../design/appearance-v1/ankle-rear-spine-section-sensitivity.json).

## Proximal native package screen

A bounded CAD study added a 24 × 24 mm rear spine, two provisional Ø96 mm rear stator plates with the manufacturer 8×M3 / PCD85 pattern, and an 18 × 51 × 16 mm proximal bridge at Z402–418 mm. It kept the R4 knee actuator, bearing, rotor hub, output arm and their source geometry unchanged, and imported the actual AK80 STEP case shapes. The native assembly and exact validation are [here](../../../design/appearance-v1/ankle-rear-spine-proximal-v1.FCStd), [here](../../../design/appearance-v1/ankle-rear-spine-proximal-v1.step), and [here](../../../design/appearance-v1/ankle-rear-spine-proximal-validation-v1.json). The input dimensions are recorded in the [candidate spec](../../../design/appearance-v1/ankle-rear-spine-proximal-candidate-v1.json).

| Part or check | Native result | Interpretation |
| --- | ---: | --- |
| Rear spine | 240.5 mm³ outside reference; nearest face distance0mm | The 24 mm section clips the exterior slightly; refine its shape/location. |
| Lower motor rear plate | 0 outside; 1.03 mm nearest face gap | Too little margin for an exterior wall or tolerance; also has0.10 mm³ overlap with the old ankle-motor reference. |
| Upper motor rear plate | 4,843.1 mm³ outside reference | Not packageable in this location. |
| Proximal bridge | 0 outside; 7.69 mm nearest face gap | Fits the analysis envelope and overlaps the unchanged R4 output arm by211.2 mm³. |
| Fused spine/plates/bridge | Valid single solid; 5,083.6 mm³ outside reference | Geometric continuity does not establish a bolted or strength-qualified load path. |
| Motor-to-candidate structure | 0 positive-volume overlap; rear plate-to-case distance0mm at the intended datum | Geometric contact only; fasteners are not modeled. |

The study preserves R4 geometry, not a complete revised load path: it does not relocate or validate the four M8 sleeve joints and does not replace the colliding central tube or ankle carrier. The r218 upper motor remains outside the body by7,178.7 mm³ and overlaps the knee output arm by5,912.1 mm³. Those exterior and knee conflicts remain release blockers for this layout. The rear plates also use a project-reserved 3.4 mm hole clearance; thread engagement, screw length, preload, motor reaction torque and plate strength are unresolved. The study does not authorize simulation or training.

## Follow-up gate

Refine the spine and motor rear plates until the actual source envelope provides usable wall and clearance margins, then revise the central tube, four M8 sleeve interfaces, and lower carrier around the two motor cases. Preserve the R4 knee bearing/hub/output datums and verify the revised connection through sampled ankle motion. Only after geometry fits should the new load path receive section, bolt-edge, stress, fatigue, service, mass and inertia checks. A clear package screen alone would not qualify strength, fatigue, motor temperature, bearing life, or simulation-to-reality transfer.

## Rod-end pin section screen

The current AM-4 and HXAM-4T rod ends both specify a nominal ¼-inch bore. The first section screen uses a 6.33 mm pin diameter and the saved fork spans and linkage force cases. The highest case applies 1.291 kN to the lower rod. With ideal supports at the foot-clevis cheek centers, the pin sees 20.5 MPa average double shear and 168 to 265 MPa idealized bending, depending on the load distribution across the ball. The wider foot clevis governs this screen. The next geometry needs the pin shoulders, spacers and axial retainer, with any retaining groove outside the loaded cheek span. Fit, fatigue, material condition, impact and service access remain open. [Aurora rod-end catalogue](https://www.aurorabearing.com/wp-content/uploads/2024/02/DES16907_319_Catalog_Updates_HighRes.pdf) · [Rotor Clip quarter-inch external ring](https://www.rotorclip.com/product/sh-25/) · [Load and geometry inputs](../../../design/appearance-v1/ankle-pin-static-screen.json).

```powershell
.venv/Scripts/python.exe tools/engineering/screen_ankle_pin_loads.py
```

The first pin-stack CAD sweep tried both directions at each crank and foot clevis. Both orientations of the lower crank pin contact the shank shell. The negative-X ring orientation limits the interference to the pin head in 17 of 81 left-ankle poses. The other three joints have zero detected contacts in either orientation. The revised wall cuts a local rounded relief behind the pin head and preserves the service collar. [First-fit witness report](../../../design/appearance-v1/ankle-pin-installation-validation.json) · [Editable relief](../../../design/appearance-v1/shank_pin_relief.FCStd).

The revised sweep passes all 81 local samples on each ankle with four selected pin stacks present together. The right-side check uses the installed right shank, ankle cross and foot solids and reflects the moving transmission geometry. The installed shell walls obstruct all eight neutral axial pin extraction paths. Removing the respective wall clears the sampled paths with the ring and washer assumed removed. Retaining-ring tool access, combined leg motion and material qualification remain open. [Native pin trial](../../../design/appearance-v1/ankle_pin_relief_installation_trial.FCStd) · [Bilateral installation checks](../../../design/appearance-v1/ankle-pin-relief-installation-validation.json).

The shank now splits into a removable front panel and a retained rear wall, with a 0.8 mm seam. Each front panel clears 33 samples over 120 mm of forward travel with both legs and all selected pins installed. After the panel is out, all four crank pins clear their 45 mm axial paths while the rear walls stay in place. The twin uses the same split solids and their recomputed mass properties. Fasteners and panel retention remain open. [Editable shank panels](../../../design/appearance-v1/front_shank_service_panels.FCStd) · [Panel and pin withdrawal checks](../../../design/appearance-v1/ankle-pin-withdrawal-validation.json).

The four existing foot panels also clear their sampled 120 mm withdrawal paths with the installed pin stacks and transmission geometry. Outer panels withdraw in neutral. Inner panels require supporting the opposite leg at 8° of outward hip roll. After both local panels are off, each foot pin clears its sampled 45 mm path with its ring and washer removed. The diagnostic twin uses the split meshes and replaces the original complete foot shell mass with the four CAD-derived part masses. The check assumes access to the ring and washer. It excludes the tool, fixture, panel retention and operator space. [Split foot CAD](../../../design/appearance-v1/foot_shell_service_split.FCStd) · [Installed foot service results](../../../design/appearance-v1/installed-foot-service-validation.json).

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_shank_pin_relief.FCMacro *> tmp/build-shank-pin-relief.log
& $cad tools/cad/check_ankle_pin_installation.FCMacro *> tmp/check-ankle-pin-bilateral.log
& $cad tools/cad/check_ankle_pin_withdrawal.FCMacro *> tmp/check-ankle-pin-withdrawal.log
& $cad tools/cad/check_installed_foot_service.FCMacro *> tmp/installed-foot-service.log
```
