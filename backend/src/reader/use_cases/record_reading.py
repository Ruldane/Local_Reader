"""Remember a passage that was really read or heard."""

from uuid import UUID

from reader.domain.coverage import Passage, credited_seconds, was_read
from reader.use_cases.ports import Library


def record_reading(library: Library, book_id: UUID, passage: Passage) -> bool:
    """Return False when the passage went by too fast to count."""
    first_word = library.books.word_position(book_id, passage.span.start)
    last_word = library.books.word_position(book_id, passage.span.end)
    if not was_read(last_word - first_word, passage):
        return False
    session = library.sessions.open_or_start(book_id)
    library.sessions.add_passage(
        session.id, passage, credited_seconds(passage), (first_word, last_word)
    )
    return True
