"""One process that holds the models, does one job at a time, and leaves when nobody needs it.

Ending a process is the only sure way to give the memory of a model back.
"""

import logging
from collections.abc import Callable
from multiprocessing import get_context
from multiprocessing.connection import Connection
from threading import Lock, Thread
from time import monotonic, sleep
from typing import Any

IDLE = 90.0  # seconds
_TOO_LONG = 120.0  # seconds for one job

log = logging.getLogger("engine")


class JobFailed(Exception):
    pass


class Workshop:
    def __init__(self, idle: float = IDLE, longest: float = _TOO_LONG) -> None:
        self._idle = idle
        self._longest = longest
        self._processes = get_context("spawn")
        self._worker: Any = None
        self._line: Connection | None = None
        self._busy = Lock()
        self._last_job = monotonic()
        Thread(target=self._close_when_idle, daemon=True).start()

    @property
    def is_open(self) -> bool:
        return self._worker is not None and self._worker.is_alive()

    def do[T](self, job: Callable[..., T], *details: Any) -> T:
        with self._busy:
            line = self._open()
            try:
                line.send((job, details))
                if not line.poll(self._longest):
                    raise JobFailed("This took too long.")
                is_done, result = line.recv()
            except (EOFError, OSError, JobFailed) as error:
                self._close()
                raise JobFailed(str(error) or "The engine stopped.") from error
            finally:
                self._last_job = monotonic()
        if not is_done:
            raise JobFailed(result)
        return result  # type: ignore[no-any-return]

    def close(self) -> None:
        with self._busy:
            self._close()

    def _open(self) -> Connection:
        if self._line and self.is_open:
            return self._line
        self._close()
        self._line, other_end = self._processes.Pipe()
        self._worker = self._processes.Process(target=_work, args=(other_end,), daemon=True)
        self._worker.start()
        other_end.close()
        return self._line

    def _close(self) -> None:
        if self._line:
            self._line.close()
        if self._worker:
            self._worker.terminate()
            self._worker.join(5)
        self._line = self._worker = None

    def _close_when_idle(self) -> None:
        while True:
            sleep(min(5.0, self._idle / 2))
            if self._worker and monotonic() - self._last_job > self._idle:
                with self._busy:
                    if monotonic() - self._last_job > self._idle:
                        self._close()
                        log.info("Nothing to do: the models are unloaded.")


def _work(line: Connection) -> None:
    while True:
        try:
            job, details = line.recv()
        except EOFError:
            return
        try:
            line.send((True, job(*details)))
        except Exception as error:
            line.send((False, f"{type(error).__name__}: {error}"))
