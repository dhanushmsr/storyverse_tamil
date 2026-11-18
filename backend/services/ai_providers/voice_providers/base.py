"""
Base TTS Provider Interface for StoryVerse Tamil.
Defines standard contracts for Tamil speech synthesis, emotion prosody,
timestamp extraction, and cost calculation.
"""
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class MissingTTSCredentialsError(Exception):
    """Raised when a cloud TTS provider is selected without required API credentials."""
    def __init__(self, provider_name: str, env_var: str, signup_url: str):
        self.provider_name = provider_name
        self.env_var = env_var
        self.signup_url = signup_url
        super().__init__(
            f"Missing credentials for Tamil TTS provider '{provider_name}'. "
            f"Please set '{env_var}' in your .env file. "
            f"Sign up at: {signup_url}"
        )


class BaseTTSProvider(ABC):
    """Abstract Base Class for Tamil Text-to-Speech Providers."""

    def __init__(self, name: str, cost_per_1k_chars: float = 0.0):
        self.name = name
        self.cost_per_1k_chars = cost_per_1k_chars

    @property
    @abstractmethod
    def supports_emotions(self) -> bool:
        """Whether this provider supports direct emotion / style prompting."""
        pass

    @abstractmethod
    def validate_credentials(self) -> Tuple[bool, Optional[str]]:
        """Check if required API credentials exist."""
        pass

    @abstractmethod
    def list_voices(self) -> List[Dict[str, Any]]:
        """Return list of supported Tamil voices."""
        pass

    @abstractmethod
    async def synthesize(
        self,
        text: str,
        voice_id: str,
        output_path: Path,
        style: str = "narrative",
        speaking_rate: float = 1.0,
        pitch: str = "+0Hz"
    ) -> Tuple[Path, float, List[Dict[str, Any]]]:
        """
        Synthesize Tamil speech.
        Returns: (output_audio_path, duration_seconds, word_timestamps)
        """
        pass

    def get_pricing_estimate(self, text: str) -> float:
        """Estimate cost based on text length."""
        char_count = len(text)
        return round((char_count / 1000.0) * self.cost_per_1k_chars, 4)

