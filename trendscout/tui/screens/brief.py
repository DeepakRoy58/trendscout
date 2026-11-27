from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import Static

from ...models import ScoredItem
from ...ideas import generate_ideas

class BriefScreen(Screen[None]):
    def __init__(self, scored: ScoredItem | None = None, topic: str = "AI", help_text: str = "") -> None:
        super().__init__()
        self.scored = scored
        self.topic = topic
        self.help_text = help_text

    def compose(self) -> ComposeResult:
        yield Horizontal(
            Static(self.pulse_text(), id="pulse"),
            Static(self.angles_text(), id="angles"),
        )
        yield Static(self.help_text or "1-5 copy angle  o open  r rescan  esc back", id="hint")

    def pulse_text(self) -> str:
        if self.help_text:
            return self.help_text
        s = self.scored
        if s is None:
            return "keys\nj/k move\nenter brief\no open\nc copy\n: command\n? help"
        lines = ["pulse"]
        for source in s.cluster_sources or [s.item.source]:
            lines.append(f"{source} ▁▂▃▅▇█")
        lines.append("")
        lines.append("one sentence read")
        lines.append(f"{s.item.title}. score {s.trend_score:.3f}.")
        return "\n".join(lines)

    def angles_text(self) -> str:
        if self.help_text or self.scored is None:
            return "help"
        ideas = generate_ideas(self.topic, [self.scored], limit=5)
        return "post angles\n" + "\n".join(f"{idx}. {idea}" for idx, idea in enumerate(ideas, 1))

    @classmethod
    def help(cls) -> "BriefScreen":
        return cls(help_text="keys\nj k move\nenter brief\no open\nc copy\nr rescan\n: command\n? help\nq quit")
