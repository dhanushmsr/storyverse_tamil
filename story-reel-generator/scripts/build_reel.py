#!/usr/bin/env python3
"""
=============================================================================
Story Reel Generator - Automated 9:16 (1080x1920) Reel Builder
=============================================================================
Assembles 30-second vertical explainer reels from scene images and voice clips.

Features:
- Pure Python + FFmpeg orchestration (no heavy GUI editors needed).
- Automatically trims dead silence from dialogue tracks.
- Loudness normalization via FFmpeg 'loudnorm' (-16 LUFS, balanced dialogue).
- Synchronizes scene image display duration directly to spoken dialogue length.
- Smooth cinematic 9:16 camera motion (subtle dolly zoom/pan).
- Optional background music (BGM) mixing ducked to -22 dB.
- NO burned-in captions or subtitles (as per clean visual specification).
=============================================================================
"""

import os
import sys
import json
import shutil
import argparse
import subprocess
from pathlib import Path

def get_ffmpeg_binary():
    """Locate FFmpeg executable from system PATH or imageio-ffmpeg."""
    ffmpeg_sys = shutil.which("ffmpeg")
    if ffmpeg_sys:
        return ffmpeg_sys
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise RuntimeError("FFmpeg executable not found. Install ffmpeg or run 'pip install imageio-ffmpeg'.")

def get_ffprobe_binary():
    """Locate ffprobe executable if available, otherwise fallback to ffmpeg."""
    ffprobe_sys = shutil.which("ffprobe")
    if ffprobe_sys:
        return ffprobe_sys
    return None

def get_media_duration(media_path: str) -> float:
    """Measure exact duration of an audio or video file in seconds."""
    ffmpeg = get_ffmpeg_binary()
    cmd = [ffmpeg, "-i", media_path]
    res = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    # Parse 'Duration: 00:00:05.42'
    for line in res.stderr.splitlines():
        if "Duration:" in line:
            parts = line.split("Duration:")[1].split(",")[0].strip().split(":")
            hours = float(parts[0])
            minutes = float(parts[1])
            seconds = float(parts[2])
            return hours * 3600 + minutes * 60 + seconds
    return 5.0  # Fallback duration if unparsed

def clean_and_normalize_audio(input_audio: str, output_audio: str,
                               silence_db: int = -45, target_i: float = -16.0) -> float:
    """
    1. Trims leading and trailing silence.
    2. Applies EBU R128 loudness normalization (loudnorm).
    Returns cleaned audio duration.
    """
    ffmpeg = get_ffmpeg_binary()
    os.makedirs(os.path.dirname(os.path.abspath(output_audio)), exist_ok=True)

    # Audio filter:
    # 1. silenceremove leading dead silence
    # 2. areverse + silenceremove + areverse (trims trailing dead silence without cutting internal speech pauses)
    # 3. loudnorm (EBU R128 loudness normalization for broadcast consistency)
    af_filter = (
        f"silenceremove=start_periods=1:start_duration=0.05:start_threshold={silence_db}dB,"
        f"areverse,"
        f"silenceremove=start_periods=1:start_duration=0.05:start_threshold={silence_db}dB,"
        f"areverse,"
        f"loudnorm=I={target_i}:TP=-1.5:LRA=11"
    )

    cmd = [
        ffmpeg, "-y",
        "-i", input_audio,
        "-af", af_filter,
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        output_audio
    ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        # Fallback without silenceremove if audio was already very short
        cmd_fallback = [
            ffmpeg, "-y",
            "-i", input_audio,
            "-af", f"loudnorm=I={target_i}:TP=-1.5:LRA=11",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            output_audio
        ]
        subprocess.run(cmd_fallback, check=True)

    dur = get_media_duration(output_audio)
    return dur

def render_scene_clip(image_path: str, audio_path: str, output_clip: str,
                      zoom_style: str = "in", fps: int = 30):
    """
    Render a single 9:16 vertical video scene (1080x1920) synced to its dialogue audio.
    Applies subtle cinematic zoom/pan motion to prevent static slideshow feel.
    """
    ffmpeg = get_ffmpeg_binary()
    os.makedirs(os.path.dirname(os.path.abspath(output_clip)), exist_ok=True)

    duration = get_media_duration(audio_path)
    # Add small breathing padding (0.15s) at the end of speech
    total_duration = duration + 0.15
    total_frames = int(total_duration * fps)

    # Subtle smooth zoom:
    # 'in': 1.0 -> 1.05
    # 'out': 1.05 -> 1.0
    if zoom_style == "out":
        zoom_expr = f"max(1.05-0.05*(on/{total_frames}),1.0)"
    else:
        zoom_expr = f"min(1.0+0.05*(on/{total_frames}),1.05)"

    vf_filter = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920,"
        f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=1080x1920:fps={fps},"
        f"format=yuv420p"
    )

    cmd = [
        ffmpeg, "-y",
        "-loop", "1",
        "-t", f"{total_duration:.2f}",
        "-i", image_path,
        "-i", audio_path,
        "-vf", vf_filter,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "19",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-t", f"{total_duration:.2f}",
        output_clip
    ]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed rendering scene: {res.stderr}")

def concatenate_and_mix_reel(scene_clips: list, output_reel: str,
                             bgm_path: str = None, bgm_db: float = -22.0):
    """
    Concatenate all individual scene clips and mix optional background music.
    NO subtitles or captions are burned in.
    """
    ffmpeg = get_ffmpeg_binary()
    os.makedirs(os.path.dirname(os.path.abspath(output_reel)), exist_ok=True)

    # Write concat demuxer file
    concat_txt = os.path.join(os.path.dirname(output_reel), "concat_list.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for clip in scene_clips:
            # Escape path for FFmpeg concat demuxer
            clean_path = os.path.abspath(clip).replace("\\", "/")
            f.write(f"file '{clean_path}'\n")

    unmixed_reel = os.path.join(os.path.dirname(output_reel), "temp_unmixed.mp4")

    # Step A: Concatenate scene clips
    cmd_concat = [
        ffmpeg, "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_txt,
        "-c", "copy",
        unmixed_reel
    ]
    subprocess.run(cmd_concat, check=True)

    total_reel_duration = get_media_duration(unmixed_reel)

    # Step B: Mix background music if provided
    if bgm_path and os.path.exists(bgm_path):
        print(f"🎵 Mixing background music ({bgm_path}) ducked to {bgm_db} dB...")
        # Volume conversion: -22dB is approx 0.08
        bgm_vol = 10 ** (bgm_db / 20.0)

        cmd_mix = [
            ffmpeg, "-y",
            "-i", unmixed_reel,
            "-stream_loop", "-1",
            "-i", bgm_path,
            "-filter_complex",
            f"[1:a]volume={bgm_vol:.4f},aloop=loop=-1:size=2e+09[bgm];"
            f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[outa]",
            "-map", "0:v",
            "-map", "[outa]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-t", f"{total_reel_duration:.2f}",
            output_reel
        ]
        subprocess.run(cmd_mix, check=True)
        if os.path.exists(unmixed_reel):
            os.remove(unmixed_reel)
    else:
        # Move unmixed to final output
        if os.path.exists(output_reel):
            os.remove(output_reel)
        os.rename(unmixed_reel, output_reel)

    if os.path.exists(concat_txt):
        os.remove(concat_txt)

    final_dur = get_media_duration(output_reel)
    print(f"🎉 Final 1080x1920 Reel Generated: {output_reel}")
    print(f"⏱️ Total Duration: {final_dur:.2f} seconds | 9:16 Vertical | Clean (No Subtitles)")
    return output_reel

def build_reel_from_manifest(manifest_path: str, output_path: str = "output/final_reel.mp4",
                             bgm_path: str = None):
    """
    Orchestrate full reel building from a scene manifest JSON.
    Manifest format:
    {
      "scenes": [
        {"image": "assets/characters/scene1.jpg", "audio": "temp/audio/line1.mp3", "zoom": "in"},
        {"image": "assets/characters/scene2.jpg", "audio": "temp/audio/line2.mp3", "zoom": "out"}
      ]
    }
    """
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    scenes = data.get("scenes", [])
    if not scenes:
        raise ValueError("Manifest contains no scenes.")

    temp_dir = os.path.join(os.path.dirname(os.path.abspath(output_path)), "temp_scenes")
    os.makedirs(temp_dir, exist_ok=True)

    rendered_clips = []
    print(f"\n🎬 Processing {len(scenes)} scenes...")

    for idx, sc in enumerate(scenes):
        raw_audio = sc["audio"]
        img_path = sc["image"]
        zoom_dir = sc.get("zoom", "in" if idx % 2 == 0 else "out")

        # Step 1: Clean and normalize audio
        clean_audio = os.path.join(temp_dir, f"clean_audio_{idx:02d}.aac")
        dur = clean_and_normalize_audio(raw_audio, clean_audio)
        print(f"  • Scene {idx+1}: Dialogue duration = {dur:.2f}s (Normalized to -16 LUFS)")

        # Step 2: Render 9:16 scene clip with subtle zoom
        clip_path = os.path.join(temp_dir, f"clip_{idx:02d}.mp4")
        render_scene_clip(img_path, clean_audio, clip_path, zoom_style=zoom_dir)
        rendered_clips.append(clip_path)

    # Step 3: Concatenate scenes & mix BGM (no burned subtitles)
    final_video = concatenate_and_mix_reel(rendered_clips, output_path, bgm_path=bgm_path)

    # Clean up temp clips
    shutil.rmtree(temp_dir, ignore_errors=True)
    return final_video

def main():
    parser = argparse.ArgumentParser(description="Assemble 30-Second 9:16 Explainer Reel from scenes.")
    parser.add_argument("--manifest", "-m", required=True, help="Path to scene manifest JSON file.")
    parser.add_argument("--output", "-o", default="output/story_reel.mp4", help="Output MP4 file path.")
    parser.add_argument("--bgm", "-b", default=None, help="Optional background music audio file path.")
    args = parser.parse_args()

    build_reel_from_manifest(args.manifest, args.output, args.bgm)

if __name__ == "__main__":
    main()
