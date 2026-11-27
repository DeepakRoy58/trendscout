from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Footer, Static

class SourcesScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static("sources", id="title")
        yield Static("pending", id="source-list")
        yield Footer()

    def update_sources(self, text: str) -> None:
        self.query_one("#source-list", Static).update(text)
