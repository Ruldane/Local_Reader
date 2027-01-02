"""The JSON spoken between the interface and the server.

The TypeScript types are generated from these classes: run `npm run contracts`.
"""

from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from reader.adapters.drive import DriveFile
from reader.domain.anchors import Anchor, Span
from reader.domain.books import BlockKind, BookFormat, MarkStyle
from reader.domain.coverage import Channel
from reader.domain.highlights import HighlightColor
from reader.domain.library import BlockRecord, BookRecord, HighlightRecord, Space
from reader.domain.preferences import Scope
from reader.domain.progress import Progress

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class Schema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AnchorJson(Schema):
    block: int = Field(ge=0)
    offset: int = Field(ge=0)

    def to_domain(self) -> Anchor:
        return Anchor(self.block, self.offset)


class SpanJson(Schema):
    start: AnchorJson
    end: AnchorJson

    def to_domain(self) -> Span:
        return Span(self.start.to_domain(), self.end.to_domain())


class ProgressOut(Schema):
    anchor: AnchorJson
    revision: int

    @classmethod
    def of(cls, progress: Progress) -> "ProgressOut":
        return cls.model_validate(progress)


class BookmarksOut(Schema):
    visual: ProgressOut | None = None
    audio: ProgressOut | None = None


class ProgressIn(Schema):
    anchor: AnchorJson
    event_id: UUID
    expected_revision: int = Field(ge=0)


class WordRangeOut(Schema):
    channel: Channel
    first_word: int
    last_word: int


class BookOut(Schema):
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


class BookOnPileOut(BookOut):
    """A book or a document in the library, with what shows from outside."""

    eyes_at: int | None = Field(description="Words before the reading bookmark")
    voice_at: int | None = Field(description="Words before the listening bookmark")
    coverage: list[WordRangeOut]
    opening: str = Field(description="The first words of a document. Empty for a book")

    @classmethod
    def of(
        cls,
        book: BookRecord,
        eyes: int | None,
        voice: int | None,
        coverage: list[WordRangeOut],
        opening: str,
    ) -> "BookOnPileOut":
        base = BookOut.model_validate(book).model_dump()
        return cls(**base, eyes_at=eyes, voice_at=voice, coverage=coverage, opening=opening)


class ChapterOut(Schema):
    number: int
    title: str
    first_block: int
    last_block: int
    first_word: int
    word_count: int


class BookDetailsOut(Schema):
    book: BookOut
    chapters: list[ChapterOut]
    page_starts: list[int] = Field(description="First block of each page. Empty unless PDF")
    bookmarks: BookmarksOut


class SpaceIn(Schema):
    space: Space


class BookChange(Schema):
    title: Name
    author: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]


class MarkOut(Schema):
    start: int
    end: int
    style: MarkStyle


class BlockOut(Schema):
    number: int
    kind: BlockKind
    text: str
    marks: list[MarkOut]
    level: int
    asset: str | None
    page: int | None
    first_word: int

    @classmethod
    def of(cls, block: BlockRecord) -> "BlockOut":
        content = block.content
        return cls(
            number=block.number,
            first_word=block.first_word,
            kind=content.kind,
            text=content.text,
            marks=[MarkOut.model_validate(m) for m in content.marks],
            level=content.level,
            asset=content.asset,
            page=content.page,
        )


class HighlightIn(Schema):
    span: SpanJson
    color: HighlightColor = HighlightColor.SAFFRON
    note: str = ""


class HighlightChange(Schema):
    color: HighlightColor
    note: str


class HighlightOut(Schema):
    id: UUID
    span: SpanJson
    quote: str
    color: HighlightColor
    note: str
    created_at: datetime

    @classmethod
    def of(cls, highlight: HighlightRecord) -> "HighlightOut":
        return cls.model_validate(highlight)


class PassageIn(Schema):
    span: SpanJson
    channel: Channel
    seconds: float = Field(ge=0, le=86_400)


class ReadingRecorded(Schema):
    counted: bool


class SessionOut(Schema):
    """The session being read now. `number` is null when nothing was read yet."""

    number: int | None
    minutes: int
    passages: int
    kept: list[UUID]  # the highlights that go in the next note


class UnitOut(Schema):
    """Something a reader can have summarized: a section, its chapter, or the part around it."""

    opening: int = Field(description="The number of its first section")
    title: str
    sections: int
    words: int
    read: float = Field(description="From 0 to 1, by eye or by ear")
    estimate: float = Field(description="Dollars for its summary by the writer in Settings")
    is_chapter: bool = Field(description="The one most likely meant by this chapter")


class FinishSession(Schema):
    day: date = Field(description="Today, where the reader is")


class NoteOut(Schema):
    id: UUID
    title: str
    file_name: str
    markdown: str
    created_at: datetime
    written_by: str | None = Field(description="Empty for a note made by rules on this PC")
    is_whole_chapter: bool = Field(description="About a whole chapter, not about what was read")


class ShelfName(Schema):
    name: Name


class ShelfIn(ShelfName):
    space: Space = Space.BOOKS


class ShelfOut(Schema):
    id: UUID
    name: str
    space: Space
    book_ids: list[UUID]


class PreferenceValues(Schema):
    """Every setting. A missing value means `inherit from the wider scope`."""

    layout: str | None = None
    theme: str | None = None
    font: str | None = None
    font_size: float | None = None
    line_height: float | None = None
    measure: float | None = None
    justify: bool | None = None
    voice: str | None = None
    rate: float | None = None
    follow: bool | None = None
    text: str | None = None
    listen: str | None = None


class ResolvedValues(Schema):
    layout: str
    theme: str
    font: str
    font_size: float
    line_height: float
    measure: float
    justify: bool
    voice: str
    rate: float
    follow: bool
    text: str
    listen: str


class PreferencesOut(Schema):
    values: ResolvedValues
    origins: dict[str, Scope | None]


class SearchHitOut(Schema):
    book_id: UUID
    book_title: str
    chapter_title: str
    block: int
    excerpt: str


class Health(Schema):
    status: str
    books: int


class RestoreOut(Schema):
    added: int
    already_there: int


class PackOut(Schema):
    """A voice or a translation that can be installed."""

    id: str
    kind: Literal["voice", "translation"]
    name: str
    language: str
    target: str | None
    credit: str
    size: int
    state: Literal["absent", "downloading", "preparing", "ready", "failed"]
    downloaded: int
    problem: str | None


class EngineOut(Schema):
    is_running: bool
    packs: list[PackOut]


Sentence = Annotated[str, StringConstraints(min_length=1, max_length=5_000)]


class SpeechIn(Schema):
    text: Sentence


class TranslationIn(Schema):
    target: Literal["en", "fr"]
    sentences: list[Sentence] = Field(min_length=1, max_length=200)


class TranslationOut(Schema):
    """None where nobody translated yet, which only happens without the engine."""

    sentences: list[str | None]


class DriveFileOut(Schema):
    id: str
    name: str
    folder: str
    format: BookFormat
    size: int
    changed_at: datetime

    @classmethod
    def of(cls, file: DriveFile) -> "DriveFileOut":
        return cls(
            id=file.id,
            name=file.path.name,
            folder=file.folder,
            format=file.format,
            size=file.size,
            changed_at=file.changed_at,
        )


class DriveOut(Schema):
    is_here: bool  # Google Drive for desktop is on this PC
    is_looking: bool  # more files may still appear
    files: list[DriveFileOut]
