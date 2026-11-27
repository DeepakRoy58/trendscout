from __future__ import annotations

from typing import Any

from .llm import ANGLES, enhance_ideas
from .models import ScoredItem


def _titles(trends: list[ScoredItem], n: int = 5) -> list[str]:
    return [s.item.title for s in trends[:n]]


def generate_ideas(
    topic: str,
    trends: list[ScoredItem],
    *,
    limit: int = 5,
    use_llm: bool = False,
    config: dict[str, Any] | None = None,
) -> list[str]:
    titles = _titles(trends, 5)
    anchor = titles[0] if titles else topic
    second = titles[1] if len(titles) > 1 else topic
    template = [
        f"Hot take: {anchor} is less important than people say. The real question for {topic} is what changed this week and who benefits.",
        f"Thread: 1/ What is happening in {topic}? 2/ Evidence from {anchor}. 3/ Why {second} matters. 4/ What to watch next. 5/ Your take.",
        f"Question: What would you change about {topic} this week? Use {anchor} as the starting point.",
        f"How-to: A practical checklist for acting on {anchor} without paid tools. Steps, free sources, and what to skip.",
        f"Story: A concrete example tied to {topic} and {anchor}. What happened, what went wrong, what you would do differently.",
    ]
    ideas = template[:limit]
    if use_llm:
        cfg = dict(config or {})
        cfg.setdefault("llm", {})["enabled"] = True
        ideas = enhance_ideas(topic, titles, ideas, cfg)[:limit]
    return ideas


def format_ideas(ideas: list[str], *, angles: list[str] | None = None) -> str:
    labels = angles or ANGLES
    lines = []
    for idx, idea in enumerate(ideas):
        angle = labels[idx] if idx < len(labels) else f"angle {idx + 1}"
        lines.append(f"{idx + 1}. [{angle}] {idea}")
    return "\n".join(lines)
