"""
Luma Dream Machine Ray Video Provider.
High-speed camera dynamics, keyframe transitions, and rich photorealism.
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


class LumaVideoProvider(BaseVideoProvider):
    """
    Adapter for Luma Dream Machine API.
    Official documentation: https://lumalabs.ai/dream-machine/api
    """

    def __init__(self):
        super().__init__(name="luma", cost_per_second=0.040) # ~$0.20 for 5-sec render
        self.api_key = os.getenv("LUMA_API_KEY", "")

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
        self.api_key = os.getenv("LUMA_API_KEY", "")
        if not self.api_key or len(self.api_key.strip()) < 5:
            return False, "LUMA_API_KEY environment variable is not configured."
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
                provider_name="Luma Dream Machine",
                env_var="LUMA_API_KEY",
                signup_url="https://lumalabs.ai/dream-machine/api"
            )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        clip_duration = 5.0
        cost_usd = self.get_pricing_estimate(clip_duration)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        cinematic_prompt = (
            f"Hyper-detailed cinema shot, {shot_type or 'medium shot'}, {camera_movement or 'slow push in'}. "
            f"{prompt}. Indian characters, natural cinematic lighting, film grain, photorealistic."
        )

        payload: Dict[str, Any] = {
            "prompt": cinematic_prompt,
            "aspect_ratio": aspect_ratio
        }

        # Keyframe conditioning
        img_source = first_frame or reference_image
        keyframes: Dict[str, Any] = {}
        if img_source and Path(img_source).exists():
            with open(img_source, "rb") as f:
                b64_start = base64.b64encode(f.read()).decode("utf-8")
            keyframes["frame0"] = {
                "type": "image",
                "url": f"data:image/jpeg;base64,{b64_start}"
            }

        if last_frame and Path(last_frame).exists():
            with open(last_frame, "rb") as f:
                b64_end = base64.b64encode(f.read()).decode("utf-8")
            keyframes["frame1"] = {
                "type": "image",
                "url": f"data:image/jpeg;base64,{b64_end}"
            }

        if keyframes:
            payload["keyframes"] = keyframes

        endpoint = "https://api.lumalabs.ai/dream-machine/v1/generations"

        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            if resp.status_code not in (200, 201):
                return {
                    "success": False,
                    "video_path": None,
                    "provider": self.name,
                    "duration": clip_duration,
                    "cost_usd": 0.0,
                    "error": f"Luma API error ({resp.status_code}): {resp.text}"
                }

            gen_id = resp.json().get("id")
            poll_url = f"https://api.lumalabs.ai/dream-machine/v1/generations/{gen_id}"

            for _ in range(60):
                await asyncio.sleep(5)
                poll_resp = await client.get(poll_url, headers=headers)
                if poll_resp.status_code == 200:
                    gen_data = poll_resp.json()
                    state = gen_data.get("state")
                    if state == "completed":
                        video_url = gen_data.get("assets", {}).get("video")
                        if video_url:
                            v_resp = await client.get(video_url)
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
                    elif state == "failed":
                        return {
                            "success": False,
                            "video_path": None,
                            "provider": self.name,
                            "duration": clip_duration,
                            "cost_usd": 0.0,
                            "error": f"Luma generation failed: {gen_data.get('failure_reason')}"
                        }

        return {
            "success": False,
            "video_path": None,
            "provider": self.name,
            "duration": clip_duration,
            "cost_usd": 0.0,
            "error": "Luma Dream Machine generation timed out."
        }

