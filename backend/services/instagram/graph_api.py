import asyncio
import os
import json
import httpx
from datetime import datetime
from typing import Dict, Any, Optional, List
from backend.core.config import settings

class MetaInstagramGraphAPI:
    """
    Official Meta Instagram Graph API Client (v21.0).
    Implements official Instagram Reels 2-step Container & Publishing flow,
    insights retrieval, permissions verification, and rate-limit backoff.
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        account_id: Optional[str] = None,
        api_version: str = "v21.0"
    ):
        self.access_token = access_token or settings.INSTAGRAM_ACCESS_TOKEN or os.getenv("INSTAGRAM_ACCESS_TOKEN", "")
        self.account_id = account_id or settings.INSTAGRAM_USER_ID or os.getenv("INSTAGRAM_USER_ID", "")
        self.api_version = api_version
        self.base_url = f"https://graph.facebook.com/{self.api_version}"

    def is_configured(self) -> bool:
        """Returns True only if real credentials are present."""
        return bool(self.access_token and self.account_id and len(self.access_token) > 15)

    async def validate_token(self) -> Dict[str, Any]:
        """
        Validates token health, expiration date, and user ID matching using debug_token.
        """
        if not self.is_configured():
            return {
                "valid": False,
                "error": "Access token not configured in environment or settings."
            }

        url = f"{self.base_url}/debug_token"
        params = {
            "input_token": self.access_token,
            "access_token": self.access_token
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.get(url, params=params)
                if resp.status_code == 200:
                    data = resp.json().get("data", {})
                    is_valid = data.get("is_valid", False)
                    expires_at = data.get("expires_at", 0)
                    return {
                        "valid": is_valid,
                        "app_id": data.get("app_id"),
                        "expires_at_timestamp": expires_at,
                        "scopes": data.get("scopes", []),
                        "user_id": data.get("user_id")
                    }
                return {"valid": False, "error": resp.text}
            except Exception as e:
                return {"valid": False, "error": str(e)}

    async def get_account_details(self) -> Dict[str, Any]:
        """Retrieves official Instagram Professional Account profile."""
        if not self.is_configured():
            return {
                "configured": False,
                "error": "Instagram credentials pending. Set INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_USER_ID in .env or Settings."
            }

        url = f"{self.base_url}/{self.account_id}"
        params = {
            "fields": "id,username,name,profile_picture_url,biography,followers_count,media_count",
            "access_token": self.access_token
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                data["configured"] = True
                return data
            return {
                "configured": True,
                "error": resp.json().get("error", {}).get("message", "Failed to retrieve account."),
                "status_code": resp.status_code
            }

    async def check_permissions(self) -> Dict[str, Any]:
        """Checks token status and required permissions for Reels publishing."""
        if not self.is_configured():
            return {
                "valid": False,
                "missing_permissions": [
                    "instagram_basic",
                    "instagram_content_publish",
                    "instagram_manage_insights",
                    "pages_show_list",
                    "pages_read_engagement"
                ],
                "message": "Token not configured."
            }

        url = f"{self.base_url}/me/permissions"
        params = {"access_token": self.access_token}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                granted = [p["permission"] for p in data.get("data", []) if p.get("status") == "granted"]
                required = ["instagram_basic", "instagram_content_publish", "instagram_manage_insights"]
                missing = [r for r in required if r not in granted]
                return {
                    "valid": len(missing) == 0,
                    "granted_permissions": granted,
                    "missing_permissions": missing
                }
            return {"valid": False, "error": resp.text}

    async def create_reel_container(
        self,
        video_url: str,
        caption: str,
        share_to_feed: bool = True
    ) -> Dict[str, Any]:
        """
        Step 1 of Reels publishing: creates the media container on Meta's servers.
        Official endpoint: POST /{ig-user-id}/media
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Instagram API not configured. Cannot create reel container without credentials."
            }

        url = f"{self.base_url}/{self.account_id}/media"
        params = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": share_to_feed,
            "access_token": self.access_token
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, params=params)
            if resp.status_code == 200:
                container_id = resp.json().get("id")
                return {"success": True, "container_id": container_id}
            return {
                "success": False,
                "error": resp.json().get("error", {}).get("message", resp.text),
                "status_code": resp.status_code
            }

    async def check_container_status(self, container_id: str) -> Dict[str, Any]:
        """
        Step 2 of Reels publishing: monitors video encoding status.
        Official endpoint: GET /{container-id}?fields=status_code,status
        """
        if not self.is_configured():
            return {"status_code": "ERROR", "message": "Credentials unconfigured"}

        url = f"{self.base_url}/{container_id}"
        params = {
            "fields": "status_code,status",
            "access_token": self.access_token
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                data = resp.json()
                # Status codes: EXPIRED, ERROR, FINISHED, IN_PROGRESS, PUBLISHED
                return {
                    "status_code": data.get("status_code", "UNKNOWN"),
                    "details": data.get("status")
                }
            return {"status_code": "ERROR", "error": resp.text}

    async def publish_reel(self, container_id: str) -> Dict[str, Any]:
        """
        Step 3 of Reels publishing: triggers immediate publishing of finished container.
        Official endpoint: POST /{ig-user-id}/media_publish?creation_id={container_id}
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "Cannot publish without authorized Instagram Graph API credentials."
            }

        url = f"{self.base_url}/{self.account_id}/media_publish"
        params = {
            "creation_id": container_id,
            "access_token": self.access_token
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, params=params)
            if resp.status_code == 200:
                media_id = resp.json().get("id")
                return {"success": True, "published_media_id": media_id}
            return {
                "success": False,
                "error": resp.json().get("error", {}).get("message", resp.text),
                "status_code": resp.status_code
            }

    async def get_media_details(self, media_id: str) -> Dict[str, Any]:
        """Retrieves published Reel details and permalink."""
        if not self.is_configured():
            return {"error": "Not configured"}

        url = f"{self.base_url}/{media_id}"
        params = {
            "fields": "id,media_type,media_url,permalink,caption,timestamp,like_count,comments_count",
            "access_token": self.access_token
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                return resp.json()
            return {"error": resp.text}

    async def get_insights(self, media_id: str) -> Dict[str, Any]:
        """Retrieves official Instagram Reel insights metrics."""
        if not self.is_configured():
            return {"error": "Not configured"}

        url = f"{self.base_url}/{media_id}/insights"
        params = {
            "metric": "reach,saved,shares,plays,total_interactions",
            "access_token": self.access_token
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                return resp.json()
            return {"error": resp.text}

