# Location: app/services/gifts.py
import asyncio
import time

from app.config import settings
from app.core.http import get_client

_catalog: dict[str, int] = {}
_fetched_at: float = 0.0
_lock = asyncio.Lock()


def _is_fresh() -> bool:
    return bool(_catalog) and time.time() - _fetched_at < settings.GIFT_CACHE_TTL


async def fetch_catalog() -> dict[str, int]:
    global _catalog, _fetched_at

    if _is_fresh():
        return _catalog

    async with _lock:
        if _is_fresh():
            return _catalog

        try:
            r = await get_client().get(
                f"{settings.EULER_API_URL}/api/v1/gifts",
                headers={"X-Api-Key": settings.EULER_API_KEY},
                timeout=10,
            )
            if not r.is_success:
                print(f"[Gifts] Fetch failed: {r.status_code}")
                return _catalog

            data = r.json()
            items = data.get("gifts", data) if isinstance(data, dict) else data
            parsed: dict[str, int] = {}
            for gift in items:
                gid = str(gift.get("gift_id") or gift.get("id", ""))
                coins = int(gift.get("diamond_count") or gift.get("coins", 0))
                if gid:
                    parsed[gid] = coins

            _catalog = parsed
            _fetched_at = time.time()
            print(f"[Gifts] Fetched {len(parsed)} gifts from eulerstream")
        except Exception as e:
            print(f"[Gifts] Error: {e}")

    return _catalog


async def refresh_loop() -> None:
    while True:
        await asyncio.sleep(settings.GIFT_CACHE_TTL)
        await fetch_catalog()


def get_coins(gift_id: str, count: int = 1) -> int:
    return _catalog.get(str(gift_id), 0) * count
