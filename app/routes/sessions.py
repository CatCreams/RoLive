# Location: app/routes/sessions.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.security import require_api_key
from app.services import sessions as session_service
from app.services import tiktok_client

router = APIRouter(prefix="/session", dependencies=[Depends(require_api_key)])


class UsernameBody(BaseModel):
    username: str = Field(min_length=1)


class OptionalUsernameBody(BaseModel):
    username: str | None = None


@router.post("/start")
async def start(body: UsernameBody):
    username = tiktok_client.connect(body.username)
    return {"ok": True, "username": username}


@router.post("/stop")
async def stop(body: OptionalUsernameBody | None = None):
    await session_service.disconnect((body.username if body else None) or None)
    return {"ok": True}


@router.post("/pause")
async def pause(body: UsernameBody):
    if not session_service.pause(body.username):
        raise HTTPException(status_code=404, detail="Session tidak ditemukan")
    return {"ok": True, "paused": True}


@router.post("/resume")
async def resume(body: UsernameBody):
    if not session_service.resume(body.username):
        raise HTTPException(status_code=404, detail="Session tidak ditemukan")
    return {"ok": True, "paused": False}
