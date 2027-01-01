"""Book files and images on disk. Names are made by the application, never by the client."""

import re
import shutil
from collections.abc import Sequence
from pathlib import Path
from uuid import UUID

from reader.domain.books import Asset, BookFormat
from reader.domain.errors import NotFound

_ASSET_NAME = re.compile(r"[a-z0-9]{1,64}\.(?:jpg|png|gif|webp)")


class FileStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def keep(
        self, book_id: UUID, source: Path, book_format: BookFormat, assets: Sequence[Asset]
    ) -> None:
        folder = self._folder(book_id)
        images = folder / "images"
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

    def _folder(self, book_id: UUID) -> Path:
        return self._root / "books" / str(book_id)


def _existing(path: Path) -> Path:
    if not path.is_file():
        raise NotFound("This file is no longer in the library.")
    return path
