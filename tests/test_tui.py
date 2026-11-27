from __future__ import annotations

from datetime import datetime, timezone

import pytest

from trendscout.models import Item, ScoredItem
from trendscout.tui.app import TrendscoutApp
from trendscout.tui.commands import COMMANDS
from trendscout.tui.screens.brief import BriefScreen
from trendscout.config import PROJECT_ROOT

def scored() -> ScoredItem:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    item = Item(source="hn", title="system design database", url="https://example.com", score=10, comments=2, created_at=now, topic="tech", fetched_at=now)
    return ScoredItem(item=item, source_score=1.0, velocity=0.9, recency=1.0, cross_source=1.0, source_weight=1.0, trend_score=0.9, cluster_id=0, cluster_sources=["hn", "reddit"])

@pytest.mark.asyncio
async def test_launch_ledger_and_command_line():
    app = TrendscoutApp(topic="tech")
    app.scan_worker = lambda topic: None  # type: ignore[method-assign]
    async with app.run_test(size=(80, 24)) as pilot:
        app.on_scan_done("tech", [scored()], "")
        await pilot.pause()
        assert app.query_one("#ledger")
        assert app.query_one("#brief")
        assert app.query_one("#command")
        app.action_command()
        assert app.mode == "CMD"
        out = PROJECT_ROOT / "screenshots" / "ledger.svg"
        app.save_screenshot(str(out))
        assert out.exists()

@pytest.mark.asyncio
async def test_brief_screen():
    app = TrendscoutApp(topic="tech")
    app.scan_worker = lambda topic: None  # type: ignore[method-assign]
    async with app.run_test(size=(80, 24)) as pilot:
        app.on_scan_done("tech", [scored()], "")
        await pilot.pause()
        app.action_open_brief()
        await pilot.pause()
        assert app.screen.query_one("#pulse")
        assert app.screen.query_one("#angles")
        app.save_screenshot(str(PROJECT_ROOT / "screenshots" / "brief.svg"))

@pytest.mark.asyncio
async def test_stats_and_watch_screenshots():
    app = TrendscoutApp(topic="tech")
    app.scan_worker = lambda topic: None  # type: ignore[method-assign]
    async with app.run_test(size=(80, 24)) as pilot:
        app.on_scan_done("tech", [scored()], "")
        app.mode = "STATS"
        app.update_mode()
        await pilot.pause()
        app.save_screenshot(str(PROJECT_ROOT / "screenshots" / "stats.svg"))
        app.mode = "WATCH"
        app.update_mode()
        await pilot.pause()
        app.save_screenshot(str(PROJECT_ROOT / "screenshots" / "watch.svg"))

def test_commands_cover_features():
    names = {c.name for c in COMMANDS}
    for name in ["scan", "ideas", "stats", "watch", "report", "import-x", "topic", "sources", "theme", "history", "export", "quit", "digest", "see-me", "mystats"]:
        assert name in names
