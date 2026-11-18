"""
MultiVoiceEngine – 20 Tamil voice profiles (10 male + 10 female)
using edge-tts with pitch/rate modulation.
"""
import asyncio
import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.services.ai_providers.voice_providers import (
    get_tts_provider,
    VOICE_PROVIDER_REGISTRY,
    MissingTTSCredentialsError,
)


def _get_ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    venv_exe = Path(__file__).resolve().parent.parent.parent.parent / ".venv" / "Scripts" / "ffmpeg.exe"
    if venv_exe.exists():
        return str(venv_exe)
    return "ffmpeg"


# ---------------------------------------------------------------------------
# Voice profile definitions
# ---------------------------------------------------------------------------

VOICE_PROFILES: List[Dict[str, Any]] = [
    # ── MALE ──────────────────────────────────────────────────────────────
    {
        "id": "male_deep_cinematic",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "+0Hz",
        "rate": "+0%",
        "style": "deep_cinematic",
        "description": "Deep, authoritative documentary narrator",
        "best_for": ["documentary", "history", "drama"],
    },
    {
        "id": "male_elder_village",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "-5Hz",
        "rate": "-8%",
        "style": "elder_village",
        "description": "Elder village man — warm, slow and wise",
        "best_for": ["folklore", "moral_stories", "village"],
    },
    {
        "id": "male_young_energetic",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "+3Hz",
        "rate": "+20%",
        "style": "young_energetic",
        "description": "Young, fast-paced, modern male voice",
        "best_for": ["thriller", "action", "motivational"],
    },
    {
        "id": "male_suspense",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "-8Hz",
        "rate": "-5%",
        "style": "suspense",
        "description": "Dark, gravelly thriller storyteller",
        "best_for": ["mystery", "suspense", "horror"],
    },
    {
        "id": "male_motivational",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "+2Hz",
        "rate": "+10%",
        "style": "motivational",
        "description": "Energetic motivational speaker",
        "best_for": ["motivational", "inspirational", "life_lessons"],
    },
    {
        "id": "male_news_anchor",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "+1Hz",
        "rate": "+5%",
        "style": "news_anchor",
        "description": "Crisp, formal news-anchor delivery",
        "best_for": ["factual", "news", "educational"],
    },
    {
        "id": "male_romantic",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "+4Hz",
        "rate": "-5%",
        "style": "romantic",
        "description": "Soft, gentle romantic narrator",
        "best_for": ["love_stories", "poetry", "emotional"],
    },
    {
        "id": "male_philosopher",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "-3Hz",
        "rate": "-12%",
        "style": "philosopher",
        "description": "Contemplative, spiritual philosophical voice",
        "best_for": ["spiritual", "philosophical", "thirukkural"],
    },
    {
        "id": "male_hero_epic",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "-6Hz",
        "rate": "+8%",
        "style": "hero_epic",
        "description": "Booming epic hero narration",
        "best_for": ["tamil_history", "epic", "war"],
    },
    {
        "id": "male_comedy",
        "gender": "male",
        "edge_tts_voice": "ta-IN-ValluvarNeural",
        "pitch": "+6Hz",
        "rate": "+15%",
        "style": "comedy",
        "description": "Light, playful comedic storytelling",
        "best_for": ["comedy", "light_hearted", "family"],
    },
    # ── FEMALE ────────────────────────────────────────────────────────────
    {
        "id": "female_soft_gentle",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+0Hz",
        "rate": "+0%",
        "style": "soft_gentle",
        "description": "Warm, gentle female narrator",
        "best_for": ["family_emotions", "love_stories", "inspirational"],
    },
    {
        "id": "female_young_vibrant",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+3Hz",
        "rate": "+12%",
        "style": "young_vibrant",
        "description": "Young, vibrant modern woman",
        "best_for": ["romantic", "modern", "motivational"],
    },
    {
        "id": "female_elder_wisdom",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "-2Hz",
        "rate": "-10%",
        "style": "elder_wisdom",
        "description": "Elder woman — wise, slow and comforting",
        "best_for": ["folklore", "moral_stories", "grandma_tales"],
    },
    {
        "id": "female_energetic",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+4Hz",
        "rate": "+15%",
        "style": "energetic_female",
        "description": "High-energy, dynamic female presenter",
        "best_for": ["motivational", "thriller", "action"],
    },
    {
        "id": "female_documentary",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "-2Hz",
        "rate": "+3%",
        "style": "documentary_female",
        "description": "Professional documentary narrator",
        "best_for": ["documentary", "factual", "educational"],
    },
    {
        "id": "female_emotional_drama",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+2Hz",
        "rate": "-8%",
        "style": "emotional_drama",
        "description": "Deep, emotionally charged dramatic delivery",
        "best_for": ["drama", "family_emotions", "tragic"],
    },
    {
        "id": "female_spiritual",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+1Hz",
        "rate": "-15%",
        "style": "spiritual",
        "description": "Calm, serene, meditative spiritual narrator",
        "best_for": ["spiritual", "devotional", "meditation"],
    },
    {
        "id": "female_news_anchor",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+0Hz",
        "rate": "+8%",
        "style": "female_news_anchor",
        "description": "Professional, crisp female news anchor",
        "best_for": ["news", "factual", "announcement"],
    },
    {
        "id": "female_romantic_poet",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+5Hz",
        "rate": "-5%",
        "style": "romantic_poet",
        "description": "Melodic, poetic romantic voice",
        "best_for": ["poetry", "love_stories", "songs"],
    },
    {
        "id": "female_storyteller",
        "gender": "female",
        "edge_tts_voice": "ta-IN-PallaviNeural",
        "pitch": "+2Hz",
        "rate": "-3%",
        "style": "storyteller",
        "description": "Engaging, immersive storytelling voice",
        "best_for": ["all", "general", "stories"],
    },
]

_PROFILE_MAP: Dict[str, Dict[str, Any]] = {p["id"]: p for p in VOICE_PROFILES}


class MultiVoiceEngine:
    """
    Tamil voice synthesis engine with 20 voice profiles using edge-tts.
    """

    def list_voices(self) -> List[Dict[str, Any]]:
        """Return all 20 voice profiles with metadata."""
        return VOICE_PROFILES

    def get_voice(self, voice_id: str) -> Optional[Dict[str, Any]]:
        """Look up a voice profile by ID."""
        return _PROFILE_MAP.get(voice_id)

    async def synthesize(
        self,
        text: str,
        voice_id: str,
        output_path: Path,
    ) -> Dict[str, Any]:
        """
        Generate Tamil speech for `text` using voice_id.
        Returns {"audio_path": Path, "duration": float, "voice_id": str}
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        profile = _PROFILE_MAP.get(voice_id)
        if not profile:
            # Fall back to first female voice
            profile = VOICE_PROFILES[10]

        await self._run_edge_tts(text, profile, output_path)

        # Measure duration via ffprobe (best-effort)
        duration = await self._get_audio_duration(output_path)

        return {
            "audio_path": output_path,
            "duration": duration,
            "voice_id": voice_id,
        }

    async def preview_voice(
        self, voice_id: str, sample_text: str, output_path: Path
    ) -> Path:
        """Generate a short ~5-second preview clip."""
        # Trim sample text to roughly 5 seconds (~50 Tamil chars)
        truncated = sample_text[:80] if len(sample_text) > 80 else sample_text
        output_path = Path(output_path)
        result = await self.synthesize(truncated, voice_id, output_path)
        return result["audio_path"]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _run_edge_tts(
        self, text: str, profile: Dict[str, Any], output_path: Path
    ) -> None:
        """Call edge-tts Python API with pitch and rate parameters, with graceful CLI and gTTS fallbacks."""
        import edge_tts
        try:
            communicate = edge_tts.Communicate(
                text,
                profile["edge_tts_voice"],
                pitch=profile.get("pitch", "+0Hz"),
                rate=profile.get("rate", "+0%")
            )
            with open(output_path, "wb") as f:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
            if output_path.exists() and output_path.stat().st_size > 500:
                return
        except Exception:
            pass

        # Subprocess CLI fallback
        try:
            cmd = [
                "edge-tts",
                "--voice", profile["edge_tts_voice"],
                "--pitch", profile["pitch"],
                "--rate", profile["rate"],
                "--text", text,
                "--write-media", str(output_path),
            ]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
            if proc.returncode == 0 and output_path.exists() and output_path.stat().st_size > 500:
                return
        except Exception:
            pass

        # Final fallback: gTTS
        from gtts import gTTS
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: gTTS(text=text, lang="ta").save(str(output_path)))

    def list_providers(self) -> List[Dict[str, Any]]:
        """Return list of supported Tamil TTS providers with metadata and configuration health."""
        providers = []
        for name, cls in VOICE_PROVIDER_REGISTRY.items():
            instance = cls()
            is_valid, err = instance.validate_credentials()
            providers.append({
                "id": name,
                "name": name.replace("_", " ").title(),
                "cost_per_1k_chars": instance.cost_per_1k_chars,
                "supports_emotions": instance.supports_emotions,
                "is_configured": is_valid,
                "status_note": "Configured & Ready" if is_valid else (err or "Missing Credentials"),
                "voices": instance.list_voices()
            })
        return providers

    async def _get_audio_duration(self, audio_path: Path) -> float:
        """Use ffmpeg to get duration accurately; return 5.0 on failure."""
        try:
            cmd = [_get_ffmpeg_bin(), "-i", str(audio_path)]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=15)
            text = stderr.decode("utf-8", errors="ignore")
            match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", text)
            if match:
                hours, mins, secs = match.groups()
                return round(int(hours) * 3600 + int(mins) * 60 + float(secs), 2)
        except Exception:
            pass
        return 5.0
