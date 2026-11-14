from pathlib import Path
from typing import List, Dict, Any, Optional
from backend.services.ai_providers.image_provider import CinematicImageProvider
from backend.services.ai_providers.motion_video_provider import MotionVideoProvider

class CinematicVisualGenerationAgent:
    """
    Agent 5: Cinematic Visual Generation Agent
    Generates high-fidelity 9:16 vertical cinematic visual assets and real-time motion videos.
    Enforces persistent character consistency, clothing uniformity, lighting aesthetics,
    and mobile-optimized compositions across all episode scenes.
    """

    def __init__(
        self,
        image_provider: Optional[CinematicImageProvider] = None,
        motion_video_provider: Optional[MotionVideoProvider] = None
    ):
        self.image_provider = image_provider or CinematicImageProvider()
        self.motion_video_provider = motion_video_provider or MotionVideoProvider()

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
            
            # Augment prompt with persistent character reference & style attributes
            style_prefix = "Cinematic 9:16 vertical composition, dramatic lighting, photorealistic atmosphere, hyper-detailed, mobile frame focus. "
            full_prompt = f"{style_prefix} {raw_prompt}"
            
            # Append character descriptions if not already in prompt
            for char in character_references:
                c_name = char.get("name") or ""
                c_name_tamil = char.get("name_tamil") or ""
                if (c_name and c_name in full_prompt) or (c_name_tamil and c_name_tamil in full_prompt):
                    full_prompt += f", consistent character {c_name}: {char.get('appearance')}, wearing {char.get('clothing', '')}"

            output_file = episode_dir / f"scene_{scene_num}.jpg"
            image_path = await self.image_provider.generate_image(
                prompt=full_prompt,
                aspect_ratio="9:16",
                output_path=output_file
            )
            generated_paths.append(image_path)

        return generated_paths

    async def generate_scene_motion_videos(
        self,
        scenes: List[Dict[str, Any]],
        character_references: List[Dict[str, Any]],
        episode_dir: Path,
        duration_per_scene: float = 6.0
    ) -> List[Path]:
        """
        Generates real-time 9:16 vertical animated videos featuring talking characters,
        blinking eyes, facial expressions, and dynamic particle atmospheres.
        """
        episode_dir = Path(episode_dir)
        episode_dir.mkdir(parents=True, exist_ok=True)

        motion_clips = []
        for scene in scenes:
            scene_num = scene.get("scene_number", 1)
            raw_prompt = scene.get("visual_prompt", "")
            
            # Identify character gender from context
            gender = "female" if any(w in raw_prompt.lower() for w in ["mother", "amma", "sister", "woman", "girl", "queen", "female"]) else "male"
            
            output_clip = episode_dir / f"scene_{scene_num}_motion.mp4"
            clip_path = await self.motion_video_provider.generate_motion_clip(
                prompt=raw_prompt,
                duration=duration_per_scene,
                output_path=output_clip,
                character_gender=gender,
                is_talking=True
            )
            motion_clips.append(clip_path)

        return motion_clips
