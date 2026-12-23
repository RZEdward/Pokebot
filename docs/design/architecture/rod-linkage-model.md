# Crank/rod ankle calculation model

The reusable [rod-linkage module](../../../src/robot_twin/engineering/rod_linkage.py) supports comparison of a shank-mounted two-motor ankle with the current belt study. It is an ideal geometric/statics calculation, **not an adopted mechanism or a component rating**. All lengths use metres, angles radians, torques N·m and forces N.

`CrankRodDrive` defines one circular crank, its fixed axis and zero-angle direction, a fixed-length spherical-ended rod, and allowed motor angles. Inverse closure solves the circle/sphere intersection analytically and exposes both branches. An unreachable target has no solution; an underdetermined target or a dead-centre differential fails explicitly.

`TwoAxisRodAnkle` combines two such drives with a pitch axis along +Y followed by a roll axis along +X. The roll pivot can be offset in the pitching frame; it does not assume concurrent axes. Foot attachment locations are expressed relative to the roll pivot. Motor locations remain in the fixed shank frame. Inputs are geometry parameters, with no character-specific dimensions in the module.

## Differential and force conventions

For crank endpoint `c(theta)` and foot attachment `f(q)`, each rod satisfies `|f - c|² = L²`. Differentiating that constraint gives:

`dtheta/dq = ((f - c) · df/dq) / ((f - c) · dc/dtheta)`.

Stack the two rows into `J = dtheta/dq`. Conservation of instantaneous power gives `tau_foot = J.T @ tau_motor`. The supplied foot torque must be generalized torque conjugate to the pitch/roll coordinates; it is not an arbitrary world-frame moment vector.

Rod force is **positive in tension and negative in compression**. With signed crank moment arm `a = unit(f - c) · dc/dtheta`, static crank equilibrium gives `tension = -tau_motor / a`. Near a crank dead centre, the force required for finite motor torque diverges. A singular two-rod Jacobian cannot independently control both ankle coordinates. The module rejects numerical singularities; mechanical design must use stricter workspace and force margins.

## Verification and limits

The [tests](../../../tests/test_engineering_rod_linkage.py) include known circle intersections, an analytical symmetric differential, out-of-plane closure, bent-pose finite-difference Jacobians, virtual work, rod-force equilibrium, offset axes, invalid geometry and singular cases. In the illustrative symmetric fixture, 40 mm cranks and 200 mm rods yield `J = [[1,-1],[1,1]]` at neutral. Producing 40 N·m generalized pitch torque requires 20 N·m at each crank and 500 N compression in each rod. These numbers describe that fixture only.

Branch choice follows the nearest supplied motor reference. A sampled sequence must still be checked for branch continuity and motor speed/acceleration. A real design additionally needs rod-end cone limits, crank/rod/body collisions, buckling, tensile strength, bearings, fasteners, compliance, backlash, friction, inertia, efficiency, actuator torque-speed/duty/thermal limits and manufacturing tolerances. No geometry in the unit tests is a robot mass, load case or approved foot package. CAD and a reproducible workspace sweep must establish an actual candidate before this model can inform its control implementation.
