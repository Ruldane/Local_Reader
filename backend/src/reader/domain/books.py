"""What a book is once it has been read from a file."""

from dataclasses import dataclass, field
from enum import StrEnum


class BookFormat(StrEnum):
    EPUB = "epub"
    PDF = "pdf"
    TEXT = "txt"
    MARKDOWN = "md"
    WEB_PAGE = "html"
    WORD = "docx"


_OTHER_ENDINGS = {"markdown": BookFormat.MARKDOWN, "htm": BookFormat.WEB_PAGE}


def format_of(ending: str) -> BookFormat:
    """Raise `ValueError` for a file that Local Reader does not open."""
    ending = ending.lower().lstrip(".")
    return _OTHER_ENDINGS.get(ending) or BookFormat(ending)


class BlockKind(StrEnum):
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    QUOTE = "quote"
    ITEM = "item"
    CODE = "code"
    IMAGE = "image"
    DIVIDER = "divider"
    SCAN = "scan"  # a PDF page without any text layer


class MarkStyle(StrEnum):
    EMPHASIS = "em"
    STRONG = "strong"


@dataclass(frozen=True)
class Mark:
    """Inline styling over a range of code points."""

    start: int
    end: int
    style: MarkStyle


@dataclass(frozen=True)
class Block:
    kind: BlockKind
    text: str = ""
    marks: tuple[Mark, ...] = ()
    level: int = 0
    asset: str | None = None
    page: int | None = None  # one based physical page, PDF only


@dataclass(frozen=True)
class Chapter:
    title: str
    blocks: tuple[Block, ...]
    level: int = 0  # how deep it is in the table of contents


@dataclass(frozen=True)
class Asset:
    """An image that belongs to a book."""

    name: str
    content: bytes


@dataclass(frozen=True)
class ParsedBook:
    title: str
    author: str
    language: str
    chapters: tuple[Chapter, ...]
    assets: tuple[Asset, ...] = field(default=())
    cover: str | None = None  # name of the cover asset

    @property
    def word_count(self) -> int:
        return sum(count_words(b.text) for c in self.chapters for b in c.blocks)


def count_words(text: str) -> int:
    return len(text.split())
