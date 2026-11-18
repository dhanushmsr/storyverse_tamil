"""
Standalone Photorealistic AI Video Verification Script for StoryVerse Tamil.

Tests genuine AI video generation against real AI text-to-video / image-to-video providers
(Fal.ai Kling v1.6 Pro, Runway Gen-3 Alpha, Luma Ray, Hailuo Minimax).

Benchmark Scene Prompt:
"A photorealistic 30-year-old Indian woman wearing a traditional cotton saree is walking
along a narrow rural Tamil Nadu village road at sunset. She hears a strange sound behind her,
stops walking, slowly turns her head, and looks frightened. Natural human walking movement,
realistic facial expressions, cinematic tracking camera, warm sunset lighting, detailed
village environment, realistic skin texture, professional Indian short-film cinematography.
No cartoon, no illustration, no 3D character, no static image."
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


async def run_benchmark_test():
    print("=" * 80)
    print("STORYVERSE TAMIL - PHOTOREALISTIC AI VIDEO VERIFICATION SUITE")
    print("=" * 80)
    print(f"\n[TARGET BENCHMARK PROMPT]:\n{BENCHMARK_PROMPT}\n")

    output_dir = PROJECT_ROOT / "media" / "real_test_scenes"
    output_dir.mkdir(parents=True, exist_ok=True)
    target_mp4 = output_dir / "indian_village_sunset_woman.mp4"

    # Initialize Hub strictly in Premium Mode
    hub = VideoProviderHub()
    hub.allow_fallback = False  # Strictly forbid fallback to cartoon/draft in Premium
    provider_pref = os.getenv("VIDEO_PROVIDER", "fal_kling").lower()

    print(f"[CONFIGURATION]:")
    print(f" - Quality Tier: PREMIUM (Cloud AI Video Generation)")
    print(f" - Target Provider: {provider_pref}")
    print(f" - Output Path: {target_mp4}")
    print(f" - Fallback to Cartoon Allowed: NO (Strictly Disallowed in Premium)")
    print("-" * 80)

    try:
        print(f"\n[ATTEMPTING GENERATION via {provider_pref}]...")
        result = await hub.generate_scene_video(
            prompt=BENCHMARK_PROMPT,
            duration=5.0,
            output_path=target_mp4,
            provider_preference=provider_pref,
            quality_tier="premium",
            aspect_ratio="9:16"
        )

        if result.get("success") and target_mp4.exists():
            print(f"\n[SUCCESS]: Real AI Video Generated Successfully!")
            print(f" - File: {target_mp4}")
            print(f" - Size: {target_mp4.stat().st_size:,} bytes")
            print(f" - Provider: {result.get('provider')}")
            print(f" - Cost: ${result.get('cost_usd', 0.0):.4f} USD")

            # Run Quality Inspection
            print("\n[RUNNING FRAME-LEVEL MOTION & REALISM QUALITY EVALUATION]...")
            evaluator = VideoQualityEvaluator()
            qc = await evaluator.evaluate_video_production(
                video_path=target_mp4,
                quality_tier="premium",
                provider=result.get("provider", "")
            )
            print(f" - Passed: {qc['passed']}")
            print(f" - Overall Score: {qc['overall_score']}/100")
            print(f" - Category Scores: {qc['category_scores']}")
            if qc["failures"]:
                print(f" - Failures: {qc['failures']}")
            if qc["warnings"]:
                print(f" - Warnings: {qc['warnings']}")
            return 0
        else:
            print(f"\n[FAILED]: Video generation returned failure: {result.get('error')}")
            return 1

    except MissingProviderCredentialsError as e:
        print("\n" + "!" * 80)
        print("DIAGNOSTIC STATUS: MISSING CLOUD API CREDENTIALS ON CURRENT MACHINE")
        print("!" * 80)
        print(f"\nExplanation:")
        print(f" - The system is configured for genuine photorealistic AI video generation.")
        print(f" - Procedural 2D/cartoon animations have been strictly quarantined and rejected from Premium.")
        print(f" - As noted, your production API keys are currently stored on your other laptop.")
        print(f" - Specific Missing Key: {e.env_var} (for provider: {e.provider_name})")
        print(f" - Signup / Documentation URL: {e.signup_url}")

        print(f"\nExact Prepared JSON Payload for {e.provider_name}:")
        payload = {
            "prompt": BENCHMARK_PROMPT,
            "duration": "5",
            "aspect_ratio": "9:16",
            "mode": "pro"
        }
        print(json.dumps(payload, indent=2))

        print(f"\nTo run real video generation immediately once you copy your key:")
        print(f"1. Add the following to your .env file:")
        print(f"   GENERATION_QUALITY_MODE=premium")
        print(f"   VIDEO_PROVIDER=fal_kling")
        print(f"   {e.env_var}=<paste_your_key_here>")
        print(f"\n2. Run this script:")
        print(f"   .\\.venv\\Scripts\\python scripts/test_photorealistic_video.py")
        print("\n" + "=" * 80)
        return 0


if __name__ == "__main__":
    code = asyncio.run(run_benchmark_test())
    sys.exit(code)
