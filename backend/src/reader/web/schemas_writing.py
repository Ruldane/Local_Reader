"""JSON shapes for summaries and translations made by someone else than this PC."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from reader.domain.requests import RequestState
from reader.domain.writers import Service
from reader.web.schemas import Schema, Sentence


class WriterOut(Schema):
    id: str
    name: str
    service: Service
    is_ready: bool = Field(description="Its key is there, or its agent was found on this PC")
    summary_price: float = Field(description="Dollars for about 20 pages read, estimated")
    translation_price: float = Field(description="Dollars for a million characters, estimated")


class OptionsIn(Schema):
    translate_with: str
    summarize_with: str


class OptionsOut(OptionsIn):
    writers: list[WriterOut]
    helper_is_running: bool


class MaterialOut(Schema):
    """Exactly what a writer would receive for this note."""

    text: str
    guide: str
    words: int
    estimate: float


class ChapterTranslationIn(Schema):
    target: Literal["en", "fr"]
    sentences: list[Sentence] = Field(min_length=1, max_length=20_000)


class RequestOut(Schema):
    id: UUID
    note_id: UUID | None
    chapter: int | None
    target: str | None
    writer: str
    state: RequestState
    problem: str | None
    cost: float | None


class HelperIn(Schema):
    agents: list[Annotated[str, Field(max_length=40)]] = Field(max_length=10)
    has_just_started: bool = False


class HelperTask(Schema):
    request_id: UUID
    agent: str


class HelperReport(Schema):
    problem: str = Field(max_length=500)
