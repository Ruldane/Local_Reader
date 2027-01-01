"""Check what a writer hands over, then keep it. The same door for online models and agents."""

from collections.abc import Mapping
from dataclasses import asdict
from hashlib import sha256
from uuid import UUID

from reader.domain.errors import InvalidRequest
from reader.domain.requests import RequestState, WritingRequest, check_translation
from reader.domain.summary import Problem, Summary, Weight, check_summary
from reader.domain.writers import find_writer
from reader.domain.written_note import write_summary_note
from reader.use_cases.ports import Library
from reader.use_cases.session_material import session_material


def keep_summary(
    library: Library,
    request_id: UUID,
    summary: Summary,
    is_last_try: bool,
    cost: float | None = None,
) -> list[Problem]:
    """Return what to correct. An empty list means it was kept.

    On the last try only a false citation or quote is refused. Doubts are kept, and told to the
    reader at the end of the note.
    """
    request = _open_request(library, request_id)
    if request.note_id is None:
        raise InvalidRequest("This request is a translation, not a summary.")
    material = session_material(library, request.note_id)
    problems = check_summary(summary, material)
    if any(p.weight is Weight.BLOCKING for p in problems) or (problems and not is_last_try):
        return problems
    writer = find_writer(request.writer).name
    doubts = [p.text for p in problems if p.weight is Weight.DOUBT]
    base = library.sessions.note_by_rules(request.note_id)
    markdown = write_summary_note(base, summary, material, writer, doubts)
    library.sessions.save_summary(request.note_id, markdown, asdict(summary), writer)
    library.requests.close(request_id, RequestState.DONE, cost=cost)
    return []


def keep_translation(
    library: Library, request_id: UUID, made: Mapping[int, str]
) -> tuple[list[str], list[int]]:
    """Keep the good sentences. Return what to correct, and the numbers still missing."""
    request = _open_request(library, request_id)
    if request.sentences is None or request.target is None:
        raise InvalidRequest("This request is a summary, not a translation.")
    problems = check_translation(request.sentences, made)
    if problems:
        return problems, missing_sentences(library, request)
    texts = {_digest(request.sentences[n - 1]): text.strip() for n, text in made.items()}
    library.translations.save(request.book_id, request.target, texts, request.writer)
    return [], missing_sentences(library, request)


def missing_sentences(library: Library, request: WritingRequest) -> list[int]:
    """Numbers of the sentences this writer has not translated yet."""
    sentences = request.sentences or []
    digests = [_digest(sentence) for sentence in sentences]
    done = library.translations.made_by(
        request.book_id, request.target or "", digests, request.writer
    )
    return [number for number, digest in enumerate(digests, 1) if digest not in done]


def _open_request(library: Library, request_id: UUID) -> WritingRequest:
    request = library.requests.get(request_id)
    if request.state not in (RequestState.WAITING, RequestState.WORKING):
        raise InvalidRequest("This request is closed. Nothing was changed.")
    return request


def _digest(sentence: str) -> str:
    return sha256(sentence.encode()).hexdigest()
