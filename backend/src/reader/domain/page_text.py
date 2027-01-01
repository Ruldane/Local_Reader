"""Rebuilding paragraphs from the loose lines of a printed page."""

import re
from collections import Counter
from collections.abc import Sequence
from statistics import median

_PAGE_NUMBER = re.compile(
    r"^[\s\-–—|]*(?:page\s+)?(?:\d{1,4}|[ivxlc]{1,7})[\s\-–—|]*$", re.IGNORECASE
)
_SENTENCE_STOP = re.compile(r"[.!?…:][\"'”’»)]*$")
_SHORT_LINE = 0.8  # a line this much shorter than its neighbors probably ends a paragraph
_FEWEST_REPEATS = 3


def remove_running_lines(pages: Sequence[Sequence[str]]) -> list[list[str]]:
    """Drop page numbers, and headers or footers that repeat across many pages."""
    edges = Counter(
        _shape(line) for lines in pages for line in {*lines[:1], *lines[-1:]} if line.strip()
    )
    threshold = max(_FEWEST_REPEATS, len(pages) // 5)

    def is_running(line: str) -> bool:
        return bool(_PAGE_NUMBER.match(line)) or edges[_shape(line)] >= threshold

    cleaned = []
    for lines in pages:
        kept = [line.strip() for line in lines if line.strip()]
        while kept and is_running(kept[0]):
            kept.pop(0)
        while kept and is_running(kept[-1]):
            kept.pop()
        cleaned.append(kept)
    return cleaned


def join_lines(lines: Sequence[str]) -> list[str]:
    """Join lines into paragraphs, and mend words that were cut at the end of a line."""
    if not lines:
        return []
    usual = median(len(line) for line in lines)
    paragraphs: list[str] = []
    current = ""
    for line in lines:
        if current.endswith("-") and current[-2:-1].isalpha() and line[:1].islower():
            current = current[:-1] + line
        else:
            current = f"{current} {line}" if current else line
        if _SENTENCE_STOP.search(line) and len(line) < usual * _SHORT_LINE:
            paragraphs.append(current)
            current = ""
    if current:
        paragraphs.append(current)
    return paragraphs


def _shape(line: str) -> str:
    """Headers such as `12 THE FERRY` and `14 THE FERRY` share one shape."""
    return re.sub(r"\d+", "#", " ".join(line.split()).lower())
