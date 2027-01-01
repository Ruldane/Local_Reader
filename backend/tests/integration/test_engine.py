from uuid import uuid4

import pytest


def translate(client, book: str, *sentences: str, target: str = "fr"):
    body = {"target": target, "sentences": sentences}
    return client.post(f"/api/books/{book}/translations", json=body)


@pytest.fixture
def without_engine(engine):
    """The engine answers, and nothing is installed."""
    installed, engine.packs = engine.packs, []
    yield
    engine.packs = installed


def test_a_sentence_is_translated_once(client, engine, ferry):
    engine.asked.clear()
    reply = translate(client, ferry, "One.", "Two.", "One.")
    assert reply.json()["sentences"] == ["ONE.", "TWO.", "ONE."]
    assert translate(client, ferry, "Two.", "Three.").json()["sentences"] == ["TWO.", "THREE."]
    assert engine.asked == ["One.", "Two.", "Three."]


def test_known_translations_stay_without_the_engine(client, ferry, request):
    translate(client, ferry, "One.")
    request.getfixturevalue("without_engine")
    assert translate(client, ferry, "One.").json()["sentences"] == ["ONE."]
    reply = translate(client, ferry, "New.")
    assert (reply.status_code, "Settings" in reply.json()["detail"]) == (503, True)


def test_a_book_is_not_translated_into_its_own_language(client, ferry):
    assert translate(client, ferry, "One.", target="en").status_code == 422


def test_a_voice_answers_with_sound(client):
    reply = client.post("/api/engine/voices/voice-fr/speech", json={"text": "Bonjour"})
    assert (reply.headers["content-type"], reply.content) == ("audio/wav", b"RIFFBonjour")


FRENCH = """Title: Le Dernier Bac
Language: French

Chapitre 1

Elle laissa la lettre sur la table de la cuisine avant le dernier bac.

Personne n'avait signé le registre du port depuis le début de la tempête.
"""


def finish_french_session(client, add_book, text: str = FRENCH) -> str:
    book = add_book("bac.txt", f"{text}\n\nCopie {uuid4()}".encode())
    span = {"start": {"block": 0, "offset": 0}, "end": {"block": 2, "offset": 60}}
    passage = {"span": span, "channel": "eyes", "seconds": 300}
    assert client.post(f"/api/books/{book}/readings", json=passage).json()["counted"]
    reply = client.post(f"/api/books/{book}/session/finish", json={"day": "2027-01-01"})
    return reply.json()["markdown"]


def test_the_note_of_a_french_book_is_in_english(client, add_book):
    note = finish_french_session(client, add_book)
    assert "translated on this PC" in note
    assert "* ELLE LAISSA LA LETTRE" in note


def test_the_note_is_written_without_the_engine_too(client, add_book, without_engine):
    assert "its translation is not installed" in finish_french_session(client, add_book)


def test_a_very_short_session_says_so(client, add_book):
    short = "Language: French\n\nChapitre 1\n\nElle partit.\n\nIl resta."
    assert "too short" in finish_french_session(client, add_book, short)
