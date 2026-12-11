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
async def public_events():
    return sessions.peek(settings.PEEK_DEFAULT)
