# Hip roll/pitch interface candidate V1

**Status: proposed layout only.** The saved yaw-carrier V1 is not a complete
hip. Its 20 mm yaw shaft, split clamp at Z 852–860, and Ø36 × 12.4 mm end
bosses are illustrative placeholders. They do not support an articulated thigh:
there is no selected roll bearing, pitch output shaft, bearing carrier, thigh
root, or qualified fastener path. This note defines a replacement candidate for
those interfaces while preserving the yaw-carrier V1 and R3 source files.

## Joint graph and moving groups

Each side uses concurrent yaw, roll, and pitch axes through the hip pivot
`(0, ±120, 840) mm`. The yaw stage is pelvis-fixed. Its output hub and elevated
split clamp rotate the roll-support yoke about Z. Two external bearing stations
on X trunnions support the roll stage; the AK80 roll motor stator stays fixed to
the yaw stage, and its rotor drives the negative-X trunnion. The pitch motor
stator and pitch-bearing carrier are attached to the roll stage. The thigh is
driven by a pitch shaft through a bearing pair on the Y axis.

The current service-layout candidate puts the yaw casing center 160 mm above
the pivot, roll casing 90 mm along −X, and pitch casing 75 mm inward along Y.
The two outward roll motors remain on the same X-axis line as the pivot, so the
9 mm outward shift proposed here changes packaging, not the joint axis. For the
left pitch motor, the output face is Y=75.95 mm and the pitch support center is
Y=120 mm; the 44.05 mm shaft span is an intentional bridge between motor and
support. The right side mirrors this arrangement. These datums come from the
current service-layout spec and vendor motor envelope; they are not proof that
all links, skin, cables, and service tools clear.

## Load path and interface proposal

The external leg load must bypass the AK80's internal output bearings:

`thigh root → pitch shaft/inner races → complete matched pitch-bearing pair →
pitch carrier → two roll trunnions → complete matched roll-bearing pairs →
yaw-stage yoke → yaw shaft and complete yaw bearing → pelvis bridge`.

The motor stators need independent anti-rotation restraints. The roll AK80
uses a removable rear cap, four cage rails, and the yaw-stage yoke's outer
support plate. The pitch AK80 uses a removable rear cap, a narrow annular
restraint at its output face, four cage rails, and four short tie lugs connected
to the pitch carrier. The four 6 × 6 mm cage rails and four front tie lugs sit
on diagonal XZ axes at 60°, 120°, 240°, and 300°. This moves them away from
the roll-bearing cartridges at the shared pivot. A wide annular support plate
at the carrier is omitted because it would occupy their space. The motor-front
ring stays at the actual motor face, inboard of the roll cartridges.
Output torque crosses the motor face through its six-M4 PCD28 interface into a
hub/shaft. The motor case must not be represented as a structural bearing
support.

The screening geometry uses one complete JTEKT/Koyo 7204BDB back-to-back
matched pair at each of the two roll stations and one complete pair at the
pitch output. Catalog facts are 20 mm bore, 47 mm outside diameter, 28 mm
physical pair width, and 42.9 mm load-center spread. The latter is not the
pair's physical width. These are candidate purchased units, not selected
bearings or allowable loads. Catalog basic ratings do not replace a load/life
calculation for the robot.

The roll motor output face is nominally X=−59.05 mm in the unshifted source
layout. Because the roll carrier support occupies X=−62…−30 mm, the geometry
interferes if left unchanged. The candidate shifts the motor casing 9 mm
outward along the same axis, moving its output face to X=−68.05 mm and leaving a
6 mm nominal adapter space before the bearing housing. The CAD check must
explicitly verify this coupling, cage, wiring exit, and appearance clearance.

The old V1 yaw stem extends down to Z=852 mm, while its split collar sits at
Z=852…860 mm. The carrier around the perpendicular pitch bearing sweeps to
about Z=871.3 mm at ±20° roll, so both the old stem and collar intersect it.
This candidate replaces the old yaw stem with a shortened Z=880…960 mm stem,
then clamps two yoke halves around it at Z=920…928 mm. The halves connect to
the external roll-bearing support plates through outer vertical posts. This
keeps the arch clear of both the pitch-carrier and pitch-cage roll envelopes in
the first sampled study. The nominal 8.7 mm stem-to-carrier gap and 16 mm
pitch-cage-to-arch gap are geometry results, not strength or tolerance margins.
A visual bridge or boolean fuse does not prove an engineered fastener/load
path.

## Service sequence to test

1. Remove the outer shell panel and disconnect the labeled actuator harness.
2. Remove the stator rear cap/cage fasteners; withdraw the motor with its
   stator restraint as a serviceable unit, without disturbing the purchased
   bearing pairs.
3. Support the thigh, release the output hub and axial retainer, then withdraw
   the pitch shaft/thigh interface while leaving the complete bearing pair in
   its carrier.
4. For roll-motor service, release the output adapter and removable stator
   cage; the roll trunnion bearings and yaw hub remain installed.
5. For a bearing replacement, remove the appropriate carrier plate as a
   complete cartridge. Do not split the factory matched bearing pair or extract
   only one race as a normal service step.

Every tool approach, fastener head, shaft shoulder, axial retainer, connector,
cover opening, and withdrawal sweep remains to be modeled. These steps are
service hypotheses, not instructions for hardware.

## Required CAD checks before adoption

- Check the replacement parts against the exact V1 native shapes and refreshed
  service-layout inputs, and fail on invalid boolean results.
- Check all stationary and moving interfaces at neutral and the stated
  yaw/roll/pitch combinations, including simultaneous left/right poses.
- Check fastener/tool access, cable route, motor removal, bearing-cartridge
  removal, and shaft-withdrawal sweeps.
- Keep the 3 mm reference-boundary margin as a preliminary geometry screen;
  it does not establish shell wall thickness, printability, strength, or
  appearance suitability.
- Compute force and moment cases from a released robot mass/COM and foot
  contact model, then verify bearing life, fits, retention, shaft fatigue,
  fasteners, stiffness, thermal limits, and actuator torque-speed/duty.

## Evidence and limits

Primary bearing source: [JTEKT/Koyo 7204BDB product entry](https://koyo.jtekt.co.jp/en/products/detail/?ClassKey=020-020-010&pno=7204BDB)
and [JTEKT bearing catalogue](https://koyo.jtekt.co.jp/en/support/catalog-download/uploads/catbs004en_b.pdf).
The detailed numerical values and source-file hashes are recorded in
`design/appearance-v1/hip-roll-pitch-interface-v1-spec.json`.

The candidate is not a final mechanism, training embodiment, robot mass model,
or manufacturing release. No strength, fatigue, tolerance, bearing-life,
impact, thermal, or supplier-interface qualification has been completed.

## First native CAD screen

The separate candidate assembly is saved as
`design/appearance-v1/hip-roll-pitch-interface-v1.FCStd`; the source-hashed
geometry report is
`design/appearance-v1/hip-roll-pitch-interface-v1-validation.json`. The
current build has 30 candidate features, zero neutral unintended intersections,
and zero detected intersections in six single-side roll checks at −20°, 0°,
and +20°. The closest modeled part to the reference exterior is the roll
stator cage at 18.54 mm, and all tested component centers are inside the
reference envelope. This is only a coarse contained-body screen: the full solid
is not proven inside by center points alone.

The first two iterations exposed and corrected a yaw-stem/pitch-carrier clash,
pitch-cage/roll-bearing clashes, and two roll-sweep clashes. Those diagnostic
reports and native files are retained as `hip-roll-pitch-interface-v1-iteration-1*`
and `...-iteration-2*` beside the current build as historical diagnostics; their
producer hashes are expected to differ from the current producer. The current
report tests roll alone with yaw at zero. It does not test yaw or pitch motion,
both legs moving together, the thigh/knee/ankle, cable routing, service access,
fasteners, or appearance shells. Zero intersections in this bounded screen is
not a released mechanism or evidence of a physical load path.
