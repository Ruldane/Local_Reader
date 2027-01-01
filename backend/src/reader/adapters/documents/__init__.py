"""Turning files into books. `parse_book` is the only entry point."""

from pathlib import Path

from reader.adapters.documents.epub import parse_epub
from reader.adapters.documents.pdf import parse_pdf
from reader.adapters.documents.plain_text import parse_plain_text
from reader.domain.books import BookFormat, ParsedBook

_PARSERS = {
    BookFormat.EPUB: parse_epub,
    BookFormat.PDF: parse_pdf,
    BookFormat.TEXT: parse_plain_text,
}


def parse_book(path: Path, book_format: BookFormat, fallback_title: str) -> ParsedBook:
    return _PARSERS[book_format](path, fallback_title)
