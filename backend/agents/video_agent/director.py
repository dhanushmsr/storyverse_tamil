"""
Professional Video Director Agent for StoryVerse Tamil.
Analyzes Tamil storytelling scripts and creates human-style cinematic scene-by-scene editing plans.
Determines pacing, camera motion, shot scale, emotional lighting, sound design,
audio bridges (J-cuts, L-cuts), caption timings, and critical dramatic moments.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from backend.services.ai_providers.llm_provider import UnifiedLLMProvider

logger = logging.getLogger(__name__)


class SceneShotPlan(BaseModel):
    scene_number: int
    shot_type: str = "medium_shot"          # wide_establishing, medium_shot, close_up, extreme_close_up, over_the_shoulder
    camera_movement: str = "slow_push_in"    # slow_push_in, slow_pan_right, tracking, handheld_subtle, locked_tripod
    focal_point: str = "character_face"      # character_face, hands_object, environment, reaction
    emotional_tone: str = "dramatic"         # suspense, emotional, inspirational, horror, comedy, nostalgic
    lighting: str = "golden_hour_cinematic"  # golden_hour_cinematic, chiaroscuro_shadows, soft_interior, moody_blue
    environment: str = "village_porch"
    character_appearance: str = ""
    character_action: str = ""
    character_movement: str = "subtle_breathing_expressive"
    dialogue_narration_tamil: str = ""
    target_duration: float = 6.0
    transition_in: str = "cut"               # cut, crossfade, j_cut, l_cut, dip_to_black, flash_impact
    transition_out: str = "cut"
    audio_bridge: str = "none"               # j_cut_audio_lead (audio starts 0.4s early), l_cut_tail, sound_bridge
    sound_effects: List[str] = Field(default_factory=list) # e.g. ["subtle_wind", "distant_temple_bell", "low_drone_hit"]
    ambient_audio: str = "room_tone"
    bgm_dynamics: str = "ducked"             # full, ducked, swell, silence_pause
    caption_highlight_keywords: List[str] = Field(default_factory=list)
    key_visual_moment: str = ""
    visual_prompt_photorealistic: str = ""


class DirectorEditingPlan(BaseModel):
    title_tamil: str
    title_en: str
    genre: str = "emotional_cinematic"
    overall_pacing: str = "deliberate_emotional" # fast_paced_suspense, deliberate_emotional, dynamic_inspirational
    total_scenes: int
    estimated_duration: float
    recommended_bgm_track: str = "emotional_strings"
    sound_design_strategy: str = ""
    scenes: List[SceneShotPlan] = Field(default_factory=list)


class ProfessionalVideoDirector:
    """
    Expert Video Director capability embedded in StoryVerse Tamil.
    Transforms raw Tamil script breakdowns into structured, editable director cuts.
    """

    def __init__(self, llm: Optional[UnifiedLLMProvider] = None):
        self.llm = llm or UnifiedLLMProvider()

    async def create_director_editing_plan(
        self,
        script_data: Dict[str, Any],
        characters: Optional[List[Dict[str, Any]]] = None,
        genre: str = "emotional_cinematic",
        target_total_duration: float = 30.0
    ) -> Dict[str, Any]:
        """
        Creates a complete director's editing plan from the script and character context.
        Uses LLM intelligence when configured, with robust heuristic cinematic reasoning fallback.
        """
        characters = characters or []
        scenes_raw = script_data.get("scenes", [])
        narration_text = script_data.get("narration_tamil", "")
        title_tamil = script_data.get("title_tamil", "தமிழ் கதை")
        title_en = script_data.get("title", "Tamil Story")

        # Determine emotional archetype
        detected_genre = self._detect_genre(genre, narration_text, script_data)

        # Attempt LLM Director Plan
        try:
            plan = await self._generate_llm_director_plan(
                script_data=script_data,
                characters=characters,
                genre=detected_genre,
                target_duration=target_total_duration
            )
            if plan and len(plan.get("scenes", [])) > 0:
                return plan
        except Exception as e:
            logger.warning(f"LLM Director planning encountered an issue: {e}. Utilizing algorithmic cinematic director engine.")

        # Algorithmic Cinematic Director Engine (Guaranteed human-editor quality)
        return self._build_algorithmic_director_plan(
            script_data=script_data,
            characters=characters,
            genre=detected_genre,
            target_duration=target_total_duration
        )

    def _detect_genre(self, given_genre: str, text: str, script_data: Dict[str, Any]) -> str:
        text_lower = text.lower()
        if any(w in text_lower for w in ["பயம்", "மர்மம்", "இருள்", "இரவு", "அதிர்ச்சி", "கொலை"]):
            return "suspense_thriller"
        if any(w in text_lower for w in ["அம்மா", "தாய்", "கண்ணீர்", "தியாகம்", "பாசம்", "நினைவு"]):
            return "emotional_drama"
        if any(w in text_lower for w in ["வெற்றி", "உழைப்பு", "சாதித்தான்", "முயற்சி", "கனவு"]):
            return "inspirational"
        if any(w in text_lower for w in ["மன்னர்", "கோட்டை", "வரலாறு", "சோழர்", "படை"]):
            return "historical_epic"
        return given_genre or "emotional_cinematic"

    async def _generate_llm_director_plan(
        self,
        script_data: Dict[str, Any],
        characters: List[Dict[str, Any]],
        genre: str,
        target_duration: float
    ) -> Optional[Dict[str, Any]]:
        system_prompt = (
            "You are a World-Class Film Editor and Cinematographer directing a 9:16 vertical Tamil storytelling film. "
            "You make intentional editing decisions: J-cuts, cutaways, shot pacing, camera angles, dramatic pauses, "
            "and sound design. Avoid basic slideshows. Return strictly valid JSON."
        )

        char_summary = "\n".join([
            f"- {c.get('name', 'Char')} ({c.get('name_tamil', '')}): {c.get('appearance', '')}, clothing: {c.get('clothing', '')}"
            for c in characters
        ])

        user_prompt = f"""
Analyze this Tamil Episode Script and generate a comprehensive Director's Editing Plan:
Title: {script_data.get('title_tamil')} ({script_data.get('title')})
Genre: {genre}
Target Duration: {target_duration}s
Characters:
{char_summary}

Narration:
{script_data.get('narration_tamil')}

Raw Scenes:
{json.dumps(script_data.get('scenes', []), ensure_ascii=False)}

Generate a structured JSON editing plan with:
- title_tamil (str)
- title_en (str)
- genre (str)
- overall_pacing (str: 'fast_paced_suspense', 'deliberate_emotional', 'dynamic_inspirational')
- estimated_duration (float)
- recommended_bgm_track (str)
- sound_design_strategy (str: describe how silence, ambient, and impacts create tension/emotion)
- scenes: List of scene plans matching the narrative beats:
  - scene_number (int)
  - shot_type ('wide_establishing', 'medium_shot', 'close_up', 'extreme_close_up', 'over_the_shoulder')
  - camera_movement ('slow_push_in', 'slow_pan_right', 'tracking', 'handheld_subtle', 'locked_tripod')
  - focal_point ('character_face', 'hands_object', 'environment', 'reaction')
  - emotional_tone (str)
  - lighting ('golden_hour_cinematic', 'chiaroscuro_shadows', 'soft_interior', 'moody_blue')
  - environment (str)
  - character_appearance (str: exact facial features and clothing to preserve continuity)
  - character_action (str: realistic human body language)
  - character_movement (str: subtle realistic motion description)
  - dialogue_narration_tamil (str)
  - target_duration (float)
  - transition_in ('cut', 'crossfade', 'j_cut', 'dip_to_black')
  - transition_out ('cut', 'crossfade', 'l_cut', 'dip_to_black')
  - audio_bridge ('j_cut_audio_lead', 'l_cut_tail', 'sound_bridge', 'none')
  - sound_effects (list of str: specific cinematic SFX cues)
  - ambient_audio (str: environmental soundscape)
  - bgm_dynamics ('ducked', 'full', 'swell', 'silence_pause')
  - caption_highlight_keywords (list of important Tamil words to highlight in subtitles)
  - key_visual_moment (str)
  - visual_prompt_photorealistic (str: detailed 9:16 vertical photorealistic prompt including 8k resolution, cinematic lighting, shot angle, character details)
"""
        response = await self.llm.generate_text(user_prompt, system_prompt=system_prompt, json_mode=True)
        if not response:
            return None

        # Clean JSON
        cleaned = re.sub(r"```(?:json)?\s*", "", response)
        cleaned = re.sub(r"```", "", cleaned).strip()
        data = json.loads(cleaned)

        # Handle wrapped responses
        if isinstance(data, dict):
            if "plan" in data and isinstance(data["plan"], dict):
                data = data["plan"]
            elif "editing_plan" in data and isinstance(data["editing_plan"], dict):
                data = data["editing_plan"]
            
            data.setdefault("title_tamil", script_data.get("title_tamil", "தமிழ் கதை"))
            data.setdefault("title_en", script_data.get("title", "Tamil Story"))
            data.setdefault("genre", genre)
            data.setdefault("overall_pacing", "fast_paced_suspense")
            data.setdefault("estimated_duration", target_duration)
            data.setdefault("total_scenes", len(data.get("scenes", [])))

        # Validate schema
        validated = DirectorEditingPlan(**data)
        return validated.model_dump()

    def _build_algorithmic_director_plan(
        self,
        script_data: Dict[str, Any],
        characters: List[Dict[str, Any]],
        genre: str,
        target_duration: float
    ) -> Dict[str, Any]:
        """
        Deterministic, highly professional rule-based director engine based on Hollywood
        cinematography principles and Instagram Reels short-form storytelling dynamics.
        """
        scenes_raw = script_data.get("scenes", [])
        if not scenes_raw:
            scenes_raw = [
                {
                    "scene_number": 1,
                    "visual_prompt": "Cinematic establishing shot of the location",
                    "dialogue_narration_tamil": script_data.get("opening_hook_tamil", script_data.get("narration_tamil", "")[:100])
                },
                {
                    "scene_number": 2,
                    "visual_prompt": "Dramatic character interaction",
                    "dialogue_narration_tamil": script_data.get("narration_tamil", "")[100:200]
                },
                {
                    "scene_number": 3,
                    "visual_prompt": "Emotional close up revelation",
                    "dialogue_narration_tamil": script_data.get("ending_cliffhanger_tamil", script_data.get("narration_tamil", "")[200:])
                }
            ]

        num_scenes = len(scenes_raw)
        per_scene_dur = round(max(3.5, target_duration / max(1, num_scenes)), 2)

        # Style presets based on genre
        if genre in ["suspense_thriller", "mystery"]:
            pacing = "fast_paced_suspense"
            bgm = "dark_atmospheric_drone"
            sound_strat = "Sub-bass tension drone, silence before the critical dialogue, punchy low-frequency impact on climax."
            lighting_palettes = ["chiaroscuro_shadows", "moody_blue_moonlight", "harsh_flickering_amber"]
            camera_moves = ["slow_push_in", "handheld_subtle", "locked_tripod"]
            shot_progression = ["wide_establishing", "medium_shot", "extreme_close_up", "reaction"]
            sfx_bank = [["subtle_creak", "night_wind"], ["distant_footsteps", "heartbeat_thud"], ["cinematic_impact_hit", "abrupt_silence"]]
        elif genre in ["emotional_drama", "family_emotions"]:
            pacing = "deliberate_emotional"
            bgm = "poignant_piano_cello"
            sound_strat = "Warm environmental room tone, gentle cello pad, soft acoustic breath between spoken phrases."
            lighting_palettes = ["golden_hour_cinematic", "soft_diffused_morning_window", "warm_interior_lamp"]
            camera_moves = ["slow_push_in", "slow_pan_right", "slow_tilt_down"]
            shot_progression = ["wide_establishing", "medium_shot", "close_up", "close_up"]
            sfx_bank = [["distant_village_birds", "porch_breeze"], ["soft_paper_rustle", "gentle_sigh"], ["warm_wind_chime", "subtle_swell"]]
        elif genre in ["historical_epic", "historical"]:
            pacing = "dynamic_epic"
            bgm = "cinematic_orchestral_drums"
            sound_strat = "Temple bells, bronze horn reverberations, dramatic war drum riser on cliffhanger."
            lighting_palettes = ["majestic_sunrise_gold", "ancient_stone_torchlight", "dusk_battlefield_crimson"]
            camera_moves = ["crane_down", "tracking", "slow_push_in"]
            shot_progression = ["wide_establishing", "medium_shot", "close_up"]
            sfx_bank = [["temple_gong_distant", "palace_ambience"], ["swords_clashing_echo", "horse_hoofbeats"], ["epic_brass_swell", "thunder_rumble"]]
        else: # Inspirational / General
            pacing = "dynamic_inspirational"
            bgm = "uplifting_acoustic_build"
            sound_strat = "Modern urban/rural ambiance, steady melodic acoustic rhythm, soaring string finish."
            lighting_palettes = ["bright_morning_sunlight", "golden_hour_cinematic", "radiant_lens_flare"]
            camera_moves = ["slow_push_in", "slow_pan_right", "tracking"]
            shot_progression = ["medium_shot", "close_up", "wide_establishing"]
            sfx_bank = [["morning_birds", "gentle_breeze"], ["clock_tick_steady", "page_turn"], ["soaring_shimmer", "cinematic_whoosh"]]

        # Extract primary character context
        primary_char = characters[0] if characters else {
            "name": "Karthik",
            "name_tamil": "கார்த்திக்",
            "appearance": "30-year-old South Indian man, expressive eyes, realistic skin texture, modern hairstyle",
            "clothing": "crisp cotton shirt"
        }

        director_scenes: List[SceneShotPlan] = []
        for idx, sc in enumerate(scenes_raw):
            shot_type = shot_progression[idx % len(shot_progression)]
            cam_move = camera_moves[idx % len(camera_moves)]
            lighting = lighting_palettes[idx % len(lighting_palettes)]
            sfx_list = sfx_bank[idx % len(sfx_bank)] if idx < len(sfx_bank) else ["subtle_ambient"]

            narration_tamil = sc.get("dialogue_narration_tamil", sc.get("narration_tamil", ""))
            raw_prompt = sc.get("visual_prompt", sc.get("visual_description", ""))

            # Editing transitions: J-cut on scene 2 to lead audio, crossfade or cut on scene 1
            if idx == 0:
                t_in = "crossfade"
                t_out = "cut"
                bridge = "none"
                bgm_dyn = "ducked"
            elif idx == 1:
                t_in = "j_cut"
                t_out = "cut"
                bridge = "j_cut_audio_lead"
                bgm_dyn = "ducked"
            elif idx == num_scenes - 1:
                t_in = "cut"
                t_out = "dip_to_black"
                bridge = "l_cut_tail"
                bgm_dyn = "silence_pause" if genre == "suspense_thriller" else "swell"
            else:
                t_in = "cut"
                t_out = "cut"
                bridge = "none"
                bgm_dyn = "ducked"

            # Extract highlight keywords for captions
            words = [w.strip(".,!?\"'") for w in narration_tamil.split() if len(w) > 4]
            highlights = words[:3] if words else ["முக்கியமானது"]

            # Construct ultra-detailed photorealistic visual prompt
            char_desc = f"{primary_char.get('appearance')}, wearing {primary_char.get('clothing', '')}"
            visual_prompt = (
                f"9:16 vertical cinematic photograph, {shot_type.replace('_', ' ')}, "
                f"featuring consistent character {primary_char.get('name')}: {char_desc}. "
                f"Scene action: {raw_prompt or 'speaking with emotional expression'}. "
                f"Lighting: {lighting.replace('_', ' ')}, atmospheric depth of field, photorealistic 8k, "
                f"natural skin pores and realistic human eyes, dynamic mobile framing, film grain, Arri Alexa Mini LF aesthetic."
            )

            shot_plan = SceneShotPlan(
                scene_number=idx + 1,
                shot_type=shot_type,
                camera_movement=cam_move,
                focal_point="character_face" if "close" in shot_type else "environment",
                emotional_tone=genre,
                lighting=lighting,
                environment=sc.get("location", "cinematic setting"),
                character_appearance=char_desc,
                character_action=raw_prompt or "authentic character emotion",
                character_movement="lifelike micro-expressions and natural posture",
                dialogue_narration_tamil=narration_tamil,
                target_duration=per_scene_dur,
                transition_in=t_in,
                transition_out=t_out,
                audio_bridge=bridge,
                sound_effects=sfx_list,
                ambient_audio=lighting.split("_")[0] + "_ambience",
                bgm_dynamics=bgm_dyn,
                caption_highlight_keywords=highlights,
                key_visual_moment=f"High emotional impact in scene {idx + 1}",
                visual_prompt_photorealistic=visual_prompt
            )
            director_scenes.append(shot_plan)

        total_est = round(per_scene_dur * len(director_scenes), 2)
        plan = DirectorEditingPlan(
            title_tamil=script_data.get("title_tamil", "தமிழ் கதை"),
            title_en=script_data.get("title", "Tamil Story"),
            genre=genre,
            overall_pacing=pacing,
            total_scenes=len(director_scenes),
            estimated_duration=total_est,
            recommended_bgm_track=bgm,
            sound_design_strategy=sound_strat,
            scenes=director_scenes
        )
        return plan.model_dump()

