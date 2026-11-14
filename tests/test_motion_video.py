import pytest
from pathlib import Path
from backend.services.ai_providers.motion_video_provider import MotionVideoProvider
from backend.agents.visual_agent.agent import CinematicVisualGenerationAgent
from backend.agents.video_agent.agent import VideoProductionAgent

@pytest.mark.asyncio
async def test_motion_video_provider():
    provider = MotionVideoProvider()
    test_out = Path("media/test_motion/char_motion.mp4")
    res = await provider.generate_motion_clip(
        prompt="A wise Tamil grandmother sitting on a veranda speaking warmly",
        duration=3.0,
        output_path=test_out,
        character_gender="female",
        is_talking=True
    )
    assert res.exists()
    assert res.stat().st_size > 10000

@pytest.mark.asyncio
async def test_visual_agent_motion_video_generation():
    agent = CinematicVisualGenerationAgent()
    scenes = [
        {"scene_number": 1, "visual_prompt": "Young Tamil man talking urgently in the village street"}
    ]
    char_refs = [{"name": "Ravi", "name_tamil": "ரவி", "appearance": "tall, short black hair"}]
    test_dir = Path("media/test_motion/visual_agent_clips")
    
    clips = await agent.generate_scene_motion_videos(
        scenes=scenes,
        character_references=char_refs,
        episode_dir=test_dir,
        duration_per_scene=2.5
    )
    assert len(clips) == 1
    assert clips[0].exists()
    assert clips[0].stat().st_size > 10000

