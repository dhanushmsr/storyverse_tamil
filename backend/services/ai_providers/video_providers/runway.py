"""
Runway Gen-3 Alpha / Turbo Video Provider.
Industry standard for cinematic motion, camera controls, and high-fidelity video synthesis.
"""
import asyncio
import base64
import logging
import os
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import httpx

from backend.services.ai_providers.video_providers.base import (
    BaseVideoProvider,
    MissingProviderCredentialsError,
)

logger = logging.getLogger(__name__)


class RunwayVideoProvider(BaseVideoProvider):
    """
    Adapter for Runway Developer API (Gen-3 Alpha / Turbo).
    Official documentation: https://docs.dev.runwayml.com
    """

    def __init__(self):
        super().__init__(name="runway", cost_per_second=0.050) # ~$0.25 for 5-sec render
        self.api_key = os.getenv("RUNWAYML_API_SECRET", "")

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
        return True

    def validate_credentials(self) -> Tuple[bool, Optional[str]]:
        self.api_key = os.getenv("RUNWAYML_API_SECRET", "")
        if not self.api_key or len(self.api_key.strip()) < 5:
            return False, "RUNWAYML_API_SECRET environment variable is not configured."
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
        is_valid, err = self.validate_credentials()
        if not is_valid:
            raise MissingProviderCredentialsError(
                provider_name="Runway Gen-3",
                env_var="RUNWAYML_API_SECRET",
                signup_url="https://runwayml.com/api"
            )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        clip_duration = 10 if duration > 7.0 else 5
        cost_usd = self.get_pricing_estimate(clip_duration)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "X-Runway-Version": "2024-09-13",
            "Content-Type": "application/json"
        }

        # 9:16 portrait ratio format for Runway
        runway_ratio = "768:1280" if aspect_ratio == "9:16" else "1280:768"

        img_source = first_frame or reference_image
        use_image = img_source is not None and Path(img_source).exists()

        cinematic_prompt = (
            f"Cinematic short film shot, {shot_type or 'medium shot'}, {camera_movement or 'slow push in'}. "
            f"{prompt}. Authentic Indian realism, 8k Arri raw footage, perfect human motion, no artifacts."
        )

        payload: Dict[str, Any] = {
            "model": "gen3a_turbo",
            "promptText": cinematic_prompt,
            "duration": clip_duration,
            "ratio": runway_ratio
        }

        if use_image:
            with open(img_source, "rb") as f:
                b64_img = base64.b64encode(f.read()).decode("utf-8")
            payload["promptImage"] = f"data:image/jpeg;base64,{b64_img}"

        if last_frame and Path(last_frame).exists():
            with open(last_frame, "rb") as f:
                b64_last = base64.b64encode(f.read()).decode("utf-8")
            payload["lastFrameImage"] = f"data:image/jpeg;base64,{b64_last}"

        endpoint = "https://api.dev.runwayml.com/v1/image_to_video"

        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            if resp.status_code not in (200, 201):
                return {
                    "success": False,
                    "video_path": None,
                    "provider": self.name,
                    "duration": clip_duration,
                    "cost_usd": 0.0,
                    "error": f"Runway API error ({resp.status_code}): {resp.text}"
                }

            task_id = resp.json().get("id")
            poll_endpoint = f"https://api.dev.runwayml.com/v1/tasks/{task_id}"

            # Poll for completion
            for _ in range(60):
                await asyncio.sleep(5)
                poll_resp = await client.get(poll_endpoint, headers=headers)
                if poll_resp.status_code == 200:
                    task_data = poll_resp.json()
                    status = task_data.get("status")
                    if status == "SUCCEEDED":
                        output_urls = task_data.get("output", [])
                        if output_urls:
                            v_resp = await client.get(output_urls[0])
                            if v_resp.status_code == 200:
                                with open(output_path, "wb") as f:
                                    f.write(v_resp.content)
                                return {
                                    "success": True,
                                    "video_path": output_path,
                                    "provider": self.name,
                                    "duration": clip_duration,
                                    "cost_usd": cost_usd,
                                    "error": None
                                }
                    elif status == "FAILED":
                        return {
                            "success": False,
                            "video_path": None,
                            "provider": self.name,
                            "duration": clip_duration,
                            "cost_usd": 0.0,
                            "error": f"Runway task failed: {task_data.get('failure')}"
                        }

        return {
            "success": False,
            "video_path": None,
            "provider": self.name,
            "duration": clip_duration,
            "cost_usd": 0.0,
            "error": "Runway video generation timed out."
        }

