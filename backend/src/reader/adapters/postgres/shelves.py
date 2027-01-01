"""Shelves. A book can stand on several without being copied."""

from uuid import UUID, uuid4

from psycopg import Connection
from psycopg.errors import ForeignKeyViolation, UniqueViolation

from reader.adapters.postgres.rows import DictRow
from reader.domain.errors import InvalidRequest, NotFound
from reader.domain.library import ShelfRecord, Space

_TAKEN = "This name is already taken."


class ShelfStore:
    def __init__(self, connection: Connection[DictRow]) -> None:
        self._db = connection

    def all(self) -> list[ShelfRecord]:
        rows = self._db.execute(
            """SELECT s.id, s.name, s.space,
                      coalesce(array_agg(b.book_id ORDER BY b.added_at)
                               FILTER (WHERE b.book_id IS NOT NULL), '{}') AS book_ids
               FROM shelves s LEFT JOIN shelf_books b ON b.shelf_id = s.id
               GROUP BY s.id ORDER BY lower(s.name)"""
        )
        return [ShelfRecord(**{**row, "space": Space(row["space"])}) for row in rows]

    def add(self, name: str, space: Space) -> ShelfRecord:
        shelf = ShelfRecord(uuid4(), name, space, [])
        try:
            self._db.execute(
                "INSERT INTO shelves (id, name, space) VALUES (%s, %s, %s)", [shelf.id, name, space]
            )
        except UniqueViolation as error:
            raise InvalidRequest(_TAKEN) from error
        return shelf

    def rename(self, shelf_id: UUID, name: str) -> None:
        try:
            self._db.execute("UPDATE shelves SET name = %s WHERE id = %s", [name, shelf_id])
        except UniqueViolation as error:
            raise InvalidRequest(_TAKEN) from error

    def remove(self, shelf_id: UUID) -> None:
        self._db.execute("DELETE FROM shelves WHERE id = %s", [shelf_id])

    def place(self, shelf_id: UUID, book_id: UUID) -> None:
        try:
            self._db.execute(
                """INSERT INTO shelf_books (shelf_id, book_id) VALUES (%s, %s)
                   ON CONFLICT DO NOTHING""",
                [shelf_id, book_id],
            )
        except ForeignKeyViolation as error:
            raise NotFound("This shelf or this book no longer exists.") from error

    def take_off(self, shelf_id: UUID, book_id: UUID) -> None:
        self._db.execute(
            "DELETE FROM shelf_books WHERE shelf_id = %s AND book_id = %s", [shelf_id, book_id]
        )
