from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import PROJECT_ROOT
from .ideas import generate_ideas
from .models import ScoredItem
from .mystats import format_mystats
from .textutil import slugify


def render_report(topic: str, trends: list[ScoredItem], stats_markdown: str, ideas: list[str]) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# trendscout report: {topic}",
        f"Generated: {now}",
        "",
        "## Top trends",
    ]
    if trends:
        lines.append("| # | Source | Score | Title | Link |")
        lines.append("|---|--------|-------|-------|------|")
        for idx, s in enumerate(trends, 1):
            title = s.item.title.replace("|", "\\|")
            lines.append(f"| {idx} | {s.item.source} | {s.trend_score:.3f} | {title} | {s.item.url} |")
    else:
        lines.append("No trends found.")
    lines.extend(["", "## Post ideas", *[f"{i + 1}. {idea}" for i, idea in enumerate(ideas)], "", "## My X stats", stats_markdown, ""])
    return "\n".join(lines)


def write_report(topic: str, trends: list[ScoredItem], stats_markdown: str, ideas: list[str], *, reports_dir: Path | None = None) -> Path:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out_dir = reports_dir or (PROJECT_ROOT / "reports")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{day}-{slugify(topic)}.md"
    path.write_text(render_report(topic, trends, stats_markdown, ideas), encoding="utf-8")
    return path
