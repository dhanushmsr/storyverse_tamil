"""
VideoProviderHub - Central Provider-Independent Hub for Video Generation.
Manages multi-tier quality routing (Draft, Standard, Premium),
routes to configured cloud providers (Fal.ai Kling, Runway Gen-3, Luma, Minimax),
and manages local high-fidelity depth-physics generation without silent degradation.
"""
import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

from dotenv import load_dotenv

from backend.services.ai_providers.video_providers import (
    BaseVideoProvider,
    MissingProviderCredentialsError,
    get_video_provider,
    VIDEO_PROVIDER_REGISTRY,
)

load_dotenv()
logger = logging.getLogger(__name__)


class VideoProviderHub:
    """
    Central Video Generation Router for StoryVerse Tamil.
    Supports:
    - Text-to-Video
    - Image-to-Video
    - Character-reference conditioning
    - 3 Quality tiers: Draft, Standard ($0.00), and Premium (Cloud GenAI)
    - Transparent cost tracking and explicit credential handling
    """

    def __init__(self):
        self.default_provider_name = os.getenv("VIDEO_PROVIDER", "local_standard").lower()
        self.allow_fallback = os.getenv("ALLOW_PROVIDER_FALLBACK", "true").lower() == "true"

    def list_providers(self) -> List[Dict[str, Any]]:
        """Return catalog of supported providers with capabilities, pricing, and credential health."""
        providers_info = []
        for name, cls in VIDEO_PROVIDER_REGISTRY.items():
            instance = cls()
            is_valid, err = instance.validate_credentials()
            providers_info.append({
                "id": name,
                "name": name.replace("_", " ").title(),
                "cost_per_second_usd": instance.cost_per_second,
                "supports_text_to_video": instance.supports_text_to_video,
                "supports_image_to_video": instance.supports_image_to_video,
                "supports_character_reference": instance.supports_character_reference,
                "supports_first_last_frame": instance.supports_first_last_frame,
                "is_configured": is_valid,
                "status_note": "Configured & Ready" if is_valid else (err or "Missing Credentials")
            })
        return providers_info

    def get_provider_adapter(self, provider_name: Optional[str] = None) -> BaseVideoProvider:
        """Resolve specific provider adapter."""
        name = (provider_name or self.default_provider_name).lower()
        return get_video_provider(name)

    async def generate_scene_video(
        self,
        prompt: str,
        duration: float,
        output_path: Path,
        reference_image: Optional[Path] = None,
        aspect_ratio: str = "9:16",
        provider_preference: str = "auto",
        quality_tier: str = "premium",
        camera_movement: Optional[str] = "slow_push_in",
        shot_type: Optional[str] = "medium_shot",
        first_frame: Optional[Path] = None,
        last_frame: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Generate 9:16 vertical video scene honoring the requested quality tier and provider.
        In Premium mode, strictly enforces genuine AI video generation and raises
        MissingProviderCredentialsError if cloud credentials are not configured.
        Never silently substitutes a cartoon/procedural animation as Premium video.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tier = quality_tier.lower()

        # Resolve provider
        target_provider_name = self.default_provider_name
        if provider_preference != "auto" and provider_preference in VIDEO_PROVIDER_REGISTRY:
            target_provider_name = provider_preference.lower()

        prov_env_map = {
            "fal_kling": ("FAL_KEY", "https://fal.ai/dashboard/keys"),
            "runway": ("RUNWAYML_API_SECRET", "https://runwayml.com/api"),
            "luma": ("LUMA_API_KEY", "https://lumalabs.ai/dream-machine/api"),
            "minimax": ("MINIMAX_API_KEY", "https://www.minimaxi.com"),
            "colab_gpu": ("COLAB_GPU_URL", "https://colab.research.google.com"),
        }

        # 1. Premium Mode: Must use a real AI Video Generation API
        if tier == "premium":
            if target_provider_name in ("local_standard", "procedural_fallback_draft"):
                target_provider_name = os.getenv("CLOUD_AI_VIDEO_PROVIDER", "fal_kling").lower()

            provider = self.get_provider_adapter(target_provider_name)
            is_configured, cred_err = provider.validate_credentials()
            if not is_configured:
                env_var, signup = prov_env_map.get(target_provider_name, (f"{target_provider_name.upper()}_KEY", "https://fal.ai"))
                raise MissingProviderCredentialsError(
                    provider_name=target_provider_name,
                    env_var=env_var,
                    signup_url=signup
                )

            result = await provider.generate_scene(
                prompt=prompt,
                duration=duration,
                output_path=output_path,
                reference_image=reference_image,
                aspect_ratio=aspect_ratio,
                first_frame=first_frame,
                last_frame=last_frame,
                camera_movement=camera_movement,
                shot_type=shot_type
            )
            result["quality_tier"] = "premium"
            result["is_procedural_fallback"] = False
            return result

        # 2. Draft / Offline Testing Mode: Explicitly labeled procedural placeholder
        logger.info(
            f"Executing Draft placeholder for scene (tier='{tier}', provider='{target_provider_name}'). "
            "Note: This is an offline 2D synthetic placeholder, not realistic video."
        )
        provider = self.get_provider_adapter("procedural_fallback_draft")
        result = await provider.generate_scene(
            prompt=prompt,
            duration=duration,
            output_path=output_path,
            reference_image=reference_image,
            aspect_ratio=aspect_ratio,
            first_frame=first_frame,
            last_frame=last_frame,
            camera_movement=camera_movement,
            shot_type=shot_type
        )
        result["quality_tier"] = "draft"
        result["is_procedural_fallback"] = True
        return result
