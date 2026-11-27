from __future__ import annotations

from rich.text import Text

def score_bar(value: float, width: int = 12) -> Text:
    value = max(0.0, min(1.0, value))
    filled = int(round(value * width))
    return Text("█" * filled + "░" * (width - filled))
