from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import ScoredItem
from .textutil import keyword_set

CATEGORIES: dict[str, list[str]] = {
    "system design": ["system design", "architecture", "scalability", "distributed", "latency", "throughput", "reliability"],
    "databases": ["database", "databases", "sql", "postgres", "postgresql", "mysql", "sqlite", "redis", "vector", "query", "storage"],
    "dsa": ["dsa", "algorithm", "algorithms", "data structure", "data structures", "graph", "tree", "dynamic programming", "leetcode"],
    "ai": ["ai", "artificial intelligence", "llm", "model", "agent", "agents", "openai", "machine learning", "inference"],
    "devtools": ["developer", "devtools", "open source", "github", "cli", "sdk", "api", "tool", "automation"],
    "security": ["security", "vulnerability", "auth", "encryption", "privacy", "cve", "exploit"],
    "cloud": ["cloud", "kubernetes", "docker", "serverless", "aws", "azure", "infrastructure"],
    "startups": ["startup", "startups", "funding", "launch", "founder", "product", "saas"],
}


def classify(title: str) -> str:
    text = title.lower()
    keys = keyword_set(title)
    best = "other"
    best_score = 0
    for category, needles in CATEGORIES.items():
        score = 0
        for needle in needles:
            if needle in text:
                score += 2
            elif needle in keys:
                score += 1
        if score > best_score:
            best = category
            best_score = score
    return best


def why_it_matters(item: ScoredItem, category: str) -> str:
    reasons: list[str] = []
    if item.cross_source > 0:
        reasons.append("cross-source mention")
    if item.velocity > 0.5:
        reasons.append("rising velocity")
    if item.recency > 0.5:
        reasons.append("fresh today")
    if not reasons:
        reasons.append(f"top {category} signal")
    return ", ".join(reasons)


def digest_items(trends: list[ScoredItem]) -> list[dict[str, Any]]:
    rows = []
    for s in trends:
        category = classify(s.item.title)
        rows.append(
            {
                "date": s.item.fetched_at or s.item.created_at,
                "source": s.item.source,
                "title": s.item.title,
                "url": s.item.url,
                "score": s.trend_score,
                "category": category,
                "why": why_it_matters(s, category),
            }
        )
    return rows


def render_see_me(entries: list[dict[str, Any]], topic: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# see-me", "", f"topic: {topic}", f"saved: {now}", ""]
    for e in entries:
        lines.append(f"- [{e['title']}]({e['url']})")
        lines.append(f"  source={e['source']} score={e['score']:.3f} category={e['category']} date={e['date'][:10]}")
        lines.append(f"  why={e['why']}")
    lines.append("")
    return "\n".join(lines)


def append_see_me(path: Path, markdown: str) -> None:
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        if existing and not existing.endswith("\n"):
            f.write("\n")
        f.write(markdown)
