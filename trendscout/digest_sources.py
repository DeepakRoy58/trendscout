from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

import feedparser

from .category import Category
from .config import PROJECT_ROOT, cache_ttl_seconds, get_config
from .http import USER_AGENT, cached_get_json, cached_get_text
from .models import Item, utc_now_iso

REDDIT_SLEEP_SECONDS = 2.0

@dataclass
class SourceStatus:
    source: str
    ok: bool
    reason: str = ""
    http_code: int = 0
    item_count: int = 0
    latency_ms: int = 0

    def label(self) -> str:
        glyph = "●" if self.ok else "✕" if self.reason else "○"
        return f"{glyph} {self.source}  {self.reason}".rstrip()

def _safe_item(source: str, title: str, url: str, score: float, comments: int, created_at: str, topic: str, fetched_at: str) -> Item | None:
    title = (title or "").strip()
    url = (url or "").strip()
    if not title or not url:
        return None
    return Item(source=source, title=title[:500], url=url, score=max(0.0, float(score)), comments=max(0, int(comments)), created_at=created_at or fetched_at, topic=topic, fetched_at=fetched_at)

def _published(entry: Any, fallback: str) -> str:
    parsed = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if parsed:
        return datetime.fromtimestamp(time.mktime(parsed), tz=timezone.utc).replace(microsecond=0).isoformat()
    return fallback

def _feed_items(url: str, source: str, topic: str, ttl: int, *, sleep_seconds: float = 0.2) -> list[Item]:
    fetched_at = utc_now_iso()
    try:
        text = cached_get_text(url, cache_key=f"feed:{url}", ttl_seconds=ttl, sleep_seconds=sleep_seconds)
    except Exception:
        return []
    parsed = feedparser.parse(text)
    items: list[Item] = []
    for entry in parsed.entries or []:
        title = str(entry.get("title", ""))
        link = str(entry.get("link", "") or entry.get("id", ""))
        score = 1.0
        comments = 0
        if entry.get("comments"):
            try:
                comments = int(str(entry.get("comments")).split()[0])
            except ValueError:
                comments = 0
        item = _safe_item(source, title, link, score, comments, _published(entry, fetched_at), topic, fetched_at)
        if item:
            items.append(item)
    return items

def fetch_reddit(category: Category, ttl: int) -> list[Item]:
    out: list[Item] = []
    subs = [str(s).strip() for s in category.sources.get("reddit_subs", []) or [] if str(s).strip()]
    for sub in subs:
        for listing in ("top", "hot"):
            url = f"https://www.reddit.com/r/{sub}/{listing}/.rss"
            params = {"t": "week"} if listing == "top" else None
            # reddit rss no key, custom agent, slow
            try:
                text = cached_get_text(url, params=params, cache_key=f"reddit-rss:{sub}:{listing}", ttl_seconds=ttl, sleep_seconds=REDDIT_SLEEP_SECONDS)
            except Exception:
                time.sleep(REDDIT_SLEEP_SECONDS)
                continue
            for item in _parse_feed_text(text, "reddit", category.name, "https://www.reddit.com"):
                out.append(item)
            time.sleep(REDDIT_SLEEP_SECONDS)
    return out

def _parse_feed_text(text: str, source: str, topic: str, base: str = "") -> list[Item]:
    parsed = feedparser.parse(text)
    fetched_at = utc_now_iso()
    items: list[Item] = []
    for entry in parsed.entries or []:
        link = str(entry.get("link", "") or entry.get("id", ""))
        if link.startswith("/") and base:
            link = base + link
        item = _safe_item(source, str(entry.get("title", "")), link, 1.0, 0, _published(entry, fetched_at), topic, fetched_at)
        if item:
            items.append(item)
    return items

def fetch_medium(category: Category, ttl: int) -> list[Item]:
    out: list[Item] = []
    for tag in category.sources.get("medium_tags", []) or []:
        out.extend(_feed_items(f"https://medium.com/feed/tag/{quote(str(tag))}", "medium", category.name, ttl))
    return out

def fetch_substack(category: Category, ttl: int) -> list[Item]:
    out: list[Item] = []
    for publication in category.sources.get("substacks", []) or []:
        pub = str(publication).strip().replace("https://", "").replace("http://", "").strip("/")
        if not pub:
            continue
        out.extend(_feed_items(f"https://{pub}/feed", "substack", category.name, ttl))
    return out

def fetch_devto(category: Category, ttl: int) -> list[Item]:
    out: list[Item] = []
    fetched_at = utc_now_iso()
    for tag in category.sources.get("devto_tags", []) or []:
        try:
            data = cached_get_json(
                "https://dev.to/api/articles",
                params={"tag": str(tag), "top": 7},
                cache_key=f"devto:{tag}",
                ttl_seconds=ttl,
            )
        except Exception:
            continue
        for row in data or []:
            item = _safe_item(
                "dev.to",
                row.get("title", ""),
                row.get("url", ""),
                float(row.get("public_reactions_count") or row.get("positive_reactions_count") or 0),
                int(row.get("comments_count") or 0),
                row.get("published_at") or fetched_at,
                category.name,
                fetched_at,
            )
            if item:
                out.append(item)
    return out

def fetch_freecodecamp(category: Category, ttl: int) -> list[Item]:
    return _feed_items("https://www.freecodecamp.org/news/rss/", "freecodecamp", category.name, ttl)

def fetch_stackexchange(category: Category, ttl: int) -> list[Item]:
    out: list[Item] = []
    fetched_at = utc_now_iso()
    tags = category.sources.get("stackexchange_tags") or category.sources.get("hn_query") or category.name
    tag_list = [str(tags)] if isinstance(tags, str) else [str(t) for t in tags]
    for tag in tag_list:
        normalized_tag = tag.lower().replace(" ", "-").replace("_", "-")
        try:
            data = cached_get_json(
                "https://api.stackexchange.com/2.3/questions",
                params={"order": "desc", "sort": "activity", "site": "stackoverflow", "tagged": normalized_tag, "pagesize": 25},
                cache_key=f"stackexchange:{normalized_tag}",
                ttl_seconds=ttl,
            )
        except Exception:
            continue
        for row in (data.get("items", []) if isinstance(data, dict) else []):
            item = _safe_item(
                "stackexchange",
                row.get("title", ""),
                row.get("link", ""),
                float(row.get("score") or 0) + (0.5 if not row.get("is_answered") else 0),
                int(row.get("answer_count") or 0),
                datetime.fromtimestamp(float(row.get("creation_date", 0)), tz=timezone.utc).replace(microsecond=0).isoformat() if row.get("creation_date") else fetched_at,
                category.name,
                fetched_at,
            )
            if item:
                out.append(item)
    return out

def fetch_github(category: Category, ttl: int) -> list[Item]:
    out: list[Item] = []
    fetched_at = utc_now_iso()
    since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    for topic in category.sources.get("github_topics", []) or []:
        query = f"created:>{since} topic:{str(topic).lower()}"
        try:
            data = cached_get_json(
                "https://api.github.com/search/repositories",
                params={"q": query, "sort": "stars", "order": "desc", "per_page": 10},
                headers={"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": USER_AGENT},
                cache_key=f"github-search:{query}",
                ttl_seconds=ttl,
            )
        except Exception:
            continue
        for row in data.get("items", []) if isinstance(data, dict) else []:
            item = _safe_item(
                "github",
                (row.get("full_name") or row.get("name") or "") + " " + (row.get("description") or ""),
                row.get("html_url", ""),
                float(row.get("stargazers_count") or 0),
                int(row.get("forks_count") or 0),
                row.get("created_at") or fetched_at,
                category.name,
                fetched_at,
            )
            if item:
                out.append(item)
    return out

def fetch_hn(category: Category, ttl: int) -> list[Item]:
    fetched_at = utc_now_iso()
    query = str(category.sources.get("hn_query") or category.name)
    try:
        data = cached_get_json(
            "https://hn.algolia.com/api/v1/search",
            params={"query": query, "tags": "story", "hitsPerPage": 25},
            cache_key=f"hn-digest:{query}",
            ttl_seconds=ttl,
        )
    except Exception:
        return []
    out: list[Item] = []
    for hit in data.get("hits", []) if isinstance(data, dict) else []:
        created = hit.get("created_at") or fetched_at
        item = _safe_item(
            "hn",
            hit.get("title", ""),
            hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}",
            float(hit.get("points") or 0),
            int(hit.get("num_comments") or 0),
            created,
            category.name,
            fetched_at,
        )
        if item:
            out.append(item)
    return out

def fetch_codeforces(category: Category, ttl: int) -> list[Item]:
    if not category.sources.get("codeforces"):
        return []
    fetched_at = utc_now_iso()
    out: list[Item] = []
    try:
        blogs = cached_get_json("https://codeforces.com/api/recentActions", params={"maxCount": 25}, cache_key="codeforces:recentActions", ttl_seconds=ttl)
    except Exception:
        blogs = {}
    for row in blogs.get("result", []) if isinstance(blogs, dict) else []:
        comment = row.get("comment", {}) or {}
        item = _safe_item("codeforces", comment.get("text", "codeforces update")[:200], "https://codeforces.com/blog/entry/" + str(comment.get("blogEntry", {}).get("id", "")), float(row.get("time", 0)), 0, datetime.fromtimestamp(float(row.get("time", 0)), tz=timezone.utc).replace(microsecond=0).isoformat(), category.name, fetched_at)
        if item:
            out.append(item)
    try:
        contests = cached_get_json("https://codeforces.com/api/contest.list", cache_key="codeforces:contest.list", ttl_seconds=ttl)
    except Exception:
        contests = {}
    for row in (contests.get("result", []) if isinstance(contests, dict) else [])[:10]:
        item = _safe_item("codeforces", row.get("name", "contest"), "https://codeforces.com/contest/" + str(row.get("id", "")), 1.0, 0, fetched_at, category.name, fetched_at)
        if item:
            out.append(item)
    return out

def fetch_lobsters(category: Category, ttl: int) -> list[Item]:
    out: list[Item] = []
    for tag in category.sources.get("lobsters_tags", []) or []:
        out.extend(_feed_items(f"https://lobste.rs/t/{quote(str(tag))}.rss", "lobsters", category.name, ttl))
    return out

def fetch_engineering_blogs(category: Category, ttl: int) -> list[Item]:
    feeds = [
        "https://blog.cloudflare.com/rss/",
        "https://netflixtechblog.com/feed",
        "https://www.uber.com/en-US/blog/engineering/rss/",
        "https://stripe.com/blog/feed.xml",
    ]
    out: list[Item] = []
    for feed in feeds:
        out.extend(_feed_items(feed, "engineering", category.name, ttl))
    return out

def fetch_category_items(category: Category) -> list[Item]:
    cfg = get_config()
    ttl = cache_ttl_seconds(cfg)
    fetchers = [fetch_reddit, fetch_medium, fetch_substack, fetch_devto, fetch_freecodecamp, fetch_stackexchange, fetch_github, fetch_hn, fetch_codeforces, fetch_lobsters, fetch_engineering_blogs]
    out: list[Item] = []
    for fetcher in fetchers:
        try:
            out.extend(fetcher(category, ttl))
        except Exception:
            continue
    return out

def _test_feed(url: str, source: str) -> SourceStatus:
    start = time.time()
    try:
        text = cached_get_text(url, cache_key=f"test-feed:{url}", ttl_seconds=cache_ttl_seconds(get_config()), sleep_seconds=0)
        parsed = feedparser.parse(text)
        count = len(parsed.entries or [])
        return SourceStatus(source=source, ok=count > 0, reason="" if count else "0 new", http_code=200, item_count=count, latency_ms=int((time.time() - start) * 1000))
    except Exception as exc:
        return SourceStatus(source=source, ok=False, reason=exc.__class__.__name__ + ": " + str(exc)[:80], item_count=0, latency_ms=int((time.time() - start) * 1000))

def test_sources() -> list[SourceStatus]:
    statuses: list[SourceStatus] = []
    cfg = get_config()
    ttl = cache_ttl_seconds(cfg)
    seed_substacks = ["blog.bytebytego.com", "newsletter.pragmaticengineer.com", "magazine.sebastianraschka.com"]
    seed_feeds = [
        ("freecodecamp", "https://www.freecodecamp.org/news/rss/"),
        ("cloudflare", "https://blog.cloudflare.com/rss/"),
        ("netflix", "https://netflixtechblog.com/feed"),
    ]
    for sub in ["learnprogramming", "cscareerquestions", "csMajors", "compsci", "algorithms", "leetcode", "codeforces", "learnmachinelearning", "SQL", "webdev", "Database", "softwarearchitecture", "systemdesign"]:
        statuses.append(_test_feed(f"https://www.reddit.com/r/{sub}/top/.rss?t=week", f"reddit:{sub}"))
        time.sleep(REDDIT_SLEEP_SECONDS)
    for tag in ["data-structures", "algorithms", "system-design", "sql", "leetcode", "coding-interview", "machine-learning", "web-development"]:
        statuses.append(_test_feed(f"https://medium.com/feed/tag/{quote(tag)}", f"medium:{tag}"))
    for pub in seed_substacks:
        statuses.append(_test_feed(f"https://{pub}/feed", f"substack:{pub}"))
    for source, url in seed_feeds:
        statuses.append(_test_feed(url, source))
    return statuses

def write_dead_sources(setup_todo: Path, statuses: list[SourceStatus]) -> None:
    dead = [s for s in statuses if not s.ok]
    if not dead:
        return
    setup_todo.parent.mkdir(parents=True, exist_ok=True)
    existing = setup_todo.read_text(encoding="utf-8") if setup_todo.exists() else ""
    block = "\n\n## dead digest sources\n" + "\n".join(f"- {s.label()}" for s in dead) + "\n"
    if "## dead digest sources" in existing:
        return
    with setup_todo.open("a", encoding="utf-8") as f:
        f.write(block)

def statuses_to_json(statuses: list[SourceStatus]) -> str:
    return json.dumps([s.__dict__ for s in statuses], indent=2)
