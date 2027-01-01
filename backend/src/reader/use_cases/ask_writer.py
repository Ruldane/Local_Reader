"""Ask a writer other than this PC for a summary or for the translation of a chapter."""

from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID, uuid4

from reader.domain.errors import InvalidRequest
from reader.domain.requests import RequestState, WritingRequest
from reader.domain.writers import LOCAL, find_writer
from reader.use_cases.ports import Library
from reader.use_cases.session_material import session_material


def ask_summary(library: Library, note_id: UUID, writer: str) -> WritingRequest:
    note = library.sessions.note(note_id)
    session_material(library, note_id)  # refuses now, rather than later, when there is no text
    return _ask(library, writer, book_id=note.book_id, note_id=note_id)


def ask_translation(
    library: Library,
    book_id: UUID,
    chapter: int,
    target: str,
    sentences: Sequence[str],
    writer: str,
) -> WritingRequest:
    if library.books.get(book_id).language == target:
        raise InvalidRequest("This book is already in this language.")
    once = list(dict.fromkeys(sentences))
    return _ask(library, writer, book_id=book_id, chapter=chapter, target=target, sentences=once)


def _ask(
    library: Library,
    writer: str,
    book_id: UUID,
    note_id: UUID | None = None,
    chapter: int | None = None,
    target: str | None = None,
    sentences: list[str] | None = None,
) -> WritingRequest:
    if find_writer(writer).id == LOCAL:
        raise InvalidRequest("Choose a writer first, in Settings.")
    return library.requests.add(
        WritingRequest(
            uuid4(), book_id, note_id, chapter, target, sentences, writer,
            RequestState.WAITING, None, None, datetime.now(UTC),
        )
    )  # fmt: skip
