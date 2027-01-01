"""Translated sentences. They can always be made again, so backups leave them out."""

from collections.abc import Mapping, Sequence
from uuid import UUID

from psycopg import Connection

from reader.adapters.postgres.rows import DictRow
from reader.domain.writers import LOCAL


class TranslationStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def known(self, book_id: UUID, target: str, digests: Sequence[str]) -> dict[str, str]:
        rows = self._db.execute(
            """SELECT digest, text FROM translations
               WHERE book_id = %s AND target = %s AND digest = ANY(%s)""",
            [book_id, target, list(digests)],
        )
        return {row["digest"]: row["text"] for row in rows}

    def made_by(self, book_id: UUID, target: str, digests: Sequence[str], writer: str) -> set[str]:
        rows = self._db.execute(
            """SELECT digest FROM translations
               WHERE book_id = %s AND target = %s AND digest = ANY(%s) AND made_by = %s""",
            [book_id, target, list(digests), writer],
        )
        return {row["digest"] for row in rows}

    def save(
        self, book_id: UUID, target: str, texts: Mapping[str, str], made_by: str = LOCAL
    ) -> None:
        """What a better writer made replaces what this PC made, never the reverse."""
        with self._db.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO translations (book_id, target, digest, text, made_by)
                   VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT (book_id, target, digest)
                   DO UPDATE SET text = excluded.text, made_by = excluded.made_by
                   WHERE excluded.made_by <> 'local'""",
                [(book_id, target, digest, text, made_by) for digest, text in texts.items()],
            )
