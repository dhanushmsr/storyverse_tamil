# StoryVerse Tamil - Free Colab GPU Backend Server (Optimized for T4 GPU).
# Runs on Google Colab (Free T4 NVIDIA GPU) with:
# - Asynchronous Job Polling (Prevents Cloudflare 100-second 524 timeouts)
# - Pre-warmed Model Pipeline in float16
# - T4 VRAM Safeguards: 480x704, 33 frames, float16, cpu_offload, vae_tiling (<10GB VRAM)
# - Live logging to terminal/console with flush=True

import os
import sys
import io
import time
import uuid
import base64
import tempfile
import threading
from pathlib import Path
from typing import Dict, Any, Optional

import torch
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI(title="StoryVerse Tamil Free GPU Backend", version="2.1.0")

# Global pipeline instance & Job Store
PIPE = None
JOBS: Dict[str, Dict[str, Any]] = {}
OUTPUT_DIR = Path(tempfile.gettempdir()) / "storyverse_colab_renders"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


class VideoRequest(BaseModel):
    prompt: str
    negative_prompt: Optional[str] = (
        "cartoon, 3D character, anime, drawing, illustration, low quality, "
        "distorted face, extra limbs, static image, blurry, overexposed"
    )
    duration: float = 4.0
    aspect_ratio: str = "9:16"
    width: int = 480
    height: int = 704
    num_inference_steps: int = 25
    guidance_scale: float = 3.0
    reference_image_b64: Optional[str] = None


def load_pipeline():
    global PIPE
    if PIPE is None:
        print("[INFO] Initializing Lightricks/LTX-Video on CUDA with T4 VRAM optimizations...", flush=True)
        from diffusers import LTXPipeline

        PIPE = LTXPipeline.from_pretrained(
            "Lightricks/LTX-Video",
            torch_dtype=torch.float16,
        )
        # Enable CPU offload and VAE tiling to protect 15GB T4 VRAM & 13GB System RAM
        PIPE.enable_model_cpu_offload()
        if hasattr(PIPE, "vae") and hasattr(PIPE.vae, "enable_tiling"):
            PIPE.vae.enable_tiling()
        print("[SUCCESS] LTX-Video pipeline loaded and ready in GPU VRAM!", flush=True)
    return PIPE


@app.on_event("startup")
def startup_event():
    # Pre-warm model in background so download progress is visible immediately
    threading.Thread(target=load_pipeline, daemon=True).start()


@app.get("/health")
def health_check():
    has_cuda = torch.cuda.is_available()
    gpu_name = torch.cuda.get_device_name(0) if has_cuda else "CPU (No GPU detected)"
    vram_gb = (
        round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2)
        if has_cuda
        else 0.0
    )
    model_ready = PIPE is not None
    return {
        "status": "ok",
        "service": "StoryVerse Tamil Free GPU Backend",
        "model": "Lightricks/LTX-Video (T4 Optimized)",
        "model_loaded": model_ready,
        "cuda_available": has_cuda,
        "gpu_name": gpu_name,
        "vram_gb": vram_gb,
        "cost_usd": 0.0,
    }


def _run_diffusion_job(job_id: str, req: VideoRequest):
    try:
        JOBS[job_id]["status"] = "generating"
        print(f"[JOB {job_id}] Loading pipeline...", flush=True)
        pipe = load_pipeline()
        from diffusers.utils import export_to_video

        # Guaranteed T4 VRAM safe dimensions: 480x704 @ 33 frames (~9GB VRAM)
        w = 480
        h = 704
        num_frames = 33

        print(f"[JOB {job_id}] Rendering photorealistic video: '{req.prompt[:65]}...' ({w}x{h}, {num_frames} frames, 25 steps)", flush=True)
        t0 = time.time()

        with torch.inference_mode():
            output = pipe(
                prompt=req.prompt,
                negative_prompt=req.negative_prompt,
                width=w,
                height=h,
                num_frames=num_frames,
                num_inference_steps=req.num_inference_steps,
                guidance_scale=req.guidance_scale,
            )

        elapsed = round(time.time() - t0, 2)
        out_file = OUTPUT_DIR / f"{job_id}.mp4"
        export_to_video(output.frames[0], str(out_file), fps=24)

        JOBS[job_id]["status"] = "completed"
        JOBS[job_id]["video_path"] = str(out_file)
        JOBS[job_id]["elapsed"] = elapsed
        print(f"[JOB {job_id}] SUCCESS! Rendered in {elapsed}s -> {out_file.name} ({out_file.stat().st_size} bytes)", flush=True)

    except Exception as e:
        print(f"[JOB {job_id}] FAILED with error: {e}", flush=True)
        import traceback
        traceback.print_exc()
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"] = str(e)


@app.post("/generate-video")
def generate_video_async(req: VideoRequest, background_tasks: BackgroundTasks):
    # Asynchronous generation endpoint.
    # Returns immediately with a job_id (0.1s response), preventing Cloudflare 524 timeouts.
    job_id = f"job_{uuid.uuid4().hex[:10]}"
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "created_at": time.time(),
        "error": None,
        "video_path": None
    }
    background_tasks.add_task(_run_diffusion_job, job_id, req)
    print(f"[DISPATCH] Queued job {job_id} for prompt: {req.prompt[:50]}...", flush=True)
    return {"job_id": job_id, "status": "queued", "message": "Video generation started in background"}


@app.get("/jobs/{job_id}")
def get_job_status(job_id: str):
    # Check the status of a video generation job.
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    job = JOBS[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "elapsed": job.get("elapsed"),
        "error": job.get("error"),
        "download_url": f"/download/{job_id}" if job["status"] == "completed" else None
    }


@app.get("/download/{job_id}")
def download_video(job_id: str):
    # Download the generated MP4 file.
    if job_id not in JOBS or JOBS[job_id]["status"] != "completed":
        raise HTTPException(status_code=404, detail="Video not ready or job failed")
    path = Path(JOBS[job_id]["video_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Rendered file missing from disk")
    print(f"[DOWNLOAD] Serving {path.name} to StoryVerse Tamil client ({path.stat().st_size} bytes)", flush=True)
    return FileResponse(path=str(path), media_type="video/mp4", filename=f"scene_{job_id}.mp4")


if __name__ == "__main__":
    import uvicorn
    print("[SERVER] Starting uvicorn on 127.0.0.1:8000...", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8000)
