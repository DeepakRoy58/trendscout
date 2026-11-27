from __future__ import annotations

from datetime import datetime, timezone

from trendscout.digest import append_see_me, classify, digest_items, render_see_me
from trendscout.models import Item, ScoredItem


def make_scored(title: str, source: str = "hn", score: float = 0.9) -> ScoredItem:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    item = Item(source=source, title=title, url=f"https://example.com/{title.replace(' ', '-')}", score=10, comments=1, created_at=now, topic="tech", fetched_at=now)
    return ScoredItem(item=item, source_score=score, velocity=score, recency=1.0, cross_source=1.0, source_weight=1.0, trend_score=score, cluster_id=0, cluster_sources=[source])


def test_classify_categories():
    assert classify("Database indexing in Postgres") == "databases"
    assert classify("System design for scalable distributed systems") == "system design"
    assert classify("DSA dynamic programming graph problem") == "dsa"
    assert classify("LLM agent inference") == "ai"
    assert classify("random gardening") == "other"


def test_digest_and_append_see_me(tmp_path):
    trends = [make_scored("Database indexing in Postgres"), make_scored("System design scalability", source="reddit", score=0.8)]
    entries = digest_items(trends)
    assert entries[0]["category"] == "databases"
    assert entries[1]["category"] == "system design"
    md = render_see_me(entries, "tech")
    assert md.startswith("# see-me")
    path = tmp_path / "see-me.md"
    append_see_me(path, md)
    append_see_me(path, md)
    text = path.read_text(encoding="utf-8")
    assert text.count("# see-me") == 2
