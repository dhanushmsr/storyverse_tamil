#!/usr/bin/env python3
"""
=============================================================================
StoryVerse Tamil — Village Tea Shop 3D Environment Builder (Blender bpy)
=============================================================================
Programmatically generates the 3D Village Tea Shop environment:
- Wooden stall frame, rustic counter, corrugated roof
- Brass tea boiler, glass tumblers, biscuit jars
- Village wooden bench
- Mud ground terrain & background coconut trees
- Golden hour village lighting & 9:16 cinematic camera presets

Usage:
    blender -b -P backend/services/blender_3d/scripts/tea_shop_builder.py -- tea_shop.blend
=============================================================================
"""

import sys
import math
from pathlib import Path

try:
    import bpy
    HAS_BPY = True
except ImportError:
    HAS_BPY = False


def clean_scene():
    """Clears existing objects."""
    if not HAS_BPY:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for collection in [bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras]:
        for item in collection:
            collection.remove(item)


def create_material(name: str, base_color: tuple, roughness: float = 0.5, metallic: float = 0.0) -> 'bpy.types.Material':
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    pbr = mat.node_tree.nodes.get("Principled BSDF")
    if pbr:
        pbr.inputs["Base Color"].default_value = base_color
        pbr.inputs["Roughness"].default_value = roughness
        pbr.inputs["Metallic"].default_value = metallic
    return mat


def build_tea_shop_environment(output_blend_path: str = "tea_shop.blend"):
    """Builds the 3D environment with lighting, props, and camera rigs."""
    if not HAS_BPY:
        print("[ERROR] bpy module is required to run tea_shop_builder.py.")
        return False

    clean_scene()
    print("[TEA SHOP BUILDER] Building 3D Village Environment...")

    # 1. Materials
    wood_mat = create_material("M_Wood_Rustic", (0.35, 0.20, 0.12, 1.0), roughness=0.85)
    brass_mat = create_material("M_Brass_Boiler", (0.85, 0.65, 0.20, 1.0), roughness=0.30, metallic=0.85)
    glass_mat = create_material("M_Glass_Tumbler", (0.95, 0.95, 0.98, 1.0), roughness=0.05)
    roof_mat = create_material("M_Tin_Roof", (0.45, 0.48, 0.50, 1.0), roughness=0.60, metallic=0.40)
    mud_mat = create_material("M_Village_Ground", (0.42, 0.28, 0.18, 1.0), roughness=0.95)
    leaf_mat = create_material("M_Palm_Leaves", (0.15, 0.40, 0.12, 1.0), roughness=0.60)

    # 2. Ground Plane (Village Road / Mud Floor)
    bpy.ops.mesh.primitive_plane_add(size=25.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "Env_Ground"
    ground.data.materials.append(mud_mat)

    # 3. Tea Stall Wooden Counter & Posts
    # Countertop
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.2, 0.95))
    counter = bpy.context.active_object
    counter.name = "Shop_Counter"
    counter.scale = (2.2, 0.65, 0.08)
    bpy.ops.object.transform_apply(scale=True)
    counter.data.materials.append(wood_mat)

    # Counter lower wooden planks
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.2, 0.45))
    counter_base = bpy.context.active_object
    counter_base.name = "Shop_Counter_Base"
    counter_base.scale = (2.1, 0.60, 0.90)
    bpy.ops.object.transform_apply(scale=True)
    counter_base.data.materials.append(wood_mat)

    # 4 Support Posts
    for x_pos in [-1.0, 1.0]:
        for y_pos in [0.95, 2.2]:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=2.8, location=(x_pos, y_pos, 1.4))
            post = bpy.context.active_object
            post.name = f"Shop_Post_{x_pos}_{y_pos}"
            post.data.materials.append(wood_mat)

    # Slanted Roof (Tin/Thatched)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.55, 2.85), rotation=(math.radians(12), 0, 0))
    roof = bpy.context.active_object
    roof.name = "Shop_Roof"
    roof.scale = (2.6, 1.6, 0.05)
    bpy.ops.object.transform_apply(scale=True, rotation=False)
    roof.data.materials.append(roof_mat)

    # 4. Tea Stall Props
    # Brass Tea Boiler
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.55, location=(-0.65, 1.2, 1.28))
    boiler = bpy.context.active_object
    boiler.name = "Prop_Tea_Boiler"
    boiler.data.materials.append(brass_mat)

    # Tea boiler chimney tap
    bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.20, location=(-0.65, 1.2, 1.65))
    chimney = bpy.context.active_object
    chimney.name = "Prop_Boiler_Chimney"
    chimney.data.materials.append(brass_mat)

    # Glass Tumblers on Counter
    for i, x_t in enumerate([0.15, 0.32, 0.49]):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.10, location=(x_t, 1.15, 1.04))
        glass = bpy.context.active_object
        glass.name = f"Prop_Tea_Glass_{i+1}"
        glass.data.materials.append(glass_mat)

    # Glass Biscuit Jar
    bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=0.30, location=(0.75, 1.2, 1.15))
    jar = bpy.context.active_object
    jar.name = "Prop_Biscuit_Jar"
    jar.data.materials.append(glass_mat)

    # 5. Wooden Village Bench (For seating / leaning)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.1, -0.4, 0.48))
    bench = bpy.context.active_object
    bench.name = "Prop_Wooden_Bench"
    bench.scale = (0.50, 1.60, 0.06)
    bpy.ops.object.transform_apply(scale=True)
    bench.data.materials.append(wood_mat)

    # Bench Legs
    for y_b in [-0.9, 0.1]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=0.46, location=(-1.1, y_b, 0.23))
        leg = bpy.context.active_object
        leg.name = f"Bench_Leg_{y_b}"
        leg.data.materials.append(wood_mat)

    # 6. Background Coconut Tree Trunks & Foliage
    for x_tree, y_tree in [(-3.5, 4.0), (3.8, 5.2), (-4.2, 7.0)]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=7.0, location=(x_tree, y_tree, 3.5))
        trunk = bpy.context.active_object
        trunk.name = f"Tree_Trunk_{x_tree}"
        trunk.data.materials.append(wood_mat)

        # Fronds at top
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.8, location=(x_tree, y_tree, 7.2))
        fronds = bpy.context.active_object
        fronds.name = f"Tree_Fronds_{x_tree}"
        fronds.scale = (1.5, 1.5, 0.5)
        bpy.ops.object.transform_apply(scale=True)
        fronds.data.materials.append(leaf_mat)

    # 7. Cinematic Lighting (Golden Hour Village Sunset)
    # Key Light (Sun)
    sun_data = bpy.data.lights.new(name="Sun_Golden_Hour", type='SUN')
    sun_data.energy = 4.5
    sun_data.color = (1.0, 0.88, 0.65)  # Warm golden amber
    sun_obj = bpy.data.objects.new("Sun_Light", sun_data)
    bpy.context.collection.objects.link(sun_obj)
    sun_obj.location = (4.0, -3.0, 6.0)
    sun_obj.rotation_euler = (math.radians(52), math.radians(18), math.radians(-35))

    # Fill Light (Sky Ambient)
    fill_data = bpy.data.lights.new(name="Sky_Ambient_Fill", type='SUN')
    fill_data.energy = 1.2
    fill_data.color = (0.65, 0.80, 1.0)  # Soft sky blue
    fill_obj = bpy.data.objects.new("Fill_Light", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (-3.0, 3.0, 5.0)
    fill_obj.rotation_euler = (math.radians(-45), math.radians(-15), math.radians(120))

    # Tea Stall Lantern (Warm Point Light)
    lantern_data = bpy.data.lights.new(name="Lantern_Warm", type='POINT')
    lantern_data.energy = 35.0
    lantern_data.color = (1.0, 0.65, 0.25)
    lantern_obj = bpy.data.objects.new("Lantern_Light", lantern_data)
    bpy.context.collection.objects.link(lantern_obj)
    lantern_obj.location = (0, 1.2, 2.3)

    # 8. Cinematic 9:16 Cameras
    cameras = [
        # Two-Shot (Velu & Stella interaction)
        ("Cam_TwoShot", (0.0, -2.8, 1.55), (math.radians(85), 0, 0), 45.0),
        # Velu Close-Up (Dialogue & reactions)
        ("Cam_Velu_CloseUp", (-0.45, -1.2, 1.62), (math.radians(88), 0, math.radians(-12)), 65.0),
        # Stella Medium Shot (Floating & gesturing)
        ("Cam_Stella_Medium", (0.50, -1.4, 1.50), (math.radians(86), 0, math.radians(10)), 55.0),
        # Wide Establishing Shot
        ("Cam_Wide_Establishing", (0.0, -4.2, 1.70), (math.radians(82), 0, 0), 32.0),
    ]

    for cam_name, loc, rot, focal in cameras:
        cam_data = bpy.data.cameras.new(name=cam_name)
        cam_data.lens = focal
        cam_data.sensor_fit = 'VERTICAL'
        cam_data.sensor_height = 24.0
        cam_obj = bpy.data.objects.new(cam_name, cam_data)
        bpy.context.collection.objects.link(cam_obj)
        cam_obj.location = loc
        cam_obj.rotation_euler = rot

    # Set default camera
    bpy.context.scene.camera = bpy.data.objects.get("Cam_TwoShot")

    # Render Settings for 9:16 vertical video
    bpy.context.scene.render.resolution_x = 1080
    bpy.context.scene.render.resolution_y = 1920
    bpy.context.scene.render.fps = 30

    out_path = Path(output_blend_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"[SUCCESS] Village Tea Shop 3D Environment saved to: {out_path}")
    return True


if __name__ == "__main__":
    blend_out = "tea_shop.blend"
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        if args:
            blend_out = args[0]
    build_tea_shop_environment(blend_out)
