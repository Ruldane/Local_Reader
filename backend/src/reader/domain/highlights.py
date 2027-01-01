"""Passages a reader chose to keep."""

from dataclasses import dataclass
from enum import StrEnum

from reader.domain.anchors import Span
from reader.domain.errors import InvalidRequest

LONGEST_QUOTE = 5_000
LONGEST_NOTE = 20_000


class HighlightColor(StrEnum):
    """Each color also has a distinct underline, so color is never the only signal."""

    SAFFRON = "saffron"
    ROSE = "rose"
    SAGE = "sage"
    LILAC = "lilac"


@dataclass(frozen=True)
class HighlightDraft:
    span: Span
    quote: str
    color: HighlightColor
    note: str = ""


def draft_highlight(
    span: Span, quote: str, color: HighlightColor, note: str = ""
) -> HighlightDraft:
    if not quote.strip():
        raise InvalidRequest("Select some text first.")
    if len(quote) > LONGEST_QUOTE:
        raise InvalidRequest("This passage is too long to highlight. Select a shorter one.")
    return HighlightDraft(span, quote, color, check_note(note))


def check_note(note: str) -> str:
    if len(note) > LONGEST_NOTE:
        raise InvalidRequest("This note is too long.")
    return note.strip()
