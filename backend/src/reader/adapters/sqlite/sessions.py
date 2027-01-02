"""Reading sessions, the passages covered during them, and the notes they end with."""

import sqlite3
from collections.abc import Mapping
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from reader.adapters.sqlite.rows import NOW, to_json
from reader.domain.anchors import Anchor, Span
from reader.domain.coverage import Channel, Passage
from reader.domain.errors import NotFound
from reader.domain.library import NoteRecord, SessionRecord, WordRange, merge_ranges

_SESSION = "id, book_id, number, started_at, finished_at"
_NOTE = """id, book_id, title, file_name, coalesce(written_markdown, markdown) AS markdown,
           created_at, written_by, first_block IS NOT NULL AS is_whole_chapter"""


class SessionStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def open_session(self, book_id: UUID) -> SessionRecord | None:
        row = self._db.execute(
            f"""SELECT {_SESSION} FROM sessions
                WHERE book_id = ? AND finished_at IS NULL""",
            [book_id],
        ).fetchone()
        return SessionRecord(**row) if row else None

    def open_or_start(self, book_id: UUID) -> SessionRecord:
        """Return the open session of this book, starting the next one when there is none."""
        self._db.execute(
            """INSERT INTO sessions (id, book_id, number)
                SELECT ?, ?, coalesce(max(number), 0) + 1 FROM sessions WHERE book_id = ?
                ON CONFLICT DO NOTHING""",
            [uuid4(), book_id, book_id],
        )
        session = self.open_session(book_id)
        assert session is not None
        return session

    def finish(self, session_id: UUID) -> None:
        self._db.execute(f"UPDATE sessions SET finished_at = {NOW} WHERE id = ?", [session_id])

    def last_note_at(self, book_id: UUID, before: int | None = None) -> datetime | None:
        """When the note before this session was made. A session can also end without one."""
        row = self._db.execute(
            """SELECT max(s.finished_at) AS finished_at
               FROM sessions s JOIN notes n ON n.session_id = s.id
               WHERE s.book_id = :book AND (:before IS NULL OR s.number < :before)""",
            {"book": book_id, "before": before},
        ).fetchone()
        return row["finished_at"] if row else None

    def add_passage(
        self, session_id: UUID, passage: Passage, seconds: float, words: tuple[int, int]
    ) -> None:
        span = passage.span
        self._db.execute(
            """INSERT INTO passages_read (session_id, channel, start_block, start_offset,
                                          end_block, end_offset, first_word, last_word, seconds)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                session_id, passage.channel, span.start.block, span.start.offset,
                span.end.block, span.end.offset, *words, seconds,
            ],
        )  # fmt: skip

    def passages(self, session_id: UUID) -> list[Passage]:
        rows = self._db.execute(
            "SELECT * FROM passages_read WHERE session_id = ? ORDER BY id", [session_id]
        )
        return [
            Passage(
                Span(
                    Anchor(row["start_block"], row["start_offset"]),
                    Anchor(row["end_block"], row["end_offset"]),
                ),
                Channel(row["channel"]),
                row["seconds"],
            )
            for row in rows
        ]

    def coverage(self, only: UUID | None = None) -> dict[UUID, list[WordRange]]:
        """Everything ever read, per book, without overlaps."""
        rows = self._db.execute(
            """SELECT s.book_id, p.channel, p.first_word, p.last_word
               FROM passages_read p JOIN sessions s ON s.id = p.session_id
               WHERE (:only IS NULL OR s.book_id = :only) AND p.last_word > p.first_word
               ORDER BY s.book_id, p.channel, p.first_word""",
            {"only": only},
        )
        found: dict[UUID, list[WordRange]] = {}
        for row in rows:
            part = WordRange(Channel(row["channel"]), row["first_word"], row["last_word"])
            found.setdefault(row["book_id"], []).append(part)
        return {book_id: merge_ranges(parts) for book_id, parts in found.items()}

    def add_note(
        self,
        book_id: UUID,
        session_id: UUID,
        title: str,
        file_name: str,
        markdown: str,
        whole_chapter: Span | None = None,
    ) -> NoteRecord:
        about = whole_chapter
        blocks = (about.start.block, about.end.block - 1) if about else (None, None)
        row = self._db.execute(
            f"""INSERT INTO notes (id, book_id, session_id, title, file_name, markdown,
                                  first_block, last_block)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               RETURNING {_NOTE}""",
            [uuid4(), book_id, session_id, title, file_name, markdown, *blocks],
        ).fetchone()
        assert row is not None
        return NoteRecord(**row)

    def chapter_of_note(self, note_id: UUID) -> Span | None:
        """The whole chapter a note is about, or None when it is about what was read."""
        first = self._note_column(note_id, "first_block")
        last = self._note_column(note_id, "last_block")
        if not isinstance(first, int) or not isinstance(last, int):
            return None
        return Span(Anchor(first), Anchor(last + 1))

    def notes(self, book_id: UUID) -> list[NoteRecord]:
        rows = self._db.execute(
            f"""SELECT {_NOTE} FROM notes
               WHERE book_id = ? ORDER BY created_at DESC, rowid DESC""",
            [book_id],
        )
        return [NoteRecord(**row) for row in rows]

    def note(self, note_id: UUID) -> NoteRecord:
        row = self._db.execute(
            f"""SELECT {_NOTE} FROM notes
               WHERE id = ?""",
            [note_id],
        ).fetchone()
        if row is None:
            raise NotFound("This note no longer exists.")
        return NoteRecord(**row)

    def session_of_note(self, note_id: UUID) -> SessionRecord:
        session_id = self._note_column(note_id, "session_id")
        row = self._db.execute(
            f"SELECT {_SESSION} FROM sessions WHERE id = ?", [session_id]
        ).fetchone()
        assert row is not None
        return SessionRecord(**row)

    def note_by_rules(self, note_id: UUID) -> str:
        return str(self._note_column(note_id, "markdown"))

    def _note_column(self, note_id: UUID, column: str) -> object:
        row = self._db.execute(f"SELECT {column} FROM notes WHERE id = ?", [note_id]).fetchone()
        if row is None:
            raise NotFound("This note no longer exists.")
        return row[column]

    def earlier_reminders(self, note_id: UUID) -> list[str]:
        """The gist and the last situation of the three sessions before this one."""
        rows = self._db.execute(
            """SELECT s.number, n.summary FROM notes n JOIN sessions s ON s.id = n.session_id
               JOIN notes this ON this.id = ? JOIN sessions now ON now.id = this.session_id
               WHERE s.book_id = now.book_id AND s.number < now.number AND n.summary IS NOT NULL
               ORDER BY s.number DESC LIMIT 3""",
            [note_id],
        ).fetchall()
        reminders = []
        for row in reversed(rows):
            points = [*row["summary"]["gist"], row["summary"]["leaves_off"]]
            reminders.append(
                f"Session {row['number']}: {' '.join(point['text'] for point in points)}"
            )
        return reminders

    def save_summary(
        self, note_id: UUID, markdown: str, summary: Mapping[str, Any], writer: str
    ) -> None:
        self._db.execute(
            """UPDATE notes SET written_markdown = ?, summary = ?, written_by = ?
               WHERE id = ?""",
            [markdown, to_json(dict(summary)), writer, note_id],
        )
