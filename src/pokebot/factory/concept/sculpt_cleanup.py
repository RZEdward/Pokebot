"""
Pokebot Production Factory — Stage 2.5 Master Sculpt Cleanup & Blender Cycles Studio Preview

Run via Blender 5.3 headless:
  blender --background --python src/pokebot/factory/concept/sculpt_cleanup.py -- <raw_glb> <out_clean_glb> <out_render_dir> <tag>

Performs:
  1. Normalize to robotics frame (+X forward, +Y left, +Z up, height = 1.35 m, sole Z = 0)
  2. Drop stray tiny disconnected artifacts (keep main body component)
  3. Exact bilateral Y-mirror symmetry via Blender Bisect + Mirror modifier
  4. Gentle Corrective Smooth / Laplacian fairing (eliminates clay ripples while preserving seams)
  5. Export cleaned `.glb`
  6. Render 4-view (Front, 3/4, Side, Rear) in BLENDER CYCLES with real procedural studio softbox HDRI reflections!
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


def setup_cycles_studio_world(scene):
    """Build a crisp procedural dark-and-bright studio softbox reflection dome so metals look truly metallic."""
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    world = bpy.data.worlds.new("CyclesStudioDome")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.96, 0.96, 0.97, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0

    # Reflection dome (seen by metallic reflections, NOT camera rays -> pure white background + rich specular reflections!)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.045, 1.0)  # dark horizon band for crisp metal contrast
    e1 = ramp.color_ramp.elements.new(0.32)
    e1.color = (0.14, 0.13, 0.12, 1.0)
    e2 = ramp.color_ramp.elements.new(0.55)
    e2.color = (0.95, 0.92, 0.88, 1.0)  # bright warm overhead softbox band!
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.30, 1.0)

    bg_refl = nt.nodes.new("ShaderNodeBackground")
    bg_refl.inputs["Strength"].default_value = 1.45

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg_refl.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_refl.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    raw_glb = Path(argv[0]).resolve()
    out_clean_glb = Path(argv[1]).resolve()
    out_render_dir = Path(argv[2]).resolve()
    tag = argv[3]
    out_clean_glb.parent.mkdir(parents=True, exist_ok=True)
    out_render_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup_cycles_studio_world(scene)

    # Import raw Hunyuan3D GLB
    bpy.ops.import_scene.gltf(filepath=str(raw_glb))
    meshes = [o for o in scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = "Hitmonlee_Sculpt_Clean"

    # Apply existing import transform so geometry is in world Z-up coordinates
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Keep only the largest connected mesh island (removes any floating specks/strands!)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    islands = []
    for v in bm.verts:
        if v.index in visited:
            continue
        stack = [v]
        comp = []
        visited.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index)
                    stack.append(ov)
        islands.append(comp)
    if len(islands) > 1:
        biggest = max(islands, key=len)
        keep_set = {v.index for v in biggest}
        del_verts = [v for v in bm.verts if v.index not in keep_set]
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
        print(f"Stage 2.5: Dropped {len(islands)-1} stray island(s), kept {len(biggest)} verts")

    # Normalize to height = 1.35 m, centered X/Y, sole on Z = 0, facing +X (after checking orientation)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    h = max(max_z - min_z, 1e-6)
    s = 1.35 / h
    cx, cy = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)
    for v in bm.verts:
        v.co = Vector(((v.co.x - cx) * s, (v.co.y - cy) * s, (v.co.z - min_z) * s))

    # Detect front axis: in Blender glTF import, Hunyuan3D faces -Y (width along X, depth along Y) -> rotate +90 Z so +X is front!
    ext_x = (max_x - min_x) * s
    ext_y = (max_y - min_y) * s
    if ext_x > ext_y * 1.15:
        rot = Matrix.Rotation(math.pi / 2.0, 4, "Z")
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    # Exact Bilateral Symmetry across Y=0 (keep left Y >= 0, mirror cleanly to right Y <= 0!)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.bisect(plane_co=(0.0, 0.0, 0.0), plane_no=(0.0, 1.0, 0.0), clear_inner=True, clear_outer=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    mir = obj.modifiers.new("ExactSymmetry", "MIRROR")
    mir.use_axis = (False, True, False)
    mir.use_clip = True
    mir.merge_threshold = 0.0008
    bpy.ops.object.modifier_apply(modifier=mir.name)

    # Gentle volume-preserving Corrective Smooth to remove AI clay ripple while preserving sharp bevels & seams!
    sm = obj.modifiers.new("Fairing", "CORRECTIVE_SMOOTH")
    sm.factor = 0.45
    sm.iterations = 6
    sm.smooth_type = "LENGTH_WEIGHTED"
    bpy.ops.object.modifier_apply(modifier=sm.name)

    for p in obj.data.polygons:
        p.use_smooth = True

    # Apply rich brushed satin anodized bronze Cycles material for studio preview
    mat = bpy.data.materials.new("SatinAnodizedBronze")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.36, 0.225, 0.14, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.86
    bsdf.inputs["Roughness"].default_value = 0.27
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.18
        bsdf.inputs["Coat Roughness"].default_value = 0.16
    obj.data.materials.clear()
    obj.data.materials.append(mat)

    # Export cleaned symmetrized .glb (ready for trackpad browser viewer AND Stage 4 CAD fitting!)
    bpy.ops.export_scene.gltf(filepath=str(out_clean_glb), export_format="GLB", use_selection=True)
    print(f"Exported cleaned Stage 2.5 GLB: {out_clean_glb} ({len(obj.data.polygons)} faces)")

    # Studio shadow-catcher floor (soft contact shadow on pure white!)
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0, -0.001))
    fl = bpy.context.active_object
    fl.is_shadow_catcher = True

    # 3-point Cycles softboxes
    def add_area(name, loc, rot_deg, energy, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_area("KeySoftbox", (2.1, -1.7, 2.3), (48, 0, 50), 220, 1.6, (1.0, 0.96, 0.91))
    add_area("FillSoftbox", (1.6, 2.2, 1.4), (66, 0, -52), 110, 2.2, (0.92, 0.96, 1.0))
    add_area("RimSoftbox", (-2.2, 0.3, 2.1), (54, 0, 172), 180, 1.8, (1.0, 0.98, 0.95))

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 85.0
    cam = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def aim(loc):
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector((0.0, 0.0, 0.675)) - cam.location).to_track_quat("-Z", "Y").to_euler()

    for vname, pos in (
        ("front", (3.35, 0.0, 0.70)),
        ("hero34", (2.55, -2.05, 0.74)),
        ("side", (0.0, -3.35, 0.70)),
        ("rear", (-3.35, 0.0, 0.70)),
    ):
        aim(pos)
        scene.render.filepath = str(out_render_dir / f"{tag}_{vname}.png")
        bpy.ops.render.render(write_still=True)

    print("Rendered 4 Cycles studio views for", tag)


if __name__ == "__main__":
    main()
