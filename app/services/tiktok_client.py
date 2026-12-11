# Location: app/services/tiktok_client.py
import asyncio
import time

from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent, DisconnectEvent, GiftEvent, LikeEvent

from app.config import settings
from app.core.tasks import spawn
from app.db import leaderboard
from app.services import avatar, gifts, roblox, sessions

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

AVATAR_KEYS = [("avatarThumb", "urlList"), ("avatar_thumb", "url_list"), ("avatarMedium", "urlList")]
COVER_KEYS = [("coverUrl", "urlList"), ("roomCover", "urlList")]


def _first_url(owner: dict, candidates: list[tuple[str, str]]) -> str | None:
    for key, list_key in candidates:
        urls = (owner.get(key) or {}).get(list_key) or []
        if urls:
            return urls[-1]
    return None


def _sender(event) -> dict:
    user = getattr(event, "user", None)
    avatar.remember(user)
    uid = avatar.uid_of(user)
    return {
        "sender": getattr(user, "nickname", None) or "unknown",
        "senderUid": uid,
        "senderAvatar": avatar.url_for(uid, user),
    }


async def _announce_streamer(username: str, url: str) -> None:
    if await avatar.precache(username, url):
        await roblox.push_event({
            "type": "streamer_connected",
            "username": username,
            "streamerAvatar": url,
        })


def _register(client: TikTokLiveClient, username: str, sess: dict) -> None:
    @client.on(ConnectEvent)
    async def on_connect(event):
        sess["connected"] = True
        sess["joined_at"] = time.time()
        print(f"[TikTok] Connected: @{username}")

        try:
            if not client.room_info:
                return
            owner = client.room_info.get("owner", {})

            avatar_url = _first_url(owner, AVATAR_KEYS)
            if avatar_url:
                avatar.url_cache[username] = avatar_url
                sess["profilePictureUrl"] = avatar_url
                print(f"[Avatar] Got @{username}: {avatar_url[:80]}")
                avatar.invalidate(username)
                spawn(_announce_streamer(username, avatar_url))

            cover_url = _first_url(owner, COVER_KEYS)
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
            total = getattr(event, "total", None)
            if total is not None:
                sess["viewer_count"] = max(0, int(total))

    @client.on(GiftEvent)
    async def on_gift(event):
        gift = event.gift
        is_final = (not gift.streakable) or (not event.streaking)

        info = getattr(gift, "info", None)
        gift_name = getattr(gift, "name", None) or getattr(info, "name", None) or "unknown"
        gift_id = str(getattr(gift, "id", None) or getattr(info, "id", None) or "0")
        count = event.repeat_count or 1
        sender = _sender(event)

        if is_final and sender["senderUid"]:
            coins = gifts.get_coins(gift_id, count)
            if coins <= 0:
                coins = (getattr(info, "diamond_count", 0) or 0) * count or count

            spawn(asyncio.to_thread(
                leaderboard.add_gift,
                sender["senderUid"],
                getattr(event.user, "nickname", "") or sender["senderUid"],
                username,
                coins,
            ))

        sessions.enqueue(username, "gift", {
            "giftId": gift_id,
            "giftName": gift_name,
            "count": count,
            "isFinal": is_final,
            **sender,
        })

    @client.on(LikeEvent)
    async def on_like(event):
        sessions.enqueue(username, "like", {"count": event.count or 1, **_sender(event)})

    if FollowEvent:
        @client.on(FollowEvent)
        async def on_follow(event):
            sessions.enqueue(username, "follow", _sender(event))

    if CommentEvent:
        @client.on(CommentEvent)
        async def on_comment(event):
            message = getattr(event, "comment", None) or getattr(event, "message", None) or ""
            sessions.enqueue(username, "chat", {"message": message, **_sender(event)})


async def run(username: str) -> None:
    sess = sessions.get(username)
    if not sess:
        return

    from TikTokLive.client.web.web_settings import WebDefaults
    WebDefaults.tiktok_sign_api_key = settings.EULER_API_KEY

    spawn(avatar.prefetch_without_live(username, sess))

    client = TikTokLiveClient(unique_id=username)
    sess["client"] = client
    _register(client, username, sess)

    try:
        await client.connect(fetch_room_info=True)
    except asyncio.CancelledError:
        raise
    except Exception as e:
        sess["connected"] = False
        print(f"[TikTok] Failed @{username}: {e}")


def connect(username: str) -> str:
    username = sessions.normalize(username)
    existing = sessions.get(username)
    if existing and (
        existing["connected"] or (existing["task"] and not existing["task"].done())
    ):
        print(f"[TikTok] @{username} already active")
        return username

    sess = sessions.create(username)
    sess["task"] = spawn(run(username))
    return username
