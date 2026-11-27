from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .db import connect, insert_x_post
from .textutil import keywords

DATE_FIELDS = [
    "date", "time", "timestamp", "created_at", "created at", "posted at", "posted_at",
    "post date", "post_date", "tweet date", "tweet_date", "date/time", "datetime",
]
TEXT_FIELDS = ["text", "tweet", "content", "post", "body", "tweet text", "post text", "message", "full text"]
IMPRESSION_FIELDS = [
    "impressions", "views", "view count", "view_count", "tweet impressions", "impression count",
    "impression_count", "total impressions", "total_impressions",
]
ENGAGEMENT_FIELDS = ["engagements", "total engagements", "total_engagements", "interactions", "engagement count"]
LIKE_FIELDS = ["likes", "favorites", "favorite count", "favorites count", "like count", "like_count", "favorite_count"]
REPLY_FIELDS = ["replies", "reply count", "reply_count", "replies count"]
REPOST_FIELDS = ["reposts", "retweets", "retweet count", "retweet_count", "repost count", "repost_count", "shares"]
TOPIC_FIELDS = ["topic", "topics", "hashtag", "hashtags", "tags", "category"]
FORMAT_FIELDS = ["format", "type", "post type", "post_type", "tweet type"]

NUMBER_RE = re.compile(r"[-+]?[0-9]*\.?[0-9]+")
HASHTAG_RE = re.compile(r"#([A-Za-z0-9_]+)")
LINK_RE = re.compile(r"https?://\S+")


def _norm_header(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").strip().lower())


def _find_field(row: dict[str, str], aliases: list[str]) -> str | None:
    normalized = {_norm_header(k): v for k, v in row.items()}
    for alias in aliases:
        if _norm_header(alias) in normalized:
            return normalized[_norm_header(alias)]
    # Fuzzy: alias substring in header. Do not match header substring inside alias;
    # e.g. a `tweet` column must not satisfy `tweet type`.
    for key, value in normalized.items():
        for alias in aliases:
            a = _norm_header(alias)
            if a and a in key:
                return value
    return None


def parse_number(value: Any) -> float:
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "").replace("%", "")
    if not text:
        return 0.0
    mult = 1.0
    if text.lower().endswith("k"):
        mult = 1_000.0
        text = text[:-1]
    elif text.lower().endswith("m"):
        mult = 1_000_000.0
        text = text[:-1]
    match = NUMBER_RE.search(text)
    if not match:
        return 0.0
    try:
        return float(match.group(0)) * mult
    except ValueError:
        return 0.0


def parse_date(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    # X sometimes exports "2024-01-02 03:04:05 +0000" or "Jan 2, 2024".
    candidates = [text, text.replace("Z", "+00:00")]
    for candidate in candidates:
        try:
            dt = datetime.fromisoformat(candidate)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()
        except ValueError:
            pass
    for fmt in ("%Y-%m-%d %H:%M:%S %z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%m/%d/%Y", "%b %d, %Y", "%B %d, %Y", "%Y/%m/%d"):
        try:
            dt = datetime.strptime(text, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat()
        except ValueError:
            continue
    return text


def infer_topic(text: str, explicit: str | None = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip().lower()
    tags = HASHTAG_RE.findall(text)
    if tags:
        return tags[0].lower()
    kws = keywords(text, keep_numbers=False)
    return kws[0].lower() if kws else "general"


def infer_format(text: str, explicit: str | None = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip().lower()
    lower = text.lower()
    if re.search(r"(^|\s)(1/|1\.|🧵|thread:|thread\s)", lower):
        return "thread"
    if "?" in text:
        return "question"
    if LINK_RE.search(text):
        return "link"
    if len(HASHTAG_RE.findall(text)) >= 3:
        return "hashtag-heavy"
    if len(text) < 100:
        return "short"
    if len(text) > 280:
        return "long"
    return "medium"


def normalize_row(row: dict[str, str]) -> dict[str, Any]:
    text = (_find_field(row, TEXT_FIELDS) or "").strip()
    date = parse_date(_find_field(row, DATE_FIELDS) or "")
    impressions = parse_number(_find_field(row, IMPRESSION_FIELDS) or 0)
    likes = parse_number(_find_field(row, LIKE_FIELDS) or 0)
    replies = parse_number(_find_field(row, REPLY_FIELDS) or 0)
    reposts = parse_number(_find_field(row, REPOST_FIELDS) or 0)
    explicit_engagements = _find_field(row, ENGAGEMENT_FIELDS)
    engagements = parse_number(explicit_engagements) if explicit_engagements not in (None, "") else likes + replies + reposts
    topic = infer_topic(text, _find_field(row, TOPIC_FIELDS))
    fmt = infer_format(text, _find_field(row, FORMAT_FIELDS))
    return {
        "date": date,
        "text": text,
        "impressions": impressions,
        "engagements": engagements,
        "likes": likes,
        "replies": replies,
        "reposts": reposts,
        "topic": topic,
        "format": fmt,
        "raw_json": json.dumps(row, sort_keys=True),
    }


def read_x_csv(path: str | Path) -> list[dict[str, Any]]:
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV not found: {csv_path}")
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            return []
        rows: list[dict[str, Any]] = []
        for row in reader:
            clean = {str(k): ("" if v is None else str(v)) for k, v in row.items() if k is not None}
            post = normalize_row(clean)
            if not post["text"] and post["impressions"] == 0 and post["likes"] == 0 and post["replies"] == 0 and post["reposts"] == 0:
                continue
            rows.append(post)
    return rows


def import_x_csv(path: str | Path) -> int:
    posts = read_x_csv(path)
    conn = connect()
    try:
        for post in posts:
            insert_x_post(post, conn)
    finally:
        conn.close()
    return len(posts)
