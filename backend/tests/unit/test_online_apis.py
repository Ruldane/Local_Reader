"""The two official SDKs, against a fake transport. Nothing leaves the test."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from reader.adapters.online import Keys, Models
from reader.domain.errors import WritingFailed
from reader.domain.writers import find_writer

ANSWER = {"sentences": [{"number": 1, "text": "Bonjour."}]}


class Service:
    def __init__(self) -> None:
        self.status = 200
        self.stop = "end_turn"
        self.seen: list[dict] = []
        service = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                service.seen.append(body)
                kind, content = service.reply(self.path)
                self.send_response(service.status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def log_message(self, *_: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        Thread(target=self.server.serve_forever, daemon=True).start()

    def reply(self, path: str) -> tuple[str, bytes]:
        if self.status != 200:
            return "application/json", b'{"error": {"type": "x", "message": "secret detail"}}'
        text = json.dumps(ANSWER)
        if "responses" in path:
            return "application/json", json.dumps(_openai(text)).encode()
        events = _anthropic(text, self.stop)
        lines = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        return "text/event-stream", lines.encode()


def _anthropic(text: str, stop: str) -> list[dict]:
    usage = {"input_tokens": 1000, "output_tokens": 1}
    message = {
        "id": "m", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
        "content": [], "stop_reason": None, "stop_sequence": None, "usage": usage,
    }  # fmt: skip
    return [
        {"type": "message_start", "message": message},
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}},
        {"type": "content_block_stop", "index": 0},
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop, "stop_sequence": None},
            "usage": {"output_tokens": 500},
        },
        {"type": "message_stop"},
    ]


def _openai(text: str) -> dict:
    return {
        "id": "r", "object": "response", "created_at": 1, "model": "gpt-6.2-sol",
        "status": "completed", "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
        "output": [{
            "id": "o", "type": "message", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": text, "annotations": []}],
        }],
        "usage": {
            "input_tokens": 1000, "output_tokens": 500, "total_tokens": 1500,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0},
        },
    }  # fmt: skip


@pytest.fixture
def service(monkeypatch):
    running = Service()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", running.url)
    monkeypatch.setenv("OPENAI_BASE_URL", running.url)
    yield running
    running.server.shutdown()


MODELS = Models(Keys("test-key", "test-key"))


@pytest.mark.parametrize("writer", ["claude-opus-5-6", "gpt-6.2-sol"])
def test_both_services_fill_the_same_form(service, writer):
    made, cost = MODELS.translate(find_writer(writer), "[1] Hello.")
    assert made == {1: "Bonjour."}
    assert cost == find_writer(writer).cost(1000, 500)
    assert len(service.seen) == 1
    assert service.seen[0]["model"] == writer


@pytest.mark.parametrize("writer", ["claude-opus-5-6", "gpt-6.2-sol"])
@pytest.mark.parametrize(("status", "words"), [(401, "refused the key"), (529, "having trouble")])
def test_a_failure_is_explained_and_never_tried_again(service, writer, status, words):
    service.status = status
    with pytest.raises(WritingFailed, match=words) as failure:
        MODELS.translate(find_writer(writer), "[1] Hello.")
    assert "secret detail" not in str(failure.value)
    assert len(service.seen) == 1


def test_a_refusal_is_told(service):
    service.stop = "refusal"
    with pytest.raises(WritingFailed, match="declined"):
        MODELS.translate(find_writer("claude-opus-5-6"), "[1] Hello.")


def test_a_key_is_never_shown():
    assert "test-key" not in repr(Keys("test-key", "test-key"))
