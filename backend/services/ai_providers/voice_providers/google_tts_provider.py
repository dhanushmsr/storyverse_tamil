"""
Google Cloud Text-to-Speech Provider.
Neural2 and Wavenet Tamil speech synthesis with pitch, speaking rate, and studio acoustic fidelity.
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


class GoogleCloudTTSProvider(BaseTTSProvider):
    """
    Adapter for Google Cloud Text-to-Speech REST API.
    Official documentation: https://cloud.google.com/text-to-speech/docs/reference/rest
    """

    VOICES = [
        {"id": "ta-IN-Neural2-A", "name": "Google Neural2 A (Female)", "gender": "female", "description": "Crisp modern female neural narrator"},
        {"id": "ta-IN-Neural2-B", "name": "Google Neural2 B (Male)", "gender": "male", "description": "Natural authentic male voice"},
        {"id": "ta-IN-Wavenet-A", "name": "Google Wavenet A (Female)", "gender": "female", "description": "Warm expressive female voice"},
        {"id": "ta-IN-Wavenet-B", "name": "Google Wavenet B (Male)", "gender": "male", "description": "Classic clear male narrator"},
    ]

    def __init__(self):
        super().__init__(name="google_tts", cost_per_1k_chars=0.016)
        self.api_key = os.getenv("GOOGLE_TTS_API_KEY", "")

    @property
    def supports_emotions(self) -> bool:
        return True # Via speakingRate and pitch modulation

    def validate_credentials(self) -> Tuple[bool, Optional[str]]:
        self.api_key = os.getenv("GOOGLE_TTS_API_KEY", "")
        if not self.api_key or len(self.api_key.strip()) < 5:
            return False, "GOOGLE_TTS_API_KEY environment variable is not configured."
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
                provider_name="Google Cloud TTS",
                env_var="GOOGLE_TTS_API_KEY",
                signup_url="https://cloud.google.com/text-to-speech"
            )

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        voice_name = voice_id if voice_id.startswith("ta-IN-") else "ta-IN-Neural2-A"
        gender = "FEMALE" if "-A" in voice_name or "-C" in voice_name else "MALE"

        # Parse pitch semitones from "+0Hz" or semitones
        pitch_semitones = 0.0
        if "Hz" in pitch:
            try:
                hz = float(pitch.replace("Hz", "").replace("+", ""))
                pitch_semitones = hz * 0.5
            except Exception:
                pitch_semitones = 0.0

        endpoint = f"https://texttospeech.googleapis.com/v1/text:synthesize?key={self.api_key}"

        payload = {
            "input": {"text": text},
            "voice": {
                "languageCode": "ta-IN",
                "name": voice_name,
                "ssmlGender": gender
            },
            "audioConfig": {
                "audioEncoding": "MP3",
                "speakingRate": max(0.25, min(speaking_rate, 2.0)),
                "pitch": max(-20.0, min(pitch_semitones, 20.0)),
                "sampleRateHertz": 44100
            }
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(endpoint, json=payload)
            if resp.status_code != 200:
                raise RuntimeError(f"Google Cloud TTS failed ({resp.status_code}): {resp.text}")

            audio_content = resp.json().get("audioContent", "")
            with open(output_path, "wb") as f:
                f.write(base64.b64decode(audio_content))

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

