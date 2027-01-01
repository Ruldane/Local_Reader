import io
import json
import zipfile
from uuid import uuid4

import books


def restore(client, content: bytes):
    return client.post("/api/backup/restore", files={"file": ("backup.zip", content)})


def fill(client, book: str) -> dict:
    """Leave a trace of every kind, and return what the reader sees."""
    shelf = client.post("/api/shelves", json={"name": f"Kept {uuid4()}"}).json()["id"]
    client.put(f"/api/shelves/{shelf}/books/{book}")
    client.patch(f"/api/books/{book}/preferences", json={"theme": "lamp"})
    span = {"start": {"block": 1, "offset": 0}, "end": {"block": 1, "offset": 8}}
    client.post(f"/api/books/{book}/highlights", json={"span": span, "note": "Who is she?"})
    move = {
        "anchor": {"block": 3, "offset": 0},
        "event_id": str(uuid4()),
        "expected_revision": 0,
    }
    client.put(f"/api/books/{book}/progress/visual", json=move)
    passage = {"span": span, "channel": "voice", "seconds": 90}
    client.post(f"/api/books/{book}/readings", json=passage)
    client.post(f"/api/books/{book}/session/finish", json={"day": "2027-01-01"})
    return seen(client, book)


def seen(client, book: str) -> dict:
    get = lambda path: client.get(f"/api/books/{book}{path}").json()  # noqa: E731
    shelves = [s["name"] for s in client.get("/api/shelves").json() if book in s["book_ids"]]
    details = get("")
    details["book"].pop("opened_at", None)
    return {
        "details": details,
        "text": [get(f"/chapters/{c['number']}") for c in details["chapters"]],
        "highlights": get("/highlights"),
        "coverage": get("/coverage"),
        "notes": get("/notes"),
        "look": get("/preferences")["values"],
        "shelves": shelves,
        "file": client.get(f"/api/books/{book}/file").content,
    }


def test_a_lost_book_comes_back_whole(client, ferry):
    before = fill(client, ferry)
    backup = client.get("/api/backup")
    assert backup.status_code == 200
    client.delete(f"/api/books/{ferry}")
    for shelf in client.get("/api/shelves").json():
        client.delete(f"/api/shelves/{shelf['id']}")

    report = restore(client, backup.content).json()
    assert report["added"] == 1
    assert seen(client, ferry) == before
    hits = client.get("/api/search", params={"q": "harbor", "book": ferry}).json()
    assert hits, "a restored book must be searchable"


def test_translations_come_back_and_older_backups_still_work(client, engine, ferry):
    body = {"target": "fr", "sentences": ["Kept in the backup."]}
    client.post(f"/api/books/{ferry}/translations", json=body)
    backup = client.get("/api/backup").content
    client.delete(f"/api/books/{ferry}")
    assert restore(client, backup).json()["added"] == 1
    engine.asked.clear()
    client.post(f"/api/books/{ferry}/translations", json=body)
    assert engine.asked == []

    client.delete(f"/api/books/{ferry}")
    older = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(backup)) as source, zipfile.ZipFile(older, "w") as target:
        for name in source.namelist():
            content = source.read(name)
            if name == "manifest.json":
                content = json.dumps({**json.loads(content), "version": 1}).encode()
            if name != "library/translations.jsonl":
                target.writestr(name, content)
    assert restore(client, older.getvalue()).json()["added"] == 1


def test_images_come_back_too(client, add_book):
    book = add_book("bac.epub", books.epub({"OPS/extra.txt": str(uuid4())}))
    cover = client.get(f"/api/books/{book}").json()["book"]["cover"]
    backup = client.get("/api/backup").content
    client.delete(f"/api/books/{book}")
    restore(client, backup)
    assert cover
    assert client.get(f"/api/books/{book}/images/{cover}").status_code == 200


def test_restoring_never_undoes_newer_work(client, ferry):
    backup = client.get("/api/backup").content
    after = fill(client, ferry)
    report = restore(client, backup).json()
    assert report["added"] == 0
    assert report["already_there"] >= 1
    assert seen(client, ferry) == after


def test_a_shelf_with_the_same_name_is_reused(client, ferry):
    shelf = client.post("/api/shelves", json={"name": f"Sea {uuid4()}"}).json()
    client.put(f"/api/shelves/{shelf['id']}/books/{ferry}")
    backup = client.get("/api/backup").content
    client.delete(f"/api/books/{ferry}")
    client.delete(f"/api/shelves/{shelf['id']}")
    again = client.post("/api/shelves", json={"name": shelf["name"].upper()}).json()
    restore(client, backup)
    found = next(s for s in client.get("/api/shelves").json() if s["id"] == again["id"])
    assert found["book_ids"] == [ferry]


def rebuild(content: bytes, change) -> bytes:
    """The same archive, with some files replaced."""
    source, output = zipfile.ZipFile(io.BytesIO(content)), io.BytesIO()
    with zipfile.ZipFile(output, "w") as target:
        for name in source.namelist():
            for new_name, new_content in change(name, source.read(name)):
                target.writestr(new_name, new_content)
    return output.getvalue()


def test_a_damaged_backup_changes_nothing(client, ferry):
    backup = client.get("/api/backup").content
    client.delete(f"/api/books/{ferry}")
    count = client.get("/api/health").json()["books"]

    def spoil(name, content):
        yield name, content + b"!" if name == f"books/{ferry}/book.txt" else content

    def escape(name, content):
        yield name, content
        if name == "manifest.json":
            yield f"books/{ferry}/../../escaped.txt", b"out"

    def from_the_future(name, content):
        if name == "manifest.json":
            content = json.dumps({**json.loads(content), "version": 99}).encode()
        yield name, content

    for change in (spoil, escape, from_the_future):
        reply = restore(client, rebuild(backup, change))
        assert reply.status_code == 415, change.__name__
        assert client.get("/api/health").json()["books"] == count
    assert restore(client, b"not a zip").status_code == 415
    assert restore(client, books.epub()).status_code == 415
    assert restore(client, backup).json()["added"] == 1
