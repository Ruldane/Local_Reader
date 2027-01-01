"""What the library file promises: turns for writers, no wait for readers, all or nothing."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from reader.adapters.sqlite.database import Database
from reader.domain.library import Space


@pytest.fixture
def database(tmp_path):
    opened = Database(tmp_path / "new folder" / "reader.db")
    yield opened
    opened.close()


def names(database) -> list[str]:
    with database.reading() as stores:
        return [shelf.name for shelf in stores.shelves.all()]


def test_writers_take_turns(database):
    def add(number: int) -> None:
        with database.transaction() as stores:
            stores.shelves.add(f"Shelf {number:02}", Space.BOOKS)

    with ThreadPoolExecutor(12) as together:
        list(together.map(add, range(40)))
    assert names(database) == [f"Shelf {number:02}" for number in range(40)]


def test_reading_never_waits_and_sees_one_instant(database):
    with database.reading() as before:
        assert before.shelves.all() == []
        with database.transaction() as stores:
            stores.shelves.add("Sea", Space.BOOKS)
            assert names(database) == []
        assert before.shelves.all() == []
    assert names(database) == ["Sea"]


def test_an_error_undoes_everything(database):
    def fail_after_a_change() -> None:
        with database.transaction() as stores:
            stores.shelves.add("Sea", Space.BOOKS)
            raise RuntimeError

    with pytest.raises(RuntimeError):
        fail_after_a_change()
    assert names(database) == []


def test_reading_cannot_change_anything(database):
    with pytest.raises(sqlite3.OperationalError), database.reading() as stores:
        stores.shelves.add("Sea", Space.BOOKS)


def test_opening_again_keeps_the_library(tmp_path):
    for expected in ([], ["Sea"]):
        database = Database(tmp_path / "reader.db")
        assert names(database) == expected
        if not expected:
            with database.transaction() as stores:
                stores.shelves.add("Sea", Space.BOOKS)
        database.close()
