"""What a summary is made from, cut into numbered sources a writer has to cite.

For a session, only the passages really read are here. What was skipped is counted, never shown, so
that a summary cannot tell the reader something they have not reached yet. For a whole chapter,
which the reader asked for by name, each section says how much of it was read.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cached_property


@dataclass(frozen=True)
class Source:
    id: str  # "s1", "s2"...
    text: str
    page: int | None = None


@dataclass(frozen=True)
class Stretch:
    """Part of one chapter, read without a gap."""

    chapter: str
    where: str  # "all of it", "from 40% to the end", or "not read yet" in a whole chapter
    sources: tuple[Source, ...]
    skipped_before: int = 0  # words


@dataclass(frozen=True)
class Material:
    book_title: str
    author: str
    language: str
    stretches: tuple[Stretch, ...]
    earlier: tuple[str, ...] = ()  # short reminders from earlier notes, oldest first
    whole_chapter: str = ""  # its title, when the reader asked for all of it
    place: str = ""  # where the reader is in the book

    @cached_property
    def sources(self) -> dict[str, Source]:
        return {source.id: source for part in self.stretches for source in part.sources}

    @cached_property
    def words(self) -> int:
        return sum(len(source.text.split()) for source in self.sources.values())

    @property
    def target_words(self) -> int:
        return summary_length(self.words)

    def stretch_of(self, source_id: str) -> Stretch:
        return next(p for p in self.stretches if any(s.id == source_id for s in p.sources))


def summary_length(words: int) -> int:
    """Words for the gist and the parts, which hold the content. The other fields come on top.

    Three pages get more than one page. A chapter of 25 pages gets about seven.
    """
    return round(min(3_000, 150 + words * 0.25, max(80, words * 0.6)))


def write_material(material: Material) -> str:
    """The exact text a writer receives. The reader can see it before anything is sent."""
    lines = [
        f"Book: {material.book_title}",
        f"Author: {material.author or 'unknown'}",
        f"Language of the book: {material.language}",
    ]
    if material.whole_chapter:
        lines += [
            f"Asked for: the whole chapter, {material.whole_chapter}",
            f"Where the reader is: {material.place}",
        ]
    counted = "Words in the chapter" if material.whole_chapter else "Words read"
    length = f"Write about {material.target_words} words in `gist` and `parts` together."
    lines.append(f"{counted}: {material.words}. {length}")
    if material.earlier:
        lines += ["", "<earlier_sessions>", *material.earlier, "</earlier_sessions>"]
    passages = "whole_chapter" if material.whole_chapter else "passages_read"
    lines += ["", f"<{passages}>"]
    for part in material.stretches:
        if part.skipped_before:
            lines += ["", f"[About {part.skipped_before} words were not read here.]"]
        lines += ["", f"## {part.chapter} ({part.where})", ""]
        lines += [_line(source) for source in part.sources]
    return "\n".join([*lines, f"</{passages}>"])


def _line(source: Source) -> str:
    page = f", page {source.page}" if source.page else ""
    return f"[{source.id}{page}] {source.text}"


def cut_in_parts(text: str, longest: int) -> list[str]:
    """Split between lines, for writers that cannot receive everything at once."""
    parts: list[str] = [""]
    for line in text.splitlines(keepends=True):
        if parts[-1] and len(parts[-1]) + len(line) > longest:
            parts.append("")
        parts[-1] += line
    return parts


def places(material: Material, source_ids: Sequence[str]) -> list[int]:
    return [page for i in source_ids if (page := material.sources[i].page)]
