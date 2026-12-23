# CubeMars AK80-64 engineering evidence

Reviewed 2026-11-03. This is a source and interface audit for the candidate knee
and ankle actuator. It does not approve the actuator or its current CAD placement.

## Manufacturer data

CubeMars lists the AK80-64 KV80 as a 64:1 planetary integrated actuator with a
brushless motor, driver and magnetic encoder. The product page lists 24/48 V,
220 W, 48 Nm rated torque, 120 Nm peak torque, 7 A rated and 19 A peak DC current,
23/48 rpm rated speed at 24/48 V, and 37/75 rpm no-load speed. It lists 850 g,
98 × 61.9 mm envelope, 4.7 Nm back-drive torque, 0.18° backlash, and a
temperature sensor. The listed ambient range is -20 to 50 °C. CubeMars also
states an integrated overcurrent, overvoltage/undervoltage and overtemperature
protection. These values are [published product specifications](https://www.cubemars.com/goods.php?id=1143),
not a validated robot joint operating envelope.

The manufacturer page includes “basic load ratings” of C=2,000 N and C0=2,520 N.
It does not identify bearing types or locations, load directions, allowable
overturning moment, axial/radial combination, shaft overhang, life conditions,
or shock/fall limits. The values therefore cannot show whether the actuator's
internal bearings can carry this robot's leg side loads. Ask CubeMars for the
exact revision's bearing arrangement and direction-specific load/moment/life
data. If those limits do not cover the joint loads with suitable life and impact
margins, use an independent structural bearing so the motor transmits torque but
does not carry the leg's principal bending load.

The published 4.7 Nm back-drive figure does not establish a fail-safe hold.
CubeMars driver manual V1.0.18 offers an active “current brake” command and says
to monitor motor temperature. An electrically commanded braking current is not
a passive mechanical brake after power or controller loss. Provide independent
support during development and define a safe power-loss/fall response. The
[manufacturer driver manual](https://www.cubemars.com/data/cms/202605/ak-series-driver-manual-v1-0-18-for-ak-2-0-robotic-actuator.pdf)
also describes motor temperature, input voltage/current and error telemetry.

The product page lists 60 dB at 65 cm, but gives no measurement weighting,
mounting, speed, torque or room conditions. It is not enough to assert that the
assembled robot will be quiet. Test a motor in a representative mount and shell
with the microphones operating.

The page does not provide a torque-speed curve, peak-torque duration/repetition,
continuous duty/thermal recovery, impact rating or gear/output fatigue limit.
Do not treat peak torque as continuous capacity. Establish the actual knee and
ankle torque-speed, thermal and impact requirements from the complete robot's
mass distribution, transmissions and required motions, then get missing limits
from the manufacturer or select another actuator.

## CAD interface cross-check

The locally saved February 2026 [2D drawing](https://www.cubemars.com/data/cms/202602/ak80-64-robotic-actuator-2d-drawing.pdf)
and [vendor STEP](https://www.cubemars.com/goods.php?id=1143) are recorded with
SHA-256 hashes in `design/appearance-v1/ak80-engineering-evidence.json`.
The output face is at source X=0. The drawing shows a Ø21 +0.02/0 mm recess,
4.5 mm deep, six M4 tapped holes on a 28 mm pitch circle, and two Ø3 +0.05/0 mm
locating holes, 3 mm deep. Its casing patterns are eight M3 on Ø89 mm at the
front with 10 mm drawing thread depth, and eight M3 on Ø85 mm at the rear with
7 mm drawing thread depth.

The simplified STEP has cylindrical features corresponding to 8 mm of front
M3 hole and 4 mm of rear M3 hole. Those lengths do not match the drawing's 10 mm
and 7 mm thread depths. Confirm the exact purchased revision and usable screw
engagement with CubeMars before releasing fastening drawings. A STEP void length
does not certify thread engagement or strength.

The existing 6 mm 6061 candidate disk, Ø20.95 mm by 4 mm pilot, and M4 clearance
holes is a geometric interface coupon, estimated at 26.528 g. It is not a
finished output link: fit, coatings, locating-pin scheme, fasteners, torque path,
support bearing, stresses and fatigue remain unresolved. Static CAD booleans
report no motor or coupon volume outside the provisional appearance envelope in
four mirrored knee/ankle poses. That result says nothing about moving clearance,
loads or whether the leg mechanism works.

## Decision

**Candidate only; suitability as knee/ankle actuator is unresolved.** The vendor
specifications establish that it can command high torque and provide feedback,
but they do not establish adequate continuous torque, speed, thermal duty,
output bearing life, fall loads or safe power-off support for this 1.35 m robot.
Keep the current motor placement and coupon out of any released BOM and training
physics until those dependencies are closed.

See the machine-readable record for source hashes and the remaining evidence
requests: `design/appearance-v1/ak80-engineering-evidence.json`.
