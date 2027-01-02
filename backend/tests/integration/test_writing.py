"""Summaries and translations by someone else than this PC, with fake models and a fake agent."""

import json
from time import monotonic, sleep

import pytest
from fake_models import GOOD, INVENTED

from reader.adapters.online.shapes import _SUMMARY


@pytest.fixture
def choose(client):
    """Choose writers, and come back to this PC at the end."""

    def put(translate: str = "local", summarize: str = "local"):
        body = {"translate_with": translate, "summarize_with": summarize}
        return client.put("/api/options", json=body)

    yield put
    put()


@pytest.fixture
def note(client, ferry) -> dict:
    """A note about the first two chapters, minus what comes after."""
    chapters = client.get(f"/api/books/{ferry}").json()["chapters"]
    span = {
        "start": {"block": 0, "offset": 0},
        "end": {"block": chapters[0]["last_block"], "offset": 1},
    }
    passage = {"span": span, "channel": "voice", "seconds": 60}
    assert client.post(f"/api/books/{ferry}/readings", json=passage).json()["counted"]
    reply = client.post(f"/api/books/{ferry}/session/finish", json={"day": "2027-01-01"})
    return {**reply.json(), "book": ferry}


def wait(client, book: str) -> dict:
    until = monotonic() + 10
    while monotonic() < until:
        [request] = client.get(f"/api/books/{book}/requests").json()
        if request["state"] in ("done", "failed"):
            return request
        sleep(0.02)
    raise AssertionError("The request never ended")


def markdown(client, note: dict) -> str:
    return client.get(f"/api/books/{note['book']}/notes").json()[0]["markdown"]


def test_this_pc_is_the_default_and_a_key_is_needed_for_more(client, choose):
    options = client.get("/api/options").json()
    assert (options["translate_with"], options["summarize_with"]) == ("local", "local")
    ready = {writer["id"] for writer in options["writers"] if writer["is_ready"]}
    assert ready == {"local", "claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"}
    assert "test-key" not in json.dumps(options)
    assert choose(summarize="gpt-6.2-sol").status_code == 422
    assert choose(summarize="nobody").status_code == 422


def test_nothing_is_sent_while_this_pc_is_chosen(client, models, note):
    models.received.clear()
    assert client.post(f"/api/notes/{note['id']}/summary").status_code == 422
    assert models.received == []


def test_a_summary_is_written_from_what_was_read_only(client, models, note, choose):
    choose(summarize="claude-opus-5-6")
    shown = client.get(f"/api/notes/{note['id']}/material").json()
    assert shown["estimate"] > 0
    models.received.clear()
    assert client.post(f"/api/notes/{note['id']}/summary").status_code == 202
    request = wait(client, note["book"])
    assert (request["state"], request["cost"]) == ("done", 0.01)
    assert models.received == [shown["text"]], "what was shown is what was sent"
    chapters = client.get(f"/api/books/{note['book']}").json()["chapters"]
    assert chapters[1]["title"] not in shown["text"]
    written = markdown(client, note)
    assert "## In short\n\nSomething happened." in written
    assert 'written_by: "Claude Opus 5.6"' in written


def test_an_invention_gets_one_second_chance(client, models, note, choose):
    choose(summarize="claude-opus-5-6")
    models.summaries = [INVENTED]
    models.received.clear()
    client.post(f"/api/notes/{note['id']}/summary")
    request = wait(client, note["book"])
    assert (request["state"], request["cost"]) == ("done", 0.02)
    assert "s999" in models.received[1]


def test_two_inventions_leave_the_note_as_it_was(client, models, note, choose):
    choose(summarize="claude-opus-5-6")
    models.summaries = [INVENTED, INVENTED]
    client.post(f"/api/notes/{note['id']}/summary")
    request = wait(client, note["book"])
    assert request["state"] == "failed"
    assert "thrown away" in request["problem"]
    assert markdown(client, note) == note["markdown"]


def test_a_chapter_translated_online_replaces_the_local_one(client, models, ferry, choose):
    sentences = ["One.", "Two.", "One."]
    path = f"/api/books/{ferry}/translations"
    body = {"target": "fr", "sentences": sentences}
    assert client.post(path, json=body).json()["sentences"] == ["ONE.", "TWO.", "ONE."]
    choose(translate="claude-opus-5-6")
    client.post(f"/api/books/{ferry}/chapters/0/translation", json=body)
    assert wait(client, ferry)["state"] == "done"
    expected = ["Online: One.", "Online: Two.", "Online: One."]
    assert client.post(path, json=body).json()["sentences"] == expected
    choose()
    assert client.post(path, json=body).json()["sentences"] == expected, "paid work is kept"

    choose(translate="claude-opus-5-6")
    models.received.clear()
    client.post(f"/api/books/{ferry}/chapters/0/translation", json=body)
    assert wait(client, ferry)["state"] == "done"
    assert models.received == [], "and never paid twice"


def call(client, tool: str, **arguments):
    reply = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        },
        headers={"Accept": "application/json, text/event-stream"},
    )
    if reply.status_code != 200:
        return reply.status_code
    return reply.json()["result"]["content"][0]["text"]


def helper(client, **more) -> dict | None:
    return client.post("/api/helper/next", json={"agents": ["claude-code"], **more}).json()


def test_agents_stay_outside_until_chosen(client):
    assert call(client, "reader_list_requests") == 403


def test_an_agent_summarizes_what_it_was_asked(client, note, choose):
    choose(summarize="claude-code")
    request = client.post(f"/api/notes/{note['id']}/summary").json()
    assert helper(client) == {"request_id": request["id"], "agent": "claude-code"}
    assert helper(client) is None, "one request starts one agent"
    text = call(client, "reader_read_request", request_id=request["id"])
    assert "# Writing the summary" in text
    assert "<passages_read>" in text

    bad = _SUMMARY.dump_python(INVENTED, mode="json")
    answer = call(client, "reader_submit_summary", request_id=request["id"], summary=bad)
    assert "s999" in answer
    good = _SUMMARY.dump_python(GOOD, mode="json")
    answer = call(client, "reader_submit_summary", request_id=request["id"], summary=good)
    assert answer.startswith("Saved.")
    assert 'written_by: "Claude Code"' in markdown(client, note)
    answer = call(client, "reader_submit_summary", request_id=request["id"], summary=good)
    assert "closed" in answer


def test_an_agent_translates_in_several_goes(client, ferry, choose):
    choose(translate="claude-code")
    body = {"target": "fr", "sentences": ["One.", "Two."]}
    request = client.post(f"/api/books/{ferry}/chapters/0/translation", json=body).json()
    assert "[2] Two." in call(client, "reader_read_request", request_id=request["id"])

    def submit(number: int, text: str) -> str:
        sentence = {"number": number, "text": text}
        return call(
            client, "reader_submit_translation", request_id=request["id"], sentences=[sentence]
        )

    assert "1 sentences are left" in submit(1, "Un.")
    assert "complete" in submit(2, "Deux.")
    assert wait(client, ferry)["state"] == "done"


def test_an_agent_that_leaves_without_answering_is_told(client, note, choose):
    choose(summarize="claude-code")
    request = client.post(f"/api/notes/{note['id']}/summary").json()
    helper(client)
    path = f"/api/helper/requests/{request['id']}/ended"
    client.post(path, json={"problem": "Claude Code stopped."})
    assert wait(client, note["book"])["problem"] == "Claude Code stopped."
    assert markdown(client, note) == note["markdown"]


def test_another_website_cannot_reach_the_agents_door(client, choose):
    choose(summarize="claude-code")
    headers = {"Origin": "https://example.com"}
    assert client.post("/mcp", json={}, headers=headers).status_code == 403


def test_without_the_engine_the_sentences_nobody_translated_are_told(
    client, engine, ferry, choose, monkeypatch
):
    monkeypatch.setattr(engine, "packs", [])
    choose(translate="claude-opus-5-6")
    path = f"/api/books/{ferry}/translations"
    reply = client.post(path, json={"target": "fr", "sentences": ["Nobody saw this."]})
    assert reply.json()["sentences"] == [None]


def test_a_helper_that_starts_again_lets_go_of_what_it_had_left(client, note, choose):
    choose(summarize="claude-code")
    client.post(f"/api/notes/{note['id']}/summary")
    assert helper(client)
    assert helper(client, has_just_started=True) is None
    request = wait(client, note["book"])
    assert (request["state"], request["problem"]) == ("failed", "The helper was stopped.")
    assert client.post(f"/api/notes/{note['id']}/summary").status_code == 202
