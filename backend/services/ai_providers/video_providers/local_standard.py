"""
Procedural Synthetic Draft Fallback Provider for StoryVerse Tamil.
Explicitly labelled as an offline procedural 2D synthetic placeholder for testing.
NOT genuine photorealistic AI video footage.
"""
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

from backend.services.ai_providers.video_providers.base import BaseVideoProvider
from backend.services.ai_providers.motion_video_provider import MotionVideoProvider

logger = logging.getLogger(__name__)


class ProceduralDraftFallbackProvider(BaseVideoProvider):
    """
    Offline procedural 2D synthetic placeholder engine.
    Used ONLY when explicit Draft testing is requested without cloud API keys.
    Must never be labelled as realistic human video or Premium output.
    """

    def __init__(self, name: str = "local_standard"):
        super().__init__(name=name, cost_per_second=0.0)
        self.engine = MotionVideoProvider()

    @property
    def is_procedural_fallback(self) -> bool:
        return True

    @property
    def quality_tier(self) -> str:
        return "draft"

    @property
    def supports_text_to_video(self) -> bool:
        return True

    @property
    def supports_image_to_video(self) -> bool:
        return False

    @property
    def supports_character_reference(self) -> bool:
        return False

    @property
    def supports_first_last_frame(self) -> bool:
        return False

    def validate_credentials(self) -> Tuple[bool, Optional[str]]:
        # Always available locally for offline unit tests
        return True, None

    async def generate_scene(
        self,
        prompt: str,
        duration: float,
        output_path: Path,
        reference_image: Optional[Path] = None,
        aspect_ratio: str = "9:16",
        first_frame: Optional[Path] = None,
        last_frame: Optional[Path] = None,
        camera_movement: Optional[str] = None,
        shot_type: Optional[str] = None
    ) -> Dict[str, Any]:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        duration = max(3.0, float(duration))

        gender = "female" if any(w in prompt.lower() for w in ["mother", "amma", "woman", "girl", "queen", "female"]) else "male"
        cam_move = camera_movement or "slow_push_in"
        shot = shot_type or "medium_shot"

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            self.engine._render_standard_realistic_scene,
            reference_image,
            prompt,
            duration,
            output_path,
            gender,
            "dramatic",
            True,
            cam_move,
            shot
        )

        success = output_path.exists() and output_path.stat().st_size > 10000
        return {
            "success": success,
            "video_path": output_path if success else None,
            "provider": self.name,
            "duration": duration,
            "cost_usd": 0.0,
            "is_procedural_fallback": True,
            "quality_tier": "draft",
            "warning": (
                "NOTICE: This clip was rendered by the procedural 2D draft placeholder engine. "
                "It is NOT realistic human video. For genuine photorealistic human video, "
                "set FAL_KEY in .env and run in Premium mode."
            ),
            "error": None if success else "Procedural draft rendering failed"
        }


# Backward compatibility alias
LocalStandardVideoProvider = ProceduralDraftFallbackProvider
