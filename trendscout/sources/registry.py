from __future__ import annotations

from . import bluesky, hn, reddit

SOURCES: dict[str, object] = {
    "hn": hn,
    "reddit": reddit,
    "bluesky": bluesky,
}
