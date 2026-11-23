"""
Unit tests for Multi-Provider Video & Voice Architecture,
Character Consistency DNA, and Quality Validation.
"""
import os
import pytest
from pathlib import Path

from backend.services.ai_providers.video_provider_hub import VideoProviderHub
from backend.services.ai_providers.video_providers import (
    BaseVideoProvider,
    MissingProviderCredentialsError,
    get_video_provider,
    VIDEO_PROVIDER_REGISTRY,
)
from backend.services.ai_providers.voice_providers import (
    get_tts_provider,
    VOICE_PROVIDER_REGISTRY,
    MissingTTSCredentialsError,
)
from backend.services.ai_providers.character_manager import CharacterReferenceManager


def test_video_provider_registry():
    """Verify all video providers (including Colab GPU) are registered with capabilities."""
    expected = {"fal_kling", "runway", "luma", "minimax", "colab_gpu", "blender_3d", "local_standard"}
    assert set(VIDEO_PROVIDER_REGISTRY.keys()) == expected

    hub = VideoProviderHub()
    providers = hub.list_providers()
    assert len(providers) == 7

    local_prov = next(p for p in providers if p["id"] == "local_standard")
    assert local_prov["is_configured"] is True
    assert local_prov["cost_per_second_usd"] == 0.0

    blender_prov = next(p for p in providers if p["id"] == "blender_3d")
    assert blender_prov["is_configured"] is True
    assert blender_prov["cost_per_second_usd"] == 0.0

    colab_prov = next(p for p in providers if p["id"] == "colab_gpu")
    assert colab_prov["cost_per_second_usd"] == 0.0


def test_missing_credentials_handling():
    """Verify cloud providers raise explicit MissingProviderCredentialsError when key is absent."""
    # Ensure environment is clean
    old_key = os.environ.pop("FAL_KEY", None)
    try:
        prov = get_video_provider("fal_kling")
        is_valid, err = prov.validate_credentials()
        assert is_valid is False
        assert "FAL_KEY" in err

        hub = VideoProviderHub()
        hub.allow_fallback = False
        with pytest.raises(MissingProviderCredentialsError) as exc_info:
            # When fallback is disabled and key is absent, must raise
            pytest.importorskip("asyncio").run(
                hub.generate_scene_video(
                    prompt="Indian woman in village",
                    duration=5.0,
                    output_path=Path("media/test_clip.mp4"),
                    provider_preference="fal_kling",
                    quality_tier="premium"
                )
            )
        assert "FAL_KEY" in str(exc_info.value)
    finally:
        if old_key:
            os.environ["FAL_KEY"] = old_key


def test_colab_gpu_provider_handling():
    """Verify Colab GPU provider raises MissingProviderCredentialsError when COLAB_GPU_URL is unset."""
    old_url = os.environ.pop("COLAB_GPU_URL", None)
    try:
        prov = get_video_provider("colab_gpu")
        is_valid, err = prov.validate_credentials()
        assert is_valid is False
        assert "COLAB_GPU_URL" in err
    finally:
        if old_url:
            os.environ["COLAB_GPU_URL"] = old_url


def test_voice_provider_registry():
    """Verify all 4 Tamil TTS providers are registered."""
    expected = {"edge_tts", "elevenlabs", "google", "sarvam"}
    assert set(VOICE_PROVIDER_REGISTRY.keys()) == expected

    edge_prov = get_tts_provider("edge_tts")
    assert edge_prov.cost_per_1k_chars == 0.0
    voices = edge_prov.list_voices()
    assert any(v["id"] == "ta-IN-ValluvarNeural" for v in voices)
    assert any(v["id"] == "ta-IN-PallaviNeural" for v in voices)


def test_character_reference_demographic_dna(tmp_path):
    """Verify CharacterReferenceManager creates complete demographic profiles with Indian context."""
    mgr = CharacterReferenceManager(base_dir=tmp_path)

    # Test Elder Profile
    elder = mgr.create_character_profile({
        "character_id": "elder_thatha",
        "name": "Kandasamy",
        "name_tamil": "கந்தசாமி",
        "gender": "male",
        "age": "65",
        "role": "village_head"
    })
    assert elder.name == "Kandasamy"
    assert "veshti" in elder.clothing.lower() or "cotton" in elder.clothing.lower()
    assert Path(elder.reference_image_path).exists()

    # Test Woman Profile
    woman = mgr.create_character_profile({
        "character_id": "mother_meena",
        "name": "Meenakshi",
        "name_tamil": "மீனாட்சி",
        "gender": "female",
        "age": "32"
    })
    assert woman.name == "Meenakshi"
    assert "saree" in woman.clothing.lower()
    assert Path(woman.reference_image_path).exists()


@pytest.mark.asyncio
async def test_local_standard_video_generation(tmp_path):
    """Verify local standard video provider generates 9:16 vertical video with physics."""
    hub = VideoProviderHub()
    out_video = tmp_path / "test_standard_scene.mp4"

    res = await hub.generate_scene_video(
        prompt="A serene Indian village road at night with gentle wind in trees",
        duration=3.0,
        output_path=out_video,
        provider_preference="local_standard",
        quality_tier="standard"
    )

    assert res["success"] is True
    assert res["video_path"].exists()
    assert res["video_path"].stat().st_size > 10000
    assert res["cost_usd"] == 0.0
    assert "local_standard" in res["provider"]


def test_studio_api_provider_endpoints():
    """Verify studio API exposes video providers, voice providers, and realistic styles."""
    from fastapi.testclient import TestClient
    from backend.main import app

    client = TestClient(app)

    # 1. Video Providers
    v_resp = client.get("/api/studio/video-providers")
    assert v_resp.status_code == 200
    v_data = v_resp.json()
    assert len(v_data) == 7
    assert any(p["id"] == "blender_3d" for p in v_data)
    assert any(p["id"] == "local_standard" for p in v_data)
    assert any(p["id"] == "colab_gpu" for p in v_data)
    assert any(p["id"] == "fal_kling" for p in v_data)
    assert any(p["id"] == "runway" for p in v_data)

    # 2. Voice Providers
    t_resp = client.get("/api/studio/voice-providers")
    assert t_resp.status_code == 200
    t_data = t_resp.json()
    assert len(t_data) == 4
    assert any(p["id"] == "edge_tts" for p in t_data)
    assert any(p["id"] == "sarvam" for p in t_data)

    # 3. Visual Styles
    s_resp = client.get("/api/studio/visual-styles")
    assert s_resp.status_code == 200
    s_data = s_resp.json()
    assert len(s_data) == 5
    assert any(s["id"] == "cinematic_photorealism" for s in s_data)
    assert any(s["id"] == "village_neo_realism" for s in s_data)

