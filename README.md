# ௐ Tamil StoryVerse AI — Professional Human-Quality Video Production System

> **Autonomous Tamil Storytelling AI & Professional Video Production Studio for Instagram Reels & YouTube Shorts**

StoryVerse Tamil is a professional AI-assisted video production system and multi-agent platform that creates, voices, animates, scores, edits, evaluates, and publishes high-retention serialized 9:16 vertical Tamil storytelling Reels.

Rather than producing artificial slideshows or cartoon animations, StoryVerse Tamil incorporates a **Professional Video Director Agent**, a **Tamil Voice Director**, **Cinematic Audio Engineering with Sidechain Ducking**, **Photorealistic Human Visuals with Character Reference Consistency**, and an **Animated Subtitle Engine** with word-level karaoke synchronization.

---

## 🌟 Key Upgraded Capabilities

### 1. Professional Video Director Agent
- **Script Analysis & Editing Plans**: Analyzes full Tamil narrative scripts before video generation and crafts a structured, scene-by-scene cinematography blueprint.
- **Cinematic Shot Progression**: Employs intentional shot types (`wide_establishing`, `medium_shot`, `close_up`, `extreme_close_up`, `over_the_shoulder`, `reaction`).
- **Camera Movements**: Choreographs physical camera movements (`slow_push_in`, `slow_pan_right`, `tracking`, `handheld_subtle`, `locked_tripod`).
- **Film Editing Techniques**: Uses J-cuts (audio lead-ins), L-cuts (audio spill-overs), match cuts, and strategic silence before dramatic beats.
- **Atmospheric Lighting**: Calibrates lighting palettes (`golden_hour_cinematic`, `chiaroscuro_shadows`, `moody_blue_moonlight`, `ancient_torchlight`).

### 2. Realistic Human Visual Generation
- **Character Reference Consistency**: `CharacterReferenceManager` stores and persists character portraits in `media/character_references/` and feeds reference embeddings into diffusion and motion models.
- **3-Tier Visual Engine**:
  - **Draft Tier ($0.00)**: Instant compositional preview for rapid storyboarding.
  - **Standard Tier ($0.00)**: 1080×1920 vertical cinematic frames enhanced with 3D depth-parallax camera physics, volumetric lighting rays, particle motes, and film grain via FFmpeg. Eliminates cartoon stick figures, ellipses, and basic slideshow zooms.
  - **Premium Tier (~$0.15/min)**: Cloud AI image-to-video / text-to-video adapters (Fal.ai Kling 1.6 / Luma Dream Machine / Runway Gen-3) for authentic human motion and lifelike micro-expressions.
- **Media Validation**: Automatically inspects generated video files for valid moov atoms, minimum bitrate, dimensions (1080×1920), and minimum duration before accepting.

### 3. Professional Tamil Voice Director
- **Semantic Prosody & Segmentation**: Splits Tamil scripts into grammatical clauses with natural punctuation pauses (150ms–800ms) rather than robotic sentence chopping.
- **7 Emotive Style Profiles**: `suspense`, `horror`, `emotional`, `historical`, `motivational`, `comedy`, and `conversational`.
- **Word-Level Subtitle Alignment**: Directly captures true word boundary timestamps streamed from Edge-TTS (`WordBoundary` events in 100ns ticks), with precision syllable fallback. Eliminates crude character-length estimations.
- **Dual-Pass Normalization**: Calibrates speech volume to standard -14 LUFS integrated loudness with zero digital clipping.

### 4. Professional Audio Engineering & Sound Design
- **Sidechain Ducking**: Automatically attenuates background music by -18 dB whenever Tamil speech is detected, restoring full volume during dramatic pauses.
- **Multi-Genre Music Synthesis**: Original, royalty-free multi-instrument arrangements:
  - *Emotional Cinematic* (C-minor string harmonics, warm piano, harp arpeggios)
  - *Suspense Thriller* (Binaural sub-bass tension drone, staccato hits)
  - *Historical Epic* (Ancient bronze horn fifths, deep timpani, temple bells)
  - *Inspirational* (Radiant D-major harmonies, acoustic overtones)
  - *Light Whimsical* (Playful pizzicato, marimba rhythms)
- **Foley & Ambient Soundscapes**: Generates environmental room tones (`village_breeze`, `night_ambience`, `room_tone`) and discrete SFX (`impact_hit`, `heartbeat`, `whoosh`, `bell_chime`).

### 5. Animated Caption & Subtitle Engine
- **Active Word Karaoke Highlighting**: Advanced SubStation Alpha (`.ass`) rendering with yellow/cyan pop highlighting as each Tamil word is spoken.
- **Safe-Zone Positioning**: Automatically applies a bottom 280px margin to avoid UI overlap with Instagram Reels and YouTube Shorts overlay buttons (like, comment, share, audio disc).
- **Tamil Unicode Typography**: Uses FFmpeg-compatible Unicode font declarations (`Noto Sans Tamil`, `Latha`, `Vijaya`, `Arial Unicode MS`).
- **5 Visual Caption Presets**:
  1. `modern_reels` (Modern Short-form bold with drop shadow)
  2. `highlight_keyword` (Cyan keyword pop with dynamic glow)
  3. `cinematic` (Gold italic serif in letterbox safe area)
  4. `emotional_story` (Soft lavender italic for dramatic beats)
  5. `minimal_documentary` (Clean white subtitle with subtle outline)

### 6. Video Quality Control & Automated Scoring
- **Dedicated Quality Evaluator (`VideoQualityEvaluator`)**: Probes resolution (1080×1920, 9:16), frame rate, duration, black frames (`blackdetect`), frozen frames (`freezedetect`), audio loudness (`volumedetect`), true peak clipping, audio-video sync drift (<0.15s), and Tamil subtitle coverage.
- **Quality Scorecard**: Produces an executive 0–100 quality score and detailed diagnostic report before video approval.

### 7. Upgraded Studio UI & REST API
- **Scene Timeline Track**: Interactive visual timeline showing scenes, shot types, camera moves, and audio ducking cues.
- **Character Reference Panel**: Portrait cards with "Upload Reference Photo" to lock facial features for visual consistency.
- **Caption Style Customizer & Live Preview**: Switch presets with animated real-time subtitle preview.
- **Audio Engineering Controls**: Multi-genre BGM selector and sidechain ducking level slider.
- **Approval Workflow**: "Approve for Publishing" button with director notes and manual export.
- **Single-Scene Regeneration**: Regenerate any specific scene independently without re-rendering the entire video.

---

## 🏛️ System Architecture

```text
storyverse_tamil/
│
├── frontend/
│   ├── templates/
│   │   ├── index.html             # Automated Autonomous Dashboard
│   │   └── studio.html            # Realistic Reels Production Studio
│   └── static/                    # CSS, JS, Assets
│
├── backend/
│   ├── main.py                    # FastAPI server & route registration
│   ├── api/
│   │   ├── router.py              # Dashboard & Settings REST endpoints
│   │   └── studio_router.py       # Studio API: director, scenes, upload ref, QC
│   ├── core/
│   │   ├── config.py              # Environment variables & auto FFmpeg injection
│   │   ├── quality_control.py     # 17-point acceptance content quality gate
│   │   └── quality_evaluator.py   # Automated 0-100 video production evaluator
│   ├── database/
│   │   ├── models.py              # SQLAlchemy schema (ReelsProject, ProjectScene, etc.)
│   │   ├── session.py             # Async & sync database session engines
│   │   └── migrate_studio.py      # Studio schema migration script
│   ├── scheduler/
│   │   └── engine.py              # Persistent APScheduler with SQLAlchemy JobStore
│   ├── workers/
│   │   ├── pipeline_runner.py     # Autonomous daily pipeline runner
│   │   └── reels_pipeline.py      # Studio video pipeline with Director & Audio mastering
│   ├── services/
│   │   ├── ai_providers/
│   │   │   ├── audio_provider.py         # Multi-genre BGM & sidechain ducking engine
│   │   │   ├── character_manager.py      # Character reference storage & conditioning
│   │   │   ├── image_provider.py         # Cinematic image provider
│   │   │   ├── motion_video_provider.py  # 3-tier motion video & 3D depth-parallax engine
│   │   │   ├── multi_voice_engine.py     # Edge-TTS / gTTS dual engine
│   │   │   ├── tamil_script_analyzer.py  # Scene breakdown & character detector
│   │   │   ├── video_provider_hub.py     # Unified provider abstraction
│   │   │   └── voice_provider.py         # Tamil voice synthesis & WordBoundary subtitles
│   │   ├── instagram/graph_api.py        # Meta Instagram Graph API client
│   │   └── video_processing/
│   │       ├── caption_engine.py         # Word-level ASS animated subtitle engine
│   │       └── compositor.py             # FFmpeg film video compositor (J-cuts, L-cuts)
│   └── agents/
│       ├── video_agent/
│       │   ├── director.py        # Professional Video Director Agent
│       │   └── agent.py           # Video Production Agent
│       ├── voice_agent/
│       │   ├── director.py        # Tamil Voice Director (prosody & segmentation)
│       │   └── agent.py           # Tamil Voiceover Agent
│       ├── visual_agent/          # Cinematic Visual Agent
│       ├── script_agent/          # 30s Reel Episode Script Generator
│       ├── continuity_agent/      # Episodic Memory & Consistency Agent
│       ├── research_agent/        # Tamil Story Research Agent
│       ├── tamil_writer_agent/    # Creative Story Arc Writer
│       ├── marketing_agent/       # Instagram Marketing Agent
│       └── analytics_agent/       # Audience Analytics & Insights Agent
│
├── media/                         # Media store for videos, audio, references, subtitles
├── tests/
│   ├── test_acceptance.py         # 18 automated system acceptance tests
│   ├── test_director_and_audio.py # Unit tests for Director, Voice, Audio, ASS Captions, QC
│   ├── test_dual_track_and_growth.py # Dual independent story track tests
│   └── test_motion_video.py       # Motion video provider & media validation tests
├── .env.example                   # Environment configuration template
└── requirements.txt               # Python package dependencies
```

---

## 🚀 Quick Start Guide

### 1. Requirements
- Python 3.11+
- FFmpeg (bundled via `imageio-ffmpeg` or installed on system PATH)

### 2. Environment Setup
```powershell
# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt greenlet gtts imageio-ffmpeg

# Copy environment template
cp .env.example .env
```

### 3. Initialize & Migrate Database
```powershell
python -m backend.database.session
python -m backend.database.migrate_studio
```

### 4. Launch Studio & Dashboard
```powershell
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
Open **[http://localhost:8000/studio](http://localhost:8000/studio)** for the **Tamil Realistic Reels Studio**, or **[http://localhost:8000](http://localhost:8000)** for the Automated Dashboard.

---

## 🧪 Automated Test Suite

Run the complete test suite (29 tests):
```powershell
pytest tests/ -v
```

### Verified Test Modules:
- `tests/test_director_and_audio.py`: Director editing plan creation, Tamil voice prosody, ASS subtitle generation, audio sidechain ducking, video quality evaluation.
- `tests/test_motion_video.py`: 3-tier motion video generation, 3D depth-parallax camera physics, and container media validation.
- `tests/test_acceptance.py`: Full 18-step end-to-end acceptance suite covering research, scripts, visuals, video rendering, quality control, scheduling, and publishing.
- `tests/test_dual_track_and_growth.py`: Dual-track morning/evening generation, budget monitoring, weekly growth reports, and scheduler resilience.

---

## 💰 Cost Breakdown & Quality Tiers

| Tier | Provider | Cost Per Minute | Quality & Characteristics |
|---|---|---|---|
| **Draft** | Local Engine | **$0.00** | Fast compositional preview for storyboard validation. |
| **Standard (Default)** | Local 3D Parallax + FFmpeg | **$0.00** | Clean 1080×1920 vertical video with depth-based camera movement, volumetric lighting rays, particle motes, film grain, and sidechain ducked audio. Zero API cost. |
| **Premium** | Fal.ai (Kling 1.6 / Luma Dream Machine) | **~$0.15** | Cloud-rendered photorealistic human motion and lifelike facial micro-expressions conditioned on uploaded character reference photos. |

---

## 🔐 Configuration Reference

Key variables in `.env`:
```env
# Optional Cloud AI Video Generation
FAL_KEY=your_fal_ai_key_here
USE_CLOUD_AI_VIDEO=false
CLOUD_AI_VIDEO_PROVIDER=fal_kling

# Tamil Voice Synthesis
TAMIL_TTS_ENGINE=edge_tts
BGM_DUCKING_DB=-18.0
DEFAULT_CAPTION_PRESET=modern_reels

# Meta Instagram Graph API (for auto-publishing)
INSTAGRAM_APP_ID=your_app_id
INSTAGRAM_APP_SECRET=your_app_secret
INSTAGRAM_ACCESS_TOKEN=your_token
INSTAGRAM_USER_ID=your_account_id
```
