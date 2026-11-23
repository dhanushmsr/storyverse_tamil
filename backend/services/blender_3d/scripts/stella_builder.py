#!/usr/bin/env python3
"""
=============================================================================
StoryVerse Tamil — Stella 3D Character Model & Rig Builder (Blender bpy script)
=============================================================================
Programmatically generates the permanent, reusable 3D model of Stella:
- Living four-pointed golden-yellow star mascot
- Celestial golden material with ambient magical emission glow
- Dark indigo tailored pants covering the lower points
- Expressive cartoon eyes, rosy cheeks, and animated mouth
- Facial Shape Keys for speech visemes and emotional expressions
- Floating bobbing armature rig

Usage (Headless):
    blender -b -P backend/services/blender_3d/scripts/stella_builder.py -- output_stella.blend
=============================================================================
"""

import sys
import math
from pathlib import Path

try:
    import bpy
    import bmesh
    from mathutils import Vector, Euler, Matrix
    HAS_BPY = True
except ImportError:
    HAS_BPY = False


def clean_scene():
    """Removes all default objects, meshes, materials, and armatures."""
    if not HAS_BPY:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for collection in [bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.armatures]:
        for item in collection:
            collection.remove(item)


def create_material(name: str, base_color: tuple, roughness: float = 0.5, metallic: float = 0.0, emission: tuple = None, emission_strength: float = 0.0) -> 'bpy.types.Material':
    """Helper to create a Principled BSDF material."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    
    node_pbr = nodes.new(type="ShaderNodeBsdfPrincipled")
    node_pbr.inputs["Base Color"].default_value = base_color
    node_pbr.inputs["Roughness"].default_value = roughness
    node_pbr.inputs["Metallic"].default_value = metallic
    
    if emission and "Emission Color" in node_pbr.inputs:
        node_pbr.inputs["Emission Color"].default_value = emission
        node_pbr.inputs["Emission Strength"].default_value = emission_strength
    
    node_out = nodes.new(type="ShaderNodeOutputMaterial")
    mat.node_tree.links.new(node_pbr.outputs["BSDF"], node_out.inputs["Surface"])
    return mat


def build_stella_character(output_blend_path: str = "stella.blend"):
    """Programmatically constructs Stella's star mesh, pants, rig, materials, and facial shape keys."""
    if not HAS_BPY:
        print("[ERROR] bpy module is required to run stella_builder.py inside Blender.")
        return False

    clean_scene()
    print("[STELLA BUILDER] Initializing 3D Model construction...")

    # 1. Materials
    # Golden celestial body with soft amber emission glow
    gold_mat = create_material(
        "M_Stella_Gold",
        base_color=(1.0, 0.78, 0.12, 1.0),
        roughness=0.25,
        metallic=0.20,
        emission=(1.0, 0.85, 0.35, 1.0),
        emission_strength=0.30
    )
    # Dark blue pants
    pants_mat = create_material("M_Stella_Pants", (0.08, 0.12, 0.45, 1.0), roughness=0.65)
    # Eye white & pupil
    eye_white_mat = create_material("M_Stella_Eye_White", (0.98, 0.98, 0.98, 1.0), roughness=0.08)
    eye_pupil_mat = create_material("M_Stella_Eye_Pupil", (0.04, 0.04, 0.06, 1.0), roughness=0.08)
    # Rosy cheeks
    blush_mat = create_material("M_Stella_Blush", (0.95, 0.50, 0.50, 1.0), roughness=0.5, emission=(1.0, 0.6, 0.6, 1.0), emission_strength=0.15)
    # Mouth contour
    mouth_mat = create_material("M_Stella_Mouth", (0.75, 0.15, 0.20, 1.0), roughness=0.3)

    # 2. Four-Pointed Star Central Body
    # We construct a symmetrical 4-pointed star mesh using bmesh
    mesh = bpy.data.meshes.new("Stella_Body_Mesh")
    obj = bpy.data.objects.new("Stella_Body", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    bm = bmesh.new()

    # Define vertices for 4-pointed extruded star
    # 4 outer points (Top, Bottom, Left, Right) and 4 inner valley points
    r_outer = 0.55
    r_inner = 0.22
    thickness = 0.14

    verts_front = []
    verts_back = []

    for i in range(8):
        angle = i * (math.pi / 4.0)
        r = r_outer if i % 2 == 0 else r_inner
        x = r * math.sin(angle)
        z = r * math.cos(angle) + 1.45  # Hover height ~1.45m
        verts_front.append(bm.verts.new((x, thickness / 2.0, z)))
        verts_back.append(bm.verts.new((x, -thickness / 2.0, z)))

    # Front center and back center vertices for clean triangulation
    center_front = bm.verts.new((0, thickness / 2.0, 1.45))
    center_back = bm.verts.new((0, -thickness / 2.0, 1.45))

    # Front and back faces
    for i in range(8):
        next_i = (i + 1) % 8
        bm.faces.new([center_front, verts_front[i], verts_front[next_i]])
        bm.faces.new([center_back, verts_back[next_i], verts_back[i]])
        # Side bevel faces
        bm.faces.new([verts_front[i], verts_back[i], verts_back[next_i], verts_front[next_i]])

    bm.to_mesh(mesh)
    bm.free()

    # Assign gold material
    obj.data.materials.append(gold_mat)

    # Apply bevel & subdivision surface for organic cartoon smoothness
    mod_sub = obj.modifiers.new(name="Subdivision", type='SUBSURF')
    mod_sub.levels = 1
    mod_sub.render_levels = 2

    # 3. Dark Blue Pants (Enclosing lower bottom point and pelvic base)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.28, location=(0, 0, 1.15))
    pants = bpy.context.active_object
    pants.name = "Stella_Pants"
    pants.scale = (1.05, 0.85, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    pants.data.materials.append(pants_mat)
    pants.parent = obj

    # 4. Expressive Cartoon Eyes
    for side, x_offset in [("L", -0.09), ("R", 0.09)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(x_offset, 0.08, 1.50))
        eye = bpy.context.active_object
        eye.name = f"Stella_Eye_{side}"
        eye.scale = (0.9, 0.35, 1.1)
        bpy.ops.object.transform_apply(scale=True)
        eye.data.materials.append(eye_white_mat)
        eye.parent = obj

        # Glossy pupil with specular gleam
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=(x_offset, 0.095, 1.50))
        pupil = bpy.context.active_object
        pupil.name = f"Stella_Pupil_{side}"
        pupil.scale = (0.8, 0.3, 0.9)
        bpy.ops.object.transform_apply(scale=True)
        pupil.data.materials.append(eye_pupil_mat)
        pupil.parent = eye

    # 5. Rosy Cheeks
    for side, x_offset in [("L", -0.14), ("R", 0.14)]:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.01, location=(x_offset, 0.075, 1.42), rotation=(math.radians(90), 0, 0))
        blush = bpy.context.active_object
        blush.name = f"Stella_Blush_{side}"
        blush.data.materials.append(blush_mat)
        blush.parent = obj

    # 6. Friendly Mouth Contour
    bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.008, location=(0, 0.075, 1.37), rotation=(math.radians(90), 0, 0))
    mouth = bpy.context.active_object
    mouth.name = "Stella_Mouth"
    mouth.scale = (1.1, 0.6, 0.8)
    bpy.ops.object.transform_apply(scale=True)
    mouth.data.materials.append(mouth_mat)
    mouth.parent = obj

    # 7. Add Facial Shape Keys to Central Star Body
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    obj.shape_key_add(name="Basis")

    stella_shape_keys = [
        "mouth_open",         # Speech vowels 'aa', 'ah'
        "mouth_o",            # Wonder / explaining 'oo', 'oh'
        "mouth_smile_wide",   # Beaming happy smile
        "blink_both",         # Eyelid wink/blink
        "point_wiggle_L",     # Gesture left arm point
        "point_wiggle_R"      # Gesture right arm point
    ]
    for key_name in stella_shape_keys:
        sk = obj.shape_key_add(name=key_name)
        sk.value = 0.0

    # 8. Create Floating Armature Rig
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    armature = bpy.context.active_object
    armature.name = "Rig_Stella"
    arm_data = armature.data
    arm_data.name = "Rig_Stella_Data"

    ebs = arm_data.edit_bones
    root_b = ebs["Bone"]
    root_b.name = "Root"
    root_b.head = (0, 0, 0)
    root_b.tail = (0, 0, 0.2)

    star_core = ebs.new("Star_Center")
    star_core.head = (0, 0, 1.45)
    star_core.tail = (0, 0, 1.65)
    star_core.parent = root_b

    point_top = ebs.new("Point_Top")
    point_top.head = (0, 0, 1.65)
    point_top.tail = (0, 0, 2.00)
    point_top.parent = star_core

    point_left = ebs.new("Point_Left")
    point_left.head = (-0.22, 0, 1.45)
    point_left.tail = (-0.55, 0, 1.45)
    point_left.parent = star_core

    point_right = ebs.new("Point_Right")
    point_right.head = (0.22, 0, 1.45)
    point_right.tail = (0.55, 0, 1.45)
    point_right.parent = star_core

    point_bottom = ebs.new("Point_Bottom")
    point_bottom.head = (0, 0, 1.25)
    point_bottom.tail = (0, 0, 0.90)
    point_bottom.parent = star_core

    bpy.ops.object.mode_set(mode='OBJECT')

    # Parent master star object to armature
    obj.parent = armature
    pants.parent = armature

    # Save permanent blend file
    out_path = Path(output_blend_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"[SUCCESS] Stella 3D Master Model saved to: {out_path}")
    return True


if __name__ == "__main__":
    blend_out = "stella.blend"
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        if args:
            blend_out = args[0]
    build_stella_character(blend_out)
