from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from typing import Any

from ..config import cache_ttl_seconds, get_config, topic_config
from ..db import cache_get, cache_set
from ..http import cached_get_json, post_json
from ..models import Item, utc_now_iso
from .base import note_skipped

SOURCE = "reddit"
OAUTH_TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
OAUTH_API_BASE = "https://oauth.reddit.com"


def _required_env() -> tuple[str, str, str, str] | None:
    client_id = os.environ.get("REDDIT_CLIENT_ID", "").strip()
    client_secret = os.environ.get("REDDIT_CLIENT_SECRET", "").strip()
    username = os.environ.get("REDDIT_USERNAME", "").strip()
    password = os.environ.get("REDDIT_PASSWORD", "").strip()
    if not all([client_id, client_secret, username, password]):
        return None
    return client_id, client_secret, username, password


def _access_token(client_id: str, client_secret: str, username: str, password: str, user_agent: str) -> str:
    key = f"reddit:token:{client_id}:{username}"
    cached = cache_get(key)
    if cached:
        try:
            token = cached if isinstance(cached, str) else ""
            if token and not token.startswith("{"):
                return token
        except Exception:
            pass
    data = post_json(
        OAUTH_TOKEN_URL,
        data={"grant_type": "password", "username": username, "password": password},
        auth=(client_id, client_secret),
        headers={"User-Agent": user_agent},
    )
    token = str(data.get("access_token", ""))
    if not token:
        raise RuntimeError("Reddit OAuth returned no access_token")
    expires = int(data.get("expires_in", 3600))
    cache_set(key, token, max(60, expires - 60))
    return token


def _created_at(post: dict[str, Any]) -> str:
    ts = post.get("created_utc")
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).replace(microsecond=0).isoformat()
    return utc_now_iso()


def _post_url(post: dict[str, Any]) -> str:
    permalink = post.get("permalink")
    if permalink:
        return f"https://www.reddit.com{permalink}"
    return str(post.get("url") or "")


def fetch(topic: str) -> list[Item]:
    """Reddit official API with free OAuth script app. Skip if keys are missing."""
    env = _required_env()
    if env is None:
        note_skipped(
            SOURCE,
            "missing REDDIT_CLIENT_ID/REDDIT_CLIENT_SECRET/REDDIT_USERNAME/REDDIT_PASSWORD; "
            "create a free Reddit script app; see SETUP_TODO.md",
        )
        return []
    client_id, client_secret, username, password = env
    cfg = get_config()
    user_agent = os.environ.get("REDDIT_USER_AGENT", "trendscout/0.1 (personal use)").strip() or "trendscout/0.1 (personal use)"
    limit = int((cfg.get("reddit", {}) or {}).get("limit", 25))
    subreddits = [str(s).strip() for s in topic_config(topic, cfg).get("subreddits", []) or [] if str(s).strip()]
    if not subreddits:
        note_skipped(SOURCE, f"no subreddits listed for topic '{topic}' in config.yaml")
        return []

    try:
        token = _access_token(client_id, client_secret, username, password, user_agent)
    except Exception as exc:  # noqa: BLE001
        note_skipped(SOURCE, f"Reddit OAuth failed: {exc}")
        return []

    fetched_at = utc_now_iso()
    seen: set[str] = set()
    items: list[Item] = []
    headers = {"Authorization": f"bearer {token}", "User-Agent": user_agent}
    for subreddit in subreddits:
        for listing in ("hot", "rising"):
            url = f"{OAUTH_API_BASE}/r/{subreddit}/{listing}"
            try:
                data = cached_get_json(
                    url,
                    params={"limit": limit},
                    headers=headers,
                    cache_key=f"reddit:{subreddit}:{listing}:{limit}",
                    ttl_seconds=cache_ttl_seconds(cfg),
                )
            except Exception as exc:  # noqa: BLE001
                note_skipped(SOURCE, f"r/{subreddit} {listing} failed: {exc}")
                continue
            for child in (data.get("data", {}) or {}).get("children", []) or []:
                post = child.get("data", {}) or {}
                post_id = str(post.get("id") or _post_url(post))
                if not post_id or post_id in seen:
                    continue
                seen.add(post_id)
                title = str(post.get("title") or "").strip()
                if not title:
                    continue
                items.append(
                    Item(
                        source=SOURCE,
                        title=title,
                        url=_post_url(post),
                        score=float(post.get("score") or 0),
                        comments=int(post.get("num_comments") or 0),
                        created_at=_created_at(post),
                        topic=topic,
                        fetched_at=fetched_at,
                    )
                )
            time.sleep(0.1)
    items.sort(key=lambda i: i.score, reverse=True)
    return items
