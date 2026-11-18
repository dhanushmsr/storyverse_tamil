import os
import shutil
import yaml
from pathlib import Path
from typing import Any, Dict
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Ensure FFmpeg is available in system PATH
def _ensure_ffmpeg_in_path():
    if not shutil.which("ffmpeg"):
        try:
            import imageio_ffmpeg
            ffmpeg_dir = os.path.dirname(imageio_ffmpeg.get_ffmpeg_exe())
            if os.path.isdir(ffmpeg_dir):
                os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
        except Exception:
            pass
    # Also check .venv/Scripts
    venv_scripts = BASE_DIR / ".venv" / "Scripts"
    if venv_scripts.exists() and str(venv_scripts) not in os.environ.get("PATH", ""):
        os.environ["PATH"] = str(venv_scripts) + os.pathsep + os.environ.get("PATH", "")

_ensure_ffmpeg_in_path()

class Settings(BaseSettings):
    PROJECT_NAME: str = "Tamil StoryVerse AI"
    TIMEZONE: str = "Asia/Kolkata"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./storyverse.db")
    SYNC_DATABASE_URL: str = os.getenv("SYNC_DATABASE_URL", "sqlite:///./storyverse.db")
    PORT: int = int(os.getenv("PORT", 8000))
    HOST: str = os.getenv("HOST", "0.0.0.0")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "storyverse_default_dev_key")

    # API Keys
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    FAL_KEY: str = os.getenv("FAL_KEY", "")

    # Instagram
    INSTAGRAM_APP_ID: str = os.getenv("INSTAGRAM_APP_ID", "")
    INSTAGRAM_APP_SECRET: str = os.getenv("INSTAGRAM_APP_SECRET", "")
    INSTAGRAM_ACCESS_TOKEN: str = os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
    INSTAGRAM_USER_ID: str = os.getenv("INSTAGRAM_USER_ID", "")

    # Notifications
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
    ALERT_EMAIL: str = os.getenv("ALERT_EMAIL", "")

    # Media Paths
    MEDIA_DIR: Path = BASE_DIR / "media"
    
    @classmethod
    def load_yaml_config(cls) -> Dict[str, Any]:
        config_path = BASE_DIR / "config.yaml"
        if config_path.exists():
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

settings = Settings()
yaml_config = Settings.load_yaml_config()

