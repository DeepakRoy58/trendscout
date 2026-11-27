from __future__ import annotations

from dataclasses import dataclass

@dataclass(frozen=True)
class Command:
    name: str
    description: str
    usage: str

COMMANDS: list[Command] = [
    Command("scan", "scan a topic for trends", "scan topic"),
    Command("ideas", "generate post ideas", "ideas topic"),
    Command("stats", "my x analytics", "stats"),
    Command("watch", "auto-refresh ledger", "watch"),
    Command("report", "write markdown report", "report topic"),
    Command("import-x", "import x analytics csv", "import-x path"),
    Command("topic", "set active topic", "topic name"),
    Command("sources", "show source status", "sources"),
    Command("theme", "dark or light", "theme dark"),
    Command("history", "command history", "history"),
    Command("export", "export current trends", "export"),
    Command("quit", "quit", "quit"),
    Command("mystats", "alias for stats", "mystats"),
    Command("digest", "save exciting items", "digest topic"),
    Command("see-me", "alias for digest", "see-me topic"),
    Command("clear", "clear status", "clear"),
    Command("help", "keybinding help", "help"),
]

def filter_commands(query: str) -> list[Command]:
    q = query.lower()
    return [c for c in COMMANDS if q in c.name.lower() or q in c.description.lower()]

def names() -> list[str]:
    return [c.name for c in COMMANDS]
