# ௐ Tamil StoryVerse AI

> **Autonomous Tamil Storytelling AI & Instagram Reels Publishing Platform**

Tamil StoryVerse AI is a production-ready, autonomous multi-agent platform that discovers, writes, voices, renders, and publishes serialized 30-second Tamil storytelling Reels to Instagram using the official Meta Graph API.

---

## 🌟 Key Capabilities

1. **Multi-Episode Narrative Continuity**:
   - Maintains persistent episodic memory of character names, ages, appearances, clothing, secrets revealed, and emotional arcs.
   - Prevents contradictory plot points or duplicate publishing across days.
2. **Authentic Conversational Tamil Storytelling**:
   - Crafts natural, emotional, spoken Tamil tailored for high mobile viewer retention (~55–70 spoken words per 30-second episode).
   - Generates opening viral hooks, scene-by-scene scripts, and suspenseful ending cliffhangers.
3. **9:16 Vertical Video Production Pipeline**:
   - Generates cinematic 1080×1920 scene visuals with persistent character features.
   - Produces natural Tamil neural voiceover (`ta-IN-PallaviNeural` and `ta-IN-ValluvarNeural`).
   - Assembles videos using FFmpeg with Ken-Burns pan/zoom motion, audio ducking (-18dB BGM), and burned Tamil subtitles.
4. **Dedicated Official Meta Instagram Graph API MCP Server**:
   - 13 official tools supporting Reel container creation, status polling, publishing, insights, and idempotency guarantees.
5. **Persistent Scheduling Engine (APScheduler + SQLAlchemy JobStore)**:
   - Operates 24/7 independently of any open IDE or browser.
   - Preserves scheduled jobs across server reboots.
   - Configurable timezone (`Asia/Kolkata`) and daily publication slots.
6. **Modern Web Dashboard**:
   - Responsive dark-theme interface with Dashboard Stats, Story Library, Episode Studio with 9:16 video player, Publishing Queue, Analytics, and Settings.
   - Global **Emergency Stop** switch.

---

## 🏛️ System Architecture

```text
tamil-storyverse-ai/
│
├── frontend/
│   ├── templates/index.html       # Web Dashboard Single-Page Application
│   └── static/                    # CSS, JS, Assets
│
├── backend/
│   ├── main.py                    # FastAPI application & server lifecycle
│   ├── api/router.py              # REST API endpoints for dashboard & studio
│   ├── core/                      # Config, settings, and 17-point Quality Control engine
│   ├── database/                  # SQLAlchemy models (24 tables) & session management
│   ├── scheduler/engine.py        # APScheduler persistent engine with SQLAlchemy JobStore
│   ├── workers/pipeline_runner.py # Autonomous daily pipeline runner
│   ├── services/
│   │   ├── ai_providers/          # Unified LLM, Image, Voice, Audio adapters
│   │   ├── instagram/graph_api.py # Official Meta Graph API v21.0 client
│   │   └── video_processing/      # FFmpeg 9:16 Reel compositor
│   └── agents/
│       ├── research_agent/        # Agent 1: Story Research & Public Domain verification
│       ├── tamil_writer_agent/    # Agent 2: Creative Tamil Story Arc Writer
│       ├── continuity_agent/      # Agent 3: Story Continuity & Persistent Memory Manager
│       ├── script_agent/          # Agent 4: 30s Reel Episode Script Generator
│       ├── visual_agent/          # Agent 5: Cinematic Visual Generation Agent
│       ├── voice_agent/           # Agent 6: Tamil Voiceover & Subtitles Agent
│       ├── video_agent/           # Agent 7: Video Production & FFmpeg Agent
│       ├── marketing_agent/       # Agent 8: Instagram Marketing Agent
│       └── analytics_agent/       # Agent 10: Audience Analytics & Insights Agent
│
├── mcp-server/
│   └── instagram_mcp/server.py    # Agent 9: Dedicated Instagram MCP Server (13 tools)
│
├── media/                         # Media store for reels, voiceovers, images, subtitles
├── prompts/                       # Master system prompts and storytelling guidelines
├── tests/test_acceptance.py       # Full 20-scenario automated test suite
├── docker/Dockerfile              # Container build with FFmpeg and Tamil fonts
├── docker-compose.yml             # Docker compose deployment
├── config.yaml                    # System configuration template
├── .env.example                   # Environment variable template
└── requirements.txt               # Python dependencies
```

---

## 🚀 Quick Start Guide

### 1. Requirements
- Python 3.11+
- FFmpeg 6.0+ (Installed on PATH)

### 2. Installation
```powershell
# Clone workspace and install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
```

### 3. Initialize Database
```powershell
python -m backend.database.session
```

### 4. Run the Web Dashboard & API
```powershell
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
Open [http://localhost:8000](http://localhost:8000) in your browser.

---

## 🤖 Running the Instagram MCP Server

The custom MCP server can be inspected or run via:
```powershell
python -m mcp_server.instagram_mcp.server
```

### Registered MCP Tools (13 Tools):
| Tool Name | Description |
|-----------|-------------|
| `instagram_get_account` | Retrieves connected Instagram Professional account details. |
| `instagram_check_permissions` | Verifies Meta permissions (`instagram_content_publish`, etc.). |
| `instagram_upload_media` | Creates a Reels media container on Meta Graph API. |
| `instagram_check_media_status` | Polls video container encoding status (`FINISHED`, `IN_PROGRESS`). |
| `instagram_publish_reel` | Triggers immediate publishing of finished container. |
| `instagram_get_media_details` | Retrieves published Reel details and permalink. |
| `instagram_get_insights` | Retrieves views, reach, saves, shares, and watch time. |
| `instagram_get_publishing_history`| Retrieves previous publishing audit history from database. |
| `instagram_schedule_reel` | Adds an approved episode to the persistent publishing queue. |
| `instagram_cancel_scheduled_reel` | Cancels an unpublished scheduled Reel job. |
| `instagram_retry_failed_publish` | Resets an eligible failed job for retry with backoff. |
| `instagram_get_job_status` | Retrieves status and container/media IDs of a publishing job. |
| `instagram_health_check` | Performs connectivity and credentials verification. |

---

## 🧪 Automated Acceptance Testing

Run the full 20-scenario acceptance test suite:
```powershell
python -m pytest -v tests/test_acceptance.py
```

### Test Coverage Highlights:
- ✅ Story Research & Arc Synthesis
- ✅ Spoken Tamil Narration Calibration (55–70 words)
- ✅ 9:16 Vertical Visual Asset Generation
- ✅ FFmpeg 30-Second Video Compositing with Audio Ducking & Subtitles
- ✅ Multi-Episode Continuity & Character Consistency Validation
- ✅ Idempotency Protection & Duplicate Publish Prevention
- ✅ Retry Backoff & Exponential Retry Handling
- ✅ APScheduler Persistent SQLAlchemy JobStore Recovery
- ✅ Emergency Stop Functionality
- ✅ Audience Analytics Weekly Report Synthesis

---

## 🔐 Credentials & Setup Checklist

To activate live Instagram publishing:
1. Create a Meta for Developers App with **Instagram Graph API**.
2. Connect your Instagram Professional (Creator or Business) Account to a Facebook Page.
3. Generate a Long-Lived User Access Token with permissions:
   - `instagram_basic`
   - `instagram_content_publish`
   - `instagram_manage_insights`
   - `pages_show_list`
   - `pages_read_engagement`
4. Set credentials in `.env` or through the Web Dashboard Settings:
   ```env
   INSTAGRAM_ACCESS_TOKEN=your_long_lived_token
   INSTAGRAM_USER_ID=your_instagram_account_id
   ```

