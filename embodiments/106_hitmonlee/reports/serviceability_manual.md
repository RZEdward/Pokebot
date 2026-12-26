# 106_hitmonlee — Serviceability, Real STL Conduit & Field Maintenance Audit

**Overall Serviceability Verdict:** `PASS` | **Blocking Issues:** `0`

## 1. Field Battery Quick-Swap Verification (40-Step 3D Swept-Volume + Min-Bottleneck Test)
- **Battery Pack (`battery_pack_13s4p`):** `136.0 mm (W) × 148.0 mm (H)`
- **Minimum Bottleneck Aperture Width (across full battery Z):** `167.95 mm` (at `Z=162.0 mm`, margin `+31.95 mm`)
- **40-Step Swept `-X` Clash:** Rear Clamshell = `0.0%`, Spine = `0.0%`, Electronics = `0.0%`
- **Exterior Open Hatch Bolt Holes (Raycast):** `4/4` · **Hatch-Mounted Vent Mesh:** `True` -> **`PASS`**

## 2. All-Part Manufacturability & Single-Solid Manifold Audit
- **Audited STLs:** `74/74` Watertight · **Single-Solid Supplier STEPs:** `68`
- **Floating-Island & Wall-Floor Gate:** **`PASS`**

## 3. Real 3D STL Axial Conduit & Cable Harness Routing Audit
| Harness Route | Unplugged? | Measured Min Bore | Bundle OD | Fill (<40%) | Bend (Avail/Min) | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Torso -> Shoulder Port (`shoulder_collar_left.stl`) | YES | 74.99 mm | 8.5 mm | 1.3% | 52.0/45.0 mm | PASS |
| Upper Arm 7075-T6 Spine (`upper_arm_spine_7075.stl`) | YES | 12.0 mm | 6.5 mm | 29.4% | 44.0/39.0 mm | PASS |
| Forearm 7075-T6 Spine (`forearm_spine_7075.stl`) | YES | 12.0 mm | 5.2 mm | 18.7% | 38.0/31.2 mm | PASS |
| Thigh 7075-T6 Spine (`thigh_spine_7075.stl`) | YES | 19.2 mm | 9.2 mm | 23.0% | 64.0/55.2 mm | PASS |
| Shank 7075-T6 Spine (`shank_spine_7075.stl`) | YES | 18.0 mm | 6.8 mm | 14.3% | 48.0/40.8 mm | PASS |

## 4. Thermal Airflow Plenum & Louver Alignment Audit
- **Battery-to-Vent Plenum Gap:** `35.7 mm` · **Covers All 4 Louvers:** `True` · **Vent-vs-Hatch Clash:** `0.0%` -> **`PASS`**

## 5. Realistic Field-Replaceable Unit (FRU) MTTR Schedule
| Field-Replaceable Unit | Access Path | Tools & Safety | Limb Teardown? | Realistic MTTR |
| :--- | :--- | :--- | :---: | :---: |
| 13S4P Li-Ion Battery Pack (2.8 kg) | Rear Torso Quick-Swap Hatch (`torso_battery_hatch` w/ integrated `rear_vent_backing`) | 3 mm hex key + 54.6V bus bleed check | No | 4 min |
| Individual CNC 6061-T6 Foot Talon (1 of 3) | Vertical sole M4 access port -> drilled Ø22 mm shank in `ankle_clevis` | 3 mm hex key + Loctite 243 | No | 5 min |
| Exterior Armor Shell (Pauldron / Knee Guard / Hip Cap / Elbow Cuff) | Direct exterior or clamshell service bosses | 2.5 mm or 3 mm hex key | No | 8 min |
| Jetson Orin NX / CAN-FD Hub / Twin 40 mm Blowers (Unified Carrier Tray) | 6x exterior rear-accessible M4x25 clamshell SHCS -> remove `torso_rear_clamshell` | 3 mm + 2.5 mm hex keys, ESD wrist strap, thermal paste, CAN bring-up | Yes | 35 min |
| Smoked Visor Lens / Intel RealSense D435i / Eye OLED PCB | Split torso clamshells -> 4x internal M3 visor bezel bosses | 3 mm + 2.5 mm hex keys + D435i extrinsic calibration target | Yes | 40 min |
| Single Limb Actuator (RS-04 / RS-03 / RS-02 / RS-00) | Hang on gantry hoist -> remove local armor -> heat-release Loctite 243 -> unbolt flange + XT30/CAN-FD | Gantry hoist, 2.5/3/4 mm hex keys, heat gun, torque driver, USB-CAN encoder zeroing laptop | Yes | 60 min |
| Full Active 3-Finger Hand Assembly Swap (Wrist Quick-Disconnect) | 4x M2.5 wrist gauntlet bolts + 3-pin Dynamixel TTL plug | 2.0 mm hex key | No | 10 min |
| Single Internal XC330 Hand Servo + Tendon Re-Stringing | Remove hand assembly -> service palm frame -> re-string & zero XC330 | 2.0 mm hex key, Dynamixel U2D2 + laptop for TTL ID & horn zeroing | No | 35 min |
