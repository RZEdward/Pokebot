# Ankle roll bearing options: catalog evidence and first-pass load screen

> **Status:** Catalog and load-scenario research. Use the [ankle integration screen](ankle-bearing-integration-screen.md) for current CAD package evidence; earlier 6203/RU42 grids below remain comparison studies, not a selected mechanism.

**Status:** screening only. No bearing, bearing fit, shaft, retention scheme, or ankle load case is selected or released. The current Ø16 shaft / 17 mm ring ID is a packaging proxy, not a qualified support design.

## Design question

The roll axis is currently modeled along +X near Y=170 mm, Z=115 mm; the pitch axis is along +Y near X=−32.484 mm, Z=145 mm. The foot envelope is wider than the shaft, but the available axial stack and the proper ground reaction wrench are not yet established. A support must carry the ground reaction and overturning moment into the shank structure; the actuator's 72 N·m roll torque is a drive output, **not** the bearing's overturning load.

For a point-contact screening example, let a transverse ground force `Fr` act at perpendicular offset `e` from the roll support, giving `M = Fr·e`. The requested hypothetical cases produce 15, 30, 50, and 100 N·m. These are scenario inputs only; they are not inferred robot weight, gait loads, impact loads, or validated design loads.

## Manufacturer candidates

| Candidate | Manufacturer data | Packaging implication | Main limitation |
|---|---|---|---|
| **Paired NTN-SNR 6003** | 17×35×10 mm; mass 0.035 kg each; dynamic C 6.3 kN; static C0 3.25 kN. [NTN-SNR 6003 product record](https://eshop.ntn-snr.com/en/product/6003-SNR/6003) | Retains a 17 mm journal; 20–40 mm bearing-center spacing means 30–50 mm axial bearing span before shoulders, seals, spacers, and retention. Pair mass 0.070 kg. | Lower capacity; the two-bearing pair needs a stiff housing, controlled fit/preload or clearance, and a defined fixed/floating arrangement. Catalog C/C0 are per bearing, not pair ratings. |
| **Paired NSK 6203** | 17×40×12 mm; mass approx. 0.067 kg each; Cᵣ 10.5 kN; C₀ᵣ 4.8 kN. [NSK 6203 manufacturer record](https://www.nsk.com/eu-en/engineering/6203-apn.html) | Same 17 mm journal with a 5 mm larger OD and 2 mm greater width than 6003. Pair mass 0.134 kg. | More radial envelope and mass; same housing, alignment, fit, and paired-load-distribution work remains. |
| **THK RU42 integrated crossed-roller ring** | d=20, D=70, B=12 mm; dp=41.5 mm; C=7.35 kN, C0=8.35 kN, mass 0.29 kg. [THK RU catalog dimensional table](https://tech.thk.com/upload/catalog_claim/pdf/THK_TIMTOS2023_MobileGuidebook_web.pdf), [THK load equations](https://tech.thk.com/en/products/pdf_download.php?file=E_18_CrossRollerRing.pdf) | One thin, integrated ring provides a manufacturer-defined moment calculation and mounting rings; needs a 20 mm shaft/bore and a 70 mm mounting diameter. Its outer diameter may fit the foot width, but must be checked against the actual foot/shroud and cable path. | 4.1× the mass of the 6203 pair; mounting rigidity, bolt pattern, shaft step, tolerance, seal, and oscillatory-life suitability still need engineering. C and C0 alone do not establish permissible assembled loads. |
| **JTEKT Koyo 7203BDB matched angular-contact pair (40°)** | Pair d=17, D=40, total B=24 mm; Cᵣ=19.0 kN, C₀ᵣ=10.1 kN, mass 0.140 kg; catalog load-center spread `a=36.3 mm`. The individual 7203B is 17×40×12 mm, Cᵣ=11.7 kN, C₀ᵣ=5.05 kN, mass 0.070 kg, individual `a=18.2 mm`. [JTEKT 7203BDB pair record](https://www.jtekt.co.jp/products/bearing/en/p/detail/?pno=7203BDB), [JTEKT individual 7203B record](https://koyo.jtekt.co.jp/en/products/detail/?pno=7203B) | Same 17 mm bore and 40 mm OD as the 6203, with 24 mm nominal pair width. The paired contact pressure-cone centers extend to 36.3 mm apart although the physical pair is 24 mm wide. DB (back-to-back/O) is the suitable orientation to investigate for moment stiffness. | Strong geometry candidate, but the table's matched-pair rating is not an assembled-joint moment allowable. It creates axial components internally; preload/clearance variant, fits, clamping, shoulder geometry, and resulting equivalent loads need to be specified and checked. |

THK's cited standard RB table starts at RB2008 (20 mm bore, 36 mm OD, 8 mm width, 0.04 kg, C=3.23 kN, C0=3.1 kN); there is no 17 mm bore RB option in that table. This is a very compact separate-ring candidate if changing the shaft to 20 mm is acceptable, but its lower catalog capacity and separate ring mounting make it a secondary experiment, not a recommendation. [THK RB catalog table](https://tech.thk.com/en/products/pdfs/en_a18_024.pdf).

## Hypothetical support-load screen

### Paired deep-groove bearings

For a symmetric, rigid two-bearing support with center spacing `s`, a simple statics estimate for the more-loaded bearing is:

`Rmax ≈ Fr/2 + M/s`, where `M = Fr·e`.

The table below applies this idealized estimate separately to each 6003 or 6203 bearing. This omits axial load, dynamics, uneven stiffness, shaft/housing deflection, clearance/preload, misalignment, shock, and detailed load-zone calculation. `C0/Rmax` is only a catalog static-rating ratio—not a certified safety factor for a robot joint.

| Hypothetical Fr | Offset e | M | Bearing spacing s | Estimated max reaction per bearing | 6003 C0 / reaction | 6203 C0 / reaction |
|---:|---:|---:|---:|---:|---:|---:|
| 300 N | 50 mm | 15 N·m | 20 mm | 900 N | 3.61 | 5.33 |
| 300 N | 50 mm | 15 N·m | 40 mm | 525 N | 6.19 | 9.14 |
| 300 N | 100 mm | 30 N·m | 20 mm | 1,650 N | 1.97 | 2.91 |
| 300 N | 100 mm | 30 N·m | 40 mm | 900 N | 3.61 | 5.33 |
| 1,000 N | 50 mm | 50 N·m | 20 mm | 3,000 N | 1.08 | 1.60 |
| 1,000 N | 50 mm | 50 N·m | 40 mm | 1,750 N | 1.86 | 2.74 |
| 1,000 N | 100 mm | 100 N·m | 20 mm | 5,500 N | 0.59 | 0.87 |
| 1,000 N | 100 mm | 100 N·m | 40 mm | 3,000 N | 1.08 | 1.60 |

The high-force/long-offset cases show why bearing spacing and local structure matter: a Ø17 mm journal with only 20 mm support spacing leaves little static rating margin in this simplified model. A pair cannot be treated as one bearing with doubled capacity; the moment creates opposite reactions, with peak load depending strongly on spacing and housing stiffness.

### THK RU42 crossed roller

With axial force provisionally set to zero, THK's catalog equations give dynamic equivalent radial load `Pc = X(Fr + 2M/dp)` and static equivalent radial load `P0 = Fr + 2M/dp`, where `dp=41.5 mm`; in these cases `X=1`. Its catalog static permissible moment is `M0=C0·dp/2 = 173 N·m` (a component catalog relation, not the same as a full assembly allowable moment).

| Hypothetical Fr | Offset e | M | RU42 static-equivalent P0 | C0/P0 | Dynamic Pc / C |
|---:|---:|---:|---:|---:|---:|
| 300 N | 50 mm | 15 N·m | 1.023 kN | 8.16 | 0.139 |
| 300 N | 100 mm | 30 N·m | 1.746 kN | 4.78 | 0.238 |
| 1,000 N | 50 mm | 50 N·m | 3.410 kN | 2.45 | 0.464 |
| 1,000 N | 100 mm | 100 N·m | 5.819 kN | 1.43 | 0.792 |

THK's general guidance gives minimum static safety factor around 2 without vibration/impact and 5 with vibration/impact; it recommends 7 or above when considering dynamic performance. Thus the 1,000 N / 100 mm scenario is already below 2 on the simple catalog static screen, and the 1,000 N / 50 mm case is below 5. That does **not** reject RU42: the hypothetical loads are not approved design loads and actual geometry, axial force, impact, mounting stiffness, and duty remain unknown. It does mean the catalog ratings must be checked against the eventual measured/derived wrench envelope with appropriate margin.

## Additional matched angular-contact screen

JTEKT's `a=36.3 mm` for 7203BDB is explicitly the **load-center spread** for the matched DB pair. It is the separation of the effective pressure-cone centers shown in the manufacturer's bearing geometry, not the bearing center-plane spacing or the 24 mm pair width. For a simple first statics estimate only, a transverse overturning moment gives a couple of `M/a` between those load centers. If the direct radial force is shared equally, a rough peak radial component is `Fr/2 + M/a`.

| Hypothetical Fr | Offset e | M | Rough 7203BDB peak radial component `Fr/2+M/a` | 6203 pair estimate with 25 mm physical center spacing | Change in rough peak component |
|---:|---:|---:|---:|---:|---:|
| 300 N | 50 mm | 15 N·m | 0.563 kN | 0.750 kN | −25% |
| 300 N | 100 mm | 30 N·m | 0.976 kN | 1.350 kN | −28% |
| 1,000 N | 50 mm | 50 N·m | 1.877 kN | 2.500 kN | −25% |
| 1,000 N | 100 mm | 100 N·m | 3.255 kN | 4.500 kN | −28% |

This statics comparison supports testing the angular-contact package in CAD: the rated pair has a documented effective load-center spread and should reduce the couple reaction compared with 25 mm separated supports without increasing OD. It does **not** establish a 25–28% improvement in bearing life or safety factor. JTEKT explains that radial loading of opposed angular-contact bearings generates axial components and provides pair-specific equivalent radial-load equations using the resulting combined radial and axial loads. Those equations, the actual external wrench, and preload have to be applied before rating the pair. The 10.1 kN `C0r` is the matched-pair catalog static radial load rating; it must not be divided by the rough radial component above to claim a moment safety factor.

For the bearing order, `7203BDB` means a matched back-to-back pair. It does not, by itself, establish which clearance/preload grade is supplied for this application. JTEKT says preloaded matched pairs have their clearance pre-adjusted and are fixed with a nut; its preload guidance says preload depends on intended application and must account for fit, mounting, wear-in, lubrication, friction, heat, and life. Confirm exact preload/clearance code and mounting instructions with the manufacturer before finalizing the shaft shoulder, locknut, or carrier. JTEKT also lists matched-pair misalignment as not allowed in its general catalog: the shank/foot carrier must hold coaxial seats with tight alignment.

## Recommendation for the next CAD study

Keep the alternative envelopes under comparison:

1. **JTEKT 7203BDB matched angular-contact pair** as the first alternative to CAD-check against the existing ankle envelope. It preserves the 17 mm bore and 40 mm OD and documents an effective 36.3 mm load-center spread. Model the manufacturer-defined DB pair, retain the pair's axial preload with a serviceable nut/shoulder arrangement, and preserve alignment.
2. **Paired 6203 (and a narrower 6003 comparison)** as lower-cost/simple radial support references with a deliberate 30–40 mm physical support span and stiff carrier. These preserve the 17 mm shaft concept but require the housing to create the bearing spacing and resolve axial location.
3. **RU42 integrated ring** as a single-ring alternative around a 20 mm shaft, sized against the real foot shroud. It packages combined-load support in a compact axial stack and provides explicit catalog moment-load equations, at the cost of radial footprint, mass, and precision mounting.

Model both CAD packages with rings, shaft shoulders, retainers, fasteners, actuator output interface, boot/skin, service access, and cable routing. Then derive the actual ankle wrench from the robot's mass properties and intended contact/impact envelope, calculate bearing loads and fatigue/static factors, and validate fits and alignment. Do not use actuator torque as the bearing moment or treat these scenario calculations as load qualification.

## Source and scope notes

- Sources are manufacturer/technical catalog pages above; no CAD file or catalog PDF was downloaded for this note, so there are no local source hashes.
- NTN-SNR and NSK provide dimensions and catalog C/C0 on product records. THK provides the RU series load table and its cross-roller-ring load equations. Ratings are manufacturer reference values; temperature, oscillatory motion, contamination, lubrication, fit, mounting stiffness, and impacts can reduce actual life/capacity.
- JTEKT's primary product pages provide exact individual and matched-pair geometry, load-center spread, ratings, and mass. Its general catalog provides matched-pair arrangement and combined-load guidance. No JTEKT ordering code/preload grade has been chosen.
- This report does not change the CAD or the current proxy-bearing model. It is input for a bounded geometry study only.
