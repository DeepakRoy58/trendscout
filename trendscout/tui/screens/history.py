from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Footer, RichLog

class HistoryScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield RichLog(id="history-log")
        yield Footer()

    def update_history(self, items: list[str]) -> None:
        log = self.query_one("#history-log", RichLog)
        log.clear()
        for item in items:
            log.write(item)
