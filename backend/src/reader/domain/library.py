"""What the library holds: books, chapters, highlights, sessions and notes."""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from reader.domain.anchors import Span
from reader.domain.books import Block, BookFormat
from reader.domain.coverage import Channel
from reader.domain.highlights import HighlightColor


class Space(StrEnum):
    """Two collections that never mix. A file is in the one where the reader put it."""

    BOOKS = "books"
    DOCUMENTS = "documents"


@dataclass(frozen=True)
class BookRecord:
    id: UUID
    title: str
    author: str
    language: str
    format: BookFormat
    word_count: int
    block_count: int
    cover: str | None
    imported_at: datetime
    opened_at: datetime | None
    space: Space


@dataclass(frozen=True)
class ChapterRecord:
    number: int
    title: str
    first_block: int
    last_block: int
    first_word: int
    word_count: int
    level: int | None = None  # how deep it is in the table of contents, once known


@dataclass(frozen=True)
class BlockRecord:
    number: int
    first_word: int
    content: Block


@dataclass(frozen=True)
class ShelfRecord:
    id: UUID
    name: str
    space: Space
    book_ids: list[UUID]


@dataclass(frozen=True)
class HighlightRecord:
    id: UUID
    book_id: UUID
    span: Span
    quote: str
    color: HighlightColor
    note: str
    created_at: datetime


@dataclass(frozen=True)
class WordRange:
    """A stretch of the book measured in words, which is what progress drawings need."""

    channel: Channel
    first_word: int
    last_word: int


def merge_ranges(parts: Iterable[WordRange]) -> list[WordRange]:
    """Join what touches or overlaps. The parts come sorted by channel, then by first word."""
    merged: list[WordRange] = []
    for part in parts:
        last = merged[-1] if merged else None
        if last and last.channel is part.channel and part.first_word <= last.last_word:
            merged[-1] = replace(last, last_word=max(last.last_word, part.last_word))
        else:
            merged.append(part)
    return merged


@dataclass(frozen=True)
class SessionRecord:
    id: UUID
    book_id: UUID
    number: int
    started_at: datetime
    finished_at: datetime | None


@dataclass(frozen=True)
class NoteRecord:
    id: UUID
    book_id: UUID
    title: str
    file_name: str
    markdown: str  # the written summary when there is one, else the note made by rules
    created_at: datetime
    written_by: str | None = None  # a writer's name
    is_whole_chapter: bool = False


@dataclass(frozen=True)
class SearchHit:
    book_id: UUID
    book_title: str
    chapter_title: str
    block: int
    excerpt: str
