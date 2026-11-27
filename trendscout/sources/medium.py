from __future__ import annotations

from typing import Any

import feedparser

from ..config import cache_ttl_seconds, get_config
from ..http import cached_get_text
from ..models import Item, utc_now_iso
from .base import note_skipped

SOURCE = "medium"


def fetch(topic: str) -> list[Item]:
    cfg = get_config()
    ttl = cache_ttl_seconds(cfg)
    fetched_at = utc_now_iso()
    out: list[Item] = []
    tag = topic.lower().replace(" ", "-") if topic else "programming"
    url = f"https://medium.com/feed/tag/{tag}"
    try:
        text = cached_get_text(url, cache_key=f"medium:{tag}", ttl_seconds=ttl, sleep_seconds=0.5)
    except Exception as exc:
        note_skipped(SOURCE, f"medium feed failed: {exc}")
        return []
    parsed = feedparser.parse(text)
    for entry in parsed.entries or []:
        title = str(entry.get("title", "")).strip()
        link = str(entry.get("link", "")).strip()
        if not title or not link:
            continue
        out.append(
            Item(
                source=SOURCE,
                title=title,
                url=link,
                score=1.0,
                comments=0,
                created_at=fetched_at,
                topic=topic,
                fetched_at=fetched_at,
            )
        )
    return out