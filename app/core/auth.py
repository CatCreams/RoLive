"""
Shared auth dependency for internal/privileged endpoints.
"""
from fastapi import HTTPException, Request

from app.config import settings


def require_api_key(request: Request) -> None:
    """FastAPI dependency — raises 401 unless x-api-key matches settings.API_KEY."""
    if request.headers.get("x-api-key") != settings.API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
