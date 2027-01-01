"""Books and documents live in two spaces that never mix."""

from uuid import uuid4

import pytest


@pytest.fixture
def add(client):
    def run(name: str, space: str, text: str = "A plain paragraph.") -> dict:
        content = f"# Notes {uuid4()}\n\n{text}".encode()
        reply = client.post("/api/books", files={"file": (name, content)}, data={"space": space})
        assert reply.status_code == 201, reply.text
        return reply.json()

    return run


def listed(client, book: str) -> dict:
    return next(b for b in client.get("/api/books").json() if b["id"] == book)


def test_a_file_is_in_the_space_where_it_was_added(client, add, ferry):
    sheet = add("plan.md", "documents", "First words of the plan.")
    assert (sheet["space"], sheet["format"]) == ("documents", "md")
    assert listed(client, sheet["id"])["opening"] == "First words of the plan."
    assert (listed(client, ferry)["space"], listed(client, ferry)["opening"]) == ("books", "")


@pytest.mark.parametrize("name", ["page.html", "page.HTM", "notes.markdown"])
def test_other_endings_are_understood(add, name):
    assert add(name, "documents")["word_count"] > 0


def test_an_old_word_file_gets_advice(client):
    reply = client.post("/api/books", files={"file": ("old.doc", b"x")})
    assert reply.status_code == 415
    assert ".docx" in reply.json()["detail"]


def test_search_stays_in_one_space(client, add):
    word = f"zanzibar{uuid4().hex[:6]}"
    book, sheet = (add("a.md", space, f"About {word}.")["id"] for space in ("books", "documents"))

    def found(**where):
        hits = client.get("/api/search", params={"q": word, **where}).json()
        return {hit["book_id"] for hit in hits}

    assert found(space="documents") == {sheet}
    assert found(space="books") == {book}
    assert found() == {book, sheet}


def test_moving_leaves_the_shelves_behind(client, add):
    sheet = add("a.md", "documents")["id"]
    name = f"Work {uuid4()}"
    folder = client.post("/api/shelves", json={"name": name, "space": "documents"}).json()
    assert client.post("/api/shelves", json={"name": name}).json()["space"] == "books"
    client.put(f"/api/shelves/{folder['id']}/books/{sheet}")

    moved = client.put(f"/api/books/{sheet}/space", json={"space": "books"}).json()
    assert moved["space"] == "books"
    shelves = {s["id"]: s["book_ids"] for s in client.get("/api/shelves").json()}
    assert shelves[folder["id"]] == []


def test_only_a_pdf_is_shown_by_the_browser(client, add):
    """An HTML file opened from the address of the app could act as the app."""
    reply = client.get(f"/api/books/{add('page.html', 'documents')['id']}/file")
    assert reply.headers["content-type"] == "application/octet-stream"
    assert reply.headers["content-disposition"].startswith("attachment")


def test_a_backup_keeps_the_space_and_the_file(client, add):
    sheet = add("plan.md", "documents")["id"]
    backup = client.get("/api/backup").content
    client.delete(f"/api/books/{sheet}")
    report = client.post("/api/backup/restore", files={"file": ("b.zip", backup)}).json()
    assert report["added"] == 1
    assert listed(client, sheet)["space"] == "documents"
