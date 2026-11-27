from __future__ import annotations

from datetime import datetime, timezone
from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import DataTable, Footer, Static

from ...models import ScoredItem
from ...scoring import parse_iso
from ..widgets.score_bar import score_bar
from ..widgets.source_badge import source_badge

def age(item_iso: str) -> str:
    try:
        hours = int((datetime.now(timezone.utc) - parse_iso(item_iso)).total_seconds() // 3600)
    except Exception:
        return "?"
    return f"{hours}h"

def velocity_arrow(score: float) -> str:
    return "↑" if score >= 0.5 else "↓"

class TrendsScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static("trends", id="title")
        table = DataTable(id="trends-table")
        table.add_columns("rank", "source", "score", "age", "comments", "vel", "title")
        yield table
        yield Static("detail", id="detail-panel")
        yield Static("sources pending", id="source-status")
        yield Footer()

    def update_trends(self, trends: list[ScoredItem], source_status: str) -> None:
        table = self.query_one("#trends-table", DataTable)
        table.clear()
        for idx, s in enumerate(trends, 1):
            table.add_row(
                str(idx),
                source_badge(s.item.source),
                score_bar(s.trend_score, 8).plain + f" {s.trend_score:.3f}",
                age(s.item.created_at),
                str(s.item.comments),
                velocity_arrow(s.velocity),
                s.item.title,
                key=s.item.url or str(idx),
            )
        self.query_one("#source-status", Static).update(source_status)
        if trends:
            self.show_detail(trends[0])

    def show_detail(self, s: ScoredItem) -> None:
        text = (
            f"{s.item.title}\n"
            f"source {s.item.source} score {s.trend_score:.3f}\n"
            f"velocity {s.velocity:.3f} recency {s.recency:.3f} cross {s.cross_source:.3f}\n"
            f"{s.item.url}"
        )
        self.query_one("#detail-panel", Static).update(text)
