# Source skin through knee and elbow motion

The [candidate-axis screen](../../../design/appearance-v1/cassette-source-seam-travel.json) registers the existing left skin meshes to the neutral source exterior and rotates each distal mesh about its current metal cassette axis. It measures corresponding seam point separation and checks open triangular surfaces for crossings at the sampled poses. It does not use the inherited animation joints.

- **Knee:** 127.50 mm maximum corresponding seam separation at 143.24°. The skin triangles cross beyond the immediate seam in deep flexion.
- **Elbow:** 103.41 mm maximum corresponding seam separation at 140°. The elbow skin also crosses into the neighboring source surface.

Separation is a chord, not textile strain or minimum gaiter length. Mesh intersections exclude coplanar and endpoint-only contacts and do not include shell thickness. The high-angle crossings nevertheless reject simply making the current source split into rigid parts.

Crossing witnesses also bound what a uniform trim could fix. At about 72° knee flexion, cutting less than 42 mm from each end along the neutral limb direction leaves a witnessed crossing. That lower bound reaches 278 mm at the deepest pose. At 90° elbow flexion, the analogous bound is 49 mm. A narrow seam relief alone is therefore not a credible path to deep flexion; use asymmetric inner-profile relief and check the range needed for walking separately from crouching and ground recovery.

The first relief comparison clips both rigid ends with a shallow base cut and a second plane that cuts deeper toward the inside of the bend. It screens 20 parameter combinations per joint. The least-area passing knee candidate among those sampled uses a 12 mm base cut plus 0.5 mm depth per millimetre inward from the hinge line, removing 7.6% of the two source surfaces' area. Its recheck found no proper triangle crossings at 1° intervals through 72°. The elbow candidate uses a 4 mm base plus 1 mm/mm inward, removing 6.3% of source area, with no crossings detected through 90° at the same resolution. Neither candidate includes a wall, cap, hardware or flexible covering. The cut areas are not predicted visible gaps: the cover would fill those regions.

Preserve the neutral contours and palette away from the joint. Replace the overhanging rigid ends with trim lines derived from the cassette sweep, then prototype a removable flexible insert captured by two removable edge collars. Use the tan leg bands to conceal the knee transition, and keep the upper-arm to forearm material transition at the elbow. Compare a pleated skin and a shingled outer shield over an opaque inner gaiter; each must fold or store slack without entering the joint. The neighboring thick limb profiles also need clearance at deep flexion. Changing only the seam won't resolve crossings well beyond it.

[Musashi-W joint-covering skin](https://poyotamu000.github.io/musashiw-joint-covering-skin/) demonstrates fabricated soft pieces around a robot elbow. The [stretchable sleeve study](https://scholarsarchive.byu.edu/facpub/3217/) explicitly models the travel demand over an articulated joint. These are method references; no geometry or material specification was copied and neither qualifies Pokebot's loads or skin. The next gate is an actual trim and cover envelope checked in both CAD and the aligned pose review before selecting material and fasteners.

## Shoulder attachment and routing screen

The left upper-arm wall was sectioned at six Y stations. At each station 48 radial samples check for both the inner and outer wall crossings. Only the 433 mm and 443 mm stations have both crossings at every sample. Reliefs interrupt the more proximal stations, so a continuous clamp there would need its own bridge or a revised shell.

Thirty ruled surfaces were tested using the two continuous stations, three fixed ellipse sizes and five midpoint offsets. Five cleared the represented shoulder hardware across eight sampled yaw and pitch combinations. The smallest offset that cleared was 75 mm with a 110 mm fixed-ring X radius. At the 433 mm station this route required up to 154 mm more anchor-to-anchor chord length than at neutral. The chord change is a travel estimate. A folded cover may take a different path.

Every hardware-clear route crossed the current reference torso or head mesh. The report records intersection bounds for each pose so the torso aperture can be sized against the chosen motion envelope. The ellipses are provisional attachment datums and the surface has zero thickness. A usable design still needs a physical torso opening, an edge collar, finite-thickness clearance and a fold or overlap mechanism.

```powershell
.venv/Scripts/python.exe tools/experiments/screen_shoulder_cover_route.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Route and intersection report](../../../design/appearance-v1/shoulder-cover-route-screen.json).

The first native moving attachment is a 6 mm wide inner collar at the 433 mm station, split into two halves on each arm with a 0.8 mm split gap. The inner and outer collar profiles follow each side's own CAD section. All four solids remain inside the reference envelope. They clear the installed hardware in neutral, with a minimum nominal wall clearance of 0.157 mm. This is a fit trial. The gap needs a tolerance budget, and the cover capture, fasteners, removal path and torso-side anchor still need design.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_shoulder_cover_collars.FCMacro *> tmp/shoulder-cover-collars.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Native collar geometry](../../../design/appearance-v1/shoulder_cover_collars.FCStd) · [Fit and mass properties](../../../design/appearance-v1/shoulder-cover-collar-validation.json).

### Collar service check

The extraction screen puts one arm at −85° shoulder pitch and 10° elbow flexion. It tests both axial directions and a radial withdrawal of each split half, with and without that arm's shell wall. Each straight path is 180 mm long, sampled every 3 mm. A path clears only if every sampled solid intersection is below the volume threshold and the final collar bounding box is separate from the represented obstacles. The future torso exterior, fasteners, hand clearance and tools are outside the model.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/check_shoulder_cover_collar_service.FCMacro *> tmp/shoulder-cover-collar-service.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

All four halves cleared the sampled radial withdrawal with their upper-arm wall removed. With the wall installed, every radial or elbow-ward path hit it at the first 3 mm sample. The rear halves hit their shoulder pitch motor at 120 mm on the shoulder-ward path. The front halves had no positive-volume hit along that path, but their final bounding boxes still overlapped represented geometry, so the screen did not accept it as extraction. The current service sequence therefore depends on making the upper-arm wall removable. The check does not establish that prerequisite.

[Path results and first blocking samples](../../../design/appearance-v1/shoulder-cover-collar-service.json).

### Split upper-arm wall

A 0.8 mm fore/aft seam splits each relieved wall into two native panels. The straight withdrawal checks retain both failures that drove the service sequence. Each rear panel hits its own collar at 5 mm. Moving the rear panel and collar together clears the represented hardware, but both straight panel paths still cross the reference torso. The exterior report compares straight and outward-angled paths and records the first crossing bounds. The CAD report keeps native solid-interference results separate from the visual mesh checks.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_upper_arm_service_panels.FCMacro *> tmp/upper-arm-service-panels.log
.venv/Scripts/python.exe tools/experiments/screen_upper_arm_panel_exterior_service.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Native split walls](../../../design/appearance-v1/upper_arm_service_panels.FCStd) · [Hardware and cassette paths](../../../design/appearance-v1/upper-arm-service-panel-validation.json) · [Reference exterior paths](../../../design/appearance-v1/upper-arm-panel-exterior-service.json).

The sampled sequence clears on both arms when each panel moves with its collar half. Withdraw the front pair at 20° outward from the forward X direction, then withdraw the rear pair at 25° outward from the rearward X direction. Each clears the represented hardware and has no detected proper crossings against the reference head and torso over 180 mm in 5 mm increments. The front panel alone fails the angled path at 5 mm against its collar. The pairs are rigid groups in the check. Their physical retention, cover release and tool access still need design before this can serve as an assembly instruction.

### Finite upper torso and shoulder aperture

The upper torso starts from the same native character envelope as the arm panels. It uses a variable-thickness hollow wall above Z900 mm with bilateral trial apertures. The first fit used the 110 mm cover ellipse and a 5 mm rim allowance. It hit both camera reservations, and every shortlisted cover route crossed its lateral wall. The first-fit artifacts are preserved. The next revision adds openings around the camera reservations and lower lateral relief sized from the recorded crossing bounds.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_upper_torso_shell.FCMacro *> tmp/upper-torso-shell.log
.venv/Scripts/python.exe tools/experiments/screen_upper_torso_shoulder_routes.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[First-fit witnesses](../../../design/appearance-v1/history/upper-torso-first-fit/upper-torso-shoulder-route-validation.json) · [Native upper torso](../../../design/appearance-v1/upper_torso_shell.FCStd) · [Shell fit](../../../design/appearance-v1/upper-torso-shell-validation.json) · [Bilateral cover crossings](../../../design/appearance-v1/upper-torso-shoulder-route-validation.json).

The relieved revision clears the represented installed hardware in neutral, including both camera reservations. The two 110 mm-radius cover candidates now have zero detected crossings against the finite wall across the eight poses per side. The 90 mm-radius candidate still crosses twice. FreeCAD's independent containment subtraction returned an invalid result even though the exported wall itself is a valid solid. The part remains a 2.815 kg packaging trial pending independent containment, moving hardware and service checks. The openings also need captured eye windows and physical shoulder anchors.

A separate reopen check found zero outside points among 3,775 tessellation vertices and triangle centroids at a 0.002 mm classification tolerance. All 19 sampled arm configurations cleared the torso wall against the represented moving hardware, split panels and collars. These results add motion and sampled containment evidence. The original exact subtraction remains unresolved, and cover thickness, mounts and service clearances remain open.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/check_upper_torso_shell_motion.FCMacro *> tmp/upper-torso-shell-motion.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Reopened shell motion and point containment](../../../design/appearance-v1/upper-torso-shell-motion-validation.json).

### Finite shoulder cover envelope

The first thickened cover followed the wall at its moving end and crossed the split panels in all 16 poses. A 4 mm radial stand-off reduced that to eight poses. The selected trial uses a 2 mm radial depth, 4 mm end stand-off, and a guide ring set back 20 mm and lifted 50 mm radially. It reports no proper triangle crossings with the torso, shoulder hardware, arm panels or collars in eight poses per side. The chosen route's longest sampled meridian is about 409 mm and its largest meridian length change is about 173 mm. Those are packaging dimensions. Actual material stretch, folding and anchoring still require design.

```powershell
.venv/Scripts/python.exe tools/experiments/screen_shoulder_cover_finite_envelope.py
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/check_shoulder_cover_native_envelopes.FCMacro *> tmp/shoulder-cover-native-envelopes.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Variant and pose data](../../../design/appearance-v1/shoulder-cover-finite-envelope-validation.json).

FreeCAD reconstructed four valid solids from the selected route, covering neutral and 85° lowered poses on both sides. The solid overlap checks found no intersections with the represented torso, shoulder hardware, split panels or collars. The two pose envelopes differ in volume by about 21%, consistent with the fact that the construction independently routes each pose. A constant-material cover still needs a design that stores the excess length, plus anchor and service hardware.

[Native cover envelopes](../../../design/appearance-v1/shoulder_cover_envelopes.FCStd) · [Solid overlap results](../../../design/appearance-v1/shoulder-cover-native-envelope-validation.json).

### Shoulder cover fold geometry

The finite envelope routes each pose independently. To test whether a cover can use the same material length throughout the sweep, the fold screen fixes each sampled meridian length using the longest observed span for each of two sections. It then stores the extra length in outward folds and checks the thickened geometry against the existing CAD-derived meshes. The run preserves the crossing locations for failed variants. Circumferential strain, crease radii, self-contact, anchor hardware and continuous-motion clearance remain open.

```powershell
.venv/Scripts/python.exe tools/experiments/screen_shoulder_cover_pleats.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Fold geometry and pose results](../../../design/appearance-v1/shoulder-cover-pleat-validation.json).

Six folds per section with the first quarter of the torso-side span kept smooth cleared surrounding geometry in all 16 sampled poses. The same geometry crossed itself in all 16, so it was rejected. Corresponding circumferential edges varied by up to 10.5 mm, with a worst maximum-to-minimum ratio of 1.66. The next cover trial needs to accommodate that circumferential motion as well as the fixed meridian lengths. The prior finite envelope remains the clearance reference.


### Forearm shell walls

The first finite forearm walls intersected the wrist motor reservation at neutral and the upper-arm front panel at 75° and 90° elbow flexion. The revised walls use a local elbow relief and cut the wrist cavity against the installed motor shape expanded by 1 mm. Both solids pass the reference containment check. Native Boolean checks found no overlaps with the represented arm hardware and upper-arm panels in 42 combined elbow and wrist cases across both sides. Wrist cuffs, elbow covers, wall retention and a full-body sweep remain open.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_forearm_shell_walls.FCMacro *> tmp/forearm-shell-walls.log
& $cad tools/cad/check_elbow_caps_coupled.FCMacro *> tmp/check-elbow-coupled.log
.venv/Scripts/python.exe tools/experiments/verify_body_candidate_arm_shell.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[First-fit results](../../../design/appearance-v1/history/forearm-shell-first-fit/forearm-shell-wall-validation.json) · [Editable walls](../../../design/appearance-v1/forearm_shell_walls.FCStd) · [Revised containment and motion](../../../design/appearance-v1/forearm-shell-wall-validation.json).

### Elbow end caps and wraparound guard trials

The saved trials check both elbows in 2.5° increments from 0° to 90°, with the shoulder and wrist in their reference positions. The concentric wraparound bands contact the installed spine, elbow carrier or neighboring shell. A wider pair still interfered. Both early trials and the latest band failures are saved with their contact witnesses.

The motor-side disk has a 30 mm radius. The output-side disk first had a 30 mm radius and clipped the forearm wall by about 2.2 mm³. Reducing it to 27 mm clears the forearm. The four 2 mm thick caps carry curved skirts. The revised motor-side skirt extends to 3 mm from the elbow datum and spans 190°. Its cap-only radial screening of the left motor case rises from 16.8% to 51.3% across 9,540 samples. The output skirt extends 7 mm farther toward the hinge. These improvements leave part of the central seam open. Cap mounts, tolerances and tool access remain open. [Editable elbow trial](../../../design/appearance-v1/elbow_guard_trial.FCStd) · [Local flexion evidence](../../../design/appearance-v1/elbow-guard-trial-validation.json) · [Coupled motion and withdrawal](../../../design/appearance-v1/elbow-cap-coupled-validation.json) · [Radial screening](../../../design/appearance-v1/elbow-cap-screening-validation.json) · [Original skirts](../../../design/appearance-v1/history/elbow-short-skirt/elbow-guard-trial-validation.json).

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_elbow_guards.FCMacro *> tmp/build-elbow-guards.log
& $cad tools/cad/check_elbow_caps_coupled.FCMacro *> tmp/check-elbow-coupled.log
```

In the arm-down pose with a one-piece forearm wall, the motor-side caps first hit the wall at 4 mm of axial withdrawal and the output-side caps at 2 mm. Moving the seam to X −25 mm allowed both halves to withdraw without the front panel catching the wrist motor, as it did at X −35 mm in the left-side trial. The adopted diagnostic split leaves a nominal 0.8 mm seam. Both panels are subsets of the original checked wall and follow the same link.

With both arms supported in the neutral T-pose, the front panel pulls forward and the rear panel pulls backward. Each 80 mm path cleared at 2 mm steps with the companion panel, both caps, torso and represented arm hardware installed. With both same-side panels out, each cap cleared its 60 mm axial path at 2 mm steps. The CAD-derived panels are installed on the corresponding elbow links in the diagnostic twin. Fasteners, hand and tool access, harness routing and actual actuator extraction remain open. [Editable split panels](../../../design/appearance-v1/forearm_service_panels.FCStd) · [Panel and cap path evidence](../../../design/appearance-v1/forearm-service-panel-validation.json).

### Split wrist cuffs

Two removable halves extend each forearm wall over the fixed wrist motor and bearing carrier. The outer surface follows the native character envelope from 865.5 to 907.5 mm along the reference arm. Four bore diameters follow the changes in diameter between the motor case, carrier and output. The 0.8 mm seam runs through the wrist axis so the thicker panels can pull straight off. The four panels pass containment, 52 nominal wrist checks from −60° to +60° against the installed local hardware, and four 80 mm withdrawal paths in neutral.

The first trial used one bore radius along the cuff. The section check found thin segments and gaps near the distal opening. A thicker stepped bore with the old offset seam cleared motion but hit the motor or carrier in seven front-panel withdrawal samples per side. The current centered seam clears those paths. Across 864 rays, the number with a segment under 1 mm fell from 44 to five. The smallest surviving edge segment is still about 0.04 mm at the distal carrier shoulder. Remove the cuffs before the forearm panels during elbow service to reproduce the tested geometry. Final material, retention, minimum wall thickness, visual continuity to the moving hand and the service tool path remain open. [Editable cuffs](../../../design/appearance-v1/wrist_cuffs.FCStd) · [Clearance and withdrawal checks](../../../design/appearance-v1/wrist-cuff-validation.json) · [Radial section evidence](../../../design/appearance-v1/wrist-cuff-section-validation.json) · [First trial](../../../design/appearance-v1/history/wrist-cuff-constant-bore/wrist-cuff-section-validation.json) · [Offset seam interference](../../../design/appearance-v1/history/wrist-cuff-stepped-bore-offset-seam/wrist-cuff-validation.json).

### Pull-off hand shells

Each native hand shell keeps the three-finger outline from the reference envelope and uses a hollow interior with a 0.65 mm box relief around the represented palm frame and wrist output. The shells move with the wrist outputs. Both clear the cuffs and forearm hardware across 25 wrist angles per side, from −60° to +60° in 5° steps. Each also clears 120 mm of outward withdrawal at neutral in 2 mm steps. The hands and cuffs had zero overlaps in 14 sampled coupled arm poses against the represented torso, both arms and elbow caps. The installed diagnostic twin uses the two CAD meshes and their combined 270 g mass allowance.

The fingers are fixed in this revision. Grip actuation, shell retention, thickness and tolerance checks, full-body clearances and hand contact remain open. [Editable hand shells](../../../design/appearance-v1/hand_shells.FCStd) · [Motion and withdrawal evidence](../../../design/appearance-v1/hand-shell-validation.json).

### Shank shell and ankle transmission relief

Each shank wall follows the character envelope from Z184 to Z435 mm. The first fit preserved the silhouette, but the upper ankle pushrod intersected the wall in all 14 cases and its crank intersected in 12. The revised geometry cuts a 1.5 mm clearance allowance around the upper pushrod at neutral and the six planted targets. A local cut at the crank comes from the interference bounds. The wall still needs retention and a cover over the moving linkage openings.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_shank_shell_walls.FCMacro *> tmp/shank-shell-walls.log
```

[First-fit results](../../../design/appearance-v1/history/shank-shell-first-fit/shank-shell-wall-validation.json) · [Editable shank walls](../../../design/appearance-v1/shank_shell_walls.FCStd) · [Motion and containment report](../../../design/appearance-v1/shank-shell-wall-validation.json).

Both revised walls passed native envelope containment and all 14 sampled hardware checks. The reliefs removed about 1.65% of each wall by volume. Their CAD-derived mass adds 0.607 kg to the diagnostic MuJoCo model. The revised 31.328 kg model passed the two-second stand and both 10 N push checks with 12.2 mm maximum root excursion and 1.40 mm maximum linkage closure error. The shell meshes are visual in MuJoCo and the added inertias are active.

### Thigh shell walls

The thigh trial retains the character envelope from Z512 to Z775 mm, trims the inner edges at 16 mm from the centerline, and leaves open ends at the hip and knee. The CAD check moves both thighs and the installed leg hardware together through neutral and the six planted targets. It checks the two thigh walls against each other, the adjacent shank walls, and represented leg and core hardware.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_thigh_shell_walls.FCMacro *> tmp/thigh-shell-walls.log
```

[Editable thigh walls](../../../design/appearance-v1/thigh_shell_walls.FCStd) · [Thigh motion and containment](../../../design/appearance-v1/thigh-shell-wall-validation.json).

The two thigh walls passed reference containment and all 14 side-and-pose checks. Their combined 1.014 kg raises the diagnostic MuJoCo model to 32.342 kg. It passed the standing and two push checks with 12.5 mm peak root excursion and 1.415 mm maximum linkage closure error. The meshes are visual in MuJoCo and their CAD inertias are active. Wall retention, moving covers, combined exterior checks and self-contact remain open.

### Knee guard fit trials

The thigh and shank trim planes leave a 77 mm knee band. Each guard trial uses four separate 2 mm thick curved pieces per knee. The upper pair follows the thigh, the lower pair follows the shank, and the nested surfaces have a 1 mm rear and 2 mm front nominal radial gap. The first trial rubs the shank wall at 35° and opens at the front above 42°. The longer, recessed revision overlaps through 75° but clips the fixed bearing carrier near neutral and the shank bridge in deep flexion. The third version narrows the front lower guard and trims the rear upper angle. Its remaining bridge contact at 75° identifies the outboard edge of the rear upper guard.

The fourth version narrows the rear upper guard from 70 mm to 60 mm. It passes 80 of 88 bilateral checks with front and rear angular overlap and no detected positive-volume intersection. These include neutral, the six planted poses, and sampled flexion through 80° at 2.5° intervals. At 82.5° the rear angular overlap is lost. At 85° the rear lower guard also touches the fixed bearing carrier. The four pairs together weigh 59 g using the provisional 990 kg/m³ density.

The first pose render exposed the side faces of the knee hardware. The revised render includes 2 mm thick side shields, with a 57 mm radius on the medial side and 54 mm on the lateral side. All four solid shields clear the represented knee hardware, bands, thigh and shank walls in local CAD. The shields are concentric with the flexion axis, so the volume of any intersection with the checked rotating shapes is invariant under knee flexion.

Straight withdrawal of each one-piece shield intersects both leg walls. The three-piece alternative adds two 0.4 mm horizontal seams. In neutral, the center piece comes out along the knee axis. Each remaining rim slides 24 mm toward the opening and then withdraws along the same axis. All twelve axial sweeps clear, as do the eight rim slides sampled at 0.5 mm intervals. Latches, hand clearance, the appearance of the seam in the finished shell, manufacturing allowances and combined-pose checks remain open. The current trial stays outside the dynamic simulation model.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_knee_guards.FCMacro *> tmp/build-knee-guards.log
& $cad tools/cad/build_knee_side_shields.FCMacro *> tmp/build-knee-side-shields.log
& $cad tools/cad/export_knee_guard_review.FCMacro *> tmp/export-knee-guard-review.log
.venv/Scripts/python.exe tools/experiments/render_knee_guard_review.py
```

[Initial trial](../../../design/appearance-v1/knee-guard-trial-validation.json) · [Recessed trial](../../../design/appearance-v1/knee-guard-recessed-trial-validation.json) · [Relieved trial](../../../design/appearance-v1/knee-guard-relieved-trial-validation.json) · [Fourth trial and detailed results](../../../design/appearance-v1/knee-guard-narrow-rear-trial-validation.json) · [Editable guard CAD](../../../design/appearance-v1/knee_guard_narrow_rear_trial.FCStd) · [Split shield CAD](../../../design/appearance-v1/split_knee_side_shields.FCStd) · [Shield checks](../../../design/appearance-v1/knee-side-shield-validation.json) · [CAD-derived pose review](../assets/knee-guard-motion-review.png).

### Split knee shield mounting

Each split shield gets a thigh-side rail with three crossbars. Two countersunk fastener envelopes locate each removable slice. The medial rail runs forward of the knee center and is 1.1 mm thick to clear the motor. The lateral rail runs behind the knee center. Its 3 mm and 2 mm square-corner variants both caught the shank wall at 25°. Shortening the lower end by 3 mm clears that corner. Moving the lateral screw locations toward the center also leaves at least 2.76 mm of nominal material between the countersinks and the outer panel edge.

The revised CAD has no detected intersections in 132 local rail poses. The lateral rail has 1.86 mm of nominal shank-wall clearance at the previous 25° witness. All 24 straight neutral driver paths clear. The rails have nominal seats cut into the thigh walls, and the medial screw has only 1 mm of modeled thread engagement. The rail-to-shell attachment, thread retention, tolerances and tool-handle clearance still need verification. The modeled heads and shafts are geometry reservations. [Fastener reference](https://www.aspenfasteners.com/m2-0-4-x-3mm-din-7991-iso-10642-metric-flat-head-hex-drive-stainless-steel-a2-stainless-steel/).

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_knee_shield_mounts.FCMacro *> tmp/build-knee-shield-mounts.log
```

[Editable mount CAD](../../../design/appearance-v1/knee_shield_mount_trial.FCStd) · [Revised mount evidence](../../../design/appearance-v1/knee-shield-mount-trial-validation.json) · [3 mm trial](../../../design/appearance-v1/history/knee-shield-mount-3mm-lateral/knee-shield-mount-trial-validation.json) · [Square-corner trial](../../../design/appearance-v1/history/knee-shield-mount-2mm-square-corner/knee-shield-mount-trial-validation.json).

### Thigh shell and knee motor service

The sagittal split at X −50 mm gives each thigh a front and rear panel with a 0.8 mm seam. Each panel withdraws 160 mm with its rail after the split knee shields and their screws are removed. The front upper guard must follow its panel. Leaving it in place catches the medial rail at 6 mm on both sides. All four revised withdrawal paths pass the sampled neutral check, with 1 mm steps through the first 20 mm and 5 mm steps thereafter.

With the thigh panels out, the integrated R4 hub and bearing clear their sampled 80 mm withdrawal paths on both sides. The original factory motor path then intersects the shank shell from 28 to 86 mm of inboard travel. The shank wall is the only detected obstacle in that stage.

The revised shank leaves a retained wall below Z422 mm and a two-piece upper collar. After the thigh covers are off, the front collar and its lower guard withdraw forward, then the rear collar and its lower guard withdraw rearward. Both 120 mm paths clear on each leg. The motor then has 4 mm of vertical separation from the retained wall throughout inboard travel. The earlier 121 samples cover the unchanged hardware and retain the original interference witnesses. A coarse FreeCAD bound included the untrimmed domain of a curved face and reached Z430 mm. The optimal bound of the trimmed solid is Z422 mm. Rail, collar and guard attachment details and full tool access remain open.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_thigh_service_panels.FCMacro *> tmp/build-thigh-service-panels.log
& $cad tools/cad/build_shank_service_collars.FCMacro *> tmp/build-shank-service-collars.log
```

[Editable split thighs](../../../design/appearance-v1/thigh_service_panels.FCStd) · [Withdrawal sequence and R4 interference witnesses](../../../design/appearance-v1/thigh-service-panel-validation.json) · [Editable shank collars](../../../design/appearance-v1/shank_service_collars.FCStd) · [Revised service check](../../../design/appearance-v1/shank-service-collar-validation.json).

Two printed bridges now connect each upper shank collar to its lower knee guard. All four assemblies are single CAD solids. Added material clears 132 local knee-flexion samples and the previously checked collar withdrawal samples. The revised MuJoCo meshes and inertias use the four integral parts. Collar-to-shank fasteners, material strength and manufacturing tolerance remain open. [Integral collars](../../../design/appearance-v1/shank_guard_bridge_trial.FCStd) · [Motion and service evidence](../../../design/appearance-v1/shank-guard-bridge-validation.json).

```powershell
& $cad tools/cad/build_shank_guard_bridges.FCMacro *> tmp/build-shank-guard-bridges.log
```

### Lower torso and hip clearance

The lower torso is a 0.474 kg PA12 allowance derived from the same exterior and cavity datum as the upper torso. It ends 0.6 mm below the upper torso seam. Its first front edge reached down to Z780 mm and intersected both thigh walls in all seven non-neutral cases. The highest overlap reached Z818.1 mm. The revised front edge sits at Z825 mm and tapers into the deeper rear wall between X −50 and +10 mm. The revised wall is inside the exact reference solid and passes the eight neutral and planted pose checks against the represented parts. The moving ankle transmissions appear in the neutral check only. Lower-wall retention, the service split and the motion cover across the hip remain open.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_lower_torso_shell.FCMacro *> tmp/build-lower-torso-shell.log
```

[Editable lower torso](../../../design/appearance-v1/lower_torso_shell.FCStd) · [Revised motion and containment evidence](../../../design/appearance-v1/lower-torso-shell-validation.json) · [First-fit failures](../../../design/appearance-v1/history/lower-torso-first-fit/lower-torso-shell-validation.json).
