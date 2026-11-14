import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database.session import get_db, SyncSessionLocal
from backend.database.models import (
    StorySeries, StoryCharacter, StoryEpisode, EpisodeScene,
    GeneratedVideo, VoiceoverAsset, SubtitleAsset, InstagramCaption,
    PublishingJob, PublishingStatus, EpisodeStatus, SeriesStatus,
    SystemSetting, Notification, InstagramPublishedPost, InstagramInsight
)
from backend.agents.research_agent.agent import TamilStoryResearchAgent
from backend.agents.tamil_writer_agent.agent import TamilCreativeStoryWriter
from backend.agents.continuity_agent.agent import StoryContinuityManager
from backend.agents.analytics_agent.agent import AudienceAnalyticsAgent
from backend.workers.pipeline_runner import AutonomousPipelineRunner
from backend.services.instagram.graph_api import MetaInstagramGraphAPI

router = APIRouter(prefix="/api")

# Pydantic Schemas
class CreateSeriesRequest(BaseModel):
    theme: str
    category: str = "inspirational"
    track: str = "morning" # "morning" or "evening"
    author: Optional[str] = "Traditional Lore"
    suggested_episodes: int = 5
    preferred_voice: Optional[str] = None

class UpdateSettingRequest(BaseModel):
    value: str

class UpdateEpisodeRequest(BaseModel):
    narration_tamil: Optional[str] = None
    opening_hook_tamil: Optional[str] = None
    ending_cliffhanger_tamil: Optional[str] = None
    next_episode_teaser_tamil: Optional[str] = None

class ScheduleEpisodeRequest(BaseModel):
    scheduled_for_iso: str

# 1. Dashboard Overview Stats
@router.get("/dashboard/stats")
def get_dashboard_stats():
    with SyncSessionLocal() as session:
        total_series = session.query(StorySeries).count()
        active_series = session.query(StorySeries).filter_by(status=SeriesStatus.ACTIVE).count()
        episodes_generated = session.query(StoryEpisode).count()
        reels_published = session.query(StoryEpisode).filter_by(status=EpisodeStatus.PUBLISHED).count()
        pending_approval = session.query(StoryEpisode).filter_by(status=EpisodeStatus.READY_FOR_REVIEW).count()
        failed_jobs = session.query(PublishingJob).filter_by(status=PublishingStatus.FAILED).count()
        
        # Next scheduled Reel
        next_job = (
            session.query(PublishingJob)
            .filter_by(status=PublishingStatus.PENDING)
            .order_by(PublishingJob.scheduled_for.asc())
            .first()
        )
        
        # Mode & Emergency stop
        mode_setting = session.query(SystemSetting).filter_by(key="automation_mode").first()
        emergency_setting = session.query(SystemSetting).filter_by(key="emergency_stop").first()
        pub_time = session.query(SystemSetting).filter_by(key="daily_publish_time").first()

        graph_api = MetaInstagramGraphAPI()
        
        return {
            "total_series": total_series,
            "active_series": active_series,
            "episodes_generated": episodes_generated,
            "reels_published": reels_published,
            "pending_approval": pending_approval,
            "failed_jobs": failed_jobs,
            "next_scheduled_reel": next_job.scheduled_for.isoformat() if next_job else None,
            "automation_mode": mode_setting.value if mode_setting else "semi_automatic",
            "emergency_stop": emergency_setting.value.lower() == "true" if emergency_setting else False,
            "daily_publish_time": pub_time.value if pub_time else "07:30",
            "instagram_connected": graph_api.is_configured(),
            "server_time": datetime.utcnow().isoformat()
        }

# 2. Story Series Endpoints
@router.get("/series")
def list_series(track: Optional[str] = None):
    with SyncSessionLocal() as session:
        query = session.query(StorySeries)
        if track:
            query = query.filter_by(track=track)
        series_list = query.order_by(StorySeries.created_at.desc()).all()
        return [
            {
                "id": s.id,
                "series_id": s.series_id,
                "title": s.title,
                "title_tamil": s.title_tamil,
                "track": s.track,
                "category": s.category,
                "synopsis": s.synopsis,
                "total_estimated_episodes": s.total_estimated_episodes,
                "published_episode_count": s.published_episode_count,
                "current_episode_number": s.current_episode_number,
                "preferred_voice": s.preferred_voice,
                "status": s.status.value,
                "created_at": s.created_at.isoformat()
            }
            for s in series_list
        ]

@router.post("/series")
async def create_new_series(req: CreateSeriesRequest):
    research_agent = TamilStoryResearchAgent()
    writer_agent = TamilCreativeStoryWriter()

    research_data = await research_agent.research_story(req.theme, req.category)
    arc_data = await writer_agent.create_story_arc(research_data)

    # Determine default voice based on track
    chosen_voice = req.preferred_voice or ("ta-IN-PallaviNeural" if req.track == "morning" else "ta-IN-ValluvarNeural")

    with SyncSessionLocal() as session:
        series_id = arc_data.get("series_id", f"series_{uuid.uuid4().hex[:8]}")
        # Check uniqueness
        existing = session.query(StorySeries).filter_by(series_id=series_id).first()
        if existing:
            series_id = f"{series_id}_{uuid.uuid4().hex[:4]}"

        new_series = StorySeries(
            series_id=series_id,
            title=arc_data.get("title", req.theme),
            title_tamil=arc_data.get("title_tamil", "புதிய கதை"),
            track=req.track,
            category=req.category,
            author_attribution=research_data.get("original_author", "Public Domain Lore"),
            copyright_status=research_data.get("source_status", "original_inspired"),
            synopsis=arc_data.get("synopsis", ""),
            full_outline=str(arc_data.get("episodes_plan", [])),
            total_estimated_episodes=arc_data.get("total_episodes", req.suggested_episodes),
            current_episode_number=1,
            preferred_voice=chosen_voice,
            status=SeriesStatus.ACTIVE
        )
        session.add(new_series)
        session.flush()

        # Add characters
        for c in arc_data.get("characters", []):
            char = StoryCharacter(
                series_id=new_series.id,
                name=c.get("name", "Character"),
                name_tamil=c.get("name_tamil", "பாத்திரம்"),
                role=c.get("role", "protagonist"),
                age=str(c.get("age", "30")),
                appearance_description=c.get("appearance", "Tamil appearance"),
                clothing_style=c.get("clothing", "Traditional")
            )
            session.add(char)

        session.commit()
        return {"success": True, "series_id": series_id, "title_tamil": new_series.title_tamil, "track": req.track}

@router.patch("/series/{series_id}/status")
def update_series_status(series_id: str, status: str = Body(..., embed=True)):
    with SyncSessionLocal() as session:
        series = session.query(StorySeries).filter_by(series_id=series_id).first()
        if not series:
            raise HTTPException(status_code=404, detail="Series not found")
        series.status = SeriesStatus(status.lower())
        session.commit()
        return {"success": True, "series_id": series_id, "new_status": series.status.value}

# 3. Episodes Endpoints
@router.get("/series/{series_id}/episodes")
def list_episodes_for_series(series_id: str):
    with SyncSessionLocal() as session:
        series = session.query(StorySeries).filter_by(series_id=series_id).first()
        if not series:
            raise HTTPException(status_code=404, detail="Series not found")
        episodes = (
            session.query(StoryEpisode)
            .filter_by(series_id=series.id)
            .order_by(StoryEpisode.episode_number.asc())
            .all()
        )
        return [
            {
                "id": ep.id,
                "episode_number": ep.episode_number,
                "title": ep.title,
                "title_tamil": ep.title_tamil,
                "opening_hook_tamil": ep.opening_hook_tamil,
                "narration_tamil": ep.narration_tamil,
                "duration_seconds": ep.audio_duration_seconds,
                "word_count": ep.narration_word_count,
                "status": ep.status.value,
                "quality_passed": ep.quality_check_passed,
                "has_video": ep.video is not None,
                "video_url": f"/media/final_reels/{series.series_id}/ep_{ep.episode_number}_reel.mp4" if ep.video else None,
                "audio_url": f"/media/voiceovers/{series.series_id}/ep_{ep.episode_number}_voice.mp3" if ep.voiceover else None
            }
            for ep in episodes
        ]

@router.get("/episodes/{episode_id}")
def get_episode_details(episode_id: int):
    with SyncSessionLocal() as session:
        ep = session.query(StoryEpisode).filter_by(id=episode_id).first()
        if not ep:
            raise HTTPException(status_code=404, detail="Episode not found")
        
        series = session.query(StorySeries).filter_by(id=ep.series_id).first()
        scenes = session.query(EpisodeScene).filter_by(episode_id=ep.id).order_by(EpisodeScene.scene_number.asc()).all()
        
        return {
            "id": ep.id,
            "series_id": series.series_id if series else "",
            "series_title_tamil": series.title_tamil if series else "",
            "episode_number": ep.episode_number,
            "title": ep.title,
            "title_tamil": ep.title_tamil,
            "opening_hook_tamil": ep.opening_hook_tamil,
            "narration_tamil": ep.narration_tamil,
            "word_count": ep.narration_word_count,
            "duration_seconds": ep.audio_duration_seconds,
            "ending_cliffhanger_tamil": ep.ending_cliffhanger_tamil,
            "next_episode_teaser_tamil": ep.next_episode_teaser_tamil,
            "status": ep.status.value,
            "quality_passed": ep.quality_check_passed,
            "quality_notes": ep.quality_check_notes,
            "caption": ep.caption.full_caption if ep.caption else None,
            "hashtags_tamil": ep.caption.tamil_hashtags if ep.caption else "",
            "hashtags_english": ep.caption.english_hashtags if ep.caption else "",
            "video_path": ep.video.file_path if ep.video else None,
            "video_url": f"/media/final_reels/{series.series_id}/ep_{ep.episode_number}_reel.mp4" if ep.video else None,
            "audio_url": f"/media/voiceovers/{series.series_id}/ep_{ep.episode_number}_voice.mp3" if ep.voiceover else None,
            "scenes": [
                {
                    "scene_number": s.scene_number,
                    "prompt": s.visual_prompt,
                    "description": s.visual_description,
                    "dialogue": s.dialogue_narration_tamil,
                    "image_url": f"/media/generated_images/{series.series_id}/ep_{ep.episode_number}/scene_{s.scene_number}.jpg"
                }
                for s in scenes
            ]
        }

@router.post("/series/{series_id}/generate-next")
async def trigger_generate_next_episode(series_id: str):
    with SyncSessionLocal() as session:
        series = session.query(StorySeries).filter_by(series_id=series_id).first()
        if not series:
            raise HTTPException(status_code=404, detail="Series not found")
        next_ep = series.current_episode_number
        runner = AutonomousPipelineRunner(session)
        res = await runner.generate_episode_end_to_end(series_id, next_ep)
        return res

@router.post("/episodes/{episode_id}/approve")
def approve_episode(episode_id: int):
    with SyncSessionLocal() as session:
        ep = session.query(StoryEpisode).filter_by(id=episode_id).first()
        if not ep:
            raise HTTPException(status_code=404, detail="Episode not found")
        ep.status = EpisodeStatus.APPROVED
        
        # Schedule for default publication time tomorrow
        scheduled_dt = datetime.utcnow() + timedelta(hours=1)
        job_id = f"job_ep_{ep.id}_{int(scheduled_dt.timestamp())}"
        
        existing_job = session.query(PublishingJob).filter_by(episode_id=ep.id).first()
        if not existing_job:
            job = PublishingJob(
                job_id=job_id,
                episode_id=ep.id,
                status=PublishingStatus.PENDING,
                scheduled_for=scheduled_dt,
                idempotency_key=f"idemp_{ep.id}"
            )
            session.add(job)
        ep.status = EpisodeStatus.SCHEDULED
        session.commit()
        return {"success": True, "episode_id": episode_id, "status": "scheduled"}

# 4. Publishing Calendar Endpoints
@router.get("/publishing/queue")
def list_publishing_queue():
    with SyncSessionLocal() as session:
        jobs = session.query(PublishingJob).order_by(PublishingJob.scheduled_for.desc()).all()
        res = []
        for j in jobs:
            ep = session.query(StoryEpisode).filter_by(id=j.episode_id).first()
            series = session.query(StorySeries).filter_by(id=ep.series_id).first() if ep else None
            res.append({
                "job_id": j.job_id,
                "episode_id": j.episode_id,
                "series_title_tamil": series.title_tamil if series else "Unknown",
                "episode_number": ep.episode_number if ep else 1,
                "scheduled_for": j.scheduled_for.isoformat(),
                "status": j.status.value,
                "retry_count": j.retry_count,
                "error_message": j.error_message,
                "ig_container_id": j.ig_container_id,
                "ig_media_id": j.ig_media_id
            })
        return res

# 5. Settings & Control Endpoints
@router.get("/settings")
def get_all_settings():
    with SyncSessionLocal() as session:
        settings_rows = session.query(SystemSetting).all()
        return {s.key: s.value for s in settings_rows}

@router.post("/settings/{key}")
def update_system_setting(key: str, req: UpdateSettingRequest):
    with SyncSessionLocal() as session:
        s = session.query(SystemSetting).filter_by(key=key).first()
        if not s:
            s = SystemSetting(key=key, value=req.value)
            session.add(s)
        else:
            s.value = req.value
        session.commit()
        return {"success": True, "key": key, "value": req.value}

@router.post("/emergency-stop/toggle")
def toggle_emergency_stop():
    with SyncSessionLocal() as session:
        s = session.query(SystemSetting).filter_by(key="emergency_stop").first()
        new_val = "false" if (s and s.value.lower() == "true") else "true"
        if not s:
            s = SystemSetting(key="emergency_stop", value=new_val)
            session.add(s)
        else:
            s.value = new_val
        session.commit()
        return {"emergency_stop": new_val == "true"}

# 6. Notifications Endpoints
@router.get("/notifications")
def get_notifications(limit: int = 20):
    with SyncSessionLocal() as session:
        notifs = session.query(Notification).order_by(Notification.created_at.desc()).limit(limit).all()
        return [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "series_name": n.series_name,
                "episode_number": n.episode_number,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat()
            }
            for n in notifs
        ]

# 8. Instagram Profile Growth & Community Endpoints
@router.post("/profile/optimize-bio")
def optimize_profile_bio():
    with SyncSessionLocal() as session:
        m_series = session.query(StorySeries).filter_by(track="morning", status=SeriesStatus.ACTIVE).first()
        e_series = session.query(StorySeries).filter_by(track="evening", status=SeriesStatus.ACTIVE).first()
        m_title = m_series.title_tamil if m_series else "ஒரு தாயின் கடைசி கடிதம்"
        e_title = e_series.title_tamil if e_series else "மறைந்துபோன மர்மம்"

        from backend.services.instagram.profile_manager import InstagramProfileGrowthManager
        mgr = InstagramProfileGrowthManager(session)
        res = mgr.update_profile_bio(m_title, e_title)
        return res

@router.post("/profile/broadcast-teaser")
def send_broadcast_teaser(track: str = "morning", episode_id: Optional[int] = None):
    with SyncSessionLocal() as session:
        from backend.services.instagram.profile_manager import InstagramProfileGrowthManager
        mgr = InstagramProfileGrowthManager(session)

        # Get active series for track
        series = session.query(StorySeries).filter_by(track=track, status=SeriesStatus.ACTIVE).first()
        if not series:
            series = session.query(StorySeries).first()

        ep_num = series.current_episode_number if series else 1
        title = series.title_tamil if series else "தமிழ் தொடர் கதை"

        hook = "மரப்பெட்டியைத் திறந்த கார்த்திக்கின் கைகள் நடுங்கின... உள்ளே என்ன இருந்தது?" if track == "morning" else "மர்ம பங்களாவின் பூட்டப்பட்ட கதவு திறக்கும் நேரம்!"
        teaser = "மாபெரும் ரகசியம் உடைகிறது..."

        res = mgr.create_broadcast_channel_announcement(
            track=track,
            series_title_tamil=title,
            episode_number=ep_num,
            opening_hook=hook,
            next_teaser=teaser,
            episode_id=episode_id
        )
        return res

