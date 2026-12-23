# Two-axis left shoulder layout

The shoulder candidate adds two AK45-36 dimensional motor envelopes, two bearing envelopes, a fixed yaw carrier, a moving pitch carrier and an output seat for the existing upper-arm spine. Its concurrent yaw and pitch axes pass through the source seam starting point at X −47.30, Y 282.55, Z 1036.91 mm in the robot frame. Positive yaw is about +Z. Negative pitch about +X lowers the left arm from the reference T-pose. [Editable CAD](../../../design/appearance-v1/left_shoulder_screen.FCStd) · [Structured validation](../../../design/appearance-v1/left-shoulder-validation.json).

The first layout protruded above and behind the source contour. Moving the yaw case down and shifting the pitch case forward cleared both case envelopes. The next check found that the stepped pitch yoke still reached the fixed yaw carrier at negative yaw. Routing the fixed post on the medial side and trimming the rear yoke and cap cleared the eight listed poses. The final report records zero outside volume and zero checked hardware intersections. The sweep includes the left upper-arm spine and the represented R3 core. It excludes the rest of the arm, skin and harness.

The latest revision adds a lofted tie from the fixed shoulder carrier to the top of the R3 front-spine cross tie. The nominal seat gap is zero. The eight shoulder poses still clear, and the fixed carrier now has a minimum reference gap of 0.18 mm. The tie needs a fastened joint, load verification and a shell clearance revision. Shaft retention, shoulder roll and the other side remain open. Catalog motor mass and nominal bearing envelopes are used for this package candidate.

The [left arm integration](../../../design/appearance-v1/left_arm_integration_screen.FCStd) assembles the new shoulder, upper arm, elbow, shortened forearm, wrist and palm against the represented R3 core. It uses the shortened wrist forearm in place of the earlier full-length spine. All eight sampled poses clear the tested interstage hardware, including arm down, elbow bent and opposing wrist twists. The [integration report](../../../design/appearance-v1/left-arm-integration-validation.json) records each joint angle and the source hashes. It covers the represented left arm geometry. The right arm, hand fingers, covers, harness, fasteners and loads remain open.

Run the build from the repository root using FreeCAD 1.1:

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
New-Item -ItemType Directory -Path tmp -Force | Out-Null
& $cad tools/cad/build_left_shoulder_screen.FCMacro *> tmp/left-shoulder.log
& $cad tools/cad/check_left_arm_integration.FCMacro *> tmp/left-arm-integration.log
.venv/Scripts/python.exe tools/cad/audit_design_artifacts.py
```

The reports bind the source CAD, source reports, motor and bearing evidence, and the build code. Verify the native hashes and pose rows after generating them. [Shoulder build](../../../tools/cad/build_left_shoulder_screen.FCMacro) · [Arm integration](../../../tools/cad/check_left_arm_integration.FCMacro).
