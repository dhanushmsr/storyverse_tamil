import json
from typing import Dict, Any, Optional
from backend.services.ai_providers.llm_provider import UnifiedLLMProvider

class TamilCreativeStoryWriter:
    """
    Agent 2: Tamil Creative Story Writer
    Crafts compelling, emotionally resonant, natural conversational Tamil stories.
    Develops complete multi-episode story arcs with structured narrative progression.
    """

    def __init__(self, llm: Optional[UnifiedLLMProvider] = None):
        self.llm = llm or UnifiedLLMProvider()

    async def create_story_arc(self, research_data: Dict[str, Any]) -> Dict[str, Any]:
        system_prompt = (
            "You are a Master Tamil Creative Writer and Screenwriter. "
            "Write in natural, conversational, deeply emotional Tamil that connects with ordinary people. "
            "Never use overly archaic literary Tamil; write evocative spoken Tamil that sounds magnificent when heard. "
            "Create a cohesive multi-episode story arc."
        )
        user_prompt = f"""
        Based on this research input: {json.dumps(research_data, ensure_ascii=False)},
        create the complete story arc and episode outline.
        Return a JSON object:
        - series_id (unique slug)
        - title (English title)
        - title_tamil (Tamil title)
        - category
        - synopsis (evocative Tamil synopsis)
        - total_episodes (int)
        - characters: list of objects (name, name_tamil, role, age, appearance, clothing)
        - episodes_plan: list of objects (episode_number, title_tamil, focus)
        """
        response_text = await self.llm.generate_text(user_prompt, system_prompt=system_prompt, json_mode=True)
        try:
            return json.loads(response_text)
        except Exception:
            cleaned = response_text.replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned)

