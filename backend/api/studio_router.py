"""
Studio Router – FastAPI endpoints for Tamil Realistic Reels Studio.
Prefix: /api/studio
"""
import asyncio
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database.session import SyncSessionLocal
from backend.database.models import ReelsProject, ProjectCharacter, ProjectScene
from backend.services.ai_providers.multi_voice_engine import MultiVoiceEngine
from backend.services.ai_providers.tamil_script_analyzer import TamilScriptAnalyzer
from backend.services.ai_providers.video_provider_hub import VideoProviderHub
from backend.services.ai_providers.character_manager import CharacterReferenceManager
from backend.agents.video_agent.director import ProfessionalVideoDirector
from backend.core.quality_evaluator import VideoQualityEvaluator
from backend.workers.reels_pipeline import ReelsGenerationPipeline
from backend.services.video_processing.caption_engine import CaptionPreset

studio_router = APIRouter(prefix="/api/studio", tags=["studio"])

MEDIA_ROOT = Path("media")
STUDIO_DIR = MEDIA_ROOT / "studio"
CHAR_REF_DIR = MEDIA_ROOT / "character_references"
CHAR_REF_DIR.mkdir(parents=True, exist_ok=True)

voice_engine = MultiVoiceEngine()
script_analyzer = TamilScriptAnalyzer()
video_hub = VideoProviderHub()
char_manager = CharacterReferenceManager()
director = ProfessionalVideoDirector()
evaluator = VideoQualityEvaluator()
reels_pipeline = ReelsGenerationPipeline()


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
    caption_style: str = "modern_reels"


class VoicePreviewRequest(BaseModel):
    sample_text: str = "வணக்கம். இது ஒரு தமிழ் குரல் முன்னோட்டம்."


class VoiceSynthesizeRequest(BaseModel):
    text: str
    scene_id: Optional[int] = None


class ApproveProjectRequest(BaseModel):
    approved_by: str = "director"
    notes: Optional[str] = None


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
            caption_style=req.caption_style,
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
    """Run TamilScriptAnalyzer & ProfessionalVideoDirector on project's script."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        if not project.tamil_script:
            raise HTTPException(status_code=400, detail="Project has no Tamil script. Set tamil_script first.")

        tamil_text = project.tamil_script
        visual_style = project.visual_style or "emotional_cinematic"
        target_dur = project.target_duration or 30.0

    # 1. Run Storyboard Script Analysis
    storyboard = await script_analyzer.analyze_script_safe(tamil_text)

    # 2. Run Director Editing Plan Creation
    char_list = storyboard.get("characters", [])
    editing_plan = await director.create_director_editing_plan(
        script_data={
            "title": storyboard.get("title_en", "Tamil Reel"),
            "title_tamil": storyboard.get("title", "தமிழ் ரீல்"),
            "narration_tamil": tamil_text,
            "scenes": storyboard.get("scenes", [])
        },
        characters=char_list,
        genre=visual_style,
        target_total_duration=target_dur
    )

    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        project.storyboard_json = storyboard
        project.editing_plan = editing_plan
        project.total_scenes = storyboard.get("total_scenes", 0)
        project.status = "analyzed"

        # Remove old scenes/characters
        session.query(ProjectScene).filter_by(project_id=project_id).delete()
        session.query(ProjectCharacter).filter_by(project_id=project_id).delete()

        # Insert characters with reference portrait generation
        for char in char_list:
            char_id = char.get("id", "char_1")
            gender = char.get("gender", "male")
            ref_path = char_manager.get_reference_image(char_id, gender=gender)

            pc = ProjectCharacter(
                project_id=project_id,
                character_id=char_id,
                name_tamil=char.get("name_tamil", ""),
                name_en=char.get("name_en", ""),
                gender=gender,
                age_group=char.get("age", "middle"),
                appearance=char.get("appearance", ""),
                clothing=char.get("clothing", ""),
                face_reference_path=str(ref_path),
                voice_id=project.narrator_voice_id,
            )
            session.add(pc)

        # Insert scenes mapped to Director shot plan
        plan_scenes = editing_plan.get("scenes", [])
        for idx, scene in enumerate(storyboard.get("scenes", [])):
            shot_type = "medium_shot"
            cam_move = "slow_push_in"
            if idx < len(plan_scenes):
                shot_type = plan_scenes[idx].get("shot_type", "medium_shot")
                cam_move = plan_scenes[idx].get("camera_movement", "slow_push_in")

            ps = ProjectScene(
                project_id=project_id,
                scene_id=scene.get("scene_id", f"scene_{uuid.uuid4().hex[:6]}"),
                scene_number=scene.get("scene_number", idx + 1),
                narration_tamil=scene.get("narration_tamil", ""),
                duration_seconds=scene.get("duration_seconds", 5.0),
                location=scene.get("location", ""),
                action=scene.get("action", ""),
                emotion=scene.get("emotion", ""),
                camera=cam_move,
                shot_type=shot_type,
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
        "editing_plan": editing_plan
    }


@studio_router.post("/projects/{project_id}/generate")
async def generate_all_scenes(project_id: int, background_tasks: BackgroundTasks):
    """Trigger background generation of ALL scene videos + audio with Director Pipeline."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        scenes = session.query(ProjectScene).filter_by(project_id=project_id).all()
        if not scenes:
            raise HTTPException(status_code=400, detail="No scenes found. Run /analyze first.")
        project.status = "generating"
        session.commit()

    background_tasks.add_task(reels_pipeline.run_full_project, project_id)
    return {"success": True, "project_id": project_id, "message": "Generation started with Video Director in background"}


@studio_router.post("/projects/{project_id}/scenes/{scene_db_id}/generate")
@studio_router.post("/projects/{project_id}/scenes/{scene_db_id}/regenerate")
async def regenerate_scene(project_id: int, scene_db_id: int, background_tasks: BackgroundTasks):
    """Regenerate a single scene video without touching others."""
    with SyncSessionLocal() as session:
        scene = session.query(ProjectScene).filter_by(id=scene_db_id, project_id=project_id).first()
        if not scene:
            raise HTTPException(status_code=404, detail="Scene not found")
        scene.generation_status = "pending"
        scene.generation_error = None
        session.commit()
        scene_id_str = scene.scene_id

    background_tasks.add_task(reels_pipeline.regenerate_scene, project_id, scene_id_str)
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
            "quality_score": project.quality_score,
            "total_cost_usd": project.total_cost_usd,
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
                    "cost_usd": s.cost_usd,
                    "quality_score": s.quality_score
                }
                for s in scenes
            ],
        }


@studio_router.post("/projects/{project_id}/characters/{char_id}/upload-reference")
async def upload_character_reference(
    project_id: int,
    char_id: str,
    file: UploadFile = File(...)
):
    """Upload a character portrait reference photo for facial consistency conditioning."""
    dest_path = CHAR_REF_DIR / f"{char_id}.jpg"
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    with SyncSessionLocal() as session:
        char = (
            session.query(ProjectCharacter)
            .filter_by(project_id=project_id, character_id=char_id)
            .first()
        )
        if char:
            char.face_reference_path = str(dest_path)
            session.commit()

    return {"success": True, "character_id": char_id, "reference_path": str(dest_path)}


@studio_router.post("/projects/{project_id}/approve")
def approve_project(project_id: int, req: ApproveProjectRequest):
    """Manually approve the final video before publishing."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        project.status = "approved"
        session.commit()
        return {"success": True, "project_id": project_id, "status": "approved"}


@studio_router.get("/projects/{project_id}/export")
async def export_project(project_id: int, background_tasks: BackgroundTasks):
    """Trigger professional FFmpeg final assembly and quality inspection."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

    project_dir = Path("media/studio_projects") / str(project_id)
    editing_plan = project.editing_plan or {}
    background_tasks.add_task(reels_pipeline._assemble_and_evaluate_reel, project_id, project_dir, editing_plan)
    return {"success": True, "project_id": project_id, "message": "Export and quality evaluation started in background"}


@studio_router.get("/video-providers")
def list_video_providers():
    """Return all supported video generation providers with capabilities and credentials status."""
    return video_hub.list_providers()


@studio_router.get("/voice-providers")
def list_voice_providers():
    """Return all supported Tamil TTS providers with configuration health and voice lists."""
    return voice_engine.list_providers()


@studio_router.get("/visual-styles")
def list_visual_styles():
    """Return cinematic photorealistic visual styles for Indian storytelling."""
    return [
        {
            "id": "cinematic_photorealism",
            "name": "🎬 Cinematic Photorealism",
            "description": "Arri Alexa Mini LF 35mm anamorphic, realistic human skin pores, natural eye highlights, zero cartoon artifacts",
            "best_for": ["drama", "thriller", "short_film"]
        },
        {
            "id": "village_neo_realism",
            "name": "🌾 Tamil Village Neo-Realism",
            "description": "Authentic rural Tamil Nadu: terracotta tile homes, banyan trees, rustic dirt roads, golden morning sunlight",
            "best_for": ["folklore", "inspirational", "village_stories"]
        },
        {
            "id": "heritage_tamil_drama",
            "name": "🏛️ Heritage Chettinad & Temple",
            "description": "Carved teakwood pillars, brass vilakku lamps, Athangudi tiles, sacred temple corridors, warm chiaroscuro",
            "best_for": ["historical", "spiritual", "family_drama"]
        },
        {
            "id": "dark_suspense_thriller",
            "name": "🌑 Dark Suspense & Mystery",
            "description": "Atmospheric moonlight, monsoon rain puddles, solitary village roads, deep shadows, subtle volumetric fog",
            "best_for": ["suspense", "crime", "mystery", "horror"]
        },
        {
            "id": "modern_urban_drama",
            "name": "🏙️ Modern Urban Tamil Nadu",
            "description": "Contemporary Chennai IT parks, glass reflections, neon night streets, sleek modern apartments",
            "best_for": ["tech", "career", "contemporary", "motivational"]
        }
    ]


@studio_router.post("/projects/{project_id}/characters/{char_id}/generate-profile")
def generate_character_profile_endpoint(project_id: int, char_id: str):
    """Generate demographic character profile with consistent portrait."""
    with SyncSessionLocal() as session:
        char = session.query(ProjectCharacter).filter_by(project_id=project_id, character_id=char_id).first()
        if not char:
            raise HTTPException(status_code=404, detail="Character not found")
        
        prof = char_manager.create_character_profile({
            "character_id": char_id,
            "name": char.name_en,
            "name_tamil": char.name_tamil,
            "gender": char.gender,
            "age": char.age_group or "30"
        })

        char.appearance = prof.appearance
        char.clothing = prof.clothing
        char.face_reference_path = prof.reference_image_path
        session.commit()

        return {
            "success": True,
            "profile": prof.model_dump(),
            "reference_url": f"/media/character_references/{char_id}.jpg"
        }


@studio_router.get("/projects/{project_id}/estimate-cost")
def estimate_project_cost(project_id: int, video_provider: str = "local_standard", tts_provider: str = "edge_tts"):
    """Calculate transparent generation cost estimate based on story length and provider selection."""
    with SyncSessionLocal() as session:
        project = session.query(ReelsProject).filter_by(id=project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")

        scenes = session.query(ProjectScene).filter_by(project_id=project_id).all()
        total_sec = sum(s.duration_seconds or 5.0 for s in scenes) or 30.0
        script_chars = len(project.tamil_script or "")

        v_prov = video_hub.get_provider_adapter(video_provider)
        video_cost = v_prov.get_pricing_estimate(total_sec)

        from backend.services.ai_providers.voice_providers import get_tts_provider
        t_prov = get_tts_provider(tts_provider)
        voice_cost = t_prov.get_pricing_estimate(project.tamil_script or "")

        total_cost = round(video_cost + voice_cost, 4)

        return {
            "project_id": project_id,
            "total_duration_seconds": total_sec,
            "script_characters": script_chars,
            "video_provider": video_provider,
            "video_cost_usd": video_cost,
            "voice_provider": tts_provider,
            "voice_cost_usd": voice_cost,
            "estimated_total_usd": total_cost,
            "is_free_local_tier": total_cost == 0.0
        }


@studio_router.get("/caption-presets")
def list_caption_presets():
    """Return available caption styles."""
    return [
        {"id": "modern_reels", "name": "🔥 Modern Reels Pop", "description": "Bold yellow active keyword with pop scale and dark pill box"},
        {"id": "highlight_keyword", "name": "✨ Highlight Amber", "description": "Vibrant amber dramatic keyword highlighting with deep drop shadow"},
        {"id": "cinematic", "name": "🎬 Cinematic Letterbox", "description": "Classic movie font with subtle warm glow"},
        {"id": "emotional_story", "name": "💖 Emotional Story", "description": "Soft warm ivory script with gentle cadence"},
        {"id": "minimal_documentary", "name": "📄 Minimal Documentary", "description": "Crisp sans-serif with semi-transparent black backing bar"}
    ]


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
        "caption_style": getattr(p, "caption_style", "modern_reels"),
        "quality_score": getattr(p, "quality_score", 0.0),
        "quality_report": getattr(p, "quality_report", None),
        "total_cost_usd": getattr(p, "total_cost_usd", 0.0),
        "editing_plan": getattr(p, "editing_plan", None),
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
        "shot_type": getattr(s, "shot_type", "medium_shot"),
        "cost_usd": getattr(s, "cost_usd", 0.0),
        "quality_score": getattr(s, "quality_score", 0.0),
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
