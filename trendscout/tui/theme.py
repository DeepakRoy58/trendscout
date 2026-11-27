from __future__ import annotations

from dataclasses import dataclass

# black and white only
# selection inverse video
# no accent color
@dataclass(frozen=True)
class Theme:
    name: str
    background: str
    text: str
    secondary: str
    faint: str
    line: str
    inverse_bg: str
    inverse_text: str

DARK = Theme("dark", "#000000", "#ffffff", "#8a8a8a", "#555555", "#333333", "#ffffff", "#000000")
LIGHT = Theme("light", "#ffffff", "#000000", "#666666", "#999999", "#cccccc", "#000000", "#ffffff")
THEMES = {"dark": DARK, "light": LIGHT}

def get_theme(name: str) -> Theme:
    return THEMES.get(name, DARK)
