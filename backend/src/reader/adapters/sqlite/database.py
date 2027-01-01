"""One SQLite file: opening it, bringing its tables up to date, and its transactions."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from reader.adapters.sqlite import Stores
from reader.adapters.sqlite.rows import read_row
from reader.domain.search import word_roots

_SCHEMA = Path(__file__).parent / "schema"
_PATIENCE = 30.0  # seconds to wait for a writer before giving up


class Database:
    """Many can read while one writes. Each transaction has a connection of its own."""

    def __init__(self, file: Path) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        self._file = file
        self._first = self._connect()  # kept open, so that SQLite does not tidy up every time
        self._first.execute("PRAGMA journal_mode = WAL")
        _update_tables(self._first)

    @contextmanager
    def transaction(self) -> Iterator[Stores]:
        """Commit when the block ends, roll back when it raises. Writers take turns."""
        with self._open("BEGIN IMMEDIATE") as connection:
            yield Stores.on(connection)
            connection.execute("COMMIT")

    @contextmanager
    def reading(self) -> Iterator[Stores]:
        """The library as it is at this instant. It waits for nobody, and cannot change anything."""
        with self._open("BEGIN") as connection:
            connection.execute("PRAGMA query_only = ON")
            yield Stores.on(connection)

    def close(self) -> None:
        self._first.close()

    @contextmanager
    def _open(self, begin: str) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            connection.execute(begin)
            yield connection
        finally:
            connection.close()  # what was not committed is undone

    def _connect(self) -> sqlite3.Connection:
        # The web server may open a connection in one thread and close it in another, never at once.
        connection = sqlite3.connect(
            self._file, timeout=_PATIENCE, autocommit=True, check_same_thread=False
        )
        connection.row_factory = read_row
        connection.create_function("word_roots", 2, word_roots, deterministic=True)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA synchronous = NORMAL")
        return connection


def _update_tables(connection: sqlite3.Connection) -> None:
    """Run the files of `schema` that this library has not seen yet, in order."""
    connection.execute("BEGIN IMMEDIATE")  # two starting servers must not do it together
    try:
        done = connection.execute("PRAGMA user_version").fetchone()["user_version"]
        for file in sorted(_SCHEMA.glob("*.sql")):
            number = int(file.name.split("_")[0])
            if number > done:
                connection.executescript(file.read_text(encoding="utf-8"))
                connection.execute(f"PRAGMA user_version = {number}")
        connection.execute("COMMIT")
    except BaseException:
        connection.execute("ROLLBACK")
        raise
