"""Rebuilding titles, lists and paragraphs from the loose lines of a printed page."""

import re
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from statistics import median

from reader.domain.books import Block, BlockKind

_PAGE_NUMBER = re.compile(
    r"^[\s\-–—|]*(?:page\s+)?(?:\d{1,4}|[ivxlc]{1,7})[\s\-–—|]*$", re.IGNORECASE
)
_SENTENCE_STOP = re.compile(r"[.!?…:][\"'”’»)]*$")
_BULLET = re.compile(r"^[•◦▪▫‣●○■□\uf0b7\uf0a7]\s*(?=\S)")
_SHORT_LINE = 0.8  # a line this much shorter than its neighbors probably ends a paragraph
_FEWEST_REPEATS = 3
_TITLE_SIZE = 1.18  # times the size of the plain text
_LONGEST_TITLE = 200
_WIDE_GAP = 1.3  # times the usual distance between two lines
_DEEPEST_LEVEL = 6


@dataclass(frozen=True)
class Line:
    """One printed line. Lengths are in points, and `top` counts from the bottom of the page."""

    text: str
    top: float = 0
    size: float = 0


@dataclass(frozen=True)
class Print:
    """How a document is set: the size of its plain text, its titles, and its line spacing."""

    size: float
    title_sizes: tuple[int, ...]  # largest first
    spacing: float

    def level(self, line: Line) -> int:
        """The level of a title, or 0 for plain text."""
        if round(line.size) not in self.title_sizes or not _could_be_title(line):
            return 0
        return min(_DEEPEST_LEVEL, self.title_sizes.index(round(line.size)) + 1)


def measure_print(pages: Iterable[Sequence[Line]]) -> Print:
    pages = list(pages)
    sizes: Counter[float] = Counter()
    for lines in pages:
        for line in lines:
            sizes[round(line.size, 1)] += len(line.text)
    size = sizes.most_common(1)[0][0] if sizes else 0
    steps = [
        above.top - below.top
        for lines in pages
        for above, below in zip(lines, lines[1:], strict=False)
        if above.top > below.top and round(above.size, 1) == round(below.size, 1) == size
    ]
    titles = {
        round(line.size)
        for lines in pages
        for line in lines
        if size and line.size > size * _TITLE_SIZE and _could_be_title(line)
    }
    # Most lines follow another line of their paragraph, so the lower half holds no gap.
    spacing = median(sorted(steps)[: len(steps) // 2 + 1]) if steps else 0
    return Print(size, tuple(sorted(titles, reverse=True)), spacing)


def remove_running_lines(pages: Sequence[Sequence[Line]]) -> list[list[Line]]:
    """Drop page numbers, and headers or footers that repeat across many pages."""
    filled = [[line for line in lines if line.text.strip()] for lines in pages]
    edges = Counter(
        shape for lines in filled for shape in {_shape(line) for line in (*lines[:1], *lines[-1:])}
    )
    threshold = max(_FEWEST_REPEATS, len(pages) // 5)

    def is_running(line: Line) -> bool:
        return bool(_PAGE_NUMBER.match(line.text)) or edges[_shape(line)] >= threshold

    for lines in filled:
        while lines and is_running(lines[0]):
            lines.pop(0)
        while lines and is_running(lines[-1]):
            lines.pop()
    return filled


def read_page(lines: Sequence[Line], setting: Print, page: int) -> Iterator[Block]:
    """Join lines into blocks, and mend words that were cut at the end of a line."""
    usual = median(len(line.text) for line in lines) if lines else 0
    group: list[Line] = []
    for line in lines:
        if group and _starts_block(group[-1], line, setting, usual):
            yield _to_block(group, setting, page)
            group = []
        group.append(line)
    if group:
        yield _to_block(group, setting, page)


def _starts_block(above: Line, line: Line, setting: Print, usual: float) -> bool:
    gap = above.top - line.top if above.size and line.size else 0
    level = setting.level(line)
    if level != setting.level(above):
        return True
    if level:
        return gap > line.size * _WIDE_GAP * _WIDE_GAP
    if _BULLET.match(line.text):
        return True
    if _SENTENCE_STOP.search(above.text) and len(above.text) < usual * _SHORT_LINE:
        return True
    is_apart = setting.spacing > 0 and gap > setting.spacing * _WIDE_GAP
    # A sentence that goes on below a picture is still one sentence.
    return is_apart and not (line.text[:1].islower() and not _SENTENCE_STOP.search(above.text))


def _to_block(group: Sequence[Line], setting: Print, page: int) -> Block:
    text = _join(line.text.strip() for line in group)
    if level := setting.level(group[0]):
        return Block(BlockKind.HEADING, text, level=level, page=page)
    if bullet := _BULLET.match(text):
        return Block(BlockKind.ITEM, text[bullet.end() :], page=page)
    return Block(BlockKind.PARAGRAPH, text, page=page)


def _join(texts: Iterable[str]) -> str:
    joined = ""
    for text in texts:
        if joined.endswith("-") and joined[-2:-1].isalpha() and text[:1].islower():
            joined = joined[:-1] + text
        else:
            joined = f"{joined} {text}" if joined else text
    return joined


def _could_be_title(line: Line) -> bool:
    """Not the large first letter of a chapter, a number or a whole paragraph in large print."""
    return sum(c.isalpha() for c in line.text) > 2 and len(line.text) <= _LONGEST_TITLE


def _shape(line: Line) -> str:
    """Headers such as `12 THE FERRY` and `14 THE FERRY` share one shape."""
    return re.sub(r"\d+", "#", " ".join(line.text.split()).lower())
