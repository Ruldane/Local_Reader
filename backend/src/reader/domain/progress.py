"""Two independent bookmarks per book: where the eyes are, and where the voice is.

Writes can be retried after a lost reply and can come from two open tabs.
`accept_write` is the single rule that keeps an old write from erasing a newer place.
"""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from reader.domain.anchors import Anchor
from reader.domain.errors import ReaderError


class CursorKind(StrEnum):
    VISUAL = "visual"
    AUDIO = "audio"


@dataclass(frozen=True)
class Progress:
    anchor: Anchor
    revision: int
    last_event_id: UUID


@dataclass(frozen=True)
class ProgressWrite:
    anchor: Anchor
    event_id: UUID
    expected_revision: int


class StaleProgress(ReaderError):
    """Another tab moved this bookmark first. The reader decides which place to keep."""

    def __init__(self, current: Progress | None) -> None:
        super().__init__("This book was moved to another place from a different window.")
        self.current = current


def accept_write(current: Progress | None, write: ProgressWrite) -> Progress:
    """Return the bookmark to store, or raise `StaleProgress`."""
    if current and current.last_event_id == write.event_id:
        return current  # a retry of a write that already succeeded
    if write.expected_revision != (current.revision if current else 0):
        raise StaleProgress(current)
    return Progress(write.anchor, write.expected_revision + 1, write.event_id)
