from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import DataTable, Footer, Static

class StatsScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static("stats", id="title")
        yield Static("best posts", id="best-posts")
        yield DataTable(id="hours-table")
        yield Static("sparklines ██▁▂▃", id="sparklines")
        yield Footer()

    def update_stats(self, markdown: str, hours: list[dict], sparkline: str) -> None:
        self.query_one("#best-posts", Static).update(markdown)
        table = self.query_one("#hours-table", DataTable)
        table.clear()
        if not table.columns:
            table.add_columns("hour", "posts", "avg engagement", "avg impressions")
        for row in hours:
            table.add_row(str(row["hour"]), str(row["posts"]), f"{row['avg_engagement_rate']*100:.2f}%", f"{row['avg_impressions']:.0f}")
        self.query_one("#sparklines", Static).update("sparklines " + sparkline)
