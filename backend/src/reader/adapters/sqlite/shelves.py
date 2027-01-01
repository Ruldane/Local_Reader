"""Shelves. A book can stand on several without being copied."""

import sqlite3
from uuid import UUID, uuid4

from reader.domain.errors import InvalidRequest, NotFound
from reader.domain.library import ShelfRecord, Space

_TAKEN = "This name is already taken."


class ShelfStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._db = connection

    def all(self) -> list[ShelfRecord]:
        rows = self._db.execute(
            """SELECT s.id, s.name, s.space, b.book_id
               FROM shelves s LEFT JOIN shelf_books b ON b.shelf_id = s.id
               ORDER BY b.added_at, b.rowid"""
        )
        shelves: dict[UUID, ShelfRecord] = {}
        for row in rows:
            empty = ShelfRecord(row["id"], row["name"], Space(row["space"]), [])
            shelf = shelves.setdefault(row["id"], empty)
            if row["book_id"]:
                shelf.book_ids.append(row["book_id"])
        return sorted(shelves.values(), key=lambda shelf: shelf.name.casefold())

    def add(self, name: str, space: Space) -> ShelfRecord:
        shelf = ShelfRecord(uuid4(), name, space, [])
        try:
            self._db.execute(
                "INSERT INTO shelves (id, name, space) VALUES (?, ?, ?)", [shelf.id, name, space]
            )
        except sqlite3.IntegrityError as error:
            raise InvalidRequest(_TAKEN) from error
        return shelf

    def rename(self, shelf_id: UUID, name: str) -> None:
        try:
            self._db.execute("UPDATE shelves SET name = ? WHERE id = ?", [name, shelf_id])
        except sqlite3.IntegrityError as error:
            raise InvalidRequest(_TAKEN) from error

    def remove(self, shelf_id: UUID) -> None:
        self._db.execute("DELETE FROM shelves WHERE id = ?", [shelf_id])

    def place(self, shelf_id: UUID, book_id: UUID) -> None:
        try:
            self._db.execute(
                """INSERT INTO shelf_books (shelf_id, book_id) VALUES (?, ?)
                   ON CONFLICT DO NOTHING""",
                [shelf_id, book_id],
            )
        except sqlite3.IntegrityError as error:
            raise NotFound("This shelf or this book no longer exists.") from error

    def take_off(self, shelf_id: UUID, book_id: UUID) -> None:
        self._db.execute(
            "DELETE FROM shelf_books WHERE shelf_id = ? AND book_id = ?", [shelf_id, book_id]
        )
