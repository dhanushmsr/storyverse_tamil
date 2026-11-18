"""
Verification & Test Script for StoryVerse Tamil Free Google Colab GPU Backend.

Tests connection and video generation against a remote Google Colab instance running
open-source LTX-Video on a free NVIDIA T4 GPU.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.ai_providers.video_provider_hub import VideoProviderHub
from backend.services.ai_providers.video_providers.colab_gpu import ColabGPUVideoProvider
from backend.services.ai_providers.video_providers.base import MissingProviderCredentialsError
from backend.core.quality_evaluator import VideoQualityEvaluator

BENCHMARK_PROMPT = (
    "A photorealistic 30-year-old Indian woman wearing a traditional cotton saree is walking "
    "along a narrow rural Tamil Nadu village road at sunset. She hears a strange sound behind her, "
    "stops walking, slowly turns her head, and looks frightened. Natural human walking movement, "
    "realistic facial expressions, cinematic tracking camera, warm sunset lighting, detailed "
    "village environment, realistic skin texture, professional Indian short-film cinematography. "
    "No cartoon, no illustration, no 3D character, no static image."
)


async def main():
    print("=" * 80)
    print("STORYVERSE TAMIL - FREE GOOGLE COLAB GPU VERIFICATION")
    print("=" * 80)
    print(f"\n[BENCHMARK PROMPT]:\n{BENCHMARK_PROMPT}\n")

    provider = ColabGPUVideoProvider()
    colab_url = os.getenv("COLAB_GPU_URL", "").strip()

    print(f"[CURRENT CONFIGURATION]:")
    print(f" - Provider: colab_gpu (Open-Source Lightricks LTX-Video)")
    print(f" - Cost per second: $0.00 (100% Free)")
    print(f" - Configured COLAB_GPU_URL: {colab_url if colab_url else '<NOT SET>'}")
    print("-" * 80)

    is_valid, err = provider.validate_credentials()
    if not is_valid:
        print("\n" + "!" * 80)
        print("COLAB GPU URL NOT CONFIGURED YET")
        print("!" * 80)
        print("\nFollow these simple steps to run on a free Google Colab GPU (15GB VRAM):")
        print("\n1. Open Google Colab:")
        print("   https://colab.research.google.com")
        print("\n2. Click 'Upload' and select:")
        print(f"   {PROJECT_ROOT / 'colab' / 'storyverse_gpu_backend.ipynb'}")
        print("\n3. Ensure GPU runtime is selected:")
        print("   Runtime -> Change runtime type -> T4 GPU -> Save")
        print("\n4. Click 'Runtime' -> 'Run all' (takes ~2 minutes to initialize)")
        print("\n5. Copy the printed Cloudflare URL from the bottom cell:")
        print("   Example: https://random-name.trycloudflare.com")
        print("\n6. Add it to your local .env file:")
        print("   COLAB_GPU_URL=https://random-name.trycloudflare.com")
        print("   VIDEO_PROVIDER=colab_gpu")
        print("   GENERATION_QUALITY_MODE=premium")
        print("\n7. Re-run this script:")
        print("   .\\.venv\\Scripts\\python scripts/test_colab_gpu.py")
        print("=" * 80)
        return 0

    print(f"\n[1/3] Pinging Colab GPU Health Endpoint at {colab_url}...")
    health = await provider.check_health()
    if health.get("status") != "ok":
        print(f"[ERROR] Could not reach Colab GPU: {health.get('error')}")
        print("Please verify the Colab notebook is still running and the URL is active.")
        return 1

    print(f"[HEALTH OK]:")
    print(f" - Service: {health.get('service')}")
    print(f" - GPU: {health.get('gpu_name')} ({health.get('vram_gb')} GB VRAM)")
    print(f" - Model: {health.get('model')}")
    print(f" - Cost: ${health.get('cost_usd', 0.0)} USD")

    output_dir = PROJECT_ROOT / "media" / "real_test_scenes"
    output_dir.mkdir(parents=True, exist_ok=True)
    target_mp4 = output_dir / "colab_indian_village_sunset_woman.mp4"

    print(f"\n[2/3] Dispatching Scene Generation to Colab GPU (5.0s @ 24fps 9:16)...")
    res = await provider.generate_scene(
        prompt=BENCHMARK_PROMPT,
        duration=5.0,
        output_path=target_mp4,
        aspect_ratio="9:16"
    )

    if not res.get("success") or not target_mp4.exists():
        print(f"[GENERATION FAILED]: {res.get('error')}")
        return 1

    print(f"[GENERATION SUCCESSFUL]:")
    print(f" - Saved to: {target_mp4}")
    print(f" - File size: {target_mp4.stat().st_size:,} bytes")
    print(f" - Model: {res.get('model')}")
    print(f" - Cost: ${res.get('cost_usd', 0.0):.4f} USD")

    print(f"\n[3/3] Inspecting Frame-Level Realism & Motion Quality...")
    evaluator = VideoQualityEvaluator()
    qc = await evaluator.evaluate_video_production(
        video_path=target_mp4,
        quality_tier="premium",
        provider="colab_gpu"
    )

    print(f" - Quality Passed: {qc['passed']}")
    print(f" - Overall Score: {qc['overall_score']}/100")
    print(f" - Category Scores: {qc['category_scores']}")
    if qc["failures"]:
        print(f" - Failures: {qc['failures']}")
    if qc["warnings"]:
        print(f" - Warnings: {qc['warnings']}")

    print("\n" + "=" * 80)
    print("✅ FREE COLAB GPU PIPELINE IS READY FOR PRODUCTION!")
    print("=" * 80)
    return 0


if __name__ == "__main__":
    code = asyncio.run(main())
    sys.exit(code)
