# Location: app/routes/events.py
from fastapi import APIRouter, Depends, Query

from app.config import settings
from app.core.security import require_api_key
from app.services import sessions

router = APIRouter()


@router.get("/events/poll", dependencies=[Depends(require_api_key)])
async def poll(limit: int = Query(default=settings.POLL_DEFAULT, ge=1)):
    return sessions.poll(min(limit, settings.POLL_MAX))


@router.get("/api/events")
async def public_events(
    limit: int = Query(default=settings.PEEK_DEFAULT, ge=1, le=settings.POLL_MAX),
    username: str | None = Query(default=None),
    type: str | None = Query(default=None),
):
    normalized = username.lstrip("@").lower() if username else None
    return sessions.peek(limit, username=normalized, type_=type)