# Location: app/routes/avatar.py
import base64

from fastapi import APIRouter, Depends, HTTPException, Response

from app.config import settings
from app.core.security import require_api_key
from app.services import avatar

router = APIRouter(prefix="/api")


def valid_uid(username: str) -> str:
    uid = avatar.normalize(username)
    if not avatar.is_valid(uid):
        raise HTTPException(status_code=400, detail="Invalid username")
    return uid


@router.get("/image-proxy")
async def image_proxy(url: str):
    if not url or not avatar.is_cdn_url(url):
        raise HTTPException(status_code=400, detail="URL tidak valid atau domain tidak diizinkan")
    result = await avatar.download(url)
    if not result:
        raise HTTPException(status_code=502, detail="Gagal fetch gambar dari CDN")
    data, content_type = result
    return Response(data, media_type=content_type, headers={"Cache-Control": "public, max-age=300"})


@router.get("/avatar/{username}")
async def get_avatar(uid: str = Depends(valid_uid)):
    image = await avatar.get_image(uid)
    if not image:
        raise HTTPException(status_code=404, detail="Avatar tidak ditemukan")
    data, content_type = image
    return Response(data, media_type=content_type, headers={"Cache-Control": "public, max-age=3600"})


@router.get("/avatar/{username}/base64")
async def get_avatar_base64(uid: str = Depends(valid_uid)):
    image = await avatar.get_image(uid)
    if not image:
        raise HTTPException(status_code=404, detail="Avatar tidak ditemukan")
    data, content_type = image
    return {"base64": base64.b64encode(data).decode(), "contentType": content_type}


@router.get("/avatar/{username}/rgba")
async def get_avatar_rgba(uid: str = Depends(valid_uid), fallback_url: str = ""):
    try:
        raw = await avatar.get_rgba(uid, fallback_url)
    except ValueError:
        raise HTTPException(status_code=422, detail="Image conversion failed")
    if raw is None:
        raise HTTPException(status_code=404, detail="Avatar not found")
    return Response(
        raw,
        media_type="application/octet-stream",
        headers={
            "X-Image-Width": str(settings.AVATAR_SIZE),
            "X-Image-Height": str(settings.AVATAR_SIZE),
            "Cache-Control": "private, max-age=300",
        },
    )


@router.delete("/avatar/{username}/cache/clear", dependencies=[Depends(require_api_key)])
async def clear_avatar_cache(uid: str = Depends(valid_uid)):
    avatar.forget(uid)
    return {"ok": True, "cleared": uid}
