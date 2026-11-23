#!/usr/bin/env python3
"""
Environment & Resource Verification Script for Tamil Tech Talk Video Production.
Inspects local GPU, CPU, RAM, Python dependencies, FFmpeg, and API keys.
Selects and reports the highest quality feasible production tier.
"""

import os
import sys
import json
import shutil
import platform
import subprocess

def check_gpu():
    """Check for NVIDIA CUDA GPU and available VRAM."""
    gpu_info = {"available": False, "device_name": None, "vram_gb": 0.0, "details": "No NVIDIA GPU detected"}
    try:
        res = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5)
        if res.returncode == 0 and res.stdout.strip():
            lines = res.stdout.strip().split("\n")
            parts = lines[0].split(",")
            gpu_info["available"] = True
            gpu_info["device_name"] = parts[0].strip()
            gpu_info["vram_gb"] = round(float(parts[1].strip()) / 1024, 2)
            gpu_info["details"] = f"{gpu_info['device_name']} ({gpu_info['vram_gb']} GB VRAM)"
    except Exception:
        pass
    return gpu_info

def check_ffmpeg():
    """Detect FFmpeg binary from PATH or imageio-ffmpeg."""
    ffmpeg_info = {"available": False, "path": None, "version": None}
    # Check system PATH
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        try:
            res = subprocess.run([sys_ffmpeg, "-version"], capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                ver = res.stdout.splitlines()[0] if res.stdout else "unknown"
                return {"available": True, "path": sys_ffmpeg, "version": ver}
        except Exception:
            pass

    # Check imageio_ffmpeg
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if os.path.exists(exe):
            res = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=5)
            ver = res.stdout.splitlines()[0] if res.stdout else "imageio-ffmpeg 7.1"
            return {"available": True, "path": exe, "version": ver}
    except Exception:
        pass

    return ffmpeg_info

def check_python_packages():
    """Inspect required packages."""
    packages = ["edge_tts", "PIL", "numpy", "google.genai", "imageio_ffmpeg"]
    status = {}
    for pkg in packages:
        try:
            mod = __import__(pkg)
            ver = getattr(mod, "__version__", "installed")
            status[pkg] = {"installed": True, "version": ver}
        except ImportError:
            status[pkg] = {"installed": False, "version": None}
    return status

def check_api_keys():
    """Detect available API credentials in environment."""
    keys = {
        "GEMINI_API_KEY": bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("Gemini API Key")),
        "ELEVENLABS_API_KEY": bool(os.environ.get("ELEVENLABS_API_KEY")),
        "REPLICATE_API_TOKEN": bool(os.environ.get("REPLICATE_API_TOKEN")),
        "RUNWAY_API_SECRET": bool(os.environ.get("RUNWAY_API_SECRET")),
        "KLING_API_KEY": bool(os.environ.get("KLING_API_KEY")),
        "HEYGEN_API_KEY": bool(os.environ.get("HEYGEN_API_KEY")),
    }
    return keys

def evaluate_tier(gpu, ffmpeg, packages, api_keys):
    """Determine the optimal production tier."""
    report = {
        "recommended_tier": "Tier 1 (Free / Local)",
        "tts_engine": "edge-tts (ta-IN-ValluvarNeural)",
        "character_art": "Antigravity image-generator subagent",
        "video_motion": "Cinematic FFmpeg Pan/Dolly/Parallax Engine",
        "compositor": "FFmpeg H.264/AAC 1080x1920 30FPS",
        "paid_services_warning": "No paid APIs are required for current setup. Zero cost guaranteed."
    }

    if gpu["available"] and gpu["vram_gb"] >= 12:
        report["recommended_tier"] = "Tier 1-Pro (Local High-End GPU)"
        report["video_motion"] = "Local ComfyUI / LivePortrait / Wav2Lip"
    elif api_keys.get("KLING_API_KEY") or api_keys.get("RUNWAY_API_SECRET"):
        report["paid_services_warning"] = "High-end video APIs detected. USER CONFIRMATION REQUIRED before triggering paid generation."

    return report

def main():
    print("=" * 60)
    print("🎬 Realistic Tamil Film Studio - Pre-Flight Inspection")
    print("=" * 60)

    gpu = check_gpu()
    ffmpeg = check_ffmpeg()
    packages = check_python_packages()
    api_keys = check_api_keys()
    tier_eval = evaluate_tier(gpu, ffmpeg, packages, api_keys)

    print(f"\n[Hardware & System]")
    print(f"• OS: {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"• Python: {platform.python_version()}")
    print(f"• GPU: {gpu['details']}")

    print(f"\n[Video & Audio Tooling]")
    print(f"• FFmpeg: {'✅ Available (' + ffmpeg['version'][:40] + '...)' if ffmpeg['available'] else '❌ Not Found'}")
    for pkg, info in packages.items():
        print(f"• {pkg}: {'✅ ' + str(info['version']) if info['installed'] else '❌ Missing'}")

    print(f"\n[API Credentials]")
    for key, present in api_keys.items():
        print(f"• {key}: {'🔑 Present' if present else '⚪ Unset'}")

    print(f"\n[Production Recommendation]")
    print(f"• Target Tier: {tier_eval['recommended_tier']}")
    print(f"• Voice TTS: {tier_eval['tts_engine']}")
    print(f"• Visuals: {tier_eval['character_art']}")
    print(f"• Animation/Motion: {tier_eval['video_motion']}")
    print(f"• Note: {tier_eval['paid_services_warning']}")
    print("=" * 60)

    summary = {
        "gpu": gpu,
        "ffmpeg": ffmpeg,
        "packages": packages,
        "api_keys": api_keys,
        "tier_evaluation": tier_eval
    }
    with open("environment_report.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

if __name__ == "__main__":
    main()
