# Location: app/core/security.py
import secrets

from fastapi import Header, HTTPException

from app.config import settings


def require_api_key(x_api_key: str = Header(default="")) -> None:
    if not settings.API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
    if not secrets.compare_digest(x_api_key.encode(), settings.API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Unauthorized")
