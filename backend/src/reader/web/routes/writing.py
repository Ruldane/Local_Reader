"""Asking Claude, GPT, Claude Code or Codex for one summary or one chapter."""

from uuid import UUID

from fastapi import APIRouter

from reader.adapters.guides import read_guide
from reader.domain.errors import InvalidRequest
from reader.domain.material import write_material
from reader.domain.requests import RequestState, WritingRequest
from reader.domain.writers import WRITERS, Service, find_writer, summary_estimate
from reader.use_cases.ask_writer import ask_summary, ask_translation
from reader.use_cases.session_material import session_material
from reader.web.dependencies import ReadingDep, Services, ServicesDep, StoresDep
from reader.web.schemas_writing import (
    ChapterTranslationIn,
    HelperIn,
    HelperReport,
    HelperTask,
    MaterialOut,
    RequestOut,
)

router = APIRouter(tags=["writing"])


@router.get("/notes/{note_id}/material")
def material(note_id: UUID, stores: ReadingDep) -> MaterialOut:
    """Show what would be sent, before anything is."""
    found = session_material(stores, note_id)
    text = write_material(found)
    writer = find_writer(stores.options.read().summarize_with)
    return MaterialOut(
        text=text,
        guide=read_guide("summary"),
        words=found.words,
        estimate=summary_estimate(writer, len(text)),
    )


@router.post("/notes/{note_id}/summary", status_code=202)
def summarize(note_id: UUID, services: ServicesDep) -> RequestOut:
    """The reader's approval for this note, with the writer chosen in Settings."""
    with services.database.transaction() as stores:
        writer = stores.options.read().summarize_with
        _check_key(writer, services)
        request = ask_summary(stores, note_id, writer)
    return _send(request, services)


@router.post("/books/{book_id}/chapters/{chapter}/translation", status_code=202)
def translate_chapter(
    book_id: UUID, chapter: int, body: ChapterTranslationIn, services: ServicesDep
) -> RequestOut:
    """The reader's approval for this chapter, with the writer chosen in Settings."""
    with services.database.transaction() as stores:
        writer = stores.options.read().translate_with
        _check_key(writer, services)
        request = ask_translation(stores, book_id, chapter, body.target, body.sentences, writer)
    return _send(request, services)


@router.get("/books/{book_id}/requests")
def requests(book_id: UUID, stores: ReadingDep) -> list[RequestOut]:
    return [RequestOut.model_validate(found) for found in stores.requests.of_book(book_id)]


@router.delete("/requests/{request_id}", status_code=204)
def cancel(request_id: UUID, stores: StoresDep) -> None:
    """What is already saved stays. What was already sent may be billed."""
    stores.requests.close(request_id, RequestState.FAILED, "Cancelled.")


@router.post("/helper/next", tags=["helper"])
def next_task(body: HelperIn, stores: StoresDep, services: ServicesDep) -> HelperTask | None:
    """Called every second or so by `scripts/agents.mjs`, which starts the agent asked for."""
    services.desk.sign_in(body.agents)
    known = [agent for agent in body.agents if _is_agent(agent)]
    for request in stores.requests.open_for(known):
        if body.has_just_started and request.state is RequestState.WORKING:
            stores.requests.close(request.id, RequestState.FAILED, "The helper was stopped.")
        elif stores.requests.take(request.id):
            return HelperTask(request_id=request.id, agent=request.writer)
    return None


@router.post("/helper/hello", status_code=204, tags=["helper"])
def still_here(body: HelperIn, services: ServicesDep) -> None:
    """The helper is busy with an agent, and would like the app to know."""
    services.desk.sign_in(body.agents)


@router.post("/helper/requests/{request_id}/ended", status_code=204, tags=["helper"])
def task_ended(request_id: UUID, body: HelperReport, stores: StoresDep) -> None:
    """Changes nothing when the agent handed over its work."""
    stores.requests.close(request_id, RequestState.FAILED, body.problem)


def _check_key(writer_id: str, services: Services) -> None:
    writer = find_writer(writer_id)
    if writer.is_online and not services.keys.has(writer.service):
        raise InvalidRequest(f"{writer.name} needs a key first. Settings explains how to add it.")


def _send(request: WritingRequest, services: Services) -> RequestOut:
    if find_writer(request.writer).is_online:
        services.write_later(request.id)
    return RequestOut.model_validate(request)


def _is_agent(writer_id: str) -> bool:
    return writer_id in WRITERS and WRITERS[writer_id].service is Service.AGENT
