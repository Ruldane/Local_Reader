from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Path, Response

from reader.adapters.postgres.connection import transaction
from reader.domain.writers import LOCAL
from reader.use_cases.translate_sentences import translate_sentences
from reader.web.dependencies import ServicesDep
from reader.web.schemas import EngineOut, PackOut, SpeechIn, TranslationIn, TranslationOut

router = APIRouter(tags=["engine"])

PackId = Annotated[str, Path(pattern=r"^[a-z0-9-]{1,60}$")]


@router.get("/engine")
def engine(services: ServicesDep) -> EngineOut:
    packs = services.engine.packs()
    return EngineOut(is_running=packs is not None, packs=[PackOut(**pack) for pack in packs or []])


@router.post("/engine/packs/{pack_id}/install", status_code=202)
def install_pack(pack_id: PackId, services: ServicesDep) -> PackOut:
    """Download a pack. This is the only route that makes anything leave for the internet."""
    return PackOut(**services.engine.install(pack_id))


@router.delete("/engine/packs/{pack_id}")
def remove_pack(pack_id: PackId, services: ServicesDep) -> PackOut:
    return PackOut(**services.engine.remove(pack_id))


@router.post("/engine/voices/{pack_id}/speech", response_class=Response)
def speak(pack_id: PackId, body: SpeechIn, services: ServicesDep) -> Response:
    return Response(services.engine.speak(pack_id, body.text), media_type="audio/wav")


@router.post("/books/{book_id}/translations")
def translate(book_id: UUID, body: TranslationIn, services: ServicesDep) -> TranslationOut:
    with transaction(services.pool) as stores:
        has_other_writer = stores.options.read().translate_with != LOCAL
    found = translate_sentences(
        book_id,
        body.target,
        body.sentences,
        services.engine,
        lambda: transaction(services.pool),
        may_leave_gaps=has_other_writer,
    )
    return TranslationOut(sentences=found)
