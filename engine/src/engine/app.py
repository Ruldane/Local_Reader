"""The HTTP side. Only the reader may use it.

In Docker no port is published. Directly on a PC, a web page could knock on any port, so each
request has to carry the word that `npm start` invents and gives to the reader.
"""

import os
from collections.abc import Callable
from pathlib import Path
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, Field

from engine import models
from engine.catalog import PACKS, Kind, Pack
from engine.installer import Installer, State
from engine.preparation import prepare
from engine.workshop import JobFailed, Workshop

_Text = Annotated[str, Field(min_length=1, max_length=5_000)]


class PackOut(BaseModel):
    id: str
    kind: Kind
    name: str
    language: str
    target: str | None
    credit: str
    size: int
    state: State
    downloaded: int
    problem: str | None


class Speech(BaseModel):
    text: _Text


class Sentences(BaseModel):
    sentences: list[_Text] = Field(min_length=1, max_length=200)


def create_app(installer: Installer | None = None, workshop: Workshop | None = None) -> FastAPI:
    key = os.environ.get("ENGINE_KEY", "")

    def check_key(x_engine_key: Annotated[str, Header()] = "") -> None:
        if not compare_digest(x_engine_key.encode(), key.encode()):
            raise HTTPException(403, "Only Local Reader may ask this.")

    app = FastAPI(title="Local Reader engine", dependencies=[Depends(check_key)])
    packs = installer or Installer(Path(os.environ.get("ENGINE_PACKS", "/data/packs")), prepare)
    work = workshop or Workshop()

    def describe(pack: Pack) -> PackOut:
        progress = packs.progress(pack)
        return PackOut(
            id=pack.id,
            kind=pack.kind,
            name=pack.name,
            language=pack.language,
            target=pack.target,
            credit=pack.credit,
            size=pack.download_size,
            state=progress.state,
            downloaded=progress.downloaded,
            problem=progress.problem,
        )

    def ready(pack_id: str, kind: Kind) -> str:
        pack = _find(pack_id)
        if pack.kind is not kind or packs.progress(pack).state is not State.READY:
            raise HTTPException(409, "This pack is not installed.")
        return str(packs.folder(pack))

    @app.get("/packs")
    def list_packs() -> list[PackOut]:
        return [describe(pack) for pack in PACKS.values()]

    @app.post("/packs/{pack_id}/install", status_code=202)
    def install(pack_id: str) -> PackOut:
        pack = _find(pack_id)
        packs.install(pack)
        return describe(pack)

    @app.delete("/packs/{pack_id}")
    def remove(pack_id: str) -> PackOut:
        pack = _find(pack_id)
        work.close()  # the model may be in memory
        if not packs.remove(pack):
            raise HTTPException(409, "Wait until this pack is installed, then remove it.")
        return describe(pack)

    @app.post("/voices/{pack_id}/speech")
    def speak(pack_id: str, speech: Speech) -> Response:
        folder = ready(pack_id, Kind.VOICE)
        sound = _try(lambda: work.do(models.speak, folder, speech.text))
        return Response(sound, media_type="audio/wav")

    @app.post("/translators/{pack_id}/translations")
    def translate(pack_id: str, body: Sentences) -> Sentences:
        folder = ready(pack_id, Kind.TRANSLATION)
        found = _try(lambda: work.do(models.translate, folder, body.sentences))
        return Sentences.model_construct(sentences=found)

    return app


def _find(pack_id: str) -> Pack:
    if pack := PACKS.get(pack_id):
        return pack
    raise HTTPException(404, "Unknown pack.")


def _try[T](job: Callable[[], T]) -> T:
    try:
        return job()
    except JobFailed as error:
        raise HTTPException(500, str(error)) from error
