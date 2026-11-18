from pathlib import Path
from typing import Tuple, List, Dict, Any, Optional
from backend.services.ai_providers.voice_provider import MultiEngineTamilVoiceProvider
from backend.agents.voice_agent.director import TamilVoiceDirector

class TamilVoiceoverAgent:
    """
    Agent 6: Tamil Voiceover Agent with Integrated Tamil Voice Director.
    Generates natural, emotive Tamil speech synthesis with true word-level synchronization,
    emotive prosody, pause calibration, and broadcast loudness normalization.
    """

    def __init__(
        self,
        voice_provider: Optional[MultiEngineTamilVoiceProvider] = None,
        director: Optional[TamilVoiceDirector] = None
    ):
        self.voice_provider = voice_provider or MultiEngineTamilVoiceProvider()
        self.director = director or TamilVoiceDirector()

    async def generate_narration(
        self,
        narration_tamil: str,
        voice_name: str,
        output_audio_path: Path,
        output_srt_path: Path,
        style: str = "emotional"
    ) -> Dict[str, Any]:
        output_audio_path = Path(output_audio_path)
        output_srt_path = Path(output_srt_path)

        # Generate audio file and timestamps with directed prosody
        audio_path, duration, timestamps = await self.voice_provider.generate_voiceover(
            text=narration_tamil,
            voice_name=voice_name,
            output_path=output_audio_path,
            style=style
        )

        # Generate synchronized SRT subtitles with word-level timing
        srt_path = await self.voice_provider.generate_subtitles_srt(
            text=narration_tamil,
            voice_name=voice_name,
            duration=duration,
            srt_output_path=output_srt_path,
            word_timestamps=timestamps
        )

        # Validate duration (optimal range 15 to 45 seconds for 30s Reels)
        is_duration_acceptable = 15.0 <= duration <= 45.0

        return {
            "audio_path": audio_path,
            "srt_path": srt_path,
            "duration_seconds": round(duration, 2),
            "is_valid_duration": is_duration_acceptable,
            "word_timestamps": timestamps,
            "narration_style": style
        }
