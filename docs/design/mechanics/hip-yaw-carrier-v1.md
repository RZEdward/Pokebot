# Hip yaw carrier study V1

This is a separate packaging study based on the current R2 service-repack assembly. It adds a stationary yaw-bearing carrier, a removable AK80 rear restraint, a yaw shaft/hub, and split roll-yoke end interfaces. The native result is `design/appearance-v1/hip-yaw-carrier-v1.FCStd`; the build inputs, geometric checks, and known gaps are recorded in `design/appearance-v1/hip-yaw-carrier-v1-validation.json`.

## Proposed stack and load path

At each hip, the yaw axis passes through `(X=0, Y=±120, Z=840)`. The yaw motor output face is at Z=969, with its rear face at Z=1031. One complete purchased THK RU42 bearing per side occupies Z=948–960. Its inner and outer race envelopes are shown as two disjoint regions inside a single CAD bearing proxy; rollers, preload, and internal geometry are omitted. The catalogue lists an outer-ring envelope Ø70/Ø47 × 12 mm, inner-ring envelope Ø36/Ø20 × 12 mm, 6 × M3 holes on a 28 mm PCD for the inner ring, and 6 × Ø3.4 holes on a 57 mm PCD with Ø6.5 × 3.3 mm counterbores for the outer ring. Catalog mass and basic load ratings are copied into the machine-readable study spec; these facts do not select or qualify the bearing.

The stationary support prototype has an 8 mm annular seat plate with a Ø47 mm center opening and Ø74 mm outer envelope, four radial spokes for stator-post support, and a separate arm fused to the R2 pelvis bridge. Six Ø2.5 mm blind pilot holes under the RU42 outer-ring pattern provide a proposed 6 mm M3 engagement; threads are not modeled. Both bearing seats and all stator posts are fused into one shared replacement bridge feature, so the R2 bridge is replaced once rather than duplicated in the CAD assembly. Four 8 mm square posts sit at a 57 mm radial offset around the AK80 case; a removable 8 mm rear cap uses the AK80 case mounting pattern and four post fasteners. The post inner envelope is nominally 53 mm radius around a 49 mm radius motor case, leaving a 4 mm geometric gap. This arrangement permits a proposed upward motor cartridge extraction after removing the cap, yoke clamp, and hub-to-bearing fasteners. The screw threads, actual tool access, wiring, connectors, shell panel, and thermal paths remain unverified.

The rotating prototype has a plain 19.8 mm OD / 8 mm ID shaft, a 45 mm diameter adapter plate between the RU42 inner ring and motor output face, and a split yoke with Ø36/Ø20 mm roll-axis end bosses centered at X=±45 mm, Z=840 mm. The ±45 mm bearing centers put the negative-X boss just beyond the R2 roll-motor output face; the static CAD run checks that gap. Six Ø2.5 mm blind pilot holes at 28 mm PCD and 30° phase are a proposed 8.5 mm M3 engagement into the hub plate; threads are not modeled. The plate also has the AK80 M4 output pattern and 7.5 mm by 4 mm underside pockets for those screw heads. The yoke has two Ø36/Ø20.2 mm split-collar halves joined by two transverse bolt placeholders. Release the seam bolts and separate the yoke halves sideways before pulling the plain shaft through the intact bearing's 20 mm bore. The two yoke webs avoid the central pitch-axis placeholder corridor by running above its recorded keep-out. The shaft ends at Z=852; the yoke bearing centers sit at Z=840. This deliberately leaves the actual pitch shaft, nested bearing, rotor, thigh, and their connection unresolved. It is therefore a candidate arrangement for further mechanism work, not a complete three-axis hip.

The intended load path is:

1. AK80 rotor face → bolted hub plate → inner bearing ring and yaw shaft.
2. Yaw shaft → split roll-yoke webs → roll-axis end interfaces.
3. Leg reaction → yoke → yaw bearing outer ring → carrier plate and bridge.
4. AK80 stator reaction → rear cap and side posts → carrier plate and bridge.

The study represents these interfaces geometrically, but not fasteners, preload, threads, bearing rolling elements, or validated structural connections. The fused plate/bridge geometry is a visualized force-path hypothesis, not evidence of a rigid or manufacturable joint.

## Service proposal

With the exterior service panel and wiring removed, disconnect the motor harness and remove the rear cap. Release the two transverse yoke seam bolts and separate the yoke halves sideways; first release the roll-bearing/end retention that is not yet modeled. Then remove the six hub-to-inner-ring fasteners from below, leaving the complete purchased bearing and its outer carrier installed. Lift the motor, output hub, and plain shaft together along +Z through the bearing's nominal 20 mm bore. On the bench, separate the motor from its adapter plate by undoing the six output-face M4 screws. This is a service hypothesis: the shaft has only 0.1 mm nominal radial envelope clearance, and the under-hip tool path and cable access have not been checked. Releasing or replacing the bearing would also require access to the six outer-ring fasteners and their retention; the study does not show nuts, inserts, wrench clearances, or a shell access path. A real service review must include tool sweeps, connector bend radius, and shell removal.

## Open design decisions

- RU42 is still only an envelope candidate. Obtain the exact configured drawing, fit/clearance, preload, lubrication and life conditions; calculate load cases from measured robot mass and foot contact geometry.
- Design and verify a bearing retention arrangement and hub fasteners. RU42 holes and AK80 output holes share nominal 28 mm PCDs with a 30° phase difference. The adapter plate shows both hole groups and head pockets but no selected hardware or engagement.
- Confirm AK80 rear-case thread depth and revisions. Vendor drawing and STEP hole depths differ in the source evidence.
- Validate the 108 mm long shaft for torsion, bending, deflection, fatigue, manufacturing tolerances and assembly. The 19.8/20 mm diametral pairing is not a recommended fit.
- Replace the Ø36/Ø20 roll-yoke end placeholders with a sourced bearing and retained shaft design; model the actual pitch shaft through the concurrent-axis center.
- Run continuous motion, service-tool, cable, exterior-skin, impact and full-body checks after the pitch stage, thigh and shells are represented.

## Provenance and status

RU42 catalog source: [THK cross-roller-ring catalog](https://tech.thk.com/ct/products/pdf/tc_a18_020.pdf). The current source evidence and interpretation are in `design/appearance-v1/output-bearing-options.json`. AK80 primary evidence is in `design/appearance-v1/ak80-engineering-evidence.json` and is derived from the vendor drawing and STEP recorded there.

The validation report hashes the R2 native source, R2 validation report, R2 spec, motor STEP, bearing evidence, macro, and geometry helper. The study does not change the master assembly and has no authority for training, robot total mass, bearing selection, or supplier release. A zero-intersection or positive envelope margin in this study only establishes the tested CAD geometry under the recorded static pose.

The current headless FreeCAD run completed with 11 added CAD features, including one shared bridge replacement, two complete-bearing proxies, and separate motor/shaft and split-yoke halves. The native B-rep check found zero pairwise unintended volume intersections. All added components passed the positive-interior-point check against the reference envelope; the smallest boundary gap was 56.257 mm. The source AK80 yaw-case bounds were Z=969.05–1030.95 mm, within 0.05 mm of the nominal output and rear planes. This run is a static package/layout check only; the large shell clearance does not validate structural capacity, joint motion, or service access.
