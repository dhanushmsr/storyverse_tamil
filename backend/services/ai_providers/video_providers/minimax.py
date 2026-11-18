"""
Minimax Hailuo Video-01 Video Provider.
Outstanding human anatomy fidelity, fluid physical body movement, and realistic Indian contexts.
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


class MinimaxVideoProvider(BaseVideoProvider):
    """
    Adapter for Minimax / Hailuo Video-01 API.
    Official documentation: https://www.minimaxi.com/document/video-generation
    """

    def __init__(self):
        super().__init__(name="minimax", cost_per_second=0.035) # ~$0.21 for 6-sec render
        self.api_key = os.getenv("MINIMAX_API_KEY", "")
        self.group_id = os.getenv("MINIMAX_GROUP_ID", "")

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
        self.api_key = os.getenv("MINIMAX_API_KEY", "")
        if not self.api_key or len(self.api_key.strip()) < 5:
            return False, "MINIMAX_API_KEY environment variable is not configured."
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
                provider_name="Minimax Hailuo Video-01",
                env_var="MINIMAX_API_KEY",
                signup_url="https://www.minimaxi.com"
            )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        clip_duration = 6.0
        cost_usd = self.get_pricing_estimate(clip_duration)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        cinematic_prompt = (
            f"Cinematic live-action footage, {shot_type or 'medium shot'}, {camera_movement or 'slow push in'}. "
            f"{prompt}. Highly realistic South Indian scene, cinematic lighting, photorealistic humans."
        )

        payload: Dict[str, Any] = {
            "model": "video-01",
            "prompt": cinematic_prompt,
            "prompt_optimizer": True
        }

        img_source = first_frame or reference_image
        if img_source and Path(img_source).exists():
            with open(img_source, "rb") as f:
                b64_start = base64.b64encode(f.read()).decode("utf-8")
            payload["first_frame_image"] = f"data:image/jpeg;base64,{b64_start}"

        endpoint = "https://api.minimax.chat/v1/video_generation"
        if self.group_id:
            endpoint += f"?GroupId={self.group_id}"

        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            if resp.status_code not in (200, 201):
                return {
                    "success": False,
                    "video_path": None,
                    "provider": self.name,
                    "duration": clip_duration,
                    "cost_usd": 0.0,
                    "error": f"Minimax API error ({resp.status_code}): {resp.text}"
                }

            task_id = resp.json().get("task_id")
            poll_url = f"https://api.minimax.chat/v1/query/video_generation?task_id={task_id}"

            for _ in range(60):
                await asyncio.sleep(5)
                poll_resp = await client.get(poll_url, headers=headers)
                if poll_resp.status_code == 200:
                    task_data = poll_resp.json()
                    status = task_data.get("status")
                    if status == "Success":
                        file_id = task_data.get("file_id")
                        # Retrieve download url
                        file_url_endpoint = f"https://api.minimax.chat/v1/files/retrieve?file_id={file_id}"
                        file_resp = await client.get(file_url_endpoint, headers=headers)
                        if file_resp.status_code == 200:
                            download_url = file_resp.json().get("file", {}).get("download_url")
                            if download_url:
                                v_resp = await client.get(download_url)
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
                    elif status in ("Fail", "Failed"):
                        return {
                            "success": False,
                            "video_path": None,
                            "provider": self.name,
                            "duration": clip_duration,
                            "cost_usd": 0.0,
                            "error": f"Minimax video generation failed: {task_data.get('base_resp', {}).get('status_msg')}"
                        }

        return {
            "success": False,
            "video_path": None,
            "provider": self.name,
            "duration": clip_duration,
            "cost_usd": 0.0,
            "error": "Minimax video generation timed out."
        }

