# Location: app/config.py
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


class Settings:
    API_KEY = _env("API_KEY")
    EULER_API_KEY = _env("EULER_API_KEY")
    ROBLOX_API_KEY = _env("ROBLOX_API_KEY")
    UNIVERSE_ID = _env("UNIVERSE_ID")
    BACKEND_URL = _env("BACKEND_URL")
    PORT = int(_env("PORT", "8080"))

    STATIC_DIR = BASE_DIR / "static"
    DB_PATH = _env("DB_PATH", str(BASE_DIR / "leaderboard.db"))
    AVATAR_CACHE_DIR = _env("AVATAR_CACHE_DIR", str(BASE_DIR / "avatar_cache"))

    MESSAGING_TOPIC = "TikTokEvents"
    PUSH_MAX_RETRY = 3
    PUSH_RETRY_WAIT = 2.0
    PUSH_TIMEOUT = 5

    PUSH_BATCH_INTERVAL = 0.5
    PUSH_BATCH_MAX_EVENTS = 20
    PUSH_BATCH_MAX_CHARS = 1000
    PUSH_RATE_LIMIT = 1
    PUSH_RATE_LIMIT_PERIOD = 2.0

    MAX_QUEUE = 1000
    POLL_DEFAULT = 100
    POLL_MAX = 200
    PEEK_DEFAULT = 100

    AVATAR_CACHE_TTL = 86400
    AVATAR_SIZE = 64
    AVATAR_FETCH_TIMEOUT = 8
    RGBA_CACHE_TTL = 300
    BROWSER_USER_AGENT = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    BOT_USER_AGENT = "Mozilla/5.0 (compatible; RoLive/1.0)"
    TIKTOK_CDN_PATTERN = r"^https://[a-zA-Z0-9\-]+\.tiktokcdn(?:-us|-eu|-sg|-jp)?\.com/"

    EULER_API_URL = "https://api.eulerstream.com"
    GIFT_CACHE_TTL = 86400
    GIFT_STREAK_FINAL_ONLY = True

    TZ_OFFSET_HOURS = int(_env("TZ_OFFSET_HOURS", "7"))
    LOG_RETENTION_DAYS = 14
    PRUNE_INTERVAL = 3600
    LEADERBOARD_DEFAULT_LIMIT = 10
    LEADERBOARD_MAX_LIMIT = 50

    ROBLOX_PLAYING_TTL = 15


settings = Settings()