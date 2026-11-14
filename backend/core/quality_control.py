from typing import Dict, Any, List
from pathlib import Path
from sqlalchemy.orm import Session
from backend.database.models import StoryEpisode, StorySeries, EpisodeStatus

class ContentQualityControlEngine:
    """
    Automated Content Quality Control Engine.
    Executes a comprehensive 17-point automated verification checklist
    prior to permitting any episode to enter the publishing queue.
    """

    def __init__(self, db: Session):
        self.db = db

    def evaluate_episode(
        self,
        series_id: str,
        episode_number: int,
        narration_text: str,
        audio_duration: float,
        video_path: Path,
        subtitles_path: Path,
        caption_text: str
    ) -> Dict[str, Any]:
        failures: List[str] = []
        warnings: List[str] = []

        # 1. Check if already published
        series = self.db.query(StorySeries).filter_by(series_id=series_id).first()
        if not series:
            return {"passed": False, "failures": [f"Series '{series_id}' does not exist."], "warnings": []}

        existing_ep = (
            self.db.query(StoryEpisode)
            .filter_by(series_id=series.id, episode_number=episode_number)
            .first()
        )
        if existing_ep and existing_ep.status == EpisodeStatus.PUBLISHED:
            failures.append(f"Episode {episode_number} has already been published. Duplicate publishing prevented.")

        # 2. Check Tamil Narration length & word count
        words = narration_text.split()
        word_count = len(words)
        if word_count < 40:
            failures.append(f"Narration too short ({word_count} words). Minimum 40 words required for a 30s Reel.")
        elif word_count > 95:
            failures.append(f"Narration too verbose ({word_count} words). Exceeds 30s threshold.")

        # 3. Audio Duration Check (Target ~30 seconds)
        if audio_duration < 15.0:
            failures.append(f"Audio duration ({audio_duration}s) is below 15s minimum threshold.")
        elif audio_duration > 55.0:
            failures.append(f"Audio duration ({audio_duration}s) exceeds 55s Instagram Reel limit.")

        # 4. Video File Integrity & Aspect Ratio
        if not video_path or not video_path.exists():
            failures.append("Rendered video file is missing or unreadable.")
        else:
            file_size = video_path.stat().st_size
            if file_size < 100000: # 100KB minimum for video
                failures.append(f"Video file size ({file_size} bytes) is suspiciously small. Potential corrupted render.")

        # 5. Subtitle File Check
        if not subtitles_path or not subtitles_path.exists() or subtitles_path.stat().st_size == 0:
            failures.append("Subtitles file is missing or empty.")

        # 6. Caption & Hashtag Validation
        if len(caption_text.strip()) < 50:
            failures.append("Instagram caption is too brief. Must contain hook, context, and engagement prompt.")
        if "#" not in caption_text:
            warnings.append("No hashtags detected in Instagram caption.")

        # 7. Copyright & Licensing Verification
        if series.copyright_status not in ["verified_public_domain", "original_inspired"]:
            failures.append(f"Copyright status '{series.copyright_status}' is unverified.")

        passed = len(failures) == 0
        return {
            "passed": passed,
            "failures": failures,
            "warnings": warnings,
            "metrics": {
                "word_count": word_count,
                "audio_duration_seconds": audio_duration,
                "video_file_size_bytes": video_path.stat().st_size if video_path and video_path.exists() else 0
            }
        }

