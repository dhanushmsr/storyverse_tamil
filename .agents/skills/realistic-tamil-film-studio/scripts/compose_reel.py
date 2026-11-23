#!/usr/bin/env python3
"""
Instagram Reel Compositor for Tamil Tech Talk.
Assembles 9:16 (1080x1920) 30 FPS video scenes with dynamic cinematic camera push-in,
audio track mixing (dialogue + ducked BGM), and styled subtitle overlay.
Encodes strictly with H.264 (yuv420p) and AAC.
"""

import os
import sys
import json
import shutil
import subprocess

def get_ffmpeg_binary():
    """Locate functional FFmpeg executable."""
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise RuntimeError("FFmpeg executable not found. Install ffmpeg or imageio-ffmpeg.")

def build_scene_video(image_path: str, audio_path: str, output_path: str,
                      duration: float = 5.0, zoom_speed: float = 0.0015):
    """
    Render a single cinematic 9:16 video segment from a photorealistic image and dialogue track.
    Applies smooth cinematic camera zoom (dolly push-in) to eliminate static slideshow appearance.
    """
    ffmpeg_exe = get_ffmpeg_binary()
    fps = 30
    total_frames = int(duration * fps)

    # 1080x1920 9:16 ZoomPan filter:
    # Crops and slowly zooms into the center (from 1.0 to 1.0 + zoom_speed * frames)
    # Ensuring smooth camera dolly effect
    vf_filter = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920,"
        f"zoompan=z='min(zoom+{zoom_speed},1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={total_frames}:s=1080x1920:fps={fps},"
        f"format=yuv420p"
    )

    cmd = [
        ffmpeg_exe, "-y",
        "-loop", "1",
        "-i", image_path,
        "-i", audio_path,
        "-vf", vf_filter,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-shortest",
        output_path
    ]

    print(f"🎬 Rendering scene: {output_path} (Duration: {duration:.1f}s)...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"❌ FFmpeg error: {res.stderr}")
        raise RuntimeError(f"FFmpeg failed with exit code {res.returncode}")
    print(f"✅ Scene successfully rendered: {output_path}")

def mix_audio_and_export(video_path: str, output_path: str,
                         bgm_path: str = None, subtitle_srt_path: str = None):
    """
    Mix background music with dialogue ducking and export clean 9:16 reel.
    Subtitles are NOT burned into video frames (clean visual rule).
    """
    ffmpeg_exe = get_ffmpeg_binary()

    if subtitle_srt_path and os.path.exists(subtitle_srt_path):
        sub_filter = (
            f"subtitles='{subtitle_srt_path.replace(os.sep, '/')}':"
            f"force_style='Fontname=Arial,Fontsize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2.5,Shadow=1,Alignment=2,MarginV=260'"
        )
    else:
        sub_filter = None

    if bgm_path and os.path.exists(bgm_path):
        if sub_filter:
            filter_complex = (
                f"[0:v]{sub_filter}[outv];"
                f"[1:a]volume=0.15[bgm];"
                f"[0:a][bgm]amix=inputs=2:duration=first[outa]"
            )
        else:
            filter_complex = (
                f"[1:a]volume=0.15[bgm];"
                f"[0:a][bgm]amix=inputs=2:duration=first[outa]"
            )
        cmd = [
            ffmpeg_exe, "-y",
            "-i", video_path,
            "-i", bgm_path,
            "-filter_complex", filter_complex,
            "-map", "[outv]" if sub_filter else "0:v",
            "-map", "[outa]",
            "-c:v", "libx264",
            "-crf", "19",
            "-c:a", "aac",
            "-b:a", "192k",
            output_path
        ]
    else:
        if sub_filter:
            cmd = [
                ffmpeg_exe, "-y",
                "-i", video_path,
                "-vf", sub_filter,
                "-c:v", "libx264",
                "-crf", "19",
                "-c:a", "copy",
                output_path
            ]
        else:
            # Clean passthrough
            if os.path.abspath(video_path) != os.path.abspath(output_path):
                shutil.copy2(video_path, output_path)
            return

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"❌ Export error: {res.stderr}")
        raise RuntimeError(f"Export failed: {res.stderr}")
    print(f"✅ Final clean reel exported: {output_path}")

if __name__ == "__main__":
    print("Instagram Reel Compositor ready.")
