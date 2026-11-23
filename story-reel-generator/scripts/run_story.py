#!/usr/bin/env python3
"""
=============================================================================
Story Reel Generator - 1-Command End-to-End Pipeline
=============================================================================
Converts a story script JSON into a 30-second 1080x1920 vertical reel video.

Usage:
    python scripts/run_story.py --story examples/sample_story.json --output output/sample_reel.mp4
=============================================================================
"""

import os
import sys
import json
import asyncio
import argparse

# Ensure scripts dir is on sys.path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, SCRIPT_DIR)

from generate_audio import synthesize_story_script
from build_reel import build_reel_from_manifest
from topic_manager import log_episode

def run_pipeline(story_json_path: str, output_path: str = "output/story_reel.mp4",
                 bgm_path: str = None, config_path: str = None):
    """Execute end-to-end reel generation from a story JSON."""
    if not os.path.exists(story_json_path):
        raise FileNotFoundError(f"Story script not found: {story_json_path}")

    with open(story_json_path, "r", encoding="utf-8") as f:
        story_data = json.load(f)

    title = story_data.get("title", "Daily Explainer Story")
    dialogue_script = story_data.get("dialogue", [])

    if not dialogue_script:
        raise ValueError("Story JSON must contain a 'dialogue' array.")

    print("=" * 60)
    print(f"🎬 Story Reel Generator: '{title}'")
    print(f"🎯 Target: 30-Second Vertical Explainer Reel (1080x1920, 9:16)")
    print(f"🚫 Rule: Clean visuals (NO burned subtitles/captions)")
    print("=" * 60)

    # Step 1: Synthesize character-matched audio tracks
    temp_dir = os.path.join(REPO_ROOT, "temp")
    audio_dir = os.path.join(temp_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)

    manifest_scenes = asyncio.run(synthesize_story_script(
        dialogue_script,
        config_path=config_path,
        output_dir=audio_dir
    ))

    # Save manifest
    manifest_data = {"title": title, "scenes": manifest_scenes}
    manifest_path = os.path.join(temp_dir, "scene_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, ensure_ascii=False, indent=2)

    # Step 2: Build reel (silence trimming, loudnorm normalization, sync, camera zoom, optional BGM)
    final_video = build_reel_from_manifest(
        manifest_path=manifest_path,
        output_path=output_path,
        bgm_path=bgm_path
    )

    # Log to topic history
    try:
        category = story_data.get("category", "life_lessons_moral_stories")
        tone = story_data.get("tone", "warm_motivational")
        hook = dialogue_script[0].get("text", "")
        punchline = dialogue_script[1].get("text", "")
        cta = dialogue_script[-1].get("text", "")
        ep_id = f"SRG_EP{len(dialogue_script):03d}"
        log_episode(
            episode_id=ep_id,
            studio="story-reel-generator",
            characters=["Velu", "Stella"],
            category=category,
            tone=tone,
            title=title,
            hook=hook,
            punchline_or_lesson=punchline,
            ending_cta=cta
        )
    except Exception as e:
        print(f"Warning: History logging: {e}")

    print("=" * 60)
    print(f"✅ Video Production Complete!")
    print(f"📁 Output File: {final_video}")
    print("=" * 60)
    return final_video

def main():
    parser = argparse.ArgumentParser(description="Generate 30s Explainer Reel from Story.")
    parser.add_argument("--story", "-s", required=True, help="Path to story script JSON file.")
    parser.add_argument("--output", "-o", default="output/story_reel.mp4", help="Output MP4 file path.")
    parser.add_argument("--bgm", "-b", default=None, help="Optional background music file.")
    parser.add_argument("--config", "-c", default=None, help="Optional custom characters.json config.")
    args = parser.parse_args()

    run_pipeline(args.story, args.output, args.bgm, args.config)

if __name__ == "__main__":
    main()
