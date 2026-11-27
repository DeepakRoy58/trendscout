from __future__ import annotations

import re
from typing import Iterable

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "how", "in", "is", "it", "its", "of", "on", "or", "that", "the", "this", "to",
    "was", "what", "when", "where", "who", "why", "will", "with", "you", "your",
    "i", "we", "they", "them", "our", "not", "but", "can", "just", "like", "new",
}

WORD_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def normalize_text(text: str) -> str:
    return " ".join(WORD_RE.findall(text.lower()))


def keywords(text: str, *, keep_numbers: bool = True) -> list[str]:
    tokens = [t.lower() for t in WORD_RE.findall(text)]
    out: list[str] = []
    for token in tokens:
        if token in STOPWORDS:
            continue
        if len(token) <= 2 and not (keep_numbers and token.isdigit()):
            continue
        if not keep_numbers and token.isdigit():
            continue
        out.append(token)
    return out


def keyword_set(text: str) -> set[str]:
    return set(keywords(text))


def jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    sa = set(a)
    sb = set(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def slugify(text: str, max_len: int = 60) -> str:
    slug = "-".join(WORD_RE.findall(text.lower())) or "topic"
    return slug[:max_len].strip("-") or "topic"
