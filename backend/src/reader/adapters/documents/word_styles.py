"""What the named styles of a Word file mean: heading, quote, list or plain text."""

import re
from dataclasses import dataclass
from xml.etree.ElementTree import Element

from reader.adapters.documents.archive import BookArchive
from reader.domain.books import BlockKind

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
# Word keeps these names in English inside the file, whatever language it shows.
_HEADING = re.compile(r"heading ([1-9])")
_OFF = {"0", "false", "off"}


@dataclass(frozen=True)
class Style:
    kind: BlockKind = BlockKind.PARAGRAPH
    level: int = 0


def read_styles(archive: BookArchive) -> dict[str, Style]:
    if "word/styles.xml" not in archive:
        return {}
    found = {s.get(f"{W}styleId", ""): s for s in archive.read_xml("word/styles.xml")}
    return {name: _meaning(name, found) for name in found if name}


def _meaning(name: str, found: dict[str, Element]) -> Style:
    """A style made by the writer takes its meaning from the one it is based on."""
    seen: set[str] = set()
    while name in found and name not in seen:
        seen.add(name)
        style = found[name]
        label = value_of(style, "name").lower()
        if heading := _HEADING.fullmatch(label):
            return Style(BlockKind.HEADING, min(int(heading[1]) + 1, 6))
        if label == "title":
            return Style(BlockKind.HEADING, 1)
        if label in {"quote", "intense quote"}:
            return Style(BlockKind.QUOTE)
        if label.startswith("list "):
            return Style(BlockKind.ITEM)
        name = value_of(style, "basedOn")
    return Style()


def value_of(parent: Element | None, tag: str) -> str:
    child = parent.find(f"{W}{tag}") if parent is not None else None
    return child.get(f"{W}val", "") if child is not None else ""


def is_on(parent: Element | None, tag: str) -> bool:
    child = parent.find(f"{W}{tag}") if parent is not None else None
    return child is not None and child.get(f"{W}val", "1") not in _OFF
