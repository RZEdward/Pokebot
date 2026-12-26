# Hitmonlee V2 — Manufacturable Materials, Finishes & Qualification Gates

**Machine-Readable Authority:** [`embodiments/106_hitmonlee/spec/materials.json`](../../embodiments/106_hitmonlee/spec/materials.json)

> **Qualification Honesty:** PBR studio renders illustrate intended color, metallic contrast, and sheen only. No coating, bellows elastomer, grip pad, or optical visor is qualified for hardware release until physical supplier coupons pass adhesion, abrasion, flex-fatigue, friction, and camera-transmission bench tests.

---

## 1. Material Palette & Manufacturing Processes

| Material ID | Engineering Material & Process | Where Used | Density & Nominal Wall | Mass & Thermal Notes | Hardware Qualification Gate |
|---|---|---|---|---|---|
| **`MAT_BRONZE_PA12`** | HP MJF PA12, chemical vapor-smoothed + 2K epoxy primer + fine-flake **satin bronze metallic** basecoat + 2K satin/matte PU clearcoat | Torso hull, pelvic armor, shoulder pauldrons, bicep/wrist cuffs, knee caps, gauntlet palms, finger shells, armored boots | `1,010 kg/m³` · `2.8 mm` torso/pelvis, `2.5 mm` limbs/boots, `1.8 mm` hands | Includes `+0.14 kg/m²` paint/clearcoat mass allowance in BOM; brass M2/M3 heat-set inserts in `>= 2.0 mm` bosses | Supplier PA12 color/sheen master plaques + ASTM D3359 cross-hatch adhesion + scuff test |
| **`MAT_GUNMETAL_AL`** | CNC 6061-T6 / 7075-T6 Aluminum, glass-bead blasted + **Type-III dark gunmetal/charcoal hard anodize** (`25–40 µm`) | Concentric spherical shoulder & hip sockets, elbow & knee hinge hubs, wrist swivel rings, finger pin-knuckle barrels, internal structural frame | `2,700 kg/m³` · `3.0–4.5 mm` housings/frames, `2.0 mm` knuckle barrels | Acts as heat sink path for adjacent `AK80-9` / `AK60-6` housings; hardcoat prevents galling against TPU bellows | Anodize color-match sample coupon & bearing-bore tolerance inspection |
| **`MAT_CHARCOAL_TPU_BELLOWS`** | Industrial SLS/MJF **TPU 90A–95A** (high-flex bellows) & dyed **dark-charcoal rigid PA12** (ribbed waist collar & `±60°` forearm service clamshell), dry PTFE conditioned | Corrugated spring-coil thigh/shank sleeves, upper-arm bellows, ankle gaiters, fixed waist collar, forearm service clamshell | `1,180 kg/m³` · `2.0 mm` bellows, `2.4 mm` rigid ribbed clamshell | Bellows add zero continuous joint torque drag when sized with generous convolution depth | `>= 100,000`-cycle flex fatigue & pinch-free compression test across full ROM |
| **`MAT_BRUSHED_SILVER_CLAW`** | CNC 6061-T6 brushed clear-anodized aluminum *(lightweight option: metallic-silver coated PA12)* | 3 tapered claws per foot bolted into foot sole chassis | `2,700 kg/m³` (`1,010 kg/m³` PA12 alt) | Both metallic and lightweight PA12 mass options tracked in V2 BOM | Scuff & toe-stub impact durability check |
| **`MAT_VISOR_PC`** | CNC/thermoformed `2.0 mm` **smoked gloss-black polycarbonate** + anti-scratch hardcoat | Recessed curved eye visor covering stereo camera apertures | `1,200 kg/m³` · `2.0 mm` | Flush perimeter gasket keeps dust out of upper core | Optical transmission & distortion check with actual stereo cameras |
| **`MAT_EYE_OPTICS`** | Diffused milky-white acrylic / micro-OLED backlit almond lenses (`5 V`, `< 1.5 W`) | Crisp illuminated white Hitmonlee eyes inside black visor | `1,190 kg/m³` | Isolated optical baffles behind visor prevent LED stray light into stereo cameras | Dark-room camera stray-light & glare bench check |
| **`MAT_GRIP_SILICONE`** | Cast **Shore 40A black silicone** (`2.0 mm` bonded pad, `mu = 0.75`) | Palm & 3-finger distal grasp contact surfaces | `1,120 kg/m³` · `2.0 mm` | Required for `XC330-T288-T` continuous thermal margin on `350 g` cup (`20.7%` stall / `82.9%` cont) | Bench pull/slip test on 67 mm tennis ball & 80 mm / 350 g cup |
| **`MAT_SOLE_RUBBER`** | Vulcanized **Shore 65A nitrile/neoprene** (`4.0 mm` bolted replaceable tread, `mu = 0.85`) | Flat bottom contact surface of armored boots | `1,250 kg/m³` · `4.0 mm` | Mechanically bolted + recessed screws so worn soles swap in 2 minutes | Indoor floor friction & peel test |

---

## 2. Fastener, Insert & Service Hardware Standard
- **Exterior panels & hatches:** ISO A2-70 stainless steel M2 & M3 countersunk / low-profile socket-head screws (black-oxide finish on gunmetal/bronze seams) into brass heat-set inserts (`PA12`) or stainless Heli-Coils (`6061-T6`).
- **Actuator & bearing retention:** Class 10.9/12.9 alloy steel fasteners per CubeMars (`AK80-9` / `AK60-6` / `AK45`) and ROBOTIS (`XC330-T288-T` Detail-B blind-hole `4.5 mm` depth spec) vendor drawings.
- **No permanent adhesives on service paths:** Every battery door, rear core hatch, forearm `±60°` hatch, pauldron, knee shield, dorsal palm cover, and sole tread is strictly mechanically fastened.
