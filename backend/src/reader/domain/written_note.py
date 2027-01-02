"""Placing a written summary inside the session note."""

import re
from collections import Counter
from collections.abc import Sequence

from reader.domain.material import Material, places
from reader.domain.session_note import describe_pages, plain
from reader.domain.summary import Summary

_TITLES = {
    "story": ("What happened", "Who and what"),
    "ideas": ("The ideas, in order", "Key terms"),
    "how_to": ("How it works", "Key terms"),
}
_WORTH_NAMING = 0.3  # of the lines cited in the section cited most


def write_summary_note(
    base: str, summary: Summary, material: Material, writer: str, doubts: Sequence[str]
) -> str:
    """The summary, then what the reader marked. The sentences chosen by rules give way to it."""
    head, *sections = re.split(r"\n\n(?=## )", base.rstrip())
    kept = [section for section in sections if section.startswith("## Highlights")]
    head = head.replace("\n---\n", f'\nwritten_by: "{writer}"\n---\n', 1)
    return "\n\n".join([head, *_sections(summary, material, doubts), *kept]) + "\n"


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
    if doubts:
        lines = [f"* {_text(doubt)}" for doubt in doubts]
        written += ["## To check in the book", "\n".join(lines)]
    return written


def _where(material: Material, source_ids: Sequence[str]) -> str:
    """Where in the book, in its order. A section cited in passing is not worth naming."""
    cited = Counter(material.stretch_of(i).chapter for i in source_ids)
    enough = max(cited.values(), default=0) * _WORTH_NAMING
    names = list(dict.fromkeys(part.chapter for part in material.stretches))
    kept = [name for name in names if cited[name] >= enough]
    pages = places(material, source_ids)
    label = plain(", ".join(kept))
    return f"*{label}, {describe_pages(pages)}*" if pages else f"*{label}*"


def _text(text: str) -> str:
    """Book text cannot become markup, and the notes of this app have no long dashes."""
    one_line = " ".join(text.split())
    one_line = re.sub(r"(?<=\d)\s*[\u2013\u2014]\s*(?=\d)", " to ", one_line)
    one_line = re.sub(r"\s*[\u2013\u2014]\s*", ", ", one_line)
    # Names of settings and commands stay readable: nothing inside backticks can become markup.
    pieces = re.split(r"(`[^`]+`)", one_line)
    return "".join(p if i % 2 else plain(p) for i, p in enumerate(pieces))
