"""
Session lifecycle endpoints: start/stop/pause/resume a TikTok Live listener.
"""
from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.auth import require_api_key
from app.services import tiktok_service

router = APIRouter(prefix="/session", tags=["session"])


@router.post("/start", dependencies=[Depends(require_api_key)])
async def session_start(request: Request):
    body = await request.json()
    username = body.get("username")
    if not username:
        raise HTTPException(status_code=400, detail="username required")
    async with tiktok_service.session_lock:
        tiktok_service.connect(username)
    return {"ok": True, "username": username}


@router.post("/stop", dependencies=[Depends(require_api_key)])
async def session_stop(request: Request):
    try:
        body = await request.json()
        username = body.get("username")
    except Exception:
        username = None
    await tiktok_service.disconnect(username)
    return {"ok": True}


@router.post("/pause", dependencies=[Depends(require_api_key)])
async def session_pause(request: Request):
    body = await request.json()
    username = body.get("username")
    if not username:
        raise HTTPException(status_code=400, detail="username required")
    if not tiktok_service.pause(username):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"ok": True, "paused": True}


@router.post("/resume", dependencies=[Depends(require_api_key)])
async def session_resume(request: Request):
    body = await request.json()
    username = body.get("username")
    if not username:
        raise HTTPException(status_code=400, detail="username required")
    if not tiktok_service.resume(username):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"ok": True, "paused": False}
