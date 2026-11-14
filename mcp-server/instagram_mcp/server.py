import asyncio
import os
import sys
from datetime import datetime
from typing import Dict, Any, List, Optional

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from mcp.server.mcpserver import MCPServer
from backend.services.instagram.graph_api import MetaInstagramGraphAPI
from backend.database.session import SyncSessionLocal
from backend.database.models import (
    PublishingJob, PublishingStatus, InstagramPublishedPost,
    InstagramInsight, StoryEpisode, StorySeries, EpisodeStatus,
    SystemSetting, Notification
)

# Instantiate MCP Server
server = MCPServer("tamil-storyverse-instagram-mcp")
graph_api = MetaInstagramGraphAPI()

# 1. instagram_get_account
@server.tool()
async def instagram_get_account() -> str:
    """Get connected Instagram Professional account details and integration status."""
    res = await graph_api.get_account_details()
    return str(res)

# 2. instagram_check_permissions
@server.tool()
async def instagram_check_permissions() -> str:
    """Check required Meta permissions, token validity, and report any missing scopes."""
    res = await graph_api.check_permissions()
    return str(res)

# 3. instagram_validate_token
@server.tool()
async def instagram_validate_token() -> str:
    """Validates the current access token against Meta debug_token and reports expiry and scopes."""
    res = await graph_api.validate_token()
    return str(res)

# 4. instagram_upload_media
@server.tool()
async def instagram_upload_media(video_url: str, caption: str, share_to_feed: bool = True) -> str:
    """
    Accepts an approved video asset URL and uploads it to create a Reel media container.
    Returns container ID.
    """
    res = await graph_api.create_reel_container(video_url=video_url, caption=caption, share_to_feed=share_to_feed)
    return str(res)

# 5. instagram_create_reel_container
@server.tool()
async def instagram_create_reel_container(video_url: str, caption: str, share_to_feed: bool = True) -> str:
    """
    Directly creates an Instagram Reel container on Meta Graph API with video URL and caption.
    """
    res = await graph_api.create_reel_container(video_url=video_url, caption=caption, share_to_feed=share_to_feed)
    return str(res)

# 6. instagram_check_media_status
@server.tool()
async def instagram_check_media_status(container_id: str) -> str:
    """Checks the video encoding status of an Instagram container (IN_PROGRESS, FINISHED, ERROR)."""
    res = await graph_api.check_container_status(container_id=container_id)
    return str(res)

# 7. instagram_publish_reel
@server.tool()
async def instagram_publish_reel(container_id: str) -> str:
    """Publishes an approved and FINISHED media container to Instagram Reels."""
    res = await graph_api.publish_reel(container_id=container_id)
    return str(res)

# 8. instagram_get_media_details
@server.tool()
async def instagram_get_media_details(media_id: str) -> str:
    """Retrieves published Reel information and permalink from Meta Graph API."""
    res = await graph_api.get_media_details(media_id=media_id)
    return str(res)

# 9. instagram_get_insights
@server.tool()
async def instagram_get_insights(media_id: str) -> str:
    """Retrieves available engagement metrics (views, reach, likes, comments, shares, saves)."""
    res = await graph_api.get_insights(media_id=media_id)
    return str(res)

# 10. instagram_get_publishing_history
@server.tool()
def instagram_get_publishing_history(limit: int = 10) -> str:
    """Retrieves previous publishing records and audit history from the database."""
    with SyncSessionLocal() as session:
        posts = session.query(InstagramPublishedPost).order_by(InstagramPublishedPost.published_at.desc()).limit(limit).all()
        history = [
            {
                "media_id": p.media_id,
                "episode_id": p.episode_id,
                "permalink": p.permalink,
                "published_at": p.published_at.isoformat() if p.published_at else None,
                "caption_snippet": p.caption[:80] + "..." if p.caption else ""
            }
            for p in posts
        ]
        return str(history)

# 11. instagram_schedule_reel
@server.tool()
def instagram_schedule_reel(episode_id: int, scheduled_time_iso: str) -> str:
    """Adds an approved episode to the persistent publishing queue."""
    with SyncSessionLocal() as session:
        ep = session.query(StoryEpisode).filter_by(id=episode_id).first()
        if not ep:
            return f"Error: Episode with ID {episode_id} does not exist."
            
        dt = datetime.fromisoformat(scheduled_time_iso)
        job_id = f"job_ep_{episode_id}_{int(dt.timestamp())}"
        
        # Idempotency check
        existing = session.query(PublishingJob).filter_by(episode_id=episode_id).first()
        if existing and existing.status in [PublishingStatus.PENDING, PublishingStatus.PUBLISHED]:
            return f"Idempotency notice: Episode {episode_id} is already in state {existing.status.value}."

        job = PublishingJob(
            job_id=job_id,
            episode_id=episode_id,
            status=PublishingStatus.PENDING,
            scheduled_for=dt,
            idempotency_key=f"idemp_ep_{episode_id}"
        )
        ep.status = EpisodeStatus.SCHEDULED
        session.add(job)
        session.commit()
        return f"Successfully scheduled episode {episode_id} under Job ID {job_id} for {scheduled_time_iso}."

# 12. instagram_cancel_scheduled_reel
@server.tool()
def instagram_cancel_scheduled_reel(job_id: str) -> str:
    """Cancels an unpublished scheduled Reel job."""
    with SyncSessionLocal() as session:
        job = session.query(PublishingJob).filter_by(job_id=job_id).first()
        if not job:
            return f"Job {job_id} not found."
        if job.status == PublishingStatus.PUBLISHED:
            return "Cannot cancel an already published Reel."
        job.status = PublishingStatus.CANCELLED
        session.commit()
        return f"Job {job_id} has been cancelled."

# 13. instagram_retry_failed_publish
@server.tool()
def instagram_retry_failed_publish(job_id: str) -> str:
    """Resets an eligible failed publishing job for retry with exponential backoff."""
    with SyncSessionLocal() as session:
        job = session.query(PublishingJob).filter_by(job_id=job_id).first()
        if not job:
            return f"Job {job_id} not found."
        if job.retry_count >= job.max_retries:
            return f"Job {job_id} has exceeded max retry limit ({job.max_retries})."
        job.status = PublishingStatus.PENDING
        job.retry_count += 1
        job.error_message = None
        session.commit()
        return f"Job {job_id} reset to PENDING. Retry count: {job.retry_count}."

# 14. instagram_get_job_status
@server.tool()
def instagram_get_job_status(job_id: str) -> str:
    """Retrieves the status, container ID, and published media ID of a publishing job."""
    with SyncSessionLocal() as session:
        job = session.query(PublishingJob).filter_by(job_id=job_id).first()
        if not job:
            return f"Job {job_id} not found."
        return str({
            "job_id": job.job_id,
            "episode_id": job.episode_id,
            "status": job.status.value,
            "scheduled_for": job.scheduled_for.isoformat(),
            "retry_count": job.retry_count,
            "ig_container_id": job.ig_container_id,
            "ig_media_id": job.ig_media_id,
            "error_message": job.error_message
        })

# 15. instagram_pause_automation
@server.tool()
def instagram_pause_automation() -> str:
    """Emergency stop: Pauses all automated generation and publishing across all tracks."""
    with SyncSessionLocal() as session:
        s = session.query(SystemSetting).filter_by(key="emergency_stop").first()
        if not s:
            s = SystemSetting(key="emergency_stop", value="true")
            session.add(s)
        else:
            s.value = "true"
        session.commit()
        return "Automation successfully PAUSED (Emergency Stop ACTIVE)."

# 16. instagram_resume_automation
@server.tool()
def instagram_resume_automation() -> str:
    """Resumes automated generation and publishing across morning and evening tracks."""
    with SyncSessionLocal() as session:
        s = session.query(SystemSetting).filter_by(key="emergency_stop").first()
        if s:
            s.value = "false"
        session.commit()
        return "Automation successfully RESUMED."

# 17. instagram_health_check
@server.tool()
async def instagram_health_check() -> str:
    """Performs an end-to-end API connectivity and system credentials health check."""
    is_conf = graph_api.is_configured()
    perms = await graph_api.check_permissions() if is_conf else {"valid": False, "note": "Pending credentials"}
    return str({
        "status": "healthy" if (is_conf and perms.get("valid")) else "credentials_pending",
        "api_configured": is_conf,
        "api_version": graph_api.api_version,
        "permissions_check": perms,
        "timestamp": datetime.utcnow().isoformat()
    })

if __name__ == "__main__":
    server.run()
