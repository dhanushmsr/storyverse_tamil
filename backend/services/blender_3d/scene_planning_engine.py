"""
=============================================================================
StoryVerse Tamil — Scene Planning & Shot Composition Engine
=============================================================================
Converts story scripts into structured, cinematic 3D scene specifications.
Determines:
- 3D Environment (e.g. village_tea_shop)
- Camera angles & motion presets (two_shot, velu_closeup, stella_medium, wide)
- Character positions, rotations, and actions
- Dialogue timing, speakers, and emotional states
- Lighting mood (warm golden hour sunset)
=============================================================================
"""

import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class DialogueLine(BaseModel):
    speaker: str  # "velu" or "stella"
    tamil_text: str
    emotion: str = "neutral"
    gesture: Optional[str] = None
    audio_path: Optional[str] = None
    duration_seconds: float = 4.0


class SceneSpec(BaseModel):
    scene_id: str
    environment: str = "village_tea_shop"
    duration_seconds: float = 7.5
    camera_shot: str = "Cam_TwoShot"  # Cam_TwoShot, Cam_Velu_CloseUp, Cam_Stella_Medium, Cam_Wide_Establishing
    camera_motion: Optional[str] = "slow_dolly_in"
    lighting_preset: str = "golden_hour_sunset"
    characters_present: List[str] = ["velu", "stella"]
    dialogues: List[DialogueLine] = []
    velu_action: str = "ACT_Velu_Idle_Breathe"
    stella_action: str = "ACT_Stella_Float_Bobbing"


class EpisodePlan(BaseModel):
    episode_id: str
    title: str
    target_duration_seconds: float = 30.0
    aspect_ratio: str = "9:16"
    resolution: List[int] = [1080, 1920]
    fps: int = 30
    scenes: List[SceneSpec] = []


class ScenePlanningEngine:
    """
    Translates raw story episodes into production-ready 3D scene plans.
    """

    def plan_day01_pilot(self, raw_story_path: Optional[str] = None) -> EpisodePlan:
        """
        Creates the canonical 4-scene Day 1 pilot episode plan:
        'The Value of Small Savings' (சின்ன சேமிப்பு, பெரிய மாற்றம்).
        """
        # Scene 1: Velu at tea shop holding tea glass, questioning
        s1 = SceneSpec(
            scene_id="scene_01",
            environment="village_tea_shop",
            duration_seconds=7.0,
            camera_shot="Cam_Velu_CloseUp",
            camera_motion="subtle_tracking",
            characters_present=["velu", "stella"],
            velu_action="hold_tea_glass",
            stella_action="float_listening",
            dialogues=[
                DialogueLine(
                    speaker="velu",
                    tamil_text="ஸ்டெல்லா, தினமும் 10 ரூபாய் சேமிச்சா என்ன பெரிய பணக்காரன் ஆகிட முடியுமா?",
                    emotion="doubtful",
                    gesture="puzzled_doubt",
                    duration_seconds=5.8
                )
            ]
        )

        # Scene 2: Stella enters floating, explains math of small savings
        s2 = SceneSpec(
            scene_id="scene_02",
            environment="village_tea_shop",
            duration_seconds=8.0,
            camera_shot="Cam_Stella_Medium",
            camera_motion="gentle_pan",
            characters_present=["velu", "stella"],
            velu_action="listen_tea_sip",
            stella_action="explain_warm",
            dialogues=[
                DialogueLine(
                    speaker="stella",
                    tamil_text="ஏன் முடியாது வேலு! தினமும் 10 ரூபாய் சேமிச்சா, ஒரு வருஷத்துக்கு 3,650 ரூபாய் கிடைக்கும்!",
                    emotion="warm_encouraging",
                    gesture="explain_warm",
                    duration_seconds=6.6
                )
            ]
        )

        # Scene 3: Velu reacts with surprise, shocked comedy question
        s3 = SceneSpec(
            scene_id="scene_03",
            environment="village_tea_shop",
            duration_seconds=7.5,
            camera_shot="Cam_Velu_CloseUp",
            camera_motion="dramatic_push",
            characters_present=["velu", "stella"],
            velu_action="shock_surprise",
            stella_action="float_bobbing",
            dialogues=[
                DialogueLine(
                    speaker="velu",
                    tamil_text="அடடே! சேமிக்கிறதுக்காக சந்தோஷத்தையே விட்டுக்கொடுக்கணுமா?",
                    emotion="shocked_funny",
                    gesture="shock_surprise",
                    duration_seconds=5.2
                )
            ]
        )

        # Scene 4: Two-shot resolution and meaningful closing lesson
        s4 = SceneSpec(
            scene_id="scene_04",
            environment="village_tea_shop",
            duration_seconds=8.5,
            camera_shot="Cam_TwoShot",
            camera_motion="slow_pull_out",
            characters_present=["velu", "stella"],
            velu_action="smile_agree",
            stella_action="glow_conclude",
            dialogues=[
                DialogueLine(
                    speaker="stella",
                    tamil_text="சின்னச் சின்ன சேமிப்புதான் பெரிய மாற்றத்துக்கான ஆரம்பம். மகிழ்ச்சியும் இருக்கணும், சேமிப்பும் இருக்கணும்!",
                    emotion="wise_gentle",
                    gesture="glow_pulse",
                    duration_seconds=6.8
                ),
                DialogueLine(
                    speaker="velu",
                    tamil_text="சரி ஸ்டெல்லா... நாளையிலிருந்து ஒரு டீ மட்டும்!",
                    emotion="amused_resolution",
                    gesture="point_emphasis",
                    duration_seconds=3.2
                )
            ]
        )

        return EpisodePlan(
            episode_id="day01_small_savings",
            title="The Value of Small Savings – சின்ன சேமிப்பு, பெரிய மாற்றம்!",
            target_duration_seconds=31.0,
            aspect_ratio="9:16",
            resolution=[1080, 1920],
            fps=30,
            scenes=[s1, s2, s3, s4]
        )
