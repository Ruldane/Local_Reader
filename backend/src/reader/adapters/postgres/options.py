"""The choices that hold for the whole application on this PC. Backups leave them out."""

from dataclasses import dataclass

from psycopg import Connection

from reader.adapters.postgres.rows import DictRow


@dataclass(frozen=True)
class Options:
    translate_with: str
    summarize_with: str


class OptionStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def read(self) -> Options:
        row = self._db.execute("SELECT translate_with, summarize_with FROM options").fetchone()
        assert row is not None
        return Options(**row)

    def choose(self, options: Options) -> None:
        self._db.execute(
            "UPDATE options SET translate_with = %s, summarize_with = %s",
            [options.translate_with, options.summarize_with],
        )
