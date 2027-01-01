from uuid import uuid4

import books


def save(client, book, block, revision, kind="visual", event=None):
    body = {
        "anchor": {"block": block, "offset": 0},
        "event_id": str(event or uuid4()),
        "expected_revision": revision,
    }
    return client.put(f"/api/books/{book}/progress/{kind}", json=body)


def test_a_file_imported_twice_is_one_book(add_book):
    content = books.epub()
    assert add_book("bac.epub", content) == add_book("copy.epub", content)


def test_a_book_opens_with_its_chapters_text_and_images(client, add_book):
    book = add_book("bac.epub", books.epub())
    details = client.get(f"/api/books/{book}").json()
    assert [c["title"] for c in details["chapters"]] == ["Le soir", "La nuit"]
    blocks = client.get(f"/api/books/{book}/chapters/0").json()
    assert blocks[1]["marks"] == [{"start": 7, "end": 13, "style": "em"}]
    image = client.get(f"/api/books/{book}/images/{blocks[2]['asset']}")
    assert image.headers["content-type"] == "image/png"


def test_a_pdf_knows_where_each_page_starts(client, add_book):
    book = add_book("log.pdf", books.pdf([["First page."], [], ["Third page."]]))
    assert client.get(f"/api/books/{book}").json()["page_starts"] == [0, 1, 2]
    assert client.get(f"/api/books/{book}/file").content.startswith(b"%PDF")


def test_every_page_is_saved_even_backwards(client, ferry):
    for revision, block in enumerate([3, 4, 5, 2]):
        assert save(client, ferry, block, revision).json()["revision"] == revision + 1
    bookmarks = client.get(f"/api/books/{ferry}").json()["bookmarks"]
    assert bookmarks["visual"]["anchor"]["block"] == 2
    assert bookmarks["audio"] is None


def test_the_two_bookmarks_are_independent(client, ferry):
    save(client, ferry, 5, 0)
    save(client, ferry, 1, 0, kind="audio")
    bookmarks = client.get(f"/api/books/{ferry}").json()["bookmarks"]
    assert bookmarks["visual"]["anchor"]["block"] == 5
    assert bookmarks["audio"]["anchor"]["block"] == 1


def test_a_stale_window_gets_the_current_place(client, ferry):
    event = uuid4()
    save(client, ferry, 3, 0, event=event)
    assert save(client, ferry, 3, 0, event=event).json()["revision"] == 1
    refused = save(client, ferry, 1, 0)
    assert refused.status_code == 409
    assert refused.json()["current"]["anchor"]["block"] == 3


def test_a_place_outside_the_book_is_refused(client, ferry):
    assert save(client, ferry, 9_999, 0).status_code == 404


def test_a_highlight_quotes_the_book_across_paragraphs(client, ferry):
    span = {"start": {"block": 1, "offset": 34}, "end": {"block": 3, "offset": 6}}
    reply = client.post(f"/api/books/{ferry}/highlights", json={"span": span, "note": " why? "})
    saved = reply.json()
    assert saved["quote"] == "The last ferry was gone.\nNobody"
    assert saved["note"] == "why?"
    changed = client.patch(
        f"/api/highlights/{saved['id']}", json={"color": "sage", "note": ""}
    ).json()
    assert changed["color"] == "sage"
    client.delete(f"/api/highlights/{saved['id']}")
    assert client.get(f"/api/books/{ferry}/highlights").json() == []


def test_a_session_ends_with_a_note_about_what_was_read(client, ferry):
    def read(start, end, seconds):
        span = {"start": {"block": start, "offset": 0}, "end": {"block": end, "offset": 0}}
        body = {"span": span, "channel": "eyes", "seconds": seconds}
        return client.post(f"/api/books/{ferry}/readings", json=body).json()["counted"]

    assert read(0, 3, 30)
    assert not read(4, 6, 0.1)
    coverage = client.get(f"/api/books/{ferry}/coverage").json()
    assert coverage == [{"channel": "eyes", "first_word": 0, "last_word": 14}]

    note = client.post(f"/api/books/{ferry}/session/finish", json={"day": "2027-01-01"}).json()
    assert "Chapter 1" in note["markdown"]
    assert "Chapter 2" not in note["markdown"]
    again = client.post(f"/api/books/{ferry}/session/finish", json={"day": "2027-01-01"})
    assert again.status_code == 422
    assert client.get(f"/api/books/{ferry}/session").json()["number"] is None
    assert read(4, 5, 30)
    assert client.get(f"/api/books/{ferry}/session").json()["number"] == 2


def test_a_highlight_goes_into_the_next_note_only(client, ferry):
    def read_and_finish():
        span = {"start": {"block": 0, "offset": 0}, "end": {"block": 3, "offset": 0}}
        body = {"span": span, "channel": "eyes", "seconds": 30}
        client.post(f"/api/books/{ferry}/readings", json=body)
        reply = client.post(f"/api/books/{ferry}/session/finish", json={"day": "2027-01-01"})
        return reply.json()["markdown"]

    # Made before the first page counted as read, which is when the session starts.
    span = {"start": {"block": 1, "offset": 0}, "end": {"block": 1, "offset": 9}}
    saved = client.post(f"/api/books/{ferry}/highlights", json={"span": span, "note": "Who?"})
    assert saved.json()["quote"] in read_and_finish()
    assert "Who?" not in read_and_finish()
