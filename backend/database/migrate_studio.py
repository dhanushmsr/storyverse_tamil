"""
Migration script to add and upgrade Tamil Realistic Reels Studio tables
to the existing SQLite database without touching existing tables.
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from backend.database.session import sync_engine
from backend.database.models import Base

def run_migrations():
    Base.metadata.create_all(bind=sync_engine)
    with sync_engine.connect() as conn:
        # Check and add new columns to reels_projects
        try:
            cols = [r[1] for r in conn.exec_driver_sql("PRAGMA table_info(reels_projects)").fetchall()]
            if "quality_score" not in cols:
                conn.exec_driver_sql("ALTER TABLE reels_projects ADD COLUMN quality_score FLOAT DEFAULT 0.0")
            if "quality_report" not in cols:
                conn.exec_driver_sql("ALTER TABLE reels_projects ADD COLUMN quality_report JSON")
            if "total_cost_usd" not in cols:
                conn.exec_driver_sql("ALTER TABLE reels_projects ADD COLUMN total_cost_usd FLOAT DEFAULT 0.0")
            if "editing_plan" not in cols:
                conn.exec_driver_sql("ALTER TABLE reels_projects ADD COLUMN editing_plan JSON")
            if "caption_style" not in cols:
                conn.exec_driver_sql("ALTER TABLE reels_projects ADD COLUMN caption_style VARCHAR(50) DEFAULT 'modern_reels'")
        except Exception as e:
            print(f"Notice reels_projects migration: {e}")

        # Check and add new columns to project_scenes
        try:
            s_cols = [r[1] for r in conn.exec_driver_sql("PRAGMA table_info(project_scenes)").fetchall()]
            if "cost_usd" not in s_cols:
                conn.exec_driver_sql("ALTER TABLE project_scenes ADD COLUMN cost_usd FLOAT DEFAULT 0.0")
            if "quality_score" not in s_cols:
                conn.exec_driver_sql("ALTER TABLE project_scenes ADD COLUMN quality_score FLOAT DEFAULT 0.0")
            if "shot_type" not in s_cols:
                conn.exec_driver_sql("ALTER TABLE project_scenes ADD COLUMN shot_type VARCHAR(50) DEFAULT 'medium_shot'")
        except Exception as e:
            print(f"Notice project_scenes migration: {e}")

        conn.commit()
    print("Studio tables updated and migrated successfully.")

if __name__ == "__main__":
    run_migrations()
