import enum
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Float, ForeignKey, Enum, Index, JSON
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class SeriesStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"

class EpisodeStatus(str, enum.Enum):
    DRAFT = "draft"
    GENERATING = "generating"
    READY_FOR_REVIEW = "ready_for_review"
    APPROVED = "approved"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"

class PublishingStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    CONTAINER_CREATED = "container_created"
    PUBLISHED = "published"
    FAILED = "failed"
    CANCELLED = "cancelled"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)
    role = Column(String(50), default="admin")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class InstagramAccount(Base):
    __tablename__ = "instagram_accounts"
    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(String(100), unique=True, nullable=False)
    username = Column(String(100), nullable=True)
    name = Column(String(150), nullable=True)
    account_type = Column(String(50), default="BUSINESS")
    profile_picture_url = Column(Text, nullable=True)
    is_authorized = Column(Boolean, default=False)
    access_token_encrypted = Column(Text, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    last_verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class APICredential(Base):
    __tablename__ = "api_credentials"
    id = Column(Integer, primary_key=True, index=True)
    provider_name = Column(String(100), unique=True, nullable=False)
    key_ciphertext = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    last_tested_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class StorySource(Base):
    __tablename__ = "story_sources"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    author = Column(String(255), nullable=True)
    source_type = Column(String(100), default="public_domain")
    copyright_status = Column(String(100), default="verified_public_domain")
    source_url = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class StorySeries(Base):
    __tablename__ = "story_series"
    id = Column(Integer, primary_key=True, index=True)
    series_id = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    title_tamil = Column(String(255), nullable=False)
    track = Column(String(20), default="morning", index=True) # "morning" (07:30 AM) or "evening" (07:30 PM)
    category = Column(String(100), default="inspirational")
    author_attribution = Column(String(255), nullable=True)
    copyright_status = Column(String(100), default="original_inspired")
    synopsis = Column(Text, nullable=False)
    full_outline = Column(Text, nullable=False)
    total_estimated_episodes = Column(Integer, default=5)
    published_episode_count = Column(Integer, default=0)
    current_episode_number = Column(Integer, default=1)
    preferred_voice = Column(String(100), default="ta-IN-PallaviNeural")
    status = Column(Enum(SeriesStatus), default=SeriesStatus.ACTIVE)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    characters = relationship("StoryCharacter", back_populates="series", cascade="all, delete-orphan")
    episodes = relationship("StoryEpisode", back_populates="series", cascade="all, delete-orphan")
    memories = relationship("StoryMemory", back_populates="series", cascade="all, delete-orphan")

class InstagramBroadcastPost(Base):
    __tablename__ = "instagram_broadcast_posts"
    id = Column(Integer, primary_key=True, index=True)
    track = Column(String(20), default="morning") # morning or evening
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="SET NULL"), nullable=True)
    message_tamil = Column(Text, nullable=False)
    poll_question = Column(String(255), nullable=True)
    is_posted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class InstagramProfileAudit(Base):
    __tablename__ = "instagram_profile_audits"
    id = Column(Integer, primary_key=True, index=True)
    bio_tamil = Column(Text, nullable=False)
    bio_english = Column(Text, nullable=True)
    profile_picture_url = Column(Text, nullable=True)
    follower_count = Column(Integer, default=0)
    applied_at = Column(DateTime, default=datetime.utcnow)

class StoryCharacter(Base):
    __tablename__ = "story_characters"
    id = Column(Integer, primary_key=True, index=True)
    series_id = Column(Integer, ForeignKey("story_series.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    name_tamil = Column(String(100), nullable=False)
    role = Column(String(100), default="protagonist")
    age = Column(String(50), nullable=True)
    appearance_description = Column(Text, nullable=False)
    clothing_style = Column(Text, nullable=True)
    personality_traits = Column(Text, nullable=True)
    reference_image_path = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    series = relationship("StorySeries", back_populates="characters")

class StoryMemory(Base):
    __tablename__ = "story_memory"
    id = Column(Integer, primary_key=True, index=True)
    series_id = Column(Integer, ForeignKey("story_series.id", ondelete="CASCADE"), nullable=False)
    memory_key = Column(String(100), nullable=False, index=True)
    category = Column(String(100), default="plot_point")
    content = Column(Text, nullable=False)
    episode_origin = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    series = relationship("StorySeries", back_populates="memories")

class StoryEpisode(Base):
    __tablename__ = "story_episodes"
    id = Column(Integer, primary_key=True, index=True)
    series_id = Column(Integer, ForeignKey("story_series.id", ondelete="CASCADE"), nullable=False)
    episode_number = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    title_tamil = Column(String(255), nullable=False)
    opening_hook_tamil = Column(Text, nullable=False)
    narration_tamil = Column(Text, nullable=False)
    narration_word_count = Column(Integer, default=0)
    audio_duration_seconds = Column(Float, default=0.0)
    ending_cliffhanger_tamil = Column(Text, nullable=True)
    next_episode_teaser_tamil = Column(Text, nullable=True)
    status = Column(Enum(EpisodeStatus), default=EpisodeStatus.DRAFT)
    quality_check_passed = Column(Boolean, default=False)
    quality_check_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("idx_series_episode", "series_id", "episode_number", unique=True),
    )

    series = relationship("StorySeries", back_populates="episodes")
    scenes = relationship("EpisodeScene", back_populates="episode", cascade="all, delete-orphan")
    voiceover = relationship("VoiceoverAsset", uselist=False, back_populates="episode", cascade="all, delete-orphan")
    video = relationship("GeneratedVideo", uselist=False, back_populates="episode", cascade="all, delete-orphan")
    caption = relationship("InstagramCaption", uselist=False, back_populates="episode", cascade="all, delete-orphan")
    publishing_job = relationship("PublishingJob", uselist=False, back_populates="episode", cascade="all, delete-orphan")

class EpisodeScene(Base):
    __tablename__ = "episode_scenes"
    id = Column(Integer, primary_key=True, index=True)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="CASCADE"), nullable=False)
    scene_number = Column(Integer, nullable=False)
    time_start = Column(Float, default=0.0)
    time_end = Column(Float, default=0.0)
    visual_prompt = Column(Text, nullable=False)
    visual_description = Column(Text, nullable=True)
    camera_movement = Column(String(100), default="slow_zoom_in")
    dialogue_narration_tamil = Column(Text, nullable=False)
    sound_effects_direction = Column(String(255), nullable=True)
    image_asset_id = Column(Integer, ForeignKey("generated_images.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    episode = relationship("StoryEpisode", back_populates="scenes")
    image = relationship("GeneratedImage")

class GeneratedImage(Base):
    __tablename__ = "generated_images"
    id = Column(Integer, primary_key=True, index=True)
    prompt = Column(Text, nullable=False)
    model_provider = Column(String(100), default="inference_sh")
    file_path = Column(Text, nullable=False)
    aspect_ratio = Column(String(20), default="9:16")
    width = Column(Integer, default=1080)
    height = Column(Integer, default=1920)
    created_at = Column(DateTime, default=datetime.utcnow)

class GeneratedVideo(Base):
    __tablename__ = "generated_videos"
    id = Column(Integer, primary_key=True, index=True)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="CASCADE"), nullable=False)
    file_path = Column(Text, nullable=False)
    duration_seconds = Column(Float, nullable=False)
    resolution = Column(String(50), default="1080x1920")
    aspect_ratio = Column(String(20), default="9:16")
    fps = Column(Integer, default=30)
    file_size_bytes = Column(Integer, nullable=True)
    codec = Column(String(50), default="h264")
    created_at = Column(DateTime, default=datetime.utcnow)

    episode = relationship("StoryEpisode", back_populates="video")

class VoiceoverAsset(Base):
    __tablename__ = "voiceover_assets"
    id = Column(Integer, primary_key=True, index=True)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="CASCADE"), nullable=False)
    voice_name = Column(String(100), default="ta-IN-PallaviNeural")
    gender = Column(String(20), default="female")
    file_path = Column(Text, nullable=False)
    duration_seconds = Column(Float, nullable=False)
    word_timestamps = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    episode = relationship("StoryEpisode", back_populates="voiceover")

class SubtitleAsset(Base):
    __tablename__ = "subtitle_assets"
    id = Column(Integer, primary_key=True, index=True)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="CASCADE"), nullable=False)
    format = Column(String(20), default="srt")
    file_path = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class MusicAsset(Base):
    __tablename__ = "music_assets"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    genre = Column(String(100), default="emotional_cinematic")
    file_path = Column(Text, nullable=False)
    license_type = Column(String(100), default="royalty_free_commercial")
    duration_seconds = Column(Float, default=60.0)
    created_at = Column(DateTime, default=datetime.utcnow)

class InstagramCaption(Base):
    __tablename__ = "instagram_captions"
    id = Column(Integer, primary_key=True, index=True)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="CASCADE"), nullable=False)
    opening_hook = Column(Text, nullable=False)
    body_text = Column(Text, nullable=False)
    engagement_question = Column(Text, nullable=False)
    next_teaser = Column(Text, nullable=True)
    tamil_hashtags = Column(Text, nullable=False)
    english_hashtags = Column(Text, nullable=False)
    cover_image_title = Column(String(255), nullable=True)
    full_caption = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    episode = relationship("StoryEpisode", back_populates="caption")

class HashtagGroup(Base):
    __tablename__ = "hashtag_groups"
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), unique=True, nullable=False)
    tamil_tags = Column(Text, nullable=False)
    english_tags = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class PublishingSchedule(Base):
    __tablename__ = "publishing_schedule"
    id = Column(Integer, primary_key=True, index=True)
    scheduled_time = Column(String(10), default="07:30")
    timezone = Column(String(50), default="Asia/Kolkata")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class PublishingJob(Base):
    __tablename__ = "publishing_jobs"
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(100), unique=True, index=True, nullable=False)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="CASCADE"), nullable=False)
    status = Column(Enum(PublishingStatus), default=PublishingStatus.PENDING)
    scheduled_for = Column(DateTime, nullable=False)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    ig_container_id = Column(String(100), nullable=True)
    ig_media_id = Column(String(100), nullable=True)
    error_message = Column(Text, nullable=True)
    idempotency_key = Column(String(150), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    episode = relationship("StoryEpisode", back_populates="publishing_job")

class InstagramPublishedPost(Base):
    __tablename__ = "instagram_published_posts"
    id = Column(Integer, primary_key=True, index=True)
    media_id = Column(String(100), unique=True, index=True, nullable=False)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="SET NULL"), nullable=True)
    permalink = Column(Text, nullable=True)
    caption = Column(Text, nullable=True)
    published_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)

class InstagramInsight(Base):
    __tablename__ = "instagram_insights"
    id = Column(Integer, primary_key=True, index=True)
    media_id = Column(String(100), ForeignKey("instagram_published_posts.media_id", ondelete="CASCADE"), nullable=False)
    views = Column(Integer, default=0)
    reach = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    saves = Column(Integer, default=0)
    watch_time_seconds = Column(Float, default=0.0)
    recorded_at = Column(DateTime, default=datetime.utcnow)

class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"
    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False)
    action = Column(String(150), nullable=False)
    series_id = Column(Integer, nullable=True)
    episode_id = Column(Integer, nullable=True)
    status = Column(String(50), default="success")
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(100), default="info")
    series_name = Column(String(255), nullable=True)
    episode_number = Column(Integer, nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class SystemSetting(Base):
    __tablename__ = "system_settings"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=False)
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ContentApprovalHistory(Base):
    __tablename__ = "content_approval_history"
    id = Column(Integer, primary_key=True, index=True)
    episode_id = Column(Integer, ForeignKey("story_episodes.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(50), nullable=False) # approved, rejected, edited
    feedback = Column(Text, nullable=True)
    actor = Column(String(100), default="admin")
    created_at = Column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Tamil Realistic Reels Studio models
# ---------------------------------------------------------------------------

class ReelsProject(Base):
    __tablename__ = "reels_projects"
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    tamil_script = Column(Text, nullable=True)
    storyboard_json = Column(JSON, nullable=True)   # Full analyzed storyboard
    status = Column(String(50), default="draft")    # draft/generating/ready/published
    total_scenes = Column(Integer, default=0)
    target_duration = Column(Float, default=30.0)
    aspect_ratio = Column(String(20), default="9:16")
    narrator_gender = Column(String(10), default="male")
    narrator_voice_id = Column(String(100), default="male_deep_cinematic")
    visual_style = Column(String(100), default="documentary")
    final_video_path = Column(Text, nullable=True)
    quality_score = Column(Float, default=0.0)
    quality_report = Column(JSON, nullable=True)
    total_cost_usd = Column(Float, default=0.0)
    editing_plan = Column(JSON, nullable=True)
    caption_style = Column(String(50), default="modern_reels")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    characters = relationship("ProjectCharacter", back_populates="project", cascade="all, delete-orphan")
    scenes = relationship("ProjectScene", back_populates="project", cascade="all, delete-orphan")


class ProjectCharacter(Base):
    __tablename__ = "project_characters"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("reels_projects.id"))
    character_id = Column(String(50))               # e.g. "char_1"
    name_tamil = Column(String(200))
    name_en = Column(String(200))
    gender = Column(String(10))
    age_group = Column(String(20))
    appearance = Column(Text)
    clothing = Column(Text)
    face_reference_path = Column(Text, nullable=True)   # uploaded portrait photo
    voice_id = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("ReelsProject", back_populates="characters")


class ProjectScene(Base):
    __tablename__ = "project_scenes"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("reels_projects.id"))
    scene_id = Column(String(50))
    scene_number = Column(Integer)
    narration_tamil = Column(Text)
    duration_seconds = Column(Float, default=5.0)
    location = Column(String(255))
    action = Column(Text)
    emotion = Column(String(100))
    camera = Column(String(255))
    video_prompt_en = Column(Text)
    ambient_sound = Column(String(255))
    has_human = Column(Boolean, default=False)
    has_animal = Column(Boolean, default=False)
    video_clip_path = Column(Text, nullable=True)
    audio_clip_path = Column(Text, nullable=True)
    thumbnail_path = Column(Text, nullable=True)
    shot_type = Column(String(50), default="medium_shot")
    cost_usd = Column(Float, default=0.0)
    quality_score = Column(Float, default=0.0)
    generation_status = Column(String(50), default="pending")   # pending/generating/done/failed
    generation_provider = Column(String(100), nullable=True)
    generation_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    project = relationship("ReelsProject", back_populates="scenes")

