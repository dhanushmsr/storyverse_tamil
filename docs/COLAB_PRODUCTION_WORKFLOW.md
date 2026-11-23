# StoryVerse Tamil — Google Colab Production Workflow

## 1. Overview
Google Colab serves as the dedicated headless rendering and production farm for StoryVerse Tamil's Full 3D Animation Engine. Because local machines with integrated graphics (e.g. Intel Iris Xe) lack dedicated high-performance rendering GPUs, Google Colab provides the necessary compute environment (NVIDIA Tesla T4 with 15GB VRAM or High-RAM CPU instances) at **$0.00 cost**.

Persistent assets, 3D character `.blend` files, scene checkpoints, and final rendered videos are saved directly into **Google Drive** to ensure that data survives Colab session resets.

---

## 2. The 18 Lifecycle Execution Stages

| Stage | Operation | Description |
| :---: | :--- | :--- |
| **1** | **Runtime Initialization** | Set up Python 3.10+ virtual execution context and logging. |
| **2** | **Hardware Detection** | Probe CUDA availability (`nvidia-smi`), VRAM capacity, and CPU core count. Selects EEVEE GPU or Cycles CPU mode. |
| **3** | **Dependency Installation** | Install `edge-tts`, `imageio-ffmpeg`, `pydantic`, and required Python libraries. |
| **4** | **Blender Installation** | Download and unpack official Blender 3.6 LTS Linux portable binary (`/opt/blender`). Verify CLI version. |
| **5** | **FFmpeg Validation** | Verify system FFmpeg binary and AAC / H.264 codecs. |
| **6** | **Google Drive Mounting** | Mount `/content/drive` and initialize persistent workspace directory: `StoryVerse_3D/`. |
| **7** | **Project Loading** | Clone or sync repository `dhanushmsr/storyverse_tamil` from GitHub. |
| **8** | **Character Asset Loading** | Load permanent rigged models `velu.blend` and `stella.blend` from persistent Google Drive storage. |
| **9** | **Story & Script Loading** | Ingest episode JSON (e.g. `day01_small_savings.json`) into Scene Planner. |
| **10** | **Audio Generation** | Synthesize line-by-line Tamil dialogues using Edge-TTS (`ValluvarNeural` and `PallaviNeural`). |
| **11** | **Dialogue Timing & Manifest** | Extract exact duration and word boundaries from generated audio files; build dialogue manifest. |
| **12** | **Animation Preparation** | Generate Non-Linear Animation (NLA) tracks: idle loops, gesture clips, and viseme lip-sync keys. |
| **13** | **Blender Scene Generation** | Run `bpy` scene builder to construct 3D environment, position characters, lights, and camera. |
| **14** | **Preview Rendering** | Render fast preview frames / sequence (540×960) for immediate visual confirmation. |
| **15** | **Final Scene Rendering** | Execute headless Blender rendering at 1080×1920 @ 30 FPS for each scene with checkpointing. |
| **16** | **FFmpeg Assembly** | Concatenate scene MP4s, mix dialogue, duck BGM (-18 dB), and overlay synchronized Tamil subtitles. |
| **17** | **Quality Control Verification**| Run automated QC evaluator: verify resolution, frame rate, audio clarity, and scene completeness. |
| **18** | **Export & Archive** | Move final master MP4 and production metadata to Google Drive: `StoryVerse_3D/exports/`. |

---

## 3. Persistent Google Drive Directory Structure

When Google Drive is mounted, the workspace is organized as follows:

```
/content/drive/MyDrive/StoryVerse_3D/
├── assets/
│   ├── characters/
│   │   ├── velu.blend              # Master rigged Velu character model
│   │   ├── stella.blend            # Master rigged Stella character model
│   │   ├── textures/               # Checked lungi, skin, star gradient maps
│   │   └── reference_images/       # Approved visual references
│   ├── environments/
│   │   ├── village_tea_shop.blend  # Modular 3D tea stall, glasses, bench
│   │   └── village_street.blend    # Rural mud road, trees, fence
│   └── audio/
│       └── bgm/                    # Background music tracks
├── episodes/
│   └── day01_small_savings/
│       ├── audio/                  # Generated Tamil dialogue clips
│       │   ├── scene1_velu_01.mp3
│       │   └── scene2_stella_01.mp3
│       ├── manifest.json           # Timing and shot list
│       ├── scenes/                 # Rendered scene clips (checkpoints)
│       │   ├── scene_01.mp4
│       │   ├── scene_02.mp4
│       │   ├── scene_03.mp4
│       │   └── scene_04.mp4
│       └── final_reel/
│           ├── day01_small_savings_master.mp4  # 1080x1920 Final Reel
│           └── qc_report.json                 # Quality control scorecard
└── logs/
    └── render_session_<timestamp>.log
```

---

## 4. Hardware Fallback Strategy

Colab compute instances can vary between GPU allocations (T4) and CPU-only instances. The engine dynamically detects the available environment:

```python
import subprocess, shutil

def configure_render_engine():
    has_nvidia = shutil.which("nvidia-smi") is not None
    if has_nvidia:
        print("[GPU DETECTED] Using Blender EEVEE with GPU acceleration.")
        return {"engine": "BLENDER_EEVEE_NEXT", "samples": 64, "device": "GPU"}
    else:
        print("[CPU MODE] Using Blender EEVEE CPU fallback with optimized sample count.")
        return {"engine": "BLENDER_EEVEE_NEXT", "samples": 32, "device": "CPU"}
```

---

## 5. Fault-Tolerant Checkpoint Recovery

If a Google Colab session is disconnected or times out, the pipeline does **not** restart from scratch:
1. `manifest.json` tracks the state of every scene: `queued`, `rendering`, `completed`.
2. Before rendering Scene $N$, the engine checks whether `/scenes/scene_N.mp4` already exists in Google Drive and passes validation.
3. If already valid, Scene $N$ is skipped, and rendering resumes immediately at the first unrendered scene.
4. Once all scenes are ready, FFmpeg executes the final concatenation and audio mixing in under 15 seconds.
