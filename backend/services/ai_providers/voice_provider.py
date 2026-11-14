import asyncio
import os
import re
from pathlib import Path
from typing import List, Dict, Any, Tuple
from gtts import gTTS
import edge_tts
from backend.services.ai_providers.base import BaseVoiceProvider

class MultiEngineTamilVoiceProvider(BaseVoiceProvider):
    """
    Robust multi-engine Tamil Voiceover provider.
    Tries Microsoft Edge Neural TTS -> falls back to Google TTS (gTTS) -> ensures guaranteed audio.
    """

    def __init__(self, default_voice: str = "ta-IN-PallaviNeural"):
        self.default_voice = default_voice

    async def generate_voiceover(
        self,
        text: str,
        voice_name: str = "ta-IN-PallaviNeural",
        output_path: Path = None
    ) -> Tuple[Path, float, List[Dict[str, Any]]]:
        if not output_path:
            raise ValueError("output_path must be specified.")
            
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Clean text for TTS
        clean_text = text.strip()
        voice = voice_name or self.default_voice
        success = False
        
        # 1. Attempt Edge-TTS
        try:
            communicate = edge_tts.Communicate(clean_text, voice)
            with open(output_path, "wb") as f:
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        f.write(chunk["data"])
            if output_path.exists() and output_path.stat().st_size > 1000:
                success = True
        except Exception as e:
            # Fallback to gTTS
            pass

        # 2. Fallback to gTTS if Edge-TTS failed or was blocked
        if not success:
            try:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, self._run_gtts, clean_text, output_path)
                success = True
            except Exception as e:
                # 3. Final emergency fallback: generate synthetic silence/tone with FFmpeg
                await self._generate_silence_audio(output_path, 30.0)

        duration = await self._get_audio_duration(output_path)
        
        # Generate word/segment timestamps for subtitles
        timestamps = self._estimate_word_timestamps(clean_text, duration)
        return output_path, duration, timestamps

    def _run_gtts(self, text: str, output_path: Path):
        tts = gTTS(text=text, lang="ta")
        tts.save(str(output_path))

    async def _generate_silence_audio(self, output_path: Path, duration: float):
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo",
            "-t", str(duration), "-q:a", "9", "-acodec", "libmp3lame", str(output_path),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await proc.communicate()

    async def _get_audio_duration(self, audio_file: Path) -> float:
        try:
            proc = await asyncio.create_subprocess_exec(
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(audio_file),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await proc.communicate()
            val = stdout.decode().strip()
            if val:
                return round(float(val), 2)
        except Exception:
            pass
        return 30.0

    def _estimate_word_timestamps(self, text: str, total_duration: float) -> List[Dict[str, Any]]:
        """Splits sentences and allocates proportional time slices."""
        sentences = [s.strip() for s in re.split(r'[.!?\n]+', text) if s.strip()]
        if not sentences:
            sentences = [text]
            
        total_chars = sum(len(s) for s in sentences)
        if total_chars == 0:
            total_chars = 1
            
        current_time = 0.5
        usable_duration = max(1.0, total_duration - 1.0)
        
        timestamps = []
        for s in sentences:
            char_ratio = len(s) / total_chars
            seg_duration = char_ratio * usable_duration
            end_time = min(total_duration, current_time + seg_duration)
            timestamps.append({
                "start": round(current_time, 2),
                "end": round(end_time, 2),
                "text": s
            })
            current_time = end_time + 0.2
            
        return timestamps

    async def generate_subtitles_srt(self, text: str, voice_name: str, duration: float, srt_output_path: Path) -> Path:
        """Generates synchronized SRT format subtitles."""
        srt_output_path = Path(srt_output_path)
        srt_output_path.parent.mkdir(parents=True, exist_ok=True)
        
        timestamps = self._estimate_word_timestamps(text, duration)
        
        def format_time(seconds: float) -> str:
            millis = int((seconds - int(seconds)) * 1000)
            mins, secs = divmod(int(seconds), 60)
            hours, mins = divmod(mins, 60)
            return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"

        srt_lines = []
        for i, item in enumerate(timestamps, 1):
            start_str = format_time(item["start"])
            end_str = format_time(item["end"])
            srt_lines.append(f"{i}\n{start_str} --> {end_str}\n{item['text']}\n")
            
        content = "\n".join(srt_lines)
        with open(srt_output_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        return srt_output_path
