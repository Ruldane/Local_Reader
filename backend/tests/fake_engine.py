"""Answers like the engine container, without any model. Its translations are in capitals."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


def pack(pack_id: str, kind: str, language: str, target: str | None, state: str) -> dict:
    return {
        "id": pack_id, "kind": kind, "name": pack_id, "language": language, "target": target,
        "credit": "", "size": 10, "state": state, "downloaded": 0, "problem": None,
    }  # fmt: skip


class FakeEngine:
    def __init__(self) -> None:
        self.asked: list[str] = []
        self.packs = [
            pack("voice-fr", "voice", "fr", None, "ready"),
            pack("en-fr", "translation", "en", "fr", "ready"),
            pack("fr-en", "translation", "fr", "en", "ready"),
        ]
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.url = f"http://127.0.0.1:{self._server.server_port}"

    def __enter__(self) -> "FakeEngine":
        Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self._server.shutdown()

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        engine = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self._reply(json.dumps(engine.packs).encode())

            def do_POST(self) -> None:
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if "text" in body:
                    self._reply(b"RIFF" + body["text"].encode())
                    return
                engine.asked += body["sentences"]
                made = [text.upper() for text in body["sentences"]]
                self._reply(json.dumps({"sentences": made}).encode())

            def _reply(self, content: bytes) -> None:
                self.send_response(200)
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def log_message(self, *_: object) -> None:
                pass

        return Handler
