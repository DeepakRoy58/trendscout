from __future__ import annotations

from trendscout.mystats import compute_mystats, engagement_rate


def test_engagement_rate():
    assert engagement_rate({"impressions": 100, "engagements": 5, "likes": 1, "replies": 1, "reposts": 1}) == 0.05
    assert engagement_rate({"impressions": 100, "engagements": 0, "likes": 2, "replies": 1, "reposts": 1}) == 0.04
    assert engagement_rate({"impressions": 0, "engagements": 5}) == 0.0


def test_mystats_best_lists():
    posts = [
        {"date": "2024-01-01T09:00:00+00:00", "text": "a", "impressions": 100, "engagements": 10, "likes": 8, "replies": 1, "reposts": 1, "topic": "ai", "format": "short"},
        {"date": "2024-01-02T14:00:00+00:00", "text": "b", "impressions": 1000, "engagements": 50, "likes": 40, "replies": 5, "reposts": 5, "topic": "ai", "format": "thread"},
        {"date": "2024-01-02T14:30:00+00:00", "text": "c", "impressions": 200, "engagements": 4, "likes": 3, "replies": 1, "reposts": 0, "topic": "build", "format": "question"},
    ]
    stats = compute_mystats(posts)
    assert stats["total_posts"] == 3
    assert stats["best_by_impressions"][0]["text"] == "b"
    assert stats["best_by_engagement_rate"][0]["text"] == "a"
    assert any(row["key"] == "ai" for row in stats["best_topics"])
    assert any(row["key"] == "thread" for row in stats["best_formats"])
    assert stats["best_posting_hours"]
