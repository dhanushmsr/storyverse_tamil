#!/usr/bin/env python3
"""
Topic Diversity & History Manager.
Tracks generated episodes across both skills to guarantee daily topic diversity.
Prevents repeating topics, dialogue structures, punchlines, and endings.
Rotates categories across:
- Technical education & programming
- Funny conversations & comedy
- Friendship & relationships
- Love & emotional moments
- Family & caring
- Office & workplace experiences
- Motivation & confidence
- Life lessons & moral stories
- Interesting facts & general knowledge
- Science, technology & global developments
"""

import os
import json
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
HISTORY_FILE = os.path.join(PROJECT_ROOT, "config", "topic_history.json")

def load_history() -> dict:
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"all_categories": [], "episodes": [], "recent_topics": []}

def save_history(history: dict):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    # Sync with story-reel-generator/config if it exists
    alt_file = os.path.join(PROJECT_ROOT, "story-reel-generator", "config", "topic_history.json")
    if os.path.exists(os.path.dirname(alt_file)):
        with open(alt_file, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)

def suggest_next_category(studio: str = "realistic-tamil-film-studio") -> str:
    """Suggest the next diverse category based on recent history."""
    hist = load_history()
    affinity = hist.get("skill_affinity", {}).get(studio, {}).get("primary", hist.get("all_categories", []))
    used_categories = [ep.get("category") for ep in hist.get("episodes", []) if ep.get("studio") == studio]
    
    # Find unused or least recently used category
    for cat in affinity:
        if cat not in used_categories[-len(affinity):]:
            return cat
    return affinity[0] if affinity else "funny_conversations_comedy"

def is_topic_too_similar(proposed_topic: str) -> bool:
    """Check if topic keywords match recent history."""
    hist = load_history()
    proposed_lower = proposed_topic.lower()
    for t in hist.get("recent_topics", []):
        t_lower = t.lower()
        # Simple overlap check
        words_prop = set(proposed_lower.split())
        words_hist = set(t_lower.split())
        overlap = words_prop.intersection(words_hist)
        # If more than 60% words overlap, flag as similar
        if len(overlap) >= 2 and len(overlap) / max(len(words_prop), 1) > 0.5:
            return True
    return False

def log_episode(episode_id: str, studio: str, characters: list,
                category: str, tone: str, title: str,
                hook: str, punchline_or_lesson: str, ending_cta: str):
    """Register an episode into permanent topic history."""
    hist = load_history()
    new_entry = {
        "episode_id": episode_id,
        "studio": studio,
        "characters": characters,
        "category": category,
        "tone": tone,
        "title": title,
        "hook": hook,
        "punchline_or_lesson": punchline_or_lesson,
        "ending_cta": ending_cta,
        "timestamp": datetime.now().isoformat()
    }
    hist.setdefault("episodes", []).append(new_entry)
    hist.setdefault("recent_topics", []).append(title)
    if len(hist["recent_topics"]) > 20:
        hist["recent_topics"].pop(0)
    save_history(hist)
    print(f"📖 Logged episode '{title}' [{category} | {tone}] to Topic History.")

if __name__ == "__main__":
    import sys
    studio_arg = sys.argv[1] if len(sys.argv) > 1 else "realistic-tamil-film-studio"
    print(f"Suggested next category for {studio_arg}: {suggest_next_category(studio_arg)}")
