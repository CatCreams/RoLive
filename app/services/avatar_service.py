"""
Avatar fetching, caching (memory + disk) and RGBA thumbnail generation for
TikTok user avatars. Used by both the live TikTok event pipeline
(tiktok_service) and the HTTP avatar endpoints (routers/avatar.py).
"""
import asyncio
import json
import os
import time
import base64
from io import BytesIO

import httpx
from PIL import Image

from app.config import settings
from app.core.security import is_valid_tiktok_cdn_url

# username/uid -> avatar URL
avatar_cache: dict[str, str] = {}
# username/uid -> (raw_bytes, content_type)
avatar_image_cache: dict[str, tuple[bytes, str]] = {}
# username/uid -> (fetched_at, raw_rgba_bytes)
avatar_rgba_cache: dict[str, tuple[float, bytes]] = {}


def _disk_path(uid: str) -> str:
    return os.path.join(settings.AVATAR_CACHE_DIR, f"{uid}.jpg")


def get_disk_cache(uid: str) -> bytes | None:
    path = _disk_path(uid)
    if os.path.exists(path):
        age = time.time() - os.path.getmtime(path)
        if age < settings.AVATAR_CACHE_TTL:
            with open(path, "rb") as f:
                return f.read()
    return None


def save_disk_cache(uid: str, data: bytes) -> None:
    try:
        with open(_disk_path(uid), "wb") as f:
            f.write(data)
    except Exception as e:
        print(f"[Avatar] Disk save failed @{uid}: {e}")


def clear_cache(username: str) -> None:
    avatar_rgba_cache.pop(username, None)
    avatar_image_cache.pop(username, None)
    avatar_cache.pop(username, None)
    path = _disk_path(username)
    if os.path.exists(path):
        os.remove(path)


async def precache_avatar(uid: str, url: str, is_streamer: bool = False) -> None:
    from app.services import tiktok_service  # local import avoids import cycle

    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=True) as c:
            r = await c.get(url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; RoLive/1.0)",
                "Referer": "https://www.tiktok.com/",
            })
            if r.is_success:
                content_type = r.headers.get("content-type", "image/jpeg")
                avatar_image_cache[uid] = (r.content, content_type)
                save_disk_cache(uid, r.content)
                print(f"[Avatar] Pre-cached @{uid}")
                if is_streamer:
                    await tiktok_service.push_to_roblox({
                        "type": "streamer_connected",
                        "username": uid,
                        "streamerAvatar": url,
                    })
            else:
                print(f"[Avatar] Fetch failed @{uid}: status={r.status_code}")
    except Exception as e:
        print(f"[Avatar] Pre-cache failed @{uid}: {e}")


async def fetch_avatar_url_from_api(username: str) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as c:
            r = await c.get(
                "https://www.tiktok.com/api/user/detail/",
                params={
                    "uniqueId": username,
                    "aid": "1988",
                    "app_language": "en",
                    "device_platform": "web_pc",
                },
                headers={
                    "User-Agent": settings.BROWSER_USER_AGENT,
                    "Referer": "https://www.tiktok.com/",
                    "Accept": "application/json",
                },
            )
            print(f"[Avatar] API status: {r.status_code}")
            if r.is_success:
                data = r.json()
                user = data.get("userInfo", {}).get("user", {})
                return (
                    user.get("avatarMedium")
                    or user.get("avatarThumb")
                    or user.get("avatarLarger")
                )
    except Exception as e:
        print(f"[Avatar] API failed @{username}: {e}")
    return None


async def fetch_avatar_url_from_profile_page(username: str) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as c:
            r = await c.get(
                f"https://www.tiktok.com/@{username}",
                headers={
                    "User-Agent": settings.BROWSER_USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9",
                    "Referer": "https://www.tiktok.com/",
                },
            )
        print(f"[Avatar] Profile page status: {r.status_code}")
        if not r.is_success:
            return None

        match = settings.REHYDRATION_RE.search(r.text)
        if not match:
            print(f"[Avatar] Profile page has no rehydration data @{username} (likely blocked/captcha)")
            return None

        data = json.loads(match.group(1))
        scope = data.get("__DEFAULT_SCOPE__", {})
        user = scope.get("webapp.user-detail", {}).get("userInfo", {}).get("user", {})
        return (
            user.get("avatarLarger")
            or user.get("avatarMedium")
            or user.get("avatarThumb")
        )
    except Exception as e:
        print(f"[Avatar] Profile page failed @{username}: {e}")
    return None


async def fetch_avatar_without_live(username: str, sess: dict) -> None:
    """Best-effort avatar prefetch for a session that hasn't connected to the live room yet."""
    if username in avatar_image_cache:
        print(f"[Avatar] Memory cache hit @{username}")
        return

    data = get_disk_cache(username)
    if data:
        avatar_image_cache[username] = (data, "image/jpeg")
        print(f"[Avatar] Disk cache hit @{username}")
        return

    source = "API"
    avatar_url = await fetch_avatar_url_from_api(username)

    if not avatar_url:
        source = "profile page"
        avatar_url = await fetch_avatar_url_from_profile_page(username)

    if avatar_url:
        avatar_cache[username] = avatar_url
        sess["profilePictureUrl"] = avatar_url
        await precache_avatar(username, avatar_url)
        print(f"[Avatar] Fetched via {source} @{username}")
        return

    print(f"[Avatar] All methods failed @{username}")


def extract_avatar(user_obj) -> str | None:
    """Pulls the best available avatar URL off a TikTokLive user payload."""
    if not user_obj:
        return None
    for attr in ("avatar_thumb", "avatar_medium", "avatar", "avatar_larger"):
        obj = getattr(user_obj, attr, None)
        if obj:
            urls = getattr(obj, "url_list", [])
            if urls:
                return urls[-1]
    return None


def cache_from_event_user(user_obj) -> None:
    """Caches + kicks off a pre-cache for the avatar on a live gift/like/chat/follow event."""
    if not user_obj:
        return
    uid = (
        getattr(user_obj, "unique_id", "")
        or getattr(user_obj, "uniqueId", "")
        or ""
    ).lower().lstrip("@")
    if not uid or uid in avatar_cache:
        return
    url = extract_avatar(user_obj)
    if url:
        avatar_cache[uid] = url
        print(f"[Avatar] Cached @{uid}: {url[:80]}")
        loop = asyncio.get_event_loop()
        loop.create_task(precache_avatar(uid, url))


async def fetch_avatar_data(username: str, sessions: dict) -> tuple[bytes, str] | tuple[None, None]:
    """Returns (raw_bytes, content_type) for an avatar: memory -> disk -> network."""
    if username in avatar_image_cache:
        return avatar_image_cache[username]

    data = get_disk_cache(username)
    if data:
        avatar_image_cache[username] = (data, "image/jpeg")
        print(f"[Avatar] Disk cache hit (direct) @{username}")
        return data, "image/jpeg"

    sess = sessions.get(username)
    avatar_url = (sess.get("profilePictureUrl") if sess else None) or avatar_cache.get(username)
    if not avatar_url:
        return None, None

    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=True) as c:
            r = await c.get(avatar_url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; RoLive/1.0)",
                "Referer": "https://www.tiktok.com/",
            })
            if r.is_success:
                content_type = r.headers.get("content-type", "image/jpeg")
                avatar_image_cache[username] = (r.content, content_type)
                save_disk_cache(username, r.content)
                return r.content, content_type
    except Exception as e:
        print(f"[Avatar] Direct fetch failed @{username}: {e}")

    return None, None


def _to_rgba_thumbnail(data: bytes) -> bytes:
    with Image.open(BytesIO(data)) as source:
        image = source.convert("RGBA")
        image.thumbnail((settings.AVATAR_SIZE, settings.AVATAR_SIZE), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (settings.AVATAR_SIZE, settings.AVATAR_SIZE), (0, 0, 0, 0))
        x = (settings.AVATAR_SIZE - image.width) // 2
        y = (settings.AVATAR_SIZE - image.height) // 2
        canvas.alpha_composite(image, (x, y))
        return canvas.tobytes()


async def get_avatar_rgba(username: str, sessions: dict, fallback_url: str = "") -> bytes:
    """Returns raw RGBA bytes (AVATAR_SIZE x AVATAR_SIZE). Raises ValueError on miss/failure."""
    cached = avatar_rgba_cache.get(username)
    if cached and time.time() - cached[0] < settings.AVATAR_RGBA_CACHE_TTL:
        return cached[1]

    data, _ = await fetch_avatar_data(username, sessions)

    if not data and is_valid_tiktok_cdn_url(fallback_url):
        try:
            async with httpx.AsyncClient(timeout=8, follow_redirects=True) as c:
                r = await c.get(fallback_url, headers={
                    "User-Agent": "Mozilla/5.0 (compatible; RoLive/1.0)",
                    "Referer": "https://www.tiktok.com/",
                })
                if r.is_success:
                    data = r.content
                    avatar_image_cache[username] = (data, "image/jpeg")
                    save_disk_cache(username, data)
        except Exception:
            pass

    if not data:
        raise ValueError("avatar_not_found")

    try:
        raw_rgba = _to_rgba_thumbnail(data)
    except Exception as e:
        print(f"[Avatar RGBA] @{username}: {e}")
        raise ValueError("conversion_failed")

    avatar_rgba_cache[username] = (time.time(), raw_rgba)
    return raw_rgba


async def embed_avatar_rgba_base64(username: str, sessions: dict) -> str:
    """Base64 RGBA avatar helper (kept for parity with the original main.py; not wired to a route)."""
    data, _ = await fetch_avatar_data(username, sessions)
    if not data:
        return ""
    try:
        return base64.b64encode(_to_rgba_thumbnail(data)).decode()
    except Exception:
        return ""
