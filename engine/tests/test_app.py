import io

import pytest
from fastapi.testclient import TestClient

from engine.app import create_app
from engine.catalog import PACKS
from engine.installer import Installer


class FakeWorkshop:
    def do(self, job, folder, content):
        return b"RIFF" if isinstance(content, str) else [text.upper() for text in content]

    def close(self):
        pass


@pytest.fixture
def client(tmp_path):
    (tmp_path / "voice-fr-siwis").mkdir()
    (tmp_path / "translate-en-fr").mkdir()
    installer = Installer(tmp_path, lambda pack, folder: None, lambda url: io.BytesIO(b""))
    return TestClient(create_app(installer, FakeWorkshop()))


def test_packs_say_what_they_are_and_where_they_stand(client):
    packs = {pack["id"]: pack for pack in client.get("/packs").json()}
    assert packs.keys() == PACKS.keys()
    assert packs["voice-fr-siwis"]["state"] == "ready"
    assert packs["translate-fr-en"]["state"] == "absent"
    assert packs["translate-fr-en"]["size"] > 200_000_000


def test_only_installed_packs_of_the_right_kind_answer(client):
    assert client.post("/voices/voice-fr-siwis/speech", json={"text": "Oui"}).content == b"RIFF"
    body = {"sentences": ["a", "b"]}
    reply = client.post("/translators/translate-en-fr/translations", json=body)
    assert reply.json() == {"sentences": ["A", "B"]}
    for path in ("voice-en-ljspeech", "translate-en-fr"):
        assert client.post(f"/voices/{path}/speech", json={"text": "Yes"}).status_code == 409
    assert client.post("/voices/../speech", json={"text": "Yes"}).status_code == 404


def test_nobody_without_the_key_is_heard(tmp_path, monkeypatch):
    monkeypatch.setenv("ENGINE_KEY", "a secret word")
    client = TestClient(create_app(Installer(tmp_path, lambda pack, folder: None), FakeWorkshop()))
    assert client.get("/packs").status_code == 403
    assert client.post("/packs/voice-fr-siwis/install").status_code == 403
    assert client.get("/packs", headers={"X-Engine-Key": "a guess"}).status_code == 403
    assert client.get("/packs", headers={"X-Engine-Key": "a secret word"}).status_code == 200


def test_removing_a_pack(client):
    assert client.delete("/packs/voice-fr-siwis").json()["state"] == "absent"
    assert client.post("/voices/voice-fr-siwis/speech", json={"text": "Oui"}).status_code == 409
