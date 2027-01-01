"""Translated sentences. They can always be made again, so backups leave them out."""

import sqlite3
from collections.abc import Mapping, Sequence
from uuid import UUID

from reader.adapters.sqlite.rows import to_json
from reader.domain.writers import LOCAL


class TranslationStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def known(self, book_id: UUID, target: str, digests: Sequence[str]) -> dict[str, str]:
        rows = self._db.execute(
            """SELECT digest, text FROM translations
               WHERE book_id = ? AND target = ? AND digest IN (SELECT value FROM json_each(?))""",
            [book_id, target, to_json(list(digests))],
        )
        return {row["digest"]: row["text"] for row in rows}

    def made_by(self, book_id: UUID, target: str, digests: Sequence[str], writer: str) -> set[str]:
        rows = self._db.execute(
            """SELECT digest FROM translations
               WHERE book_id = ? AND target = ? AND digest IN (SELECT value FROM json_each(?))
                 AND made_by = ?""",
            [book_id, target, to_json(list(digests)), writer],
        )
        return {row["digest"] for row in rows}

    def save(
        self, book_id: UUID, target: str, texts: Mapping[str, str], made_by: str = LOCAL
    ) -> None:
        """What a better writer made replaces what this PC made, never the reverse."""
        self._db.executemany(
            """INSERT INTO translations (book_id, target, digest, text, made_by)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT (book_id, target, digest)
                   DO UPDATE SET text = excluded.text, made_by = excluded.made_by
                   WHERE excluded.made_by <> 'local'""",
            [(book_id, target, digest, text, made_by) for digest, text in texts.items()],
        )
