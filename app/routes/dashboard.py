# Location: app/routes/dashboard.py
import time

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.config import settings
from app.services import roblox, sessions

router = APIRouter()

STARTED_AT = time.time()


@router.get("/", include_in_schema=False)
async def index():
    return FileResponse(settings.STATIC_DIR / "index.html")


@router.get("/about", include_in_schema=False)
async def about_page():
    return FileResponse(settings.STATIC_DIR / "about.html")


@router.get("/api/dashboard")
async def dashboard_data():
    return {
        "sessions": sessions.list_sessions(),
        "tiktok": sessions.status(),
        "roblox": {
            "universeId": settings.UNIVERSE_ID,
            "playing": await roblox.get_playing(),
            "url": f"https://www.roblox.com/games/{settings.UNIVERSE_ID}",
        },
        "uptime": int(time.time() - STARTED_AT),
    }

@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(settings.STATIC_DIR / "img" / "favicon.ico")

@router.get("/api/sessions")
async def api_sessions():
    return sessions.list_sessions()