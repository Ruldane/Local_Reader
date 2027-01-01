"""Saved passages and the notes attached to them."""

from uuid import UUID, uuid4

from psycopg import Connection

from reader.adapters.postgres.rows import DictRow
from reader.domain.anchors import Anchor, Span
from reader.domain.errors import NotFound
from reader.domain.highlights import HighlightColor, HighlightDraft
from reader.domain.library import HighlightRecord


class HighlightStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def of_book(self, book_id: UUID) -> list[HighlightRecord]:
        rows = self._db.execute(
            """SELECT * FROM highlights WHERE book_id = %s
               ORDER BY start_block, start_offset, created_at""",
            [book_id],
        )
        return [_to_highlight(row) for row in rows]

    def add(self, book_id: UUID, draft: HighlightDraft) -> HighlightRecord:
        span = draft.span
        row = self._db.execute(
            """INSERT INTO highlights (id, book_id, start_block, start_offset, end_block,
                                       end_offset, quote, color, note)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING *""",
            [
                uuid4(), book_id, span.start.block, span.start.offset, span.end.block,
                span.end.offset, draft.quote, draft.color, draft.note,
            ],
        ).fetchone()  # fmt: skip
        assert row is not None
        return _to_highlight(row)

    def change(self, highlight_id: UUID, color: HighlightColor, note: str) -> HighlightRecord:
        row = self._db.execute(
            "UPDATE highlights SET color = %s, note = %s WHERE id = %s RETURNING *",
            [color, note, highlight_id],
        ).fetchone()
        if row is None:
            raise NotFound("This highlight no longer exists.")
        return _to_highlight(row)

    def remove(self, highlight_id: UUID) -> None:
        self._db.execute("DELETE FROM highlights WHERE id = %s", [highlight_id])


def _to_highlight(row: DictRow) -> HighlightRecord:
    return HighlightRecord(
        id=row["id"],
        book_id=row["book_id"],
        span=Span(
            Anchor(row["start_block"], row["start_offset"]),
            Anchor(row["end_block"], row["end_offset"]),
        ),
        quote=row["quote"],
        color=HighlightColor(row["color"]),
        note=row["note"],
        created_at=row["created_at"],
    )
