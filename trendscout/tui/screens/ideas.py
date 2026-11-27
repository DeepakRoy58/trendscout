from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import Footer, Static

class IdeaCard(Static):
    pass

class IdeasScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static("ideas", id="title")
        yield Horizontal(id="cards")
        yield Footer()

    def update_ideas(self, ideas: list[str]) -> None:
        cards = self.query_one("#cards", Horizontal)
        cards.remove_children()
        for idx, idea in enumerate(ideas, 1):
            cards.mount(IdeaCard(f"{idx}. {idea}\nc copy", classes="card"))

    def copy_first(self) -> None:
        cards = list(self.query(IdeaCard))
        if cards:
            self.app.copy_to_clipboard(str(cards[0].render()))
