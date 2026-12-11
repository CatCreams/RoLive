# Location: app/services/avatar.py
import asyncio
import json
import os
import re
import time
from io import BytesIO

from PIL import Image

from app.config import settings
from app.core.http import get_client
from app.core.tasks import spawn

url_cache: dict[str, str] = {}
image_cache: dict[str, tuple[bytes, str]] = {}
rgba_cache: dict[str, tuple[float, bytes]] = {}

_USERNAME_RE = re.compile(r"[\w.]{1,40}")
_CDN_RE = re.compile(settings.TIKTOK_CDN_PATTERN)
_REHYDRATION_RE = re.compile(
    r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>',
    re.S,
)
_AVATAR_ATTRS = ("avatar_thumb", "avatar_medium", "avatar", "avatar_larger")


def normalize(uid: str | None) -> str:
    return (uid or "").lower().lstrip("@")


def is_valid(uid: str) -> bool:
    return bool(_USERNAME_RE.fullmatch(uid))


def is_cdn_url(url: str) -> bool:
    return bool(_CDN_RE.match(url))


def uid_of(user_obj) -> str:
    return normalize(getattr(user_obj, "unique_id", "") or getattr(user_obj, "uniqueId", "") or "")


def extract_url(user_obj) -> str | None:
    if not user_obj:
        return None
    for attr in _AVATAR_ATTRS:
        obj = getattr(user_obj, attr, None)
        if obj:
            urls = getattr(obj, "url_list", [])
            if urls:
                return urls[-1]
    return None


def url_for(uid: str, user_obj) -> str:
    return url_cache.get(uid) or extract_url(user_obj) or ""


def _disk_path(uid: str) -> str:
    return os.path.join(settings.AVATAR_CACHE_DIR, f"{uid}.jpg")


def _read_disk(uid: str) -> bytes | None:
    path = _disk_path(uid)
    if not os.path.exists(path):
        return None
    if time.time() - os.path.getmtime(path) >= settings.AVATAR_CACHE_TTL:
        return None
    with open(path, "rb") as f:
        return f.read()


def _write_disk(uid: str, data: bytes) -> None:
    try:
        os.makedirs(settings.AVATAR_CACHE_DIR, exist_ok=True)
        with open(_disk_path(uid), "wb") as f:
            f.write(data)
    except OSError as e:
        print(f"[Avatar] Disk save failed @{uid}: {e}")


def invalidate(uid: str) -> None:
    rgba_cache.pop(uid, None)
    image_cache.pop(uid, None)
    path = _disk_path(uid)
    if os.path.exists(path):
        os.remove(path)


def forget(uid: str) -> None:
    invalidate(uid)
    url_cache.pop(uid, None)


async def download(url: str) -> tuple[bytes, str] | None:
    try:
        r = await get_client().get(
            url,
            headers={"User-Agent": settings.BOT_USER_AGENT, "Referer": "https://www.tiktok.com/"},
            timeout=settings.AVATAR_FETCH_TIMEOUT,
        )
    except Exception as e:
        print(f"[Avatar] Download failed: {e}")
        return None
    if not r.is_success:
        print(f"[Avatar] Download status={r.status_code}")
        return None
    return r.content, r.headers.get("content-type", "image/jpeg")


async def precache(uid: str, url: str) -> bool:
    result = await download(url)
    if not result:
        return False
    data, content_type = result
    image_cache[uid] = (data, content_type)
    _write_disk(uid, data)
    print(f"[Avatar] Pre-cached @{uid}")
    return True


def remember(user_obj) -> None:
    uid = uid_of(user_obj)
    if not uid or uid in url_cache:
        return
    url = extract_url(user_obj)
    if url:
        url_cache[uid] = url
        print(f"[Avatar] Cached @{uid}: {url[:80]}")
        spawn(precache(uid, url))


async def _url_from_api(username: str) -> str | None:
    try:
        r = await get_client().get(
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
            timeout=10,
        )
        print(f"[Avatar] API status: {r.status_code}")
        if r.is_success:
            user = r.json().get("userInfo", {}).get("user", {})
            return user.get("avatarMedium") or user.get("avatarThumb") or user.get("avatarLarger")
    except Exception as e:
        print(f"[Avatar] API failed @{username}: {e}")
    return None


async def _url_from_profile_page(username: str) -> str | None:
    try:
        r = await get_client().get(
            f"https://www.tiktok.com/@{username}",
            headers={
                "User-Agent": settings.BROWSER_USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": "https://www.tiktok.com/",
            },
            timeout=10,
        )
        print(f"[Avatar] Profile page status: {r.status_code}")
        if not r.is_success:
            return None

        match = _REHYDRATION_RE.search(r.text)
        if not match:
            print(f"[Avatar] Profile page tanpa data rehydration @{username} (kemungkinan diblok/captcha)")
            return None

        scope = json.loads(match.group(1)).get("__DEFAULT_SCOPE__", {})
        user = scope.get("webapp.user-detail", {}).get("userInfo", {}).get("user", {})
        return user.get("avatarLarger") or user.get("avatarMedium") or user.get("avatarThumb")
    except Exception as e:
        print(f"[Avatar] Profile page failed @{username}: {e}")
    return None


async def prefetch_without_live(username: str, sess: dict) -> None:
    if username in image_cache:
        print(f"[Avatar] Memory cache hit @{username}")
        return

    data = _read_disk(username)
    if data:
        image_cache[username] = (data, "image/jpeg")
        print(f"[Avatar] Disk cache hit @{username}")
        return

    source = "API"
    url = await _url_from_api(username)
    if not url:
        source = "profile page"
        url = await _url_from_profile_page(username)

    if not url:
        print(f"[Avatar] All methods failed @{username}")
        return

    url_cache[username] = url
    sess["profilePictureUrl"] = url
    await precache(username, url)
    print(f"[Avatar] Fetched via {source} @{username}")


async def get_image(uid: str) -> tuple[bytes, str] | None:
    cached = image_cache.get(uid)
    if cached:
        return cached

    data = _read_disk(uid)
    if data:
        image_cache[uid] = (data, "image/jpeg")
        return image_cache[uid]

    url = url_cache.get(uid)
    if url and await precache(uid, url):
        return image_cache[uid]
    return None


def _to_rgba(data: bytes) -> bytes:
    size = settings.AVATAR_SIZE
    with Image.open(BytesIO(data)) as source:
        image = source.convert("RGBA")
        image.thumbnail((size, size), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        canvas.alpha_composite(image, ((size - image.width) // 2, (size - image.height) // 2))
        return canvas.tobytes()


async def get_rgba(uid: str, fallback_url: str = "") -> bytes | None:
    cached = rgba_cache.get(uid)
    if cached and time.time() - cached[0] < settings.RGBA_CACHE_TTL:
        return cached[1]

    image = await get_image(uid)
    if not image and fallback_url and is_cdn_url(fallback_url):
        if await precache(uid, fallback_url):
            image = image_cache[uid]
    if not image:
        return None

    try:
        raw = await asyncio.to_thread(_to_rgba, image[0])
    except Exception as e:
        print(f"[Avatar RGBA] @{uid}: {e}")
        raise ValueError("Image conversion failed") from e

    rgba_cache[uid] = (time.time(), raw)
    return raw
