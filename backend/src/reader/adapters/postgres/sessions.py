"""Reading sessions, the passages covered during them, and the notes they end with."""

from collections.abc import Mapping
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from psycopg import Connection
from psycopg.sql import SQL, Identifier
from psycopg.types.json import Jsonb

from reader.adapters.postgres.rows import DictRow
from reader.domain.anchors import Anchor, Span
from reader.domain.coverage import Channel, Passage
from reader.domain.errors import NotFound
from reader.domain.library import NoteRecord, SessionRecord, WordRange

_SESSION = "id, book_id, number, started_at, finished_at"
_NOTE = """id, book_id, title, file_name, coalesce(written_markdown, markdown) AS markdown,
           created_at, written_by"""


class SessionStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def open_session(self, book_id: UUID) -> SessionRecord | None:
        row = self._db.execute(
            f"""SELECT {_SESSION} FROM sessions
                WHERE book_id = %s AND finished_at IS NULL FOR UPDATE""",
            [book_id],
        ).fetchone()
        return SessionRecord(**row) if row else None

    def open_or_start(self, book_id: UUID) -> SessionRecord:
        """Return the open session of this book, starting the next one when there is none."""
        self._db.execute(
            """INSERT INTO sessions (id, book_id, number)
                SELECT %s, %s, coalesce(max(number), 0) + 1 FROM sessions WHERE book_id = %s
                ON CONFLICT DO NOTHING""",
            [uuid4(), book_id, book_id],
        )
        session = self.open_session(book_id)
        assert session is not None
        return session

    def finish(self, session_id: UUID) -> None:
        self._db.execute("UPDATE sessions SET finished_at = now() WHERE id = %s", [session_id])

    def last_finished_at(self, book_id: UUID) -> datetime | None:
        row = self._db.execute(
            "SELECT max(finished_at) AS moment FROM sessions WHERE book_id = %s", [book_id]
        ).fetchone()
        return row["moment"] if row else None

    def add_passage(
        self, session_id: UUID, passage: Passage, seconds: float, words: tuple[int, int]
    ) -> None:
        span = passage.span
        self._db.execute(
            """INSERT INTO passages_read (session_id, channel, start_block, start_offset,
                                          end_block, end_offset, first_word, last_word, seconds)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            [
                session_id, passage.channel, span.start.block, span.start.offset,
                span.end.block, span.end.offset, *words, seconds,
            ],
        )  # fmt: skip

    def passages(self, session_id: UUID) -> list[Passage]:
        rows = self._db.execute(
            "SELECT * FROM passages_read WHERE session_id = %s ORDER BY id", [session_id]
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
        """Everything ever read, per book, with overlaps already merged by PostgreSQL."""
        rows = self._db.execute(
            """SELECT book_id, channel, lower(part) AS first_word, upper(part) AS last_word
               FROM (SELECT s.book_id, p.channel,
                            unnest(range_agg(int4range(p.first_word, p.last_word))) AS part
                     FROM passages_read p JOIN sessions s ON s.id = p.session_id
                     WHERE (%(only)s::uuid IS NULL OR s.book_id = %(only)s)
                       AND p.last_word > p.first_word
                     GROUP BY s.book_id, p.channel) merged
               ORDER BY book_id, channel, first_word""",
            {"only": only},
        )
        found: dict[UUID, list[WordRange]] = {}
        for row in rows:
            part = WordRange(Channel(row["channel"]), row["first_word"], row["last_word"])
            found.setdefault(row["book_id"], []).append(part)
        return found

    def add_note(
        self, book_id: UUID, session_id: UUID, title: str, file_name: str, markdown: str
    ) -> NoteRecord:
        row = self._db.execute(
            f"""INSERT INTO notes (id, book_id, session_id, title, file_name, markdown)
               VALUES (%s, %s, %s, %s, %s, %s)
               RETURNING {_NOTE}""",
            [uuid4(), book_id, session_id, title, file_name, markdown],
        ).fetchone()
        assert row is not None
        return NoteRecord(**row)

    def notes(self, book_id: UUID) -> list[NoteRecord]:
        rows = self._db.execute(
            f"""SELECT {_NOTE} FROM notes
               WHERE book_id = %s ORDER BY created_at DESC""",
            [book_id],
        )
        return [NoteRecord(**row) for row in rows]

    def note(self, note_id: UUID) -> NoteRecord:
        row = self._db.execute(
            f"""SELECT {_NOTE} FROM notes
               WHERE id = %s""",
            [note_id],
        ).fetchone()
        if row is None:
            raise NotFound("This note no longer exists.")
        return NoteRecord(**row)

    def session_of_note(self, note_id: UUID) -> UUID:
        return UUID(str(self._note_column(note_id, "session_id")))

    def note_by_rules(self, note_id: UUID) -> str:
        return str(self._note_column(note_id, "markdown"))

    def _note_column(self, note_id: UUID, column: str) -> object:
        row = self._db.execute(
            SQL("SELECT {} AS value FROM notes WHERE id = %s").format(Identifier(column)), [note_id]
        ).fetchone()
        if row is None:
            raise NotFound("This note no longer exists.")
        return row["value"]

    def earlier_reminders(self, note_id: UUID) -> list[str]:
        """The gist and the last situation of the three sessions before this one."""
        rows = self._db.execute(
            """SELECT s.number, n.summary FROM notes n JOIN sessions s ON s.id = n.session_id
               JOIN notes this ON this.id = %s JOIN sessions now ON now.id = this.session_id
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
            """UPDATE notes SET written_markdown = %s, summary = %s, written_by = %s
               WHERE id = %s""",
            [markdown, Jsonb(dict(summary)), writer, note_id],
        )
