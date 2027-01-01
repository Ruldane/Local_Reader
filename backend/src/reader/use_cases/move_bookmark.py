"""Save where the eyes or the voice are."""

from uuid import UUID

from reader.domain.progress import CursorKind, Progress, ProgressWrite, accept_write
from reader.use_cases.ports import Library


def move_bookmark(
    library: Library, book_id: UUID, kind: CursorKind, write: ProgressWrite
) -> Progress:
    library.books.word_position(book_id, write.anchor)  # refuses a place outside the book
    current = library.progress.lock(book_id, kind)
    accepted = accept_write(current, write)
    if accepted != current:
        library.progress.save(book_id, kind, accepted)
    return accepted
