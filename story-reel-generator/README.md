# 🎬 Story Reel Generator

A portable, modular toolkit and AI Agent Skill for turning any daily story, two-character dialogue, or explainer script into a **30-second vertical (9:16, 1080x1920) explainer reel video**.

Designed for **Instagram Reels**, **YouTube Shorts**, and **TikTok**.

---

## ✨ Features

- **Clean Visual Presentation**: **NO burned-in subtitles or captions** in the video frame, giving a clean cinema look that lets native social platform auto-captions do their work.
- **Dynamic 9:16 Camera Motion**: Uses FFmpeg `zoompan` to create subtle cinematic dolly push-in and push-out moves on every scene, eliminating static slideshow vibes.
- **Smart Audio Normalization**:
  - Automatically trims leading and trailing dead silence without cutting natural pauses between words.
  - Broadcast-standard EBU R128 loudness normalization (`loudnorm` at `-16 LUFS`) so both characters sound crisp and balanced.
  - Scene video duration locks directly to spoken audio.
- **Configurable Character System** (`config/characters.json`):
  - **Person 1 (Velu)**: Traditional South Indian man in checkered lungi and white inner t-shirt / banyan with a casual, curious/doubtful tone.
  - **Person 2 (Stella)**: Charming living four-pointed star mascot in dark blue pants with a warm, lovely light tone.
- **Optional Background Music (BGM)**: Cleanly ducks music to `-22 dB` under the dialogue track.
- **100% Free & Open-Source by Default**: Runs locally on Python + Edge-TTS + FFmpeg with zero mandatory paid APIs.

---

## 📁 Repository Structure

```text
story-reel-generator/
├── SKILL.md                          # AI Agent Skill instructions for Antigravity & LLMs
├── README.md                         # This guide
├── requirements.txt                  # Python dependencies (edge-tts, imageio-ffmpeg, Pillow)
├── .env.example                      # Template for optional API keys
├── .gitignore                        # Git exclusion rules
├── config/
│   └── characters.json               # Character visual prompts & voice profiles
├── assets/
│   └── characters/
│       ├── person_1_reference.jpg    # Traditional man in checkered lungi
│       └── person_2_reference.jpg    # Four-pointed star mascot in blue pants
├── scripts/
│   ├── build_reel.py                 # Core FFmpeg compositor (silence trim + loudnorm + zoompan)
│   ├── generate_audio.py             # Voiceover generator via edge-tts
│   └── run_story.py                  # 1-Command end-to-end runner
└── examples/
    ├── sample_story.json             # 30-second sample Tamil story
    └── sample_explainer_reel_30s.mp4 # Pre-rendered 30-second explainer reel video
```

---

## 🚀 Quick Start (1-Command Example)

### 1. Prerequisites & Installation
Ensure you have **Python 3.10+** installed:

```bash
# Clone the repository
git clone https://github.com/your-username/story-reel-generator.git
cd story-reel-generator

# Create a virtual environment
python -m venv .venv

# Activate the virtual environment
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

> **Note on FFmpeg**: The `imageio-ffmpeg` package automatically bundles a working FFmpeg binary. If you already have `ffmpeg` installed on your system PATH, it will be used automatically.

---

### 2. Run the 1-Command Pipeline

Convert the sample story into a 30-second reel video:

```bash
python scripts/run_story.py --story examples/sample_story.json --output output/my_first_reel.mp4
```

To add optional background music (ducked automatically to `-22 dB`):

```bash
python scripts/run_story.py --story examples/sample_story.json --bgm path/to/music.mp3 --output output/my_first_reel.mp4
```

Your video will be saved as a clean, vertical `1080x1920` 30 FPS MP4 video in `output/my_first_reel.mp4`.

---

## 📝 Creating Your Own Stories

Create a JSON file (e.g. `my_story.json`) with alternating lines between `person_1` and `person_2`:

```json
{
  "title": "Why Clouds Rain (மேகம் ஏன் பொழிகிறது)",
  "dialogue": [
    {
      "scene_index": 1,
      "character": "person_1",
      "text": "நட்சத்திர நண்பா, வானத்துல இருக்கிற மேகம் எப்படி திடீர்னு மழையா மாறுது?",
      "image": "assets/characters/person_1_reference.jpg"
    },
    {
      "scene_index": 2,
      "character": "person_2",
      "text": "சூரிய வெப்பத்தால ஆவியான நீர், குளிர்ந்த காற்று படும்போது நீர் துளியா மாறி மழையா பொழியுது Velu!",
      "image": "assets/characters/person_2_reference.jpg"
    },
    {
      "scene_index": 3,
      "character": "person_1",
      "text": "அடடா! அப்போ இது ஒரு சுழற்சியா? தினமும் நடக்குதா?",
      "image": "assets/characters/person_1_reference.jpg"
    },
    {
      "scene_index": 4,
      "character": "person_2",
      "text": "ஆமா! இதான் நீர் சுழற்சி (Water Cycle). பூமி பசுமையா இருக்க இதுதான் காரணம்!",
      "image": "assets/characters/person_2_reference.jpg"
    }
  ]
}
```

Then run:

```bash
python scripts/run_story.py --story my_story.json --output output/water_cycle_reel.mp4
```

---

## 🎨 Customizing Characters & Voices

Edit `config/characters.json` to customize character profiles, appearances, or voice styles:

```json
{
  "person_1": {
    "display_name": "Velu",
    "voice_profile": {
      "default_voice": "ta-IN-ValluvarNeural",
      "pitch": "+1Hz",
      "rate": "+2%"
    }
  },
  "person_2": {
    "display_name": "Stella",
    "voice_profile": {
      "default_voice": "ta-IN-PallaviNeural",
      "pitch": "+3Hz",
      "rate": "+0%"
    }
  }
}
```

For English stories, switch `default_voice` to `en-IN-PrabhatNeural` and `en-IN-NeerjaNeural`, or standard US/UK voices like `en-US-GuyNeural` and `en-US-JennyNeural`.

---

## 🐙 How to Push to GitHub & Reuse Anywhere

To push this repository to GitHub so you can clone it on any machine or server:

```bash
# 1. Check git status
git status

# 2. Stage all files
git add .

# 3. Commit your changes
git commit -m "Initial commit: 30-second vertical explainer reel generator"

# 4. Link your remote GitHub repository
git remote add origin https://github.com/<your-username>/story-reel-generator.git

# 5. Push to main branch
git branch -M main
git push -u origin main
```

### Reusing as an Agent Skill in Other Projects
To use this in any Antigravity or AI agent project:
1. Clone this repo or copy `story-reel-generator/SKILL.md` into your project's `.agents/skills/story-reel-generator/SKILL.md`.
2. Ask your agent:
   > *"Using the story-reel-generator skill, turn this short story into a 30-second explainer reel video."*
3. The agent will read `SKILL.md`, format the dialogue, synthesize the audio, and output the final MP4.

---

## 📄 License
MIT License. Free to use for personal, commercial, and educational content.
