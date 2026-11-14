from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional

class BaseLLMProvider(ABC):
    @abstractmethod
    async def generate_text(self, prompt: str, system_prompt: Optional[str] = None, json_mode: bool = False) -> str:
        """Generates textual output given a prompt."""
        pass

class BaseImageProvider(ABC):
    @abstractmethod
    async def generate_image(self, prompt: str, aspect_ratio: str = "9:16", output_path: Optional[Path] = None) -> Path:
        """Generates a visual asset and returns the file path."""
        pass

class BaseVoiceProvider(ABC):
    @abstractmethod
    async def generate_voiceover(self, text: str, voice_name: str, output_path: Path) -> Tuple[Path, float, List[Dict[str, Any]]]:
        """
        Generates spoken Tamil voiceover audio.
        Returns (audio_path, duration_seconds, word_timestamps)
        """
        pass

class BaseVideoProvider(ABC):
    @abstractmethod
    async def animate_scene(self, image_path: Path, prompt: str, duration: float, camera_motion: str, output_path: Path) -> Path:
        """Produces a short cinematic video clip for a scene."""
        pass

