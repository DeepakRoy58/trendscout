from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .cluster import cross_source_map
from .config import scoring_config, source_config
from .models import Item, ScoredItem
from .db import history_for

SECONDS_PER_HOUR = 3600.0


def parse_iso(value: str) -> datetime:
    text = (value or "").strip()
    if not text:
        return datetime.now(timezone.utc)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_values(values: list[float]) -> list[float]:
    """Min-max normalize to 0-1. Constant lists become 1.0 if positive else 0.0."""
    if not values:
        return []
    lo = min(values)
    hi = max(values)
    if hi == lo:
        return [1.0 if hi > 0 else 0.0 for _ in values]
    return [(v - lo) / (hi - lo) for v in values]


def recency_score(created_at: str, *, window_hours: float = 48, half_life_hours: float = 24) -> float:
    age_hours = max(0.0, (datetime.now(timezone.utc) - parse_iso(created_at)).total_seconds() / SECONDS_PER_HOUR)
    if age_hours >= window_hours:
        return 0.0
    # Linear decay over the window plus exponential half-life dampening.
    linear = max(0.0, 1.0 - age_hours / window_hours)
    exponential = 0.5 ** (age_hours / half_life_hours) if half_life_hours > 0 else 1.0
    return max(0.0, min(1.0, linear * exponential))


def _hours_between(earlier: str, later: str) -> float:
    return max(1e-6, (parse_iso(later) - parse_iso(earlier)).total_seconds() / SECONDS_PER_HOUR)


def velocity_for(item: Item, source_norm: float, config: dict[str, Any]) -> tuple[float, bool]:
    """Score growth per hour using stored history. Fallback to normalized source score when no history."""
    history = history_for(item.source, item.url, item.topic, item.fetched_at)
    if not history:
        return source_norm, False
    prev = history[0]
    hours = _hours_between(prev.fetched_at, item.fetched_at)
    growth = (float(item.score) - float(prev.score)) / hours
    return max(0.0, growth), True


def score_items(items: list[Item], config: dict[str, Any] | None = None) -> list[ScoredItem]:
    if not items:
        return []
    cfg = scoring_config(config)
    w_velocity = float(cfg.get("velocity", 0.45))
    w_recency = float(cfg.get("recency", 0.30))
    w_cross = float(cfg.get("cross_source", 0.25))
    window = float(cfg.get("recency_window_hours", 48))
    half_life = float(cfg.get("recency_half_life_hours", 24))
    boost = float(cfg.get("cross_source_boost", 1.25))
    overlap = float(cfg.get("cluster_keyword_overlap", 0.35))

    # Normalize raw scores 0-1 within each source.
    source_norms: list[float] = [0.0] * len(items)
    by_source: dict[str, list[int]] = {}
    for idx, item in enumerate(items):
        by_source.setdefault(item.source, []).append(idx)
    for indices in by_source.values():
        normed = normalize_values([max(0.0, float(items[i].score)) for i in indices])
        for i, value in zip(indices, normed):
            source_norms[i] = value

    cluster_id, cluster_sources = cross_source_map(items, overlap)

    velocity_values: list[float] = []
    recency_values: list[float] = []
    has_history: list[bool] = []
    for item, source_norm in zip(items, source_norms):
        velocity, had_history = velocity_for(item, source_norm, cfg)
        velocity_values.append(velocity)
        has_history.append(had_history)
        recency_values.append(recency_score(item.created_at, window_hours=window, half_life_hours=half_life))

    velocity_norms = normalize_values(velocity_values)

    scored: list[ScoredItem] = []
    for idx, item in enumerate(items):
        cross = 1.0 if len(cluster_sources.get(idx, [])) >= 2 else 0.0
        cross_signal = min(1.0, cross * boost)
        raw_blend = w_velocity * velocity_norms[idx] + w_recency * recency_values[idx] + w_cross * cross_signal
        total_weight = w_velocity + w_recency + w_cross
        blended = raw_blend / total_weight if total_weight > 0 else 0.0
        source_weight = float(source_config(item.source, config).get("weight", 1.0))
        trend_score = max(0.0, min(1.0, blended * source_weight))
        scored.append(
            ScoredItem(
                item=item,
                source_score=source_norms[idx],
                velocity=velocity_norms[idx],
                recency=recency_values[idx],
                cross_source=cross_signal,
                source_weight=source_weight,
                trend_score=trend_score,
                cluster_id=cluster_id[idx],
                cluster_sources=cluster_sources.get(idx, []),
            )
        )
    scored.sort(key=lambda s: s.trend_score, reverse=True)
    return scored
