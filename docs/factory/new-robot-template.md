# Onboarding Any of the Original 151 Pokémon to the Pokebot Production Factory

This playbook shows how to take any new robot (`#001 Bulbasaur` → `#151 Mew`) from concept to orderable CNC/3D-print files, 2D blueprints, MuJoCo/Isaac Sim digital twins, and sim-to-real RL policies using the exact same reproducible `pokebot.factory` pipeline proven on `#106 Hitmonlee V2 Metallic`.

---

## 1. Create the New Embodiment Folder
Create `embodiments/<pokedex_id>_<name>/` (for example `embodiments/107_hitmonchan/` or `embodiments/059_arcanine/`) with the standard 6 spec files copied from `embodiments/106_hitmonlee/spec/`:
- `spec/kinematics.json` — height, DOF count, link lengths, joint ROMs, and joint-role names
- `spec/actuators.json` — selected `RobStride RS-00/02/03/04` + `ROBOTIS XC330` or micro-servos
- `spec/power_thermal_comms.json` — battery pack (`13S` 48 V standard), `57 V` OVP brake chopper, CAN bus loading
- `spec/materials.json` — CNC `7075-T6`/`6061-T6`, MJF `PA12`, SLS `TPU 90A`, polycarbonate visor & paint/anodize palette
- `spec/bom_cost_mass.json` — full supplier-backed BOM (`$`, `kg`, vendor links)
- `spec/risk_register.json` — 12-domain physical build risk register

---

## 2. Morphology Archetypes Across the 151
All 151 Pokémon map cleanly onto **4 reusable kinematic families** in `pokebot.factory`:
1. **Bipedal Humanoids** *(Hitmonlee, Hitmonchan, Machamp, Mewtwo, Scyther, Electabuzz, Magmar, Blastoise, Charizard)* — Reuse `cad_library.py` legs, `RobStride` hip/knee/ankle pushrod stack, `XC330` articulated hands, and `pokebot.sim.training` bipedal locomotion envs.
2. **Quadrupeds** *(Bulbasaur, Arcanine, Ninetales, Rapidash, Rhyhorn, Eevee, Persian, Growlithe)* — Reuse `RobStride RS-03`/`RS-02` hip/knee legs in a 12-DOF quadruped chassis + symmetrical sculpted carapace/head shells.
3. **Tracked / Wheeled / Low-CG Biped** *(Pikachu, Snorlax, Jigglypuff, Gengar, Magneton, Electrode)* — Compact `RS-02`/`RS-00` legs or hidden omni-drive base inside sculpted MJF PA12 shell.
4. **Multi-Limb / Winged / Articulated Tail** *(Machamp 4-arm, Scyther blades, Charizard wings/tail, Gyarados spine)* — Compose additional `make_cnc_box_spine` + `make_bellows_sleeve` + `make_robstride_drum` branches directly onto the torso `7075-T6` spine.

---

## 3. Reproducible 6-Step Build & Verification Workflow
1. **Lock 4-View Industrial Concept (`concept/`)**: Generate Front / Side / Back / 3/4 studio turnarounds + isolated pure-white A-pose master; verify eye shape, silhouette, and mechanical joint styling before touching 3D.
2. **Generate Sculpted 3D Master (`sculpt/*.glb`)**: Feed the locked views into Hunyuan3D-2 / TRELLIS 2 / Hyper3D Rodin.
3. **Run Stage 0/1 Engineering & Accounting QA**:
   ```powershell
   conda activate pokebot
   python entrypoints/factory/verify_embodiment_cad.py --robot <robot_id>
   ```
4. **Compile Track A (CNC `.step`) + Track B (Sculpted `.stl`/`.3mf`) + Track C (`CoACD` → MuJoCo MJCF + Isaac Sim URDF) + Blender 5.3 Visual Gate**:
   ```powershell
   conda activate pokebot
   python -m pokebot.factory build embodiments/<robot_id>
   ```
5. **Generate Orderable Procurement Pack & 2D Blueprints**:
   - Emits `reports/order_manifest.json`, `reports/order_bom.csv`, and `reports/blueprints/*_blueprint.png` ready to upload straight to JLCPCB CNC / PCBWay / Xometry.
6. **Human Visual Approval Gate (`training_authority: false` → `true`)**:
   - Inspect all 3 Blender studio sheets (`Hero Turnaround`, `Full Articulation`, `Engineering Close-Ups + X-Ray`) against the *"Would Nintendo sell this?"* standard before unlocking RL training or ordering parts.
