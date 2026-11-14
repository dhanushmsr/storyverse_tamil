import json
from typing import Dict, Any, Optional
from backend.services.ai_providers.llm_provider import UnifiedLLMProvider

class EpisodeScriptGenerator:
    """
    Agent 4: Episode Script Generator
    Translates story arcs into high-retention 30-second Instagram Reel scripts.
    Strictly calibrates spoken Tamil narration (~55-70 words) for natural 30-second delivery.
    Includes scene breakdowns, visual prompts, and cliffhanger hooks.
    """

    def __init__(self, llm: Optional[UnifiedLLMProvider] = None):
        self.llm = llm or UnifiedLLMProvider()

    async def generate_episode_script(
        self,
        series_context: Dict[str, Any],
        episode_number: int
    ) -> Dict[str, Any]:
        system_prompt = (
            "You are an Elite Social Video Scriptwriter specializing in Tamil Instagram Reels. "
            "Write a fast-paced, emotionally gripping 30-second episode. "
            "Target narration word count: 55 to 70 spoken Tamil words. "
            "Include opening viral hook, 3 visual scenes with 9:16 prompts, sound directions, and cliffhanger."
        )
        user_prompt = f"""
        Generate Episode #{episode_number} for series:
        Title: {series_context.get('title_tamil')} ({series_context.get('title')})
        Characters: {json.dumps(series_context.get('characters', []), ensure_ascii=False)}
        Previous Episodes Context: {json.dumps(series_context.get('published_episodes', []), ensure_ascii=False)}
        Established Memories: {json.dumps(series_context.get('established_memories', []), ensure_ascii=False)}

        Return a JSON object:
        - episode_number (int: {episode_number})
        - title (English)
        - title_tamil (Tamil title)
        - opening_hook_tamil (Gripping first sentence in Tamil)
        - narration_tamil (The complete spoken Tamil narration, strictly 55-70 words)
        - word_count (int)
        - ending_cliffhanger_tamil (Cliffhanger ending line)
        - next_episode_teaser_tamil (Teaser for next episode)
        - scenes: List of 3 scenes, each with:
          - scene_number (int)
          - visual_prompt (Detailed 9:16 vertical prompt for image generation, maintaining character look)
          - visual_description (Short description in Tamil)
          - camera_movement (e.g. slow_zoom_in, slow_pan_right)
          - dialogue_narration_tamil (Sentence spoken in this scene)
          - sound_effects (Audio cues)
        - caption: Object with:
          - opening_hook (Tamil)
          - body_text (Tamil)
          - engagement_question (Tamil)
          - next_teaser (Tamil)
          - tamil_hashtags (Tamil tags separated by space)
          - english_hashtags (English tags separated by space)
          - cover_image_title (Tamil short punchy title)
        """
        response_text = await self.llm.generate_text(user_prompt, system_prompt=system_prompt, json_mode=True)
        try:
            return json.loads(response_text)
        except Exception:
            cleaned = response_text.replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned)

