"""
Roblox-facing lookup endpoint (username -> userId + headshot).
"""
import httpx
from fastapi import APIRouter, HTTPException, Request

router = APIRouter(prefix="/api/roblox", tags=["roblox"])


@router.post("/lookup")
async def roblox_lookup(request: Request):
    body = await request.json()
    username = body.get("username", "")
    if not username:
        raise HTTPException(status_code=400, detail="username required")
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(
                "https://users.roblox.com/v1/usernames/users",
                json={"usernames": [username], "excludeBannedUsers": True},
                headers={"Content-Type": "application/json"},
            )
            if not r.is_success:
                raise HTTPException(status_code=502, detail="Roblox API error")
            data = r.json()
            user = data.get("data", [None])[0]
            if not user:
                raise HTTPException(status_code=404, detail="Roblox username not found")

            avatar = None
            try:
                img = await c.get(
                    f"https://thumbnails.roblox.com/v1/users/avatar-headshot?userIds={user['id']}&size=150x150&format=Png&isCircular=false"
                )
                if img.is_success:
                    avatar = img.json()["data"][0]["imageUrl"]
            except Exception:
                pass

            return {"id": user["id"], "name": user["name"], "avatar": avatar}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to reach Roblox: {e}")
