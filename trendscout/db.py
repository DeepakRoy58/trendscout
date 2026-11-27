from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any

from .config import db_path, get_config
from .models import Item

SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    fetched_at INTEGER NOT NULL,
    ttl_seconds INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    score REAL NOT NULL,
    comments INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    topic TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    UNIQUE(source, url, topic, fetched_at)
);

CREATE INDEX IF NOT EXISTS idx_items_history ON items(source, url, topic, fetched_at);
CREATE INDEX IF NOT EXISTS idx_items_topic ON items(topic, source);

CREATE TABLE IF NOT EXISTS x_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    text TEXT NOT NULL,
    impressions REAL NOT NULL DEFAULT 0,
    engagements REAL NOT NULL DEFAULT 0,
    likes REAL NOT NULL DEFAULT 0,
    replies REAL NOT NULL DEFAULT 0,
    reposts REAL NOT NULL DEFAULT 0,
    topic TEXT NOT NULL DEFAULT '',
    format TEXT NOT NULL DEFAULT '',
    raw_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(date, text, impressions, likes, replies, reposts)
);
"""


def connect(path: Path | None = None) -> sqlite3.Connection:
    db_file = path or db_path(get_config())
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(path: Path | None = None) -> None:
    with connect(path) as conn:
        conn.executescript(SCHEMA)


def cache_get(key: str, conn: sqlite3.Connection | None = None) -> str | None:
    own = conn is None
    c = conn or connect()
    try:
        row = c.execute("SELECT value, fetched_at, ttl_seconds FROM cache WHERE key=?", (key,)).fetchone()
        if row is None:
            return None
        if time.time() - int(row["fetched_at"]) > int(row["ttl_seconds"]):
            return None
        return str(row["value"])
    finally:
        if own:
            c.close()


def cache_set(key: str, value: str, ttl_seconds: int, conn: sqlite3.Connection | None = None) -> None:
    own = conn is None
    c = conn or connect()
    try:
        c.execute(
            "INSERT INTO cache(key,value,fetched_at,ttl_seconds) VALUES(?,?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, fetched_at=excluded.fetched_at, ttl_seconds=excluded.ttl_seconds",
            (key, value, int(time.time()), int(ttl_seconds)),
        )
        c.commit()
    finally:
        if own:
            c.close()


def store_items(items: list[Item], conn: sqlite3.Connection | None = None) -> None:
    own = conn is None
    c = conn or connect()
    try:
        c.executemany(
            "INSERT OR IGNORE INTO items(source,title,url,score,comments,created_at,topic,fetched_at) "
            "VALUES(?,?,?,?,?,?,?,?)",
            [
                (
                    i.source,
                    i.title,
                    i.url,
                    float(i.score),
                    int(i.comments),
                    i.created_at,
                    i.topic,
                    i.fetched_at,
                )
                for i in items
            ],
        )
        c.commit()
    finally:
        if own:
            c.close()


def history_for(source: str, url: str, topic: str, before_iso: str, conn: sqlite3.Connection | None = None) -> list[Item]:
    own = conn is None
    c = conn or connect()
    try:
        rows = c.execute(
            "SELECT * FROM items WHERE source=? AND url=? AND topic=? AND fetched_at<? ORDER BY fetched_at DESC LIMIT 1",
            (source, url, topic, before_iso),
        ).fetchall()
        return [Item.from_dict(dict(r)) for r in rows]
    finally:
        if own:
            c.close()


def insert_x_post(post: dict[str, Any], conn: sqlite3.Connection | None = None) -> None:
    own = conn is None
    c = conn or connect()
    try:
        c.execute(
            "INSERT OR REPLACE INTO x_posts(date,text,impressions,engagements,likes,replies,reposts,topic,format,raw_json) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                post["date"],
                post["text"],
                float(post["impressions"]),
                float(post["engagements"]),
                float(post["likes"]),
                float(post["replies"]),
                float(post["reposts"]),
                post.get("topic", ""),
                post.get("format", ""),
                post.get("raw_json", "{}"),
            ),
        )
        c.commit()
    finally:
        if own:
            c.close()


def list_x_posts(conn: sqlite3.Connection | None = None) -> list[dict[str, Any]]:
    own = conn is None
    c = conn or connect()
    try:
        rows = c.execute("SELECT * FROM x_posts ORDER BY date DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        if own:
            c.close()
