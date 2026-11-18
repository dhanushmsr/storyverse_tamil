"""
Tamil Realistic Reels Studio — Autonomous Video Generation Pipeline
Orchestrates:
1. Director Editing Plan formulation (ProfessionalVideoDirector)
2. Per-scene Tamil voice generation with emotive prosody (TamilVoiceDirector / MultiVoiceEngine)
3. Realistic character/scene motion generation with photo-conditioning (MotionVideoProvider / VideoProviderHub)
4. Audio layer mastering: sidechain ducking, BGM synthesis, ambient room tone
5. Subtitle animation & safe-zone rendering (ProfessionalCaptionEngine)
6. Automated media quality evaluation (VideoQualityEvaluator) with scoring and failure recovery
"""

import asyncio
import json
import logging
import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

from backend.database.session import SyncSessionLocal
from backend.database.models import ReelsProject, ProjectScene, ProjectCharacter
from backend.services.ai_providers.video_provider_hub import VideoProviderHub
from backend.services.ai_providers.multi_voice_engine import MultiVoiceEngine
from backend.services.ai_providers.motion_video_provider import MotionVideoProvider, VideoQualityTier
from backend.services.ai_providers.audio_provider import CinematicAudioProvider
from backend.services.video_processing.compositor import FFmpegVideoCompositor
from backend.services.video_processing.caption_engine import ProfessionalCaptionEngine, CaptionPreset
from backend.agents.video_agent.director import ProfessionalVideoDirector
from backend.core.quality_evaluator import VideoQualityEvaluator

logger = logging.getLogger(__name__)


class ReelsGenerationPipeline:
    def __init__(self):
        self.video_hub = VideoProviderHub()
        self.voice_engine = MultiVoiceEngine()
        self.motion_provider = MotionVideoProvider()
        self.audio_provider = CinematicAudioProvider()
        self.compositor = FFmpegVideoCompositor()
        self.director = ProfessionalVideoDirector()
        self.caption_engine = ProfessionalCaptionEngine()
        self.evaluator = VideoQualityEvaluator()
        self.media_base = Path("media/studio_projects")

    async def run_full_project(self, project_id: int) -> Dict[str, Any]:
        """
        Full end-to-end production pipeline for a project.
        Updates scene statuses, cost accounting, and quality scorecard in database.
        """
        with SyncSessionLocal() as db:
            project = db.query(ReelsProject).filter_by(id=project_id).first()
            if not project:
                return {"success": False, "error": "Project not found"}

            scenes = db.query(ProjectScene).filter_by(project_id=project_id).order_by(ProjectScene.scene_number).all()
            characters = db.query(ProjectCharacter).filter_by(project_id=project_id).all()
            char_dicts = [
                {
                    "name": c.name_en or "Protagonist",
                    "name_tamil": c.name_tamil or "",
                    "gender": c.gender or "male",
                    "appearance": c.appearance or "",
                    "clothing": c.clothing or "",
                    "face_reference_path": c.face_reference_path
                }
                for c in characters
            ]

            project_dir = self.media_base / str(project_id)
            project_dir.mkdir(parents=True, exist_ok=True)
            project.status = "generating"
            db.commit()

        # Step 1: Create Director Editing Plan
        script_dict = {
            "title": project.name,
            "title_tamil": project.name,
            "narration_tamil": project.tamil_script or "",
            "scenes": [
                {
                    "scene_number": s.scene_number,
                    "action": s.action,
                    "location": s.location,
                    "emotion": s.emotion,
                    "camera": s.camera,
                    "dialogue_narration_tamil": s.narration_tamil,
                    "visual_prompt": s.video_prompt_en
                }
                for s in scenes
            ]
        }

        editing_plan = await self.director.create_director_editing_plan(
            script_data=script_dict,
            characters=char_dicts,
            genre=project.visual_style or "emotional_cinematic",
            target_total_duration=project.target_duration or 30.0
        )

        with SyncSessionLocal() as db:
            proj = db.query(ReelsProject).filter_by(id=project_id).first()
            if proj:
                proj.editing_plan = editing_plan
                db.commit()

        # Step 2: Generate scenes in parallel (max 2 at a time for stable resource control)
        semaphore = asyncio.Semaphore(2)

        async def generate_scene_safe(scene_data):
            async with semaphore:
                return await self._generate_single_scene(project_id, scene_data, project_dir, editing_plan)

        with SyncSessionLocal() as db:
            scene_records = db.query(ProjectScene).filter_by(project_id=project_id).order_by(ProjectScene.scene_number).all()
            scenes_dicts = [
                {
                    "id": s.id, "scene_id": s.scene_id, "scene_number": s.scene_number,
                    "narration_tamil": s.narration_tamil, "duration_seconds": s.duration_seconds,
                    "location": s.location, "action": s.action, "emotion": s.emotion,
                    "camera": s.camera, "video_prompt_en": s.video_prompt_en,
                    "ambient_sound": s.ambient_sound, "has_human": s.has_human, "has_animal": s.has_animal
                }
                for s in scene_records
            ]

        results = await asyncio.gather(
            *[generate_scene_safe(s) for s in scenes_dicts],
            return_exceptions=True
        )

        completed = sum(1 for r in results if isinstance(r, dict) and r.get("success"))
        failed = len(results) - completed

        # Step 3: Assemble final Reel with Director plan, ducked BGM, and animated captions
        final_video_path = None
        qc_result = {}
        if completed > 0:
            final_video_path, qc_result = await self._assemble_and_evaluate_reel(project_id, project_dir, editing_plan)

        # Step 4: Update project status and metrics in DB
        with SyncSessionLocal() as db:
            proj = db.query(ReelsProject).filter_by(id=project_id).first()
            if proj:
                proj.status = "ready" if (completed > 0 and final_video_path) else "failed"
                proj.final_video_path = str(final_video_path) if final_video_path else None
                proj.quality_score = qc_result.get("overall_score", 0.0)
                proj.quality_report = qc_result
                # Sum costs
                all_scenes = db.query(ProjectScene).filter_by(project_id=project_id).all()
                proj.total_cost_usd = sum(s.cost_usd or 0.0 for s in all_scenes)
                db.commit()

        return {
            "success": completed > 0 and final_video_path is not None,
            "final_video": str(final_video_path) if final_video_path else None,
            "scenes_completed": completed,
            "scenes_failed": failed,
            "quality_score": qc_result.get("overall_score", 0.0),
            "quality_report": qc_result
        }

    async def _generate_single_scene(
        self, project_id: int, scene: Dict[str, Any], project_dir: Path, editing_plan: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generates photorealistic video + audio for a single scene.
        """
        scene_dir = project_dir / f"scene_{scene['scene_number']:02d}"
        scene_dir.mkdir(parents=True, exist_ok=True)

        self._update_scene_status(scene["id"], "generating")

        try:
            with SyncSessionLocal() as db:
                proj = db.query(ReelsProject).filter_by(id=project_id).first()
                voice_id = proj.narrator_voice_id if proj else "ta-IN-PallaviNeural"
                style_genre = proj.visual_style if proj else "emotional_cinematic"

            # 1. Synthesize Tamil Speech Narration
            audio_path = scene_dir / "narration.mp3"
            voice_res = await self.voice_engine.synthesize(
                text=scene["narration_tamil"] or "தமிழ் கதை",
                voice_id=voice_id,
                output_path=audio_path
            )
            actual_duration = max(3.0, voice_res.get("duration", scene.get("duration_seconds", 5.0)))

            # 2. Find Character Reference Face Photo
            face_image = self._find_character_face(project_id, scene)

            # Determine shot plan parameters from Director
            plan_scenes = editing_plan.get("scenes", [])
            shot_type = "medium_shot"
            cam_move = "slow_push_in"
            if scene["scene_number"] <= len(plan_scenes):
                curr_plan = plan_scenes[scene["scene_number"] - 1]
                shot_type = curr_plan.get("shot_type", "medium_shot")
                cam_move = curr_plan.get("camera_movement", "slow_push_in")

            video_path = scene_dir / "scene_video.mp4"
            scene_prompt = scene.get("video_prompt_en") or scene.get("action") or "Tamil storytelling scene"

            # 3. Generate Scene Video through unified Video Provider Hub
            q_tier = os.getenv("GENERATION_QUALITY_MODE", "draft").lower()
            motion_res = await self.video_hub.generate_scene_video(
                prompt=scene_prompt,
                duration=actual_duration,
                output_path=video_path,
                reference_image=face_image,
                quality_tier=q_tier,
                camera_movement=cam_move,
                shot_type=shot_type
            )

            # 4. Mix scene narration with video
            mixed_path = scene_dir / "scene_mixed.mp4"
            await self._mix_audio_with_video(video_path, audio_path, mixed_path)
            final_clip = mixed_path if mixed_path.exists() and mixed_path.stat().st_size > 20000 else video_path

            # Update DB with cost and paths
            cost = motion_res.get("cost_usd", 0.0) if hasattr(motion_res, "get") else 0.0
            provider_name = motion_res.get("provider", "standard_realistic_engine") if hasattr(motion_res, "get") else "standard"
            self._update_scene_complete(
                scene_db_id=scene["id"],
                video_path=str(final_clip),
                audio_path=str(audio_path),
                provider=provider_name,
                cost_usd=cost
            )

            return {"success": True, "scene_number": scene["scene_number"], "video": str(final_clip)}

        except Exception as e:
            logger.error(f"Scene {scene['scene_number']} generation error: {e}")
            self._update_scene_status(scene["id"], "failed", str(e))
            return {"success": False, "scene_number": scene["scene_number"], "error": str(e)}

    def _find_character_face(self, project_id: int, scene: Dict[str, Any]) -> Optional[Path]:
        try:
            with SyncSessionLocal() as db:
                chars = db.query(ProjectCharacter).filter_by(project_id=project_id).all()
                for char in chars:
                    if char.face_reference_path and Path(char.face_reference_path).exists():
                        return Path(char.face_reference_path)
        except Exception:
            pass
        return None

    async def _mix_audio_with_video(self, video_path: Path, audio_path: Path, output_path: Path):
        """Merges narration onto scene video."""
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-map", "0:v",
            "-map", "1:a",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(output_path)
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL
        )
        await proc.communicate()

    async def _assemble_and_evaluate_reel(
        self, project_id: int, project_dir: Path, editing_plan: Dict[str, Any]
    ) -> Tuple[Optional[Path], Dict[str, Any]]:
        """
        Assembles all generated scenes with sidechain ducked BGM, burned animated subtitles,
        and executes automated media quality inspection.
        """
        with SyncSessionLocal() as db:
            scene_records = db.query(ProjectScene).filter_by(
                project_id=project_id, generation_status="done"
            ).order_by(ProjectScene.scene_number).all()
            clip_paths = [Path(s.video_clip_path) for s in scene_records if s.video_clip_path and Path(s.video_clip_path).exists()]
            proj = db.query(ReelsProject).filter_by(id=project_id).first()
            genre = proj.visual_style if proj else "emotional_cinematic"
            caption_style = proj.caption_style if (proj and proj.caption_style) else CaptionPreset.MODERN_REELS

        if not clip_paths:
            return None, {}

        # 1. Acquire Background Music
        bgm_path = await self.audio_provider.get_or_generate_background_track(genre=genre, duration=40.0)

        # 2. Extract collective narration and build synchronized subtitle file
        all_narrations = " ".join([s.narration_tamil or "" for s in scene_records])
        combined_audio_path = project_dir / "full_narration.mp3"

        # Concat narration audios
        audio_clips = [s.audio_clip_path for s in scene_records if s.audio_clip_path and Path(s.audio_clip_path).exists()]
        if audio_clips:
            concat_a_file = project_dir / "audio_concat.txt"
            with open(concat_a_file, "w", encoding="utf-8") as f:
                for ac in audio_clips:
                    f.write(f"file '{str(Path(ac).resolve()).replace('\\', '/')}'\n")
            cmd_a = [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_a_file),
                "-c:a", "libmp3lame", "-b:a", "192k", str(combined_audio_path)
            ]
            p_a = await asyncio.create_subprocess_exec(*cmd_a, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
            await p_a.communicate()

        voice_audio = combined_audio_path if combined_audio_path.exists() else Path(audio_clips[0])
        total_audio_dur = await self.compositor._get_media_duration(voice_audio)

        # Generate animated subtitles (.ass)
        ass_sub_path = project_dir / "captions.ass"
        word_ts = self.voice_engine.get_voice("male_deep_cinematic") # fallback
        word_timestamps = self.compositor.caption_engine.generate_srt_subtitles # fallback
        # Precision timing
        from backend.agents.voice_agent.director import TamilVoiceDirector
        vd = TamilVoiceDirector()
        timestamps = vd._calculate_precision_word_timestamps(all_narrations, total_audio_dur)
        self.caption_engine.generate_ass_subtitles(
            word_timestamps=timestamps,
            output_path=ass_sub_path,
            style_preset=caption_style
        )

        final_path = project_dir / "final_reel.mp4"

        # Render Reel using Compositor
        await self.compositor.render_reel(
            scene_images=[],
            voiceover_audio=voice_audio,
            background_music=bgm_path,
            subtitles_srt=ass_sub_path,
            episode_title_tamil=proj.name if proj else "Tamil Reel",
            episode_number=1,
            output_video_path=final_path,
            scene_videos=clip_paths,
            editing_plan=editing_plan,
            caption_style=caption_style,
            word_timestamps=timestamps
        )

        # 3. Quality Evaluation
        qc_result = await self.evaluator.evaluate_video_production(
            video_path=final_path,
            subtitles_path=ass_sub_path,
            expected_duration=total_audio_dur,
            narration_text=all_narrations
        )

        return final_path if final_path.exists() else None, qc_result

    def _update_scene_status(self, scene_db_id: int, status: str, error: str = None):
        with SyncSessionLocal() as db:
            scene = db.query(ProjectScene).filter_by(id=scene_db_id).first()
            if scene:
                scene.generation_status = status
                if error:
                    scene.generation_error = error
                db.commit()

    def _update_scene_complete(self, scene_db_id: int, video_path: str, audio_path: str, provider: str, cost_usd: float = 0.0):
        with SyncSessionLocal() as db:
            scene = db.query(ProjectScene).filter_by(id=scene_db_id).first()
            if scene:
                scene.generation_status = "done"
                scene.video_clip_path = video_path
                scene.audio_clip_path = audio_path
                scene.generation_provider = provider
                scene.cost_usd = cost_usd
                db.commit()

    async def regenerate_scene(self, project_id: int, scene_id: str) -> Dict[str, Any]:
        """Regenerate a single scene by scene_id without regenerating the entire video."""
        with SyncSessionLocal() as db:
            scene_record = db.query(ProjectScene).filter_by(
                project_id=project_id, scene_id=scene_id
            ).first()
            if not scene_record:
                return {"success": False, "error": "Scene not found"}

            proj = db.query(ReelsProject).filter_by(id=project_id).first()
            editing_plan = proj.editing_plan if (proj and proj.editing_plan) else {}

            scene_dict = {
                "id": scene_record.id, "scene_id": scene_record.scene_id,
                "scene_number": scene_record.scene_number, "narration_tamil": scene_record.narration_tamil,
                "duration_seconds": scene_record.duration_seconds, "location": scene_record.location,
                "action": scene_record.action, "emotion": scene_record.emotion,
                "camera": scene_record.camera, "video_prompt_en": scene_record.video_prompt_en,
                "ambient_sound": scene_record.ambient_sound, "has_human": scene_record.has_human,
                "has_animal": scene_record.has_animal
            }

        project_dir = self.media_base / str(project_id)
        res = await self._generate_single_scene(project_id, scene_dict, project_dir, editing_plan)

        # Re-assemble final reel with updated scene
        await self._assemble_and_evaluate_reel(project_id, project_dir, editing_plan)
        return res
