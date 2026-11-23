"""
=============================================================================
StoryVerse Tamil — Full 3D Animation Video Provider Adapter
=============================================================================
Connects the StoryVerse Tamil pipeline to the Blender 3D Animation Engine:
- Permanent rigged 3D characters (Velu & Stella)
- Tamil phoneme lip-sync and organic acting
- Zero cloud API fees ($0.00 cost)
- Supports preview and final production rendering (Colab & Local)
=============================================================================
"""

import os
import shutil
import asyncio
import subprocess
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

from backend.services.ai_providers.video_providers.base import BaseVideoProvider


class Blender3DVideoProvider(BaseVideoProvider):
    """
    Adapter for the Full 3D Character Animation Engine in Blender.
    """

    def __init__(self):
        super().__init__(name="blender_3d", cost_per_second=0.0)
        self.blender_bin = shutil.which("blender")

    @property
    def supports_text_to_video(self) -> bool:
        return True

    @property
    def supports_image_to_video(self) -> bool:
        return True

    @property
    def supports_character_reference(self) -> bool:
        return True

    @property
    def supports_first_last_frame(self) -> bool:
        return False

    def validate_credentials(self) -> Tuple[bool, Optional[str]]:
        # 3D Animation Engine requires zero external API keys ($0.00)
        return True, None

    async def check_health(self) -> Dict[str, Any]:
        has_blender = self.blender_bin is not None
        return {
            "status": "ok",
            "service": "StoryVerse Tamil Full 3D Animation Engine",
            "cost_per_second": 0.0,
            "local_blender_installed": has_blender,
            "colab_notebook": "notebooks/storyverse_3d_production.ipynb"
        }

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

        if self.blender_bin:
            # Execute Blender headless rendering if binary exists
            script_path = Path(__file__).resolve().parent.parent.parent.parent / "backend/services/blender_3d/scripts/render_pipeline.py"
            # For quick scene requests, dispatch render
            cmd = [
                self.blender_bin, "-b", "-P", str(script_path), "--",
                "--output-mp4", str(output_path),
                "--render-mode", "preview"
            ]
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: subprocess.run(cmd, capture_output=True))
        else:
            # Fallback to local standard compositor
            from backend.services.ai_providers.video_providers.local_standard import LocalStandardVideoProvider
            fallback = LocalStandardVideoProvider()
            return await fallback.generate_scene(
                prompt=prompt,
                duration=duration,
                output_path=output_path,
                reference_image=reference_image or Path("media/character_references/velu_stella_tea_shop.jpg"),
                aspect_ratio=aspect_ratio,
                camera_movement=camera_movement,
                shot_type=shot_type
            )

        return {
            "success": output_path.exists() and output_path.stat().st_size > 10000,
            "video_path": output_path,
            "provider": self.name,
            "duration": duration,
            "cost_usd": 0.0,
            "quality_tier": "full_3d",
            "is_procedural_fallback": False
        }
