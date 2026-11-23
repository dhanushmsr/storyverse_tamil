import asyncio
import os
import re
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
try:
    from gtts import gTTS
except ImportError:
    gTTS = None
import edge_tts
from backend.services.ai_providers.base import BaseVoiceProvider
from backend.agents.voice_agent.director import TamilVoiceDirector

class MultiEngineTamilVoiceProvider(BaseVoiceProvider):
    """
    Robust multi-engine Tamil Voiceover provider with integrated Tamil Voice Director.
    Features Edge Neural TTS with WordBoundary timestamp extraction,
    prosody calibration, and EBU R128 loudness normalization.
    """

    def __init__(self, default_voice: str = "ta-IN-PallaviNeural"):
        self.default_voice = default_voice
        self.director = TamilVoiceDirector(default_voice=default_voice)

    async def generate_voiceover(
        self,
        text: str,
        voice_name: str = "ta-IN-PallaviNeural",
        output_path: Path = None,
        style: str = "emotional",
        tts_engine: Optional[str] = None
    ) -> Tuple[Path, float, List[Dict[str, Any]]]:
        if not output_path:
            raise ValueError("output_path must be specified.")
            
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        voice = voice_name or self.default_voice
        
        # Use Tamil Voice Director for professional directed synthesis
        res = await self.director.generate_directed_narration(
            text=text,
            voice_name=voice,
            style_name=style,
            output_path=output_path,
            tts_engine=tts_engine
        )

        return res["audio_path"], res["duration"], res["word_timestamps"]

    async def _generate_silence_audio(self, output_path: Path, duration: float):
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo",
            "-t", str(duration), "-q:a", "9", "-acodec", "libmp3lame", str(output_path),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL
        )
        await proc.communicate()

    async def _get_audio_duration(self, audio_file: Path) -> float:
        return await self.director._get_audio_duration(Path(audio_file))

    async def generate_subtitles_srt(
        self,
        text: str,
        voice_name: str,
        duration: float,
        srt_output_path: Path,
        word_timestamps: Optional[List[Dict[str, Any]]] = None
    ) -> Path:
        """Generates synchronized SRT format subtitles from word timestamps or sentences."""
        srt_output_path = Path(srt_output_path)
        srt_output_path.parent.mkdir(parents=True, exist_ok=True)
        
        def format_time(seconds: float) -> str:
            millis = int(round((seconds - int(seconds)) * 1000))
            if millis >= 1000:
                seconds += 1
                millis = 0
            mins, secs = divmod(int(seconds), 60)
            hours, mins = divmod(mins, 60)
            return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"

        # If word timestamps available, group words into short punchy Reel subtitle chunks (3-5 words each)
        if word_timestamps and len(word_timestamps) > 0:
            srt_lines = []
            chunk_size = 4
            idx = 1
            for i in range(0, len(word_timestamps), chunk_size):
                chunk = word_timestamps[i : i + chunk_size]
                start_t = chunk[0]["start"]
                end_t = chunk[-1]["end"]
                chunk_text = " ".join(item.get("word", "") for item in chunk)
                if not chunk_text.strip():
                    continue
                start_str = format_time(start_t)
                end_str = format_time(max(end_t, start_t + 0.3))
                srt_lines.append(f"{idx}\n{start_str} --> {end_str}\n{chunk_text}\n")
                idx += 1
            content = "\n".join(srt_lines)
        else:
            timestamps = self.director._calculate_precision_word_timestamps(text, duration)
            srt_lines = []
            chunk_size = 4
            idx = 1
            for i in range(0, len(timestamps), chunk_size):
                chunk = timestamps[i : i + chunk_size]
                start_t = chunk[0]["start"]
                end_t = chunk[-1]["end"]
                chunk_text = " ".join(item["word"] for item in chunk)
                start_str = format_time(start_t)
                end_str = format_time(max(end_t, start_t + 0.3))
                srt_lines.append(f"{idx}\n{start_str} --> {end_str}\n{chunk_text}\n")
                idx += 1
            content = "\n".join(srt_lines)

        with open(srt_output_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        return srt_output_path
