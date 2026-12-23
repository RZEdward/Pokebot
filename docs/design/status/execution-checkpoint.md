# Pokebot design and simulation checkpoint

**Integrated hand drive packaging and forearm service.**
The standing fit now registers all eight X330 output-side package envelopes
in the current body. Each side uses the same supplier geometry with a proper
rotation. The three palm envelopes independently match the saved guides.
The shared convergence drive follows the elbow. All eight packages clear the
73 declared wrist, forearm and hand solids per side, with no mutual overlaps.
The closest represented material is 2.08 mm from each middle palm drive.
The convergence drives are 2.43 mm and 2.47 mm from the front wraps.
The standing review body now contains 56 drive-related solids, consisting
of the verified case and connector references and eight conservative envelopes.
FreeCAD reopened all 56 additions and 97 retained crown, cap, hand, yoke and
shield solids. It preserved all six existing appearance buffers. The mass
record places 144 g of XL330 units or 184 g of XC330 units on the relevant
wrist and elbow links. Actual centres of mass and accessory masses remain open.
The body and evidence are under `hand-drive-fit-v1/standing-body-v2/`.

Straight 60 mm convergence-module withdrawal with the rear hatch removed
intersects the fixed front wraps by 227 mm³ on the left and 220 mm³ on the
right, including a 0.5 mm assembly allowance. The revised service screen
keeps the motor orientation fixed and varies the withdrawal direction.
Both sides reject all 169 tested directions against the fixed front wrap.
The grid is finite and does not rule out a path with rotation or a separate
slide. A separate
fit trial moves the rear hatch seams by changing the angular split of the
same grooved, finite forearm profile. That trial checks the 60 mm motor
withdrawal and certifies the entire hatch movement against the represented
standing hardware when it finds a candidate. Its MuJoCo review reuses the
original axial colour texture on the new native surface meshes once a
bilateral fit passes.
The left native model clears the fixed wrap by 1.01 mm over the full
60 mm motor stroke at a 60° hatch half-angle. Its hatch path also clears
the revised front wrap and declared standing hardware. The corresponding
right-side check has its own native geometry and is tracked separately.

The first clamp-on mount fits the existing rectangular forearm spine on
both sides. Its two jaws and idler-side backplate fit at vendor-frame
Y = −32 mm without machining the spine. All four saved solids pass native
readback, with no overlap in the checked standing inventory. The backplate
uses four positions from the X330 case pattern. The clamp fasteners, load
capacity, spool and harness disconnect still need design and verification.
The combined fit tests those jaws together with the revised hatch and motor
withdrawal. The motor reservation includes transverse allowance and begins
at the seated case face, where the support plate intentionally meets it.
The packaged motor has no verified mount, output spool, plug bend allowance
or tendon disconnect. Report and native review files are under
`tmp/whole-body-integration-v2/hand-drive-fit-v1/`.

**Shoulder checks completed during the pause.**
The rim sweep reached the 410-query limit on both sides with unresolved
cells. The sampled pass remains valid within its original scope. The
bilateral rear-strip check completed all 120 variant and pose combinations.
The straight strip intersects material at eight of fifteen poses per side.
Each folded strip intersects at nine. The selected shoulder seam still
needs a closure that accommodates pitch with a separate overlap.

**21 December — yaw-mounted shoulder shields and port review.**
A recessed PA12 fin sits on each existing shoulder rail. Its thin bond
reservation has a verified 96 mm² seating area. The two fins add about
4.0 g total at 930 kg/m³, before coating or bonding material. The motion
report clears 452 declared pairs including 102 native midpoint evaluations.
The minimum clearance bound from the shield and bond to the respective
rotating cap is 4.87 mm. The installed FreeCAD assembly retains both hands
and all six existing display buffers. The MuJoCo display uses the same
shield geometry and stays within 0.000004 mm of the independently posed
native mesh vertices at eight arm configurations per side.

The eight original standing and bent axial views retain two of 2,952
enclosed background pixels after adding the shields and yokes. That
measurement is scoped to the inherited visual skin. The extreme motion
views reveal four inherited blend strips protruding from the solid caps.
Removing those strips and clipping the display to the physical CAD port
exposes a wider opening. The final appearance therefore needs a surround
fitted to the actual port. Fin material, bond durability and service access
remain provisional. See the [shoulder section](whole-body-integration-review.html#shoulder).
Reproduce using `tools/cad/build_yoke_baffle.FCMacro`,
`tools/cad/check_yoke_baffle_motion.FCMacro` and
`tools/experiments/inspect_shoulder_transition.py`. The final standing
assembly is under
`tmp/torso-native-surface/faired-crown-v2/shoulder-baffle-v2/rail-v3/assembly-v1/`.

**21 December — native upper port surround trial.**
The frozen port-seat extraction saves both rim faces and the removed
shell regions. Its volume residual is about 11,009 mm³ across both sides.
Use these shapes for fitting. Mass accounting still needs an independent
reconciliation. The sampled cap map uses 429 orientations per side.
It shows room for PA12 along the existing port perimeter but very little
room near the centre at maximum travel.

A separate native Boolean assembly reclaims about 87 cm³ of curved shell
per side along the top and sides, about 163 g estimated for both uncoated
PA12 parts. Both sides pass saved readback. Their physical port seats provide
about 6,845 mm² per side for future retention, and the checked standing
inventory has zero positive overlap. The 22 cap samples have a minimum gap
of 7.98 mm. The independent continuous cap sweep is in
`tmp/torso-native-surface/faired-crown-v2/port-surround-v1/upper-rim-v1/`.
Check the live worker and durable reports before inferring its result.
Actual CAD meshes in the diagnostic MuJoCo render show a smaller opening
with exposed rigid edges. The rim may support the flexible layer. It needs
moving hardware and service checks and a designed cover before installation.
Reproduce with `tools/cad/fit_shoulder_port_surround.FCMacro`,
`tools/cad/check_shoulder_port_surround_motion.FCMacro` and
`tools/experiments/render_shoulder_port_surround.py`.

The shoulder-cover mass receipt enumerates the baffles, bond envelope and
uninstalled rims separately. Native CAD mass, centres of mass and inertia
for the PA12 solids reconcile into their MuJoCo link frames. The baffles
contribute 4.0 g of bare PA12. The optional rims add about 162.8 g to the
pelvis link. Bond and coating still need material and thickness data.
The estimated contributions have not entered simulator dynamics.
Evidence is at `tmp/torso-native-surface/faired-crown-v2/frozen-shoulder-cover-link-mass.json`.

**21 December — fabric retainer and yoke route.**
The negative-X rim now has a native prototype for a replaceable clamped seam.
The first trial sits on two blind insert bosses and verifies standing fit,
two 80 mm axial driver approaches and a 30 mm rail withdrawal volume on each
side. The revised fit uses the sourced M2 × 6 countersunk screw envelope,
leaving 3.2 mm of nominal insert engagement and 1.5 mm of radial boss wall.
Both revisions reopen successfully. The revised hold-down geometry clears
standing and the declared tool and withdrawal volumes on both sides.
The changed fixture envelope clears the cap by at least 34.29 mm in
the 20 pose samples. The larger parent rim has its own continuous test and
is not covered by that number. The seam clamp is still a separate assembly.

Three measured seam stations per side have about 98–107 mm of travel if fixed
to the pitch cap, and 6–9 mm if terminated on the yaw yoke. The nearest mesh
samples are geometric datums. Two stations share a yoke mesh vertex, so they
do not establish a continuous moving attachment rail. The initial fabric
route uses the distinct endpoints, leaves 2 mm for a future yoke-side plate,
and compares a straight span and three folded alternatives against the real
moving cap and hardware. Inputs, saved variants and progress are in
`tmp/torso-native-surface/faired-crown-v2/port-surround-v1/upper-rim-v1/`.
The fitting tools are `tools/cad/fit_shoulder_cover_clamp.FCMacro`,
`tools/cad/check_shoulder_fabric_route.FCMacro` and
`tools/experiments/measure_shoulder_clamp_spans.py`.

All four finite strip shapes intersect the left cap at pitch 0° and 90°
with yaw −25°. The left trial records overlaps between about 20 and
39.5 mm³ in those two poses. A separate direct and single-waypoint
mesh screen tests 440 detours per side. None clears the sampled cap
through the full range, even allowing the waypoint to change with yaw.
At pitch +90° none clears in any of the tested yaw poses. This rules out
the simple cloth route between those anchors. It does not rule out a
moving overlap or a different yoke-side attachment. The candidate
clamp seat remains useful. Reproduce the mesh screen with
`tools/experiments/find_shoulder_fabric_detour.py`.

The first slip-on yoke clip reads back as valid native solids but overlaps
the rear yoke rail by 9.02 mm³ on each side. The same obstruction prevents
the declared withdrawal. Its sampled cap gap stays above 26 mm. Keep the
rear clamp and archive this clip as a rejected attachment. The FreeCAD
clamp captures show the disassembly order and the view-only fabric edge
reservation. Find the result and captures under `yoke-seam-clip-v1/` and
`removable-clamp-v2/cad-review/` in the upper-rim study.

**20 December — revised crown installed in the standing assembly.**
The rebuilt finite core reuses the current service and shoulder tools with a
separate CAD Boolean branch. It passes the nominal 3.0 mm minimum curved wall
check, with zero cavity escape above the base and 65 retained components
matching their original saved geometry. The full standing FreeCAD assembly
now carries that shell and the matching brown appearance mesh. Save and reopen
checks cover the new shell, both 44-part hand mechanisms, and all six display
buffers. An independent comparison reads the final saved CAD and the compiled
MuJoCo standing pose. All 23,845 brown appearance vertices and 45,452 triangles
match within the stored coordinate precision, with matching normals and UVs.
The shell branch remains editable in its linked component file.
At the candidate PA12 density of 930 kg/m³, the installed bare shell estimate
changes from 2.5005 kg to 2.4881 kg. The native report also records both
centres of mass and inertia tensors. This estimate leaves coating and
installation allowances to the mass ledger.

The [whole-body review](whole-body-integration-review.html) links the
standing assembly, shell source, four FreeCAD captures, eight current simulator
views and evidence. The first FreeCAD capture revealed grey parts. The GUI save
now explicitly sets the brown, white and black materials on the feet, claws,
shoulder caps and masks. FreeCAD reopened those 14 native shapes and preserved
all six display buffers. The position, face, UV and normal comparison also
passes against the final coloured assembly.
The earlier shoulder motion study applies to the prior core configuration.
Repeat the affected clearance checks against the installed revision. All
training gates remain open.

**20 December — recessed rear shoulder relief ruled out in the sampled views.**
The rounded local cut around the negative-X cap interference clears all
19 native samples on each side, including nine points near the witness.
The cut leaves 2.8–2.9% of the rear insert, which covers zero of the original
opening pixels in the four checked standing and bent rear views. This fails
the coverage requirement. Evidence lives in
`tmp/whole-body-integration-v2/local-fabric-insert-v2/rear-relief-v1/`.

**14 December — crown curvature revised in native CAD.**
The satin highlight band tracks a peak in the existing loft's longitudinal
second derivative around Z1260 mm. The second trial fits the XY control
rows while preserving knot values, heights and the top and bottom controls.
Its nonzero support is confined to Z1219.94–1333.79 mm. The sampled
second-derivative peak drops from 0.03827 to 0.01314 per mm in the
Z1244–1272 mm band, while the sampled control-ring displacement envelope
stays below 2.387 mm. The first trial extended low enough to move
source-weighted face geometry outside the native registration threshold,
so the preview rejected it and the second trial narrows the lower boundary.
The saved occupied shape is one valid native solid. FreeCAD reopens its
B-spline poles and knots at the saved values. The matched MuJoCo preview
updates 10,518 crown skin vertices and checks all 21,238 affected triangles
for collapse or winding reversal. Joint, mass, actuator and contact arrays
are unchanged. An independent FreeCAD distance check compares 120 source
skin vertices before render inflation with the reopened native solid. The
maximum discrepancy is 0.0000032 mm across 12 angular bins and 10 height bands,
an alignment residual from the coordinate data. Both finish-comparison GLBs
pass Khronos validation with zero errors and warnings.
The [whole-body review](whole-body-integration-review.html)
shows the two crown versions under identical lighting and finish.

Rebuild with `tools/experiments/prepare_crown_fairing.py` and
`tools/cad/build_unified_core_study.FCMacro` with
`POKEBOT_CORE_STUDY=faired-crown-v2` in a fresh output directory.
Use `export_body_finish_scene.py --review-report` with the new
`review-report.json` and `--match-eye-surround` to make the matched render.
The working output is `tmp/torso-native-surface/faired-crown-v2/`.

**14 December — integrated body finish comparison.**
The new studio uses the current integrated MuJoCo exterior, including the
revised shoulder caps. The exporter now preserves the constant brown texture
on arms without source UV coordinates, converts authored pigment factors for
the glTF renderer, and uses the torso coating on the separate brown eye
surround in the comparison. The two GLBs pass Khronos validation with zero
errors and warnings. The renderer returns its completed canvas and checks
both halves for visible subject pixels. All three views were inspected.
The finish comparison improves the earlier arm, foot and eye-surround
colour mismatch. Highlight bands on the crown and shoulders and the edges
around the eyes remain visible. The existing CAD/MuJoCo materials and
manufacturing finish have not been changed. Reproduce in a fresh pair of
output directories. The indexed outputs are under `tmp/integrated-body-pbr-studio-v3/`.

```powershell
.venv/Scripts/python.exe tools/experiments/export_body_finish_scene.py --integrated --match-eye-surround --output tmp/integrated-body-pbr-review-rebuild
$chrome = "$env:ProgramFiles/Google/Chrome/Application/chrome.exe"
.venv/Scripts/python.exe tools/experiments/capture_body_finish_studio.py --chrome $chrome --three tmp/three-r180/node_modules/three --scene tmp/integrated-body-pbr-review-rebuild --output tmp/integrated-body-pbr-studio-rebuild
```

**14 December — bilateral hands installed in the standing FreeCAD candidate.**
The reflected right hand datum matches the actual pre-existing right wrist
with zero quantized vertex discrepancy at the 0.00001 mm comparison precision.
The right trial clears 32 standing arm and shell solids, using bounding boxes
and six native overlap Booleans. Both 44-part packages save and reopen in
the assembled body. Six display buffers are unchanged and the two superseded
palm frames are hidden and explicitly excluded from the assembly inventory.
The palm drive volumes on both sides reserve space for purchased devices.
They do not establish right-side mounting orientation or connector exit,
and the shared convergence drive, transmission, exterior and motion are open.
Use `tools/cad/build_integrated_standing_hands.FCMacro` and the
[whole-body review](whole-body-integration-review.html) for the native assembly
and frozen checks.

**14 December — physical left hand and moving shoulder insert screen.**
The [whole-body integration review](whole-body-integration-review.html) collects
the current CAD, MuJoCo poses, scripted finger clip and engineering checks.
In FreeCAD the 44-part left hand registers to the installed wrist with the
same saved geometry at the interface. None of the 44 parts overlaps the
32 checked standing arm and forearm parts after removing the obsolete palm
from the screen. The fitted hand and the installed wrist save and reopen
with 45 matching shapes. The first run stopped on a compound centre-of-mass
property. V2 computes the volume-weighted centre from each solid and passed.
Use `tools/cad/fit_integrated_left_hand.FCMacro`; the report and native wrist
fit are in `tmp/whole-body-integration-v2/left-hand-native-fit-v2/`.
The right hand, forearm spread drive, transmission and outer covers remain open.

The +10 mm shoulder inserts cover the entire positive-X aperture in the
two tested MuJoCo poses and do not intersect either native cap in the 11
sampled positions. The shown +14 mm alternative has the same visible
coverage but grazes the caps at +90° pitch and +25° yaw. On the negative-X
side, the −92 mm inserts close both apertures in the shown views and
intersect the caps by 39.7 and 37.6 mm³ at +90° pitch and −25° yaw. The
samples support the deeper positive-X placement and a change to the rear
attachment or footprint. Deformation, attachments and continuous motion
remain unverified. Reproduce with
`tools/experiments/render_local_shoulder_insert.py` and
`tools/cad/check_local_shoulder_insert_motion.FCMacro`.

**14 December — aperture-sized shoulder insert fit.**
The current full-body MuJoCo preview measures enclosed background pixels
at both shoulder seams in standing and bent views. Their perspective union
produces twelve finite 1.2 mm guide envelopes at measured recess depths.
The native fit screen checks 226 integrated standing solids. Both rear
sides have two zero-overlap planes each (X −114 and −92 mm). All tested
front planes have a witness; the deepest, at X +20 mm, intersects the
left and right brackets by about 0.02 and 0.03 mm³ respectively.
No front insert is accepted. Evidence and native geometry are in
`tmp/whole-body-integration-v2/local-fabric-insert-v1/`. Positive standing
results do not yet certify bent clearance or a replaceable attachment.

**14 December — finger motion on the whole-body review.**
Both existing three-finger chains are now attached to the current
MuJoCo appearance model, with 16 additional display hinges. The wrist
weights use exact matching surface positions. Both display skin layers
preserve their original geometry, UVs, material and no-curl positions
in the two tested body poses. The open and curled views are in
`tmp/whole-body-integration-v2/hand-display-v1/`. The driving code is
`tools/experiments/integrate_hand_display_kinematics.py`. This kinematic
preview still uses noncontact proxies. Separate physical hand packaging,
drive coupling, rigid/soft covers and grasp validation remain open.

The [remaining work plan](remaining-work-plan.html) defines the four-active-day
whole-body review, research references, design decisions, freeze criteria and
initial training deliverables. It preserves the existing goal and distinguishes
active work, machine runtime and external dependencies.

**14 December — bounded rigid shoulder fit trial closed.**
Trimming the 77 mm nested shrouds around the 224 declared standing hardware
parts leaves only 11.5–11.6% of the original front patches and 2.7% of each
rear patch as the largest connected pieces. The matched standing and bent
front captures show zero visible guard pixels. At the rear the guard appears
beside the opening, which remains exposed. The rigid shroud trial is rejected
and the local fabric insert moves forward. Native CAD and four comparisons
are under `tmp/whole-body-integration-v2/local-rigid-guard-v1/`.

**14 December — shoulder gaiter architecture selected for fit.**
All five rigid contour recess choices per side overlap the actual carrier
or docking bracket at standing. The failed proxy shapes are archived.
The next fitting uses a replaceable recessed textile gusset with controlled
fold allowance and capture edges hidden under the original PA12 panels.
The design borrows a compliant shoulder and local removable sleeve from
published humanoid and industrial-robot precedent. Sources, outline and
fit checks are in
`design/character-exterior/studies/surface-refinement/smooth-upper-arms/shoulder-gaiter-direction.json`.

**14 December — shoulder boot fit study and first complete core sweep.**
The left cap completed all of the requested pitch/yaw range against the
actual R205 inner torso shell at the nominal 3 mm gap. The result uses 451
native queries. The right-side run is still active. This pair excludes
new boots, brackets, cables and tolerance.

The new boot study uses the saved pre-cut cap and its own native cutter
to construct a guide contour, then screens independent recessed copies
against the actual standing cap, core, bracket, and carrier. Strict
subtraction-volume reconciliation failed on the tight spline decomposition
and the failed report is kept. The current trial records material-balance
deviation and treats the guide as a fit proxy, with no exact removed-volume,
elastomer wall, attachment or motion qualification. Reproduce using
`tools/cad/build_integrated_shoulder_boot_guides.FCMacro`; the current
trial directory is `tmp/whole-body-integration-v2/shoulder-boot-guides-v3/`.

**14 December — integrated standing body saved and reopened.**
The V2 standing FreeCAD candidate combines the recentered shoulder mechanisms,
relocated spines, native caps, ported inner core, and crossmember with central
clamp and retained nut plates in one copy of the whole body. FreeCAD
readback passed for 226 changed solids and both standing display buffers.
The first attempt rejected a small geometry change after recomputing the
copied left cap feature. V2 keeps the editable graphs as hidden candidates
and uses the exact saved source shape for each visible installed cap.
The GUI package has been preserved but its visual appearance has yet to be
inspected in the reopened FreeCAD GUI. Hands, joint covers, assembly-level
clearance, and physics reconciliation remain open. The two wrist and
three-finger frame sets are also mapped into both current review poses.
See `tmp/whole-body-integration-v2/frozen-native-assembly-report.json`
and `frozen-hand-frame-placement.json` in the same directory.

**14 December — both native cap meshes export and render.**
The v11 Netgen export passes on both actual cap solids. Minimum analytic
normal-to-triangle alignment is 0.9759 left and 0.9576 right. The subsequent
MuJoCo display trial passes four source-to-compiled registrations and
produces ten views. Inspection confirms that root openings, torso-to-cap
transitions and cuff seams remain visible even with the revised normals.
The trial does not supersede the saved complete body.
See `tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/recentred-analytic-appearance-v1/`.

The inverse continuous ear check completed its 128-query budget per side.
Each side has 61 clear cells and seven unresolved cells, with no failing
pose reported. The complete range remains unverified.

**14 December — portable material review scenes.**
The existing V4 standing and bent display geometry now exports as standalone
glTF binary files with the source colour textures embedded. Each scene contains
26 visible exterior and optical components. The satin preview assigns
metallic and roughness values only to the chosen shell materials and keeps
the eye and mask materials separate. The Khronos validator 2.0.0-dev.3.10
reported zero errors and zero warnings for both files. Rendered colour
transfer and finish are still to be reviewed in a PBR renderer; these are
static finish previews, not editable CAD, live simulation or coating evidence.
See `tmp/body-v4-pbr-review-v1/`. Reproduce the export with
`tools/experiments/export_body_finish_scene.py --output <fresh-directory>`.

**14 December — neutral satin highlight trial.**
A controlled MuJoCo comparison used the saved V4 body, the same cameras and
poses, and six selected exterior materials. Only their highlight strength and
width changed. Base textures and RGBA, skin and mesh positions and faces,
and the checked dynamics arrays stayed byte-identical. The eye and mask
materials were excluded. The standing and bent images show a small change
concentrated in the feet, while the torso close-up has no channel change
above one 8-bit count. This preview does not demonstrate the chosen metallic
appearance and was not adopted. The captures and inspection are under
`tmp/body-v4-pa12-satin-review-v1/`; reproduce with
`tools/experiments/render_pa12_satin_review.py`.

**14 December — vertex projection and continuous ear clearance.**
The v10 Netgen cap run recovered the previous face-0 tip and advanced to
face 1. There the closest native feature is a vertex, 0.00003087 mm from
the mesh node, and the kernel supplies no UV coordinates for it.
V11 uses native trim endpoint parameters and verifies them against the
independent closest point, preserving the existing deviation and winding
checks. The six primitive controls pass. The full mesh run remains pending
in `tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/analytic-normals-v11-netgen/`.

The continuous ear check now uses inverse relative motion. For an ordered
pitch-then-yaw cap rotation, it checks the ear against the neutral cap
with negative yaw followed by negative pitch. Rigid separation is invariant
under this transformation, and the native bounding radius of the ear is
about 87.7 mm versus 268.2 mm for the cap, reducing the displacement
bound used in subdivisions. Durable checkpoints preserve unresolved cells.
See `tmp/chassis/shoulder-docking-ears-v1/cap-clearance-v3-continuous/report.json`.

**14 December — cap tip boundary diagnostic.**
The rejected left-cap point sits on a collapsed edge of a B-spline face.
Near that point the native trim classifier excludes intermediate parameter
paths at the finest samples, while both actual trim-side edges still
classify on the face and return distinct physical approaches. The native
normals along those edge paths converge toward the exact tip normal.
See `tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/frozen-singular-face-diagnostic-v2.json`.
The updated exporter includes the collapsed edge endpoints as candidate
seeds and still requires the same geometric coincidence, trim,
normal-agreement and winding checks. The full bilateral trial is
`analytic-normals-v10-netgen/` in the same study tree.
The updated verifier recovered the original independently located problem
node in isolation: three approaches agreed within 3.14e-5 normal-vector
distance, and the exact boundary normal differed from the sampled limit by
8.28e-6. See `frozen-singular-face-diagnostic-v3.json` in the same directory.
The bilateral mesh must still pass all vertices and triangles.

The docking-ear pose grid finished. All 24 declared combinations
(four pitch angles by three yaw angles per side) meet the nominal 3 mm
cap-to-added-ear threshold. This does not close the continuous domain or
check the rest of the fixed mounting hardware. See
`tmp/chassis/shoulder-docking-ears-v1/cap-clearance-v2/frozen-report.json`.

**14 December — staggered retention passes standing clearance.**
The two revised nut plates and four rivet envelopes pass all 2,508
non-mating standing checks at 0.25 mm and all 18 declared mate overlap
checks. This is nominal installed geometry, with separate open requirements
for thread strength, torque restraint, tool access and bench replacement.
See `tmp/chassis/shoulder-crossmember-v1/nut-plates-v3-staggered/standing-v1/frozen-report.json`.

The radial cap test found minimum cap radii of about 80.74 mm and a
conservative upper bound of 82.66 mm for each added carrier ear, so the
simple all-rotation bound cannot prove clearance. It does not establish
a collision. The checked pose grid is running in
`tmp/chassis/shoulder-docking-ears-v1/cap-clearance-v2/`.

The v8 visual trial rejected a near-singular UV on the first left cap face
because the approach directions were indistinguishable there. Native
inspection located the exact boundary 4.58e-7 mm away, where the kernel
defines a normal. V9 permits coincident exact-boundary recovery only when
the native normal agrees with multiple converging physical approaches and
the mesh-node tolerance remains satisfied. The trial still enforces the
original vertex and triangle requirements. V9 passed all six primitive
controls but rejected the real left cap again because it could not verify
the boundary normal from distinct converging approaches. The frozen v9
failure and standalone native-face diagnostic are under the same
`medial-access-v3-end-minus5/` tree. The review model remains unchanged.

**14 December — singular display normal control.**
The exporter can now accept a sampled normal limit at an otherwise undefined
native point only if multiple physically distinct approaches converge and
agree. It also checks separated parameter values on collapsed surface edges
so a sharp apex cannot pass solely because all probes arrive from one
direction. Six Netgen controls pass, including a smooth sphere pole
accepted and a sharp cone tip rejected. Node positions, triangle indices,
projection threshold and per-triangle alignment rules remain intact.
The bilateral cap trial is
`tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/analytic-normals-v8-netgen/`;
no cap export has been adopted. The revised staggered nut plate geometry
also rebuilt successfully and is in standing validation.

**14 December — analytic shoulder normals and retained hardware review.**
The native mesh verifier now attempts bounded UV refinement only when the
kernel's initial parameters fail to reproduce its independently returned
closest point. The same position, node-deviation and triangle-winding
thresholds still apply. Four Netgen primitive controls passed. The full cap
trial progressed beyond the former UV rejection and then stopped on the left
cap where FreeCAD reported an undefined face normal. It did not produce an
accepted mesh. The failure is frozen under
`tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/analytic-normals-v7-netgen/`.

In the retained nut plate standing screen, the left rivet head envelopes
have a 0.2497619 mm separation witness against a 0.25 mm nominal clearance.
The retained variant failed that screen. The new study increases the rivet
axis stagger from 1.6 to 2.5 mm and keeps the threshold unchanged. Its native
build and standing recheck run under
`tmp/chassis/shoulder-crossmember-v1/nut-plates-v3-staggered/`.

**14 December — nut plate retention.**
The first unretained nut plates pass 828 standing component gap checks and
six intentional mate checks. See
`tmp/chassis/shoulder-crossmember-v1/nut-plates-v1/standing-v1/frozen-report.json`.
The follow-on native design adds two separated blind-rivet retainers per
plate to hold position and resist rotation during bolt service. The primary
bolts still supply the structural clamp. The tube has independent rear-wall
bores which preserve the central clamp bores and the original shoulder bolt
axes. Use `tools/cad/build_shoulder_nut_plates.FCMacro` for the retained
variant. The manufacturer reference covers a 7 mm nominal stack with a
2.4 × 10 mm rivet; the upset-side envelope is an estimate. Rivet setting
and removal on the bench, retention torque, corrosion compatibility, exact
thread engagement and the full-body installation route require validation.
Both retained plate bodies and all four rivet envelopes pass the 0.25 mm
fixed-shell screen and reopen as valid solids. The rivet envelopes have zero
material overlap with the tube, plates, each other or the existing sleeves.
The four bores remove 40.86 mm³ from the actual centrally drilled crossmember.
See `tmp/chassis/shoulder-crossmember-v1/nut-plates-v2-retained/frozen-report.json`.
The retained assembly standing scan uses
`POKEBOT_CHECK_RETAINED_SHOULDER_NUT_PLATES=1` with the common standing macro.

**14 December — outer bolt service alternatives.**
All 84 socket corridor checks completed and reproduced the known inner pass
and outer obstruction on each side. Eighteen positions per side pass against
the fixed shell, but no bilateral pair meets the existing 18 mm spacing
criterion. No hole relocation is adopted.
See `tmp/chassis/shoulder-crossmember-v1/socket-relocation-v1/frozen-report.json`.

Editable paired nut plates preserve the two existing axes on each side and
remove the need to turn an outer nut if a plate is positively retained. Both
5 mm plate bodies pass the 0.25 mm fixed inner shell check and have zero
material overlap with the tube. Native readback passes. The existing
thread holes are pilot bores only. The installed clearance screen uses
`POKEBOT_CHECK_SHOULDER_NUT_PLATES=1` with
`tools/cad/check_shoulder_docking_ears.FCMacro`. Retention, anti-rotation,
thread engagement and the complete replacement sequence remain open.
See `tmp/chassis/shoulder-crossmember-v1/nut-plates-v1/frozen-report.json`.

**14 December — assembled shoulder mount review.**
Twenty source-bound solids now open together in
`tmp/chassis/shoulder-mount-review-v2/shoulder-load-path-REVIEW-NOT-FOR-MANUFACTURE.FCStd`.
Reopened native solids have zero symmetric material difference from the
individual CAD inputs, in their installed world frames. Provenance is stored
on each object. This is an inspectable assembly snapshot; edit the bound
native source files for parametric revisions. The close-up and exploded
images are derived from these same native shapes. Exploded offsets are
illustrative. No bolts, shell, or final service route are represented.
The recipe is `tools/cad/export_shoulder_mount_review.FCMacro` followed by
`tools/experiments/render_shoulder_mount_review.py --directory tmp/chassis/shoulder-mount-review-v2`.

**14 December — central clamp and outer-bolt service obstruction.**
The 20-probe side bracket scan completed. Both outer socket approach envelopes
intersect the actual fixed inner torso shell, with about 371 mm³ overlap left
and 377 mm³ right. The other 18 envelopes passed their stated standing
clearance and intended face checks. The obstructed route is rejected.
See `tmp/chassis/shoulder-crossmember-v1/fastener-service-v1/frozen-report.json`.

An editable central clamp now joins the crossmember and torso spine on four
nominal 62 mm grip axes. The assembly has two drilled structural members,
eight separate crush sleeves and two clamp plates. All four full-stack 4 mm
shank gauges clear, all 66 internal pairwise material overlap checks pass,
and the twelve solids reopen unchanged in FreeCAD. Production fits, actual
fasteners, adjacent parts, tool access and strength remain open.
See `tmp/chassis/shoulder-crossmember-v1/spine-clamp-v1/frozen-report.json`.
The standing integration scan is run with `POKEBOT_CHECK_SHOULDER_SPINE_CLAMP=1`
using `tools/cad/check_shoulder_docking_ears.FCMacro`.
That scan now passes all 4,108 non-mating pairs at 3 mm and finds zero
material overlap at all 42 declared mating pairs. The two drilled members
are material subsets of their checked predecessors. This confirms nominal
standing layout, not fastener service, motion, strength or fit tolerance.
See `tmp/chassis/shoulder-crossmember-v1/spine-clamp-v1/standing-v1/frozen-report.json`.

The rejected outer tool route is being screened across 42 alternative
centres per side on the actual fixed inner shell. The trial preserves a
nominal minimum 3 mm tube ligament at the section top and bottom and ranks
bilaterally clear pairs with at least 18 mm between axes. The current
passing inner and failing outer axes are built-in controls. The source
is `tools/cad/screen_shoulder_socket_relocation.FCMacro`; its report is
`tmp/chassis/shoulder-crossmember-v1/socket-relocation-v1/report.json`.
Any candidate still needs revised drilled geometry and a complete access screen.

**14 December — crossmember fastener service scan.**
The four bracket-to-crossmember axes have explicit axial envelope probes for
the seated screw head, nut and washer, straight head withdrawal, hex-driver
approach and socket approach. Bossard references for the M4 head and wrench
dimensions are recorded in
`design/character-exterior/studies/chassis/shoulder-crossmember-v1/bracket-fastener-access-v1.json`.
The socket diameter and approach lengths are assumed test envelopes. This
scan uses a 0.25 mm nominal non-mating gap plus explicit end-face exemptions
bound to the actual mating planes. It does not check tool handle swing,
connector or body-panel removal, or demonstrate a complete service sequence.
Run `tools/cad/check_shoulder_docking_ears.FCMacro` with
`POKEBOT_CHECK_CROSSMEMBER_TOOL_ACCESS=1`. The active report is under
`tmp/chassis/shoulder-crossmember-v1/fastener-service-v1/`.

**14 December — bracket standing screen and sleeved crossmember.**
Both brackets pass the complete declared standing inventory. The screen checks
798 other component pairs at 3 mm and separately checks four intended mates
for zero material overlap. Both actual brackets were present in that screen.
See `tmp/chassis/shoulder-docking-brackets-v2/standing-v1/frozen-report.json`.

The revised native Layout 03 tube contains four 8 mm bores through both
2 mm walls at the verified bracket axes. Four nominal crush sleeves span the
20 mm tube width. Each passes the coaxial 4 mm shank gauge in the matching
bracket and sleeve, with zero sleeve-to-drilled-tube overlap. Native readback
preserves the five solids. The assembly uses coincident nominal bore and
sleeve dimensions for this study. It still needs production fits, actual
fasteners, tool access, load checks and the tube-to-spine attachment.
The source macro is `tools/cad/build_shoulder_crossmember_sleeves.FCMacro`;
CAD and evidence are under `tmp/chassis/shoulder-crossmember-v1/shoulder-sleeves-v1/`.
The follow-up standing screen proves the drilled tube adds no material
outside the checked original tube. All 1,612 sleeve-to-other-component
pairs meet the nominal 3 mm threshold, and the eight intended sleeve mates
have zero material overlap. See `standing-v1/frozen-report.json` in the same
directory. Run the standing macro with `POKEBOT_CHECK_CROSSMEMBER_SLEEVES=1`
for this scope.

**14 December — editable shoulder brackets.**
The two proposed brackets now span the gap from the lower carrier ears to
Layout 03. Each is a single native solid built from a canted shoe, extruded
sketch web, tube flange and drilled features. Independent opposed-face tests
found 576.19 mm² at each carrier and 864.19 mm² at each crossmember mate, with
zero solid overlap. All four carrier-side nominal 4 mm shank paths pass.
Both solids reopen with unchanged volume. Tube bolt axes are recorded but the
tube is still undrilled and fasteners and reinforcement are absent.
See `tmp/chassis/shoulder-docking-brackets-v2/frozen-report.json`.
Reproduce the CAD with `tools/cad/build_shoulder_docking_brackets.FCMacro`
in FreeCAD, using a fresh output directory for a new trial. The standing
screen is `tools/cad/check_shoulder_docking_ears.FCMacro` with
`POKEBOT_CHECK_DOCKING_BRACKETS=1`; it exempts only the two verified mate pairs
per bracket from the 3 mm threshold and still checks those pairs for overlap.

**14 December — shoulder attachment candidates.**
The retained-body screen found no existing contact between the relocated fixed
shoulder carriers and the torso chassis. The closest upper carrier sits about
82.5 mm from the existing upper cross tie. A native standing screen evaluated
nine independent 450 mm crossmember positions against 399 declared components.
Layouts 03, 06 and 09 clear the declared components except for their intended
900 mm² mating face at the front spine. Layout 03 ranks first by minimum
maximum unbridged mount gap, tied with 06. The contact is still unfastened.
See `tmp/chassis/shoulder-crossmember-v1/integration-v1/frozen-report.json`.

Both fixed lower carriers now have editable docking-ear candidates with two
nominal fastener holes each. An independent world-space Boolean confirms that
neither replacement removes original carrier material. Each adds 3669.24 mm³.
All 798 nominal 3 mm standing checks for that added material pass, including
the selected crossmember and the actual opposite replacement carrier. The
ears and crossmember still need connecting brackets, fasteners, service paths,
moving clearance and load checks. The result is archived in
`tmp/chassis/shoulder-docking-ears-v1/standing-v1/frozen-report.json`.

The independent Netgen shoulder mesh trial was rejected because the recovered
surface coordinates did not reproduce the native closest point. Its failure is
preserved in `tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/analytic-normals-v6-netgen/frozen-report.json`.

**14 December — complete selected static integration passes; motion restarted with checkpoints.**
The bilateral connector publication is
`surface-refinement/smooth-upper-arms/relocated-spines-v1/` (30 outputs).
It includes two editable native spines, 100 retained-elbow comparisons, 266
other-shoulder comparisons and all 268 declared hardware/cap gaps at 3 mm.
A final native reconciliation checks both actual replacement spines together;
their complete AABBs have a 563.09 mm separation lower bound. This replaces
two earlier directed comparisons against original translated opposite spines.
The other 264 shoulder comparisons retain identical source-bound geometry.

A separate complete standing inventory screen covers 134 translated/replaced
shoulder parts against 197 visible retained physical parts with nonempty
PartID: 26,398 comparisons, zero new intersections and zero lost original
contacts. PartID-less components, wires, tolerances, loads, actual assembly
constraints and continuous moving hardware remain outside that screen.

The HTML review contains the new scoped chapter, retains V4 as the full-body
authority, audits all 381 registered artifacts and passes 816 local media/link
targets with none missing. Its new local chapter is not a whole-body approval.

The original independent R205 motion worker is absent and no report survived;
its termination cause is unknown. No pass/failure is inferred. V3 now runs
independently on the same native geometry and full -100..90 pitch / -25..25 yaw
rectangle with the unchanged 3 mm requirement. Atomic per-query/leaf progress
checkpoints retain the entire requested domain, including explicit unresolved
unvisited cells. Twelve original, nine threshold and eight interruption/
checkpoint native controls pass. The live worker is identified in
`recentred-core-v5-motion-v3/process-controller.json`, stdout/stderr logs and
report.json; validate its process rather than trusting a RUNNING label.

Native cap surface joins have 26 BSpline/BSpline boundaries per side sampled
with maximum tangent-plane difference 0.000000854 degrees and projection
errors below 0.000000000002 mm. This is sampled tangent evidence, not a complete
G2 or manufacturing proof. An analytic display-normal export is rejected:
one native tessellation triangle near the cap apex disagrees with its analytic
normals. A diagnostic also finds approximate Surface.parameter UV inversion
errors despite near-zero native point-to-face distance. A cleaned finer
native tessellation comparison is running; no triangle deletion, tolerance
relaxation, shading-only body approval or geometry repair is adopted.

All twelve readiness requirements remain NOT_MET. No training is authorized.

**13 December — relocated shoulders now have retained elbow connectors.**
A complete 6,700-pair standing diagnostic (134 translated shoulder parts versus
50 retained elbow parts) found two lost original contact interfaces and eight
new material intersections. All were caused by translating the old upper-arm
spines wholesale. The replacement candidate in
`tmp/shoulder-cap-native/relocated-spines-v2/` keeps the source-root material
through station 360 mm, translates it with the shoulder, and joins it by an
editable native wedge to the unchanged distal material from station 430 mm.
Both source-region symmetric differences are zero in native Boolean checks.
Two native solids survive edit/reset/save/reopen checks.

The local integration report certifies 100 retained-elbow pair comparisons,
266 comparisons with other translated shoulder parts and four 3 mm cap gaps.
Both original elbow contacts are restored; all eight new intersections are
absent, and the eight original nominal root-screw engagement volumes remain.
This is geometry, not fastening or strength approval. All 18 bilateral
original/revised/comparison images were inspected. Red is the rejected rigid
translation; silver is the corrected internal connector; brown is translucent
shell context. No character colour or exterior change is adopted.

A fresh recentred-axis whole-character cap comparison has ten inspected views
and four passing native/compiled registrations. It is rejected as finished
appearance: black root gaps, mixed graphical-skin overlaps, surface bands and
unfinished cuffs remain. It does not supersede V4 or the approved reference,
and its flat paint is not the agreed metallic finish. See
`tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/recentred-appearance-v1/visual-inspection.json`.

A two-component conditional CAD mass/COM/inertia ledger passes an independent
analytic box inertia/unit control. Uniform 2700 kg/m³ density gives about
14.82 g lower combined spine mass. This is a replacement delta, not a new robot
mass or adopted dynamics update. Sharp transition stresses, fatigue, process,
material evidence and physical measurements remain unresolved.

An extended 268-pair requested-gap screen for all translated/replaced shoulder
parts, a retained-body PartID inventory screen and the independent continuous
cap/core motion certificate are active. Their results are not implied by the
local pass. V4 remains the complete-character authority; all readiness gates
remain unmet, and no training is authorized.

**13 December — shoulder radius revision and continuous verification.**
The local v5 fixed core enlarges both R200 openings to R205, with the same
|Y|=230..601 mm cut intervals. Native validity, saved readback, actual cutter
containment and all 65 protected optical/service component checks pass. It is
unadopted, not a manufactured or approved full-body revision. Eleven native
regression samples pass: the exact v4 failure, eight full-domain corners and
two retained standing poses. This does not establish continuous clearance.

A whole-cell reuse verifier has 13 passing analytic/adversarial native controls.
It retains the full original domain and only transfers clear cells across an
actual unchanged-base / containing-cylinder native subtraction with identical
moving geometry, pivot and ordered axes. Changed geometry, bounds, axes, gap,
corrupt partitions and exhausted search budgets cannot become passes. Initial
controls exposed a CAD ownership-flag hash instability; the rejected report is
frozen, and copied, triangulation-free BRep serialization passes the controls.

The reuse verifier refused the real saved-core pair because its serialized
base geometry was not identical; no transferred certificate is used. The
independent full v5 motion run is active. Live status must be revalidated from
actual handles, not this note. Owned workers share at most two CPU cores at
BelowNormal priority.
A static translated-hardware/access-cap screen has 268/268 zero-overlap results;
it does not establish 3 mm gaps, sound interfaces or articulated fit.

**13 December — removable hand nut floors and conditional service paths.**
The latest frozen local hand candidate is
`articulated-hands/load-carrier/spread-retention/nut-retainer-v3/review-v2/`.
It adds two small stainless floors and two sourced M2×4 PH0 screws to the left
fixture, with real underside seat relief, mounting ears and through-pockets.
Existing joints, nuts and exterior reference remain fixed. All 46 native parts
survive save/reopen; 210 neutral changed-part comparisons and 390 comparisons
in the other three saved poses pass. Thirty full-turn retaining-envelope checks
against changed fixed parts pass. These are local source-pose/envelope checks,
not a complete usable hand motion domain.

The changed parts remain inside the occupied hand reference, at least
2.051639 mm globally and 2.171124 mm for the new floors. This reserves space;
it is not running clearance to an adopted finite shell. Eighty-two exact
nominal nut-sweep comparisons and 86 conservative floor-sweep comparisons pass
for the stated 5 mm axial strokes. A 44-part open-fixture endpoint is saved and
independently checked. Tool access, actual unscrewing, physical fits, tendons,
wires, shell removal and complete six-degree nut capture remain unqualified.

The three-second, 60-frame prescribed service clip is H.264, 1000×900 at 20 fps,
with zero physics steps. Its moving floor agrees with the saved native endpoint
within 0.000062 mm (representation accuracy, not fabrication tolerance). Four
correctly framed fixture views and start/middle/end video frames were inspected.
The PH0 drive recess is intentionally unmodelled; its filled head is an outer
envelope. Approximate left-fixture mass change is +1.3 g, including catalogue
screw masses. This is not a complete hand or whole-body mass update.

An exact baseline comparison corrects an earlier assumption: the original
carrier already obstructs a 0.2 mm downward nut move, but also obstructs the
intended 5 mm extraction (about 3.10/2.97 mm³ ring-sweep overlap). The new
candidate provides deliberate removable retention and a usable conditional
axial path; it is not proof the original nut freely fell out. Trial v1 has
detached mounting ears and is rejected. Trial v2 intersects the carrier and
fails the occupied-boundary reservation; it is also rejected and frozen.

The full-body authority remains V4, with fixed fingers; these local changes
have not been adopted into it. The shoulder v4 continuous-domain worker found a proved left-side gap failure
(2.849842 mm against 3 mm at pitch -99.814453125 degrees / yaw +5.6640625 degrees).
It was deliberately stopped after that counterexample; its right side is untested.
The partial report and exact input bytes are frozen. An independent completed
native probe reproduces the failure.
The full goal remains active and all readiness gates remain incomplete.

**12 December — smaller medial access cut and earlier internal-spine transition.**
The native access-cut candidate `tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/`
passes strict solid checks and saved readback on both sides. It removes all 28
original shell/hardware overlaps without removing any of the 361 fitted exterior
reference samples per side. All 268 static hardware pairs have zero positive
solid overlap; 266 certify the required 3 mm gap. Only the two source arm spines
fail, with witness distances approximately 1.29 mm. This supersedes the earlier
“cut running” status below; it does not establish complete articulated clearance.

A separate source-preserving spine candidate starts the internal transition at
390 mm instead of 400 mm, retaining the root mount and distal material exactly
within native Boolean comparison tolerance. Both revised spines are strict-valid
saved solids, certify 3 mm clearance to their respective shells, and add no new
intersections or remove existing contacts against the other 133 source hardware
parts. Uniform 6061 density gives an estimated +6.804 g per spine; this is not an
adopted mass, strength or fatigue result. Frozen evidence and editable native
candidate geometry are in `tmp/shoulder-cap-native/spine-transition-390-v1/`.
The complete replacement screen now certifies all 268 requested 3 mm static
gaps across the same 134-part inventory. Its frozen report explicitly binds
the two replacement identities. Original-axis continuous cap/core motion fails
on both sides near −97.03° / −21.875° (31.32/29.66 mm³ overlaps). Explicit
raised-arm corners also collide into the outward cap half, so widening only
the hidden cap opening is not a complete solution.

The wider 6 mm access profile is not selected: it removes one fitted reference
sample per side and misses the spine problem. An occupied-volume enclosure
diagnostic contains all 134 source components, but estimated medial closure and
unfinished coverings prevent a complete approved-exterior enclosure claim.
Nine threshold rotational controls pass, including intermediate collision,
failed-threshold subdivision, positive-gap failure, noncommuting axes and
unresolved evaluation/depth limits. Complete-character authority remains V4;
final joint covering, mechanical qualification, hands, full-body integration,
Isaac runtime checks and approval remain open. No training is authorized.

The alternative pivot comparison still fails lower-range 3 mm gaps while its
tested raised-arm corners clear. A separate native v4 core extends port starts
from |Y|=235 to 230 mm, retaining radius 200 mm. Strict solid/readback,
cutter-containment and all 65 protected optical/service-component checks pass.
Full motion on that local alternative is running; axes/mechanics are unadopted.

The frozen `smooth-upper-arms/caps-integration-v1/` publication has 25 outputs,
including native shells/spines, complete static checks, both failed axis
comparisons and inspected views. Nine isolated spine and ten character images
were inspected. Black root slots, surface bands and inherited graphical roots
remain defects. This is not a newly integrated complete-body CAD revision.

All 134 source motion declarations independently match native source-pose
signatures. The left review copy lost metadata; its later routed-carrier source
must be used instead of the original drive ledger. Twenty input-shaft parts
have spin phases absent from the appearance model. Their swept envelopes and
complete moving-hardware clearances remain unqualified.

The spine now also has a genuinely editable native-history reconstruction in
`tmp/shoulder-cap-native/spine-transition-390-v1/parametric-v6/`. Two native
cuts, an editable Part::Wedge taper, sequential Part::Fuse features and a world
placement link reproduce both checked solid signatures. Moving Ymin from 390
to 389 mm changes each solid by about 252 mm³; resetting restores the reference.
Save/reopen and subsequent expression recomputation pass on both sides. Earlier
plane/sketch and bulk-fusion attempts failed strict solid checks and are frozen
as rejected trials. The new reconstruction is not silently substituted into
the already frozen static-clearance publication.



**12 December — first measured native shoulder caps and continuous biceps.**
The frozen study is now published as `smooth-upper-arms/caps-v1/` with 140
outputs, portable-array equivalence across 26 compiled fields and the actual
failed full-range motion evidence. The HTML retains complete-body V4 first;
all 788 static local references resolve and the registry has 378 artifacts.
The cap model has four native moving-link mesh checks across two poses, but
almost all old mixed torso/arm graphics remain. It is not a new finite torso
transition or a matched new complete-body CAD assembly. The prepared GUI
integration did not execute: the CAD window was minimized and the tool detected
user input. No further screen input was sent; no new whole-body CAD or captures
are claimed.

The complete cap motion run now finishes on both sides: 2.1661/2.1935 mm native
gap at −99.2578° pitch / −24.2188° sweep, below the unchanged 3 mm requirement.
The actual source-hardware screen finds 14 shell intersections per side across
268 checks of 134 selected visible interface-study objects. A rigid relocation
to the measured cap centres leaves 13 per side and is not adopted. All original
intersections lie on the medial half. A source-derived access cut is being
tested there while preserving outward material. The first cut fails strict BOP
continuity; cross-kernel curve division/parameter repair also fails FreeCAD and
is rejected. A fresh native cut with a wider retained apex rim is still running.

The current complete-character authority remains V4; no whole-body revision,
new visual approval or training is claimed. The local `tmp/shoulder-cap-native/v2/`
study now has saved editable cap and cap-plus-bicep CAD assemblies. Both finite
caps pass strict native-solid checks, cavity containment and saved readback.
Measured minimum curved-wall separations are 2.3010 mm left and 2.0574 mm right;
these nominal geometry results are not manufacturing qualification.

The fit includes the visible shoulder root omitted by the earlier bicep-only
sphere fit. It retains the original bicep boundary and tangent. Visible-reference
RMS residuals are 0.9205/0.9446 mm, with local maxima 4.58/5.62 mm. Missing and
medial closure remain explicit estimates. All eight static native overlap checks
against the second ported core, rear hatch and two pupil modules find no positive
solid overlap. They do not certify running gap, motion, mounts or service access.

Ten actual-geometry inspection views are saved; five have been inspected so far.
Cyan is a diagnostic overlay, not a colour/material change. The retained root is
deliberately still underneath the overlay, so it is not an adopted replacement.
Visible ripple, torso transition and reference-fit peaks remain open. A smoother
four-harmonic trial fails strict BOP self-intersection checks and is rejected;
the failed report and sources are preserved. A constrained follow-up fit is in
progress. No failed geometry is substituted into the complete-character body.

The early positive-gap rejection improvement passes twelve native controls.
The earlier interrupted original-arm comparison remains incomplete and records
only the left arm. It is distinct from the now-completed two-arm cap run above.
Both remain failed diagnostic ranges. The larger earlier core-port cut is also
rejected because it damages an eye-cover component.

**8 December — finite shoulder integration: saved poses clear, combined motion fails.**
The immutable local `smooth-torso/shoulder-ports-v1/` publication contains an
editable finite core, ten CAD-derived static inspection views, two portable
MuJoCo inspection models and both passing and failed native checks. This is
an internal construction study; complete-character V4 remains unchanged.

The unpierced core overlaps 34 individual native parts in each saved posture.
The first finite opening candidate remains one connected solid, preserves
all 65 other core/optical/mounting components, and passes 68 installed
part/posture checks with at least 14.3008 mm nominal separation. The full
continuous two-angle check nevertheless finds actual upper-arm collisions
near −94.06° pitch / −18.75° sweep: 1,290.5 mm³ left, 1,279.0 mm³ right.
Unvisited cells are retained as unresolved; the joint range is not qualified.
Nine native algorithm controls pass, including an intermediate collision
between clear endpoints and correct treatment of evaluation limits.

A separate arms-down-preserving axis comparison reduces those collision
witnesses to approximately 543/544 mm³, but still fails. Neither new axes nor
their old reference masses/hardware are adopted. A second native port revision
is being constructed from the reproduced intersection bounds; its completion
and full motion clearance must be verified from its own reports. Covers,
attachment, cable/service paths, structural limits and final finish remain
unfinished. These local results do not authorize training.

**8 December — matched complete-character CAD/MuJoCo candidate V4 published.**
The frozen `design/character-exterior/review-candidates/body-v4/` bundle
contains editable neutral and bent native assemblies, matching portable MuJoCo
assets, eight paired views and a six-second prescribed appearance clip.
All four skin layers in both saved CAD poses independently match the compiled
model, including embedded textures and visibility. Maximum graphic-corner
disagreement is 0.0000153 mm (file representation accuracy, not fabrication
tolerance). Editable native eye-graphic sketches are included.

The first integration incorrectly replaced a shared buffer containing both
white eyes and brown surrounds. That visibly defective candidate is retained
as rejected evidence. The corrected candidate preserves the surround and
passes independent coverage checks for every rendered skin layer. The review
page now presents V4 first; its 768 local references pass the static link check.
Browser layout has not been checked by that test.

This is a matched appearance candidate, not final body readiness or approval.
Fine-textured metallic finishing, compliant joint transitions, integrated
functional hands and load-bearing mechanics, full mass/actuator reconciliation,
and actual Isaac runtime validation remain open. The finite upper-core study
is supplied separately and is not claimed as integrated into the whole body.
Training remains unauthorized pending the required visual/readiness gates.

**Earlier same-day preparation and local service evidence:**
The new `rear-unit-continuous-report.json` checks both camera/bracket units
against the actual finite core, eye parts, opposite camera and retained cross-tie.
All 176 part/stage cases and 6,688 moving/fixed pair intervals are certified
clear. The nominal running-gap requirement is 0.1 mm except explicitly named
bracket/plate locating-seat contact, verified by native material partitions
and fixed separating planes. Six translation controls and four contact
controls pass. This does not certify screw/tool access, FFC routing/removal,
loose-nut retention, support, tolerances or the complete body.

The vector-eye whole-body CAD payload now includes all 56 native updates,
54 camera mesh vertex sets from the compiled moving model, uniform white
artwork and the editable native sketch sources. The GUI producer has stronger
mesh/curve/material readback checks and works on owned file copies, including
when the user has the source open. It remains unexecuted at this checkpoint.
The user reserved the screen for 20 minutes; all work during that window is
background-only. The completed HTML build has 738 valid local references.

A centred native integration diagnostic still fails the two cover convergence
gates. A native partition proof now establishes zero symmetric-difference and
zero mutual material overlap for the actual covers and their source domains
(five left, four right). Additive quadrature identifies the transition domains
as the numerical difficulty; independent whole-cover mesh comparisons pass,
but the original convergence thresholds still fail. No geometry, mass or
acceptance tolerance is changed to force a pass. The failed first exporter
assumed equal domain counts and is archived; the corrected inventory is derived
from the native source construction.

The [current body-readiness contract](../../../design/character-exterior/body-readiness-contract-v1.json)
records the complete existing active goal and its twelve evidence requirements.
It does not reset, narrow or complete the goal. The integrated body, final
finish, practical hands, complete mechanics/service/mass, actual Isaac import,
visual approval and early learned balance/motion still require work.

**7 December — optical/service evidence and editable vector eyes published.**
The frozen `smooth-torso/camera-optics-v1/` bundle now contains the local
66-representation native assembly, corrected dimensions for all fifty mounts,
editable native eye sketches/SVGs, portable whole-character MuJoCo candidate,
before/after images, prescribed motion and archived checks. This is a scoped
optics/graphic study; it does not replace the latest matched full-body V3 CAD.

Both complete camera-plus-bracket units pass all **52 sampled service poses**
through the actual rear hatch, with the retained cross-tie and opposite unit
included. The proposed camera-only route fails **12/46** positions and is
rejected. Continuous sweeps, tool/hand access, FFC routing/disconnection,
supporting the unit and positive nut retention still require work.

The white graphic now has saved, editable cubic CAD sketch outlines, derived
from the retained source mesh. Maximum sampled change is 0.435 mm and projected
area changes are below 0.007%; these are graphic design differences, not
numerical representation error. Native faces and saved readback pass. Actual
native tessellations are refined/projected onto the unchanged cover geometry;
twenty whole-character captures and a fully decoded six-second, 72-frame clip
are available. The new artwork also passes 144/144 finite-pupil cases and
98,784 rays with the implemented cameras. An explicit compiled-model check
confirms the retained physics arrays are unchanged. Small contour irregularities
and coloured supplier lens rings remain visible; appearance is not final or
approved, and these base colours are not the agreed metallic coating.

Full-body CAD integration remains unexecuted because the desktop helper
rejected input to the minimized/user-active window. Local native files are
saved; a prepared macro is not evidence that the complete CAD has been updated.
No training has started. The two optical native-moment convergence gates,
complete body/servicing/mass reconciliation and actual Isaac import remain open.

**7 December — implemented camera poses now match the whole-character simulation.**
`tmp/core-body-review/native-camera-advance-v1/` uses the actual 66-representation
native revision: four real covers/liners and all fifty mount components replace
their retained visual assets; all 54 supplier-colour camera meshes advance by
the same native 2 mm displacement. Their original vertices are independently
compared with the supplier-placement OBJ sources before translation. Source
colours, white UVs and Y/Z artwork outlines are unchanged. Twenty before/after
MuJoCo captures complete 218 component/skin registration checks; maximum error
is 0.000066 mm. This is representation accuracy, not machining accuracy.

The flat-region and empty-aperture proofs have been rerun on the actual revised
native assembly. All 144 finite-pupil cases / 98,784 rays now clear the 62
represented opaque core/mount components and unchanged eye artwork, using the
implemented camera positions rather than a hypothetical advance. Camera
procurement envelopes deliberately do not represent internal lens opacity.
Real pupil location/autofocus, transmission, glare, tolerances and physical
image quality remain unqualified.

The GUI CAD integration producer and exact rendered-artwork payload are ready,
but have **not run**: the desktop helper repeatedly reports a minimized window
or intervening user input. No further input is being sent to the user's CAD
window. The latest matched saved whole-body CAD remains V3; the revised
whole-character model is an optics candidate, not a promoted matched assembly.
The separate 66-representation editable native CAD is saved and checked.

Camera-cartridge extraction is being checked with the new core, covers and
liners included. An initial proposed forward/upward route already collides
with the pupil liner; its first 0.4 mm forward position is rejected. Optical
clearance therefore does not establish serviceability. The existing rearward
whole-bracket removal strategy must be reconciled with the actual rear hatch,
structure, nut retention and harness before a servicing claim.

**7 December — native pupil windows and a physical camera-placement revision.**
The current local optical core is `tmp/core-finite-shell/pupil-covers-v2/`:
fourteen declared parts pass native construction and saved/reopened checks.
Both covers now have real flat pupil zones, and new opaque PA12 liners have
actual camera apertures. The prior liners collide with the revised covers
(about 602/371 mm³), so they were rejected. Supplier insert detail also fails
strict native checks; it remains a reference while dimensioned installation
envelopes represent the purchased inserts. Their masses are not inferred from
envelope volumes.

The native optical-region proof establishes parallel-plate subregions, empty
core tubes with roughly 4–5 mm nominal separation and real liner apertures.
Five tested geometric-bound cases support the finite-pupil campaign. With the
original camera poses, 137/144 cases pass: 15 rays clip unchanged white artwork
at the deepest assumed pupil recess. The 2 mm axial-placement study passes all
144 cases / 98,784 rays without editing the artwork. The new
`tmp/core-finite-shell/camera-advance-v1/` CAD implements that advance with
integral carrier ear stand-offs, four M3x10 replacement screw envelopes and
preserved fixed bracket interfaces. Its 66 core/mount/procurement
representations save/reopen and pass the declared local fit screens. This is
an internal subset, not 66 fully qualified robot parts. Actual supplier detail
and manufacturing datums remain separate from conservative camera envelopes.

The complete-character optics test preserves white UVs and every Y/Z outline;
the print follows the new surface by at most 0.328 mm in depth. Twenty matched
before/after MuJoCo images pass native-component/white-print registration.
Manual inspection currently covers the front face and neutral three-quarter
view. Small coloured supplier-lens rings are visible inside the black pupils;
they have not been recoloured or hidden and require appearance review. Other
views and a matched updated whole-body CAD capture remain pending. A control
confirms that headless FreeCAD saving drops GUI view metadata, so it must not
silently replace the colour-preserving complete assembly. The open user CAD
document remains untouched.

Both moment campaigns still pass 12/14 complete numerical checks: the two
valid optical covers do not yet meet the native integration-convergence gate,
even at tighter requested settings. Their independent fine-mesh comparisons
pass. No gate is relaxed and no installed mass is adopted. Bare PA12 pieces
in this local core total a provisional 3.727 kg before optics, hardware and
coating. Full body mechanics, servicing, mass and the final textured finish
remain work; no training or final visual approval is requested.

The existing HTML now includes the frozen core construction and bare-eye
service clips. Its 374 registered evidence artifacts pass the generation gate;
all 724 local references resolve. Those chapters distinguish the old Wide
camera diagnostic, retained Standard-camera tests and later unadopted work.

**7 December — resumed servicing checks and retained-camera reconciliation.**
The pause interrupted the publication and eye-extraction jobs; both had terminal
handles and no surviving worker at resume. Publication has now completed:
`smooth-torso/service-core-v2/` contains the editable native assembly, portable
local MuJoCo model, four construction views and frozen numerical evidence.
The separate bare-eye access screen passes all 54 native sampled positions,
including inward retreat, centering, quarter-turn and rearward exit. No
continuous swept-path or installed-camera/retainer/harness extraction is claimed.
The checker now writes atomic incomplete checkpoints after each sample, so an
interruption cannot leave a misleading finished report.

An integration audit found that the first core camera screen used the older
outer-mask Wide-camera positions. It does not validate the retained Standard
pupil cameras. `retained-pupil-camera-report.json` independently matches all
54 supplier-colour camera meshes to the complete-body XML, then checks the
actual retained poses: all 10,976 ideal point-pupil rays clear the represented
native material and white ink. The new curved covers still change exit direction
by up to about 0.71 degrees, unlike the prior flat-pupil optical zones. A native
flat-window variant is in development; its first strict curve-validity check
fails and it has not been promoted. Existing complete-body eye backings remain
appearance proxies, not optically validated physical parts. Physical liners,
retention, mounts, finite aperture and calibrated optical performance remain
integration work. The primary complete-body candidate is unchanged.

**6 December — finite core eye openings and removable rear panel hardware.**
`tmp/core-finite-shell/v2/native-report.json` is completed, source-bound and
saved/reopened: twelve physical parts, not a count of construction objects.
The finite PA12 core now includes the actual eye openings, an internal rear
backing frame, four curved seating bosses, four removable M3 screws and four
supplier-CAD threaded inserts. The original curved optical-cover BReps are
preserved. Frame-to-panel separation is 0.724 mm; sampled panel positions from
installed to 200 mm rearward have no local fixed-shell overlap after screw
removal. This is upper-core access, not battery access, and excludes the still
missing installed electronics, harness and mounts. The screws are not captive.

The native camera screen completes all four ideal-pupil cases: 5,488 sampled
rays, no opaque native shell/hardware interceptions before the curved cover,
and no outgoing eye-ink interceptions. See `camera-path-report.json` in the
same directory. Lens calibration, mounting hardware, optical material,
transmission/glare/image quality and tolerances remain unqualified.

Actual native-derived local MuJoCo construction views are in `v2/review/`.
They retain the source white eye artwork as a separate non-physical display
skin; the native shell supplies the surrounding brown surface. Failed display
exports are archived rather than adopted. These are base-colour construction
views, not the agreed metallic coating or a replacement complete-body model.
The twelve compiled mesh registrations pass the 0.001 mm numerical gate.
All twelve fine meshes pass their volume/COM/inertia comparison against
adaptive Gauss integration. Eight complete numerical checks pass; four supplier
inserts still fail Gauss/Kronrod agreement. Recentring and tightening the
integration tolerance did not resolve that disagreement. Further numerical
diagnostics are retained; no gate is relaxed and no installed mass is adopted.
The two bare PA12 pieces total a provisional 3.70 kg before coating/hardware.
Native eye-cover withdrawal through the rear hatch is now being checked.
The open complete-body CAD window is left untouched during this headless work.

**6 December — shoulder construction evidence, not an adopted axis change.**
The complete-body chapter now includes a collapsed local construction review,
`shoulder-cover-study`. Its immutable `smooth-upper-arms/joint-v1/` bundle
contains actual GUI-saved editable CAD, CAD captures, native-derived MuJoCo
inspection views, portable assets, readback and reference/licence provenance.
The 372-artifact audit passes; the rebuilt HTML has 702 valid local references.
Fourteen focused geometry/publication tests pass. The temporary CAD process
was closed after capture; no extra CAD windows remain.

The fixed old pivot cannot accept a simple spherical exterior without sampled
surface deviations up to 45.3 mm. A free fit shifts the centre about 49.8 mm,
so it remains a proposed datum, not an adopted body/joint revision. Smaller
internal shields preserve the source arm exterior. The initial sampled-radius
construction left only 0.0132 mm to the actual finite arm wall; that state was
archived. Revised exact native geometry provides 2.0 mm rotation-invariant
radial separation to that wall and 1.5 mm between nested shields. Missing
supports, cable/neck obstruction in 11/56 diagnostic directions, torso ports,
service and exterior transitions prevent a whole-shoulder claim.

Next native construction: `smooth-torso/finite-core-v1.json` preserves the
current candidate core outer source while testing a finite cavity and rear
access panel. Native measurements give 3.0 mm minimum curved wall, zero cavity
escape above the open base and approximately 0.8 mm panel seam. The first mesh
export rejected analytic normal/triangle disagreement; that state is archived.
An immutable native checkpoint now has a fast, face-local geometric-normal
export with unchanged triangle geometry. The slow analytic-normal process was
stopped after verifying this replacement; no CAD process remains running.

The initial default-native mass comparison failed and barely changed with mesh
refinement. Reading the same BRep through OCCT reproduces that default result;
explicit adaptive Gauss and Gauss–Kronrod integration agree with each other and
the independent fine mesh. Both parts now pass the original numerical moment
gates against converged integration. Fixed-shell mesh volume error is 0.00273%,
COM error 0.00534 mm; rear-panel COM error is 0.00642 mm. See
`tmp/core-finite-shell/v1/precision/mass-report.json`. The optional pinned
`cad-qa` dependency and five integration tests make this check reproducible.
No acceptance tolerance or physical geometry was changed to obtain the pass.
The upper access panel does not reach the existing battery near Z800; separate
lower-body battery access remains required. Optical/shoulder ports, mounts,
retention, service extraction and whole-body integration remain open. The local
core views are construction evidence, not a replacement of the complete
Hitmonlee appearance. Main HTML publication of this core study is still pending.

**6 December — native upper arms integrated; joint coverings remain unqualified.**
The latest complete-body chapter is `native-arm-body` in
`docs/design/full-appearance-review.html`. Its frozen publication is
`design/character-exterior/studies/surface-refinement/smooth-upper-arms/matched-body-v3/`:
147 published files, 113 portable asset bindings, two editable complete CAD
poses, eight CAD views, matching MuJoCo captures and a 72-frame kinematic clip.
Both saved assemblies contain 411 native shapes including references, not 411
manufactured components. Independent native control-pole/frame agreement is
within 8.21e-13 mm; compiled arm-mesh registration is within 0.00006781 mm.
Those are numerical representation checks, not fabrication tolerances.

The finer independent closed-mesh moment screen now passes the original
0.020 mm COM and 0.1% volume/inertia gates on both arm covers. COM errors are
0.00159 / 0.00272 mm. The earlier coarse left-arm failure remains archived.
The 371-artifact audit passes; static HTML inspection finds 692 local references
with no issues. Browser layout and physical finish are not verified.

The 168-pose collar diagnostic rejects the current projected shoulder/cuff
skin as a physical-cover solution. Relative to the arms-down metric, shoulder
triangles reach about 68.7 / 68.9 times their reference length; the worst-pose
99th percentiles also exceed ten times. This is a geometric distortion screen,
not a silicone stress/fatigue test. The sampled ranges are diagnostic requests,
not adopted mechanical joint limits. Next: source-guided rigid joint fairings
and actual attachment/clearance design, rather than claiming the graphics skin
is manufacturable. Whole-body approval, reconciled mechanics and training
remain pending. The historical entries below describe earlier states.

**6 December — corrected complete CAD/MuJoCo candidate is now published.**
The top chapter of `docs/design/full-appearance-review.html` is now
`continuous-core-curved-face`, with actual CAD/MuJoCo views in both poses,
editable complete CAD files, a portable appearance model and a six-second,
72-frame prescribed-motion clip. GUI finalization restored dark masks, white
eyes, brown feet and white claws after saved readback. Both complete poses
retain 405 native shapes including reference geometry. Independent appearance
registration remains within 0.00001526 mm; compiled cover vertex-set agreement
is within 0.00006273 mm. Neither number is manufacturing accuracy.

Publication freezes 145 files with 111 portable asset bindings; short hashed
asset names avoid a Windows path-length failure found on rebuilding the first
snapshot. The new bundle compiles identically to its source across geometry,
materials, articulation and retained physical arrays. The review's static
check finds 662 existing local references and no duplicate/missing same-page
anchors. Browser layout has not been verified. The prior failed GUI/copy and
long-name publication bytes remain archived, not silently overwritten.

**Next body work — native upper-arm covers:** source-guided smooth sections
now produce actual finite native shells with open root/cuff portals. The
minimum native lateral wall is 2.1867 / 2.1917 mm, and the bare provisional
PA12 density scenario is about 263 g each. Saved control nets and Boolean
dependencies reopen exactly. The coarse independent moment screen fails the
left COM tolerance (0.0240 mm against 0.0200 mm); finer tessellation is being
checked without relaxing that gate. Source/native surface comparison images
are inspection-only. These arms are not yet substituted into the complete
body, and roots, cuffs, mounts, service and mechanical/load checks remain open.

The whole body still needs premium surface refinement, physical shells and
joint transitions, functional hands, mechanical integration and reconciled
physics. The agreed textured metallic finish is specified but not implemented
in these source-material renders. No user whole-body approval or training.

**6 December — continuous core and curved face integrated into an isolated candidate.**
`tmp/core-body-review/curved-face-v2/` now contains a complete MuJoCo appearance
candidate, ten simulation captures, two saved native CAD poses and eight actual
CAD captures. The body projection changes 19,411 source vertices with no folded
or collapsed source triangles. Both original eye-art outlines are preserved in
source Y/Z to numerical precision; the opaque white artwork is an external
appearance layer. An initially dimmed under-cover ink version was rejected and
archived before correction. No mass, joint, actuator or existing collision
configuration changes were adopted.

Independent saved-CAD versus compiled MuJoCo appearance comparison passes for
all three body/art buffers, including optical-art normals: maximum corner
error 0.00001526 mm. Native-derived cover mesh vertex sets agree after compiler
and pose transforms within 0.00006273 mm. These are registration checks, not
manufacturing precision, clearances or physical optics qualification.

**Initial headless candidate failed visual delivery:** its GUI captures show
grey covers/feet after headless serialization, despite restored GUI streams
and passing coordinate checks. The next GUI finalization producer is
`tools/cad/finalize_curved_face_in_open_gui.FCMacro` subsequently reapplied
source appearance through the GUI and saved separate corrected final copies.
Existing original user documents were preserved, and temporary candidate
documents closed. GUI work was initially deferred after user input/minimization;
the later successful run restored the original documents and minimized window.

The native covers' earlier two-interface transmission screen passes all 10,976
sampled rays over both sides and four assumed pupil positions. A revised
body/ink interception screen passes all 5,488 sampled rays at two assumed pupil
extremes on both sides, with zero white-ink or pre/post-cover own-body hits.
This is a separate scoped result, not a camera-system pass. Opaque backing
copies remain explicit proxies; mounts, retention, forming, actual lens/image
quality, finite body/branch shells, functional hands and whole-body mechanics
remain open. The agreed coating is specified in
`design/character-exterior/materials/textured-metallic-pa12-v1.json`; actual
CAD/MuJoCo finish implementation and physical sample qualification remain open.

**5 December — sprint restarted with agreed textured metallic PA12 exterior.**
The active goal now includes the complete practical body, CAD/MuJoCo alignment,
an actual Isaac Sim import/articulation check, and early learned balance and
stepping/walking after user body approval and engineering readiness. This
extends the prior design-only finish line; no existing study is promoted by
the goal change. PA12 rigid shells remain the baseline, now with a premium
fine-textured metallic finish and unchanged brown/cream/white colour regions.
The finish choice is approved in principle, not physically qualified; generated
concepts are not exact CAD geometry or supplier samples. See the exterior
README for the decision and remaining coating qualification work.

Next integration order: review the latest complete core-body trial and curved
optical-cover study against the approved references; finish actual continuous
body/branch surfaces; integrate finite shells, optics and service features;
complete hands and bilateral ankle mechanics; reconcile whole-body properties;
verify simulator imports; present the integrated body for visual approval;
then run the frozen embodiment's initial training/evaluation. Mechanical
clearance failures, missing evidence and supplier-dependent checks remain
explicit open requirements throughout.

**5 December — latest complete appearance review: native crown in both applications.**
`design/character-exterior/studies/surface-refinement/smooth-crown/matched-body/`
now contains two complete saved CAD poses, eight CAD captures, matching MuJoCo
views, a portable model with 111 asset bindings, and a six-second / 72-frame
prescribed-motion clip. The crown is actual smooth native B-spline geometry.
The lower join uses a 12 mm source-guided transition: all 588 shared ring
edges have opposite two-face winding; maximum sampled source displacement
is 0.366978 mm. Shared brown paint eliminates the earlier head band and
texture bleed. Independent saved-CAD versus compiled-MuJoCo visible-surface
coordinates differ by at most 0.000210 mm after separately accounting for
the existing 0.01 mm render inflation. Both CAD poses retain 403 reference
shapes plus the native occupied crown; actual crown control poles agree
exactly on readback. These are geometry/appearance checks, not 404 released
physical components or a physics run.

The standard publication run `tmp/character-rebuild-20261205T083111Z/` is
REBUILT: 369 artifact records pass with zero issues, prior MuJoCo images are
unchanged, and all 631 local HTML references exist with unique IDs and valid
same-page anchors. Review: `docs/design/full-appearance-review.html`, chapter
`native-crown-body`. This does not certify browser layout or premium finish.

**Separate physical-wall feasibility, not yet integrated:**
`tmp/crown-finite-wall/` contains a saved native cut with unchanged outer
crown and rebuilt inner control surfaces. Native strict/readback and actual
dependency edit/restore pass, minimum curved-surface separation is 3.0 mm,
and cavity escape above the lower trim is zero. Three independent closed-mesh
moment levels give 0.0221% finest native-volume disagreement. An unadopted
EOS PA 2200 density scenario gives about 0.5635 kg for this bare cap only.
The lower trim at Z1260 is experimental, not an approved service seam. The
initial App::Link cavity Boolean was rejected: individually valid operands
gave an empty common and an incorrect retained occupied-volume cut. Exact
failed producers/logs are retained under `rejected-link-control/`.

**Remaining body gates:** smooth the torso/shoulders and other unfinished
surfaces; finish functional hands and their drives; complete shell mounts,
seams, access, wiring and replacement paths; integrate the local ankle
candidate bilaterally and validate motion/tolerances/load cases; reconcile
the complete BOM, COM/inertia, contacts and actuator assumptions; check
Isaac import separately; obtain user visual approval before training.
Whole-body fingers remain fixed. Crown wall and v6 ankle are not mechanically
adopted into the delivered body. Training remains unauthorized.

**Torso surface work, still separate:** `tmp/torso-native-surface/` contains
an actual saved native six-face occupied barrel with the unchanged crown
reference. A first fit was rejected after rendered side bulges exposed arm
root contamination. The revised fit uses three Fourier harmonics and rigid
pelvis samples above Z900, with excluded angular sectors recorded explicitly.
The separate eye-artwork source patch is included; omitting it gives false gaps.
Its earlier description as a rear patch was incorrect: `material_1.png`
contains the eye artwork, and the source segment is `head_material1`.
The new top interface has zero sampled positional gap, tangent difference
below 0.000001 degrees and physical-height second-derivative difference below
0.0000005 /mm across 100 native samples. Independent closed-mesh occupied
volume differs by 0.01893%. These checks do not qualify the reconstructed
shoulder sectors, hip transition, eyes, a physical shell or mass. Rendered
close-up still shows a crown contour irregularity above the interface; the
next refinement is a unified torso/crown surface before branch integration.
No part of this barrel has replaced the complete delivered body.

**Latest core hypothesis — unified ellipsoidal-profile crown:**
`tmp/torso-native-surface/ellipsoidal-core/` replaces the artificial torso/head
division with one periodic cubic native surface. Its upper profile is fitted
to source radial observations through Z1330; the topmost source ridge is
excluded deliberately to investigate a smoother dome. Exact fit parameters
and residuals are in `inputs.json`, not a visual acceptance certificate.
Native strict checks and actual saved poles/knots pass; independent indexed
closed-mesh occupied volume differs by 0.01833%. Front/side/three-quarter
shape views have been inspected. Upper contour fairness still needs review
in the complete character; this core excludes eyes, shoulders, hip transition
and finite walls, so it is not the full Hitmonlee or an adopted appearance.
The earlier unified source-profile version failed its 0.1% native-volume
agreement screen; its failed result and sensitivity controls remain retained.
No threshold was relaxed to qualify it.

**4 December — current baseline first, aluminium alternative later:** the user
explicitly deferred an aluminium exterior until after the current readiness
checkpoint. No material, mass or supplier adoption has changed. A future variant
must compare supplier capability, shipping/packaging, finish, dents, repairability
and revised physical properties against this baseline.

**Latest local engineering result — v6 nominal ankle clearance:** all 81
original pitch/roll poses pass the complete connection overlap screen with
native-frame cover queries. The completed distance screen finds 2.721711 mm
minimum rod/cover space and 1.723589 mm minimum rod-to-scene free space,
the latter between rod 2 and the roll bridge at +20/+20 degrees. This is
nominal geometry, not a tolerance/deflection, thread-adjustment, continuous
path, bearing/retention, load, servicing or bilateral-body qualification.
The earlier 0.577941 mm pinch point has been removed without changing the
exterior or joint axes. V6 raises both foot anchors 6 mm, shifts them -2 mm
in X and moves only the positive-Y anchor 4 mm inward laterally. Motor and
crank locations are unchanged. Three 25-shape native BRep review snapshots
and six CAD-derived MuJoCo engineering views are saved under
`tmp/ankle-rod-connections-v6/native-review/`; these are local reference
configurations, not the editable full-body assembly or a training run.

**Earlier crown-only experiment — superseded by complete review above:**
`tmp/smooth-crown-native-study/` contains a strict-valid five-face native
curved crown, saved CAD readback, CAD-derived mesh and six source/trial crop
views. It replaces neither the complete head nor the published character.
The first apex had a visible puck-like bump and is archived as rejected;
the revised apex is centred on the source's near-top ridge rather than one
ridge endpoint. Front/side/three-quarter crops have been inspected. Native
and independent indexed-mesh occupied volumes differ by 0.06815%; maximum
bidirectional sampled surface changes are 4.6406 / 4.8182 mm. These samples
are not continuous bounds. The experimental base at Z1260 still needs
source-fit and tangent continuity work, whole-head visual review, a finite
shell and complete CAD/MuJoCo integration. No visual approval or mass adoption
is implied. The full-body review immediately below remains the latest
complete delivered body.

**Earlier complete appearance review — hollow feet carried into both applications:**
`design/character-exterior/studies/surface-refinement/smooth-feet/matched-body/`
now contains arms-down and bent complete CAD assemblies, the frozen editable
native foot cut component, matching MuJoCo wall/cavity/rim meshes, eight paired
CAD/MuJoCo views and a six-second / 72-frame kinematic clip. The prior claw body
is retained as an earlier stage. Saved CAD dependency edits propagate and
restore; both complete poses pass 403 native shape readbacks, including retained
references. Independent delivered-CAD/compiled-MuJoCo sampled foot-surface
distance is at most 0.211678 mm; all eight geometric foreground comparisons
exceed 98.7204% overlap. The uninflated body geometry/topology also matches;
the existing 0.01 mm render-skin inflation is reported separately.

This is a visual review candidate, **not mechanical adoption or body readiness**.
Hidden hardware in these complete CADs is the retained reference, not the new
v3 repack. The mechanical failures documented below remain open. No inertia,
contact datum or trained policy has changed. CAD lighting still exposes surface
finish issues elsewhere on the body; torso/shoulder/cuff refinement, functional
hands, mounts and servicing remain part of the original goal. The user's
original CAD document/camera were restored; temporary documents/editor were
closed and the existing window returned to its previously minimized state.

The foot outer-surface experiment now uses horizontal native NURBS contours,
an actual planar sole and a source-matched circular ankle rim. Constrained axial
fairing removes visible contour steps while preserving the sole outline and last
three ankle control rows. Current reports in `studies/surface-refinement/smooth-feet/`
pass native strict checks, saved readback and CAD-derived MuJoCo mesh registration.
The hollow-wall version is now included in the matched complete review above;
the earlier filled outer volumes remain separate experimental controls.

Non-destructive wall experiments rejected the standard 2.5 mm offset: its basic
solid validity passed but strict BOP checks found C0 and curve-on-surface errors.
A separately constructed inset cavity now passes strict checks on both feet,
with minimum native exterior/cavity separation 2.5933 / 2.5909 mm, excluding the
open ankle plane. The original exterior is unchanged, cavity-outside volume is
zero, and saved native `Part::Cut` dependencies reopen correctly. Evidence and
editable experiment: `tmp/smooth-foot-control-cavity/`. This is variable-wall
geometry feasibility, **not a released foot design or mass authority**. Service
splits, claw sockets, mounts, sole/contact hardware, mechanism clearance and
mass/inertia convergence remain required. Earlier failed controls are retained.

**Installed-foot integration now has an explicit failing screen:**
`tmp/smooth-foot-service-screen/report.json` checks four native 0.8 mm-seam
clamshell panels against the saved whole-body mechanical reference. Superseded
old foot walls are excluded explicitly; hardware is retained. Legacy contact
pads overlap the new sole walls, consistent with the known ground-datum
conflict. The inner rod-end/clevis also protrudes through the accepted outer
surface below the ankle rim; this cannot be solved just by hollowing the cover.
No service-path or final mechanical fit pass is claimed.

A local sensitivity study found room for the inner envelope 8 mm rearward and
3 mm lower, retaining the exterior. Analytical follow-up shows that retaining
the old upper crank standoff would reduce rod/motor-case proxy clearance below
zero. A 30 mm standoff gives about 2.99 mm sampled rod/case proxy reserve with
full sampled closure and condition number about 2.20. These are **unadopted
repack hypotheses**, not changed hardware: exact new rod-end/clevis/crank CAD,
mount support, motion, clearance and servicing must be checked before selection.
Evidence: `tmp/smooth-foot-anchor-room/` and
`tmp/smooth-foot-anchor-kinematics/`.

**Exact motion work — current result is still a failed integration screen:**
both new layouts have now been rebuilt and checked over all 81 existing
pitch/roll samples. The first layout retains cover clashes and one rod/bridge
contact. The second moves both anchors slightly lower/rearward and removes
the outer rod-end/clevis cover clashes, but inner rod/cover and two rod/bridge
contacts remain. Neither is adopted. Worst contacts have been independently
rebuilt into an editable native CAD inspection assembly under
`tmp/smooth-foot-repack-motion-v2/contact-inspection/`. The worst inner rod-end
has only 0.995 mm exterior reserve, below the shell requirement; one tube also
escapes the exterior below the ankle rim. Merely enlarging the cavity cannot
solve all of this. The next repack must retain the full motion domain and
preserve appearance, rather than waive these failures.

An independent four-level closed-triangle mass-property check now exercises
the actual saved foot walls. Finest two mesh levels differ by approximately
0.023–0.025% volume, 0.0034–0.0063 mm COM and 0.037–0.042% inertia norm.
Native versus finest volume differs by 0.019–0.020%. These are empirical
convergence observations, not certified error bounds or final material mass.
The generic integration routine has nine analytic/invalid-input tests; all
29 related geometry/fairing/moment tests pass. No physical mass or training
authority has changed.

**Third internal layout:** moving the inner attachment 6 mm toward the foot
centre reduces the full 81-pose screen to two inner tube/cover contacts, one
inner rod-end/cover contact, three tube/bridge contacts and one bearing contact.
This is substantial reduction, **still a failure**. The neutral CAD and exact
worst-contact solids are in `tmp/smooth-foot-repack-motion-v3/`. At the worst
cover cases, the rod end has 3.948 mm exterior reserve and the 12 mm tube has
2.537 mm; this guides local packaging rather than an exterior change.
The generic configuration-driven preparer now supports further hypotheses
without copying another producer for every layout.

Threaded rod connections need explicit design before any stock-diameter
revision: the current simple tube/end envelopes omit adapters and engagement.
Manufacturer research found a smaller metric rod-end candidate, but mounting-
specific articulation remains unqualified. Primary source facts and unresolved
conditions are recorded in `assets/vendor/ankle-rod-ends/source-provenance.json`.
No smaller rod, bearing or material has been adopted.

**Rod connections now have a concrete native packaging candidate:**
`tmp/ankle-rod-connections/ankle-rod-connections-NOT-FOR-MANUFACTURE.FCStd`
contains two machined-body cut features, four complete male rod-end envelopes
and four sourced-size jamnut envelopes. Counterhold flats and blind-bore/
lightening geometry are explicit. Actual catalog end lengths replace the
earlier truncated thread proxies in this separate study. The source-pinned
ledger reserves each nut's height, adjustment and thread bottom clearance;
minimum engagement is at least the manufacturer's 1.5 major-diameter criterion
at the proposed maximum extension. All ten saved part envelopes reopen as
strict-valid single solids, with cut dependencies retained. Neither actual
parts nor full nut-clocking reservations intersect the retained neutral scene.

This is **neutral geometry only**. The full articulated sweep, tool access,
material, thread compatibility/strength, locking procedure and fatigue remain
required. Major-diameter bores stand in for helical threads; no supplier file
or mass adoption is claimed. Both commercial ends are RH in this candidate,
so length adjustment requires pin disconnection and measured recalibration.
Eight engineering ledger tests pass. The body appearance and existing
MuJoCo dynamics are unchanged.

**Internal clearance candidate passed overlap sampling, but lacks enough gap:**
`tmp/ankle-clearance-repack/connection-motion/report.json` completes all 81
pitch/roll combinations over +/-20 degrees at 5-degree increments, with zero
physical, nut/body-clock-envelope or modified-support contact records.
Both roll bearings and their bridge move 4 mm rearward along the unchanged
roll axis, preserving their 44 mm centre spacing. The negative roll journal
has a provisional 8 mm extension. A localized upper cavity relief preserves
the visible foot exterior. Independent saved-CAD readback passes, including
unchanged exterior signatures; minimum native wall separation is 2.5933 mm
left / 2.5099 mm right. Earlier thinner relief variants were rejected.

This is **an unadopted sampled left-ankle geometry result**. It is not a
continuous-path or bilateral-body clearance certificate, minimum dynamic-gap
qualification, bearing/shaft design approval, strength/fatigue result or mass
adoption. Axial retention, service access, manufacturing tolerance and load
cases remain open. The published matched full-body appearance candidate still
uses its frozen earlier inner cavity and retained hidden mechanical reference;
this new module must be carried through complete CAD/simulation integration
and revalidation before adoption. No training has started.

The subsequent complete 81-pose native distance sweep finds a **0.577941 mm**
minimum free-space gap, between rod 2's full foot-nut clocking envelope and
the foot cover at pitch/roll -20/-20 degrees. The closest cover point is on
the original outer ankle rim; thinning only the cavity cannot move that
edge. Thus the overlap result above is not sufficient for adoption. The
passing overlap and completed distance/closest-point states were archived
before their producers were generalized for the next candidate; receipt:
`tmp/ankle-clearance-repack/pre-anchor-revision-archive.json`.

The inward-only v4 anchor hypothesis is rejected by the analytical motor-case
route screen (-0.7562 mm proxy gap), despite linkage closure. Its failed
evidence is retained. A twelve-hypothesis routing comparison is recorded in
`tmp/ankle-anchor-clearance-routes/report.json`. V5 raises both foot-side
anchors 6 mm and shifts them -2 mm along X, retaining lateral spacing, motor
locations, axes, exterior and all 81 poses. Analytical preparation passes
with 2.441561 mm motor-case proxy separation; saved native complete rods
pass ten physical-part readbacks and neutral placement. V5's native-frame
sweep then passes overlap but retains 1.189884 mm minimum cover space.
V6, described at the top, is the later local candidate. Neither candidate is
the published full-body mechanical baseline.

**3 December — smooth finite claws in the complete body:** the latest
unadopted body candidate is now under
`design/character-exterior/studies/surface-refinement/smooth-claws/`.
It includes arms-down and bent complete native CAD assemblies, the matching
MuJoCo model, paired comparisons and a six-second / 72-frame pose clip.
Six finite B-spline claw shells replace the earlier planar wedges. The
component's saved profile/loft/cut dependencies respond to edits and restore
correctly. Both complete poses pass 401 native shape checks, including retained
references rather than 401 physical parts.

Native wall measurement caught and rejected a 1.339 mm thin-wall control.
The current minimum is 2.243400 mm, excluding the rear opening planes of
the hollow claws. Independent delivered-CAD retessellation versus compiled
MuJoCo gives maximum sampled surface distance 0.117733 mm; all eight matched
texture-free foreground views exceed 98.702% overlap. A vertex-only comparison
was unsuitable for differently tessellated curved surfaces, and image hole
filling falsely filled the inter-leg gap when projected feet touched. Both
rejected controls are archived. The corrected checks retain the original
geometry, compare triangle surfaces, and preserve foreground gaps.

Visual inspection confirms the planar crown facets are removed. The brown
foot remains angular; claw-root seams, underside transitions, removable mounts,
material/compliance and mass/contact adoption remain unfinished. Whole-body
torso/shoulder/cuff finish and functional hand integration are still required.
The clip is kinematic, with zero physics steps; no balance, gait or training
claim. **Original goal active and incomplete; user visual approval still
required before training.** The earlier complete finite-forearm body remains
available as the comparison/control and was restored in the user's CAD window.

**Next foot work is driven by the appearance datum:** the actual simulation
floor is Z = 10 mm, while the source character starts at Z = 0 mm. Current
rendered foot skin reaches 9.72 mm below that floor; claw tips reach 1.03 mm
below it. Physical pad boxes meet the plane. This is a failed alignment screen,
shown in the HTML, not training-ready geometry. Evaluate sole hardware/contact
at the original character datum before altering the approved exterior to suit
legacy hardware. The sole's yellow badge and inner heel badge are separate
source regions. New smooth brown-foot sections are measured, but their 11.10 mm
maximum radial design change needs visual evaluation; no physical wall,
ground change or foot/claw mount is yet adopted.

**3 December — resumed; hand retention and servicing candidate saved:** the
left-hand study now has a fixed journal with a locating pilot, a flanged
bearing, removable steel retaining plate, flush M2 fasteners and a separate
M3 inner-race clamp. The accepted complete-body exterior is unchanged. These
parts have not been adopted into the complete-body CAD, dynamics or mass model.

Carrier revision 17 replaces bulky round crossbars with finite flat webs and
leaves at least **2.051639 mm** to the neutral hand boundary. That reserves
space; it is not a manufactured shell, print tolerance or full moving-cover
qualification. The flange pattern now accommodates sampled tool reservations
after central motor removal; that removal itself, covers and wiring are not
qualified. The Wera reference uses published overall dimensions, not invented
individual arm lengths.

Retention revision 06 passes 42 native saved-shape checks and 2,356 candidate
overlap comparisons across four poses. Filled rotational envelopes prove the
plate/M2-fastener-to-fixed-carrier clearance for every spread angle, with
minimum nominal bound **0.707107 mm**. This is not a full-hand motion or load
certificate. Earlier projecting cap heads collided during convergence and
were replaced by flush fasteners; the failure controls remain archived.

Given removal of the M3 clamp screw and upper spacer, both open finger units
have certified nominal 0–20 mm journal-axis extraction paths over 616 pairs.
The left service endpoint is also saved in native CAD (39 readbacks) and
independently matched in MuJoCo. Fits, force, thread disengagement, skins,
transmission, full arm/body access and technician clearance are excluded.
The M3 nut has an anti-rotation pocket; anti-drop retention remains unfinished.

The changed metal/hardware subtotal is **50.303 g at estimated densities**,
excluding retained links/fasteners, bearings, motors, covers and transmission.
Purchased NMB bearing mass and ordering suffix remain unresolved. Do not add
the earlier carrier subtotal again. No whole-body mass or inertia adoption.

The [hand review](../full-appearance-review.html#hand-spread-retention) contains
assembled, underside, transparent, exploded and service views plus both native
assemblies. Publication resumed successfully: 353 artifact records pass the
freshness audit, 557 local HTML targets resolve, and 25 related tests pass
(plus seven subtests). New review snapshots bind images, reports and CAD to
one content-addressed state; subsequent experiments cannot silently swap media
under old measurements. The HTML replacement is atomic.

Next: matching jointed hand CAD/simulation with the character exterior;
actuator mounts, transmission, returns/stops and contact pads; cover and full
motion clearance; grasp physics and separate bracing/impact load cases; and
mass reconciliation. Whole-body finish, practical mechanics and service work
remain part of the original goal. User visual approval is required before
training. **The goal remains active and incomplete; no training has started.**

**2 December — finite hand load-carrier trial:** a replacement native solid
connects the wrist flange, preserved central clevis and outer spread supports
around three palm drive reservations. Two additional layouts were evaluated:
the first rearward shift fails the 2 mm exterior reservation; the refined
shift passes. There are now twelve layouts, ten failed and two conditional
package passes. Earlier layouts and carrier failures remain archived.

Carrier revision 08 includes a 16 × 33 × 2.4 mm central web beneath the motor,
added after an isolated beam sensitivity flagged the thin round branches.
It passes the stated neutral fit checks: full hand envelope,
added material inside the occupied palm, no represented neutral hardware
overlap, and minimum 2.016827 mm carrier/package gap. The retained central
clevis extends into its finger and fails the artificial palm-only cut,
recorded separately; its full-hand containment passes. Four saved mechanism
poses have no carrier overlap in 88 comparisons. This is sampled geometry,
not a continuous sweep or a practical load rating.

Native CAD, matching static MuJoCo views, per-part volume/COM/inertia estimates
and diagnostics are in the [carrier review](../full-appearance-review.html#hand-load-carrier).
The isolated web sensitivity reduces the 5 N tip-deflection estimate from
0.490–0.613 mm for the round control to 0.043–0.054 mm for the web, with an
assumed 60–75 GPa modulus. This is not assembly FEA or a strength/impact result.
The carrier and two pins total 25.822 g at estimated densities. The web,
junctions and actual palm contact load path still need qualification.
Pin retention, mounting/tapping/fasteners, drive
mounts, transmission, stops, pads, shell wall allowance, wrist rotation,
continuous motion, stiffness and separate bracing/striking assessments remain.
No complete-body mechanics, mass, contacts or exterior were adopted; no training.
The latest complete-body CAD was opened in the user's existing FreeCAD window.

**2 December — conditional hand-drive packaging found:** ten neutral CAD
layouts were checked without enlarging the character. Nine fail. One refined
split layout fits three finger-flexion packages in the palm and the convergence
package in the forearm, with minimum reference-boundary clearance 2.345 mm.
All packages clear each other and 63 remaining represented hardware/cover
solids. This case explicitly replaces the obsolete palm frame; retaining that
frame still clashes. A new load carrier must therefore be designed, not assumed.

Actual supplier drawing/configuration evidence resolves 26 mm output-side
versus 29 mm idler-equipped depth. The chosen *package study* omits the opposite
idler objects explicitly; it does not select an actuator, metal horn or spool.
The saved study passes 256 shape readbacks across all cases and independent
static mesh/frame checks. Current figures and evidence are in the
[hand-drive chapter](../full-appearance-review.html#hand-drive-packaging).
No frame, mounts, transmission, wrist/finger sweep, grip or load capability
is qualified; neither the exterior nor training mass/contact model changed.
Next: build the replacement wrist-to-finger load carrier, actuator retention
and a serviceable transmission around the reserved spaces, then check motion.

**2 December — finite forearms now in the complete CAD/simulation body:**
the newest arms-down and bent native assemblies include the four finite cover
solids and a source-derived cream/stripe finish. Exactly 64 old forearm
triangles per side are removed; other body vertex/UV/bone fields remain
unchanged. The body retains its torso, shoulders, eyes, hands, lower-leg bands
and claws. A six-second, 72-frame kinematic clip and eight matched CAD/MuJoCo
views are in the [latest complete-body review](../full-appearance-review.html#finite-forearm-body).

Both native assemblies pass 395 saved BRep checks, including retained
reference objects, not physical part counts. The independent delivered-file
comparison also checks cover normals, UVs and exact embedded texture pixels.
It caught a real OBJ V inversion before publication; the corrected export
passes. Maximum body/cover coordinate errors are 0.000211031 / 0.000017917 mm,
and the minimum outline overlap is 98.2566%. These concern pipeline
registration, not printing accuracy or appearance acceptance.

Close-up inspection still finds unfinished brown wrist/palm and upper-arm
transitions. Native ellipse endpoints differ from source polygon boundaries;
sealed junctions and complete motion clearances are not qualified. Retention,
functional-hand integration, whole-body finish/mechanics and mass reconciliation
remain open. Cover mass/contact is not adopted; no training has started.
The user's original FreeCAD document/camera was restored, and temporary CAD
documents/editor tabs were closed.

**2 December — finite, removable forearm covers:** four real closed CAD
solids now follow fitted source sections, with three deliberate physical
grooves per forearm informed by the painted stripes. This records the component
stage preceding the whole-body integration above. Minimum wall separation is 1.550 mm
for the 2 mm radial construction; the nominal panel seam is about 0.364 mm.
Bare cover mass totals 135.808 g at candidate EOS PA 2200 nominal density,
excluding finish, retention and attachment hardware. Per-part COM/inertia
and an explicitly provisional ±15% mass allowance are recorded.

The first hatch placement was forward-facing and was rejected and archived.
The corrected rear hatch/pull is checked against the actual full-body CAD
front/rear camera frame. Both hatch/front-wrap pairs pass a continuous 60 mm
removal-path certificate, with a minimum certified nominal bound of 0.295 mm
against a 0.25 mm reservation plus numerical guard. Internal hardware, wires,
fasteners, tools, the rest of the body and print tolerances are excluded.

Twelve component views include pure front, rear, three-quarter and end views
in assembled, bent and exploded poses. Exact native parametric normals remove
spurious preview shading patches without changing the native geometry.
Twelve bilateral part/pose checks match compiled simulation links within
0.000018 mm. These are registration checks, not a print accuracy claim.
All 156 comparisons against the represented same-side legacy neutral arm
hardware meet the 2 mm nominal reservation. That excludes new hand drives,
wiring, moving clearance and service past hardware. Retention, completed
interior packaging, end transitions and complete-body adoption remain
unfinished. See the [forearm component chapter](../full-appearance-review.html#forearm-cover-design).
No training or physics mass adoption.

The actual ROBOTIS XL/XC-330 supplier STEP is also now cached and imported
into native CAD. Fifteen leaf shapes pass save/readback; seven fail the
stricter BOP check, recorded without healing. Its represented accessories
extend the full package to about 29 mm depth, beyond the 26 mm catalog box.
This is a source/reference improvement for hand-drive packaging, not an
actuator choice or a qualified purchased-part interface.

**1 December — complete-body spline-band candidate saved in CAD and MuJoCo:**
the measured lower-leg profiles now appear on the whole character in both
arms-down and bent native assemblies, with eight matched CAD/simulation views
and a six-second motion clip. The existing hip/knee/ankle skin influences and
texture are retained. The profile crosses both knee and ankle, so it is not
treated as one rigid part fixed to the knee.

Adaptive refinement produces 99,316 triangles. The final sampled approximation
error is 0.199895 mm at the tested edge/interior points. A 5 mm quintic end
transition preserves source interfaces; it is explicitly different from the
pure spline profile there. The source circle-fit residual is separate. Source
UVs/weights and geometry outside the edit remain unchanged. Existing 140
boundary edges and source winding/nonmanifold invariants are preserved; this
does not make the character a watertight manufactured shell.

Both saved native files pass 391 BRep readbacks, including two hidden neutral
spline design references (not new physical parts). Delivered CAD coordinates,
UVs and triangle indices match compiled MuJoCo: max 0.000211031 mm coordinate
error, minimum CAD/MuJoCo outline overlap 98.260%. These are pipeline checks.
Separate previous-source comparisons show 99.371–99.926% body-outline overlap
and up to 5.405 mm original-vertex motion near the ankle. Source/candidate
ankle and bent-band close-ups were inspected, along with the approved Nov 3
render and official color reference. The bands are visibly rounder; remaining
foot/claw, shoulder/arm, palm and joint finish defects are not accepted.

Open the [latest full-body review](../full-appearance-review.html#assembled-band-body).
The new files are under `smooth-band-profiles/assembled-candidate/`; the prior
body/control files remain intact. No physical flexible bellows, walls,
attachments, clearance, material, mass or dynamics adoption. Functional hand
studies remain separate. Appearance approval is still required before training.

**1 December — continuous rigid cover/palm path and actual spline bands:**
all six revised rigid finger covers clear the occupied palm reference along
linear independent-joint interpolation from neutral to parallel-wrap, wrist
fixed. The native checker certifies 63 intervals using 132 midpoint/endpoint
evaluations and conservative serial-chain displacement bounds. Minimum
certified nominal gap is 0.554 mm against a 0.5 mm reservation plus 0.001 mm
numerical guard. This excludes other part pairs, real joint coverings,
tolerances, drive coupling and loads. A six-second, 72-frame decoded motion
clip is in the [hand chapter](../full-appearance-review.html#functional-hands).

Lower-leg curvature now also has an actual native rational-spline candidate:
22 measured sections per side, represented by 84 sewn smooth span faces per
leg. Native BOP checks and save/readback pass. The same tessellation is shown
in an isolated neutral MuJoCo preview. These are outer surfaces, not finite
walls or physical bellows, and have not replaced the complete-body CAD.
Their uniform cream preview is not an adopted finish. Source fit residual,
numeric registration and tessellation settings are reported separately in
the [whole-body finish chapter](../full-appearance-review.html#whole-body-finish).

Next: complete the hand's concealed root/PIP coverings, attachments, palm
support and transmission; verify all represented part pairs along usable
motion. Integrate and visually review actual curved band geometry with the
complete body before deriving physical walls and flexible attachments.
Whole-body finish, servicing and mass reconciliation remain open; no training.

**1 December — rigid root-cover revision:** the selected parallel-wrap closure
now has zero rigid-cover overlap with the occupied palm reference. Exact native
proximal gaps are 8.843 / 4.436 / 8.610 mm. The six revised covers are verified
subsets of the prior pieces, so the selected pose retains the prior interpart
clearance and the separate own-PIP certificate. Sixty native object readbacks
and twelve CAD-derived MuJoCo mesh/frame checks pass. The six left covers total
53.027 g estimated; soft bridges, pads, mounts and the rest of the hand are
excluded. The complete body still has fixed fingers; no dynamics adoption.

The neutral and selected closure renders were inspected: the rigid openings
and exposed mechanisms are visibly unfinished. Next verify the intervening
motion and design replaceable, concealed root/PIP transitions with actual
attachments, followed by palm support and transmission. This selected endpoint
does not establish full-range clearance, a grasp, body support or impact
capability. Current images and native files are in the existing
[hand chapter](../full-appearance-review.html#functional-hands).

**1 December — closure geometry and palm/root interface:** five new poses now
clear all 29 represented left-hand parts against one another. The preserved
failed control still reproduces its two neighboring-finger clashes. All 174
mesh/frame checks and 180 native pose-object readbacks pass. These are geometry
studies with independent joints and zero physics steps, not driven or supported
hand motions.

The parallel-wrap pose has distal-cover gaps of 2.576/4.573/1.987 mm to the
original palm exterior. Its three rigid root covers still overlap the occupied
palm reference. Red crossing witnesses confirm root-interface work on the
source exterior; the reference is not a real solid palm or mass component.
The next step is concealed MCP/root articulation, actual palm-wall openings,
soft bridges/pads, a palm/wrist support frame and stops. Full closure paths,
tendon coupling, servicing, loads and bilateral/full-body integration remain
unqualified. See [the updated hand review](../full-appearance-review.html#functional-hands)
and the [closure-study notes](../../../design/character-exterior/studies/articulated-hands/README.md).

**1 December — finite finger covers and continuous own-joint clearance:** six
real rigid wall pieces now follow the source finger surfaces. The first set
failed deep-flexion checks. Directional palmar PIP relief removes those
same-finger clashes while preserving the dorsal contour; revised sampled
cover/hardware and cover/cover counts are 0/0/0/2 in
open/converged/curled/closed-trial. Two neighboring distal covers still clash
in the closed trial. A supported closure is not yet designed.

The six revised left-hand covers total 58.642 g estimated, excluding all soft
transitions, mounts and other hand parts. Their actual saved native geometry
registers in MuJoCo within 0.000003430 mm across 24 part/pose comparisons.
Analytic native support bounds certify each finger's own rigid PIP cover pair
through 0–130°, with a conservative 1.6886 mm nominal gap. That narrow proof
excludes neighboring fingers, root joints, palm, hardware, soft skin,
manufacturing tolerances and loads. Joint bridges/pads, attachment, minimum
wall, servicing and full appearance remain unfinished; no mass or dynamics
adoption. See the existing [hand chapter](../full-appearance-review.html#functional-hands)
and [study notes](../../../design/character-exterior/studies/articulated-hands/README.md).

The whole-body CAD/MuJoCo views were re-inspected against the approved Nov 3
render and official color reference. Character identity and palette remain
consistent; CAD shading, remaining faceting/band profiles and physical shell
integration still need work. The complete body retains fixed fingers until
the hand candidate is qualified and integrated. The full goal remains active,
with appearance approval required before training.

Next hand action: solve a collision-free closure against the neighboring covers,
represented mechanism and a deliberate palm/support geometry; then design
concealed soft bridges/pads, retention and service access. Keep the four failed
diagnostic poses as controls rather than editing them into apparent successes.
Reuse the saved native cover pieces for iteration; regenerate the expensive
source/cavity construction only when those inputs change. Whole-body finish,
servicing, bilateral integration and full mass reconciliation remain in scope.

**1 December — functional-hand mechanisms, goal still active:** the separate
left-hand native prototype now contains 23 represented parts, including two
nominal sourced bearing envelopes. Outer spread pivots sit 15 mm toward the
palm from the flexion axles. Both hands pass 222 independent kinematic frame
checks. All represented native parts fit in the open/converged occupied
envelopes with minimum outer-surface gaps of 2.273/2.462 mm, exceeding the
provisional 2 mm skin-space reservation. Four sampled native hardware poses
have zero represented-part overlaps; this is not continuous or loaded motion.

Actual saved native parts now appear on the corresponding left-hand MuJoCo
links: all 92 part/pose comparisons pass within 0.000005208 mm. The diagnostic
meshes have zero mass and contacts disabled; no dynamics were adopted. The
represented 62.019 g subtotal excludes the palm frame, fixed spread shafts,
retention, drives, transmission, covers and other full-hand components.

**The main unresolved hand issue is physical joint covering:** curled and
closed source-derived skins self-intersect and reach 5.864× local stretch.
Independent proper-crossing localization records 219/918 triangle pairs in
curled/closed poses, involving root and PIP regions on all three fingers.
They are explicitly failed candidates, not functional grasp results. Finite
phalange covers and joint transitions, supported shafts/retention,
tendons/returns/stops, servicing, object contacts and separate brace/impact
loads remain to do. See the consolidated
[hand study notes](../../../design/character-exterior/studies/articulated-hands/README.md)
and the hand chapter in [the review](../full-appearance-review.html#functional-hands).
The complete whole-body CAD still has fixed fingers. Whole-body finish,
physical shells, service/clearance, BOM/inertial reconciliation and user visual
approval remain required before training. The user-opened CAD GUI was left
alone; all new CAD work ran headlessly with two-core limits.


**28 November — whole-body exterior refinement:** the updated goal explicitly requires premium finish across every visible region and actual geometry refinement. The newest whole-body curvature candidate is saved in CAD and MuJoCo under `design/character-exterior/studies/surface-refinement/whole-body-regions/`; saved native skin registration error is at most 0.00021104 mm and eight outline checks pass. Forty-two regional comparison views cover hands, feet, bands and torso in three poses. The original accepted model remains unchanged. Palms/finger roots, bands, ankle transitions, shading, physical shells, clearances and mass still require work. The top chapter of the HTML review distinguishes candidate evidence from approval. No training.

## Mounted pupil-camera candidate — 28 November

The hidden hood and four-part service-revision candidate pass nominal native checks. Candidate 3 preserves the exterior, eye artwork, optical covers/liners, camera poses and fixing centers. Its 0.8 mm panel/lip, 1.3 mm rails and 8.2 mm lip outer radius have zero reported conflicts; camera-side gaps are 0.49 mm on both sides and liner gaps are 0.4872597/0.4901938 mm. Revised optical checks pass 98,784 rays with none blocked.

The new rear-hook route (rear 2 mm, down 4 mm, then rear 420 mm) now has continuous translation certificates at 0.1 mm nominal running gap, except the explicitly partitioned core-pad/cross-tie and rear-locator contacts. The screen covers both units with the opposite unit installed in the fixed arms-down assembly. It records 4 driver checks, 4 continuous screw-envelope sweeps covering 64 screw positions, 132 moving-part/phase records for 48,048 fixed-part intervals, and 122 configured unit positions; all six analytic controls pass. Complete service remains unqualified. Hands/handles, supports, live FFC routing, rear closure, positive axial nut retention, tolerances, strength and hardware qualification remain open.

The estimated selected mounts/cross-tie baseline is 142.566734 g; the four-part revision delta is −0.1640034 g, excluding cameras and the full body. Existing bent views are baseline evidence only; the latest full-character images and appearance review are still pending. No training, manufacturing release, mass/dynamics adoption or appearance approval is claimed.

## Mounted pupil-camera candidate — 27 November (historical)

The current complete CAD assembly includes 50 new mount parts, black camera surrounds and a revised upper cross-tie. The same geometry appears in MuJoCo; 52 native-derived meshes register within 0.000062 mm. All 98,784 retained aperture rays avoid the mounts, and the original character/eye artwork is preserved. The six-second clip is kinematic, with no adopted mass/dynamics or training. The sampled replacement path passes four driver, 64 screw-withdrawal and 104 unit-position checks. Hands, cables, the rear closure, manufacturing tolerances and positive axial retention of loose nuts remain open. Selected mounts plus the revised cross-tie total 142.567 g at provisional densities, a 45.367 g increase over the original cross-tie alone. This is not whole-robot mass.

See [current camera engineering notes](../systems/eye-camera-window-cartridge.md), the mounted-camera chapter in [the HTML review](../full-appearance-review.html#mounted-pupil-cameras), and [reproduction records](../operations/reproducibility-record.md). Whole-body articulation, practical covers/service closure, full mass/load qualification and visual approval remain required.

**26 November, current pupil-camera candidate:** both complete Standard camera references now sit inside the original black pupils, removing the earlier extra off-pupil dots. Matching whole-body CAD/MuJoCo views and a six-second body/face clip are saved. The integrated native reopens with **339 shapes and 56 meshes**; covers, liners and expanded stepped camera envelopes clear the **332 represented hardware/front-cover obstacles**. The original source body, brown surround and their UV/material/bone bindings are unchanged. White-print projection changes at most **0.059 mm** along the local normal.

The initial 7.5 mm flat optical zones passed point rays but failed 16 finite-aperture cases; that complete state is immutably archived. Enlarging the flat radius to 8.5 mm fixes the sampled defect: **0 failures across 144 cases / 98,784 rays**, retaining both ray families, center plus eight inferred aperture-boundary origins, and every assumed 0/2/4/6 mm recess. These are nominal geometric sensitivity checks, not camera calibration or hardware optical approval. All 12 approved reference PNGs remain unchanged; the dependency audit covers **243 records with zero issues**.

**Next:** fitted black camera surrounds, rigid core mounts/fasteners, adaptation of the hidden mask flange and clamps, then complete camera/mask replacement and cable/tool/hand paths. The Standard camera's narrower field leaves a large upright near-foot ground blind area; downward sensing/posture coverage must be included in the later perception architecture. Broader body servicing, articulated clearances, mass/physics reconciliation, manufacturing/load/thermal/tolerance qualification and visual approval remain open. **The full goal is active; no training.** [Current review](../full-appearance-review.html#pupil-camera-mask) · [Eye-system notes](../systems/eye-camera-window-cartridge.md#current-candidate-standard-cameras-inside-the-original-pupils--26-november).


**Retention follow-on, separate left-side prototype:** an integral rear PC flange now captures behind the brown face without nominal overlap or visible front screws. A 1 mm rearward liner revision removes its initial clash. Nine sampled pane positions over the first 40 mm clear 334 represented obstacles after stated camera/shroud/liner removals. The left cover estimate rises by 1.95 g. This is not merged into the full-body CAD/MuJoCo candidate; clamp fasteners, the preceding camera-removal sequence, wiring/hands, gasket mechanics, strength and complete servicing remain open. The [review includes an actual CAD section](../full-appearance-review.html#planar-optical-mask).

**26 November, latest flat optical zones:** the faceted glazing exposed an 8.48° ray-direction jump, so a new bilateral native revision adds continuous flat viewing zones inside the dark masks. All 10,976 sampled Snell-refracted rays now transmit and clear the opaque ink/liners, with direction change reduced to numerical noise. The left sampled front-surface change is at most 0.825 mm inside the dark region; white graphics and mask outlines remain unchanged. The complete 341-shape/60-mesh CAD and matching MuJoCo views plus a labelled six-second body/face clip are saved. Four-view outer-outline alignment is at least 98.42%; masses/COM/inertias are reconciled without dynamics adoption. The three-point PCB-support probe now verifies actual nominal seat contact, but is uninstalled. **Next: concealed whole-mask retention, camera clamps/core attachment and actual replacement/tool/cable paths, followed by optical/finish samples and broader body qualification.** Appearance remains unapproved; no training. [Latest review](../full-appearance-review.html#planar-optical-mask) · [Current engineering notes](../systems/eye-camera-window-cartridge.md#latest-revision-flat-optical-zones-inside-the-continuous-masks).

**26 November, continuous eye-mask study:** resumed the user-interrupted rebuild and verified a complete 341-shape CAD assembly plus all 60 retained meshes. Two real tinted covers and two opaque rear liners replace the visible circular-window mechanism; corresponding meshes and source-derived white ink are in MuJoCo. All 10,976 unrefracted sampled rays cross the covers and clear the opaque parts. Covers/liners total about 120 g; the selected eye/front-cover replacement adds 42.5 g, with full dimensions, COM/inertia and sources in the new ledger. Matte/sorted transparency fixes the CAD capture's asymmetric glare/order artifact. These are packaging/appearance candidates: camera concealment, mounts, whole-mask attachment, service paths, optical samples, tolerances and structural qualification remain unfinished. The approved source remains unchanged. No training. See the [visual review](../full-appearance-review.html#continuous-optical-mask) and [current eye notes](../systems/eye-camera-window-cartridge.md#current-continuous-optical-mask-candidate--26-november).

**23 November, preferred seam variant:** actual removable eye-panel seams now follow the dark masks; fixed brown surrounds integrate into the torso cover. All 357 saved native shapes and 56 colored camera meshes reconcile. The complete body source is unchanged, and all 3,168 sampled bright-eye points are preserved. Six tool corridors and 144 nominal withdrawal samples pass against the represented 331 hardware parts and revised covers. The removable-eye subtotal is 77.392 g, with material transferred into the fixed cover; eye + front-cover contribution remains approximately 570 g. The new [selected BOM/COM/inertia ledger](../../../design/character-exterior/studies/eye-service/mask-seam/mask-bom-reconciliation.json) includes native dimensions and confidence fields. Camera concealment, whole-mask fastening, finishing, manufacturing split, structural/tolerance qualification and wiring remain open. See the [updated visual review](../full-appearance-review.html) and [eye notes](../systems/eye-camera-window-cartridge.md). No appearance or training approval is claimed.

The same seam candidate now has a [six-second motion review](../../../design/character-exterior/studies/eye-service/mask-seam/physical-eye-motion.mp4), with all 108 frames decoded and source registration checked on every frame. It is labelled as kinematic interpolation with no physics steps or training. The HTML navigation links directly to the latest face candidate and its comparison, video and selected BOM.

**23 November: physical eye-window candidate now rendered with actual openings.** The current 22-part eye assembly has a 134.958 g estimated subtotal; cutting its service outlines from the finite front cover removes another 1.397 g of assumed PA12. Native geometry and nominal local/full-body service reports pass their stated scopes. Original textured source triangles are clipped by the saved native cutters and rendered in MuJoCo in three poses/four views. The interpolation error from preserving the four affected mixed-weight triangles is below 0.00008 mm in those poses. Complete assembled CAD independently reconciles all 357 saved BRep shapes, both shifted supplier camera meshes and both textured scene buffers. Four matched CAD/MuJoCo silhouettes agree by 98.728–99.086%; this measures camera/outline alignment, not artistic acceptance. Inspection shows the clear camera ports still reveal supplier-reference geometry too visibly: baffles, carriers and optical finish must be resolved before appearance adoption. The original accepted face is unchanged, and training remains unauthorized. See [current eye notes](../systems/eye-camera-window-cartridge.md).

**Both shoulder interfaces installed; complete native assembly reconciled.** The [latest editable assembly](../../../design/character-exterior/studies/canted-yaw/character_bilateral_interface_review.FCStd) now contains both revised shoulder mechanisms. The [full saved-assembly reconciliation](../../../design/character-exterior/studies/canted-yaw/bilateral-assembly-validation.json) checks333 hardware parts against their actual posed native sources: all pass, with no extra IDs, no retired shoulder comparison parts, and unchanged exterior-node buffers. The [latest interior](../../../design/character-exterior/studies/canted-yaw/cad-bilateral-interface-cutaway.png) shows both revised sides. The assembled CAD image remains pixel-identical to `cad-assembled.png`; all12 canonical MuJoCo images remain unchanged.

The right candidate has67 valid saved single-solid parts and clears five actual asymmetric source-surface poses with3.753 mm minimum gap. Right distal-frame symmetric difference is zero. Nominal purchased motor/coupler envelopes match proper rigid placements of the same catalog units; no mirrored commercial motor is assumed, and standard RH fasteners/taps remain RH. Actual connector/asymmetric supplier details are still unmodeled. [Right geometry](../../../design/character-exterior/studies/canted-yaw/right-geometry-symmetry-validation.json) verifies98 parts including all45 moving right-arm pieces;31 retained distal counterparts additionally have zero symmetric BRep difference. [Independent MuJoCo kinematics](../../../design/character-exterior/studies/canted-yaw/right-kinematics-validation.json) verifies2106 frame comparisons across351 states with zero reflection error, supporting reuse of pinned left self-shoulder collision evidence. This does not establish whole-body/exterior contact across351 states. [Actual right service/walls](../../../design/character-exterior/studies/canted-yaw/right-service-wall-screen.json) pass13 driver reservations,33 module-withdrawal samples and67 parts versus26 neutral finite cover regions. No dynamics or manufacturing adoption.

Next body work: export the reconciled CAD/frame data for simulator interchange, resolve physical cover rest shapes/folds/seams and service attachments, then whole-body clearances, load/material/actuator qualification and complete mass/inertia adoption. Current grey retained mechanisms are not a blanket engineering approval.

**Broader handover scope confirmed by user,21 November.** After this body-design goal and visual approval: common-embodiment Isaac/MuJoCo interoperability as appropriate; indoor surfaces, ramps/obstacles, arenas and Tokyo-style street environments; then reproducible early balance/basic-motion runs and dev views before the user takes over. The current goal still ends at the reviewed design and articulation checks, not learned locomotion. Do not create an independently designed Isaac robot or substitute primitives for the approved exterior.

**Revised left carrier clears the combined grid.** The [current carrier motion report](../../../design/character-exterior/studies/canted-yaw/carrier-route-motion-screen.json) reports **0/351 clashing snapshots**, with **3.283 mm minimum running gap** to the changed carriers, exceeding the nominal 3 mm target. It rechecks every changed carrier/moving-arm pair on the full parent grid and pins unchanged-pair evidence to the original report. Both carrier solids are valid/save-reopened and have zero mutual common volume. The post moves to local Y−22 mm; a 2 mm radial taper over 8 mm axial height relieves the bottom output-bearing rim below its retaining-hole band. The original zero-offset construction has zero symmetric-volume difference to both baseline carriers. The −18 mm post and short-relief trials were rejected for inadequate running gap, not silently accepted.

[Latest complete native CAD](../../../design/character-exterior/studies/canted-yaw/character_carrier_route_review.FCStd) · [Interior cutaway](../../../design/character-exterior/studies/canted-yaw/cad-carrier-route-cutaway.png) · [Carrier geometry](../../../design/character-exterior/studies/canted-yaw/carrier-route-screen.json). Current neutral [service](../../../design/character-exterior/studies/canted-yaw/carrier-route-service-screen.json) and [finite-wall](../../../design/character-exterior/studies/canted-yaw/carrier-route-wall-screen.json) checks pass. The [strict appearance gate](../../../design/character-exterior/studies/canted-yaw/appearance-mechanics-regression.json) verifies all twelve canonical MuJoCo PNGs unchanged and the latest assembled CAD image pixel-identical to the preceding restored complete-character reference. The [six-second exterior clip](../../../design/character-exterior/studies/canted-yaw/motion-extremes/arm-range-review.mp4) and twelve extra PNGs show six arm extremes using the actual MuJoCo skin; these are kinematic, not training or elastic-cover evidence.

The successful descendant run is `tmp/character-rebuild-20261121T123617Z/run-report.json`. Rebuilds now limit their own inherited process affinity to four logical CPUs and numerical libraries to two threads. The motion checker reuses only identical upstream-link rigid states, independently verified in MuJoCo across351 configurations with zero frame error (`tmp/carrier-rigid-state-cache-check.json`). All31590 changed-pair sample entries are accounted for:18954 unique evaluations plus12636 identical-state reuses. No canonical dynamics, training, structural or manufacturing adoption. Next: reopen/verify the complete native assembly, integrate the right pitch/arm interface, then physical covers/service seams and complete-body load/mass qualification.

**Superseded carrier combined-motion failure.** The [expanded scan](../../../design/character-exterior/studies/canted-yaw/pitch-interface-motion-screen.json) tests 351 combinations: pitch −100°…+90° every 5°, elbows 0°/60°/120°, and sweep −25°/0°/+25°. It finds **12 clashing snapshots**, all +25° sweep with high elevation. The zero-sweep subset stays 0/117. Root, fork and recessed root screws hit the fixed negative-X output-bearing lug/post. Collision locations are retained in `tmp/combined-shoulder-clash-locations.json`. [Carrier revision candidates](../../../design/character-exterior/studies/canted-yaw/carrier-route-spec.json) preserve the exterior and requested motion range; they are not built or passed yet. The next experiment moves that output post rearward in the local yaw frame with matching upper bores and a revised ring-to-lug web. Do not inherit the zero-yaw pass as a complete motion pass.

The [finite-wall check](../../../design/character-exterior/studies/canted-yaw/pitch-cover-wall-screen.json) passes for 67 current left shoulder parts against 26 finite cover regions: 102 bounding-box candidate pairs, zero wall conflicts in the neutral T-pose. Moving/folding covers remain unqualified. The expanded six-stage rebuild is `tmp/character-rebuild-20261121T120107Z/run-report.json`; the separate wall/audit/HTML run is `tmp/character-rebuild-20261121T120854Z/run-report.json`. Both preserve all twelve MuJoCo appearance PNGs. The dependency audit validates freshness, **not** the failed motion gate.

**Physical arm connection candidate, 21 November.** The [new native complete-character assembly](../../../design/character-exterior/studies/canted-yaw/character_pitch_interface_review.FCStd) includes the keyed arm fork, four recessed root screws, split clamp, extended motor journal, relocated bearing, positive inner-ring stack and removable motor module. Its 38 parts save/reopen as valid single solids. [Geometry checks](../../../design/character-exterior/studies/canted-yaw/pitch-interface-screen.json) find no unexpected neutral or five-pose internal intersections, with at least 3.753 mm to the unchanged exterior. The 45 moving-arm parts clear all 117 zero-yaw pitch/elbow snapshots. [Neutral servicing](../../../design/character-exterior/studies/canted-yaw/pitch-interface-service-screen.json) clears 13 driver reservations and 33 module-withdrawal samples after the specified removals. The whole-motor translation and unrelieved sleeve were rejected and corrected rather than excluded from checks. The complete assembled CAD render is pixel-identical to the preceding exterior render; all twelve MuJoCo appearance PNGs are byte-identical. Rebuild evidence: `tmp/character-rebuild-20261121T115452Z/run-report.json`, six stages, dependency audit PASS. Actual handles/hands, covers, wiring, safe supports, stuck-joint procedures, combined-motion clearance, manufacturing, fits/preload, loads/fatigue, right-side integration and complete mass/inertia adoption remain open. No training.

**Routed root closes the sampled elevation clashes.** The [actual routed-frame rerun](../../../design/character-exterior/studies/canted-yaw/pitch-motion-routed-screen.json) now reports 0/117 clashing snapshots. The requested range remains −100° to +90° at 5° increments, with three elbow settings. The [7 mm root candidate](../../../design/character-exterior/studies/canted-yaw/arm-root-route-screen.json) also clears five appearance poses with at least 3.753 mm to the unchanged source surface. Distal geometry is preserved; the evaluated spine is 116.5 g by provisional density. [Native CAD](../../../design/character-exterior/studies/canted-yaw/routed_arm_root_candidate.FCStd) · [Route view](../../../design/character-exterior/studies/canted-yaw/cad-arm-route.png). Arm-seat connection, manufacturing, tolerances and structural qualification remain open. The six-stage descendant rebuild passed its dependency audit and kept all twelve MuJoCo appearance PNGs byte-identical. Covers, combined sweep, cables, whole-body contact, loads and training adoption remain unqualified.

**Superseded original-root gate.** The 117-snapshot scan found 75 clashing poses with the original four-rail motor support. Moving its four supports behind the swept sector reduces this to 12: the original upper-arm root hits the sweep-bearing carrier/hub at +75° to +90°, for all three tested elbow settings. The [complete results](../../../design/character-exterior/studies/canted-yaw/pitch-motion-screen.json) and HTML explicitly show this failure. The requested range has not been narrowed. The next internal routing candidates are recorded in [arm-root-route-spec.json](../../../design/character-exterior/studies/canted-yaw/arm-root-route-spec.json); the accepted exterior and joint centers remain unchanged. Frame routing and its actual arm-seat connection precede final right-side integration and mass adoption.

**Positive shaft-retention candidate.** A transverse headed pin, cotter envelope and upper spacer replace the obstructed end-bolt concept. [Retention checks](../../../design/character-exterior/studies/canted-yaw/shaft-retention-screen.json) clear five assembly poses and neutral staged extraction after module removal. Pin ordering/configuration, fit, forming, loads and fatigue remain unqualified. The native assembled/service/exploded review now contains these parts. A seven-stage descendant rebuild completed with a zero-issue dependency audit and all twelve MuJoCo appearance PNGs unchanged; that is reproducibility evidence, not a motion or engineering release.

**Connected left yoke and module service study.** The new [yoke interfaces](../../../design/character-exterior/studies/canted-yaw/yoke-interface-screen.json) connect the sweep hub, pitch-bearing seat and removable motor plate behind the unchanged exterior. The assembly uses the clear +18 mm reversed pitch package. Its seven custom represented parts total about 270 g including a replacement shaft. [Service checks](../../../design/character-exterior/studies/canted-yaw/yoke-service-screen.json) cover 13 nominal screws, bounded thread engagements, seven driver reservations and module withdrawal over 0–160 mm at 10 mm increments across five poses. These represented-geometry checks pass; exterior removal, real tools/handles, hands, harnesses, arm-seat disconnect, axial retention and loads remain open. Bearing clip contact is not qualified. Native exploded and service views are in the HTML. The right yoke and torso attachment are next integration work, before continuous motion and mass reconciliation. No training-model adoption has occurred.

**Pitch package follow-up.** The [factory-shaped pitch study](../../../design/character-exterior/studies/canted-yaw/pitch-factory-screen.json) evaluates six positions/orientations on the unchanged left pitch line. Two reversed arrangements pass its five sampled poses; the selected package has 15.560 mm minimum source-surface gap and clears retained hardware plus posed sweep-drive components. It replaces the old schematic case/output seat only in the review study. The front mount, yoke, arm seat, shaft retention and load qualification remain unfinished. Physical motor reversal requires control-sign calibration; no simulation-axis or mass revision is adopted.

**21 November: supported bilateral shoulder packaging.** The [complete native study](../../../design/character-exterior/studies/canted-yaw/character_supported_drive_review.FCStd) conceals both proposed sweep drives behind the restored Hitmonlee exterior. A 32° inward cant retains the existing pitch lines and leaves the three ordinary zero-sweep appearance poses unchanged. The [bilateral check](../../../design/character-exterior/studies/canted-yaw/bilateral-validation.json) reports zero represented-hardware, inter-shoulder or source-surface intersections in five discrete poses, with 5.861 mm minimum surface gap. The [independent internal check](../../../design/character-exterior/studies/canted-yaw/internal-interference-validation.json) finds no unexpected new-part intersections or disconnected custom parts. Both pulley shafts have separate bearing pairs; the actuator drives through a manufacturer-dimensioned coupling reservation. [Assembly image](../../../design/character-exterior/studies/canted-yaw/cad-assembled.png) · [Drive detail](../../../design/character-exterior/studies/canted-yaw/cad-shoulder-detail.png). The approximately 4.07 kg bilateral subtotal is incomplete and unadopted. Replacement yokes, chassis attachments, real retention, belt selection, physical covers, loads and servicing remain open. Canonical axes/masses and training authority remain unchanged. The [directory index](../../../design/character-exterior/README.md) records inputs, limitations and reproduction order.

**Current priority, 20 November 2026.** Restore the user-approved Hitmonlee appearance before proceeding with the mechanism and training programme. The [continuous character candidate](../../../design/character-exterior/arms-down-three-quarter.png) preserves the source silhouette, face, cream bands and claws with the arms lowered. Three poses are saved in [editable CAD](../../../design/character-exterior/hitmonlee_character_review.FCStd) and rendered in MuJoCo. The [motion clip](../../../design/character-exterior/articulation.mp4) shows continuous transitions. Large measured deformation remains a physical cover-design problem. The [appearance evidence](../../../design/character-exterior/appearance-validation.json) records the exported geometry and pose strain.

**Appearance-led packaging pass.** The [native package review](../../../design/character-exterior/character_package_view.FCStd) places 215 existing mechanism features inside the restored exterior with retained part IDs and link names. The [cutaway](../../../design/character-exterior/package-cutaway-three-quarter.png) makes their placement visible. Embedded UV textures preserve the eyes and cream bands in the saved CAD view. A 26-region finite cover study preserves the original outer triangles and introduces provisional thickness; all BRep solids saved and reopened successfully. Its corrected 4.634 kg subtotal is unadopted and excludes retention, eyes and finishes. Constrained inward miters replace the rejected averaged-normal offset. The [neutral wall check](../../../design/character-exterior/cover-hardware-fit.json) found 20 overlap pairs across 318 candidates, with zero failed booleans. It is not a moving-clearance or containment pass. The [directory index](../../../design/character-exterior/README.md) groups the new evidence and reproduction commands. Next priority remains physical shoulder cover construction and internal repackaging while preserving the character contour.

**Shoulder packaging finding.** The lowered-arm source-surface check identifies eight crossing shoulder components, including the fixed yaw motor on each side. The [inboard motor-location screen](../../../design/character-exterior/remote-yaw-placement-screen.json) finds a 45 mm shift with no checked hardware conflict and roughly 5 mm surface gap in both reviewed poses. This retains the pivot but requires a transmission and replacement carrier; it is not an adopted shoulder design. The [native placement study](../../../design/character-exterior/remote_yaw_motor_placement.FCStd) saves both alternative motor locations for comparison. Next check: actual pulley/belt/shaft envelopes and loads, or a smaller actuator if the arm load envelope permits one.

**Transmission and bearing gate.** Seventeen of twenty complete transmission-envelope layouts pass their scoped geometry checks. The preferred high-torque motor candidate uses 65 mm shaft spacing and 18 mm lift, with 14.3 / 18.9 mm surface gaps. The isolated belt-load calculation then rejects carrying that overhung pulley on the original single RB2008 bearing: its static factors are 3.33 rated / 1.11 peak against a comparison threshold of 5. The [load screen](../../../design/character-exterior/yaw-bearing-load-screen.json) includes primary manufacturer data and 90 paired-support sensitivity cases. No new mechanism or mass revision has been adopted. Next: a supported pulley shaft/carrier with actual load combinations and service routes, then resolution of the pitch-case and yoke crossings.

**Reproduction and visual agreement.** Twelve native CAD camera views now use exported MuJoCo perspective camera parameters. Independent projected silhouettes agree by at least 98.8%; that is renderer alignment, not a physical or artistic acceptance result. The ordered rebuild completed all 21 original stages and preserved the twelve MuJoCo PNGs byte-for-byte after extracting shared primitives and removing the parent producer's broad output globs. The runner now includes the separate bearing-load check. Old mechanical renders are retained under a collapsed historical section in the HTML, not presented as the current exterior.

**Checkpoint updated 14 November 2026.** See the [visual design review](../full-appearance-review.html) and the [nine-phase reproducibility record](../operations/reproducibility-record.md).

## What currently passes

- **Installed CAD assembly:** one editable FreeCAD file contains all 340 solids and proxies used in the diagnostic BOM, with part IDs and MuJoCo body tags. All reopened features passed inventory and volume checks. The 125 exterior STL bounds agree with their native parts within 0.018 mm in neutral. [Installed CAD](../../../design/appearance-v1/body_candidate_installed.FCStd) · [Registration evidence](../../../design/appearance-v1/body-candidate-installed-cad-validation.json).
- **Elbow coverage:** deeper cap skirts screen 51.3% of sampled radial views of the left motor case, up from 16.8%. The four caps cleared 74 local flexion checks, 14 coupled poses and the sampled axial paths after same-side forearm panel removal. Part of the hinge seam and the retention details remain open. [Radial screening](../../../design/appearance-v1/elbow-cap-screening-validation.json) · [Coupled clearance](../../../design/appearance-v1/elbow-cap-coupled-validation.json).
- **Standing contacts:** 57 installed CAD shell and cover meshes have ground and opposite-side contact. Six planted poses clear the hulls. All four foot panels register ground contact in the lowered-root probe. The converging leg angles produce 22 opposite-side shell pairs and three expected internal pairs at the hip and shank. The three friction sensitivity runs pass. Same-side, torso-to-shell and other internal contacts remain open. [Standing validation](../../../design/appearance-v1/body-candidate-motor-standing-validation.json).
- **Arm-to-torso contact:** 328 convex pieces from the installed torso and upper-arm panels cleared six planted poses and the saved reach. The inward-arm probe registers contact at −100° shoulder pitch, where native CAD also records overlap. Same-side limb and torso-to-leg contacts remain open. [Collision assets](../../../design/appearance-v1/torso-collision-hulls.json) · [Standing validation](../../../design/appearance-v1/body-candidate-motor-standing-validation.json).

- **R4 knee metal geometry:** the finite CAD motion screen checks 51 poses from 0 to 2.5 rad and reports zero represented-metal intergroup clashes and zero failed booleans. The neutral-pose service screen records 33 axial tool corridors and a sampled, 1 mm-step, 120 mm inboard path for the factory motor. It passes for the represented parts. The output arm stays installed; the earlier motor-plus-arm and isolated arm paths remain failed historical diagnostics, not the R4 service sequence. See [R4 knee service access](../mechanics/knee-service-access-check.md), [R4 service notes](../mechanics/knee-service-r4.md), [motion report](../../../design/appearance-v1/knee-cassette-motion-sweep.json), and [service report](../../../design/appearance-v1/knee-service-access.json).
- **Saved master assembly:** the latest read-only reopen report checks 130 represented physical features, 15 appearance meshes, hidden reference BReps, persisted colors, unique IDs and a valid parametric tube. This is a native-file integrity check, not a complete mechanism or manufacturing qualification.
- **Battery hatch geometry:** 24 recorded geometry checks pass for the candidate opening, frame, panel and four M3 retaining screws, including tool access, sampled thread engagement, cassette passage and panel removal paths. Frame-to-shell attachment and clamp/preload remain unqualified; structural strength, sealing, impact resistance, hand access, cable disconnection and actual pack safety remain unqualified.
- **Reference rendering:** the assembled knee preview uses a separate deduplicated render mesh set. The canonical source OBJ, appearance MJCF and CAD remain unchanged. The scene now contains 130 master CAD hardware meshes plus 15 exterior meshes, with source/compiled registration checks in three poses. Hardware meshes use a 0.05 mm CAD tessellation target; vertex registration is a separate check. The preview is kinematic rendering only: zero physics steps and zero dynamic bodies.

- **Separate R3 core/hip layout:** the 43-item native variant has zero neutral represented intersections, zero hits on its 400 mm rearward cassette box sweep, and no motor-housing intersections in 18 single-side samples or 81 simultaneous bilateral pairs. Minimum sampled housing-to-reference gap is 19.51 mm. The [variant](../mechanics/core-hip-service-variant.md) is not integrated into the master; actual mounts, shafts, bearings, carriers, skin and relocated hatch remain open. Its static MuJoCo view registers 43 CAD items plus 15 source meshes.
- **Replaceable eye window study:** two modeled pane assemblies now have stepped capture, four removable screw envelopes each and a readable exploded view. The finite optical ray geometry and seat checks pass. This is not a camera mount, actual head opening, optical qualification or adopted exterior. See [the study](../systems/eye-camera-window-cartridge.md).
- **Separate yaw carrier:** eleven additional native features include a replacement bridge, stator cages, intact bearing envelopes, shafts and split yokes. The neutral geometry has zero unintended overlaps and at least 56.26 mm to the reference boundary for these added items. Proposed motor removal keeps the bearing unit intact; service tools, fits and moving clearances are still open. See [the carrier study](../mechanics/hip-yaw-carrier-v1.md).
- **Left leg integration:** the first thigh link fits between the hip output flange and R4 knee seat at neutral. The [96-part integration scene](../../../design/appearance-v1/left_leg_integration_screen.FCStd) clears seven sampled coupled hip, knee and ankle poses against the represented metal geometry. The integration check corrected the earlier left motor motion tags. The sweep includes the ankle cross, foot bridge and posed rod capsules. It excludes the sole, crank adapters, rod clevises, complete fasteners, shell, opposite-leg motion and load checks. [Coupled pose evidence](../../../design/appearance-v1/left-leg-integration-validation.json).
- **Bilateral leg integration:** the 121-part scene uses the saved right hip and 22 reflected distal parts. Seven of nine named poses clear the represented hardware, including both step and weight-shift poses. The sweep moves both ankles, regenerates the rod capsules and carries the sole pads. The splayed pose has one opposing hip cage clash. The converging pose has 31 clashes, including the lower ankle cases. These poses test hardware intersections. Ground contacts, balance and shell travel remain separate checks. [Bilateral CAD](../../../design/appearance-v1/bilateral_leg_integration_screen.FCStd) · [Pose results](../../../design/appearance-v1/bilateral-leg-integration-validation.json).
- **Foot contact layout:** the load frame meets the passive ankle bridge and carries separate 6 mm heel and forefoot pad candidates. The two pads share a flat Z10 mm plane with 5,658 and 6,150 mm² of nominal contact area. All three solids fit inside the neutral reference volume. The separate trimmed exterior stays 3 mm above the floor in six planted poses. Local reliefs clear the expanded rod capsule proxies across the sampled ankle and planted poses. Shell wall, ankle cover, pad fastening, compliance and friction remain open. [Sole CAD](../../../design/appearance-v1/left_foot_sole_screen.FCStd) · [Exterior CAD](../../../design/appearance-v1/foot_exterior_trim.FCStd) · [Trim validation](../../../design/appearance-v1/foot-exterior-trim-validation.json).
- **Planted balance targets:** the bilateral CAD report now includes six poses solved with both feet planted. The initial envelope tests pelvis lowering of 5 and 15 mm, lateral translations of ±20 mm, and forward and rearward translations of ±18 mm. The translated poses use 12 mm of lowering. All four pads meet the shared plane to within 0.01 mm in each pose, and the represented hardware has no floor penetration or tested interstage clash. These are initial kinematic targets for standing and small recovery, with no force or stability claim. The original splay and convergence failures remain in the same report. [Solved targets](../../../design/appearance-v1/bilateral-planted-poses.json) · [CAD floor and interference checks](../../../design/appearance-v1/bilateral-leg-integration-validation.json).
- **Solid foot walls:** the foot shells are valid solids built from the source shape and a scaled inner cavity. Each is about 0.354 kg at the provisional PA12 density. The modeled sole, ankle support and rods clear across 87 sampled poses per side, with 2 mm added to the rod capsule radius for the relief. The 720-ray wall screen found 118 outermost radial widths below 2 mm, concentrated near the upper foot and ankle relief. Some rays clip thin lips, and oblique incidence can overstate normal thickness. The wall needs seam or cavity revisions before release. [Foot wall CAD](../../../design/appearance-v1/foot_shell_wall.FCStd) · [Clearance and mass report](../../../design/appearance-v1/foot-shell-wall-validation.json) · [Radial section evidence](../../../design/appearance-v1/foot-wall-radial-section-validation.json).
- **Foot shell servicing:** a 0.8 mm longitudinal seam divides each wall into two valid panels. The two outer panels clear 120 mm of sampled lateral removal in neutral. The inner panels hit the opposite shell in neutral. With the opposite hip rolled outward by 8°, both inner panels clear the sampled 120 mm path, and the sampled roll approach also clears. The pose assumes external support. Mounts, reinforcement, tools and operator clearance remain open. [Split shell CAD](../../../design/appearance-v1/foot_shell_service_split.FCStd) · [Supported removal check](../../../design/appearance-v1/inner-foot-panel-service-validation.json).
- **Separate left elbow cassette:** 25 represented solids, zero neutral interference, 3.10 mm minimum neutral boundary gap and zero fixed-to-moving metal clashes in 15 samples through 140°. The [elbow study](../mechanics/elbow-cassette-v1.md) and two-pose MuJoCo render omit the complete arm, moving skin and dynamics.
- **Left arm links:** hollow upper-arm and forearm candidates meet the saved elbow tabs and fit within the neutral character envelope. The installed geometry clears the cassette at neutral and sampled metal poses through 130°. The 140° sample records a very small positive intersection between the two links. The shoulder, wrist, hand, final fasteners and shell still need integration. [Arm CAD](../../../design/appearance-v1/left_arm_link_screen.FCStd) · [Arm link evidence](../../../design/appearance-v1/left-arm-link-validation.json).
- **Left wrist layout:** a shortened forearm now meets an AK45-10 envelope, bearing carrier and supported longitudinal output shaft. The five parts fit within the neutral reference volume. The shaft clears 13 samples from −60° to +60°. The carrier has only 0.55 mm to the reference surface, below the 3 mm shell target. The wrist needs local repackaging or a revised cuff, an actual case-to-carrier joint, hand geometry and validation of the complete arm. [Wrist CAD](../../../design/appearance-v1/left_wrist_interface_screen.FCStd) · [Wrist validation](../../../design/appearance-v1/left-wrist-interface-validation.json).
- **Left palm frame:** a narrowed palm frame and two finger pivot bores fit the neutral hand reference and clear the 13 tested wrist angles against represented hardware. Minimum neutral boundary gap is 0.66 mm. A recessed-motor grid also found no tested position with the 3 mm shell allowance. Both packages need a cuff and hand shell clearance pass. Finger links, grip actuation and the wrist fasteners remain open. [Palm CAD](../../../design/appearance-v1/left_palm_interface.FCStd) · [Palm check](../../../design/appearance-v1/left-palm-interface-validation.json) · [Motor position screen](../../../design/appearance-v1/wrist-motor-recess-screen.json).
- **Left shoulder and arm integration:** a lofted shoulder tie seats on the R3 core cross tie. The shoulder still clears all eight sampled yaw and pitch poses. The 82-part left arm and core assembly also clears eight sampled coupled shoulder, elbow and wrist poses, including an arm-down stance. The shoulder carrier leaves just 0.18 mm to the neutral reference surface. Fastened retention, the shell, shoulder roll, fingers, the right arm and load checks remain open. [Build commands and revision notes](../mechanics/left-shoulder-layout.md).
- **Combined hardware assembly:** the 217-feature candidate includes both ankle transmissions, both arm chains and both solid foot shells. Four rod capsules were replaced by 20 transmission features across the two sides. Eight sampled poses report zero overlaps for the new ankle, arm and shell integration, including six planted targets and a planted reach. The earlier leg-only results are in the bilateral report. Pins, inserts, mounts, other shell walls, fingers, wiring and loads remain open. [Editable assembly](../../../design/appearance-v1/body_candidate_integration.FCStd) · [Validation](../../../design/appearance-v1/body-candidate-integration-validation.json).
- **Raised battery tray and hatch layout:** the [native studies](../systems/raised-battery-tray-support.md) check the tray rails, frame ties and hatch removal. The new cassette rear stop intercepts rearward motion after 1 mm of nominal play. A right-angle driver reservation and both screw extraction paths clear, followed by the bar and 400 mm cassette sweep. Forward and upward restraint, tool selection, hand access, disconnect and outer panel retention remain open.

## What remains unresolved

- **Mass:** the installed ledger assigns 30.041 kg across 217 modeled features and 29 link groups. Each fused hip carrier contributes 0.282 kg with a provisional 6061-T6 ring and 17-4 PH journal and adapter regions. Separate uniform-envelope estimates provide diagnostic tensors for 98 features without characterized inertias. Unmodeled parts and the final robot mass and inertia remain open. [Installed mass ledger](../../../design/appearance-v1/body-candidate-mass-ledger.json) · [Material assignments](../../../design/appearance-v1/body-candidate-material-assignments.json).
- **Ankle:** the [common-X rear web candidate](../mechanics/ankle-shank-repack-study.md) clears the checked retained knee parts and exterior at neutral, with 4.46 mm minimum structural gap. Its bridge reaches the fixed knee bearing carrier at 2.25 rad. The separate rod package with crank forks and foot clevises clears the represented metal and solid left foot wall in all 81 sampled poses. Pins, inserts, bolted interfaces, bearing support and load verification remain open before physical installation. [Rod package report](../../../design/appearance-v1/ankle-rod-end-package-validation.json).
- **Ankle simulation fixture:** both rod loops close through their crank drives in MuJoCo. All 81 saved pin poses match within the numerical regression tolerance. The fixed-shank pulse run moves the ankle with 0.016 mm maximum rod closure gap and zero warnings. It uses diagnostic inertias, zero gravity and no contact. Whole-body dynamic integration remains open. [Rebuild and results](../operations/reproducibility-record.md#mujoco-ankle-linkage-fixture).
- **Bilateral planted simulation registration:** MuJoCo reproduces the four CAD pad heights and closes both rod loops on each leg in all six planted stances. All four pads dispatch floor contacts in a controlled 0.1 mm probe. See the installed-body gravity check for the first nominal loaded result. [Rebuild and pose evidence](../operations/reproducibility-record.md#bilateral-planted-registration-in-mujoco).
- **Installed-body gravity check:** all 29 CAD ledger groups are mapped into a 30.041 kg diagnostic model. Seven static poses admit equilibrium. A two-second shallow stand and separate 10 N forward and lateral pulses pass with zero saturation at the tuned gains. The worst root excursion is 11.8 mm. Full exterior, self-contact, measured surface behavior and drivetrain limits remain open. [Rebuild and validation](../operations/reproducibility-record.md#installed-body-gravity-and-hold-check).
- **Installed-body appearance:** all 15 textured reference segments register on the gravity-tested model in eight checked poses. The planted poses show 124 to 137 adjacent surface crossings. Closed walls and covers still need engineering at the exposed seams. [Rebuild and images](../operations/reproducibility-record.md#exterior-registration-on-the-installed-model).
- **Upper-arm shell walls:** two native solids with local reliefs pass containment and 20 sampled arm hardware and exterior crossing checks. The current diagnostic MuJoCo revision uses the four split panels and four collar halves, with CAD inertias and 0.424 kg of added mass. It repeats the shallow hold and 10 N pushes without torque saturation. Large shoulder openings and wall attachments remain open. [Rebuild and results](../operations/reproducibility-record.md#upper-arm-shell-walls-and-mass-integration).
- **Forearm service panels:** the bilateral base walls pass containment and 42 sampled combined elbow and wrist checks. Four solid panels derived from those walls clear 80 mm of sampled withdrawal each in a supported T-pose. Each elbow cap clears 60 mm after removal of the two panels on its arm. Retention and access to actuator fasteners remain open. [Forearm geometry and rebuild](../mechanics/joint-cover-geometry.md#forearm-shell-walls) · [Elbow service sequence](../mechanics/joint-cover-geometry.md#elbow-end-caps-and-wraparound-guard-trials).
- **Wrist cuffs and hand shells:** four cuff halves clear 52 local checks and 80 mm withdrawal each. Two CAD hand shells clear 50 local wrist poses and 120 mm outward withdrawal each. Both sets are installed in the 36.247 kg diagnostic twin. The cuff still has thin edges. Hand retention and grasping remain open. [Cuff CAD and evidence](../mechanics/joint-cover-geometry.md#split-wrist-cuffs) · [Hand CAD and evidence](../mechanics/joint-cover-geometry.md#pull-off-hand-shells).
- **Shank shell walls:** bilateral CAD walls use local reliefs at the upper ankle pushrod and crank. Both pass containment and 14 sampled checks. Their 0.607 kg raises the diagnostic model to 31.328 kg, which passes the scripted stand and push tests. Retention, ankle and knee covers, and full-body self-contact remain open. [Shank geometry and rebuild](../mechanics/joint-cover-geometry.md#shank-shell-and-ankle-transmission-relief).
- **Thigh shell walls:** bilateral CAD walls clear the represented leg hardware, opposite thigh wall and shank walls in all seven checked poses. Their 1.014 kg raises the diagnostic MuJoCo model to 32.342 kg. Scripted standing and 10 N push checks pass. Hip and knee transitions, retention and full-body self-contact remain open. [Thigh geometry and rebuild](../mechanics/joint-cover-geometry.md#thigh-shell-walls).
- **Knee guards:** the fourth CAD trial passes local band overlap and clearance checks through the 80° sample on both knees. The rear band opens at the 82.5° sample. Four side shields hide the knee faces in the posed review. The three-piece shield passes neutral withdrawal without removing the thigh or shank wall. Retention hardware, hand clearance and seam finish remain open. [Geometry and posed render](../mechanics/joint-cover-geometry.md#knee-guard-fit-trials).
- **Knee shield mounts:** four rails and 24 countersunk fastener envelopes are in editable CAD. Shortening the lateral rail cleared the 25° shank-wall interference. The revised design clears 132 rail motion checks and 24 straight driver approaches. The rail-to-shell connection, thread strength and tolerance stack still need verification. [CAD and failed revisions](../mechanics/joint-cover-geometry.md#split-knee-shield-mounting).
- **Torso exterior:** the lower torso front edge clears the thigh shells in the eight checked poses, and the upper shell has an installed battery opening. The hatch and cassette clear 120 mm and 400 mm of rearward travel respectively. Shell retention, hip covers and hatch latches remain open. [Lower wall](../mechanics/joint-cover-geometry.md#lower-torso-and-hip-clearance) · [Hatch in the upper wall](../systems/raised-battery-tray-support.md#hatch-in-the-actual-torso-wall).
- **Battery retention and actuator count:** the capture tray adds forward and uplift stops with a nominal 1 mm gap and preserves the 400 mm rearward cassette withdrawal in native CAD. The current installed ledger contains 20 represented actuators totaling 12.818 kg. [Cassette restraint](../systems/raised-battery-tray-support.md#forward-and-upward-cassette-restraint) · [Electrical inventory](../systems/power-architecture-options.md#what-the-design-currently-asks-for).
- **Shoulder cover routing:** two sampled wall stations can support a continuous clamp. Five left-side cover surfaces clear the sampled shoulder hardware, and every one crosses the current torso or head reference. The next design revision needs a torso aperture and a cover that stores the measured travel. [Route evidence](../mechanics/joint-cover-geometry.md#shoulder-attachment-and-routing-screen).
- **Upper-arm shell service:** each shell has two native panels. The front panel and collar followed by the rear panel and collar clear angled withdrawal in the sampled hardware and exterior checks. Retention and hand/tool access remain open. [Sequence and evidence](../mechanics/joint-cover-geometry.md#split-upper-arm-wall).
- **Eye camera packaging:** the [separate camera mount study](../systems/eye-camera-window-cartridge.md) clears its tested mount, core and tool approach geometry. Its cable reservation crosses the camera STEP and mount. Correcting the texture wrap also shows that about 69% of each proposed shell opening overlaps the bright eye graphic. The aperture placement, pane finish and cable route remain open.
- **Hip:** R3 clears the sampled motor housings; the added yaw hardware above has only a neutral check. Complete roll/pitch yokes and support, load-bearing frame connections, thigh links, wiring, covers and verified service steps remain open. No strength, impact, duty or full-body motion gate is passed.
- **Appearance and complete-body mechanics:** the appearance model remains a sourced reference surface. At deep bend, the current left knee and elbow source seams separate by up to 128 mm and 103 mm respectively, and the adjacent rigid surfaces cross. The [candidate-axis skin checks](../mechanics/joint-cover-geometry.md) found first asymmetric relief profiles without detected source-triangle crossings in 1° samples through 72° at the knee and 90° at the elbow. Closed shell walls, complete motion, hardware clearance and covers remain open.
- **Simulation and learning:** no R4 balance or locomotion policy has been trained. The knee pose renders and finite CAD motion sweep do not simulate dynamics. The existing appearance render has no training authority, and the digital twin must be rebuilt from the finished, mass-reconciled embodiment before meaningful training results can be claimed.
- **Release:** loads, bearing life/preload, materials and heat treatment, local strength around R4 service passages, fatigue, tolerances, wiring, electrical protection, charging, thermal behavior, covers, human-hand operation and recovery from a fall remain engineering work. Supplier-ready files and assembly instructions are not available.

## Next gates

Current 22 November work adds a traceable 333-part/31-frame CAD visual export with independent readback and a corrected eye-camera placement study. Canonical sightlines show that the existing forward-facing camera reservations sit behind the white eye graphic; they are not optically approved. Canted outer-black-mask locations preserve the appearance and pass sampled ray/package-front checks. A separate native candidate uses the actual manufacturer STEP, retains 331 other hardware parts, and clears sampled hardware-only withdrawal paths. Physical windows, mounts, wiring and cover removal remain unresolved. See the existing [eye-camera screen notes](../systems/eye-camera-aperture-screen.md) and [full review](../full-appearance-review.html). The unchanged exterior remains the design authority; these candidate results do not authorize training.

1. Complete the whole-body articulated layout and its missing mechanisms, resolving the ankle load path/transmission and service clearances inside the intended appearance.
2. Complete outer shell walls, service covers, seam handling and appearance continuity through the required motion envelope.
3. Reconcile a versioned full-body BOM, mass, center of mass and inertias to the saved links; resolve missing parts rather than treating the internal subtotal as final.
4. Build the R4-derived dynamic model with validated collisions, mass properties, actuators and contacts; then start balance and recovery training with recorded seeds, configs and videos.
5. Run hardware-oriented checks and supplier preparation only after mechanism, material, service, motion and mass gates pass.

## Engineering software checks

The last full suite passed 67 tests and 23 subtests. The standing CLI verifies optional model bundles during training, resume and evaluation. The engineered candidate drives its crank motors through the standing environment and passes nominal hold, scripted push and seeded disturbance replay checks. Final embodiment verification still precedes the first training run.

The [crank/rod calculation model](../architecture/rod-linkage-model.md) now provides tested analytical closure, pitch/roll Jacobians and ideal motor/rod force conversion for evaluating an alternative ankle transmission. Its example dimensions and loads are mathematical fixtures, not approved robot geometry or load cases.
