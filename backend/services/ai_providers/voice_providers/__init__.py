"""
Voice Providers Package for StoryVerse Tamil.
"""
from typing import Dict, Type
from backend.services.ai_providers.voice_providers.base import (
    BaseTTSProvider,
    MissingTTSCredentialsError,
)
from backend.services.ai_providers.voice_providers.edge_tts_provider import EdgeTTSVoiceProvider
from backend.services.ai_providers.voice_providers.elevenlabs_provider import ElevenLabsVoiceProvider
from backend.services.ai_providers.voice_providers.google_tts_provider import GoogleCloudTTSProvider
from backend.services.ai_providers.voice_providers.sarvam_provider import SarvamAIVoiceProvider

VOICE_PROVIDER_REGISTRY: Dict[str, Type[BaseTTSProvider]] = {
    "edge_tts": EdgeTTSVoiceProvider,
    "elevenlabs": ElevenLabsVoiceProvider,
    "google": GoogleCloudTTSProvider,
    "sarvam": SarvamAIVoiceProvider,
}


def get_tts_provider(name: str = "edge_tts") -> BaseTTSProvider:
    """Retrieve an initialized TTS provider adapter by name."""
    provider_cls = VOICE_PROVIDER_REGISTRY.get(name.lower(), EdgeTTSVoiceProvider)
    return provider_cls()

