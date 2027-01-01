"""Finding the chapters of a document that has headings and no table of contents."""

from collections import Counter
from collections.abc import Sequence
from itertools import pairwise

from reader.domain.books import Block, BlockKind, count_words
from reader.domain.chapters import OPENING_TITLE, first_heading

_DEEPEST_CHAPTER = 3
_SHORT_READ = 600  # words, about two pages side by side


def chapter_starts(blocks: Sequence[Block]) -> list[tuple[int, str]]:
    """Cut at the highest level used more than once: one lone heading on top is the title.

    Headings that follow each other open one chapter, named after the last of them.
    """
    levels = Counter(b.level for b in blocks if b.kind is BlockKind.HEADING)
    repeated = [n for n, count in levels.items() if count > 1 and n <= _DEEPEST_CHAPTER]
    deepest = min(repeated or levels, default=0)
    starts: list[tuple[int, str]] = []
    follows_a_start = False
    for index, block in enumerate(blocks):
        is_start = block.kind is BlockKind.HEADING and block.level <= deepest
        if is_start and follows_a_start:
            starts[-1] = (starts[-1][0], block.text)
        elif is_start:
            starts.append((index, block.text))
        follows_a_start = is_start
    return gather_short_parts(blocks, starts)


def gather_short_parts(
    blocks: Sequence[Block], starts: Sequence[tuple[int, str]]
) -> list[tuple[int, str]]:
    """A chapter opens on a fresh page, so short neighbors share one instead of a page each."""
    if not starts:
        return []
    cuts = list(starts)
    if first := cuts[0][0]:
        cuts.insert(0, (0, first_heading(blocks[:first]) or OPENING_TITLE))
    kept = cuts[:1]
    for (start, title), (end, _) in pairwise([*cuts[1:], (len(blocks), "")]):
        opened, _ = kept[-1]
        before = blocks[opened:start]
        if all(block.kind is BlockKind.HEADING for block in before):
            kept[-1] = (opened, title)
        elif _words(before) + _words(blocks[start:end]) > _SHORT_READ:
            kept.append((start, title))
    return kept


def _words(blocks: Sequence[Block]) -> int:
    return sum(count_words(block.text) for block in blocks)


def find_title(blocks: Sequence[Block], title: str, page_start: int) -> int:
    """Where a title of the table of contents is printed on its page, or the top of the page."""
    wanted = _letters(title)
    for index in range(page_start, len(blocks)):
        block = blocks[index]
        if block.page != blocks[page_start].page:
            break
        if wanted and block.kind is BlockKind.HEADING and wanted in _letters(block.text):
            return index
    return page_start


def _letters(text: str) -> str:
    return "".join(c for c in text.casefold() if c.isalnum())


def lone_title(blocks: Sequence[Block]) -> str:
    """The text of the only top heading, when there is exactly one and it comes first."""
    headings = [b for b in blocks if b.kind is BlockKind.HEADING]
    if not headings or sum(b.level <= headings[0].level for b in headings) != 1:
        return ""
    return headings[0].text
