# Knee cassette service access check

## Current R4 service path

R4 replaces the R3 motor-plus-arm extraction proposal with a motor-only removal path. The output arm stays attached to the shank. The proposed sequence removes the central hub retainer and hub, removes the purchased RU42 bearing assembly, removes the output M4 screws and the eight actuator-case M3 screws, then withdraws the complete factory actuator inboard along −Y. The visual stator/rotor split is kept together; it is not a physical motor teardown. See the [R4 service design note](knee-service-r4.md) for the sequence, access-hole change and release limits.

The current R4 source-bound report confirms eight of eight case-M3 key corridors, six of six staged output-M4 corridors, the central retainer and all modeled bearing fastener corridors. It samples the actuator's −Y path at 1 mm increments through 120 mm with no represented-part intersection. The neutral geometry service screen passes for this assembly. The R4 motion check separately samples 51 knee angles from 0 to 2.5 rad with zero represented-metal clashes and zero failed booleans.

To create tool access for the eight case screws, the model adds Ø4 mm neutral-pose passages through the intersecting arm/carrier material on the existing case-hole axes; the motor-case mounting bores remain Ø3.4 mm. These are small material removals requiring local stress and fatigue analysis. The neutral service-path result is not a strength qualification, and it does not test access across the full knee motion.

## Earlier paths retained as diagnostics

The R3 motor-plus-arm inboard route failed its represented-geometry sweep: the moving arm/module intersected the fixed carrier and shank tube from 1 to 25 mm. The isolated output-arm +Y path also intersected the fixed carrier. R4 no longer removes the arm, so these are failed alternatives, not failures of the current motor-only R4 sequence.

The assembled M4 tools are blocked until the hub and bearing are removed. That is intentional in the R4 sequence: access opens after those components are taken out. The modeled hub and bearing extraction directions are +Y and have clear 1 mm sampled paths through 80 mm after prerequisite fasteners are removed.

## Method and limits

The [FreeCAD macro](../../../tools/cad/check_knee_service_access.FCMacro) checks axial tool cylinders 40 mm long. Their radius is `hex across-flats / sqrt(3) + 0.2 mm`, with assumed socket sizes M3=2.5 mm, M4=3.0 mm and M6=5.0 mm. Screw sockets are not modeled; each access check excludes only its target fastener and retains other represented parts as obstacles. Translational checks sample at 1 mm increments; they are not continuous swept-volume proofs. OCC intersection results are validity-checked and invalid booleans fail the run.

The [source-bound report](../../../design/appearance-v1/knee-service-access.json) and [finite motion report](../../../design/appearance-v1/knee-cassette-motion-sweep.json) apply only to their saved geometry hashes. Covers, harnesses, connectors, hatch openings, driver handles, wrench swing, hands, support fixtures, tolerances, loaded deflection, stuck-fastener recovery and whole-body clearance remain untested. Tool-proxy access and a clear CAD translation do not promise a service time or qualify real-world replacement.
