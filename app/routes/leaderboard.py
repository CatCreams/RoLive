# Location: app/routes/leaderboard.py
import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.config import settings
from app.core.security import require_api_key
from app.db import leaderboard as db
from app.db.leaderboard import Period
from app.services import gifts

router = APIRouter(prefix="/api/leaderboard")


class GiftBody(BaseModel):
    uid: str
    streamer: str
    name: str | None = None
    giftId: str | int | None = None
    count: int = 1


def _present(rows: list[db.Gifter]) -> list[dict]:
    return [
        {
            "rank": i + 1,
            "uid": row["uid"],
            "name": row["name"],
            "coins": row["total"],
            "avatarUrl": f"/api/avatar/{row['uid']}/rgba",
            "avatarImageUrl": f"/api/avatar/{row['uid']}",
        }
        for i, row in enumerate(rows)
    ]


def _limit(value: int) -> int:
    return min(value, settings.LEADERBOARD_MAX_LIMIT)


@router.get("/streamers")
async def streamers():
    return await asyncio.to_thread(db.list_streamers)


@router.get("/global")
async def top_global(
    limit: int = Query(default=settings.LEADERBOARD_DEFAULT_LIMIT, ge=1),
    period: Period = "all",
):
    rows = await asyncio.to_thread(db.get_top_global, _limit(limit), period)
    return _present(rows)


@router.get("/{streamer}")
async def top_streamer(
    streamer: str,
    limit: int = Query(default=settings.LEADERBOARD_DEFAULT_LIMIT, ge=1),
    period: Period = "all",
):
    streamer = streamer.lower().lstrip("@")
    rows = await asyncio.to_thread(db.get_top_streamer, streamer, _limit(limit), period)
    return _present(rows)


@router.post("/gift", dependencies=[Depends(require_api_key)])
async def add_gift(body: GiftBody):
    uid = body.uid.lower().strip()
    streamer = body.streamer.lower().strip()
    if not uid or not streamer:
        raise HTTPException(status_code=400, detail="uid dan streamer required")

    count = max(body.count, 1)
    coins = gifts.get_coins(str(body.giftId or ""), count) or count
    await asyncio.to_thread(db.add_gift, uid, body.name or uid, streamer, coins)
    return {"ok": True, "coins": coins}
