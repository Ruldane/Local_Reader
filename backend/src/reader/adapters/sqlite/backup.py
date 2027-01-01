"""Whole tables in and out, for backups. Columns added later keep their default values."""

import json
import sqlite3
from collections.abc import Iterable, Iterator
from datetime import datetime
from typing import Any
from uuid import UUID

from reader.adapters.sqlite.rows import write_value
from reader.domain.backup import SECTIONS, Entry, UnreadableBackup, shelf_key


class BackupStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def lines(self, section: str) -> Iterator[str]:
        columns = ", ".join(self._columns(section))
        for row in self._db.execute(f"SELECT {columns} FROM {section}"):
            yield json.dumps(row, default=_to_text, ensure_ascii=False)

    def add(self, section: str, entries: Iterable[Entry]) -> None:
        known = self._columns(section)
        try:
            for entry in entries:
                names = [name for name in known if name in entry]
                self._db.execute(
                    f"""INSERT INTO {section} ({", ".join(names)})
                        VALUES ({", ".join("?" * len(names))}) ON CONFLICT DO NOTHING""",
                    [write_value(name, entry[name]) for name in names],
                )
        except (sqlite3.Error, AttributeError) as error:
            raise UnreadableBackup(f"This backup is damaged: its {section}.") from error

    def book_digests(self) -> dict[str, str]:
        rows = self._db.execute("SELECT id, file_digest FROM books ORDER BY imported_at, rowid")
        return {str(row["id"]): row["file_digest"] for row in rows}

    def shelf_names(self) -> dict[str, str]:
        rows = self._db.execute("SELECT id, name, space FROM shelves")
        return {shelf_key(row): str(row["id"]) for row in rows}

    def _columns(self, section: str) -> list[str]:
        """Every column, without the row numbers that SQLite gives by itself."""
        if section not in SECTIONS:
            raise ValueError(section)
        columns = self._db.execute(f"PRAGMA table_info({section})")
        return [
            column["name"]
            for column in columns
            if (column["name"], column["type"]) != ("id", "INTEGER")
        ]


def _to_text(value: Any) -> str:
    match value:
        case UUID():
            return str(value)
        case datetime():
            return value.isoformat()
    raise TypeError(type(value))
