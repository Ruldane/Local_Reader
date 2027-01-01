"""Between SQLite, which knows text and numbers, and Python values. A column name says which."""

import json
import sqlite3
from datetime import datetime
from typing import Any
from uuid import UUID

type DictRow = dict[str, Any]

NOW = "strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')"
_JSON = {"marks", "chosen", "summary", "sentences"}

sqlite3.register_adapter(UUID, str)


def read_row(cursor: sqlite3.Cursor, values: tuple[Any, ...]) -> DictRow:
    names = (column[0] for column in cursor.description)
    return {name: read_value(name, value) for name, value in zip(names, values, strict=True)}


def read_value(name: str, value: Any) -> Any:
    # A number named `id` is only a position in a table, and stays a number.
    if not isinstance(value, str):
        return value
    if name == "id" or name.endswith("_id"):
        return UUID(value)
    if name.endswith("_at"):
        return datetime.fromisoformat(value)
    return json.loads(value) if name in _JSON else value


def write_value(name: str, value: Any) -> Any:
    """The same value as SQLite keeps it. Raises when it is not what the column name says."""
    if value is None:
        return None
    if name in _JSON:
        return to_json(value)
    if name == "id" or name.endswith("_id"):
        return str(UUID(value))
    return datetime.fromisoformat(value).isoformat() if name.endswith("_at") else value


def to_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)
