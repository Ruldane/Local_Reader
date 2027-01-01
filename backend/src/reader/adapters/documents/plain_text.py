"""Plain text files: blank lines separate paragraphs, short titled lines open chapters."""

import re
from pathlib import Path

from reader.domain.books import Block, BlockKind, ParsedBook
from reader.domain.chapters import split_chapters
from reader.domain.errors import UnsupportedBook
from reader.domain.language import guess_language, primary_language

_CHAPTER_LINE = re.compile(
    r"^(?:(?:chapter|part|book|chapitre|partie|livre|kapitel|teil|capítulo|capitolo)\s+\S.{0,80}"
    r"|[IVXLC]{1,7}\.?|prologue|epilogue|épilogue|preface|préface|introduction)$",
    re.IGNORECASE,
)
_DIVIDER_LINE = re.compile(r"^[\s*_~#•-]{3,}$|^\*$")
_HEADER_FIELD = re.compile(r"^(Title|Author|Language):\s*(.+)$", re.MULTILINE)
_HEADER_LENGTH = 2_000
_LANGUAGE_NAMES = {"english": "en", "french": "fr", "german": "de", "spanish": "es"}


def parse_plain_text(path: Path, fallback_title: str) -> ParsedBook:
    text = _decode(path.read_bytes()).replace("\r\n", "\n").replace("\r", "\n")
    fields, body = _take_header(text)
    blocks = [_to_block(chunk) for chunk in re.split(r"\n\s*\n", body) if chunk.strip()]
    if not blocks:
        raise UnsupportedBook("This file contains no text.")

    starts = [(i, b.text) for i, b in enumerate(blocks) if b.kind is BlockKind.HEADING]
    declared = fields.get("Language", "")
    language = _LANGUAGE_NAMES.get(declared.lower()) or (
        primary_language(declared) if declared else guess_language(body[:20_000])
    )
    return ParsedBook(
        title=fields.get("Title", fallback_title),
        author=fields.get("Author", ""),
        language=language,
        chapters=tuple(split_chapters(blocks, starts)),
    )


def _decode(content: bytes) -> str:
    if b"\x00" in content[:1_000] and not content.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise UnsupportedBook("This does not look like a text file.")
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return content.decode("utf-16", errors="replace").replace("\x00", "")
    try:
        return content.decode("utf-8-sig").replace("\x00", "")
    except UnicodeDecodeError:
        return content.decode("cp1252", errors="replace").replace("\x00", "")


def _take_header(text: str) -> tuple[dict[str, str], str]:
    """Read `Title:`, `Author:` and `Language:` lines, and drop them when they open the file."""
    fields = {name: value.strip() for name, value in _HEADER_FIELD.findall(text[:_HEADER_LENGTH])}
    lines = text.lstrip("\n").split("\n")
    while lines and _HEADER_FIELD.match(lines[0]):
        lines.pop(0)
    return fields, "\n".join(lines)


def _to_block(chunk: str) -> Block:
    text = " ".join(chunk.split())
    if _DIVIDER_LINE.match(text):
        return Block(BlockKind.DIVIDER)
    if _CHAPTER_LINE.match(text):
        return Block(BlockKind.HEADING, text, level=1)
    return Block(BlockKind.PARAGRAPH, text)
