import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

# Set path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.core.config import settings
from backend.database.session import init_db
from backend.scheduler.engine import start_scheduler, scheduler
from backend.api.router import router as api_router
from backend.api.studio_router import studio_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database on startup
    init_db()
    # Start persistent scheduler
    start_scheduler()
    yield
    # Shutdown scheduler
    if scheduler.running:
        scheduler.shutdown()

app = FastAPI(
    title="Tamil StoryVerse AI",
    description="Autonomous Tamil Storytelling AI & Instagram Reels Automation Platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount media directory for video/audio streaming and images
media_path = Path("media")
media_path.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory="media"), name="media")

# Mount frontend static
static_path = Path("frontend/static")
static_path.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

# Include API Router
app.include_router(api_router)

# Include Studio Router (Tamil Realistic Reels Studio)
app.include_router(studio_router)

# Serve Dashboard Single Page App
@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    index_file = Path("frontend/templates/index.html")
    if index_file.exists():
        return HTMLResponse(content=index_file.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>Tamil StoryVerse AI Dashboard</h1><p>Frontend template initializing...</p>")

# Serve Tamil Realistic Reels Studio Dashboard
@app.get("/studio", response_class=HTMLResponse)
async def serve_studio():
    studio_file = Path("frontend/templates/studio.html")
    if studio_file.exists():
        return HTMLResponse(content=studio_file.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>Tamil Realistic Reels Studio</h1><p>Studio template initializing...</p>")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.HOST, port=settings.PORT, reload=True)

