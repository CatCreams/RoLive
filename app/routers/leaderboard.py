"""
Leaderboard endpoints: global/per-streamer top gifters, and a manual gift-ingest
endpoint for service-to-service use.
"""
from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.auth import require_api_key
from app.services import gift_service, leaderboard_service

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


def _build_rows(rows: list[dict]) -> list[dict]:
    return [
        {
            "rank": i + 1,
            "uid": row["uid"],
            "name": row["name"],
            "coins": row["total"],
            "avatarUrl": f"/api/avatar/{row['uid']}/rgba",
        }
        for i, row in enumerate(rows)
    ]


@router.get("/global")
async def leaderboard_global(limit: int = 10):
    rows = leaderboard_service.get_top_global(min(limit, 50))
    return _build_rows(rows)


@router.get("/{streamer}")
async def leaderboard_streamer(streamer: str, limit: int = 10):
    streamer = streamer.lower().lstrip("@")
    rows = leaderboard_service.get_top_streamer(streamer, min(limit, 50))
    return _build_rows(rows)


@router.post("/gift", dependencies=[Depends(require_api_key)])
async def leaderboard_add_gift(request: Request):
    body = await request.json()
    uid = (body.get("uid") or "").lower().strip()
    name = body.get("name") or uid
    streamer = (body.get("streamer") or "").lower().strip()
    gift_id = str(body.get("giftId") or "")
    count = int(body.get("count") or 1)

    if not uid or not streamer:
        raise HTTPException(status_code=400, detail="uid and streamer required")

    coins = gift_service.get_coins(gift_id, count)
    if coins <= 0:
        coins = count

    leaderboard_service.add_gift(uid, name, streamer, coins)
    return {"ok": True, "coins": coins}
