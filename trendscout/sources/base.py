from __future__ import annotations

from ..models import Item

SKIPPED: dict[str, list[str]] = {}


def clear_skipped(source: str | None = None) -> None:
    if source is None:
        SKIPPED.clear()
    else:
        SKIPPED.pop(source, None)


def note_skipped(source: str, reason: str) -> None:
    SKIPPED.setdefault(source, []).append(reason)


def skipped(source: str) -> list[str]:
    return list(SKIPPED.get(source, []))


def empty() -> list[Item]:
    return []
