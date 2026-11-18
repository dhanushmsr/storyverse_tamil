from pathlib import Path
from typing import List, Dict, Any, Optional
from backend.services.ai_providers.image_provider import CinematicImageProvider
from backend.services.ai_providers.video_provider_hub import VideoProviderHub

class CinematicVisualGenerationAgent:
    """
    Agent 5: Cinematic Visual Generation Agent
    Generates genuine AI video scenes via VideoProviderHub routing across
    photorealistic cloud AI providers (Fal.ai Kling, Runway Gen-3, Luma, Minimax)
    with persistent character references and cinematography camera physics.
    """

    def __init__(
        self,
        image_provider: Optional[CinematicImageProvider] = None,
        video_hub: Optional[VideoProviderHub] = None
    ):
        self.image_provider = image_provider or CinematicImageProvider()
        self.video_hub = video_hub or VideoProviderHub()

    async def generate_scene_visuals(
        self,
        scenes: List[Dict[str, Any]],
        character_references: List[Dict[str, Any]],
        episode_dir: Path
    ) -> List[Path]:
        episode_dir = Path(episode_dir)
        episode_dir.mkdir(parents=True, exist_ok=True)

        generated_paths = []
        for scene in scenes:
            scene_num = scene.get("scene_number", 1)
            raw_prompt = scene.get("visual_prompt", "")
            shot_type = scene.get("shot_type", "medium_shot")
            cam_move = scene.get("camera_movement", "slow_push_in")
            
            # Augment prompt with persistent character reference & style attributes
            style_prefix = "Cinematic 9:16 vertical composition, dramatic lighting, photorealistic atmosphere, hyper-detailed, mobile frame focus. "
            full_prompt = f"{style_prefix} {raw_prompt}"
            
            matching_char = None
            for char in character_references:
                c_name = char.get("name") or ""
                c_name_tamil = char.get("name_tamil") or ""
                if (c_name and c_name in full_prompt) or (c_name_tamil and c_name_tamil in full_prompt):
                    full_prompt += f", consistent character {c_name}: {char.get('appearance')}, wearing {char.get('clothing', '')}"
                    matching_char = char

            output_file = episode_dir / f"scene_{scene_num}.jpg"
            image_path = await self.image_provider.generate_image(
                prompt=full_prompt,
                aspect_ratio="9:16",
                output_path=output_file,
                character_reference=matching_char,
                shot_type=shot_type,
                camera_movement=cam_move
            )
            generated_paths.append(image_path)

        return generated_paths

    async def generate_scene_motion_videos(
        self,
        scenes: List[Dict[str, Any]],
        character_references: List[Dict[str, Any]],
        episode_dir: Path,
        duration_per_scene: float = 6.0,
        quality_tier: str = "draft"
    ) -> List[Path]:
        """
        Generates individual 9:16 vertical video scenes based on the actual story script,
        routing to genuine AI video providers via VideoProviderHub.
        """
        episode_dir = Path(episode_dir)
        episode_dir.mkdir(parents=True, exist_ok=True)

        motion_clips = []
        for scene in scenes:
            scene_num = scene.get("scene_number", 1)
            raw_prompt = scene.get("visual_prompt", "")
            shot_type = scene.get("shot_type", "medium_shot")
            cam_move = scene.get("camera_movement", "slow_push_in")
            sc_duration = float(scene.get("duration", duration_per_scene))
            
            ref_face = None
            for c in character_references:
                if c.get("name", "").lower() in raw_prompt.lower() or c.get("name_tamil", "") in raw_prompt:
                    if c.get("face_reference_path") and Path(c["face_reference_path"]).exists():
                        ref_face = Path(c["face_reference_path"])
                    break
            
            output_clip = episode_dir / f"scene_{scene_num}_motion.mp4"
            clip_res = await self.video_hub.generate_scene_video(
                prompt=raw_prompt,
                duration=sc_duration,
                output_path=output_clip,
                reference_image=ref_face,
                quality_tier=quality_tier,
                camera_movement=cam_move,
                shot_type=shot_type
            )
            clip_path = clip_res.get("video_path") or output_clip
            motion_clips.append(clip_path)

        return motion_clips
