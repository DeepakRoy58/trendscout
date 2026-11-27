from __future__ import annotations

import json
import os
import subprocess
import webbrowser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import DataTable, Footer, Input, Static
from textual import work

from ..cli import scan_topic
from ..config import PROJECT_ROOT, get_config
from ..db import list_x_posts
from ..digest import append_see_me, digest_items, render_see_me
from ..ideas import generate_ideas
from ..mystats import compute_mystats, format_mystats
from ..models import ScoredItem
from ..report import write_report
from ..sources.base import skipped
from ..sources.registry import SOURCES
from ..textutil import slugify
from ..x_csv import import_x_csv
from .commands import COMMANDS, names
from .screens.brief import BriefScreen
from .theme import get_theme
from .widgets.score_bar import score_bar

CSS = """
Screen { background: #000000; color: #ffffff; }
#top { height: 1; background: #000000; color: #ffffff; }
.tag { width: auto; background: #ffffff; color: #000000; padding: 0 1; }
#topics { width: 1fr; padding-left: 1; }
#refreshed { width: auto; color: #8a8a8a; }
#main { height: 1fr; }
#left { width: 40; border-right: solid #333333; padding: 0 1; }
#ledger { width: 1fr; border-right: solid #333333; }
#brief { width: 42; padding: 0 1; }
#mode-line { height: 1; background: #000000; color: #ffffff; }
#command { height: 1; border: none; background: #000000; color: #ffffff; padding: 0; }
#hint { height: 1; color: #555555; }
DataTable { background: #000000; color: #ffffff; }
DataTable > .datatable--header { color: #8a8a8a; }
DataTable > .datatable--cursor { background: #ffffff; color: #000000; }
Input { border: none; }
@media (max-width: 100) { #brief { display: none; } }
@media (max-width: 80) { #left { display: none; } #brief { display: none; } }
.light { background: #ffffff; color: #000000; }
"""

class TrendscoutApp(App[None]):
    css = CSS
    title = "trendscout"

    BINDINGS = [
        Binding(":", "command", "command"),
        Binding("q", "quit", "quit"),
        Binding("ctrl+c", "quit", "quit"),
        Binding("shift+tab", "cycle_mode", "mode"),
        Binding("j", "down", "down"),
        Binding("k", "up", "up"),
        Binding("down", "down", "down"),
        Binding("up", "up", "up"),
        Binding("enter", "open_brief", "brief"),
        Binding("o", "open_link", "open"),
        Binding("c", "copy_angle", "copy"),
        Binding("i", "open_brief", "brief"),
        Binding("r", "rescan", "rescan"),
        Binding("escape", "back", "back"),
        Binding("1", "copy_angle_1", "1"),
        Binding("2", "copy_angle_2", "2"),
        Binding("3", "copy_angle_3", "3"),
        Binding("4", "copy_angle_4", "4"),
        Binding("5", "copy_angle_5", "5"),
        Binding("question_mark", "help", "help"),
    ]

    def __init__(self, topic: str = "AI", theme: str = "dark") -> None:
        super().__init__()
        self.topic = topic
        self.theme_name = theme
        self.mode = "SCAN"
        self.trends: list[ScoredItem] = []
        self.selected = 0
        self.history: list[str] = []
        self.status = "pending"
        self.refreshed = "never"
        self.watch_enabled = False
        self._command_completions: list[str] = names()

    def compose(self) -> ComposeResult:
        yield Horizontal(
            Static(" TRENDSCOUT ", classes="tag"),
            Static(f"[{self.topic}] +", id="topics"),
            Static("refreshed never", id="refreshed"),
            id="top",
        )
        yield Horizontal(
            Vertical(Static("sources", id="sources"), Static("window 24h", id="window"), id="left"),
            DataTable(id="ledger"),
            Static("select a trend", id="brief"),
            id="main",
        )
        yield Static(f" {self.mode} ", id="mode-line", classes="tag")
        yield Input(placeholder=":command or topic", id="command")
        yield Static("j/k move  enter brief  o open  c copy  r rescan  : command  ? help", id="hint")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#ledger", DataTable)
        table.add_columns("#", "trend", "heat", "24h", "dir")
        self.apply_theme()
        self.query_one("#sources", Static).update(self.source_status())
        self.rescan()
        self.set_interval(120, self.rescan)

    def apply_theme(self) -> None:
        t = get_theme(self.theme_name)
        self.dark = self.theme_name != "light"
        self.styles.background = t.background
        self.styles.color = t.text
        for widget in self.query(Static):
            widget.styles.color = t.text

    def source_status(self) -> str:
        lines = []
        for name in SOURCES:
            state = "✕" if skipped(name) else "●"
            lines.append(f"{state} {name}")
        lines.append("window 6h 24h 7d")
        return "\n".join(lines)

    def update_sources(self) -> None:
        self.query_one("#sources", Static).update(self.source_status())

    def rescan(self) -> None:
        self.scan_worker(self.topic)

    @work(exclusive=True, thread=True)
    def scan_worker(self, topic: str) -> None:
        try:
            trends = scan_topic(topic, get_config(), top_n=15)
            error = ""
        except Exception as exc:
            trends = []
            error = f"failed {exc.__class__.__name__}"
        self.call_from_thread(self.on_scan_done, topic, trends, error)

    def on_scan_done(self, topic: str, trends: list[ScoredItem], error: str) -> None:
        self.trends = trends
        self.selected = 0
        self.status = error or "ok"
        self.refreshed = datetime.now(timezone.utc).strftime("%H:%M UTC")
        self.query_one("#refreshed", Static).update(f"refreshed {self.refreshed}")
        self.update_sources()
        self.render_ledger()
        if self.watch_enabled:
            self.mark_watch()
        self.save_screenshot_async()

    def render_ledger(self) -> None:
        table = self.query_one("#ledger", DataTable)
        table.clear()
        for idx, s in enumerate(self.trends, 1):
            direction = "↗" if s.velocity >= 0.5 else "→" if s.velocity >= 0.2 else "↘"
            spark = "▁▂▃▅▇█"[: max(1, int(s.velocity * 6))]
            table.add_row(str(idx), s.item.title, score_bar(s.trend_score, 8).plain, spark, direction, key=s.item.url or str(idx))
        self.show_brief()

    def show_brief(self) -> None:
        if not self.trends:
            self.query_one("#brief", Static).update("no trends")
            return
        s = self.trends[min(self.selected, len(self.trends) - 1)]
        ideas = generate_ideas(s.item.topic or self.topic, [s], limit=5)
        text = (
            f"{s.item.title}\n"
            f"sources {', '.join(s.cluster_sources) or s.item.source}\n"
            f"first seen {s.item.created_at[:16]}\n"
            f"press i for brief\n\n"
            "post angles\n"
            + "\n".join(f"{idx}. {idea}" for idx, idea in enumerate(ideas, 1))
        )
        self.query_one("#brief", Static).update(text)

    def mark_watch(self) -> None:
        pass

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        self.selected = event.cursor_row
        self.action_open_brief()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        self.selected = event.cursor_row
        self.show_brief()

    def action_command(self) -> None:
        input_widget = self.query_one("#command", Input)
        input_widget.focus()
        input_widget.value = ":"
        self.mode = "CMD"
        self.update_mode()

    def update_mode(self) -> None:
        self.query_one("#mode-line", Static).update(f" {self.mode} ")

    def action_cycle_mode(self) -> None:
        modes = ["SCAN", "CMD", "BRIEF", "STATS"]
        self.mode = modes[(modes.index(self.mode) + 1) % len(modes)]
        self.update_mode()

    def action_down(self) -> None:
        if self.trends:
            self.selected = min(self.selected + 1, len(self.trends) - 1)
            self.query_one("#ledger", DataTable).move_cursor(row=self.selected)
            self.show_brief()

    def action_up(self) -> None:
        self.selected = max(self.selected - 1, 0)
        self.query_one("#ledger", DataTable).move_cursor(row=self.selected)
        self.show_brief()

    def action_open_brief(self) -> None:
        if not self.trends:
            return
        self.push_screen(BriefScreen(self.trends[self.selected], self.topic))
        self.mode = "BRIEF"
        self.update_mode()

    def action_back(self) -> None:
        if len(self.screen_stack) > 1:
            self.pop_screen()
        self.mode = "SCAN"
        self.update_mode()

    def action_open_link(self) -> None:
        if self.trends:
            webbrowser.open(self.trends[self.selected].item.url)

    def action_copy_angle(self) -> None:
        self.action_copy_angle_1()

    def action_copy_angle_1(self) -> None: self.copy_angle(0)
    def action_copy_angle_2(self) -> None: self.copy_angle(1)
    def action_copy_angle_3(self) -> None: self.copy_angle(2)
    def action_copy_angle_4(self) -> None: self.copy_angle(3)
    def action_copy_angle_5(self) -> None: self.copy_angle(4)

    def copy_angle(self, idx: int) -> None:
        if not self.trends:
            return
        s = self.trends[self.selected]
        ideas = generate_ideas(s.item.topic or self.topic, [s], limit=5)
        if idx < len(ideas):
            self.copy_to_clipboard(ideas[idx])

    def action_rescan(self) -> None:
        self.rescan()

    def action_help(self) -> None:
        self.push_screen(BriefScreen.help())

    def on_input_submitted(self, event: Input.Submitted) -> None:
        raw = event.value.strip()
        event.value = ""
        if not raw:
            self.mode = "SCAN"
            self.update_mode()
            return
        command = raw[1:].strip() if raw.startswith(":") else raw
        self.history.append(command)
        if self.is_known_command(command):
            self.run_command(command)
        else:
            self.topic = command
            self.query_one("#topics", Static).update(f"[{self.topic}] +")
            self.rescan()
        self.mode = "SCAN"
        self.update_mode()

    def is_known_command(self, command: str) -> bool:
        name = command.split()[0] if command.split() else ""
        return name in names()

    def run_command(self, command: str) -> None:
        parts = command.split()
        if not parts:
            return
        name, rest = parts[0], parts[1:]
        arg = " ".join(rest).strip()
        if name == "scan":
            if arg:
                self.topic = arg
            self.query_one("#topics", Static).update(f"[{self.topic}] +")
            self.rescan()
        elif name == "ideas":
            self.ideas_command(arg or self.topic)
        elif name in ("stats", "mystats"):
            self.stats_command()
        elif name == "watch":
            self.watch_enabled = not self.watch_enabled
            self.mode = "WATCH" if self.watch_enabled else "SCAN"
            self.update_mode()
            self.rescan()
        elif name == "report":
            self.report_command(arg or self.topic)
        elif name == "import-x":
            self.import_x_command(arg)
        elif name == "topic":
            if arg:
                self.topic = arg
                self.query_one("#topics", Static).update(f"[{self.topic}] +")
                self.rescan()
        elif name == "sources":
            self.update_sources()
        elif name == "theme":
            self.theme_name = "light" if arg == "light" else "dark"
            self.apply_theme()
        elif name == "history":
            self.query_one("#brief", Static).update("\n".join(self.history) or "empty")
        elif name == "export":
            self.export_command()
        elif name in ("digest", "see-me"):
            self.digest_command(arg or self.topic)
        elif name == "clear":
            self.query_one("#brief", Static).update("")
        elif name == "help":
            self.action_help()
        elif name == "quit":
            self.exit()

    def ideas_command(self, topic: str) -> None:
        self.ideas_worker(topic)

    @work(exclusive=True, thread=True)
    def ideas_worker(self, topic: str) -> None:
        try:
            trends = scan_topic(topic, get_config(), top_n=10)
            ideas = generate_ideas(topic, trends, limit=5)
            text = "\n".join(f"{idx}. {idea}" for idx, idea in enumerate(ideas, 1))
        except Exception as exc:
            text = f"failed {exc.__class__.__name__}"
        self.call_from_thread(self.query_one("#brief", Static).update, text)

    def stats_command(self) -> None:
        self.mode = "STATS"
        self.update_mode()
        self.stats_worker()

    @work(exclusive=True, thread=True)
    def stats_worker(self) -> None:
        try:
            stats = compute_mystats(list_x_posts(), top_n=5)
            markdown = format_mystats(stats, top_n=5)
            hours = stats["best_posting_hours"]
            text = markdown + "\n\nwhen you get seen\n" + "\n".join(f"{h['hour']:02d} " + "█" * min(8, h["posts"]) for h in hours)
        except Exception as exc:
            text = f"failed {exc.__class__.__name__}"
        self.call_from_thread(self.query_one("#brief", Static).update, text)

    def report_command(self, topic: str) -> None:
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
        self.call_from_thread(self.query_one("#brief", Static).update, text)

    def import_x_command(self, path: str) -> None:
        try:
            count = import_x_csv(path)
            self.query_one("#brief", Static).update(f"imported {count}")
        except Exception as exc:
            self.query_one("#brief", Static).update(f"failed {exc.__class__.__name__}")

    def export_command(self) -> None:
        out = PROJECT_ROOT / "reports" / f"tui-export-{slugify(self.topic)}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        data = [s.to_dict() for s in self.trends]
        out.write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.query_one("#brief", Static).update(f"exported {out}")

    def digest_command(self, topic: str) -> None:
        self.digest_worker(topic)

    @work(exclusive=True, thread=True)
    def digest_worker(self, topic: str) -> None:
        try:
            trends = scan_topic(topic, get_config(), top_n=15)
            markdown = render_see_me(digest_items(trends), topic)
            append_see_me(PROJECT_ROOT / "see-me.md", markdown)
            text = "saved see-me"
        except Exception as exc:
            text = f"failed {exc.__class__.__name__}"
        self.call_from_thread(self.query_one("#brief", Static).update, text)

    def save_screenshot_async(self, name: str = "ledger") -> None:
        try:
            out = PROJECT_ROOT / "screenshots" / f"{name}.svg"
            out.parent.mkdir(parents=True, exist_ok=True)
            self.save_screenshot(str(out))
        except Exception:
            pass

    def git_branch(self) -> str:
        try:
            return subprocess.check_output(["git", "-C", str(PROJECT_ROOT), "branch", "--show-current"], text=True, timeout=1).strip() or "main"
        except Exception:
            return "main"
