from __future__ import annotations

import json
import subprocess
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path

from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import DataTable, Input, Static

from ..category import category_names, map_category, no_category_message
from ..cli import scan_topic
from ..config import PROJECT_ROOT, get_config
from ..db import list_x_posts
from ..digest import append_see_me, digest_items, render_see_me, run_digest
from ..ideas import generate_ideas
from ..mystats import compute_mystats, format_mystats
from ..report import write_report
from ..sources.base import skipped
from ..sources.registry import SOURCES
from ..textutil import slugify
from ..x_csv import import_x_csv
from .screens.history import HistoryScreen
from .screens.sources import SourcesScreen
from .screens.stats import StatsScreen
from .screens.watch import WatchScreen

SPARK = "▁▂▃▄▅▆▇█"
ARROW = {"up": "↗", "flat": "→", "down": "↘", "new": "new"}

@dataclass
class Trend:
    title: str
    heat: int
    spark: list[int]
    move: str
    sources: dict[str, str]
    first_seen: str
    url: str = ""
    angles: list[tuple[str, str]] = field(default_factory=list)
    category: str = ""
    level: str = "intermediate"
    make: str = ""
    gap: bool = False

def load_trends(topic: str) -> list[Trend]:
    cfg = get_config()
    use_digest = cfg.get("tui_use_digest", False)
    if topic.strip().lower() == "all" and not use_digest:
        trends = scan_topic("all", cfg, top_n=15)
    elif use_digest:
        if topic.strip().lower() == "all":
            trends = run_digest(None)
        else:
            category = map_category(topic)
            if category is None:
                return []
            trends = run_digest(category.name)
    else:
        category = map_category(topic)
        if category is None:
            return []
        trends = scan_topic(category.name, cfg, top_n=15)
    rows = digest_items(trends)
    out: list[Trend] = []
    for e in rows:
        if not e["category"] or e["category"].lower() == "other":
            continue
        angles = [("hot take", e["post_angle"]), ("thread", e["post_angle"]), ("question", e["post_angle"]), ("how to", e["post_angle"]), ("story", e["post_angle"])]
        source_name = e["source"]
        sources = {source_name: str(e["score"])}
        out.append(
            Trend(
                title=e["title"],
                heat=int(e["heat"]),
                spark=list(e["spark"]),
                move=e["move"],
                sources=sources,
                first_seen=str(e["date"])[:16],
                url=e["url"],
                angles=angles,
                category=e["category"],
                level=e.get("level", "intermediate"),
                make=e.get("make", e.get("post_angle", "")),
                gap=bool(e.get("gap", False)),
            )
        )
    return out


def send_command(app: "TrendScout", line: str) -> None:
    line = line.strip().lstrip(":").strip()
    if not line:
        return
    cmd, _, arg = line.partition(" ")
    arg = arg.strip()
    if cmd == "quit":
        app.exit()
    elif cmd == "theme":
        app.toggle_theme(arg)
    elif cmd in ("ideas", "i"):
        app.action_ideas()
    elif cmd in ("stats", "mystats"):
        app.action_stats()
    elif cmd == "watch":
        app.action_watch()
    elif cmd == "report":
        app.action_report(arg or app.topic)
    elif cmd == "import-x":
        app.action_import_x(arg)
    elif cmd == "topic":
        if arg:
            app.scan(arg)
    elif cmd == "sources":
        app.action_sources()
    elif cmd == "history":
        app.action_history()
    elif cmd == "export":
        app.action_export()
    elif cmd in ("digest", "see-me"):
        app.action_digest(arg or app.topic)
    elif cmd == "clear":
        app.flash("cleared")
    elif cmd == "help":
        app.action_help()
    elif cmd == "scan":
        app.scan(arg if arg else app.topic)
    else:
        app.scan(line)


CSS = """
Screen { background: #000; color: #fff; layout: vertical; }
Screen.light { background: #fff; color: #000; }

#top { height: 1; padding: 0 1; background: #000; color: #8a8a8a; }
Screen.light #top { background: #fff; color: #555; }

#body { height: 1fr; }
#rail { width: 20; min-width: 20; padding: 1 2; border-right: solid #333; color: #8a8a8a; }
#ledger-wrap { width: 1fr; min-width: 30; }
#brief { width: 40; min-width: 40; padding: 1 2; border-left: solid #333; }
Screen.light #rail { border-right: solid #ccc; }
Screen.light #brief { border-left: solid #ccc; }
Screen.light #cmdbar { border-top: solid #ccc; }

DataTable { background: #000; color: #fff; height: 1fr; border: none; padding: 0 1; }
DataTable > .datatable--header { background: #000; color: #8a8a8a; text-style: none; }
DataTable > .datatable--cursor { background: #fff; color: #000; text-style: none; }
DataTable > .datatable--hover { background: #111; }
DataTable:focus > .datatable--cursor { background: #fff; color: #000; }
Screen.light DataTable { background: #fff; color: #000; }
Screen.light DataTable > .datatable--header { background: #fff; color: #555; }
Screen.light DataTable > .datatable--cursor { background: #000; color: #fff; }

#cmdbar { height: 2; border-top: solid #333; padding: 0 1; }
#mode { width: 8; background: #fff; color: #000; text-style: bold; content-align: center middle; }
Screen.light #mode { background: #000; color: #fff; }
Input { border: none; height: 1; padding: 0 1; background: #000; color: #fff; }
Input:focus { border: none; background: #000; }
Input > .input--placeholder { color: #555; }
Input > .input--cursor { background: #fff; color: #000; }
Screen.light Input { background: #fff; color: #000; }
#hints { height: 1; padding: 0 1; color: #8a8a8a; }
"""


class TrendScout(App):
    CSS = CSS
    BINDINGS = [
        ("j", "move(1)", "down"), ("k", "move(-1)", "up"),
        ("i", "ideas", "angles"), ("enter", "ideas", "brief"),
        ("o", "open", "open"), ("r", "rescan", "rescan"),
        ("colon", "command", "command"), ("question_mark", "help", "help"),
        ("escape", "back", "back"), ("ctrl+p", "command", "palette"),
        ("t", "theme", "theme"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.topic = "all"
        self.trends: list[Trend] = []
        self.mode = "SCAN"
        self.show_angles = False
        self.watch_enabled = False
        self.history: list[str] = []

    def compose(self) -> ComposeResult:
        yield Static(id="top")
        with Horizontal(id="body"):
            yield Static(id="rail")
            with VerticalScroll(id="ledger-wrap"):
                yield DataTable(id="ledger", cursor_type="row", zebra_stripes=False)
            yield Static(id="brief")
        with Horizontal(id="cmdbar"):
            yield Static(" SCAN ", id="mode")
            yield Input(placeholder=":command or a topic", id="cmd")
        yield Static("j k move   enter brief   o open   r rescan   : command   t theme   ? help", id="hints")

    def on_mount(self) -> None:
        table = self.query_one(DataTable)
        table.add_columns("#", "trend", "heat", "24h", "")
        self.scan(self.topic)
        table.focus()

    def on_resize(self) -> None:
        w = self.size.width
        self.query_one("#rail").display = w >= 100
        self.query_one("#brief").display = w >= 78
        self.call_after_refresh(self.render_all)

    def scan(self, topic: str) -> None:
        phrase = topic.strip()
        if phrase.lower() == "all":
            self.topic = "all"
        else:
            category = map_category(phrase)
            if category is None:
                self.flash(no_category_message())
                return
            self.topic = category.name
        self.history.append(f"scan {self.topic}")
        self.scan_worker()

    @work(exclusive=True, thread=True)
    def scan_worker(self) -> None:
        try:
            trends = load_trends(self.topic)
            error = ""
        except Exception as exc:
            trends = []
            error = f"failed {exc.__class__.__name__}"
        self.call_from_thread(self.on_scan_done, trends, error)

    def on_scan_done(self, trends: list[Trend], error: str) -> None:
        self.trends = trends
        self.show_angles = False
        if error:
            self.flash(error)
        self.render_all()

    def render_all(self) -> None:
        self.render_top()
        self.render_rail()
        self.render_ledger()
        self.render_brief()

    def render_top(self) -> None:
        t = Text()
        t.append(" TRENDSCOUT ", style="reverse bold")
        t.append("   ")
        tabs = ["all"] + category_names()
        for tab in tabs:
            style = "reverse" if tab.lower() == self.topic.lower() else "#8a8a8a"
            t.append(f" {tab} ", style=style)
        self.query_one("#top", Static).update(t)

    def render_rail(self) -> None:
        r = Text()
        r.append("sources\n", style="#8a8a8a")
        for name in SOURCES:
            state = "✕" if skipped(name) else "●"
            r.append(f"{state} {name}\n", style="" if state == "●" else "#8a8a8a")
        r.append("\nwindow\n", style="#8a8a8a")
        r.append(" 6h \n", style="reverse")
        r.append(" 24h\n 7d\n", style="#8a8a8a")
        r.append("\nlegend\n", style="#8a8a8a")
        r.append("↗ rising\n→ steady\n↘ fading", style="#8a8a8a")
        self.query_one("#rail", Static).update(r)

    def render_ledger(self) -> None:
        table = self.query_one(DataTable)
        keep = table.cursor_row if table.row_count else 0
        table.clear()
        room = max(16, self.query_one("#ledger-wrap").size.width - 28)
        for n, tr in enumerate(self.trends, 1):
            title = tr.title if len(tr.title) <= room else tr.title[: room - 1] + "…"
            tag = f"{tr.category} · {tr.level}"
            spark = "".join(SPARK[v] for v in tr.spark) if tr.spark else "new"
            arrow = ARROW.get(tr.move, "new")
            table.add_row(str(n), title + "\n" + tag, "█" * tr.heat + "░" * (6 - tr.heat), spark, arrow)
        table.move_cursor(row=min(keep, len(self.trends) - 1))

    def current(self) -> Trend | None:
        table = self.query_one(DataTable)
        if not self.trends or not table.row_count:
            return None
        return self.trends[table.cursor_row]

    def render_brief(self) -> None:
        tr = self.current()
        if not tr:
            return
        b = Text()
        if self.show_angles:
            b.append("post angles\n\n", style="#8a8a8a")
            for n, (kind, draft) in enumerate(tr.angles, 1):
                b.append(f"{n}  {kind}\n", style="bold")
                b.append(f"{draft}\n\n", style="#8a8a8a")
            b.append("1-5 copy   esc back", style="#8a8a8a")
        else:
            b.append("brief\n\n", style="#8a8a8a")
            b.append(tr.title + "\n\n", style="bold")
            b.append("seen on\n", style="#8a8a8a")
            for src, stat in tr.sources.items():
                b.append(f"{src} · {stat}\n")
            b.append(f"\nfirst seen {tr.first_seen}\n", style="#8a8a8a")
            b.append(f"\ncategory {tr.category} · level {tr.level}\n", style="#8a8a8a")
            b.append(f"make this {tr.make}\n", style="bold")
            if tr.gap:
                b.append("gap write it first before mainstream coverage\n", style="#8a8a8a")
            b.append("\npress ", style="#8a8a8a")
            b.append(" i ", style="reverse")
            b.append(" for post angles", style="#8a8a8a")
        self.query_one("#brief", Static).update(b)

    def set_mode(self, name: str) -> None:
        self.mode = name
        self.query_one("#mode", Static).update(f" {name} ")

    def flash(self, msg: str) -> None:
        self.query_one("#hints", Static).update(msg)

    def toggle_theme(self, arg: str = "") -> None:
        if arg == "light":
            self.screen.add_class("light")
        elif arg == "dark":
            self.screen.remove_class("light")
        else:
            self.screen.toggle_class("light")

    @on(DataTable.RowHighlighted)
    def _row(self) -> None:
        self.render_brief()

    @on(Input.Submitted)
    def _submit(self, e: Input.Submitted) -> None:
        send_command(self, e.value)
        e.input.value = ""
        self.query_one(DataTable).focus()
        self.set_mode("SCAN")

    def action_move(self, d: int) -> None:
        t = self.query_one(DataTable)
        t.action_cursor_down() if d > 0 else t.action_cursor_up()

    def action_ideas(self) -> None:
        self.show_angles = True
        self.set_mode("BRIEF")
        self.render_brief()

    def action_back(self) -> None:
        self.show_angles = False
        self.set_mode("SCAN")
        self.query_one(DataTable).focus()
        self.render_brief()

    def action_open(self) -> None:
        tr = self.current()
        if tr and tr.url:
            webbrowser.open(tr.url)
        else:
            self.flash("no link for this item")

    def action_rescan(self) -> None:
        self.scan(self.topic)

    def action_command(self) -> None:
        self.set_mode("CMD")
        self.query_one(Input).focus()

    def action_theme(self) -> None:
        self.toggle_theme("")

    def action_help(self) -> None:
        self.flash("j k move · enter brief · i angles · o open · r rescan · : command · t theme · esc back")

    def action_stats(self) -> None:
        self.set_mode("STATS")
        self.stats_worker()

    @work(exclusive=True, thread=True)
    def stats_worker(self) -> None:
        try:
            stats = compute_mystats(list_x_posts(), top_n=5)
            kpi = format_mystats(stats, top_n=5)
            screen = StatsScreen()
            self.call_from_thread(self.push_screen, screen)
            self.call_from_thread(screen.update_stats, kpi, "", "", stats["best_by_impressions"])
        except Exception as exc:
            self.call_from_thread(self.flash, f"failed {exc.__class__.__name__}")

    def action_watch(self) -> None:
        self.watch_enabled = not self.watch_enabled
        self.set_mode("WATCH" if self.watch_enabled else "SCAN")
        self.history.append("watch")
        if self.watch_enabled:
            screen = WatchScreen()
            self.push_screen(screen)
            for s in self.trends[:5]:
                self.call_after_refresh(screen.add_event, "new", s.title)
        else:
            self.action_back()

    def action_sources(self) -> None:
        screen = SourcesScreen()
        self.push_screen(screen)
        self.call_after_refresh(screen.update_sources, "\n".join(sorted(SOURCES.keys())))

    def action_history(self) -> None:
        screen = HistoryScreen()
        self.push_screen(screen)
        self.call_after_refresh(screen.update_history, self.history)

    def action_export(self) -> None:
        out = PROJECT_ROOT / "reports" / f"tui-export-{slugify(self.topic)}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        # export current trends, no secrets
        data = [tr.__dict__ for tr in self.trends]
        out.write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.flash(f"exported {out}")

    def action_digest(self, topic: str) -> None:
        self.digest_worker(topic)

    @work(exclusive=True, thread=True)
    def digest_worker(self, topic: str) -> None:
        try:
            trends = run_digest(topic)
            markdown = render_see_me(digest_items(trends), topic)
            append_see_me(PROJECT_ROOT / "see-me.md", markdown)
            text = "saved see-me"
        except Exception as exc:
            text = f"failed {exc.__class__.__name__}"
        self.call_from_thread(self.flash, text)

    def action_report(self, topic: str) -> None:
        self.report_worker(topic)

    @work(exclusive=True, thread=True)
    def report_worker(self, topic: str) -> None:
        try:
            trends = scan_topic(topic, get_config(), top_n=15)
            ideas = generate_ideas(topic, trends, limit=5)
            path = write_report(topic, trends, "no imported x stats", ideas)
            text = f"wrote {path}"
        except Exception as exc:
            text = f"failed {exc.__class__.__name__}"
        self.call_from_thread(self.flash, text)

    def action_import_x(self, path: str) -> None:
        try:
            count = import_x_csv(path)
            self.flash(f"imported {count}")
        except Exception as exc:
            self.flash(f"failed {exc.__class__.__name__}")

    def action_back(self) -> None:
        if len(self.screen_stack) > 1:
            self.pop_screen()
        self.set_mode("SCAN")

    def git_branch(self) -> str:
        try:
            return subprocess.check_output(["git", "-C", str(PROJECT_ROOT), "branch", "--show-current"], text=True, timeout=1).strip() or "main"
        except Exception:
            return "main"


if __name__ == "__main__":
    TrendScout().run()
