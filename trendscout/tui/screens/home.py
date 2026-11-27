from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Footer, Static

from ..widgets.prompt import PromptBox

LOGO = """
                    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████
                    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██
                    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██
                    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██
                    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██
                    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██    ██
                    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██    ██          ██    ██
                    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████    ██████████████
"""

class HomeScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static(LOGO, id="logo")
        yield Static("first half dim second half bright", id="logo-hint")
        yield PromptBox(id="prompt-box")
        yield Static("~/trendscout:main", id="cwd")
        yield Static("shift+tab modes  ctrl+p commands", id="keys")
        yield Footer()
