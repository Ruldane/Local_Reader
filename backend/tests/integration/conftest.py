"""A real server on a real library, which lives as long as the tests."""

from collections.abc import Iterator
from uuid import uuid4

import pytest
from fake_engine import FakeEngine
from fake_models import FakeModels
from fastapi.testclient import TestClient

from reader.adapters.online import Keys
from reader.main import create_app
from reader.settings import Settings


@pytest.fixture(scope="session")
def engine() -> Iterator[FakeEngine]:
    with FakeEngine() as running:
        yield running


@pytest.fixture(scope="session")
def models() -> FakeModels:
    return FakeModels()


@pytest.fixture(scope="session")
def client(tmp_path_factory, engine, models) -> Iterator[TestClient]:
    settings = Settings(
        library=tmp_path_factory.mktemp("library"),
        site=None,
        allowed_hosts=("testserver",),
        engine_url=engine.url,
        keys=Keys("test-key", None),
    )
    with TestClient(create_app(settings, models)) as opened:
        yield opened


@pytest.fixture
def add_book(client):
    """Import a file, and return its id."""

    def add(name: str, content: bytes) -> str:
        reply = client.post("/api/books", files={"file": (name, content)})
        assert reply.status_code == 201, reply.text
        return reply.json()["id"]

    return add


@pytest.fixture
def ferry(add_book) -> str:
    """A fresh copy of the same story for each test."""
    import books

    return add_book("ferry.txt", f"{books.TEXT}\n\nCopy {uuid4()}".encode())
