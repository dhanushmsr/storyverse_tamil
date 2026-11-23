import json
from pathlib import Path

notebook_cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# 🎬 StoryVerse Tamil — Full 3D Animation Engine (Colab Production Farm)\n",
            "\n",
            "Welcome to the official automated 3D Animation Studio for **StoryVerse Tamil**.\n",
            "This notebook runs on Google Colab (Tesla T4 GPU or High-RAM CPU) at **$0.00 cost**,\n",
            "generating genuine 3D character animation starring **Velu** & **Stella**.\n",
            "\n",
            "---\n",
            "### 🚀 Architecture Highlights:\n",
            "- **Permanent 3D Characters**: Rigged humanoid Velu & glowing Star mascot Stella.\n",
            "- **Dialogue-Synchronized Lip-Sync**: Phonetic Tamil viseme mapping driven by Edge-TTS.\n",
            "- **Blender Headless Renderer**: Automatic scene generation, EEVEE lighting, and cinematic 9:16 cameras.\n",
            "- **FFmpeg Post-Production**: Broadcast loudness (-16 LUFS), sidechain BGM ducking (-18 dB), and synchronized subtitles.\n",
            "- **Persistent Google Drive Storage**: Checkpoints and master reels survive Colab resets.\n",
            "\n",
            "Select **Runtime** -> **Change runtime type** -> **T4 GPU** (or CPU if GPU unavailable), then run each stage below."
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### ⚙️ Stage 1: Runtime Initialization & Logging"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "import os\n",
            "import sys\n",
            "import time\n",
            "import logging\n",
            "from pathlib import Path\n",
            "\n",
            "logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')\n",
            "print('🚀 Stage 1 Complete: Runtime initialized.')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🖥️ Stage 2: Hardware Detection & Environment Selection"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "import shutil\n",
            "import subprocess\n",
            "\n",
            "has_gpu = shutil.which('nvidia-smi') is not None\n",
            "if has_gpu:\n",
            "    !nvidia-smi\n",
            "    print('✅ GPU Mode Active: Blender will leverage hardware accelerated rendering.')\n",
            "    RENDER_ENGINE = 'BLENDER_EEVEE_NEXT'\n",
            "else:\n",
            "    print('ℹ️ CPU Mode Active: Blender will use optimized multi-core CPU rendering.')\n",
            "    RENDER_ENGINE = 'BLENDER_EEVEE'"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 📦 Stage 3: Python Dependency Installation"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "!pip install -q --upgrade pip\n",
            "!pip install -q edge-tts pydantic imageio-ffmpeg soundfile"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🧊 Stage 4: Blender Installation & Verification"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Install Blender 3.6 LTS Linux portable if not already present\n",
            "import os, subprocess\n",
            "\n",
            "BLENDER_DIR = Path('/opt/blender')\n",
            "if not (BLENDER_DIR / 'blender').exists():\n",
            "    print('📦 Downloading Blender 3.6 LTS Linux portable (approx 200MB)...')\n",
            "    !wget -q https://download.blender.org/release/Blender3.6/blender-3.6.18-linux-x64.tar.xz -O /tmp/blender.tar.xz\n",
            "    !mkdir -p /opt/blender\n",
            "    !tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1\n",
            "    !ln -sf /opt/blender/blender /usr/local/bin/blender\n",
            "\n",
            "!blender -v\n",
            "print('✅ Blender 3.6 LTS is validated and ready for headless rendering.')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🎥 Stage 5: FFmpeg Validation"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "!apt-get install -y -qq ffmpeg\n",
            "!ffmpeg -version | head -n 1"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 💾 Stage 6: Google Drive Mounting & Persistent Directory Setup"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "from google.colab import drive\n",
            "drive.mount('/content/drive')\n",
            "\n",
            "DRIVE_DIR = Path('/content/drive/MyDrive/StoryVerse_3D')\n",
            "DRIVE_DIR.mkdir(parents=True, exist_ok=True)\n",
            "(DRIVE_DIR / 'assets' / 'characters').mkdir(parents=True, exist_ok=True)\n",
            "(DRIVE_DIR / 'episodes').mkdir(parents=True, exist_ok=True)\n",
            "(DRIVE_DIR / 'exports').mkdir(parents=True, exist_ok=True)\n",
            "print(f'✅ Google Drive mounted: {DRIVE_DIR}')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 📥 Stage 7: Project Repository Loading"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "WORKSPACE_DIR = Path('/content/storyverse_tamil')\n",
            "if not WORKSPACE_DIR.exists():\n",
            "    !git clone https://github.com/dhanushmsr/storyverse_tamil.git /content/storyverse_tamil\n",
            "else:\n",
            "    !cd /content/storyverse_tamil && git pull\n",
            "\n",
            "%cd /content/storyverse_tamil\n",
            "sys.path.insert(0, '/content/storyverse_tamil')\n",
            "print('✅ StoryVerse Tamil repository loaded.')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 👤 Stage 8: Permanent Character 3D Assets Loading & Building"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Build Velu and Stella master .blend assets\n",
            "velu_blend = DRIVE_DIR / 'assets' / 'characters' / 'velu.blend'\n",
            "stella_blend = DRIVE_DIR / 'assets' / 'characters' / 'stella.blend'\n",
            "\n",
            "print('🔨 Building permanent 3D model for Velu...')\n",
            "!blender -b -P backend/services/blender_3d/scripts/velu_builder.py -- {velu_blend}\n",
            "\n",
            "print('🔨 Building permanent 3D model for Stella...')\n",
            "!blender -b -P backend/services/blender_3d/scripts/stella_builder.py -- {stella_blend}\n",
            "\n",
            "print('✅ Characters built and preserved in Google Drive.')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 📖 Stage 9: Story & Scene Planning Loading (Day 01 Pilot)"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "from backend.services.blender_3d.scene_planning_engine import ScenePlanningEngine\n",
            "\n",
            "planner = ScenePlanningEngine()\n",
            "plan = planner.plan_day01_pilot()\n",
            "\n",
            "EPISODE_DIR = DRIVE_DIR / 'episodes' / plan.episode_id\n",
            "EPISODE_DIR.mkdir(parents=True, exist_ok=True)\n",
            "(EPISODE_DIR / 'audio').mkdir(parents=True, exist_ok=True)\n",
            "(EPISODE_DIR / 'scenes').mkdir(parents=True, exist_ok=True)\n",
            "\n",
            "with open(EPISODE_DIR / 'episode_plan.json', 'w', encoding='utf-8') as f:\n",
            "    dump_str = plan.model_dump_json(indent=2) if hasattr(plan, 'model_dump_json') else json.dumps(plan.dict(), indent=2)\n",
            "    f.write(dump_str)\n",
            "\n",
            "print(f'✅ Scene plan generated for: {plan.title} ({len(plan.scenes)} scenes)')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🗣️ Stage 10 & 11: Tamil Audio Generation & Dialogue Manifest"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "import asyncio\n",
            "import edge_tts\n",
            "from backend.services.blender_3d.post_production_engine import get_ffmpeg_exe\n",
            "\n",
            "audio_paths = []\n",
            "ffmpeg = get_ffmpeg_exe()\n",
            "\n",
            "async def generate_speech():\n",
            "    idx = 1\n",
            "    for scene in plan.scenes:\n",
            "        for dlg in scene.dialogues:\n",
            "            voice = 'ta-IN-ValluvarNeural' if dlg.speaker == 'velu' else 'ta-IN-PallaviNeural'\n",
            "            pitch = '+1Hz' if dlg.speaker == 'velu' else '+3Hz'\n",
            "            out_file = EPISODE_DIR / 'audio' / f'dlg_{idx}_{dlg.speaker}.mp3'\n",
            "            comm = edge_tts.Communicate(dlg.tamil_text, voice=voice, pitch=pitch)\n",
            "            await comm.save(str(out_file))\n",
            "            dlg.audio_path = str(out_file)\n",
            "            audio_paths.append(str(out_file))\n",
            "            print(f'[{dlg.speaker.upper()}] Generated: {dlg.tamil_text[:40]}... -> {out_file.name}')\n",
            "            idx += 1\n",
            "\n",
            "await generate_speech()\n",
            "print('✅ All Tamil voice tracks generated.')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🎬 Stage 12 & 13: 3D Scene Generation & Animation Preparation"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Save per-scene json specs for the Blender renderer\n",
            "scene_json_files = []\n",
            "for s in plan.scenes:\n",
            "    s_path = EPISODE_DIR / 'scenes' / f'{s.scene_id}_spec.json'\n",
            "    with open(s_path, 'w', encoding='utf-8') as f:\n",
            "        dump_str = s.model_dump_json(indent=2) if hasattr(s, 'model_dump_json') else json.dumps(s.dict(), indent=2)\n",
            "        f.write(dump_str)\n",
            "    scene_json_files.append(s_path)\n",
            "\n",
            "print(f'✅ {len(scene_json_files)} scene specifications prepared for rendering.')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### ⚡ Stage 14: Fast Preview Rendering (540x960 Reduced Resolution)"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "preview_scene_1 = EPISODE_DIR / 'scenes' / 'scene_01_preview.mp4'\n",
            "!blender -b -P backend/services/blender_3d/scripts/render_pipeline.py -- \\\n",
            "    --scene-json {scene_json_files[0]} \\\n",
            "    --output-mp4 {preview_scene_1} \\\n",
            "    --render-mode preview\n",
            "\n",
            "print('✅ Scene 1 Preview Render Complete!')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🌟 Stage 15: Final High-Quality 3D Scene Rendering (1080x1920 @ 30 FPS)"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "rendered_scene_mp4s = []\n",
            "for i, s_json in enumerate(scene_json_files):\n",
            "    scene_id = plan.scenes[i].scene_id\n",
            "    target_mp4 = EPISODE_DIR / 'scenes' / f'{scene_id}.mp4'\n",
            "    rendered_scene_mp4s.append(str(target_mp4))\n",
            "    if target_mp4.exists() and target_mp4.stat().st_size > 50000:\n",
            "        print(f'⏩ Checkpoint found: {scene_id} already rendered, skipping.')\n",
            "        continue\n",
            "    print(f'🎬 Rendering Scene {i+1}/{len(scene_json_files)}: {scene_id} (1080x1920)...')\n",
            "    !blender -b -P backend/services/blender_3d/scripts/render_pipeline.py -- \\\n",
            "        --scene-json {s_json} \\\n",
            "        --output-mp4 {target_mp4} \\\n",
            "        --render-mode final\n",
            "\n",
            "print('✅ All 3D scenes successfully rendered and checkpointed in Google Drive!')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🎵 Stage 16: FFmpeg Video Post-Production & Audio Mixing"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "from backend.services.blender_3d.post_production_engine import PostProductionEngine\n",
            "\n",
            "master_mp4 = EPISODE_DIR / f'{plan.episode_id}_master_1080x1920.mp4'\n",
            "post_prod = PostProductionEngine(bgm_path='assets/music/gentle_acoustic_bgm.mp3')\n",
            "\n",
            "print('🎬 Assembling scenes, ducking BGM (-18dB), and creating Master Reel...')\n",
            "success = post_prod.assemble_final_reel(\n",
            "    scene_video_paths=rendered_scene_mp4s,\n",
            "    dialogue_audio_paths=audio_paths,\n",
            "    output_mp4_path=str(master_mp4),\n",
            "    resolution=(1080, 1920),\n",
            "    fps=30\n",
            ")\n",
            "\n",
            "if success:\n",
            "    print(f'🎉 Master Reel successfully assembled: {master_mp4} ({master_mp4.stat().st_size:,} bytes)')\n",
            "else:\n",
            "    print('❌ Master Reel assembly encountered an error.')"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 🔍 Stage 17: Automated Quality Control Verification"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "from backend.services.blender_3d.quality_control_engine import QualityControlEngine\n",
            "\n",
            "qc = QualityControlEngine()\n",
            "report = qc.evaluate_episode(str(master_mp4), rendered_scene_mp4s, expected_duration=plan.target_duration_seconds)\n",
            "\n",
            "qc_file = EPISODE_DIR / 'qc_report.json'\n",
            "with open(qc_file, 'w', encoding='utf-8') as f:\n",
            "    json.dump(report, f, indent=2)\n",
            "\n",
            "print(f'QC Status: {\"PASSED ✅\" if report[\"passed\"] else \"FAILED ❌\"}')\n",
            "print(f'Quality Score: {report[\"score\"]}/100')\n",
            "print(json.dumps(report, indent=2))"
        ]
    },
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "### 📤 Stage 18: Export & Video Preview"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "from IPython.display import Video, display\n",
            "\n",
            "export_dest = DRIVE_DIR / 'exports' / master_mp4.name\n",
            "!cp {master_mp4} {export_dest}\n",
            "print(f'📁 Master Reel exported to Google Drive: {export_dest}')\n",
            "\n",
            "display(Video(str(master_mp4), embed=True, width=360, height=640))"
        ]
    }
]

nb = {
    "cells": notebook_cells,
    "metadata": {
        "accelerator": "GPU",
        "colab": {
            "gpuType": "T4",
            "provenance": []
        },
        "language_info": {
            "name": "python"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 0
}

out_p = Path("notebooks/storyverse_3d_production.ipynb")
out_p.parent.mkdir(parents=True, exist_ok=True)
out_p.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print(f"Successfully generated {out_p} with all 18 execution stages!")
