from __future__ import annotations

import json
import logging
import time
from typing import Any
from urllib.parse import quote

import requests

from .config import cache_ttl_seconds, get_config
from .db import cache_get, cache_set

logger = logging.getLogger("trendscout.http")

USER_AGENT = "trendscout/0.1 personal-use free-public-api"
DEFAULT_TIMEOUT = 20


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json"})
    return s


def cached_get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    cache_key: str | None = None,
    ttl_seconds: int | None = None,
    auth: tuple[str, str] | None = None,
    sleep_seconds: float = 0.2,
) -> Any:
    key = cache_key or "GET " + url + " " + json.dumps(params or {}, sort_keys=True)
    cached = cache_get(key)
    if cached is not None:
        return json.loads(cached)

    ttl = cache_ttl_seconds(get_config()) if ttl_seconds is None else ttl_seconds
    session = _session()
    req_headers = dict(headers or {})
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            resp = session.get(url, params=params, headers=req_headers, auth=auth, timeout=DEFAULT_TIMEOUT)
            if resp.status_code == 429:
                last_error = RuntimeError(f"429 rate limited: {url}")
                time.sleep(min(30, (attempt + 1) * 5))
                continue
            resp.raise_for_status()
            data = resp.json()
            cache_set(key, json.dumps(data), ttl)
            if sleep_seconds:
                time.sleep(sleep_seconds)
            return data
        except Exception as exc:  # noqa: BLE001 - sources fail gracefully upstream
            last_error = exc
            logger.warning("request failed url=%s attempt=%s", url, attempt + 1)
            time.sleep(min(5, attempt + 1))
    raise RuntimeError(f"request failed: {url}: {last_error}")


def cached_get_text(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    cache_key: str | None = None,
    ttl_seconds: int | None = None,
    sleep_seconds: float = 0.2,
) -> str:
    key = cache_key or "TEXT GET " + url + " " + json.dumps(params or {}, sort_keys=True)
    cached = cache_get(key)
    if cached is not None:
        return cached

    ttl = cache_ttl_seconds(get_config()) if ttl_seconds is None else ttl_seconds
    session = _session()
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            resp = session.get(url, params=params, headers=headers or {}, timeout=DEFAULT_TIMEOUT)
            if resp.status_code in (429, 403):
                last_error = RuntimeError(f"{resp.status_code} blocked: {url}")
                time.sleep(min(30, (attempt + 1) * 5))
                continue
            resp.raise_for_status()
            text = resp.text
            cache_set(key, text, ttl)
            if sleep_seconds:
                time.sleep(sleep_seconds)
            return text
        except Exception as exc:  # noqa: BLE001 - sources fail gracefully upstream
            last_error = exc
            time.sleep(min(5, attempt + 1))
    raise RuntimeError(f"request failed: {url}: {last_error}")


def post_json(
    url: str,
    *,
    json_body: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    auth: tuple[str, str] | None = None,
) -> Any:
    session = _session()
    resp = session.post(url, json=json_body, data=data, headers=headers or {}, auth=auth, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def urlquote(value: str) -> str:
    return quote(value, safe="")
