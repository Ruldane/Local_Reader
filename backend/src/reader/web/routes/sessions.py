from uuid import UUID

from fastapi import APIRouter

from reader.domain.coverage import Passage
from reader.use_cases.finish_session import finish_session
from reader.use_cases.record_reading import record_reading
from reader.web.dependencies import StoresDep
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
def coverage(book_id: UUID, stores: StoresDep) -> list[WordRangeOut]:
    parts = stores.sessions.coverage(book_id).get(book_id, [])
    return [WordRangeOut.model_validate(part) for part in parts]


@router.get("/session")
def current_session(book_id: UUID, stores: StoresDep) -> SessionOut:
    session = stores.sessions.open_session(book_id)
    passages = stores.sessions.passages(session.id) if session else []
    return SessionOut(
        number=session.number if session else None,
        minutes=round(sum(p.seconds for p in passages) / 60),
        passages=len(passages),
    )


@router.post("/session/finish", status_code=201)
def finish(book_id: UUID, body: FinishSession, stores: StoresDep) -> NoteOut:
    return NoteOut.model_validate(finish_session(stores, book_id, body.day))


@router.get("/notes")
def notes(book_id: UUID, stores: StoresDep) -> list[NoteOut]:
    return [NoteOut.model_validate(note) for note in stores.sessions.notes(book_id)]
