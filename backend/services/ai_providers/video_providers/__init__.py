"""
Video Providers Package for StoryVerse Tamil.
Defines real AI video generation providers and an explicitly-labeled draft placeholder.
"""
from typing import Dict, Type
from backend.services.ai_providers.video_providers.base import (
    BaseVideoProvider,
    MissingProviderCredentialsError,
)
from backend.services.ai_providers.video_providers.fal_kling import FalKlingVideoProvider
from backend.services.ai_providers.video_providers.runway import RunwayVideoProvider
from backend.services.ai_providers.video_providers.luma import LumaVideoProvider
from backend.services.ai_providers.video_providers.minimax import MinimaxVideoProvider
from backend.services.ai_providers.video_providers.local_standard import (
    ProceduralDraftFallbackProvider,
    LocalStandardVideoProvider,
)
from backend.services.ai_providers.video_providers.colab_gpu import ColabGPUVideoProvider
from backend.services.ai_providers.video_providers.blender_3d import Blender3DVideoProvider

VIDEO_PROVIDER_REGISTRY: Dict[str, Type[BaseVideoProvider]] = {
    "fal_kling": FalKlingVideoProvider,
    "runway": RunwayVideoProvider,
    "luma": LumaVideoProvider,
    "minimax": MinimaxVideoProvider,
    "colab_gpu": ColabGPUVideoProvider,
    "blender_3d": Blender3DVideoProvider,
    "local_standard": ProceduralDraftFallbackProvider,
}


def get_video_provider(name: str = "fal_kling") -> BaseVideoProvider:
    """Retrieve an initialized video provider adapter by name."""
    clean_name = name.lower()
    if clean_name in ["procedural_fallback_draft", "draft", "procedural"]:
        clean_name = "local_standard"
    provider_cls = VIDEO_PROVIDER_REGISTRY.get(clean_name, ProceduralDraftFallbackProvider)
    return provider_cls()
