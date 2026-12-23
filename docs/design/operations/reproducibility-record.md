# Pokebot reproducibility record

## Complete-reference native shoulder caps — 12 December

### Frozen publication and actual hardware packaging follow-up

The local cap study is published at
`design/character-exterior/studies/surface-refinement/smooth-upper-arms/caps-v1/`:
140 outputs include two editable native CAD files, a portable appearance model,
fifteen selected/inspected images, source snapshots and failed motion evidence.
All 26 selected compiled arrays match the unpackaged model. The registry has
378 artifacts. The rebuilt HTML retains V4 first; the latest static link check
has 788 local references and zero issues. Browser layout is not asserted.

The first whole-character trim removed torso faces because a nonzero shoulder
influence was mistaken for exclusive arm ownership. That visibly broken
integration is frozen and rejected. The second removes only fully arm-owned
proximal triangles: four `character_0` triangles, zero textured triangles.
Most mixed torso/arm graphics therefore remain. Its ten images were inspected
and its four native moving-mesh registrations pass (maximum 0.0000156 mm), but
the complete silhouette must not be interpreted as a new finite torso transition.
Side/rear views still show root/cuff seams and inherited graphical faceting.

`prepare_native_shoulder_body_cad.py` prepares the actual compiled brown layers
and source native bindings for an owned copy of the complete arms-down CAD.
`build_native_shoulder_body_in_open_gui.FCMacro` is prepared but **unexecuted**.
The single existing FreeCAD window was selected through the documented Sky API;
its saved V3 document was observed. A macro entry was typed but not submitted
with Return. Subsequent state reads found the window minimized; the tool then
reported user input in that window. No further app input was sent. No new
whole-body CAD file or report exists. The pending console entry, if retained
by the app, is unsubmitted; inspect the live console before any later execution.

The actual finite-cap combined-range check completes both arms after thirteen
native evaluations each. Native gaps are 2.1660651/2.1935175 mm at
pitch −99.2578125°, sweep −24.21875° against 3 mm required. The run is failed,
not unresolved or qualified. One early launch occurred before input generation
finished and returned missing-input; the input worker was then explicitly
awaited before the successful diagnostic launch. No stale worker was restarted.

`check_native_shoulder_hardware_fit.FCMacro` inventories source components using
saved GUI visibility and explicit interface-study prefixes, excluding hidden
construction tools and generic comparison aggregates. The first harness assumed
`CenterOfMass` existed on compounds and failed; that failed report is frozen.
The corrected harness records volume-weighted solid centroids explicitly as
geometric quantities, not physical multi-material hardware COM. There are 134
selected components and 268 cap/component checks. Fourteen per side intersect
the native cap material, including yoke, motor case and lower carrier.

`prepare_shoulder_axis_hardware_shift.py` validates unchanged concurrent compiled
axis directions before declaring candidate rigid translations. Left shift is
(17.8345, 33.2444, −32.4578) mm; right is
(17.8343, −33.2454, −32.4578) mm. Translating each entire source mechanism clears
some parts but leaves thirteen conflicts per side, mainly the fixed yaw drive.
It is not adopted as a physical redesign. Original and shifted reports are frozen.

`measure_shoulder_access_conflicts.FCMacro` reproduces every original/shifted
intersection volume before expressing its bounds in the cap frame. All 28
original intersections are medial: maximum outward coordinates are −4.2748 mm
left / −2.2234 mm right. The cap's medial closure was estimated, although some
near-medial reference samples also exist; this classification alone is not
permission to claim every affected surface invisible. The shifted case has
one intersection per side reaching the dividing plane, so it cannot be treated
as wholly below it. This evidence directs an access-opening study rather than
expanding the visible shoulder.

`build_shoulder_medial_access.FCMacro` constructs a convex projected access
profile with a separately checked 3 mm support-plane margin, ending strictly
in the medial half. The first two cuts fail strict native BOP with a C0 edge;
the second preserves the actual failed BRep. No tolerance or BOP gate is waived.
The documented [OCCT continuity divider](https://occt3d.com/dev/doc/refman/html/class_shape_upgrade___shape_divide_continuity.html)
splits those edges without changing underlying surface fingerprints or increasing
the existing 0.0008691 mm maximum tolerance. Its output nevertheless fails target
FreeCAD checks (first parameter correspondence, then curve-on-surface), even
after narrowly scoped `BRepLib.SameParameter` correction. Neither output is adopted.

Default volume integration before/after division differs by 6.1247 mm³.
The [OCCT property documentation](https://occt3d.com/dev/doc/refman/html/class_b_rep_g_prop.html)
specifies adaptive integration and B-spline spans. An independent diagnostic
uses Gauss-Kronrod at three requested error levels and records the actual achieved
errors, centroids and inertia tensors. Finest computed volumes differ by
0.02190 mm³; reported errors remain above the requested 1e−10, so exact volume
equivalence/convergence is not claimed. This numerical investigation does not
repair the failed BOP gate or adopt robot masses. All failed outputs remain
labelled UNVERIFIED. A new native cut retains a 5 mm medial rim near the apex;
its final geometry, original-clash gaps and reference-sample effects are pending.

Work resumed after the explicit pause. No headless CAD worker was live on
resumption. The interrupted positive-gap domain run is incomplete, with one
left-arm `clearance_violation`: 2.1660096 mm at pitch −99.2578125°, sweep
−24.21875°, after thirteen native evaluations. The required gap remains 3 mm.
The new status is propagated through all subdivision parents; unvisited cells
remain unresolved. Twelve native controls pass, including a known positive
gap below requirement and nested failure propagation. This does not certify
the right arm or the requested full domain.

`prepare_native_shoulder_caps.py` uses actual complete-character shoulder rays,
the existing native upper-arm surface control net and the published joint-fit
reference frame. It excludes missing rays, medial static-torso rays and samples
below the source-height 360 mm join, recording each exclusion. There are 361
used observations per side. Hidden closure is an explicit fairing estimate.
The retained boundary control curve and tangent are fixed; nominal radial wall
reduction is an estimate, not a constant-normal thickness claim.

The first fit incorrectly collapsed both final control rows. Its worst reference
error exceeded 20 mm and it was rejected. The archived V1 inputs and producer
capture that failed fit. V2 collapses only the apex and leaves a horizontal
penultimate ring. Reference residuals are left RMS 0.92050 mm / maximum
4.58372 mm and right RMS 0.94462 mm / maximum 5.62292 mm. These are fit differences,
not CAD numerical precision, fabrication tolerances or final visual approval.

`build_native_shoulder_caps.FCMacro` creates actual periodic cubic native source
surfaces, occupied exterior/cavity solids and dependent `Part::Cut` finite caps.
Both pass strict BOP, closed-positive-single-solid, inner containment and actual
saved-file reopening. Minimum curved-wall distances are 2.3010377/2.0574153 mm.
`join_native_shoulder_caps.FCMacro` trims the unchanged distal source at the exact
retained join and forms continuous exterior/cavity unions, then finite covers.
Both are strict valid single solids after reopening, volumes
412576.2461/411328.3829 mm³. These are unadopted volumes, not BOM masses.

`render_native_shoulder_caps.py` saves ten real MuJoCo inspection captures.
Both compiled native meshes match their exported vertices within 0.000069 mm.
The cyan overlay intentionally leaves the old character underneath and is not
a replacement exterior, final finish or dynamic validation. Front/rear isolated
cap, front reference/overlay close-ups and whole-body three-quarter overlay
were inspected: local shape is close, but surface ripple and torso transition
remain unfinished. Other captures still require inspection. No CAD GUI capture
is claimed from this background-only work.

`check_native_shoulder_cap_interfaces.FCMacro` reopens the frozen joined-cover
and second ported-core CAD files and checks eight actual native intersections
at the retained arms-down pose: both arms against fixed shell, rear hatch and
both pupil-cover components. All eight have zero positive solid overlap. No
minimum running gap, full hardware fit or continuous motion is inferred.

V2 inputs/native/render and joined-CAD reports are frozen with immutable source
archive receipts before subsequent producer edits. Import sorting and an explicit
surface-name argument replace a temporary identity-based helper selector in the
new current sources; historical geometry remains bound to the archived producer.
The four-harmonic V3 smoothing experiment fails strict native BOP self-intersection
and is rejected. Both its fit and failed native report are frozen before changing
the fitter. The constrained V4 cap fit is a follow-up experiment, not complete-body
V4 and not an adopted body revision. No core, face, colour, acceptance threshold,
mass, controller or training model was changed to force a pass.

Commands (workspace root; preserve existing output directories):

```powershell
$env:OPENBLAS_NUM_THREADS='1'; $env:OMP_NUM_THREADS='1'
.venv/Scripts/python.exe tools/experiments/prepare_native_shoulder_caps.py --config design/character-exterior/studies/surface-refinement/smooth-upper-arms/shoulder-cap-v2.json
$env:POKEBOT_SHOULDER_CAP_DIRECTORY='tmp/shoulder-cap-native/v2'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/build_native_shoulder_caps.FCMacro
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/join_native_shoulder_caps.FCMacro
.venv/Scripts/python.exe tools/experiments/render_native_shoulder_caps.py --directory tmp/shoulder-cap-native/v2
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_native_shoulder_cap_interfaces.FCMacro
```

Exact historical runs require their archived producer revision; running current
sources with the same configuration is a new experiment and must use a new
output directory. The finite-cover candidates remain local until appearance,
articulation, attachment and whole-body integration checks support publication.

## Finite shoulder openings and continuous-motion rejection — 8 December

The initial full native/core snapshot check completed on both saved V4 poses.
Its raw 35 positive entries per pose include the `NativeUpperArmTrial` group
aggregate as well as its children. Port preparation uses the actual saved
document schema to remove that duplicate: 34 individual source objects per
pose, not a manufactured BOM count. Both the raw report and inputs are archived.

The first cylinder cuts inherited automatic Boolean refinement and failed
strict BOP curve-on-surface checks. That failed state is preserved. Explicit
`Refine=False`, matching the existing finite-core policy, produces a strict
valid connected solid with unchanged acceptance tolerances. Read-only py-spy
0.4.4 snapshots then located expensive analytic surface-parameter inversions
in display-normal export. The owned worker was explicitly stopped for that
diagnosed bottleneck, not an observation timeout. Its diagnostic/source bytes
are archived. A save backup exists and is retained; the interruption diagnostic's
empty output list is not used as proof that no file was written before stopping.
The final fresh run uses the established face-local geometric-normal exporter,
preserving native vertices, faces and winding, and independently saves/reopens
the result. Its 0.05 mm export has 108,504 vertices / 190,582 triangles.

Construction reuses the 68 reproduced native intersection bounds from the
archived failed-construction report only after checking immutable archive
integrity, identical geometry-input hashes and exact pair coverage. It does
not reuse the failed final Boolean. Both editable port tools have radius
175 mm and start at absolute Y250 mm in this first candidate. The resulting
core volume is 3,024,555 mm³; this is not adopted mass authority. All 65 retained
physical core/optical/mounting components pass protection and saved readback.

`verify_core_shoulder_ports.FCMacro` independently reopens the candidate,
proves it adds no material to the original obstacle, and recomputes all 68
previous positive leaf-object pairs. All are below the original common-volume
threshold and exceed the 3 mm nominal gap target; minimum measured gap is
14.300802 mm. Previously clear pairs remain below their threshold by the
material-subset argument. This does not establish moving clearance.

`native_rotational_domain.py` supplies common-pivot ordered-rotation cell
certificates: midpoint native gap minus a conservative sum of rotational
point-displacement bounds. Bounds alone never substitute a sampled clear pose
for a continuous pass. Collision, subdivision and evaluation limits remain
explicit. Nine native controls pass. The first control harness incorrectly
required a final-leaf distance witness even when every leaf had a valid box
certificate; that failed harness is archived. The corrected control makes
independent exact cylinder-gap measurements (6 mm) and retains the algorithm
and acceptance thresholds.

`check_core_arm_motion.FCMacro` checks actual saved finite arm geometry and six
compiled nonzero-sweep frame cases before testing −100..90° pitch and ±25°
sweep. Native/compiled frame differences are below 0.000000001 mm, a numerical
representation check only. Both original-axis domains fail after seven native
evaluations, with actual overlaps at −94.0625° pitch / −18.75° sweep of
1,290.4696 / 1,279.0110 mm³. Requested parameter cells are fully accounted for;
after finding a collision, remaining cells are unresolved rather than cleared.
The arms-down-preserving centre comparison also fails at the same witness,
543.2929 / 544.2826 mm³. This is a geometric comparison, not adopted relocated
hardware, new native bent-body assembly, dynamics or approval.

Ten local native-core/shoulder views were inspected. Their 196 compiled native
mesh registration checks pass; two packaged static models preserve the source
compiled arrays. The immutable 27-output-file study is in
`smooth-torso/shoulder-ports-v1/`, status HOLD_FOR_COMBINED_MOTION_AND_FINITE_COVERS.
It is presented below the complete V4 character in the HTML review. Open
shoulder interfaces, missing lower body/hardware, inspection shading seams and
unqualified finish are explicit. A hidden rear panel is not a service proof.
No CAD GUI screenshot, final exterior replacement or training is inferred.

Reproduction commands for this phase are `prepare_core_shoulder_ports.py`,
`build_core_shoulder_ports.FCMacro`, `verify_core_shoulder_ports.FCMacro`,
`render_core_shoulder_ports.py`, `check_rotational_domain_controls.FCMacro`,
`prepare_core_arm_motion.py`, `check_core_arm_motion.FCMacro` and
`publish_core_shoulder_ports.py`. These producers refuse replacement of existing
evidence; restore the recorded archived source versions or select a new output
revision. `POKEBOT_CORE_ARM_MOTION_DIRECTORY` selects a configured native motion
run. The second port revision is a separate source-bound file generated by
`refine_core_shoulder_ports.FCMacro` from reproduced failed-motion intersection
bounds; its own checks and a complete rerun are still required.

## Shoulder reference-posture trials and finite-core integration check — 8 December

The complete V4 appearance candidate remains unchanged. Two source-bound
shoulder re-centre trials test the earlier approximately 49.8 mm centre change
on that actual model. `tmp/shoulder-recentre/v2/` preserves the source T-pose
but visibly changes the arms-down shoulders; it is rejected. The corrected
`v3/` transforms the fitted point into the intended arms-down posture before
changing either hinge and compensates attachment and skin bind frames at that
explicit posture. Actual scene skin vertices agree within 0.000120 mm there.
Native attachment positions/orientations, source mass distributions and
unselected joint anchors are independently checked at that posture. Existing
hardware has not been relocated or reconciled for dynamics.

Both trials screen 56 shoulder-angle pairs and both reference metrics, retaining
clipping slivers. Recentring does not cure the provisional shoulder membrane:
the worst arms-down-relative stretch is approximately 71.5 in V3 versus 68.9
in the existing model over these diagnostic poses. These are geometric ratios,
not constitutive stress or an adopted range. Neither trial is accepted as a
manufactured cover. Reports and dependencies are archived before source changes.
The frame operation has eight passing controls, including rotated nested hinges,
nonzero posture, mixed-weight actual rendered skin, mass-frame preservation and
rejection of invalid requests.

`check_complete_body_core_interfaces.FCMacro` now checks the actual finite
upper-core fixed shell and installed rear panel against saved visible native
full-body geometry. It runs headlessly on source copies without saving them.
The first posture exposes real shoulder motor/bearing/yoke/arm-seat clashes
with the unpierced shell. Group aggregate shapes must be excluded from physical
part counts: the initial inventory includes `NativeUpperArmTrial` as well as
its children. The port-input preparation explicitly removes that duplicate
using the saved document schema. A nominal side opening is being constructed
from reproduced native intersection bounds; it will not establish continuous
motion, structural acceptance or a practical covering by itself.

## Complete-character CAD/MuJoCo V4 publication — 8 December

The requested twenty-minute screen reservation was respected. After it elapsed,
the existing FreeCAD GUI was used for owned-copy assembly updates; no additional
CAD GUI was launched. The producer saved and reopened both poses, captured eight
views, closed owned documents and restored the original document. Its first
capture failed because the Pivy camera wrappers had not been imported; that
failed report and files were preserved before the corrected run.

Visual inspection then caught an integration defect despite native geometry
checks passing: `CharacterTexture1` contained both brown surround and white eye
regions. Replacing the complete buffer with white artwork removed the surround.
The rejected captures, payload and reports are preserved under
`tmp/core-body-review/vector-eyes-v2/gui-missing-surround-rejected/`.
The corrected producer retains the brown region and adds a separate white
artwork object, with editable native eye sketches embedded as hidden sources.

`verify_camera_body_delivery.py` independently reads the actual saved FCStd
archives. It checks all four character skin layers in both poses, embedded
textures, UVs, normals and saved visibility against the compiled simulation;
all eight checks pass, maximum corner difference 0.0000152593 mm. This is
representation agreement only. The 54 supplier camera meshes are checked
separately against their compiled placements. All eight CAD and eight MuJoCo
standard views were inspected after the correction. The six-second, 72-frame
clip was encoded and decoded; it uses prescribed poses and zero physics steps.

`publish_camera_body_review.py` froze the 152-file V4 bundle under
`design/character-exterior/review-candidates/body-v4/`, using content-addressed
immutable source evidence and output hashes. The review generator places it
above V3 and the earlier optical study. A fresh post-build static link check
passes 768 local references; this does not verify browser layout. The artifact
registry includes `matched-camera-body-v4`. The readiness contract remains
NOT_MET overall: no mechanical, finish, dynamics, Isaac, approval or training
completion is inferred from this publication.

## Continuous service and full-body CAD preparation — 8 December

The previous review-build handle was missing at resume; process inventory
confirmed no Python or headless FreeCAD worker remained. The generated page
contains the new optical chapter, and a fresh completed-build link check passes
all 738 local references. The earlier 722-reference check ran before build
completion and is not the final check. No running producer was restarted merely
because observation expired.

Archived the sampled service report before extending the configured native
path producer with a separate continuous mode. The new configuration is
`smooth-torso/camera-rear-extraction-continuous-v1.json`. It uses existing native
translation certificates, 0.1 mm nominal running gap, complete per-pair coverage
and explicit unresolved status at numerical/subdivision limits. Only the named
bracket-to-cross-tie seat/locator receives a contact exception, proven by actual
native planes and a partition of material above the plate underside. Six
existing translation controls and four new contact controls pass, including
rejection of forward motion and a changed plate datum. The completed result is
176 clear part/stage cases covering 6,688 moving/fixed intervals. Both complete
units pass; this does not include fastener/tool withdrawal, hands, cable removal,
positive nut retention, supporting the assembly or manufacturing tolerance.

For complete-body CAD, the payload producer now supports vector-white geometry
without texture coordinates and copies the native artwork source sketches into
the assembly payload. A NumPy boolean serialization error produced no CAD;
the failed source/error record is preserved in the vector-body directory, then
fixed with explicit Python boolean conversion. Archived that successful payload
before adding independent compiled supplier-camera vertex sets. Its replacement
binds all 54 camera meshes in both poses. The GUI macro uses owned file copies,
preserves original user tabs, checks triangle connectivity, compares actual
camera vertex sets to the compiled model with a 0.001 mm gate, and compares
native sketch poles/knots/multiplicities/weights after reopen. The macro is still
unexecuted; prepared checks do not establish an actual saved assembly.

The user requested no screen operation for the next twenty minutes. The
conservative screen-release time is 06:39 UTC on 8 December. No computer-use
calls are issued during that interval; only headless/background work continues.
The active numerical FreeCAD workers use BelowNormal process priority.

`check_native_moment_origin.py` verifies its coordinate-conditioning calculation
against a translated analytic box, then recentres each actual cover solely for
quadrature. The existing convergence gates still fail; neither density nor
geometry is changed. `export_cover_integration_regions.FCMacro` separately
proves additive source domains match the actual current covers with zero native
symmetric-difference and zero domain overlap. The first attempt correctly
failed its mistaken equal-count assumption; its source and failed report are
archived under `cover-integration-regions-failed-count/`. The corrected exporter
derives five left/four right domains from native source transition records.
`check_native_cover_regions.py` passes its parallel-axis box control and the
independent whole-cover mesh comparisons, but source transition-domain native
quadrature still fails unchanged thresholds. This localizes the numerical
problem; it does not qualify the mass ledger. Further work should address the
extruded transition integration directly rather than repeatedly tightening the
same tolerance or altering the appearance to satisfy a numerical check.

## Camera service route, dimension ledger and vector graphic delivery — 7 December

The camera-only path completed 46 native sampled cases, of which 12 collide;
it is rejected. Both sides hit their actual pupil liners on a 0.4 mm forward
release (about 0.437/0.868 mm³). Later lateral poses also touch the fixed
brackets. The script and failed evidence are retained, not relabelled a pass.

`screen_native_service_path.FCMacro` instead reads explicit geometry, ownership,
removed-part and translation samples from
`smooth-torso/camera-rear-extraction-v1.json`. It includes the retained source
cross-tie as a real extra native obstacle. Each moving group has exactly 22
declared camera/bracket/envelope components; remove the rear panel/four panel
screws and two serviced-side core screws, while core nuts and the opposite
camera remain fixed. Both sides complete 26 positions (52 total): rearward
locator release, lowering below the cross-tie, inboard hatch alignment and
rearward withdrawal. Every sampled native Boolean is clear. This is discrete
evidence, not the old source assembly's continuous certificate transferred to
new geometry. Harness, retention, human/tools/support and tolerance cases
remain unqualified.

The native producer had copied some obsolete bounding dimensions and supplier
frame metadata into the new records even though its shapes/COM had moved.
`reconcile_camera_dimensions.FCMacro` reads the actual fifty saved BReps,
computes native optimal bounds and camera-relative dimensions, and explicitly
supersedes those inherited fields in `dimensions-ledger-report.json`. Fixed
core interfaces retain their original datum; moving camera parts use the new
datum. Some source-revision bounds differ by up to 3 mm. The geometry/readback
report is not silently rewritten, and no bought mass or catalogue release is
inferred. Future adopted BOM generation must consume the reconciled ledger.

For the visible raster eye-edge defect, `prepare_vector_eye_artwork.py` welds
the actual source white mesh in Y/Z, requires exactly two closed unbranched
outlines, resamples at 0.25 mm and fits periodic cubic curves with a 0.15 mm
RMS smoothing target. Predeclared fit limits are 0.6 mm maximum sampled outline
change and 1% projected area change; observed maxima are 0.4343/0.4241 mm and
0.0037/0.0063% area change. The sampled Hausdorff diagnostic is not a continuous
bound. A read-only sensitivity calculation at stronger smoothing confirms that
aggressive tracing can exceed this first candidate's limits; it was not adopted.

`build_vector_eye_artwork.FCMacro` converts the exact spline spans to native
cubic Bezier/B-spline sketch geometry: 144/161 editable curves in the two
closed sketches, native planar faces, native tessellations and saved readback.
The standalone artwork plane is X=300 mm with local sketch XY mapped to world
YZ; it is not installed ink thickness or a manufactured shell. SVGs and the
source curve parameters are also saved. Native versus sampled curve area differs
by less than 0.0004%.

`project_vector_eye_artwork.py` reuses the existing conforming marked-edge
refinement module, limits planar edges to 1.5 mm and projects the actual native
face tessellation along -X onto the implemented cover mesh, with a declared
0.03 mm graphic display offset. Conservative per-batch Y/Z boxes only prune
impossible triangles. Folded/degenerate faces and missed projections are
rejected. White is now vector geometry with an explicit white display material;
source UVs are deliberately superseded, not claimed unchanged. Brown, cream,
claws, black masks and supplier hardware colours are retained.

The first vector-body result and its render/video/optical reports were archived
before tightening the producer's evidence semantics: V2 now computes explicit
before/after physics-array equality instead of inheriting that claim, and
does not carry obsolete raster-projection fields. V2 has the same fitted
graphic. All 20 captures register the native components/skins, all 144 optical
cases / 98,784 rays pass, and the 72-frame six-second clip fully decodes.
The rendering remains an unapproved appearance candidate; close-up inspection
still sees slight contour irregularities and supplier-colour lens rings.

Reproduction (existing outputs are intentionally protected):

```powershell
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/reconcile_camera_dimensions.FCMacro
$env:POKEBOT_SERVICE_PATH_CONFIG='design/character-exterior/studies/surface-refinement/smooth-torso/camera-rear-extraction-v1.json'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/screen_native_service_path.FCMacro
.venv/Scripts/python.exe tools/experiments/prepare_vector_eye_artwork.py
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/build_vector_eye_artwork.FCMacro
.venv/Scripts/python.exe tools/experiments/project_vector_eye_artwork.py
.venv/Scripts/python.exe tools/experiments/render_service_pupil_body.py --body-directory tmp/core-body-review/vector-eyes-v2
.venv/Scripts/python.exe tools/experiments/screen_service_pupil_optics.py --native-directory tmp/core-finite-shell/camera-advance-v1 --body-directory tmp/core-body-review/vector-eyes-v2 --report-file vector-eye-v2-optics-report.json
.venv/Scripts/python.exe tools/experiments/render_appearance_motion.py --xml tmp/core-body-review/vector-eyes-v2/complete-body-vector-eyes-APPEARANCE-CANDIDATE.xml --prerequisite tmp/core-body-review/vector-eyes-v2/simulation-review-report.json --output tmp/core-body-review/vector-eyes-v2/vector-eyes-appearance-motion.mp4
.venv/Scripts/python.exe tools/experiments/publish_implemented_pupil_optics.py
```

`camera-optics-v1/` freezes 154 review files with archived source inputs and a
portable MJCF whose compiled geometry, graphics, materials and reference mass
arrays match the source. The existing HTML receives a collapsed scoped chapter;
its latest complete-body CAD link remains V3. No new GUI instance was launched,
no prepared full-body CAD macro was executed, no final approval was requested
and no training was performed.

## Implemented camera poses in the full character — 7 December

The current 66-representation native mesh export completed at 0.025 mm nominal
deflection. Archived the earlier complete-body preparation/render reports
before adding explicit native-directory, mesh-deflection and output-directory
arguments to `prepare_service_pupil_body.py`, and body-directory selection to
`render_service_pupil_body.py`. These tools now bind their actual input reports
rather than assuming a particular native revision. The first attempt rejected
the supplier placement's `passed` schema because the generic helper requires
`completed`; preserve its partial outputs/source in
`tmp/core-body-review/native-camera-advance-failed-prerequisite-schema/`.
The correction validates that report's declared pass and every source/output
hash explicitly; no prerequisite is bypassed.

Reproduction, with BLAS/OMP threads limited to two:

```powershell
.venv/Scripts/python.exe tools/experiments/prepare_service_pupil_body.py --native-directory tmp/core-finite-shell/camera-advance-v1 --mesh-deflection 0.025 --output-directory tmp/core-body-review/native-camera-advance-v1
.venv/Scripts/python.exe tools/experiments/render_service_pupil_body.py --body-directory tmp/core-body-review/native-camera-advance-v1
$env:POKEBOT_OPTICAL_NATIVE_DIRECTORY='tmp/core-finite-shell/camera-advance-v1'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_pupil_optical_regions.FCMacro
.venv/Scripts/python.exe tools/experiments/screen_service_pupil_optics.py --native-directory tmp/core-finite-shell/camera-advance-v1 --body-directory tmp/core-body-review/native-camera-advance-v1
.venv/Scripts/python.exe tools/experiments/prepare_camera_body_cad.py
```

Producers preserve existing outputs rather than overwrite them. Preparation
replaces four optics assets and fifty native mounts, independently verifies
54 baseline camera skins against supplier-placement OBJ meshes, then applies
the implemented native displacement to each camera. Metre assets have explicit
unit scale one. White artwork retains Y/Z and UVs, moving only to follow the
new physical cover; original retained physics arrays are exactly unchanged.
Twenty images pass 218 compiled-component/rendered-skin checks, with maximum
error 0.00006552 mm. Inspected neutral three-quarter/rear and bent side/face
views: silhouette and fixed palette retain the previous candidate; small
supplier-colour lens rings and jagged source white-print edges remain visible.
The base material is not the final textured metallic finish.

The native-region producer accepts an explicitly bounded workspace directory
and proves flat regions/opaque voids on that assembly's saved actual shapes,
using the original window-definition datums. Archived the prior native proof
and five current sensitivity campaigns before editing either optical producer.
The old zero-advance report was already archived before the earlier sensitivity
changes; attempting to rearchive it correctly rejects its now-stale producer,
so it is not presented as newly bound evidence. Actual mounted camera frames
must equal the full-body preparation frames. The new finite campaign passes
144/144 cases and 98,784 rays, including 62 opaque native components; purchased
camera envelopes are excluded from their own internal lens path explicitly.
No optical image-quality qualification is inferred. Five optical-region helper
tests pass again.

`prepare_camera_body_cad.py` emits two pose payloads with actual MuJoCo scene
white vertices/normals, native owner frames, 56 part bindings and camera
displacements. `build_camera_body_in_open_gui.FCMacro` is prepared but **not
executed**. It is intended to save/reopen owned copies, compare source shape,
mesh and material readback, capture eight views and restore the user's original
document. Attempts to access the existing GUI were rejected by the desktop
helper as minimized/intervening input; no further UI inputs are being sent.
Never claim this unexecuted producer proves CAD appearance alignment.

`check_advanced_camera_extraction.FCMacro` screens a proposed cartridge-only
route against the actual finite core, liners, covers, opposite camera and
fixed bracket interfaces. It writes atomic incomplete checkpoints. Early
results reject 0.4 mm forward release due to 0.4373 mm³ liner overlap; larger
upward positions also collide. This route is not adopted. Missing harness,
loose-nut retention, tools and core cross-tie integration remain exclusions;
discrete samples are not continuous-sweep certification.

## Native flat pupil windows, liners and camera advance — 7 December

The shared-world-boundary probe fixes the optical-join failure without healing
or relaxing native validity: cut the actual cover in assembly coordinates,
reuse its adjoining front edge for the loft, unite the extruded primitives,
then join the patch. Separately transforming/cutting a near-coincident edge
introduced an incompatible curve/surface representation. The successful probe
and prior state are frozen by
`tmp/core-finite-shell/before-shared-world-pupil-construction.json`.

The first complete saved-assembly check then passes the core, both new covers
and a screw, but fails on detailed supplier insert geometry: hundreds of
strict curve/C0/self-intersection findings. This is separate from the now-fixed
optical join. The report remains incomplete, with its successful per-part
readback entries, under `pupil-covers-v1/`; archive receipt:
`pupil-covers-v1-reopened-geometry-archive.json`. Do not promote the raw supplier
detail to a manufactured solid or infer purchased mass from it.

Current configuration `smooth-torso/service-pupil-covers-v1.json` has schema
revision 2 and writes `tmp/core-finite-shell/pupil-covers-v2/`.
`build_service_pupil_covers.FCMacro` retains supplier detail as non-physical
reference, uses sourced analytic insert envelopes and checks only the intended
heat-set interface overlap. The initial default-volume comparison was too
numerically sensitive; `before-insert-containment-check.json` preserves it.
The replacement is a native geometric containment check, retaining the same
1e-7 mm³ unintended-overlap gate. It does not relax free-clearance acceptance
or claim PA12 insert qualification.

New 1.2 mm projected-X PA12 liners are derived from this core, set back 3.8 mm
from its master front surface, and cut with real 10 mm pupil apertures. Both
clear the core and new covers. A separate attempted reuse of the earlier
liners completes but fails: about 601.5/370.6 mm³ cover overlap. Preserve
`retained-pupil-liners-v1/native-report.json`; those liners are not adopted.
All fourteen new parts pass strict construction and reopened checks. Export
with `POKEBOT_NATIVE_ASSEMBLY_REPORT=tmp/core-finite-shell/pupil-covers-v2/native-report.json`
and `POKEBOT_MESH_DEFLECTION_MM=.0125` using the existing declared-part exporter.

`prepare_service_pupil_body.py` and `render_service_pupil_body.py` produce the
whole-character optics test in `tmp/core-body-review/native-pupil-core-v1/`.
The first export inherited a millimetre asset scale despite metre OBJ vertices;
registration rejected it. Receipt `before-optical-mesh-unit-correction.json`
preserves that attempt. The corrected export explicitly sets unit asset scale.
Source white UVs/YZ outlines and colours are unchanged, with up to 0.328 mm
depth projection onto actual cover triangles. Twenty before/after images and
native asset/white-print registration complete. These do not constitute an
updated matched full-body CAD delivery or final appearance acceptance.

`check_pupil_optical_regions.FCMacro` independently proves native flat plate,
empty core-cylinder and liner through-hole regions. The optical campaign may
use analytic Snell paths only while both interfaces remain in the proven flat
region. `optical_region_bounds.py` has five tests for caps, radial bounds,
clipped segments, reversal, parallel cases and invalid inputs. Uncertified
opaque paths fall back to native BRep intersections; triangle ink broadphase
rejects only triangles outside a conservative finite forward-ray box.
`screen_service_pupil_optics.py` executes 144 finite-pupil sensitivity cases /
98,784 rays. Baseline: 137 pass, 15 ink interceptions. Axial advances 0.5/1 mm
leave 4/1 interceptions; 1.5/2/2.5 mm pass. Those advances are pose studies, not
mounted geometry approval. Initial baseline code/report bytes are retained by
`before-camera-advance-sensitivity.json`. Real entrance pupils, finite continuous
apertures, autofocus, haze, throughput and manufacturing remain unqualified.

`smooth-torso/camera-advance-v1.json` selects a 2 mm advance and M3x10 ear
screws. `build_camera_advance.FCMacro` moves the source camera-attached units,
adds integral PA12 ear stand-offs to retain fixed bracket seats, changes four
ear screw envelopes, and retains other fixed core interfaces. Output:
`tmp/core-finite-shell/camera-advance-v1/`, 66 core/mount/procurement
representations, local mutual/core/camera-envelope screens and saved readback.
Camera device envelopes are separate from supplier visual detail and cannot
supply purchased mass. Positive axial nut retention, full service paths,
harness/tool access, real datums, loads and whole-body integration remain open.

Headless full-body save control preserves all 477 objects and appearance
buffers but drops `GuiDocument.xml`. See `headless-save-report.json` in that
directory. No such control file replaces the current complete CAD. Byte-only
BRep transfer comparison also differs after serialization; the diagnostic
`core-transfer-report.json` must not be read as proof of physical geometry
change or equality. Native geometry/frame checks remain necessary.

Moment runner now accepts an explicit workspace study directory, native
tolerances and new report basename. Both `mass-report.json` and
`mass-tight-report.json` pass 12/14 complete checks: new covers pass mesh versus
native moments but still fail native numerical convergence. No gate or geometry
is changed to obtain acceptance; the raw states are archived before runner
changes. Supplier insert envelope moments now pass, while actual insert masses
remain unverified. Optical mass adoption is still open.

The immutable core and eye-service follow-up publications are registered as
artifacts 373/374. HTML rebuild succeeds through its full evidence audit, and
the static link/anchor check finds 724 local references with zero issues.
Browser layout is not claimed verified. Main complete-body acceptance remains
the preceding matched CAD/MuJoCo candidate until the updated body is matched.

## Service resumption and retained pupil-camera audit — 7 December

The explicit pause terminated sessions 12444 (native bare-cover service check)
and 26052 (local publication) with exit 1. At resume, no native/Python worker
survived; there was no completed eye-access report or publication destination.
This is a restart after verified termination, not an observation timeout.
`check_service_eye_extraction.FCMacro` now writes source-bound atomic incomplete
checkpoints after each sample and a completed final report only after all 54.
The resumed run passes every sampled pose. The original interrupted log remains
`v2/eye-extraction.log`; current complete evidence is
`v2/eye-extraction-report.json` and `eye-extraction-resumed.log`.

`publish_service_core_study.py` completes the 28-file immutable local bundle
`smooth-torso/service-core-v2/`. It preserves the four insert native-integration
failures; it does not require or imply their convergence. Fine-mesh comparison
gates still pass for all twelve parts, while only eight complete numerical
checks pass. The original global 372-artifact audit passes before publication.

Reading the earlier pupil-camera/mount engineering exposed an embodiment
mismatch: `check_service_core_camera_paths.py` tests the old outer-mask Wide
poses, whereas the full-body XML retains Standard cameras inside the pupils.
The new `check_service_core_pupil_alignment.py` checks all 54 supplier meshes
against the actual retained skin vertices, preserving their source placement.
It traces 1,372 rays at each of 0/2/4/6 mm assumed virtual-pupil recesses on both
sides. All 10,976 clear the represented native opaque core and source white ink.
The curved cover produces up to about 0.7134 degrees of exit-direction change;
point-pupil clearance does not recover the earlier finite-aperture/flat-window
qualification. Complete-body shifted opaque backing copies are appearance
proxies, not adopted camera-clear physical liners. They must be replaced during
integration; neither screen validates those proxies or missing mount/retainer
geometry. The HTML explicitly distinguishes the old diagnostic from retained
camera evidence.

`smooth-torso/service-pupil-covers-v1.json` and
`build_service_pupil_covers.FCMacro` attempt a larger native flat pupil zone
inside the unchanged mask boundary, keeping camera poses fixed. Pupil surface
points are intersected with the actual native core, not read from artwork.
Initial failures are retained by `before-pupil-solid-api-correction.json` and
`before-pupil-native-curve-diagnosis.json`. The first was a helper-call error;
the next is a real strict `InvalidCurveOnSurface` failure. No shape-healing,
relaxed validity check or adoption is inferred. Diagnostic reruns save failed
native checkpoints to make individual Boolean stages inspectable.

`render_service_eye_extraction.py` makes prescribed removal clips from the
completed native key poses, with separate opaque and labelled cutaway views.
Rear panel/screws are removed. Source white ink is partitioned and bound to
each moving eye cover instead of floating on the fixed shell. The first split
skin incorrectly retained unweighted unused vertices; its source and XML remain
in `v2/eye-service-motion-failed-skin-weights/`. The corrected producer compacts
each skin's vertices/UVs with its faces and uses complete bone weights. Every
rendered moving cover is checked against the independently requested native
transform; videos are fully decoded after encoding. Interpolation is not a
continuous native collision proof, a physics simulation or learned motion.

## Finite core eye ports and rear service hardware — 6 December

Configuration: `smooth-torso/service-core-v2.json`. Producer:
`tools/cad/build_service_core_v2.FCMacro`. Output:
`tmp/core-finite-shell/v2/service-core-NOT-FOR-MANUFACTURE.FCStd` and
`native-report.json`. The completed report binds the saved CAD, twelve BReps,
native geometry/clearance checks and reopened shape/refinement settings.
Parent checkpoint, validated adaptive mass report, mask outlines and exact
curved cover sources are checked before construction. No parent appearance
or complete-body physics model is overwritten.

Supplier inputs and provenance are under `assets/vendor/ruthex/` and
`assets/vendor/accu/`; the manifest is
`assets/vendor/ruthex/M3-service-interface-provenance.json`. The Accu M3x14
countersunk screw has a simplified envelope with hex drive and a catalogue
mass override; thread helices are omitted. Ruthex RX-M3x5.7 inserts use actual
manufacturer STEP geometry, placed from the optimal bounding box and local
inward normals. Heat-setting, PA12 pullout, preload, alloy/mass, physical tool
selection and supplier redistribution rights are not inferred from CAD.

Preserved failures and repairs:
- `before-port-cleanup-archive.json`: native mask cutting contours contained
  sub-micrometre edges. Only the outer cut-tool contour is simplified with a
  0.005 mm sampled-deviation limit after 0.001 mm native curve sampling. Cover
  solids and eye artwork are unchanged. Five polyline tests cover the helper.
- `before-ordered-union-archive.json` and `before-early-pilot-archive.json`:
  unordered unions and late insert-hole cuts produced invalid native curves.
  The adopted construction cuts pilots in separate frame/boss pieces, builds
  that backing module with bridges, then joins it once to the core.
- `before-explicit-refine-archive.json`: automatic `Refine=True` inherited from
  application preferences reintroduced invalid curves. `native_boolean.py`
  requires an explicit refinement choice. Rear structural operations use
  false; source-compatible and panel operations retain true. These settings
  are independently checked after reopening the assembly. Raw probes are
  retained in the owned `union-orders/`, `early-pilots/`, `feature-flags/` and
  `explicit-refine/` directories. No shape-fixing operation or relaxed validity
  check is used. FreeCAD 1.1.4 runs OCCT 7.8.1; the optional QA binding is
  cadquery-ocp 8.0.1.1.0 and must remain recorded separately.

Reproduce native part export with
`freecadcmd.exe tools/cad/export_native_assembly_meshes.FCMacro`. Default
deflection is 0.075 mm; set `POKEBOT_MESH_DEFLECTION_MM=.0125` for the separate
fine directory. The exporter reads only the explicit physical parts list,
verifies source hashes and valid single solids, and refuses nonempty output
directories. Construction references are excluded. Geometric display normals
do not change positions/winding or prove independent mesh mass validity.

Run `.venv/Scripts/python.exe tools/experiments/check_service_core_camera_paths.py`
for the native opaque-material camera screen. Four ideal-pupil cases of
1,372 rays pass; actual BRep intersections distinguish cavity air from shell
material. Covers retain the earlier two-interface mesh refraction model.
`brep_segments.py` has three tests covering through-wall rays, hollow cavities,
inside origins and endpoint handling. This is not camera-system qualification.

Run `.venv/Scripts/python.exe tools/experiments/review_service_core.py` for local
construction views and compiled mesh-registration checks. Eye artwork retains
the original skin, texture coordinates and display inflation. A mesh-based
conversion gave different shading/visibility and was rejected; reference-group
visibility and a coplanar brown source patch were also corrected. Immutable
receipts `before-art-overlay-correction-archive.json`,
`before-art-group-visibility-archive.json`, and
`before-native-art-skin-archive.json` preserve those attempts. The final native
shell supplies the brown surround, and the original skin supplies white ink.
These are local views, not final complete-body CAD screenshots or training.

Run `.venv/Scripts/python.exe tools/experiments/check_service_core_moments.py`
with optional `--deflection .0125` for adaptive Gauss/Gauss–Kronrod convergence
and independent closed-mesh moments for all twelve components. The coarse
insert inertia comparisons fail the original 0.1% gate; retain that evidence
while checking refinement. The 0.0125 mm meshes pass the mesh comparison for
all twelve parts, but the four inserts retain a native Gauss/Kronrod volume
disagreement of about 0.00829%, above the separate native-method convergence
gate. `diagnose_insert_integration.py` tests local-origin integration at three
tolerances without changing geometry; it does not resolve the disagreement.
The initial OCP 8 bounding-box return binding error is retained in
`insert-origin.log`; the supported corner-point access is used in the final
diagnosis. A separate scale/span probe is retained in the owned temporary case.
Primary API semantics: https://www.occt3d.com/dev/doc/refman/html/class_b_rep_g_prop.html.
Neither reported error estimates nor tighter requested tolerances are treated
as proof of agreement. Bare PA12 density scenarios exclude coatings,
manufacturing variation, mounts and other installed components. No optical or
insert material mass is invented and no installed ledger adoption is implied.

`tools/cad/check_service_eye_extraction.FCMacro` samples an inward retreat,
centering inside the cavity, quarter-turn and rearward exit for each bare
optical cover. The rear panel and screws are removed, while native core/frame
and inserts remain. It records native material overlap at each pose and never
claims a continuous swept path or access with future camera/mount/harness and
retention parts. Output: `v2/eye-extraction-report.json`. The first diagnostic
is in progress; do not infer completion from the log or a few clear samples.

## Finite native core and upper rear service panel — 6 December

`tools/cad/build_finite_core_study.FCMacro` reads
`smooth-torso/finite-core-v1.json` and preserves the current native occupied
core exterior in a separate finite-shell construction. Inner native control
surfaces contract XY by 0.98 and translate down 3 mm; this is not a
constant-normal offset. Native curved-surface separation is 3.0 mm; cavity
escape above the experimental Z850 open base is zero. Rounded-rectangle rear
cutting tools separate a 210 by 250 mm upper service panel with an approximately
0.8 mm nominal seam. The panel lacks retention, lip, sealing and extraction
qualification. The existing Z800 battery study sits below this core; this
upper access panel must not be presented as battery access.

The first analytic-normal mesh export failed and was preserved by
`tmp/core-finite-shell/v1/initial-export-failure.json` and
`before-export-diagnostics-archive.json`. The diagnostic rerun saves native
geometry before tessellation and retains an incomplete source-bound report
until export and saved-shape checks succeed. That slow analytic-normal exporter
was deliberately stopped after its owned PID/command line was verified and an
immutable saved-CAD checkpoint plus fast replacement export were established.
Its parent report remains incomplete; do not promote it. This was a performance
change, not a restart following an observation timeout or a relaxed geometry
gate. The source/native bytes are retained by the checkpoint archive.

`export_finite_core_checkpoint.FCMacro` reads that immutable checkpoint,
independently rechecks native walls/seam and writes all native triangles with
face-local area-weighted normals. It removes no triangles, changes no vertex
positions and repairs no winding. The initial receipt-field error is retained
in `failed-receipt-key.log`. Coarse 0.075 mm results failed the default native
mass comparison. Archive: `before-refinement-archive.json`. For the finer run:
set `POKEBOT_CORE_EXPORT_DEFLECTION_MM=0.0125`, run that macro, then run
`review_finite_core_study.py --checkpoint-export --refinement .0125`.
Outputs: `fast-export/refinement-0.0125/`, 743,484 fixed-shell and 19,140 panel
triangles. The original default-property comparison remains marked failed.
The initial camera-side labels were corrected after inspecting the images;
current rear-open views show the actual hatch/cavity. These are local
construction views without eyes/limbs, not replacement character visuals.

The nonconverging default mass discrepancy was investigated, not waived.
`export_core_precision_breps.FCMacro` exports the same native solids and checks
readback. Install the optional `cad-qa` extra (cadquery-ocp 8.0.1.1.0); actual
install/download hashes are recorded in `ocp-install.json`. Then run
`check_core_precision_moments.py`. It compares default properties, adaptive
Gauss at 1e-7/1e-9, adaptive Gauss–Kronrod at 1e-9 with B-spline span use, and
independently integrated closed fine meshes. Default OCCT reproduces the
FreeCAD property value; adaptive methods converge closely to the mesh instead.
Both parts pass unchanged 0.1% volume/inertia and 0.020 mm COM gates. Fixed-shell
mesh errors: 0.00273% volume, 0.00534 mm COM, 0.00495% inertia. Panel COM error:
0.00642 mm. Gauss/Kronrod fixed-shell volume difference is 1.75e-7 relative.
No geometry changed to obtain these comparisons. Integration error estimates
are numerical diagnostics, not guaranteed bounds or material uncertainties.

The source-bound report is `precision/mass-report.json`; completed mass,
export and mesh states are archived by `qualified-geometry-mass-archive.json`.
Five tests cover translated-box and sphere properties, centred inertia and
invalid inputs. The source docs/API references are embedded in the report.
Use converged properties for future reconciliation; do not silently reuse the
default native numbers as an exact authority on this thin B-spline shell.
No installed mass, body approval, service, optical, load or training readiness
follows from this local numerical verification. Native GUI review/default
visibility, eye/shoulder ports and whole-body integration remain next work.

## Native shoulder-shield construction — 6 December

Source/licence record: `smooth-upper-arms/joint-cover-references.json`.
Pollen's current documentation describes Orbita 2D at shoulders/elbows and
3D at wrists/neck; its CAD page was marked in progress. The public legacy
3D repository is not that current shoulder package. No external CAD/images
were copied; the original geometric prototype does not select a supplier.

Run `prepare_spherical_shoulder_study.py`, then native
`build_spherical_shoulder_study.FCMacro` and
`check_spherical_shoulder_study.FCMacro`. Config:
`smooth-upper-arms/spherical-joint-v1.json`; working outputs:
`tmp/shoulder-spherical-covers/v1/`. Native constructors preserve sphere,
cavity and trim dependencies. Both native arm-to-socket radial lower bounds
are 2.0 mm; 56 directions per side retain at least 1.5 mm between shields.
These results concern the proposed re-centred joint only. Actual supports,
connectors, loads, tolerances, cabling, torso and visible transition are absent.
The assumed neck cone is obstructed in 11 diagnostic directions per side.

The initial sampled-radius geometry had only 0.0132 mm clearance to the actual
native cavity wall. Its bound inputs/producers/reports/outputs are preserved
by `before-native-clearance-sizing-archive.json` and `sampled-radius-history/`.
The corrected producer sizes against an exact point-to-native-solid distance;
readback independently enforces the declared 2.0 mm nominal gate. This does
not replace a manufacturing tolerance budget. Earlier lint cleanup also has
its own preserved report state. No complete-body axes or mass were changed.

`render_spherical_shoulder_study.py` creates six local native-derived views,
checks compiled mesh registration below 0.001 mm, and takes zero physics
steps. An initial mesh-view API error was corrected to use model-level
`mesh_quat`/`mesh_pos` arrays before producing the completed render report.
`capture_spherical_shoulder_in_open_gui.FCMacro` creates a separate GUI-saved
editable local assembly with the real source arm cuts, hides construction
solids and captures actual CAD views. It reopens and checks native shapes,
closes owned documents and restores any original document. There were no
user documents open at this invocation; the single owned CAD process was
closed afterwards and its absence verified through app inventory.

`publish_shoulder_joint_study.py` freezes 21 files under
`smooth-upper-arms/joint-v1/`, archives every report-bound state and verifies
portable MuJoCo array equivalence. `shoulder_joint_review_section.py` appends
a collapsed local-study section below the unchanged complete-body review.
The new registry has 372 passing artifacts; static link check reports 702
references and no issues. Browser layout remains unverified. Fourteen tests
across spherical fitting/aperture, membrane metrics and review packaging pass;
Ruff passes all new producers/helpers. Neither appearance nor engineering
approval follows from these local checks.

## Native arms complete-body delivery and rejected collar hypothesis — 6 December

`tmp/core-body-review/native-arms-v3/` now contains the complete saved CAD and
MuJoCo trial with actual native finite upper-arm cuts on the corresponding
moving links. Reproduce through `prepare_native_arm_body_review.py`, the
configurable `render_body_appearance_trial.py` and `prepare_body_trial_cad.py`,
then run `build_native_arm_body_in_open_gui.FCMacro` in the existing GUI.
Follow with `verify_body_trial_delivery.py` and
`check_native_arm_body_readback.FCMacro`. Config:
`smooth-upper-arms/body-integration-v1.json`; XML:
`complete-body-native-arms-UNADOPTED.xml`; CAD prefix:
`character-native-arms-`. Reports bind source/output hashes. The initial glossy
arm display was archived before setting explicit native material properties;
the current material is base colour, not the agreed qualified metallic coating.

`export_upper_arm_mesh_refinement.FCMacro` has completed. The 0.0125 mm exports
pass `review_upper_arm_surface_study.py --refinement .0125` without its
inspection-only failure flag: left/right COM errors 0.001587 / 0.002714 mm.
Volume and inertia also pass unchanged gates. Coarse failures are retained.

`publish_body_trial_review.py` freezes the current delivery in
`smooth-upper-arms/matched-body-v3/` (147 files, 113 portable asset bindings).
The rebuilt HTML's `native-arm-body` chapter uses immutable snapshots. Static
link report: `tmp/core-body-review/native-arms-v3/html-link-check.json`, 692
references, no issues. The standard 371-artifact audit passes. Temporary GUI
documents were closed; original user documents were preserved and minimized.

`screen_native_arm_collars.py` uses
`smooth-upper-arms/collar-motion-screen-v1.json` and writes
`tmp/core-body-review/native-arms-v3/collar-motion-screen/report.json`.
It computes principal stretches on original affine triangles intersecting
the root/cuff bands, retaining both source-bind and arms-down metrics. Its 168
requested poses are not mechanical limits. Arms-down worst shoulder stretches
are 68.651 / 68.901; corresponding 99th percentiles exceed ten. The current
skin-deformed collars are graphics placeholders, not qualified flexible parts.
No thickness, stress, fatigue, self-contact or continuous-path claim follows.
`tests/test_membrane_kinematics.py` covers rigid invariance, anisotropic strain,
collapse and vertex ordering. Further work must construct actual joint covers.

## Corrected complete review publication and native arm work — 6 December

The GUI finalizer now completed and saved/reopened both corrected complete
CAD poses. Its first run rejected generic Shape-bearing reference objects
without Part view properties; `failed-gui-finalization-archive.json` preserves
that producer/report state. The guarded producer copies Part appearance while
retaining generic references. Both corrected CAD buffers and native geometry
pass readback. Use `verify_curved_face_delivery.py --finalized` for the actual
GUI-saved outputs; the original headless files remain distinct earlier states.

The reusable `render_appearance_motion.py` accepts a model, bound verification
report and new output path. The current `curved-face-motion.mp4` encodes and
decodes 72 frames at 12 fps; prescribed joint positions, zero physics steps.

`publish_curved_face_review.py` copies verified media and native files into
`design/character-exterior/studies/surface-refinement/smooth-torso/curved-face-v2/matched-body/`,
archives source evidence and compiles the portable MJCF for array equivalence.
`engineering.review_publication.package_mjcf_assets` rejects unresolved includes,
external/missing paths, compiler asset directories and unapproved replacement.
Its six tests pass. Asset filenames use a short hash plus extension because
descriptive names exceeded Windows' legacy path limit after snapshot nesting.
The initial publication was archived before that change; its immutable bytes
and failed long-path snapshot remain retained.

The new chapter is registered in `artifact-dependencies.json`. Rebuild with
`tools/cad/build_design_review.py`; statically verify with
`tools/experiments/check_design_review_links.py --output <new-report-path>`.
The latter verifies local file references and same-page IDs, not browser layout.
Temporary candidate documents and macro editors were closed; the original two
user CAD documents remain open and the existing GUI was minimized.

Upper-arm reproduction starts from
`studies/surface-refinement/smooth-upper-arms/fit-v1.json`:
`prepare_upper_arm_surface_study.py`, then native
`build_upper_arm_surface_study.FCMacro`, followed by
`check_upper_arm_native_readback.FCMacro`. Outputs stay under
`tmp/upper-arm-native-surface/v1/`. Native solids are true hollow loft cuts,
not render-only smoothing. The saved Part::Cut wrapper is a Compound holding
one solid; geometric moments must be read from `Shape.Solids[0]`. Both failed
readback logs remain alongside the successful run. Source fit changes sampled
radii by at most 3.162 / 2.972 mm before longitudinal fairing.

`review_upper_arm_surface_study.py --allow-moment-screen-failure` permits
geometry inspection while explicitly keeping `moment_screen_passed=false`.
It does not relax the 0.1% volume/inertia or 0.020 mm COM comparison gates.
Shadow maps are disabled by default for surface inspection; their diagonal
artifacts and the initial coarse report are preserved by
`coarse-shadowed-review-archive.json`. The native-derived geometry is unchanged.
`export_upper_arm_mesh_refinement.FCMacro` is running finer 0.025/0.0125 mm
exports, retaining the coarse meshes and native source. Never restart or edit
its bound inputs while its process is still live.

## Continuous core / curved-face integration — 6 December

Configuration: `design/character-exterior/studies/surface-refinement/smooth-torso/curved-face-v2.json`.
Outputs: `tmp/core-body-review/curved-face-v2/`. Reproduction sequence:

1. `.venv/Scripts/python.exe tools/experiments/prepare_curved_face_review.py`
2. `.venv/Scripts/python.exe tools/experiments/render_curved_face_review.py`
3. `.venv/Scripts/python.exe tools/experiments/prepare_curved_face_cad.py`
4. Run `tools/cad/build_curved_face_assembly.FCMacro` with FreeCADCmd. This
   producer refuses to overwrite existing CADs: archive report-bound states
   and move previous outputs first. Require the fresh completed native report;
   FreeCADCmd exit status alone does not establish success.
5. `.venv/Scripts/python.exe tools/experiments/verify_curved_face_delivery.py`
6. Run `tools/cad/capture_curved_face_in_open_gui.FCMacro` in the existing GUI
   for read-only captures. Actual captures expose grey material regressions;
   a completed capture report is not visual approval.
7. Completed subsequently: `tools/cad/finalize_curved_face_in_open_gui.FCMacro`, which
   saves separate GUI-finalized copies and checks native shapes/buffers on
   reopening. Its final filenames must be checked independently before adoption.

The rejected under-cover ink state and the pre-GUI-package-fix state are
preserved by `rejected-under-cover-ink-archive.json` and
`before-gui-package-fix-archive.json`. Both bind immutable source/output bytes
under the existing evidence-input archive. GUI streams are now retained, but
this did not restore all native appearance bindings in actual GUI captures;
the visual failure remains explicit. No training or hardware qualification.

Additional scoped optical commands:
`tools/experiments/check_core_cover_refraction.py` screens the actual native
cover interfaces; `tools/experiments/check_curved_face_camera_paths.py` checks
revised body/eye-ink interception at the two extreme assumed pupil positions.
Use their report source hashes and scope statements. The second excludes
backing proxies and unvalidated internal hardware; it cannot certify the full
camera system. Run with `OPENBLAS_NUM_THREADS=2` and `OMP_NUM_THREADS=2` to
limit numerical worker threads.

The body/ink screen completed four cases: 5,488 rays, all transmitted, no
external white-ink interception and no sampled pre/post-cover body hits. The
eight current integration reports, including explicit failed visual inspection,
were source/output-hash verified and archived in `integration-evidence-archive.json`.
No visual failure was converted into an approval by archiving it.

## Sprint restart and material decision — 5 December

The user approved the industrial PA12 rigid-shell direction with a premium
fine-textured metallic finish, preserving brown body, cream bands and white
claws. The decision is recorded in `design/character-exterior/README.md`.
No source geometry, coating product, physics arrays or mass properties were
changed by this documentation update. The visual concepts remain illustrative;
physical sample approval and coating thickness/mass reconciliation are open.
The restarted durable goal includes body readiness, verified CAD/MuJoCo and
Isaac Sim correspondence, then early balance and stepping/walking only after
the user approves the integrated body and engineering readiness checks pass.
Existing experiments retain their original unadopted/limited evidence scope.

## Native crown, complete-body alignment and finite wall — 5 December

Latest unified core experiment: run
`prepare_unified_core_study.py --crown-profile ellipsoidal`, then the native
`build_unified_core_study.FCMacro` with `POKEBOT_CORE_STUDY=ellipsoidal-core`,
then `render_torso_surface_study.py --core-variant ellipsoidal-core`.
Outputs are under `tmp/torso-native-surface/ellipsoidal-core/`. A single
periodic cubic native surface replaces the earlier artificial division.
The upper axial profile is fitted to source observations through Z1330,
explicitly excluding the topmost source ridge; fit parameters/residuals are
saved. Three-harmonic angular radii and local control-pole fairing preserve
the intended asymmetry while investigating a smoother dome. Native strict
checks and saved actual control poles/knots pass. Independent closed-mesh
occupied-volume agreement is 0.01833%. This is shape feasibility, without
eyes, shoulders, hip transitions, physical walls or mass adoption.

The preceding source-profile unified core is retained as an unadopted
control. Its mesh/native volume difference was 0.101529%, failing the
0.1% study gate. Rendering it was allowed only as a geometric preview,
with `native_mesh_volume_agreement_passed=false` and mass unqualified;
no engineering pass was substituted. Native volume partition controls
show sensitivity to representation: subdivision into identical surface
pieces changes native integrals while sampled surface changes remain below
5e-13 mm. Some partitions fail strict BOP checks and are retained as failures.
See `unified-core/native-volume-partition-report.json`; none of those controls
is a changed exterior or an adopted mass model. Initial failure logs and
pre-change source receipts remain alongside it.

Subsequent torso study: `tmp/torso-native-surface/`. Producers are
`prepare_torso_surface_study.py`, `build_torso_surface_study.FCMacro` and
`render_torso_surface_study.py`. Raw/main-skin-only controls preserve failures
caused by omitting material segment 1 (the separate eye/face artwork patch).
Earlier notes mislabeled this as a rear patch. `material_1.png` and manifest
segment `head_material1` establish its identity; the numerical calculations
already included its triangles. Subsequent names/comments are corrected.
An unfiltered extended-arm fit and the first arm-adjacent fit are archived;
the latter passed native checks but failed visual review with side bulges.
The current three-harmonic fit uses rigid-pelvis samples above Z900 and
records excluded rays rather than presenting missing shoulder data as proof.
It preserves the actual crown contour, physical-height tangent and second
derivative. Native finite differences use a 0.05 mm one-sided stencil at
100 interface samples; maximum second-derivative mismatch is
4.792e-7 /mm. Saved native strict/readback checks pass. Independent indexed
closed-mesh occupied-volume difference is 0.01893%. Shared ring IDs join the
render meshes; shadows are explicitly disabled for shape inspection.
The remaining visible crown contour irregularity is not a finish pass.
This is an occupied barrel, without shoulder branches, eye fitting, hip
transition or physical wall, and remains outside the delivered full body.

Complete appearance publication is under
`design/character-exterior/studies/surface-refinement/smooth-crown/matched-body/`.
The producer `tools/experiments/publish_crown_body_review.py` preserves raw
report-bound inputs in the evidence archive and publishes 153 outputs,
including a portable MuJoCo XML with 111 copied asset bindings. Compiled
physical/render arrays agree with the source model; no mass, contact or
policy adoption occurred. Actual CAD GUI captures use the existing window,
restore its original document/camera and close only owned documents.
Both saved poses contain 404 checked native shapes: 403 retained references
and the smooth occupied crown. Independent native control-pole error is
zero. Independent delivered CAD/compiled MuJoCo corner error is at most
0.000210 mm, excluding separately measured 0.01 mm render inflation.

Rejected hidden-crown rendering, base-join/UV band, and thin-triangle
projection controls are retained in the crown study archive receipts. The
accepted experimental join uses four positive-height rings over 12 mm,
588 correctly paired boundary edges and 0.366978 mm maximum sampled source
distance; it is not a certified continuous surface bound or approved seam.
The clip has 72 decoded frames at 12 fps and zero physics steps.

`tmp/character-rebuild-20261205T083111Z/run-report.json` records completed
artifact-audit and HTML stages, CPU affinity [0,1], source copies and unchanged
prior MuJoCo images. All 369 records pass. The saved HTML link check is
`tmp/crown-body-html-link-check.json`: 631 existing local references, 18
unique IDs and valid same-page anchors. Browser layout remains unverified.

Finite-wall construction is a separate unadopted experiment in
`tmp/crown-finite-wall/`, produced by
`tools/cad/build_crown_wall_study.FCMacro`. The first App::Link scaling method
passed individual shape checks but yielded an empty common and a retained
occupied-volume cut; native Cut refinement reported self-intersections.
The rejected exact producer, native input and logs are retained under
`rejected-link-control/`. Rebuilding native inner B-spline control points
instead gives a strict-valid nine-face wall with native Cut dependencies,
saved readback, successful actual cavity edit/restore, 3.0 mm minimum curved
separation and zero cavity escape above the experimental lower trim.
Native Boolean volume balance differs by 67.476 mm3 (0.0112% wall volume),
so it is reported rather than concealed by rounded mass numbers.

`tools/experiments/check_crown_wall_moments.py` checks three independently
integrated closed indexed mesh levels. Finest native-volume difference is
0.0221%, and finest-two COM difference is 0.02613 mm. The EOS PA 2200 density
scenario is about 0.5635 kg bare cap, excluding finish, mounts and all other
head components; no supplier, physical mass or manufacturing adoption.
Initial render/moment/source states are archived in
`pre-ring-visual-archive.json` before subsequent mesher/renderer changes.

The full goal remains active. Whole-body finish, physical shell integration,
functional hands, servicing, bilateral ankle adoption, complete mass/contact
reconciliation and user visual approval remain required before training.

**Post-study published-manifest check, 4 December:** the existing 368-record
whole-body artifact manifest still passes with zero issues. Independent output:
`tmp/ankle-rod-connections-v6/published-manifest-check.json`. The audit process
finished; no CAD CLI, render or audit job from this unit remains running.
Ten current v6/crown report states and bound source/output bytes are archived
in `tmp/ankle-rod-connections-v6/verified-v6-and-crown-archive.json`.

## V6 clearance closure and native crown trial — 4 December, 22:00–23:00

The final-source v5 native-frame overlap sweep passes all 81 poses. Its
complete distance report still finds 1.189884 mm cover clearance on rod 1,
near neutral-foot [16.8,167.7,121.7] mm. V6 changes only that anchor's Y from
30 to 26 mm, retaining v5's X/Z changes, the second anchor, all motor/crank
locations, axes, exterior and sampled domain. Analytical closure/routing,
ten saved connection-part readbacks and neutral placement pass. The full
native-frame overlap sweep passes all 81 poses. The completed distance
screen makes 2,618 native queries and prunes 21,277 AABB-separated pairs.
Minimum rod/cover gap is **2.721711 mm**, rod 2 foot end at -15/-20 degrees.
Minimum reported free rod-to-scene gap is **1.723589 mm**, rod 2 body/full
circular bar envelope to the roll bridge at +20/+20 degrees. Support-to-support
distances are outside this distance report. Nominal results do not include
assembly/thread adjustment, tolerances, loaded deformation or continuous paths.
No universal manufacturing margin or body-readiness pass is inferred.

`tmp/ankle-rod-connections-v6/native-review/` saves neutral and two extreme
local BRep configurations, each with 25 reopened shapes. Six static
CAD-derived MuJoCo engineering views use artificial component colours and
transparent/hidden foot covers. They use zero physics steps and are not
CAD GUI screenshots or complete-body training. The neutral/inner control
and v6 outer-extreme views were inspected; floating clevis/mount interfaces
remain visible unresolved design work. Both the snapshot exporter and
renderer now take the explicit connection-study path; valid v5 native/render
states were archived before that parameterization.

The visible-surface work also advances beyond render-normal smoothing.
`prepare_smooth_crown_study.py` samples the original rigid torso's crown,
with 24 source radial planes, 48 angular poles and a degree-six radial fit.
`build_smooth_crown_study.FCMacro` creates four actual curved native patches,
a collapsed apex with horizontal tangent condition and one bottom measurement
cap. It strict-checks the closed occupied solid and saved readback. This is
an experimental Z1260-and-above region, not an adopted seam or physical shell.

The first apex used one endpoint of the source's broad near-horizontal top
ridge and an oversized terminal tangent ring. Render inspection found a
puck-like bump. Inputs, native/output/render reports and bound bytes were
archived as `rejected-puck-apex-archive.json` before changing the source.
The revised apex XY is the mean of unique source points within 5 mm of the
highest height; its Z remains 1350 mm. The terminal tangent ring is half
the preceding radius. Revised front, side and three-quarter crops were
inspected, using the same artificial brown material and flat triangle normals
for both source and native trial. Residual render shadow aliasing is visible;
this is not a commercial-finish approval.

The revised native crown has five faces and a 0.15 mm exported mesh with
12,938 triangles. `check_smooth_crown_mesh.py` independently verifies indexed
closure, winding and positive tetrahedral moments: native/mesh occupied-volume
difference **0.068148%**. At 23 x 48 radial samples, maximum same-plane radial
change is 20.4378 mm near the shallow apex. That is not a surface displacement
bound: independent vertex/triangle-centre nearest-surface checks give maxima
**4.640577 mm** native-to-source (19,081 samples) and **4.818156 mm**
source-to-native (330 samples), excluding the bottom measurement cap. These
are sampled, not continuous Hausdorff guarantees. Body-join tangent continuity,
whole-head identity/proportion review, shell thickness, optics, mechanics,
mass and complete CAD/MuJoCo integration remain open. Published body review
files and dynamics were not changed. No training or material adoption.

## Anchor clearance hypotheses and native query-frame diagnosis — 4 December

The completed first distance screen makes 2,381 native distance queries and
prunes 21,514 pairs whose world AABB lower bound is at least 3 mm. All 81
poses complete; the smallest free-space gap remains 0.577941 mm. The separate
`probe_ankle_cover_clearance.FCMacro` reproduces the twelve smallest cover
distances and records closest points in world and neutral-foot coordinates.
The critical point is on the original outer rim at Z126.66145 mm, making
further cavity thinning an ineffective fix for that edge.

V4 moves both anchors -6 mm in X, leaving Y/Z and motors unchanged. It closes
the entire grid but fails the motor-case proxy route (-0.756202 mm). The
preparer now writes failed analytical evidence before raising, and marks
`analytic_preparation_passed` explicitly. The new native connection builder
and complete-motion checker reject that explicit failure. V4 evidence and log
remain under `tmp/smooth-foot-repack-motion-v4/` and
`tmp/ankle-repack-v4-preparation.log`; the valid previous input/source bytes
were archived before changing the preparer.

`screen_ankle_anchor_clearance_routes.py` evaluates twelve stated alternatives:
X changes 0/-2 mm, Z changes +3/+6/+9 mm and crank standoff changes 0/+2 mm,
each retaining the complete 81-pose domain. All twelve close and pass their
analytical route screen. V5 adopts none of them into the robot baseline;
it evaluates X-2/Z+6 with the original motor/crank placement. Proxy separation
is 2.441561 mm. The analytical torque-case maxima are 1,293.74/1,418.91 N rod
force and 31.56/34.20 Nm motor torque; these inherit the earlier declared cases
and catalogue assumptions, not measured final-body loads or a continuous-duty
qualification. Maximum inferred foot-end cones reach 18.60/19.46 degrees;
actual installed rod-end misalignment and pin retention still require review.

The configurable native connection builder regenerates actual connector
geometry from the current spec rather than retaining v3 crank/clevis positions.
It explicitly labels the earlier support/cover neutral reference as such.
V5 saves ten complete connection envelopes, reopens their cut dependencies
and has zero neutral contacts. The first full world-frame Boolean sweep has
zero physical hits but three full-cylinder clocking hits. These are **not
accepted as geometry failures or waived as passes without diagnosis**.

`diagnose_ankle_clocking_intersections.FCMacro` reproduces all three cases:
world and operand-reversed world intersections return the entire 1,187.744
mm³ cylinder despite positive native distances of 9.555/11.154/11.122 mm.
In the neutral-foot frame, both operand orders return zero volume. More
decisively, each cylinder's complete local bounding box lies above the
foot's maximum Z by 8.230/9.200/8.470 mm. The transformed wall's point-in-solid
classification is also inconsistent between these separated cases. A nested
analytic box control correctly returns volume 1 mm³ and distance zero, so
positive distances here are not merely the expected contained-solid case.
The contradictory report, producer and dependencies are archived in
`tmp/ankle-rod-connections-v5/pre-canonical-query-archive.json`.

All cover overlap/distance queries now keep the original native wall BRep
unchanged and inverse-transform the other part into its frame, for every
pose and pair. No collision threshold, domain, part or exterior is removed.
`check_rod_pose_frame_controls.FCMacro` passes 729 analytical box cases
(separated, partial overlap, containment) and 243 forward/inverse round trips
across fixed/cross/foot motion groups. Maximum vertex error is 5.0743e-14 mm.
The first canonical full sweep passes all 81 poses; it was archived before
binding the local callback's pitch/roll defaults to satisfy Ruff. A fresh
full sweep is running after that source cleanup; actual v5 minimum gaps,
local saved review configurations and CAD-derived render inspection follow.

## Clearance distances and revised cavity moments — 4 December, evening

The passing complete-connection geometry was archived before extracting
`tools/cad/rod_connection_motion_geometry.py`. Both collision and distance
screens now assemble rod bodies, full male ends, nuts, circular clocking
reservations and crank/foot connectors through that same pose function.
The fresh refactored collision report is
`tmp/ankle-clearance-repack/connection-motion-refactored/report.json`:
81 poses, zero physical, clocking or changed-support overlap records, with
all bound source hashes checked after the process exited.

`measure_ankle_connection_clearance.FCMacro` measures nominal native distances
over that same domain. A 3 mm axis-aligned bounding-box lower bound prunes
only pairs already separated by at least that distance; queried pairs check
the lower bound against the native result. Four analytic sphere controls
exercise axial and diagonal separation, tangency and intersection. Own rod
internal mating pairs are outside this free-space screen; rod-end/connector
interfaces are reported separately. **The overlap pass is insufficient:**
the first extreme pose already measures only 0.577941 mm from rod 2's
foot-nut full clocking envelope to the cover. Treat the candidate as requiring
additional internal clearance, not as approved for manufacture. The complete
distance sweep and closest-surface diagnosis are still being completed.

The wall-moment exporter and checker now accept repository-contained source
and output paths via `POKEBOT_WALL_CONVERGENCE_NATIVE`,
`POKEBOT_WALL_CONVERGENCE_REPORT` and `POKEBOT_WALL_CONVERGENCE_STUDY`.
Before editing them, both original reports and all eight referenced meshes
were immutably archived; receipt:
`tmp/smooth-foot-wall-convergence/pre-parameterization-archive.json`.
The original baseline was then rebuilt, as was the relieved candidate under
`tmp/ankle-clearance-repack/wall-moments/`. Both retain four mesh deflections
(0.4, 0.2, 0.1 and 0.05 mm). At the finest candidate level, native/mesh volume
differences are 0.018394% / 0.019873%; finest successive mesh differences are
0.028496% / 0.024054%. These are empirical comparisons, not error bounds.

The reproducible `compare_smooth_foot_wall_moments.py` checks both reports,
their source exports, native construction dependencies and every mesh hash.
Its `tmp/ankle-clearance-repack/wall-moment-change.json` records volume changes
of -650.384 / -654.587 mm³, COM displacement 0.076673 / 0.076656 mm, and
centroidal inertia Frobenius changes of 0.048464% / 0.048163%. Each tensor
is about its own part COM. No density, physical mass, whole-body inertia,
material or simulation baseline has been adopted. The rod-ledger and
independent triangle-moment tests pass together: 17 tests.

## Complete-connection motion and internal clearance repack — resumed 4 December

`check_ankle_rod_connection_motion.FCMacro` first tested the complete native rod
connections, including their full male thread envelopes, actual hex jamnuts,
full nut rotation reservations, own crank/clevis interfaces and retained motor/
support/cover references. The original v3 layout completed all 81 poses but
failed in four extreme poses: six physical contact records, with no nut-clocking
contacts. Added connection geometry removes the earlier truncated-tube cover
contacts but does not waive the remaining bridge, bearing and cover failures.
That report/source state was archived before changing the checker.

The targeted internal hypothesis in `smooth-feet/ankle-clearance-repack-inputs.json`
shifts both roll bearings and their bridge -4 mm along X, preserving the roll
axis and 44 mm bearing-centre spacing. The original joint transforms remain
unchanged. The negative X journal is extended 8 mm as a packaging hypothesis;
retention and actual shaft fits are not designed by this extension. No bearing
diameter, exterior shape or motion range was reduced to pass the screen.

`smooth_foot_cavity.py` constructs the actual inner surface. Uniform upper
relief to a 3.2 mm radial pole inset was rejected because native wall distance
fell to 2.433735 mm. A localized 3.0 mm-inset relief was also rejected: right
wall distance 2.488235 mm. Failed producers/configurations/logs are retained
under `tmp/ankle-clearance-repack-*-rejected/`. The present 3.2 mm localized
relief is centred at -30 degrees on the inner/front quadrant, mirrored by side,
with 18-degree angular sigma and a smooth transition above 75% of foot height.
It changes only cavity poles; original outer shapes are reused unchanged.
Measured minimum native walls are 2.593312 / 2.509896 mm, with zero cavity volume
outside either exterior. These nominal separations are not manufacturing
tolerance or loaded-deflection allowances.

`build_ankle_clearance_repack.FCMacro` saves separate native support and foot
cut documents under `tmp/ankle-clearance-repack/`. The independent
`check_saved_ankle_clearance_repack.FCMacro` compares all seven saved support
parts to the exact expected source changes, preserves motion groups, checks
both saved exterior signatures, cavity containment and cut dependencies.
Its first inventory comparison used internal object names for the old exported
study, whose stable IDs live in `PartID`; the reader was corrected to use the
same stable-ID rule as the producer. The failed reader/control log is retained.
This was an identity-reading correction, not a geometry change.

The user paused the goal during the first variant sweep. Its owned CAD CLI
process was stopped after 63 poses; no completion was claimed. On explicit
resume the old handle was confirmed terminal and the incomplete report and
bound source bytes archived in `paused-motion-archive.json`. A fresh full sweep
was started, rather than treating the partial run as a pass. The checker also
adds full circular body-clock reservations, so neither counterhold flats nor
hex orientation are chosen to evade a collision, and checks changed support
parts against different motion groups through the domain.

The resumed sweep completed all 81 original poses with zero physical contacts,
zero nut/body-clock reservation contacts and zero modified-support contacts.
Source/output hashes and independent readback are verified. This is the first
clear complete-connection screen for this local candidate; it remains a
sampled left-ankle result, not continuous, bilateral or whole-body validation.
Remaining work includes minimum clearance margins, axial retention, sourced
bearing load/life, bridge/journal/thread strength and fatigue, actual tool
access, manufacture, mass/inertia reconciliation and complete CAD/MuJoCo
integration. Published full-body appearance files remain their frozen earlier
review state; no new inner geometry, mechanical revision or mass has been
silently substituted into them. Ruff passes on all four repack/check modules.

## Explicit ankle rod connections — 4 December

The preceding unit delivered and checked matched complete CAD/MuJoCo hollow
feet. This unit addresses a practical omission in the old rod-envelope model:
full male threads, engagement, locknuts, counterhold and the connecting body.
The accepted exterior, baseline material, simulation mass and motion domain
have not changed.

Primary Timken pages confirm AM-4 pin-to-tip 1.562 in with 1.000 in thread,
and HXAM-4T pin-to-tip 1.938 in with 1.187 in thread. Their shoulder distances
are derived from those nominal dimensions; the AM-4 candidate uses 14.2748 mm
rather than the old rounded 14.27 mm proxy. The manufacturer's FAQ specifies
minimum engagement of 1.5 major diameters unless otherwise stated. Primary
McMaster pages supply nominal jamnut width/height: 1/4-28, 7/16 in flats and
5/32 in height; 3/8-24, 9/16 in flats and 7/32 in height. Source URLs and
fact/design-choice distinctions are saved in `smooth-feet/rod-connection-inputs.json`
and the existing vendor provenance manifest. These facts do not qualify
thread strength, material or UNJF mating compatibility.

`adjustable_rod.py` accounts for jamnuts inside exposed thread length instead
of silently adding them beyond the connecting-body ends. It rejects impossible
jamnut space, inadequate engagement at maximum extension, insufficient body
length and non-finite dimensions. Eight tests cover nominal catalog budgets,
extension limits, insufficient room, invalid inputs and pin-length changes.
Adjustment changes calibrated pin spacing; it requires measurement and a
kinematic-model update, not a silent hardware-only adjustment.

`build_ankle_rod_connections.FCMacro` reads the source-pinned v3 neutral scene
and builds a 12 mm outside-diameter machined-body hypothesis with 8 mm central
relief and crank-end counterhold flats. Each body is a saved native `Part::Cut`
of a flatted blank by explicit bore proxies. Complete male-end swept envelopes
include their inserted thread portions. Four hex jamnuts use sourced nominal
dimensions; separate full circumcircle reservations cover arbitrary nut clocking.
No hex orientation was selected just to pass a tight space.

For the two nominal pin distances 117.153745 / 228.954144 mm, connecting-body
lengths are 69.803545 / 175.603944 mm. Crank exposure is 6 / 12 mm and foot
exposure 8 mm. With independent +/-1 mm setup adjustment, minimum crank
engagements are 18.4 / 12.4 mm versus required 9.525 mm; minimum foot engagement
is 21.1498 mm versus required 14.2875 mm. These are nominal axial budgets,
not manufacturing tolerances or a material-specific strength proof.

Ten physical-part envelopes pass strict CAD checks, save/reopen volume
readback and native cut-dependency retention. The neutral reference has zero
intersections for the physical parts and full nut-clocking reservations.
This is not a motion pass: the remaining v3 extreme-pose failures are still
open, and all new connection parts must be carried through that domain.
Thread major-diameter bores replace helical thread detail; actual internal
thread specification, engagement/runout inspection, torque, locking, wrench
access and fatigue remain required. Both commercial ends are RH in this
candidate, so adjustment requires disconnecting a pin. Material and physical
mass remain null. No manufacturing release or training authorization.

Evidence and native document: `tmp/ankle-rod-connections/`. Prior source/report
states were archived before producer changes. The completed report's sources
and native hash are checked directly; FreeCAD exit zero is not used as proof.
Ruff and the eight new ledger tests pass. No new GUI instance was opened.

## Matched complete hollow-foot CAD and MuJoCo review — 4 December

The previous unit completed the third native ankle sweep and retained its
failures. This unit closes the appearance-artifact gap: the newer native hollow
feet now appear in complete saved CAD assemblies and in the matching complete
MuJoCo model. This does not adopt the candidate hardware or certify readiness.

`prepare_smooth_foot_body_review.py` verifies current wall, outer-foot and claw
assembly evidence, confirms the CAD/MuJoCo original face order agrees, and
removes exactly 4,756 original brown foot triangles. It freezes the saved native
wall cut document into `smooth-feet/matched-body/`, along with source colors,
pose transforms and capture cameras. Each foot transform is checked against
all three corresponding existing native claws. Original yellow sole/heel
regions, native claws and other character surfaces are retained.

`export_smooth_foot_wall_normals.FCMacro` exports actual outer, cavity and ankle
annulus surfaces from the frozen native solids, with analytic normals and
0.15 mm tessellation deflection. `render_smooth_foot_body_review.py` puts these
on the corresponding moving foot links in MuJoCo, verifies compiled triangle
corners/normals against the CAD pose payload, and produces two poses plus a
verified 72-frame/12-fps clip. It checks that body mass, COM, inertia, inertial
orientation, actuator gear and joint limits remain unchanged. These are
non-contact, zero-mass visual meshes; zero physics steps were taken.

Using the computer-use skill, the existing FreeCAD window was selected from
the returned inventory and restored from its minimized state. The prepared
`capture_smooth_foot_body_in_open_gui.FCMacro` was opened and run through the
native UI, without a new CAD application instance. It clones both delivered
claw-body poses, updates the body face buffers and inserts actual posed hollow
foot solids. Both saved/reopened assemblies pass 403 shape checks, including
retained reference objects. It captures eight normal and eight texture-free
CAD views, closes owned documents, and restores the original document/camera.
The temporary macro editor was closed through the observed UI and the same
window minimized again. No original user document was closed or overwritten.

`check_saved_smooth_foot_body.FCMacro` independently reopens the frozen cut
component, shifts each outer Base by 0.25 mm and verifies the resulting wall
bound changes by 0.25 mm. Restoring the Base yields zero bound error; the saved
file hash is unchanged. It independently retessellates both delivered complete
CADs and records actual render-buffer global placements.

`verify_smooth_foot_body.py` compares those delivered CAD surfaces and body
buffers to independently compiled MuJoCo. Arms-down foot surface differences
are about 0.000015 mm; bent-pose independent retessellations differ at most
0.175337 / 0.211678 mm. The declared bound remains 0.3 mm for two 0.15 mm
tessellations, with vertices, triangle centres and edge midpoints sampled in
both directions; this is not a continuous Hausdorff certificate. All eight
texture-free foreground overlaps exceed 98.7204%, retaining inter-limb gaps.
Uninflated full-body coordinates/topology agree; render skin inflation remains
0.01 mm and is restored after the diagnostic. The long verifier was pinned to
two logical CPUs after confirming its exact Python process command lines.

Matched front, side, rear and bent three-quarter images were inspected.
Identity/proportions, colors and claw/foot outlines are preserved; CAD and
MuJoCo have different lighting. This inspection is not user visual approval
or a finding that all surfaces meet the final premium finish standard.

The HTML chapter reads current evidence, copies reports/media/CAD into an
immutable content-addressed snapshot and labels all unresolved mechanical,
service, contact, material and mass gates. Six new report records were added
to the artifact dependency manifest. New standard runner stages cover
preparation, normals, simulation review, independent CAD readback and alignment.
The native GUI capture remains an explicit prerequisite between review and
readback; the runner must fail on stale capture evidence rather than launch
additional GUI instances or reuse it silently.

Reproduce in order: run `foot-body-preparation` through `foot-body-review` with
the bounded runner; execute the prepared capture macro in the existing CAD
window; run `foot-body-cad-readback` through `foot-body-alignment`; then publish
`artifact-audit` through `html-review`. Current filenames and hashes are in
`smooth-feet/matched-body/*validation.json`. Known v3 packaging failures remain
separate and unadopted. No training was started.

Publication completed through the bounded runner in
`tmp/character-rebuild-20261204T080654Z/`. The dependency audit is PASS for
368 artifacts with zero issues. The new HTML uses snapshot identity
`2542b9e5b6ef5baeff8837156c9a04268dac9bfba91f2cce6ef64ad15d63e95b`.
Post-publication checks found 604 local references and 17 unique IDs, with no
missing targets or duplicate anchors. `tmp/hand-review-html-link-check.json`
pins the checked HTML hash. This is a local-link/anchor check; no browser
layout claim is made. The official color reference and approved Nov 3 render
were re-inspected alongside the new views. Foot and claw identity is retained;
remaining torso/shoulder/cuff curvature and complete hand functionality have
not been declared finished. Ruff passes on all ten producers/review modules
added or changed for this unit.

## Smooth foot surface and wall feasibility — 4 December

Continuation recovered the prior rebuild by polling exec session 11074. Its
handle was missing; current native/normal/render reports independently showed
successful completion and no `freecadcmd` process remained. No producer was
edited while that job was live. The latest foot-close comparison was inspected:
actual native surface fairing improves the ankle/forefoot transition, while
claw roots and remaining body interfaces still require work.

`control_curve_fairing.py` solves a displacement-plus-second-difference energy
with hard fixed control rows. Foot generation uses an 8 mm smoothing length;
the sole outline and last three circular ankle rows stay fixed. Horizontal
contours replace the earlier longitudinal construction, whose lower surface
showed ripples. Preserve original ground-datum observations: legacy physical
contacts meet Z=10 mm while the appearance reaches Z=0; no ground/contact or
mass authority has been silently moved. Current blank native/tessellated volume
differences are about 0.082%, not proof of converged mass or inertia.

`probe_smooth_foot_wall.FCMacro` reads the saved exterior and attempts a -2.5 mm
thickness with the upper cap removed. Both results passed basic validity but
failed strict BOP checks (`GeomAbs_C0`, `InvalidCurveOnSurface`). Report:
`tmp/smooth-foot-wall-probe/report.json`. Neither was adopted.

`probe_smooth_foot_control_cavity.FCMacro` constructs separate inner NURBS
patches from saved exterior poles. A 4 mm radial pole inset plus 3 mm raised
sole was only about 0.267 mm thick at the instep; an 8 mm radial inset still
gave only 1.132 mm. Lowering intermediate cavity rows by
`4*sin(pi*height_fraction)` mm left the right foot below 2 mm. Archived rejected
controls include exact producers, native geometry and reports under
`tmp/smooth-foot-control-cavity-rejected-*`. These show why radial inset is not
a constant-normal wall specification.

The present experiment returns to the 4 mm radial inset and lowers intermediate
rows by `6*sin(pi*height_fraction)` mm, leaving both endpoints constrained.
Both walls pass strict BOP checks as single closed solids. Exact native
exterior-to-cavity distance, excluding the original top cap, is 2.593312 / 
2.590938 mm; cavity-minus-exterior native volume is zero. Saved `Part::Cut`
Base/Tool dependencies reopen with zero volume discrepancy. The native outer
and inner surfaces remain editable and the exterior is unchanged. Evidence:
`tmp/smooth-foot-control-cavity/report.json` and its hashed FCStd/BRep outputs.
This is an exploratory variable-wall construction, not a material selection,
serviceable shell, load qualification or converged physical mass model.

The user explicitly chose to reach the current checkpoint before evaluating
an aluminium alternative. Keep that as a later supplier/robustness comparison;
do not change baseline materials or simulation mass from this discussion.

### Installed smooth-foot fit and anchor sensitivity

`screen_smooth_foot_service.FCMacro` reads the source-pinned cavity candidate
and whole-body mechanical reference, creates four native `Part::Common`
clamshells with the existing 0.8 mm seam, and records neutral intersections.
The initial screen included superseded whole foot walls; that control is
retained in `tmp/smooth-foot-service-screen-including-superseded-walls/`.
The corrected screen excludes exactly those two old wall IDs and does not
discard mechanical obstacles. The new panels overlap heel/forefoot pads and
foot-side transmission hardware. No removal-path work is represented as passed.

Additional fit measurements clip hardware only above the 126.66145 mm ankle
rim, so permitted above-rim geometry is not counted as a foot-surface failure.
The inner rod end has about 93.41 mm3 outside the outer foot envelope and the
inner clevis about 32.85 mm3; both actually intersect the curved exterior.
The outer pair remains inside with only about 3.18–3.30 mm exterior reserve.
The failed wall fit therefore reflects both cavity design and real mechanical
placement, rather than merely a visual seam.

`screen_smooth_foot_anchor_room.FCMacro` tests nine rigid local envelope
translations without adopting them. Rearward 8 mm / downward 3 mm gives
3.793 / 3.936 mm exterior reserve for the inner rod-end / clevis proxies.
Rigid translation is not regenerated articulation or a revised mounting path.
`screen_smooth_foot_anchor_kinematics.py` separately changes the inner anchor
from [48,-30,-30] to [40,-30,-33] mm relative to the roll pivot, recalculates
neutral rod lengths, and screens four upper crank standoffs. The 18 mm control
has -1.824 mm minimum sampled rod/case proxy gap; 30 mm gives +2.990 mm.
All four close on the declared sample grid. The 30 mm case has maximum
condition number 2.2005 and illustrative peak rod force about 1.33 kN, requiring
real support/strength assessment. The case screen uses 81 poses; analytic
closure and virtual-work results are sampled, with nominal catalog limits and
illustrative loads. No baseline route, motor location, outer appearance,
contact datum or physical mass was changed. Exact new CAD checks are next.

### Exact repack sweeps and independent curved-wall moments

`prepare_smooth_foot_repack_motion.py` pins all 81 original 5-degree pitch/roll
combinations. `check_smooth_foot_repack_motion.FCMacro` rebuilds sourced rod-end
envelopes, tubular rods, crank forks and foot clevises at each pose, checking
strict native solid validity and actual intersections with the curved foot
wall, motor/support references and opposite transmission. The first run
completed with wall failures in all 81 poses and a rod/bridge hit in one.
Its source state was archived before adding the configurable study directory.

`prepare_smooth_foot_repack_v2.py` sets attachment offsets to [38,30,-32] and
[40,-30,-36] mm, lower/upper crank standoffs 14/30 mm, and recalculates neutral
rod lengths. It retains motor cases and all 81 poses. Its analytic rod/case
proxy reserve is 2.6318 mm. The exact run completed but failed: inner tube/wall
hits in 24 poses, inner rod-end/wall in 13, and one tube/bridge hit per rod.
The outer foot-end/clevis wall hits are gone. These are finite pose samples,
not continuous path certification, and the new lowered clevis mounts have
not been structurally integrated. No candidate has replaced baseline geometry.

`inspect_smooth_foot_repack_contacts.FCMacro` independently rebuilds the worst
recorded pair contacts in the neutral foot frame. The editable inspection
assembly retains moving part, obstacle and intersection solids. It confirms
the recorded overlaps; native bounding boxes are explicitly conservative.
The worst inner foot end has only 0.9946 mm reserve to the exterior below the
rim. The worst tube/wall case includes 2.8544 mm3 outside the exterior. A
10/8 mm tube sensitivity removes one bridge contact but leaves the other
and the cover conflict, so reducing rod stock is not adopted as a solution.
An initial diagnostic failed because a tube clipped entirely above the ankle
rim produced an empty shape for `distToShape`; the failed log is retained.
The corrected diagnostic records null distance for zero below-rim solids,
and validates current hashes rather than trusting FreeCAD's exit zero.

`triangle_mass_properties.py` independently integrates signed tetrahedra,
retaining cavity signs and using a local origin. It rejects open/non-manifold
indexed topology, wrong winding, invalid indices and nonphysical oriented
moments. It does not claim to detect self-intersections. Nine tests include
an analytic unit tetrahedron, rotated/translated eccentric box cavity, scale
laws and malformed meshes. `export_smooth_foot_wall_convergence.FCMacro`
cleans cached triangulation and independently remeshes the saved strict-valid
walls at 0.4, 0.2, 0.1 and 0.05 mm deflection. The finest meshes have 81,724 /
81,956 triangles. `check_smooth_foot_wall_moments.py` verifies source and mesh
hashes, then compares volume, COM and full centroidal tensors across levels.
Finest successive volume changes are 0.02521% / 0.02296%; native-versus-finest
COM differences are 0.00426 / 0.00532 mm and inertia norm differences
0.03662% / 0.03833%. Report: `tmp/smooth-foot-wall-convergence/moment-report.json`.
These are observed convergence differences, not rigorous bounds. Material,
mass, loading, service and final-body adoption remain unresolved.

Validation for this unit: 29 tests across moment integration, surface distance
and control fairing pass; Ruff passes on all newly added producers and library
code. No new training, GUI instances, material revisions or supplier orders.

### Centreward inner ankle attachment — third native layout

`prepare_foot_repack_candidate.py` generalizes candidate preparation around a
versioned JSON configuration, leaving the previous producers and evidence
intact. `smooth-feet/ankle-repack-v3-inputs.json` retains the v2 outer attachment
and crank standoffs, changes the inner attachment to [40,-24,-33] mm, and
recalculates both neutral rod lengths. The analytic case-gap lower bound is
2.9467 mm. Full native CLI run completed with all 81 poses and strict solid
checks; it still fails. Counts: inner tube/cover 2, inner foot-end/cover 1,
inner tube/bridge 2, outer tube/bridge 1, inner tube/roll-bearing 1.
The cover geometry and motion domain were not altered.

The contact inspector now takes a repository-scoped study directory and
loads the named support obstacle rather than treating every contact as a
bridge. It explicitly rejects unsupported non-foot motion groups. Its prior
v2 report/source state was archived before this change. V3 contact readback
confirms the worst foot-end cover intersection is approximately 0.001 mm3,
with 3.9481 mm exterior reserve. The worst tube/cover overlap is 1.745 mm3,
with 2.5369 mm reserve. A trial 10/8 tube clears the bearing and one bridge
contact but leaves other overlaps; it is not selected. The v3 report and
worst-contact native assembly remain unadopted under
`tmp/smooth-foot-repack-motion-v3/`.

Supplier research clarified a larger implementation gap: the existing rod
geometry describes ideal tubes/end envelopes, not the actual tapped adapters,
thread engagement, locknuts or support details. A stock-diameter reduction
must include those parts and their load paths. The primary Timken MM-M6 page
lists a 19 mm eye/M6 thread versus the current larger foot-end proxy, but its
13-degree clevis and 23-degree shoulder-bolt mounting angles cannot be assumed
to certify this installed joint. NHBB's primary misalignment reference also
distinguishes mounting-specific and design-reference angles. SKF SI6E's
13-degree catalog tilt is insufficient by itself for the roughly 18-degree
required foot-end cone. No candidate has been substituted. Source/limits
manifest: `assets/vendor/ankle-rod-ends/source-provenance.json`.

The PDF skill was used to attempt visual verification of Timken's angle
diagrams. Direct download returned HTTP 403; the web screenshot interface
returned only a citation and the alternate search connector could not render
the PDF. No primary diagram inspection is claimed and the angle convention
remains an explicit qualification item. No web forms, supplier messages or
orders were submitted.

## Smooth finite claw shells — 3 December

The preceding short turn opened the complete CAD for the user; it did not
advance the design. This continuation inspected the current source, actual
full-body renders and official artwork before selecting a visible geometry
defect. The white claws were six disconnected 22-point / 35-triangle regions
with an open rear interface and a flat underside. An independent boundary-edge
check corrected the earlier progress description that also called the
underside open: each source claw has seven rear-plane boundary edges and
five underside triangles. `tools/experiments/inspect_source_claw_topology.py`
records that observation with source hashes. The native replacement is a non-ruled B-spline
loft minus a lofted cavity, with saved native profile/loft/cut feature chains.
The silhouette extrema and source foot-link assignment guide the candidate;
the tip retracts 0.8 mm and ends in a small finite rounded section. This is
an appearance candidate, not a qualified soft or impact-safe tip.

`tools/experiments/measure_character_claws.py` gates six connected white
source regions, their exact expected topology and rigid foot influences.
`tools/cad/build_smooth_claw_candidates.FCMacro` creates and saves the actual
six closed solids, reopens them and compares native shape signatures.
The first CLI attempt returned exit zero despite a Python exception when
asking a compound for its center of mass. The diagnostic is retained in
`tmp/smooth-claws-native-20261203/`; the caller rejected its missing report.
The corrected builder uses the sole validated solid's center of mass.

Native face-distance checks exposed a real thin-wall control: nominal 2 mm
section subtraction gave only 1.339466 mm minimum native wall distance.
That state is archived by `tmp/smooth-claw-thin-wall-control-archive.json`;
the geometry was changed rather than relabeling the wall. A 3.1 mm section
offset and revised cavity end now give at least 2.243400 mm native distance,
excluding only the rear cap planes of the deliberately open rear cavity.
All six solids pass native round-trip checks. Final native run:
`tmp/smooth-claws-native-20261203-r04/`, restricted to two CPU cores.
The six shell volumes total approximately 246.68 cm³. Material/density and
mass remain explicitly unresolved; no training inertia is changed.

`tools/experiments/review_smooth_claw_candidate.py` removes 2,730 current
white foot triangles, verifies every selected vertex has rigid foot influence,
and puts the actual native meshes on the corresponding moving MuJoCo links.
Twelve registration checks across arms-down and bent poses give maximum
0.000018767 mm mismatch. Existing mass, inertia, COM, joint ranges, actuator
gearing and equality data remain byte-for-byte equal. Twelve paired views
and a verified 72-frame / six-second kinematic clip are saved under
`design/character-exterior/studies/surface-refinement/smooth-claws/`.
No physics step, contact adoption, bracing, gait or training result is claimed.

The first close, side and underside comparisons were visually inspected.
The new top surfaces remove the prior planar wedges; the brown foot remains
angular and the white/brown root needs a physical interface. The goal still
requires full-body CAD integration and visual verification, removable mounts,
material/contact choice, motion clearances and BOM reconciliation. The two
complete CAD poses and their independent delivered-file verification were
subsequently completed; this does not close the remaining physical/visual work.

Independent review is retained under `tmp/claw-independent-review/`, including
exact denser barycentric replay code, results and 112 source hashes. The
distance helper was corrected to cross products and signed edge tests after
a valid thin-triangle control exposed Gram-determinant cancellation. It now
has 12 tests, including independent constrained minimisation. Radius-bucket
spatial pruning uses a nearest-vertex upper bound and enclosing-triangle
spheres. Denser checks on two selected claws reproduce the 0.117732 mm
maximum, while retaining the sampled-evidence limitation.

The delivered verifier requires exact unique six-claw inventories in CAD,
payloads and compiled mesh geoms, reads compiled skin topology, and applies
the actual CAD buffer placement and supported parent-container transforms.
`App::InventorObject` has Placement but no `getGlobalPlacement()` in FreeCAD
1.1; the rejected call is preserved in
`tmp/character-rebuild-20261203T114635Z/`. The readback now computes the chain
explicitly and rejects unknown/ambiguous containers. The successful run is
`tmp/character-rebuild-20261203T114722Z/`.

The inherited skin helper had disabled render inflation. Current evidence
separates the 0.000211 mm maximum uninflated geometry mismatch from the actual
0.010180 mm maximum rendered mismatch (the model retains a 0.01 mm render
offset). Temporary baseline queries restore it; independent checks confirmed
bitwise-identical rendered vertices afterward. No delivered model geometry
or dynamics was changed by this verifier correction.

Current publication: `tmp/character-rebuild-20261203T115111Z/`, with 362
freshness-audited artifact records and zero issues. The first claw HTML had
582 valid local targets and 16 unique IDs; the current ground-contract link
is checked separately. Distance/snapshot/archive/artifact tests pass 37 tests
and seven subtests. Six generated CAD backup files were moved with SHA-256
verification to `tmp/cad-backups/20261203-claws-and-hands/`; its receipt records
every original/destination. The user's original CAD and camera were restored,
and owned temporary documents and the capture editor were closed.

### Foot datum and next exterior construction

`tools/experiments/inspect_foot_ground_contract.py` measures actual used skin
vertices and six claw meshes against the compiled floor, not a guessed origin.
The current plane is Z = 10 mm. Four physical box pads meet it, while the
retained rendered foot skin extends 9.721613 mm below it and the claw tips
extend 1.028157 mm below it. This failed engineering screen is displayed in
the HTML. Freshness PASS does not mean ground-fit PASS.

The original character source starts at Z = 0 mm. Appearance drives mechanics:
evaluate sole hardware/contact geometry at that datum before altering the
approved feet to suit the legacy 10 mm plane. The old 13 mm shell trim is not
a new appearance requirement. Yellow-region connectivity separates a sole
badge (28 points, 42 triangles, Z 0–9.895 mm) from an inner-heel badge (40 points,
66 triangles, Z 21.242–98.031 mm). They have different roles; a common upward
shift would ignore that. Brown-foot topology has only a ten-edge ankle opening;
the old decorative claws overlap its surface rather than having real sockets.

`tools/experiments/measure_character_foot_sections.py` caps that opening only
as measurement scaffolding and measures 36 sections per foot using 48 radial
queries each. Its degree-six periodic fit is an unadopted smoothing candidate:
maximum radial change 11.102 mm, requiring visual review/refinement. The source
ankle circle fits radius 63.961 mm with 0.03035 mm maximum residual. Native
outer construction is separate from the required wall, ankle opening,
servicing split, claw sockets, pads, hardware and joint sweeps. No new foot
mass, contact geometry or ground datum has been adopted.

Hand transmission research is cached separately at
`assets/vendor/hand-transmission/source-provenance.json`, with exact primary
URLs, licenses, commit/blob identities and local hashes. Yale Model O is the
three-flexion-plus-shared-spread architecture reference, but its spread motor
is in the palm. It does not establish our proposed remote wrist transmission,
continuous torque, thermal duty, bracing or striking capability. Research notes
remain in `tmp/hand-transmission-research/findings.md`; no source mechanism
has been adopted into the character assembly.

Hand review publication from the preceding unit completed in
`tmp/character-rebuild-20261203T105755Z/`: 353 artifact records, zero freshness
issues; 557 valid local HTML targets, 15 IDs; 25 tests and seven subtests pass.
The earlier source-only tool report registry mismatch was corrected without
inventing output bindings. Its rejected audit is preserved in
`tmp/hand-publication-first-audit-failure.json`.

## Hand enclosure reserve, retained journals and service proof — 3 December

The preceding goal turn made progress in actual carrier geometry and source
evidence. A user pause interrupted publication; no workers remained live at
pause. On resumption the native/report state was read again rather than
assuming the stale checkpoint described the current files.

Carrier revisions 09–17 tested servicing and real enclosure space behind the
unchanged character surface. Long straight driver paths were blocked; the
original 45-degree flange also blocked the lower L-key positions. The adopted
trial pattern is 70/110/250/290 degrees. Removing the central drive reservation
is an explicit prerequisite for the upper key paths, not a proven motor-removal
procedure. Wera 05133151001's published overall size is 56 × 16 × 2 mm; the
additional filled reservation is 2.6 × 17 × 58 mm with documented alignment
and margin assumptions. Individual arm lengths, bend and tolerance are not
published and were not invented.

The first compound-of-overlapping-tool-solids Boolean could hide a collision.
It was rejected, archived and replaced by per-component intersections, with
an independent known-volume cylinder/box control. Actual source steel web
clearance was only 0.097265 mm in the old round-crossbar layout, despite full
hand containment. Several route controls were retained. Affine oval branches
failed strict OCC checks (self-intersecting wires/unorientable geometry); the
gate was not weakened. Revision 17 uses ruled flat webs with round junctions,
preserving vertical section depth and giving a measured 2.051639 mm neutral
boundary reserve. This is not a physical shell or tolerance qualification.

The new native builder is `tools/cad/build_hand_spread_retention.FCMacro`.
It replaces unretained spread pins with a bolted journal, locating pilot,
flanged-bearing housing and removable steel plate. Two projecting M2 cap
heads collided with the carrier in the converged pose. Retention revisions
04–06 use flush source-defined M2 screws and adjust the axial stack while
preserving the actual joint-axis lines and external character geometry.
The 5 mm locating pilots have proposed 5.05 mm recesses and lead/entry relief;
machining fits, loads and assembly force remain unqualified.

The NMB DDLF-1260ZZ outline was downloaded from the official product site and
its first page was rasterized and inspected. B spans the complete 4 mm axial
width including its 0.8 mm flange. This resolves the earlier text-only width
ambiguity without mixing EZO and NMB ratings or masses. Bossard BN4719
1014838 is a manufacturer-defined M2 × 6 size, not an ISO/DIN size-coverage
claim. Its head is included in L. The public manufacturer-authored PDF was
read through web retrieval, but its mirror blocked direct PDF caching; the
local `bossard-bn4719-dimension-reference.json` is explicitly a sourced fact
record, not original supplier CAD/PDF bytes. Seeger J13 CAD access is gated
and its listed CAD is unstressed, so installed lug aperture was not assumed.

Final neutral retention run:
`tmp/character-rebuild-20261202T200359Z/` (UTC; 3 December in Dubai).
Final service/render run:
`tmp/character-rebuild-20261202T200844Z/`.
The neutral assembly has 42 saved-shape checks and 589 candidate overlap
comparisons; three additional poses have 1,767 comparisons. Six axisymmetric
plate/head/shank supersets prove nominal clearance from the fixed carrier for
every spread angle, minimum bound 0.707107 mm. This does not prove full-hand
range clearance or structural capacity. Changed-part mass estimate is
50.303 g, with purchased bearing mass explicitly unknown. No whole-body BOM
or dynamics change is adopted.

`tools/cad/check_hand_spread_service.FCMacro` uses native XY clipping/vertical
bounds and coaxial journal envelopes to certify every fraction of each 0–20 mm
finger-unit extraction after the stated fastener/spacer removals. There are
616 pair certificates. Intentional nominal journal contact does not establish
physical fit or force. The separate service endpoint has 39 saved-shape
readbacks. The shared renderer independently matches this delivered CAD pose,
not merely a translated picture. There are 291 registration checks in the
retention review, maximum error 0.000083062 mm, zero physics steps. Shadow-map
acne in tiny mechanical interfaces was removed by disabling shadows in this
diagnostic mode; native geometry was not altered for that display adjustment.
Six views include assembled, joint close-up, underside, transparent housing,
exploded display and the certified fixture endpoint.

Controls and source bytes remain in immutable evidence storage, with receipts
including `tmp/hand-tool-compound-rejected-control-archive.json`,
`hand-carrier-before-service-pattern-archive.json`,
`hand-carrier-round-crossbar-rejected-archive.json`,
`hand-carrier-before-final-shell-reservation-archive.json`,
`hand-spread-retention-sampled-collision-control-archive.json`,
`hand-spread-retention-before-flush-heads-archive.json`,
`hand-spread-retention-before-locating-pilots-archive.json` and
`hand-service-before-source-cleanup-archive.json`.

`robot_twin.engineering.review_snapshot` now freezes the new carrier and
retention review groups. It verifies captured report/media hashes, refuses
tampered snapshots and traversal, and publishes a group atomically. The HTML
file is also replaced atomically. These snapshots prevent subsequent geometry
experiments from silently changing the images attached to older text. They
are review evidence, not appearance approval or hardware releases. Six focused
tests pass. This is a targeted hand-publication improvement; it does not claim
all historical chapters have been converted to snapshots.

## Finite palm load carrier — 2 December

The previous user request opened the latest full arms-down body in the existing
FreeCAD GUI. That task was completed; it did not change the embodiment. This
goal continuation resumed the missing load carrier identified by the package
study. No new CAD GUI was launched; all producers used the bounded runner with
`--archive-inputs --cpu-cores 2`.

`tools/cad/build_hand_load_carrier.FCMacro` reads the actual wrist output face,
finger coupon frames/solids, occupied palm and full hand references, and the
passing motor reservations. `load-carrier/carrier-spec.json` records flange,
bolt-circle and branch design dimensions separately from supplier facts.
The native assembly preserves the central clevis as part of the metal trial,
adds finite outer spread support bosses/pins, and records native volume, COM
and SI inertia with explicitly estimated densities. Retention, tapping,
actual fasteners, motor brackets, tendons, shell allowance, loads and service
remain unqualified. The two thin central branches are not approved for bracing.

Revision 01 had outer carrier clashes. Revision 02 removed those but exposed
frame material outside the hand. Revisions 03/04 exposed an OCC strict-shape
failure when branches met at the central clevis hole; attaching to separate
clevis regions retained valid closed solids. Revision 05 fits the hand except
for a 0.0273 mm³ protrusion and has insufficient motor margin. A 2 mm rearward
drive shift fails the exterior reservation (1.991 mm). A 1.8 mm shift passes.
Revision 06 removes the protrusion but leaves one 1.845 mm motor clearance.
Revision 07 adjusts the left branch and passes its stated neutral checks.
Failed report bytes and bound inputs/outputs are preserved in immutable
`design/character-exterior/exports/evidence-inputs/`; receipts include
`tmp/hand-carrier-r02-archive.json`, `hand-carrier-r04-archive.json`,
`hand-carrier-before-drive-shift-archive.json`,
`hand-carrier-r05-and-drive-shift-archive.json` and `hand-carrier-r06-archive.json`.

Round-branch carrier run: `tmp/character-rebuild-20261202T181931Z/`. Package source run:
`tmp/character-rebuild-20261202T181653Z/`. Earlier failed/native runs retain
their logs. One archival attempt correctly rejected an already stale carrier
dependency after package regeneration; its earlier valid state had already
been archived. Both stages were refreshed before the next archive/mutation.

The final carrier has minimum 2.016827 mm motor separation, zero volume
outside the full hand and zero added material outside the occupied palm.
Its original central clevis extends 1570.785972 mm³ beyond the artificial
palm-only cut into its finger, unchanged and separately reported. This
diagnostic is not suppressed or mistaken for a protrusion through the hand.
There are 88 carrier/mechanism non-overlap checks over four saved poses;
intervening motion, wrist rotation, pin retention and loads are excluded.
`tools/experiments/review_hand_load_carrier.py` generates three inspected static
diagnostic views from actual saved-native tessellations, with independent
compiled MuJoCo coordinate checks and zero physics steps.

Revision 08 adds a 16 × 33 × 2.4 mm finite central web under the motor after
the isolated round-beam sensitivity showed 0.490–0.613 mm displacement at
an illustrative 5 N tip force. The same isolated-cantilever calculation for
the rectangular web gives 0.043–0.054 mm, using an unselected 60–75 GPa
modulus range. The geometry still passes neutral fit and 88 sampled overlap
checks; carrier plus two pin estimate is 25.822 g. Junctions, actual contacts,
material/process, strength, fatigue and impact remain unqualified. This is
not assembly FEA or a guaranteed compliance bound. The earlier round control
is preserved by `tmp/hand-carrier-round-branch-control-archive.json`.
Final geometry/review/beam run: `tmp/character-rebuild-20261202T182653Z/`.
The beam producer is `tools/experiments/screen_hand_carrier_branch_stiffness.py`;
its assumptions and all six round and three web cases are saved in
`load-carrier/branch-stiffness-screen.json`. The later web does not silently
reclassify the round control as adequate.

Fastener source research remains isolated under
`assets/vendor/hand-carrier-fasteners/` and `tmp/hand-carrier-fasteners/`.
PGB's countersunk M3×6 steel article and Bossard's M3×6 socket cap article
have distinct head geometry/length definitions. No purchased screw or pin
retention has been adopted; reseller gross weight is not manufacturer unit mass.
The Bossard PDF's first page was rasterized and inspected: article 1003755 is
the M3 × 6 row, with 5.5 mm head diameter, 3 mm head height, 2.5 mm socket and
1.3 mm minimum socket depth. The drawing shows length below the head.

The rebuild order previously placed package consumers before the hand coupon
and root-relief producers. Packaging/carrier stages now follow those inputs;
an explicit pre-slice dependency-order guard checks these hand stages on every
runner invocation. Targeted runs still require current prerequisites. This
does not claim that the entire multi-stage project was rebuilt from a blank
workspace. Final bounded audit/HTML run:
`tmp/character-rebuild-20261202T183308Z/`. All 349 registered records pass with
zero audit issues. Saved HTML has 542 valid local targets and 14 unique IDs;
this is a link/anchor check, not a browser-layout acceptance test. The final
30-part static carrier review matches native mesh frames within 0.000083062 mm,
and performs zero physics steps. Five changed Python/CAD sources pass Ruff.
Current report/input/output archive receipt:
`tmp/hand-carrier-current-state-archives.json`. One CAD backup was moved with
SHA-256 verification into `tmp/hand-cad-backups/20261202-load-carrier/`.
No owned CAD CLI, training worker or browser server remains after publication.

## Hand-drive configuration and split packaging — 2 December

Delegated primary-source research is retained in
`tmp/hand-drive-interface-research/findings.md`; cached ROBOTIS X330/HNX330
PDFs and provenance are under `assets/vendor/robotis/hand-drive-interface-research/`.
Both pages were rasterized with the available Poppler tool and visually
inspected. The previously uncertain 9.5 mm callout is visibly top case edge
to output-axis centerline. `record_hand_drive_interfaces.py` records that
observation and separate case, output/idler and metal-horn interfaces. The
manufacturer drawing resolves the 23 mm body plus 3 mm output-side projection
versus an additional 3 mm opposite idler projection. Source configurations
are measured from explicit supplier leaf inventories, omitting the idler horn,
cap and center fastener only for the output-side reference. Bounds are
20.047 × 34.024 × 26.000 versus 29.000 mm depth. No metal horn, spool, SKU,
continuous torque or tolerance is adopted; source strict BOP errors remain.

`package_palm_drive_candidates.FCMacro` uses valid native box reservations
enclosing those supplier configurations, rather than unqualified supplier
BReps for fit Booleans. It checks containment against the existing occupied
palm reference and, for the convergence drive, a closed exact analytic inner
forearm volume from `forearm_profile_cavity.py`. That volume is a free-space
reference, not a physical mass/BOM item. Physical forearm-cover solids and
legacy wrist/arm plus current neutral finger-prototype solids remain separate
obstacles. All case exclusions are explicit. Proper signed-axis rotations,
channel names, supplier-frame transforms and intended moving bodies are saved.

Early inline/staggered layouts fail source-palm containment and hardware fit;
mixed orientations still fail. Removing optional idler geometry improves the
rear positions but does not by itself solve forward-palm fit. Native gap
witnesses guide the final small positional corrections without enlarging the
character or lowering the 2 mm reservation. The refined split layout places
three flexion reservations in the palm and the convergence reservation in the
forearm. It clears only when the obsolete two-pivot palm frame is replaced;
the matching retained-frame control still fails. A new load carrier is required.
Nine of ten saved trials fail, preserving the unsuccessful alternatives.

Final native run `tmp/character-rebuild-20261202T111536Z/` passes diagnostic
completion and 256 shape readbacks across display-separated cases. This is
not a physical part count. The passing case is
`split-drive-refined-replacement-frame`; each package has zero measured outside
volume and no overlap/gap failure against 63 remaining hardware/cover solids
or other packages. Boundary gaps are 2.345531 / 2.399174 / 2.432685 / 2.812560 mm.
Native timing is 35.766 s CPU / 31.421 s elapsed under the two-core cap. No full
wrist/finger motion, real palm wall/tolerance, support frame, mounts, additional
spool, tendon, wiring, service or load capability is qualified. Four catalog
drive units give variant references of 72 g XL or 92 g XC before unresolved
selected accessories and other hand parts; envelope volume is not a mass model.

`review_palm_drive_packages.py` independently registers all 256 saved-native
diagnostic meshes in MuJoCo, max error 0.000142306 mm, with zero physics steps.
Run `tmp/character-rebuild-20261202T111826Z/` delivers thirty static views,
using transparent finite forearm covers to expose the fourth reservation.
The selected three-quarter and dorsal views were inspected. An earlier
renderer attempt exceeded MuJoCo's six geom groups; case isolation now uses
per-case alpha with stable geometry IDs rather than allocating extra groups.
The failed attempt and input bytes remain in the run/evidence history.

Current report-bound receipts are in
`tmp/hand-drive-packaging-current-state-archives.json`; rejected intermediate
states also have explicit receipts under `tmp/palm-*rejected*` and
`tmp/split-drive-first-fit-archives.json`. The complete body appearance,
existing dynamics and training authorization are unchanged. This is a
packaging decision foundation, not an implemented four-motor hand or proof of
grasping, bracing or striking. The full original body/appearance goal remains.

Publication run `tmp/character-rebuild-20261202T112216Z/` passes the
346-record dependency audit with zero issues. The hand chapter now exposes
the passing conditional split case, its nine failed alternatives, source
configuration/drawing evidence and the missing replacement carrier. Saved
HTML has 535 valid local references and thirteen unique IDs. Ruff passes
the six changed/new producers, helper and review/runner files. One generated
FCBak was moved with hash verification to
`tmp/hand-cad-backups/20261202-drive-packaging/`. No owned CAD CLI or Python
worker remains; no extra GUI/browser instance was opened. Existing limits
on browser layout inspection remain; native rendered evidence was inspected
directly. Next design work is the new wrist-to-finger load carrier, retention
and serviceable transmission without changing the accepted exterior target.

## Complete body with finite native forearms — 2 December

`assemble_finite_forearm_candidate.py` removes exactly 64 original forearm
faces per side and places the actual four saved-native finite cover meshes
on their corresponding elbow links. Other body vertex, UV and bone fields
remain unchanged. The new finish samples original UV colors using 24 radial
rays at 1,024 axial levels per forearm, then interpolates the rotational RGB
median to an axial texture. This deliberately removes directional baked
shading while retaining source-derived cream/stripe colors; coating and
appearance approval remain open. No image generation substitutes for CAD.

Initial build `tmp/character-rebuild-20261202T101931Z/` and native capture
exposed an export-convention bug in independent comparison run
`tmp/character-rebuild-20261202T102817Z/`: all shapes/normals registered but
OBJ V coordinates were inverted relative to canonical skin/native UVs.
That state, including the actual failed report and bound files, is preserved
in `tmp/finite-forearm-body-obj-v-control-archive.json`. The exporter now
inverts OBJ V before MuJoCo import, rather than weakening the comparison.
Corrected build `tmp/character-rebuild-20261202T102943Z/` passes.

`capture_finite_forearm_body_in_open_gui.FCMacro` runs through FreeCAD's
existing GUI only, editing temporary copies of the previous complete-body
assemblies. It adds four actual posed cover BReps, updates the body surface
and separate native-normal/source-color cover buffers, saves/reopens both
assemblies, checks 395 stored BRep objects per pose and captures eight matched
views. Retained reference objects are included in that count; it is not a
physical BOM. Current capture takes 74.234 s elapsed / 116.063 s process CPU.
Every owned CAD document is closed and the original user document/camera is
restored. The temporary macro editor is also closed afterward. No extra GUI
instance or CLI worker remains. Two generated FCBak files were moved with
hash verification to `tmp/body-cad-backups/20261202-finite-forearms/`.

Corrected independent comparison run
`tmp/character-rebuild-20261202T103512Z/` passes. It reads the actual delivered
native files, comparing body coordinates/UVs/triangle indices with compiled
MuJoCo, plus every cover triangle corner's world coordinate, normal and UV.
Embedded native cover texture pixels equal the matching PNG pixels exactly.
Maximum body/cover coordinate errors are 0.000211031 / 0.000017917 mm;
maximum cover normal-vector error is 1.8474e-7 and UV error 4.4710e-8.
Eight matched body outlines have a minimum overlap of 98.2566%. These are
pipeline checks, not manufacturing accuracy, physical feasibility or premium
appearance acceptance. Both saved CAD and simulated close-ups were inspected
against the approved November 3 render and official artwork. The forearms
are smoother and retain the stripes; brown wrist/palm and upper-arm surfaces
remain visibly unfinished. End ellipse/source polygon mismatch is not hidden
behind a claim of a sealed or qualified interface.

The six-second clip has 72 verified decoded frames and zero physics steps.
The finite-cover mass ledger remains separate; source mass/inertia/contact
properties are unchanged and the new embodiment is not authorized for training.
The body still has fixed fingers. Full hand integration, concealed retention,
physical transitions, remaining body finish, mechanics and mass reconciliation
remain necessary under the original goal.

Current-state immutable receipts are in
`tmp/finite-forearm-body-current-state-archives.json`. Publication run
`tmp/character-rebuild-20261202T103653Z/` passes the 343-record dependency audit
with zero issues. HTML-only run `tmp/character-rebuild-20261202T103956Z/`
adds a clear page header and labels the earlier surface stage as historical.
The saved HTML checker finds 526 valid local references and twelve unique IDs;
Ruff passes all seven changed/new pipeline and review files. Browser layout
inspection was attempted but the browser URL policy rejected local `file:`
URLs. No workaround, local server or spare browser tab was created; browser
layout verification remains unperformed. CAD and MuJoCo images were inspected
directly. The latest complete-body review now leads with this candidate and
keeps previous body and component stages available without calling them done.

## Finite forearm covers and rear access — 2 December

Follow-on run `tmp/character-rebuild-20261202T100336Z/` checks four new
covers against the represented same-side hardware in the exact saved legacy
neutral T-pose assembly. All 156 comparisons meet the 2 mm reservation.
Four close cover/spine pairs use native Booleans and face distances; remaining
pairs are conservatively separated by bounding-box lower bounds. This does
not qualify that mechanism, moving clearance, new hand drives or wiring.
The initial selection attempt failed because that assembly uses object names
rather than PartID properties; the failed log is retained in
`tmp/character-rebuild-20261202T100304Z/`, and the corrected selector records
every actual object identity instead of silently accepting an empty scene.

ROBOTIS's manufacturer download page links to the shared XL/XC-330 STEP.
The bounded downloader caches the unchanged 791,238-byte file, original page,
timestamps, URLs and SHA256 provenance. No open CAD redistribution license is
inferred. Native inspection initially stopped on strict BOP errors, retained
in `tmp/character-rebuild-20261202T100844Z/`. The diagnostic now records those
failures without healing and continues to preserve and inspect source parts.
Final run `tmp/character-rebuild-20261202T101009Z/` excludes aggregate App::Part
containers from the geometry count: fifteen leaf shapes pass native readback,
seven fail strict curve-on-surface checks. Thus `screen_completed` is true and
`passed` is false. The runner gates diagnostic completion, not supplier approval.
Native/source files remain reference-only; no actuator is selected. Package
bounds, including represented accessories, are 20.047 × 34.024 × 29.000 mm,
showing why a catalog-only box is insufficient for detailed service packaging.

Publication run `tmp/character-rebuild-20261202T101124Z/` passes all 340
dependency records with zero issues. The saved HTML check reports 498 valid
local references and eleven unique IDs. Focused numerical regression tests
pass 17 cases; Ruff passes the new/changed producers and review helpers.
The immutable follow-on receipt is
`tmp/forearm-packaging-hand-actuator-state-archives.json`. No owned CAD CLI
worker remains. These are evidence freshness, geometry and pipeline checks,
not visual approval, a manufacturing release or training authorization.

The source-derived forearm workflow is consolidated in the existing
`design/character-exterior/studies/surface-refinement/README.md`. A measured
three-section elliptical fit and ray/barycentric UV stripe assay generate
piecewise cubic profile controls and deliberate 0.8 mm grooves. Four exact
rational native solids use a 2 mm radial inner construction; physical minimum
separation, seams, volume/COM/inertia and save/readback are checked separately.
Bare mass is 135.808 g at sourced nominal EOS PA 2200 density; this is a
candidate, not a measured finished build. Retention and mounts are absent.

The first rear-panel assumption was wrong: the character faces +X in the
actual saved CAD camera frame. That forward-facing panel state is retained
in `tmp/forearm-forward-panel-rejected-layout-archive.json`; it was not accepted.
Corrected run `tmp/character-rebuild-20261202T094856Z/` rebuilds the −X panel
geometry and certifies 60 mm withdrawal against the front wrap only. Both
sides pass, with minimum conservative nominal gap bound 0.2953 mm. This does
not prove service past actual chassis, wires, fasteners, tools or other skin.

`tmp/character-rebuild-20261202T095650Z/` adds an explicit COM/pull orientation
guard using saved complete-body CAD front/rear cameras and pure-front captures.
The raw tessellation still showed false shading patches. Run
`tmp/character-rebuild-20261202T095916Z/` exports exact native face normals,
aligned with native triangle winding, and retains hard cap/part boundaries.
Native geometry is unchanged. Four normal exports and twelve bilateral
native-to-compiled mesh checks pass; maximum error 0.000017901 mm. The pure
front and three-quarter renders were inspected before publication.

Publication run `tmp/character-rebuild-20261202T100105Z/` passes the 337-record
dependency audit with zero issues. Saved HTML has 494 valid local references
and eleven unique IDs. The newest forearm chapter is explicitly a separate,
unadopted component study, preserving the latest complete-body candidate and
its historical comparisons. Current report-bound bytes are archived via
`tmp/forearm-cover-current-state-archives.json`. No training or dynamics
adoption; the user's existing FreeCAD GUI was reused for the requested view.

## Integrated complete-body band candidate — 1 December

Run `tmp/character-rebuild-20261201T184009Z/` builds the complete-body
appearance candidate from the prior `whole-body-regions` skin and measured
analytic band profiles. The fitted region spans knee Z475 mm and ankle Z145 mm
(profile Z126.66–544.89 mm), so source hip/knee/roll influences remain on the
deformable visual skin. Original UV/weights are retained and new vertices use
midpoint interpolation. This does not implement a physical flexible bellows.

The profile correction uses a 5 mm quintic endpoint taper. Error-selected
conforming edge splits propagate across duplicated UV-chart vertices while
retaining separate texture coordinates. Five refinement passes increase the
mesh from 38,898 to 99,316 triangles, below the 220,000 budget. Final maximum
sampled edge/interior error is 0.199895 / 0.198290 mm, not a global certificate.
Discrete topology remains 140 boundary edges, zero nonmanifold/winding errors,
zero degenerate triangles; 11,195 existing unused source vertices are retained
to keep original attribute IDs traceable. Outside-projection vertices are
unchanged. The source approximation and native spline-fit residual remain
separate quantities. Build timing: 24.297 s CPU / 37.191 s elapsed, two-core cap.

`capture_assembled_bands_in_open_gui.FCMacro` runs in the user's one existing
FreeCAD GUI. It edits temporary source copies, saves two candidate assemblies,
reopens them, checks retained native geometry, supplier meshes and texture
buffers, captures eight views, closes every owned document and restores the
prior document/camera. Recorded elapsed time is 65.797 s. Both poses pass 391
BRep readbacks, including two hidden neutral spline references; this is not
391 physical components. The macro does not start/terminate a CAD process.
The Python console was hidden and the originally minimized window restored.
GUI temporary copies are under `tmp/band-assembly-gui-*/`.

Run `tmp/character-rebuild-20261201T190614Z/` independently reads coordinates,
UVs and triangle indices from the actual delivered native file buffers and
compares them with compiled MuJoCo. Coordinate errors are 0.000211031 /
0.000209229 mm; UV error is 5e-10, triangle indices match. Outside-projection
original vertices have zero compiled change in both poses. Eight CAD/MuJoCo
outline scores are at least 98.260%; these check cross-pipeline agreement.
The six-second complete-body clip decodes all 72 frames. CAD/MuJoCo
three-quarter and bent side views were inspected against the approved Nov 3
appearance and official reference. No new artistic approval is inferred.

Read-only agent review found no concrete split/attribute/GUI-ownership defect
and correctly distinguished those outline scores from source-shape retention.
Run `tmp/character-rebuild-20261201T191544Z/` adds twelve matched previous-source
versus candidate panels: four body views plus band/ankle close-ups in two
poses. Original mesh vertices move up to 5.405204 mm, largest near Z130.29 mm.
Source/candidate body-outline scores are 99.371–99.926%, not artistic acceptance
gates. The ankle and bent-band pairs were inspected: rims become rounder while
the source foot/claw geometry remains unchanged and visibly unfinished.

Immutable receipts are `tmp/assembled-band-state-archives.json` (three reports)
and `tmp/assembled-band-source-comparison-state-archive.json`. The existing HTML
review now prioritizes the latest complete-body candidate and keeps earlier
surface studies under an explicit control disclosure. Physical skins, walls,
end attachments, mechanism clearances, material and mass remain unqualified;
all work here uses zero physics steps and authorizes no training.

Final publication run `tmp/character-rebuild-20261201T191902Z/` passes freshness
checks for 330 artifact records with zero issues. Saved HTML validation checks
483 local targets and ten unique IDs, with no missing files or anchors. Ruff
passes the changed generators, capture/verifier and review modules. Twenty-nine
focused projection/topology and motion-bound tests pass. No owned CAD CLI
process remains; the one pre-existing GUI was restored rather than duplicated.

## Continuous cover/palm motion and native spline bands — 1 December

Run `tmp/character-rebuild-20261201T175840Z/` exports 257 dyadic poses and
1,542 cover/pose mesh-frame checks, then evaluates native rigid cover/palm
clearance. The initial completed run certifies all six covers using 63
intervals / 132 evaluated samples, minimum nominal lower bound 0.554140698 mm.
The bound subtracts the sum of per-joint chord displacements from native
midpoint distance, using analytic part bounds plus downstream origin lengths.
Body-origin revolute pivots and fixed non-hand joints are explicitly checked.
Planted native overlap/separation controls pass. The 0.001 mm guard is
numerical, not a manufacturing tolerance. This is one independent-joint path
against an occupied palm reference, not complete hand clearance.

Read-only agent review found no transform or bound error; the clearance flag
was additionally coupled to the control result and loop callback variables
were explicitly bound. Run `tmp/character-rebuild-20261201T180813Z/` recomputes
the complete native result with that current producer (808.328 s CPU /
804.109 s elapsed), preserving the earlier report/source bytes. It also
generates three stills and a six-second 1000×720 clip, verified by decoding all
72 frames. The halfway frame was inspected: rigid cover openings and absent
soft skin remain visible. Zero physics steps and no mass/dynamics adoption.
Fifteen targeted planar/spatial motion-bound and own-PIP tests pass, including
seeded non-coplanar chains and angular intervals larger than pi.

`export_native_band_profiles.py` independently encodes the 22 measured axial
sections per lower leg as rational circular × PCHIP spline geometry. Source
circle-fit residual (up to 0.4622 mm) is distinct from representation accuracy.
The initial compact native surface failed OCC BOP checks with `GeomAbs_C0`;
the rejected representation is independently reproduced by
`tools/cad/check_compact_band_surface_control.FCMacro` and
`smooth-band-profiles/controls/compact-c0-validation.json`. The study construction
uses 84 exact Bezier-span faces per leg, sewn into an outer shell. Each face and
the sewn shape pass native BOP checks. This is an open outer surface, not a
solid wall or physical flexible bellows.

The native command is saved in `tmp/analytic-band-native-command.json`, with
log `tmp/analytic-band-native.log`. Both objects pass save/readback; 387 source
profile samples per leg agree within 7e-14 mm (numeric representation only).
The report records FreeCAD/Python versions and 14.938 s CPU / 18.954 s elapsed.
The reusable runner now includes `band-analytic-profile`,
`band-analytic-control`, `band-analytic-native` and `band-analytic-review`
for subsequent reproduction.

Runs `tmp/character-rebuild-20261201T182314Z/` and
`tmp/character-rebuild-20261201T182404Z/` generate the neutral MuJoCo preview.
The latter uses true profile-derived normals and improved shadow resolution;
no geometry changes are hidden by shading. Two compiled meshes agree with the
native tessellation within 0.000037434 mm, separately from 0.1 mm tessellation
deflection. The three-quarter render was inspected before/after normal export.
Uniform cream remains a preview material; full-body pose integration, finite
walls, end attachments, mechanics, material and mass adoption remain open.

The Smooth-On skin-material shortlist caches primary manufacturer page/PDF
with provenance and original/SI values. It leaves the material unselected and
does not infer service strain, fatigue or a constitutive law from failure data.
Seven new reports and hash-bound bytes are archived in the receipt
`tmp/design-20261201-motion-and-analytic-band-archives.json`.

The rejected compact-face control is now a versioned producer and registered
report, reproduced in `tmp/character-rebuild-20261201T182815Z/`. Final
publication run `tmp/character-rebuild-20261201T182839Z/` passes the freshness
audit for 326 artifact records, zero issues. Saved HTML QA checks 470 local
targets and nine unique section IDs with no missing targets/anchors. Ruff
passes all changed producers/review modules and fifteen focused tests pass.
All owned CAD CLI workers have exited; the user's one existing FreeCAD GUI
was left untouched during this design work. No training was run.

## Rigid root relief and matching simulation views — 1 December

Run `tmp/character-rebuild-20261201T174120Z/` creates the root-cover candidate
from the saved parent BReps, retaining dorsal geometry plus material beyond a
palm-height-derived station. Each new cover is a valid closed solid and an
exact subset of its parent (zero outside-parent volume at the reported kernel
check). Unchanged distal pieces retain their previous geometry. The selected
parallel-wrap interpart result and own-PIP certificate are inherited only
through these subset and unchanged-frame checks. This does not inherit
clearance at untested root angles or qualify a soft covering.

The native file stores neutral and selected closure with the mechanism and
occupied palm reference: 60 saved object readbacks pass. Three targeted native
root/palm booleans have zero overlap and exact surface gaps
8.842841 / 4.435512 / 8.610494 mm. Six rigid cover pieces total 53.026712 g at
the provisional density. The palm remains a geometric reference without mass.
Native process timing is 165.719 s CPU / 115.984 s elapsed, with two-core cap.

Run `tmp/character-rebuild-20261201T174923Z/` places the actual new native cover
meshes on the existing moving MuJoCo links. Twelve mesh/frame comparisons
pass, maximum 0.000003270 mm, separately from the 0.1 mm tessellation setting.
Four 1000×720 views were generated; neutral contact-side and selected closure
three-quarter images were inspected. Exposed joints and absent soft transitions
remain visible, not accepted exterior finish. Renderer timing is 3.844 s CPU /
5.609 s elapsed. Existing body masses/inertias are unchanged, zero physics
steps, no training. Both runs preserve hash-bound source/output bytes.

## Closure candidates and source-palm boundary — 1 December

Run `tmp/character-rebuild-20261201T104508Z/` combines the unchanged 23 native
mechanism and six relieved cover meshes in a separate closure study. It adds
six new pose cases without rewriting the earlier four diagnostic controls.
All 174 compiled mesh/frame comparisons pass, maximum 0.000005208 mm, and all
29 transforms of the original failed closed control reproduce (maximum
translation discrepancy 3.22e-13 mm). No mass/inertia or contact adoption.

Run `tmp/character-rebuild-20261201T104836Z/` builds an occupied palm reference
from the original hand minus forward digit cells. The one closed valid solid
has volume 615,785.599 mm3; no physical material or mass is assigned. The new
six-pose CAD passes 180 object readbacks. Per case, all 406 represented-part
pairs are accounted for by exact native/AABB checks, rigid same-body reuse of
verified neutral geometry, or the own-PIP continuous certificate. The source
neutral cover screen includes all hardware/cover pairs; read-only review
confirmed that mixed same-body pairs are covered.

The preserved control reproduces the two original cover/cover overlap volumes
within the 0.001 mm3 check and adds six occupied-palm overlaps. All five revised
poses have zero represented interpart clashes. Parallel-wrap angles are
−27/90/125°; its distal-to-palm gaps are 2.576197/4.572970/1.986972 mm, with
witnesses on the original exterior. Its three proximal covers overlap the
occupied palm by 265.090/29.554/279.832 mm3. These filled-reference overlaps are
not proof of collision with a finalized palm wall, but they require an actual
root/gaiter/palm-interface design. No case qualifies complete support, force
closure, bracing, striking or a continuous path.

Run `tmp/character-rebuild-20261201T172402Z/` renders two palm-reference views
per case and localizes proper cover/palm triangle crossings. Original-exterior
classification uses the existing tested ray/triangle helper with planted
on/off-surface controls. Confirmed source-face witnesses identify root regions;
unconfirmed points are not automatically labelled artificial. Source palm mesh
registration is 0.000064321 mm, separately from 0.1 mm tessellation. The
parallel-wrap contact-side/three-quarter views and earlier parts-only views
were inspected. Red markers indicate source crossings; yellow markers are
geometric gap witnesses, not sensors or load results. Review generation used
11.125 s process CPU / 16.711 s elapsed; zero physics steps.

The native run reports 23,226.74 s elapsed, not measured active CPU time.
Scoped power-state events in `tmp/closure-run-power-events.json` show
lid-triggered Modern Standby at 10:50:50 UTC, subsequent standby/hibernate
transitions, and a lid-related exit at 17:14:53 UTC. The original process was
retained and finished after resume; it was not restarted on elapsed time alone.
This is consistent with [Windows wait timeouts excluding low-power time](https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject).
Do not interpret the elapsed value as six hours of CAD CPU work. Power settings
were not changed. Future performance claims need CPU-time telemetry as well
as elapsed time.

The existing full-body appearance and earlier failed poses remain unchanged.
The full original goal is active; the complete body still has fixed fingers,
with physical joint skin, palm support, servicing, mass reconciliation and
visual approval required before training.

## Finite covers and own-PIP interval proof — 1 December

The new source-driven finite-cover factory is
`tools/cad/build_hand_rigid_covers.FCMacro`, configured by
`studies/articulated-hands/rigid-cover-spec.json`. The first direct CLI run is
retained in `tmp/hand-finite-covers-first.log`; its owned worker exited with
code 0 and a fresh JSON report. Affinity mask 3 and BelowNormal priority were
applied after launch, rather than claiming the initial launch was capped.
Future ordered runs cap CPUs from process start and bound this expensive native
stage at 3,600 seconds. The exact source/output/report bytes are archived in
`controls/first-finite-covers-with-clashes-archive.json`.

Six valid closed wall solids with contained internal cavities were saved in
four actual pose frames, with 24 passing native readbacks. The 73.251 g
provisional subtotal uses density 930 kg/m3; it is covers-only. Source outer
surfaces are retained outside explicit joint openings. Cavities use radial
scaling rather than a claimed constant wall offset. Native sampled conflicts
are 0/0/3/5 in open/converged/curled/closed-trial: own-PIP clashes and two
neighboring-distal clashes. No minimum wall, attachment, physical soft cover,
manufacturing or load qualification is inferred.

Run `tmp/character-rebuild-20261201T060900Z/` applies directional palmar relief
to the saved finite pieces, preserving the dorsal contour. Six revised pieces
total 58.642 g estimated. All native readbacks pass despite FreeCAD topological
hasher warnings; the geometry checks, rather than the warnings alone, determine
that result. Exact sampled conflict counts improve to 0/0/0/2. The remaining
closed-trial pairs are D1-distal/D2-distal and D2-distal/D3-distal, approximately
962.419 and 1012.585 mm3. This trial remains failed for a complete closure.

The shared native-part renderer now has isolated mechanism, first-cover and
palmar-relief profiles, with separate mesh directories to prevent overwriting
earlier candidates. Source reference panes hide coincident physical cover
meshes rather than implying a completed skin. Run
`tmp/character-rebuild-20261201T061953Z/` verifies all 24 revised saved-CAD /
compiled-mesh pose comparisons within 0.000003430 mm, separately from the
0.1 mm tessellation setting. Curled/closed/open isolated-cover views were
inspected. New geoms have zero mass and contacts disabled, with unchanged body
mass/inertia; this is not a physical simulation or hand-mass adoption.

The first own-PIP interval attempt could not qualify overly loose cached
native bounding boxes; that is unresolved evidence, not a collision result.
Recomputed `optimalBoundingBox(False, True)` bounds use analytic geometry and
BRep tolerance. A first weaker chord-based certificate was archived. The final
support-plane proof in `src/robot_twin/engineering/hinge_cover_clearance.py`
uses a unit bisector normal, positive support coefficients and concavity to
bound every intermediate angle by its endpoint bounds. Seven focused tests
cover known right-angle geometry, consistent limiting support corners and
invalid contracts. Run `tmp/character-rebuild-20261201T062921Z/` certifies all
three own-PIP rigid-cover pairs over 0–130°, conservative nominal gap 1.6886 mm
against a 1 mm requirement. Neighboring fingers, root joints, palm, mechanism,
soft skin, manufacturing tolerances and loads are explicitly excluded.

Primary ETH project/paper and two unchanged mold 3MF references are cached at
commit `c08d4868a07e010759e7d26925d190eabac0f80a`. The source inventory records
6 core and 11 mold objects, millimeter units, and unmodified slicer transforms;
nonunit scale is not silently adopted as robot geometry. No mold geometry is
copied into the current covers. The paper's CC BY 4.0 license does not establish
the separate CAD license. Existing OpenHand native references were refreshed
in `tmp/character-rebuild-20261201T055357Z/` after the source manifest expanded.

Whole-body native/MuJoCo three-quarter views, the approved Nov 3 render and the
official color reference were re-inspected. Identity/palette remain consistent,
while native shading, remaining band/palm surfaces and physical integration
stay unfinished. The user's CAD GUI was left alone. The full goal stays active;
no training, appearance approval or manufacturing release is claimed.

## Articulated hands — 1 December

The 28 November baseline hand studies retained the neutral character surface
but exposed inadequate outer-carrier space and self-intersecting curled skin.
Eight current baseline reports and their exact bound bytes were archived in
`studies/articulated-hands/kinematic-trial/controls/coincident-root-before-offset-archive.json`
before edits. The older GUI captures/readback are stale after these revisions
and are excluded from current evidence. No CAD GUI worker was started.

Run `tmp/character-rebuild-20261201T051721Z/` rebuilt the offset-carrier model
through independent envelope BOP checks. Each outer spread axis moves 15 mm
toward the palm, with a separate carrier body; neutral source vertices, faces,
UVs and material remain unchanged. Independent Rodrigues-transform checks
cover 222 configurations across both hands, seed 20261201. Maximum position
error is 0.000000122 mm and maximum rotation-matrix error 1.11e-9. The added
carrier proxies remain explicitly unreconciled mass, not an adopted dynamics
model. Root axes and neutral appearance were not shifted to hide fit problems.

The first bearing-seat run `tmp/character-rebuild-20261201T052158Z/` completed
but recorded carrier/bearing and carrier/proximal overlaps. These are actual
failed engineering results, despite producer completion. Exact bound states
are in `controls/first-bearing-seat-conflicts-archive.json`. Cutting the bearing
seat after cheek union and reserving the proximal disk's rotational volume
removes those sampled conflicts. Run `tmp/character-rebuild-20261201T052356Z/`
records 23 unique represented parts, 92 native pose replicas and zero hardware
overlaps in four poses. Open and converged envelopes pass BOP/containment, with
2.272612/2.462146 mm minimum outer-surface gaps. The provisional 2 mm skin-space
reservation is met only in these qualified poses. Curled/closed envelopes
still fail `BOPAlgo SelfIntersect`; containment there remains null/unqualified.
Maximum local skin stretch remains 5.864×. No material or cover qualification
is inferred from these animations.

Primary EZO product pages are cached with retrieval/SHA provenance. The nominal
686ZZ envelope is 6×13×5 mm and 2.5 g reference mass; MR84ZZ is a separate
4×8×3 mm shortlist entry. Catalog basic static/dynamic ratings are recorded
separately and are not robot load ratings. Carrier seat shoulder bore is 12 mm,
inside the manufacturer's housing-abutment range. Fit class, fixed shaft,
retention, preload and load qualification remain open. The 62.019 g represented
subtotal combines provisional PA12/steel density calculations with bearing
catalog mass; its uniform-annulus inertia is an estimate. No full-hand or
whole-body mass reconciliation is claimed.

Run `tmp/character-rebuild-20261201T052606Z/` exported saved native solids and
all four placements, then failed to serialize a NumPy Boolean in the simulation
report. It is not a successful simulation-validation run. Explicit conversion
to Python bool was followed by successful run
`tmp/character-rebuild-20261201T052637Z/`: all 92 saved-CAD/compiled-mesh pose
comparisons pass, maximum 0.000005208 mm. Exports use 0.1 mm tessellation
deflection, so this tiny registration error is not analytic-surface accuracy.
Eight MuJoCo assembled/interior images were produced; open and closed interior
views and the current open/curled exteriors were visually inspected. Added
diagnostic mesh geoms have zero mass, contacts disabled, and exactly unchanged
body mass/inertia. Existing mass proxies and wrist allowances remain unadopted.

All runs used the versioned runner with two logical CPUs and two-thread caps;
terminal stage logs, producer snapshots and immutable report-bound archives
are retained. Sixteen hand evidence reports were registered in the existing
manifest; the current 305-record source/output audit passes with zero issues.
This audit proves freshness, not appearance, manufacturing, grasping, body
support, impact or training readiness. Current reproduction commands and the
complete remaining hand work are in the existing articulated-hands README.

Follow-on source review visually checked page 1 of the cached NBK SBSM drawing
using Poppler. It disambiguates L=7 mm threaded end and L1=3 mm head height for
the reviewed M3 / 4 mm shoulder series. Available 16/20 mm shoulder candidates
do not match the 18 mm placeholder. The manufacturer mass is 2/3 g respectively;
neither fastener is selected. The current prototype's 4 mm threaded end and
2 mm head height remain explicit unsourced placeholders. Supplier-candidate
substitution requires geometry/retention changes and fresh checks.

Run `tmp/character-rebuild-20261201T053858Z/` localizes actual proper triangle
crossings on the compiled left-hand skin, reusing the existing finite
edge/triangle query. Open/converged have 0 detected pairs; curled/closed have
219/918 pairs. All three fingers' root and PIP regions are involved. Planted
crossing/separation controls pass; shared-vertex, coplanar and endpoint-only
contacts are excluded. Every detected source-face pair is recorded, with up to
400 witness markers per image. The curled marker view was visually inspected.
This changes the next design action: both joint regions need physical cover
transitions, rather than attempting a fingertip-only repair or relying on
skin weight tuning. No physical cover, grasp or dynamics qualification follows.

The focused artifact/archive/CAD-asset suite passes 25 tests and seven subtests;
Ruff passes the new producers/helpers. Ten stale GUI artifacts and three CAD
backups were moved without deletion, with exact hashes and paths in
`kinematic-trial/controls/legacy-gui-20261128/move-receipt.json`. Current native
geometry and all immutable experiment bytes remain in place. Only the user's
original FreeCAD GUI remains open; no CAD CLI worker is left running.

## Mounted pupil-camera service route — 28 November

The continuous-service stage in `tmp/character-rebuild-20261128T054802Z/` completed with `screen_completed=true`; its run report is REBUILT for this requested stage, not an engineering release. The authoritative `mounts/service-revision/service-validation.json` reports `continuous_geometry_certified=true`, 6/6 analytic controls passed, and `complete_service_qualified=false`.

The route is rear 2 mm, down 4 mm, rear 420 mm at 0.1 mm nominal running gap, with only the declared core-pad/cross-tie and rear-locator zero-gap contacts handled by exact half-space partition. Both left and right units are checked with the opposite unit installed against the fixed arms-down assembly. The report has 4 passing driver cases; 4 passing continuous coaxial screw-envelope sweeps covering all 64 screw-withdrawal positions; and 132 passing moving-part/phase records covering 48,048 fixed-part intervals and 122 configured unit positions. Six analytic controls cover separated sweep, crossing despite clear endpoints, known running gap, contact/unresolved behavior, tiny containment/unresolved behavior and the rotated-hole fallback.

These are native translation certificates for represented geometry. They do not qualify the rear closure, hands/handles, supports, live FFC routing/unplugging, positive axial core-nut retention, wear/preload at declared contacts, full tolerance stack, strength or hardware. Existing bent visuals are baseline only; the latest character images are still being built, so no current visual approval is implied. No training or manufacturing release.

## Mounted pupil-camera candidate — 27 November

The ordered run `tmp/character-rebuild-20261127T183508Z/` completed mounted native CAD readback and matching MuJoCo views/video, then timed out after 1,200 seconds in the service screen. It did not establish replacement clearance or run the queued manufacturing exports. Producer snapshots, logs and archives preserve the state. The service producer now caches fixed bounds and uses conservative whole-path bounding boxes to remove impossible pairs while retaining every sample and native intersection test. Its rerun is `tmp/character-rebuild-20261127T185924Z/`: service geometry passed all four driver, 64 screw and 104 unit-position checks, but the run ended FAILED on the export gate. Two hood STEP files consolidated seam vertices (66 to 64), and the right bracket exceeded the old 0.0001 mm3 signature volume threshold by 0.000000124 mm3 despite zero Boolean symmetric difference. The failed report and all bound bytes were archived. Export repair retains those strict signatures diagnostically and independently checks local/world Boolean difference, bounds, COM, area/volume and STL manifold/volume readback. A first repair exposed STEP compound wrappers lacking a direct CenterOfMass property; it was corrected to use their checked single solid. No failed stage is treated as successful.

`tools/experiments/verify_pupil_mount_alignment.py` independently compares 52 source mesh point clouds with actual compiled MuJoCo world vertices and four matched outlines; current maximum vertex discrepancy is 0.000062 mm. `tools/engineering/record_pupil_mount_sources.py` verifies six cached manufacturer references against retrieval hashes. Focused optics/archive/CAD-asset tests pass 22 tests and six subtests. The rebuilt HTML passes a 357-local-link check, with no missing targets or duplicate IDs (`tmp/mounted-review-html-link-check.json`). Geometry checks and source hashes do not confer aesthetic, service, structural, manufacturing or training approval. Detailed engineering findings remain in [the camera notes](../systems/eye-camera-window-cartridge.md).

### 26 November: cameras moved into the actual pupils, finite-aperture defect corrected

Final delivery check: all 132 HTML media/poster paths exist; no duplicate IDs or broken in-page anchors. The current video midpoint was independently decoded and visually inspected after encoding. The verification receipt is `tmp/character-rebuild-20261126T121652Z/follow-on-verification.json`. Follow-on audit/HTML runs are `tmp/character-rebuild-20261126T122409Z/` and `tmp/character-rebuild-20261126T122509Z/`. All owned CAD and FFmpeg workers exited. Three case-specific automatic CAD backups were moved into the dated `tmp/character-eye-backups/pupil-*/` folder with a move receipt; authoritative CAD and immutable experiment states remain intact.


The Standard camera STEP was already in the cached Raspberry Pi archive. `export_standard_camera_supplier.FCMacro` independently preserves all 17,186 source faces and 590 solids, exact rounded native vertex inventory and 27 authored color groups. Its full source BRep remains separate from native fit envelopes and rendered camera meshes. The primary June2024 product brief is now cached with URL/retrieval/SHA provenance; its mechanical page was rendered and inspected. `pupil-camera/source-manifest.json` records source/license limits and the optics-manufacturer reference for the focal-length/F-number inference.

The new feasibility screen keeps all eight natural-pupil candidates per eye, three field profiles, three front gaps, both ray families and all0/2/4/6mm assumed recesses. It does not discard the failing Wide/crop/depth controls. The Standard field66°H/41°V/75°D at candidate0 and1mm front gap passes the selected nominal campaign. Original character graphics are read-only. Both physical rear liners are rebuilt without the former off-pupil holes; only white print near the revised cover is projected, preserving original UVs and negligible tangential displacement. The source body and brown-surround XML subtrees independently retain all geometry, UVs, materials and bone bindings.

The first full CAD attempt rejected the dense right supplier BRep after GUI reopening despite zero vertex/area/volume signature errors. Its native comparison and log are retained as `tmp/pupil-camera-initial-full-cad-validation.json` and companion log. Full rectangular24×25×11.5mm package controls also overlap the liners by181.9/183.3mm³. These controls remain explicitly false. Native fit geometry now uses supplier-wide axial-station bounds expanded by0.2mm, with full PCB-size rear reservation to the headline11.5mm package depth. Native subtraction finds zero supplier volume outside the envelope. This avoids putting the complete PCB at the lens tip, but does not certify unknown manufacturer revisions or a tolerance stack. All source-colored geometry remains present in CAD and MuJoCo; camera mass is not inferred from supplier internals.

The first7.5mm flat-radius candidate passes10,976 point-origin rays but fails16 finite-aperture cases at6mm assumed recess, with up to5.0538° exit-direction change. `tmp/pupil-finite-aperture-7_5mm-archive.json` preserves20 exact report-bound files in the immutable content-addressed store, including source specs, native meshes, print and producer. The flat zone increases to8.5mm with the11mm transition boundary unchanged. The new check infers a nominal2.633mm entrance-pupil diameter from4.74mm/F1.8, retaining the center and eight boundary origins. **All144 cases /98,784 rays pass**, maximum exit-direction deviation2.1e-6degrees; no ink or liner hit. This is discrete nominal geometry, not continuous-aperture, prescription, image-quality or manufactured-optics validation. An exact triangle-AABB rejection reduces ink-query work without dropping rays or relevant finite-segment intersections.

Ordered run `tmp/character-rebuild-20261126T120340Z/run-report.json` rebuilds the six pupil placement/native/CAD stages. `tmp/character-rebuild-20261126T120924Z/run-report.json` adds the initial mass/alignment/motion deliverables. The corrected8.5mm case is `tmp/character-rebuild-20261126T121652Z/run-report.json`:11 stages, native through HTML, REBUILT. All12 prior approved MuJoCo PNGs remain byte-identical. The runner snapshots its own source, each producer, Python package versions, thread caps and immutable report-bound state. Future `pupil-mask-aperture` execution requires all finite-pupil samples to pass, not just successful execution.

Current saved whole-body evidence:339 native shapes,56 retained/new meshes,332 hardware/front-cover obstacles, no new positive-volume conflicts. Four matched outer outlines have minimum IoU0.9839624. Video:72 encoded and fully decoded frames,1280×640,12fps,six seconds; per-frame body/white-print registration maximum0.030015mm including declared display offsets. Nominal selected cover/liner/front-cover subtotal615.614g, delta+2.627g relative to the faceted parent; no full-body inertial adoption. Ideal upright camera coverage gives about35.35° horizontal overlap and bottom-center floor intersections3.30m away; near-foot sensing remains an architecture requirement.

Focused verification:22 tests and6 subtests pass across Snell/refraction, immutable archives, ray/UV primitives and CAD assets. Ruff passes all new producers/helpers and updated runner/review generator. The source-bound audit now has243 records and zero issues. This is an unapproved appearance/engineering candidate. Black camera surrounds, core mounts, whole-mask retention/service, physical samples and broader body qualification remain open; no training was started.


### 26 November: rear-flange capture and section evidence

Final scoped verification after the follow-on build: 22 tests and 6 subtests pass across refraction, immutable archives, existing ray/texture primitives and CAD assets; focused Ruff checks pass for the new/updated producers and helpers. The HTML has 118 local media/poster references, all present, with no broken in-page anchors or duplicate IDs. The 231-record audit remains PASS with zero issues. Owned CAD/FFmpeg processes are closed. Automatically generated case-specific CAD backup files are moved to the dated `tmp/character-eye-backups/` directory with a move receipt, preserving source artifacts and immutable experiment archives.

The complete optical-family run `tmp/character-rebuild-20261126T103756Z/run-report.json` is REBUILT: 13 stages from the faceted CAD through control refraction, PCB support, planar probes/native/simulation/video/CAD/BOM/alignment and audit/HTML. All 228 registered evidence records are current, with zero dependency issues; all 12 approved reference PNGs remain unchanged. Every JSON stage has an immutable input/output/report mapping in its log folder.

The next component prototype is `probe_optical_mask_rear_flange.FCMacro`: a left PC rear lap flange and inner root rib, derived from the same source front facets and actual mask contour. Nominal fixed-cover overlap is zero, and positive outward-stop overlap appears by the 0.5 mm sample. The original liner interferes by 329.0578 mm³; its explicitly modeled 1 mm rearward revision clears. Nine pane positions over 0–40 mm rearward travel have no conflicts against 334 obstacles, after the specified camera/carrier/shroud/liner removals. These preceding removals, continuous intermediate motion, physical tools/hands/cables, rear cover and final body extraction remain unverified. The left cover's estimated mass increases from 46.2727 to 48.2178 g. Neither that geometry nor mass is adopted into the integrated body or simulation.

The first flange state is preserved through `tmp/optical-mask-flange-initial-archive.json`. `export_optical_mask_retention_section.FCMacro` extracts closed native section wires at eye-local V=0, discretized at 0.01 mm deflection. The Matplotlib figure uses only those polylines. It explicitly labels the unadopted component stack and unfinished clamp/fastener/gasket/strength gates; `complete_mask_assembly_passed` remains false. Matplotlib is now in the design extra and pytest in the development extra; the plot report and run package snapshot record actual installed versions.

The follow-on run `tmp/character-rebuild-20261126T111205Z/run-report.json` is REBUILT: retention probe, section, figure, audit and HTML. The freshness audit covers 231 records with zero issues; all 12 approved reference PNGs remain unchanged. This is source/runtime consistency, not whole-robot engineering release. The next work is hidden clamp/core attachment and real module-removal sequencing. Before freezing eye-camera anchors, also assess whether a narrower or cropped camera field can use the actual dark pupils: the present off-pupil camera locations remain visually unapproved, and their prior use must not dictate the final character appearance.

### 26 November: refraction-driven flat-zone revision and PCB seating

`dielectric_optics.py` implements normalized vector Snell refraction through two interfaces of an outward-wound closed cover, retaining missing interfaces, bad orientation and total internal reflection rather than substituting transmission. Six analytic test cases check parallel slabs at0°/30°/60°, equal indices, TIR and wrong-normal rejection. The combined optical/archive test selection passes 10 cases. The actual parent cover transmits every sampled ray but changes some exit directions by up to8.48°. This is recorded as a geometric path pass and an unapproved optical-quality result, not a successful sensor release.

`probe_optical_mask_planar_zone.FCMacro` constructs a flat 22 mm-radius center and a continuous loft to the exact original27mm-radius source intersection wire. It fuses into the original cover as one valid closed solid with conserved projected-thickness material volume. The left probe's 9,900 sampled front-surface points move by at most 0.825368 mm within the dark area. All four assumed-pupil cases transmit 1,372 rays each with zero angular change to floating-point precision. The probe is isolated; it does not overwrite the faceted parent or approved source.

`optical_mask_geometry.py` provides the parameterized native construction for both sides. `build_planar_optical_masks.FCMacro` constructs both covers and corresponding rear liners independently, checks unchanged material outside the declared optical zone, front-cover/mutual overlap, native validity and saved readback. `review_planar_optical_masks.py` changes exactly four native mesh assets in the parent's MuJoCo scene and checks that all source/artwork/full-camera skin arrays remain exactly equal. Every bilateral 0/2/4/6 mm-pupil case transmits 1,372 rays with Snell refraction and no white-ink/backing hits. The worst exit-direction difference is below0.000003°. Ten PNG views and a labelled six-second, 72-frame simultaneous body/face video are generated; all video frames are decoded.

`capture_planar_optical_masks.FCMacro` replaces four native shapes in a copy of the complete GUI assembly, preserving inventory, artwork and source meshes. The successful CAD-only run is `tmp/character-rebuild-20261126T103010Z/run-report.json`. Its 341 reopened shapes, two artwork buffers and 60 retained meshes reconcile; four revised parts clear 331 retained hardware pieces, two shrouds and the finite front cover in the nominal arms-down pose. Optical quality, rear cover, full servicing, fasteners, loads and manufacturing remain open.

The first color-mask silhouette comparison failed at 96.61% in the front view because very dark transparent windows became apparent background holes. The outer-outline check now explicitly fills enclosed holes in both masks, retaining open leg/finger gaps, and records the raw scores alongside the outer-outline scores. All four views pass the unchanged 98% outline threshold; the minimum is 98.4178%. This corrects the segmentation definition for physical glazing, not camera geometry or artistic acceptance. Both the initial failure and corrected method remain in the producer/log history and immutable stage archives.

The three-point PCB support was initially referenced to the vendor's outer copper envelope; that fit alone missed its 0.04318 mm seating gap. `tmp/optical-mask-carrier-initial-archive.json` preserves that state. The revised support uses the identified FR4 rear plane and probes actual material in a 0.01 mm annular seating slab. All three footprints have at least 99.9999% adjacent source-board material and zero positive-volume interference against all 631 supplier solids plus the unowned shell. It is an uninstalled 0.51 g PA12 geometry probe, without bolts, clamp preload, insulation, body attachment or cable route. The manufacturer/source PCB thickness discrepancy remains explicit.

`reconcile_planar_mask_bom.py` accounts for the same four component IDs, conserved nominal material volume and recomputed COM/inertia; no robot dynamics is changed. The prior circular-window retirement ledger remains available. `review_video.py` centralizes bounded RGB encoding and full decode verification. Rebuild stages now include the faceted refraction control, PCB-support fit, isolated optical-zone probe, bilateral native parts, matching simulation/video, complete CAD, selected BOM and outer-outline validation before the global evidence audit/HTML.

### 26 November: resumed continuous optical masks and physical rear liners

The 23 November user pause terminated the owned runner and CAD process during the full-CAD stage. `tmp/character-rebuild-20261123T185733Z/` has stage logs but no terminal run report; it is interrupted evidence, not a successful build. Native cover/liner and optical reports existed, but the full native artifact was not accepted from that partial run. After checking that no CAD process remained live, the resumed run `tmp/character-rebuild-20261126T095736Z/run-report.json` rebuilt CAD/audit/HTML successfully with the existing four-part source. Its 341 reopened BRep shapes, 60 source meshes and nominal retained-hardware checks pass their recorded scope.

Inspection showed asymmetric bright facets through one transparent cover. The first matte-material patch used obsolete view-provider properties; run `tmp/character-rebuild-20261126T100038Z/run-report.json` correctly failed with `AttributeError`, before publishing fresh evidence. The corrected code uses FreeCAD 1.1 `ShapeAppearance` materials and an explicit Coin sorted-object/sorted-triangle transparency node. The CAD-only rerun `tmp/character-rebuild-20261126T100208Z/run-report.json` passes save/reopen and retained mesh/shape comparisons. Visual inspection confirms the asymmetric bright facets are gone. This is a viewport correction, not calibrated optical transmission or a claim that camera visibility is solved.

`prepare_continuous_mask_graphics.py` bilinearly samples the immutable texture at 4x and clips its source UV triangles to bright neutral ink cells. `build_continuous_optical_masks.FCMacro` creates two real source-shaped closed PC covers and two separate closed PA12 liners with camera apertures. It preserves the fixed brown surrounding surface instead of leaving the original larger eye-insert holes open. `review_continuous_optical_masks.py` removes the earlier 22 circular-window parts, retains full supplier cameras and the rearward shrouds, installs four native meshes, reconstructs white ink vertices/UVs against their recorded source faces, and checks eight 1,372-ray cases. Every ray crosses the transparent cover and misses opaque ink/liners; no refraction is modeled. All views are kinematic, zero physics steps.

`reconcile_optical_mask_bom.py` accounts for retiring 22 parts and adding four, with the front cover unchanged. Its 42.5 g increase is only the selected eye/front-cover subtotal; sources, local bounding dimensions, nominal masses, COM/inertia and explicitly labelled density sensitivity are retained. No full pelvis/robot inertia, simulation collision, actuator or training revision is adopted.

The runner's `--archive-inputs` now preserves hash-bound input/output/report bytes under the content-addressed `design/character-exterior/exports/evidence-inputs/` archive; each stage log folder receives a mapping manifest. This prevents later edits to mutable filenames from erasing completed experiment inputs. Tests cover overwritten originals, stale source rejection, corrupt-cache rejection and workspace traversal. The completed hood-family run is `tmp/character-rebuild-20261123T184046Z/run-report.json`; the first continuous-mask run is `tmp/character-rebuild-20261123T185406Z/run-report.json`. All twelve prior canonical MuJoCo PNGs remain unchanged in these completed runs. Archive preservation proves byte availability, not engineering acceptance.

Rebuild the isolated mask family with `.venv/Scripts/python.exe tools/experiments/rebuild_character_review.py --from-stage optical-mask-graphics --archive-inputs` after the parent mask/board-shroud prerequisites are current. This runs graphics, native solids, selected BOM, MuJoCo review, complete CAD/readback, dependency audit and HTML, with one CAD process at a time and inherited four-logical-CPU/two-library-thread caps. Optical samples, camera carriers, mask fastening, cable/service routing and whole-body qualification remain the next engineering work.

### 23 November: real seam relocation into the dark masks

`prepare_character_mask_seams.py` derives a filled dark-mask outline from the immutable UV texture, retains its white interior and maps the contour onto the original source triangles. The 29 mm cartridge collar fits within both outlines; minimum sampled contour distance is 3.226 mm on the left and 6.393 mm on the right. The original body has two 25-edge eye openings. Their boundary vertices differ from the source eye-insert boundary by 0.018–0.103 mm, so a smaller removable panel requires real fixed brown surrounding material, not just a different rendered outline.

`build_character_mask_seams.FCMacro` keeps the black panels removable and integrates the brown surround into the existing finite front cover. The original three cover solids remain, both panels remain valid single solids and all eye-to-cover checks pass. An initial native run saved geometry but failed before its report because code accessed a document object's Name after closing its document. Capturing the name before close fixed the producer; a new run emitted passing save/reopen evidence. Native CAD is `studies/eye-service/mask-seam/character_mask_seams_candidate.FCStd`.

The native outer/inner profile difference defines the actual 0.25 mm projected service gap. Shared CAD clipping removes that gap from the eye triangles, while retaining the full body source exactly. `verify_character_mask_artwork.py` checks quarter-texel coverage of all 3,168 bright-eye sample points: none are removed. Both renderers use the same clipped geometry, finite native parts and supplier camera sources. The saved full assembly reconciles 357 BRep shapes and 56 color meshes. The source body remains unchanged; camera/outline agreement across four views remains at least 98.728%. These are scoped geometry/artwork checks, not user approval.

`eye_review_paths.py` provides explicit isolated baseline/mask-seam output locations for shared CAD, service, texture, renderer and verifier producers. Environment selection is recorded in reports and set per runner stage; an unknown candidate name fails instead of writing elsewhere. Shared FreeCAD clipping primitives live in `character_eye_visual_geometry.py`, not imported through a producer's main routine. The runner now supports an explicit `--through-stage` and records that endpoint; bounded rebuilds do not imply later evidence was refreshed.

The nominal service run passes six straight tool reservations and all 144 withdrawal samples against 331 actual retained hardware parts and revised finite covers. `mask-bom-reconciliation.json` exports native bounding dimensions and selected material/mass/COM/inertia information, checks all 20 non-plate eye parts against the preceding native design and sums the eye/front-cover contribution. Removable-eye mass decreases from 134.958 to 77.392 g as brown material moves into the fixed cover. Selected combined mass changes from 570.363 to 570.466 g, approximately +0.103 g; this arithmetic delta is below material/process uncertainty and is not an adopted robot mass revision. The front group still has three solids requiring manufacturing/assembly definition.

Baseline refresh: `tmp/character-rebuild-20261123T165959Z/run-report.json` rebuilds `eye-service` through `eye-visual-alignment`. Complete seam CAD/readback/artifact/HTML refresh: `tmp/character-rebuild-20261123T170511Z/run-report.json`. Both are REBUILT and preserve all 12 prior canonical MuJoCo images. The selected BOM was then added as its own source-bound producer/report. The final artifact-only refresh is recorded separately. Camera concealment/carrier, whole-mask fastening, finishing, optical validation, wiring, manufacturing and structural/tolerance qualification remain open. The goal is active; no appearance or training approval is implied.

`render_character_eye_motion.py` subsequently records the same source-bound candidate for six seconds at 640×640/18 fps. All 108 encoded frames decode successfully. Every frame compares the actual rendered exterior against the clipped source transformed through the current joints; maximum registration error is 0.010169 mm including the explicit 0.01 mm display offset. The video visibly labels itself as kinematic, with no physics steps or training. Complete camera geometry is retained. This clip does not establish dynamics, control, closed-chain closure or moving cover clearance. The ordered runner includes `mask-motion`, followed by the artifact audit and HTML refresh; its output report and video hashes are registered. The decoded midpoint frame was inspected.

Final refresh: `tmp/character-rebuild-20261123T171822Z/run-report.json` is REBUILT, preserves the 12 prior canonical MuJoCo PNGs and leaves the artifact audit at **202 records, zero issues**. All 102 media references in the generated HTML resolve, and the latest-face navigation anchor is unique. Ruff passes for the modified producers/helpers; the focused geometry/CAD/optics suite passes 15 tests and six subtests. The decoded video midpoint was inspected. All owned FreeCAD and FFmpeg processes have exited; native automatic backups were moved to `tmp/character-eye-backups/` rather than left in the study directories. The goal remains active.

### 23 November: native eye openings carried into both visual systems

The 22-part physical eye-window candidate now has source-shaped openings in the finite front cover. Native and service checks are retained under `design/character-exterior/studies/eye-service/`. The current assumed-material eye subtotal is 134.958 g; the finite torso cut removes 1.397 g of PA12. These remain unadopted estimates, excluding carriers, cameras, cables, finish and whole-eye attachment.

`export_character_eye_visuals.FCMacro` clips the original textured body/eye triangles with the saved native construction cutters, preserving original vertices/UVs/weights outside the cuts. It exports 25 CAD-derived/reference assets. An initial strict all-pelvis guard correctly stopped on four torso triangles with tiny shoulder influences. Rather than discard their animation weights, the export now retains barycentric provenance and the renderer compares each new vertex against the original posed triangles. The maximum error over the three source poses is 0.00007695 mm. The separate render/source registration check includes a declared 0.01 mm display-only inflation; its measured maximum is 0.010142 mm. Neither number describes manufacturing accuracy.

`render_character_eye_visual_review.py` generates twelve posed views plus a face close-up. `export_character_eye_cad_textures.py` embeds the same clipped triangles/UVs using the established Coin convention. `capture_character_physical_eyes.FCMacro` installs all 22 native parts and the revised finite front cover in a separate complete saved assembly. Its hardware is in arms-down, so the exterior scene must also use arms-down; the initial bind/T-pose scene was corrected after inspection. The canonical approved assembly, textures and MuJoCo review images are not overwritten.

Independent `verify_character_physical_eyes.FCMacro` reopens the complete native candidate and reconciles **357 BRep shapes**, both embedded scene buffers and both complete shifted supplier meshes. The initial mesh verifier incorrectly applied feature Placement a second time: FreeCAD's Mesh property already exposes transformed coordinates. The corrected check independently compares raw exposed vertices and world bounding-box shifts against the declared 2 mm camera recession; both cameras agree below 1e-12 mm. All 357 native shape checks and both buffer checks pass. This is a native persistence/registration gate, not optical, structural or appearance approval.

Visual inspection rejects the clear-port candidate as a final finish: camera reference geometry is too visible. Baffles, carrier, whole-eye attachment and optical finish remain open. The ordered runner now includes eye geometry export, MuJoCo views, native scene export, complete CAD capture and independent readback before artifact audit/HTML generation. The first full run stopped at the failed double-transform mesh check as intended; its failure report is retained in `tmp/character-rebuild-20261123T055853Z/`.

Supplier STEP display styles now replace uniform gray without inventing camera materials: 632 leaf objects, all 16,910 native faces, 28 authored RGB groups and 56 placed eye-camera reference meshes. The first colored export omitted parent assembly transforms. Its matching bounds/face counts were insufficient evidence; the corrected exporter applies each leaf's global placement and requires equality of the full original STEP vertex inventory at 0.00001 mm rounding. Correctly transformed tessellation contains 518,680 triangles per camera before any consumer representation; this is a new color-separated tessellation, not a byte-identical retessellation of the earlier gray mesh. Original STEP geometry remains unchanged. Camera render vertices register to placed CAD vertices below 0.000065 mm. The complete CAD keeps the previous two gray source meshes hidden for reconciliation and displays the 56 color groups instead.

FreeCAD's `App::PropertyColor` round trip quantizes saved RGB metadata to 8-bit channels. The verifier checks the exact `round(channel*255)/255` result, retaining the source-to-storage error separately; it does not simply relax a tolerance. A failed first metadata check is retained under `tmp/character-rebuild-20261123T061344Z/`. These supplier RGB values and display transparency still do not describe real optical behavior or resolve the visible-port design.

The [execution checkpoint](../status/execution-checkpoint.md) records the current decisions and open work. The [artifact dependency manifest](../../../design/appearance-v1/artifact-dependencies.json) binds reports to their inputs and generated files. The [artifact audit](../../../design/appearance-v1/artifact-audit.json) records which bindings were checked. Keep these three records current as each phase advances.

## Record each design revision

1. Identify the requirement, the design revision it replaces, and the change being tested. Preserve a failed result when it changes the design decision.
2. Record input paths and hashes, tool version, the exact command and any arguments, and the units and coordinate frame. Keep dimensioned inputs alongside the generator. Record any manual FreeCAD edit that cannot be replayed by the command.
3. Keep editable CAD and generated exports under the design directory. Write structured validation beside the output with the sampled poses or loads, tolerances, results and limitations. Keep a console log when a kernel warning or failure adds context that the report does not contain.
4. Check that the generated artifact exists and that its hash matches the report. FreeCAD can return a successful process exit even when a macro raises an exception. Verify report freshness and inspect the log before linking the result from the checkpoint.
5. Update the review and the phase evidence below. Keep superseded revisions under history or in version control if later decisions depend on the comparison. Keep supplier, simulation and training authority explicit.

From the repository root, verify the recorded evidence and rebuild the review with:

```powershell
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
.venv/Scripts/python.exe tools/cad/build_design_review.py
```

## Evidence by phase

**Routed arm-root closure:** the six-stage run at `tmp/character-rebuild-20261121T083630Z/run-report.json` rebuilds from `pitch-motion`: original-root baseline → routed candidates → full routed-arm check → native captures → audit → HTML. The routed stage records `POKEBOT_REVIEW_ROUTED_ROOT=1`; its output is `pitch-motion-routed-screen.json`, avoiding a cycle with the original-root baseline used by the root producer. The selected 7×16 mm root clears 117 arm snapshots and five appearance poses, with 3.753 mm minimum source-surface gap. Distal geometry is checked by symmetric difference and the native result is reopened. Initial source-surface failures and width comparisons are retained under `tmp/canted-drive-screen-intermediate/`. Manufacturing, attachment, material strength, tolerances and whole-robot mass are not adopted by these checks.

**Retention and motion follow-up:** `character_shoulder_study.py` centralizes the checked assembly and motion map. Run yoke → service → retention → broad pitch motion → capture → audit → HTML via `rebuild_character_review.py --from-stage shoulder-yoke`. The seven-stage run is recorded at `tmp/character-rebuild-20261121T081703Z/run-report.json`; all twelve prior MuJoCo images were byte-identical. The first broad scan rejected the symmetric rails with 75/117 clashing poses. Its source/native/report snapshots are under `tmp/canted-drive-screen-intermediate/four-rail-motion-rejection/`. The pruned per-shape checker reproduced all 222 named pairs with zero volume difference before support relocation. The current support cluster leaves 12 root-frame failures at +75° to +90°; record these as unresolved rather than claiming a full motion pass. The transverse retention candidate passes its separate scoped check; retain its supplier/configuration and load limitations.

**Left yoke/service follow-up:** keep `yoke-spec.json` → `yoke-interface-screen.json` → `yoke-service-screen.json` → native capture in that order. The first yokes failed rail/shaft or upper-arm clashes; the selected 60° rail clock, narrower rails and +18 mm pitch package clear five snapshots. Rejected reports remain under `tmp/canted-drive-screen-intermediate/`. New custom solids and service solids pass native save/reopen checks. Nominal screw overlaps are accepted only inside explicit thread intervals; all other screw intersections are tested independently. Driver and module extraction evidence excludes the exterior and ergonomic/harness work. The source case/rotor drawing packages remain intact; no purchased motor is physically split by this service sequence.

**21 November shoulder study:** `studies/canted-yaw/layout-spec.json` records the supported drive dimensions and primary coupling/bearing sources. Rebuild in this order: canted pose export, supported-drive screen, independent internal intersections, mirrored bilateral check, native GUI capture. All five producers are included in `rebuild_character_review.py`, with dependency bindings in the central manifest. The bilateral checker explicitly tests lateral-bound reflection after a rejected non-reflected duplicate; native volumes alone were insufficient to catch that error. GUI close-ups were inspected and corrected after an empty initial visibility selection. The primary coupling PDF was rendered and visually read before recording approximate mass and stiffness. None of these studies changes the canonical training embodiment.

1. **Motion requirements.** Preserve the named motions, joint frames and bounds, and the exact solve and acceptance checks for floor contact. [Requirements](../requirements/requirements-v2.md) · [Planted pose solver](../../../tools/experiments/solve_bilateral_planted_poses.py) · [Solved targets](../../../design/appearance-v1/bilateral-planted-poses.json).
2. **Ankle and foot.** Preserve placement candidates, the closure and clearance reports, rejected layouts that drove design changes, and the sole contact geometry. [Ankle study](../mechanics/ankle-shank-repack-study.md) · [Sole check](../../../design/appearance-v1/left-foot-sole-validation.json).
3. **Bilateral legs.** Keep the motion order, mirrored-part mapping, geometry provenance, pose list and collision results together. [Bilateral producer](../../../tools/cad/check_bilateral_leg_integration.FCMacro) · [Pose report](../../../design/appearance-v1/bilateral-leg-integration-validation.json).
4. **Remaining articulated body.** Keep each joint's supplier evidence, assembly, motion groups and checks. [Upper-limb component evidence](../mechanics/ak45-interface-evidence.md) · [Left shoulder revision](../mechanics/left-shoulder-layout.md).
5. **Exterior and covers.** Bind source meshes, trims, walls and exports to the actual parts used in the sweep. Record any approved silhouette or finish change. [Joint cover study](../mechanics/joint-cover-geometry.md) · [Foot wall report](../../../design/appearance-v1/foot-shell-wall-validation.json).
6. **Servicing and packaging.** Record each removal order, tool and hand reservation, what stays installed during removal, and any failed path. [Battery service evidence](../systems/raised-battery-tray-support.md) · [Serviceability audit](../systems/serviceability-audit.md).
7. **BOM and mass.** Reconcile one installed part inventory and record mass, center of mass and inertia per link. Record the source and uncertainty for each material or component value. [Current partial mass ledger](../../../design/appearance-v1/partial-assembly-mass-ledger.json).
8. **Dynamic twin.** Save the CAD-to-simulation mapping, model assets, collision geometry, actuator and contact parameters, versions, input bundle, and runtime checks. [Model bundle procedure](../architecture/training-model-bundles.md) · [Simulation runbook](robot-twin-runbook.md).
9. **Training and evaluation.** Archive the exact model bundle, config, seed, command, environment versions, checkpoint, metrics, perturbations and videos. Link each result to the embodiment and evaluation conditions used. [Results index](../results/README.md).

## Character exterior redesign

The follow-on cover/package pass is indexed in [character-exterior/README](../../../design/character-exterior/README.md), including the complete producer order. Cover regions use only fully single-link vertices for rigid construction; blended triangles are assigned explicitly to flexible transitions. A discrete inward offset adds provisional 2 mm PA12 and 1.5 mm silicone allowances without changing the source outer triangles. Mesh vertex fans are separated at point-touching region junctions before side faces are added. The initial averaged-normal method gave thin or outward-pointing inner corners and a 4.326 kg subtotal; it was rejected. The replacement solves a minimum-norm miter constrained to satisfy the inward allowance at every incident triangle. Native BRep volumes agree with the independent signed-tetrahedron calculation, and every saved solid reopens valid. The corrected 4.634 kg subtotal is a cover-envelope estimate, not an adopted whole-body mass. The independent offset verifier checks outer-coordinate preservation within 0.000008 mm and reproduces the rejected averaging defect. Neither the local plane constraints nor native validity prove a global minimum wall or absence of distant self-intersection.

The source geometry also has embedded UV-textured presentation nodes in FreeCAD, using the built-in [`App::InventorObject.Buffer`](https://github.com/FreeCAD/FreeCAD/blob/main/src/App/InventorObject.cpp). Texture pixels are stored in the document rather than resolved from an external path. Original selectable Part surfaces and mesh data remain present. This avoids the prior single-color-per-face approximation that degraded the cream bands and eyes. The eye presentation uses a raster depth bias, with no coordinate offset.

The CAD capture now includes all four views at all three saved poses. `export_character_review_cameras.py` reads the actual MuJoCo render cameras, averages the stereo eye positions, converts metres to millimetres, and preserves the forward/up axes and vertical field of view in Coin's camera convention. `review-cameras.json` binds these parameters to the model. The native capture verifies its quaternion against the export and uses those perspective cameras, avoiding the misleading difference between an orthographic CAD foot profile and a perspective simulation view. Lighting still differs. A first three-quarter capture used a transitional camera orientation during FreeCAD's animated view change; it was rejected and replaced by the explicit camera export.

The native lowered-arm shoulder/surface common identifies eight components crossing the exact character surface. `check_character_shoulder_surface.FCMacro` records crossing areas and bounds; it does not infer containment from a zero crossing area. The subsequent motor-location screen retains the joint pivot and tests inboard shifts against both neutral and lowered-arm surfaces and the existing lowered-arm hardware. The original motor and fixed carrier are excluded as parts requiring replacement. An expanded bounding-box filter removes faces at least 30 mm away from the motor, with a full-surface distance fallback whenever the local patch cannot establish a distance below 30 mm. At 45 mm inboard shift the checked gaps are 5.116 and 5.346 mm, with zero tested hardware clashes. The saved study is not a transmission design or mass revision. The belt/pulley plane, supports, loads and service paths remain unresolved.

The next transmission-envelope screen evaluates two manufacturer motor sizes, two axial lifts and five shaft spacings. Seventeen of twenty cases clear the scoped motor/pulley/belt/shaft envelopes. The preferred high-torque case has 65 mm spacing, 18 mm lift, 14.325 / 18.937 mm surface gaps and zero checked hardware conflict or neutral reference outside volume. It reserves a 1:1, 24-tooth, 5 mm-pitch, 15 mm-wide transmission with 250 mm pitch length. These are envelope assumptions, not selected Gates parts. The original fixed carrier is omitted; supports, retention, tensioning, actual factory interfaces and service paths remain open.

The bearing screen derives the nominal 16.5 mm pulley overhang from the diagnostic CAD centroid planes and transmission lift. For the isolated minimum belt-force load it applies THK's `P0 = Fr + 2M/dp + 0.44Fa`, using RB2008 `dp = 27 mm` and `C0 = 3100 N`. It records factors 3.330 rated and 1.110 peak, rejecting that single-bearing arrangement against THK's vibration/impact benchmark of 5. Full arm loads can reinforce or oppose the belt-induced moment; the isolated calculation does not replace vector load combinations. Primary catalog PDFs, URLs and hashes are in the load specification. Ninety paired-support sensitivity cases use NSK 6204 comparison data; they do not select or qualify a bearing arrangement.

`rebuild_character_review.py` orders the complete producer chain, caps numerical-library threads at two, logs every stage, checks report freshness and bounds each GUI process lifetime. The 21-stage run in `tmp/character-rebuild-20261120T180058Z` completed with zero dependency-audit issues and retained all twelve original MuJoCo PNG hashes after the shared-helper refactor. The exact runner used for that run is archived there. The current runner additionally invokes the subsequently checked bearing-load screen and records installed Python package versions. Shared geometry/camera primitives now live in `character_common.py`, with direct input hashes. The primary producer enumerates its own outputs to prevent later CAD images from becoming parent dependencies through a broad glob.

The independent render comparison preserves real background openings between limbs. An initial all-hole filling step was rejected because antialiased foot contact could close a one-pixel boundary and incorrectly fill the entire gap between the legs. The final comparison uses the recorded foreground thresholds without filling holes or shifting images; all twelve pairs exceed 98.8% intersection-over-union. It checks surface/camera projection rather than material realism, mechanisms or user approval.

The package comparison transforms 215 existing native mechanism features using the appearance rig's rigid world transforms. Local per-link mesh exports reproduce the same placement in the MuJoCo cutaway. No axes, inertias or original hardware solids are revised. Native common-volume checks in the neutral T-pose identify 20 hardware/cover conflicts from 318 bounding-box candidate pairs, with zero failed booleans. This is wall-interference evidence only. The triangle principal-stretch calculation independently checks rigid-transform invariance and a known biaxial stretch; every proposed rigid cover region remains rigid in the saved poses. The flexible zones still exceed the analyst's 30% screening threshold. Neither this threshold nor catalog elongation at break is a material working limit.

The Nov 3 character surface drives the current appearance work. The continuous surface candidate uses the source geometry and textures, with joint influences shared across each transition. It preserves the silhouette at neutral and removes the rigid cuts at the shoulders, elbows and knees in the reviewed poses. MuJoCo's rendered skin vertices agree with the exported CAD coordinates within 0.0002 mm. The saved native document contains three poses as selectable Part surfaces and colored meshes.

The initial influence assignment stretched inner-leg edges to four times their initial length. Including those vertices in the leg influence corrected that artifact. The current bend reaches 1.96 times rest length, and lowering the arms reaches 2.24 times rest length at some shoulder edges. This is a measured deformation demand. The design still needs physical folds, sliding pieces or revised joint placement, shell thickness, hardware fit, service connections and a new mass reconciliation. Review the appearance before adopting it as the physical exterior.

```powershell
.venv/Scripts/python.exe tools/experiments/build_character_skin.py
.venv/Scripts/python.exe tools/experiments/export_character_cad_textures.py
.venv/Scripts/python.exe tools/experiments/export_character_review_cameras.py
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_character_exterior.FCMacro *> tmp/build-character-exterior.log
$gui = Join-Path (Split-Path $cad) freecad.exe
Start-Process -FilePath $gui -ArgumentList ('"' + (Resolve-Path tools/cad/capture_character_exterior.FCMacro).Path + '"') -WindowStyle Hidden -Wait
.venv/Scripts/python.exe tools/cad/build_design_review.py
```

The [appearance evidence](../../../design/character-exterior/appearance-validation.json) records the inputs, views, animation and pose strains. The [native CAD evidence](../../../design/character-exterior/native-cad-validation.json) checks the reopened face counts. MuJoCo uses its documented skin bone binding for this study. [MuJoCo skin definition](https://mujoco.readthedocs.io/en/stable/XMLreference.html#skin-bone).

## Combined hardware assembly

Run the following from the repository root with FreeCAD 1.1. The macro verifies the native input hashes before merging the bilateral core and leg scene, the left and mirrored right arm hardware, both foot walls and the current ankle transmission package. It replaces the rod capsules with the crank forks, foot clevises, rod-end envelopes and tubes. In planted poses the cranks and rod pieces are generated at the solved pin locations using the same geometry functions as the separate package check. It records the sampled angles and overlap results. The earlier left arm core is filtered out to avoid duplicating the torso.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
New-Item -ItemType Directory -Path tmp -Force | Out-Null
& $cad tools/cad/check_ankle_rod_end_package.FCMacro *> tmp/ankle-rod-end-package.log
.venv/Scripts/python.exe tools/experiments/verify_ankle_mujoco_linkage.py
& $cad tools/cad/check_body_candidate_integration.FCMacro *> tmp/body-candidate-integration.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

[Macro](../../../tools/cad/check_body_candidate_integration.FCMacro) · [Native assembly](../../../design/appearance-v1/body_candidate_integration.FCStd) · [Pose validation](../../../design/appearance-v1/body-candidate-integration-validation.json).

## Installed mass ledger

Run the following after rebuilding the combined hardware assembly. The export reads one native feature per row, attaches the matching mass evidence, and recomputes uniform-material properties in the installed frame. Each matched hip bearing pair contributes one catalog mass divided between its two visual race envelopes. Motor and bearing masses retain their evidence labels. Uncharacterized component centers and inertias stay null in the main fields.

```powershell
& $cad tools/cad/export_body_candidate_mass_ledger.FCMacro *> tmp/body-candidate-mass-ledger.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

The current report covers 217 installed features and 29 link groups with a 30.041 kg budget. The two hip carrier envelopes are partitioned using the documented pitch-bearing annulus, with 6061-T6 assigned to the annulus and provisional 17-4 PH to the journals and adapter. The split conserves CAD volume and aggregates each region's center and inertia with the parallel-axis theorem. The ledger does not change the fused CAD feature or qualify a fastening method. All 98 installed features lacking characterized inertia have a separate diagnostic estimate that distributes their assigned mass uniformly in the saved envelope. Each diagnostic link aggregate has a positive, symmetric tensor whose principal moments satisfy the triangle inequality. The aggregate conserves the installed mass budget. These estimates are available for gravity bring-up and carry no training authority. [Material assignments](../../../design/appearance-v1/body-candidate-material-assignments.json) · [Export macro](../../../tools/cad/export_body_candidate_mass_ledger.FCMacro) · [Installed ledger](../../../design/appearance-v1/body-candidate-mass-ledger.json).

## MuJoCo ankle linkage fixture

Rebuild the isolated fixed-shank fixture from the candidate axes, neutral crank geometry, rod lengths and foot attachment points.

```powershell
.venv/Scripts/python.exe tools/experiments/verify_ankle_mujoco_linkage.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

The crank hinges drive the two rods through spherical joints at their bases. MuJoCo [site-connect constraints](https://mujoco.readthedocs.io/en/stable/XMLreference.html#equality-connect) close the loops at the foot. All 81 poses from the CAD clearance grid match the saved pin reference within the 0.000001 mm numerical regression tolerance. This tolerance checks coordinate conversion and joint conventions. The 300-step pulse reached 0.107 rad of ankle deflection and a 0.016 mm maximum closure gap with zero warnings. The fixture uses diagnostic inertias, direct torque inputs, zero gravity and no contacts. Whole-body gravity, contact and loaded actuator behavior still require separate checks.

[Generator](../../../tools/experiments/verify_ankle_mujoco_linkage.py) · [MJCF](../../../design/appearance-v1/ankle-mujoco-linkage.xml) · [Validation](../../../design/appearance-v1/ankle-mujoco-linkage-validation.json).

## Bilateral planted registration in MuJoCo

Run after the combined hardware assembly and ankle fixture rebuild.

```powershell
.venv/Scripts/python.exe tools/experiments/verify_bilateral_planted_mujoco.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

This composes both CAD leg chains with the verified ankle loops. Right-side positions are reflected in Y, and rotation axes use the corresponding axial-vector reflection. The floor uses the CAD sole plane. Four collision boxes take their exact dimensions and centers from the checked rectangular CAD pad meshes. Each pose checks pad height against the native CAD clearance report and checks all four rod closures. A separate 0.1 mm downward probe checks that each pad dispatches a floor contact. This model uses diagnostic inertias and performs no dynamics steps. The probe provides no evidence about support forces, grip or stability.

[Verifier](../../../tools/experiments/verify_bilateral_planted_mujoco.py) · [MJCF](../../../design/appearance-v1/bilateral-planted-mujoco.xml) · [Pose results](../../../design/appearance-v1/bilateral-planted-mujoco-validation.json).

## Installed-body gravity and hold check

Run after rebuilding the installed ledger and bilateral registration.

```powershell
.venv/Scripts/python.exe tools/experiments/verify_body_candidate_static_load.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

The gravity model maps all 29 installed ledger groups to MuJoCo bodies and checks the 30.041 kg total. An equilibrium linear program balances gravity against nonnegative vertical pad-corner forces, passive ankle closure reactions and rated actuator torque. The peak demand in the six planted targets is 15.8% of rating, rising to 28.8% in the planted reach. Reaction loads are one feasible allocation and depend on the contact assumptions.

A 1 ms simulation step tests the shallow pose for two seconds with static feedforward and joint feedback. The nominal controller held within 6.7 mm without a push. Separate forward and lateral 10 N pulses lasting 100 ms produced 11.8 and 8.3 mm peak root displacement. No actuator commands saturated in those three runs. Maximum rod closure gap was 1.23 mm. The report retains the failed high-derivative run and the wrist-saturation cases that led to lower wrist gains.

The model uses diagnostic installed-envelope inertia, default MuJoCo contact, and catalog rated torque clamps. The current collision geometry covers the sole pads and floor. Exterior mass, self-contact, measured friction, drive speed and thermal limits, and hardware qualification remain open.

[Producer](../../../tools/experiments/verify_body_candidate_static_load.py) · [MJCF](../../../design/appearance-v1/body-candidate-static-mujoco.xml) · [Validation](../../../design/appearance-v1/body-candidate-static-mujoco-validation.json).

## Exterior registration on the installed model

Run after rebuilding the installed-body gravity model.

```powershell
.venv/Scripts/python.exe tools/experiments/verify_body_candidate_appearance.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
.venv/Scripts/python.exe tools/cad/build_design_review.py
```

All 15 textured reference segments use the same neutral placement as the appearance manifest and follow the corresponding installed link. The verifier compares the source vertex placement against the compiled MuJoCo geoms in eight poses and checks that the installed inertias and torque ranges are identical to the gravity model. The neutral pose shows zero adjacent proper triangle crossings. The planted poses show 124 to 137 crossing triangle pairs across adjacent shells. Triangle pair count localizes design work and does not measure interference volume. The images show open seams and protruding edges around the shoulders, hips and leg joints. The visual overlay adds no physical shells, masses or collisions.

[Appearance model](../../../design/appearance-v1/body-candidate-appearance-mujoco.xml) · [Registration and crossing report](../../../design/appearance-v1/body-candidate-appearance-mujoco-validation.json) · [Image review](../full-appearance-review.html).

## Upper-arm shell walls and mass integration

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_upper_arm_shell_wall.FCMacro *> tmp/upper-arm-shell-wall.log
.venv/Scripts/python.exe tools/experiments/screen_upper_arm_shell_exterior.py
```

After the [collar and split-panel service checks](../mechanics/joint-cover-geometry.md#split-upper-arm-wall) and the [forearm](../mechanics/joint-cover-geometry.md#forearm-shell-walls) [shank](../mechanics/joint-cover-geometry.md#shank-shell-and-ankle-transmission-relief) and [thigh wall rebuilds](../mechanics/joint-cover-geometry.md#thigh-shell-walls), regenerate the installed model with:

```powershell
.venv/Scripts/python.exe tools/experiments/verify_body_candidate_arm_shell.py
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

The first finite walls cleared same-side arm hardware and crossed the reference head or torso in 14 of 20 cases. The saved witness boxes drove two local relief cuts. A trial reflected right wall also failed the native envelope subtraction. The adopted trial derives each wall directly from its own half of the native character envelope, using reflected relief dimensions. Both revised walls pass native containment and clear the same-side arm hardware in 20 sampled poses. Their STL exports report zero proper crossings against the reference torso and head in those poses. This test excludes continuous motion, coplanar contact, containment in a future physical torso shell and clearance margin.

The earlier 32.342 kg simulation revision used the arm panels, collars, forearm, shank and thigh walls. A subsequent 35.785 kg revision added the upper and lower torso, battery hatch, split thigh walls, shank service collars, and the knee bands and shields. The visible eye texture is projected onto the CAD surface for the preview. The render still shows openings at the shoulder and elbow. These exterior meshes carry mass and remain visual-only for contact purposes.

The [BOM reconciliation](../../../design/appearance-v1/body-candidate-bom-reconciliation.json) independently aggregates 340 part records into 29 bodies and checks the whole-body and per-link mass, center of mass, and inertia against compiled MuJoCo. The current 36.247 kg budget includes the integral collars, split forearm and shank walls, ankle pin stacks, split foot panels, skirted elbow caps, split wrist cuffs and pull-off hand shells. Of the total budget, 18.192 kg across 98 parts still uses provisional uniform-envelope mass properties.

The [installed assembly](../../../design/appearance-v1/body_candidate_installed.FCStd) collects the exact selected native solids by BOM ID and tags each with its MuJoCo body, modeled mass and CAD source. The saved document reopens with all 340 parts. The 125 exterior meshes match the MJCF link and mesh assignments and agree with their native CAD bounding coordinates within 0.018 mm. The bounds check verifies size and placement at neutral. Pose clearance and material decisions have separate evidence. The eye display uses the same projected geometry and source texture as the diagnostic twin, sampled per CAD facet with wrapped OBJ texture coordinates.

[Native walls](../../../design/appearance-v1/upper_arm_shell_wall.FCStd) · [First-fit clearance](../../../design/appearance-v1/history/upper-arm-shell-before-relief/upper-arm-shell-exterior-clearance.json) · [Revised clearance](../../../design/appearance-v1/upper-arm-shell-exterior-clearance.json) · [MuJoCo validation](../../../design/appearance-v1/body-candidate-arm-shell-mujoco-validation.json) · [Installed render](../assets/body-candidate-upper-arm-service-panels.png).


## Standing environment with crank motors

The diagnostic runtime starts from a saved planted configuration, including passive ankles and rod ball joints. Direct actions add bounded motor position offsets. The controller recomputes feedforward plus position and velocity feedback each physics step and clips to the configured torque limits. The old ankle PD residual mode remains available for the legacy position-servo model. A 0.025 rad left crank target produced 0.0031 rad of crank motion and −0.0084 rad of passive ankle pitch motion after 0.1 s.

The nominal 24 V sensitivity model uses the catalog rated and no-load output speeds. It allows the rated torque through rated speed and linearly reduces motoring torque to zero at no-load speed. The interpolation and unchanged braking limit are modeling assumptions. Drive latency, thermal limits, regeneration and hardware measurements remain open. The verifier forces both motor directions through the speed range and compares the commanded torque to the expected limit.

The environment held for two seconds under gravity and with separate 10 N forward and lateral forces applied for 0.1 s. Worst root excursion was 15.72 mm and maximum rod closure error was 1.520 mm. The configuration is inspection-only. [Scripted forward-push video](../assets/body-candidate-scripted-push.mp4).

The diagnostic floor now takes precedence when MuJoCo forms floor contacts. Without that setting, the pad coefficient of 1.0 overrode a requested 0.20 in the tested model. All four pad contacts report the requested coefficient in each of the 0.20, 0.50 and 0.90 checks, and all three forward-push rollouts passed. These coefficients are sensitivity cases. [MuJoCo contact parameter rules](https://mujoco.readthedocs.io/en/stable/modeling.html#contact-parameters).

The standing model enables convex hull contact on 57 CAD shell and joint-cover meshes. These hulls contact the ground and can contact shells on the opposite side. All six sampled CAD planted poses clear them. Lowering the root by 15 mm produces floor contacts on all four foot shell panels. Moving the hips and knees to the converging angles produces 22 opposite-side shell pairs and all three expected internal pairs, between opposing hip motor cages and opposing shank motor cases. The six internal collision meshes come from the saved CAD assembly and add zero mass. Only the sole pads touch the ground during normal rollouts. A trial enabling every shell pair produced contacts at the shoulder because the upper torso hull fills the CAD apertures. Same-side pairs, shell-to-torso pairs and other internal hardware contacts still need suitable geometry. [MuJoCo contact filter](https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-geom-contype).

The torso and four upper-arm panels now use 328 massless CoACD hulls for arm-to-torso contact. The torso-only decomposition still reported about 7.4 mm of false penetration at the lower torso when paired with whole upper-arm hulls. FreeCAD measured more than 9 mm clearance between those solids at −85° shoulder pitch. Decomposing both sides of the contact cleared all six planted poses and the saved reach. A deliberate −100° shoulder probe produced 14 hull pairs, and native CAD showed overlap of both left panels with the lower torso at that angle. The sampled push checks pass. Torso-to-leg and same-side limb contacts remain open. [CoACD](https://github.com/SarahWeiii/CoACD) · [MuJoCo convex decomposition](https://mujoco.readthedocs.io/en/stable/computation/index.html#convex-decomposition) · [Failed torso-only trial](../../../design/appearance-v1/history/torso-only-collision-hulls/standing-validation.json).

An optional `horizontal_push` configuration samples at most one horizontal force pulse per episode at a named body’s center of mass. It specifies the probability, force range in newtons, start range and duration in seconds. The episode seed determines start, direction and magnitude. The simulator applies the force on its physics time grid and reports the delivered impulse in newton-seconds. The verifier tests a nominal floor and a seeded 8–10 N, 0.1 s disturbance. Seed 7 produced a 9.55 N force at 0.537 s and 9.21 mm peak root motion. The repeat matched the first run’s metrics exactly.

The verifier also records peak output speed, peak and RMS output torque, and positive and negative mechanical work sampled every 10 ms. The highest sampled AK80-64 speed across the four rollouts was 7.91 rpm. This measures the current standing task only. Walking speed, electrical input and regenerative demand still need separate evidence.

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/export_candidate_knee_shell_meshes.FCMacro *> tmp/export-candidate-knee-shell-meshes.log
& $cad tools/cad/build_elbow_guards.FCMacro *> tmp/build-elbow-guards.log
.venv/Scripts/python.exe tools/engineering/check_elbow_cap_screening.py
& $cad tools/cad/check_elbow_caps_coupled.FCMacro *> tmp/check-elbow-coupled.log
& $cad tools/cad/build_wrist_cuff.FCMacro *> tmp/build-wrist-cuff.log
& $cad tools/cad/check_wrist_cuff_sections.FCMacro *> tmp/check-wrist-cuff-sections.log
& $cad tools/cad/build_hand_shells.FCMacro *> tmp/build-hand-shells.log
.venv/Scripts/python.exe tools/cad/project_eye_artwork_to_torso.py
.venv/Scripts/python.exe tools/experiments/verify_body_candidate_arm_shell.py
.venv/Scripts/python.exe tools/engineering/reconcile_candidate_bill_of_materials.py
.venv/Scripts/python.exe tools/engineering/audit_candidate_actuators.py
& $cad tools/cad/export_critical_leg_collision_meshes.FCMacro *> tmp/export-critical-leg-collision-meshes.log
$env:OMP_NUM_THREADS = '2'
.venv/Scripts/python.exe tools/engineering/export_torso_collision_hulls.py
.venv/Scripts/python.exe tools/experiments/verify_body_candidate_motor_standing.py
.venv/Scripts/python.exe tools/engineering/check_training_authority.py
.venv/Scripts/python.exe tools/experiments/render_candidate_push.py
.venv/Scripts/python.exe tools/cad/export_installed_eye_colors.py
& $cad tools/cad/build_installed_candidate_assembly.FCMacro *> tmp/build-installed-candidate-assembly.log
$gui = Join-Path (Split-Path $cad) freecad.exe
Start-Process -FilePath $gui -ArgumentList ('"' + (Resolve-Path tools/cad/capture_installed_candidate.FCMacro).Path + '"') -WindowStyle Hidden -Wait
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
.venv/Scripts/python.exe tools/cad/build_design_review.py
```

[Diagnostic model and seed](../../../design/appearance-v1/body-candidate-motor-standing.config.json) · [Verification report](../../../design/appearance-v1/body-candidate-motor-standing-validation.json).

### 21 November: physical arm-seat integration

The six-stage run `tmp/character-rebuild-20261121T115452Z/run-report.json` rebuilt the physical pitch attachment, 117-snapshot motion scan, neutral tool/module service check, native CAD captures, dependency audit and HTML. Result REBUILT, audit PASS/zero issues, all twelve MuJoCo appearance PNGs unchanged. The new assembled CAD PNG is also pixel-identical to its preceding complete-character render (Pillow ImageChops difference bounding box is null). Native candidate: 38 single solids. Zero-yaw motion: 0/117 clashing snapshots, 45 moving/53 fixed parts. Service: 0/13 blocked driver reservations, 0/33 blocked module-withdrawal samples. These counts do not establish continuous motion, physical covers/tools, tolerance, strength, preload or dynamic adoption.

Rejected whole-motor offset, pin-tip motion and unslotted-sleeve extraction reports are retained under `tmp/pitch-interface-*-rejection.json`. Source inputs were not edited during the producer that hashed them. The ordered runner records commands, stage durations, report hashes, Python packages and two-thread numerical-library caps; it owns one CAD process at a time.

The follow-up run `tmp/character-rebuild-20261121T120107Z/run-report.json` adds three shoulder sweep angles to the full pitch/elbow grid: 12/351 clashing snapshots, 0/117 in the zero-sweep subset. Do not interpret REBUILT/audit PASS as a geometry pass. Exact failures identify the negative-X fixed output-carrier lug/post; the source appearance remains unchanged. Custom-part ledgers now include 16 positive symmetric CAD inertia estimates; case/rotor mass split remains null. A short failed attempt at CAD inertia extraction was caught by the fresh-report guard (`tmp/character-rebuild-20261121T120050Z`): FreeCAD exposes inertia on the contained Solid, not its Compound wrapper. The corrected producer uses its already-validated single Solid.

The wall/audit/HTML run `tmp/character-rebuild-20261121T120854Z/run-report.json` checks 67 left shoulder parts against 26 finite cover regions, with 102 AABB candidate pairs and zero conflicts in neutral. All twelve prior MuJoCo images remain byte-identical. New carrier routing candidates are planning only, with exact clash diagnostics retained under tmp.

### 21 November: fixed-carrier route and strict visual regression gate

Carrier construction preserves the baseline bearing geometry/frames and proves zero symmetric-volume difference at zero offset. The original missing six retaining taps were caught by this equivalence guard and corrected before variants were screened. PostY−18 cleared boolean collisions but left0.094 mm gap. At−22/−26, the unrelieved lower ring limited clearance to1.987 mm; a short bevel improved only to2.390 mm. Exact closest-point diagnostics are retained in `tmp/carrier-minimum-running-gap.json`. The selected−22 mm post and2 mm radial/8 mm axial taper give3.282619 mm minimum across the complete changed-pair grid. No range reduction or thread-interference exemption was used.

The six-stage descendant run `tmp/character-rebuild-20261121T123617Z/run-report.json` completed motion, service, walls, native review, audit and HTML. It follows the source-checked successful geometry stage of `tmp/character-rebuild-20261121T122817Z`; that earlier full-grid process was deliberately stopped to reduce repeated rigid-state work/resource use, not because observation expired. Its partial log is not full-motion evidence. Failed earlier geometry attempts remain explicit in their run reports and rejection JSONs.

The completed scan covers351 grid samples and31590 changed-pair entries:18954 unique evaluations and12636 reused identical rigid states. The original parent351-grid report supplies unchanged-pair evidence; every parent failure named a replaced carrier. An independent MuJoCo3.17 forward-kinematics check confirms pitch-link invariance across all351 elbow/sweep/pitch states with zero error (`tmp/carrier-rigid-state-cache-check.json`). The minimum-distance search starts from a measured subset distance as an upper bound; AABB lower bounds prune only pairs that cannot improve that minimum. The owned rebuild runner caps inherited affinity at four logical processors (verified mask15) plus two numerical-library threads.

New actual-skin extreme views and a6-second/144-frame video are bound by `motion-extremes-validation.json`; decoded payload verified900x800,24 fps,144 frames,6.0 seconds. The strict mechanics appearance gate verifies twelve unchanged canonical MuJoCo PNG hashes and exact RGB equality of the latest complete-character CAD render against `cad-assembled.png`; it fails on visual regression. These checks do not adopt dynamics or establish physical covers, strength, manufacturing or final artistic acceptance.

### 21 November: complete bilateral assembly

Individual source-bound FreeCAD producers verify the40-part reopened left revision, create67 right-side candidate solids, compare98 actual left/right counterparts, verify351 MuJoCo configurations/2106 frame transforms, and independently test right service/finite walls. Source frame reflection, distal preservation and nominal commercial-unit proper placement all pass; standard RH hardware is retained. Right geometry uses actual native sources rather than assuming a mirrored render is mechanical evidence.

The three-stage run `tmp/character-rebuild-20261121T131055Z/run-report.json` captures the complete bilateral assembly, audits dependencies and rebuilds HTML. The follow-up `tmp/character-rebuild-20261121T131528Z/run-report.json` reopens and reconciles333 installed hardware parts to posed native-source signatures, removes all retired shoulder IDs, checks unchanged exterior buffers, then audits/rebuilds HTML. Both are REBUILT and retain all12 canonical MuJoCo PNGs. The bilateral GUI producer also enforces exact reference RGB image equality. Individual producer logs are `tmp/verify-carrier-assembly.log`, `tmp/build-right-interface.log`, `tmp/check-right-geometry.log`, and `tmp/check-right-service.log`.

The Python kinematic verifier uses the same source-defined351 grid states, but independently evaluates MuJoCo world-to-posed transforms and analytic input-shaft rotations. All2106 left/right frame relations match with zero rotation/translation error. This permits isometry-based reuse of checked self-shoulder hardware collisions; it does not prove asymmetric covers, whole-body contacts, deformation, handling or dynamic feasibility. Right service is independently checked against actual retained whole-assembly obstacles:0/13 blocked drivers,0/33 blocked sampled extractions, zero neutral finite-wall conflicts.

The user confirmed the broader handover target: after design approval, common-embodiment Isaac/MuJoCo export, environments/arenas including ramps/obstacles and Tokyo-style streets, and early balance/basic-motion training with reproducible dev views before taking over. Current-body source/mass/cover qualification remains the active phase.

### 22 November: repeatable CAD geometry interchange

Runs `tmp/character-rebuild-20261122T080720Z/run-report.json` and `tmp/character-rebuild-20261122T081153Z/run-report.json` export and independently read back 333 native hardware parts in 31 SI motion frames. The immutable bundle is `design/character-exterior/exports/cad-embodiment/8ee53ef9781b4e3cc69e3768/`. All 338 output hashes are identical between runs; the saved native archive is byte-identical to the source assembly. All 333 readback checks pass. Six focused coordinate/OBJ tests cover rigid transforms, metre conversion, invalid reflections/scaling and malformed mesh payloads.

The bundle separates hardware rendering from the continuous exterior source. It does not assign fictitious masses or qualify collisions, actuators, physical covers or training. This provides traceable reusable geometry for simulator integration, rather than claiming that a CAD import alone creates a validated robot.

### 22 November: canonical eye sightlines correct the earlier placement screen

`tools/experiments/screen_character_camera_sightlines.py` reads actual installed camera bounds from the immutable export and traces the restored continuous body/eyes. Texture sampling follows the canonical producer's repeat-wrapped +V image convention; the legacy flipped/clamped interpretation is not reused. All 12 current reservation cases fail the all-dark-eye criterion: the forward-facing frusta lie on white eye graphics. This is a failed physical-integration gate, not an appearance change.

The isolated local-normal search checks 450 eye positions on a 5 mm Y/Z grid. Of 227 full-ray graphic passes, 193 also meet the sampled conservative package-front clearance criterion. Selected positions near the middle of each outer black mask pass all 1,372 rays against the full body. Candidate selection explicitly favors the region near |Y|155/Z1090 rather than optimizing a fraction of a millimetre of gap at the brow. Inputs, output diagram and results are hashed in `studies/eye-service/camera-sightline-screen.json`. Native mounting, windows, pupil data, cables and physical servicing remain separate gates. No source surface or adopted camera pose changed.

The cached vendor inspection contains 36 concentric front-barrel cylindrical surfaces at source XY(14.4,12.5) mm. Their common axis is offset from the package centre; the current screen explicitly includes that offset. Both selected placements pass 1,372 full-body/dark-eye rays at each assumed pupil recess of 0/2/4/6 mm behind the vendor's front bound. These assumed depths do not measure the optical entrance pupil. The reusable image sampler has tests distinguishing +V image rows, negative UV wrapping and integer seams; the focused geometry/image/CAD test set passes 12 tests and 6 subtests.

The first GUI capture exposed absent GUI state in a CLI-saved assembly. The capture now restores the original GUI-bearing native archive and installs the independently screened camera shapes. Complete exterior pixels match exactly. An attempted GUI reopen exceeded the 90-second GUI lifetime; geometry reopening was moved to a separate CLI stage. That stage detected one invalid compound after display triangulation despite all 631 constituent solids remaining valid and unchanged vertex/area/volume signatures. `tmp/camera-native-validity-diagnostic.json` retains the diagnosis. The next capture clears display triangulation caches before saving and must pass independent reopening; the failed report is not a release gate pass. All producer failures and bounded process termination remain in their run logs.

Clearing triangulation did not repair the vendor issue. `tmp/camera-compound-diagnostic.json` localizes the invalidity to one nested compound containing 63 valid solids; all leaf solids remain valid. The candidate producer now flattens the original solids and any unowned shells, with exact rounded vertex-inventory preservation, unchanged face count, tight area/volume reconciliation and validity checks. No surface healing or tolerance relaxation is used. Independent GUI-save/readback must still pass before accepting the candidate. The ordered runner now explicitly rejects failed camera geometry, exterior-image or native-readback flags, including FreeCAD's exit-zero-with-macro-exception behavior.

A separate current-layout calculation finds a 272.4 mm conservative minimum distance from either canted camera package bounds to the compute package bounds. The manufacturer's included 200 mm cable cannot span even that lower bound. Actual endpoints/routes, service loops, selected cable and compute/camera interfaces remain unresolved; `tmp/camera-compute-cable-lower-bound.json` retains input hashes and calculations.

Further diagnosis corrects the initial persistence hypothesis: `tmp/camera-copy-diagnostic.json` proves that the saved left camera BRep is valid, while both default and shared-geometry `TopoShape.copy()` results are invalid. `tmp/camera-brep-errors.json` also checks the actual saved shape directly and records no basic BRep errors. The read-only verifier had introduced this copying step; it now retains and validates actual loaded shapes directly. Its saved surface-mesh and exterior-buffer checks remain in place. Hierarchy normalization and separation of the vendor's zero-solid surface are retained as explicit representation choices, not proof that the original native file was corrupt. Earlier failed copied-shape reports remain diagnostic history and must not be presented as hardware failures or successful gates.

Keeping raw shapes and documents alive did not eliminate the detailed vendor comparison failures, so the copy diagnostic does not establish the sole cause. That FreeCAD/vendor-BRep behavior remains unresolved. The purchased-camera representation now separates three authorities: manufacturer package dimensions for native fit envelopes, the complete original supplier geometry as a visual mesh (0.05 mm tessellation setting), and sourced unit mass for eventual dynamics. This is also necessary because the simplified PCB thickness differs from the manufacturer's drawing. The full vendor STEP remains available unchanged. No supplier PCB internal is treated as a robot structural part or density-derived mass. Native unit envelopes and full visual-reference meshes must independently pass save/reopen and source-bound checks; the failed dense-BRep trials are retained rather than relabeled as successful.

The final ordered run `tmp/character-rebuild-20261122T091408Z/run-report.json` is REBUILT. Native package fit, exterior-image equality and independent assembly readback all pass. Readback covers 334 saved BRep shapes, two complete supplier visual meshes (zero coordinate difference on native round trip), and unchanged exterior buffers. All 12 prior canonical MuJoCo images remain unchanged. The dependency audit reports 177 artifacts and zero stale/missing bindings. This audit proves freshness, not physical release. Two automatically generated CAD backup files were moved out of the study folder into `tmp/character-camera-backups/` after all owned CAD processes exited.


### 28 November: real exterior curvature candidates, not shading-only smoothing

User-observed faceting was confirmed in the source geometry; the legacy smooth-CAD tool changes display normals only. Three reproducible geometry studies now live under `design/character-exterior/studies/surface-refinement/`, with a decision record in its README. Each includes source/output hashes, compiled MuJoCo XML, unchanged-dynamics checks and eight paired views. Full-body subdivision was rejected after visual inspection of cream-band distortion. Upper-body displacement with full-body tessellation was also rejected after shading regressions. Local upper-body refinement retains lower source faces and improves the inspected head/biceps curves, but cuff rippling and nonconforming transition topology remain. It is unadopted: no native CAD replacement, physical shell, clearance or mass qualification is claimed. First-level vertex movement reaches 15.0545 mm, so existing fit reports cannot qualify this changed exterior. Original accepted geometry remains unchanged; no training ran. See the study README for exact commands, limits and next gates.


### 28 November: explicit whole-body finish gate, native curvature candidate and regional audit

The user strengthened the durable goal: premium licensed character-product finish across the whole body; earlier approved renders do not excuse faceting. The region-based upper-body candidate protects cream forearms with explicit motion-link regions and geodesic fades. Run `tmp/character-rebuild-20261128T064200Z/` rebuilt the refinement, native export and two saved native assemblies, preserving 389 retained BRep objects and all prior supplier meshes/placements and other texture buffers. Independent saved-native/compiled skin errors are 0.00021103 mm arms-down and 0.00022142 mm bent; eight silhouette checks pass their 98% screen. CAD shading remains uneven: geometry registration is not finish approval.

A newer simulation-only whole-body successor includes hands and feet, preserves cream bands and conforms edge splits across UV charts. Nine geometric invariant tests pass. The 38,898-triangle successor has rounder inspected fingers and claws; palms/finger roots, band rims, white/brown boundaries and ankle transitions remain unfinished. First-level edge-midpoint displacement reaches 23.2224 mm, so prior fit/mass reports cannot qualify it. Forty-two paired regional views cover 14 regions and three poses; coverage is not artistic acceptance. The native candidate and newer simulation-only successor are clearly distinguished in the existing HTML review. No accepted source surface or adopted dynamics changed; no training ran. Reproduction commands and limitations are consolidated in the surface-refinement README.


### 28 November: whole-body successor now in matched native CAD

Run `tmp/character-rebuild-20261128T065740Z/` rebuilt both the upper-body control and whole-body successor through exports, two native saves/readbacks each, and independent saved-CAD/compiled-skin checks. The whole-body successor now exists in CAD and MuJoCo, including smoother hands and feet. Maximum saved-native registration error is 0.00021104 mm; all eight outlines pass, minimum 98.2478%. Retained 389 BRep objects and supplier meshes/placements remain unchanged. Native shading, palms/finger roots, band rims, ankle junctions and material boundaries remain open; no adoption or training claim.

Discrete edge audit: source 140 boundary edges, old local upper-body candidate 876, conforming whole-body successor 140; all have zero detected nonmanifold/winding/degenerate-triangle failures. None is a closed shell. The audit does not establish arbitrary T-junction absence or self-intersection freedom. A reproducible cross-section study finds 22 near-circular rings per leg, maximum fit residual 0.4622 mm, providing source-derived dimensions for the next smooth-band design. Both scripts and reports are under the existing surface-refinement study; no manufacturing dimensions adopted.


### 28 November: source-measured curved lower-leg bands

`measure_character_band_sections.py` measures 22 near-circular sections per leg. `study_smooth_band_profiles.py` uses those circles and shape-preserving axial interpolation to generate a 51,330-triangle simulation-only trial on the whole-body successor. Original vertices and overall bounds stay unchanged; inserted points move by up to 5.0716 mm in the first level and 3.6429 mm in the second. Inspected close-up shows rounder band circumference and rims. The trial retains 140 discrete boundary edges with zero detected nonmanifold edges, inconsistent winding or degenerate triangles; no solid/self-intersection certification follows. It is not yet the native CAD candidate, not a qualified flexible bellows, and does not change adopted mass or authorize training. Upper-leg and forearm bands remain separate work. Paired regional views and the existing HTML review identify the trial clearly.

Final publication run `tmp/character-rebuild-20261201T053954Z/` is REBUILT.
The 307-record dependency audit passes with zero issues. The saved HTML check
(`tmp/hand-review-html-link-check.json`) finds 436 existing local targets,
unique IDs, valid same-page anchors and the hand chapter. This is reference
integrity, not browser layout or artistic acceptance. No CAD CLI or FFmpeg
worker remains; the user-controlled FreeCAD window is retained. The complete
original goal remains active, with physical covers and functional-hand work
unfinished and training unauthorized.

Finite-cover publication check: `tmp/character-rebuild-20261201T063214Z/`
completed audit and HTML generation. All 313 dependency records pass with zero
issues. The saved HTML check finds 448 existing local targets, valid same-page
anchors and unique IDs (`tmp/hand-review-html-link-check.json`). The focused
suite passes 32 tests and seven subtests; Ruff passes all changed producers,
helpers and the numerical test. One automatic CAD backup was retained under
`tmp/hand-cad-backups/20261201-finite-covers/`, with a hash-bearing move receipt.
No CAD CLI worker remains; the user's original FreeCAD window is left alone.
These checks do not establish browser layout, premium finish or hardware
readiness. Neighboring-finger closure, physical joint transitions, attachment,
servicing, mass adoption and the full original body goal remain unfinished.

Closure publication run `tmp/character-rebuild-20261201T173024Z/` is REBUILT.
The 316-record dependency audit passes with zero issues. The saved HTML check
finds 454 existing local references, unique IDs and valid same-page anchors
(`tmp/hand-review-html-link-check.json`). Ruff passes the three new producers,
review helper and runner. Native and rendered evidence remains geometrical:
five revised poses clear represented parts but root covers still cross the
source palm exterior. No physical palm, driven closure, support or training
qualification is claimed. All owned CAD CLI workers exited; the user's
original FreeCAD GUI remains open.


### 12 December — internal spine reroute after successful medial access

The smaller native medial access cut (`medial-access-v3-end-minus5`) succeeds
without changing outward material or the 361 retained fit samples per side.
Its original-hardware static screen records 266/268 requested 3 mm gaps and no
positive overlap in all 268 pairs. The remaining source spines have approximately
1.29 mm witness gaps. The wider-margin trial is not selected: one fitted sample
per side is removed and the cut is spatially above the spine witness.

Commands (workspace root; do not overwrite existing evidence):

```powershell
.venv/Scripts/python.exe tools/experiments/prepare_spine_transition.py
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/build_spine_transition.FCMacro
.venv/Scripts/python.exe tools/experiments/freeze_evidence_report.py --report tmp/shoulder-cap-native/spine-transition-390-v1/native-report.json --output tmp/shoulder-cap-native/spine-transition-390-v1/frozen-native-report.json
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_threshold_rotation_controls.FCMacro
.venv/Scripts/python.exe tools/experiments/prepare_core_arm_motion.py --config design/character-exterior/studies/surface-refinement/smooth-upper-arms/shoulder-access-source-motion-v1.json
$env:POKEBOT_CORE_ARM_MOTION_DIRECTORY='tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/source-axes-core-motion-v1'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_core_arm_motion.FCMacro
```

Both spine candidates pass strict native validity and saved readback. Their
protected root and distal regions have zero native material symmetric difference;
all other 133 inventoried parts are checked against both added and removed
material, with no changed contacts. Each new spine certifies the unchanged 3 mm
shell gap. The nominal added bare aluminium mass is 0.006804 kg per side from
uniform density 2700 kg/m³, unadopted and not a physical measurement. The result
is a local static geometry candidate, not strength, service, motion or dynamics
qualification. Nine dedicated threshold-rotation controls pass. The full
source-axis cap/core diagnostic retains the original pitch/yaw rectangle and
3 mm requirement; no result is claimed while running.

The full static replacement check uses explicit source identity replacement,
rejects a simultaneous undeclared relocation, and rejects replacements outside
the original 134-part inventory:

```powershell
$env:POKEBOT_CAP_HARDWARE_DIRECTORY='tmp/shoulder-cap-native/spine-transition-390-v1/complete-static-gap-v1'
$env:POKEBOT_CAP_HARDWARE_NATIVE_REPORT='tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/frozen-native-report.json'
$env:POKEBOT_CAP_HARDWARE_GAP_MM='3'
$env:POKEBOT_CAP_HARDWARE_REPLACEMENTS='tmp/shoulder-cap-native/spine-transition-390-v1/frozen-native-report.json'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_native_shoulder_hardware_fit.FCMacro
```

Each producer records source hashes; frozen evidence snapshots preserve source
bytes. Headless workers use BelowNormal priority and one CPU affinity. No GUI
input, full-body approval or training was performed in this work segment.


#### Terminal shoulder-integration results and continuation

The full replacement run completed error-free: all 268 native 3 mm static gaps
certify across the original 134-part inventory. The terminal report is frozen
at `spine-transition-390-v1/complete-static-gap-v1/frozen-report.json`.
Original-axis continuous cap/core motion fails near −97.03125° / −21.875°:
31.3218/29.6638 mm³ left/right overlap. Additional corners reproduce raised-arm
collisions into the outward cap half. The alternative recentred pivot clears
its tested raised-arm corners but fails lower-range gaps (some witness upper
bounds below 1 mm). Neither pivot alternative is adopted.

`extend_core_shoulder_ports.FCMacro` applies the explicit v4 configuration:
port starts move from |Y|=235 to 230 mm, radius remains 200 mm. Strict native
solid/readback, cutter containment, unchanged Boolean-base ownership and all
65 optical/service-part protection/readback checks pass. Subsequent full motion
retains the requested rectangle and 3 mm gap; it is running separately.

`export_spine_transition_review.FCMacro` and
`render_spine_transition_review.py` provide actual native mesh inspections and
six native/compiled registrations. V1 included both sides and was archived
before the correction. V2 hides the opposite side for unambiguous inspection.
All nine v2 and ten source-axis character images were inspected. Coincident
comparison depth fighting, black root slots and surface bands are recorded.
The immutable 25-output `smooth-upper-arms/caps-integration-v1` publication
preserves actual static success, failed motion and native geometry together.

`prepare_shoulder_hardware_ownership.py` initially rejected the older lower-
carrier volume: the review contains the later routed candidate. The original
capture and routed-carrier report establish that provenance; no geometry was
changed to force a match. All 134 declarations resolve, and
`check_shoulder_hardware_ownership.FCMacro` independently reproduces all 134
native source-pose signatures. Twenty input-shaft parts have spin phases absent
from the appearance model; swept phase envelopes remain required. No structural,
whole-body motion, new adopted mass or training qualification is claimed.


#### Local runtime boundary and review checks

Windows video-controller enumeration on 12 December lists only Intel Arc;
its command and JSON are recorded under `tmp/body-readiness/environment-2026-12-12/`.
The [primary Isaac Sim 6.0.1 requirements](https://docs.isaacsim.omniverse.nvidia.com/6.0.1/installation/requirements.html)
list an NVIDIA RTX workstation baseline. Supported Isaac runtime import and
articulation therefore need a compatible external host; no cloud resource was
accessed or purchased and no compatibility-checker/runtime success is claimed.
This does not block CAD, MuJoCo, packaging or other body work.

The rebuilt HTML has 784 local src/href references and zero missing targets;
browser layout was not inspected. Six new FreeCAD macros pass syntax checks,
and the new/changed Python producers and HTML helpers pass Ruff. The artifact
registry contains 379 records; the builder audits its evidence before replacing
the HTML. Scope and all twelve readiness requirements remain incomplete.


#### Native editable spine history

`build_parametric_spine_transition.FCMacro` now produces the separate v6
native-history reconstruction. Native source cuts and an editable Part::Wedge
are joined by two sequential Part::Fuse objects, then an App::Link supplies the
world placement. Both strict-valid solids match the previously checked native
shape signatures. A 390→389 mm station edit increases each volume by about
252 mm³; reset restores the reference signature. Saved native expressions
recompute correctly after reopening. The saved file retains nominal 390 mm.
This is reconstruction evidence, not a new static/motion or structural pass.

Trials v1–v5 are preserved, including failed strict-BOP bulk fusions. Component
checks isolated valid individual solids but an invalid bulk-fused result;
sequential fusion matches the original successful construction order and passes.
No tolerance inflation or validity waiver was used. The v6 report is frozen;
its optional native history has not replaced the immutable integration-v1 files.


#### 13 December continuation

The exact v4 continuous-motion worker remains live (PID 25232, tool session
80877), BelowNormal on one CPU affinity. At 12:03 local, CPU time is about
1,455 seconds although the start time is the previous evening. Wall time is
not counted as continuous computation; no per-arm result has yet been written.
Revalidate this handle before continuing. Do not restart on observation timeout.
Current readiness remains unproven and training is unauthorized.


### 13 December — hand nut servicing, native geometry and visual review

The shoulder-domain worker (tool session 80877 / PID 25232) remains live and is
not restarted on polling timeouts. Work proceeds independently on actual hand
service geometry. Native input/output hashes preserve source retention r06.

Nut-floor v1 fails connected-solid validation (three carrier solids); v2 joins
properly but intersects the carrier and has insufficient boundary reservations.
Both reports are frozen before producer/configuration edits. V3 uses the actual
outer-branch direction, 6 mm anchor spacing, a short sourced M2×4 screw,
underside seat relief and explicit axial nut pockets. This changes carrier
material and requires renewed structural qualification; it is not an overlap
exclusion. Only actual nominal screw-thread engagement is reserved in pair
comparisons, and positive engagement is required.

Accu SIK-M2-4-A4 primary page and PDF were checked on 13 December. Source facts:
M2×0.4, 4 mm overall length, 3.8 mm maximum head diameter, 1.2 mm countersunk
height, 90-degree nominal angle, PH0 drive, A4 material and 14 g per 100 units.
Cached PDF and fact/hash record are under `assets/vendor/hand-carrier-fasteners/`.
The PH0 recess is not invented; the CAD screw is a filled outer envelope. The
manufacturer-dimension source is not a stock quote or Chinese sourcing claim.

Commands (fresh output targets only; historical evidence is not overwritten):

```powershell
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/build_hand_nut_retainer.FCMacro
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_hand_nut_retainer_service.FCMacro
.venv/Scripts/python.exe tools/experiments/render_hand_nut_retainer.py --output-directory tmp/hand-nut-retainer/v3/service-review-v1 --service-animation
.venv/Scripts/python.exe tools/experiments/publish_hand_nut_retainer.py
.venv/Scripts/python.exe tools/cad/build_design_review.py
```

V3 passes 46 native readbacks, 210 neutral and 390 other saved-pose comparisons,
30 specified full-turn envelope comparisons, 82 exact nominal ring-shaped nut
sweeps and 86 constant-footprint floor-sweep bounds. Plate extraction removes
its M2 screw first while retaining the central M3 clamp. Nut replacement then
also removes the clamp and floor. The open-fixture service endpoint has 44
readbacks. These checks exclude real screw rotation, technician/tool access,
cover removal, fits, wires/tendons, complete hand motion and six-degree capture.

The 3 s / 60-frame H.264 service clip uses zero physics steps and is prescribed,
not learned. Its moving floor matches the saved native endpoint within
0.000062 mm. All four corrected fixture views and video start/middle/end were
inspected. Earlier framing crops were archived and corrected. Gold/blue are
internal diagnostic colours, not changes to the character palette.

An exact original-carrier baseline check finds 3.0951/2.9666 mm³ overlap over
the 0–5 mm nominal nut-ring sweeps and 0.3335/0.3295 mm³ after 0.2 mm downward
moves. This corrects the initial assumption of no axial stop: original material
already blocks downward travel, but no deliberate removal path had been shown.
The frozen baseline source/script is preserved in the evidence store. The new
candidate is valuable for deliberate removable retention and checked extraction,
not evidence that the old nuts freely fell out. Full capture remains unqualified.

Publication review-v2 has 18 outputs and freezes the old carrier mass authority
as well as geometry/service sources. The initial unregistered review was frozen
before tightening this provenance and is retained as history. Left-fixture delta
is approximately +1.3 g; replacing the old carrier is accounted as a delta,
never added twice. The selected native document is still only a left-hand local
candidate; no whole-body, right-hand, physical mass or training adoption occurs.


### 13 December — shoulder/elbow connector integration and independent motion rerun

The v4 full-domain left certificate disproves 3 mm clearance at
pitch −99.814453125° / yaw +5.6640625° with a 2.849841757 mm upper-bound witness.
The right-side run was deliberately terminated after this proved failure,
not because of an observation timeout. The partial checkpoint, exact source
bytes and controller termination receipt are retained. A separate completed
native probe reproduces the failure.

V5 enlarges the two native cylindrical ports from R200 to R205 at unchanged
|Y|=230..601 mm. Solid/readback and 65 protected-component checks pass.
Eleven explicit regression poses pass without narrowing the full range.
Thirteen monotone whole-cell reuse controls pass, but the real saved-core
pair fails the strict base-BRep identity guard. The reuse production trial is
frozen as incomplete with an exception. It supplies no passing motion proof.
A separate full-domain run uses no inherited cells.

```powershell
$env:POKEBOT_CORE_PORT_CONFIG='design/character-exterior/studies/surface-refinement/smooth-torso/shoulder-ports-recentred-v5.json'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/extend_core_shoulder_ports.FCMacro
.venv/Scripts/python.exe tools/experiments/prepare_core_arm_motion.py --config design/character-exterior/studies/surface-refinement/smooth-upper-arms/shoulder-access-recentred-core-v5-motion-v1.json
$env:POKEBOT_CORE_ARM_PROBE_CONFIG='design/character-exterior/studies/surface-refinement/smooth-upper-arms/core-v5-regression-probe-v1.json'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/probe_core_arm_motion.FCMacro
$env:POKEBOT_CORE_ARM_MOTION_DIRECTORY='tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/recentred-core-v5-motion-v1'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_core_arm_motion.FCMacro
```

The 6,700-pair retained-elbow diagnostic finds two lost contacts and eight
introduced intersections for a whole translated shoulder module. New native
spines retain the moved root and original fixed distal ends. Local integration
passes 100 elbow comparisons, 266 other-shoulder comparisons and four cap-gap
certificates; this does not qualify all 134 hardware running gaps. Eighteen
bilateral diagnostic images were directly inspected. Source-preservation v1
used an incorrect complement of finite trim boxes for its test; this failed
checkpoint is frozen. V2 uses explicit full-width common slabs and obtains
zero source-region symmetric differences. No geometry tolerance is relaxed.

```powershell
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_shoulder_distal_connections.FCMacro
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/build_relocated_shoulder_spines.FCMacro
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_relocated_spine_integration.FCMacro
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/export_relocated_spine_mass.FCMacro
.venv/Scripts/python.exe tools/experiments/render_native_component_comparison.py --export-report tmp/shoulder-cap-native/relocated-spines-v2/integration-v1/frozen-report.json --context-report tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/frozen-native-report.json --output-directory tmp/shoulder-cap-native/relocated-spines-v2/inspection-right-v1 --side right --caption 'Red: rejected translated spine. Silver: corrected connector. Brown: actual shell. Static CAD geometry.'
```

Commands describe current producer defaults; immutable receipts preserve exact
older producer/config bytes for every frozen trial. The source/native link can
wrap a single Solid in a Compound: the first mass export incorrectly asked the
Compound for MatrixOfInertia and wrote no mass ledger. Its script/logs are
frozen. The corrected exporter requires exactly one valid closed constituent
Solid and verifies COM-centred inertia units against an analytic 10×20×30 mm
box. Conditional combined replacement delta is −0.0148195113 kg at the nominal
2700 kg/m³ density. No whole-body BOM/dynamics adoption is made.


### 14 December — completed static integration, frozen publication and durable motion checkpoints

The extended screen completes all 268 declared 3 mm shoulder hardware/cap gaps.
The retained-body screen completes 26,398 pairs (134 moved/replaced components
against 197 retained visible PartID components), with no new intersections or
lost original contacts. This is standing geometry only and omits PartID-less
components, tolerances, wiring, loads and moving-hardware envelopes.

The original integration screen compared each new spine against the original
translated opposite spine. A separate native reconciliation replaces precisely
two directed comparisons with the actual revised pair; complete native AABBs
certify a 563.088092 mm lower separation. The other 264 comparisons retain
identical source-bound geometry. The final published static-integration report
includes this reconciliation rather than silently assuming bilateral symmetry.

```powershell
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/reconcile_relocated_spine_pair.FCMacro
.venv/Scripts/python.exe tools/experiments/publish_relocated_spines.py
.venv/Scripts/python.exe tools/cad/build_design_review.py
```

The frozen 30-output publication is under
`surface-refinement/smooth-upper-arms/relocated-spines-v1/`. Registry artifact
`relocated-shoulder-retained-elbow-spines-v1` brings the total to 381; the HTML
builder's complete dependency audit passes. A separate href/src/poster audit
checks 816 existing local targets with zero missing. Native CAD, both bilateral
inspection sets, conditional mass/COM/inertia and manufacturing-route caveats
are included; this is not a complete body or motion qualification.

After the interruption, no old v1 R205 motion process or report survives.
Its controller receipt records unknown termination and no engineering result.
No restart is justified by a mere observation timeout. The actual process
absence justified a fresh v3 run. The native domain routine now optionally
emits full-domain query/leaf checkpoints; unvisited cells remain unresolved.
Eight observer/interruption/budget controls pass, including identical results
with and without an observer and disjoint complete coverage at every emitted
checkpoint. The twelve original and nine threshold geometric controls also
pass against the changed producer. Original source bytes were frozen first.

```powershell
$env:POKEBOT_ROTATION_CONTROLS_DIRECTORY='tmp/complete-body-core-interfaces/rotation-controls-v4'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_rotational_domain_controls.FCMacro
$env:POKEBOT_THRESHOLD_ROTATION_CONTROLS_DIRECTORY='tmp/shoulder-cap-native/threshold-rotation-controls-v2'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_threshold_rotation_controls.FCMacro
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_rotation_checkpoint_controls.FCMacro
.venv/Scripts/python.exe tools/experiments/prepare_core_arm_motion.py --config design/character-exterior/studies/surface-refinement/smooth-upper-arms/shoulder-access-recentred-core-v5-motion-v3.json
$env:POKEBOT_CORE_ARM_MOTION_DIRECTORY='tmp/shoulder-cap-native/v2/medial-access-v3-end-minus5/recentred-core-v5-motion-v3'
& "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe" tools/cad/check_core_arm_motion.FCMacro
```

The active run uses a hidden native worker with BelowNormal priority, CPU
mask 2, persistent stdout/stderr, controller PID and atomic engineering report.
A controller RUNNING label is not a substitute for a live process. Initial
checkpoint observation confirms full requested ranges and explicitly unresolved
pending cells; neither snapshots nor partial coverage authorize training.

The cap normal-export diagnostic rejects one triangle near a collapsed cap
apex. No bad triangle is deleted or sign/tolerance check relaxed. A copied,
cache-cleaned 0.01 mm native tessellation passes the complete left-cover winding
diagnostic. Surface.parameter sometimes yields an approximate UV with about
0.256 mm projection residual although an independent native point-to-face
query returns near-zero distance and a different face UV. The new verified
normal wrapper recovers such UVs through native closest-face queries and
rechecks projection and all triangle/normal alignments. It changes only display
normals on the fresh native mesh, not its positions/indices or saved CAD solid.
Four independent primitive controls pass: translated sphere, hard box edges,
inner cylinder wall and a rotated/translated cylinder (normal-vector errors
below 3e-15). The actual bilateral cap export remains pending until its report
and rendered views are inspected. Root gaps and placeholder mixed skin remain
separate appearance defects; no full-body visual approval is claimed.
