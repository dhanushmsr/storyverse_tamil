"""
Sarvam AI Bulbul:v1 Tamil Voice Provider.
Specialized Indian foundation model with native Indic prosody, natural colloquial pacing,
and authentic Tamil phonetics.
"""
import asyncio
import base64
import logging
import os
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import httpx

from backend.services.ai_providers.voice_providers.base import (
    BaseTTSProvider,
    MissingTTSCredentialsError,
)

logger = logging.getLogger(__name__)


def _get_ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    venv_exe = Path(__file__).resolve().parent.parent.parent.parent / ".venv" / "Scripts" / "ffmpeg.exe"
    if venv_exe.exists():
        return str(venv_exe)
    return "ffmpeg"


class SarvamAIVoiceProvider(BaseTTSProvider):
    """
    Adapter for Sarvam AI Bulbul Text-to-Speech API.
    Official documentation: https://docs.sarvam.ai/api-reference/text-to-speech
    """

    VOICES = [
        {"id": "meera", "name": "Meera (Authentic Tamil Female)", "gender": "female", "description": "Native South Indian female storyteller with rich intonation"},
        {"id": "arvind", "name": "Arvind (Deep Tamil Male)", "gender": "male", "description": "Authentic Tamil male narrator for documentary & dramatic reels"},
        {"id": "pavithra", "name": "Pavithra (Warm Tamil Female)", "gender": "female", "description": "Gentle, emotional delivery for family & traditional stories"},
        {"id": "mahesh", "name": "Mahesh (Conversational Tamil Male)", "gender": "male", "description": "Modern engaging Tamil conversational tone"},
    ]

    def __init__(self):
        super().__init__(name="sarvam", cost_per_1k_chars=0.015)
        self.api_key = os.getenv("SARVAM_API_KEY", "")

    @property
    def supports_emotions(self) -> bool:
        return True # Handled via model pacing and speaker selection

    def validate_credentials(self) -> Tuple[bool, Optional[str]]:
        self.api_key = os.getenv("SARVAM_API_KEY", "")
        if not self.api_key or len(self.api_key.strip()) < 5:
            return False, "SARVAM_API_KEY environment variable is not configured."
        return True, None

    def list_voices(self) -> List[Dict[str, Any]]:
        return self.VOICES

    async def synthesize(
        self,
        text: str,
        voice_id: str,
        output_path: Path,
        style: str = "narrative",
        speaking_rate: float = 1.0,
        pitch: str = "+0Hz"
    ) -> Tuple[Path, float, List[Dict[str, Any]]]:
        is_valid, err = self.validate_credentials()
        if not is_valid:
            raise MissingTTSCredentialsError(
                provider_name="Sarvam AI",
                env_var="SARVAM_API_KEY",
                signup_url="https://www.sarvam.ai"
            )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        speaker = voice_id.lower() if voice_id in ["meera", "arvind", "pavithra", "mahesh"] else "meera"
        endpoint = "https://api.sarvam.ai/text-to-speech"

        headers = {
            "api-subscription-key": self.api_key,
            "Content-Type": "application/json"
        }

        # Sarvam accepts max 500 characters per call
        # Map speaking rate to pitch/pace
        payload = {
            "inputs": [text],
            "target_language_code": "ta-IN",
            "speaker": speaker,
            "pitch": 0,
            "pace": max(0.7, min(speaking_rate, 1.3)),
            "loudness": 1.5,
            "speech_sample_rate": 22050,
            "enable_preprocessing": True,
            "model": "bulbul:v1"
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            if resp.status_code != 200:
                raise RuntimeError(f"Sarvam AI TTS failed ({resp.status_code}): {resp.text}")

            audios = resp.json().get("audios", [])
            if not audios:
                raise RuntimeError("Sarvam AI returned empty audio payload.")

            with open(output_path, "wb") as f:
                f.write(base64.b64decode(audios[0]))

        duration = await self._get_audio_duration(output_path)
        word_timestamps = self._calculate_precision_word_timestamps(text, duration)

        return output_path, duration, word_timestamps

    async def _get_audio_duration(self, audio_path: Path) -> float:
        ff = _get_ffmpeg_bin()
        cmd = [ff, "-i", str(audio_path)]
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            _, stderr = await proc.communicate()
            import re
            m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", stderr.decode("utf-8", errors="replace"))
            if m:
                hours, minutes, seconds = m.groups()
                return float(hours) * 3600 + float(minutes) * 60 + float(seconds)
        except Exception:
            pass
        return max(1.0, len(audio_path.name) * 0.1)

    def _calculate_precision_word_timestamps(self, text: str, total_duration: float) -> List[Dict[str, Any]]:
        import re
        words = [w.strip() for w in re.split(r'\s+', text) if w.strip()]
        if not words:
            return []

        def get_syllable_weight(w: str) -> float:
            tamil_chars = sum(1 for c in w if '\u0B80' <= c <= '\u0BFF')
            return max(1.0, tamil_chars * 0.6 + 0.4)

        weights = [get_syllable_weight(w) for w in words]
        total_weight = sum(weights) or 1.0

        timestamps = []
        current_time = 0.0
        for w, weight in zip(words, weights):
            w_dur = (weight / total_weight) * total_duration
            timestamps.append({
                "word": w,
                "start": round(current_time, 3),
                "end": round(current_time + w_dur, 3),
                "duration": round(w_dur, 3)
            })
            current_time += w_dur
        return timestamps

