"""
TamilScriptAnalyzer – Uses Gemini Flash to analyze Tamil narration
and extract structured scene data as JSON.
"""
import json
import os
import re
from typing import Any, Dict

import httpx
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-1.5-flash:generateContent"
)

SYSTEM_PROMPT = """You are a Tamil storytelling AI. Analyze the following Tamil narration and extract structured scene data.
Return ONLY valid JSON with this exact structure:
{
  "title": "Story title in Tamil",
  "title_en": "Story title in English",
  "total_scenes": N,
  "characters": [
    {"id": "char_1", "name_tamil": "...", "name_en": "...", "gender": "male/female", "age": "young/middle/elder", "appearance": "...", "clothing": "..."}
  ],
  "animals": [
    {"id": "animal_1", "species": "lion/tiger/elephant/etc", "count": 1, "behavior": "walking/hunting/grazing/etc"}
  ],
  "scenes": [
    {
      "scene_id": "scene_01",
      "scene_number": 1,
      "narration_tamil": "exact Tamil text for this scene",
      "duration_seconds": 5,
      "character_ids": ["char_1"],
      "animal_ids": [],
      "location": "dense forest/village/city/etc",
      "action": "main action description",
      "emotion": "peaceful/dramatic/suspense/etc",
      "camera": "wide cinematic shot/close-up/tracking shot/drone/etc",
      "lighting": "golden hour/night/dramatic shadows/etc",
      "video_prompt_en": "Photorealistic BBC documentary style: [detailed English prompt for video generation]",
      "ambient_sound": "forest birds/rain/crowd/ocean waves/etc",
      "has_human": true,
      "has_animal": false,
      "primary_character_id": "char_1",
      "primary_animal_id": null
    }
  ]
}

Be very detailed in video_prompt_en - include camera angle, lighting, characters/animals, action, environment, style.
Do NOT include any markdown, code fences, or explanatory text. Output ONLY the JSON object."""


def _extract_json(text: str) -> str:
    """Strip markdown code fences and extract bare JSON."""
    # Remove ```json ... ``` or ``` ... ```
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text)
    # Find first { ... }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        return text[start : end + 1]
    return text.strip()


class TamilScriptAnalyzer:
    """
    Analyzes Tamil script/narration using Gemini Flash and returns
    a structured storyboard with scene-level video generation metadata.
    """

    def __init__(self) -> None:
        self.gemini_key = GEMINI_API_KEY

    async def analyze_script(self, tamil_text: str) -> Dict[str, Any]:
        """
        Call Gemini Flash with the Tamil narration text.
        Returns parsed storyboard JSON dict.
        """
        if not self.gemini_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. "
                "Add it to your .env file: GEMINI_API_KEY=your_key"
            )

        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": f"{SYSTEM_PROMPT}\n\n---\n\nTamil Narration:\n{tamil_text}"
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 8192,
                "topP": 0.9,
            },
        }

        url = f"{GEMINI_ENDPOINT}?key={self.gemini_key}"

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()

        data = response.json()

        # Extract the text from the response
        try:
            raw_text = (
                data["candidates"][0]["content"]["parts"][0]["text"]
            )
        except (KeyError, IndexError) as exc:
            raise ValueError(f"Unexpected Gemini API response structure: {data}") from exc

        clean_json = _extract_json(raw_text)

        try:
            parsed = json.loads(clean_json)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Gemini returned invalid JSON. Raw output:\n{raw_text}\n\nError: {exc}"
            ) from exc

        # Normalize – ensure required top-level keys exist
        parsed.setdefault("title", "Tamil Story")
        parsed.setdefault("title_en", "Tamil Story")
        parsed.setdefault("total_scenes", len(parsed.get("scenes", [])))
        parsed.setdefault("characters", [])
        parsed.setdefault("animals", [])
        parsed.setdefault("scenes", [])

        return parsed

    async def analyze_script_safe(self, tamil_text: str) -> Dict[str, Any]:
        """
        Like analyze_script but returns a minimal fallback structure on error.
        """
        try:
            return await self.analyze_script(tamil_text)
        except Exception as exc:
            return {
                "title": "Tamil Story",
                "title_en": "Tamil Story",
                "total_scenes": 1,
                "characters": [],
                "animals": [],
                "scenes": [
                    {
                        "scene_id": "scene_01",
                        "scene_number": 1,
                        "narration_tamil": tamil_text[:500],
                        "duration_seconds": 5,
                        "character_ids": [],
                        "animal_ids": [],
                        "location": "unknown",
                        "action": "narration",
                        "emotion": "neutral",
                        "camera": "wide cinematic shot",
                        "lighting": "natural daylight",
                        "video_prompt_en": (
                            "Photorealistic BBC documentary style: "
                            "Tamil storytelling scene with warm golden light."
                        ),
                        "ambient_sound": "gentle background music",
                        "has_human": False,
                        "has_animal": False,
                        "primary_character_id": None,
                        "primary_animal_id": None,
                    }
                ],
                "_analysis_error": str(exc),
            }
