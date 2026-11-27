from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

from .category import map_category, no_category_message
from .config import PROJECT_ROOT, clear_config_cache, get_config, load_config, source_config
from .db import init_db, list_x_posts, store_items
from .digest import append_see_me, digest_items, render_see_me, run_digest
from .ideas import format_ideas, generate_ideas
from .models import ScoredItem
from .mystats import compute_mystats, format_mystats
from .report import write_report
from .scoring import score_items
from .sources.base import clear_skipped, note_skipped, skipped
from .sources.registry import SOURCES
from .digest_sources import test_sources, write_dead_sources
from .textutil import slugify
from .x_csv import import_x_csv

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
            query = "" if topic.strip().lower() == "all" else topic
            items.extend(module.fetch(query))  # type: ignore[attr-defined]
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


def cmd_import_x(args: argparse.Namespace) -> int:
    _load(args)
    init_db()
    count = import_x_csv(args.csv_path)
    print(f"imported {count} X posts from {args.csv_path}")
    return 0


def cmd_mystats(args: argparse.Namespace) -> int:
    _load(args)
    init_db()
    posts = list_x_posts()
    stats = compute_mystats(posts, top_n=args.top)
    print(format_mystats(stats, top_n=args.top))
    return 0


def cmd_ideas(args: argparse.Namespace) -> int:
    cfg = _load(args)
    trends = scan_topic(args.topic, cfg, top_n=10)
    ideas = generate_ideas(args.topic, trends, limit=5, use_llm=args.llm, config=cfg)
    print(format_ideas(ideas))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    cfg = _load(args)
    trends = scan_topic(args.topic, cfg, top_n=args.limit)
    posts = list_x_posts()
    stats_markdown = format_mystats(compute_mystats(posts, top_n=5), top_n=5)
    ideas = generate_ideas(args.topic, trends, limit=5, use_llm=args.llm, config=cfg)
    path = write_report(args.topic, trends, stats_markdown, ideas)
    print(f"wrote {path}")
    return 0


def cmd_tui(args: argparse.Namespace) -> int:
    _load(args)
    from .tui.app import TrendScout

    app = TrendScout()
    app.run()
    return 0


def cmd_digest(args: argparse.Namespace) -> int:
    _load(args)
    topic = args.topic
    if topic:
        if map_category(topic) is None:
            print(no_category_message())
            return 0
    trends = run_digest(topic or None, threshold=args.threshold)
    entries = digest_items(trends)
    markdown = render_see_me(entries, topic or "all", threshold=args.threshold)
    print(markdown)
    if args.save:
        append_see_me(Path(args.save), markdown)
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    _load(args)
    category = map_category(args.phrase)
    if category is None:
        print(no_category_message())
        return 0
    trends = run_digest(category.name, threshold=args.threshold)
    entries = digest_items(trends)
    markdown = render_see_me(entries, category.name, threshold=args.threshold)
    print(markdown)
    if args.save:
        append_see_me(Path(args.save), markdown)
    return 0


def cmd_sources(args: argparse.Namespace) -> int:
    _load(args)
    if args.test:
        statuses = test_sources()
        for status in statuses:
            print(f"{status.label()} http={status.http_code} items={status.item_count} latency={status.latency_ms}ms")
        write_dead_sources(PROJECT_ROOT / "SETUP_TODO.md", statuses)
        return 0
    print("digest sources: reddit rss, medium, substack, dev.to, freecodecamp, stackexchange, github, hn, codeforces, lobsters, engineering blogs")
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    import time

    cfg = _load(args)
    last_scores: dict[tuple[str, str, str], float] = {}
    seen: set[tuple[str, str, str]] = set()
    every = max(1, int(args.every))
    print(f'watching "{args.topic}" every {every}s; printing only new or rapidly rising items')
    try:
        while True:
            trends = scan_topic(args.topic, cfg, top_n=args.limit)
            for s in trends:
                key = s.item.key()
                current = float(s.trend_score)
                previous = last_scores.get(key)
                is_new = key not in seen
                is_rising = previous is not None and current >= previous * args.rising_threshold and current > previous
                if is_new or is_rising:
                    kind = "new" if is_new else "rising"
                    print(f"{kind}\t{s.item.source}\t{current:.3f}\t{s.item.url}\t{s.item.title}")
                last_scores[key] = current
                seen.add(key)
            time.sleep(every)
    except KeyboardInterrupt:
        print("\nstopped watch")
        return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="trendscout", description="Free personal trend scanner.")
    parser.add_argument("--config", help="Path to config.yaml")
    sub = parser.add_subparsers(dest="command", required=False)

    tui = sub.add_parser("tui", help="Launch the optional terminal UI.")
    tui.set_defaults(func=cmd_tui)

    scan = sub.add_parser("scan", help="Fetch enabled sources and print top trends.")
    scan.add_argument("topic")
    scan.add_argument("--limit", type=int, default=15)
    scan.set_defaults(func=cmd_scan)

    import_x = sub.add_parser("import-x", help="Import a manually exported X analytics CSV.")
    import_x.add_argument("csv_path")
    import_x.set_defaults(func=cmd_import_x)

    mystats = sub.add_parser("mystats", help="Show stats for imported X posts.")
    mystats.add_argument("--top", type=int, default=5)
    mystats.set_defaults(func=cmd_mystats)

    ideas = sub.add_parser("ideas", help="Output 5 post ideas in different angles.")
    ideas.add_argument("topic")
    ideas.add_argument("--llm", action="store_true", help="Optional LLM enhancement; default works with no LLM.")
    ideas.set_defaults(func=cmd_ideas)

    report = sub.add_parser("report", help="Write markdown report to reports/YYYY-MM-DD-topic.md.")
    report.add_argument("topic")
    report.add_argument("--limit", type=int, default=15)
    report.add_argument("--llm", action="store_true")
    report.set_defaults(func=cmd_report)

    digest = sub.add_parser("digest", help="Category-first student/dev digest.")
    digest.add_argument("topic", nargs="?", default=None)
    digest.add_argument("--save", default=None)
    digest.add_argument("--threshold", type=float, default=0.25)
    digest.set_defaults(func=cmd_digest)

    ask = sub.add_parser("ask", help="Map natural phrase to category and digest it.")
    ask.add_argument("phrase")
    ask.add_argument("--save", default=None)
    ask.add_argument("--threshold", type=float, default=0.25)
    ask.set_defaults(func=cmd_ask)

    sources = sub.add_parser("sources", help="Show or test digest sources.")
    sources.add_argument("--test", action="store_true")
    sources.set_defaults(func=cmd_sources)

    see_me = sub.add_parser("see-me", help="Alias for digest; save exciting items to see-me.md.")
    see_me.add_argument("topic", nargs="?", default=None)
    see_me.add_argument("--save", default="see-me.md")
    see_me.add_argument("--threshold", type=float, default=0.25)
    see_me.set_defaults(func=cmd_digest)

    watch = sub.add_parser("watch", help="Re-scan on interval; print only new or rapidly rising items.")
    watch.add_argument("topic")
    watch.add_argument("--every", type=int, default=60)
    watch.add_argument("--limit", type=int, default=15)
    watch.add_argument("--rising-threshold", type=float, default=1.2)
    watch.set_defaults(func=cmd_watch)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        return cmd_tui(args)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
