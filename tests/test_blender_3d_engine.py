"""
Unit and Integration Tests for StoryVerse Tamil Full 3D Animation Engine.
"""

import pytest
from pathlib import Path

from backend.services.blender_3d.lip_sync_engine import TamilLipSyncEngine
from backend.services.blender_3d.character_animation_engine import CharacterAnimationEngine
from backend.services.blender_3d.scene_planning_engine import ScenePlanningEngine
from backend.services.blender_3d.quality_control_engine import QualityControlEngine
from backend.services.ai_providers.video_providers.blender_3d import Blender3DVideoProvider


def test_tamil_lip_sync_syllables_and_visemes():
    """Verify Tamil phonetic syllable extraction and viseme shape key mapping."""
    engine = TamilLipSyncEngine(fps=30)
    text = "ஸ்டெல்லா, தினமும் 10 ரூபாய் சேமிச்சா என்ன பெரிய பணக்காரன் ஆகிட முடியுமா?"
    
    syllables = engine.analyze_tamil_syllables(text)
    assert len(syllables) > 10
    assert any("ஸ்டெ" in s or "ல்" in s or "லா" in s for s in syllables)

    # Test viseme mapping
    viseme, val = engine.syllable_to_viseme("லா")
    assert viseme == "jaw_open"
    assert val > 0.5

    # Test keyframe generation
    kfs = engine.generate_viseme_keyframes(text, start_time=0.0, duration=5.0)
    assert len(kfs) >= len(syllables)
    assert kfs[0]["frame"] == 0
    assert "jaw_open" in kfs[0]["shape_keys"]


def test_character_animation_tracks():
    """Verify procedural NLA keyframes for Velu & Stella."""
    anim = CharacterAnimationEngine(fps=30)

    # Velu breathing idle
    velu_idle = anim.get_velu_idle_keyframes(duration_frames=60)
    assert "Spine" in velu_idle
    assert len(velu_idle["Spine"]) > 5

    # Velu gesture
    velu_point = anim.get_velu_gesture_keyframes("point_emphasis", start_frame=10, duration_frames=30)
    assert "UpperArm_R" in velu_point
    assert len(velu_point["UpperArm_R"]) == 3

    # Stella floating bobbing
    stella_bob = anim.get_stella_floating_keyframes(duration_frames=60)
    assert "Star_Center" in stella_bob
    assert len(stella_bob["Star_Center"]) > 10


def test_scene_planning_day01_pilot():
    """Verify Day 1 pilot episode plan conforms to production schema."""
    planner = ScenePlanningEngine()
    plan = planner.plan_day01_pilot()

    assert plan.episode_id == "day01_small_savings"
    assert len(plan.scenes) == 4
    assert plan.aspect_ratio == "9:16"
    assert plan.fps == 30

    # Scene 1: Velu CloseUp holding tea glass
    assert plan.scenes[0].camera_shot == "Cam_Velu_CloseUp"
    assert plan.scenes[0].velu_action == "hold_tea_glass"
    assert len(plan.scenes[0].dialogues) == 1
    assert plan.scenes[0].dialogues[0].speaker == "velu"

    # Scene 2: Stella Medium Shot
    assert plan.scenes[1].camera_shot == "Cam_Stella_Medium"
    assert plan.scenes[1].dialogues[0].speaker == "stella"

    # Scene 4: Two-Shot conclusion
    assert plan.scenes[3].camera_shot == "Cam_TwoShot"
    assert len(plan.scenes[3].dialogues) == 2


@pytest.mark.asyncio
async def test_blender_3d_video_provider():
    """Verify Blender 3D video provider adapter capabilities and health."""
    provider = Blender3DVideoProvider()
    assert provider.name == "blender_3d"
    assert provider.cost_per_second == 0.0
    assert provider.supports_text_to_video is True
    assert provider.supports_character_reference is True

    valid, err = provider.validate_credentials()
    assert valid is True
    assert err is None

    health = await provider.check_health()
    assert health["status"] == "ok"
    assert health["cost_per_second"] == 0.0
