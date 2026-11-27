from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import RichLog, Static

class WatchScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static("watch", id="title")
        yield RichLog(id="watch-log")
        yield Static("new rising", id="hint")

    def add_event(self, kind: str, text: str) -> None:
        self.query_one("#watch-log", RichLog).write(f"{kind} {text}")

    def clear(self) -> None:
        self.query_one("#watch-log", RichLog).clear()
