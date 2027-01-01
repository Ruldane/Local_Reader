"""The form a writer fills in. Online models and agents get the same one."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from reader.domain.summary import Summary

Sources = Field(description="Ids of the lines that directly support this, such as s12")


class Shape(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PointShape(Shape):
    text: str
    sources: list[str] = Sources


class PartShape(Shape):
    heading: str = Field(description="Says something, rather than naming a topic")
    points: list[PointShape]


class NameShape(Shape):
    name: str
    about: str = Field(description="One sentence")
    sources: list[str] = Sources


class QuoteShape(Shape):
    text: str = Field(description="Copied exactly, in the language of the book")
    source: str


class RecallShape(Shape):
    question: str
    answer: str
    sources: list[str] = Sources


class SummaryShape(Shape):
    """A summary of what was read in one session."""

    kind: Literal["story", "ideas", "how_to"]
    gist: list[PointShape]
    parts: list[PartShape]
    names: list[NameShape]
    quotes: list[QuoteShape]
    open_questions: list[PointShape]
    recall: list[RecallShape]
    leaves_off: PointShape

    def to_domain(self) -> Summary:
        return _SUMMARY.validate_python(self.model_dump())


class TranslatedShape(Shape):
    number: int
    text: str


class TranslationShape(Shape):
    sentences: list[TranslatedShape]

    def by_number(self) -> dict[int, str]:
        return {item.number: item.text for item in self.sentences}


_SUMMARY = TypeAdapter(Summary)
