"""HTML files, such as a page saved from the browser."""

import dataclasses
import re
from html.parser import HTMLParser
from pathlib import Path

from reader.adapters.documents.decoding import decode_text
from reader.adapters.documents.images import ImageShelf
from reader.adapters.documents.markup import parse_markup
from reader.domain.books import Block, BlockKind, ParsedBook
from reader.domain.chapters import split_chapters
from reader.domain.errors import UnsupportedBook
from reader.domain.headings import chapter_starts, lone_title
from reader.domain.language import guess_language, primary_language

# The menus, buttons and side columns around an article. Nobody wants them read aloud.
_AROUND_THE_TEXT = {"nav", "footer", "aside", "form", "button", "select", "iframe", "dialog"}
_CHARSET = re.compile(rb"<meta[^>]{0,200}charset=[\"']?([\w-]{1,40})", re.IGNORECASE)


def parse_web_page(path: Path, fallback_title: str) -> ParsedBook:
    content = path.read_bytes()
    charset = _CHARSET.search(content[:4_000])
    page = decode_text(content, charset[1].decode("ascii") if charset else None)
    about = _About()
    about.feed(page)
    return book_from_markup(
        page,
        title=" ".join(about.title.split()),
        author=about.author,
        language=about.language,
        fallback_title=fallback_title,
    )


def book_from_markup(
    markup: str, *, title: str, author: str, language: str, fallback_title: str
) -> ParsedBook:
    """A book from one piece of HTML, cut into chapters at its headings."""
    images = ImageShelf()
    found = parse_markup(markup, _AROUND_THE_TEXT).blocks
    blocks = [kept for block in found if (kept := _with_image(block, images))]
    if not any(block.text for block in blocks):
        raise UnsupportedBook("This file contains no readable text.")
    sample = " ".join(block.text for block in blocks[:200])
    return ParsedBook(
        title=title or lone_title(blocks) or fallback_title,
        author=author,
        language=primary_language(language) if language else guess_language(sample),
        chapters=tuple(split_chapters(blocks, chapter_starts(blocks))),
        assets=tuple(images.assets.values()),
    )


def _with_image(block: Block, images: ImageShelf) -> Block | None:
    """Only images inside the file are kept. The others are named, and never fetched."""
    if block.kind is not BlockKind.IMAGE:
        return block
    if name := images.keep_inline(block.asset or ""):
        return dataclasses.replace(block, asset=name)
    return Block(BlockKind.PARAGRAPH, f"[Image: {block.text}]") if block.text else None


class _About(HTMLParser):
    """What a page says about itself: title, author and language."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = self.author = self.language = ""
        self._is_in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {name: value or "" for name, value in attrs}
        if tag == "html":
            self.language = values.get("lang", "")
        elif tag == "meta" and values.get("name", "").lower() == "author":
            self.author = values.get("content", "").strip()
        self._is_in_title = tag == "title" and not self.title

    def handle_endtag(self, tag: str) -> None:
        self._is_in_title = False

    def handle_data(self, data: str) -> None:
        if self._is_in_title:
            self.title += data
