# Hip mechanism proposal

**Status: topology proposal only.** No hip carrier, joint, bearing, actuator mounting, range, load case, or material has been qualified. This proposal is not CAD, a released BOM, or a training embodiment. The machine-readable source record is [hip-mechanism-proposal.json](../../../design/appearance-v1/hip-mechanism-proposal.json).

## Recommended topology

Use a bilateral nested serial three-revolute gimbal from pelvis to thigh:

1. Pelvis to yaw carrier: neutral axis local +Z.
2. Yaw carrier to roll yoke: neutral axis local +X.
3. Roll yoke to pitch carrier/thigh: neutral axis local +Y.
4. Continue into the existing thigh → knee pitch (+Y) → shank → ankle pitch/roll → foot chains.

Keep the nominal hip pivot targets at robot coordinates `[0, +150, 760] mm` and `[0, -150, 760] mm`. These are the current body-layout hip frames, not bearing centers or verified clearances. Each axis belongs to its moving carrier and transforms with upstream joints. This is a serial gimbal, not a parallel or spherical joint. Yaw turns the whole distal chain; roll provides lateral stance/recovery; pitch moves the thigh fore/aft and aligns in neutral with the existing +Y knee axis. The two cassettes attach separately to the metallic pelvis crossmember and transfer loads into the central spine. Appearance panels do not close the load path.

The body-layout reference currently puts all three hip pivots at the same point. Keep that as the kinematic target while packaging is worked out. Do not turn motor envelope positions into joint axes by default. A motor may need to sit offset from its supported pivot and transmit torque through a short belt or gear stage; the ratio and transmission type remain open until torque, stiffness, backlash, belt tension or tooth load, and service access are checked.

## What the current screen does and does not establish

The neutral envelope screen's best-ranked stack uses three 98 mm diameter by 61.9 mm CubeMars AK80-64 cylinders at these centers: yaw `[-30, 145, 940] mm`, roll `[30, 145, 840] mm`, and pitch `[-30, 145, 740] mm`. It reports 9.69 mm minimum motor-to-motor clearance and 15.06 mm minimum gap to the screened reference boundary. The yaw-to-pitch axis-center height difference is 200 mm. Those figures are useful evidence that a staggered **neutral motor package** can fit the screening envelope. They do not show that a chain with joint axes at those centers would articulate safely.

The vertical offsets matter: if these motor axes were also the hip pivots, yaw would occur near the waist while the thigh pitch pivot sits near the nominal hip. Yaw would sweep the downstream roll/pitch package and leg around that high pivot. That can substantially change leg trajectories and sweep the pitch motor through the core. No moving-pose test supports that arrangement. The screen evaluates single motor cylinders and stationary obstacles; it has no assembled serial carriers, opposite moving leg, cables, tool approach, bearing supports, strength, or appearance-shell motion. Therefore this proposal does not adopt that stack as a mechanism.

The next CAD study should compare a near-concurrent structural gimbal with offset, serviceable actuator pods against the screened staggered direct-drive arrangement. Start with paired-leg yaw/roll/pitch combinations and the existing +Y knee and ankle axes. If the near-concurrent package cannot be made serviceable without unacceptable size or transmission complexity, revise the kinematic target deliberately and evaluate its changed gait/recovery workspace before adopting it.

## Actuators and structural support

Use one AK80-64 KV80 per hip DOF, six total, only as the first packaging candidate because its published 98 × 61.9 mm envelope and interface are already documented in the repository. The catalog lists 0.85 kg, 48 Nm rated and 120 Nm peak torque. Six actuator masses sum to 5.10 kg by arithmetic; this excludes carriers, supports, fasteners, wiring, transmissions, shells, and every other robot part. It is not a whole-robot mass estimate. The manufacturer's peak torque is not a continuous design load, and its published basic bearing ratings do not provide the direction-specific external moment, shock, life, or torque-speed/thermal information needed to approve a hip joint. Another actuator may be needed after load and duty sizing.

Each yaw, roll, and pitch pivot needs an independent structural bearing/support path. In each joint, fix one race to the proximal carrier and the other to the distal carrier; retain the bearing positively in both axial directions. Connect the actuator rotor to the output hub/coupling for torque. Route external leg loads through the bearing carriers, not through the actuator's internal output bearing or character shell. Size bearing type, span, preload, fits, fasteners, and output hub from explicit radial, axial, and overturning loads across stance, walking, recovery, sitting, kick, impact, and fall cases. A 48/120 Nm motor torque value does not equal bearing overturning moment.

The leg load route is ground contact → foot/ankle → shank → knee bearing cassette → thigh rails → pitch support → roll support → yaw support → pelvis crossmember → spine/torso. CAD should make this route visible and serviceable. Use the open-hardware evidence for the architectural principle only: Stanford ToddlerBot separates a motor's torque path from the supported hip-yaw shaft; Berkeley Humanoid Lite demonstrates replaceable actuator modules and explicit bearing interfaces. Their small-robot loads and components do not size this robot.

## Appearance and service

Keep the Hitmonlee outer surface as a removable non-structural shell around the metal cassette. Split pelvis and upper-thigh panels so an actuator cartridge can be unplugged and removed without dismantling the pelvis crossmember or extracting the bearing. Use sculpted overlapping shell edges and replaceable dark flexible covers at the waist/hip gaps. Maintain the thigh's tapered silhouette; no exposed metal should be visible across the validated pose range, and shell edges must not act as joint stops or scrape through motion.

Proposed service order: support and de-energize the robot; remove pelvis and matching thigh access panels; unplug and release the harness; remove the actuator cartridge fasteners and torque coupling; withdraw the motor while leaving the leg and structural bearing supported; replace and calibrate the motor; then close the panels. Bearing replacement is a separate operation requiring leg support, hub and race-retainer removal, bearing exchange and fit/preload setting. Validate the actual tool path, withdrawal direction, pinch points, cable bend radius, and cover replacement in CAD before treating this sequence as real.

## Required checks before adoption

- Model bilateral nested carriers with actual motor output-face orientations, fasteners, bearings, and retainers. Record the six pivot frames and actuator service axes.
- Check the full assembly against pelvis rails, torso, battery/service cells, opposite leg, thigh, exterior surface, and harness. Reject invalid Boolean results rather than counting them as zero interference.
- Sweep both hips with knees and ankles through representative walking, lateral recovery, turning/crossed-leg, deep-flexion, sitting, and fall-recovery poses. The inherited body-layout ranges are placeholders, not approved limits.
- Check shell-to-shell and shell-to-metal clearances and maintain visual coverage in every retained pose. Add controlled soft covers where a hard shell cannot close the joint gap.
- Establish force/moment/duty load cases from the chosen robot mass distribution and motions, then qualify bearings, actuators, joints, fasteners, transmission, thermal path, and fall response.
- Demonstrate actuator, bearing, harness, and shell service in the assembly. Only after CAD-derived frames, meshes, collision geometry, and mass properties agree should the candidate embodiment become eligible for training.

The current project mass placeholder of 25 kg is not adopted. Whole-robot mass, center of mass, inertias, and required hip torque remain open.

## Evidence

Hashes are recorded in the JSON manifest alongside each source path. Main inputs are the [hip envelope screen](../../../design/appearance-v1/hip-package-screen.json), [body-layout v2](../../../design/cad/body-layout-v2.json), [AK80 evidence](./ak80-engineering-evidence.md), and [open-hardware leg-pattern audit](./open-hardware-leg-patterns.md). The latter pins the referenced repositories and licenses. Screen geometry includes the reference envelope and core study, but neither is a manufacturable exterior shell or complete robot assembly.
