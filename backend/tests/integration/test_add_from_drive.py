"""A book in Google Drive, added from its list. The Drive of these tests is a plain folder."""

import time

import pytest
from fastapi.testclient import TestClient

from reader.adapters.drive import Drive


@pytest.fixture
def drive(client: TestClient, tmp_path, monkeypatch):
    found = Drive(find=lambda: [tmp_path])
    services = client.app.state.services
    monkeypatch.setitem(services.__dict__, "drive", found)
    return tmp_path


def files(client: TestClient) -> list[dict]:
    client.post("/api/drive/look")
    for _ in range(100):
        reply = client.get("/api/drive").json()
        if not reply["is_looking"]:
            return reply["files"]
        time.sleep(0.05)
    raise AssertionError("still looking")


def test_a_book_goes_from_drive_to_the_library(client, drive):
    (drive / "Novels").mkdir()
    source = drive / "Novels" / "The night harbor.txt"
    source.write_text("Chapter 1\n\nThe harbor was quiet.", encoding="utf-8")
    [file] = files(client)
    assert (file["name"], file["folder"]) == ("The night harbor.txt", "Novels")
    reply = client.post(f"/api/drive/files/{file['id']}/book", json={"space": "documents"})
    assert reply.status_code == 201
    assert reply.json()["space"] == "documents"
    assert source.read_text(encoding="utf-8").startswith("Chapter 1")


def test_drive_may_not_answer(client, drive):
    source = drive / "Gone.txt"
    source.write_text("Words.", encoding="utf-8")
    [file] = files(client)
    source.unlink()
    reply = client.post(f"/api/drive/files/{file['id']}/book", json={"space": "books"})
    assert reply.status_code == 503
    assert "Google Drive is running" in reply.json()["detail"]


def test_only_listed_files_can_be_asked_for(client, drive):
    unknown = client.post(f"/api/drive/files/{'0' * 32}/book", json={"space": "books"})
    assert unknown.status_code == 404
    path = client.post("/api/drive/files/..%2Fsecret.txt/book", json={"space": "books"})
    assert path.status_code in (404, 422)
