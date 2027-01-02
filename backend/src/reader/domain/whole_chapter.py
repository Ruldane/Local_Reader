"""Which sections make one whole chapter, in any book.

A table of contents often lists "3. Error Analysis" and, below it, a dozen sections. Each one is a
chapter of its own in the library, because that is a good size for a page. Here they are put back
together: first from the nesting of the table of contents, then from the numbers in the titles.
When neither says anything, each section stands alone.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

from reader.domain.anchors import Anchor, Span
from reader.domain.library import ChapterRecord, WordRange

_CHAPTER = re.compile(
    r"(chapter|chapitre|cap[ií]tulo|capitolo|kapitel|hoofdstuk)\b|(\d{1,3})(?!\.?\d)[.:)]*(\s|$)",
    re.I,
)
_COUNT = (
    r"(\d+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten|un|une|deux|trois|quatre|cinq)"
)
_PART = re.compile(
    rf"(part|partie|parte|teil|deel|book|livre|libro|volume|tome)\s+{_COUNT}\b|(?-i:[IVXLC]+)[.:]\s",
    re.I,
)
# What comes after the last chapter of a book, and is no part of it.
_APART = re.compile(
    r"(bibliograph|references?\b|r[ée]f[ée]rences?\b|index\b|glossa|appendi|annexe|epilogue|[ée]pilogue"
    r"|afterword|postface|acknowledg|remerciements|about the|[àa] propos|also by|du m[êe]me auteur"
    r"|notes?\b|endnotes|credits|copyright|colophon|conclusion)",
    re.I,
)
_TITLE_PAGE = 50  # words
_NEARLY_THE_BOOK = 0.6


@dataclass(frozen=True)
class Unit:
    """A section with everything the book puts under it."""

    sections: tuple[ChapterRecord, ...]

    @property
    def opening(self) -> ChapterRecord:
        return self.sections[0]

    @property
    def title(self) -> str:
        return self.opening.title

    @property
    def words(self) -> int:
        return sum(section.word_count for section in self.sections)

    @property
    def span(self) -> Span:
        return Span(Anchor(self.opening.first_block), Anchor(self.sections[-1].last_block + 1))


def unit_at(chapters: Sequence[ChapterRecord], opening: int) -> Unit:
    return _unit(chapters, _levels(chapters), opening)


def units_around(chapters: Sequence[ChapterRecord], place: int) -> list[Unit]:
    """Everything that holds this section, from the section itself to the largest part."""
    levels = _levels(chapters)
    while _is_title_page(chapters, levels, place):
        place += 1  # the reader means what follows
    openings = [place]
    for number in range(place - 1, -1, -1):
        if levels[number] < levels[openings[-1]]:
            openings.append(number)
    return [_unit(chapters, levels, opening) for opening in openings]


def pick_chapter(units: Sequence[Unit], book_words: int) -> Unit:
    """The one a reader would call "this chapter". `units` go from the smallest to the largest."""
    largest_first = list(reversed(units))
    for unit in largest_first:
        if _CHAPTER.match(unit.title):
            return unit
    for unit in largest_first:
        if not _PART.match(unit.title) and unit.words <= book_words * _NEARLY_THE_BOOK:
            return unit
    return units[0]


def share_read(sections: Sequence[ChapterRecord], ranges: Sequence[WordRange]) -> float:
    """From 0 to 1. What was both seen and heard counts once."""
    total = sum(section.word_count for section in sections)
    read = 0
    for section in sections:
        reached = section.first_word
        end = section.first_word + section.word_count
        for part in sorted(ranges, key=lambda r: r.first_word):
            start, stop = max(part.first_word, reached), min(part.last_word, end)
            if stop > start:
                read += stop - start
                reached = stop
    return read / total if total else 1.0


def say_share(share: float) -> str:
    """Said in the same words a reader would use, because it ends up in front of one."""
    if share >= 0.98:
        return "read"
    return f"{round(100 * share)}% read" if share >= 0.01 else "not read yet"


def _is_title_page(chapters: Sequence[ChapterRecord], levels: Sequence[int], place: int) -> bool:
    """A page with only "Part two" on it, or the title of what is nested under it."""
    if place + 1 == len(chapters) or chapters[place].word_count >= _TITLE_PAGE:
        return False
    return levels[place + 1] > levels[place] or bool(_PART.match(chapters[place].title))


def _unit(chapters: Sequence[ChapterRecord], levels: Sequence[int], opening: int) -> Unit:
    end = opening + 1
    while end < len(chapters) and levels[end] > levels[opening]:
        end += 1
    return Unit(tuple(chapters[opening:end]))


def _levels(chapters: Sequence[ChapterRecord]) -> list[int]:
    """How deep each section is. Sections listed beside their chapter are moved under it."""
    levels = [2 * (chapter.level or 0) for chapter in chapters]  # leaves room in between
    for level in sorted(set(levels)):
        same = [n for n, found in enumerate(levels) if found == level]
        numbered = [n for n in same if _CHAPTER.match(chapters[n].title)]
        if not _are_counted([chapters[n].title for n in numbered]):
            continue
        has_sections = any(levels[n + 1 : n + 2] > [level] for n in numbered)
        loose = [
            n
            for n in same
            if n > numbered[0]
            and n not in numbered
            and not _PART.match(chapters[n].title)
            and not (n > numbered[-1] and _APART.match(chapters[n].title))
        ]
        # After the last number alone, a loose title is more likely an ending than a section.
        if not has_sections and any(n < numbered[-1] for n in loose):
            for n in loose:
                levels[n] += 1
    return levels


def _are_counted(titles: Sequence[str]) -> bool:
    """ "1. Salt", "2. Water" are chapters. "10 ways to rest", "3 bad ideas" are not."""
    matches = [match for title in titles if (match := _CHAPTER.match(title))]
    counts = [int(match[2]) for match in matches if match[2]]
    return len(matches) > 1 and all(b == a + 1 for a, b in pairwise(counts))
