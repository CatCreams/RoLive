"""
TikTok Live connection manager: owns sessions, the outbound event queue,
and the push to Roblox MessagingService. Wires TikTokLive's events into
the event queue.
"""
import asyncio
import json
import os
import time
import uuid

import httpx
from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent, DisconnectEvent, GiftEvent, LikeEvent

try:
    from TikTokLive.events import FollowEvent
except ImportError:
    FollowEvent = None

try:
    from TikTokLive.events import RoomUserSeqEvent
except ImportError:
    RoomUserSeqEvent = None

try:
    from TikTokLive.events import CommentEvent
except ImportError:
    try:
        from TikTokLive.events import ChatEvent as CommentEvent
    except ImportError:
        CommentEvent = None

from app.config import settings
from app.services import avatar_service, gift_service, leaderboard_service

event_queue: list[dict] = []
sessions: dict[str, dict] = {}

_queue_lock = asyncio.Lock()
session_lock = asyncio.Lock()  # exposed: routers/session.py guards connect() with this


async def push_to_roblox(event: dict, attempt: int = 1) -> None:
    if not settings.ROBLOX_API_KEY or not settings.UNIVERSE_ID:
        return

    try:
        async with httpx.AsyncClient(timeout=5) as c:
            resp = await c.post(
                f"https://apis.roblox.com/messaging-service/v1/universes/{settings.UNIVERSE_ID}/topics/{settings.MESSAGING_TOPIC}",
                headers={
                    "x-api-key": settings.ROBLOX_API_KEY,
                    "Content-Type": "application/json",
                },
                json={"message": json.dumps(event)},
            )
            if resp.status_code == 429 or resp.status_code >= 500:
                raise Exception(f"status={resp.status_code}")
            if resp.status_code >= 400:
                print(f"[Push] Error: {resp.status_code} {resp.text[:100]}")
                return
    except Exception as e:
        print(f"[Push] Attempt {attempt} failed: {e}")
        if attempt < settings.PUSH_MAX_RETRY:
            await asyncio.sleep(settings.PUSH_RETRY_WAIT * attempt)
            await push_to_roblox(event, attempt + 1)


async def enqueue(username: str, type_: str, payload: dict) -> None:
    sess = sessions.get(username)
    if sess and sess.get("paused"):
        return

    event = {
        "eventId": str(uuid.uuid4()),
        "type": type_,
        "username": username,
        "timestamp": int(time.time()),
        **payload,
    }

    async with _queue_lock:
        event_queue.append(event)
        if len(event_queue) > settings.MAX_QUEUE:
            event_queue.pop(0)

    if username in sessions:
        sessions[username]["stats"][type_] = sessions[username]["stats"].get(type_, 0) + 1

    loop = asyncio.get_event_loop()
    loop.create_task(push_to_roblox(event))


async def _run(username: str) -> None:
    sess = sessions.get(username)
    if not sess:
        return

    from TikTokLive.client.web.web_settings import WebDefaults
    WebDefaults.tiktok_sign_api_key = settings.EULER_API_KEY

    asyncio.create_task(avatar_service.fetch_avatar_without_live(username, sess))

    client = TikTokLiveClient(unique_id=username)
    sess["client"] = client

    @client.on(ConnectEvent)
    async def on_connect(event):
        sess["connected"] = True
        sess["joined_at"] = time.time()
        print(f"[TikTok] Connected: @{username}")

        try:
            if client.room_info:
                owner = client.room_info.get("owner", {})

                avatar_url = None
                for key, list_key in [("avatarThumb", "urlList"), ("avatar_thumb", "url_list"), ("avatarMedium", "urlList")]:
                    obj = owner.get(key, {})
                    urls = obj.get(list_key, [])
                    if urls:
                        avatar_url = urls[-1]
                        break

                if avatar_url:
                    avatar_service.avatar_cache[username] = avatar_url
                    sess["profilePictureUrl"] = avatar_url
                    print(f"[Avatar] Got @{username}: {avatar_url[:80]}")

                    avatar_service.avatar_image_cache.pop(username, None)
                    disk_path = os.path.join(settings.AVATAR_CACHE_DIR, f"{username}.jpg")
                    if os.path.exists(disk_path):
                        os.remove(disk_path)

                    loop = asyncio.get_event_loop()
                    loop.create_task(avatar_service.precache_avatar(username, avatar_url, is_streamer=True))

                cover_url = None
                for key, list_key in [("coverUrl", "urlList"), ("roomCover", "urlList")]:
                    obj = owner.get(key, {})
                    urls = obj.get(list_key, [])
                    if urls:
                        cover_url = urls[-1]
                        break

                if cover_url:
                    sess["coverUrl"] = cover_url

        except Exception as e:
            print(f"[Avatar] room_info error @{username}: {e}")

    @client.on(DisconnectEvent)
    async def on_disconnect(event):
        sess["connected"] = False
        print(f"[TikTok] Disconnected: @{username}")

    if RoomUserSeqEvent:
        @client.on(RoomUserSeqEvent)
        async def on_viewers(event):
            vc = getattr(event, "total", None)
            if vc is not None:
                sess["viewer_count"] = max(0, int(vc))

    @client.on(GiftEvent)
    async def on_gift(event):
        avatar_service.cache_from_event_user(getattr(event, "user", None))
        is_final = (not event.gift.streakable) or (not event.streaking)
        sender_uid = (getattr(event.user, "unique_id", "") or "").lower().lstrip("@")

        gift_name = (
            getattr(event.gift, "name", None)
            or getattr(event.gift.info, "name", None)
            or "unknown"
        )
        gift_id = str(
            getattr(event.gift, "id", None)
            or getattr(event.gift.info, "id", None)
            or "0"
        )
        count = event.repeat_count or 1
        sender_avatar = (
            avatar_service.avatar_cache.get(sender_uid)
            or avatar_service.extract_avatar(getattr(event, "user", None))
            or ""
        )

        if is_final and sender_uid:
            coins = gift_service.get_coins(gift_id, count)
            if coins <= 0:
                info = getattr(event.gift, "info", None)
                per_item = (
                    getattr(info, "diamond_count", 0)
                    or getattr(event.gift, "diamond_count", 0)
                    or 0
                )
                coins = per_item * count if per_item else count

            loop = asyncio.get_event_loop()
            loop.create_task(asyncio.to_thread(
                leaderboard_service.add_gift,
                sender_uid,
                event.user.nickname or sender_uid,
                username,
                coins,
            ))

        await enqueue(
            username,
            "gift",
            {
                "giftId": gift_id,
                "giftName": gift_name,
                "count": count,
                "isFinal": is_final,
                "sender": event.user.nickname or "unknown",
                "senderUid": sender_uid,
                "senderAvatar": sender_avatar,
            },
        )

    @client.on(LikeEvent)
    async def on_like(event):
        avatar_service.cache_from_event_user(getattr(event, "user", None))
        sender_uid = (getattr(event.user, "unique_id", "") or "").lower().lstrip("@")
        sender_avatar = (
            avatar_service.avatar_cache.get(sender_uid)
            or avatar_service.extract_avatar(getattr(event, "user", None))
            or ""
        )

        await enqueue(
            username,
            "like",
            {
                "count": event.count or 1,
                "sender": event.user.nickname or "unknown",
                "senderUid": sender_uid,
                "senderAvatar": sender_avatar,
            },
        )

    if FollowEvent:
        @client.on(FollowEvent)
        async def on_follow(event):
            avatar_service.cache_from_event_user(getattr(event, "user", None))
            sender_uid = (getattr(event.user, "unique_id", "") or "").lower().lstrip("@")
            sender_avatar = (
                avatar_service.avatar_cache.get(sender_uid)
                or avatar_service.extract_avatar(getattr(event, "user", None))
                or ""
            )

            await enqueue(
                username,
                "follow",
                {
                    "sender": getattr(event.user, "nickname", "unknown") or "unknown",
                    "senderUid": sender_uid,
                    "senderAvatar": sender_avatar,
                },
            )

    if CommentEvent:
        @client.on(CommentEvent)
        async def on_comment(event):
            avatar_service.cache_from_event_user(getattr(event, "user", None))

            msg = getattr(event, "comment", None) or getattr(event, "message", None) or ""
            sender = getattr(event.user, "nickname", "unknown") if hasattr(event, "user") else "unknown"
            sender_uid = (
                (getattr(event.user, "unique_id", "") or "").lower().lstrip("@")
                if hasattr(event, "user") else ""
            )
            sender_avatar = (
                avatar_service.avatar_cache.get(sender_uid)
                or avatar_service.extract_avatar(getattr(event, "user", None))
                or ""
            )

            await enqueue(
                username,
                "chat",
                {
                    "message": msg,
                    "sender": sender,
                    "senderUid": sender_uid,
                    "senderAvatar": sender_avatar,
                },
            )

    try:
        await client.connect(fetch_room_info=True)
    except Exception as e:
        sess["connected"] = False
        print(f"[TikTok] Failed @{username}: {e}")


def connect(username: str) -> None:
    username = username.lstrip("@").lower()

    if username in sessions:
        existing = sessions[username]
        if existing.get("connected") or (existing.get("task") and not existing["task"].done()):
            print(f"[TikTok] @{username} already active")
            return

    sessions[username] = {
        "client": None,
        "connected": False,
        "paused": False,
        "task": None,
        "stats": {"gift": 0, "like": 0, "chat": 0, "follow": 0},
        "joined_at": time.time(),
        "viewer_count": None,
        "profilePictureUrl": None,
        "coverUrl": None,
    }

    loop = asyncio.get_event_loop()
    task = loop.create_task(_run(username))
    sessions[username]["task"] = task


def pause(username: str) -> bool:
    sess = sessions.get(username.lstrip("@").lower())
    if not sess:
        return False
    sess["paused"] = True
    return True


def resume(username: str) -> bool:
    sess = sessions.get(username.lstrip("@").lower())
    if not sess:
        return False
    sess["paused"] = False
    return True


async def disconnect(username: str | None = None) -> None:
    async with session_lock:
        targets = [username.lstrip("@").lower()] if username else list(sessions.keys())
        loop = asyncio.get_event_loop()
        for user in targets:
            sess = sessions.pop(user, None)
            if sess and sess.get("client"):
                loop.create_task(sess["client"].disconnect())


async def poll(limit: int = 100) -> list[dict]:
    async with _queue_lock:
        items = event_queue[:limit]
        del event_queue[:limit]
    return items


def peek(limit: int = 50) -> list[dict]:
    return list(event_queue[-limit:])


def list_sessions() -> list[dict]:
    result = []
    for user, sess in sessions.items():
        result.append({
            "username": user,
            "connected": sess["connected"],
            "paused": sess.get("paused", False),
            "stats": sess["stats"],
            "joined_at": sess.get("joined_at"),
            "queueLength": len([e for e in event_queue if e.get("username") == user]),
            "viewer_count": sess.get("viewer_count"),
            "profilePictureUrl": f"{settings.BACKEND_URL}/api/avatar/{user}",
            "coverUrl": sess.get("coverUrl"),
        })
    return result


def status() -> dict:
    for user, sess in sessions.items():
        if sess["connected"]:
            return {
                "connected": True,
                "paused": sess.get("paused", False),
                "username": user,
                "queueLength": len(event_queue),
            }
    return {
        "connected": False,
        "paused": False,
        "username": None,
        "queueLength": len(event_queue),
    }
