"""A whole chapter, from a real file to the note and to what a writer receives."""

from uuid import UUID, uuid4

import books
import pytest

DAY = {"day": "2027-01-02"}
SECTIONS = [("1. Salt", "salt"), ("Uses", "trade"), ("2. Water", "rain")]


def nested_epub() -> bytes:
    def text(word: str) -> str:
        return " ".join(f"The {word} of day {n} was heavier than before." for n in range(60))

    pages = "".join(f'<h1 id="{word}">{title}</h1><p>{text(word)}</p>' for title, word in SECTIONS)
    link = '<a href="text/one.xhtml#{}">{}</a>'
    salt, uses, water = (link.format(word, title) for title, word in SECTIONS)
    return books.epub(
        {
            "OPS/nav.xhtml": f"""<html xmlns="http://www.w3.org/1999/xhtml"
              xmlns:epub="http://www.idpf.org/2007/ops"><body><nav epub:type="toc"><ol>
              <li>{salt}<ol><li>{uses}</li></ol></li><li>{water}</li></ol></nav></body></html>""",
            "OPS/text/one.xhtml": f"<html><body>{pages}<p>{uuid4()}</p></body></html>",
        }
    )


@pytest.fixture
def book(client, add_book):
    made = add_book("salt.epub", nested_epub())
    client.patch(f"/api/books/{made}", json={"title": "The Salt Book", "author": "A. Writer"})
    return made


def around(client, book, section):
    return client.get(f"/api/books/{book}/chapters/{section}/around").json()


def test_the_chapter_is_found_from_any_of_its_sections(client, book):
    for section in (0, 1):
        chapter = next(u for u in around(client, book, section) if u["is_chapter"])
        assert (chapter["title"], chapter["sections"], chapter["opening"]) == ("1. Salt", 2, 0)
        assert chapter["read"] == 0
    assert [u["title"] for u in around(client, book, 2)] == ["2. Water"]
    assert client.get(f"/api/books/{book}/chapters/9/around").status_code == 404


def test_its_note_covers_all_of_it_and_starts_a_new_session(client, book):
    span = {"start": {"block": 4, "offset": 0}, "end": {"block": 5, "offset": 2000}}
    body = {"span": span, "channel": "voice", "seconds": 300}
    assert client.post(f"/api/books/{book}/readings", json=body).json()["counted"]

    reply = client.post(f"/api/books/{book}/chapters/0/note", json=DAY)
    assert reply.status_code == 201, reply.text
    note = reply.json()
    assert note["is_whole_chapter"]
    assert note["title"] == "The Salt Book: 1. Salt"
    assert "What this note covers" in note["markdown"]
    assert "**Uses**, not read yet" in note["markdown"]
    assert "2. Water**" not in note["markdown"]
    assert client.get(f"/api/books/{book}/session").json()["number"] is None

    text = client.get(f"/api/notes/{note['id']}/material").json()["text"]
    assert "Asked for: the whole chapter, 1. Salt" in text
    assert "Where the reader is: " in text
    assert "## Uses (not read yet)" in text
    assert "salt of day 59" in text
    assert "trade of day 59" in text
    assert "rain of day" not in text


def test_an_older_library_learns_how_its_chapters_nest(client, book):
    services = client.app.state.services
    with services.database.transaction() as stores:
        stores.books._db.execute("UPDATE chapters SET level = NULL WHERE book_id = ?", [book])
        assert [b.id for b in stores.books.without_levels()] == [UUID(book)]
        assert [c.level for c in stores.books.chapters(UUID(book))] == [None] * 3

    from reader.adapters.documents import parse_book
    from reader.use_cases.learn_levels import learn_levels

    learn_levels(services.database.transaction, services.files, parse_book)
    with services.database.reading() as stores:
        assert [c.level for c in stores.books.chapters(UUID(book))] == [0, 1, 0]
