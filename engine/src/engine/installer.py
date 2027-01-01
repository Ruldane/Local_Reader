"""Installing and removing packs. A pack is either complete and checked, or not there."""

import hashlib
import logging
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from threading import Lock, Thread
from typing import BinaryIO
from urllib.request import urlopen

from engine.catalog import File, Pack

_CHUNK = 1024 * 256
_TIMEOUT = 30  # seconds without a single byte

log = logging.getLogger("engine")

type Open = Callable[[str], BinaryIO]
type Prepare = Callable[[Pack, Path], None]


class State(StrEnum):
    ABSENT = "absent"
    DOWNLOADING = "downloading"
    PREPARING = "preparing"
    READY = "ready"
    FAILED = "failed"


@dataclass(frozen=True)
class Progress:
    state: State
    downloaded: int = 0
    problem: str | None = None


class Damaged(Exception):
    """The file that arrived is not the one that was asked for."""


def open_url(url: str) -> BinaryIO:
    return urlopen(url, timeout=_TIMEOUT)  # type: ignore[no-any-return]  # https, from the catalog


class Installer:
    def __init__(self, root: Path, prepare: Prepare, open_file: Open = open_url) -> None:
        self._root = root
        self._prepare = prepare
        self._open = open_file
        self._progress: dict[str, Progress] = {}
        self._changing = Lock()
        self._one_at_a_time = Lock()

    def folder(self, pack: Pack) -> Path:
        return self._root / pack.id

    def progress(self, pack: Pack) -> Progress:
        known = self._progress.get(pack.id)
        if known:
            return known
        return Progress(State.READY if self.folder(pack).is_dir() else State.ABSENT)

    def install(self, pack: Pack) -> Thread | None:
        """Start in the background. Asking twice does nothing more."""
        with self._changing:
            if self.progress(pack).state not in (State.ABSENT, State.FAILED):
                return None
            self._progress[pack.id] = Progress(State.DOWNLOADING)
        thread = Thread(target=self._install, args=(pack,), daemon=True)
        thread.start()
        return thread

    def remove(self, pack: Pack) -> bool:
        """False while the pack is being installed."""
        with self._changing:
            if self.progress(pack).state in (State.DOWNLOADING, State.PREPARING):
                return False
            self._progress.pop(pack.id, None)
            shutil.rmtree(self.folder(pack), ignore_errors=True)
            return True

    def _install(self, pack: Pack) -> None:
        unfinished = self._root / f"{pack.id}.unfinished"
        try:
            with self._one_at_a_time:
                shutil.rmtree(unfinished, ignore_errors=True)
                unfinished.mkdir(parents=True)
                before = 0
                for file in pack.files:
                    self._download(pack, file, unfinished / file.name, before)
                    before += file.size
                self._progress[pack.id] = Progress(State.PREPARING, before)
                self._prepare(pack, unfinished)
                unfinished.rename(self.folder(pack))
            self._progress.pop(pack.id)
        except Exception as error:
            log.exception("Could not install %s", pack.id)
            self._progress[pack.id] = Progress(State.FAILED, problem=_explain(error))
            shutil.rmtree(unfinished, ignore_errors=True)

    def _download(self, pack: Pack, file: File, target: Path, before: int) -> None:
        digest = hashlib.sha256()
        size = 0
        with self._open(file.url) as source, target.open("wb") as output:
            while chunk := source.read(_CHUNK):
                size += len(chunk)
                if size > file.size:
                    break
                digest.update(chunk)
                output.write(chunk)
                self._progress[pack.id] = Progress(State.DOWNLOADING, before + size)
        if size != file.size or digest.hexdigest() != file.sha256:
            raise Damaged(file.name)


def _explain(error: Exception) -> str:
    if isinstance(error, Damaged):
        return "The download arrived damaged or changed, so it was not kept. Try again."
    if isinstance(error, OSError):
        return "The download stopped. Check the internet connection and the free space, try again."
    return "The download arrived, but could not be prepared. Try again."
