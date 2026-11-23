#!/usr/bin/env python3
"""
=============================================================================
StoryVerse Tamil — Velu 3D Character Model & Rig Builder (Blender bpy script)
=============================================================================
Programmatically generates the permanent, reusable 3D model of Velu:
- South Indian village man (35-40 years old)
- Traditional white cotton sleeveless banyan & checkered lungi
- Full skeletal humanoid armature (Root, Spine, Arms, Legs, Head)
- Facial Shape Keys for speech visemes and emotional expressions
- Principled BSDF PBR materials with Indian skin tone & lungi pattern

Usage (Headless):
    blender -b -P backend/services/blender_3d/scripts/velu_builder.py -- output_velu.blend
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


def create_material(name: str, base_color: tuple, roughness: float = 0.5, metallic: float = 0.0, emission: tuple = None) -> 'bpy.types.Material':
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
        node_pbr.inputs["Emission Strength"].default_value = 0.2
    
    node_out = nodes.new(type="ShaderNodeOutputMaterial")
    mat.node_tree.links.new(node_pbr.outputs["BSDF"], node_out.inputs["Surface"])
    return mat


def create_lungi_material() -> 'bpy.types.Material':
    """Creates a procedural checkered lungi material with turquoise, navy, and white lines."""
    mat = bpy.data.materials.new(name="M_Velu_Lungi")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    
    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    mapping = nodes.new(type="ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (14.0, 14.0, 14.0)
    
    checker_1 = nodes.new(type="ShaderNodeTexChecker")
    checker_1.inputs["Color1"].default_value = (0.05, 0.45, 0.55, 1.0)  # Turquoise teal
    checker_1.inputs["Color2"].default_value = (0.02, 0.08, 0.25, 1.0)  # Dark navy blue
    checker_1.inputs["Scale"].default_value = 10.0
    
    node_pbr = nodes.new(type="ShaderNodeBsdfPrincipled")
    node_pbr.inputs["Roughness"].default_value = 0.85
    
    node_out = nodes.new(type="ShaderNodeOutputMaterial")
    
    links = mat.node_tree.links
    links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], checker_1.inputs["Vector"])
    links.new(checker_1.outputs["Color"], node_pbr.inputs["Base Color"])
    links.new(node_pbr.outputs["BSDF"], node_out.inputs["Surface"])
    return mat


def build_velu_character(output_blend_path: str = "velu.blend"):
    """Programmatically constructs Velu's mesh, rig, materials, and facial shape keys."""
    if not HAS_BPY:
        print("[ERROR] bpy module is required to run velu_builder.py inside Blender.")
        return False

    clean_scene()
    print("[VELU BUILDER] Initializing 3D Model construction...")

    # 1. Materials
    skin_mat = create_material("M_Velu_Skin", (0.55, 0.33, 0.20, 1.0), roughness=0.55)      # South Indian warm dusk
    banyan_mat = create_material("M_Velu_Banyan", (0.94, 0.94, 0.96, 1.0), roughness=0.8)    # White cotton
    lungi_mat = create_lungi_material()                                                        # Checkered lungi
    hair_mat = create_material("M_Velu_Hair", (0.04, 0.04, 0.04, 1.0), roughness=0.7)        # Dark hair/mustache
    eye_white_mat = create_material("M_Eye_White", (0.95, 0.95, 0.95, 1.0), roughness=0.1)
    eye_pupil_mat = create_material("M_Eye_Pupil", (0.08, 0.04, 0.02, 1.0), roughness=0.1)

    # 2. Head Mesh
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.18, location=(0, 0, 1.62))
    head = bpy.context.active_object
    head.name = "Velu_Head"
    head.scale = (0.90, 0.95, 1.05)
    bpy.ops.object.transform_apply(scale=True)
    head.data.materials.append(skin_mat)

    # 3. Hair & Mustache
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.185, location=(0, -0.02, 1.68))
    hair = bpy.context.active_object
    hair.name = "Velu_Hair"
    hair.scale = (0.94, 0.96, 0.65)
    bpy.ops.object.transform_apply(scale=True)
    hair.data.materials.append(hair_mat)
    hair.parent = head

    # Mustache (Curved rural mustache)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=0.14, location=(0, 0.17, 1.54), rotation=(0, math.radians(90), 0))
    mustache = bpy.context.active_object
    mustache.name = "Velu_Mustache"
    mustache.scale = (1.0, 0.6, 0.5)
    bpy.ops.object.transform_apply(scale=True)
    mustache.data.materials.append(hair_mat)
    mustache.parent = head

    # Eyes
    for side, x_offset in [("L", -0.06), ("R", 0.06)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.03, location=(x_offset, 0.155, 1.64))
        eye = bpy.context.active_object
        eye.name = f"Velu_Eye_{side}"
        eye.data.materials.append(eye_white_mat)
        eye.parent = head

        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.015, location=(x_offset, 0.175, 1.64))
        pupil = bpy.context.active_object
        pupil.name = f"Velu_Pupil_{side}"
        pupil.data.materials.append(eye_pupil_mat)
        pupil.parent = eye

    # 4. Neck & Torso (White Banyan)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.14, location=(0, 0, 1.45))
    neck = bpy.context.active_object
    neck.name = "Velu_Neck"
    neck.data.materials.append(skin_mat)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.55, location=(0, 0, 1.15))
    torso = bpy.context.active_object
    torso.name = "Velu_Torso"
    torso.scale = (1.1, 0.85, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    torso.data.materials.append(banyan_mat)

    # 5. Arms & Hands
    for side, x_sign in [("L", -1), ("R", 1)]:
        # Upper Arm
        bpy.ops.mesh.primitive_cylinder_add(radius=0.065, depth=0.32, location=(x_sign * 0.32, 0, 1.25))
        upper_arm = bpy.context.active_object
        upper_arm.name = f"Velu_UpperArm_{side}"
        upper_arm.data.materials.append(skin_mat)

        # Forearm
        bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=0.30, location=(x_sign * 0.34, 0.08, 0.98))
        forearm = bpy.context.active_object
        forearm.name = f"Velu_Forearm_{side}"
        forearm.data.materials.append(skin_mat)

        # Hand
        bpy.ops.mesh.primitive_cube_add(size=0.09, location=(x_sign * 0.35, 0.14, 0.80))
        hand = bpy.context.active_object
        hand.name = f"Velu_Hand_{side}"
        hand.scale = (0.7, 1.1, 0.4)
        bpy.ops.object.transform_apply(scale=True)
        hand.data.materials.append(skin_mat)

    # 6. Lower Body: Checkered Lungi
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.82, location=(0, 0, 0.50))
    lungi = bpy.context.active_object
    lungi.name = "Velu_Lungi"
    lungi.scale = (1.05, 0.9, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    lungi.data.materials.append(lungi_mat)

    # Feet
    for side, x_sign in [("L", -1), ("R", 1)]:
        bpy.ops.mesh.primitive_cube_add(size=0.12, location=(x_sign * 0.12, 0.05, 0.06))
        foot = bpy.context.active_object
        foot.name = f"Velu_Foot_{side}"
        foot.scale = (0.7, 1.6, 0.4)
        bpy.ops.object.transform_apply(scale=True)
        foot.data.materials.append(skin_mat)

    # 7. Add Facial Shape Keys to Head
    bpy.context.view_layer.objects.active = head
    head.select_set(True)
    basis = head.shape_key_add(name="Basis")

    # Add mouth & expression shape keys
    shape_keys = [
        "jaw_open",           # Speech vowel 'aa', 'ah'
        "mouth_smile",        # Smile / humor
        "mouth_pucker",       # Rounded 'oo', 'oh'
        "mouth_wide",         # 'ee', 'eh'
        "mouth_closed_tight", # Consonants 'm', 'b', 'p'
        "blink_L",            # Eyelid blink left
        "blink_R",            # Eyelid blink right
        "brow_up",            # Surprise / question
        "brow_doubt_L"        # Signature Velu skeptical look
    ]
    for key_name in shape_keys:
        sk = head.shape_key_add(name=key_name)
        sk.value = 0.0

    # 8. Create Armature Rig
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    armature = bpy.context.active_object
    armature.name = "Rig_Velu"
    arm_data = armature.data
    arm_data.name = "Rig_Velu_Data"

    # Define bone hierarchy
    ebs = arm_data.edit_bones
    root_b = ebs["Bone"]
    root_b.name = "Root"
    root_b.head = (0, 0, 0)
    root_b.tail = (0, 0, 0.15)

    spine = ebs.new("Spine")
    spine.head = (0, 0, 0.85)
    spine.tail = (0, 0, 1.40)
    spine.parent = root_b

    neck_b = ebs.new("Neck")
    neck_b.head = (0, 0, 1.40)
    neck_b.tail = (0, 0, 1.55)
    neck_b.parent = spine

    head_b = ebs.new("Head")
    head_b.head = (0, 0, 1.55)
    head_b.tail = (0, 0, 1.85)
    head_b.parent = neck_b

    for side, x_sign in [("L", -1), ("R", 1)]:
        arm_b = ebs.new(f"UpperArm_{side}")
        arm_b.head = (x_sign * 0.25, 0, 1.35)
        arm_b.tail = (x_sign * 0.35, 0, 1.05)
        arm_b.parent = spine

        forearm_b = ebs.new(f"Forearm_{side}")
        forearm_b.head = (x_sign * 0.35, 0, 1.05)
        forearm_b.tail = (x_sign * 0.35, 0.15, 0.78)
        forearm_b.parent = arm_b

        hand_b = ebs.new(f"Hand_{side}")
        hand_b.head = (x_sign * 0.35, 0.15, 0.78)
        hand_b.tail = (x_sign * 0.35, 0.22, 0.70)
        hand_b.parent = forearm_b

        leg_b = ebs.new(f"Thigh_{side}")
        leg_b.head = (x_sign * 0.12, 0, 0.85)
        leg_b.tail = (x_sign * 0.12, 0, 0.45)
        leg_b.parent = root_b

        shin_b = ebs.new(f"Shin_{side}")
        shin_b.head = (x_sign * 0.12, 0, 0.45)
        shin_b.tail = (x_sign * 0.12, 0, 0.08)
        shin_b.parent = leg_b

    bpy.ops.object.mode_set(mode='OBJECT')

    # Parent master body parts to armature
    for obj in [head, neck, torso, lungi]:
        obj.parent = armature

    # Save permanent blend file
    out_path = Path(output_blend_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
    print(f"[SUCCESS] Velu 3D Master Model saved to: {out_path}")
    return True


if __name__ == "__main__":
    blend_out = "velu.blend"
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        if args:
            blend_out = args[0]
    build_velu_character(blend_out)
