"""
Migration script to add Tamil Realistic Reels Studio tables
to the existing SQLite database without touching existing tables.
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from backend.database.session import sync_engine
from backend.database.models import Base

Base.metadata.create_all(bind=sync_engine)
print("Studio tables created (reels_projects, project_characters, project_scenes).")
