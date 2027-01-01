"""Books that wait in Google Drive, seen through the folders that Google Drive for desktop makes.

Nothing here talks to Google or asks for an account: Drive itself brings a file when it is read.
The folders are only read, never changed.
"""

import hashlib
import os
import sys
from collections.abc import Callable, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock, Thread

from reader.domain.books import BookFormat, format_of
from reader.domain.errors import NotFound

_MARK = ".shortcut-targets-by-id"  # a hidden folder at the top of every Google Drive
_SKIPPED = {"node_modules", "__pycache__", "venv"}
_MOST_FILES = 5_000
_TOGETHER = 8  # Drive answers slowly the first time, but answers several at once


@dataclass(frozen=True)
class DriveFile:
    id: str  # made from the path: the browser never names a path
    path: Path
    folder: str  # as shown to the reader
    format: BookFormat
    size: int
    changed_at: datetime


class Drive:
    def __init__(self, more: Sequence[Path] = (), find: Callable[[], list[Path]] | None = None):
        """`more` are folders chosen by the reader, for a Drive that is kept somewhere else."""
        self._more = list(more)
        self._find = find or find_drives
        self._files: dict[str, DriveFile] = {}
        self._is_looking = False
        self._changing = Lock()

    def places(self) -> list[Path]:
        return [*self._find(), *(folder for folder in self._more if folder.is_dir())]

    def look(self) -> Thread | None:
        """Search every folder in the background. Asking twice does nothing more."""
        with self._changing:
            if self._is_looking:
                return None
            self._is_looking = True
        thread = Thread(target=self._look, daemon=True)
        thread.start()
        return thread

    @property
    def is_looking(self) -> bool:
        return self._is_looking

    def files(self) -> list[DriveFile]:
        """What was found so far, the latest first."""
        return sorted(self._files.copy().values(), key=lambda file: file.changed_at, reverse=True)

    def file(self, file_id: str) -> DriveFile:
        if found := self._files.get(file_id):
            return found
        raise NotFound("This file is no longer in the list. Look in Google Drive again.")

    def _look(self) -> None:
        found: set[str] = set()
        try:
            with ThreadPoolExecutor(_TOGETHER, thread_name_prefix="drive") as helpers:
                waiting: dict[Future[tuple[list[Path], list[DriveFile]]], Path] = {
                    helpers.submit(_read_folder, place, place): place for place in self.places()
                }
                while waiting and len(found) < _MOST_FILES:
                    for done in wait(waiting, return_when=FIRST_COMPLETED).done:
                        place = waiting.pop(done)
                        folders, files = done.result()
                        for folder in folders:
                            waiting[helpers.submit(_read_folder, folder, place)] = place
                        self._files.update({file.id: file for file in files})
                        found.update(file.id for file in files)
                helpers.shutdown(cancel_futures=True)
            self._files = {key: file for key, file in self._files.items() if key in found}
        finally:
            self._is_looking = False


def _read_folder(folder: Path, place: Path) -> tuple[list[Path], list[DriveFile]]:
    folders: list[Path] = []
    files: list[DriveFile] = []
    with suppress(OSError), os.scandir(folder) as entries:  # a folder may vanish, or be refused
        for entry in entries:
            if entry.name.startswith((".", "$", "~")) or entry.name in _SKIPPED:
                continue
            if entry.is_dir(follow_symlinks=False):
                folders.append(Path(entry.path))
            elif found := _as_book(entry, place):
                files.append(found)
    return folders, files


def _as_book(entry: os.DirEntry[str], place: Path) -> DriveFile | None:
    path = Path(entry.path)
    try:
        book_format = format_of(path.suffix)
        about = entry.stat(follow_symlinks=False)
    except (ValueError, OSError):
        return None
    return DriveFile(
        id=hashlib.sha256(str(path).encode("utf-8", "replace")).hexdigest()[:32],
        path=path,
        folder=path.parent.relative_to(place).as_posix(),
        format=book_format,
        size=about.st_size,
        changed_at=datetime.fromtimestamp(about.st_mtime, UTC),
    )


def find_drives() -> list[Path]:
    """One for each Google account of this PC."""
    if sys.platform == "win32":
        candidates = [Path(name) for name in os.listdrives()]
    elif sys.platform == "darwin":
        candidates = list((Path.home() / "Library" / "CloudStorage").glob("GoogleDrive-*"))
    else:
        return []
    return [folder for folder in candidates if (folder / _MARK).is_dir()]
