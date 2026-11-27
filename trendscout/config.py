from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_env_file(path: Path) -> None:
    """Read a simple KEY=VALUE .env file without external dependency."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def load_env(project_root: Path = PROJECT_ROOT) -> None:
    load_env_file(project_root / ".env")


@lru_cache(maxsize=8)
def load_config(path: str | None = None) -> dict[str, Any]:
    load_env(PROJECT_ROOT)
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with config_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    if not isinstance(data, dict):
        raise ValueError(f"config must be a mapping: {config_path}")
    return data


def get_config() -> dict[str, Any]:
    return load_config()


def cache_ttl_seconds(config: dict[str, Any] | None = None) -> int:
    cfg = config or get_config()
    return int(cfg.get("cache_ttl_seconds", 900))


def topic_config(topic: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = config or get_config()
    wanted = topic.strip().lower()
    for entry in cfg.get("topics", []) or []:
        if str(entry.get("name", "")).strip().lower() == wanted:
            return dict(entry)
    return {"name": topic, "subreddits": [], "weight": 1.0}


def source_config(source: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = config or get_config()
    sources = cfg.get("sources", {}) or {}
    value = sources.get(source, {}) or {}
    return {"enabled": True, "weight": 1.0, **value}


def scoring_config(config: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg = config or get_config()
    defaults = {
        "velocity": 0.45,
        "recency": 0.30,
        "cross_source": 0.25,
        "recency_window_hours": 48,
        "recency_half_life_hours": 24,
        "cross_source_boost": 1.25,
        "cluster_keyword_overlap": 0.35,
    }
    defaults.update(cfg.get("scoring", {}) or {})
    return defaults


def db_path(config: dict[str, Any] | None = None) -> Path:
    cfg = config or get_config()
    raw = cfg.get("db_path", "data.db")
    return (PROJECT_ROOT / raw).resolve()


def clear_config_cache() -> None:
    load_config.cache_clear()
