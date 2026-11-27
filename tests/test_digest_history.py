from __future__ import annotations

from trendscout.db import init_db, store_items
from trendscout.digest import digest_items, heat, move_for, sparkline
from trendscout.digest_sources import _feed_items
from trendscout.models import Item, ScoredItem

def test_dead_feed_returns_empty_without_crash(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("403 blocked")
    monkeypatch.setattr("trendscout.digest_sources.cached_get_text", boom)
    assert _feed_items("https://example.com/feed", "test", "dsa", 900) == []

def test_heat_sparklines_and_arrows_differ_with_snapshots(tmp_path, monkeypatch):
    db = tmp_path / "data.db"
    monkeypatch.setenv("TRENDSCOUT_DB", "unused")
    init_db(db)
    import trendscout.db as dbmod
    monkeypatch.setattr(dbmod, "db_path", lambda config=None: db)
    now = "2024-01-01T00:00:00+00:00"
    source = "hn"
    url = "https://example.com/a"
    topic = "dsa"
    snapshots = []
    for idx, score in enumerate([1.0, 2.0, 4.0]):
        snapshots.append(Item(source=source, title="algorithms roadmap", url=url, score=score, comments=0, created_at=now, topic=topic, fetched_at=f"2024-01-0{idx + 1}T00:00:00+00:00"))
    store_items(snapshots)
    spark = sparkline(source, url, topic)
    assert len(spark) == 3
    assert spark[0] != spark[-1]
    item = snapshots[-1]
    scored = ScoredItem(item=item, source_score=1, velocity=1, recency=1, cross_source=1, source_weight=1, trend_score=0.9, cluster_id=0, cluster_sources=["hn"])
    assert move_for(scored) == "up"
    assert heat(0.9) == 5
    rows = digest_items([scored])
    assert rows
    assert rows[0]["category"] != "other"
    assert rows[0]["heat"] == 5
    assert rows[0]["spark"]
