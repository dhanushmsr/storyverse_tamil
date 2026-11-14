import os
import asyncio
import httpx
from datetime import datetime
from typing import Optional, Dict, Any
from backend.core.config import settings

class TelegramNotificationDispatcher:
    """
    Sends real-time operational alerts directly to the user's Telegram.
    Alerts:
    - Reel published successfully (with Instagram permalink)
    - Episode generation completed (Morning 07:30 AM / Evening 07:30 PM)
    - Publishing failures & retry warnings
    - Emergency stop triggers
    - Instagram token health alerts
    """

    def __init__(self, bot_token: Optional[str] = None, chat_id: Optional[str] = None):
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", settings.TELEGRAM_BOT_TOKEN)
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID", settings.TELEGRAM_CHAT_ID)
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"

    def is_configured(self) -> bool:
        return bool(self.bot_token and self.chat_id and len(self.bot_token) > 10)

    async def send_message(self, text: str, parse_mode: str = "Markdown") -> Dict[str, Any]:
        """Dispatches text notification to configured Telegram chat/channel."""
        if not self.is_configured():
            return {"sent": False, "reason": "Telegram credentials not set in .env"}

        url = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": False
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    return {"sent": True, "result": resp.json()}
                return {"sent": False, "status_code": resp.status_code, "error": resp.text}
            except Exception as e:
                return {"sent": False, "error": str(e)}

    async def notify_publish_success(self, series_title: str, episode_number: int, media_id: str, permalink: str, track: str):
        """Sends instant celebration & verification alert when Reel goes live."""
        track_emoji = "🌅 காலை (Morning)" if track == "morning" else "🌆 மாலை (Evening)"
        msg = (
            f"🎉 *REEL PUBLISHED SUCCESSFULLY!* 🎉\n\n"
            f"📖 *கதை:* {series_title}\n"
            f"📌 *பகுதி:* {episode_number:02d}\n"
            f"🕒 *வெளியீட்டு நேரம்:* {track_emoji}\n"
            f"🆔 *Meta Media ID:* `{media_id}`\n\n"
            f"🔗 [Instagram-ல் உடனே பார்க்கவும்]({permalink})\n\n"
            f"✨ _Tamil StoryVerse AI Autonomous Engine_"
        )
        return await self.send_message(msg)

    async def notify_episode_ready(self, series_title: str, episode_number: int, duration_sec: float, track: str):
        """Alerts when a 30s video is rendered and verified by Quality Control."""
        track_name = "Morning (07:30 AM)" if track == "morning" else "Evening (07:30 PM)"
        msg = (
            f"🎬 *புதிய பகுதி தயாராகிவிட்டது!* (Episode Ready)\n\n"
            f"📖 *கதை:* {series_title}\n"
            f"📌 *பகுதி:* {episode_number:02d}\n"
            f"⏱️ *கால அளவு:* {duration_sec} வினாடிகள் (30s 9:16 vertical)\n"
            f"🎯 *ஸ்லாட்:* {track_name}\n"
            f"✅ *Quality Control:* Passed\n\n"
            f"தொடர்ந்து தானாக Instagram-ல் பதிவேற்றப்படும்!"
        )
        return await self.send_message(msg)

    async def notify_publish_failure(self, series_title: str, episode_number: int, error_message: str, retry_count: int):
        """Sends immediate warning if an Instagram API error occurs."""
        msg = (
            f"⚠️ *REEL PUBLISHING WARNING!* ⚠️\n\n"
            f"📖 *கதை:* {series_title} (பகுதி {episode_number:02d})\n"
            f"❌ *காரணம்:* `{error_message}`\n"
            f"🔄 *முயற்சி:* Retry #{retry_count} scheduled with backoff.\n\n"
            f"⚙️ _Tamil StoryVerse AI Self-Healing Engine_"
        )
        return await self.send_message(msg)

    async def notify_emergency_stop(self, is_active: bool):
        """Alerts when the emergency stop switch is toggled."""
        state = "🚨 *EMERGENCY STOP ACTIVATED* — All publishing paused!" if is_active else "🟢 *EMERGENCY STOP DEACTIVATED* — Automated publishing resumed."
        return await self.send_message(state)

