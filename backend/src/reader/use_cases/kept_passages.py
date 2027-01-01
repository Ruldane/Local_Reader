"""The passages a reader marked for a note: every one since the note before it."""

from uuid import UUID

from reader.domain.library import HighlightRecord, SessionRecord
from reader.use_cases.ports import Library


def kept_for_next_note(library: Library, book_id: UUID) -> list[HighlightRecord]:
    after = library.sessions.last_note_at(book_id)
    return [h for h in library.highlights.of_book(book_id) if after is None or h.created_at > after]


def kept_in_note(library: Library, session: SessionRecord) -> list[HighlightRecord]:
    after = library.sessions.last_note_at(session.book_id, before=session.number)
    return [
        h
        for h in library.highlights.of_book(session.book_id)
        if (after is None or h.created_at > after)
        and (session.finished_at is None or h.created_at <= session.finished_at)
    ]
