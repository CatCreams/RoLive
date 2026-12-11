"""
Avatar-related HTTP endpoints: TikTok CDN image proxying, raw avatar bytes,
base64 avatar, and RGBA thumbnails (consumed by Roblox via EditableImage).
"""
import base64

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.config import settings
from app.core.auth import require_api_key
from app.core.security import is_valid_tiktok_cdn_url, is_valid_username
from app.services import avatar_service, tiktok_service

router = APIRouter(prefix="/api", tags=["avatar"])


@router.get("/image-proxy")
async def image_proxy(url: str):
    if not is_valid_tiktok_cdn_url(url):
        raise HTTPException(status_code=400, detail="Invalid URL or domain not allowed")
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=True) as c:
            r = await c.get(url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; RoLive/1.0)",
                "Referer": "https://www.tiktok.com/",
            })
            if not r.is_success:
                raise HTTPException(status_code=502, detail="Failed to fetch image from CDN")
            content_type = r.headers.get("content-type", "image/jpeg")
            return StreamingResponse(
                iter([r.content]),
                media_type=content_type,
                headers={"Cache-Control": "public, max-age=300"},
            )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail="Failed to reach TikTok CDN")


@router.get("/avatar/{username}")
async def get_avatar(username: str):
    username = username.lower().lstrip("@")
    data, content_type = await avatar_service.fetch_avatar_data(username, tiktok_service.sessions)
    if not data:
        raise HTTPException(status_code=404, detail="Avatar not found")
    return StreamingResponse(
        iter([data]),
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/avatar/{username}/base64")
async def get_avatar_base64(username: str):
    username = username.lower().lstrip("@")
    data, content_type = await avatar_service.fetch_avatar_data(username, tiktok_service.sessions)
    if not data:
        raise HTTPException(status_code=404, detail="Avatar not found")
    return {"base64": base64.b64encode(data).decode(), "contentType": content_type}


@router.get("/avatar/{username}/rgba")
async def get_avatar_rgba(username: str, fallback_url: str = ""):
    username = username.lower().lstrip("@")
    if not is_valid_username(username):
        raise HTTPException(status_code=400, detail="Invalid username")

    try:
        raw_rgba = await avatar_service.get_avatar_rgba(username, tiktok_service.sessions, fallback_url)
    except ValueError as e:
        if str(e) == "avatar_not_found":
            raise HTTPException(status_code=404, detail="Avatar not found")
        raise HTTPException(status_code=422, detail="Image conversion failed")

    return StreamingResponse(
        iter([raw_rgba]),
        media_type="application/octet-stream",
        headers={
            "X-Image-Width": str(settings.AVATAR_SIZE),
            "X-Image-Height": str(settings.AVATAR_SIZE),
            "Cache-Control": "private, max-age=300",
        },
    )


@router.delete("/avatar/{username}/cache/clear", dependencies=[Depends(require_api_key)])
async def clear_avatar_cache(username: str):
    username = username.lower().lstrip("@")
    avatar_service.clear_cache(username)
    return {"ok": True, "cleared": username}
