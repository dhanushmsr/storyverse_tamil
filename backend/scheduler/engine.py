import asyncio
import os
import sys
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

# Ensure path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.core.config import settings
from backend.database.session import SyncSessionLocal
from backend.database.models import (
    PublishingJob, PublishingStatus, StoryEpisode, EpisodeStatus,
    InstagramPublishedPost, StorySeries, SystemSetting, Notification
)
from backend.workers.pipeline_runner import AutonomousPipelineRunner
from backend.services.instagram.graph_api import MetaInstagramGraphAPI

# Configure Persistent Job Store
jobstores = {
    'default': SQLAlchemyJobStore(url=settings.SYNC_DATABASE_URL)
}

scheduler = AsyncIOScheduler(jobstores=jobstores, timezone=settings.TIMEZONE)

async def run_morning_cycle():
    """Morning cycle: Generates next episode for Morning Track at 04:30 AM IST."""
    print(f"[{datetime.utcnow().isoformat()}] Starting MORNING Story Generation Pipeline (04:30 AM IST)...")
    with SyncSessionLocal() as session:
        runner = AutonomousPipelineRunner(session)
        result = await runner.execute_daily_cycle(track="morning")
        print(f"[{datetime.utcnow().isoformat()}] Morning generation result: {result}")

async def run_evening_cycle():
    """Evening cycle: Generates next episode for Evening Track at 15:00 PM IST."""
    print(f"[{datetime.utcnow().isoformat()}] Starting EVENING Story Generation Pipeline (15:00 PM IST)...")
    with SyncSessionLocal() as session:
        runner = AutonomousPipelineRunner(session)
        result = await runner.execute_daily_cycle(track="evening")
        print(f"[{datetime.utcnow().isoformat()}] Evening generation result: {result}")

async def run_daily_generation_job():
    """Fallback general generation job."""
    await run_morning_cycle()

async def process_publishing_queue():
    """Periodic worker: Checks for due publishing jobs and dispatches to Instagram API."""
    with SyncSessionLocal() as session:
        runner = AutonomousPipelineRunner(session)
        if runner.is_emergency_stop_active():
            return

        now = datetime.utcnow()
        due_jobs = (
            session.query(PublishingJob)
            .filter(
                PublishingJob.status == PublishingStatus.PENDING,
                PublishingJob.scheduled_for <= now
            )
            .all()
        )

        if not due_jobs:
            return

        graph_api = MetaInstagramGraphAPI()
        for job in due_jobs:
            ep = session.query(StoryEpisode).filter_by(id=job.episode_id).first()
            if not ep:
                job.status = PublishingStatus.FAILED
                job.error_message = f"Episode {job.episode_id} not found."
                session.commit()
                continue

            series = session.query(StorySeries).filter_by(id=ep.series_id).first()
            series_name = series.title_tamil if series else "Unknown"

            # Check if Instagram API is configured
            if not graph_api.is_configured():
                # Report credentials pending alert without false claims
                job.error_message = "Instagram API credentials pending. Cannot publish to Instagram."
                notif = Notification(
                    title="Publishing Pending Authorization",
                    message=f"Episode {ep.episode_number} of '{series_name}' is ready to publish, but Meta Instagram credentials are not configured.",
                    category="warning",
                    series_name=series_name,
                    episode_number=ep.episode_number
                )
                session.add(notif)
                session.commit()
                continue

            # Official Meta 2-step Container & Publishing flow
            try:
                job.status = PublishingStatus.IN_PROGRESS
                session.commit()

                video_url = f"https://storyverse.local/media/final_reels/{series.series_id}/ep_{ep.episode_number}_reel.mp4"
                caption_text = ep.caption.full_caption if ep.caption else ep.narration_tamil

                # Step 1: Create Reel container
                c_res = await graph_api.create_reel_container(video_url=video_url, caption=caption_text)
                if not c_res.get("success"):
                    raise RuntimeError(f"Container creation failed: {c_res.get('error')}")

                container_id = c_res["container_id"]
                job.ig_container_id = container_id
                job.status = PublishingStatus.CONTAINER_CREATED
                session.commit()

                # Step 2: Poll container status with backoff
                for _ in range(6):
                    await asyncio.sleep(5)
                    status_info = await graph_api.check_container_status(container_id)
                    if status_info.get("status_code") == "FINISHED":
                        break
                    if status_info.get("status_code") in ["ERROR", "EXPIRED"]:
                        raise RuntimeError(f"Meta container error: {status_info.get('details')}")

                # Step 3: Publish container
                pub_res = await graph_api.publish_reel(container_id)
                if not pub_res.get("success"):
                    raise RuntimeError(f"Publish call failed: {pub_res.get('error')}")

                media_id = pub_res["published_media_id"]
                job.ig_media_id = media_id
                job.status = PublishingStatus.PUBLISHED
                ep.status = EpisodeStatus.PUBLISHED
                if series:
                    series.published_episode_count += 1

                # Record published post
                post = InstagramPublishedPost(
                    media_id=media_id,
                    episode_id=ep.id,
                    permalink=f"https://instagram.com/reel/{media_id}",
                    caption=caption_text
                )
                session.add(post)

                # Send success notification (Dashboard + Telegram)
                notif = Notification(
                    title="Reel Successfully Published",
                    message=f"Series '{series_name}' Episode {ep.episode_number} has been published to Instagram! Media ID: {media_id}",
                    category="success",
                    series_name=series_name,
                    episode_number=ep.episode_number
                )
                session.add(notif)
                session.commit()

                # Dispatch Telegram Alert
                from backend.services.notifications.dispatcher import TelegramNotificationDispatcher
                tg = TelegramNotificationDispatcher()
                track_val = series.track if series else "morning"
                await tg.notify_publish_success(
                    series_title=series_name,
                    episode_number=ep.episode_number,
                    media_id=media_id,
                    permalink=f"https://instagram.com/reel/{media_id}",
                    track=track_val
                )

            except Exception as e:
                job.retry_count += 1
                job.error_message = str(e)
                if job.retry_count >= job.max_retries:
                    job.status = PublishingStatus.FAILED
                    notif = Notification(
                        title="Publishing Failed",
                        message=f"Episode {ep.episode_number} failed publishing after {job.retry_count} attempts: {str(e)}",
                        category="error",
                        series_name=series_name,
                        episode_number=ep.episode_number
                    )
                    session.add(notif)
                    # Telegram alert
                    from backend.services.notifications.dispatcher import TelegramNotificationDispatcher
                    tg = TelegramNotificationDispatcher()
                    asyncio.create_task(tg.notify_publish_failure(series_name, ep.episode_number, str(e), job.retry_count))
                else:
                    job.status = PublishingStatus.PENDING
                    # Exponential retry backoff
                    job.scheduled_for = datetime.utcnow() + asyncio.timedelta(minutes=5 * job.retry_count)
                session.commit()

def setup_scheduler():
    """Initializes and registers persistent recurring cron jobs for Morning and Evening tracks."""
    # 0. Primary Daily Generation job
    if not scheduler.get_job("daily_generation"):
        scheduler.add_job(
            run_daily_generation_job,
            trigger=CronTrigger(hour=4, minute=30, timezone=settings.TIMEZONE),
            id="daily_generation",
            replace_existing=True
        )

    # 1. Morning Track: Generation at 04:30 AM IST for 07:30 AM release
    if not scheduler.get_job("morning_generation"):
        scheduler.add_job(
            run_morning_cycle,
            trigger=CronTrigger(hour=4, minute=30, timezone=settings.TIMEZONE),
            id="morning_generation",
            replace_existing=True
        )

    # 2. Evening Track: Generation at 15:00 PM IST (03:00 PM) for 19:30 PM (07:30 PM) release
    if not scheduler.get_job("evening_generation"):
        scheduler.add_job(
            run_evening_cycle,
            trigger=CronTrigger(hour=15, minute=0, timezone=settings.TIMEZONE),
            id="evening_generation",
            replace_existing=True
        )

    # 3. Persistent Queue Worker: Checks for due publishing jobs every 30 seconds
    if not scheduler.get_job("queue_worker"):
        scheduler.add_job(
            process_publishing_queue,
            trigger=IntervalTrigger(seconds=30),
            id="queue_worker",
            replace_existing=True
        )

def start_scheduler():
    setup_scheduler()
    if not scheduler.running:
        scheduler.start()
        print(f"[{datetime.utcnow().isoformat()}] Persistent Scheduler started with SQLAlchemy JobStore.")

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    start_scheduler()
    try:
        loop.run_forever()
    except (KeyboardInterrupt, SystemExit):
        pass

