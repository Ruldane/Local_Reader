"""The last steps of adding a file, wherever it comes from."""

import tempfile
from pathlib import Path
from typing import BinaryIO

from reader.adapters.documents import parse_book
from reader.domain.errors import DriveUnavailable, UnsupportedBook
from reader.domain.library import Space
from reader.use_cases.import_book import import_book
from reader.web.dependencies import Services
from reader.web.schemas import BookOut

_CHUNK = 1024 * 1024


def add_to_library(
    content: BinaryIO, name: str, space: Space, services: Services, no_answer: str = ""
) -> BookOut:
    """A file already in the library stays where it is. The reply says in which space."""
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "upload"
        _save(content, source, services.largest_upload, no_answer)
        book_id = import_book(
            source, name, space, parse_book, services.files, services.database.transaction
        )
    with services.database.reading() as stores:
        return BookOut.model_validate(stores.books.get(book_id))


def _save(content: BinaryIO, target: Path, limit: int, no_answer: str) -> None:
    size = 0
    with target.open("wb") as output:
        while chunk := _read(content, no_answer):
            size += len(chunk)
            if size > limit:
                raise UnsupportedBook(f"This file is larger than {limit // _CHUNK} MB.")
            output.write(chunk)


def _read(content: BinaryIO, no_answer: str) -> bytes:
    try:
        return content.read(_CHUNK)
    except OSError as error:  # the connection can stop in the middle of a file
        if no_answer:
            raise DriveUnavailable(no_answer) from error
        raise
