"""Books, their chapters and their text."""

import sqlite3
from collections.abc import Sequence
from uuid import UUID

from reader.adapters.sqlite.rows import NOW, DictRow, to_json
from reader.domain.anchors import Anchor, Span
from reader.domain.books import (
    Block,
    BlockKind,
    BookFormat,
    Mark,
    MarkStyle,
    ParsedBook,
    count_words,
)
from reader.domain.errors import NotFound
from reader.domain.library import BlockRecord, BookRecord, ChapterRecord, Space

_COLUMNS = (
    "id, title, author, language, format, word_count, block_count, cover, imported_at, opened_at, "
    "space"
)


class BookStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def all(self) -> list[BookRecord]:
        rows = self._db.execute(
            f"""SELECT {_COLUMNS} FROM books
                ORDER BY coalesce(opened_at, imported_at) DESC, rowid DESC"""
        )
        return [_to_book(row) for row in rows]

    def count(self) -> int:
        row = self._db.execute("SELECT count(*) AS total FROM books").fetchone()
        return row["total"] if row else 0

    def get(self, book_id: UUID) -> BookRecord:
        row = self._db.execute(f"SELECT {_COLUMNS} FROM books WHERE id = ?", [book_id]).fetchone()
        if row is None:
            raise NotFound("This book is not in the library.")
        return _to_book(row)

    def find_by_digest(self, digest: str) -> UUID | None:
        row = self._db.execute("SELECT id FROM books WHERE file_digest = ?", [digest]).fetchone()
        return row["id"] if row else None

    def openings(self) -> dict[UUID, str]:
        """The first words of each document, which a sheet of paper shows and a spine cannot."""
        rows = self._db.execute(
            """SELECT b.id, (
                   SELECT substr(group_concat(text, char(10)), 1, 480)
                   FROM (SELECT text FROM blocks
                         WHERE book_id = b.id AND kind IN ('paragraph', 'quote', 'item')
                           AND text <> ''
                         ORDER BY number LIMIT 8)) AS opening
               FROM books b WHERE b.space = 'documents'"""
        )
        return {row["id"]: row["opening"] for row in rows if row["opening"]}

    def add(
        self,
        book_id: UUID,
        book: ParsedBook,
        book_format: BookFormat,
        file_name: str,
        digest: str,
        space: Space,
    ) -> None:
        self._db.execute(
            """INSERT INTO books (id, title, author, language, format, file_name, file_digest,
                                  word_count, block_count, cover, space)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                book_id, book.title, book.author, book.language, book_format, file_name, digest,
                book.word_count, sum(len(c.blocks) for c in book.chapters), book.cover, space,
            ],
        )  # fmt: skip
        self._add_text(book_id, book)

    def _add_text(self, book_id: UUID, book: ParsedBook) -> None:
        chapters = []
        blocks = []
        block_number = word = 0
        for chapter_number, chapter in enumerate(book.chapters):
            first_block, first_word = block_number, word
            for block in chapter.blocks:
                words = count_words(block.text)
                marks = to_json([[m.start, m.end, m.style] for m in block.marks])
                blocks.append(
                    (book_id, block_number, block.kind, block.text, marks, block.level,
                     block.asset, block.page, word, words)
                )  # fmt: skip
                block_number += 1
                word += words
            chapters.append(
                (book_id, chapter_number, chapter.title, first_block, block_number - 1,
                 first_word, word - first_word, chapter.level)
            )  # fmt: skip
        self._db.executemany(
            """INSERT INTO blocks (book_id, number, kind, text, marks, level, asset, page,
                                   first_word, word_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            blocks,
        )
        self._db.executemany(
            """INSERT INTO chapters (book_id, number, title, first_block, last_block,
                                     first_word, word_count, level)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            chapters,
        )

    def rename(self, book_id: UUID, title: str, author: str) -> None:
        self._db.execute(
            "UPDATE books SET title = ?, author = ? WHERE id = ?", [title, author, book_id]
        )

    def move(self, book_id: UUID, space: Space) -> None:
        """Shelves belong to one space, so the book leaves the ones it stood on."""
        self._db.execute(
            """DELETE FROM shelf_books WHERE book_id = ?
               AND shelf_id IN (SELECT id FROM shelves WHERE space <> ?)""",
            [book_id, space],
        )
        self._db.execute("UPDATE books SET space = ? WHERE id = ?", [space, book_id])

    def mark_opened(self, book_id: UUID) -> None:
        self._db.execute(f"UPDATE books SET opened_at = {NOW} WHERE id = ?", [book_id])

    def remove(self, book_id: UUID) -> None:
        self._db.execute("DELETE FROM books WHERE id = ?", [book_id])

    def chapters(self, book_id: UUID) -> list[ChapterRecord]:
        rows = self._db.execute(
            """SELECT number, title, first_block, last_block, first_word, word_count, level
               FROM chapters WHERE book_id = ? ORDER BY number""",
            [book_id],
        )
        return [ChapterRecord(**row) for row in rows]

    def without_levels(self) -> list[BookRecord]:
        """Books whose table of contents was read before its nesting was kept."""
        rows = self._db.execute(
            "SELECT DISTINCT book_id FROM chapters WHERE level IS NULL"
        ).fetchall()
        return [self.get(row["book_id"]) for row in rows]

    def keep_levels(self, book_id: UUID, levels: Sequence[int]) -> None:
        self._db.executemany(
            "UPDATE chapters SET level = ? WHERE book_id = ? AND number = ?",
            [(level, book_id, number) for number, level in enumerate(levels)],
        )

    def page_starts(self, book_id: UUID) -> list[int]:
        """The first block of each physical page, for PDF files."""
        rows = self._db.execute(
            """SELECT min(number) AS start FROM blocks
               WHERE book_id = ? AND page IS NOT NULL GROUP BY page ORDER BY page""",
            [book_id],
        )
        return [row["start"] for row in rows]

    def blocks(self, book_id: UUID, first: int, last: int) -> list[BlockRecord]:
        """Return blocks `first` to `last`, both included."""
        rows = self._db.execute(
            """SELECT number, first_word, kind, text, marks, level, asset, page FROM blocks
               WHERE book_id = ? AND number BETWEEN ? AND ? ORDER BY number""",
            [book_id, first, last],
        )
        return [_to_block(row) for row in rows]

    def word_position(self, book_id: UUID, anchor: Anchor) -> int:
        """How many words of the book come before this place."""
        found = self.blocks(book_id, anchor.block, anchor.block)
        if not found:
            raise NotFound("This place does not exist in the book.")
        block = found[0]
        return block.first_word + count_words(block.content.text[: anchor.offset])

    def passage_blocks(self, book_id: UUID, span: Span) -> list[BlockRecord]:
        found = self.blocks(book_id, span.start.block, span.end.block)
        if len(found) != span.end.block - span.start.block + 1:
            raise NotFound("This passage does not exist in the book.")
        return found


def _to_book(row: DictRow) -> BookRecord:
    return BookRecord(**{**row, "format": BookFormat(row["format"]), "space": Space(row["space"])})


def _to_block(row: DictRow) -> BlockRecord:
    return BlockRecord(
        number=row["number"],
        first_word=row["first_word"],
        content=Block(
            kind=BlockKind(row["kind"]),
            text=row["text"],
            marks=tuple(Mark(start, end, MarkStyle(style)) for start, end, style in row["marks"]),
            level=row["level"],
            asset=row["asset"],
            page=row["page"],
        ),
    )
