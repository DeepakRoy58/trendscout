from __future__ import annotations

from datetime import datetime, timedelta, timezone

from trendscout.cluster import cluster_items, cross_source_map
from trendscout.models import Item
from trendscout.scoring import normalize_values, recency_score, score_items
from trendscout.textutil import jaccard


def make_item(source: str, title: str, score: float, url: str, created_at: str, topic: str = "AI") -> Item:
    return Item(source=source, title=title, url=url, score=score, comments=0, created_at=created_at, topic=topic, fetched_at=created_at)


def test_normalize_values_minmax():
    assert normalize_values([1, 3, 5]) == [0.0, 0.5, 1.0]
    assert normalize_values([]) == []
    assert normalize_values([0, 0]) == [0.0, 0.0]
    assert normalize_values([2, 2]) == [1.0, 1.0]


def test_recency_decays_over_48h():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    fresh = recency_score(now.isoformat())
    old = recency_score((now - timedelta(hours=72)).isoformat())
    edge = recency_score((now - timedelta(hours=48)).isoformat())
    assert fresh > old
    assert old == 0.0
    assert edge == 0.0
    assert 0.0 <= fresh <= 1.0


def test_keyword_overlap_clustering_cross_source():
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    items = [
        make_item("hn", "OpenAI releases new AI model", 10, "https://hn/1", now),
        make_item("reddit", "OpenAI new AI model released", 5, "https://reddit/1", now),
        make_item("hn", "Unrelated gardening tips", 100, "https://hn/2", now),
    ]
    clusters = cluster_items(items, threshold=0.3)
    assert any(len(c) >= 2 for c in clusters)
    _, sources = cross_source_map(items, threshold=0.3)
    assert any(len(v) >= 2 for v in sources.values())
    assert jaccard(["openai", "model"], ["openai", "model", "new"]) > 0.0


def test_score_items_weighted_blend_and_source_normalization():
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    items = [
        make_item("hn", "OpenAI new model", 100, "https://hn/1", now),
        make_item("hn", "Unrelated", 1, "https://hn/2", now),
        make_item("reddit", "OpenAI new model", 10, "https://reddit/1", now),
    ]
    scored = score_items(items)
    assert len(scored) == 3
    assert all(0.0 <= s.trend_score <= 1.0 for s in scored)
    # Highest source score within HN plus cross-source match should rank first.
    assert scored[0].item.url == "https://hn/1"
    assert any(s.cross_source > 0 for s in scored)
