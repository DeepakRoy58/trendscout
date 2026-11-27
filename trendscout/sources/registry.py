from __future__ import annotations

from . import hn, medium, reddit, substack

SOURCES: dict[str, object] = {
    "hn": hn,
    "reddit": reddit,
    "medium": medium,
    "substack": substack,
}
