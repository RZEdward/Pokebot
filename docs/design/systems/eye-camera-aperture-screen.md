# Eye-camera aperture screen

## Current canonical face supersedes this historical placement result

The 22 November screen in [the current character study](../../../design/character-exterior/studies/eye-service/camera-sightline-screen.json) traces the restored continuous exterior, its exact UVs and the two actually installed CAD reservations. The older all-dark result below must not be used to approve those reservations: its texture-coordinate convention does not match the canonical appearance. All 12 current sensitivity cases fail the dark-eye placement criterion; the nominal forward-facing footprints fall on the white eye graphic.

The current study searches 450 positions with cameras oriented normal to the local eye surface. It finds 193 candidates passing both sampled ray families and package-front clearance. Selected outer-mask candidates on both sides each pass 1,372 first-hit rays against the complete body. These remain separate packaging candidates, not adopted camera mounts or optically qualified apertures. The approved eye artwork and exterior geometry are unchanged. See [the footprint comparison](../../../design/character-exterior/studies/eye-service/camera-sightline-footprints.png).

The source vendor inspection identifies 36 concentric front-barrel cylindrical surfaces with a common mechanical axis at source XY(14.4,12.5) mm. This is displaced from the package centre. The current screen includes that displacement and checks assumed pupil depths of 0/2/4/6 mm behind the vendor front bound; both selected sides pass all 1,372 rays at every depth. The true optical entrance pupil remains unknown.

Camera cabling also needs revision: the selected package and current compute reservation have a minimum axis-aligned-bound separation of approximately 272.4 mm. Even this conservative lower bound exceeds the 200 mm cable included in the [manufacturer brief](https://datasheets.raspberrypi.com/camera/camera-module-3-product-brief.pdf). This does not define connector locations or a route. Cable length, service loop, strain relief, bend limits, connector/compute compatibility and signal integrity remain selection gates; the included cable must not be assumed sufficient. The source-bound calculation is retained in `tmp/camera-compute-cable-lower-bound.json` pending the complete harness model.

## Historical source-segment study

The existing vendor-model camera fit does not prove it can see through the
finished eye. The [ray screen](../../../design/appearance-v1/eye-camera-aperture-screen.json)
therefore traces source-bound geometric sightlines and samples their source
texture coordinates.

The [manufacturer brief](https://datasheets.raspberrypi.com/camera/camera-module-3-product-brief.pdf)
gives the Wide module 102° horizontal, 67° vertical and 120° diagonal fields.
An ideal rectangular frustum formed from the first two angles has a smaller
diagonal than the published lens. The screen therefore includes both that
rectilinear approximation and a full 60° half-angle cone as a conservative
angular sensitivity case. Neither is a calibrated wide-lens pixel map.

Across two eye reservations, three assumed package-based ray origins and the
two ray families, all 8,232 sampled rays first meet the eye surface in the dark
source-graphic region. This supports investigating a hidden clear optical area
inside the dark mask without cutting the white eye graphic. It does **not**
establish that a printed black graphic or tinted material transmits light.

The ray origin is inferred from the 11.4 mm package bounding height with 0, 2 or
4 mm recess. Actual lens-axis Y/Z offsets and entrance-pupil position remain
unmeasured. Window thickness, finite pupil, refraction, coatings, transmission,
surface quality, reflections, distortion, impact resistance, retainers and
replacement calibration remain separate design requirements.

The [front-projection diagram](../../../design/appearance-v1/eye-camera-aperture-screen.svg)
shows the nominal rectangular footprints. It is a geometric diagram, not a
manufacturing surface, camera image or finished character rendering.

Reproduce with `.venv/Scripts/python.exe tools/cad/screen_eye_camera_aperture.py`.
The shared ray implementation has analytical tests for normalized distance,
closest-hit ownership, misses, barycentric position, winding, units and batching.
