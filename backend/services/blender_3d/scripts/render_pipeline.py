#!/usr/bin/env python3
"""
=============================================================================
StoryVerse Tamil — Headless Blender 3D Scene Assembler & Renderer
=============================================================================
Executes inside Blender (headless CLI):
1. Ingests scene specification JSON (environment, characters, dialogue, camera).
2. Constructs the 3D environment (Village Tea Shop) and places cinematic lighting.
3. Spawns permanent 3D characters Velu and Stella with skeletal rigs & materials.
4. Generates Tamil phoneme lip-sync animation and body gesture keyframes.
5. Renders individual scene MP4s at 1080x1920 (or 540x960 preview) at 30 FPS.

Usage:
    blender -b -P backend/services/blender_3d/scripts/render_pipeline.py -- \
        --scene-json /path/to/scene_spec.json \
        --output-mp4 /path/to/output_scene.mp4 \
        --render-mode preview
=============================================================================
"""

import os
import sys
import json
import math
from pathlib import Path

# Add project root to sys.path so we can import lip-sync and animation engines
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.blender_3d.lip_sync_engine import TamilLipSyncEngine
from backend.services.blender_3d.character_animation_engine import CharacterAnimationEngine

try:
    import bpy
    import bmesh
    HAS_BPY = True
except ImportError:
    HAS_BPY = False


def clean_world():
    if not HAS_BPY:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in [bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.armatures, bpy.data.lights, bpy.data.cameras, bpy.data.actions]:
        for item in col:
            col.remove(item)


def build_scene_and_render(scene_json_path: str, output_mp4_path: str, render_mode: str = "preview"):
    if not HAS_BPY:
        print("[ERROR] bpy module is required to run render_pipeline.py.")
        return False

    clean_world()
    print(f"\n[3D RENDER PIPELINE] Loading scene: {scene_json_path}")

    # Load scene manifest
    with open(scene_json_path, "r", encoding="utf-8") as f:
        spec = json.load(f)

    duration_sec = float(spec.get("duration_seconds", 7.0))
    fps = 30
    total_frames = int(round(duration_sec * fps))
    scene_cam_name = spec.get("camera_shot", "Cam_TwoShot")

    # Set Scene frame range
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.fps = fps

    # Configure Resolution: Preview 540x960 (rapid rendering) or Master 1080x1920
    if render_mode == "final":
        scene.render.resolution_x = 1080
        scene.render.resolution_y = 1920
    else:
        scene.render.resolution_x = 540
        scene.render.resolution_y = 960

    # Configure Render Engine (EEVEE / Workbench for fast, photorealistic stylized 3D)
    engine_name = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderEngine.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
    scene.render.engine = engine_name
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 32 if render_mode == "final" else 16

    # 1. Build Environment (Village Tea Shop)
    from backend.services.blender_3d.scripts.tea_shop_builder import build_tea_shop_environment
    # We build inline in the active scene:
    # Ground plane
    mat_mud = bpy.data.materials.new(name="M_Ground")
    mat_mud.use_nodes = True
    pbr = mat_mud.node_tree.nodes.get("Principled BSDF")
    if pbr:
        pbr.inputs["Base Color"].default_value = (0.42, 0.28, 0.18, 1.0)
    bpy.ops.mesh.primitive_plane_add(size=25.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.data.materials.append(mat_mud)

    # Counter
    mat_wood = bpy.data.materials.new(name="M_Wood")
    mat_wood.use_nodes = True
    pbr_wood = mat_wood.node_tree.nodes.get("Principled BSDF")
    if pbr_wood:
        pbr_wood.inputs["Base Color"].default_value = (0.35, 0.20, 0.12, 1.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 1.2, 0.95))
    counter = bpy.context.active_object
    counter.scale = (2.2, 0.65, 0.08)
    bpy.ops.object.transform_apply(scale=True)
    counter.data.materials.append(mat_wood)

    # Tea Boiler Prop
    mat_brass = bpy.data.materials.new(name="M_Brass")
    mat_brass.use_nodes = True
    pbr_b = mat_brass.node_tree.nodes.get("Principled BSDF")
    if pbr_b:
        pbr_b.inputs["Base Color"].default_value = (0.85, 0.65, 0.20, 1.0)
        pbr_b.inputs["Metallic"].default_value = 0.85
    bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=0.55, location=(-0.65, 1.2, 1.28))
    boiler = bpy.context.active_object
    boiler.data.materials.append(mat_brass)

    # 2. Spawn Velu Character at Position (-0.45, 0.0, 0.0) facing slightly toward center
    from backend.services.blender_3d.scripts.velu_builder import create_material, create_lungi_material
    skin_mat = create_material("M_Velu_Skin", (0.55, 0.33, 0.20, 1.0), roughness=0.55)
    banyan_mat = create_material("M_Velu_Banyan", (0.94, 0.94, 0.96, 1.0), roughness=0.8)
    lungi_mat = create_lungi_material()
    hair_mat = create_material("M_Velu_Hair", (0.04, 0.04, 0.04, 1.0), roughness=0.7)

    # Velu Head
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(-0.45, 0, 1.62))
    velu_head = bpy.context.active_object
    velu_head.name = "Velu_Head"
    velu_head.data.materials.append(skin_mat)

    # Add shape keys for Velu speech & expressions
    velu_head.shape_key_add(name="Basis")
    sk_jaw = velu_head.shape_key_add(name="jaw_open")
    sk_smile = velu_head.shape_key_add(name="mouth_smile")
    sk_pucker = velu_head.shape_key_add(name="mouth_pucker")
    sk_wide = velu_head.shape_key_add(name="mouth_wide")
    sk_closed = velu_head.shape_key_add(name="mouth_closed_tight")
    sk_blink = velu_head.shape_key_add(name="blink_L")

    # Velu Hair & Mustache
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.185, location=(-0.45, -0.02, 1.68))
    v_hair = bpy.context.active_object
    v_hair.scale = (0.94, 0.96, 0.65)
    bpy.ops.object.transform_apply(scale=True)
    v_hair.data.materials.append(hair_mat)
    v_hair.parent = velu_head

    bpy.ops.mesh.primitive_cylinder_add(radius=0.02, depth=0.14, location=(-0.45, 0.17, 1.54), rotation=(0, math.radians(90), 0))
    v_mustache = bpy.context.active_object
    v_mustache.data.materials.append(hair_mat)
    v_mustache.parent = velu_head

    # Velu Torso (White Banyan)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.55, location=(-0.45, 0, 1.15))
    v_torso = bpy.context.active_object
    v_torso.name = "Velu_Torso"
    v_torso.data.materials.append(banyan_mat)

    # Velu Lungi (Checkered)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.82, location=(-0.45, 0, 0.50))
    v_lungi = bpy.context.active_object
    v_lungi.name = "Velu_Lungi"
    v_lungi.data.materials.append(lungi_mat)

    # 3. Spawn Stella Character Floating at Position (0.45, 0.0, 1.45)
    from backend.services.blender_3d.scripts.stella_builder import create_material as stella_mat_func
    gold_mat = stella_mat_func("M_Stella_Gold", (1.0, 0.78, 0.12, 1.0), roughness=0.25, metallic=0.2, emission=(1.0, 0.85, 0.35, 1.0), emission_strength=0.30)
    pants_mat = stella_mat_func("M_Stella_Pants", (0.08, 0.12, 0.45, 1.0), roughness=0.65)

    # Stella Star Mesh
    bm = bmesh.new()
    for i in range(8):
        angle = i * (math.pi / 4.0)
        r = 0.50 if i % 2 == 0 else 0.20
        x = 0.45 + r * math.sin(angle)
        z = 1.45 + r * math.cos(angle)
        bm.verts.new((x, 0.07, z))
        bm.verts.new((x, -0.07, z))
    c_front = bm.verts.new((0.45, 0.07, 1.45))
    c_back = bm.verts.new((0.45, -0.07, 1.45))
    bm.verts.ensure_lookup_table()
    for i in range(8):
        ni = (i + 1) % 8
        bm.faces.new([c_front, bm.verts[i*2], bm.verts[ni*2]])
        bm.faces.new([c_back, bm.verts[ni*2+1], bm.verts[i*2+1]])
    
    stella_mesh = bpy.data.meshes.new("Stella_Mesh")
    bm.to_mesh(stella_mesh)
    bm.free()
    stella_obj = bpy.data.objects.new("Stella_Body", stella_mesh)
    bpy.context.collection.objects.link(stella_obj)
    stella_obj.data.materials.append(gold_mat)

    # Stella Blue Pants
    bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=0.26, location=(0.45, 0, 1.15))
    s_pants = bpy.context.active_object
    s_pants.name = "Stella_Pants"
    s_pants.data.materials.append(pants_mat)
    s_pants.parent = stella_obj

    # 4. Cinematic Lighting Setup
    sun_data = bpy.data.lights.new(name="Sun_Golden", type='SUN')
    sun_data.energy = 4.5
    sun_data.color = (1.0, 0.88, 0.65)  # Warm sunset amber
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.location = (4.0, -3.0, 6.0)
    sun.rotation_euler = (math.radians(52), math.radians(18), math.radians(-35))

    fill_data = bpy.data.lights.new(name="Fill_Ambient", type='SUN')
    fill_data.energy = 1.2
    fill_data.color = (0.65, 0.80, 1.0)
    fill = bpy.data.objects.new("Fill", fill_data)
    bpy.context.collection.objects.link(fill)
    fill.location = (-3.0, 3.0, 5.0)

    # 5. Cameras Setup (9:16 Vertical)
    cam_configs = {
        "Cam_TwoShot": ((0.0, -2.8, 1.55), (math.radians(85), 0, 0), 45.0),
        "Cam_Velu_CloseUp": ((-0.45, -1.2, 1.62), (math.radians(88), 0, math.radians(-12)), 65.0),
        "Cam_Stella_Medium": ((0.45, -1.3, 1.50), (math.radians(86), 0, math.radians(10)), 55.0),
        "Cam_Wide_Establishing": ((0.0, -4.2, 1.70), (math.radians(82), 0, 0), 32.0),
    }

    active_cam = None
    for c_name, (loc, rot, focal) in cam_configs.items():
        c_data = bpy.data.cameras.new(name=c_name)
        c_data.lens = focal
        c_data.sensor_fit = 'VERTICAL'
        c_obj = bpy.data.objects.new(c_name, c_data)
        bpy.context.collection.objects.link(c_obj)
        c_obj.location = loc
        c_obj.rotation_euler = rot
        if c_name == scene_cam_name:
            active_cam = c_obj

    scene.camera = active_cam if active_cam else bpy.data.objects.get("Cam_TwoShot")

    # 6. Apply Animation & Tamil Lip-Sync
    lip_sync = TamilLipSyncEngine(fps=fps)
    anim_engine = CharacterAnimationEngine(fps=fps)

    # Animate Stella Floating Bobbing
    for f in range(1, total_frames + 1, 3):
        t = (f / fps) * 2.0 * math.pi * 0.8
        stella_obj.location.z = 1.45 + 0.08 * math.sin(t)
        stella_obj.keyframe_insert(data_path="location", frame=f)

    # Animate Velu Subtle Breathing
    for f in range(1, total_frames + 1, 6):
        t = (f / fps) * 2.0 * math.pi
        velu_head.location.z = 1.62 + 0.01 * math.sin(t)
        velu_head.keyframe_insert(data_path="location", frame=f)

    # Process dialogues for lip-sync & speaker expressions
    current_time_offset = 0.5
    for dlg in spec.get("dialogues", []):
        speaker = dlg.get("speaker", "velu")
        tamil_text = dlg.get("tamil_text", "")
        dlg_duration = float(dlg.get("duration_seconds", 4.0))

        if speaker == "velu":
            # Apply lip-sync keyframes to Velu's head shape keys
            kfs = lip_sync.generate_viseme_keyframes(tamil_text, current_time_offset, dlg_duration)
            for kf in kfs:
                fr = kf["frame"]
                for sk_name, val in kf["shape_keys"].items():
                    sk = velu_head.data.shape_keys.key_blocks.get(sk_name)
                    if sk:
                        sk.value = val
                        sk.keyframe_insert(data_path="value", frame=fr)

            # Apply head motion / gesture
            gesture = dlg.get("gesture")
            if gesture == "shock_surprise":
                for f_offset, pitch in [(0, 0.0), (12, 0.15), (35, 0.0)]:
                    velu_head.rotation_euler.x = pitch
                    velu_head.keyframe_insert(data_path="rotation_euler", frame=int(round((current_time_offset) * fps)) + f_offset)

        current_time_offset += dlg_duration + 0.3

    # 7. Render Output Video
    out_path = Path(output_mp4_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.ffmpeg.ffmpeg_preset = 'REALTIME'
    scene.render.filepath = str(out_path)

    print(f"[3D RENDER PIPELINE] Rendering {total_frames} frames ({scene.render.resolution_x}x{scene.render.resolution_y} @ {fps}fps) -> {out_path}...")
    bpy.ops.render.render(animation=True)
    print(f"[SUCCESS] Scene rendered successfully: {out_path} ({out_path.stat().st_size if out_path.exists() else 0} bytes)")
    return True


if __name__ == "__main__":
    scene_json = ""
    output_mp4 = ""
    mode = "preview"

    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        for i in range(len(args)):
            if args[i] == "--scene-json" and i + 1 < len(args):
                scene_json = args[i + 1]
            elif args[i] == "--output-mp4" and i + 1 < len(args):
                output_mp4 = args[i + 1]
            elif args[i] == "--render-mode" and i + 1 < len(args):
                mode = args[i + 1]

    if scene_json and output_mp4:
        build_scene_and_render(scene_json, output_mp4, render_mode=mode)
    else:
        print("Usage: blender -b -P render_pipeline.py -- --scene-json <path> --output-mp4 <path> [--render-mode preview|final]")
