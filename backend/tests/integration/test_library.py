from uuid import uuid4

import books


def test_the_pile_knows_where_eyes_and_voice_are(client, ferry):
    body = {
        "anchor": {"block": 1, "offset": 8},
        "event_id": str(uuid4()),
        "expected_revision": 0,
    }
    client.put(f"/api/books/{ferry}/progress/visual", json=body)
    book = next(b for b in client.get("/api/books").json() if b["id"] == ferry)
    assert (book["eyes_at"], book["voice_at"]) == (4, None)


def test_shelves_lend_their_look_to_books(client, ferry):
    shelf = client.post("/api/shelves", json={"name": f"Evening {uuid4()}"}).json()["id"]
    client.put(f"/api/shelves/{shelf}/books/{ferry}")
    client.patch(f"/api/shelves/{shelf}/preferences", json={"theme": "lamp", "font_size": 24})
    client.patch(f"/api/books/{ferry}/preferences", json={"font_size": 30})
    resolved = client.get(f"/api/books/{ferry}/preferences").json()
    assert (resolved["values"]["theme"], resolved["origins"]["theme"]) == ("lamp", "shelf")
    assert resolved["values"]["font_size"] == 30

    client.patch(f"/api/books/{ferry}/preferences", json={"font_size": None})
    assert client.get(f"/api/books/{ferry}/preferences").json()["values"]["font_size"] == 24

    assert client.delete(f"/api/shelves/{shelf}").status_code == 204
    assert client.get(f"/api/books/{ferry}").status_code == 200


def test_two_shelves_cannot_share_a_name(client):
    name = f"Essays {uuid4()}"
    assert client.post("/api/shelves", json={"name": name}).status_code == 201
    assert client.post("/api/shelves", json={"name": name.upper()}).status_code == 422


def test_search_understands_word_forms_and_scopes(client, ferry, add_book):
    add_book("bac.epub", books.epub())
    hits = client.get("/api/search", params={"q": "signing", "book": ferry}).json()
    assert [h["block"] for h in hits] == [3]
    assert "\ue000signed\ue001" in hits[0]["excerpt"]
    assert client.get("/api/search", params={"q": "parti"}).json()[0]["book_title"]


def test_removing_a_book_removes_everything(client, ferry):
    assert client.delete(f"/api/books/{ferry}").status_code == 204
    assert client.get(f"/api/books/{ferry}").status_code == 404
    assert client.get(f"/api/books/{ferry}/file").status_code == 404


def test_unknown_files_are_refused_with_a_reason(client):
    reply = client.post("/api/books", files={"file": ("virus.exe", b"MZ")})
    assert reply.status_code == 415
    assert "EPUB, PDF, Word (.docx), Markdown, HTML and text" in reply.json()["detail"]


def test_other_websites_cannot_reach_the_library(client):
    reply = client.get("/api/books", headers={"Origin": "https://evil.example"})
    assert reply.status_code == 403
    assert client.get("/api/books", headers={"Host": "evil.example"}).status_code == 403
