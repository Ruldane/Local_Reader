"""Where the eyes and the voice are in a book, said in one line."""

from collections.abc import Sequence

from reader.domain.library import BookRecord, ChapterRecord
from reader.domain.progress import CursorKind
from reader.use_cases.ports import Library


def chapter_at(chapters: Sequence[ChapterRecord], block: int) -> ChapterRecord:
    return next(c for c in reversed(chapters) if c.first_block <= block)


def where_to_resume(library: Library, book: BookRecord, chapters: Sequence[ChapterRecord]) -> str:
    bookmarks = library.progress.of_book(book.id)
    names = {CursorKind.VISUAL: "Eyes", CursorKind.AUDIO: "Voice"}
    lines = []
    for kind, name in names.items():
        if bookmark := bookmarks.get(kind):
            words = library.books.word_position(book.id, bookmark.anchor)
            share = round(100 * words / book.word_count) if book.word_count else 0
            chapter = chapter_at(chapters, bookmark.anchor.block)
            lines.append(f"{name}: {chapter.title}, {share}% of the book.")
    return " ".join(lines) or "At the beginning."
