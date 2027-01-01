"""A backup on disk: one ordinary ZIP that other tools can open too.

manifest.json          version, date, number of books
library/<part>.jsonl   one line per entry
books/<id>/...         the original file and its images
"""

import io
import json
import re
import shutil
import zipfile
import zlib
from collections.abc import Iterable, Iterator
from contextlib import suppress
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import IO, Any, BinaryIO, cast
from uuid import UUID

from reader.domain.backup import Manifest, UnreadableBackup
from reader.domain.books import BookFormat

_KIND = "local-reader-backup"
_BOOK_FILE = re.compile(
    rf"book\.(?:{'|'.join(BookFormat)})|images/[a-z0-9]{{1,64}}\.(?:jpg|png|gif|webp)"
)
_DAMAGED = (zipfile.BadZipFile, zlib.error, EOFError, UnicodeDecodeError, NotImplementedError)


class ArchiveWriter:
    def __init__(self, target: Path) -> None:
        self._zip = zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=5)

    def __enter__(self) -> "ArchiveWriter":
        return self

    def __exit__(self, *_: object) -> None:
        self._zip.close()

    def write_manifest(self, manifest: Manifest) -> None:
        content = {"kind": _KIND, **asdict(manifest)}
        self._zip.writestr("manifest.json", json.dumps(content, default=str, indent=2))

    def write_section(self, section: str, lines: Iterable[str]) -> None:
        info = _dated(f"library/{section}.jsonl", zipfile.ZIP_DEFLATED)
        with self._zip.open(info, "w", force_zip64=True) as output:
            for line in lines:
                output.write(line.encode() + b"\n")

    def write_file(self, book_id: UUID, entry: tuple[str, BinaryIO]) -> None:
        name, content = entry
        # Books and images are compressed already.
        info = _dated(f"books/{book_id}/{name}", zipfile.ZIP_STORED)
        with self._zip.open(info, "w", force_zip64=True) as output:
            shutil.copyfileobj(content, output)


def _dated(path: str, compression: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(path, datetime.now().timetuple()[:6])
    info.compress_type = compression
    return info


class ArchiveReader:
    def __init__(self, source: BinaryIO) -> None:
        try:
            self._zip = zipfile.ZipFile(source)
        except _DAMAGED as error:
            raise UnreadableBackup("This file is not a Local Reader backup.") from error

    def manifest(self) -> Manifest:
        with suppress(KeyError, ValueError, TypeError, *_DAMAGED):
            found = json.loads(self._zip.read("manifest.json"))
            if found["kind"] == _KIND:
                created_at = datetime.fromisoformat(found["created_at"])
                return Manifest(int(found["version"]), created_at, int(found["books"]))
        raise UnreadableBackup("This file is not a Local Reader backup.")

    def section(self, section: str) -> Iterator[dict[str, Any]]:
        with self._open(f"library/{section}.jsonl") as lines:
            try:
                for line in io.TextIOWrapper(lines, encoding="utf-8"):
                    yield json.loads(line)
            except _DAMAGED as error:
                raise UnreadableBackup(f"This backup is damaged: its {section}.") from error

    def files(self, book_id: UUID) -> Iterator[tuple[str, BinaryIO]]:
        folder = f"books/{book_id}/"
        for path in self._zip.namelist():
            name = path.removeprefix(folder)
            if name == path:
                continue
            if not _BOOK_FILE.fullmatch(name):
                raise UnreadableBackup("This backup holds a file that does not belong in it.")
            with self._open(path) as content:
                try:
                    yield name, cast(BinaryIO, content)
                except _DAMAGED as error:
                    raise UnreadableBackup("This backup is damaged: a book file.") from error

    def _open(self, path: str) -> IO[bytes]:
        try:
            return self._zip.open(path)
        except (KeyError, RuntimeError, *_DAMAGED) as error:
            raise UnreadableBackup("This backup is incomplete.") from error
