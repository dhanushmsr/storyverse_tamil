import json
from typing import Dict, Any, Optional
from backend.services.ai_providers.llm_provider import UnifiedLLMProvider

class TamilStoryResearchAgent:
    """
    Agent 1: Tamil Story Research Agent
    Researches culturally rich, emotionally moving stories from public-domain Tamil literature,
    folklore, and universal moral stories. Verifies author attribution and copyright compliance.
    """

    def __init__(self, llm: Optional[UnifiedLLMProvider] = None):
        self.llm = llm or UnifiedLLMProvider()

    async def research_story(self, theme_or_prompt: str, category: str = "inspirational") -> Dict[str, Any]:
        system_prompt = (
            "You are a Senior Tamil Literature & Folklore Researcher. "
            "Identify an emotionally powerful, culturally authentic story suitable for serialization. "
            "Verify historical truth vs legend, ensure zero copyright infringement, and output clean JSON."
        )
        user_prompt = f"""
        Research a meaningful serialized Tamil story with category '{category}' based on or inspired by: '{theme_or_prompt}'.
        Return a JSON object with:
        - title (English title)
        - title_tamil (Tamil title)
        - original_author (Author or 'Traditional Folklore / Moral Lore')
        - source_status ('verified_public_domain' or 'original_inspired')
        - category (e.g. inspirational, folklore, history, mystery)
        - core_message (Tamil moral / emotional core)
        - target_audience (e.g. students, young professionals, parents)
        - emotional_appeal (e.g. empathy, redemption, courage)
        - suggested_episodes (integer between 3 and 10)
        - character_prototypes (list of key characters with name, name_tamil, role, appearance, personality)
        """
        response_text = await self.llm.generate_text(user_prompt, system_prompt=system_prompt, json_mode=True)
        try:
            return json.loads(response_text)
        except Exception:
            # Fallback parser if markdown wrapping
            cleaned = response_text.replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned)

