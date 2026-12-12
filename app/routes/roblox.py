# Location: app/routes/roblox.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.security import require_api_key
from app.services import roblox

router = APIRouter(prefix="/api/roblox")


class LookupBody(BaseModel):
    username: str = Field(min_length=1)


@router.post("/lookup", dependencies=[Depends(require_api_key)])
async def lookup(body: LookupBody):
    try:
        user = await roblox.lookup_user(body.username)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gagal menjangkau Roblox: {e}")
    if not user:
        raise HTTPException(status_code=404, detail="Username Roblox tidak ditemukan")
    return user