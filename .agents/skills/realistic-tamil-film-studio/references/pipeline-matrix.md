# AI Model & Production Pipeline Matrix
## Tool Selection, Tiered Architecture & Cost Governance

To satisfy the strict video quality, cost management, and reproducibility requirements, the Antigravity agent follows a **Tiered Production Matrix**.

---

### Cost & Resource Management Golden Rules
1. **Always default to Tier 1 (Free / Local / Open-Source)** whenever possible.
2. **NEVER silently trigger a paid API or cloud compute service**. If a step requires credits, paid API keys, or cloud GPU instances (Runway, Kling, ElevenLabs, HeyGen, Midjourney), the agent **must ask the user for explicit confirmation beforehand**.
3. **No False Claims**: Never claim a video is generated if only a script, storyboard, or static image was created. If video generation cannot run due to hardware or API limitations, state the exact bottleneck and present the next best alternative.

---

### The Three-Tier Production Matrix

| Production Stage | Tier 1: 100% Free / Local (Default) | Tier 2: Free Cloud / Developer Tier | Tier 3: Studio / Paid Cloud (Requires User Approval) |
| :--- | :--- | :--- | :--- |
| **Character Reference Images** | Antigravity `image-generator` subagent / Local SDXL via ComfyUI | Gemini Image API (free tier quota) / Hugging Face Inference API | Midjourney v6.1 / Fal.ai Flux Pro / DALL-E 3 |
| **Spoken Tamil TTS** | **`edge-tts` (Microsoft Neural Voices)** (`ta-IN-ValluvarNeural`, `ta-SG-AnbuNeural`) | Gemini Preview TTS API (`gemini-2.5-flash-preview-tts`) | **ElevenLabs** / PlayHT (Cloned voice models) |
| **Lip-Sync & Facial Animation** | **LivePortrait / Wav2Lip** (Local Python or Hugging Face Free Space) | Free-tier Cloud Spaces (Gradio client on HF) | **SyncLabs API** / **HeyGen Video Agent** / **Runway Gen-3 Lip Sync** |
| **Video Motion & B-Roll** | Cinematic Pan/Zoom FFmpeg engine + Dynamic 3D Camera parallax | Free Hugging Face Video spaces (Wan2.1 / SVD) | **Kling AI v1.5** / **Luma Dream Machine** / **Runway Gen-3 Alpha** |
| **Compositing & Transcoding** | **FFmpeg (`imageio-ffmpeg`)** (H.264, AAC, 1080x1920 9:16, 30 FPS) | FFmpeg WASM / Local CLI | Adobe Premiere / DaVinci Resolve CLI |
| **Subtitles (Dynamic Tamil)** | Generated `.ass` / `.srt` with FFmpeg subtitle filter | Whisper Speech-to-Text alignment | AutoCap / Submagic API |

---

### Automated Decision Tree for the Agent

When the user asks to produce an episode:

```mermaid
flowchart TD
    Start["User Request: Generate Episode"] --> Step1["Step 1: Run verify_environment.py"]
    Step1 --> CheckGPU{"Local CUDA GPU Available?"}
    
    CheckGPU -- "Yes (VRAM >= 12GB)" --> LocalHeavy["Enable Local High-End Pipeline:<br/>ComfyUI SDXL + LivePortrait + Wav2Lip"]
    CheckGPU -- "No / CPU Only" --> CheckKeys{"Check Cloud API Keys & Quotas"}
    
    CheckKeys --> CheckFree["Check Tier 1 / Tier 2 Free Options:<br/>- Antigravity image-generator subagent<br/>- edge-tts (ValluvarNeural)<br/>- imageio-ffmpeg 9:16 compositor<br/>- Hugging Face Free Spaces"]
    
    CheckFree --> TestScene["Step 4: Generate 5-Second Test Scene"]
    TestScene --> Eval{"Quality Evaluation Passed?<br/>- Face consistency<br/>- Lip-sync & voice<br/>- Motion & camera"}
    
    Eval -- "Approved" --> FullEpisode["Step 7: Render Complete ~30s Episode"]
    Eval -- "Needs High-End API" --> AskPaid["Prompt User: Propose Tier 3 (Kling / Runway / ElevenLabs)<br/>Disclose Estimated Credits / Costs"]
    
    AskPaid -- "User Approves" --> PaidRender["Execute with Paid API Credentials"]
    AskPaid -- "User Declines" --> OptimizeFree["Refine Free Motion & Lip-Sync Pipeline"]
```

---

### Lip-Sync Integration Specifications

To ensure photorealistic Tamil lip-sync:
1. **LivePortrait (Preferred for Talking Heads)**:
   - Takes a high-resolution reference portrait of Arun/Karthik and a driving video (or audio-driven motion vectors).
   - Generates natural eye blinks, eyebrow movements, head tilts, and mouth shapes without distorting the facial identity.
2. **Wav2Lip (High Accuracy Phoneme Alignment)**:
   - Takes character face video + character audio track.
   - Synchronizes lip closure on bilabial Tamil consonants (`ப` [p], `ம` [m]) and open jaw on vowels (`ஆ` [aa], `ஒ` [o]).
3. **Fallback Dynamic Compositor**:
   - When neural lip-sync weights are loading or unavailable, the studio provides an automated animated micro-motion compositor (subtle breathing, eye blinks, dynamic camera dolly push-in, and stylized wave overlays) ensuring the video is never a flat static slideshow.
