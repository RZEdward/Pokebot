# Ankle roll support and drive package study

**Status:** `PACKAGE_WINDOW_FOUND; NO_ASSEMBLED_DESIGN_OR_DRIVE_RELEASE`. The previous 6203 grid is superseded for paired-bearing load handling by a manufacturer matched back-to-back angular-contact cartridge candidate. The current V3 CAD remains unchanged.

## Matched bearing candidate

JTEKT/Koyo specifies the matched DB pair 7203BDB as d17×D40×B24 mm, load-center spread `a=36.3 mm`, mass0.140kg, basic radial ratings Cr19.0kN/C0r10.1kN, and fatigue load limit Cu0.660kN. It lists shaft abutment `da≥21.5mm`, housing shoulder `Db≤37.5mm`, and corner radius limits `ra≤0.6mm`, `rb≤0.3mm`. These are the manufacturer's matched-pair catalog fields; the load-center spread is the relevant moment-support separation, not physical spacing between bearing center planes. [JTEKT product record](https://koyo.jtekt.co.jp/en/products/detail/?pno=7203BDB), [JTEKT matched angular contact catalog](https://koyo.jtekt.co.jp/en/support/catalog-download/uploads/catbs004en_b.pdf).

At the illustrative `Fr=1kN`, `e=100mm` case (`M=100Nm`), the simple rigid-couple component from the stated load-center spread is `M/a=2.755kN`; adding half of the radial force gives a rough most-loaded bearing radial component of3.255kN. This is around28% lower than the 4.5kN estimate for a deep-groove pair at25mm center spacing. **This is not an equivalent bearing load, catalog rating ratio, or safety factor.** JTEKT's catalog load calculations account for induced axial components in opposing angular-contact bearings and must be used with actual combined load, mounting, preload and duty data.

## Exact exterior package screen

A FreeCAD screen used the 40×17×24mm manufacturer envelope as a single annular package at roll axis robot `+X`, `Y=170`, `Z=115mm`. It translated only the AK80 pitch-stator proxy by `−Y=3mm`; it did not rebuild the output flange, yoke, spacer, or mounting interfaces. The best support candidate to take into a revised CAD study is package start `X=−52mm` (extent `−52…−28mm`): zero package volume outside the exterior, 5.01mm minimum shell gap, 2.72mm gap to the shifted pitch stator, and11.5mm gap to the belt plane. The current yoke overlaps the bearing envelope by about4,555mm³ and the current foot carrier by about88mm³; these are areas to machine/reprofile, not approved interfaces. [7203BDB forward package screen](../../../design/appearance-v1/ankle-7203bdb-forward-package-screen.json).

A more rearward package start `X=−55.5mm` has3.0mm shell gap and no foot-carrier overlap, but only3.5mm axial intersection with the current bridge, so the revised housing would have less engagement with the current yoke. The package at `X=−52mm` appears easier to retain and tie into the bridge, provided the carrier rail is moved/reprofiled to clear an outer-race retainer. Finite pose, wiring, bearing seating, fit tolerance, and yoke stiffness remain unchecked.

The pitch-stator translation is a layout hypothesis only. Because the AK80 pitch axis is along +Y, translation along that axis leaves the abstract axis line unchanged, but it changes the actuator’s output-face position. The matching rotor/output stack, fastener grip, pilot engagement, cover access, and structural connection must move/rebuild coherently; no shim is approved.

## Drive load path remains unclosed

The present remote-belt geometry uses 14.5mm pitch radius and requires ideal belt tension difference `24/0.0145=1.66kN` at AK60 rated torque and `72/0.0145=4.97kN` at peak. Increasing pulley radii improves this force, but the earlier radius30mm output envelope exceeded the exterior by606mm³ at the tested axial plane. Moving AK60 upward by10mm reduced its motor-to-shell boundary clearance to2.31mm; +20mm produced2,568mm³ outside volume. The output disc itself remained partly outside across tested positions. [Remote-drive screen](../../../design/appearance-v1/ankle-remote-drive-upshift-screen.json).

A 20mm driver / 28mm driven pitch-radius envelope would give ratio1.4, output torque33.6Nm continuous/100.8Nm peak, ideal driver tangential force1.2kN/3.6kN. That geometry screen still showed255mm³ outside at the output pulley and did not include tooth height. The 24/28mm screen is therefore **not a viable contained pulley pair**. No belt should be represented as selected or qualified. Gates' sizing method requires belt pitch, stock sprocket combination, faster-shaft rpm, width, length-factor and teeth-in-mesh corrections; catalog stock 5M lengths begin at300mm, while this two-pulley center-distance/radius candidate calculates around260mm before tolerances. An idler or a different transmission topology would be required, then the full Gates calculation and CAD clearance sweep must be repeated. [Gates PowerGrip GT3 design manual](https://www.gates.com/content/dam/documents-library/catalogs/powergrip-gt3-drive-design-manual-en.pdf), [Gates 5M stock lengths and widths](https://www.gates.com/content/dam/gates/home/knowledge-center/resource-library/catalogs/powergripdrivedesignmanual_17195_2014.pdf).

## Next mechanical gates

- Build a native 7203BDB housing with 40mm outer-ring seat, DB orientation, catalog shoulder limits, a removable outer-race cover, a 17mm shaft journal, ≥21.5mm shaft abutment, and a serviceable shaft nut. Exact fits, edge breaks, fastener size, preload and thread must be sourced/selected before release.
- Integrate the bearing housing into a revised yoke and foot carrier, including outer-race and inner-race retention, real shaft shoulders, seals/lubrication, cable path and accessible disassembly.
- Move the AK80 stator and its rotor/output adapter consistently along its +Y axis, then verify mounting face, bolt length, locating pilot, yoke offset and full-motion clearances.
- Replace the present belt proxy with a sourced torque path. Candidate routes are a correctly sized/idler-routed belt or a different linkage/transmission topology; do not keep a smaller belt solely to fit.
- Derive ankle transverse, axial and overturning loads from the body mass distribution plus impact/contact cases, then apply JTEKT's paired-load and life calculations. Separately qualify the AK80 pitch-output support and the roll-drive component loads.

No ankle geometry here is approved for training, printing, machining, or hardware operation.
