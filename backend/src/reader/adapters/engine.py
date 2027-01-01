"""Natural voices and translation, made by the `engine` program.

Everything here is optional. When the engine is off, the rest of the application never notices.
"""

from collections.abc import Sequence
from typing import Any

import httpx

from reader.domain.errors import EngineUnavailable

_TIMEOUT = httpx.Timeout(150, connect=2)
_BATCH = 200


class Engine:
    def __init__(self, url: str | None, key: str = "") -> None:
        """`key` is the word the engine expects, when it runs outside Docker."""
        headers = {"X-Engine-Key": key}
        # It is on this PC, so no proxy of the PC has a say.
        self._http = (
            httpx.Client(base_url=url, headers=headers, timeout=_TIMEOUT, trust_env=False)
            if url
            else None
        )

    def packs(self) -> list[dict[str, Any]] | None:
        """None when the engine is not running."""
        try:
            return self._packs()
        except EngineUnavailable:
            return None

    def install(self, pack_id: str) -> dict[str, Any]:
        return dict(self._ask("POST", f"/packs/{pack_id}/install").json())

    def remove(self, pack_id: str) -> dict[str, Any]:
        return dict(self._ask("DELETE", f"/packs/{pack_id}").json())

    def speak(self, pack_id: str, text: str) -> bytes:
        return self._ask("POST", f"/voices/{pack_id}/speech", {"text": text}).content

    def can_translate(self, source: str, target: str) -> bool:
        try:
            return self._translator(source, target) is not None
        except EngineUnavailable:
            return False

    def translate(self, source: str, target: str, sentences: Sequence[str]) -> list[str]:
        pack_id = self._translator(source, target)
        if pack_id is None:
            raise EngineUnavailable(
                "This translation is not installed. Install it from the library, under Settings."
            )
        made: list[str] = []
        for start in range(0, len(sentences), _BATCH):
            body = {"sentences": list(sentences[start : start + _BATCH])}
            reply = self._ask("POST", f"/translators/{pack_id}/translations", body)
            made += reply.json()["sentences"]
        return made

    def _translator(self, source: str, target: str) -> str | None:
        for pack in self._packs():
            if (pack["language"], pack["target"], pack["state"]) == (source, target, "ready"):
                return str(pack["id"])
        return None

    def _packs(self) -> list[dict[str, Any]]:
        return list(self._ask("GET", "/packs").json())

    def _ask(self, method: str, path: str, body: dict[str, Any] | None = None) -> httpx.Response:
        if self._http is None:
            raise EngineUnavailable("Voices and translation are switched off.")
        try:
            reply = self._http.request(method, path, json=body)
        except httpx.HTTPError as error:
            raise EngineUnavailable("The voice and translation engine is not running.") from error
        if reply.status_code in (404, 409):
            raise EngineUnavailable(str(reply.json()["detail"]))
        if reply.is_error:
            raise EngineUnavailable("The voice and translation engine could not do this.")
        return reply
