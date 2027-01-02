"""A written summary, and the checks it must pass before the reader sees it.

Every sentence names the sources it comes from. That makes invention visible: a citation that
does not exist, a quote that is not in the book, a number or a name nobody read.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum
from typing import Literal

from reader.domain.material import Material


@dataclass(frozen=True)
class Point:
    text: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class Part:
    heading: str
    points: tuple[Point, ...]


@dataclass(frozen=True)
class Name:
    name: str
    about: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class Quote:
    text: str
    source: str


@dataclass(frozen=True)
class Recall:
    question: str
    answer: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class Summary:
    kind: Literal["story", "ideas", "how_to"]
    gist: tuple[Point, ...]
    parts: tuple[Part, ...]
    names: tuple[Name, ...]
    quotes: tuple[Quote, ...]
    open_questions: tuple[Point, ...]
    recall: tuple[Recall, ...]
    leaves_off: Point

    def claims(self) -> Iterator[Point]:
        """Everything that states something about the book."""
        yield from self.gist
        for part in self.parts:
            yield from part.points
        for name in self.names:
            yield Point(f"{name.name}: {name.about}", name.sources)
        yield from self.open_questions
        for item in self.recall:
            yield Point(f"{item.question} {item.answer}", item.sources)
        yield self.leaves_off


class Weight(Enum):
    BLOCKING = "blocking"  # never shown to the reader
    DOUBT = "doubt"  # shown, and told
    STYLE = "style"  # asked of the writer once, then let go


@dataclass(frozen=True)
class Problem:
    weight: Weight
    text: str


_LONG_STRETCH = 150  # words
_TOO_LONG = 1.6
_TOO_SHORT = 0.75
_WORTH_COUNTING = 150  # words asked for. Below, a few sentences are enough


def check_summary(summary: Summary, material: Material) -> list[Problem]:
    blocking = [Problem(Weight.BLOCKING, text) for text in _broken(summary, material)]
    if blocking:
        return blocking
    return [
        *(Problem(Weight.DOUBT, text) for text in _doubts(summary, material)),
        *(Problem(Weight.STYLE, text) for text in _style(summary, material)),
    ]


def _broken(summary: Summary, material: Material) -> Iterator[str]:
    if not summary.gist or not any(part.points for part in summary.parts):
        yield "The summary is empty. It needs a gist and at least one part with points."
    for claim in summary.claims():
        unknown = [source for source in claim.sources if source not in material.sources]
        if unknown:
            yield f"{_short(claim.text)} cites {', '.join(unknown)}, which was not read."
        if not claim.sources:
            yield f"{_short(claim.text)} cites no source."
    for quote in summary.quotes:
        source = material.sources.get(quote.source)
        if source is None:
            yield f"The quote {_short(quote.text)} cites {quote.source}, which was not read."
        elif _normal(quote.text) not in _normal(source.text):
            yield f"The quote {_short(quote.text)} is not word for word in {quote.source}."


def _doubts(summary: Summary, material: Material) -> Iterator[str]:
    known = _known_words(material)
    for claim in summary.claims():
        cited = " ".join(material.sources[source].text for source in claim.sources)
        missing = _numbers(claim.text) - _numbers(cited)
        if missing:
            numbers = ", ".join(sorted(missing))
            yield f"{_short(claim.text)} says {numbers}, which its sources do not."
        # Names change from one language to another, so this only works inside one.
        strangers = _names(claim.text) - known if material.language == "en" else set()
        if strangers:
            names = ", ".join(sorted(strangers))
            yield f"{_short(claim.text)} names {names}, absent from what was read."
    cited_ids = {source for claim in summary.claims() for source in claim.sources}
    for stretch in material.stretches:
        words = sum(len(source.text.split()) for source in stretch.sources)
        if words >= _LONG_STRETCH and not cited_ids & {source.id for source in stretch.sources}:
            yield f"Nothing is said about {stretch.chapter} ({stretch.where})."


def _style(summary: Summary, material: Material) -> Iterator[str]:
    told = [*summary.gist, *(point for part in summary.parts for point in part.points)]
    words = sum(len(point.text.split()) for point in told)
    asked = material.target_words
    length = f"`gist` and `parts` have {words} words for a target of {asked}."
    if words > asked * _TOO_LONG:
        yield f"{length} Keep what matters."
    if asked >= _WORTH_COUNTING and words < asked * _TOO_SHORT:
        yield (
            f"{length} Go back to the passages: give each main idea its reason, its example, "
            "its number or its limit, in full sentences."
        )


def _known_words(material: Material) -> set[str]:
    texts = [source.text for source in material.sources.values()]
    texts += [part.chapter for part in material.stretches]
    texts += [material.book_title, material.author, *material.earlier]
    return {word.lower() for text in texts for word in re.findall(r"[^\W\d_]+", text)}


def _names(text: str) -> set[str]:
    """Capitalized words that do not start a sentence."""
    inside = re.findall(r"(?<=[\w,;)] )([A-Z][^\W\d_]{2,})", text)
    return {word.lower() for word in inside}


def _numbers(text: str) -> set[str]:
    """`1,200` and `1 200` are the same number."""
    found = re.findall(r"\d+(?:[.,\u00a0\u202f ]\d{3})*(?:[.,:]\d+)?", text)
    return {re.sub(r"\D", "", number) for number in found}


def _normal(text: str) -> str:
    plain = text.translate(str.maketrans("\u2018\u2019\u201c\u201d\u00a0", "''\"\" "))
    return " ".join(plain.split()).strip("\"' ").lower()


def _short(text: str) -> str:
    words = text.split()
    return f'"{" ".join(words[:12])}{"..." if len(words) > 12 else ""}"'
