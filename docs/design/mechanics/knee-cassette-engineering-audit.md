# Knee cassette engineering audit

> **Status clarification — 4 November 2026:** Historical R3 diagnosis. See the [R4 service update](knee-service-r4.md) and [current checkpoint](../status/execution-checkpoint.md) for subsequent fixes and remaining qualification work.

**Scope:** Read-only review of `design/appearance-v1/knee-bearing-cassette-spec.json`, its validation report, and `tools/cad/build_knee_bearing_cassette.FCMacro`. This is an engineering screen, not an independent design approval.

## High-priority findings

1. **Articulation is not represented by the current motor solid.** The imported AK80 STEP is one fused solid and the report classifies `left_knee_pitch_motor` as `fixed_knee`. That geometry includes output-flange features which rotate relative to the stator. The parent-identified split is required before a motion-clearance sweep; the current 4.163 mm minimum reference gap and empty static-interference list do not establish clearance during rotation.

2. **Bearing-ring fasteners have no modeled thread engagement or retention.** The macro cuts radius-1.7 mm (Ø3.4 mm) holes through both RU42 ring proxies and the carrier/hub. It then represents M3 screws as smooth Ø3 mm cylinders; it adds no tapped holes, nuts, or other locking hardware. The 6 outer screws therefore have no demonstrated engagement into the fixed carrier, and the 6 inner screws have no demonstrated engagement into the rotor hub or retention on the far side. The stated “front flange” service access is plausible only after a real thread/nut strategy and tool path are defined.

3. **M6 retainer fits nominally, but is not fully qualified.** The report places its screw tip at Y=162.885 mm and the 10 mm insert from Y=161.285–171.285 mm: nominal engagement is **8.4 mm**, with **1.6 mm** to the insert's rear end. The 13 mm minimum tapped depth extends 3 mm beyond the insert and leaves about **4.6 mm** between screw tip and the blind-hole bottom in this nominal model. This does not account for screw length, insert, thread-runout, washer, or pilot tolerances. The CAD correctly labels Ø10.02 as an installed-insert envelope rather than Bossard's 8.8 mm drill instruction; the 8.8 mm drilled/M10×1.25 tapped parent hole, insert external thread and keys are not represented, so the STEP is not a manufacturing instruction.

4. **M4 actuator screws have a consistent nominal stack, with limited tolerance reserve.** M4×14 less the 6 mm arm and two 0.8 mm washers gives **6.4 mm** nominal thread engagement. Against the stated 8 mm motor thread depth, that leaves **1.6 mm** nominal bottom margin. The maximum 4 mm head plus 1.6 mm washers gives 5.6 mm stack; report clearance to the bearing back is **2.4 mm**. These are nominal arithmetic only. The washers are modeled as separate loose layers, and no stack tolerance, screw bottoming check, preload, or actual motor thread certificate is included.

5. **Service order is coherent as a concept, not yet demonstrated.** The specified order—support/isolate, remove central M6 retainer, release two M8 tube joints and motor-case screws, then withdraw the motor/arm inboard—matches the separated drive and bearing load paths. The macro/report do not demonstrate the extraction sweep or wrench access, and the actuator connector/covers are explicitly unfinished. Validate with the split rotating motor geometry and a service-pose CAD check before relying on replacement access.

## What the current report does establish

The report records 84 modeled parts, **2.95427 kg** represented mass, zero reported outside-envelope volume, an empty static-interference list, and a geometry-screen pass. Minimum reported reference boundary distance is **4.163 mm**. This is a useful static packaging baseline. It is not mass-property authority: the actuator has no COM/inertia; the 0.29 kg RU42 total is divided between rings by proxy volume; screw/washer and insert masses are geometry/density budgets; and 17-4 PH condition is unselected. Training and supplier release are both false. No preload/torque, bolt-group strength, bearing life, impact/fatigue, material condition, or manufacturing tolerances are qualified.
