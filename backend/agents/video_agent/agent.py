from pathlib import Path
from typing import List, Dict, Any, Optional
from backend.services.video_processing.compositor import FFmpegVideoCompositor
from backend.services.ai_providers.audio_provider import CinematicAudioProvider
from backend.agents.video_agent.director import ProfessionalVideoDirector

class VideoProductionAgent:
    """
    Agent 7: Video Production Agent with Integrated Professional Video Director.
    Orchestrates the complete human-editor-style rendering pipeline.
    Combines scene imagery / motion video, cinematic pacing, narration, background music,
    ambient soundscapes, sound effects, and stylized subtitles into a broadcast-quality 1080x1920 MP4 Reel.
    """

    def __init__(
        self,
        compositor: Optional[FFmpegVideoCompositor] = None,
        audio_provider: Optional[CinematicAudioProvider] = None,
        director: Optional[ProfessionalVideoDirector] = None
    ):
        self.compositor = compositor or FFmpegVideoCompositor()
        self.audio_provider = audio_provider or CinematicAudioProvider()
        self.director = director or ProfessionalVideoDirector()

    async def create_editing_plan(
        self,
        script_data: Dict[str, Any],
        characters: Optional[List[Dict[str, Any]]] = None,
        genre: str = "emotional_cinematic",
        target_total_duration: float = 30.0
    ) -> Dict[str, Any]:
        """
        Creates a structured, scene-by-scene director's editing plan before rendering.
        """
        return await self.director.create_director_editing_plan(
            script_data=script_data,
            characters=characters,
            genre=genre,
            target_total_duration=target_total_duration
        )

    async def produce_episode_reel(
        self,
        scene_images: List[Path],
        voiceover_audio: Path,
        subtitles_srt: Path,
        episode_title_tamil: str,
        episode_number: int,
        output_video_path: Path,
        background_genre: str = "emotional_cinematic",
        scene_videos: Optional[List[Path]] = None,
        editing_plan: Optional[Dict[str, Any]] = None,
        caption_style: str = "modern_reels"
    ) -> Dict[str, Any]:
        output_video_path = Path(output_video_path)
        output_video_path.parent.mkdir(parents=True, exist_ok=True)

        # 1. Acquire or generate matching background music
        bgm_path = await self.audio_provider.get_or_generate_background_track(genre=background_genre)

        # 2. Render final Reel via FFmpeg with Director editing plan if provided
        final_video = await self.compositor.render_reel(
            scene_images=scene_images,
            voiceover_audio=voiceover_audio,
            background_music=bgm_path,
            subtitles_srt=subtitles_srt,
            episode_title_tamil=episode_title_tamil,
            episode_number=episode_number,
            output_video_path=output_video_path,
            scene_videos=scene_videos,
            editing_plan=editing_plan,
            caption_style=caption_style
        )

        file_size = final_video.stat().st_size if final_video.exists() else 0
        duration = await self.compositor._get_media_duration(final_video)

        # Meta validation checks
        is_valid_meta_spec = (
            final_video.exists() and
            file_size > 50000 and
            duration > 5.0
        )

        return {
            "video_path": final_video,
            "duration_seconds": round(duration, 2),
            "file_size_bytes": file_size,
            "resolution": "1080x1920",
            "aspect_ratio": "9:16",
            "is_valid_meta_spec": is_valid_meta_spec,
            "editing_plan": editing_plan
        }
