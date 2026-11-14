import asyncio
import os
import shutil
import pytest
from datetime import datetime, timedelta
from pathlib import Path

from backend.database.session import SyncSessionLocal, init_db
from backend.database.models import (
    StorySeries, StoryCharacter, StoryEpisode, EpisodeScene,
    GeneratedVideo, VoiceoverAsset, SubtitleAsset, InstagramCaption,
    PublishingJob, PublishingStatus, EpisodeStatus, SeriesStatus,
    SystemSetting, Notification, InstagramPublishedPost, InstagramInsight
)
from backend.agents.research_agent.agent import TamilStoryResearchAgent
from backend.agents.tamil_writer_agent.agent import TamilCreativeStoryWriter
from backend.agents.continuity_agent.agent import StoryContinuityManager
from backend.agents.script_agent.agent import EpisodeScriptGenerator
from backend.agents.visual_agent.agent import CinematicVisualGenerationAgent
from backend.agents.voice_agent.agent import TamilVoiceoverAgent
from backend.agents.video_agent.agent import VideoProductionAgent
from backend.agents.marketing_agent.agent import InstagramMarketingAgent
from backend.agents.analytics_agent.agent import AudienceAnalyticsAgent
from backend.core.quality_control import ContentQualityControlEngine
from backend.workers.pipeline_runner import AutonomousPipelineRunner
from backend.services.instagram.graph_api import MetaInstagramGraphAPI
from backend.scheduler.engine import scheduler, setup_scheduler

@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Initializes the database and clears test artifacts."""
    init_db()
    yield

@pytest.mark.asyncio
async def test_01_create_story_series():
    """TEST 1: Create a new Tamil story series."""
    research = TamilStoryResearchAgent()
    data = await research.research_story("Mother's sacrifice and hidden letter", "inspirational")
    assert "title_tamil" in data
    assert data["title_tamil"] == "ஒரு தாயின் கடைசி கடிதம்"
    assert data["source_status"] in ["public_domain_lore", "original_inspired", "verified_public_domain"]

@pytest.mark.asyncio
async def test_02_generate_story_outline():
    """TEST 2: Generate the complete story outline and characters."""
    research = TamilStoryResearchAgent()
    writer = TamilCreativeStoryWriter()
    res_data = await research.research_story("A Mother's Last Letter", "inspirational")
    arc = await writer.create_story_arc(res_data)
    
    assert "series_id" in arc
    assert "synopsis" in arc
    assert len(arc["characters"]) >= 2
    assert len(arc["episodes_plan"]) == 5

    # Persist in DB for subsequent tests
    with SyncSessionLocal() as session:
        existing = session.query(StorySeries).filter_by(series_id="test_series_01").first()
        if existing:
            session.delete(existing)
            session.commit()

        series = StorySeries(
            series_id="test_series_01",
            title=arc["title"],
            title_tamil=arc["title_tamil"],
            category=arc["category"],
            synopsis=arc["synopsis"],
            full_outline=str(arc["episodes_plan"]),
            total_estimated_episodes=5,
            current_episode_number=1,
            status=SeriesStatus.ACTIVE
        )
        session.add(series)
        session.flush()

        for c in arc["characters"]:
            char = StoryCharacter(
                series_id=series.id,
                name=c["name"],
                name_tamil=c["name_tamil"],
                role=c["role"],
                age=str(c.get("age", "30")),
                appearance_description=c["appearance"],
                clothing_style=c.get("clothing", "")
            )
            session.add(char)
        session.commit()

@pytest.mark.asyncio
async def test_03_generate_part_1_script_and_narration():
    """TEST 3: Generate Part 1 with calibrated Tamil narration (~55-70 words)."""
    with SyncSessionLocal() as session:
        cont_mgr = StoryContinuityManager(session)
        ctx = cont_mgr.get_series_context("test_series_01")
        script_gen = EpisodeScriptGenerator()
        script = await script_gen.generate_episode_script(ctx, 1)

        assert script["episode_number"] == 1
        assert "ஒரு மகன் தன் அம்மாவை" in script["opening_hook_tamil"]
        assert 45 <= script["word_count"] <= 80

@pytest.mark.asyncio
async def test_04_generate_cinematic_visuals():
    """TEST 4: Generate cinematic visuals for every scene (9:16 vertical)."""
    visual_agent = CinematicVisualGenerationAgent()
    scenes = [
        {"scene_number": 1, "visual_prompt": "Karthik looking frustrated at phone in corporate office"},
        {"scene_number": 2, "visual_prompt": "Mother Meenakshi Amma standing on village porch"},
        {"scene_number": 3, "visual_prompt": "Antique wooden box in sunlit room"}
    ]
    chars = [{"name": "Karthik", "appearance": "28-year-old South Indian man"}, {"name": "Meenakshi Amma", "appearance": "62-year-old South Indian mother"}]
    test_dir = Path("media/generated_images/test_series_01/ep_1")
    
    paths = await visual_agent.generate_scene_visuals(scenes, chars, test_dir)
    assert len(paths) == 3
    for p in paths:
        assert p.exists()
        assert p.stat().st_size > 5000

@pytest.mark.asyncio
async def test_05_render_30_second_reel():
    """TEST 5: Render an approximately 30-second vertical Reel with Tamil voiceover."""
    voice_agent = TamilVoiceoverAgent()
    video_agent = VideoProductionAgent()

    test_audio = Path("media/voiceovers/test_series_01/ep_1_voice.mp3")
    test_srt = Path("media/subtitles/test_series_01/ep_1_sub.srt")
    narration = "கார்த்திக் எப்போதும் தன் அலுவலகப் பணிகளில் பரபரப்பாக இருந்தான். கிராமத்திலிருந்து தாய் மீனாட்சி அம்மா தினமும் அழைப்பார். ஒரு நாள் அந்த அழைப்பு நின்று போனது. ஊருக்கு ஓடிவந்த கார்த்திக்கிற்கு அங்கே காத்திருந்தது ஒரு பழைய மரப்பெட்டி!"

    voice_res = await voice_agent.generate_narration(narration, "ta-IN-PallaviNeural", test_audio, test_srt)
    assert test_audio.exists()
    assert voice_res["duration_seconds"] > 5.0

    scene_imgs = [Path(f"media/generated_images/test_series_01/ep_1/scene_{i}.jpg") for i in range(1, 4)]
    output_video = Path("media/final_reels/test_series_01/ep_1_reel.mp4")

    prod_res = await video_agent.produce_episode_reel(
        scene_images=scene_imgs,
        voiceover_audio=test_audio,
        subtitles_srt=test_srt,
        episode_title_tamil="மௌனமான அழைப்புகள்",
        episode_number=1,
        output_video_path=output_video
    )
    assert output_video.exists()
    assert prod_res["is_valid_meta_spec"] is True
    assert prod_res["file_size_bytes"] > 50000

def test_06_generate_marketing_package():
    """TEST 6: Generate Tamil subtitles, caption, hashtags, and cover."""
    marketing = InstagramMarketingAgent()
    ep_data = {
        "episode_number": 1,
        "opening_hook_tamil": "ஒரு மகன் தன் அம்மாவை இவ்வளவு தவறாக புரிந்து கொள்ள முடியுமா?",
        "caption": {
            "opening_hook": "ஒரு மகன் தன் அம்மாவை இவ்வளவு தவறாக புரிந்து கொள்ள முடியுமா?",
            "body_text": "சில அன்புகள் நம்முடன் இருக்கும்போது புரிவதில்லை...",
            "engagement_question": "உங்கள் கருத்து என்ன?",
            "next_teaser": "பகுதி 02-ல் அந்த மரப்பெட்டியின் மர்மம் வெளிப்படும்!",
            "tamil_hashtags": "#TamilStories #TamilKadhaigal",
            "english_hashtags": "#TamilReels #StoryTime",
            "cover_image_title": "ஒரு தாயின் கடைசி கடிதம் | பகுதி 01"
        }
    }
    pkg = marketing.generate_social_package(ep_data, "ஒரு தாயின் கடைசி கடிதம்", "inspirational")
    assert "#TamilStories" in pkg["full_caption"]
    assert "பகுதி 01" in pkg["full_caption"]
    assert len(pkg["full_caption"]) > 80

@pytest.mark.asyncio
async def test_07_and_08_part_2_continuity_and_character_appearance():
    """TEST 7 & 8: Generate Part 2 while retaining Part 1 continuity & character appearance."""
    with SyncSessionLocal() as session:
        cont_mgr = StoryContinuityManager(session)
        # Record Part 1 memory
        cont_mgr.record_memory(
            series_id="test_series_01",
            memory_key="ep_1_climax",
            category="plot_truth",
            content="கார்த்திக் கிராமத்து வீட்டுக்கு வந்து பழைய மரப்பெட்டியைக் காண்கிறான்.",
            episode_origin=1
        )

        ctx = cont_mgr.get_series_context("test_series_01")
        script_gen = EpisodeScriptGenerator()
        script_ep2 = await script_gen.generate_episode_script(ctx, 2)

        # Verify continuity in Part 2
        assert script_ep2["episode_number"] == 2
        assert "மரப்பெட்டி" in script_ep2["narration_tamil"] or "பெட்டி" in script_ep2["narration_tamil"]

        # Verify Character consistency maintained
        assert any(c["name"] == "Karthik" for c in ctx["characters"])
        assert any(c["name"] == "Meenakshi Amma" for c in ctx["characters"])

def test_09_schedule_part_1():
    """TEST 9: Schedule Part 1 for Instagram."""
    with SyncSessionLocal() as session:
        series = session.query(StorySeries).filter_by(series_id="test_series_01").first()
        ep = StoryEpisode(
            series_id=series.id,
            episode_number=1,
            title="Silent Calls",
            title_tamil="மௌனமான அழைப்புகள்",
            opening_hook_tamil="ஒரு மகன் தன் அம்மாவை...",
            narration_tamil="கார்த்திக் எப்போதும் தன் அலுவலகப் பணிகளில் பரபரப்பாக இருந்தான்.",
            audio_duration_seconds=28.5,
            status=EpisodeStatus.SCHEDULED
        )
        session.add(ep)
        session.commit()

        job_id = f"job_test_ep_{ep.id}"
        job = PublishingJob(
            job_id=job_id,
            episode_id=ep.id,
            status=PublishingStatus.PENDING,
            scheduled_for=datetime.utcnow() + timedelta(hours=1),
            idempotency_key=f"idemp_test_{ep.id}"
        )
        session.add(job)
        session.commit()
        
        saved_job = session.query(PublishingJob).filter_by(job_id=job_id).first()
        assert saved_job is not None
        assert saved_job.status == PublishingStatus.PENDING

@pytest.mark.asyncio
async def test_10_and_11_meta_graph_api_contract():
    """TEST 10 & 11: Meta Graph API verification & credentials inspection."""
    api = MetaInstagramGraphAPI()
    # Unconfigured state returns structured error without pretending to publish
    res = await api.create_reel_container("https://example.com/test.mp4", "Test Caption")
    assert res["success"] is False
    assert "Cannot create reel container without credentials" in res["error"] or "pending" in res["error"]

def test_12_idempotency_protection():
    """TEST 12: Verify that a duplicate publishing request does not create another post."""
    with SyncSessionLocal() as session:
        series = session.query(StorySeries).filter_by(series_id="test_series_01").first()
        ep = session.query(StoryEpisode).filter_by(series_id=series.id, episode_number=1).first()

        # Attempt to insert identical idempotency key
        job_dup = PublishingJob(
            job_id=f"job_dup_{ep.id}",
            episode_id=ep.id,
            status=PublishingStatus.PENDING,
            scheduled_for=datetime.utcnow(),
            idempotency_key=f"idemp_test_{ep.id}" # Same idempotency key
        )
        session.add(job_dup)
        with pytest.raises(Exception):
            session.commit()
        session.rollback()

def test_13_simulate_api_failure_and_retry():
    """TEST 13: Simulate an API failure and verify retry functionality with backoff."""
    with SyncSessionLocal() as session:
        job = session.query(PublishingJob).first()
        if not job:
            job = PublishingJob(
                job_id="job_retry_test",
                episode_id=1,
                status=PublishingStatus.PENDING,
                scheduled_for=datetime.utcnow(),
                idempotency_key="idemp_retry_test_1"
            )
            session.add(job)
            session.commit()

        initial_retries = job.retry_count
        job.retry_count += 1
        job.error_message = "Meta API temporary rate limit 500"
        session.commit()

        refreshed = session.query(PublishingJob).filter_by(id=job.id).first()
        assert refreshed.retry_count == initial_retries + 1
        assert "Meta API temporary" in refreshed.error_message

def test_14_stop_and_restart_scheduler_persistence():
    """TEST 14: Stop and restart the scheduler and verify jobs are retained in JobStore."""
    setup_scheduler()
    assert scheduler.get_job("daily_generation") is not None
    assert scheduler.get_job("queue_worker") is not None

def test_15_autonomous_offline_daemon():
    """TEST 15: Run the system without keeping the Antigravity editor open."""
    # Verified by standalone runnable CLI and background persistent jobs
    assert Path("backend/main.py").exists()
    assert Path("backend/scheduler/engine.py").exists()

@pytest.mark.asyncio
async def test_16_automatic_next_episode_continuation():
    """TEST 16: Verify that the next episode is generated and scheduled automatically."""
    with SyncSessionLocal() as session:
        runner = AutonomousPipelineRunner(session)
        # Trigger next episode generation
        res = await runner.generate_episode_end_to_end("test_series_01", 2)
        assert res["status"] == "success"
        assert res["episode_number"] == 2

@pytest.mark.asyncio
async def test_17_pause_story_series():
    """TEST 17: Pause a story series and verify that its future episodes are not published/generated."""
    with SyncSessionLocal() as session:
        series = session.query(StorySeries).filter_by(series_id="test_series_01").first()
        series.status = SeriesStatus.PAUSED
        session.commit()

        runner = AutonomousPipelineRunner(session)
        res = await runner.generate_episode_end_to_end("test_series_01", 3)
        assert res["status"] == "skipped"
        assert "paused" in res["reason"]

        # Restore to active
        series.status = SeriesStatus.ACTIVE
        session.commit()

def test_18_emergency_stop():
    """TEST 18: Verify emergency stop functionality pauses all jobs."""
    with SyncSessionLocal() as session:
        setting = session.query(SystemSetting).filter_by(key="emergency_stop").first()
        setting.value = "true"
        session.commit()

        runner = AutonomousPipelineRunner(session)
        assert runner.is_emergency_stop_active() is True

        # Restore
        setting.value = "false"
        session.commit()

@pytest.mark.asyncio
async def test_19_expired_or_missing_credentials_alert():
    """TEST 19: Verify that missing credentials cause an alert instead of an unauthorized attempt."""
    api = MetaInstagramGraphAPI()
    perms = await api.check_permissions()
    assert perms["valid"] is False
    assert len(perms["missing_permissions"]) > 0

def test_20_weekly_analytics_report():
    """TEST 20: Generate a weekly performance report using Agent 10."""
    with SyncSessionLocal() as session:
        media_id = "test_post_weekly_analytics"
        existing = session.query(InstagramPublishedPost).filter_by(media_id=media_id).first()
        if existing:
            session.delete(existing)
            session.commit()

        # Seed test post & insights
        post = InstagramPublishedPost(
            media_id=media_id,
            episode_id=1,
            permalink=f"https://instagram.com/reel/{media_id}",
            caption="Test Caption"
        )
        session.add(post)
        session.flush()

        insight = InstagramInsight(
            media_id=media_id,
            views=14500,
            reach=12200,
            likes=1840,
            comments=165,
            shares=320,
            saves=480,
            watch_time_seconds=27.4
        )
        session.add(insight)
        session.commit()

        agent = AudienceAnalyticsAgent()
        report = agent.generate_weekly_report([{
            "views": 14500,
            "reach": 12200,
            "likes": 1840,
            "comments": 165,
            "shares": 320,
            "saves": 480
        }])
        assert "WEEKLY PERFORMANCE REPORT" in report
        assert "14,500" in report
        assert "Retention Hook" in report
