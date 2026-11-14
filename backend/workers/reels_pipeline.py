"""
Tamil Realistic Reels Studio — Autonomous Video Generation Pipeline

Orchestrates:
1. Per-scene Tamil voice generation (MultiVoiceEngine)
2. Per-character avatar video generation (VideoProviderHub → Kling/PixVerse/HeyGen)  
3. Per-scene environment/animal video generation (VideoProviderHub → Seedance 2.0 / P-Video)
4. Audio layer mixing (narration + BGM + environmental sounds via FFmpeg)
5. Final FFmpeg assembly with Tamil subtitles
"""

import asyncio, json, os, shutil, subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

from backend.database.session import SyncSessionLocal
from backend.database.models import ReelsProject, ProjectScene, PublishingJob
from backend.services.ai_providers.video_provider_hub import VideoProviderHub
from backend.services.ai_providers.multi_voice_engine import MultiVoiceEngine
from backend.services.ai_providers.motion_video_provider import MotionVideoProvider
from backend.services.video_processing.compositor import FFmpegVideoCompositor


class ReelsGenerationPipeline:
    def __init__(self):
        self.video_hub = VideoProviderHub()
        self.voice_engine = MultiVoiceEngine()
        self.motion_provider = MotionVideoProvider()
        self.compositor = FFmpegVideoCompositor()
        self.media_base = Path("media/studio_projects")
    
    async def run_full_project(self, project_id: int) -> Dict[str, Any]:
        """
        Full end-to-end pipeline for a project.
        Updates scene status in DB as it goes.
        Returns {"success": bool, "final_video": str, "scenes_completed": int, "scenes_failed": int}
        """
        with SyncSessionLocal() as db:
            project = db.query(ReelsProject).filter_by(id=project_id).first()
            if not project:
                return {"success": False, "error": "Project not found"}
            
            scenes = db.query(ProjectScene).filter_by(project_id=project_id).order_by(ProjectScene.scene_number).all()
            storyboard = json.loads(project.storyboard_json) if project.storyboard_json else {}
            
            project_dir = self.media_base / str(project_id)
            project_dir.mkdir(parents=True, exist_ok=True)
            
            # Update project status
            project.status = "generating"
            db.commit()
        
        # Generate scenes in parallel (max 3 at a time to avoid overwhelming)
        semaphore = asyncio.Semaphore(3)
        
        async def generate_scene_safe(scene_data):
            async with semaphore:
                return await self._generate_single_scene(project_id, scene_data, project_dir)
        
        # Re-fetch scene data as dicts (ORM objects aren't safe across async boundaries)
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
        
        # Assemble final video if at least some scenes completed
        final_video_path = None
        if completed > 0:
            final_video_path = await self._assemble_final_reel(project_id, project_dir, scenes_dicts)
        
        # Update project status
        with SyncSessionLocal() as db:
            project = db.query(ReelsProject).filter_by(id=project_id).first()
            if project:
                project.status = "ready" if completed > 0 else "failed"
                project.final_video_path = str(final_video_path) if final_video_path else None
                db.commit()
        
        return {
            "success": completed > 0,
            "final_video": str(final_video_path) if final_video_path else None,
            "scenes_completed": completed,
            "scenes_failed": failed
        }
    
    async def _generate_single_scene(self, project_id: int, scene: Dict, project_dir: Path) -> Dict:
        """
        Generate video + audio for one scene.
        Strategy:
        - If scene has_human: try avatar video (Kling/PixVerse) with Tamil voice audio
        - If scene has_animal: try Seedance 2.0 / P-Video with the animal/scene prompt
        - Otherwise: use Seedance 2.0 / P-Video for environment scene
        - Fallback: local animated engine from MotionVideoProvider
        
        Updates DB scene record with result.
        """
        scene_dir = project_dir / f"scene_{scene['scene_number']:02d}"
        scene_dir.mkdir(parents=True, exist_ok=True)
        
        # Update status to generating
        self._update_scene_status(scene["id"], "generating")
        
        try:
            # 1. Generate Tamil voice narration for this scene
            audio_path = scene_dir / "narration.mp3"
            voice_res = await self.voice_engine.synthesize(
                text=scene["narration_tamil"],
                voice_id="male_deep_cinematic",  # TODO: use project narrator voice
                output_path=audio_path
            )
            actual_duration = voice_res.get("duration", scene["duration_seconds"])
            
            # 2. Generate scene video
            video_path = scene_dir / "scene_video.mp4"
            
            if scene.get("has_human"):
                # Try avatar video generation with the voice audio
                # Look for character face reference image
                face_image = self._find_character_face(project_id, scene)
                
                video_res = await self.video_hub.generate_avatar_video(
                    face_image_path=face_image,
                    audio_path=audio_path,
                    output_path=video_path,
                    prompt=f"Tamil person, {scene.get('emotion', 'dramatic')} expression, {scene.get('camera', 'medium shot')}, {scene.get('location', 'village')}"
                )
            else:
                # Generate scene/animal video
                video_res = await self.video_hub.generate_scene_video(
                    prompt=scene.get("video_prompt_en", scene.get("action", "")),
                    duration=min(actual_duration, 10.0),
                    output_path=video_path,
                    aspect_ratio="9:16"
                )
            
            if not video_res.get("success") or not video_path.exists():
                raise ValueError(f"Video generation failed: {video_res.get('error', 'unknown')}")
            
            # 3. Mix audio with video (narration over scene video)
            mixed_path = scene_dir / "scene_mixed.mp4"
            await self._mix_audio_with_video(video_path, audio_path, mixed_path, scene.get("ambient_sound", ""))
            
            final_path = mixed_path if mixed_path.exists() else video_path
            
            # Update DB
            self._update_scene_complete(scene["id"], str(final_path), str(audio_path), video_res.get("provider", "local"))
            
            return {"success": True, "scene_number": scene["scene_number"], "video": str(final_path)}
            
        except Exception as e:
            self._update_scene_status(scene["id"], "failed", str(e))
            return {"success": False, "scene_number": scene["scene_number"], "error": str(e)}
    
    def _find_character_face(self, project_id: int, scene: Dict) -> Optional[Path]:
        """Look for uploaded character face reference image in DB or user defaults."""
        try:
            from backend.database.models import ProjectCharacter
            with SyncSessionLocal() as db:
                chars = db.query(ProjectCharacter).filter_by(project_id=project_id).all()
                for char in chars:
                    if char.face_reference_path and Path(char.face_reference_path).exists():
                        return Path(char.face_reference_path)
            
            # Default reference image uploaded by user
            default_ref = Path("media/character_references/dhanush_avatar_ref.jpg")
            if default_ref.exists():
                return default_ref
        except Exception:
            pass
        return None
    
    async def _mix_audio_with_video(self, video_path: Path, audio_path: Path, output_path: Path, ambient: str = ""):
        """
        Use FFmpeg to overlay Tamil narration on the scene video.
        If video has its own audio, duck it and mix with narration.
        """
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-filter_complex",
            "[0:a]volume=0.1[orig_audio];[1:a]volume=1.0[narration];[orig_audio][narration]amix=inputs=2:duration=shortest[a_out]",
            "-map", "0:v",
            "-map", "[a_out]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(output_path)
        ]
        # Fallback if no audio in source video
        cmd_simple = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-map", "0:v",
            "-map", "1:a",
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(output_path)
        ]
        
        proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        _, stderr = await proc.communicate()
        
        if proc.returncode != 0:
            # Try simple version (source video may have no audio stream)
            proc2 = await asyncio.create_subprocess_exec(
                *cmd_simple, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            await proc2.communicate()
    
    async def _assemble_final_reel(self, project_id: int, project_dir: Path, scenes: List[Dict]) -> Optional[Path]:
        """
        Concatenate all scene mixed videos in order using FFmpeg.
        Scale/pad all clips to 1080x1920. Add global background music.
        """
        with SyncSessionLocal() as db:
            scene_records = db.query(ProjectScene).filter_by(
                project_id=project_id, generation_status="done"
            ).order_by(ProjectScene.scene_number).all()
            clip_paths = [s.video_clip_path for s in scene_records if s.video_clip_path and Path(s.video_clip_path).exists()]
        
        if not clip_paths:
            return None
        
        # Write concat file
        concat_file = project_dir / "concat_list.txt"
        with open(concat_file, "w") as f:
            for cp in clip_paths:
                f.write(f"file '{cp.replace(chr(92), '/')}'\n")
        
        final_path = project_dir / "final_reel.mp4"
        
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black",
            "-c:v", "libx264", "-preset", "fast", "-crf", "22",
            "-c:a", "aac", "-b:a", "192k",
            "-r", "30",
            str(final_path)
        ]
        
        proc = await asyncio.create_subprocess_exec(*cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        await proc.communicate()
        
        return final_path if final_path.exists() else None
    
    def _update_scene_status(self, scene_db_id: int, status: str, error: str = None):
        with SyncSessionLocal() as db:
            scene = db.query(ProjectScene).filter_by(id=scene_db_id).first()
            if scene:
                scene.generation_status = status
                if error:
                    scene.generation_error = error
                db.commit()
    
    def _update_scene_complete(self, scene_db_id: int, video_path: str, audio_path: str, provider: str):
        with SyncSessionLocal() as db:
            scene = db.query(ProjectScene).filter_by(id=scene_db_id).first()
            if scene:
                scene.generation_status = "done"
                scene.video_clip_path = video_path
                scene.audio_clip_path = audio_path
                scene.generation_provider = provider
                db.commit()
    
    async def regenerate_scene(self, project_id: int, scene_id: str) -> Dict:
        """Regenerate a single scene by scene_id string."""
        with SyncSessionLocal() as db:
            scene_record = db.query(ProjectScene).filter_by(
                project_id=project_id, scene_id=scene_id
            ).first()
            if not scene_record:
                return {"success": False, "error": "Scene not found"}
            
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
        return await self._generate_single_scene(project_id, scene_dict, project_dir)
