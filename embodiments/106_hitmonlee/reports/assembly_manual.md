# 106 Hitmonlee — Workbench Hex-Key Assembly & Service Manual

**Robot ID:** `106_hitmonlee` · **Mass Target:** `38.0 kg` · **Height:** `1.35 m`

## 1. Required Tools
- 2.0 / 2.5 / 3.0 / 4.0 / 6.0 mm metric hex keys
- Torque screwdriver (0.5–6 Nm) + torque wrench (18 Nm)
- Soldering iron w/ M3 & M4 heat-set tips
- Snap-ring pliers

## 2. Fastener & Hardware Schedule
| Fastener / Hardware | Qty | Tool | Torque | Assembly Locations |
| :--- | :---: | :--- | :---: | :--- |
| M8 × 25 mm Forged Shoulder Bolt & Lifting Bail Hardware (17-4PH / 12.9) | 1 | 6 mm hex key | 18.0 Nm | Gantry lifting O-ring directly into 7075-T6 torso spine crown lug (1×) |
| M5 × 20 mm ISO 4762 SHCS (12.9 Alloy Steel) | 20 | 4 mm hex key | 5.5 Nm | Rigid 7075-T6 torso-to-pelvis waist flange (4×), Foot boots through 14 mm sole plinth into ankle_clevis M5 taps (8×), Ankle/Knee yoke tie bolts (8×) |
| M4 × 25 mm ISO 4762 SHCS (A2-70 Stainless) | 6 | 3 mm hex key | 2.6 Nm | Rear-accessible Torso clamshell perimeter through rear counterbores into front M4 inserts (6×, >=8 mm thread engagement) |
| M4 × 20 mm ISO 4762 SHCS (A2-70 Stainless) | 10 | 3 mm hex key | 2.6 Nm | Rear-accessible Pelvis clamshell bolts (4×), Foot talon vertical cross-lock bolts through sole ports into drilled shanks (6×) |
| M4 × 14 mm ISO 4762 SHCS (A2-70 Stainless) | 34 | 3 mm hex key | 2.6 Nm | Rear battery hatch captive exterior bolts into rear clamshell receivers (4×), Hip caps (8×), Knee guards (4×), RobStride RS-04/RS-03 flanges (18×) |
| M3 × 10 mm ISO 4762 SHCS (A2-70 Stainless) | 36 | 2.5 mm hex key | 1.2 Nm | Shoulder pauldrons (8×), Elbow cuffs (4×), Visor bezel bosses (4×), Blowers/electronics tray (8×), RobStride RS-02/RS-00 flanges (12×) |
| M2.5 × 8 mm ISO 4762 SHCS (A2-70 Stainless) | 22 | 2.0 mm hex key | 0.6 Nm | Wrist gauntlets (8×), Dorsal palm armor plates (6×, 3/hand), Finger joint clevis locks (8×) |
| Brass Heat-Set Threaded Inserts (M3/M4 Ruthex/McMaster) | 54 | Soldering iron + insert tip | — | Installed into PA12 MJF bronze armor bosses (torso, pelvis, pauldrons, hips, knees, elbows, hands) |
| Precision Dowel Pins (Ø3×10 mm & Ø4×12 mm Hardened Steel) | 18 | Light arbor press | — | Clamshell alignment (torso & pelvis), knee guard anti-rotation, foot talon shear alignment |
| EPDM 1.5 mm O-Ring Weather-Seal Cord (IP54) | 2 | Cyanoacrylate splice | — | Torso clamshell seam & rear battery hatch perimeter (rain/splash protection) |
| Loctite 243 (Medium-Strength Blue Threadlocker) | 1 | 10 ml bottle | — | All metal-to-metal aluminum & actuator flange fasteners (NEVER apply to PA12 plastic!) |

## 3. Recommended Workbench Assembly Sequence (Bottom-Up Structural Core -> Clamshell Armor)
1. **Bench Pre-Prep:** Press M3/M4 brass heat-set inserts into all PA12 MJF bronze armor bosses and apply Loctite 243 only to metal-to-metal threads.
2. **Core Skeleton & Pelvis Bridge:** Bolt `torso_spine_7075` directly onto `pelvis_bridge_7075` via the rigid 4× M5 waist flange (matches rigid torso-pelvis weld in MJCF; 0 waist actuators) and slide the flexible thin-walled `waist_bellows` over the central column.
3. **Legs & Closed-Chain Ankles:** Bolt `RS-04` hip/knee drums to `thigh_spine_7075` & `shank_spine_7075`, slide `thigh_bellows` & `shank_bellows` into retention collars, link `ankle_collar_cranks` to `ankle_clevis` via twin `ankle_rod_short/long` pushrods, then seat `foot_*_bronze` + `foot_*_claws` with 4× M5 SHCS per foot.
4. **Arms & Active 3-Finger Hands:** Mount `RS-02` shoulders + `shoulder_collar_*`, `upper_arm_spine_7075`, `RS-00` elbows, `forearm_spine_7075`, `RS-00` wrists, and tendon-routed 3-finger hands (`hand_palm_frame` + `hand_palm_bronze` + articulated phalanges).
5. **Internal Electronics, Audio & Lighting:** Install Jetson Orin NX + PDB + 57 V OVP chopper (`electronics_stack`), twin 40 mm exhaust blowers, `realsense_d435i`, `LGT-01` OLED/5W TIR eye module + recessed monochrome COB halos + 15 W speaker/MEMS mic, and route CAN harnesses straight through the axial bores of all four hollow 7075-T6 limb spines.
6. **Clamshell Closure & Quick-Swap Battery:** Close `pelvis_front_clamshell` + `pelvis_rear_clamshell` (4× M4×20 from exterior rear pockets), close `torso_front_clamshell` (pre-fitted with `visor_left/right` & `eye_left/right`) + `torso_rear_clamshell` (6× M4×25 from exterior rear pockets + EPDM cord), slide in the `13S4P 842 Wh` battery cartridge straight along `-X`, and lock `torso_battery_hatch` (pre-fitted with `rear_vent_backing`) with 4× exterior captive M4×14 screws.

## 4. Per-Zone Joinery & Tool Access Reference
| Zone | Parent Structure | Fastening Method | Service / Tool Access |
| :--- | :--- | :--- | :--- |
| **1. Head Crown, Brow & Recessed Visor Eyes** | `torso_spine_7075` | 4x M3 brass heat-set inserts molded into internal visor perimeter bosses + cast smoked PC lens seated with 1.0 mm EPDM dust gasket; 2x Waveshare 2.41in AMOLED (450x600, 36.7x49.0mm active) seated behind 40x50 mm backing windows + 2x Ø18 mm outer-corner 5W Cree XHP50.3 HI TIR torch baffle ports. | Internal access through rear torso battery/service hatch & front/rear vertical split seam (M4 hex key). |
| **2. Rear Torso, Lifting O-Ring, Battery Hatch & Cooling Louvers** | `torso_spine_7075` | Front/Rear 2-piece clamshell bolted via 6x rear-accessible counterbored M4x25 SHCS into PA12 front-clamshell M4 heat-set inserts; passive battery hatch secured by 4x exterior counterbored captive M4x14 SHCS into rear-clamshell M4 insert receivers (with rear_vent_backing + flush passive smoked lens rear_oled_window_smoked at Z=338 mm — ZERO wires or PCBs on the removable door!); Waveshare 1.5in OLED bolted rigidly onto stationary internal carrier rear_oled_module_fixed strictly above the Z=310 mm battery bay; 17-4PH forged lifting O-ring threaded M8 directly into 7075-T6 spine crown tie beam (SF >= 5.0). | Rear battery door lifts off in <20 s for hot-swap 13S4P pack removal; rear blowers tucked +27 mm forward inside recessed exhaust plenum. |
| **3. Shoulders, Pauldrons & Upper-Arm Collar Interface** | `shoulder_collar_left` | Pauldron bolts via 4x M3 SHCS + heat-set inserts to RS-02 outer rotor flange; upper-arm TPU 90A bellows seats into machined 3 mm retention groove on dark-gunmetal shoulder collar. | 2-piece clamshell or slip-over outer cap fastened from inner collar rim before sliding upper-arm bellows up. |
| **4. Elbows, Hinge Shroud & Forearm Bellows Collar** | `forearm_spine_7075` | 2-piece bolted bronze cuff (2x M3 lateral SHCS into 7075-T6 elbow clevis ears); top and bottom machined dark-gunmetal bellows clamping rings retain upper-arm & pewter forearm TPU sleeves. | Outer/rear armor half bolts onto forearm clevis after RS-00 elbow drum is pinned; full hex-key access from rear. |
| **5. Gauntlet Wrists, Mechanical Palm & Active 3-Finger Hands** | `hand_palm_frame` | Wrist gauntlet bolts to RS-00 wrist-roll flange (4x M2.5); bronze dorsal palm shield bolts to 6061-T6 inner palm chassis (3x M2.5); each phalanx rides on Ø4 mm stainless shoulder pins with Dyneema tendon routing inside hollow channels. | Removable dorsal bronze palm cover exposes XC330 tendon spools and knuckle pins for rapid field maintenance. |
| **6. Corrugated Waist Bellows & Tapered Pelvis Armor** | `pelvis_bridge_7075` | Front + Rear 2-piece bronze pelvis clamshell bolted via 4x M4 SHCS into 7075-T6 pelvis bridge bosses; waist TPU bellows clamped top & bottom in machined flanged retention grooves. | Front and rear pelvis shells split cleanly along the lateral midline (Y-plane) for 4-bolt removal without disassembling legs. |
| **7. Outer Hip Caps, Hip Shrouds & Thigh Bellows** | `hip_shroud_left` | Outer bronze hip cap bolts directly onto RS-04 hip-pitch rotor flange (4x M4); machined dark-gunmetal hip shroud clamps top end of corrugated thigh TPU bellows. | Direct outward bolt-on removal of bronze hip dome exposes RS-04 CAN connector and encoder zeroing port. |
| **8. Sculpted Knee Guards & Closed-Chain Rear Ankle Pushrods** | `ankle_collar_cranks` | Beveled bronze knee shield bolts via 2x M4 SHCS + dowel pins to front faces of knee yoke; twin rear two-stage 7075-T6 pushrods pin via M5 spherical rod ends between rear knee yoke and heel clevis ears. | Front knee cap unbolts with 2 M4 screws for immediate RS-04 knee servicing; rear pushrods detach via 2 M5 clevis bolts. |
| **9. Sculpted Bronze Foot Boots, 3 Curved Talons & Rubber Sole** | `ankle_clevis` | Hollow sculpted bronze boot drops over 7075-T6 ankle clevis + sole core and bolts upward via 4x M5 counterbored SHCS from bottom sole plate; 3 discrete CNC 6061-T6 talons seat in recessed bronze toe sockets and bolt via 3x M4 SHCS from underneath; Shore 65A rubber tread bonds to bottom sole plate. | Bottom-up M5 sole plate bolting gives clean exterior bronze with zero exposed top fasteners; individual talons replaceable in 2 min. |

## 5. Automated DFM Containment & Split-Clamshell Verification
- **Overall DFM Audit:** `PASS` (`6` containment checks, `5` watertight split clamshells)
- `battery_pack_13s4p` inside `torso_monocoque_bronze`: `PASS` (max outside hull = `0.0 mm`, limit `1.5 mm`)
- `electronics_stack` inside `torso_monocoque_bronze`: `PASS` (max outside hull = `0.0 mm`, limit `1.5 mm`)
- `rear_vent_backing` inside `torso_monocoque_bronze`: `PASS` (max outside hull = `0.0 mm`, limit `1.5 mm`)
- `torso_spine_7075` inside `torso_monocoque_bronze`: `PASS` (max outside hull = `0.0 mm`, limit `2.0 mm`)
- `pelvis_bridge_7075` inside `pelvis_armor_bronze`: `PASS` (max outside hull = `0.0 mm`, limit `2.0 mm`)
- `hand_palm_frame` inside `hand_palm_bronze`: `PASS` (max outside hull = `0.0 mm`, limit `2.5 mm`)
