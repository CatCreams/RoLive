# Location: app/services/roblox.py
import asyncio
import json
import time

from app.config import settings
from app.core.http import get_client

_playing_cache: tuple[float, int] = (0.0, 0)


async def push_event(event: dict) -> None:
    if not settings.ROBLOX_API_KEY or not settings.UNIVERSE_ID:
        return

    url = (
        f"https://apis.roblox.com/messaging-service/v1/universes/"
        f"{settings.UNIVERSE_ID}/topics/{settings.MESSAGING_TOPIC}"
    )
    headers = {"x-api-key": settings.ROBLOX_API_KEY, "Content-Type": "application/json"}

    k = settings.ROBLOX_API_KEY
    print(f"[Push] key len={len(k)} start={k[:6]!r} end={k[-6:]!r} universe={settings.UNIVERSE_ID!r} topic={settings.MESSAGING_TOPIC!r}")
    
    for attempt in range(1, settings.PUSH_MAX_RETRY + 1):
        try:
            r = await get_client().post(
                url,
                headers=headers,
                json={"message": json.dumps(event)},
                timeout=settings.PUSH_TIMEOUT,
            )
            if r.status_code == 429 or r.status_code >= 500:
                raise RuntimeError(f"status={r.status_code}")
            if r.status_code >= 400:
                print(f"[Push] Error: {r.status_code} {r.text[:100]}")
            return
        except Exception as e:
            print(f"[Push] Attempt {attempt} failed: {e}")
            if attempt < settings.PUSH_MAX_RETRY:
                await asyncio.sleep(settings.PUSH_RETRY_WAIT * attempt)


async def get_playing() -> int:
    global _playing_cache
    fetched_at, value = _playing_cache
    if time.time() - fetched_at < settings.ROBLOX_PLAYING_TTL or not settings.UNIVERSE_ID:
        return value

    try:
        r = await get_client().get(
            f"https://games.roblox.com/v1/games?universeIds={settings.UNIVERSE_ID}",
            timeout=5,
        )
        if r.status_code == 200:
            value = r.json()["data"][0].get("playing", 0)
    except Exception:
        pass

    _playing_cache = (time.time(), value)
    return value


async def lookup_user(username: str) -> dict | None:
    client = get_client()
    r = await client.post(
        "https://users.roblox.com/v1/usernames/users",
        json={"usernames": [username], "excludeBannedUsers": True},
        timeout=10,
    )
    if not r.is_success:
        raise RuntimeError("Roblox API error")

    users = r.json().get("data") or []
    if not users:
        return None
    user = users[0]

    avatar = None
    try:
        img = await client.get(
            "https://thumbnails.roblox.com/v1/users/avatar-headshot",
            params={"userIds": user["id"], "size": "150x150", "format": "Png", "isCircular": "false"},
            timeout=10,
        )
        if img.is_success:
            avatar = img.json()["data"][0]["imageUrl"]
    except Exception:
        pass

    return {"id": user["id"], "name": user["name"], "avatar": avatar}
