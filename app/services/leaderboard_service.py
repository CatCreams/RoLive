"""
SQLite-backed gifter leaderboard (global + per-streamer totals).
"""
import sqlite3
import time
from threading import Lock

from app.config import settings

_lock = Lock()


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(str(settings.DB_PATH), check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con


def init() -> None:
    with _conn() as con:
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
        """)
    print(f"[DB] Using database: {settings.DB_PATH}")


def add_gift(uid: str, name: str, streamer: str, coins: int) -> None:
    with _lock:
        with _conn() as con:
            con.execute("""
                INSERT INTO gifters (uid, streamer, name, coins, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(uid, streamer) DO UPDATE SET
                    coins      = coins + excluded.coins,
                    name       = excluded.name,
                    updated_at = excluded.updated_at
            """, (uid, streamer, name, coins, int(time.time())))


def get_top_global(limit: int = 10) -> list[dict]:
    with _conn() as con:
        rows = con.execute("""
            SELECT uid, name, SUM(coins) as total
            FROM gifters
            GROUP BY uid
            ORDER BY total DESC
            LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]


def get_top_streamer(streamer: str, limit: int = 10) -> list[dict]:
    with _conn() as con:
        rows = con.execute("""
            SELECT uid, name, coins as total
            FROM gifters
            WHERE streamer = ?
            ORDER BY coins DESC
            LIMIT ?
        """, (streamer, limit)).fetchall()
    return [dict(r) for r in rows]
