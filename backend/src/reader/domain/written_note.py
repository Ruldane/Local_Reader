"""Placing a written summary inside the session note."""

import re
from collections.abc import Sequence

from reader.domain.material import Material, places
from reader.domain.session_note import describe_pages, plain
from reader.domain.summary import Summary
from reader.domain.whole_chapter import say_share

_TITLES = {
    "story": ("What happened", "Who and what"),
    "ideas": ("The ideas, in order", "Key terms"),
    "how_to": ("How it works", "Key terms"),
}


def write_summary_note(
    base: str, summary: Summary, material: Material, writer: str, doubts: Sequence[str]
) -> str:
    """Keep the facts of the note made by rules. Put the summary where its extracts were."""
    head, *sections = re.split(r"\n\n(?=## )", base.rstrip())
    kept = [section for section in sections if not section.startswith("## Key sentences")]
    head = head.replace("\n---\n", f'\nwritten_by: "{writer}"\n---\n', 1)
    about = (
        "the text of this chapter"
        if material.whole_chapter
        else "the passages read in this session"
    )
    footer = (
        f"Written by {writer} from {about} and nothing else. "
        "Quotes and sources were checked by Local Reader. It can still be wrong."
    )
    return "\n\n".join([head, *_sections(summary, material, doubts), *kept, footer]) + "\n"


def _sections(summary: Summary, material: Material, doubts: Sequence[str]) -> list[str]:
    body, names = _TITLES[summary.kind]
    written = ["## In short", " ".join(_text(point.text) for point in summary.gist), f"## {body}"]
    for part in summary.parts:
        where = _where(material, [source for point in part.points for source in point.sources])
        points = "\n".join(f"* {_text(point.text)}" for point in part.points)
        written += [f"### {_text(part.heading)}", f"{where}\n\n{points}"]
    if summary.names:
        lines = [f"* **{_text(item.name)}.** {_text(item.about)}" for item in summary.names]
        written += [f"## {names}", "\n".join(lines)]
    for quote in summary.quotes:
        if quote is summary.quotes[0]:
            written.append("## Worth keeping word for word")
        written.append(f"> {plain(quote.text)}\n>\n> {_where(material, [quote.source])}")
    if summary.open_questions:
        lines = [f"* {_text(point.text)}" for point in summary.open_questions]
        written += ["## Still open", "\n".join(lines)]
    if summary.recall:
        # Obsidian folds these, so that the answer stays hidden until asked for.
        cards = [
            f"> [!question]- {_text(item.question)}\n> {_text(item.answer)}"
            for item in summary.recall
        ]
        written += ["## Check yourself", *cards]
    ending = "Where the chapter ends" if material.whole_chapter else "Where this reading stops"
    written += [f"## {ending}", _text(summary.leaves_off.text)]
    if doubts:
        lines = [f"* {_text(doubt)}" for doubt in doubts]
        written += ["## To check in the book", "\n".join(lines)]
    return written


def _where(material: Material, source_ids: Sequence[str]) -> str:
    chapters = list(dict.fromkeys(material.stretch_of(i).chapter for i in source_ids))
    pages = places(material, source_ids)
    label = plain(", ".join(chapters))
    if material.whole_chapter and all(
        material.stretch_of(i).where == say_share(0) for i in source_ids
    ):
        label += ", not read yet"
    return f"*{label}, {describe_pages(pages)}*" if pages else f"*{label}*"


def _text(text: str) -> str:
    """Book text cannot become markup, and the notes of this app have no long dashes."""
    one_line = " ".join(text.split())
    one_line = re.sub(r"(?<=\d)\s*[\u2013\u2014]\s*(?=\d)", " to ", one_line)
    one_line = re.sub(r"\s*[\u2013\u2014]\s*", ", ", one_line)
    # Names of settings and commands stay readable: nothing inside backticks can become markup.
    pieces = re.split(r"(`[^`]+`)", one_line)
    return "".join(p if i % 2 else plain(p) for i, p in enumerate(pieces))
