"""Translated sentences. They can always be made again, so backups leave them out."""

from collections.abc import Mapping, Sequence
from uuid import UUID

from psycopg import Connection

from reader.adapters.postgres.rows import DictRow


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

    def save(self, book_id: UUID, target: str, texts: Mapping[str, str]) -> None:
        with self._db.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO translations (book_id, target, digest, text)
                   VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING""",
                [(book_id, target, digest, text) for digest, text in texts.items()],
            )
