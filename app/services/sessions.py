# Location: app/services/sessions.py
import time
import uuid
from collections import deque

from app.config import settings
from app.core.tasks import spawn
from app.services import roblox

queue: deque[dict] = deque(maxlen=settings.MAX_QUEUE)
sessions: dict[str, dict] = {}


def normalize(username: str) -> str:
    return username.lstrip("@").lower()


def get(username: str) -> dict | None:
    return sessions.get(normalize(username))


def create(username: str) -> dict:
    sess = {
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
    sessions[normalize(username)] = sess
    return sess


def pause(username: str) -> bool:
    sess = get(username)
    if not sess:
        return False
    sess["paused"] = True
    return True


def resume(username: str) -> bool:
    sess = get(username)
    if not sess:
        return False
    sess["paused"] = False
    return True


def enqueue(username: str, type_: str, payload: dict) -> dict | None:
    sess = sessions.get(username)
    if not sess or sess["paused"]:
        return None

    event = {
        "eventId": str(uuid.uuid4()),
        "type": type_,
        "username": username,
        "timestamp": int(time.time()),
        **payload,
    }
    queue.append(event)
    sess["stats"][type_] = sess["stats"].get(type_, 0) + 1
    roblox.enqueue_push(event)
    return event


def poll(limit: int) -> list[dict]:
    items = []
    while queue and len(items) < limit:
        items.append(queue.popleft())
    return items


def peek(
    limit: int,
    username: str | None = None,
    type_: str | None = None,
) -> list[dict]:
    events = list(queue)
    if username:
        events = [e for e in events if e["username"] == username]
    if type_:
        events = [e for e in events if e["type"] == type_]
    return events[-limit:]


async def disconnect(username: str | None = None) -> None:
    targets = [normalize(username)] if username else list(sessions)
    for user in targets:
        sess = sessions.pop(user, None)
        if not sess:
            continue
        client, task = sess.get("client"), sess.get("task")
        if client:
            spawn(client.disconnect())
        elif task and not task.done():
            task.cancel()


def list_sessions() -> list[dict]:
    return [
        {
            "username": user,
            "connected": sess["connected"],
            "paused": sess["paused"],
            "stats": sess["stats"],
            "joined_at": sess["joined_at"],
            "queueLength": sum(1 for e in queue if e["username"] == user),
            "viewer_count": sess["viewer_count"],
            "profilePictureUrl": f"{settings.BACKEND_URL}/api/avatar/{user}",
            "coverUrl": sess["coverUrl"],
        }
        for user, sess in sessions.items()
    ]


def status() -> dict:
    for user, sess in sessions.items():
        if sess["connected"]:
            return {
                "connected": True,
                "paused": sess["paused"],
                "username": user,
                "queueLength": len(queue),
            }
    return {"connected": False, "paused": False, "username": None, "queueLength": len(queue)}