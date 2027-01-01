"""Whole tables in and out, for backups. Columns added later keep their default values."""

import json
from collections.abc import Iterable, Iterator
from itertools import batched

from psycopg import Connection
from psycopg.errors import DataError, IntegrityError
from psycopg.sql import SQL, Identifier

from reader.adapters.postgres.rows import DictRow
from reader.domain.backup import SECTIONS, Entry, UnreadableBackup, shelf_key

_BATCH = 500


class BackupStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def freeze(self) -> None:
        self._db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")

    def lines(self, section: str) -> Iterator[str]:
        table = _table(section)
        computed = [name for name, is_computed in self._columns(section).items() if is_computed]
        query = SQL("SELECT (to_jsonb(t) - %s::text[])::text AS line FROM {} t").format(table)
        with self._db.cursor(name=f"backup_{section}") as cursor:
            for row in cursor.execute(query, [computed]):
                yield row["line"]

    def add(self, section: str, entries: Iterable[Entry]) -> None:
        table = _table(section)
        writable = {name for name, is_computed in self._columns(section).items() if not is_computed}
        for batch in batched(entries, _BATCH, strict=False):
            columns = SQL(", ").join(Identifier(name) for name in batch[0] if name in writable)
            query = SQL(
                """INSERT INTO {table} ({columns})
                   SELECT {columns} FROM jsonb_populate_recordset(NULL::{table}, %s::jsonb)
                   ON CONFLICT DO NOTHING"""
            ).format(table=table, columns=columns)
            try:
                self._db.execute(query, [json.dumps(batch)])
            except (DataError, IntegrityError) as error:
                raise UnreadableBackup(f"This backup is damaged: its {section}.") from error

    def book_digests(self) -> dict[str, str]:
        rows = self._db.execute("SELECT id, file_digest FROM books ORDER BY imported_at")
        return {str(row["id"]): row["file_digest"] for row in rows}

    def shelf_names(self) -> dict[str, str]:
        rows = self._db.execute("SELECT id, name, space FROM shelves")
        return {shelf_key(row): str(row["id"]) for row in rows}

    def _columns(self, section: str) -> dict[str, bool]:
        """Every column, and whether PostgreSQL fills it by itself."""
        rows = self._db.execute(
            """SELECT column_name, is_generated = 'ALWAYS' OR is_identity = 'YES' AS is_computed
               FROM information_schema.columns
               WHERE table_schema = current_schema() AND table_name = %s""",
            [section],
        )
        return {row["column_name"]: row["is_computed"] for row in rows}


def _table(section: str) -> Identifier:
    if section not in SECTIONS:
        raise ValueError(section)
    return Identifier(section)
