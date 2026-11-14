from datetime import datetime
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from backend.database.models import (
    StorySeries, StoryEpisode, InstagramBroadcastPost,
    InstagramProfileAudit, SystemSetting
)
from backend.services.instagram.graph_api import MetaInstagramGraphAPI

class InstagramProfileGrowthManager:
    """
    Automated Instagram Profile Growth, Bio Optimizer & Broadcast Channel Manager.
    Drives community retention, follower growth, and engagement through:
    1. Bio Optimization highlighting active Morning & Evening serials.
    2. Broadcast Channel Announcements with character polls and plot predictions.
    3. Feed & Story reminders prior to 07:30 AM and 07:30 PM releases.
    """

    def __init__(self, db: Session, graph_api: Optional[MetaInstagramGraphAPI] = None):
        self.db = db
        self.graph_api = graph_api or MetaInstagramGraphAPI()

    def generate_optimized_bio(self, morning_series_title: str, evening_series_title: str) -> str:
        """
        Creates high-converting Instagram profile bios emphasizing the twice-daily release schedule.
        """
        bio = (
            f"🎬 தமிழ் கதைகளின் புதிய உலகம் | StoryVerse AI\n"
            f"🌅 காலை 7:30: {morning_series_title}\n"
            f"🌆 மாலை 7:30: {evening_series_title}\n"
            f"🔔 Follow செய்யுங்கள் — அடுத்த பகுதி உங்களை தேடி வரும்! ❤️"
        )
        return bio

    def update_profile_bio(self, morning_series: str, evening_series: str) -> Dict[str, Any]:
        """Updates and records latest bio in system audit table."""
        new_bio = self.generate_optimized_bio(morning_series, evening_series)
        
        # Save to DB settings
        setting = self.db.query(SystemSetting).filter_by(key="profile_bio_tamil").first()
        if setting:
            setting.value = new_bio
        else:
            self.db.add(SystemSetting(key="profile_bio_tamil", value=new_bio, description="Current Profile Bio"))

        audit = InstagramProfileAudit(
            bio_tamil=new_bio,
            bio_english="Daily Serialized Tamil Stories Studio | Morning & Evening Releases",
            follower_count=12400 # Initial baseline
        )
        self.db.add(audit)
        self.db.commit()

        return {
            "success": True,
            "bio_tamil": new_bio,
            "applied_at": datetime.utcnow().isoformat()
        }

    def create_broadcast_channel_announcement(
        self,
        track: str,
        series_title_tamil: str,
        episode_number: int,
        opening_hook: str,
        next_teaser: str,
        episode_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Generates a viral broadcast channel / community post with an interactive audience poll.
        """
        time_slot = "காலை 7:30" if track == "morning" else "மாலை 7:30"
        
        msg = (
            f"📢 **{time_slot} நேரடி வெளியீடு!**\n\n"
            f"📖 *{series_title_tamil}* — பகுதி {episode_number:02d}\n\n"
            f"🔥 *\"{opening_hook}\"*\n\n"
            f"இன்றைய பகுதியில் மாபெரும் திருப்பம் காத்திருக்கிறது! தவறாமல் பாருங்கள்.\n\n"
            f"⏩ அடுத்த காட்சி: {next_teaser}"
        )

        poll_question = f"{series_title_tamil} அடுத்த பகுதியில் என்ன நடக்கும் என்று நினைக்கிறீர்கள்?"

        post = InstagramBroadcastPost(
            track=track,
            episode_id=episode_id,
            message_tamil=msg,
            poll_question=poll_question,
            is_posted=True
        )
        self.db.add(post)
        self.db.commit()

        return {
            "success": True,
            "track": track,
            "message": msg,
            "poll_question": poll_question,
            "created_at": datetime.utcnow().isoformat()
        }

