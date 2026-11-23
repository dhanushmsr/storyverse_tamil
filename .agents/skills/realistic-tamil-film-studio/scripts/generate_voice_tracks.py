#!/usr/bin/env python3
"""
Tamil Voice Synthesis Engine for Tamil Tech Talk.
Generates distinct conversational Tamil audio tracks for Arun and Karthik using edge-tts.
Outputs separate MP3/WAV audio stems and timing data.
"""

import os
import sys
import json
import asyncio
import edge_tts

# Fixed Character Vocal Configurations
CHARACTERS = {
    "Arun": {
        "voice": "ta-IN-ValluvarNeural",
        "pitch": "+2Hz",
        "rate": "+4%",
        "volume": "+0%",
        "role": "Energetic, curious junior developer"
    },
    "Karthik": {
        "voice": "ta-IN-ValluvarNeural",
        "pitch": "-4Hz",
        "rate": "-2%",
        "volume": "+0%",
        "role": "Calm, knowledgeable senior architect"
    }
}

async def synthesize_line(character_name: str, text: str, output_path: str):
    """Synthesize a single dialogue line with character-specific voice tuning."""
    if character_name not in CHARACTERS:
        raise ValueError(f"Unknown character '{character_name}'. Must be 'Arun' or 'Karthik'.")

    cfg = CHARACTERS[character_name]
    communicate = edge_tts.Communicate(
        text=text,
        voice=cfg["voice"],
        rate=cfg["rate"],
        pitch=cfg["pitch"],
        volume=cfg["volume"]
    )
    await communicate.save(output_path)
    print(f"✅ Generated audio for [{character_name}] -> {output_path}")

async def synthesize_episode(dialogue_list, output_dir="output/audio"):
    """
    Synthesize an entire list of dialogue scenes.
    dialogue_list format: [
        {"scene": 1, "character": "Arun", "text": "..."},
        {"scene": 2, "character": "Karthik", "text": "..."}
    ]
    """
    os.makedirs(output_dir, exist_ok=True)
    results = []

    for item in dialogue_list:
        scene_idx = item["scene"]
        char = item["character"]
        text = item["text"]
        out_file = os.path.join(output_dir, f"scene_{scene_idx:02d}_{char.lower()}.mp3")
        await synthesize_line(char, text, out_file)
        results.append({
            "scene": scene_idx,
            "character": char,
            "text": text,
            "audio_file": out_file
        })

    metadata_path = os.path.join(output_dir, "dialogue_manifest.json")
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    return results

if __name__ == "__main__":
    test_lines = [
        {
            "scene": 1,
            "character": "Arun",
            "text": "மச்சான், Cloud Computing-ல Serverless-னா என்னடா? நிஜமாவே அங்க Server-ஏ இருக்காதா?"
        },
        {
            "scene": 2,
            "character": "Karthik",
            "text": "Server கண்டிப்பா இருக்கும் Arun! ஆனா அதை நாம manage பண்ண தேவையில்லை. Code மட்டும் push பண்ணா போதும்!"
        }
    ]
    print("🎙️ Synthesizing test lines for Arun and Karthik...")
    asyncio.run(synthesize_episode(test_lines))
