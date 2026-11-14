"""
Studio Router – FastAPI endpoints for Tamil Realistic Reels Studio.
Prefix: /api/studio
"""
import asyncio
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database.session import SyncSessionLocal
from backend.database.models import ReelsProject, ProjectCharacter, ProjectScene
from backend.services.ai_providers.multi_voice_engine import MultiVoiceEngine
from backend.services.ai_providers.tamil_script_analyzer import TamilScriptAnalyzer
from backend.services.ai_providers.video_provider_hub import VideoProviderHub

studio_router = APIRouter(prefix="/api/studio", tags=["studio"])

MEDIA_ROOT = Path("media")
STUDIO_DIR = MEDIA_ROOT / "studio"

voice_engine = MultiVoiceEngine()
script_analyzer = TamilScriptAnalyzer()
video_hub = VideoProviderHub()


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------

class CreateProjectRequest(BaseModel):
    name: str
    tamil_script: Optional[str] = None
    target_duration: float = 30.0
    aspect_ratio: str = "9:16"
    narrator_gender: str = "male"
    narrator_voice_id: str = "male_deep_cinematic"
    visual_style: str = "documentary"


class VoicePreviewRequest(BaseModel):
    sample_text: str = "வணக்கம். இது ஒரு தமிழ் குரல் முன்னோட்டம்."


class VoiceSynthesizeRequest(BaseModel):
    text: str
    scene_id: Optional[int] = None


# ---------------------------------------------------------------------------
# Project endpoints
# ---------------------------------------------------------------------------

@studio_router.post("/projects")
def create_project(req: CreateProjectRequest):
    with SyncSessionLocal() as session:
        project = ReelsProject(
            name=req.name,
            tamil_script=req.tamil_script,
            status="draft",
            target_duration=req.target_duration,
            aspect_ratio=req.aspect_ratio,
            narrator_gender=req.narrator_gender,
            narrator_voice_id=req.narrator_voice_id,
            visual_style=req.visual_style,
        )
        session.add(project)
        session.commit()
        session.refresh(project)
        return _serialize_project(project)


@studio_router.get("/projects")
def list_projects():
    with SyncSessionLocal() as session:
        projects = (
            session.query(ReelsProject)
            .order_by(ReelsProject.created_at.desc())
            .all()
        )
        return [_serialize_project(p) for p in projects]


@studio_router.get("/projects/{project_id}")
def get_project(project_id: int):
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        scenes = (
            session.query(ProjectScene)
            .filter_by(project_id=project_id)
            .order_by(ProjectScene.scene_number.asc())
            .all()
        )
        characters = (
            session.query(ProjectCharacter)
            .filter_by(project_id=project_id)
            .all()
        )
        data = _serialize_project(project)
        data["scenes"] = [_serialize_scene(s) for s in scenes]
        data["characters"] = [_serialize_character(c) for c in characters]
        return data


@studio_router.delete("/projects/{project_id}")
def delete_project(project_id: int):
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        session.delete(project)
        session.commit()
        return {"success": True, "deleted_id": project_id}


# ---------------------------------------------------------------------------
# Analysis & generation endpoints
# ---------------------------------------------------------------------------

@studio_router.post("/projects/{project_id}/analyze")
async def analyze_project_script(project_id: int):
    """Run TamilScriptAnalyzer on the project's tamil_script and populate scenes."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        if not project.tamil_script:
            raise HTTPException(status_code=400, detail="Project has no Tamil script. Set tamil_script first.")

        tamil_text = project.tamil_script

    # Run analysis (async, outside session)
    storyboard = await script_analyzer.analyze_script_safe(tamil_text)

    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        project.storyboard_json = storyboard
        project.total_scenes = storyboard.get("total_scenes", 0)
        project.status = "analyzed"

        # Remove old scenes/characters
        session.query(ProjectScene).filter_by(project_id=project_id).delete()
        session.query(ProjectCharacter).filter_by(project_id=project_id).delete()

        # Insert characters
        for char in storyboard.get("characters", []):
            pc = ProjectCharacter(
                project_id=project_id,
                character_id=char.get("id", "char_1"),
                name_tamil=char.get("name_tamil", ""),
                name_en=char.get("name_en", ""),
                gender=char.get("gender", "male"),
                age_group=char.get("age", "middle"),
                appearance=char.get("appearance", ""),
                clothing=char.get("clothing", ""),
                voice_id=project.narrator_voice_id,
            )
            session.add(pc)

        # Insert scenes
        for scene in storyboard.get("scenes", []):
            ps = ProjectScene(
                project_id=project_id,
                scene_id=scene.get("scene_id", f"scene_{uuid.uuid4().hex[:6]}"),
                scene_number=scene.get("scene_number", 1),
                narration_tamil=scene.get("narration_tamil", ""),
                duration_seconds=scene.get("duration_seconds", 5.0),
                location=scene.get("location", ""),
                action=scene.get("action", ""),
                emotion=scene.get("emotion", ""),
                camera=scene.get("camera", ""),
                video_prompt_en=scene.get("video_prompt_en", ""),
                ambient_sound=scene.get("ambient_sound", ""),
                has_human=scene.get("has_human", False),
                has_animal=scene.get("has_animal", False),
                generation_status="pending",
            )
            session.add(ps)

        session.commit()

    return {
        "success": True,
        "project_id": project_id,
        "total_scenes": storyboard.get("total_scenes", 0),
        "storyboard": storyboard,
    }


@studio_router.post("/projects/{project_id}/generate")
async def generate_all_scenes(project_id: int, background_tasks: BackgroundTasks):
    """Trigger background generation of ALL scene videos + audio."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        scenes = session.query(ProjectScene).filter_by(project_id=project_id).all()
        if not scenes:
            raise HTTPException(status_code=400, detail="No scenes found. Run /analyze first.")
        project.status = "generating"
        session.commit()

    background_tasks.add_task(_generate_all_scenes_bg, project_id)
    return {"success": True, "project_id": project_id, "message": "Generation started in background"}


@studio_router.post("/projects/{project_id}/scenes/{scene_db_id}/regenerate")
async def regenerate_scene(project_id: int, scene_db_id: int, background_tasks: BackgroundTasks):
    """Regenerate a single scene video."""
    with SyncSessionLocal() as session:
        scene = session.query(ProjectScene).filter_by(id=scene_db_id, project_id=project_id).first()
        if not scene:
            raise HTTPException(status_code=404, detail="Scene not found")
        scene.generation_status = "pending"
        scene.generation_error = None
        session.commit()

    background_tasks.add_task(_generate_single_scene_bg, project_id, scene_db_id)
    return {"success": True, "scene_id": scene_db_id, "message": "Scene regeneration started"}


@studio_router.get("/projects/{project_id}/status")
def get_generation_status(project_id: int):
    """Get generation status for all scenes in the project."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        scenes = (
            session.query(ProjectScene)
            .filter_by(project_id=project_id)
            .order_by(ProjectScene.scene_number.asc())
            .all()
        )
        return {
            "project_id": project_id,
            "project_status": project.status,
            "total_scenes": len(scenes),
            "done": sum(1 for s in scenes if s.generation_status == "done"),
            "pending": sum(1 for s in scenes if s.generation_status == "pending"),
            "generating": sum(1 for s in scenes if s.generation_status == "generating"),
            "failed": sum(1 for s in scenes if s.generation_status == "failed"),
            "scenes": [
                {
                    "id": s.id,
                    "scene_number": s.scene_number,
                    "scene_id": s.scene_id,
                    "status": s.generation_status,
                    "provider": s.generation_provider,
                    "error": s.generation_error,
                    "video_clip": s.video_clip_path,
                    "audio_clip": s.audio_clip_path,
                }
                for s in scenes
            ],
        }


@studio_router.get("/projects/{project_id}/export")
async def export_project(project_id: int, background_tasks: BackgroundTasks):
    """Trigger FFmpeg final assembly of all scene clips into one video."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

    background_tasks.add_task(_export_project_bg, project_id)
    return {"success": True, "project_id": project_id, "message": "Export started in background"}


# ---------------------------------------------------------------------------
# Voice endpoints
# ---------------------------------------------------------------------------

@studio_router.get("/voices")
def list_voices():
    """Return all 20 Tamil voice profiles."""
    return voice_engine.list_voices()


@studio_router.post("/voices/{voice_id}/preview")
async def preview_voice(voice_id: str, req: VoicePreviewRequest):
    """Generate a ~5-second voice preview clip."""
    output_path = STUDIO_DIR / "voice_previews" / f"{voice_id}_preview.mp3"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    profile = voice_engine.get_voice(voice_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Voice '{voice_id}' not found")

    result_path = await voice_engine.preview_voice(voice_id, req.sample_text, output_path)
    return {
        "success": True,
        "voice_id": voice_id,
        "audio_url": f"/media/studio/voice_previews/{voice_id}_preview.mp3",
        "profile": profile,
    }


@studio_router.post("/voices/{voice_id}/synthesize")
async def synthesize_voice(voice_id: str, req: VoiceSynthesizeRequest):
    """Generate full Tamil speech for the given text."""
    profile = voice_engine.get_voice(voice_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Voice '{voice_id}' not found")

    fname = f"synth_{voice_id}_{uuid.uuid4().hex[:8]}.mp3"
    output_path = STUDIO_DIR / "synthesized" / fname
    output_path.parent.mkdir(parents=True, exist_ok=True)

    result = await voice_engine.synthesize(req.text, voice_id, output_path)

    # Optionally attach to scene
    if req.scene_id:
        with SyncSessionLocal() as session:
            scene = session.query(ProjectScene).filter_by(id=req.scene_id).first()
            if scene:
                scene.audio_clip_path = str(output_path)
                session.commit()

    return {
        "success": True,
        "voice_id": voice_id,
        "audio_path": str(result["audio_path"]),
        "audio_url": f"/media/studio/synthesized/{fname}",
        "duration": result["duration"],
    }


# ---------------------------------------------------------------------------
# Background task helpers
# ---------------------------------------------------------------------------

async def _generate_all_scenes_bg(project_id: int) -> None:
    """Generate video + audio for every scene sequentially."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            return
        scenes = session.query(ProjectScene).filter_by(project_id=project_id).all()
        voice_id = project.narrator_voice_id
        aspect_ratio = project.aspect_ratio

    for scene in scenes:
        await _generate_one_scene(scene.id, project_id, voice_id, aspect_ratio)

    # Mark project ready if all scenes are done
    with SyncSessionLocal() as session:
        scenes = session.query(ProjectScene).filter_by(project_id=project_id).all()
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if project and all(s.generation_status == "done" for s in scenes):
            project.status = "ready"
            session.commit()


async def _generate_single_scene_bg(project_id: int, scene_db_id: int) -> None:
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        voice_id = project.narrator_voice_id if project else "female_soft_gentle"
        aspect_ratio = project.aspect_ratio if project else "9:16"
    await _generate_one_scene(scene_db_id, project_id, voice_id, aspect_ratio)


async def _generate_one_scene(
    scene_db_id: int, project_id: int, voice_id: str, aspect_ratio: str
) -> None:
    """Generate video clip + audio clip for a single scene."""
    with SyncSessionLocal() as session:
        scene = session.query(ProjectScene).filter_by(id=scene_db_id).first()
        if not scene:
            return
        scene.generation_status = "generating"
        session.commit()

        prompt = scene.video_prompt_en or f"Tamil storytelling scene: {scene.action}"
        duration = scene.duration_seconds
        narration = scene.narration_tamil or ""
        scene_id_str = scene.scene_id or f"scene_{scene_db_id}"

    out_dir = STUDIO_DIR / f"project_{project_id}" / scene_id_str
    out_dir.mkdir(parents=True, exist_ok=True)

    video_out = out_dir / "video.mp4"
    audio_out = out_dir / "audio.mp3"
    video_error: Optional[str] = None
    audio_error: Optional[str] = None
    provider_used = "unknown"

    # -- Generate video
    try:
        video_result = await video_hub.generate_scene_video(
            prompt=prompt,
            duration=duration,
            output_path=video_out,
            aspect_ratio=aspect_ratio,
        )
        provider_used = video_result.get("provider", "unknown")
        if not video_result.get("success"):
            video_error = video_result.get("error", "Unknown error")
    except Exception as exc:
        video_error = str(exc)

    # -- Generate audio
    try:
        if narration.strip():
            await voice_engine.synthesize(narration, voice_id, audio_out)
    except Exception as exc:
        audio_error = str(exc)

    # -- Update scene record
    with SyncSessionLocal() as session:
        scene = session.query(ProjectScene).filter_by(id=scene_db_id).first()
        if scene:
            scene.generation_status = "done" if not video_error else "failed"
            scene.generation_provider = provider_used
            scene.generation_error = video_error or audio_error
            if video_out.exists():
                scene.video_clip_path = str(video_out)
            if audio_out.exists():
                scene.audio_clip_path = str(audio_out)
            scene.updated_at = datetime.utcnow()
            session.commit()


async def _export_project_bg(project_id: int) -> None:
    """Assemble all scene clips into a final video using FFmpeg."""
    import subprocess
    import tempfile

    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            return
        scenes = (
            session.query(ProjectScene)
            .filter_by(project_id=project_id)
            .order_by(ProjectScene.scene_number.asc())
            .all()
        )
        clips = [s.video_clip_path for s in scenes if s.video_clip_path and Path(s.video_clip_path).exists()]

    if not clips:
        return

    out_path = STUDIO_DIR / f"project_{project_id}" / "final_reel.mp4"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Write concat list
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for clip in clips:
            f.write(f"file '{clip}'\n")
        concat_file = f.name

    try:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", concat_file,
                "-c", "copy",
                str(out_path),
            ],
            check=True,
            capture_output=True,
        )
    except Exception:
        pass
    finally:
        os.unlink(concat_file)

    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if project and out_path.exists():
            project.final_video_path = str(out_path)
            project.status = "published"
            session.commit()


# ---------------------------------------------------------------------------
# Serialization helpers
# ---------------------------------------------------------------------------

def _serialize_project(p: ReelsProject) -> Dict[str, Any]:
    return {
        "id": p.id,
        "name": p.name,
        "status": p.status,
        "total_scenes": p.total_scenes,
        "target_duration": p.target_duration,
        "aspect_ratio": p.aspect_ratio,
        "narrator_gender": p.narrator_gender,
        "narrator_voice_id": p.narrator_voice_id,
        "visual_style": p.visual_style,
        "final_video_path": p.final_video_path,
        "has_script": bool(p.tamil_script),
        "has_storyboard": bool(p.storyboard_json),
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


def _serialize_scene(s: ProjectScene) -> Dict[str, Any]:
    return {
        "id": s.id,
        "scene_id": s.scene_id,
        "scene_number": s.scene_number,
        "narration_tamil": s.narration_tamil,
        "duration_seconds": s.duration_seconds,
        "location": s.location,
        "action": s.action,
        "emotion": s.emotion,
        "camera": s.camera,
        "video_prompt_en": s.video_prompt_en,
        "ambient_sound": s.ambient_sound,
        "has_human": s.has_human,
        "has_animal": s.has_animal,
        "video_clip_path": s.video_clip_path,
        "audio_clip_path": s.audio_clip_path,
        "thumbnail_path": s.thumbnail_path,
        "generation_status": s.generation_status,
        "generation_provider": s.generation_provider,
        "generation_error": s.generation_error,
    }


def _serialize_character(c: ProjectCharacter) -> Dict[str, Any]:
    return {
        "id": c.id,
        "character_id": c.character_id,
        "name_tamil": c.name_tamil,
        "name_en": c.name_en,
        "gender": c.gender,
        "age_group": c.age_group,
        "appearance": c.appearance,
        "clothing": c.clothing,
        "face_reference_path": c.face_reference_path,
        "voice_id": c.voice_id,
    }
