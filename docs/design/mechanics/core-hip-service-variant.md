# Core and hip package variant — R3

This separate [editable FreeCAD study](../../../design/appearance-v1/core_hip_service_variant.FCStd) tests a different way to fit the hips inside the existing character exterior. It does not replace the saved master assembly or qualify a complete mechanism.

The earlier concurrent-axis study showed that outboard pitch motors protruded and inboard motors conflicted with the original battery and core reservations. R1 moved the battery cassette and services, clearing neutral packaging and the sampled removal envelope, but 14 of 18 single-side motor-housing poses still intersected the old rear rails or another housing. [Preserved R1 source and result](../../../design/appearance-v1/history/core-service-repack-v1-rear-rails/snapshot-manifest.json).

R3 uses a short front spine, upper tie and a U-shaped pelvis plate above the moving hip packages. The cassette center moves to `[-45, 0, 1000] mm`; the compute, controller and BMS reservations move to leave the rearward removal path open. The old hatch is not reused: a different opening, panel, tray attachment and retention system are required. No pack electrical or thermal design is selected here.

The common pivots are `[0, ±120, 840] mm`. Yaw, roll and pitch casing centers are displaced by 160, 90 and 75 mm along their respective axis lines. Yaw housings are pelvis-fixed; roll housings follow yaw; pitch housings follow yaw and roll. This does not move the pivot lines, and it leaves the output shafts, supported carriers and thigh attachment to be built. The revised pivots do change the leg geometry relative to the historical pose model, which must not supply the new joint frames.

## Verified scope

- **43 represented native items**, including six actual vendor motor housings/envelopes and existing service reservations. Neutral represented parts have zero positive-volume intersections.
- The conservative **400 mm rearward cassette-box sweep** intersects no represented fixed obstacle at neutral. Skin and an actual relocated hatch, connector and hand access are excluded.
- **18 single-side housing poses** and **81 simultaneous left/right housing pose pairs** at sampled yaw/roll values of −20°, 0°, +20° show zero recorded intersections. These are finite motor-housing checks; no rotor, shaft, carrier, thigh, harness or flexible skin is swept.
- All sampled motor housings meet the 3 mm reference-boundary screen. The two unchanged camera-package reservations still fail that boundary check and remain unqualified. The reference surface is not a physical shell wall.
- The [static MuJoCo cutaway](../../../design/appearance-v1/core-hip-variant-review.png) imports all 43 native layout meshes and 15 unchanged exterior meshes. [Registration report](../../../design/appearance-v1/core-hip-variant-review.json) records the compiled world-frame checks. The scene has zero dynamic bodies and zero physics steps.

The [specification](../../../design/appearance-v1/core-hip-service-variant-spec.json), [native validation](../../../design/appearance-v1/core-hip-service-variant-validation.json) and [mesh export record](../../../design/appearance-v1/core-hip-variant-mesh-export.json) bind the checked source revisions.

## Next mechanical work

Add complete fixed bearing seats at the proposed upper support level, independent stator mounts, retained races and supported torque shafts. Complete the roll/pitch yokes and thigh-to-knee load path without crossing the perpendicular shafts. The frame stock faces touch in this study but have no modeled fastening, stiffness, fatigue or impact evidence. The tray needs structural attachment and a retained, protected disconnect. Then check the assembled, wired mechanisms and physical shells over representative full-body poses before mass reconciliation or dynamic training.
