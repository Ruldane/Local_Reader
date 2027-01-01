"""What was read in a session, cut into numbered sources a writer has to cite.

Only the passages really read are here. What was skipped is counted, never shown, so that a
summary cannot tell the reader something they have not reached yet.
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
    where: str  # "all of it", "from 40% to the end"
    sources: tuple[Source, ...]
    skipped_before: int = 0  # words


@dataclass(frozen=True)
class Material:
    book_title: str
    author: str
    language: str
    stretches: tuple[Stretch, ...]
    earlier: tuple[str, ...] = ()  # short reminders from earlier notes, oldest first

    @cached_property
    def sources(self) -> dict[str, Source]:
        return {source.id: source for part in self.stretches for source in part.sources}

    @cached_property
    def words(self) -> int:
        return sum(len(source.text.split()) for source in self.sources.values())

    @property
    def target_words(self) -> int:
        """A good length for the summary: room for details, and never longer than the reading."""
        return round(min(1_000, 100 + self.words * 0.15, max(80, self.words * 0.6)))

    def stretch_of(self, source_id: str) -> Stretch:
        return next(p for p in self.stretches if any(s.id == source_id for s in p.sources))


def write_material(material: Material) -> str:
    """The exact text a writer receives. The reader can see it before anything is sent."""
    lines = [
        f"Book: {material.book_title}",
        f"Author: {material.author or 'unknown'}",
        f"Language of the book: {material.language}",
        f"Words read: {material.words}. Aim for about {material.target_words} words in all.",
    ]
    if material.earlier:
        lines += ["", "<earlier_sessions>", *material.earlier, "</earlier_sessions>"]
    lines += ["", "<passages_read>"]
    for part in material.stretches:
        if part.skipped_before:
            lines += ["", f"[About {part.skipped_before} words were not read here.]"]
        lines += ["", f"## {part.chapter} ({part.where})", ""]
        lines += [_line(source) for source in part.sources]
    return "\n".join([*lines, "</passages_read>"])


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
