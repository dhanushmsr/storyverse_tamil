from typing import Dict, Any, Optional

class InstagramMarketingAgent:
    """
    Agent 8: Instagram Content Marketing Agent
    Crafts high-converting captions, opening hooks, curated Tamil & English hashtags,
    engagement questions, next-part cliffhanger teasers, and cover titles.
    """

    def generate_social_package(
        self,
        episode_data: Dict[str, Any],
        series_title_tamil: str,
        category: str = "inspirational"
    ) -> Dict[str, Any]:
        caption_data = episode_data.get("caption", {})
        ep_num = episode_data.get("episode_number", 1)
        hook = caption_data.get("opening_hook", episode_data.get("opening_hook_tamil", ""))
        body = caption_data.get("body_text", "")
        question = caption_data.get("engagement_question", "இந்தக் கதையைப் பற்றிய உங்கள் கருத்து என்ன? கீழே பதிவிடுங்கள்.")
        teaser = caption_data.get("next_teaser", episode_data.get("next_episode_teaser_tamil", ""))
        
        # Format episode identification
        ep_tag = f"பகுதி {ep_num:02d} | {series_title_tamil}"
        
        tamil_tags = caption_data.get("tamil_hashtags", "#TamilStories #TamilKadhaigal #TamilReels #TamilLifeLessons")
        english_tags = caption_data.get("english_hashtags", "#TamilStory #ReelsIndia #Storytelling #ViralReels")
        
        # Assemble complete official Instagram caption
        full_caption = (
            f"{hook}\n\n"
            f"{body}\n\n"
            f"💬 {question}\n\n"
            f"⏩ {teaser}\n\n"
            f"📌 {ep_tag}\n\n"
            f"❤️ தொடர்ந்து பார்க்க Follow செய்யுங்கள்: @TamilStoryVerse\n\n"
            f"{tamil_tags} {english_tags}"
        )

        return {
            "opening_hook": hook,
            "body_text": body,
            "episode_tag": ep_tag,
            "engagement_question": question,
            "next_teaser": teaser,
            "tamil_hashtags": tamil_tags,
            "english_hashtags": english_tags,
            "cover_image_title": caption_data.get("cover_image_title", f"{series_title_tamil} | பகுதி {ep_num:02d}"),
            "full_caption": full_caption,
            "accessibility_alt_text": f"Instagram Reel showing serialized Tamil storytelling episode {ep_num} of {series_title_tamil} with subtitles and cinematic visuals."
        }

