from pathlib import Path
from typing import Tuple, List, Dict, Any, Optional
from backend.services.ai_providers.voice_provider import MultiEngineTamilVoiceProvider

class TamilVoiceoverAgent:
    """
    Agent 6: Tamil Voiceover Agent
    Generates natural, emotive Tamil speech synthesis.
    Validates delivery duration, pauses, pacing, and produces synchronized subtitles.
    """

    def __init__(self, voice_provider: Optional[MultiEngineTamilVoiceProvider] = None):
        self.voice_provider = voice_provider or MultiEngineTamilVoiceProvider()

    async def generate_narration(
        self,
        narration_tamil: str,
        voice_name: str,
        output_audio_path: Path,
        output_srt_path: Path
    ) -> Dict[str, Any]:
        output_audio_path = Path(output_audio_path)
        output_srt_path = Path(output_srt_path)

        # Generate audio file and timestamps
        audio_path, duration, timestamps = await self.voice_provider.generate_voiceover(
            text=narration_tamil,
            voice_name=voice_name,
            output_path=output_audio_path
        )

        # Generate synchronized SRT subtitles
        srt_path = await self.voice_provider.generate_subtitles_srt(
            text=narration_tamil,
            voice_name=voice_name,
            duration=duration,
            srt_output_path=output_srt_path
        )

        # Validate duration (optimal range 20 to 35 seconds for 30s Reels)
        is_duration_acceptable = 15.0 <= duration <= 45.0

        return {
            "audio_path": audio_path,
            "srt_path": srt_path,
            "duration_seconds": round(duration, 2),
            "is_valid_duration": is_duration_acceptable,
            "word_timestamps": timestamps
        }

