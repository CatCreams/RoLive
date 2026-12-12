# Location: app/services/roblox.py
import asyncio
import json
import random
import time

from app.config import settings
from app.core.http import get_client
from app.core.tasks import spawn

_playing_cache: tuple[float, int] = (0.0, 0)

PUSH_FIELDS = (
    "eventId",
    "type",
    "username",
    "timestamp",
    "sender",
    "senderUid",
    "giftId",
    "giftName",
    "count",
    "isFinal",
    "message",
)
MESSAGE_MAX_CHARS = 200

_push_queue: "asyncio.Queue[dict]" = asyncio.Queue(maxsize=settings.MAX_QUEUE)
_worker_started = False


def _slim(event: dict) -> dict:
    slim = {key: event[key] for key in PUSH_FIELDS if key in event}
    message = slim.get("message")
    if isinstance(message, str) and len(message) > MESSAGE_MAX_CHARS:
        slim["message"] = message[:MESSAGE_MAX_CHARS]
    return slim


def enqueue_push(event: dict) -> None:
    if not settings.ROBLOX_API_KEY or not settings.UNIVERSE_ID:
        return
    try:
        _push_queue.put_nowait(_slim(event))
    except asyncio.QueueFull:
        print(f"[Push] Queue penuh, event dibuang: {event.get('eventId')}")
        return
    _ensure_worker()


def _ensure_worker() -> None:
    global _worker_started
    if not _worker_started:
        _worker_started = True
        spawn(_push_worker())


class _RateLimiter:
    def __init__(self, rate: int, per: float) -> None:
        self.rate = rate
        self.per = per
        self.tokens = float(rate)
        self.updated = time.monotonic()

    async def acquire(self) -> None:
        while True:
            now = time.monotonic()
            elapsed = now - self.updated
            self.updated = now
            self.tokens = min(self.rate, self.tokens + elapsed * (self.rate / self.per))
            if self.tokens >= 1:
                self.tokens -= 1
                return
            await asyncio.sleep((1 - self.tokens) * (self.per / self.rate))


_limiter = _RateLimiter(settings.PUSH_RATE_LIMIT, settings.PUSH_RATE_LIMIT_PERIOD)


async def _send(payload: str) -> bool:
    url = (
        f"https://apis.roblox.com/messaging-service/v1/universes/"
        f"{settings.UNIVERSE_ID}/topics/{settings.MESSAGING_TOPIC}"
    )
    headers = {"x-api-key": settings.ROBLOX_API_KEY, "Content-Type": "application/json"}

    try:
        r = await get_client().post(
            url, headers=headers, json={"message": payload}, timeout=settings.PUSH_TIMEOUT
        )
    except Exception as e:
        print(f"[Push] Request error: {e}")
        return False

    if r.status_code == 429 or r.status_code >= 500:
        print(f"[Push] Rate limited/server error: {r.status_code}")
        return False
    if r.status_code >= 400:
        print(f"[Push] Error: {r.status_code} {r.text[:100]}")
    return True


async def _send_with_retry(events: list[dict]) -> None:
    payload = json.dumps(events, ensure_ascii=False, separators=(",", ":"))

    if len(payload) > settings.PUSH_BATCH_MAX_CHARS:
        if len(events) == 1:
            print(f"[Push] Event tunggal kebesaran, dilewati: {events[0].get('eventId')}")
            return
        mid = len(events) // 2
        await _send_with_retry(events[:mid])
        await _send_with_retry(events[mid:])
        return

    for attempt in range(1, settings.PUSH_MAX_RETRY + 1):
        await _limiter.acquire()
        if await _send(payload):
            return
        if attempt < settings.PUSH_MAX_RETRY:
            backoff = settings.PUSH_RETRY_WAIT * (2 ** (attempt - 1))
            jitter = random.uniform(0, backoff * 0.3)
            await asyncio.sleep(backoff + jitter)

    print(f"[Push] Gagal setelah {settings.PUSH_MAX_RETRY}x percobaan, {len(events)} event dibuang")


async def _push_worker() -> None:
    while True:
        first = await _push_queue.get()
        batch = [first]
        deadline = time.monotonic() + settings.PUSH_BATCH_INTERVAL

        while len(batch) < settings.PUSH_BATCH_MAX_EVENTS:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                batch.append(await asyncio.wait_for(_push_queue.get(), timeout=remaining))
            except asyncio.TimeoutError:
                break

        await _send_with_retry(batch)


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