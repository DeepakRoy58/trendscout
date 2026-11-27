from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .category import Category, classify_category, level_for, load_categories, map_category
from .db import connect, init_db, store_items
from .digest_sources import fetch_category_items
from .models import Item, ScoredItem
from .scoring import score_items
from .textutil import keyword_set, normalize_text

SPARK = "▁▂▃▄▅▆▇█"
SEEN_PENALTY_WINDOW_DAYS = 7
DEFAULT_SCORE_THRESHOLD = 0.25

def run_digest(category_name: str | None = None, *, threshold: float = DEFAULT_SCORE_THRESHOLD) -> list[ScoredItem]:
    init_db()
    if category_name:
        category = map_category(category_name)
        if category is None:
            return []
        categories = [category]
    else:
        categories = load_categories()
    results: list[ScoredItem] = []
    for category in categories:
        raw_items = fetch_category_items(category)
        filtered: list[Item] = []
        for item in raw_items:
            matched = classify_category(item.title, item.url)
            if matched is None:
                continue
            if matched.name != category.name and not _same_category(matched.name, category.name):
                # drop if it really matches another category better
                if not _lexicon_match(item.title + " " + item.url, category):
                    continue
            filtered.append(item)
        scored = score_items(filtered)
        for s in scored:
            adjusted = s.trend_score * _seen_penalty(s.item)
            results.append(
                ScoredItem(
                    item=s.item,
                    source_score=s.source_score,
                    velocity=s.velocity,
                    recency=s.recency,
                    cross_source=s.cross_source,
                    source_weight=s.source_weight,
                    trend_score=adjusted,
                    cluster_id=s.cluster_id,
                    cluster_sources=s.cluster_sources,
                )
            )
        store_items(filtered)
    results = _dedupe(results)
    results.sort(key=lambda s: s.trend_score, reverse=True)
    return [s for s in results if s.trend_score >= threshold]

def _same_category(a: str, b: str) -> bool:
    return a.strip().lower() == b.strip().lower()

def _lexicon_match(text: str, category: Category) -> bool:
    normalized = normalize_text(text)
    keys = keyword_set(normalized)
    return any(needle in keys or needle in normalized for needle in category.keywords if needle)

def _seen_penalty(item: Item) -> float:
    since = (datetime.now(timezone.utc) - timedelta(days=SEEN_PENALTY_WINDOW_DAYS)).replace(microsecond=0).isoformat()
    try:
        with connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS c FROM items WHERE source=? AND url=? AND fetched_at>=?",
                (item.source, item.url, since),
            ).fetchone()
            count = int(row["c"] or 0)
    except Exception:
        return 1.0
    return max(0.35, 0.82 ** count)

def _dedupe(items: list[ScoredItem]) -> list[ScoredItem]:
    best: dict[str, ScoredItem] = {}
    for s in items:
        key = normalize_text(s.item.title)
        words = keyword_set(key)
        fuzzy = " ".join(sorted(words))
        k = fuzzy or key
        if k not in best or s.trend_score > best[k].trend_score:
            best[k] = s
    # near-identical title dedupe
    keys = list(best.keys())
    keep: list[ScoredItem] = []
    for i, key in enumerate(keys):
        item = best[key]
        duplicate = False
        for j, other in enumerate(keys):
            if i == j:
                continue
            if _near_identical(key, other) and best[other].trend_score > item.trend_score:
                duplicate = True
                break
        if not duplicate:
            keep.append(item)
    return keep

def _near_identical(a: str, b: str) -> bool:
    sa = keyword_set(a)
    sb = keyword_set(b)
    if not sa or not sb:
        return a == b
    return len(sa & sb) / len(sa | sb) >= 0.85

def why_it_matters(s: ScoredItem, category: str) -> str:
    reasons: list[str] = []
    if s.cross_source > 0:
        reasons.append("cross-source mention")
    if s.velocity > 0.5:
        reasons.append("rising velocity")
    if s.recency > 0.5:
        reasons.append("fresh")
    arrow = move_for(s)
    if arrow == "new":
        reasons.append("new")
    if not reasons:
        reasons.append(f"top {category} signal")
    return ", ".join(reasons)

def post_angle(s: ScoredItem) -> str:
    title = s.item.title.lower()
    if "roadmap" in title:
        return "make a student roadmap"
    if "interview" in title or "leetcode" in title:
        return "explain in 60 seconds"
    if "beginner" in title or "tutorial" in title:
        return "5 mistakes beginners make"
    if s.cross_source > 0:
        return "write it first before mainstream coverage"
    return "explain it in 60 seconds"

def evergreen_or_news(s: ScoredItem) -> str:
    title = normalize_text(s.item.title)
    if any(word in title for word in ["tutorial", "roadmap", "cheat sheet", "guide", "explained", "how to", "101", "beginner"]):
        return "evergreen"
    if any(word in title for word in ["released", "launch", "announcement", "contest", "update", "breaking"]):
        return "news"
    return "evergreen" if not s.recency else "news"

def category_name(s: ScoredItem) -> str:
    matched = classify_category(s.item.title, s.item.url)
    return matched.name if matched else s.item.topic

def sparkline(source: str, url: str, topic: str) -> list[int]:
    try:
        with connect() as conn:
            rows = conn.execute(
                "SELECT score FROM items WHERE source=? AND url=? AND topic=? ORDER BY fetched_at DESC LIMIT 6",
                (source, url, topic),
            ).fetchall()
    except Exception:
        return []
    values = [float(r["score"] or 0) for r in reversed(rows)]
    if len(values) < 2:
        return []
    lo = min(values)
    hi = max(values)
    if hi == lo:
        return [3] * len(values)
    return [max(0, min(7, int(round((v - lo) / (hi - lo) * 7)))) for v in values]

def move_for(s: ScoredItem) -> str:
    values = sparkline(s.item.source, s.item.url, s.item.topic)
    if len(values) < 2:
        return "new"
    if values[-1] > values[-2]:
        return "up"
    if values[-1] < values[-2]:
        return "down"
    return "flat"

def heat(score: float) -> int:
    return max(0, min(6, int(round(max(0.0, min(1.0, score)) * 6))))

def digest_items(trends: list[ScoredItem]) -> list[dict[str, Any]]:
    rows = []
    for s in trends:
        category = category_name(s)
        if not category or category.lower() == "other":
            continue
        rows.append(
            {
                "date": s.item.fetched_at or s.item.created_at,
                "source": s.item.source,
                "title": s.item.title,
                "url": s.item.url,
                "score": s.trend_score,
                "category": category,
                "level": level_for(s.item.title),
                "kind": evergreen_or_news(s),
                "why": why_it_matters(s, category),
                "post_angle": post_angle(s),
                "make": post_angle(s),
                "gap": s.cross_source > 0 and s.item.source in ("reddit", "hn"),
                "heat": heat(s.trend_score),
                "spark": sparkline(s.item.source, s.item.url, s.item.topic),
                "move": move_for(s),
            }
        )
    return rows

def render_see_me(entries: list[dict[str, Any]], topic: str, *, threshold: float = DEFAULT_SCORE_THRESHOLD) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = ["# see-me", "", f"topic: {topic}", f"saved: {now}", ""]
    by_category: dict[str, list[dict[str, Any]]] = {}
    for e in entries:
        if float(e.get("score", 0)) < threshold:
            continue
        if e.get("category", "").lower() == "other":
            continue
        by_category.setdefault(str(e["category"]), []).append(e)
    for category, group in sorted(by_category.items()):
        lines.append(f"## {category}")
        for e in sorted(group, key=lambda x: float(x["score"]), reverse=True):
            lines.append(f"- [{e['title']}]({e['url']})")
            lines.append(f"  date={e['date'][:10]} source={e['source']} score={float(e['score']):.3f} category={e['category']} level={e.get('level','')} kind={e.get('kind','')}")
            lines.append(f"  why={e['why']}")
            lines.append(f"  post_angle={e.get('post_angle', e.get('make',''))}")
        lines.append("")
    return "\n".join(lines)

def append_see_me(path: Path, markdown: str) -> None:
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        if existing and not existing.endswith("\n"):
            f.write("\n")
        f.write(markdown)

def classify(title: str) -> str | None:
    category = classify_category(title)
    return category.name if category else None
