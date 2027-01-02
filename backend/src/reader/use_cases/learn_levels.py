"""Find how the chapters of older books nest, by reading their files again.

Books added today keep it from the start. This is for the ones that were there before, and for
those that come from an older backup. Nothing else about the book changes.
"""

import logging
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol
from uuid import UUID

from reader.domain.books import BookFormat
from reader.domain.library import BookRecord, ChapterRecord
from reader.use_cases.import_book import Parser


class Shelves(Protocol):
    def without_levels(self) -> list[BookRecord]: ...
    def chapters(self, book_id: UUID) -> list[ChapterRecord]: ...
    def keep_levels(self, book_id: UUID, levels: Sequence[int]) -> None: ...


class LevelsTransaction(Protocol):
    @property
    def books(self) -> Shelves: ...


class BookFiles(Protocol):
    def book_file(self, book_id: UUID, book_format: BookFormat) -> Path: ...


def learn_levels(
    transaction: Callable[[], AbstractContextManager[LevelsTransaction]],
    files: BookFiles,
    parse: Parser,
) -> None:
    """Never raises. A file that cannot be read again leaves a book with chapters side by side."""
    with transaction() as library:
        books = library.books.without_levels()
    for book in books:
        found: list[tuple[str, int]] = []
        try:
            read = parse(files.book_file(book.id, book.format), book.format, book.title)
            found = [(chapter.title, chapter.level) for chapter in read.chapters]
        except Exception:
            logging.getLogger(__name__).exception("The file of %s could not be read", book.id)
        with transaction() as library:
            titles = [chapter.title for chapter in library.books.chapters(book.id)]
            is_same = titles == [title for title, _ in found]
            levels = [level for _, level in found] if is_same else [0] * len(titles)
            library.books.keep_levels(book.id, levels)
