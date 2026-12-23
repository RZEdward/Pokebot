# Output bearing candidates for the knee

Status: research for packaging and load-path design. **No bearing is selected or load-qualified.** The available AK80-64 catalogue rating does not state the direction-dependent capacity or permitted external moment of its own output bearings. This motivates checking an independent structural bearing, but does not prove the motor bearing is inadequate.

## Candidates

| THK candidate | Bore × OD × width | Pitch circle | Dynamic C / static C0 (radial) | Catalog mass | Packaging implications |
|---|---:|---:|---:|---:|---|
| [RB6013H](https://tech.thk.com/upload/catalog_claim/pdf/l83e_rbhrehruh.pdf) | 60 × 90 × 13 mm | 74 mm | 20.2 / 26.9 kN | 0.31 kg | Lower mass, larger bore, separate outer ring. Needs designed shoulders/presser flanges; no mounting-hole pattern in the dimensional table. |
| [RU66H](https://tech.thk.com/upload/catalog_claim/pdf/l83e_rbhrehruh.pdf) | 35 × 95 × 15 mm | 66 mm | 19.8 / 25.1 kN | 0.63 kg | Integrated rings have eight M4 inner-ring holes at PCD45 and eight Ø4.5 counterbored outer-ring holes at PCD83. Simpler bolted faces; smaller bore and larger mass/OD. |
| [RB4010](https://tech.thk.com/ct/products/pdf/tc_a18_020.pdf) | 40 × 65 × 10 mm | 51.5 mm | 8.33 / 10.6 kN | 0.16 kg | Compact split outer-ring design; separate shoulder/clamp flange required. Standard catalog model, no H suffix confirmed. |
| [RU42](https://tech.thk.com/ct/products/pdf/tc_a18_020.pdf) | 20 × 70 × 12 mm | 41.5 mm | 7.35 / 8.35 kN | 0.29 kg | Integrated rings; inner 6-M3 PCD28 and outer 6-Ø3.4/counterbore PCD57. New stepped hub/plates required. Standard model, no H suffix confirmed. |

The current CubeMars output coupon is only 44 mm in diameter, 6 mm thick, and has a 20.95 mm pilot. **None of the four bearings fits it directly.** Each option needs a redesigned output hub and a stationary carrier. A credible layout would connect the rotating bearing ring to the shank and the fixed ring to a proximal structural link, allowing the motor to supply torque while the bearing carries externally applied radial, axial and overturning loads. The knee stator and thigh connection still need design.

THK's manufacturer documents give shoulders, ring construction, clearances and load equations. RB/RE bearing shoulders must stay outside the raceway area; the width step needs clearance, and fit depends on radial clearance and which ring rotates. RU-H has integral mounting holes. THK lists CAD downloads, but member login is required; no STEP part model was downloaded. These envelopes have not yet been tested against the Hitmonlee knee shell or through joint motion.

## Load selection and limits

THK selects the dynamic equivalent radial load using `Pc = X·(Fr + 2M/dp) + Y·Fa`. For a load ratio `Fa/(Fr + 2M/dp) ≤ 1.5`, `X=1`, `Y=0.45`; above 1.5, `X=Y=0.67`. The corresponding static expression is `P0 = Fr + 0.44·Fa + 2M/dp`. Its static permissible moment is `M0 = C0·dp/2`.

For a pure 100 Nm moment with no radial or axial force, these equations give a static C0/P0 ratio of 9.95 for RB6013H and 8.28 for RU66H. At 200 Nm the ratios fall to 4.98 and 4.14. RB4010 has a smaller pitch circle and lower catalog load ratings, so its package benefit must be weighed against the actual radial, axial and moment load spectrum; no equivalent-moment comparison is provided without those loads. These are arithmetic examples from catalog values, not a knee-load assessment. THK gives a static safety-factor guideline of at least 2 without vibration/impact and 5 with vibration/impact; it recommends 7 or more considering dynamic performance. A robot-specific fall and gait load history is still required.

THK says nominal L10 life uses the basic dynamic C under constant load and appropriate installation and lubrication; life with preload requires consultation. It also cautions that small oscillation angles can inhibit lubrication and cause fretting. That matters for a walking knee, so no lifetime claim follows from the nominal rating alone.

## Next engineering gate

Export the exact configured supplier bearing model after account access, place both races and their fasteners in the native leg assembly, and screen the full pose range against shell, shank arm, motor and access tools. Then calculate Fr, Fa and M from the mass-reconciled robot through gait, sitting, recovery, kick and fall cases. Use supplier fit/preload guidance and include impact and fatigue margins. Decide whether the added hub and bearing preserve appearance and service access before locking the motor choice.

- [THK Cross Roller Ring catalog (RB4010 standard, dimensional/load table, PDF page 3)](https://tech.thk.com/ct/products/pdf/tc_a18_020.pdf)

### Primary manufacturer sources

- [THK RB-H specification catalog](https://tech.thk.com/upload/catalog_claim/pdf/l83e_rbhrehruh.pdf)
- [THK RU-H specification catalog](https://tech.thk.com/upload/catalog_claim/pdf/l83e_rbhrehruh.pdf)
- [THK RB-H product and CAD page](https://www.thk.com/sg/en/products/cross_roller_ring/cross_roller_ring/rb/rb-h/)
- [THK RU product and CAD page](https://www.thk.com/sg/en/products/cross_roller_ring/cross_roller_ring/ru/ru/)
- [THK dynamic life, equivalent load and oscillation guidance](https://www.thk.com/us/en/products/cross_roller_ring/cross_roller_ring/selection/0001/)
- [THK static safety-factor guidance](https://www.thk.com/in/en/products/cross_roller_ring/roller_ring/selection/0001/)
- [THK RB/RE bearing fits](https://www.thk.com/eu/en/products/cross_roller_ring/cross_roller_ring/design/0001/)
- [THK RB/RE housing and shoulder guidance](https://www.thk.com/sg/en/products/cross_roller_ring/cross_roller_ring/design/0002/)

## Compact reference candidate: THK RB4010

The primary THK cross roller catalog lists the **standard RB4010** (no H suffix in this catalog row): 40 mm bore, 65 mm outside diameter, 10 mm width, 51.5 mm roller pitch circle, dynamic radial basic rating 8.33 kN, static radial basic rating 10.6 kN, and mass 0.16 kg. Its tabulated shoulder limits are ds ≤46.5 mm and Dh ≥57.5 mm. The table also reports a 2.5 mm width step; the manufacturer's drawing must govern final interface geometry. The catalog describes the RB construction as a separable outer ring and lists lubrication holes. No supplier STEP was downloaded and no RB4010 H suffix was confirmed.

**Source provenance:** [THK Cross Roller Ring catalog, PDF](https://tech.thk.com/ct/products/pdf/tc_a18_020.pdf), RB dimensional table, printed page A18-23 (PDF page 3/11); retrieved 2026-11-03. SHA-256 of the retrieved PDF: `256b174080c8e38502d1d9a4ab27be33d4d85def0da24349110e5ff02ed1e4c1`. Values above were transcribed from the primary table. This smaller envelope merits a package screen; it is not a bearing selection or load approval.

A 40 mm bearing bore may support a redesigned stepped rotating hub, but the present 44 mm output coupon does not directly fit it. The inner race/hub, outer-race carrier, shoulders, clamps, lubrication access and service clearances remain to be designed. A claimed 120 N·m actuator-axis torque is **not** the bearing's overturning moment. Determine radial/axial forces and overturning moment from robot loads and their lever arms, mass distribution, accelerations, gait, recovery and fall cases before bearing selection or life calculations.





## Integrated-ring reference candidate: THK RU42

The same primary THK catalog lists standard RU42 (no H suffix): 20 mm bore, 70 mm outside diameter, 12 mm width, 41.5 mm roller pitch circle, dynamic radial basic rating 7.35 kN, static radial basic rating 8.35 kN, and 0.29 kg mass. Its shoulder dimensions are ds ≤36 mm and Dh ≥47 mm. The RU mounting-hole table gives inner-ring 6-M3 through holes on PCD28 and outer-ring 6-Ø3.4 through holes with Ø6.5 counterbores 3.3 mm deep on PCD57 (PDF pages 1–2; printed A18-21 and A18-22). This integrated-ring format could avoid the separate outer-bearing clamp arrangement needed by RB4010, but requires two designed carrier plates and a new hub.

The motor coupon currently has six M4 holes on PCD28. Those align coaxially with RU42 inner-ring holes if placed at the same phase; an interface concept would phase the two six-hole circles by 30° to interleave them. This does not establish screw clearance, plate thickness, thread engagement, torque capacity, bearing retention or structural adequacy. RU42's 20 mm bore also requires a shaft/hub change.

Source: [THK Cross Roller Ring catalog](https://tech.thk.com/ct/products/pdf/tc_a18_020.pdf), RU42 dimensions/load row and RU mounting-hole table. Retrieved 2026-11-03; catalog PDF SHA-256 `256b174080c8e38502d1d9a4ab27be33d4d85def0da24349110e5ff02ed1e4c1`. No supplier STEP was downloaded. The package screen uses simplified annular bearing and carrier-plate envelopes and is not a bearing selection/load release.
