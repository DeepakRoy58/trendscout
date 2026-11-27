from __future__ import annotations

from . import medium, reddit, substack

SOURCES: dict[str, object] = {
    "medium": medium,
    "reddit": reddit,
    "substack": substack,
}
