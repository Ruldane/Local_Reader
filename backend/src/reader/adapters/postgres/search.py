"""Full text search over every book, with PostgreSQL alone."""

from uuid import UUID

from psycopg import Connection

from reader.adapters.postgres.rows import DictRow
from reader.domain.library import SearchHit, Space

# The client turns these two characters into highlighting. They never occur in book text.
MATCH_START = "\ue000"
MATCH_END = "\ue001"
_HEADLINE = f"StartSel={MATCH_START}, StopSel={MATCH_END}, MaxWords=32, MinWords=14, MaxFragments=1"


class SearchStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def find(
        self, query: str, book_id: UUID | None, space: Space | None, limit: int
    ) -> list[SearchHit]:
        """Best matches first across the library, reading order inside one book."""
        rows = self._db.execute(
            """SELECT b.id AS book_id, b.title AS book_title, c.title AS chapter_title,
                      t.number AS block,
                      ts_headline(t.search_config, t.text,
                                  websearch_to_tsquery(t.search_config, %(query)s),
                                  %(headline)s) AS excerpt
               FROM blocks t
               JOIN books b ON b.id = t.book_id
               JOIN chapters c ON c.book_id = t.book_id
                    AND t.number BETWEEN c.first_block AND c.last_block
               WHERE t.search @@ websearch_to_tsquery(t.search_config, %(query)s)
                 AND (%(book)s::uuid IS NULL OR t.book_id = %(book)s)
                 AND (%(space)s::text IS NULL OR b.space = %(space)s)
               ORDER BY CASE WHEN %(book)s::uuid IS NULL
                        THEN ts_rank(t.search, websearch_to_tsquery(t.search_config, %(query)s))
                        END DESC NULLS LAST, t.book_id, t.number
               LIMIT %(limit)s""",
            {
                "query": query,
                "book": book_id,
                "space": space,
                "limit": limit,
                "headline": _HEADLINE,
            },
        )
        return [SearchHit(**row) for row in rows]
