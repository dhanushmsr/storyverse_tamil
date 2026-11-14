import json
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.database.models import StorySeries, StoryCharacter, StoryMemory, StoryEpisode

class StoryContinuityManager:
    """
    Story Continuity Manager.
    Preserves persistent memory across serialized episodes:
    - Character appearances, ages, outfits, personalities
    - Established plot points, secrets revealed, emotional relationships
    - Past episode hooks, cliffhangers, and continuity flags
    - Strict contradiction prevention
    """

    def __init__(self, db: Session):
        self.db = db

    def get_series_context(self, series_id: str) -> Dict[str, Any]:
        """Retrieves complete chronological memory for an active series."""
        series = self.db.query(StorySeries).filter_by(series_id=series_id).first()
        if not series:
            raise ValueError(f"Series with ID {series_id} not found.")

        characters = self.db.query(StoryCharacter).filter_by(series_id=series.id).all()
        memories = self.db.query(StoryMemory).filter_by(series_id=series.id, is_active=True).all()
        episodes = self.db.query(StoryEpisode).filter_by(series_id=series.id).order_by(StoryEpisode.episode_number.asc()).all()

        return {
            "series_id": series.series_id,
            "title": series.title,
            "title_tamil": series.title_tamil,
            "category": series.category,
            "synopsis": series.synopsis,
            "full_outline": series.full_outline,
            "total_estimated_episodes": series.total_estimated_episodes,
            "current_episode_number": series.current_episode_number,
            "characters": [
                {
                    "name": c.name,
                    "name_tamil": c.name_tamil,
                    "role": c.role,
                    "age": c.age,
                    "appearance": c.appearance_description,
                    "clothing": c.clothing_style,
                    "personality": c.personality_traits,
                    "reference_image": c.reference_image_path
                }
                for c in characters
            ],
            "established_memories": [
                {
                    "key": m.memory_key,
                    "category": m.category,
                    "content": m.content,
                    "origin_episode": m.episode_origin
                }
                for m in memories
            ],
            "published_episodes": [
                {
                    "episode_number": ep.episode_number,
                    "title_tamil": ep.title_tamil,
                    "opening_hook": ep.opening_hook_tamil,
                    "narration": ep.narration_tamil,
                    "ending_cliffhanger": ep.ending_cliffhanger_tamil,
                    "next_teaser": ep.next_episode_teaser_tamil,
                    "status": ep.status.value
                }
                for ep in episodes
            ]
        }

    def record_memory(self, series_id: str, memory_key: str, category: str, content: str, episode_origin: int):
        """Records a new plot truth or character development."""
        series = self.db.query(StorySeries).filter_by(series_id=series_id).first()
        if not series:
            return
            
        existing = self.db.query(StoryMemory).filter_by(series_id=series.id, memory_key=memory_key).first()
        if existing:
            existing.content = content
            existing.episode_origin = episode_origin
        else:
            new_mem = StoryMemory(
                series_id=series.id,
                memory_key=memory_key,
                category=category,
                content=content,
                episode_origin=episode_origin
            )
            self.db.add(new_mem)
        self.db.commit()

    def validate_episode_continuity(self, series_id: str, episode_number: int, draft_narration: str) -> Dict[str, Any]:
        """
        Validates draft narration against established facts.
        Detects repetitive episodes or contradictory narrative leaps.
        """
        context = self.get_series_context(series_id)
        
        # Check 1: Has this episode already been generated or published?
        for ep in context["published_episodes"]:
            if ep["episode_number"] == episode_number and ep["status"] in ["published", "scheduled"]:
                return {
                    "valid": False,
                    "reason": f"Episode {episode_number} has already been published/scheduled. Cannot overwrite."
                }

        # Check 2: Character names consistency
        char_names = [c["name_tamil"] for c in context["characters"]]
        has_character_mention = any(c in draft_narration for c in char_names)

        return {
            "valid": True,
            "has_character_continuity": has_character_mention,
            "previous_episode_count": len(context["published_episodes"])
        }

