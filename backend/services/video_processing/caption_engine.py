"""
Professional Caption & Subtitle Engine for StoryVerse Tamil.
Renders viral Instagram Reels / YouTube Shorts style dynamic captions with word-level
synchronization, active word highlighting (karaoke style), safe-zone positioning,
Tamil Unicode typography support, and multiple visual presets.
"""

import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


class CaptionPreset:
    MODERN_REELS = "modern_reels"             # Bold punchy text, active keyword in vivid gold, dark background box
    HIGHLIGHT_KEYWORD = "highlight_keyword"   # Crisp white font, dramatic keywords in vibrant amber, deep drop shadow
    CINEMATIC = "cinematic"                   # Elegant subtle subtitles, gentle glow, classic movie framing
    EMOTIONAL_STORY = "emotional_story"       # Warm ivory text, soft rounded box, poetic storytelling cadence
    MINIMAL_DOC = "minimal_documentary"       # Clean documentary sans-serif, high-contrast semi-transparent strip


class ProfessionalCaptionEngine:
    """
    Renders professional animated and stylized Tamil subtitles using Advanced SubStation Alpha (.ass).
    Ensures safe margin positioning for vertical 9:16 mobile viewports (1080x1920).
    """

    # Mobile safe zones (1080x1920): Keep clear of bottom 280-340px (Instagram description/audio ticker)
    SAFE_MARGIN_BOTTOM = 320
    SAFE_MARGIN_SIDES = 80

    TAMIL_FONTS = "Nirmala UI, Noto Sans Tamil, Latha, Vijaya, Arial Unicode MS, sans-serif"

    STYLE_CONFIGS = {
        CaptionPreset.MODERN_REELS: {
            "fontsize": 40,
            "primary_color": "&H00FFFFFF",     # White (BGR: &HAABBGGRR)
            "highlight_color": "&H0000D7FF",   # Vibrant Gold / Yellow
            "outline_color": "&H000A0A10",     # Dark shadow
            "back_color": "&H80000000",        # 50% semi-transparent black box
            "outline": 3,
            "shadow": 2,
            "bold": 1,
            "alignment": 2,                    # Bottom-center
            "margin_v": 320,
            "border_style": 1
        },
        CaptionPreset.HIGHLIGHT_KEYWORD: {
            "fontsize": 40,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H0024A0F9",   # Vibrant Orange / Amber
            "outline_color": "&H00000000",
            "back_color": "&H00000000",
            "outline": 4,
            "shadow": 3,
            "bold": 1,
            "alignment": 2,
            "margin_v": 320,
            "border_style": 1
        },
        CaptionPreset.CINEMATIC: {
            "fontsize": 34,
            "primary_color": "&H00EEEEEE",
            "highlight_color": "&H0080E0FF",   # Warm peach
            "outline_color": "&H00101010",
            "back_color": "&H00000000",
            "outline": 2,
            "shadow": 1,
            "bold": 0,
            "alignment": 2,
            "margin_v": 300,
            "border_style": 1
        },
        CaptionPreset.EMOTIONAL_STORY: {
            "fontsize": 38,
            "primary_color": "&H00FAF8F5",     # Warm ivory
            "highlight_color": "&H0050B0FF",   # Soft gold
            "outline_color": "&H00151010",
            "back_color": "&H60100808",
            "outline": 2,
            "shadow": 2,
            "bold": 1,
            "alignment": 2,
            "margin_v": 320,
            "border_style": 1
        },
        CaptionPreset.MINIMAL_DOC: {
            "fontsize": 32,
            "primary_color": "&H00FFFFFF",
            "highlight_color": "&H0000E5FF",
            "outline_color": "&H00000000",
            "back_color": "&HA0000000",
            "outline": 0,
            "shadow": 0,
            "bold": 1,
            "alignment": 2,
            "margin_v": 300,
            "border_style": 3                  # Opaque box
        }
    }

    def generate_ass_subtitles(
        self,
        word_timestamps: List[Dict[str, Any]],
        output_path: Path,
        style_preset: str = CaptionPreset.MODERN_REELS,
        video_width: int = 1080,
        video_height: int = 1920,
        highlight_keywords: Optional[List[str]] = None
    ) -> Path:
        """
        Creates an Advanced SubStation Alpha (.ass) file with word-level highlight animation.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        highlight_keywords = [k.lower().strip(".,!?\"'") for k in (highlight_keywords or [])]

        cfg = self.STYLE_CONFIGS.get(style_preset, self.STYLE_CONFIGS[CaptionPreset.MODERN_REELS])

        # Header with exact 1080x1920 layout and Tamil fonts
        ass_content = f"""[Script Info]
Title: StoryVerse Tamil Professional Subtitles
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: {video_width}
PlayResY: {video_height}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{self.TAMIL_FONTS},{cfg['fontsize']},{cfg['primary_color']},{cfg['highlight_color']},{cfg['outline_color']},{cfg['back_color']},{cfg['bold']},0,0,0,100,100,0,0,{cfg['border_style']},{cfg['outline']},{cfg['shadow']},{cfg['alignment']},{self.SAFE_MARGIN_SIDES},{self.SAFE_MARGIN_SIDES},{cfg['margin_v']},1
Style: Highlight,{self.TAMIL_FONTS},{cfg['fontsize'] + 2},{cfg['highlight_color']},{cfg['primary_color']},{cfg['outline_color']},{cfg['back_color']},{cfg['bold']},0,0,0,105,105,0,0,{cfg['border_style']},{cfg['outline'] + 1},{cfg['shadow'] + 1},{cfg['alignment']},{self.SAFE_MARGIN_SIDES},{self.SAFE_MARGIN_SIDES},{cfg['margin_v']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

        def to_ass_time(sec: float) -> str:
            mins, s = divmod(sec, 60)
            hrs, mins = divmod(mins, 60)
            centis = int(round((s - int(s)) * 100))
            if centis >= 100:
                s += 1
                centis = 0
            return f"{int(hrs):01d}:{int(mins):02d}:{int(s):02d}.{centis:02d}"

        # Group words into short punchy Reel chunks (3-5 words each)
        chunk_size = 4
        event_lines = []

        for i in range(0, len(word_timestamps), chunk_size):
            chunk = word_timestamps[i : i + chunk_size]
            if not chunk:
                continue

            chunk_start = chunk[0]["start"]
            chunk_end = max(chunk[-1]["end"], chunk_start + 0.4)

            # For each word in the chunk, create a sub-event where that word is highlighted
            # This generates a dynamic "karaoke pop" effect as each word is spoken!
            for active_idx, active_word_item in enumerate(chunk):
                w_start = active_word_item["start"]
                w_end = min(active_word_item["end"], chunk_end)
                if w_end <= w_start:
                    w_end = w_start + 0.25

                # Build styled line: all words in chunk, but active word in highlight color & larger scale
                styled_words = []
                for w_idx, w_item in enumerate(chunk):
                    w_raw = w_item.get("word", "")
                    clean_w = w_raw.strip(".,!?\"'").lower()
                    is_special_kw = clean_w in highlight_keywords

                    if w_idx == active_idx:
                        # Active speaking word: Golden color + pop animation
                        styled_words.append(r"{\c" + cfg["highlight_color"] + r"\fscx108\fscy108}" + w_raw + r"{\r}")
                    elif is_special_kw:
                        # Special keyword: Amber highlight
                        styled_words.append(r"{\c" + cfg["highlight_color"] + r"}" + w_raw + r"{\r}")
                    else:
                        styled_words.append(w_raw)

                full_line_text = " ".join(styled_words)
                event_lines.append(
                    f"Dialogue: 0,{to_ass_time(w_start)},{to_ass_time(w_end)},Default,,0,0,{cfg['margin_v']},,{full_line_text}"
                )

        ass_content += "\n".join(event_lines) + "\n"

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(ass_content)

        return output_path

    def generate_srt_subtitles(
        self,
        word_timestamps: List[Dict[str, Any]],
        output_path: Path,
        words_per_line: int = 4
    ) -> Path:
        """
        Creates clean, well-formed standard SRT subtitles for external players or fallback rendering.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        def to_srt_time(sec: float) -> str:
            millis = int(round((sec - int(sec)) * 1000))
            if millis >= 1000:
                sec += 1
                millis = 0
            mins, s = divmod(sec, 60)
            hrs, mins = divmod(mins, 60)
            return f"{int(hrs):02d}:{int(mins):02d}:{int(s):02d},{millis:03d}"

        srt_blocks = []
        idx = 1
        for i in range(0, len(word_timestamps), words_per_line):
            chunk = word_timestamps[i : i + words_per_line]
            if not chunk:
                continue
            start_t = chunk[0]["start"]
            end_t = max(chunk[-1]["end"], start_t + 0.35)
            text_line = " ".join(item.get("word", "") for item in chunk)
            if not text_line.strip():
                continue

            srt_blocks.append(
                f"{idx}\n{to_srt_time(start_t)} --> {to_srt_time(end_t)}\n{text_line}\n"
            )
            idx += 1

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(srt_blocks))

        return output_path

