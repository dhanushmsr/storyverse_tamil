import asyncio
import os
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional

class FFmpegVideoCompositor:
    """
    Automated Video Production Engine for 9:16 Instagram Reels.
    Assembles scene visuals with Ken-Burns motion, synchronizes Tamil voiceover,
    ducks background music, burns clean subtitles, and renders 1080x1920 H.264 MP4.
    """

    async def render_reel(
        self,
        scene_images: List[Path],
        voiceover_audio: Path,
        background_music: Optional[Path],
        subtitles_srt: Optional[Path],
        episode_title_tamil: str,
        episode_number: int,
        output_video_path: Path,
        scene_videos: Optional[List[Path]] = None,
        target_fps: int = 30,
        target_width: int = 1080,
        target_height: int = 1920
    ) -> Path:
        output_video_path = Path(output_video_path)
        output_video_path.parent.mkdir(parents=True, exist_ok=True)

        # 1. Get exact voiceover duration
        voice_duration = await self._get_media_duration(voiceover_audio)
        total_duration = max(10.0, voice_duration)

        # Calculate time per scene
        num_scenes = max(1, len(scene_images))
        time_per_scene = total_duration / num_scenes

        temp_clips: List[Path] = []
        temp_dir = output_video_path.parent / "temp_segments"
        temp_dir.mkdir(parents=True, exist_ok=True)

        # Check if real-time motion video clips were provided
        if scene_videos and len(scene_videos) > 0:
            temp_clips = [Path(p) for p in scene_videos if Path(p).exists()]

        # Build scene clips with subtle Ken-Burns zoom if no video clips provided
        if not temp_clips:
            for idx, img_path in enumerate(scene_images, 1):
                clip_path = temp_dir / f"scene_{idx}.mp4"
                await self._create_scene_clip(
                    image_path=img_path,
                    duration=time_per_scene,
                    output_clip=clip_path,
                    width=target_width,
                    height=target_height,
                    fps=target_fps,
                    zoom_in=(idx % 2 == 1)
                )
                temp_clips.append(clip_path)

        # Create concat list file
        concat_txt = temp_dir / "concat_list.txt"
        with open(concat_txt, "w", encoding="utf-8") as f:
            for clip in temp_clips:
                # Use forward slashes for ffmpeg compatibility
                norm_path = str(clip.resolve()).replace("\\", "/")
                f.write(f"file '{norm_path}'\n")

        # Concat video clips with audio mixing
        # Prepare inputs
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(voiceover_audio)
        ]

        if background_music and background_music.exists():
            cmd.extend(["-i", str(background_music)])
            # Audio filter: duck background music by -20dB and mix with voiceover
            filter_complex = (
                "[1:a]volume=1.0[v_speech];"
                "[2:a]volume=0.10,aloop=loop=-1:size=2e+09[bgm];"
                "[v_speech][bgm]amix=inputs=2:duration=first:dropout_transition=2[a_out]"
            )
        else:
            filter_complex = "[1:a]volume=1.0[a_out]"

        # Add subtitle burning if SRT exists and ffmpeg supports it
        escaped_srt = ""
        if subtitles_srt and subtitles_srt.exists():
            # FFmpeg subtitles filter needs escaped Windows path
            clean_srt_path = str(subtitles_srt.resolve()).replace("\\", "/").replace(":", "\\:")
            escaped_srt = f"subtitles='{clean_srt_path}':force_style='FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=2,Alignment=2,MarginV=120'"

        # Combine video filters
        vf_filters = []
        if escaped_srt:
            # We can attempt subtitles filter
            vf_filters.append(escaped_srt)

        # Video filter string
        vf_arg = ",".join(vf_filters) if vf_filters else "null"

        cmd.extend([
            "-filter_complex", filter_complex,
            "-vf", vf_arg,
            "-map", "0:v",
            "-map", "[a_out]",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "22",
            "-pix_fmt", "yuv420p",
            "-r", str(target_fps),
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(output_video_path)
        ])

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()

        # If subtitle filter fails (e.g. missing libass), render without subtitle filter
        if proc.returncode != 0:
            cmd_fallback = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(voiceover_audio)
            ]
            if background_music and background_music.exists():
                cmd_fallback.extend(["-i", str(background_music)])
            cmd_fallback.extend([
                "-filter_complex", filter_complex,
                "-map", "0:v",
                "-map", "[a_out]",
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "22",
                "-pix_fmt", "yuv420p",
                "-r", str(target_fps),
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                str(output_video_path)
            ])
            proc2 = await asyncio.create_subprocess_exec(*cmd_fallback)
            await proc2.communicate()

        # Cleanup temp directory
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass

        return output_video_path

    async def _create_scene_clip(
        self,
        image_path: Path,
        duration: float,
        output_clip: Path,
        width: int,
        height: int,
        fps: int,
        zoom_in: bool = True
    ):
        """Generates a dynamic Ken-Burns pan/zoom video segment from an image."""
        num_frames = int(duration * fps)
        
        # Ken Burns zoompan expression
        if zoom_in:
            z_expr = f"min(zoom+0.0015,1.25)"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
        else:
            z_expr = f"max(1.25-0.0015*on,1.0)"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"

        zoompan_filter = (
            f"scale={width*2}:{height*2},"
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={num_frames}:s={width}x{height}:fps={fps}"
        )

        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-loop", "1", "-i", str(image_path),
            "-vf", zoompan_filter,
            "-t", str(duration),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-r", str(fps),
            str(output_clip),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await proc.communicate()

    async def _get_media_duration(self, media_path: Path) -> float:
        try:
            proc = await asyncio.create_subprocess_exec(
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            val = stdout.decode().strip()
            if val:
                return float(val)
        except Exception:
            pass
        return 30.0

