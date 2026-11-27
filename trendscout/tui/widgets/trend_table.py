from __future__ import annotations

from textual.widgets import DataTable

def build_trend_table() -> DataTable:
    table = DataTable(id="trends-table")
    table.add_columns("rank", "source", "score", "age", "comments", "vel", "title")
    return table
