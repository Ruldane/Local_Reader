from collections.abc import Sequence
from uuid import UUID

from fastapi import APIRouter

from reader.domain.coverage import Passage
from reader.domain.errors import EngineUnavailable
from reader.use_cases.finish_session import finish_session
from reader.use_cases.kept_passages import kept_for_next_note
from reader.use_cases.record_reading import record_reading
from reader.use_cases.reset_session import reset_session
from reader.web.dependencies import ReadingDep, ServicesDep, StoresDep
from reader.web.schemas import (
    FinishSession,
    NoteOut,
    PassageIn,
    ReadingRecorded,
    SessionOut,
    WordRangeOut,
)

router = APIRouter(prefix="/books/{book_id}", tags=["sessions"])


@router.post("/readings")
def record(book_id: UUID, body: PassageIn, stores: StoresDep) -> ReadingRecorded:
    """Report a passage that was on screen or spoken. The server decides whether it counts."""
    passage = Passage(body.span.to_domain(), body.channel, body.seconds)
    return ReadingRecorded(counted=record_reading(stores, book_id, passage))


@router.get("/coverage")
def coverage(book_id: UUID, stores: ReadingDep) -> list[WordRangeOut]:
    parts = stores.sessions.coverage(book_id).get(book_id, [])
    return [WordRangeOut.model_validate(part) for part in parts]


@router.get("/session")
def current_session(book_id: UUID, stores: ReadingDep) -> SessionOut:
    session = stores.sessions.open_session(book_id)
    passages = stores.sessions.passages(session.id) if session else []
    return SessionOut(
        number=session.number if session else None,
        minutes=round(sum(p.seconds for p in passages) / 60),
        passages=len(passages),
        kept=[highlight.id for highlight in kept_for_next_note(stores, book_id)],
    )


@router.post("/session/reset", status_code=204)
def reset(book_id: UUID, stores: StoresDep) -> None:
    """Leave what was read so far out of the next note. Nothing is erased."""
    reset_session(stores, book_id)


@router.post("/session/finish", status_code=201)
def finish(book_id: UUID, body: FinishSession, services: ServicesDep) -> NoteOut:
    library = services.database.transaction
    with services.database.reading() as stores:
        language = stores.books.get(book_id).language

    def to_english(sentences: Sequence[str]) -> list[str]:
        return services.engine.translate(language, "en", sentences)

    can_translate = language != "en" and services.engine.can_translate(language, "en")
    try:
        note = finish_session(library, book_id, body.day, to_english if can_translate else None)
    except EngineUnavailable:  # it stopped meanwhile, and the note matters more
        note = finish_session(library, book_id, body.day)
    return NoteOut.model_validate(note)


@router.get("/notes")
def notes(book_id: UUID, stores: ReadingDep) -> list[NoteOut]:
    return [NoteOut.model_validate(note) for note in stores.sessions.notes(book_id)]
