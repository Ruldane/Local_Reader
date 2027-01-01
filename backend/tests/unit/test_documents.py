from pathlib import Path

import books
import pytest

from reader.adapters.documents import parse_book
from reader.domain.books import Block, BlockKind, BookFormat, Mark, MarkStyle
from reader.domain.errors import UnsupportedBook


def parse(folder: Path, content: bytes, book_format: BookFormat):
    file = folder / "upload"
    file.write_bytes(content)
    return parse_book(file, book_format, "Fallback")


def test_plain_text_finds_chapters_dividers_and_details(tmp_path):
    book = parse(tmp_path, books.TEXT.encode(), BookFormat.TEXT)
    assert (book.title, book.author, book.language) == ("The Last Ferry", "A. Writer", "en")
    assert [c.title for c in book.chapters] == ["Chapter 1", "Chapter 2"]
    assert [b.kind for b in book.chapters[0].blocks] == [
        BlockKind.HEADING,
        BlockKind.PARAGRAPH,
        BlockKind.DIVIDER,
        BlockKind.PARAGRAPH,
    ]


def test_old_windows_files_keep_their_accents(tmp_path):
    book = parse(tmp_path, "Une soirée d'été".encode("cp1252"), BookFormat.TEXT)
    assert book.chapters[0].blocks[0].text == "Une soirée d'été"


def test_epub_keeps_text_and_emphasis_and_drops_scripts(tmp_path):
    book = parse(tmp_path, books.epub(), BookFormat.EPUB)
    assert (book.title, book.language) == ("Le Dernier Bac", "fr")
    assert [c.title for c in book.chapters] == ["Le soir", "La nuit"]
    evening, night = book.chapters
    assert evening.blocks[1] == Block(
        BlockKind.PARAGRAPH, "Elle a laissé la lettre.", (Mark(7, 13, MarkStyle.EMPHASIS),)
    )
    assert evening.blocks[2].kind is BlockKind.IMAGE
    assert evening.blocks[2].asset == book.cover
    assert night.blocks[1].kind is BlockKind.QUOTE
    assert "alert" not in str(book.chapters)


def test_a_protected_epub_is_refused_clearly(tmp_path):
    with pytest.raises(UnsupportedBook, match="protected"):
        parse(tmp_path, books.epub({"META-INF/rights.xml": "<rights/>"}), BookFormat.EPUB)


def test_pdf_text_knows_its_pages(tmp_path):
    pages = [["Mara read the harbor log and the", "ferry was gone."], [], ["A second page."]]
    book = parse(tmp_path, books.pdf(pages), BookFormat.PDF)
    blocks = [b for c in book.chapters for b in c.blocks]
    assert [(b.kind, b.page) for b in blocks] == [
        (BlockKind.PARAGRAPH, 1),
        (BlockKind.SCAN, 2),
        (BlockKind.PARAGRAPH, 3),
    ]
    assert blocks[0].text == "Mara read the harbor log and the ferry was gone."
    assert book.cover == "cover.png"


@pytest.mark.parametrize("book_format", [BookFormat.EPUB, BookFormat.PDF])
def test_a_broken_file_is_refused_clearly(tmp_path, book_format):
    with pytest.raises(UnsupportedBook):
        parse(tmp_path, b"not a book", book_format)
