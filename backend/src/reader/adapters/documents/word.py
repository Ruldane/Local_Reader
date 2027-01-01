"""Word files (.docx). The text, its headings, emphasis and images. Never macros."""

import zipfile
from collections.abc import Iterator
from pathlib import Path
from posixpath import join, normpath
from xml.etree.ElementTree import Element

from reader.adapters.documents.archive import BookArchive
from reader.adapters.documents.images import ImageShelf
from reader.adapters.documents.word_styles import Style, W, is_on, read_styles, value_of
from reader.domain.books import Block, BlockKind, Mark, MarkStyle, ParsedBook
from reader.domain.chapters import split_chapters
from reader.domain.errors import UnsupportedBook
from reader.domain.headings import chapter_starts, lone_title
from reader.domain.language import guess_language, primary_language

_DC = "{http://purl.org/dc/elements/1.1/}"
_DRAWING = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_LINKS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
_DELETED = {f"{W}del", f"{W}moveFrom", _FALLBACK}  # a fallback repeats the text before it


def parse_word(path: Path, fallback_title: str) -> ParsedBook:
    try:
        with zipfile.ZipFile(path) as file:
            return _Document(BookArchive(file, "Word file")).read(fallback_title)
    except zipfile.BadZipFile as error:
        raise UnsupportedBook(
            "This file is not a valid Word file, or it is locked with a password."
        ) from error


class _Document:
    def __init__(self, archive: BookArchive) -> None:
        self._archive = archive
        self._images = ImageShelf()
        self._styles = read_styles(archive)
        self._files = self._linked_files()

    def read(self, fallback_title: str) -> ParsedBook:
        body = self._archive.read_xml("word/document.xml").find(f"{W}body")
        blocks = list(self._blocks(body)) if body is not None else []
        if not any(block.text for block in blocks):
            raise UnsupportedBook("This Word file contains no readable text.")
        about = self._about()
        language = about.get("language", "")
        sample = " ".join(block.text for block in blocks[:200])
        return ParsedBook(
            title=lone_title(blocks) or about.get("title") or fallback_title,
            author=about.get("creator", ""),
            language=primary_language(language) if language else guess_language(sample),
            chapters=tuple(split_chapters(blocks, chapter_starts(blocks))),
            assets=tuple(self._images.assets.values()),
        )

    def _blocks(self, parent: Element) -> Iterator[Block]:
        for child in parent:
            if child.tag in _DELETED:
                continue
            if child.tag == f"{W}p":
                yield from self._paragraph(child)
            elif child.tag == f"{W}tr":
                cells = (self._blocks(cell) for cell in child.iter(f"{W}tc"))
                row = "  ".join(" ".join(b.text for b in cell if b.text) for cell in cells)
                if row.strip():
                    yield Block(BlockKind.PARAGRAPH, row.strip())
            else:
                yield from self._blocks(child)

    def _paragraph(self, paragraph: Element) -> Iterator[Block]:
        line = _Line()
        for part in paragraph:
            line.add(part)
        style = self._style(paragraph)
        text, marks = line.finish(is_heading=style.level > 0)
        if text:
            yield Block(style.kind, text, marks, style.level)
        for picture in line.pictures:
            if name := self._image(picture):
                yield Block(BlockKind.IMAGE, asset=name)
        for box in line.boxes:
            yield from self._blocks(box)

    def _style(self, paragraph: Element) -> Style:
        about = paragraph.find(f"{W}pPr")
        style = self._styles.get(value_of(about, "pStyle"), Style())
        is_listed = about is not None and about.find(f"{W}numPr") is not None
        if is_listed and style.kind is BlockKind.PARAGRAPH:
            return Style(BlockKind.ITEM)
        return style

    def _image(self, link: str) -> str | None:
        name = self._files.get(link, "")
        return self._images.keep(self._archive.read(name)) if name in self._archive else None

    def _linked_files(self) -> dict[str, str]:
        """Files inside the archive only. An address on the internet is never opened."""
        name = "word/_rels/document.xml.rels"
        if name not in self._archive:
            return {}
        return {
            link.get("Id", ""): normpath(join("word", link.get("Target", ""))).lstrip("/")
            for link in self._archive.read_xml(name)
            if link.get("TargetMode") != "External"
        }

    def _about(self) -> dict[str, str]:
        if "docProps/core.xml" not in self._archive:
            return {}
        properties = self._archive.read_xml("docProps/core.xml")
        return {
            name: (properties.findtext(f"{_DC}{name}") or "").strip()
            for name in ("title", "creator", "language")
        }


class _Line:
    """The runs of one paragraph, put end to end."""

    def __init__(self) -> None:
        self.pictures: list[str] = []
        self.boxes: list[Element] = []
        self._text = ""
        self._marks: list[Mark] = []

    def add(self, part: Element) -> None:
        if part.tag in _DELETED:
            return
        if part.tag == f"{W}txbxContent":
            self.boxes.append(part)
            return
        start = len(self._text)
        if part.tag == f"{W}t":
            self._text += part.text or ""
        elif part.tag == f"{W}tab":
            self._text += " "
        elif part.tag in {f"{W}br", f"{W}cr"}:
            self._text += "\n"
        elif part.tag == f"{W}noBreakHyphen":
            self._text += "-"
        elif part.tag == f"{_DRAWING}blip":
            self.pictures.append(part.get(f"{_LINKS}embed", ""))
        for child in part:
            if child.tag not in {f"{W}pPr", f"{W}rPr"}:
                self.add(child)
        if part.tag == f"{W}r" and len(self._text) > start:
            self._style(part.find(f"{W}rPr"), start)

    def _style(self, look: Element | None, start: int) -> None:
        for tag, style in (("b", MarkStyle.STRONG), ("i", MarkStyle.EMPHASIS)):
            if is_on(look, tag):
                self._mark(start, style)

    def _mark(self, start: int, style: MarkStyle) -> None:
        """Word cuts a bold sentence into many runs. They become one mark again."""
        for index, mark in enumerate(self._marks):
            if mark.style is style and mark.end == start:
                self._marks[index] = Mark(mark.start, len(self._text), style)
                return
        self._marks.append(Mark(start, len(self._text), style))

    def finish(self, *, is_heading: bool) -> tuple[str, tuple[Mark, ...]]:
        text = self._text.rstrip()
        skipped = len(text) - len(text.lstrip())
        if is_heading:
            return " ".join(text.split()), ()
        marks = (
            Mark(max(0, m.start - skipped), min(m.end, len(text)) - skipped, m.style)
            for m in self._marks
        )
        return text.lstrip(), tuple(m for m in marks if m.start < m.end)
