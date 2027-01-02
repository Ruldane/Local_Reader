"""Writing a reading session as an English Markdown note, ready for Obsidian."""

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class CoveredSection:
    chapter: str
    where: str  # for example "pages 12 to 19" or "0% to 40%"
    key_sentences: tuple[str, ...]


@dataclass(frozen=True)
class KeptPassage:
    chapter: str
    quote: str
    note: str


@dataclass(frozen=True)
class NoteContent:
    book_title: str
    author: str
    language: str
    session_number: int
    day: date
    minutes: int
    sections: Sequence[CoveredSection]
    highlights: Sequence[KeptPassage]
    resume_at: str
    whole_chapter: str = ""  # its title, when the note is about all of it
    is_translated: bool = False  # the key sentences are in English, whatever the book is in


def describe_pages(pages: Iterable[int]) -> str:
    """`[10, 11, 12, 18]` is `pages 10 to 12, 18`: the pages between were not read."""
    runs: list[tuple[int, int]] = []
    for page in sorted(set(pages)):
        if runs and page == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], page)
        else:
            runs.append((page, page))
    label = "page" if len(runs) == 1 and runs[0][0] == runs[0][1] else "pages"
    return f"{label} " + ", ".join(str(a) if a == b else f"{a} to {b}" for a, b in runs)


def note_title(content: NoteContent) -> str:
    if content.whole_chapter:
        return f"{content.book_title}: {content.whole_chapter}"
    return f"{content.book_title}, reading session {content.session_number}"


def note_file_name(content: NoteContent) -> str:
    name = f"{content.day.isoformat()} {_safe(content.book_title) or 'Book'}"
    if chapter := _safe(content.whole_chapter):
        name += f" {chapter}"
    return f"{name} session {content.session_number}.md"


def _safe(title: str) -> str:
    return " ".join(re.sub(r'[\\/:*?"<>|#^\[\]]+', " ", title).split())[:80]


def write_note(content: NoteContent) -> str:
    parts = [_front_matter(content), f"# {plain(note_title(content))}"]
    if content.sections:  # a note can also hold nothing but chosen passages
        parts += [_covered(content), _key_sentences(content)]
    if content.highlights:
        parts.append(_highlights(content))
    parts.append(f"## Where to resume\n\n{plain(content.resume_at)}")
    return "\n\n".join(parts) + "\n"


def _front_matter(content: NoteContent) -> str:
    fields = {
        "title": note_title(content),
        "book": content.book_title,
        "author": content.author,
        "date": content.day.isoformat(),
        "session": content.session_number,
        "reading_time_minutes": content.minutes,
        "language": "English",
        "tags": ["reading", "session"],
    }
    # JSON scalars and lists are valid YAML, and quoting them stops a title from breaking it.
    lines = [f"{name}: {json.dumps(value, ensure_ascii=False)}" for name, value in fields.items()]
    return "\n".join(["---", *lines, "---"])


def _covered(content: NoteContent) -> str:
    lines = [f"* **{plain(s.chapter)}**, {s.where}" for s in content.sections]
    title = "## What this note covers" if content.whole_chapter else "## What was read"
    return f"{title}\n\n" + "\n".join(lines)


def _key_sentences(content: NoteContent) -> str:
    title = "## Key sentences"
    if content.language != "en" and not content.is_translated:
        return (
            f"{title}\n\nNot included. Notes are written in English, this book is not, "
            "and its translation is not installed."
        )
    blocks = [
        f"### {plain(s.chapter)}\n\n" + "\n".join(f"* {plain(k)}" for k in s.key_sentences)
        for s in content.sections
        if s.key_sentences
    ]
    if not blocks:
        return f"{title}\n\nThe passages read were too short to extract any."
    intro = "Taken word for word from the book, chosen by word frequency. No AI was used."
    if content.is_translated:
        intro = (
            "Chosen by word frequency, then translated on this PC by a small translation model. "
            "It can be wrong: check the book before quoting."
        )
    return "\n\n".join([title, intro, *blocks])


def _highlights(content: NoteContent) -> str:
    lines = []
    for kept in content.highlights:
        quote = "\n".join(f"> {plain(line)}" for line in kept.quote.splitlines() if line.strip())
        lines.append(f"{quote}\n>\n> {plain(kept.chapter)}")
        if kept.note:
            lines.append(f"**My note.** {plain(kept.note)}")
    return "## Highlights\n\n" + "\n\n".join(lines)


def plain(text: str) -> str:
    """Keep book text from turning into markup, links or HTML inside the note."""
    return re.sub(r"([\\`*_\[\]<>#|])", r"\\\1", text)
