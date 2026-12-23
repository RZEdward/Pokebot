# Ankle-roll actuator envelope screen

> **Status clarification — 4 November 2026:** Earlier cylinder-envelope feasibility screen, retained as research history. Use the [current ankle integration screen](ankle-bearing-integration-screen.md) for the latest package work; neither screen is a released mechanism.

**Result:** Four of 32 requested nominal placements pass the static cylindrical-envelope screen. This is a preliminary packaging result, not actuator selection, a mechanism design, or structural approval.

## Candidate locations

The CubeMars AK60-39 V3.0 KV80 is listed at **Ø79 × 67 mm**. Its product page reports **24 N·m rated torque** and **72 N·m peak torque**, at 48 V, with 4.5 A rated and 17 A peak current. The peak is three times the rated value and must not be treated as sustained output. CubeMars does not publish a peak-duration/thermal derating curve on the inspected page, so “rated” is the closest published long-duration operating value, not a verified 100%-duty continuous rating. ([CubeMars product page](https://www.cubemars.com/product/ak60-39-v3-0-kv80-robotic-actuator.html))

| Cylinder center X,Y,Z (mm) | Gap to reference boundary (mm) | Distance to ankle-pitch motor (mm) | Static screen |
|---|---:|---:|---|
| 30, 135, 60 | 12.45 | 4.95 | Pass |
| 30, 155, 60 | 12.45 | 6.38 | Pass |
| 45, 135, 60 | 11.09 | 14.28 | Pass |
| 45, 155, 60 | 8.91 | 15.36 | Pass |

Pass means the cylinder is contained within the provisional whole-character analysis hull and has at least 3 mm clearance to both that hull's faces and the saved left ankle-pitch motor. The report contains every tested placement and its measured distances.

## Geometry and source limits

The screen placed a Ø79 × 67 mm cylinder along robot +X at X={0,15,30,45}, Y={135,155}, and Z={50,60,70,80} mm. It used exact OpenCascade face-distance queries for the reference hull, Boolean subtraction for full enclosure, and native `distToShape` distance to the saved pitch motor. The AK60 inspection reports 51 solids and an invalid imported feature; therefore its STEP was **not** used as collision geometry. The cylinder orientation uses the vendor STEP extents as evidence that source Z is the package axis; the exact shaft datum and direction need confirmation from valid supplier drawing geometry before designing the joint.

The reference is the provisional capped appearance-analysis hull, not physical shell wall, load-bearing volume, or a clearance cavity. The current saved ankle-pitch motor is modeled as a single stationary shape. No ankle-pitch/roll coupled sweep, bracket, bearing, output shaft interface, screws, wiring, connector, sole structure, or foot-load analysis is included. A passing center is only a place to begin detailed CAD; the final mechanism can still fail once those parts and service/access clearances are added.

**Reproducible files:** [screen macro](../../../tools/cad/screen_ankle_roll_package.FCMacro), [32-placement result](../../../design/appearance-v1/ankle-roll-package-screen.json). The source package and invalid STEP status are recorded in [CubeMars inspection](../../../assets/vendor/cubemars/inspection.json).
