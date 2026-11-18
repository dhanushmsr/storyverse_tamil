"""
Base Video Provider Interface for StoryVerse Tamil.
Defines standard contracts for text-to-video, image-to-video,
character-conditioned video, and cost accounting.
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, Optional, Tuple


class MissingProviderCredentialsError(Exception):
    """Raised when a cloud video provider is invoked without necessary API keys."""
    def __init__(self, provider_name: str, env_var: str, signup_url: str):
        self.provider_name = provider_name
        self.env_var = env_var
        self.signup_url = signup_url
        super().__init__(
            f"Missing API credentials for '{provider_name}'. "
            f"Please set the environment variable '{env_var}' in your .env file. "
            f"Get an API key at: {signup_url}"
        )


class BaseVideoProvider(ABC):
    """Abstract Base Class for all AI Video Generation Providers."""

    def __init__(self, name: str, cost_per_second: float = 0.0):
        self.name = name
        self.cost_per_second = cost_per_second

    @property
    @abstractmethod
    def supports_text_to_video(self) -> bool:
        """Whether this provider can generate video directly from text."""
        pass

    @property
    @abstractmethod
    def supports_image_to_video(self) -> bool:
        """Whether this provider supports image-to-video animating a starter frame."""
        pass

    @property
    @abstractmethod
    def supports_character_reference(self) -> bool:
        """Whether this provider accepts persistent character reference portraits."""
        pass

    @property
    @abstractmethod
    def supports_first_last_frame(self) -> bool:
        """Whether this provider supports start and end frame keyframe conditioning."""
        pass

    @abstractmethod
    def validate_credentials(self) -> Tuple[bool, Optional[str]]:
        """Check if required API credentials exist. Returns (is_valid, error_message)."""
        pass

    @abstractmethod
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
        """
        Generate a photorealistic video scene.
        Returns dictionary with:
        {
            "success": bool,
            "video_path": Path,
            "provider": str,
            "duration": float,
            "cost_usd": float,
            "error": Optional[str]
        }
        """
        pass

    def get_pricing_estimate(self, duration: float) -> float:
        """Calculate estimated cost in USD for rendering a clip of given duration."""
        return round(float(duration) * self.cost_per_second, 3)

