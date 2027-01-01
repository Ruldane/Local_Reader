"""Places in a book.

A book is a flat list of numbered blocks (paragraphs, headings, images).
An anchor is a block number plus a count of Unicode code points inside it.
Anchors never depend on fonts, screens or page numbers, so they survive any change of layout.
"""

from collections.abc import Iterable
from dataclasses import dataclass

from reader.domain.errors import InvalidRequest


@dataclass(frozen=True, order=True)
class Anchor:
    block: int
    offset: int = 0

    def __post_init__(self) -> None:
        if self.block < 0 or self.offset < 0:
            raise InvalidRequest("A place in a book cannot be negative.")


@dataclass(frozen=True, order=True)
class Span:
    """A half open range: `start` is included, `end` is not."""

    start: Anchor
    end: Anchor

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise InvalidRequest("A passage must end after it starts.")


def merge_spans(spans: Iterable[Span]) -> list[Span]:
    """Join spans that overlap or touch, so a passage read twice counts once."""
    merged: list[Span] = []
    for span in sorted(spans):
        if merged and span.start <= merged[-1].end:
            last = merged[-1]
            merged[-1] = Span(last.start, max(last.end, span.end))
        else:
            merged.append(span)
    return merged


def intersection(a: Span, b: Span) -> Span | None:
    start, end = max(a.start, b.start), min(a.end, b.end)
    return Span(start, end) if start < end else None


def slice_block(text: str, block: int, span: Span) -> str:
    """Return the part of a block's text that lies inside a span."""
    if block < span.start.block or block > span.end.block:
        return ""
    start = span.start.offset if block == span.start.block else 0
    end = span.end.offset if block == span.end.block else len(text)
    return text[start:end]
