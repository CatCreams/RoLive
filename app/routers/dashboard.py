"""
Dashboard/monitoring endpoints: aggregated status, session list, event feed.
"""
import time

import httpx
from fastapi import APIRouter, Depends

from app.config import settings
from app.core.auth import require_api_key
from app.services import tiktok_service

router = APIRouter(tags=["dashboard"])


@router.get("/api/dashboard")
async def dashboard_data():
    roblox_playing = 0
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(
                f"https://games.roblox.com/v1/games?universeIds={settings.UNIVERSE_ID}"
            )
            if r.status_code == 200:
                data = r.json()
                roblox_playing = data["data"][0].get("playing", 0)
    except Exception:
        pass

    return {
        "sessions": tiktok_service.list_sessions(),
        "tiktok": tiktok_service.status(),
        "roblox": {
            "universeId": settings.UNIVERSE_ID,
            "playing": roblox_playing,
            "url": settings.ROBLOX_GAME_URL,
        },
        "uptime": int(time.time()),
    }


@router.get("/api/sessions")
async def api_sessions():
    return tiktok_service.list_sessions()


@router.get("/events/poll", dependencies=[Depends(require_api_key)])
async def events_poll(limit: int = 100):
    return await tiktok_service.poll(min(limit, 200))


@router.get("/api/events")
async def public_events():
    return tiktok_service.peek(100)
