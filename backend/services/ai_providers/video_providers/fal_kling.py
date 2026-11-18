"""
Fal.ai Kling v1.5 / v1.6 Pro Video Provider.
High photorealism, realistic human expressions, Indian demographic fidelity,
and reference-image-conditioned Image-to-Video generation.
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


class FalKlingVideoProvider(BaseVideoProvider):
    """
    Adapter for Fal.ai Kling Video Generation (Text-to-Video & Image-to-Video).
    Official documentation: https://fal.ai/models/fal-ai/kling-video/v1.5/pro/text-to-video
    """

    def __init__(self):
        super().__init__(name="fal_kling", cost_per_second=0.030) # ~$0.15 for 5-sec render
        self.api_key = os.getenv("FAL_KEY", "")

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
        self.api_key = os.getenv("FAL_KEY", "")
        if not self.api_key or len(self.api_key.strip()) < 5:
            return False, "FAL_KEY environment variable is not configured or empty."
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
                provider_name="Fal.ai Kling Video",
                env_var="FAL_KEY",
                signup_url="https://fal.ai/dashboard/keys"
            )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Map requested duration to supported Kling intervals (5 or 10 seconds)
        clip_duration = "10" if duration > 7.0 else "5"
        dur_num = 10.0 if clip_duration == "10" else 5.0
        cost_usd = self.get_pricing_estimate(dur_num)

        # Determine endpoint: Image-to-Video if reference image or first frame provided
        img_source = first_frame or reference_image
        use_i2v = img_source is not None and Path(img_source).exists()

        endpoint = (
            "https://queue.fal.run/fal-ai/kling-video/v1.5/pro/image-to-video"
            if use_i2v
            else "https://queue.fal.run/fal-ai/kling-video/v1.5/pro/text-to-video"
        )

        headers = {
            "Authorization": f"Key {self.api_key}",
            "Content-Type": "application/json"
        }

        # Enhance prompt for photorealistic cinema
        cinematic_prompt = (
            f"Hyperrealistic 8k cinematic shot, {shot_type or 'medium shot'}, {camera_movement or 'slow push in'}. "
            f"{prompt}. Natural Indian human skin texture, volumetric shadows, master lighting, 35mm lens."
        )

        payload: Dict[str, Any] = {
            "prompt": cinematic_prompt,
            "duration": clip_duration,
            "aspect_ratio": aspect_ratio
        }

        if use_i2v:
            with open(img_source, "rb") as f:
                b64_img = base64.b64encode(f.read()).decode("utf-8")
            payload["image_url"] = f"data:image/jpeg;base64,{b64_img}"

        async with httpx.AsyncClient(timeout=300.0) as client:
            submit_resp = await client.post(endpoint, headers=headers, json=payload)
            if submit_resp.status_code not in (200, 201, 202):
                return {
                    "success": False,
                    "video_path": None,
                    "provider": self.name,
                    "duration": dur_num,
                    "cost_usd": 0.0,
                    "error": f"Fal.ai submission failed ({submit_resp.status_code}): {submit_resp.text}"
                }

            data = submit_resp.json()
            request_id = data.get("request_id")
            status_url = data.get("status_url") or f"https://queue.fal.run/fal-ai/kling-video/requests/{request_id}"
            response_url = data.get("response_url") or f"https://queue.fal.run/fal-ai/kling-video/requests/{request_id}/response"

            # Poll for completion (up to 300s)
            for _ in range(60):
                await asyncio.sleep(5)
                poll_resp = await client.get(status_url, headers=headers)
                if poll_resp.status_code == 200:
                    status_data = poll_resp.json()
                    status = status_data.get("status")
                    if status == "COMPLETED":
                        # Fetch final video
                        final_resp = await client.get(response_url, headers=headers)
                        if final_resp.status_code == 200:
                            video_info = final_resp.json().get("video", {})
                            video_url = video_info.get("url")
                            if video_url:
                                v_download = await client.get(video_url)
                                if v_download.status_code == 200:
                                    with open(output_path, "wb") as f:
                                        f.write(v_download.content)
                                    return {
                                        "success": True,
                                        "video_path": output_path,
                                        "provider": self.name,
                                        "duration": dur_num,
                                        "cost_usd": cost_usd,
                                        "error": None
                                    }
                    elif status == "FAILED":
                        return {
                            "success": False,
                            "video_path": None,
                            "provider": self.name,
                            "duration": dur_num,
                            "cost_usd": 0.0,
                            "error": f"Fal.ai job failed: {status_data.get('error')}"
                        }

        return {
            "success": False,
            "video_path": None,
            "provider": self.name,
            "duration": dur_num,
            "cost_usd": 0.0,
            "error": "Fal.ai Kling generation timed out."
        }

