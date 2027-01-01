"""Explicit choices per scope. Anything not stored here is inherited."""

from collections.abc import Mapping
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from reader.adapters.postgres.rows import DictRow
from reader.domain.preferences import Layer, Scope, Value


class PreferenceStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def chosen(
        self, scope: Scope, shelf_id: UUID | None = None, book_id: UUID | None = None
    ) -> dict[str, Value]:
        row = self._db.execute(
            """SELECT chosen FROM preferences WHERE scope = %s
               AND shelf_id IS NOT DISTINCT FROM %s AND book_id IS NOT DISTINCT FROM %s""",
            [scope, shelf_id, book_id],
        ).fetchone()
        return row["chosen"] if row else {}

    def choose(
        self,
        scope: Scope,
        values: Mapping[str, Value],
        shelf_id: UUID | None = None,
        book_id: UUID | None = None,
    ) -> None:
        """Replace every choice of this scope."""
        self._db.execute(
            """INSERT INTO preferences (scope, shelf_id, book_id, chosen) VALUES (%s, %s, %s, %s)
               ON CONFLICT (scope, shelf_id, book_id) DO UPDATE SET chosen = excluded.chosen""",
            [scope, shelf_id, book_id, Jsonb(dict(values))],
        )

    def layers_for_book(self, book_id: UUID) -> list[Layer]:
        """Widest first. When a book stands on several shelves, the first one it joined counts."""
        shelf = self._db.execute(
            "SELECT shelf_id FROM shelf_books WHERE book_id = %s ORDER BY added_at LIMIT 1",
            [book_id],
        ).fetchone()
        layers = [Layer(Scope.EVERYWHERE, self.chosen(Scope.EVERYWHERE))]
        if shelf:
            layers.append(Layer(Scope.SHELF, self.chosen(Scope.SHELF, shelf_id=shelf["shelf_id"])))
        layers.append(Layer(Scope.BOOK, self.chosen(Scope.BOOK, book_id=book_id)))
        return layers
