from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Footer, Static

HELP = """
keys
shift+tab cycles scan ideas stats watch
ctrl+p command palette
/ slash commands
? help
enter open detail
o open link
c copy idea
q quit
"""

class HelpScreen(Screen[None]):
    def compose(self) -> ComposeResult:
        yield Static(HELP, id="help")
        yield Footer()
