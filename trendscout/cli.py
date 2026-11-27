from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

from .config import clear_config_cache, get_config, load_config, source_config
from .db import init_db, store_items
from .models import ScoredItem
from .scoring import score_items
from .sources.base import clear_skipped, note_skipped, skipped
from .sources.registry import SOURCES
from .textutil import slugify

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def _load(args: argparse.Namespace) -> dict[str, Any]:
    if getattr(args, "config", None):
        clear_config_cache()
        return load_config(args.config)
    return get_config()


def scan_topic(topic: str, config: dict[str, Any] | None = None, *, top_n: int = 15) -> list[ScoredItem]:
    cfg = config or get_config()
    init_db()
    clear_skipped()
    items = []
    for name, module in SOURCES.items():
        if not source_config(name, cfg).get("enabled", True):
            continue
        try:
            items.extend(module.fetch(topic))  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001 - sources fail gracefully
            note_skipped(name, f"source raised {exc.__class__.__name__}: {exc}")
    scored = score_items(items, cfg)
    store_items(items)
    return scored[:top_n]


def print_scan(topic: str, scored: list[ScoredItem]) -> None:
    print(f'TOP {len(scored)} TRENDS for "{topic}"')
    print("source\tscore\tlink\ttitle")
    for idx, s in enumerate(scored, 1):
        print(f"{idx}.\t{s.item.source}\t{s.trend_score:.3f}\t{s.item.url}\t{s.item.title}")
    print("\nSKIPPED SOURCES")
    any_skipped = False
    for name in SOURCES:
        reasons = skipped(name)
        if reasons:
            any_skipped = True
            print(f"- {name}: {'; '.join(reasons)}")
    if not any_skipped:
        print("- none")


def cmd_scan(args: argparse.Namespace) -> int:
    cfg = _load(args)
    scored = scan_topic(args.topic, cfg, top_n=args.limit)
    print_scan(args.topic, scored)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="trendscout", description="Free personal trend scanner.")
    parser.add_argument("--config", help="Path to config.yaml")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Fetch enabled sources and print top trends.")
    scan.add_argument("topic")
    scan.add_argument("--limit", type=int, default=15)
    scan.set_defaults(func=cmd_scan)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
