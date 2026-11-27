from __future__ import annotations

from pathlib import Path

from trendscout.x_csv import infer_format, infer_topic, parse_number, read_x_csv

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_number_flexible():
    assert parse_number("1,234") == 1234.0
    assert parse_number("1.2K") == 1200.0
    assert parse_number("2M") == 2_000_000.0
    assert parse_number("50%") == 50.0
    assert parse_number("") == 0.0
    assert parse_number(None) == 0.0


def test_read_flexible_x_analytics_csv():
    posts = read_x_csv(FIXTURES / "x_analytics.csv")
    assert len(posts) == 4
    first = posts[0]
    assert first["text"] == "Shipped a tiny tool #buildinpublic"
    assert first["impressions"] == 1000
    assert first["likes"] == 60
    assert first["replies"] == 10
    assert first["reposts"] == 10
    assert first["engagements"] == 80
    assert first["topic"] == "buildinpublic"
    assert first["format"] == "short"
    assert posts[1]["format"] == "question"
    assert posts[2]["format"] == "thread"
    assert posts[3]["format"] == "link"


def test_read_simple_manual_csv():
    posts = read_x_csv(FIXTURES / "x_manual.csv")
    assert len(posts) == 2
    assert posts[0]["text"] == "hello world"
    assert posts[0]["impressions"] == 100
    assert posts[0]["likes"] == 5
    assert posts[0]["replies"] == 2
    assert posts[0]["reposts"] == 1
    assert posts[0]["engagements"] == 8
    assert posts[1]["format"] == "question"


def test_infer_topic_and_format():
    assert infer_topic("hello #ai world") == "ai"
    assert infer_topic("plain words") == "plain"
    assert infer_format("is this a question?") == "question"
    assert infer_format("1/ thread start 2/ next") == "thread"
    assert infer_format("see https://example.com") == "link"
    assert infer_format("short") == "short"
