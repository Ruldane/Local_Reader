"""PDF files to books. Text comes from the text layer; the original pages stay available."""

import io
import re
from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as raw

from reader.domain.books import Asset, Block, BlockKind, ParsedBook
from reader.domain.chapters import split_chapters
from reader.domain.errors import UnsupportedBook
from reader.domain.headings import chapter_starts, find_title, gather_short_parts, lone_title
from reader.domain.language import guess_language
from reader.domain.page_text import Line, measure_print, read_page, remove_running_lines

_PAGES_PER_PART = 20
_LONGEST_CHAPTER = 60  # pages. Beyond, the large print was probably not chapter titles
# PDFium marks a word cut by a line break with one of these.
_CUT_WORD = "\ufffe\x02"
_MADE_BY_WORD = re.compile(r"^Microsoft Word - |\.docx?$")
_COVER_NAME = "cover.png"
_COVER_WIDTH = 600


def parse_pdf(path: Path, fallback_title: str) -> ParsedBook:
    try:
        document = pdfium.PdfDocument(path)
    except pdfium.PdfiumError as error:
        reason = "is protected by a password" if "password" in str(error).lower() else "is damaged"
        raise UnsupportedBook(f"This PDF {reason}, so Local Reader cannot open it.") from error
    with document:
        return _read_book(document, fallback_title)


def _read_book(document: pdfium.PdfDocument, fallback_title: str) -> ParsedBook:
    pages = remove_running_lines([_page_lines(document, i) for i in range(len(document))])
    setting = measure_print(pages)
    blocks: list[Block] = []
    page_starts: list[int] = []
    for number, lines in enumerate(pages, start=1):
        page_starts.append(len(blocks))
        blocks.extend(read_page(lines, setting, number))
        if not lines:
            blocks.append(Block(BlockKind.SCAN, page=number))

    metadata = document.get_metadata_dict()
    return ParsedBook(
        title=_MADE_BY_WORD.sub("", metadata.get("Title", "")).strip()
        or lone_title(blocks)
        or fallback_title,
        author=metadata.get("Author", "").strip(),
        language=guess_language(" ".join(b.text for b in blocks[:200])),
        chapters=tuple(split_chapters(blocks, _chapter_starts(document, blocks, page_starts))),
        assets=(Asset(_COVER_NAME, _render_cover(document)),),
        cover=_COVER_NAME,
    )


def _page_lines(document: pdfium.PdfDocument, index: int) -> list[Line]:
    page = document[index]
    text_page = page.get_textpage()
    try:
        return list(_lines(text_page))
    finally:
        text_page.close()
        page.close()


def _lines(text_page: pdfium.PdfTextPage) -> Iterator[Line]:
    text = ""
    measured: int | None = None  # the first letter, because a bullet can have another size
    for index in range(text_page.count_chars()):
        character = chr(raw.FPDFText_GetUnicode(text_page, index))
        if character in "\r\n" or character in _CUT_WORD:
            yield _to_line(text_page, text + "-" * (character in _CUT_WORD), measured)
            text, measured = "", None
        elif character != "\x00":
            text += character
            if measured is None and character.isalnum():
                measured = index
    yield _to_line(text_page, text, measured)


def _to_line(text_page: pdfium.PdfTextPage, text: str, measured: int | None) -> Line:
    whole = text.encode("utf-16", "surrogatepass").decode("utf-16", "replace").strip()
    if measured is None:
        return Line(whole)
    _, bottom, _, top = text_page.get_charbox(measured, loose=True)
    return Line(whole, top, top - bottom)


def _chapter_starts(
    document: pdfium.PdfDocument, blocks: list[Block], page_starts: list[int]
) -> list[tuple[int, str]]:
    outline = [
        (find_title(blocks, title, page_starts[page]), title) for page, title in _outline(document)
    ]
    if outline:
        return gather_short_parts(blocks, sorted(outline))
    titles = chapter_starts(blocks)
    pages = [blocks[start].page or 1 for start, _ in titles]
    lengths = [b - a for a, b in pairwise([1, *pages, len(page_starts)])]
    if len(titles) > 1 and max(lengths) <= _LONGEST_CHAPTER:
        return titles
    return [
        (start, f"Pages {number} to {min(number + _PAGES_PER_PART - 1, len(page_starts))}")
        for number, start in enumerate(page_starts, start=1)
        if (number - 1) % _PAGES_PER_PART == 0
    ]


def _outline(document: pdfium.PdfDocument) -> Iterator[tuple[int, str]]:
    for bookmark in document.get_toc(max_depth=2):
        destination = bookmark.get_dest()
        page = destination.get_index() if destination else None
        if page is not None and 0 <= page < len(document):
            yield page, bookmark.get_title()


def _render_cover(document: pdfium.PdfDocument) -> bytes:
    page = document[0]
    try:
        image = page.render(scale=_COVER_WIDTH / page.get_width()).to_pil()
        content = io.BytesIO()
        image.save(content, format="PNG", optimize=True)
        return content.getvalue()
    finally:
        page.close()
