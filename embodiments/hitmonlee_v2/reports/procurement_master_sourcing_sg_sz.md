# Hitmonlee V2 (#106) — Master Bilingual Procurement & Sourcing Playbook (Singapore + Shenzhen)

**Status:** 100% Live-Verified Purchasable & Contract-Manufacturable (Zero Fantasy Parts)
**Delivery Hub:** Singapore (Global + Shenzhen Direct via DHL / FedEx / SF Express / Cainiao Air)
**Verified Total Budget:** **`$17,944` USD Base** (**`$20,636` USD** w/ 15% contingency) — OR **`~$16,900` USD Base (`~$19,435` All-In)** when sourcing RobStride actuators direct from the **灵足时代 Taobao Official Enterprise Store**!

---

## 1. Actuators & Dexterous Hands (34 Active DOF)

| BOM ID | Part / Exact MPN | Qty | Verified Unit Price | Ext. USD | Primary English / Global Source | Primary Chinese / Shenzhen Source (Search Terms) | Lead Time to SG | Notes |
|---|---|---:|---:|---:|---|---|---|---|
| **ACT-01** | **RobStride RS-04** (120 Nm, 9:1, 48V, CAN-FD) | 4 | `$255` (`¥1,199–1,599`) | `$1,020` | `www.robstride.com` / Seeed Studio | 淘宝 **灵足时代官方企业店** (`灵足时代 RS04 关节电机 CANFD`) | 5–10d | Confirm CAN-FD firmware + cable pigtails |
| **ACT-02** | **RobStride RS-03** (60 Nm, 9:1, 48V, CAN-FD) | 8 | `$225` (`¥999`) | `$1,800` | `www.robstride.com` / Seeed Studio | 淘宝 **灵足时代官方企业店** (`灵足时代 RS03 关节电机`) | 5–10d | Hips yaw/roll + 4× dual-crank ankles |
| **ACT-03** | **RobStride RS-02** (17 Nm, dual encoder, 48V) | 4 | `$145` (`¥699`) | `$580` | `www.robstride.com` / Seeed Studio | 淘宝 **灵足时代官方企业店** (`灵足时代 RS02 双编码器`) | 5–10d | Shoulder pitch & roll |
| **ACT-04** | **RobStride RS-00** (14 Nm, 10:1, 48V) | 6 | `$125` (`¥598`) | `$750` | `www.robstride.com` / Seeed Studio | 淘宝 **灵足时代官方企业店** (`灵足时代 RS00 关节电机`) | 5–10d | Shoulder yaw, elbow & wrist roll |
| **ACT-05** | **ROBOTIS XC330-T288-T** (0.92 Nm, 11.1V, metal gear) | 12 | `$110` (`¥780`) | `$1,320` | Tribotix (SEA) / ROBOTIS / Generation Robots | 淘宝 **ROBOTIS 官方授权店** (`Dynamixel XC330-T288-T`) | 5–10d | **Do NOT substitute XL330** (plastic gears) |

---

## 2. Power, 200A BMS, 5-Rail Isolated DC-DC & Safety Hardware

| BOM ID | Part / Exact MPN | Qty | Verified Unit Price | Ext. USD | Primary English / Global Source | Primary Chinese / Shenzhen Source | Lead Time to SG | Critical Compliance Notes |
|---|---|---:|---:|---:|---|---|---|---|
| **PWR-01** | **Molicel INR-21700-P45B** (13S4P = 52 cells, 842 Wh) | 52 | `$7.50` | `$390` | Regional UN38.3 Pack Assembler / Element14 SG | 深圳 **定制动力电池厂** (1688/淘宝 `Molicel P45B 13S4P UN38.3 定制`) | 10–18d | **DG Class 9:** Ship as certified UN38.3 assembled pack, NOT loose air-parcel cells! |
| **PWR-02** | **Jiabaida (JBD) 13S 200A Smart BMS** + **Mean Well NPB-450-48** (54.6V Charger) | 1 | `$295` | `$295` | Mean Well SG / Mouser SG | 淘宝 **嘉佰达官方店** (`嘉佰达 JBD 13串 200A 智能保护板 CAN`) | 4–7d | 200A BMS clears 140A cont / 150A fuse; SG Safety Mark 230V BS1363 cord |
| **PWR-03** | **48V PDB PCBA** + **IDEC XN1E** IP65 E-Stop (`$55`) + **Weipu SP21** 30A IP68 Charge (`$12`) + **IMDA 433.92/920MHz RF E-Stop** + **2× 2.0Ω 150W Dump Resistors** + **SHT40** | 1 | `$435` | `$435` | DigiKey SG / Mouser SG / RS SG | 嘉立创 **JLCPCB PCBA** + 淘宝 (`威浦 SP21 航空插头`, `IDEC XN1E 急停`) | 5–10d | **IMDA SG Legal:** 433.92 MHz (≤10 mW) or 920–925 MHz only (NO 915 MHz!) |
| **PWR-04** | **5× Isolated 36–60V DC-DC Bricks** (19V 5A, 11.1V 10A trim, 5V 8A, 12V 3A LC-LiDAR, 12V 12A Lgt/Aud) | 5 | `$92` | `$460` | Mouser SG / DigiKey SG (Mean Well / Cincon / Murata) | 立创商城 **LCSC** / 淘宝 (`金升阳 Mornsun 48V转12V 隔离电源模块`) | 3–7d | Isolates clean sensors & 12V LiDAR from speaker/torch surges |

---

## 3. Contract-Manufactured Structure, Armor, Bellows & Mechanical Hardware

| BOM ID | Part / Contract Process | Qty | Est. USD | Primary Contract Manufacturer (Ships Direct to SG!) | Search / Upload Notes | Lead Time to SG |
|---|---|---:|---:|---|---|---|
| **STR-01** | **66× CNC 6061-T6 / 7075-T6 Structural Parts + Type-III Gunmetal Anodize** + Through-Visor Baffle Tubes | 1 set | `$2,600` | **嘉立创 JLCCNC (`jlc-cnc.com`)** / **PCBWay CNC** (Shenzhen) | Upload native-mm `build/cad_step/*.step` directly; 5-axis 7075 + dark gunmetal anodize | 7–14d |
| **EXT-01** | **Vapor-Smoothed HP MJF PA12 Armor Shells + 2K Satin-Bronze Metallic Finish** | 1 set | `$1,350` | **嘉立创 JLC3DP (`jlc3dp.com`)** / PCBWay 3D + Local SG Auto 2K Paint Shop | Upload `build/print_3mf/*.3mf`; mask internal RF & capacitive touch primer zones | 7–14d |
| **EXT-02** | **SLS TPU 90A Corrugated Bellows + Smoked PC Visor w/ Clear Torch Apertures + EPDM Seals + Gore ePTFE Vents + Shore 40A/65A Pads** | 1 set | `$570` | **JLC3DP (SLS TPU 90A)** + RS SG (Gore ePTFE) + Misumi SG (EPDM O-ring cord) | Direct DHL/FedEx from Shenzhen to SG | 7–12d |
| **BRG-01** | **Angular-Contact & Thin-Section Bearings, Ground Shafts, Aurora Rod Ends, ISO A2-70 Bolts, Brass Inserts & Compression Latches** | 1 set | `$960` | **Misumi Singapore (`sg.misumi-ec.com`)** + RS Singapore + Element14 SG | Exact fastener schedule in `reports/fastener_schedule.json` | 3–7d |

---

## 4. Compute, 360° Multi-Wave Sensors, Tactile Fingers, Living AMOLED Eyes & Tropical Cooling

| BOM ID | Device / Exact MPN | Qty | Verified Unit Price | Ext. USD | English / Global Source | Chinese / Shenzhen Source | Lead Time |
|---|---|---:|---:|---:|---|---|---|
| **CMP-01a** | **Seeed reComputer J4012** (Jetson Orin NX 16GB + 128GB/512GB NVMe) | 1 | `$1,050` | `$1,050` | Seeed Studio / Cytron SG / Mouser SG | 淘宝 **Seeed 矽递科技官方店** (`reComputer J4012 Orin NX 16G`) | 3–7d |
| **CMP-01b** | **Quectel RM520N-GL** M.2 5G + USB3 Key-B Carrier + **Intel AX210** + **u-blox MAX-M10S** + **4-ch USB CAN-FD** + **USB3 Hub** | 1 set | `$300` | `$300` | DigiKey SG / Mouser SG / Seeed Studio | 淘宝 (`移远 RM520N-GL 5G模块`, `USB转CANFD`, `MAX-M10S`) | 3–7d |
| **SEN-01a** | **Intel RealSense D435i** (`82635D435IDK5P`) | 1 | `$350` | `$350` | DigiKey SG / Mouser SG | 淘宝 (`Intel RealSense D435i 深度相机`) | 3–5d |
| **SEN-01b** | **2× RPi Cam Mod 3 Wide** (CSI-2) + **4× Arducam USB-UVC Micro-Cams** (2× Flank, 1× Rear, 1× Right-Wrist GPT-Ada) | 6 | `$34` avg | `$204` | Element14 SG / Cytron SG / Arducam | 淘宝 **Arducam 雅度** (`IMX708 广角`, `USB UVC 微型摄像头`) | 3–7d |
| **SEN-01c** | **Xsens MTi-3** AHRS IMU + **Bosch BMI088** Backup IMU | 1+1 | `$450` | `$450` | DigiKey SG / Mouser SG | 淘宝 (`Xsens MTi-3 惯导模块`) | 3–7d |
| **SEN-02a** | **Unitree 4D LiDAR L2** (75×75×65 mm, 12V, 230 g) | 1 | `$450` | `$450` | Unitree Official / Lazada SG / RobotShop | 淘宝 **宇树科技官方店** (`宇树 4D 激光雷达 L2`) | 4–7d |
| **SEN-02b** | **FLIR Lepton 3.5** (`500-0771-01`, <9 Hz) + **PureThermal Mini** + **12 mm AR/DLC Germanium LWIR Window** | 1 set | `$425` | `$425` | DigiKey SG + SparkFun + Edmund Optics SG | 淘宝 (`红外锗镜片 12mm AR镀膜 8-14um` ¥250) | 4–10d |
| **SEN-02c** | **2× TI IWR6843AOPEVM** (60 GHz 3D Point-Cloud Radar) | 2 | `$175` | `$350` | DigiKey SG / Mouser SG | 淘宝 (`TI IWR6843AOPEVM 60GHz 毫米波雷达`) | 3–7d |
| **SEN-02d** | **2× Qorvo DWM3000** UWB Anchors + Owner Fob + **2× ST VL53L8CX** Glass ToF | 5 | `$25` avg | `$125` | Mouser SG / DigiKey SG | 淘宝 (`DWM3000 UWB 模块`, `VL53L8CX`) | 2–5d |
| **SEN-03a** | **6× Custom 8×12 mm JLCPCB Flex PCBs** (`Melexis MLX90393` + `Bosch BMP390`) + **2× Palm FSR** + **MPR121** | 1 set | `$190` | `$190` | DigiKey SG (`MLX90393ELW`, `BMP390`, `MPR121`) | 嘉立创 **JLCPCB Flex PCBA** (`FPC 柔性电路板贴片`) | 5–7d |
| **SEN-03b** | **8× Tekscan FlexiForce A201-100** (0.203 mm, 51 mm trimmed, epoxy edge-sealed) | 8 | `$21` | `$170` | DigiKey SG / Mouser SG | Mouser SG direct (1–3d free SG courier) | 2–4d |
| **LGT-01a** | **2× Waveshare ESP32-S3-AMOLED-1.64** (`280×456` Living Eyes) + **1× Waveshare 1.5" 128×128 Rear RGB OLED** | 3 | `$28` avg | `$85` | Waveshare / Cytron SG / AliExpress SG | 淘宝 **微雪电子官方店** (`Waveshare 1.64 AMOLED ESP32-S3`) | 3–7d |
| **LGT-01b** | **2× Cree XHP50.3 HI** + **Carclo 10193** + **2× Mean Well LDD-1000H** + **12V WS2814 RGBW COB** + **8W Polyimide Anti-Fog Heater** + **VEML7700** | 1 set | `$160` | `$160` | Mouser SG / DigiKey SG | 淘宝 (`WS2814 12V COB RGBW灯带`, `聚酰亚胺 PI 加热膜`) | 2–6d |
| **LGT-01c** | **Seeed ReSpeaker XMOS XVF3800** 4-Mic Disk + **Visaton K50WP** IP65 Speaker + **TAS5805M** 15W Amp | 1 set | `$110` | `$110` | Seeed Studio / DigiKey SG (`K 50 WP - 8 OHM`) | 淘宝 **Seeed 矽递官方** (`ReSpeaker XVF3800 麦克风阵列`) | 3–7d |
| **WIR-01** | **2× Delta BFB0712HH-A** (`75.7×75.7×25 mm`, `15.3 CFM @ 0.977 inH2O`!) + High-Flex Silicone Harness + Locking JST-GH/XT60 + 3 W/mK TIM + MG 422C Conformal Coat | 1 set | `$495` | `$495` | DigiKey SG (`BFB0712HH-A`) / Mouser SG / RS SG | 淘宝 (`台达 BFB0712HH 7530 鼓风机`, `硅胶超软线`) | 2–6d |
| **RIG-01** | **4040 Extrusion Overhead Safety Gantry + Tether Harness** | 1 | `$500` | `$500` | **Misumi Singapore** (`4040` extrusion) + Local SG Hardware | 淘宝 (`4040 铝型材 龙门架`) | 3–7d |

---

## 5. Pre-Order Singapore Import Checklist (Zero Surprises!)
1. **9% Singapore GST:** Budget 9% import GST on overseas parcels (DigiKey SG & Mouser SG handle DDP/GST cleanly at checkout; Taobao consolidators collect GST automatically).
2. **UN38.3 Lithium-Ion (`PWR-01`):** Order the 13S4P Molicel P45B pack pre-assembled with UN38.3 certificate from a Shenzhen/SG pack builder via DG-approved courier — never ship 52 loose 21700 cells in regular airmail.
3. **FLIR Lepton 3.5 (`500-0771-01`):** Strictly order the `<9 Hz` commercial frame-rate SKU (`500-0771-01`, EAR99 / non-ITAR for Singapore import via DigiKey SG).
4. **IMDA Singapore RF:** Configure the wireless E-stop strictly on **`433.92 MHz (≤10 mW)`** or **`920–925 MHz`** / **`2.4 GHz`** (never US `915 MHz`), and use a **Singapore Safety Mark** 230V/50Hz BS 1363 AC cord on the Mean Well `NPB-450-48` charger.
