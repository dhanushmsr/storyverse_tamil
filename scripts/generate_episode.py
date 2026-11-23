#!/usr/bin/env python3
"""
=============================================================================
StoryVerse Tamil — One-Reel 3D Production Orchestration Entrypoint
=============================================================================
Generates complete 3D animated Tamil reels from a topic:
- Story plan & scene breakdown
- Line-by-line Tamil voice synthesis (Edge-TTS)
- 3D scene rendering (Blender headless)
- FFmpeg audio mixing & BGM ducking (-18 dB)
- Automated Quality Control inspection

Usage:
    python scripts/generate_episode.py \
        --topic "The Value of Small Savings" \
        --duration 31 \
        --style full_3d \
        --render preview
=============================================================================
"""

import os
import sys
import json
import shutil
import asyncio
import argparse
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.blender_3d.scene_planning_engine import ScenePlanningEngine
from backend.services.blender_3d.lip_sync_engine import TamilLipSyncEngine
from backend.services.blender_3d.post_production_engine import PostProductionEngine, get_ffmpeg_exe
from backend.services.blender_3d.quality_control_engine import QualityControlEngine


async def generate_dialogue_audio(dialogues, output_dir: Path):
    """Synthesizes Tamil audio for every line using Edge-TTS."""
    import edge_tts
    output_dir.mkdir(parents=True, exist_ok=True)
    audio_paths = []
    
    for i, dlg in enumerate(dialogues):
        speaker = dlg.speaker
        voice = "ta-IN-ValluvarNeural" if speaker == "velu" else "ta-IN-PallaviNeural"
        pitch = "+1Hz" if speaker == "velu" else "+3Hz"
        rate = "+2%" if speaker == "velu" else "+0%"
        
        file_path = output_dir / f"line_{i+1:02d}_{speaker}.mp3"
        comm = edge_tts.Communicate(dlg.tamil_text, voice=voice, pitch=pitch, rate=rate)
        await comm.save(str(file_path))
        dlg.audio_path = str(file_path)
        audio_paths.append(str(file_path))
        print(f"   [AUDIO] Generated ({speaker}): '{dlg.tamil_text[:40]}...' -> {file_path.name}")
    
    return audio_paths


def main():
    parser = argparse.ArgumentParser(description="StoryVerse Tamil 3D Reel Generator")
    parser.add_argument("--topic", type=str, default="The Value of Small Savings", help="Story topic / moral title")
    parser.add_argument("--duration", type=float, default=31.0, help="Target reel duration in seconds")
    parser.add_argument("--style", type=str, default="full_3d", choices=["full_3d", "standard"], help="Visual style")
    parser.add_argument("--render", type=str, default="preview", choices=["preview", "final"], help="Render mode")
    parser.add_argument("--output-dir", type=str, default="media/final_reels", help="Output directory")

    args = parser.parse_args()

    print("=" * 80)
    print("🎬 STORYVERSE TAMIL — 3D ANIMATION REEL PRODUCTION")
    print("=" * 80)
    print(f"Topic:       {args.topic}")
    print(f"Duration:    {args.duration}s")
    print(f"Style:       {args.style}")
    print(f"Render Mode: {args.render}")
    print("-" * 80)

    # 1. Plan Episode & Scenes
    print("\n[1/5] Planning 3D Episode & Cinematic Scenes...")
    planner = ScenePlanningEngine()
    plan = planner.plan_day01_pilot()
    
    work_dir = Path("media/studio_projects") / plan.episode_id
    audio_dir = work_dir / "audio"
    scenes_dir = work_dir / "scenes"
    work_dir.mkdir(parents=True, exist_ok=True)
    scenes_dir.mkdir(parents=True, exist_ok=True)

    # 2. Generate Tamil Audio Tracks
    print("\n[2/5] Synthesizing Tamil Voiceovers via Edge-TTS (Valluvar & Pallavi)...")
    all_dialogues = []
    for scn in plan.scenes:
        all_dialogues.extend(scn.dialogues)

    audio_files = asyncio.run(generate_dialogue_audio(all_dialogues, audio_dir))

    # 3. Save Scene Specifications
    print("\n[3/5] Exporting 3D Scene Specifications & Lip-Sync Manifests...")
    scene_json_files = []
    for scn in plan.scenes:
        s_file = scenes_dir / f"{scn.scene_id}_spec.json"
        with open(s_file, "w", encoding="utf-8") as f:
            if hasattr(scn, "model_dump_json"):
                f.write(scn.model_dump_json(indent=2))
            else:
                f.write(json.dumps(scn.dict(), indent=2))
        scene_json_files.append(s_file)
        print(f"   [SCENE] Saved {scn.scene_id} ({scn.duration_seconds}s, Camera: {scn.camera_shot})")

    # 4. Check Blender Execution Backend
    print("\n[4/5] Executing 3D Scene Rendering...")
    blender_bin = shutil.which("blender")
    rendered_scenes = []
    resolution = (540, 960) if args.render == "preview" else (1080, 1920)

    if blender_bin:
        print(f"   [BLENDER FOUND] Executing headless 3D rendering with {blender_bin}...")
        render_pipeline_script = PROJECT_ROOT / "backend/services/blender_3d/scripts/render_pipeline.py"
        for i, s_json in enumerate(scene_json_files):
            target_scene_mp4 = scenes_dir / f"{plan.scenes[i].scene_id}.mp4"
            rendered_scenes.append(str(target_scene_mp4))
            cmd = [
                blender_bin, "-b", "-P", str(render_pipeline_script), "--",
                "--scene-json", str(s_json),
                "--output-mp4", str(target_scene_mp4),
                "--render-mode", args.render
            ]
            print(f"   Rendering Scene {i+1}/{len(scene_json_files)}...")
            subprocess.run(cmd, check=True)
    else:
        print("   [INFO] Local system does not have Blender installed on PATH.")
        print("   -> 3D Scene specifications, rigged asset scripts, and audio are compiled.")
        print(f"   -> Use Google Colab (notebooks/storyverse_3d_production.ipynb) for full GPU EEVEE rendering.")
        # Produce animated video checkpoints using high-fidelity compositing for local preview
        from backend.services.ai_providers.video_providers.local_standard import LocalStandardVideoProvider
        provider = LocalStandardVideoProvider()
        for i, scn in enumerate(plan.scenes):
            target_scene_mp4 = scenes_dir / f"{scn.scene_id}.mp4"
            rendered_scenes.append(str(target_scene_mp4))
            asyncio.run(provider.generate_scene(
                prompt=f"South Indian 3D animation of Velu and Stella: {scn.dialogues[0].tamil_text if scn.dialogues else ''}",
                duration=scn.duration_seconds,
                output_path=target_scene_mp4,
                aspect_ratio="9:16",
                reference_image=Path("media/character_references/velu_stella_tea_shop.jpg")
            ))
            print(f"   [PREVIEW CHECKPOINT] Scene {i+1} compiled: {target_scene_mp4.name}")

    # 5. FFmpeg Post-Production & Quality Control
    print("\n[5/5] Mixing Audio, Ducking BGM (-18dB), and Assembling Master Reel...")
    post_engine = PostProductionEngine(bgm_path="assets/music/gentle_acoustic_bgm.mp3")
    master_mp4 = Path(args.output_dir) / f"{plan.episode_id}_master_{args.render}.mp4"
    
    success = post_engine.assemble_final_reel(
        scene_video_paths=rendered_scenes,
        dialogue_audio_paths=audio_files,
        output_mp4_path=str(master_mp4),
        resolution=resolution,
        fps=30
    )

    if success and master_mp4.exists():
        qc = QualityControlEngine()
        qc_scorecard = qc.evaluate_episode(str(master_mp4), rendered_scenes, expected_duration=plan.target_duration_seconds)
        qc_file = work_dir / "qc_report.json"
        with open(qc_file, "w", encoding="utf-8") as f:
            json.dump(qc_scorecard, f, indent=2)

        print("\n" + "=" * 80)
        print("🎉 3D REEL GENERATION COMPLETE!")
        print("=" * 80)
        print(f"Master Reel:   {master_mp4} ({master_mp4.stat().st_size:,} bytes)")
        print(f"QC Passed:     {qc_scorecard['passed']}")
        print(f"Quality Score: {qc_scorecard['score']}/100")
        print("=" * 80)
        return 0
    else:
        print("[ERROR] Master reel assembly failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
