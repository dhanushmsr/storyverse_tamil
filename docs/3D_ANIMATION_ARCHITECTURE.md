# StoryVerse Tamil — Full 3D Animation Engine Architecture

## 1. Overview & Vision
StoryVerse Tamil is being upgraded from 2D static illustration and AI video diffusion models into a **production-grade, 100% automated 3D character animation studio**. This engine generates complete Tamil explainer reels (1080×1920, 9:16, 30 FPS) featuring permanent, reusable animated characters: **Velu** (traditional South Indian village man) and **Stella** (anthropomorphic 4-pointed golden star mascot).

The entire generation pipeline runs at **$0.00 API cost**, leveraging **Blender's Python API (`bpy`)**, **Google Colab** (headless EEVEE/Cycles rendering with CPU fallback), **Google Drive** (persistent model/scene storage), **Microsoft Edge Neural TTS** (Tamil voices: `ValluvarNeural` and `PallaviNeural`), and **FFmpeg** for final post-production mixing.

```
                          +-------------------------------+
                          |  Story & Topic Engine         |
                          |  (Day 01 - Small Savings)     |
                          +---------------+---------------+
                                          |
                                          v
                          +-------------------------------+
                          |  Scene Planning Engine (JSON) |
                          |  - Shot types & camera angles |
                          |  - Dialogue & Character timing|
                          +---------------+---------------+
                                          |
                 +------------------------+------------------------+
                 |                                                 |
                 v                                                 v
+---------------------------------+               +---------------------------------+
|  Tamil Audio & Lip-Sync Engine  |               |  Character Asset & Rig Engine   |
|  - Edge-TTS (Valluvar/Pallavi)  |               |  - Velu (Banyan + Lungi + Rig)  |
|  - Dialogue manifest & Visemes  |               |  - Stella (Star Mascot + Rig)   |
|  - Syllable / Amplitude timing  |               |  - Shape Keys & Facial Controls |
+----------------+----------------+               +----------------+----------------+
                 |                                                 |
                 +------------------------+------------------------+
                                          |
                                          v
                          +-------------------------------+
                          |  Character Animation Engine   |
                          |  - NLA Multi-track blending   |
                          |  - Body gestures & Idles      |
                          |  - Viseme-driven mouth shapes |
                          +---------------+---------------+
                                          |
                                          v
                          +-------------------------------+
                          |  Blender 3D Scene Engine      |
                          |  - 3D Tea shop, street, home  |
                          |  - Cinematic 9:16 Camera rig  |
                          |  - Lighting & Shadow setups   |
                          +---------------+---------------+
                                          |
                                          v
                          +-------------------------------+
                          |  Colab Automated Renderer     |
                          |  - Headless Blender EEVEE/CPU |
                          |  - Checkpoint per scene       |
                          |  - Google Drive persistence   |
                          +---------------+---------------+
                                          |
                                          v
                          +-------------------------------+
                          |  FFmpeg Post-Production Engine|
                          |  - Audio ducking (-18 dB BGM) |
                          |  - Synchronized subtitles     |
                          |  - 1080x1920 30fps H.264 MP4  |
                          +---------------+---------------+
                                          |
                                          v
                          +-------------------------------+
                          |  Quality Control Evaluator    |
                          |  - Motion, blackout & sync QC |
                          |  - Verification report        |
                          +-------------------------------+
```

---

## 2. The 10 Core Production Modules

### Module 1: Story Engine
- **Role**: Ingests story topics, moral lessons, and comedy dialogues.
- **Reuse**: Reuses `backend/agents/script_agent/agent.py` and `story-reel-generator/examples/day01_small_savings.json`.
- **Output**: Multi-character structured dialogue script with scene descriptions, tone, and pacing.

### Module 2: Scene Planning Engine
- **Role**: Translates raw dialogue and story text into a cinematic JSON scene manifest.
- **Output**: Formal scene specifications:
  - Scene duration, environment, characters present.
  - Camera shot type (`wide`, `medium`, `close_up`, `two_shot`, `over_shoulder`).
  - Character emotional state and physical action cues (`thinking`, `shocked`, `pointing`, `floating`).

### Module 3: Character Asset Engine
- **Role**: Generates, stores, and validates permanent 3D assets in `.blend` format.
- **Characters**:
  - **Velu**: South Indian man (35–40), white banyan, checkered lungi, full skeletal armature, facial shape keys (`jaw_open`, `mouth_smile`, `mouth_pucker`, `mouth_wide`, `blink_L`, `blink_R`, `brow_up`).
  - **Stella**: Living 4-pointed golden star, glowing material, dark blue pants, eyes, mouth shape keys, vertical floating/bobbing bone rig.

### Module 4: Character Animation Engine
- **Role**: Non-Linear Animation (NLA) action blending.
- **Capabilities**:
  - Independent track layering: `Base_Idle` + `Gesture_UpperBody` + `Facial_Emotion` + `Mouth_Viseme`.
  - Non-mechanical, natural organic movement (breathing micro-movements, eye saccades, blinks).

### Module 5: Tamil Audio Engine
- **Role**: Generates high-fidelity dialogue audio for every line using Microsoft Edge Neural TTS.
- **Voices**:
  - Velu: `ta-IN-ValluvarNeural` (pitch: +1Hz, rate: +2%).
  - Stella: `ta-IN-PallaviNeural` (pitch: +3Hz, rate: +0%).
- **Loudness**: Pre-normalizes every line to -16 LUFS with EBU R128 compliance.

### Module 6: Lip-Sync Engine
- **Role**: Generates frame-accurate mouth animations matching spoken Tamil phonemes.
- **Viseme Mapping**:
  - `rest` (mouth closed).
  - `open_vowel` (aa, ah, ai).
  - `rounded` (oo, oh).
  - `wide` (ee, eh).
  - `consonant_closed` (m, p, b).
  - `slightly_open` (t, d, k, r, l).
- **Secondary Signals**: Audio amplitude envelope combined with syllable timing, accompanied by head nods and eyebrow emphasis.

### Module 7: Blender Scene Engine (`bpy`)
- **Role**: Programmatically constructs full 3D environments, places lighting, positions camera, and animates camera tracking.
- **Environments**:
  - Village tea shop (`tea_glass`, wooden bench, rustic stall, coconut trees).
  - Village street (`mud road`, village hut, fence, warm sunset).
  - Home veranda & living room.

### Module 8: Rendering Engine
- **Role**: Headless batch rendering in Google Colab or local environment.
- **Engines**:
  - Primary: Blender **EEVEE** (real-time PBR, rapid rendering ~1-2 sec/frame).
  - Fallback: Blender **Cycles** with CPU rendering or OpenGL workbench preview.
- **Resolution**: Preview (540×960) and Final Production (1080×1920 @ 30 FPS).
- **Fault-Tolerance**: Per-scene rendering with disk checkpointing.

### Module 9: FFmpeg Post-Production Engine
- **Role**: Assembles rendered scene image sequences / MP4s, mixes audio tracks, ducks BGM during speech, and renders subtitles.
- **Specification**: 1080×1920, 9:16, 30.0 FPS, H.264 (YUV420p), AAC 192kbps stereo.

### Module 10: Quality Control Engine
- **Role**: Automated post-render verification.
- **Metrics**: Frame sequence continuity, black frame detection, audio-video duration sync, loudness compliance, and visual character presence check.

---

## 3. Technology Stack & Dependencies

| Layer | Technology | Details | Cost |
| :--- | :--- | :--- | :--- |
| **3D Modeling & Rigging** | Blender 3.6 LTS / 4.x (`bpy`) | Headless Python API | **$0.00** |
| **Execution Environment** | Google Colab | Tesla T4 GPU / High-RAM CPU | **$0.00** |
| **Persistent Storage** | Google Drive | `/content/drive/MyDrive/StoryVerse_3D` | **$0.00** |
| **Voice Synthesis** | Edge-TTS | `ta-IN-ValluvarNeural` & `ta-IN-PallaviNeural` | **$0.00** |
| **Video Assembly** | FFmpeg 7.x | Filter complex, loudnorm, sidechain ducking | **$0.00** |
| **Orchestration** | Python 3.10+ | AsyncIO, Pydantic, Click/Argparse | **$0.00** |
| **Version Control** | GitHub | `dhanushmsr/storyverse_tamil` | **$0.00** |

---

## 4. Preservation of Existing StoryVerse Modules
- **Reused**:
  - `story-reel-generator/config/characters.json` (character profiles & voice settings).
  - `story-reel-generator/examples/day01_small_savings.json` (pilot episode dialogue).
  - `backend/services/ai_providers/voice_providers/edge_tts_provider.py` (TTS architecture).
  - `backend/services/video_processing/caption_engine.py` (subtitle styling).
  - `backend/database/models.py` (ORM data schema).
- **Upgraded**:
  - Scene generation pipeline: Upgraded from 2D static image diffusion into full 3D procedural Blender scene assembly.
  - Colab notebook: Dedicated `storyverse_3d_production.ipynb` for 3D asset initialization and headless rendering.
- **Maintained**:
  - Manual Studio UI (`frontend/templates/studio.html`) and studio routers remain completely operational as an alternative creation mode.
