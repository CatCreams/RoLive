# Location: app/main.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.core.http import close_client
from app.core.tasks import spawn
from app.db import leaderboard
from app.routes import avatar, dashboard, events, roblox
from app.routes import leaderboard as leaderboard_routes
from app.routes import sessions as session_routes
from app.services import gifts


@asynccontextmanager
async def lifespan(app: FastAPI):
    leaderboard.init()
    await gifts.fetch_catalog()
    refresher = spawn(gifts.refresh_loop())
    yield
    refresher.cancel()
    await close_client()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=settings.STATIC_DIR), name="static")

for module in (dashboard, session_routes, events, avatar, leaderboard_routes, roblox):
    app.include_router(module.router)
