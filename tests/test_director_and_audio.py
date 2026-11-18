import os
import shutil
import subprocess
import pytest
from pathlib import Path

from backend.agents.video_agent.director import ProfessionalVideoDirector
from backend.agents.voice_agent.director import TamilVoiceDirector
from backend.services.ai_providers.audio_provider import CinematicAudioProvider
from backend.services.video_processing.caption_engine import ProfessionalCaptionEngine, CaptionPreset
from backend.core.quality_evaluator import VideoQualityEvaluator


@pytest.mark.asyncio
async def test_director_creates_cinematic_plan():
    director = ProfessionalVideoDirector()
    script_data = {
        "title_tamil": "மர்ம மாளிகை",
        "title": "Mystery Mansion",
        "narration_tamil": "இருள் சூழ்ந்த காட்டில் ஒரு பழைய மாளிகை நின்றது. வேலன் மெதுவாக கதவைத் திறந்தான். உள்ளே ஒரு மர்மமான பெட்டி பிரகாசித்தது.",
        "scenes": [
            {"scene_id": "scene_1", "narration_tamil": "இருள் சூழ்ந்த காட்டில் ஒரு பழைய மாளிகை நின்றது."},
            {"scene_id": "scene_2", "narration_tamil": "வேலன் மெதுவாக கதவைத் திறந்தான்."},
            {"scene_id": "scene_3", "narration_tamil": "உள்ளே ஒரு மர்மமான பெட்டி பிரகாசித்தது."}
        ]
    }
    plan = await director.create_director_editing_plan(
        script_data=script_data,
        genre="suspense_thriller",
        target_total_duration=25.0
    )
    assert isinstance(plan, dict)
    assert "scenes" in plan
    assert len(plan["scenes"]) == 3
    assert plan["genre"] in ["suspense_thriller", "horror_dark", "emotional_drama", "inspirational"]
    assert plan["estimated_duration"] > 0

    scene_0 = plan["scenes"][0]
    assert "shot_type" in scene_0
    assert "camera_movement" in scene_0
    assert scene_0["bgm_dynamics"] in ["ducked", "silence_pause", "swell"]


def test_tamil_voice_director_segmentation_and_prosody():
    voice_director = TamilVoiceDirector()
    script = "வணக்கம் நண்பர்களே! இன்று ஒரு முக்கியமான கதை; கவனமாகக் கேளுங்கள்."
    segments = voice_director.analyze_script_for_speech(script, style_name="suspense")
    assert len(segments) >= 2
    for seg in segments:
        assert seg.tamil_text
        assert seg.style is not None
        assert seg.pause_after >= 0.1


def test_caption_engine_ass_generation(tmp_path):
    caption_engine = ProfessionalCaptionEngine()
    words = [
        {"word": "வணக்கம்", "start": 0.0, "end": 0.5},
        {"word": "நண்பர்களே", "start": 0.6, "end": 1.2},
        {"word": "இது", "start": 1.3, "end": 1.6},
        {"word": "கதை", "start": 1.7, "end": 2.2},
    ]
    ass_path = caption_engine.generate_ass_subtitles(
        word_timestamps=words,
        output_path=tmp_path / "test_subs.ass",
        style_preset=CaptionPreset.MODERN_REELS,
        video_width=1080,
        video_height=1920
    )
    assert ass_path.exists()
    content = ass_path.read_text(encoding="utf-8")
    assert "[Script Info]" in content
    assert "PlayResY: 1920" in content
    assert "Dialogue:" in content
    assert "MarginV" in content


@pytest.mark.asyncio
async def test_audio_sidechain_ducking_pipeline(tmp_path):
    audio_provider = CinematicAudioProvider()
    ffmpeg_exe = shutil.which("ffmpeg") or "ffmpeg"

    # Generate a dummy voiceover WAV
    voice_wav = tmp_path / "test_voice.wav"
    subprocess.run([
        ffmpeg_exe, "-y",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
        "-c:a", "pcm_s16le", str(voice_wav)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    # Generate BGM
    bgm_path = tmp_path / "test_bgm.mp3"
    bgm_mp3 = await audio_provider.get_or_generate_background_track(
        genre="suspense_thriller",
        duration=5.0,
        output_path=bgm_path
    )
    assert bgm_mp3.exists()

    # Mix with sidechain ducking
    out_master = tmp_path / "master_audio.mp3"
    result = await audio_provider.build_sidechain_ducked_audio(
        voiceover_path=voice_wav,
        bgm_path=bgm_mp3,
        ambient_path=None,
        output_path=out_master,
        total_duration=5.0,
        ducking_db=-18.0
    )
    assert result.exists()
    assert result.stat().st_size > 1000


@pytest.mark.asyncio
async def test_video_quality_evaluator(tmp_path):
    evaluator = VideoQualityEvaluator()
    report = await evaluator.evaluate_video_production(tmp_path / "nonexistent.mp4")
    assert report["passed"] is False
    assert report["overall_score"] == 0.0
    assert len(report["failures"]) > 0


@pytest.mark.asyncio
async def test_frame_motion_and_realism_inspection(tmp_path):
    """Verify that quality evaluator rejects procedural/cartoon drawings in Premium mode."""
    evaluator = VideoQualityEvaluator()

    # 1. Procedural fallback rejection in Premium
    test_video = Path("media/generated_images/test_series_01/ep_1/scene_1_motion.mp4")
    if test_video.exists():
        qc_premium = await evaluator.inspect_frame_motion_and_realism(
            video_path=test_video,
            quality_tier="premium",
            is_procedural_fallback=True
        )
        assert qc_premium["passed"] is False
        assert any("REJECTED" in f for f in qc_premium["failures"])
        assert qc_premium["is_cartoon_detected"] is True

        # 2. Informational warning in Draft mode
        qc_draft = await evaluator.inspect_frame_motion_and_realism(
            video_path=test_video,
            quality_tier="draft",
            is_procedural_fallback=True
        )
        assert qc_draft["passed"] is True
        assert len(qc_draft["warnings"]) > 0

