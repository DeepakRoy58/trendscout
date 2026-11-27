from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import re

import yaml

from .config import PROJECT_ROOT
from .textutil import keyword_set, normalize_text

TIE_BREAK_CATEGORIES = ["career", "cloud", "competitive"]

LEARNING_INTENT_WORDS = [
    "how to", "howto", "explained", "explain", "roadmap", "cheat sheet", "cheatsheet",
    "beginner", "beginners", "tutorial", "for students", "student", "learn", "learning",
    "guide", "101", "intro", "introduction", "from scratch", "step by step",
]

@dataclass(frozen=True)
class Category:
    name: str
    keywords: list[str]
    exclude: list[str] = field(default_factory=list)
    sources: dict[str, Any] = field(default_factory=dict)

DEFAULT_CATEGORIES_PATH = PROJECT_ROOT / "config" / "categories.yaml"

def _norm(value: str) -> str:
    return normalize_text(value)

def _contains(text: str, needle: str) -> bool:
    if not needle:
        return False
    return re.search(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])", text) is not None

@lru_cache(maxsize=8)
def load_categories(path: str | None = None) -> list[Category]:
    config_path = Path(path) if path else DEFAULT_CATEGORIES_PATH
    with config_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    out: list[Category] = []
    seen = set()
    for raw in data.get("categories", []) or []:
        name = str(raw["name"]).strip()
        if name in seen:
            continue
        seen.add(name)
        out.append(
            Category(
                name=name,
                keywords=[_norm(str(k)) for k in raw.get("keywords", [])],
                exclude=[_norm(str(k)) for k in raw.get("exclude", [])],
                sources=dict(raw.get("sources", {}) or {}),
            )
        )
    return out

def category_names() -> list[str]:
    return [c.name for c in load_categories()]

def map_category(phrase: str) -> Category | None:
    text = _norm(phrase)
    if not text:
        return None
    for category in load_categories():
        if text == _norm(category.name):
            return category
    for category in load_categories():
        if _contains(text, _norm(category.name)):
            return category
    scored: list[tuple[int, Category]] = []
    keys = keyword_set(text)
    for category in load_categories():
        score = 0
        for needle in category.keywords:
            if needle and (_contains(text, needle) or needle in keys):
                score += 2 if _contains(text, needle) else 1
        if score:
            scored.append((score, category))
    if not scored:
        return None
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[0][1]

def _wins(score: int, category: Category, best: tuple[int, Category]) -> bool:
    if score > best[0]:
        return True
    if score < best[0]:
        return False
    if category.name == best[1].name:
        return False
    left = TIE_BREAK_CATEGORIES.index(category.name) if category.name in TIE_BREAK_CATEGORIES else -1
    right = TIE_BREAK_CATEGORIES.index(best[1].name) if best[1].name in TIE_BREAK_CATEGORIES else -1
    return left > right

def classify_category(title: str, description: str = "") -> Category | None:
    text = _norm(title + " " + description)
    keys = keyword_set(text)
    best: tuple[int, Category] | None = None
    for category in load_categories():
        if any(bad and bad in text for bad in category.exclude):
            continue
        score = 0
        for needle in category.keywords:
            if not needle:
                continue
            if _contains(text, needle):
                score += 2
            elif needle in keys:
                score += 1
        if score and (best is None or _wins(score, category, best)):
            best = (score, category)
    return best[1] if best else None

def learning_intent(text: str) -> bool:
    normalized = _norm(text)
    return any(word in normalized for word in LEARNING_INTENT_WORDS)

def level_for(text: str) -> str:
    normalized = _norm(text)
    if any(word in normalized for word in ["beginner", "beginners", "101", "intro", "from scratch", "for students", "student", "novice", "easy"]):
        return "beginner"
    if any(word in normalized for word in ["advanced", "deep dive", "internals", "hard", "expert", "senior"]):
        return "advanced"
    if any(word in normalized for word in ["intermediate"]):
        return "intermediate"
    return "beginner" if learning_intent(text) else "intermediate"

def no_category_message() -> str:
    names = ", ".join(category_names())
    return f"no category matches that. try: {names}"
