# Location: app/db/leaderboard.py
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Iterator, Literal, TypedDict

from app.config import settings

Period = Literal["daily", "weekly", "all"]


class Gifter(TypedDict):
    uid: str
    name: str
    total: int


_write_lock = Lock()
_last_prune = 0.0


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    con = sqlite3.connect(settings.DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init() -> None:
    Path(settings.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with _connect() as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript("""
            CREATE TABLE IF NOT EXISTS gifters (
                uid         TEXT NOT NULL,
                streamer    TEXT NOT NULL,
                name        TEXT NOT NULL,
                coins       INTEGER NOT NULL DEFAULT 0,
                updated_at  INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (uid, streamer)
            );
            CREATE INDEX IF NOT EXISTS idx_streamer ON gifters(streamer);
            CREATE INDEX IF NOT EXISTS idx_coins    ON gifters(coins DESC);

            CREATE TABLE IF NOT EXISTS gift_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                uid         TEXT NOT NULL,
                streamer    TEXT NOT NULL,
                name        TEXT NOT NULL,
                coins       INTEGER NOT NULL,
                created_at  INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_log_time          ON gift_log(created_at);
            CREATE INDEX IF NOT EXISTS idx_log_streamer_time ON gift_log(streamer, created_at);
        """)
    prune_log()


def prune_log() -> None:
    global _last_prune
    cutoff = int(time.time()) - settings.LOG_RETENTION_DAYS * 86400
    with _connect() as con:
        con.execute("DELETE FROM gift_log WHERE created_at < ?", (cutoff,))
    _last_prune = time.time()


def _period_start(period: str) -> int | None:
    if period == "all":
        return None
    tz = timezone(timedelta(hours=settings.TZ_OFFSET_HOURS))
    midnight = datetime.now(tz).replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "weekly":
        midnight -= timedelta(days=midnight.weekday())
    return int(midnight.timestamp())


def add_gift(uid: str, name: str, streamer: str, coins: int) -> None:
    now = int(time.time())
    with _write_lock:
        with _connect() as con:
            con.execute(
                """
                INSERT INTO gifters (uid, streamer, name, coins, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(uid, streamer) DO UPDATE SET
                    coins      = coins + excluded.coins,
                    name       = excluded.name,
                    updated_at = excluded.updated_at
                """,
                (uid, streamer, name, coins, now),
            )
            con.execute(
                "INSERT INTO gift_log (uid, streamer, name, coins, created_at) VALUES (?, ?, ?, ?, ?)",
                (uid, streamer, name, coins, now),
            )
        if time.time() - _last_prune > settings.PRUNE_INTERVAL:
            prune_log()


def _top(streamer: str | None, limit: int, period: Period) -> list[Gifter]:
    since = _period_start(period)
    table, time_col = ("gifters", "updated_at") if since is None else ("gift_log", "created_at")

    where: list[str] = []
    params: list[object] = []
    if streamer is not None:
        where.append("streamer = ?")
        params.append(streamer)
    if since is not None:
        where.append(f"{time_col} >= ?")
        params.append(since)
    clause = f"WHERE {' AND '.join(where)}" if where else ""

    sql = f"""
        SELECT uid, name, SUM(coins) AS total, MAX({time_col}) AS last_at
        FROM {table}
        {clause}
        GROUP BY uid
        ORDER BY total DESC, last_at ASC
        LIMIT ?
    """
    params.append(limit)

    with _connect() as con:
        rows = con.execute(sql, params).fetchall()
    return [{"uid": r["uid"], "name": r["name"], "total": r["total"]} for r in rows]


def get_top_global(limit: int = settings.LEADERBOARD_DEFAULT_LIMIT, period: Period = "all") -> list[Gifter]:
    return _top(None, limit, period)


def get_top_streamer(streamer: str, limit: int = settings.LEADERBOARD_DEFAULT_LIMIT, period: Period = "all") -> list[Gifter]:
    return _top(streamer, limit, period)


def list_streamers() -> list[str]:
    with _connect() as con:
        rows = con.execute(
            "SELECT streamer, SUM(coins) AS total FROM gifters GROUP BY streamer ORDER BY total DESC"
        ).fetchall()
    return [r["streamer"] for r in rows]
