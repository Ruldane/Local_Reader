"""What goes in the next note: what was read, unless reset, and the passages sent to it."""

import pytest

DAY = {"day": "2027-01-01"}


@pytest.fixture
def book(client, ferry):
    return Book(client, f"/api/books/{ferry}")


class Book:
    def __init__(self, client, address):
        self._client, self._address = client, address

    def read(self, start, end):
        span = {"start": {"block": start, "offset": 0}, "end": {"block": end, "offset": 0}}
        body = {"span": span, "channel": "voice", "seconds": 30}
        assert self._client.post(f"{self._address}/readings", json=body).json()["counted"]

    def keep(self, block):
        span = {"start": {"block": block, "offset": 0}, "end": {"block": block, "offset": 8}}
        saved = self._client.post(f"{self._address}/highlights", json={"span": span})
        return saved.json()

    def reset(self):
        assert self._client.post(f"{self._address}/session/reset").status_code == 204

    def finish(self):
        return self._client.post(f"{self._address}/session/finish", json=DAY)

    def get(self, what):
        return self._client.get(f"{self._address}/{what}").json()


def test_after_a_reset_the_note_leaves_out_what_was_heard_before(book):
    book.read(0, 3)
    book.reset()
    assert book.get("session") == {"number": None, "minutes": 0, "passages": 0, "kept": []}
    book.read(4, 5)
    note = book.finish().json()["markdown"]
    assert "Chapter 2" in note
    assert "**Chapter 1**" not in note


def test_a_reset_erases_nothing_else(book):
    book.read(0, 3)
    kept = book.keep(1)
    thread = book.get("coverage")
    book.reset()
    book.reset()  # twice is harmless
    assert book.get("coverage") == thread
    assert book.get("session")["kept"] == [kept["id"]]
    assert book.get("notes") == []


def test_a_note_can_hold_nothing_but_chosen_passages(client, book):
    assert book.finish().status_code == 422
    kept = book.keep(1)
    note = book.finish().json()
    assert kept["quote"] in note["markdown"]
    assert "What was read" not in note["markdown"]
    assert book.get("session")["kept"] == []
    assert book.finish().status_code == 422

    book.keep(4)  # belongs to the note after
    material = client.get(f"/api/notes/{note['id']}/material").json()
    assert kept["quote"] in material["text"]
    assert material["words"] == len(kept["quote"].split())
