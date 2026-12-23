# Raised battery cassette tray support

The [editable support CAD](../../../design/appearance-v1/raised_battery_tray_support.FCStd) connects the R3 raised tray to the separate hip yaw bridge. Two 30 × 20 × 2 mm candidate aluminium rails sit directly beneath the tray floor. Forks engage the top and underside of the bridge, with two through fasteners per fork. The drilled bridge replaces the existing yaw bridge in this study; the two bridge masses must not be added together. The saved master is unchanged.

The [native report](../../../design/appearance-v1/raised-battery-tray-support-validation.json) records 11 represented solids, no unintended intersections between them or with 52 copied scene parts, and no added support intersections with the conservative 400 mm straight cassette-box sweep. The sweep assumes neutral and does not include hands, tools, connectors, or a shell. The rails and fastener proxies add approximately 0.273 kg before the small mass removed by drilling the existing bridge.

An illustrative 6 kg cassette and 10 g vertical load split between the two ideal fixed beams gives 294 N and 58.8 N·m per rail, with 40.9 MPa nominal bending stress and 0.53 mm ideal deflection. This calculation screens the section only; it says nothing about fork-root stresses, bolt-group prying, tray attachment, assembly tolerances, fatigue, or actual impact loads.

For servicing, the rear cover must open independently of the cassette. An isolated and disconnected cassette should slide straight back while the rails stay installed. The tray should be separately removable after cassette withdrawal, with tool access from the empty tray. The fork fasteners and tray attachments need a validated installation and removal order. Before adopting this design, add and check the tray-to-rail fasteners, wear pads, a positive cassette latch, connector and strain relief, and the hatch retention. The fork-to-rail fabrication route, finish and strength are still open. See the [dimensioned support inputs](../../../design/appearance-v1/raised-battery-tray-support-spec.json).

## Raised rear hatch layout

The [editable hatch](../../../design/appearance-v1/raised_battery_hatch_layout.FCStd) derives a 142 × 132 mm curved panel from the existing back surface and leaves a 1 mm nominal projected perimeter seam. Its frame has a 120 × 110 mm rounded opening. The [native report](../../../design/appearance-v1/raised-battery-hatch-layout-validation.json) found no panel or frame clashes against the represented layout, no cassette clashes with the open frame/rim, and no clashes over 120 mm straight panel removal. The panel sweep checks its neutral solid and 44 individual face extrusion solids against the obstacles, avoiding a full-depth bounding prism that intersected the curved frame even while the panel moves away from it.

The study models the local shape and removal geometry. Its rim is a local reference patch and the wall is defined along X, so thickness normal to the curved surface varies. It does not retain or seal the outer panel.

## Hatch frame attachment

The [separate anchor CAD](../../../design/appearance-v1/raised_battery_hatch_anchor.FCStd) adds two metal ties between the hatch frame and the tray rails. Each tie has a spigot inside the open rail end, two transverse fastener envelopes, and a shaped pad under the frame. The frame and rails are drilled replacements of the prior parts. After removing the outer panel, the frame screws are approached from the rear; this leaves the shell surface free of frame hardware.

The [anchor check](../../../design/appearance-v1/raised-battery-hatch-anchor-validation.json) found no intersections among the represented parts or with the checked surrounding layout. Both 40 mm rear driver corridors clear, and the two screw root proxies run through about 7.3 mm of tie material. Added hardware stays below the cassette floor. This does not establish thread strength, side-fastener tool access, tolerances or whether the structural assembly can be removed intact. The outer panel latches, gasket, battery restraint and disconnect are still open.

## Removable cassette rear stop

The [rear stop CAD](../../../design/appearance-v1/raised_battery_rear_stop.FCStd) adds a crossbar behind the cassette. Two screws run through the bar, tray and spacers into the existing frame ties. The installed bar leaves 1 mm nominal axial play and intercepts the cassette when it moves rearward past that gap. A 10 mm wide right-angle driver reservation clears the rear approach to both screws, and their 26 mm vertical extraction sweeps clear. With the two screws removed, the bar can lift 5 mm and slide out through the open hatch. The cassette then clears the 400 mm rearward sweep. Tool selection, hand access, pack strength and disconnect placement remain open. [Native validation](../../../design/appearance-v1/raised-battery-rear-stop-validation.json).

## Forward and upward cassette restraint

The replacement tray adds a forward stop and four integral returns above the pack, with 1 mm nominal free travel in each direction. Probes at 0.5 mm clear. The forward stop and all four returns engage in their respective 1.5 mm probes. The revised tray clears the represented layout, fits the reference envelope and adds 146 g under the aluminium density assumption. The disconnected 148 × 100 × 90 mm pack still clears its 400 mm straight rear withdrawal after removing the cover, stop screws and stop bar. The tray's fabrication, retention strength, pack tolerances, connector and hand access still need verification. [Editable CAD](../../../design/appearance-v1/raised_battery_capture_tray.FCStd) · [Native checks and mass properties](../../../design/appearance-v1/raised-battery-capture-tray-validation.json).

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/build_raised_battery_capture_tray.FCMacro *> tmp/build-battery-capture-tray.log
```

## Hatch in the actual torso wall

The upper torso now has a source-derived cutout for the 142 × 132 mm battery panel, with a nominal 1 mm projected seam. The saved panel and anchored inner frame clear the installed wall in neutral. Native face extrusion checks clear the full 120 mm rearward panel withdrawal. A 400 mm cassette sweep clears the opened wall, inner frame and capture tray. The sequence assumes electrical isolation, a disconnected pack and a removed rear stop. The panel still needs latches and seals. [Editable torso and hatch](../../../design/appearance-v1/torso_battery_hatch.FCStd) · [Installed service evidence](../../../design/appearance-v1/torso-battery-hatch-validation.json).

```powershell
$cad = "$env:LOCALAPPDATA/Programs/FreeCAD 1.1/bin/freecadcmd.exe"
& $cad tools/cad/install_torso_battery_hatch.FCMacro *> tmp/install-torso-battery-hatch.log
```
