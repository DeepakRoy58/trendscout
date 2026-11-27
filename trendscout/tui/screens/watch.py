from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Footer, RichLog, Static

class WatchScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static("watch", id="title")
        yield RichLog(id="watch-log")
        yield Footer()

    def add_event(self, kind: str, s) -> None:
        log = self.query_one("#watch-log", RichLog)
        log.write(f"{kind} {s.item.source} {s.trend_score:.3f} {s.item.title} {s.item.url}")

    def clear(self) -> None:
        self.query_one("#watch-log", RichLog).clear()
