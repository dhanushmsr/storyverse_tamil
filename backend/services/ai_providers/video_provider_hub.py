"""
VideoProviderHub - Central router for all 5 cloud video generation providers
via the belt CLI on inference.sh. Falls back to local MotionVideoProvider.
"""
import asyncio
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

load_dotenv()

INFERENCE_API_KEY = os.getenv("INFERENCE_API_KEY", "")


def _find_belt() -> Optional[str]:
    belt = shutil.which("belt")
    if belt:
        return belt
    local = Path.home() / ".local" / "bin" / "belt"
    if local.exists():
        return str(local)
    local_exe = Path.home() / ".local" / "bin" / "belt.exe"
    if local_exe.exists():
        return str(local_exe)
    return None


BELT_PATH = _find_belt()


async def _run_belt(*args: str, timeout: int = 300) -> tuple[int, str, str]:
    """Run belt CLI asynchronously, return (returncode, stdout, stderr)."""
    if not BELT_PATH:
        return 1, "", "belt CLI not found in PATH"
    proc = await asyncio.create_subprocess_exec(
        BELT_PATH, *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env={**os.environ, "INFERENCE_API_KEY": INFERENCE_API_KEY},
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        return 1, "", "belt CLI timed out"
    return proc.returncode, stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace")


def _find_video_in_dir(output_dir: Path) -> Optional[Path]:
    """Find the first video file written to output_dir."""
    for ext in ("*.mp4", "*.mov", "*.webm", "*.avi"):
        videos = sorted(output_dir.glob(ext))
        if videos:
            return videos[0]
    return None


class VideoProviderHub:
    """
    Routes video generation requests to the best available cloud provider
    via the belt CLI, with graceful fallback to local MotionVideoProvider.
    """

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def check_credits(self) -> Dict[str, float]:
        """
        Runs `belt balance` and returns parsed balance.
        Returns {"balance": float, "has_credits": bool}
        """
        if not BELT_PATH:
            return {"balance": 0.0, "has_credits": False, "error": "belt not found"}

        rc, stdout, stderr = await _run_belt("balance", timeout=30)
        if rc != 0:
            return {"balance": 0.0, "has_credits": False, "error": stderr.strip()}

        # Parse dollar amount like "$12.34" or "12.34"
        match = re.search(r"\$?([\d]+\.[\d]+|[\d]+)", stdout)
        balance = float(match.group(1)) if match else 0.0
        return {
            "balance": balance,
            "has_credits": balance > 0.0,
            "raw_output": stdout.strip(),
        }

    async def generate_scene_video(
        self,
        prompt: str,
        duration: float,
        output_path: Path,
        reference_image: Optional[Path] = None,
        reference_audio: Optional[Path] = None,
        aspect_ratio: str = "9:16",
        provider_preference: str = "auto",
    ) -> Dict[str, Any]:
        """
        Routes to best available provider. Falls back to local animated engine.
        Returns {"success": bool, "video_path": Path, "provider": str, "duration": float}
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Check credits first
        credits = await self.check_credits()
        if not credits.get("has_credits", False):
            return await self._fallback_local(prompt, duration, output_path)

        # Route based on preference
        if provider_preference == "seedance2":
            providers = ["seedance2"]
        elif provider_preference == "pvideo":
            providers = ["pvideo"]
        else:  # auto
            providers = ["seedance2", "pvideo"]

        for provider in providers:
            try:
                if provider == "seedance2":
                    result = await self._run_seedance2(prompt, duration, output_path, reference_image, aspect_ratio)
                else:
                    result = await self._run_pvideo(prompt, duration, output_path, aspect_ratio)

                if result.get("success"):
                    return result
            except Exception as exc:
                # Try next provider
                continue

        # All cloud providers failed → local fallback
        return await self._fallback_local(prompt, duration, output_path)

    async def generate_avatar_video(
        self,
        face_image_path: Path,
        audio_path: Path,
        output_path: Path,
        prompt: str = "Tamil storyteller speaking warmly",
        provider: str = "kling",
        aspect_ratio: str = "9:16",
    ) -> Dict[str, Any]:
        """
        Generates a photo-realistic talking head video via cloud avatar APIs.
        Falls back to local animated engine on failure.
        Returns {"success": bool, "video_path": Path, "provider": str, "duration": float}
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        credits = await self.check_credits()
        if not credits.get("has_credits", False):
            return await self._fallback_local(prompt, 10.0, output_path)

        try:
            if provider == "kling":
                return await self._run_kling_avatar(face_image_path, audio_path, output_path, prompt, aspect_ratio)
            elif provider == "pixverse":
                return await self._run_pixverse_avatar(face_image_path, audio_path, output_path)
            elif provider == "heygen":
                return await self._run_heygen_avatar(face_image_path, audio_path, output_path, prompt, aspect_ratio)
            else:
                return await self._run_kling_avatar(face_image_path, audio_path, output_path, prompt, aspect_ratio)
        except Exception as exc:
            return await self._fallback_local(prompt, 10.0, output_path)

    # ------------------------------------------------------------------
    # Provider implementations
    # ------------------------------------------------------------------

    async def _run_seedance2(
        self,
        prompt: str,
        duration: float,
        output_path: Path,
        reference_image: Optional[Path],
        aspect_ratio: str,
    ) -> Dict[str, Any]:
        """Seedance 2.0 Studio Fast – best for scenes, animals, environments."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_dir_path = Path(tmp_dir)
            input_data: Dict[str, Any] = {
                "prompt": prompt,
                "duration": int(duration),
                "ratio": aspect_ratio,
                "resolution": "720p",
            }
            if reference_image and Path(reference_image).exists():
                input_data["image"] = str(reference_image)

            input_json = tmp_dir_path / "input.json"
            input_json.write_text(json.dumps(input_data), encoding="utf-8")
            output_dir = tmp_dir_path / "output"
            output_dir.mkdir()

            rc, stdout, stderr = await _run_belt(
                "app", "run", "bytedance/seedance-2-0-studio-fast@27p1bpbw",
                "--input", str(input_json),
                "--output", str(output_dir),
                timeout=360,
            )

            if rc != 0:
                return {"success": False, "provider": "seedance2", "error": stderr.strip()}

            video = _find_video_in_dir(output_dir)
            if not video:
                # Try to parse path from stdout
                for line in stdout.splitlines():
                    if line.strip().endswith((".mp4", ".mov")):
                        video = Path(line.strip())
                        break

            if video and video.exists():
                shutil.copy2(str(video), str(output_path))
                return {
                    "success": True,
                    "video_path": output_path,
                    "provider": "seedance2",
                    "duration": duration,
                }

            return {"success": False, "provider": "seedance2", "error": "No video file found in output"}

    async def _run_pvideo(
        self,
        prompt: str,
        duration: float,
        output_path: Path,
        aspect_ratio: str,
    ) -> Dict[str, Any]:
        """P-Video – fast text-to-video by Pruna."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_dir_path = Path(tmp_dir)
            input_data = {
                "prompt": prompt,
                "duration": int(duration),
                "aspect_ratio": aspect_ratio,
                "resolution": "1080p",
            }
            input_json = tmp_dir_path / "input.json"
            input_json.write_text(json.dumps(input_data), encoding="utf-8")
            output_dir = tmp_dir_path / "output"
            output_dir.mkdir()

            rc, stdout, stderr = await _run_belt(
                "app", "run", "pruna/p-video@4c8zetxm",
                "--input", str(input_json),
                "--output", str(output_dir),
                timeout=360,
            )

            if rc != 0:
                return {"success": False, "provider": "pvideo", "error": stderr.strip()}

            video = _find_video_in_dir(output_dir)
            if video and video.exists():
                shutil.copy2(str(video), str(output_path))
                return {
                    "success": True,
                    "video_path": output_path,
                    "provider": "pvideo",
                    "duration": duration,
                }

            return {"success": False, "provider": "pvideo", "error": "No video file found"}

    async def _run_kling_avatar(
        self,
        face_image_path: Path,
        audio_path: Path,
        output_path: Path,
        prompt: str,
        aspect_ratio: str,
    ) -> Dict[str, Any]:
        """Kling AI Avatar – talking head from face photo + audio."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_dir_path = Path(tmp_dir)
            input_data = {
                "image": str(face_image_path),
                "audio": str(audio_path),
                "aspect_ratio": aspect_ratio,
                "mode": "std",
                "prompt": prompt,
            }
            input_json = tmp_dir_path / "input.json"
            input_json.write_text(json.dumps(input_data), encoding="utf-8")
            output_dir = tmp_dir_path / "output"
            output_dir.mkdir()

            rc, stdout, stderr = await _run_belt(
                "app", "run", "klingai/avatar@1ksnt8jd",
                "--input", str(input_json),
                "--output", str(output_dir),
                timeout=360,
            )

            if rc != 0:
                return {"success": False, "provider": "kling", "error": stderr.strip()}

            video = _find_video_in_dir(output_dir)
            if video and video.exists():
                shutil.copy2(str(video), str(output_path))
                return {
                    "success": True,
                    "video_path": output_path,
                    "provider": "kling",
                    "duration": 0.0,
                }
            return {"success": False, "provider": "kling", "error": "No video file found"}

    async def _run_pixverse_avatar(
        self,
        face_image_path: Path,
        audio_path: Path,
        output_path: Path,
    ) -> Dict[str, Any]:
        """PixVerse Avatar – talking head with 720p quality."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_dir_path = Path(tmp_dir)
            input_data = {
                "image": str(face_image_path),
                "audio": str(audio_path),
                "quality": "720p",
            }
            input_json = tmp_dir_path / "input.json"
            input_json.write_text(json.dumps(input_data), encoding="utf-8")
            output_dir = tmp_dir_path / "output"
            output_dir.mkdir()

            rc, stdout, stderr = await _run_belt(
                "app", "run", "pixverse/avatar@7d986xsc",
                "--input", str(input_json),
                "--output", str(output_dir),
                timeout=360,
            )

            if rc != 0:
                return {"success": False, "provider": "pixverse", "error": stderr.strip()}

            video = _find_video_in_dir(output_dir)
            if video and video.exists():
                shutil.copy2(str(video), str(output_path))
                return {
                    "success": True,
                    "video_path": output_path,
                    "provider": "pixverse",
                    "duration": 0.0,
                }
            return {"success": False, "provider": "pixverse", "error": "No video file found"}

    async def _run_heygen_avatar(
        self,
        face_image_path: Path,
        audio_path: Path,
        output_path: Path,
        script: str,
        aspect_ratio: str,
    ) -> Dict[str, Any]:
        """HeyGen Avatar – high-res avatar from avatar_id + script."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_dir_path = Path(tmp_dir)
            input_data = {
                "avatar_id": str(face_image_path),  # treat face path as avatar_id
                "script": script,
                "aspect_ratio": aspect_ratio,
                "resolution": "1080p",
            }
            input_json = tmp_dir_path / "input.json"
            input_json.write_text(json.dumps(input_data), encoding="utf-8")
            output_dir = tmp_dir_path / "output"
            output_dir.mkdir()

            rc, stdout, stderr = await _run_belt(
                "app", "run", "heygen/avatar-video@7z3snp54",
                "--input", str(input_json),
                "--output", str(output_dir),
                timeout=360,
            )

            if rc != 0:
                return {"success": False, "provider": "heygen", "error": stderr.strip()}

            video = _find_video_in_dir(output_dir)
            if video and video.exists():
                shutil.copy2(str(video), str(output_path))
                return {
                    "success": True,
                    "video_path": output_path,
                    "provider": "heygen",
                    "duration": 0.0,
                }
            return {"success": False, "provider": "heygen", "error": "No video file found"}

    # ------------------------------------------------------------------
    # Local fallback
    # ------------------------------------------------------------------

    async def _fallback_local(
        self, prompt: str, duration: float, output_path: Path
    ) -> Dict[str, Any]:
        """Delegate to MotionVideoProvider (local PIL/FFmpeg animation engine)."""
        try:
            from backend.services.ai_providers.motion_video_provider import MotionVideoProvider
            provider = MotionVideoProvider()
            result_path = await provider.generate_motion_clip(
                prompt=prompt,
                duration=duration,
                output_path=output_path,
            )
            return {
                "success": True,
                "video_path": result_path,
                "provider": "local_motion",
                "duration": duration,
            }
        except Exception as exc:
            return {
                "success": False,
                "video_path": None,
                "provider": "local_motion",
                "duration": duration,
                "error": str(exc),
            }
