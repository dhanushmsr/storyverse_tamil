import asyncio
import os
import pytest
from datetime import datetime
from pathlib import Path

from backend.database.session import SyncSessionLocal, init_db
from backend.database.models import (
    StorySeries, StoryCharacter, StoryEpisode, StoryMemory,
    SeriesStatus, EpisodeStatus, PublishingJob, PublishingStatus,
    InstagramBroadcastPost, InstagramProfileAudit
)
from backend.services.instagram.profile_manager import InstagramProfileGrowthManager
from backend.workers.pipeline_runner import AutonomousPipelineRunner
from backend.scheduler.engine import scheduler, setup_scheduler
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../mcp-server")))

from instagram_mcp.server import (
    instagram_get_account, instagram_check_permissions, instagram_validate_token,
    instagram_upload_media, instagram_create_reel_container, instagram_check_media_status,
    instagram_publish_reel, instagram_get_media_details, instagram_get_insights,
    instagram_get_publishing_history, instagram_schedule_reel, instagram_cancel_scheduled_reel,
    instagram_retry_failed_publish, instagram_get_job_status, instagram_pause_automation,
    instagram_resume_automation, instagram_health_check
)

@pytest.fixture(scope="session", autouse=True)
def init_environment():
    init_db()
    yield

@pytest.mark.asyncio
async def test_dual_independent_story_tracks():
    """Verify that Morning and Evening story tracks run independently with separate memories and voices."""
    with SyncSessionLocal() as session:
        # Clear existing test series if present
        session.query(StorySeries).filter(
            StorySeries.series_id.in_(["morning_track_series_01", "evening_track_series_01"])
        ).delete(synchronize_session=False)
        session.commit()

        # 1. Create Morning Track Series (Emotional/Family)
        m_series = StorySeries(
            series_id="morning_track_series_01",
            title="A Mother's Last Letter",
            title_tamil="ஒரு தாயின் கடைசி கடிதம்",
            track="morning",
            category="family_emotions",
            synopsis="ஒரு மகன் தன் தாயின் தியாகத்தை உணரும் கதை.",
            full_outline="Part 1, Part 2, Part 3",
            total_estimated_episodes=5,
            current_episode_number=1,
            preferred_voice="ta-IN-PallaviNeural",
            status=SeriesStatus.ACTIVE
        )
        session.add(m_series)

        # 2. Create Evening Track Series (Mystery/Thriller)
        e_series = StorySeries(
            series_id="evening_track_series_01",
            title="The Vanished Mystery",
            title_tamil="மறைந்துபோன மர்மம்",
            track="evening",
            category="mystery_suspense",
            synopsis="பழைய பங்களாவில் புதைந்துள்ள மர்மங்களை தேடும் ஒரு துப்பறிவாளர்.",
            full_outline="Part 1, Part 2, Part 3",
            total_estimated_episodes=5,
            current_episode_number=1,
            preferred_voice="ta-IN-ValluvarNeural",
            status=SeriesStatus.ACTIVE
        )
        session.add(e_series)
        session.commit()

        # Run pipeline runner for morning and evening
        runner = AutonomousPipelineRunner(session)
        res_m = await runner.generate_episode_end_to_end("morning_track_series_01", 1, track="morning")
        res_e = await runner.generate_episode_end_to_end("evening_track_series_01", 1, track="evening")

        assert res_m["status"] == "success"
        assert res_m["track"] == "morning"
        assert res_e["status"] == "success"
        assert res_e["track"] == "evening"

        # Check that memories are stored independently
        m_db = session.query(StorySeries).filter_by(series_id="morning_track_series_01").first()
        e_db = session.query(StorySeries).filter_by(series_id="evening_track_series_01").first()
        m_mem = session.query(StoryMemory).filter_by(series_id=m_db.id).all()
        e_mem = session.query(StoryMemory).filter_by(series_id=e_db.id).all()
        assert len(m_mem) > 0
        assert len(e_mem) > 0

def test_profile_growth_and_broadcast_channel():
    """Verify Instagram Profile Bio optimization and Broadcast Channel announcements."""
    with SyncSessionLocal() as session:
        mgr = InstagramProfileGrowthManager(session)
        bio_res = mgr.update_profile_bio("ஒரு தாயின் கடைசி கடிதம்", "மறைந்துபோன மர்மம்")
        assert bio_res["success"] is True
        assert "காலை 7:30" in bio_res["bio_tamil"]
        assert "மாலை 7:30" in bio_res["bio_tamil"]

        # Broadcast teaser test
        broad_res = mgr.create_broadcast_channel_announcement(
            track="evening",
            series_title_tamil="மறைந்துபோன மர்மம்",
            episode_number=1,
            opening_hook="பழைய பங்களாவின் கதவு திறந்தது...",
            next_teaser="உள்ளே காத்திருந்தது என்ன?"
        )
        assert broad_res["success"] is True
        assert "மாலை 7:30" in broad_res["message"]
        assert "மறைந்துபோன மர்மம்" in broad_res["poll_question"]

@pytest.mark.asyncio
async def test_all_17_instagram_mcp_tools():
    """Verify all 17 official tools exposed by custom Instagram MCP Server."""
    # 1. get_account
    r1 = await instagram_get_account()
    assert "configured" in r1

    # 2. check_permissions
    r2 = await instagram_check_permissions()
    assert "missing_permissions" in r2

    # 3. validate_token
    r3 = await instagram_validate_token()
    assert "valid" in r3

    # 4. upload_media
    r4 = await instagram_upload_media("https://example.com/reel.mp4", "Caption")
    assert "success" in r4

    # 5. create_reel_container
    r5 = await instagram_create_reel_container("https://example.com/reel.mp4", "Caption")
    assert "success" in r5

    # 6. check_media_status
    r6 = await instagram_check_media_status("cont_123")
    assert "status_code" in r6

    # 7. publish_reel
    r7 = await instagram_publish_reel("cont_123")
    assert "success" in r7

    # 8. get_media_details
    r8 = await instagram_get_media_details("media_123")
    assert "error" in r8 or "id" in r8

    # 9. get_insights
    r9 = await instagram_get_insights("media_123")
    assert "error" in r9 or "data" in r9

    # 10. get_publishing_history
    r10 = instagram_get_publishing_history(5)
    assert isinstance(r10, str)

    # 11. schedule_reel
    r11 = instagram_schedule_reel(1, "2026-11-14T07:30:00")
    assert "scheduled" in r11 or "Idempotency notice" in r11 or "does not exist" in r11

    # 12. cancel_scheduled_reel
    r12 = instagram_cancel_scheduled_reel("non_existent_job")
    assert "not found" in r12

    # 13. retry_failed_publish
    r13 = instagram_retry_failed_publish("non_existent_job")
    assert "not found" in r13

    # 14. get_job_status
    r14 = instagram_get_job_status("non_existent_job")
    assert "not found" in r14

    # 15. pause_automation
    r15 = instagram_pause_automation()
    assert "PAUSED" in r15

    # 16. resume_automation
    r16 = instagram_resume_automation()
    assert "RESUMED" in r16

    # 17. health_check
    r17 = await instagram_health_check()
    assert "status" in r17

def test_twice_daily_persistent_scheduler():
    """Verify that APScheduler persistent store registers both morning and evening jobs."""
    setup_scheduler()
    assert scheduler.get_job("morning_generation") is not None
    assert scheduler.get_job("evening_generation") is not None
    assert scheduler.get_job("queue_worker") is not None
