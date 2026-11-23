#!/usr/bin/env python3
"""
=============================================================================
Story Reel Generator - Voiceover Synthesis Engine
=============================================================================
Synthesizes character-matched voice tracks using edge-tts:
- Person 1: Casual doubtful/curious tone (traditional man in checkered lungi)
- Person 2: Warm, lovely light tone (living four-pointed star mascot in dark blue pants)
=============================================================================
"""

import os
import sys
import json
import asyncio
from pathlib import Path

# Try importing edge-tts
try:
    import edge_tts
except ImportError:
    # Try importing from local virtual environment
    workspace_venv = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".venv", "Lib", "site-packages"))
    if os.path.exists(workspace_venv):
        sys.path.insert(0, workspace_venv)
        import edge_tts

def load_character_config(config_path: str = None) -> dict:
    """Load character visual and vocal definitions from characters.json."""
    if not config_path:
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "characters.json")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

async def synthesize_line(text: str, voice_cfg: dict, output_path: str):
    """Synthesize a single dialogue line with character-specific voice tuning."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    voice_name = voice_cfg.get("default_voice", "ta-IN-ValluvarNeural")
    pitch = voice_cfg.get("pitch", "+0Hz")
    rate = voice_cfg.get("rate", "+0%")
    volume = voice_cfg.get("volume", "+0%")

    communicate = edge_tts.Communicate(
        text=text,
        voice=voice_name,
        pitch=pitch,
        rate=rate,
        volume=volume
    )
    await communicate.save(output_path)
    print(f"  🎙️ Synthesized [{voice_cfg.get('tone', 'Voice')}]: {output_path}")

async def synthesize_story_script(script_data: list, config_path: str = None,
                                  output_dir: str = "temp/audio") -> list:
    """
    Synthesize an entire list of story dialogue lines.
    script_data format:
    [
      {"character": "person_1", "text": "மச்சான், இந்த Star நிஜமாவே வானத்துல இருந்து வந்துச்சா?"},
      {"character": "person_2", "text": "ஆமா Velu! உன் எல்லா சந்தேகத்தையும் தீர்க்கவே நான் வந்திருக்கேன்!"}
    ]
    """
    cfg = load_character_config(config_path)
    char_map = cfg.get("characters", {})

    manifest_scenes = []
    print(f"\n🎙️ Synthesizing {len(script_data)} dialogue lines...")

    for idx, item in enumerate(script_data):
        char_key = item.get("character", "person_1")
        text = item.get("text", "")
        image_override = item.get("image")

        if char_key not in char_map:
            raise KeyError(f"Character '{char_key}' not defined in characters.json")

        c_info = char_map[char_key]
        voice_cfg = c_info["voice_profile"]
        img_path = image_override or c_info["visual_profile"]["reference_image"]

        audio_file = os.path.join(output_dir, f"line_{idx+1:02d}_{char_key}.mp3")
        await synthesize_line(text, voice_cfg, audio_file)

        manifest_scenes.append({
            "scene_index": idx + 1,
            "character": char_key,
            "character_name": c_info.get("display_name", char_key),
            "text": text,
            "image": img_path,
            "audio": audio_file,
            "zoom": "in" if idx % 2 == 0 else "out"
        })

    return manifest_scenes

if __name__ == "__main__":
    test_script = [
        {"character": "person_1", "text": "மச்சான், என்ன இது? புதுசா ஒரு வெளிச்சம் தெரியுது?"},
        {"character": "person_2", "text": "வணக்கம் Velu! நான் தான் உன் நட்சத்திர நண்பன். உன் சந்தேகம் என்னன்னு சொல்லு!"}
    ]
    print("Testing Voiceover Synthesis...")
    asyncio.run(synthesize_story_script(test_script))
