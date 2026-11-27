from __future__ import annotations

import pytest

from trendscout.config import PROJECT_ROOT
from trendscout.tui.app import Trend, TrendScout, send_command

def make_trend() -> Trend:
    return Trend("system design database", 4, [0, 1, 2, 3, 4, 5], "up", {"hn": "10"}, "today 12:00", "https://example.com", [("hot take", "x"), ("thread", "x"), ("question", "x"), ("how to", "x"), ("story", "x")])

@pytest.mark.asyncio
@pytest.mark.parametrize("size", [(120, 32), (90, 30), (70, 24)])
async def test_launch_sizes(size, tmp_path):
    app = TrendScout()
    app.scan_worker = lambda: None  # type: ignore[method-assign]
    async with app.run_test(size=size) as pilot:
        app.on_scan_done([make_trend()], "")
        await pilot.pause()
        assert app.query_one("#ledger")
        assert app.query_one("#brief")
        assert app.query_one("#rail")
        out = tmp_path / f"ledger-{size[0]}x{size[1]}.svg"
        app.save_screenshot(str(out))
        assert out.exists()

@pytest.mark.asyncio
async def test_screens():
    app = TrendScout()
    app.scan_worker = lambda: None  # type: ignore[method-assign]
    app.stats_worker = lambda: None  # type: ignore[method-assign]
    app.digest_worker = lambda topic: None  # type: ignore[method-assign]
    app.report_worker = lambda topic: None  # type: ignore[method-assign]
    async with app.run_test(size=(120, 32)) as pilot:
        app.on_scan_done([make_trend()], "")
        app.action_ideas()
        await pilot.pause()
        assert app.mode == "BRIEF"
        app.action_back()
        app.action_stats()
        await pilot.pause()
        app.action_watch()
        await pilot.pause()
        app.action_sources()
        await pilot.pause()
        app.action_history()
        await pilot.pause()
        app.action_export()
        app.action_digest("tech")
        app.action_report("tech")
        app.action_import_x("missing.csv")

@pytest.mark.asyncio
async def test_typing_reddit_is_no_category_not_keyword_search():
    app = TrendScout()
    app.scan_worker = lambda: None  # type: ignore[method-assign]
    async with app.run_test(size=(120, 32)) as pilot:
        before = app.topic
        send_command(app, "reddit")
        await pilot.pause()
        assert app.topic == before
