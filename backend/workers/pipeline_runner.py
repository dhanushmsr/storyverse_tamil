import asyncio
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.database.session import SyncSessionLocal
from backend.database.models import (
    StorySeries, StoryEpisode, EpisodeScene, GeneratedImage, GeneratedVideo,
    VoiceoverAsset, SubtitleAsset, InstagramCaption, PublishingJob,
    PublishingStatus, EpisodeStatus, SeriesStatus, SystemSetting, Notification
)
from backend.agents.research_agent.agent import TamilStoryResearchAgent
from backend.agents.tamil_writer_agent.agent import TamilCreativeStoryWriter
from backend.agents.continuity_agent.agent import StoryContinuityManager
from backend.agents.script_agent.agent import EpisodeScriptGenerator
from backend.agents.visual_agent.agent import CinematicVisualGenerationAgent
from backend.agents.voice_agent.agent import TamilVoiceoverAgent
from backend.agents.video_agent.agent import VideoProductionAgent
from backend.agents.marketing_agent.agent import InstagramMarketingAgent
from backend.core.quality_control import ContentQualityControlEngine
from backend.services.instagram.graph_api import MetaInstagramGraphAPI

class AutonomousPipelineRunner:
    """
    Autonomous Daily Pipeline Runner.
    Orchestrates all agents from topic research to final video rendering and scheduled publishing.
    """

    def __init__(self, db: Session):
        self.db = db
        self.continuity_mgr = StoryContinuityManager(db)
        self.script_gen = EpisodeScriptGenerator()
        self.visual_agent = CinematicVisualGenerationAgent()
        self.voice_agent = TamilVoiceoverAgent()
        self.video_agent = VideoProductionAgent()
        self.marketing_agent = InstagramMarketingAgent()
        self.qc_engine = ContentQualityControlEngine(db)
        self.graph_api = MetaInstagramGraphAPI()

    def is_emergency_stop_active(self) -> bool:
        setting = self.db.query(SystemSetting).filter_by(key="emergency_stop").first()
        return setting.value.lower() == "true" if setting else False

    def get_automation_mode(self) -> str:
        setting = self.db.query(SystemSetting).filter_by(key="automation_mode").first()
        return setting.value.lower() if setting else "semi_automatic"

    async def execute_daily_cycle(self, track: str = "morning") -> Dict[str, Any]:
        """Runs the complete autonomous content creation cycle for a specific track ('morning' or 'evening')."""
        if self.is_emergency_stop_active():
            self._notify("Emergency Stop Active", f"Daily pipeline for {track} track aborted because emergency stop is enabled.", "warning")
            return {"status": "aborted", "reason": "emergency_stop_active", "track": track}

        # 1. Find active story series for this track
        active_series = (
            self.db.query(StorySeries)
            .filter_by(track=track, status=SeriesStatus.ACTIVE, is_active=True)
            .first()
        )
        if not active_series:
            # Fallback to any active series if track not yet specifically partitioned
            active_series = (
                self.db.query(StorySeries)
                .filter_by(status=SeriesStatus.ACTIVE, is_active=True)
                .first()
            )
            
        if not active_series:
            return {"status": "skipped", "reason": f"no_active_series_for_{track}_track", "track": track}

        next_ep_num = active_series.current_episode_number
        if next_ep_num > active_series.total_estimated_episodes:
            active_series.status = SeriesStatus.COMPLETED
            self.db.commit()
            return {"status": "completed", "reason": f"Series {active_series.series_id} finished all episodes.", "track": track}

        return await self.generate_episode_end_to_end(active_series.series_id, next_ep_num, track=track)

    async def generate_episode_end_to_end(self, series_id: str, episode_number: int, track: str = "morning") -> Dict[str, Any]:
        """Generates an episode through all agents, quality control, and schedule registration."""
        series = self.db.query(StorySeries).filter_by(series_id=series_id).first()
        if not series or series.status == SeriesStatus.PAUSED:
            return {"status": "skipped", "reason": f"Series {series_id} is inactive or paused.", "track": track}

        series_pk = series.id
        series_category = series.category or "emotional_cinematic"
        series_title_tamil = series.title_tamil or "தமிழ் கதை"

        # Select narration voice based on track / series configuration
        voice_name = series.preferred_voice or ("ta-IN-PallaviNeural" if track == "morning" else "ta-IN-ValluvarNeural")

        # Step 1: Continuity Context
        context = self.continuity_mgr.get_series_context(series_id)

        # Step 2: Script Generation (Agent 4)
        script_data = await self.script_gen.generate_episode_script(context, episode_number)

        # Step 3: Check or Create Episode record
        ep_record = (
            self.db.query(StoryEpisode)
            .filter_by(series_id=series.id, episode_number=episode_number)
            .first()
        )
        if not ep_record:
            ep_record = StoryEpisode(
                series_id=series.id,
                episode_number=episode_number,
                title=script_data.get("title", f"Episode {episode_number}"),
                title_tamil=script_data.get("title_tamil", f"பகுதி {episode_number}"),
                opening_hook_tamil=script_data.get("opening_hook_tamil", ""),
                narration_tamil=script_data.get("narration_tamil", ""),
                narration_word_count=script_data.get("word_count", 60),
                ending_cliffhanger_tamil=script_data.get("ending_cliffhanger_tamil", ""),
                next_episode_teaser_tamil=script_data.get("next_episode_teaser_tamil", ""),
                status=EpisodeStatus.GENERATING
            )
            self.db.add(ep_record)
            self.db.commit()

        # Step 4: Voiceover Generation with Directed Emotive Pacing (Agent 6)
        media_base = Path("media")
        voice_dir = media_base / "voiceovers" / series_id
        audio_file = voice_dir / f"ep_{episode_number}_voice.mp3"
        srt_file = media_base / "subtitles" / series_id / f"ep_{episode_number}_sub.srt"

        # Determine emotion style from genre/category
        cat_lower = (series_category or "").lower()
        if any(w in cat_lower for w in ["suspense", "thriller", "horror", "mystery", "crime"]):
            voice_style = "suspense"
        elif any(w in cat_lower for w in ["inspire", "success", "motivation", "finance"]):
            voice_style = "inspirational"
        elif any(w in cat_lower for w in ["happy", "comedy", "light"]):
            voice_style = "happiness"
        else:
            voice_style = "emotional"

        voice_res = await self.voice_agent.generate_narration(
            narration_tamil=ep_record.narration_tamil,
            voice_name=voice_name,
            output_audio_path=audio_file,
            output_srt_path=srt_file,
            style=voice_style
        )
        ep_record.audio_duration_seconds = voice_res["duration_seconds"]

        # Step 5: Professional Video Director Pre-Visualization Plan (Agent 7)
        char_refs = context.get("characters", [])
        editing_plan = await self.video_agent.create_editing_plan(
            script_data=script_data,
            characters=char_refs,
            genre=series_category,
            target_total_duration=ep_record.audio_duration_seconds or 30.0
        )

        # Merge director scene specifications into generation scenes
        director_scenes = editing_plan.get("scenes", [])
        planned_scenes = []
        raw_scenes = script_data.get("scenes", [])
        for idx, r_sc in enumerate(raw_scenes):
            sc_copy = dict(r_sc)
            if idx < len(director_scenes):
                d_sc = director_scenes[idx]
                sc_copy["shot_type"] = d_sc.get("shot_type", "medium_shot")
                sc_copy["camera_movement"] = d_sc.get("camera_movement", "slow_push_in")
                sc_copy["duration"] = d_sc.get("duration", 6.0)
                sc_copy["has_human"] = d_sc.get("has_human", True)
                sc_copy["emotional_tone"] = d_sc.get("emotional_tone", "dramatic")
                sc_copy["caption_highlight_keywords"] = d_sc.get("caption_highlight_keywords", [])
            planned_scenes.append(sc_copy)

        if not planned_scenes:
            planned_scenes = raw_scenes

        # Step 6: Distinct Scene Visuals & Real-Time Character Motion Video Generation (Agent 5)
        scene_dir = media_base / "generated_images" / series_id / f"ep_{episode_number}"
        scene_imgs = await self.visual_agent.generate_scene_visuals(
            scenes=planned_scenes,
            character_references=char_refs,
            episode_dir=scene_dir
        )

        num_scenes = max(1, len(planned_scenes))
        default_scene_dur = max(4.0, ep_record.audio_duration_seconds / num_scenes)
        q_tier = os.getenv("GENERATION_QUALITY_MODE", "draft").lower()
        motion_clips = await self.visual_agent.generate_scene_motion_videos(
            scenes=planned_scenes,
            character_references=char_refs,
            episode_dir=scene_dir,
            duration_per_scene=default_scene_dur,
            quality_tier=q_tier
        )

        # Step 7: Professional Video Assembly & Audio Ducking Composite (Agent 7)
        reel_dir = media_base / "final_reels" / series_id
        final_video_path = reel_dir / f"ep_{episode_number}_reel.mp4"

        prod_res = await self.video_agent.produce_episode_reel(
            scene_images=scene_imgs,
            voiceover_audio=audio_file,
            subtitles_srt=srt_file,
            episode_title_tamil=ep_record.title_tamil,
            episode_number=episode_number,
            output_video_path=final_video_path,
            scene_videos=motion_clips,
            editing_plan=editing_plan
        )

        # Step 7: Marketing Content (Agent 8)
        marketing_pkg = self.marketing_agent.generate_social_package(
            episode_data=script_data,
            series_title_tamil=series_title_tamil,
            category=series_category
        )

        # Step 8: Quality Control Engine
        qc_res = self.qc_engine.evaluate_episode(
            series_id=series_id,
            episode_number=episode_number,
            narration_text=ep_record.narration_tamil,
            audio_duration=ep_record.audio_duration_seconds,
            video_path=final_video_path,
            subtitles_path=srt_file,
            caption_text=marketing_pkg["full_caption"]
        )

        ep_record.quality_check_passed = qc_res["passed"]
        ep_record.quality_check_notes = "; ".join(qc_res["failures"]) if qc_res["failures"] else "All checks passed."

        # Save assets to DB
        self._persist_episode_assets(
            ep_record=ep_record,
            voice_res=voice_res,
            srt_file=srt_file,
            final_video_path=final_video_path,
            prod_res=prod_res,
            marketing_pkg=marketing_pkg,
            scene_imgs=scene_imgs,
            script_scenes=script_data.get("scenes", [])
        )

        # Update continuity memory
        self.continuity_mgr.record_memory(
            series_id=series_id,
            memory_key=f"ep_{episode_number}_climax",
            category="plot_development",
            content=f"பகுதி {episode_number} முடிவு: {ep_record.ending_cliffhanger_tamil}",
            episode_origin=episode_number
        )

        # Increment current episode number
        series_obj = self.db.query(StorySeries).filter_by(id=series_pk).first()
        if series_obj:
            series_obj.current_episode_number = episode_number + 1

        mode = self.get_automation_mode()
        if mode == "fully_automatic" and qc_res["passed"]:
            ep_record.status = EpisodeStatus.SCHEDULED
            # Calculate target schedule: Morning (07:30) or Evening (19:30)
            now = datetime.utcnow()
            publish_time = now + timedelta(hours=3) # Ready in slot
            self._schedule_publishing_job(ep_record, publish_time)
        else:
            ep_record.status = EpisodeStatus.READY_FOR_REVIEW

        self.db.commit()
        self._notify(
            title=f"Episode {episode_number} Ready ({track.title()} Track)",
            message=f"Series '{series_title_tamil}' Episode {episode_number} generated for {track} slot. Mode: {mode}.",
            category="success",
            series_name=series_title_tamil,
            episode_number=episode_number
        )

        # Dispatch Telegram notification
        try:
            from backend.services.notifications.dispatcher import TelegramNotificationDispatcher
            tg = TelegramNotificationDispatcher()
            asyncio.create_task(tg.notify_episode_ready(
                series_title=series_title_tamil,
                episode_number=episode_number,
                duration_sec=ep_record.audio_duration_seconds,
                track=track
            ))
        except Exception:
            pass

        return {
            "status": "success",
            "track": track,
            "series_id": series_id,
            "episode_number": episode_number,
            "video_path": str(final_video_path),
            "qc_passed": qc_res["passed"],
            "mode": mode
        }

    def _persist_episode_assets(self, ep_record, voice_res, srt_file, final_video_path, prod_res, marketing_pkg, scene_imgs, script_scenes):
        # Voiceover asset
        va = VoiceoverAsset(
            episode_id=ep_record.id,
            voice_name="ta-IN-PallaviNeural",
            file_path=str(voice_res["audio_path"]),
            duration_seconds=voice_res["duration_seconds"],
            word_timestamps=voice_res["word_timestamps"]
        )
        self.db.add(va)

        # Subtitle asset
        sa = SubtitleAsset(
            episode_id=ep_record.id,
            format="srt",
            file_path=str(srt_file),
            content=srt_file.read_text(encoding="utf-8") if srt_file.exists() else ""
        )
        self.db.add(sa)

        # Video asset
        gv = GeneratedVideo(
            episode_id=ep_record.id,
            file_path=str(final_video_path),
            duration_seconds=prod_res["duration_seconds"],
            file_size_bytes=prod_res["file_size_bytes"],
            resolution="1080x1920",
            aspect_ratio="9:16",
            fps=30
        )
        self.db.add(gv)

        # Caption
        ic = InstagramCaption(
            episode_id=ep_record.id,
            opening_hook=marketing_pkg["opening_hook"],
            body_text=marketing_pkg["body_text"],
            engagement_question=marketing_pkg["engagement_question"],
            next_teaser=marketing_pkg["next_teaser"],
            tamil_hashtags=marketing_pkg["tamil_hashtags"],
            english_hashtags=marketing_pkg["english_hashtags"],
            cover_image_title=marketing_pkg["cover_image_title"],
            full_caption=marketing_pkg["full_caption"]
        )
        self.db.add(ic)

        # Scenes
        for idx, (img_path, scene_info) in enumerate(zip(scene_imgs, script_scenes), 1):
            gi = GeneratedImage(
                prompt=scene_info.get("visual_prompt", ""),
                file_path=str(img_path),
                aspect_ratio="9:16"
            )
            self.db.add(gi)
            self.db.flush()
            es = EpisodeScene(
                episode_id=ep_record.id,
                scene_number=idx,
                visual_prompt=scene_info.get("visual_prompt", ""),
                visual_description=scene_info.get("visual_description", ""),
                camera_movement=scene_info.get("camera_movement", "slow_zoom_in"),
                dialogue_narration_tamil=scene_info.get("dialogue_narration_tamil", ""),
                sound_effects_direction=scene_info.get("sound_effects", ""),
                image_asset_id=gi.id
            )
            self.db.add(es)

    def _schedule_publishing_job(self, ep_record, scheduled_time: datetime):
        idemp = f"idemp_{ep_record.id}"
        existing = self.db.query(PublishingJob).filter_by(idempotency_key=idemp).first()
        if existing:
            existing.scheduled_for = scheduled_time
            existing.status = PublishingStatus.PENDING
            return existing

        job_id = f"job_ep_{ep_record.id}_{int(scheduled_time.timestamp())}"
        job = PublishingJob(
            job_id=job_id,
            episode_id=ep_record.id,
            status=PublishingStatus.PENDING,
            scheduled_for=scheduled_time,
            idempotency_key=idemp
        )
        self.db.add(job)
        return job

    def _notify(self, title: str, message: str, category: str = "info", series_name: str = None, episode_number: int = None):
        notif = Notification(
            title=title,
            message=message,
            category=category,
            series_name=series_name,
            episode_number=episode_number
        )
        self.db.add(notif)
        self.db.commit()

