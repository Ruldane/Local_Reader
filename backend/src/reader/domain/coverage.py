"""What was really read, as opposed to where the bookmark is."""

from dataclasses import dataclass
from enum import StrEnum

from reader.domain.anchors import Span

FASTEST_WORDS_PER_SECOND = 12  # about 720 words a minute: quicker than that is flipping pages
LONGEST_STAY_SECONDS = 1_800  # an open page is not proof of reading after half an hour


class Channel(StrEnum):
    EYES = "eyes"
    VOICE = "voice"


@dataclass(frozen=True)
class Passage:
    """A stretch of text that stayed on screen, or that the voice spoke."""

    span: Span
    channel: Channel
    seconds: float


def was_read(words: int, passage: Passage) -> bool:
    """The voice always counts. A page counts when it stayed long enough to be read."""
    if passage.channel is Channel.VOICE:
        return True
    return words > 0 and passage.seconds >= words / FASTEST_WORDS_PER_SECOND


def credited_seconds(passage: Passage) -> float:
    return min(passage.seconds, LONGEST_STAY_SECONDS)
