"""The two bookmarks of each book."""

from uuid import UUID

from psycopg import Connection

from reader.adapters.postgres.rows import DictRow
from reader.domain.anchors import Anchor
from reader.domain.books import count_words
from reader.domain.progress import CursorKind, Progress


class ProgressStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def of_book(self, book_id: UUID) -> dict[CursorKind, Progress]:
        rows = self._db.execute(
            """SELECT kind, block, text_offset, revision, last_event_id FROM progress
               WHERE book_id = %s""",
            [book_id],
        )
        return {CursorKind(row["kind"]): _to_progress(row) for row in rows}

    def word_positions(self) -> dict[tuple[UUID, CursorKind], int]:
        """How many words come before each bookmark of each book."""
        rows = self._db.execute(
            """SELECT p.book_id, p.kind, b.first_word, left(b.text, p.text_offset) AS before
               FROM progress p JOIN blocks b ON b.book_id = p.book_id AND b.number = p.block"""
        )
        return {
            (row["book_id"], CursorKind(row["kind"])): row["first_word"]
            + count_words(row["before"])
            for row in rows
        }

    def lock(self, book_id: UUID, kind: CursorKind) -> Progress | None:
        """Read a bookmark and hold it until the transaction ends, even when it has no row yet."""
        self._db.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", [f"{book_id}:{kind}"]
        )
        row = self._db.execute(
            """SELECT block, text_offset, revision, last_event_id FROM progress
               WHERE book_id = %s AND kind = %s""",
            [book_id, kind],
        ).fetchone()
        return _to_progress(row) if row else None

    def save(self, book_id: UUID, kind: CursorKind, progress: Progress) -> None:
        self._db.execute(
            """INSERT INTO progress (book_id, kind, block, text_offset, revision, last_event_id)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (book_id, kind) DO UPDATE SET
                 block = excluded.block, text_offset = excluded.text_offset,
                 revision = excluded.revision, last_event_id = excluded.last_event_id,
                 updated_at = now()""",
            [
                book_id, kind, progress.anchor.block, progress.anchor.offset,
                progress.revision, progress.last_event_id,
            ],
        )  # fmt: skip


def _to_progress(row: DictRow) -> Progress:
    return Progress(Anchor(row["block"], row["text_offset"]), row["revision"], row["last_event_id"])
