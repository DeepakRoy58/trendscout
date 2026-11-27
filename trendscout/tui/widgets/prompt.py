from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Input, Static

class PromptBox(Static):
    def compose(self) -> ComposeResult:
        yield Input(placeholder='Ask anything... "what\'s trending in AI agents"', id="prompt-input")
        yield Static("Scan · AI agents", id="mode-line")
