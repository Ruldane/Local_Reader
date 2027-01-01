"""The choices that hold for the whole application on this PC. Backups leave them out."""

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Options:
    translate_with: str
    summarize_with: str


class OptionStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def read(self) -> Options:
        row = self._db.execute("SELECT translate_with, summarize_with FROM options").fetchone()
        assert row is not None
        return Options(**row)

    def choose(self, options: Options) -> None:
        self._db.execute(
            "UPDATE options SET translate_with = ?, summarize_with = ?",
            [options.translate_with, options.summarize_with],
        )
