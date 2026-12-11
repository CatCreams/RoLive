"""
Gift catalog service — fetches and caches TikTok gift -> coin (diamond)
values from the Eulerstream API.
"""
import asyncio
import time

import httpx

EULER_API_URL = "https://api.eulerstream.com"

_gift_cache: dict[str, int] = {}
_last_fetch: float = 0
_CACHE_TTL = 86400
_lock = asyncio.Lock()


async def fetch_gift_catalog(api_key: str) -> dict[str, int]:
    global _gift_cache, _last_fetch

    if _gift_cache and time.time() - _last_fetch < _CACHE_TTL:
        return _gift_cache

    async with _lock:
        if _gift_cache and time.time() - _last_fetch < _CACHE_TTL:
            return _gift_cache

        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(
                    f"{EULER_API_URL}/api/v1/gifts",
                    headers={"X-Api-Key": api_key},
                )
                if r.is_success:
                    data = r.json()
                    gifts = data.get("gifts", data) if isinstance(data, dict) else data
                    result = {}
                    for gift in gifts:
                        gid = str(gift.get("gift_id") or gift.get("id", ""))
                        coins = int(gift.get("diamond_count") or gift.get("coins", 0))
                        if gid:
                            result[gid] = coins
                    _gift_cache = result
                    _last_fetch = time.time()
                    print(f"[Gifts] Fetched {len(result)} gifts from Eulerstream")
                    return result
                print(f"[Gifts] Fetch failed: {r.status_code}")
        except Exception as e:
            print(f"[Gifts] Error: {e}")

    return _gift_cache


def get_coins(gift_id: str, count: int = 1) -> int:
    per_item = _gift_cache.get(str(gift_id), 0)
    return per_item * count
