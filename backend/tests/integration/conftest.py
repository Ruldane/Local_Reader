"""A real server on a real PostgreSQL, with a database that lives as long as the tests."""

import os
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fake_engine import FakeEngine
from fake_models import FakeModels
from fastapi.testclient import TestClient

from reader.adapters.online import Keys
from reader.main import create_app
from reader.settings import Settings

SERVER = os.environ.get("READER_TEST_SERVER")


@pytest.fixture(scope="session")
def engine() -> Iterator[FakeEngine]:
    with FakeEngine() as running:
        yield running


@pytest.fixture(scope="session")
def models() -> FakeModels:
    return FakeModels()


@pytest.fixture(scope="session")
def client(tmp_path_factory, engine, models) -> Iterator[TestClient]:
    if not SERVER:
        pytest.skip("READER_TEST_SERVER is not set")
    name = f"reader_test_{uuid4().hex[:8]}"
    with psycopg.connect(SERVER, autocommit=True) as server:
        server.execute(f"CREATE DATABASE {name}")
        try:
            settings = Settings(
                database_url=SERVER.rsplit("/", 1)[0] + f"/{name}",
                library=tmp_path_factory.mktemp("library"),
                migrations=Path(__file__).parents[2] / "migrations",
                site=None,
                allowed_hosts=("testserver",),
                engine_url=engine.url,
                keys=Keys("test-key", None),
            )
            with TestClient(create_app(settings, models)) as opened:
                yield opened
        finally:
            server.execute(f"DROP DATABASE {name} WITH (FORCE)")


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
