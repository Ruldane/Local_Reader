"""Bring a file into the library."""

import hashlib
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4

from reader.domain.books import Asset, BookFormat, ParsedBook, format_of
from reader.domain.errors import UnsupportedBook
from reader.domain.library import Space

type Parser = Callable[[Path, BookFormat, str], ParsedBook]


class Catalog(Protocol):
    def find_by_digest(self, digest: str) -> UUID | None: ...
    def add(
        self,
        book_id: UUID,
        book: ParsedBook,
        book_format: BookFormat,
        file_name: str,
        digest: str,
        space: Space,
    ) -> None: ...


class CatalogTransaction(Protocol):
    @property
    def books(self) -> Catalog: ...


class Files(Protocol):
    def keep(
        self, book_id: UUID, source: Path, book_format: BookFormat, assets: Sequence[Asset]
    ) -> None: ...
    def forget(self, book_id: UUID) -> None: ...


def import_book(
    source: Path,
    file_name: str,
    space: Space,
    parse: Parser,
    files: Files,
    transaction: Callable[[], AbstractContextManager[CatalogTransaction]],
) -> UUID:
    """Return the id of the book. The same file imported twice gives the same book."""
    book_format = _format_of(file_name)
    with source.open("rb") as content:
        digest = hashlib.file_digest(content, "sha256").hexdigest()
    with transaction() as library:
        if known := library.books.find_by_digest(digest):
            return known

    # Parsing can take seconds, so it happens outside any transaction.
    title = Path(file_name).stem.replace("_", " ").strip() or "Untitled"
    book = parse(source, book_format, title)
    book_id = uuid4()
    files.keep(book_id, source, book_format, book.assets)
    try:
        with transaction() as library:
            library.books.add(book_id, book, book_format, file_name, digest, space)
    except BaseException:
        files.forget(book_id)
        raise
    return book_id


def _format_of(file_name: str) -> BookFormat:
    ending = Path(file_name).suffix
    try:
        return format_of(ending)
    except ValueError as error:
        if ending.lower() == ".doc":
            raise UnsupportedBook(
                "This is an old Word file. Open it in Word and save it as .docx, then add that one."
            ) from error
        raise UnsupportedBook(
            "Local Reader opens EPUB, PDF, Word (.docx), Markdown, HTML and text files."
        ) from error
