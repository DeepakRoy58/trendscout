from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import DataTable, Static

class StatsScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static("stats", id="title")
        yield Static("kpi", id="kpi")
        yield Static("when you get seen", id="grid")
        yield DataTable(id="top-posts")
        yield Static("sparklines", id="sparklines")

    def update_stats(self, kpi: str, grid: str, sparkline: str, rows: list[dict]) -> None:
        self.query_one("#kpi", Static).update(kpi)
        self.query_one("#grid", Static).update(grid)
        self.query_one("#sparklines", Static).update(sparkline)
        table = self.query_one("#top-posts", DataTable)
        table.clear()
        if not table.columns:
            table.add_columns("post", "impressions", "engagement")
        for row in rows:
            table.add_row(str(row.get("text", ""))[:40], str(int(row.get("impressions", 0) or 0)), f"{float(row.get('engagement_rate', 0) or 0)*100:.2f}%")
