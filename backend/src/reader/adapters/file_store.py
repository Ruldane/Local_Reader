"""Book files and images on disk. Names are made by the application, never by the client."""

import hashlib
import re
import shutil
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from reader.domain.books import Asset, BookFormat
from reader.domain.errors import LibraryNotWritable, NotFound

_ASSET_NAME = re.compile(r"[a-z0-9]{1,64}\.(?:jpg|png|gif|webp)")


class FileStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def keep(
        self, book_id: UUID, source: Path, book_format: BookFormat, assets: Sequence[Asset]
    ) -> None:
        folder = self._folder(book_id)
        images = folder / "images"
        with _writing():
            images.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, folder / f"book.{book_format}")
            for asset in assets:
                (images / asset.name).write_bytes(asset.content)

    def book_file(self, book_id: UUID, book_format: BookFormat) -> Path:
        return _existing(self._folder(book_id) / f"book.{book_format}")

    def image(self, book_id: UUID, name: str) -> Path:
        if not _ASSET_NAME.fullmatch(name):
            raise NotFound("This image does not exist.")
        return _existing(self._folder(book_id) / "images" / name)

    def forget(self, book_id: UUID) -> None:
        shutil.rmtree(self._folder(book_id), ignore_errors=True)

    def stored(self, book_id: UUID) -> Iterator[tuple[str, BinaryIO]]:
        """Every file of a book, with its name inside the folder of the book."""
        folder = self._folder(book_id)
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                with path.open("rb") as content:
                    yield path.relative_to(folder).as_posix(), content

    def restore(self, book_id: UUID, entries: Iterable[tuple[str, BinaryIO]]) -> None:
        folder = self._folder(book_id)
        with _writing():
            (folder / "images").mkdir(parents=True, exist_ok=True)
            for name, content in entries:
                with (folder / name).open("wb") as output:
                    shutil.copyfileobj(content, output)

    def digest(self, book_id: UUID, book_format: str) -> str:
        path = self._folder(book_id) / f"book.{book_format}"
        if not path.is_file():
            return ""
        with path.open("rb") as content:
            return hashlib.file_digest(content, "sha256").hexdigest()

    def _folder(self, book_id: UUID) -> Path:
        return self._root / "books" / str(book_id)


@contextmanager
def _writing() -> Iterator[None]:
    try:
        yield
    except OSError as error:
        raise LibraryNotWritable(
            "Local Reader cannot save files in its library. The disk may be full, or the folder "
            'may belong to another user. See "If something is wrong" in the README.'
        ) from error


def _existing(path: Path) -> Path:
    if not path.is_file():
        raise NotFound("This file is no longer in the library.")
    return path
