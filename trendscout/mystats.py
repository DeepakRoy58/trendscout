from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from .scoring import parse_iso


def engagement_rate(post: dict[str, Any]) -> float:
    impressions = float(post.get("impressions", 0) or 0)
    engagements = float(post.get("engagements", 0) or 0)
    if engagements == 0:
        engagements = float(post.get("likes", 0) or 0) + float(post.get("replies", 0) or 0) + float(post.get("reposts", 0) or 0)
    return engagements / impressions if impressions > 0 else 0.0


def _group_stats(groups: dict[str, list[float]]) -> list[dict[str, Any]]:
    rows = []
    for key, values in groups.items():
        rows.append(
            {
                "key": key,
                "posts": len(values),
                "avg_impressions": sum(values) / len(values) if values else 0.0,
                "avg_engagement_rate": sum(values) / len(values) if values else 0.0,
            }
        )
    return sorted(rows, key=lambda r: (r["avg_engagement_rate"], r["avg_impressions"]), reverse=True)


def compute_mystats(posts: list[dict[str, Any]], *, top_n: int = 10) -> dict[str, Any]:
    if not posts:
        return {
            "total_posts": 0,
            "best_by_impressions": [],
            "best_by_engagement_rate": [],
            "best_posting_hours": [],
            "best_topics": [],
            "best_formats": [],
        }

    enriched = []
    for p in posts:
        rate = engagement_rate(p)
        dt = parse_iso(str(p.get("date", "")))
        enriched.append({**p, "engagement_rate": rate, "hour": dt.hour})

    best_impressions = sorted(enriched, key=lambda p: float(p.get("impressions", 0) or 0), reverse=True)[:top_n]
    best_rate = sorted(enriched, key=lambda p: float(p["engagement_rate"]), reverse=True)[:top_n]

    hourly: dict[int, list[float]] = defaultdict(list)
    hourly_impressions: dict[int, list[float]] = defaultdict(list)
    for p in enriched:
        hourly[p["hour"]].append(float(p["engagement_rate"]))
        hourly_impressions[p["hour"]].append(float(p.get("impressions", 0) or 0))
    hour_rows = [
        {
            "hour": hour,
            "posts": len(rates),
            "avg_engagement_rate": sum(rates) / len(rates),
            "avg_impressions": sum(hourly_impressions[hour]) / len(rates),
        }
        for hour, rates in hourly.items()
    ]
    hour_rows.sort(key=lambda r: (r["avg_engagement_rate"], r["avg_impressions"]), reverse=True)

    topic_rates: dict[str, list[float]] = defaultdict(list)
    topic_impressions: dict[str, list[float]] = defaultdict(list)
    format_rates: dict[str, list[float]] = defaultdict(list)
    format_impressions: dict[str, list[float]] = defaultdict(list)
    for p in enriched:
        topic = str(p.get("topic") or "general")
        fmt = str(p.get("format") or "unknown")
        topic_rates[topic].append(float(p["engagement_rate"]))
        topic_impressions[topic].append(float(p.get("impressions", 0) or 0))
        format_rates[fmt].append(float(p["engagement_rate"]))
        format_impressions[fmt].append(float(p.get("impressions", 0) or 0))

    topic_rows = [
        {
            "key": k,
            "posts": len(v),
            "avg_engagement_rate": sum(v) / len(v),
            "avg_impressions": sum(topic_impressions[k]) / len(v),
        }
        for k, v in topic_rates.items()
    ]
    topic_rows.sort(key=lambda r: (r["avg_engagement_rate"], r["avg_impressions"]), reverse=True)
    format_rows = [
        {
            "key": k,
            "posts": len(v),
            "avg_engagement_rate": sum(v) / len(v),
            "avg_impressions": sum(format_impressions[k]) / len(v),
        }
        for k, v in format_rates.items()
    ]
    format_rows.sort(key=lambda r: (r["avg_engagement_rate"], r["avg_impressions"]), reverse=True)

    return {
        "total_posts": len(posts),
        "best_by_impressions": best_impressions,
        "best_by_engagement_rate": best_rate,
        "best_posting_hours": hour_rows,
        "best_topics": topic_rows,
        "best_formats": format_rows,
    }


def _pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _post_line(p: dict[str, Any]) -> str:
    text = str(p.get("text", "")).replace("\n", " ").strip()
    if len(text) > 140:
        text = text[:137] + "..."
    return (
        f"- {p.get('date', '')[:10]} impressions={float(p.get('impressions', 0) or 0):.0f} "
        f"engagement={_pct(float(p['engagement_rate']))} :: {text}"
    )


def format_mystats(stats: dict[str, Any], *, top_n: int = 5) -> str:
    lines: list[str] = []
    lines.append(f"total_posts={stats['total_posts']}")
    lines.append("\n## Best posts by impressions")
    for p in stats["best_by_impressions"][:top_n]:
        lines.append(_post_line(p))
    if not stats["best_by_impressions"]:
        lines.append("- no data")
    lines.append("\n## Best posts by engagement rate")
    for p in stats["best_by_engagement_rate"][:top_n]:
        lines.append(_post_line(p))
    if not stats["best_by_engagement_rate"]:
        lines.append("- no data")
    lines.append("\n## Best posting hours (UTC)")
    for row in stats["best_posting_hours"][:top_n]:
        lines.append(
            f"- {row['hour']:02d}:00 posts={row['posts']} avg_engagement={_pct(row['avg_engagement_rate'])} avg_impressions={row['avg_impressions']:.0f}"
        )
    if not stats["best_posting_hours"]:
        lines.append("- no data")
    lines.append("\n## Best topics")
    for row in stats["best_topics"][:top_n]:
        lines.append(f"- {row['key']} posts={row['posts']} avg_engagement={_pct(row['avg_engagement_rate'])} avg_impressions={row['avg_impressions']:.0f}")
    if not stats["best_topics"]:
        lines.append("- no data")
    lines.append("\n## Best formats")
    for row in stats["best_formats"][:top_n]:
        lines.append(f"- {row['key']} posts={row['posts']} avg_engagement={_pct(row['avg_engagement_rate'])} avg_impressions={row['avg_impressions']:.0f}")
    if not stats["best_formats"]:
        lines.append("- no data")
    return "\n".join(lines)
