"""End the reading session without a note, so that the next note starts from here.

What was read stays in the thread, because it was read. The passages marked by the reader stay
for the next note, because they were chosen one by one.
"""

from uuid import UUID

from reader.use_cases.ports import Library


def reset_session(library: Library, book_id: UUID) -> None:
    if session := library.sessions.open_session(book_id):
        library.sessions.finish(session.id)
