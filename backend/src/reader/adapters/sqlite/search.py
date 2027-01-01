"""Finding passages with the full text index of SQLite."""

import sqlite3
from uuid import UUID

from reader.domain.library import SearchHit, Space
from reader.domain.search import INFLECTED, Wish, excerpt, read_query, roots_of


class SearchStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def find(
        self, query: str, book_id: UUID | None, space: Space | None, limit: int
    ) -> list[SearchHit]:
        """Best matches first across the library, reading order inside one book."""
        wishes = read_query(query)
        if not wishes:
            return []
        rows = self._db.execute(
            f"""SELECT b.id AS book_id, b.title AS book_title, b.language,
                       c.title AS chapter_title, t.number AS block, t.text
                FROM block_search
                JOIN blocks t ON t.id = block_search.rowid
                JOIN books b ON b.id = t.book_id
                JOIN chapters c ON c.book_id = t.book_id
                     AND t.number BETWEEN c.first_block AND c.last_block
                WHERE block_search MATCH :match
                  AND (:book IS NULL OR t.book_id = :book)
                  AND (:space IS NULL OR b.space = :space)
                ORDER BY {"" if book_id else "block_search.rank,"} t.book_id, t.number
                LIMIT :limit""",
            {"match": _match(wishes), "book": book_id, "space": space, "limit": limit},
        )
        words = [word for wish in wishes for phrase in wish.wanted for word in phrase]
        return [
            SearchHit(
                book_id=row["book_id"],
                book_title=row["book_title"],
                chapter_title=row["chapter_title"],
                block=row["block"],
                excerpt=excerpt(row["text"], words, row["language"]),
            )
            for row in rows
        ]


def _match(wishes: list[Wish]) -> str:
    """In the language of the index. A word is looked up under its root in each language."""
    parts = []
    for language in (*INFLECTED, ""):
        for wish in wishes:
            wanted = " AND ".join(_phrase(words, language) for words in wish.wanted)
            unwanted = " OR ".join(_phrase(words, language) for words in wish.unwanted)
            parts.append(f"(({wanted}) NOT ({unwanted}))" if unwanted else f"({wanted})")
    return " OR ".join(dict.fromkeys(parts))


def _phrase(words: list[str], language: str) -> str:
    # Roots hold letters and digits only, so nothing typed can act as an operator.
    return f'"{" ".join(roots_of(words, language))}"'
