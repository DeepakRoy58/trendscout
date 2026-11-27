from __future__ import annotations

from . import bluesky, google_trends, hn, reddit, wikipedia

SOURCES: dict[str, object] = {
    "hn": hn,
    "reddit": reddit,
    "bluesky": bluesky,
    "google_trends": google_trends,
    "wikipedia": wikipedia,
}
