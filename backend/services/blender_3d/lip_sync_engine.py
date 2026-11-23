"""
=============================================================================
StoryVerse Tamil — Tamil Lip-Sync & Viseme Engine
=============================================================================
Maps spoken Tamil phonemes and audio duration to facial shape keys:
- Syllable / phoneme-based viseme curves for Tamil characters
- Shape keys: jaw_open, mouth_pucker, mouth_wide, mouth_closed_tight, mouth_smile
- Organic speech blinks and conversational listening micro-movements
- Zero-cost pure Python animation track generator
=============================================================================
"""

import math
import re
from typing import List, Dict, Any, Tuple


class TamilLipSyncEngine:
    """
    Translates Tamil dialogue lines and audio timing into frame-accurate
    facial shape-key curves (at 30 FPS).
    """

    # Tamil vowel / consonant categories for visemes
    VOWEL_AA = set("அஆஐ")
    VOWEL_OO = set("ஒஓஔஉஊ")
    VOWEL_EE = set("இஈஎஏ")
    CONSONANT_CLOSED = set("ம்பவ்")
    CONSONANT_DENTAL = set("த்த்கட்ர்ல்ன்")

    def __init__(self, fps: int = 30):
        self.fps = fps

    def analyze_tamil_syllables(self, text: str) -> List[str]:
        """
        Tokenizes Tamil unicode text into discrete phonetic syllable units.
        """
        # Remove punctuation
        clean_text = re.sub(r"[^\u0B80-\u0BFF\s]", "", text).strip()
        tokens = clean_text.split()
        syllables = []
        for word in tokens:
            # Group base character + combining vowel signs
            i = 0
            while i < len(word):
                char = word[i]
                if i + 1 < len(word) and '\u0BBE' <= word[i + 1] <= '\u0BCD':
                    # Combining sign attached
                    syllables.append(char + word[i + 1])
                    i += 2
                else:
                    syllables.append(char)
                    i += 1
        return syllables if syllables else ["அ"]

    def syllable_to_viseme(self, syllable: str) -> Tuple[str, float]:
        """
        Maps a Tamil syllable to the dominant facial shape key and target intensity.
        """
        last_char = syllable[-1]
        first_char = syllable[0]

        # Vowel signs
        # ா (aa), ை (ai)
        if last_char in ('\u0BBE', '\u0BC8') or first_char in self.VOWEL_AA:
            return ("jaw_open", 0.85)
        # ோ (oo), ொ (o), ூ (uu), ு (u), ௌ (au)
        elif last_char in ('\u0BCB', '\u0BCA', '\u0BC2', '\u0BC1', '\u0BCC') or first_char in self.VOWEL_OO:
            return ("mouth_pucker", 0.80)
        # ே (ee), ெ (e), ீ (ii), ி (i)
        elif last_char in ('\u0BC7', '\u0BC6', '\u0BC0', '\u0BBF') or first_char in self.VOWEL_EE:
            return ("mouth_wide", 0.75)
        # Pure consonants with pulli (்)
        elif last_char == '\u0BCD':
            if first_char in self.CONSONANT_CLOSED:
                return ("mouth_closed_tight", 0.90)
            return ("jaw_open", 0.30)
        elif first_char in self.CONSONANT_CLOSED:
            return ("mouth_closed_tight", 0.70)
        else:
            return ("jaw_open", 0.55)

    def generate_viseme_keyframes(
        self,
        dialogue_text: str,
        start_time: float,
        duration: float,
        character_id: str = "velu"
    ) -> List[Dict[str, Any]]:
        """
        Generates frame-by-frame shape key values for the duration of the dialogue line.
        """
        syllables = self.analyze_tamil_syllables(dialogue_text)
        num_syllables = max(1, len(syllables))
        syllable_duration = duration / num_syllables

        keyframes = []
        start_frame = int(round(start_time * self.fps))
        total_frames = int(round(duration * self.fps))

        # Rest pose at start
        keyframes.append({
            "frame": start_frame,
            "shape_keys": {
                "jaw_open": 0.0,
                "mouth_pucker": 0.0,
                "mouth_wide": 0.0,
                "mouth_closed_tight": 0.0,
                "mouth_smile": 0.15
            }
        })

        # Distribute syllables across time
        current_time = start_time
        for syl in syllables:
            viseme_name, target_val = self.syllable_to_viseme(syl)
            
            # Midpoint peak of syllable
            peak_time = current_time + (syllable_duration * 0.5)
            peak_frame = int(round(peak_time * self.fps))

            sk_dict = {
                "jaw_open": 0.0,
                "mouth_pucker": 0.0,
                "mouth_wide": 0.0,
                "mouth_closed_tight": 0.0,
                "mouth_smile": 0.15
            }
            sk_dict[viseme_name] = target_val
            keyframes.append({"frame": peak_frame, "shape_keys": sk_dict})

            current_time += syllable_duration

        # Settle to rest at end of utterance
        end_frame = start_frame + total_frames
        keyframes.append({
            "frame": end_frame,
            "shape_keys": {
                "jaw_open": 0.0,
                "mouth_pucker": 0.0,
                "mouth_wide": 0.0,
                "mouth_closed_tight": 0.0,
                "mouth_smile": 0.15
            }
        })

        return keyframes

    def generate_organic_blinks(self, total_duration: float) -> List[Tuple[int, int]]:
        """
        Generates random blink start/end frame pairs (~every 2.8 - 4.2 seconds).
        """
        blinks = []
        current_t = 1.0
        while current_t < total_duration - 0.5:
            blink_frame = int(round(current_t * self.fps))
            blinks.append((blink_frame, blink_frame + 8))
            current_t += 3.2
        return blinks
